#!/usr/bin/env python3
"""Make the selected board's .kicad_pcb (gen/board_info.py) from its netlist: outline,
placement, every track and via planned from the pads' own positions (no autorouter),
ground pours, fiducials, layer markers and the silkscreen.

    python3 gen/board.py              place, route, pour, silk, save
    python3 gen/board.py --place      placement only

Runs inside KiCad's own Python (it relaunches itself there through tools/kienv.py), so
pcbnew does every rotation and pad transform: no coordinate convention of ours can
disagree with KiCad's.  Board coordinates here are millimetres from the board's
top-left corner, x right, y down; ORIGIN puts that corner on KiCad's page.

Why every track is planned (CLAUDE_PCB.md section 5, "Plan the copper"): these boards
have a handful of nets, and the one thing a router could get wrong -- the order
reversal between two side-entry headers on the same side of a board -- is better laid
out once by hand: every net leaves its GPS-side pin on the top layer, drops through a
via in its own column, runs down or up on the bottom layer to the row of its pin on
the other header, and comes back up beside it.  Two headers on one side of a board
always meet each other's pins in reverse order, so each shared net crosses every
other; the columns make all of those crossings at once, with two vias a net.
"""
import json, math, os, sys, zlib
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)

if "--inside" not in sys.argv:
    import subprocess, kienv
    r = subprocess.run(kienv.python() + [os.path.abspath(__file__), "--inside"] + sys.argv[1:],
                       cwd=ROOT, text=True, capture_output=True, env=dict(os.environ, PYTHONHASHSEED="0"))
    sys.stdout.write("\n".join(l for l in r.stdout.splitlines() if "Font '" not in l) + ("\n" if r.stdout else ""))
    sys.stderr.write("\n".join(l for l in r.stderr.splitlines() if "Font '" not in l))
    sys.exit(r.returncode)

import pcbnew
from sexp import parse, kids, kid, val
import board_info as BI
import pinout as PO
from parts import PARTS
import silk as SK

ORIGIN = (100.0, 80.0)
SIG_W = 0.2               # signal tracks: everything is slow (UART, I2C, a switch)
PWR_W = 0.5               # +5V and ground: an H-RTK F9P draws about 250 mA (Holybro); 0.5 mm carries over 1 A
VIA = (0.6, 0.3)          # pad, drill: JLCPCB's standard via, no extra cost


def mm(v):
    return pcbnew.FromMM(float(v))


def P(x, y):
    return pcbnew.VECTOR2I(mm(ORIGIN[0] + x), mm(ORIGIN[1] + y))


def B(v):
    return (pcbnew.ToMM(v.x) - ORIGIN[0], pcbnew.ToMM(v.y) - ORIGIN[1])


# ---------------------------------------------------------------------------
def read_netlist(path):
    doc = parse(open(path, encoding="utf-8").read())[0]
    comps = {}
    for c in kids(kid(doc, "components"), "comp"):
        ref = val(kid(c, "ref"))
        fields = {}
        fl = kid(c, "fields")
        for f in kids(fl, "field") if fl else []:
            if len(f) > 2:
                fields[val(kid(f, "name"))] = val(f, 2)
        comps[ref] = dict(value=val(kid(c, "value")), footprint=val(kid(c, "footprint")), fields=fields)
    nets = {}
    for n in kids(kid(doc, "nets"), "net"):
        nets[val(kid(n, "name"))] = [(val(kid(x, "ref")), val(kid(x, "pin"))) for x in kids(n, "node")]
    return comps, nets


SEEDS = set()


def seed(what):
    """Restart KiCad's UUID generator from a seed named for what comes next, so each
    part's UUIDs depend on that part alone and an unchanged design rebuilds byte for
    byte (CLAUDE_PCB.md section 11)."""
    n = zlib.crc32(("gps-gh-adapters:" + BI.NAME + ":" + what).encode()) or 1
    assert n not in SEEDS, "two seeds collide: %s" % what
    SEEDS.add(n)
    pcbnew.KIID.SeedGenerator(n)


