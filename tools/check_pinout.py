#!/usr/bin/env python3
"""Check the selected board's netlist against the pin tables in gen/pinout.py: every pin
of every GPS port, the debugging header's pins, and nothing joined that should not be.

    python3 tools/check_pinout.py        (GPS_ADAPTER_BOARD selects the board)

It prints the board's pin map (port, pin, signal, net) and exits 1 on any mismatch:
  * a port's pin on a net other than its signal's (TX on RX, or ground on pin 8);
  * two signals on one net, or one signal split over two nets;
  * a pin left open that gen/pinout.py does not say is open on purpose;
  * a mounting pad not on ground.
Reads hardware/<board>/checks/netlist.net (tools/sch_check.py writes it).
"""
import collections, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "gen"))
from sexp import parse, kids, kid, val
import board_info as BI
import pinout as PO


def read_nets(path):
    doc = parse(open(path, encoding="utf-8").read())[0]
    pin_net = {}
    for n in kids(kid(doc, "nets"), "net"):
        name = val(kid(n, "name")).lstrip("/")
        for x in kids(n, "node"):
            pin_net[(val(kid(x, "ref")), val(kid(x, "pin")))] = name
    return pin_net


def main():
    pin_net = read_nets(BI.NETLIST)
    bad = []
    seen = collections.defaultdict(set)          # signal -> nets it was found on
    rows = []
    for ref, key in sorted(PO.PORTS[BI.KEY].items()):
        side = "GPS" if ref in PO.GPS_SIDE[BI.KEY] else "FC"
        for num, sig in PO.pins_of(key):
            got = pin_net.get((ref, str(num)), "")
            want = PO.net(sig)
            why_open = PO.OPEN[BI.KEY].get((ref, num))
            if why_open:
                ok = got.startswith("unconnected") or got == ""
                rows.append((ref, side, key, num, sig, got or "(open)", "open: " + why_open if ok else "SHOULD BE OPEN"))
                if not ok:
                    bad.append("%s pin %d (%s) should be open, is on %s" % (ref, num, sig, got))
                continue
            rows.append((ref, side, key, num, sig, got, "ok" if got == want else "WRONG, want " + want))
            if got != want:
                bad.append("%s pin %d (%s) is on %s, not %s" % (ref, num, sig, got, want))
            seen[sig].add(got)
        mp = pin_net.get((ref, "MP"), "")
        if mp != "GND":
            bad.append("%s's mounting pads are on %r, not GND" % (ref, mp))
    hdr = PO.DEBUG_HEADER.get(BI.KEY)
    if hdr:
        for num, sig in PO.pins_of("10"):
            got = pin_net.get((hdr, str(2 * num)), "")
            rows.append((hdr, "debug", "2x10", 2 * num, sig, got, "ok" if got == PO.net(sig) else "WRONG"))
            if got != PO.net(sig):
                bad.append("%s pin %d (%s) is on %s" % (hdr, 2 * num, sig, got))
            g = pin_net.get((hdr, str(2 * num - 1)), "")
            if g != "GND":
                bad.append("%s pin %d should be ground, is on %s" % (hdr, 2 * num - 1, g))
    for sig, nets in seen.items():
        if len(nets) > 1:
            bad.append("%s is split over %s" % (sig, sorted(nets)))
    # no net may carry two signals: every port pin on a net must be the same signal
    by_net = collections.defaultdict(set)
    for ref, side, key, num, sig, got, st in rows:
        if not got.startswith("unconnected") and got != "(open)":
            by_net[got].add(sig)
    for net, sigs in by_net.items():
        if len(sigs) > 1:
            bad.append("net %s joins %s" % (net, sorted(sigs)))
    print("%-4s %-5s %-5s %4s  %-4s %-14s %s" % ("ref", "side", "port", "pin", "sig", "net", "check"))
    for r in rows:
        print("%-4s %-5s %-5s %4s  %-4s %-14s %s" % r)
    for b in bad:
        print("   PINOUT:", b)
    print("pinout check (%s): %d pins, %d problems" % (BI.NAME, len(rows), len(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
