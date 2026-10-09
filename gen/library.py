#!/usr/bin/env python3
"""Make hardware/lib/: every symbol, footprint and 3D model either board uses, so
the projects open and build on a machine whose KiCad has no libraries.

    hardware/lib/GPSAdapters.kicad_sym     KiCad's symbols (flattened) + the connectors
    hardware/lib/GPSAdapters.pretty/       KiCad's footprints, two with longer mounting pads
    hardware/lib/GPSAdapters.3dshapes/     KiCad's STEP models

The three GPS connector symbols are drawn here from gen/pinout.py, the one place
the pin tables live: each pin carries its signal's name, so the schematic reads
like the port tables in the vendors' manuals.

KiCad's own libraries are read from the KiCad install (tools/kienv.py).  They are
CC-BY-SA 4.0 with an exception for designs that use them (hardware/lib/README.md).
"""
import os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)
import kienv, kisch
from sexp import parse, head, kids, kid, val, ser
from parts import PARTS, LIB
import board_info as BI
import pinout as PO

LIBDIR = BI.LIBDIR
PRETTY = os.path.join(LIBDIR, LIB + ".pretty")
SHAPES = os.path.join(LIBDIR, LIB + ".3dshapes")
MODEL_PATH = "${KIPRJMOD}/../lib/" + LIB + ".3dshapes/"

# symbol name in our library -> KiCad's stock lib_id
STOCK_SYMBOLS = {
    "R": "Device:R", "C": "Device:C", "LED": "Device:LED", "D_Schottky": "Device:D_Schottky",
    "XC6206P332MR": "Regulator_Linear:XC6206PxxxMR",
    "MountingHole": "Mechanical:MountingHole", "PWR_FLAG": "power:PWR_FLAG",
}

# footprint in our library -> (KiCad library, KiCad name or None for the same name)
STOCK_FOOTPRINTS = {
    "JST_GH_SM10B-GHS-TB_1x10-1MP_P1.25mm_Horizontal": ("Connector_JST", None),
    "JST_GH_SM08B-GHS-TB_1x08-1MP_P1.25mm_Horizontal_JUSHUO":
        ("Connector_JST", "JST_GH_SM08B-GHS-TB_1x08-1MP_P1.25mm_Horizontal"),
    "JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal_JUSHUO":
        ("Connector_JST", "JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal"),
    "SOT-23": ("Package_TO_SOT_SMD", None),
    "D_SOD-123": ("Diode_SMD", None),
    "C_0603_1608Metric": ("Capacitor_SMD", None), "R_0603_1608Metric": ("Resistor_SMD", None),
    "LED_0805_2012Metric": ("LED_SMD", None),
    "PinHeader_2x10_P2.54mm_Vertical": ("Connector_PinHeader_2.54mm", None),
    "MountingHole_3.2mm_M3": ("MountingHole", None),
}

# JUSHUO's GH125 mounting pads sit 0.30 mm further toward the mating face than JST's
# (mfg/footprint_check.py on C2886771 and C2886769: their pads at y = 1.65 in KiCad's
# frame, KiCad's at 1.35, both 2.7 mm long).  Lengthen KiCad's pads toward the face so
# either part solders: y from 0 to 3.0 instead of 0 to 2.7.
MP_STRETCH = {"_JUSHUO": 0.30}


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


# ---------------------------------------------------------------------------
# symbols
def connector_symbol(key):
    """One GPS connector, drawn as a box with its pins down the left side, pin 1 at
    the top, each pin named for its signal (gen/pinout.py) and typed passive: an
    adapter only joins wires.  The mounting pads are pin MP, wired to ground."""
    c = PO.CONNECTORS[key]
    name = PARTS[c["part"]]["sym"].split(":", 1)[1]
    n = len(c["pins"])
    G = 2.54
    rows = n + 2                     # a gap row, MP, and room under it
    hh = rows * G / 2.0 + G / 2.0
    w = 22.86
    hw = w / 2.0
    out = kisch._hdr(name, "J", c["title"], hh + 1.27, keywords=c["descr"])
    out.append('(symbol "%s_0_1"' % name)
    out.append(kisch._rect(-hw, hh, hw, -hh))
    out.append(')')
    out.append('(symbol "%s_1_1"' % name)
    y0 = hh - G
    for i, sig in enumerate(c["pins"]):
        out.append(kisch._pin(str(i + 1), PO.SIGNALS[sig]["pin_name"], -hw - 5.08, y0 - i * G, 0, 5.08))
    out.append(kisch._pin("MP", "MP(GND)", -hw - 5.08, y0 - (n + 1) * G, 0, 5.08))
    out.append(')')
    out += ['(embedded_fonts no)', ')']
    return name, parse("\n".join(out))[0]


