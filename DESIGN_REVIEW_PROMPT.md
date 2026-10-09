# Design review brief: gps-gh-adapters rev A

**Nothing you say in the chat will be read or kept. Your review exists only if it is a file
in your directory.** Create `design_review_<YourName>/` at the top of this repository and
write your report as `design_review_<YourName>/DESIGN_REVIEW_<YourName>.md`. Creating that
directory and writing into it is required; it is not a change to the project. Write your
verdict and your findings table into the report first, then fill in the details.

## 0. Ground rules

- Do not modify anything outside your directory. To try a change, copy what you need
  into your directory (or a temporary place) and work there. Do not run `build.py`: it
  rewrites the files under review.
- Everything the build makes is committed: the schematics and boards (`hardware/`), the
  netlists, ERC and DRC results (`hardware/*/checks/`), the JLCPCB releases
  (`mfg/release/*/`) and the documents (`docs/`). Nothing has to be built to review it.
- Datasheets and vendor manuals are not in git (`datasheets/` is ignored). The pin tables
  you need are quoted, with their URLs, in `research/PINOUT_EVIDENCE.md`. Fetch any source
  yourself if you doubt a quotation.
- Settle disagreements with the datasheet or the standard, not by majority or memory.

## 1. What the boards are for

A JST-GH cable has a plug on both ends; only a GH header on a board mates with one.
These boards let a GPS with one pin count plug into a flight controller's GPS port with
another, using the GPS's own cable on one side and a straight N-to-N GH cable on the other.

- **HOLYBRO 10 TO CUBE 8** (`hardware/GPS_10to8/`): a 10-pin Pixhawk DS-009 "GPS + safety
  switch" header (J1) to an 8-pin CubePilot GPS1 header (J2). Pins 1-7 are joined straight
  across, and 10-pin GND (pin 10) to 8-pin GND (pin 8). BUZZER- (pin 9) is left open. An
  XC6206 3.3 V regulator feeds J1's pin 8 (VDD_3V3) through a B5819W, so that a Holybro
  GPS's safety switch and its LED work on a Cube, whose GPS1 has no 3.3 V.
- **GPS ANY-TO-ANY** (`hardware/GPS_AnyToAny/`): 10, 8 and 6-pin headers on each side, all
  bused by signal; a 2x10 2.54 mm header (J7) with every signal over a ground; lamps for
  5V, 3V3, TX and RX. The TX and RX lamps are 1 k + LED from VDD_3V3 into the line, so
  they light while the line is low. The same regulator feeds pin 8.

## 2. The claim to break

"Every pin of every port is on the right net, both boards will work first time when
JLCPCB assembles them from the release as it stands, and the silkscreen tells a user
everything they need without the schematic." The board's own numbers:

- ERC 0 and DRC 0 at every severity with schematic parity (`hardware/*/checks/`);
- `tools/check_pinout.py` reports 0 problems: 18 pins on the 10-to-8, 58 on the hub;
- the releases' gates passed (`mfg/release/*/FABRICATION_NOTES.txt`).

## 3. What to attack

1. **The pin tables** (`gen/pinout.py`, `docs/PINOUTS.md`) against the primary sources in
   `research/PINOUT_EVIDENCE.md`:
   - DS-009;
   - DS-010's reference schematic;
   - the Cube carrier REV C schematic (P107/P109);
   - the Cube Orange FMU schematic;
   - ArduPilot's IOMCU hwdef;
   - Holybro's tables.
   Above all, the TX/RX convention and where ground sits on each port.
2. **The VDD_3V3 feed.** Is feeding about 3.05 V into a 10-pin GPS's pin 8 right for every
   case?
   - a Holybro V1 GPS with a switch;
   - a V2 GPS whose pin 8 is not connected;
   - a 10-pin flight controller that drives its own 3.3 V onto the same pin (on the hub,
     or the 10-to-8 used backwards).
   Is the B5819W enough isolation? Reverse leakage; the drop at the LED's current.
3. **The lamps' load on the UART lines** (about 1 mA, only while low). Is there a GPS
   or flight controller whose driver would not tolerate it? Note the 220 R series
   resistors in DS-010's reference design.
4. **The headers:**
   - footprints: KiCad's JST GH SMxxB-GHS-TB, with the 8 and 6-pin mounting pads stretched
     0.3 mm for JUSHUO's GH125 parts;
   - the parts ordered (`gen/parts.py`);
   - where the board edge sits relative to the mating face;
   - whether a GHR plug seats and latches.
5. **JLCPCB:**
   - the CPL rotations and the datum shifts (`PLACEMENT_CHECKS.txt`, `mfg/jlc_rotation.py`);
   - the BOM codes against their descriptions;
   - anything that would stop the assembly line.
6. **The silkscreen** (`docs/images/*_pcb_front.png`, `*_pcb_back.png`): is any label
   ambiguous, misleading or wrong? Does every pin have its own label?
7. **What would make a board dead on arrival** that the author has not listed (see
   `CLAUDE_CODE_CHAT.md`, the end of the response to P1).

## 4. The standard

The rules are in the `CLAUDE_PCB.md` that the author follows. Its points that apply here:
- every pin of every connector labelled beside it;
- connector names big and by their connector, with their limits;
- nothing on the silkscreen overlapping anything, and nothing under 0.8 mm text or
  0.15 mm lines;
- every LCSC code checked against its description and its land pattern;
- no hand soldering;
- fiducials and layer markers;
- one source of truth for every fact (the pin tables);
- reproducible, deterministic builds with relative paths only.

## 5. The tools (read-only use is fine)

| command | what it does | writes |
|---|---|---|
| `GPS_ADAPTER_BOARD=cube python3 tools/check_pinout.py` | every port pin against `gen/pinout.py` (`any` for the hub) | nothing |
| `GPS_ADAPTER_BOARD=cube python3 tools/pcb_check.py` | KiCad DRC, every severity, parity | `hardware/<board>/checks/drc.json` (copy the board first) |
| `python3 mfg/jlc_rotation.py` | self-test of the rotation rules | nothing |
| `python3 tools/jlc_api.py C2683602` | JLCPCB stock and price for a code | its cache |

## 6. Already known

- Placement rotations of the GH headers, the B5819W and the 2x10 header are predicted
  from JLCPCB's drawings, not yet seen in a preview.
- CubePilot's pages for the Mini and Cube Red carriers swap GPS1's TX and RX in their
  tables. The REV C carrier schematic, which the author follows, does not.
- The 8 and 6-pin headers are GH-compatible clones; JST's own 8-pin side-entry header is
  out of stock at JLCPCB.