class Board:
    """The board being made: footprints, nets, copper, and the obstacles the silkscreen
    must avoid."""

    def __init__(self, W, H, r=1.0):
        self.W, self.H, self.r = W, H, r
        self.b = pcbnew.CreateEmptyBoard()
        self.fps, self.net = {}, {}
        self.n_tracks = self.n_vias = 0
        self.setup()
        self.outline()

    # ---- the board itself -------------------------------------------------------
    def setup(self):
        b = self.b
        b.SetCopperLayerCount(2)
        ds = b.GetDesignSettings()
        ds.SetBoardThickness(mm(1.6))
        ds.m_MinClearance = mm(0.15)
        ds.m_HoleClearance = mm(0.25)
        ds.m_HoleToHoleMin = mm(0.5)
        ds.m_CopperEdgeClearance = mm(0.3)
        ds.m_TrackMinWidth = mm(0.15)
        ds.m_ViasMinSize = mm(0.6)
        ds.m_MinThroughDrill = mm(0.3)
        # the drill/place origin at the bottom-left corner: Gerbers, drill and the
        # placement file all measure from it, x right and y up
        ds.SetAuxOrigin(P(0, self.H))
        ds.SetGridOrigin(P(0, self.H))

    def outline(self):
        W, H, r = self.W, self.H, self.r
        segs = [((r, 0), (W - r, 0)), ((W, r), (W, H - r)), ((W - r, H), (r, H)), ((0, H - r), (0, r))]
        for a, c in segs:
            s = pcbnew.PCB_SHAPE(self.b)
            s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(P(*a)); s.SetEnd(P(*c))
            s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1))
            self.b.Add(s)
        for cx, cy, a0 in ((r, r, 180), (W - r, r, 270), (W - r, H - r, 0), (r, H - r, 90)):
            s = pcbnew.PCB_SHAPE(self.b)
            s.SetShape(pcbnew.SHAPE_T_ARC)
            s.SetCenter(P(cx, cy))
            s.SetStart(P(cx + r * math.cos(math.radians(a0)), cy + r * math.sin(math.radians(a0))))
            s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T), True)
            s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1))
            self.b.Add(s)

    # ---- parts --------------------------------------------------------------------
    def place(self, comps, nets, PLACE):
        for name in sorted(nets):
            ni = pcbnew.NETINFO_ITEM(self.b, name)
            self.b.Add(ni)
            self.net[name] = ni
        pin_net = {(ref, pin): name for name, nodes in nets.items() for ref, pin in nodes}
        missing = []
        libdir = os.path.join(BI.LIBDIR, BI.LIB + ".pretty")
        for ref, c in sorted(comps.items()):
            if not c["footprint"] or c["footprint"].endswith(":"):
                continue                         # PWR_FLAGs
            seed(ref)
            fp = pcbnew.FootprintLoad(libdir, c["footprint"].split(":", 1)[1])
            if fp is None:
                raise SystemExit("footprint %s not found" % c["footprint"])
            fp.SetReference(ref)
            fp.SetValue(c["value"])
            for k, v in c["fields"].items():
                if k in ("LCSC", "MPN"):
                    fp.SetField(k, v)
                    f = fp.GetField(k)
                    f.SetVisible(False)          # a new field lands visible on the silkscreen
                    f.SetLayer(pcbnew.F_Fab)
            self.b.Add(fp)
            if ref not in PLACE:
                missing.append(ref)
                continue
            x, y, rot = PLACE[ref]
            fp.SetOrientationDegrees(rot)
            fp.SetPosition(P(x, y))
            for pad in fp.Pads():
                n = pin_net.get((ref, pad.GetNumber()))
                if n:
                    pad.SetNet(self.net[n])
            self.fps[ref] = fp
        if missing:
            raise SystemExit("not in the placement table: %s" % " ".join(missing))

    def pad(self, ref, num):
        """A pad's centre, board mm."""
        p = self.fps[ref].FindPadByNumber(str(num))
        if p is None:
            raise KeyError("%s has no pad %s" % (ref, num))
        return B(p.GetPosition())

    def pads(self, ref, num):
        return [B(p.GetPosition()) for p in self.fps[ref].Pads() if p.GetNumber() == str(num)]

    def pad_net(self, ref, num):
        return self.fps[ref].FindPadByNumber(str(num)).GetNetname()

    # ---- copper -------------------------------------------------------------------
    def N(self, net):
        """The board's net for a name from gen/pinout.py: a net named by a local label
        carries the sheet's path ("/TX_FC_TO_GPS"), one named by a power symbol does not."""
        if net in self.net:
            return self.net[net]
        if "/" + net in self.net:
            return self.net["/" + net]
        raise KeyError("no net %s on the board" % net)

    def track(self, net, pts, w=SIG_W, layer=pcbnew.F_Cu):
        for a, c in zip(pts, pts[1:]):
            if abs(a[0] - c[0]) < 1e-6 and abs(a[1] - c[1]) < 1e-6:
                continue
            t = pcbnew.PCB_TRACK(self.b)
            t.SetStart(P(*a)); t.SetEnd(P(*c))
            t.SetWidth(mm(w)); t.SetLayer(layer)
            t.SetNet(self.N(net))
            self.b.Add(t)
            self.n_tracks += 1

    def via(self, net, x, y, d=VIA[0], drill=VIA[1]):
        v = pcbnew.PCB_VIA(self.b)
        v.SetPosition(P(x, y))
        v.SetWidth(mm(d)); v.SetDrill(mm(drill))
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetNet(self.N(net))
        self.b.Add(v)
        self.n_vias += 1

    def zone(self, net, layer, pts, clearance=0.25, min_width=0.25, name=""):
        z = pcbnew.ZONE(self.b)
        z.SetLayer(layer)
        z.SetNet(self.N(net))
        z.SetZoneName(name)
        ol = z.Outline()
        ol.NewOutline()
        for x, y in pts:
            ol.Append(P(x, y))
        z.SetLocalClearance(mm(clearance))
        z.SetMinThickness(mm(min_width))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(mm(0.3))
        z.SetThermalReliefSpokeWidth(mm(0.4))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        self.b.Add(z)
        return z

    def pour_ground(self):
        """Ground on both layers wherever the copper leaves room; then fill, so the saved
        board carries its pours (GPSDO once shipped a board with none)."""
        W, H = self.W, self.H
        whole = [(0, 0), (W, 0), (W, H), (0, H)]
        self.zone("GND", pcbnew.F_Cu, whole, name="GND top")
        self.zone("GND", pcbnew.B_Cu, whole, name="GND bottom")
        self.b.BuildConnectivity()       # without it the filler drops pours it thinks unconnected
        filler = pcbnew.ZONE_FILLER(self.b)
        filler.Fill(self.b.Zones())
        n = sum(z.GetFilledPolysList(z.GetFirstLayer()).OutlineCount() for z in self.b.Zones())
        return n

    # ---- netless graphics: fiducials and layer markers ------------------------------------
    def circle(self, layer, x, y, d):
        s = pcbnew.PCB_SHAPE(self.b)
        s.SetShape(pcbnew.SHAPE_T_CIRCLE)
        s.SetCenter(P(x, y))
        s.SetEnd(P(x + d / 2, y))
        s.SetFilled(True)
        s.SetWidth(0)
        s.SetLayer(layer)
        self.b.Add(s)

    def fiducial(self, x, y):
        """A 1 mm copper dot in a 2 mm mask opening: a netless graphic, not a footprint, so
        it needs no symbol and makes no BOM or CPL row (CLAUDE_PCB.md section 5)."""
        self.circle(pcbnew.F_Cu, x, y, 1.0)
        self.circle(pcbnew.F_Mask, x, y, 2.0)
        self.fids.append((x, y))

    def layer_markers(self, x, y):
        """Each copper layer's number in copper on that layer, at one spot."""
        for layer, txt, mirror in ((pcbnew.F_Cu, "1", False), (pcbnew.B_Cu, "2", True)):
            t = pcbnew.PCB_TEXT(self.b)
            t.SetText(txt)
            t.SetLayer(layer)
            t.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
            t.SetTextThickness(mm(0.15))
            t.SetMirrored(mirror)
            t.SetPosition(P(x, y))
            self.b.Add(t)


