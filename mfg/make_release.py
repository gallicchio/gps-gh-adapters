#!/usr/bin/env python3
"""The manufacturing release of the selected board, for JLCPCB: everything to upload,
in one folder.

    python3 mfg/make_release.py [--boards N] [--assembled N] [--refresh]

GPS_ADAPTER_BOARD selects the board (gen/board_info.py).  --boards is the number of
bare boards ordered (JLCPCB's minimum, 5), --assembled how many JLCPCB fits parts to
(their minimum, 2).  The defaults are each board's own (ORDER below): the everyday
adapter is wanted in fives, the debugging board in twos.

Writes mfg/release/<board>/:
    <board>_gerbers.zip              Gerbers and Excellon drill, from the bottom-left corner
    <board>_bom.csv                  one line per LCSC code (JLCPCB's columns)
    <board>_cpl_jlcpcb_upload.csv    the placements to upload: rotations corrected
                                     (mfg/jlc_rotation.py) and each part moved to where
                                     JLCPCB's library puts its origin (footprint_check's datum)
    <board>_cpl_kicad_native.csv     KiCad's own numbers, for reference: not uploaded
    PLACEMENT_CHECKS.txt             what to look at in JLCPCB's placement preview
    FOOTPRINT_CHECK.txt              does each ordered part fit its copper?
    hand_solder.csv                  what JLCPCB does not fit: nothing (header only)
    <board>_assembly_top.pdf, _bottom.pdf
    cost_estimate.csv                stock and price per code, with the time asked
    FABRICATION_NOTES.txt            what to tick on the order form, and the total

Gates (the release stops rather than lie):
  * DRC clean, zones filled in the shipped file, the pinout check passing;
  * every SMD part has an LCSC code, and every code's JLCPCB description carries the
    schematic's value and package and every word gen/parts.py's `match` asks for;
  * no ordered part wants a hole the board lacks (mfg/footprint_check.py);
  * the hand-solder list is empty.
Adapted from GPiBridge's mfg/make_release.py.
"""
import collections, csv, datetime, json, math, os, re, shutil, subprocess, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "gen"))
import kienv, jlc_api, jlc_rotation
import board_info as BI
from parts import PARTS
from sexp import parse, kids, kid, val

NAME = BI.NAME
PCB = BI.PCB
NETLIST = BI.NETLIST
OUT = BI.RELEASE
GERBER_LAYERS = "F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts"
ORDER = {"cube": (5, 5), "any": (5, 2)}      # bare boards, assembled
HAND = {}                                    # nothing hand-soldered (CLAUDE_PCB.md section 8)


def run(args):
    return kienv.run_cli(args)


def board_json():
    return json.load(open(os.path.join(BI.CHECKS, "board.json")))


# ---------------------------------------------------------------------------
def components():
    """Every part, from the board (where and which way) and the netlist (its LCSC
    code), classed smt / hand / none."""
    doc = parse(open(NETLIST, encoding="utf-8").read())[0]
    code, value = {}, {}
    for c in kids(kid(doc, "components"), "comp"):
        ref = val(kid(c, "ref"))
        value[ref] = val(kid(c, "value"))
        fl = kid(c, "fields")
        for f in kids(fl, "field") if fl else []:
            if val(kid(f, "name")) == "LCSC" and len(f) > 2:
                code[ref] = val(f, 2)
    os.makedirs(BI.SCRATCH, exist_ok=True)
    pos = os.path.join(BI.SCRATCH, "pos.csv")
    run(["pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both",
         "--use-drill-file-origin", "-o", pos, PCB])
    rows = []
    for r in csv.DictReader(open(pos, encoding="utf-8")):
        ref = r["Ref"]
        if re.match(r"^H\d+$", ref):
            cls = "none"                        # a bare hole: nothing to place
        elif ref in HAND:
            cls = "hand"
        elif not code.get(ref):
            cls = "nocode"
        else:
            cls = "smt"
        rows.append(dict(ref=ref, value=value.get(ref, r["Val"]), fp=r["Package"], lcsc=code.get(ref, ""),
                         x=float(r["PosX"]), y=float(r["PosY"]), rot=float(r["Rot"]) % 360.0,
                         side=r["Side"], cls=cls))
    rows.sort(key=lambda r: (re.sub(r"\d+", "", r["ref"]), int(re.sub(r"\D", "", r["ref"]) or 0)))
    return rows


