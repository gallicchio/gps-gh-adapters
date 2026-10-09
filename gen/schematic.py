#!/usr/bin/env python3
"""Draw the selected board's schematic (gen/board_info.py), one sheet, in the Art of
Electronics style: the GPS's connectors on the left, the flight controller's on the
right, each signal on its own straight line between them, notes at the nodes.

    python3 gen/schematic.py        writes hardware/<board>/<board>.kicad_sch

Every pin and net comes from gen/pinout.py, and every part from gen/parts.py.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)
import kisch
from parts import PARTS, LIB
import board_info as BI
import pinout as PO

G = 2.54
S = None
NOTE = (255, 255, 194)
WHY = (225, 240, 255)


# ---------------------------------------------------------------------------
def part(key, ref, x, y, rot=0, unit=1, value=None, mirror=None, text="auto", fsize=1.27, **kw):
    """Place PARTS[key] as `ref`.  text: "auto" (reference above, value below),
    "right" (both to the right of a vertical part), "hide"."""
    p = dict(PARTS[key])
    fields = {"MPN": p["mpn"]} if p["mpn"] else {}
    value = p["value"] if value is None else value
    if text == "right":
        dx = 2.8 if p["sym"].endswith(":C") else 1.9
        kw.setdefault("ref_at", (x + dx, y - 0.3))
        kw.setdefault("val_at", (x + dx, y + 0.3))
    if text == "hide":
        kw["hide_ref"] = kw["hide_value"] = True
    return S.sym(p["sym"], x, y, rot=rot, ref=ref, value=value, footprint=p["fp"], unit=unit, mirror=mirror,
                 lcsc=p["lcsc"], fields=fields, fsize=fsize, **kw)


def _pins(pl):
    _, pins = kisch.SYMS.get(pl.lib_id)
    return [pl.pin(p["num"]) for p in pins if p["unit"] in (0, pl.unit)]


def hpart(key, ref, xc, y, **kw):
    """A two-pin part lying on a horizontal line; returns (left, right)."""
    pl = part(key, ref, xc, y, rot=90, **kw)
    a, b = sorted(_pins(pl), key=lambda q: q[0])
    return a, b


def vpart(key, ref, x, yc, **kw):
    """A two-pin part standing on a vertical line; returns (top, bottom)."""
    kw.setdefault("text", "right")
    pl = part(key, ref, x, yc, **kw)
    a, b = sorted(_pins(pl), key=lambda q: q[1])
    return a, b


def W(*pts):
    S.wires(*pts)


def J(x, y):
    S.junction(x, y)


def gnd(x, y):
    return S.power("GND", x, y)


_flags = iter("#FLG%02d" % i for i in range(1, 50))


def pwr_flag(x, y):
    """KiCad's PWR_FLAG where a rail arrives from outside the sheet (a connector)."""
    return S.sym(LIB + ":PWR_FLAG", x, y, ref=next(_flags), value="PWR_FLAG", footprint="",
                 in_bom=False, on_board=False, hide_ref=True, hide_value=True)


def note(x, y, text, cols=44, size=1.0, color=NOTE):
    return S.note(x, y, text, size=size, cols=cols, color=color)


def connector(key, ref, x, y, gps_side):
    """One GPS connector.  On the GPS's side (left of the sheet) it is mirrored so
    its pins face right, toward the wiring."""
    c = PO.CONNECTORS[key]
    p = PARTS[c["part"]]
    nm = len(c["pins"])
    hh = (nm + 2) * G / 2.0 + G / 2.0
    return part(c["part"], ref, x, y, mirror="y" if gps_side else None, value=c["title"],
                ref_at=(x - 11.43, y - hh - 1.0), val_at=(x - 11.43, y + hh + 1.5))


def mp_to_ground(J1, dx):
    """The mounting pads (MP) to ground: they hold the header down, and copper with no
    net would be an island (CLAUDE_PCB.md section 5)."""
    x, y = J1.pin("MP")
    W((x, y), (x + dx, y))
    W((x + dx, y), (x + dx, y + 2.54))
    gnd(x + dx, y + 2.54)