# ---------------------------------------------------------------------------
# The geometry of the side-entry GH headers, in KiCad's footprint frame (rotation 0):
# signal pads in a row at y = -1.85 (1.7 mm long), the mating face at y = +2.45, the
# mounting pads from y = 0 to 2.7 (JST) or 3.0 (our JUSHUO footprints).
GH_PAD_BACK = 1.85 + 0.85            # from the footprint origin to the signal pads' far end
GH_MP_FRONT = {"GH10": 2.7, "GH8": 3.0, "GH6": 3.0}
EDGE_GAP = 0.32                      # copper to the routed edge: 0.3 mm, and a hair


def gh_inset(key):
    """How far a header's origin sits inside the board edge it faces."""
    return GH_MP_FRONT[key] + EDGE_GAP


def label_column(S, ref, conn_key, side, x0, rows, bottom=False, h=0.9, w=0.75):
    """Every pin's name beside it, in a column inboard of the header's pads: one text per
    pin, centred on the pin's row (the pins are 1.25 mm apart, so the text is 0.9 mm).
    side: 'left' header on the left edge (labels left-justified at x0), 'right' header
    on the right edge (right-justified at x0)."""
    out = []
    for num, sig in PO.pins_of(conn_key):
        y = rows[num]
        txt = PO.SIGNALS[sig]["silk"]
        r = S.label(txt, x0, y, h=h, w=w, justify="left" if side == "left" else "right", bottom=bottom,
                    what="%s pin %d label" % (ref, num))
        out.append(r)
    return out


# ---------------------------------------------------------------------------
def orient2(bd, ref, x, y, want_pad_net, want_side, rots=(90, 270)):
    """Turn a two-pad part so the pad on net `want_pad_net` is on `want_side`
    ('top', 'bottom', 'left', 'right'); returns the rotation used."""
    fp = bd.fps[ref]
    for rot in rots:
        fp.SetOrientationDegrees(rot)
        fp.SetPosition(P(x, y))
        pads = {p.GetNetname().lstrip("/"): B(p.GetPosition()) for p in fp.Pads()}
        q = pads.get(want_pad_net)
        if q is None:
            raise KeyError("%s has no pad on %s: %s" % (ref, want_pad_net, sorted(pads)))
        other = [v for k, v in pads.items() if k != want_pad_net][0]
        ok = {"top": q[1] < other[1], "bottom": q[1] > other[1], "left": q[0] < other[0],
              "right": q[0] > other[0]}[want_side]
        if ok:
            return rot
    raise SystemExit("no rotation of %s puts %s on the %s" % (ref, want_pad_net, want_side))


def net_pad(bd, ref, net):
    for p in bd.fps[ref].Pads():
        if p.GetNetname().lstrip("/") == net:
            return B(p.GetPosition())
    raise KeyError("%s has no pad on %s" % (ref, net))


