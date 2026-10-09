#!/usr/bin/env python3
"""Make everything, for both boards: library, schematics, boards, checks, releases,
documents, renders.  Each step stops the build if its check fails.

Two boards come out of one pipeline (gen/board_info.py): HOLYBRO 10 TO CUBE 8
(GPS_10to8, the everyday adapter) and GPS ANY-TO-ANY (GPS_AnyToAny, the debugging hub).
The library and docs/PINOUTS.md are shared; the other steps run once for each board.

    python3 build.py              everything, both boards
    python3 build.py board        from one step on (library, schematic, board, release, docs)
    python3 build.py --only board just that step
    python3 build.py --cube ...   only the 10-to-8 board's steps (--any: only the hub's)
    python3 build.py --clean      remove what the build makes and git does not keep (build/)

The steps and the scripts they run:
    library    gen/library.py                hardware/lib: symbols, footprints, 3D models
    schematic  gen/project.py, gen/schematic.py, tools/sch_check.py (ERC, netlist),
               tools/check_pinout.py (every port pin against gen/pinout.py)
    board      gen/board.py, tools/pcb_check.py (DRC at every severity, with parity)
    release    mfg/make_release.py           mfg/release/<board>/: what to upload to JLCPCB
               mfg/upload_check.py           reads that folder back: UPLOAD_CHECK.txt
    docs       tools/make_docs.py, tools/render_3d.py   docs/: pinouts, schematics, renders

Needs KiCad 10 (tools/kienv.py finds it), Inkscape (for the PNGs), and network access to
JLCPCB's parts API and EasyEDA (answers are cached in tools/jlc_cache.json and
mfg/jlc_footprint_cache.json).  Everything a reviewer or the fab needs (hardware/,
mfg/release/, docs/) is committed, so nothing has to be built to look at the design or
to order it.  GPS_ADAPTER_DATE fixes the date printed on the boards (default: today).
"""
import os, shutil, subprocess, sys, time
ROOT = os.path.dirname(os.path.abspath(__file__))
BOARDS = ["cube", "any"]                 # narrowed by --cube / --any


def run(*cmd, board=None):
    env = dict(os.environ)
    if board:
        env["GPS_ADAPTER_BOARD"] = board
    print("  $ %s%s" % ("GPS_ADAPTER_BOARD=%s " % board if board else "", " ".join(cmd)), flush=True)
    r = subprocess.run(cmd, cwd=ROOT, env=env)
    if r.returncode:
        sys.exit("FAILED (%d): %s" % (r.returncode, " ".join(cmd)))


def py(script, *args, board=None):
    run(sys.executable, os.path.join(ROOT, script), *args, board=board)


def each(*scripts):
    def go():
        for b in BOARDS:
            for sc in scripts:
                py(*sc.split(), board=b)
    return go


STEPS = [
    ("library", lambda: py("gen/library.py")),
    ("schematic", each("gen/project.py", "gen/schematic.py", "tools/sch_check.py", "tools/check_pinout.py")),
    ("board", each("gen/board.py", "tools/pcb_check.py")),
    ("release", each("mfg/make_release.py", "mfg/upload_check.py")),
    ("docs", lambda: (py("tools/make_docs.py", "--pinouts"), each("tools/make_docs.py", "tools/render_3d.py")())),
]


def main(argv):
    global BOARDS
    if "--cube" in argv or "--any" in argv:
        BOARDS = [b for b in ("cube", "any") if "--" + b in argv]
    if "--clean" in argv:
        shutil.rmtree(os.path.join(ROOT, "build"), ignore_errors=True)
        print("clean: removed build/")
        return 0
    names = [n for n, _ in STEPS]
    args = [a for a in argv if not a.startswith("--")]
    start = names.index(args[0]) if args else 0
    todo = STEPS[start:start + 1] if "--only" in argv else STEPS[start:]
    t0 = time.time()
    for name, fn in todo:
        print("== %s" % name, flush=True)
        fn()
    print("built in %.0f s: %s (%s)" % (time.time() - t0, ", ".join(n for n, _ in todo), ", ".join(BOARDS)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