# ---------------------------------------------------------------------------
def ldo(x, y, ref_u="U1", ref_d="D1", refs_c=("C1", "C2")):
    """The 3.3 V for pin 8 of the 10-pin port: XC6206 from +5V, then a Schottky.
    (x, y) is the regulator's input pin.  Returns the Schottky's cathode (VDD_3V3)."""
    cin, cout = refs_c
    xu = x + 7.62
    u = part("LDO", ref_u, xu, y, ref_at=(xu - 5.08, y - 3.4), val_at=(xu + 1.6, y + 6.6))
    vi, vo, g = u.pin("3"), u.pin("2"), u.pin("1")
    # +5V from the top, its capacitor hanging from the node
    W((x - 7.62, y), vi)
    S.power("+5V", x - 7.62, y)
    t, b = vpart("C1U", cin, x - 2.54, y + 3.81, ref_at=(x - 9.4, y + 3.5), val_at=(x - 9.4, y + 4.1))
    J(x - 2.54, y)
    gnd(*b)
    gnd(*g)
    # the output, its capacitor, the diode
    xo = vo[0] + 7.62
    W(vo, (xo, y))
    t, b = vpart("C1U", cout, xo, y + 3.81)
    gnd(*b)
    J(xo, y)
    S.power("+3V3_LDO", xo, y)
    xd = xo + 12.7
    d = part("SCHOTTKY", ref_d, xd, y, rot=180, ref_at=(xd, y - 2.2), val_at=(xd, y + 2.6), justify="center")
    W((xo, y), d.pin("2"))
    return d.pin("1"), u


def cube():
    """HOLYBRO 10 TO CUBE 8."""
    Y1 = 74.93                    # J1's centre; its pin 1 sits at Y1 - 12.7
    X1, X2 = 63.5, 228.6
    J1 = connector("10", "J1", X1, Y1, gps_side=True)
    J2 = connector("8", "J2", X2, Y1 - 2.54, gps_side=False)
    pins10 = dict((s, n) for n, s in PO.pins_of("10"))
    pins8 = dict((s, n) for n, s in PO.pins_of("8"))
    # the signals both ports carry, straight across, each named on its wire
    for sig in ["5V", "TX", "RX", "SCL", "SDA", "SW", "LED"]:
        a, b = J1.pin(str(pins10[sig])), J2.pin(str(pins8[sig]))
        assert abs(a[1] - b[1]) < 0.01, sig
        if sig == "5V":
            xf = a[0] + 12.7
            W(a, (xf, a[1]))
            W((xf, a[1]), b)
            J(xf, a[1])
            S.power("+5V", xf, a[1])
            J(xf + 5.08, a[1])
            pwr_flag(xf + 5.08, a[1])
        else:
            W(a, b)
            S.label(a[0] + 22.86, a[1], PO.net(sig), size=1.0)
    # J2's ground and J1's
    g8 = J2.pin(str(pins8["GND"]))
    W(g8, (g8[0] - 5.08, g8[1]))
    W((g8[0] - 5.08, g8[1]), (g8[0] - 5.08, g8[1] + 2.54))
    gnd(g8[0] - 5.08, g8[1] + 2.54)
    mp_to_ground(J2, -5.08)
    g10 = J1.pin(str(pins10["GND"]))
    xg = g10[0] + 2.54
    W(g10, (xg, g10[1]))
    mp = J1.pin("MP")
    W(mp, (xg, mp[1]))
    W((xg, g10[1]), (xg, mp[1]))
    W((xg, mp[1]), (xg, mp[1] + 2.54))
    J(xg, mp[1])
    gnd(xg, mp[1] + 2.54)
    gx = xg + 7.62
    W((xg, mp[1] + 2.54), (gx, mp[1] + 2.54))
    pwr_flag(gx, mp[1] + 2.54)
    # BUZZER-: nowhere to go
    S.nc(*J1.pin(str(pins10["BZ"])))
    # pin 8, VDD_3V3, from the regulator below J1
    p8 = J1.pin(str(pins10["3V3"]))
    k, u = ldo(X1 - 30.48, 121.92)
    xv = p8[0] + 12.7
    W(p8, (xv, p8[1]))
    W((xv, p8[1]), (xv, k[1]))
    W(k, (xv, k[1]))
    S.label(p8[0] + 1.27, p8[1], "VDD_3V3", size=1.0)

    # ---- notes ----------------------------------------------------------------
    note(17.78, 25.4,
         "A Holybro GPS (10-pin JST-GH: M8N, M9N, M10, H-RTK F9P) on a Cube flight controller's "
         "GPS1 (8-pin JST-GH). Plug the GPS's own cable into J1; join J2 to the Cube's GPS1 with an "
         "8-pin GH cable wired pin 1 to pin 1, as GH cables come. It works backwards too: an 8-pin "
         "GPS on J2, J1 to a Pixhawk's 10-pin GPS1.", cols=96, size=1.27)
    note(101.6, 38.1,
         "Pins 1 to 7 carry the same signal on both ports (Pixhawk DS-009; Cube carrier REV C, P107): "
         "they join straight across. No crossover. TX and RX are named as the flight controller sees "
         "them: pin 2 is the FC's TX, which the GPS receives. Holybro's tables name the same two wires "
         "from the GPS's side (pin 2 'RX in', pin 3 'TX out').", cols=50)
    note(104.14, 86.36,
         "BUZZER- (J1 pin 9): the Cube's 8-pin GPS1 has no buzzer line, so the GPS's buzzer stays "
         "quiet. Its other end is on 5 V inside the GPS; left open, it draws nothing.", cols=50)
    note(17.78, 137.16,
         "Why a regulator on a passive adapter: a Holybro GPS powers its safety button and the button's "
         "LED from pin 8, VDD_3V3, which a 10-pin flight controller supplies. The Cube's GPS1 has no "
         "3.3 V pin. The Cube's SAFETY input has a 1.5 k pull-down and reads the button as pressed "
         "when the GPS pulls it up to 3.3 V; its LED pin sinks through 68 R. So J1 gets 3.3 V from here "
         "and the Holybro button and LED work on a Cube. The B5819W keeps the XC6206 from driving a "
         "10-pin FC's own 3.3 V when the board is used backwards: about 3.05 V here, 3.3 V there. "
         "Load: the button's 2.2 mA into the 1.5 k, the LED's few mA.", cols=58, color=WHY)
    note(160.02, 101.6,
         "Limits. 5 V passes straight through, at whatever the GPS draws (an F9P: about 150 mA; a GH "
         "contact is rated 1 A). Signals are 3.3 V logic; the Cube's UART takes 3.3-5 V. This board "
         "adds about 1 uA, the XC6206's own, plus the 3.3 V it hands the GPS.", cols=46)
    return [J1, J2]


