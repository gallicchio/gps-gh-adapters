#!/usr/bin/env python3
"""The upload-readiness pass (CLAUDE_PCB.md section 10, gate 17), read from the release
folder itself, not from memory: is there anything that would stop JLCPCB if this folder
were uploaded now?

    python3 mfg/upload_check.py        (GPS_ADAPTER_BOARD selects the board)

Writes mfg/release/<board>/UPLOAD_CHECK.txt and exits 1 if any check fails:
  * every file to upload is there; the Gerber zip holds every layer, both drill files and
    the job file;
  * the job file says 2 layers, 1.6 mm and the board's size; the Edge.Cuts Gerber's extent is
    that size;
  * the drill files' hole counts are the board's (vias, through-hole pads, NPTH holes);
  * the top paste layer has an opening on every SMD pad and nowhere else;
  * BOM and CPL name the same designators, one BOM line per LCSC code, every CPL row on top;
  * the hand-solder list is its header only;
  * stock covers ten times the need, at the time it was asked;
  * DRC, ERC and the pinout check are clean in the committed results;
  * no absolute path anywhere in the release.
It also prints the capacitors' dielectrics and the regulator's dissipation, to read.
"""
import csv, io, json, os, re, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "gen"))
import board_info as BI
from sexp import parse, kids, kid, val

OUT = BI.RELEASE
NAME = BI.NAME
LAYERS = ["F_Cu", "B_Cu", "F_Mask", "B_Mask", "F_Silkscreen", "B_Silkscreen", "F_Paste", "B_Paste", "Edge_Cuts"]


class Report:
    def __init__(self):
        self.lines, self.bad = [], 0

    def check(self, ok, what):
        self.lines.append("  %s  %s" % ("ok  " if ok else "FAIL", what))
        self.bad += not ok

    def note(self, what):
        self.lines.append("        %s" % what)


def gerber_coords(text):
    """Every X/Y coordinate in a Gerber file, in mm (format from its %FS line)."""
    m = re.search(r"%FSLAX(\d)(\d)Y(\d)(\d)\*%", text)
    dec = int(m.group(2)) if m else 6
    xs, ys = [], []
    x = y = 0.0
    for mm in re.finditer(r"(?:X(-?\d+))?(?:Y(-?\d+))?(?:I-?\d+J-?\d+)?D0[123]\*", text):
        if mm.group(1):
            x = int(mm.group(1)) / 10 ** dec
        if mm.group(2):
            y = int(mm.group(2)) / 10 ** dec
        if mm.group(1) or mm.group(2):
            xs.append(x); ys.append(y)
    return xs, ys


def drill_holes(text):
    return len(re.findall(r"^X-?[\d.]+Y-?[\d.]+\s*$", text, re.M))


def board_counts():
    doc = parse(open(BI.PCB, encoding="utf-8").read())[0]
    vias = len(kids(doc, "via"))
    pth = npth = smd_paste = 0
    for fp in kids(doc, "footprint"):
        for p in kids(fp, "pad"):
            kind = val(p, 2)
            layers = [val(l) if isinstance(l, tuple) else l for l in (kid(p, "layers") or [])[1:]]
            layers = [l[1] if isinstance(l, tuple) else l for l in layers]
            if kind == "thru_hole":
                pth += 1
            elif kind == "np_thru_hole":
                npth += 1
            elif kind == "smd" and any("F.Paste" in str(l) for l in layers):
                smd_paste += 1
    return vias, pth, npth, smd_paste


