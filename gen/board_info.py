"""Which board this run builds, and every path that differs between the boards.

Two boards come out of one pipeline (CLAUDE_PCB.md section 2, "a second board from
the same pipeline"): one environment variable selects the board, and this module
holds every name and path that differs, so the two never overwrite each other.

    GPS_ADAPTER_BOARD=any     GPS ANY-TO-ANY: 10, 8 and 6-pin headers on each side,
                              a logic-analyser header, activity LEDs (the debugging board)
    GPS_ADAPTER_BOARD=cube    HOLYBRO 10 TO CUBE 8: one 10-pin header, one 8-pin
                              header (the everyday board)

The revision lives here and nowhere else; the date is the day the build ran
(gen/project.py writes both into the project's text variables, and the silkscreen
reads them from there).
"""
import datetime, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

REV = "A"
URL = "github.com/gallicchio/gps-gh-adapters"
AUTHORS = "by Jason Gallicchio and Claude"
DATE = os.environ.get("GPS_ADAPTER_DATE") or datetime.date.today().isoformat()

BOARDS = {
    "any": dict(name="GPS_AnyToAny", title="GPS ANY-TO-ANY",
                subtitle="JST-GH GPS port adapter and debugger"),
    "cube": dict(name="GPS_10to8", title="HOLYBRO 10 TO CUBE 8",
                 subtitle="JST-GH GPS port adapter"),
}
ORDER = ["cube", "any"]          # the build makes them in this order

KEY = os.environ.get("GPS_ADAPTER_BOARD", "cube")
if KEY not in BOARDS:
    raise SystemExit("GPS_ADAPTER_BOARD=%s: expected one of %s" % (KEY, ", ".join(sorted(BOARDS))))
B = BOARDS[KEY]
NAME = B["name"]
TITLE = B["title"]
SUBTITLE = B["subtitle"]
ANY = KEY == "any"

HW = os.path.join(ROOT, "hardware", NAME)          # the KiCad project of this board
LIBDIR = os.path.join(ROOT, "hardware", "lib")     # shared by both boards
LIB = "GPSAdapters"
SCH = os.path.join(HW, NAME + ".kicad_sch")
PCB = os.path.join(HW, NAME + ".kicad_pcb")
PRO = os.path.join(HW, NAME + ".kicad_pro")
CHECKS = os.path.join(HW, "checks")
NETLIST = os.path.join(CHECKS, "netlist.net")
RELEASE = os.path.join(ROOT, "mfg", "release", NAME)
IMAGES = os.path.join(ROOT, "docs", "images")
IMAGE_PREFIX = NAME + "_"
SCRATCH = os.path.join(ROOT, "build", NAME)