DEBUG_PITCH = 12.7        # the schematic's bus lines' spacing: each signal pin sits under its line


def debug_header_symbol():
    """The 2x10 debugging header: the even pins (2, 4, ... 20) along the top, one under
    each of the schematic's bus lines and named for its signal, in DS-009 order; the odd
    pins (1 ... 19) along the bottom, all ground, one under each signal pin as on the
    board.  Pin numbers are the footprint's (PinHeader_2x10: odd pads in one row, even in
    the other).  The signals are on the even row because, turned so that row faces the
    bus, the footprint puts pin 2 at the left: the signals then read in DS-009 order, left
    to right, with the ground row under them."""
    name = PARTS["HDR2X10"]["sym"].split(":", 1)[1]
    sigs = PO.CONNECTORS["10"]["pins"]
    n = len(sigs)
    hw = (n - 1) * DEBUG_PITCH / 2 + 6.35
    hh = 10.16                # the top pins' names run down inside, the even pins' GND up
    out = kisch._hdr(name, "J", "2x10 2.54mm", hh + 1.27, keywords="logic analyser / USB-serial header")
    out.append('(symbol "%s_0_1"' % name)
    out.append(kisch._rect(-hw, hh, hw, -hh))
    out.append(')')
    out.append('(symbol "%s_1_1"' % name)
    for i, sig in enumerate(sigs):
        x = -(n - 1) * DEBUG_PITCH / 2 + i * DEBUG_PITCH
        out.append(kisch._pin(str(2 * i + 2), PO.SIGNALS[sig]["pin_name"], x, hh + 5.08, 270, 5.08))
        out.append(kisch._pin(str(2 * i + 1), "GND", x, -hh - 5.08, 90, 5.08))
    out.append(')')
    out += ['(embedded_fonts no)', ')']
    return name, parse("\n".join(out))[0]


def build_symbols(share):
    entries = []
    for name, stock_id in sorted(STOCK_SYMBOLS.items()):
        node = kisch.SYMS.stock(stock_id, os.path.join(share, "symbols"))
        node = _rename_symbol(node, stock_id.split(":")[1], name)
        if name == "XC6206P332MR":
            _set_prop(node, "Value", "XC6206P332MR")
        entries.append((name, node))
    for key in PO.CONNECTORS:
        entries.append(connector_symbol(key))
    entries.append(debug_header_symbol())
    for net, down in sorted(PO.RAILS.items()):
        lib_id = kisch.power_lib_id(net)
        kisch.make_power(lib_id, net, down=down)
        node, _ = kisch.SYMS.get(lib_id)
        entries.append((lib_id.split(":", 1)[1], node))
    for name, node in entries:
        _set_prop(node, "Footprint", "")
    write(os.path.join(LIBDIR, LIB + ".kicad_sym"), kisch.library_text(entries))
    return len(entries)


def _rename_symbol(node, old, new):
    node = list(node)
    node[1] = ("str", new)
    out = []
    for c in node:
        if isinstance(c, list) and head(c) == "symbol":
            c = list(c)
            c[1] = ("str", val(c).replace(old, new, 1))
        out.append(c)
    return out


def _set_prop(node, name, value):
    for c in node:
        if isinstance(c, list) and head(c) == "property" and val(c) == name:
            c[2] = ("str", value)


# ---------------------------------------------------------------------------
# footprints
def _set_model(node, model):
    """Point the footprint's 3D model at our library (or drop it)."""
    rest = [c for c in node if not (isinstance(c, list) and head(c) == "model")]
    node[:] = rest
    if model:
        node.append([("atom", "model"), ("str", MODEL_PATH + model),
                     [("atom", "offset"), [("atom", "xyz"), ("atom", "0"), ("atom", "0"), ("atom", "0")]],
                     [("atom", "scale"), [("atom", "xyz"), ("atom", "1"), ("atom", "1"), ("atom", "1")]],
                     [("atom", "rotate"), [("atom", "xyz"), ("atom", "0"), ("atom", "0"), ("atom", "0")]]])