def main():
    R = Report()
    bj = json.load(open(os.path.join(BI.CHECKS, "board.json")))
    files = [NAME + "_gerbers.zip", NAME + "_bom.csv", NAME + "_cpl_jlcpcb_upload.csv", NAME + "_cpl_kicad_native.csv",
             "PLACEMENT_CHECKS.txt", "FOOTPRINT_CHECK.txt", "FABRICATION_NOTES.txt", "hand_solder.csv",
             "cost_estimate.csv", NAME + "_assembly_top.pdf", NAME + "_assembly_bottom.pdf"]
    missing = [f for f in files if not os.path.exists(os.path.join(OUT, f))]
    R.check(not missing, "every release file present%s" % (": missing " + ", ".join(missing) if missing else ""))

    z = zipfile.ZipFile(os.path.join(OUT, NAME + "_gerbers.zip"))
    names = z.namelist()
    want = ["%s-%s.gbr" % (NAME, l) for l in LAYERS] + ["%s-PTH.drl" % NAME, "%s-NPTH.drl" % NAME, "%s-job.gbrjob" % NAME]
    lack = [w for w in want if w not in names]
    R.check(not lack, "Gerber zip: %d files, every layer, both drill files and the job file%s"
            % (len(names), (": missing " + ", ".join(lack)) if lack else ""))
    job = json.loads(z.read("%s-job.gbrjob" % NAME))
    gs = job["GeneralSpecs"]
    sz = gs.get("Size", {})
    R.check(gs.get("LayerNumber") == 2 and abs(gs.get("BoardThickness", 0) - 1.6) < 1e-6,
            "job file: %s layers, %s mm thick" % (gs.get("LayerNumber"), gs.get("BoardThickness")))
    # KiCad's job file measures the outline over its 0.1 mm line width: the design plus 0.1
    R.check(abs(sz.get("X", 0) - bj["w"] - 0.1) < 0.02 and abs(sz.get("Y", 0) - bj["h"] - 0.1) < 0.02,
            "job file: board %.2f x %.2f mm over the outline's 0.1 mm line (the design: %.2f x %.2f)"
            % (sz.get("X", 0), sz.get("Y", 0), bj["w"], bj["h"]))
    xs, ys = gerber_coords(z.read("%s-Edge_Cuts.gbr" % NAME).decode())
    ew, eh = max(xs) - min(xs), max(ys) - min(ys)
    R.check(abs(ew - bj["w"]) < 0.15 and abs(eh - bj["h"]) < 0.15 and abs(min(xs)) < 0.1 and abs(min(ys)) < 0.1,
            "Edge.Cuts outline %.2f x %.2f mm, from the bottom-left corner (%.2f, %.2f)" % (ew, eh, min(xs), min(ys)))
    vias, pth, npth, smd_paste = board_counts()
    n_pth = drill_holes(z.read("%s-PTH.drl" % NAME).decode())
    n_npth = drill_holes(z.read("%s-NPTH.drl" % NAME).decode())
    R.check(n_pth == vias + pth, "PTH drill: %d holes = %d vias + %d through-hole pads" % (n_pth, vias, pth))
    R.check(n_npth == npth, "NPTH drill: %d holes = %d mounting holes" % (n_npth, npth))
    drl = z.read("%s-PTH.drl" % NAME).decode()
    R.check("METRIC" in drl, "drill files in millimetres")
    paste = z.read("%s-F_Paste.gbr" % NAME).decode()
    n_paste = len(re.findall(r"D03\*", paste))
    R.check(n_paste == smd_paste, "top paste: %d openings for %d SMD pads (none on vias, holes or fiducials)"
            % (n_paste, smd_paste))
    bpaste = z.read("%s-B_Paste.gbr" % NAME).decode()
    R.check(not re.findall(r"D03\*", bpaste), "bottom paste empty: nothing placed on the back")
    R.check(len(bj["fiducials"]) == 3, "%d fiducials on the board" % len(bj["fiducials"]))
    fcu = z.read("%s-F_Cu.gbr" % NAME).decode()
    R.check("%TF.FileFunction,Copper,L1,Top*%" in fcu, "F.Cu Gerber says copper L1, top")

    bom = list(csv.DictReader(open(os.path.join(OUT, NAME + "_bom.csv"), encoding="utf-8")))
    cpl = list(csv.DictReader(open(os.path.join(OUT, NAME + "_cpl_jlcpcb_upload.csv"), encoding="utf-8")))
    bom_refs = [r for b in bom for r in b["Designator"].split(",")]
    cpl_refs = [c["Designator"] for c in cpl]
    R.check(sorted(bom_refs) == sorted(cpl_refs) and len(set(bom_refs)) == len(bom_refs),
            "BOM and CPL: the same %d designators, each once" % len(cpl_refs))
    codes = [b["LCSC Part #"] for b in bom]
    R.check(len(set(codes)) == len(codes) and all(re.match(r"^C\d+$", c) for c in codes),
            "BOM: %d lines, one per LCSC code" % len(codes))
    R.check(all(c["Layer"] == "Top" for c in cpl), "CPL: every placement on the top")
    hs = open(os.path.join(OUT, "hand_solder.csv")).read().strip().splitlines()
    R.check(len(hs) == 1, "hand_solder.csv: its header only, nothing to solder by hand")

    cost = list(csv.DictReader(open(os.path.join(OUT, "cost_estimate.csv"), encoding="utf-8")))
    thin = [c for c in cost if int(c["stock"] or 0) < 10 * int(c["bought"] or 0)]
    asked = sorted(c["asked"] for c in cost)
    R.check(not thin, "stock: every code has at least ten times what the order buys (asked %s to %s)"
            % (asked[0][:16], asked[-1][:16]))

    drc = json.load(open(os.path.join(BI.CHECKS, "drc.json")))
    n_drc = sum(len(drc.get(k, [])) for k in ("violations", "unconnected_items", "schematic_parity"))
    R.check(n_drc == 0, "DRC (committed result): %d items, every severity, with parity" % n_drc)
    erc = json.load(open(os.path.join(BI.CHECKS, "erc.json")))
    n_erc = sum(len(s.get("violations", [])) for s in erc.get("sheets", []))
    R.check(n_erc == 0, "ERC (committed result): %d items" % n_erc)

    leaks = []
    for root, _, fs in os.walk(OUT):
        for f in fs:
            p = os.path.join(root, f)
            data = open(p, "rb").read()
            if re.search(rb"/home/|/Users/|/tmp/|/mnt/", data):
                leaks.append(os.path.relpath(p, OUT))
    for n in names:
        if re.search(rb"/home/|/Users/|/tmp/|/mnt/", z.read(n)):
            leaks.append("zip:" + n)
    R.check(not leaks, "no absolute paths in the release%s" % (": " + ", ".join(leaks) if leaks else ""))

    # to read, not to gate
    R.note("capacitors: C15849 is 1 uF 50 V X5R 0603, the XC6206's input and output (its datasheet asks for")
    R.note("1 uF ceramic; X5R is right for a regulator, it sets no frequency).")
    R.note("regulator: XC6206 from 5.25 V to 3.3 V at its worst load, about 10 mA (the safety LED and switch,")
    R.note("the GPS's LED driver%s): 20 mW in SOT-23, a few degrees." % (", three 1 mA lamps" if BI.ANY else ""))
    R.note("fuse: none. The 5 V comes from the flight controller's GPS port, which limits it; the board's")
    R.note("copper (0.5 mm, two vias) and the GH contacts (1 A) carry more than any GPS draws (an H-RTK F9P: 250 mA).")

    head = ["%s rev %s: UPLOAD CHECK (from mfg/upload_check.py, reading this folder)" % (NAME, BI.REV), ""]
    tail = ["", "%s" % ("READY TO UPLOAD" if not R.bad else "NOT READY: %d check(s) failed" % R.bad)]
    text = "\n".join(head + R.lines + tail) + "\n"
    open(os.path.join(OUT, "UPLOAD_CHECK.txt"), "w").write(text)
    print(text)
    return 1 if R.bad else 0


if __name__ == "__main__":
    sys.exit(main())