def layout_cube(comps, nets):
    """HOLYBRO 10 TO CUBE 8: J1 (10-pin) on the left edge facing out, J2 (8-pin) on the
    right edge facing out, the 3.3 V regulator for J1's pin 8 underneath, and a band at
    the bottom for notes (front) and the QR code and identity (back)."""
    W, H = 28.0, 39.2
    cy1 = 13.6                                # J1's centre
    x1 = gh_inset("GH10")                     # J1 faces left: rotation 270, pin 1 at the top
    x2 = W - gh_inset("GH8")                  # J2 faces right: rotation 90, pin 1 at the bottom
    cy2 = cy1 + 0.625                         # J2's rows fall halfway between J1's
    # six columns, LED's on the left, 5V's on the right; SDA, the middle pin on both
    # headers, crosses on the top layer with a jog and no via
    order = ["LED", "SW", "SCL", "RX", "TX", "5V"]
    col0, pitch = 12.3, 0.95
    cols = {sig: col0 + i * pitch for i, sig in enumerate(order)}
    x_sda = (cols["SW"] + cols["SCL"]) / 2
    x5 = cols["5V"]
    yr = 25.0                                 # the regulator's input row
    yo = yr + 0.95                            # and its output row
    xc1 = x5 + 0.775                          # C1 across the input row, its left pad under the 5V column
    xu = xc1 - 3.575                          # U1, rotation 0: VIN right, VOUT bottom left, GND top left
    xc2 = xu - 2.85
    xd = xc2 - 3.25
    PLACE = {"J1": (x1, cy1, 270), "J2": (x2, cy2, 90),
             "U1": (xu, yr, 0), "C1": (xc1, yr, 0), "C2": (xc2, yo - 0.775, 90), "D1": (xd, yo, 0)}
    bd = Board(W, H)
    bd.fids = []
    bd.place(comps, nets, PLACE)
    orient2(bd, "C1", xc1, yr, "+5V", "left", rots=(0, 180))
    orient2(bd, "C2", xc2, yo - 0.775, "+3V3_LDO", "bottom")

    rows1 = {n: bd.pad("J1", n)[1] for n, _ in PO.pins_of("10")}
    rows2 = {n: bd.pad("J2", n)[1] for n, _ in PO.pins_of("8")}
    p10 = dict((s, n) for n, s in PO.pins_of("10"))
    p8 = dict((s, n) for n, s in PO.pins_of("8"))
    # J1 pin 1 at the top, J2 pin 1 at the bottom: the order reversal the columns undo
    assert rows1[1] < rows1[10] and rows2[1] > rows2[8], (rows1, rows2)
    # every J2 row falls halfway between two J1 rows, so a track along one row clears the
    # vias on the other rows by 0.625 - 0.1 - 0.3 = 0.225 mm
    for a in rows1.values():
        for c in rows2.values():
            assert abs(abs(a - c) % 1.25 - 0.625) < 1e-6, (a, c)

    seed("copper")
    for sig in order:
        net = PO.net(sig)
        w = PWR_W if sig == "5V" else SIG_W
        a, c = bd.pad("J1", p10[sig]), bd.pad("J2", p8[sig])
        x = cols[sig]
        assert abs(a[1] - c[1]) > 1.0, sig        # two vias of one column: hole to hole 0.5 mm
        bd.track(net, [a, (x, a[1])], w)
        bd.via(net, x, a[1])
        bd.track(net, [(x, a[1]), (x, c[1])], w, pcbnew.B_Cu)
        bd.via(net, x, c[1])
        bd.track(net, [(x, c[1]), c], w)
    a, c = bd.pad("J1", p10["SDA"]), bd.pad("J2", p8["SDA"])
    bd.track(PO.net("SDA"), [a, (x_sda, a[1]), (x_sda, c[1]), c])
    # ground pins: a short stub to a via each, beside the pin; the pours do the rest
    g1 = bd.pad("J1", p10["GND"])
    gv1 = (g1[0] + 0.55, g1[1] + 1.2)
    bd.track("GND", [g1, (gv1[0], g1[1]), gv1], PWR_W)
    bd.via("GND", *gv1)
    g2 = bd.pad("J2", p8["GND"])
    gv2 = (g2[0] - 0.45, g2[1] - 1.1)
    bd.track("GND", [g2, (gv2[0], g2[1]), gv2], PWR_W)
    bd.via("GND", *gv2)
    # the regulator: +5V straight down the 5V column from J2 pin 1's via to C1 and VIN
    vin, vout, ug = bd.pad("U1", 3), bd.pad("U1", 2), bd.pad("U1", 1)
    assert vin[0] > vout[0] and abs(vin[1] - yr) < 1e-6 and abs(vout[1] - yo) < 1e-6, (vin, vout)
    c1v, c1g = net_pad(bd, "C1", "+5V"), net_pad(bd, "C1", "GND")
    c2v, c2g = net_pad(bd, "C2", "+3V3_LDO"), net_pad(bd, "C2", "GND")
    y5 = rows2[p8["5V"]]
    bd.track("+5V", [(x5, y5), (x5, yr), c1v], PWR_W)
    bd.track("+5V", [(x5, yr), vin], 0.4)
    bd.track("GND", [c1g, (c1g[0] + 1.0, yr)], 0.4)
    bd.via("GND", c1g[0] + 1.0, yr)
    bd.track("GND", [ug, (ug[0] - 1.05, ug[1])], 0.4)       # to the left: the back's note runs above
    bd.via("GND", ug[0] - 1.05, ug[1])
    bd.track("GND", [c2g, (c2g[0] - 1.05, c2g[1])], 0.4)
    bd.via("GND", c2g[0] - 1.05, c2g[1])
    # VOUT along its row to C2 and D1's anode
    dk, da = net_pad(bd, "D1", "VDD_3V3"), net_pad(bd, "D1", "+3V3_LDO")
    assert dk[0] < da[0] and abs(da[1] - yo) < 1e-6, (dk, da)
    bd.track("+3V3_LDO", [vout, c2v, da], 0.3)
    # D1's cathode straight up to J1 pin 8's row, then in to the pin
    p8p = bd.pad("J1", p10["3V3"])
    bd.track("VDD_3V3", [dk, (dk[0], p8p[1]), p8p], 0.3)
    # stitching: ground vias where the pours meet in the open
    for x, y in ((2.2, 23.4), (25.6, 23.6), (22.0, 26.0), (2.4, 28.4)):
        bd.via("GND", x, y)
    # fiducials at three corners, layer markers at the fourth
    yf = H - 3.6
    for x, y in ((1.7, 1.7), (W - 1.7, 1.7), (W - 1.7, yf)):
        bd.fiducial(x, y)
    bd.layer_markers(1.5, 25.9)
    nfill = bd.pour_ground()

    # ---- silkscreen, front ----
    seed("silk")
    S = SK.Silk(bd.b, P, B, W, H)
    S.obstacles(bd.fps)
    S.keep_graphics(bd.fps)
    for ref, fp in bd.fps.items():          # designators: the fab layer; small ones printed below
        fp.Reference().SetLayer(pcbnew.F_Fab)
    xa = bd.pad("J1", 1)[0] + 0.85 + 0.3    # just inboard of J1's pads
    xb = bd.pad("J2", 1)[0] - 0.85 - 0.3
    label_column(S, "J1", "10", "left", xa, rows1)
    label_column(S, "J2", "8", "right", xb, rows2)
    # what plugs in where, above each header
    S.label("GPS 10-PIN", 3.4, 2.0, h=1.15, w=1.0, stroke=0.2, justify="left")
    S.label("HOLYBRO, PIXHAWK STD", 3.4, 3.7, h=0.8, w=0.65, justify="left")
    S.label("CUBE GPS1", W - 1.1, 4.4, h=1.15, w=1.0, stroke=0.2, justify="right")
    S.label("8-PIN GH CABLE", W - 1.1, 6.0, h=0.8, w=0.65, justify="right")
    S.label("pin 1", xa + 0.8, rows1[1] - 1.45, h=0.8, w=0.7, justify="left")
    S.label("pin 1", xb, rows2[1] + 1.3, h=0.8, w=0.7, justify="right")
    # the regulator's block
    bx0, by0, bx1, by1 = xd - 3.1, 21.95, xc1 + 2.4, 27.95
    S.line([(bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1), (bx0, by0)], what="regulator box")
    S.label("3.3V FOR PIN 8", bx0 + 0.45, by0 + 0.75, h=0.8, w=0.62, justify="left", what="regulator title")
    S.label("U1 XC6206", xu - 0.95, yr - 2.3, h=0.8, w=0.62, justify="left")
    S.label("D1", xd, yo - 1.68, h=0.8, w=0.7)
    S.label("C2", xc2, yo + 1.2, h=0.8, w=0.7)
    S.label("C1", xc1, yr + 1.25, h=0.8, w=0.7)
    # notes in the bottom band
    notes = ["TX, RX: AS THE FLIGHT CONTROLLER SEES THEM.",
             "PIN 8, 3V3, IS MADE HERE: A HOLYBRO GPS'S",
             "SAFETY SWITCH AND ITS LED WORK ON A CUBE.",
             "PIN 9, BUZZER-, IS LEFT OPEN.",
             "GH CABLES: STRAIGHT, PIN 1 TO PIN 1.",
             "BACKWARDS TOO: 8-PIN GPS, 10-PIN FC."]
    for k, t in enumerate(notes):
        S.label(t, 3.4, 28.65 + 1.36 * k, h=0.8, w=0.6, justify="left")
    S.label(BI.URL, W / 2, H - 1.1, h=0.8, w=0.62)

    # ---- silkscreen, back (mirrored: it reads right from the back) ----
    S.label("HOLYBRO 10 TO CUBE 8", W / 2, 1.9, h=1.1, w=0.95, stroke=0.2, bottom=True)
    S.label("JST-GH GPS PORT ADAPTER", W / 2, 3.5, h=0.8, w=0.65, bottom=True)
    S.label("5V: 1 A A CONTACT. LOGIC: 3.3V", W / 2, 4.75, h=0.8, w=0.6, bottom=True)
    long1 = {"5V": "+5V", "TX": "TX: FC TO GPS", "RX": "RX: GPS TO FC", "SCL": "I2C SCL", "SDA": "I2C SDA",
             "SW": "SAFETY SW", "LED": "SAFETY LED", "3V3": "3V3 MADE HERE", "BZ": "BUZZER- OPEN",
             "GND": "GND"}
    for num, sig in PO.pins_of("10"):
        S.label("%d %s" % (num, long1[sig]), 0.8, rows1[num], h=0.8, w=0.62, bottom=True, justify="right",
                what="J1 pin %d back label" % num)
    for num, sig in PO.pins_of("8"):
        S.label("%d %s" % (num, long1[sig] if sig != "3V3" else "3V3"), W - 0.8, rows2[num], h=0.8, w=0.62,
                bottom=True, justify="left", what="J2 pin %d back label" % num)
    # seen from the back, J1 is on the right and J2 on the left
    S.label("10-PIN GPS →", 6.0, 6.0, h=0.8, w=0.65, bottom=True)
    S.label("← CUBE GPS1", W - 5.0, 6.0, h=0.8, w=0.65, bottom=True)
    back = ["HOLYBRO NAMES PIN 2 RX, PIN 3 TX:",
            "THE GPS'S VIEW OF THE SAME WIRES."]
    for k, t in enumerate(back):
        S.label(t, W / 2 + 1.0, 21.3 + 1.38 * k, h=0.8, w=0.6, bottom=True)
    # KiCad pads a knockout QR code with at least a tenth of its size: 9 mm -> 10.8 mm
    # and DRC wants 1 mm of "visual separation" round that, from the edge and the vias
    r = S.qr("https://" + BI.URL, W - 6.45, H - 6.45, 9.0, margin=0.4)
    if r:
        print("QR code on the back: %.2f x %.2f mm with its white margin, modules %.3f mm"
              % (r[2] - r[0], r[3] - r[1], 9.0 / 29))
    ident = [(BI.URL.split("/", 1)[0] + "/gallicchio/", 0.85), (BI.URL.rsplit("/", 1)[1], 0.85),
             ("rev %s  %s" % (BI.REV, BI.DATE), 0.8), ("Jason Gallicchio", 0.8), ("and Claude", 0.8),
             ("CERN-OHL-P-2.0", 0.8)]
    for k, (t, h) in enumerate(ident):
        S.label(t, 9.0, 28.9 + 1.42 * k, h=h, w=0.65, bottom=True)
    return bd, S, nfill


