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
         "Limits. 5 V passes straight through, at whatever the GPS draws (a Holybro H-RTK F9P: about 250 mA; a GH "
         "contact is rated 1 A). Signals are 3.3 V logic; the Cube's UART takes 3.3-5 V. This board "
         "adds about 1 uA, the XC6206's own, plus the 3.3 V it hands the GPS.", cols=46)
    return [J1, J2]


# ---------------------------------------------------------------------------
def draw():
    global S
    S = kisch.Sch(BI.NAME, BI.NAME + ".kicad_sch", paper="A3" if BI.ANY else "A4",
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
    """GPS ANY-TO-ANY: three ports on the GPS's side (left), three on the flight
    controller's (right), every signal on one vertical line between them that drops into
    the debugging header; the 3.3 V for the 10-pin ports' pin 8; four lamps."""
    BUS = ["5V", "TX", "RX", "SCL", "SDA", "SW", "LED", "3V3", "BZ"]     # GND by symbols
    X0, PITCH = 139.7, 12.7
    xbus = {sig: X0 + i * PITCH for i, sig in enumerate(BUS)}
    XL, XR = 63.5, 330.2
    YS = {"10": 63.5, "8": 119.38, "6": 167.64}
    refs_l = {"10": "J1", "8": "J2", "6": "J3"}
    refs_r = {"10": "J4", "8": "J5", "6": "J6"}
    top = {}                       # the topmost point of each bus line
    taps = {sig: [] for sig in BUS}
    conns = []
    for key in ("10", "8", "6"):
        for side, X, refs in (("l", XL, refs_l), ("r", XR, refs_r)):
            Jx = connector(key, refs[key], X, YS[key], gps_side=(side == "l"))
            conns.append(Jx)
            pins = dict((sig, n) for n, sig in PO.pins_of(key))
            for sig, n in pins.items():
                a = Jx.pin(str(n))
                if sig == "GND":
                    continue
                xb = xbus[sig]
                W(a, (xb, a[1]))
                taps[sig].append(a[1])
            # ground pin and mounting pads, joined and to ground
            g = Jx.pin(str(pins["GND"]))
            mp = Jx.pin("MP")
            dx = 2.54 if side == "l" else -2.54
            W(g, (g[0] + dx, g[1]))
            W(mp, (mp[0] + dx, mp[1]))
            W((g[0] + dx, g[1]), (g[0] + dx, mp[1] + 2.54))
            J(g[0] + dx, mp[1])
            gnd(g[0] + dx, mp[1] + 2.54)
    # the debugging header under the bus, its signal pins under the lines
    JX = X0 + 4.5 * PITCH
    JY = 233.68
    J7 = part("HDR2X10", "J7", JX, JY, ref_at=(JX - 65.0, JY - 0.8), val_at=(JX - 65.0, JY + 0.8), justify="right")
    for i, sig in enumerate(BUS):
        p = J7.pin(str(2 * i + 2))
        assert abs(p[0] - xbus[sig]) < 0.01, (sig, p)
        ys = sorted(taps[sig])
        W((xbus[sig], ys[0]), p)
        for y in ys[1:]:
            J(xbus[sig], y)
    # its ground pins: the bottom row, and pin 20 round the end
    gpins = [J7.pin(str(2 * i + 1)) for i in range(10)]
    yb = gpins[0][1] + 2.54
    for q in gpins:
        W(q, (q[0], yb))
    p19 = J7.pin("20")
    xr = p19[0] + 10.16
    W((gpins[0][0] - 10.16, yb), (xr, yb))
    for q in gpins:
        J(q[0], yb)
    W(p19, (p19[0], p19[1] - 3.81), (xr, p19[1] - 3.81), (xr, yb))
    gnd(gpins[0][0] - 5.08, yb)
    J(gpins[0][0] - 5.08, yb)
    pwr_flag(gpins[0][0] - 10.16, yb)
    # +5V names the 5V line at its top; every other line carries its net's name in the gap
    # between the 10 and 8-pin ports, written along the line
    S.power("+5V", xbus["5V"], min(taps["5V"]))
    for sig in BUS[1:]:
        S.label(xbus[sig], 99.06, PO.net(sig), rot=90, size=1.0)

    # ---- the 3.3 V for pin 8, at the bottom right: its output loops under it to the 3V3 line ----
    yl = 193.04
    k, u = ldo(xbus["BZ"] + 33.02, yl)
    ylow = yl + 15.24
    assert ylow < J7.pin("15")[1] - 2.0, "the 3V3 loop must meet the line above J7's pin"
    xk = k[0] + 5.08
    W(k, (xk, k[1]), (xk, ylow), (xbus["3V3"], ylow))
    J(xbus["3V3"], ylow)
    # the 3V3 lamp hangs from the loop, through 1 k
    xl3 = xk
    t, b = vpart("R1K", "R2", xl3 + 7.62, ylow + 3.81, ref_at=(xl3 + 9.5, ylow + 3.5), val_at=(xl3 + 9.5, ylow + 4.1))
    W((xk, ylow), (xl3 + 7.62, ylow))
    J(xk, ylow)
    d3 = part("LED_Y", "D3", xl3 + 7.62, b[1] + 6.35, rot=90, value="3V3 yellow",
              ref_at=(xl3 + 10.1, b[1] + 6.0), val_at=(xl3 + 10.1, b[1] + 6.6))
    W(b, d3.pin("2"))
    gnd(*d3.pin("1"))

    # ---- the TX and RX lamps: 1 k and a yellow LED from VDD_3V3 into the line, lit while
    # the line is low (a UART idles high) ----
    # (RX's lamp on the left, its wire under TX's, so the two never cross)
    for sig, rref, dref, xl, drop in (("TX", "R3", "D4", 119.38, 2.54), ("RX", "R4", "D5", 101.6, 5.08)):
        yt0 = 193.04
        S.power("VDD_3V3", xl, yt0)
        t, b = vpart("R1K", rref, xl, yt0 + 3.81)
        W((xl, yt0), t)
        d = part("LED_Y", dref, xl, b[1] + 6.35, rot=90, value="%s yellow" % sig,
                 ref_at=(xl + 2.5, b[1] + 6.0), val_at=(xl + 2.5, b[1] + 6.6))
        W(b, d.pin("2"))
        kx = d.pin("1")
        assert kx[1] > b[1], "the LED's cathode should be at the bottom"
        W(kx, (kx[0], kx[1] + drop), (xbus[sig], kx[1] + drop))
        J(xbus[sig], kx[1] + drop)
    # VDD_3V3 is driven through D1 or by a 10-pin flight controller
    W((101.6, 193.04), (96.52, 193.04))
    pwr_flag(96.52, 193.04)
    # the 5 V lamp
    x5l, y5l = 30.48, 198.12
    S.power("+5V", x5l, y5l)
    t, b = vpart("R2K2", "R1", x5l, y5l + 3.81)
    W((x5l, y5l), t)
    W((x5l, y5l), (x5l + 5.08, y5l))
    pwr_flag(x5l + 5.08, y5l)                  # the connectors drive +5V
    d2 = part("LED_G", "D2", x5l, b[1] + 6.35, rot=90, value="5V green",
              ref_at=(x5l + 2.5, b[1] + 6.0), val_at=(x5l + 2.5, b[1] + 6.6))
    W(b, d2.pin("2"))
    gnd(*d2.pin("1"))
    # mounting holes
    for i, x in enumerate((365.76, 375.92, 386.08, 396.24)):
        part("HOLE", "H%d" % (i + 1), x, 33.02, ref_at=(x - 1.8, 29.5), val_at=(x - 1.8, 37.5))

    # ---- notes ----
    note(17.78, 25.4,
         "Any GPS port to any GPS port, for the bench: three JST-GH ports on the GPS's side, three on the "
         "flight controller's, all wired alike, so a GPS on any one of them reaches a flight controller on "
         "any other (and two of a size make a tap you can probe). The headers on the left are labelled "
         "for the GPS and those on the right for the flight controller, only to say which way to think: "
         "electrically the six are one. Every signal also comes out on J7, over a ground, for a logic "
         "analyser or a 3.3 V USB-serial cable.", cols=120, size=1.27)
    note(355.6, 40.64, "H1-H4: M3 holes at the corners, for standoffs on the bench.", cols=24)
    note(246.38, 83.82,
         "One line per signal, in Pixhawk DS-009 order. Each port's pin joins the line of its signal: "
         "pins 1-5 on all six ports, SAFETY SW and LED on the 10 and 8-pin ports, VDD_3V3 and BUZZER- on "
         "the 10-pin ports; every port's ground and mounting pads to ground. TX and RX are named as the "
         "flight controller sees them.", cols=52)
    note(246.38, 137.16,
         "VDD_3V3 for a 10-pin GPS's safety button, its LED and its LED-driver chip, made here when no "
         "10-pin flight controller supplies it. Through the B5819W it gives about 3.05 V, so a 10-pin "
         "FC's own 3.3 V wins and the XC6206 never drives it.", cols=52, color=WHY)
    note(17.78, 236.22,
         "Lamps. 5V (green): the flight controller powers the ports. 3V3: pin 8 has 3.3 V. TX, RX "
         "(yellow): lit while the line is low, so they flicker as bytes pass (a UART idles high). "
         "Each draws about 1 mA from the line's driver while the line is low, nothing while it is high: "
         "no load a push-pull UART output notices (u-blox and STM32 pins sink several mA at 0.4 V).",
         cols=60)
    note(144.78, 256.54,
         "J7: even pins carry the signals, each over a ground pin. A 3.3 V USB-serial cable can play the "
         "flight controller: its TX to FC TX (pin 4), its RX to FC RX (pin 6), ground to any odd pin; "
         "unplug the real flight controller first. Its 5 V on pin 2 can power the GPS.", cols=66)
    return conns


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
