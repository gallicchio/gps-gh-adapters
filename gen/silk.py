"""Silkscreen placement with its checks, for gen/board.py.

Every text and line is placed only where it is free: not over a pad, a via, a hole,
another text or a part's body, and not within 0.2 mm of the edge.  A label that
cannot be placed is reported, never forced; gen/board.py fails the build on any
report.  JLCPCB prints nothing finer than 0.15 mm lines and nothing legible under
0.8 mm text, so nothing here is smaller.

Adapted from GPiBridge's gen/silk.py (the Silk class), without its board-specific
designator rules.
"""
import pcbnew

STROKE = 0.15            # JLCPCB's minimum line width
TEXT_H = 0.8             # JLCPCB's minimum legible text height
EDGE = 0.2               # silkscreen to board edge
PAD_GAP = 0.15           # silkscreen to exposed copper
GAP = 0.10               # between two silkscreen items
TOP, BOT = pcbnew.F_SilkS, pcbnew.B_SilkS


def mm(v):
    return pcbnew.FromMM(float(v))


class Silk:
    def __init__(self, board, P, B, W, H):
        self.board, self.P, self.B, self.W, self.H = board, P, B, W, H
        self.blocked = {TOP: [], BOT: []}    # (x0, y0, x1, y1, what)
        self.placed = {TOP: [], BOT: []}
        self.problems = []
        self.items = {TOP: [], BOT: []}      # (box, what): what was placed, for the report

    # ---- geometry --------------------------------------------------------------
    def box(self, bb, grow=0.0):
        x0, y0 = self.B(pcbnew.VECTOR2I(bb.GetX(), bb.GetY()))
        x1, y1 = self.B(pcbnew.VECTOR2I(bb.GetRight(), bb.GetBottom()))
        return (x0 - grow, y0 - grow, x1 + grow, y1 + grow)

    @staticmethod
    def hit(a, b):
        return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]

    def free(self, layer, r, ignore=()):
        """Why the rectangle r cannot take silkscreen on `layer`, or None."""
        if r[0] < EDGE or r[1] < EDGE or r[2] > self.W - EDGE or r[3] > self.H - EDGE:
            return "the board edge"
        for b in self.blocked[layer] + self.placed[layer]:
            if self.hit(r, b) and not any(b[4].startswith(i) for i in ignore):
                return b[4]
        return None

    def block(self, layer, r, what):
        self.blocked[layer].append(tuple(r) + (what,))

    def obstacles(self, fps, bodies_on_back=False):
        """Pads, vias, holes and part bodies, on the side each is seen from."""
        for fp in fps.values():
            ref = fp.GetReference()
            for pad in fp.Pads():
                r = self.box(pad.GetBoundingBox(), PAD_GAP)
                tht = pad.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
                self.block(TOP, r, "%s pad %s" % (ref, pad.GetNumber()))
                if tht:
                    self.block(BOT, r, "%s pad %s" % (ref, pad.GetNumber()))
            fab = [it for it in fp.GraphicalItems() if it.GetLayer() == pcbnew.F_Fab and it.GetClass() == "PCB_SHAPE"]
            if fab:
                bb = fab[0].GetBoundingBox()
                for it in fab[1:]:
                    bb.Merge(it.GetBoundingBox())
                self.block(TOP, self.box(bb), "%s body" % ref)
        for t in self.board.GetTracks():
            if t.Type() == pcbnew.PCB_VIA_T:
                r = self.box(t.GetBoundingBox(), 0.1)
                self.block(TOP, r, "via")
                self.block(BOT, r, "via")
        for d in self.board.GetDrawings():
            if d.GetLayer() in (pcbnew.F_Mask, pcbnew.B_Mask):         # fiducials' openings
                r = self.box(d.GetBoundingBox(), PAD_GAP)
                self.block(TOP if d.GetLayer() == pcbnew.F_Mask else BOT, r, "mask opening")

    def keep_graphics(self, fps, drop=("R_0603", "C_0603")):
        """Footprints' own silkscreen: passives' dashes dropped (they say nothing and
        crowd the labels), the rest widened to 0.15 mm and counted as placed."""
        for fp in fps.values():
            name = fp.GetFPIDAsString().split(":")[-1]
            for it in list(fp.GraphicalItems()):
                if it.GetLayer() not in (TOP, BOT):
                    continue
                if it.GetClass() == "PCB_TEXT":
                    continue
                if name.startswith(drop):
                    fp.Remove(it)
                    continue
                if not it.IsSolidFill() and pcbnew.ToMM(it.GetWidth()) < STROKE:
                    it.SetWidth(mm(STROKE))
                self.placed[it.GetLayer()].append(self.box(it.GetBoundingBox(), GAP) + ("%s outline" % fp.GetReference(),))

    # ---- texts -------------------------------------------------------------------
    def make(self, text, x, y, h=TEXT_H, w=None, stroke=STROKE, bottom=False, angle=0, justify="center",
             vjustify="center"):
        layer = BOT if bottom else TOP
        # KiCad clamps a stroke to a quarter of the character width: 0.58 mm wide letters
        # came out 0.145 mm, under JLCPCB's 0.15 (DRC's text_thickness, rev A's first run)
        assert (w or h) >= 4 * stroke - 1e-9, "text %r: %.2f mm wide letters cannot carry a %.2f mm stroke" % (text, w or h, stroke)
        t = pcbnew.PCB_TEXT(self.board)
        t.SetText(text)
        t.SetLayer(layer)
        t.SetBold(False)                 # first: un-bolding resets the stroke to size/8
        t.SetItalic(False)
        t.SetTextSize(pcbnew.VECTOR2I(mm(w or h), mm(h)))
        t.SetTextThickness(mm(stroke))
        t.SetHorizJustify({"left": pcbnew.GR_TEXT_H_ALIGN_LEFT, "right": pcbnew.GR_TEXT_H_ALIGN_RIGHT,
                           "center": pcbnew.GR_TEXT_H_ALIGN_CENTER}[justify])
        t.SetVertJustify({"top": pcbnew.GR_TEXT_V_ALIGN_TOP, "bottom": pcbnew.GR_TEXT_V_ALIGN_BOTTOM,
                          "center": pcbnew.GR_TEXT_V_ALIGN_CENTER}[vjustify])
        t.SetMirrored(bottom)
        t.SetTextAngleDegrees(angle)
        t.SetPosition(self.P(x, y))
        return t

    def extent(self, t):
        return self.box(t.GetEffectiveTextShape().BBox())

    def measure(self, text, h=TEXT_H, w=None, stroke=STROKE):
        """(width, height) of a text as KiCad would draw it."""
        t = self.make(text, 0, 0, h, w, stroke)
        r = self.extent(t)
        return r[2] - r[0], r[3] - r[1]

    def label(self, text, x, y, h=TEXT_H, w=None, stroke=STROKE, bottom=False, angle=0, justify="center",
              vjustify="center", what=None, ignore=()):
        """A board text at (x, y); placed only where it is free.  Returns its extent."""
        layer = BOT if bottom else TOP
        t = self.make(text, x, y, h, w, stroke, bottom, angle, justify, vjustify)
        r = self.extent(t)
        why = self.free(layer, r, ignore)
        if why:
            self.problems.append("%s %r at (%.2f, %.2f), extent (%.2f, %.2f)-(%.2f, %.2f): over %s"
                                 % (("back" if bottom else "front", text.replace("\n", " | "), x, y) + tuple(r) + (why,)))
            return None
        self.board.Add(t)
        self.placed[layer].append((r[0] - GAP, r[1] - GAP, r[2] + GAP, r[3] + GAP, what or "label %r" % text[:20]))
        self.items[layer].append((r, text))
        return r

    def line(self, pts, bottom=False, width=STROKE, what="line", ignore=()):
        layer = BOT if bottom else TOP
        for a, b in zip(pts, pts[1:]):
            s = pcbnew.PCB_SHAPE(self.board)
            s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(self.P(*a)); s.SetEnd(self.P(*b))
            s.SetLayer(layer); s.SetWidth(mm(width))
            r = self.box(s.GetBoundingBox())
            why = self.free(layer, r, tuple(ignore) + (what,))     # a box's own corners touch
            if why:
                self.problems.append("line (%.2f, %.2f)-(%.2f, %.2f): over %s" % (a[0], a[1], b[0], b[1], why))
                continue
            self.board.Add(s)
            self.placed[layer].append((r[0] - GAP, r[1] - GAP, r[2] + GAP, r[3] + GAP, what))

    def poly(self, pts, bottom=False, what="mark"):
        """A filled polygon (an arrowhead, a pin-1 triangle)."""
        layer = BOT if bottom else TOP
        s = pcbnew.PCB_SHAPE(self.board)
        s.SetShape(pcbnew.SHAPE_T_POLY)
        s.SetPolyPoints([self.P(*p) for p in pts])
        s.SetFilled(True)
        s.SetLayer(layer)
        s.SetWidth(mm(0.1))
        r = self.box(s.GetBoundingBox())
        why = self.free(layer, r)
        if why:
            self.problems.append("%s at (%.2f, %.2f): over %s" % (what, pts[0][0], pts[0][1], why))
            return None
        self.board.Add(s)
        self.placed[layer].append((r[0] - GAP, r[1] - GAP, r[2] + GAP, r[3] + GAP, what))
        return r

    def qr(self, text, x, y, size, bottom=True, margin=0.6):
        """A QR code (KiCad 10's own barcode item), centred at (x, y), `size` mm square.
        On the back it is made on the front and flipped, so it reads right from the back."""
        layer = BOT if bottom else TOP
        q = pcbnew.PCB_BARCODE(self.board)
        q.SetKind(pcbnew.BARCODE_T_QR_CODE)
        q.SetText(text)
        q.SetLayer(TOP)
        q.SetWidth(mm(size))
        q.SetHeight(mm(size))
        q.SetErrorCorrection(pcbnew.BARCODE_ECC_T_M)
        q.SetShowText(False)
        # knockout: a white square with the modules left dark, so it reads as a QR code
        # should (dark on light); silkscreen modules on dark mask would be inverted, which
        # many phone cameras will not read
        q.SetIsKnockout(True)
        q.SetMargin(pcbnew.VECTOR2I(mm(margin), mm(margin)))
        q.SetPosition(self.P(x, y))
        q.AssembleBarcode()
        if bottom:
            q.Flip(self.P(x, y), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        r = self.box(q.GetBoundingBox())          # the knockout square, margin included
        why = self.free(layer, r)
        if why:
            self.problems.append("QR code at (%.2f, %.2f): over %s" % (x, y, why))
            return None
        self.board.Add(q)
        self.placed[layer].append((r[0] - GAP, r[1] - GAP, r[2] + GAP, r[3] + GAP, "QR code"))
        return r