def layout_any(comps, nets):
    """GPS ANY-TO-ANY: the GPS-side ports J1-J3 down the left edge facing out, the flight
    controller's J4-J6 down the right edge, nine bus columns on the bottom layer between
    them at 2.54 mm, dropping straight into the debugging header J7's signal row; the
    lamps in one column, the 3.3 V regulator in the gap on the right."""
    W, H = 44.0, 93.0
    BUS = ["5V", "TX", "RX", "SCL", "SDA", "SW", "LED", "3V3", "BZ"]
    x0 = 12.2
    col = {sig: x0 + 2.54 * i for i, sig in enumerate(BUS)}
    # header centres: multiples of 1.25 on the left, 0.625 lower on the right, so every
    # right-hand row falls halfway between two left-hand rows (the cube board's rule)
    cyL = {"10": 17.5, "8": 37.5, "6": 55.0}
    left = {"10": "J1", "8": "J2", "6": "J3"}
    right = {"10": "J4", "8": "J5", "6": "J6"}
    part_of = {"10": "GH10", "8": "GH8", "6": "GH6"}
    PLACE = {}
    for k in ("10", "8", "6"):
        PLACE[left[k]] = (gh_inset(part_of[k]), cyL[k], 270)
        PLACE[right[k]] = (W - gh_inset(part_of[k]), cyL[k] + 0.625, 90)
    # J7: turned so its even (signal) row runs left to right above the odd (ground) row,
    # pin 2 under the 5V column; its origin is pad 1
    y7 = 74.8
    PLACE["J7"] = (x0, y7 + 2.54, 90)
    # the lamps: one column of LEDs, a row each
    xl, xr = 21.0, 25.5
    rows = {"5V": 63.0, "3V3": 65.5, "TX": 68.0, "RX": 70.5}
    PLACE.update({"R1": (16.5, rows["5V"], 0), "D2": (xl, rows["5V"], 180),
                  "R2": (xr, rows["3V3"], 0), "D3": (xl, rows["3V3"], 0),
                  "R3": (xr, rows["TX"], 0), "D4": (xl, rows["TX"], 0),
                  "R4": (xr, rows["RX"], 0), "D5": (xl, rows["RX"], 0)})
    # the regulator, in the gap under J6
    yu = 66.0
    PLACE.update({"U1": (37.5, yu, 180), "C1": (34.6, yu + 0.775, 90), "C2": (40.5, yu - 0.95 + 0.775, 90),
                  "D1": (42.6, yu + 1.7, 90)})
    for i_, (x, y) in enumerate(((3.6, 3.6), (W - 3.6, 3.6), (3.6, H - 3.6), (W - 3.6, H - 3.6))):
        PLACE["H%d" % (i_ + 1)] = (x, y, 0)
    bd = Board(W, H)
    bd.fids = []
    bd.place(comps, nets, PLACE)
    orient2(bd, "C1", *PLACE["C1"][:2], "+5V", "top")
    orient2(bd, "C2", *PLACE["C2"][:2], "+3V3_LDO", "top")
    orient2(bd, "D1", *PLACE["D1"][:2], "+3V3_LDO", "top")
    for d, want in (("D2", "left"), ("D3", "right"), ("D4", "right"), ("D5", "right")):
        anode = [p.GetNetname().lstrip("/") for p in bd.fps[d].Pads() if p.GetNumber() == "2"][0]
        orient2(bd, d, *PLACE[d][:2], anode, want, rots=(0, 180))
    orient2(bd, "R1", *PLACE["R1"][:2], "+5V", "left", rots=(0, 180))
    for r in ("R2", "R3", "R4"):
        orient2(bd, r, *PLACE[r][:2], "VDD_3V3", "right", rots=(0, 180))

    seed("copper")
    taps = {sig: [] for sig in BUS}
    pins_rows = {}
    for side, refs in (("L", left), ("R", right)):
        for k, ref in refs.items():
            pins = dict((sg, n) for n, sg in PO.pins_of(k))
            for sg, n in pins.items():
                a = bd.pad(ref, n)
                pins_rows.setdefault(ref, {})[n] = a[1]
                if sg == "GND":
                    if side == "L":
                        gv = (a[0] + 0.55, a[1] + 1.2)
                    else:
                        gv = (a[0] - 0.45, a[1] - 1.1)
                    bd.track("GND", [a, (gv[0], a[1]), gv], PWR_W)
                    bd.via("GND", *gv)
                    continue
                x = col[sg]
                w = PWR_W if sg == "5V" else SIG_W
                bd.track(PO.net(sg), [a, (x, a[1])], w)
                near = [y for y in taps[sg] if abs(y - a[1]) < 1.0]
                if near:
                    # the same signal's via from the other side is 0.625 mm away: a short
                    # stub to it, not a second hole 0.33 mm from the first
                    bd.track(PO.net(sg), [(x, a[1]), (x, near[0])], w)
                    continue
                bd.via(PO.net(sg), x, a[1])
                taps[sg].append(a[1])
    # every left row against every right row: half a pitch apart
    for a in [y for r in left.values() for y in pins_rows[r].values()]:
        for c in [y for r in right.values() for y in pins_rows[r].values()]:
            assert abs(abs(a - c) % 1.25 - 0.625) < 1e-6, (a, c)
    # the columns, from their top via down to J7's signal pads
    for i_, sg in enumerate(BUS):
        p = bd.pad("J7", 2 * i_ + 2)
        assert abs(p[0] - col[sg]) < 1e-6 and abs(p[1] - y7) < 1e-6, (sg, p)
        bd.track(PO.net(sg), [(col[sg], min(taps[sg])), p], PWR_W if sg == "5V" else SIG_W, pcbnew.B_Cu)
    # ---- the lamps ----
    v5 = (col["5V"], rows["5V"])
    bd.via("+5V", *v5)
    d2a, d2k = net_pad(bd, "D2", "Net-(D2-A)"), net_pad(bd, "D2", "GND")
    bd.track("+5V", [v5, net_pad(bd, "R1", "+5V")], 0.3)
    bd.track("Net-(D2-A)", [net_pad(bd, "R1", "Net-(D2-A)"), d2a], 0.3)
    bd.track("GND", [d2k, (23.63, rows["5V"])], 0.3)
    bd.via("GND", 23.63, rows["5V"])
    for sig, rref, dref, sink in (("3V3", "R2", "D3", None), ("TX", "R3", "D4", "TX"), ("RX", "R4", "D5", "RX")):
        y = rows[sig]
        v = (col["3V3"], y)
        bd.via("VDD_3V3", *v)
        an = "Net-(%s-A)" % dref
        da, dk = net_pad(bd, dref, an), [B(p.GetPosition()) for p in bd.fps[dref].Pads() if p.GetNumber() == "1"][0]
        bd.track("VDD_3V3", [v, net_pad(bd, rref, "VDD_3V3")], 0.3)
        bd.track(an, [net_pad(bd, rref, an), da], 0.3)
        if sink is None:
            bd.track("GND", [dk, (18.55, y)], 0.3)
            bd.via("GND", 18.55, y)
        else:
            bd.track(PO.net(sink), [dk, (col[sink], y)], SIG_W)
            bd.via(PO.net(sink), col[sink], y)
    # ---- the regulator: +5V across from the 5V column, out through D1 into the 3V3 column ----
    y5f = 61.6
    vin, vout, ug = bd.pad("U1", 3), bd.pad("U1", 2), bd.pad("U1", 1)
    c1v, c1g = net_pad(bd, "C1", "+5V"), net_pad(bd, "C1", "GND")
    c2v, c2g = net_pad(bd, "C2", "+3V3_LDO"), net_pad(bd, "C2", "GND")
    d1a, d1k = net_pad(bd, "D1", "+3V3_LDO"), net_pad(bd, "D1", "VDD_3V3")
    bd.via("+5V", col["5V"], y5f)
    bd.track("+5V", [(col["5V"], y5f), (c1v[0], y5f), c1v, (vin[0], c1v[1])], 0.4)
    bd.track("+5V", [(vin[0], c1v[1]), vin], 0.4)
    bd.track("GND", [c1g, (c1g[0], c1g[1] + 0.9)], 0.4)
    bd.via("GND", c1g[0], c1g[1] + 0.9)
    bd.track("GND", [ug, (ug[0], ug[1] + 0.95)], 0.4)
    bd.via("GND", ug[0], ug[1] + 0.95)
    bd.track("+3V3_LDO", [vout, c2v, (d1a[0], c2v[1]), d1a], 0.3)
    bd.track("GND", [c2g, (c2g[0], c2g[1] + 1.0)], 0.4)
    bd.via("GND", c2g[0], c2g[1] + 1.0)
    y3 = 69.25
    bd.track("VDD_3V3", [d1k, (d1k[0], y3), (col["3V3"], y3)], 0.3)
    bd.via("VDD_3V3", col["3V3"], y3)
    # stitching
    for x, y in ((6.0, 63.5), (6.0, 70.0), (38.0, 72.0), (21.5, 8.2), (7.6, 91.6), (36.4, 91.6), (40.0, 79.5)):
        bd.via("GND", x, y)
    for x, y in ((1.8, 62.5), (W - 1.8, 72.0), (W / 2, H - 1.7)):
        bd.fiducial(x, y)
    bd.layer_markers(2.0, 68.0)
    nfill = bd.pour_ground()

    # ---- silkscreen ----
    seed("silk")
    S = SK.Silk(bd.b, P, B, W, H)
    S.obstacles(bd.fps)
    S.keep_graphics(bd.fps)
    for ref, fp in bd.fps.items():
        fp.Reference().SetLayer(pcbnew.F_Fab)
    for k in ("10", "8", "6"):
        L, R = left[k], right[k]
        xa = bd.pad(L, 1)[0] + 0.85 + 0.3
        xb = bd.pad(R, 1)[0] - 0.85 - 0.3
        label_column(S, L, k, "left", xa, pins_rows[L])
        label_column(S, R, k, "right", xb, pins_rows[R])
        S.label(PO.CONNECTORS[k]["short"], xa + 0.8, pins_rows[L][1] - 1.5, h=0.8, w=0.65, justify="left")
        S.label(PO.CONNECTORS[k]["short"], xb, pins_rows[R][1] + 1.5, h=0.8, w=0.65, justify="right")
    S.label("GPS ANY-TO-ANY", W / 2, 2.2, h=1.5, w=1.3, stroke=0.25)
    S.label("ALL SIX PORTS ARE WIRED ALIKE", W / 2, 4.4, h=0.8, w=0.65)
    S.label("← GPS SIDE", 0.9, 7.6, h=0.9, w=0.8, justify="left")
    S.label("FLIGHT CONTROLLER →", W - 0.9, 7.6, h=0.9, w=0.75, justify="right")
    for sig in rows:
        S.label(sig, 27.4 if sig != "5V" else 25.0, rows[sig], h=0.8, w=0.65, justify="left")
    J7names = [PO.SIGNALS[sg]["silk"].replace("FC ", "") for sg in PO.CONNECTORS["10"]["pins"]]
    for i_, t in enumerate(J7names):
        S.label(t, x0 + 2.54 * i_, y7 - 2.0, h=0.8, w=0.6)
        S.label("GND", x0 + 2.54 * i_, y7 + 2.54 + 2.25, h=0.8, w=0.6)
    # the regulator's block
    S.label("3.3V FOR PIN 8", 37.6, 62.65, h=0.8, w=0.62)
    S.label("U1 XC6206", 35.4, 69.3, h=0.8, w=0.6, justify="left")
    S.label("C1", 33.55, yu + 0.775, h=0.8, w=0.7, justify="right")
    S.label("D1", 41.2, 70.6, h=0.8, w=0.7, justify="right")
    # notes in the bottom band, between the holes
    notes = ["TX, RX: AS THE FLIGHT CONTROLLER SEES THEM.",
             "LAMPS: TX AND RX LIGHT WHILE THE LINE IS LOW.",
             "PIN 8, 3V3, IS MADE HERE IF NO 10-PIN FC GIVES IT.",
             "USB-SERIAL ON J7: TX TO TX, RX TO RX, GND TO GND;",
             "UNPLUG THE FLIGHT CONTROLLER FIRST."]
    for k_, t in enumerate(notes):
        S.label(t, 7.4, 81.7 + 1.36 * k_, h=0.8, w=0.6, justify="left")
    S.label(BI.URL, W / 2, H - 3.75, h=0.8, w=0.62)

    # ---- back (mirrored) ----
    S.label("GPS ANY-TO-ANY", W / 2, 2.2, h=1.3, w=1.1, stroke=0.2, bottom=True)
    S.label("JST-GH GPS PORT ADAPTER AND DEBUGGER", W / 2, 4.3, h=0.8, w=0.62, bottom=True)
    S.label("5V: 1 A A CONTACT. LOGIC: 3.3V. J7: 2.54 MM", W / 2, 5.65, h=0.8, w=0.6, bottom=True)
    S.label("GPS SIDE →", 0.9, 7.6, h=0.9, w=0.8, justify="right", bottom=True)
    S.label("← FC SIDE", W - 0.9, 7.6, h=0.9, w=0.8, justify="left", bottom=True)
    long1 = {"5V": "+5V", "TX": "TX: FC TO GPS", "RX": "RX: GPS TO FC", "SCL": "I2C SCL", "SDA": "I2C SDA",
             "SW": "SAFETY SW", "LED": "SAFETY LED", "3V3": "VDD 3V3", "BZ": "BUZZER-", "GND": "GND"}
    for k in ("10", "8", "6"):
        for num, sig in PO.pins_of(k):
            S.label("%d %s" % (num, long1[sig]), 0.8, pins_rows[left[k]][num], h=0.8, w=0.6, bottom=True,
                    justify="right", what="%s pin %d back label" % (left[k], num))
            S.label("%d %s" % (num, long1[sig]), W - 0.8, pins_rows[right[k]][num], h=0.8, w=0.6, bottom=True,
                    justify="left", what="%s pin %d back label" % (right[k], num))
    r = S.qr("https://" + BI.URL, 30.0, 84.75, 9.0, margin=0.4)
    ident = [("github.com/gallicchio/", 0.85), ("gps-gh-adapters", 0.85), ("rev %s  %s" % (BI.REV, BI.DATE), 0.8),
             ("Jason Gallicchio and Claude", 0.8), ("CERN-OHL-P-2.0", 0.8)]
    for k_, (t, h) in enumerate(ident):
        S.label(t, 15.5, 81.0 + 1.42 * k_, h=h, w=0.62, bottom=True)
    return bd, S, nfill