def _stretch_mp(node, dy):
    """Lengthen the mounting pads (number MP) by dy toward +y, the mating face, keeping
    their back edge; and move the courtyard's front edge out with them."""
    n = 0
    for c in node:
        if isinstance(c, list) and head(c) == "pad" and val(c) == "MP":
            at, size = kid(c, "at"), kid(c, "size")
            y, h = float(val(at, 2)), float(val(size, 2))
            at[2] = ("atom", "%g" % round(y + dy / 2, 4))
            size[2] = ("atom", "%g" % round(h + dy, 4))
            n += 1
    assert n == 2, "expected two MP pads, found %d" % n
    for c in node:
        if isinstance(c, list) and head(c) == "fp_line" and val(kid(c, "layer")) == "F.CrtYd":
            for k in ("start", "end"):
                p = kid(c, k)
                if abs(float(val(p, 2)) - 3.2) < 1e-6:
                    p[2] = ("atom", "%g" % (3.2 + dy))


def build_footprints(share, models_needed):
    if os.path.isdir(PRETTY):
        shutil.rmtree(PRETTY)
    os.makedirs(PRETTY)
    for name, (lib, src_name) in sorted(STOCK_FOOTPRINTS.items()):
        src = os.path.join(share, "footprints", lib + ".pretty", (src_name or name) + ".kicad_mod")
        node = parse(open(src, encoding="utf-8").read())[0]
        node[1] = ("str", name)
        m = kid(node, "model")
        model = os.path.basename(val(m)) if m else None
        for suffix, dy in MP_STRETCH.items():
            if name.endswith(suffix):
                _stretch_mp(node, dy)
                for c in node:
                    if isinstance(c, list) and head(c) == "descr":
                        c[1] = ("str", val(c) + "; mounting pads 0.30 mm longer toward the face, so JUSHUO's "
                                "GH125-S..DCA-00 (their pads 0.30 mm further forward) solders too")
        if model:
            model = model.replace(".wrl", ".step")
            models_needed[model] = lib
        _set_model(node, model)
        write(os.path.join(PRETTY, name + ".kicad_mod"), ser(node) + "\n")
    return len(STOCK_FOOTPRINTS)


def copy_models(share, models_needed):
    if os.path.isdir(SHAPES):
        shutil.rmtree(SHAPES)
    os.makedirs(SHAPES)
    missing = []
    for model, lib in sorted(models_needed.items()):
        src = os.path.join(share, "3dmodels", lib + ".3dshapes", model)
        if os.path.exists(src):
            shutil.copy(src, os.path.join(SHAPES, model))
        else:
            missing.append(model)
    return len(models_needed) - len(missing), missing


LIB_README = """# hardware/lib: everything the boards are drawn with

Made by `gen/library.py`; do not edit by hand.  Both boards' projects
(`hardware/GPS_10to8/`, `hardware/GPS_AnyToAny/`) read it through their
`sym-lib-table` and `fp-lib-table`, by a path relative to the project.

- `GPSAdapters.kicad_sym`: KiCad's own symbols (flattened, so nothing points at a
  library you may not have), the three GPS connectors drawn from `gen/pinout.py`
  (every pin named for its signal), and the power flags.
- `GPSAdapters.pretty/`: KiCad's own footprints.  The 8 and 6-pin GH headers'
  mounting pads are 0.30 mm longer toward the mating face than KiCad's, so that
  JUSHUO's GH125 (whose pads sit 0.30 mm further forward than JST's) solders as
  well as JST's own SM08B/SM06B.
- `GPSAdapters.3dshapes/`: KiCad's STEP models.

Licences: KiCad's symbols, footprints and 3D models are CC-BY-SA 4.0 with the
KiCad libraries' exception (using them in a design does not put the design
under CC-BY-SA).  The rest is this project's (see `LICENSE`).
"""


def main():
    share = kienv.share()
    ns = build_symbols(share)
    models = {}
    nf = build_footprints(share, models)
    have, missing = copy_models(share, models)
    write(os.path.join(LIBDIR, "README.md"), LIB_README)
    if missing:
        raise SystemExit("no 3D model in KiCad's library for: %s" % ", ".join(missing))
    print("library: %d symbols, %d footprints, %d 3D models" % (ns, nf, have))
    return 0


if __name__ == "__main__":
    sys.exit(main())
