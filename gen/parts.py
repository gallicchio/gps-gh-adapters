"""Every part either board uses, in one place.

The schematic takes symbols, footprints, values and LCSC codes from here; the
library is built from the symbols and footprints named here; the BOM and the
release's checks read it.  A part's LCSC code must name exactly the part described:
mfg/make_release.py compares each code's JLCPCB description with `match` (every
word must appear) before it writes a release.

Fields:
  sym      symbol in the project library (GPSAdapters:...)
  fp       footprint in the project library
  lcsc     LCSC/JLCPCB code
  mpn      manufacturer part number
  value    what the schematic prints
  match    words JLCPCB's description of `lcsc` must contain
  note     why this part (shown in the BOM)

The JST-GH headers (all side entry, so the cable runs along the board):
  * 10 pins: genuine JST SM10B-GHS-TB, C2683602 (4280 in stock on 2026-10-08).
  * 8 and 6 pins: JUSHUO GH125-S08DCA-00 / -S06DCA-00, GH-compatible.  JST's own
    SM08B is out of stock at JLCPCB (C265111: 0) and its SM06B nearly (C133065: 118).
    Their signal pads match KiCad's JST land pattern exactly (mfg/footprint_check.py);
    their two mounting pads sit 0.30 mm further toward the mating face, so our
    footprints' mounting pads are 0.30 mm longer to take either (gen/library.py).
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import board_info as BI

LIB = BI.LIB


def P(sym, fp, lcsc, mpn, value, match, note=""):
    return dict(sym=LIB + ":" + sym, fp=LIB + ":" + fp, lcsc=lcsc, mpn=mpn, value=value,
                match=match, note=note)


PARTS = {
    # --- the GPS connectors: JST-GH, 1.25 mm, side entry ------------------------------
    "GH10": P("GH10_GPS_Safety", "JST_GH_SM10B-GHS-TB_1x10-1MP_P1.25mm_Horizontal", "C2683602",
              "SM10B-GHS-TB", "GH 10-pin", ["SM10B-GHS-TB"],
              "genuine JST GH header; Pixhawk 'GPS + safety switch' port (DS-009)"),
    "GH8": P("GH8_Cube_GPS1", "JST_GH_SM08B-GHS-TB_1x08-1MP_P1.25mm_Horizontal_JUSHUO", "C2886771",
             "GH125-S08DCA-00", "GH 8-pin", ["GH125-S08DCA-00"],
             "GH-compatible (JUSHUO); JST's SM08B is out of stock; CubePilot GPS1 port"),
    "GH6": P("GH6_Basic_GPS", "JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal_JUSHUO", "C2886769",
             "GH125-S06DCA-00", "GH 6-pin", ["GH125-S06DCA-00"],
             "GH-compatible (JUSHUO), the 8-pin's family; Pixhawk 'basic GPS' port, Cube GPS2"),
    # --- the 3.3 V for the 10-pin's pin 8 ------------------------------------------------
    "LDO": P("XC6206P332MR", "SOT-23", "C5446", "XC6206P332MR-G", "XC6206 3.3V",
             ["XC6206P332MR", "3.3V", "SOT-23"],
             "3.3 V LDO, 200 mA, 1 uA quiescent: makes the 3.3 V a Holybro GPS's safety switch "
             "and its LED run from, which a Cube's 8-pin GPS1 does not carry"),
    "SCHOTTKY": P("D_Schottky", "D_SOD-123", "C8598", "B5819W SL", "B5819W",
                  ["B5819W", "SOD-123"],
                  "keeps the LDO off a flight controller's own 3.3 V when a 10-pin FC is plugged in"),
    "C1U": P("C", "C_0603_1608Metric", "C15849", "CL10A105KB8NNNC", "1uF",
             ["1uF", "0603"], "the XC6206's input and output capacitors (it asks for 1 uF)"),
    # --- the debugging board's extras -----------------------------------------------------
    "INV": P("74LVC2G14", "SOT-363_SC-70-6", "C37361", "SN74LVC2G14DCKR", "74LVC2G14",
             ["SN74LVC2G14DCKR"],
             "Schmitt inverters: light an LED while TX or RX is low, without loading the line "
             "(about 1 uA); 5 V tolerant inputs, safe unpowered (Ioff)"),
    "LED_G": P("LED", "LED_0805_2012Metric", "C2297", "KT-0805G", "green", ["KT-0805G", "0805"],
               "5 V present"),
    "LED_Y": P("LED", "LED_0805_2012Metric", "C2296", "KT-0805Y", "yellow", ["KT-0805Y", "0805"],
               "3.3 V on the 10-pin's pin 8, and the TX and RX activity lamps"),
    "R1K": P("R", "R_0603_1608Metric", "C21190", "0603WAF1001T5E", "1k", ["1kΩ", "0603"],
             "LED current: about 1.5 mA, plenty for a lamp you look at on the bench"),
    "R2K2": P("R", "R_0603_1608Metric", "C4190", "0603WAF2201T5E", "2.2k", ["2.2kΩ", "0603"],
              "the 5 V lamp's current: 1.3 mA"),
    "C100N": P("C", "C_0603_1608Metric", "C14663", "CC0603KRX7R9BB104", "100nF", ["100nF", "0603"],
               "the 74LVC2G14's supply capacitor"),
    "HDR2X10": P("Conn_02x10_Row_Letter_First", "PinHeader_2x10_P2.54mm_Vertical", "C492427",
                 "PZ254V-12-20P", "2x10 2.54mm", ["PZ254V-12-20P"],
                 "the logic-analyser and USB-serial header: every signal over a ground pin"),
    "HOLE": dict(sym=LIB + ":MountingHole", fp=LIB + ":MountingHole_3.2mm_M3", lcsc=None, mpn="",
                 value="M3", match=[], note="a bare hole, for standoffs"),
}
