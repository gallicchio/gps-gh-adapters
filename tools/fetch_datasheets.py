#!/usr/bin/env python3
"""Fetch every datasheet, standard and vendor page the design was checked against into
datasheets/ (which git ignores: they are copyrighted), with a pdftotext copy of each
PDF in datasheets/txt/ for searching.

    python3 tools/fetch_datasheets.py          fetch what is missing
    python3 tools/fetch_datasheets.py --list   print the table, fetch nothing

The table below is the record of where each one came from.  Parts stocked by JLCPCB
are fetched through JLCPCB's file endpoint (keyed by the LCSC code), because LCSC's
own links refuse scripted downloads.  research/PINOUT_EVIDENCE.md quotes the pin
tables these documents give, and says which file each came from.
(Copied from GPiBridge's tools/fetch_datasheets.py; only the table differs.)
"""
import os, re, subprocess, sys, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "datasheets")
sys.path.insert(0, HERE)

UA = "Mozilla/5.0 (X11; Linux x86_64) gps-gh-adapters-datasheets/1.0"
PX = "https://raw.githubusercontent.com/pixhawk/Pixhawk-Standards/master/"

SHEETS = [
    # the standards and vendors' pinouts the wiring comes from
    ("DS-009_Pixhawk_Connector_Standard.pdf", PX + "DS-009%20Pixhawk%20Connector%20Standard.pdf",
     "Pixhawk connector standard: the 10-pin 'full GPS plus safety switch' and 6-pin 'basic GPS' ports"),
    ("ProfiCNC_The-Cube_CarrierBoard_REV_C_Schematic_Prints.pdf",
     "https://github.com/proficnc/The-Cube/raw/master/CarrierBoard/REV_C/Schematic%20Prints.pdf",
     "Cube standard carrier board schematic: GPS1 (8-pin) and GPS2 (6-pin)"),
    ("ProfiCNC_The-Cube_FMU_F7H7_REV_2A_Schematic_Prints.pdf",
     "https://github.com/proficnc/The-Cube/raw/master/FMU_F7H7/REV_2A/Schematic%20Prints.pdf",
     "Cube Orange FMU schematic: the SAFETY input's 1.5 k pull-down, the safety LED's 68 R"),
    # the parts
    ("JST_eGH.pdf", "https://www.jst-mfg.com/product/pdf/eng/eGH.pdf",
     "JST GH series: SMxxB-GHS-TB headers, GHR-xxV-S housings, pin 1"),
    ("JST_SM10B-GHS-TB_C2683602.pdf", "C2683602", "JST GH 10-pin side entry (genuine)"),
    ("JUSHUO_GH125-S08DCA-00_C2886771.pdf", "C2886771", "JUSHUO GH-compatible 8-pin side entry"),
    ("JUSHUO_GH125-S06DCA-00_C2886769.pdf", "C2886769", "JUSHUO GH-compatible 6-pin side entry"),
    ("XC6206P332MR_C5446.pdf", "C5446", "3.3 V LDO"),
    ("B5819W_C8598.pdf", "C8598", "Schottky diode"),
    ("SN74LVC2G14_C37361.pdf", "https://www.ti.com/lit/ds/symlink/sn74lvc2g14.pdf",
     "dual Schmitt inverter: the activity lamps"),
    ("KT-0805G_C2297.pdf", "C2297", "green LED"),
    ("KT-0805Y_C2296.pdf", "C2296", "yellow LED"),
    ("PZ254V-12-20P_C492427.pdf", "C492427", "2x10 2.54 mm header"),
]


def fetch_lcsc(code, path):
    import jlc_api
    part, _ = jlc_api.by_code(code)
    if part is None:
        return "not found at JLCPCB"
    urls = []
    if part.get("dataManualFileAccessId"):
        urls.append("https://jlcpcb.com/api/file/downloadByFileSystemAccessId/%s" % part["dataManualFileAccessId"])
    if part.get("dataManualUrl"):
        urls.append(part["dataManualUrl"])
    return fetch_urls(urls, path)


def fetch_urls(urls, path):
    err = "no URL"
    for u in urls:
        try:
            req = urllib.request.Request(u, headers={"User-Agent": UA, "Accept": "*/*", "Referer": "https://jlcpcb.com/"})
            with urllib.request.urlopen(req, timeout=90) as r:
                data = r.read()
            if data[:4] == b"%PDF":
                open(path, "wb").write(data)
                return None
            err = "not a PDF from %s" % u[:60]
        except Exception as e:
            err = "%s: %s" % (u[:60], e)
    return err


def main():
    if "--list" in sys.argv:
        for name, src, what in SHEETS:
            print("%-44s %-12s %s" % (name, src if not src.startswith("http") else "url", what))
        return 0
    os.makedirs(os.path.join(OUT, "txt"), exist_ok=True)
    bad = 0
    for name, src, what in SHEETS:
        path = os.path.join(OUT, name)
        if not (os.path.exists(path) and os.path.getsize(path) > 5000 and open(path, "rb").read(4) == b"%PDF"):
            err = fetch_urls([src], path) if src.startswith("http") else fetch_lcsc(src, path)
            print("%-44s %s" % (name, "fetched" if err is None else "FAILED: " + err))
            bad += err is not None
        txt = os.path.join(OUT, "txt", re.sub(r"\.pdf$", ".txt", name))
        if os.path.exists(path) and not os.path.exists(txt):
            subprocess.run(["pdftotext", "-layout", path, txt], capture_output=True)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