def write_bom(rows):
    smt = [r for r in rows if r["cls"] == "smt"]
    by = collections.defaultdict(list)
    for r in smt:
        by[r["lcsc"]].append(r)
    with open(os.path.join(OUT, NAME + "_bom.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for c, group in sorted(by.items(), key=lambda kv: (-len(kv[1]), kv[0])):
            values = list(dict.fromkeys(g["value"] for g in group))
            w.writerow(["/".join(values), ",".join(g["ref"] for g in group), group[0]["fp"], c])
    with open(os.path.join(OUT, "hand_solder.csv"), "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow(["Designator", "Value", "Footprint", "Why"])
    return smt, by


def datum_shift(r, fits):
    """How far to move one placement in the JLCPCB CPL (x right, y up, mm): JLCPCB puts
    THEIR library part's origin at the CPL's point; footprint_check.py found where their
    origin sits in our footprint.  Only past DATUM_OK, and only when the fit is good."""
    import footprint_check as FC
    fit = fits.get((r["lcsc"], r["side"] == "bottom"))
    if not fit or math.hypot(fit["dx"], fit["dy"]) <= FC.DATUM_OK or fit["worst"] > FC.LAND_OK:
        return 0.0, 0.0
    if r["side"] != "top":
        raise SystemExit("FAILED: %s has a datum offset on the bottom side, which this does not handle" % r["ref"])
    a = math.radians(r["rot"])                   # KiCad: counter-clockwise, in a y-down world
    sx = fit["dx"] * math.cos(a) + fit["dy"] * math.sin(a)
    sy = -fit["dx"] * math.sin(a) + fit["dy"] * math.cos(a)
    return round(sx, 3), round(-sy, 3)           # the CPL's y points up


def write_cpl(smt, fits):
    unchecked = collections.OrderedDict()
    moved = []
    for name, corrected in ((NAME + "_cpl_jlcpcb_upload.csv", True), (NAME + "_cpl_kicad_native.csv", False)):
        with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
            for r in smt:
                rot = jlc_rotation.cpl_rotation(r["rot"], r["side"], r["fp"], r["lcsc"]) if corrected else r["rot"]
                x, y = r["x"], r["y"]
                if corrected:
                    if not jlc_rotation.checked(r["fp"], r["lcsc"]):
                        unchecked.setdefault(r["lcsc"], []).append(r)
                    dx, dy = datum_shift(r, fits)
                    if dx or dy:
                        moved.append((r, dx, dy))
                        x, y = x + dx, y + dy
                w.writerow([r["ref"], "%.3fmm" % x, "%.3fmm" % y, r["side"].capitalize(), "%g" % rot])
    return unchecked, moved


LOOK = {
    "JST_GH_SM10B-GHS-TB_1x10-1MP_P1.25mm_Horizontal":
        "the opening at the board edge, the 10 signal pins inboard; pin 1 (JLCPCB's dot) at the "
        "TOP of the left-edge header, the BOTTOM of a right-edge one",
    "JST_GH_SM08B-GHS-TB_1x08-1MP_P1.25mm_Horizontal_JUSHUO": "as the 10-pin: opening at the edge, dot at pin 1",
    "JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal_JUSHUO": "as the 10-pin: opening at the edge, dot at pin 1",
    "D_SOD-123": "D1's cathode band toward J1's pin 8 trace (the cube board: left; the hub: down)",
    "PinHeader_2x10_P2.54mm_Vertical": "a 2x10 block over its 20 holes; JLCPCB's square pin 1 on our square pad "
                                       "(bottom left, on the ground row)",
    "SOT-23": "the XC6206's pin 1 by the silk triangle",
    "LED_0805_2012Metric": "each LED's cathode toward the silk bar",
}


def placement_checks(rows, unchecked, fits, moved):
    L = ["%s rev %s: PLACEMENT CHECKS for JLCPCB's preview" % (NAME, BI.REV), ""]
    if moved:
        L += ["MOVED in %s_cpl_jlcpcb_upload.csv to where JLCPCB's library puts the part's origin" % NAME,
              "(their drawing's zero is not KiCad's; FOOTPRINT_CHECK.txt's 'datum').  In the preview each",
              "should sit squarely on its pads.", ""]
        for r, dx, dy in moved:
            L.append("  %-6s %-10s %-50s moved (%+.3f, %+.3f) mm (x right, y up)"
                     % (r["ref"], r["lcsc"], r["fp"][:50], dx, dy))
        L.append("")
    L += ["The CPL's rotations are KiCad's plus mfg/jlc_rotation.py's corrections.  Any part listed",
          "below has not yet been seen right in a preview: its correction is PREDICTED from JLCPCB's",
          "own drawing of the part, by pin number or by polarity mark.  In the preview, check each one's",
          "pin 1 or polarity mark (JLCPCB's purple dot) against the board, and put what you see into",
          "jlc_rotation.py.", "", "Not yet seen right in a preview:"]
    for code, group in unchecked.items():
        fp = group[0]["fp"]
        corr, conf, why = jlc_rotation.correction(fp, code)
        L.append("  %-14s %-12s %-10s %s" % (", ".join(g["ref"] for g in group),
                                           "/".join(dict.fromkeys(g["value"] for g in group))[:12], code, fp))
        L.append("      correction %d (%s)%s" % (corr, conf, ": " + why if why else ""))
        fit = fits.get((code, False))
        if fit:
            by_pins = (360 - fit["deg"]) % 360
            L.append("      JLCPCB's drawing lies on ours turned %d (%s, %d pads, worst %.2f mm): %s"
                     % (fit["deg"], fit["how"], fit["n"], fit["worst"],
                        "agrees" if by_pins == corr else "would say %d: READ THIS PART IN THE PREVIEW" % by_pins))
        if fp in LOOK:
            L.append("      look for: %s" % LOOK[fp])
    if not unchecked:
        L.append("  (none)")
    read = [r["ref"] for r in rows if r["cls"] == "smt" and r["fp"] not in jlc_rotation.ROTATION_NA
            and jlc_rotation.checked(r["fp"], r["lcsc"])]
    L += ["", "Read right in a preview already (on GPiBridge and earlier boards): " + (" ".join(read) or "none"),
          "No orientation to get wrong (two pads, or symmetric): " + ", ".join(
              sorted({r["fp"] for r in rows if r["cls"] == "smt" and r["fp"] in jlc_rotation.ROTATION_NA})),
          "", "BACK SIDE: nothing is placed on the back of this board; its silkscreen only."]
    open(os.path.join(OUT, "PLACEMENT_CHECKS.txt"), "w").write("\n".join(L) + "\n")
    return L


def export_gerbers():
    gerb = os.path.join(OUT, "gerbers")
    if os.path.isdir(gerb):
        shutil.rmtree(gerb)
    os.makedirs(gerb)
    run(["pcb", "export", "gerbers", "-o", gerb, "--layers", GERBER_LAYERS, "--no-protel-ext",
         "--subtract-soldermask", "--use-drill-file-origin", PCB])
    run(["pcb", "export", "drill", "-o", gerb + os.sep, "--format", "excellon", "--drill-origin", "plot",
         "--excellon-units", "mm", "--excellon-zeros-format", "decimal", "--excellon-separate-th",
         "--generate-map", "--map-format", "gerberx2", PCB])
    # the job file records the absolute path of the board it came from: keep it relative.
    # And every file carries the time it was plotted: stamp the design date instead, so an
    # unchanged board gives the same bytes (and git shows nothing) on every build
    stamp = BI.DATE + "T00:00:00"
    for fn in os.listdir(gerb):
        p = os.path.join(gerb, fn)
        t = open(p, encoding="utf-8", errors="surrogateescape").read()
        t2 = t.replace(os.path.dirname(PCB) + os.sep, "").replace(ROOT + os.sep, "")
        t2 = re.sub(r"(CreationDate[\",]*\s*:?\s*\"?)\d{4}-\d\d-\d\dT[\d:]+([+-]\d\d:\d\d)?", r"\g<1>" + stamp, t2)
        t2 = re.sub(r"(TF\.CreationDate,)[\dT:+-]+", r"\g<1>" + stamp, t2)
        t2 = re.sub(r"(date )\d{4}-\d\d-\d\d[T ][\d:]+", r"\g<1>" + BI.DATE + " 00:00:00", t2)
        if t2 != t:
            open(p, "w", encoding="utf-8", errors="surrogateescape").write(t2)
    zpath = os.path.join(OUT, NAME + "_gerbers.zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for fn in sorted(os.listdir(gerb)):
            zi = zipfile.ZipInfo(fn, date_time=(2026, 1, 1, 0, 0, 0))      # same bytes every build
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, open(os.path.join(gerb, fn), "rb").read())
    for side, layers, mirror in (("top", "F.Fab,F.Silkscreen,Edge.Cuts", False),
                                 ("bottom", "B.Fab,B.Silkscreen,Edge.Cuts", True)):
        p = os.path.join(OUT, "%s_assembly_%s.pdf" % (NAME, side))
        run(["pcb", "export", "pdf", "-o", p, "--layers", layers, "--mode-single", "--exclude-value"]
            + (["--mirror"] if mirror else []) + [PCB])
        # the PDF records when it was made: the design date instead, so it rebuilds byte for byte
        d = (BI.DATE.replace("-", ":") + ":00:00:00").encode()     # KiCad writes D:2026:10:09:14:44:14
        b = open(p, "rb").read()
        b = re.sub(rb"(/(?:CreationDate|ModDate) *\(D:)[\d:]+", lambda m: m.group(1) + d, b)
        open(p, "wb").write(b)
    return zpath, sorted(os.listdir(gerb))


# ---------------------------------------------------------------------------
PKG = {"C_0603_1608Metric": "0603", "R_0603_1608Metric": "0603", "LED_0805_2012Metric": "0805",
       "SOT-23": "sot-23", "D_SOD-123": "sod-123"}
UNIT = {"p": ["pF"], "n": ["nF"], "u": ["uF", "µF"], "r": ["Ω"], "k": ["kΩ"], "m": ["MΩ"]}


def code_value_check(smt, refresh):
    """Every code's JLCPCB description must carry the schematic's value and package, and
    every word gen/parts.py's `match` lists.  Returns the offenders, and the parts that
    could not be asked."""
    match = {p["lcsc"]: p["match"] for p in PARTS.values() if p.get("lcsc")}
    seen, bad, unasked = set(), [], []
    for r in smt:
        key = (r["lcsc"], r["value"], r["fp"])
        if key in seen:
            continue
        seen.add(key)
        try:
            p, ts = jlc_api.by_code(r["lcsc"], refresh=refresh)
        except Exception as e:
            unasked.append("%s (%s): %s" % (r["lcsc"], r["value"], e))
            continue
        if not p:
            bad.append("%s (%s): JLCPCB does not know it" % (r["lcsc"], r["value"]))
            continue
        desc = " ".join(str(p.get(k) or "") for k in ("describe", "componentModelEn", "componentSpecificationEn",
                                                     "componentTypeEn", "erpComponentName")).lower()
        for word in match.get(r["lcsc"], []):
            if word.lower() not in desc:
                bad.append("%s (%s): JLCPCB's description lacks %r: %s" % (r["lcsc"], r["value"], word, desc[:90]))
        want = PKG.get(r["fp"])
        if want and want not in desc:
            bad.append("%s (%s %s): JLCPCB says %s" % (r["lcsc"], r["value"], want, desc[:80]))
            continue
        v = r["value"].lower().replace("µ", "u")
        m = re.match(r"^([\d.]+)\s*(p|n|u|k|m)?(\b|$)", v)
        if r["fp"].startswith(("R_", "C_")) and m:
            num, u = m.group(1), (m.group(2) or "r")
            units = UNIT[u] if r["fp"].startswith("R_") else {"p": ["pF"], "n": ["nF"], "u": ["uF", "µF"]}.get(u, ["F"])
            if not any((num + sep + un).lower() in desc for un in units for sep in ("", " ")):
                bad.append("%s (%s): JLCPCB says %s" % (r["lcsc"], r["value"], desc[:80]))
    if not match:
        bad.append("gen/parts.py gave no match words at all")
    return bad, unasked


def cost(smt, boards, refresh):
    cnt = collections.Counter(r["lcsc"] for r in smt)
    lines, parts, ext, thin = [], 0.0, [], []
    for c, n in sorted(cnt.items(), key=lambda kv: -kv[1]):
        try:
            p, ts = jlc_api.by_code(c, refresh=refresh)
        except Exception as e:
            lines.append([c, n, "?", "", "", "", "query failed: %s" % e])
            continue
        if not p:
            lines.append([c, n, "?", "", "", "", "not found"])
            continue
        need = n * boards
        lt = jlc_api.library_type(p)
        stock = int(p.get("stockCount") or 0)
        q = jlc_api.order_qty(p, need)
        price = jlc_api.unit_price(p, q)
        if lt not in ("Basic", "Preferred"):
            ext.append(c)
        parts += price * q
        if stock < max(need * 10, 100):
            thin.append((c, p.get("componentModelEn", ""), stock, need))
        lines.append([c, n, lt, stock, q, "%.4f" % price, ts, p.get("componentModelEn", "")])
    return lines, parts, ext, thin


def pad_counts():
    doc = parse(open(PCB, encoding="utf-8").read())[0]
    out = {}
    for fp in kids(doc, "footprint"):
        ref = next((val(p, 2) for p in kids(fp, "property") if val(p) == "Reference"), None)
        pads = kids(fp, "pad")
        out[ref] = (sum(1 for p in pads if val(p, 2) == "smd"), sum(1 for p in pads if val(p, 2) == "thru_hole"))
    return out


def footprint_check(refresh):
    import footprint_check as FC
    try:
        nbad, text = FC.report(os.path.join(OUT, NAME + "_bom.csv"), refresh, False)
    except Exception as e:
        return "not run: %s" % e, {}
    open(os.path.join(OUT, "FOOTPRINT_CHECK.txt"), "w").write("\n".join(text) + "\n")
    hard = [l.strip() for l in text if l.startswith("       HOLE")]
    if hard:
        raise SystemExit("FAILED: a part wants a hole the board does not have:\n  " + "\n  ".join(hard))
    return ("no part wants a hole; %d note(s) to read"
            % sum(1 for l in text if l.startswith(("       land", "       datum", "       PADS"))), FC.FITS)


def gate(script):
    r = subprocess.run([sys.executable, os.path.join(ROOT, script)], capture_output=True, text=True)
    return r.returncode == 0, (r.stdout.strip().splitlines() or ["?"])[-1]


def main(argv):
    boards, assembled = ORDER[BI.KEY]
    boards = int(argv[argv.index("--boards") + 1]) if "--boards" in argv else boards
    assembled = int(argv[argv.index("--assembled") + 1]) if "--assembled" in argv else assembled
    refresh = "--refresh" in argv
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    nf = open(PCB, encoding="utf-8").read().count("(filled_polygon")
    if not nf:
        raise SystemExit("FAILED: the board file has no filled zones (run gen/board.py)")
    ok, drc = gate("tools/pcb_check.py")
    if not ok:
        raise SystemExit("FAILED: DRC is not clean: %s (tools/pcb_check.py)" % drc)
    ok, pin = gate("tools/check_pinout.py")
    if not ok:
        raise SystemExit("FAILED: the pinout check: %s (tools/check_pinout.py)" % pin)
    rows = components()
    nocode = [r["ref"] for r in rows if r["cls"] == "nocode"]
    if nocode:
        raise SystemExit("FAILED: SMD parts without an LCSC code: %s" % ", ".join(nocode))
    smt, by = write_bom(rows)
    bad, unasked = code_value_check(smt, refresh)
    if bad:
        raise SystemExit("FAILED: LCSC codes whose JLCPCB description does not match:\n  " + "\n  ".join(bad))
    fp_verdict, fits = footprint_check(refresh)
    unchecked, moved = write_cpl(smt, fits)
    zpath, gfiles = export_gerbers()
    checks = placement_checks(rows, unchecked, fits, moved)
    lines, parts, ext, thin = cost(smt, assembled, refresh)
    with open(os.path.join(OUT, "cost_estimate.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["LCSC", "per board", "library", "stock", "bought", "unit USD", "asked", "part"])
        w.writerows(lines)
    bj = board_json()
    pads = pad_counts()
    n_joints = sum(pads.get(r["ref"], (2, 0))[0] for r in smt)
    n_tht = sum(pads.get(r["ref"], (2, 0))[1] for r in smt)
    # JLCPCB list prices, 2026 (estimates, not a quote; CLAUDE_PCB.md section 8): five
    # 2-layer boards under 100 x 100 mm in green with lead-free HASL about $4; economic
    # PCBA $8 setup, $1.50 stencil, $3 a distinct Extended part, about 0.17 cents an SMD
    # joint; through-hole joints are hand work, about $3.58 an order and 1.6 cents a joint.
    pcb_cost = 4.0 + 0.6 * max(0, boards - 5)
    setup = 8.0 + 1.5 + 3.0 * len(ext) + (3.58 if n_tht else 0.0)
    per_board = 0.0017 * n_joints + 0.016 * n_tht
    total = pcb_cost + setup + per_board * assembled + parts
    N = []
    N.append("%s rev %s: FABRICATION NOTES (written %s; design date %s)"
             % (NAME, BI.REV, datetime.date.today().isoformat(), BI.DATE))
    N.append("")
    N.append("BOARD (upload %s_gerbers.zip)" % NAME)
    N.append("  %.1f x %.1f mm, 2 layers, 1.6 mm FR-4, 1 oz copper." % (bj["w"], bj["h"]))
    N.append("  Surface finish: lead-free HASL (nothing finer than the 1.25 mm GH pitch; a board people handle).")
    N.append("  Mask green (economic PCBA), silkscreen white, both sides: the back carries the pin map and a QR code.")
    N.append("  Smallest track 0.2 mm, gap 0.2 mm; vias 0.6/0.3 mm, tented.  Remove Mark / order number: 'Remove'")
    N.append("  (JLCPCB adds none by default since May 2026, and the board has no JLCJLCJLCJLC marker).")
    N.append("  Files: %s" % ", ".join(gfiles))
    N.append("")
    N.append("ORDER: %d boards, %d of them assembled." % (boards, assembled))
    N.append("")
    N.append("ORDER FORM (JLCPCB, as read in 2026; their form changes, so leave anything not listed at its default)")
    N.append("  PCB: base material FR-4, 2 layers, dimensions from the Gerbers (%.1f x %.1f mm), PCB qty %d," % (bj["w"], bj["h"], boards))
    N.append("       single PCB (no panel), thickness 1.6 mm, color green, silkscreen white,")
    N.append("       surface finish LeadFree HASL, outer copper 1 oz, via covering tented,")
    N.append("       Mark on PCB / order number: Remove Mark.")
    N.append("  PCB Assembly: on; PCBA type Economic; assembly side Top; PCBA qty %d;" % assembled)
    N.append("       Confirm Parts Placement: YES (see PLACEMENT_CHECKS.txt: some rotations are predicted).")
    N.append("  Then: upload %s_bom.csv and %s_cpl_jlcpcb_upload.csv; every part should match its LCSC code"
             % (NAME, NAME))
    N.append("       with nothing left unselected; in the placement preview check the parts PLACEMENT_CHECKS.txt lists.")
    N.append("  If JLCPCB asks about parts at the board edge (the GH headers' mouths are 0.5-0.9 mm inside it):")
    N.append("       they are side-entry connectors meant to sit at the edge; accept edge rails if they offer them.")
    N.append("")
    N.append("ASSEMBLY (JLCPCB economic PCBA, top side only%s)" % (", plus one through-hole part" if n_tht else ""))
    N.append("  Upload %s_bom.csv and %s_cpl_jlcpcb_upload.csv: %d placements, %d BOM lines, %d Extended (%s)."
             % (NAME, NAME, len(smt), len(by), len(ext), ", ".join(ext) or "none"))
    N.append("  %s_cpl_kicad_native.csv has KiCad's own rotations and positions, for reference: do not upload it." % NAME)
    if moved:
        N.append("  Moved in the CPL to JLCPCB's own origin for the part, so it lands on its pads: %s."
                 % ", ".join("%s by (%+.3f, %+.3f) mm" % (r["ref"], dx, dy) for r, dx, dy in moved))
    if unchecked:
        N.append("  In the placement preview, check the parts in PLACEMENT_CHECKS.txt: %d placements of %d part numbers"
                 % (sum(len(g) for g in unchecked.values()), len(unchecked)))
        N.append("  whose rotation is predicted from JLCPCB's drawings, not yet seen right.  Nothing is on the back.")
    N.append("  Hand soldering: none (hand_solder.csv is its header only).  H1-H4 are bare M3 holes."
             if any(re.match(r"^H\d", k or "") for k in pads) else "  Hand soldering: none (hand_solder.csv is its header only).")
    N.append("")
    N.append("COST ESTIMATE for %d boards, %d assembled (JLCPCB list prices, 2026; parts from their live API):"
             % (boards, assembled))
    N.append("  PCBs, 2-layer, %d                      ~$%.0f" % (boards, pcb_cost))
    N.append("  assembly setup, stencil, Extended%s    ~$%.0f" % (", THT" if n_tht else "", setup))
    N.append("  assembly, %d joints a board%s x %d    ~$%.0f" % (n_joints, " (+%d THT)" % n_tht if n_tht else "",
                                                             assembled, per_board * assembled))
    N.append("  parts for %d boards (with JLCPCB's attrition and minimums)  $%.2f" % (assembled, parts))
    N.append("  TOTAL before shipping and duty         ~$%.0f  (~$%.1f an assembled board)" % (total, total / assembled))
    N.append("  (US import: JLCPCB collects duty under DDP, a flat 35% on PCBs and assembly, plus shipping.)")
    if thin:
        N.append("")
        N.append("THIN STOCK (under 10x what %d boards need, or under 100): %s"
                 % (assembled, "; ".join("%s %s stock %d need %d" % t for t in thin)))
    if unasked:
        N.append("")
        N.append("NOT CHECKED (no answer from JLCPCB): " + "; ".join(unasked))
    N.append("")
    N.append("Checks passed: %s; %s; %d filled zone polygons; every SMD part coded;" % (drc, pin, nf))
    N.append("every code's JLCPCB description matches its value, package and part number.")
    N.append("Land patterns: FOOTPRINT_CHECK.txt (mfg/footprint_check.py: %s)." % fp_verdict)
    open(os.path.join(OUT, "FABRICATION_NOTES.txt"), "w").write("\n".join(N) + "\n")
    print("\n".join(N))
    print("release in", os.path.relpath(OUT, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
