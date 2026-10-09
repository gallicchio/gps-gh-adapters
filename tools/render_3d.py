#!/usr/bin/env python3
"""3D renders of the selected board (KiCad's own raytracer, `kicad-cli pcb render`), from
several sides, into docs/images/: what the board looks like, and a check that every part
has a model and every connector faces out (CLAUDE_PCB.md section 7).

    python3 tools/render_3d.py          (GPS_ADAPTER_BOARD selects the board)
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "gen"))
import kienv
import board_info as BI

VIEWS = [
    ("3d_top", ["--side", "top"]),
    ("3d_bottom", ["--side", "bottom"]),
    ("3d_iso", ["--side", "top", "--rotate", "-40,0,-30", "--perspective", "--zoom", "0.85"]),
    ("3d_edge_left", ["--side", "left", "--zoom", "1.6"]),
]


def main():
    os.makedirs(BI.IMAGES, exist_ok=True)
    out = []
    for name, args in VIEWS:
        p = os.path.join(BI.IMAGES, BI.IMAGE_PREFIX + name + ".png")
        kienv.run_cli(["pcb", "render", "-o", p, "--width", "1600", "--height", "1200", "--quality", "high",
                       "--background", "opaque"] + args + [BI.PCB])
        out.append(os.path.relpath(p, ROOT))
    print("renders: " + ", ".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
