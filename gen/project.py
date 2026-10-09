#!/usr/bin/env python3
"""The KiCad project file of the selected board (gen/board_info.py): design rules at
least as strict as JLCPCB's for a 2-layer 1.6 mm board, the net classes, the
revision and the date.

    python3 gen/project.py      writes hardware/<board>/<board>.kicad_pro and .kicad_dru

JLCPCB's 2-layer limits (capabilities page): track and space 0.127 mm, via 0.3 mm
drill in a 0.5 mm pad (0.2 mm drill costs extra), hole to hole 0.5 mm, copper to a
routed edge 0.3 mm, silkscreen text 0.8 mm high with 0.15 mm strokes.  Ours are the
same or stricter everywhere; nothing on these boards needs to be fine.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import board_info as BI

LIMITS = {
    "min_clearance": 0.15,
    "min_track_width": 0.15,
    "min_via_diameter": 0.6,
    "min_through_hole_diameter": 0.3,
    "min_via_annular_width": 0.13,
    "min_microvia_diameter": 0.3,
    "min_microvia_drill": 0.1,
    "min_hole_clearance": 0.25,
    "min_hole_to_hole": 0.5,
    "min_silk_clearance": 0.0,
    "min_text_height": 0.8,
    "min_text_thickness": 0.15,
    "min_copper_edge_clearance": 0.3,
    "min_connection": 0.15,
    "solder_mask_clearance": 0.0,
    "solder_mask_min_width": 0.0,
}

# name, track, clearance, via dia, via drill
CLASSES = [
    ("Default", 0.25, 0.2, 0.6, 0.3),
    ("Power", 0.5, 0.2, 0.7, 0.35),          # +5V and GND: an H-RTK F9P draws about 250 mA (Holybro)
]
PATTERNS = [("Power", "GND"), ("Power", "+5V")]

DRU = '''(version 1)
# Written by gen/project.py.  Edit that, not this.
# (no silk_clearance rule: KiCad 10 then reports every designator against Fab
#  text and courtyards as a silkscreen overlap; its built-in silk checks stay on)
'''


def write(hw=None):
    hw = hw or BI.HW
    os.makedirs(hw, exist_ok=True)
    path = os.path.join(hw, BI.NAME + ".kicad_pro")
    pro = {}
    if os.path.exists(path):
        try:
            pro = json.load(open(path))
        except Exception:
            pro = {}
    pro["meta"] = {"filename": BI.NAME + ".kicad_pro", "version": 3}
    board = pro.setdefault("board", {})
    ds = board.setdefault("design_settings", {})
    ds.setdefault("defaults", {})
    ds["rules"] = LIMITS
    sev = ds.setdefault("rule_severities", {})
    for k in ("silk_over_copper", "silk_overlap", "silk_edge_clearance", "text_height", "text_thickness",
              "copper_edge_clearance", "holes_co_located", "solder_mask_bridge", "courtyards_overlap",
              "duplicate_footprints", "missing_footprint", "extra_footprint", "unresolved_variable",
              "net_conflict", "invalid_outline", "malformed_outline", "through_hole_pad_without_hole",
              "lib_footprint_mismatch"):
        sev[k] = "error"
    for k in ("lib_footprint_issues", "footprint_symbol_mismatch", "footprint_type_mismatch", "padstack"):
        sev[k] = "ignore"
    sev["isolated_copper"] = "warning"
    ds["drc_exclusions"] = []
    net = pro.setdefault("net_settings", {})
    net["classes"] = [{"name": n, "track_width": tw, "clearance": cl, "via_diameter": vd, "via_drill": vdr,
                       "diff_pair_width": tw, "diff_pair_gap": cl, "diff_pair_via_gap": cl, "bus_width": 12,
                       "wire_width": 6, "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1,
                       "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)",
                       "priority": 2147483647 if n == "Default" else 0, "tuning_profile": ""}
                      for n, tw, cl, vd, vdr in CLASSES]
    net["netclass_patterns"] = [{"netclass": c, "pattern": p} for c, p in PATTERNS]
    net.setdefault("meta", {"version": 4})
    sch = pro.setdefault("schematic", {})
    sch.setdefault("meta", {"version": 1})
    erc = sch.setdefault("erc", {})
    erc.setdefault("rule_severities", {})
    pro["libraries"] = {"pinned_footprint_libs": [], "pinned_symbol_libs": []}
    pro["pcbnew"] = {"last_paths": {}, "page_layout_descr_file": ""}
    pro.setdefault("sheets", [])
    pro["text_variables"] = {"REV": BI.REV, "DATE": BI.DATE, "URL": BI.URL}
    with open(path, "w") as f:
        json.dump(pro, f, indent=2, sort_keys=True)
        f.write("\n")
    with open(os.path.join(hw, BI.NAME + ".kicad_dru"), "w") as f:
        f.write(DRU)
    # both boards read the project's own library, by a path relative to the project
    with open(os.path.join(hw, "sym-lib-table"), "w") as f:
        f.write('(sym_lib_table\n  (version 7)\n  (lib (name "%s")(type "KiCad")(uri "${KIPRJMOD}/../lib/%s.kicad_sym")'
                '(options "")(descr "gps-gh-adapters: every symbol the boards use"))\n)\n' % (BI.LIB, BI.LIB))
    with open(os.path.join(hw, "fp-lib-table"), "w") as f:
        f.write('(fp_lib_table\n  (version 7)\n  (lib (name "%s")(type "KiCad")(uri "${KIPRJMOD}/../lib/%s.pretty")'
                '(options "")(descr "gps-gh-adapters: every footprint the boards use"))\n)\n' % (BI.LIB, BI.LIB))
    return path


if __name__ == "__main__":
    print(os.path.relpath(write(), ROOT))