# ---------------------------------------------------------------------------
def draw():
    global S
    S = kisch.Sch(BI.NAME, BI.NAME + ".kicad_sch", paper="A4",
                  title="%s: %s" % (BI.TITLE, BI.SUBTITLE), rev=BI.REV, date=BI.DATE,
                  company=BI.AUTHORS + "  --  https://" + BI.URL,
                  comments=["Made by gen/schematic.py from gen/pinout.py and gen/parts.py: edit those",
                            "Hardware CERN-OHL-P-2.0, software MIT (LICENSE)",
                            "Pin tables and their sources: research/PINOUT_EVIDENCE.md"])
    kisch.SYMS.load_library(os.path.join(BI.LIBDIR, LIB + ".kicad_sym"), LIB)
    S.text(17.78, 19.05, "%s: %s" % (BI.TITLE, BI.SUBTITLE), size=3.0, bold=True)
    (any_to_any if BI.ANY else cube)()
    return S


def any_to_any():
    raise SystemExit("not yet drawn")


def main():
    os.makedirs(BI.HW, exist_ok=True)
    s = draw()
    touches = s.touches()
    nets = s.nets()
    over = s.overlaps()                  # before save(), which rewrites the wire list
    out = s.save(BI.HW)
    print("schematic: %d accidental touches, %d net problems, %d overlaps -> %s"
          % (len(touches), len(nets), len(over), os.path.relpath(out, ROOT)))
    for m in (touches + nets + over)[:60]:
        print("   ", m)
    return 1 if touches or nets or over else 0


if __name__ == "__main__":
    sys.exit(main())