def main():
    args = [a for a in sys.argv[1:] if a != "--inside"]
    pcbnew.KIID.SeedGenerator(1010)
    comps, nets = read_netlist(BI.NETLIST)
    bd, S, nfill = (layout_any if BI.ANY else layout_cube)(comps, nets)
    for m in S.problems:
        print("   SILK:", m)
    bd.b.Save(BI.PCB)
    # the board's own numbers, for the release and the documents
    os.makedirs(BI.CHECKS, exist_ok=True)
    json.dump({"name": BI.NAME, "w": bd.W, "h": bd.H, "layers": 2, "thickness": 1.6, "tracks": bd.n_tracks,
               "vias": bd.n_vias, "fiducials": bd.fids, "footprints": sorted(bd.fps)},
              open(os.path.join(BI.CHECKS, "board.json"), "w"), indent=1)
    import project
    project.write()        # pcbnew's Save rewrote the project file with its defaults
    print("board: %d footprints, %d tracks, %d vias, %d filled pour polygons, %d silkscreen problems -> %s"
          % (len(bd.fps), bd.n_tracks, bd.n_vias, nfill, len(S.problems), os.path.relpath(BI.PCB, ROOT)))
    return 1 if S.problems or not nfill else 0


if __name__ == "__main__":
    sys.exit(main())
