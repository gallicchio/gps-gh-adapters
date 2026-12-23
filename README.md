# gps-gh-adapters

JST-GH adapter boards for plugging serial GPS units into flight controllers whose GPS
port has a different pin count: Holybro's 10-pin and 6-pin GPS cables, CubePilot's 8-pin
GPS1 and 6-pin GPS2, Pixhawk 6X/6C 10-pin GPS1 and 6-pin GPS2.

A JST-GH cable has a plug (a GHR housing) on both ends, and the only part that mates
with a GH plug is a GH header soldered to a board. So there is no "gender changer"
cable, and the usual fix is to hack a cable together. These boards are that missing piece.
You plug the GPS's own cable into one header, and a straight N-to-N GH cable (bought
ready-made) from the other header to the flight controller.

Two boards, rev A, made by one build (`build.py`). Both are designed for JLCPCB to
assemble completely, with nothing to solder by hand:

| | HOLYBRO 10 TO CUBE 8 (`GPS_10to8`) | GPS ANY-TO-ANY (`GPS_AnyToAny`) |
|---|---|---|
| for | the everyday case: a Holybro 10-pin GPS on a Cube Orange's GPS1 | the bench: any port to any port, and a look at the signals |
| headers | 10-pin JST SM10B (GPS side), 8-pin GH (to the Cube) | 10, 8 and 6-pin GH on each side; a 2x10 2.54 mm header |
| also | 3.3 V on the 10-pin's pin 8, so a Holybro safety switch works on a Cube | the same 3.3 V; lamps for 5V, 3V3, TX and RX |
| size | 28 x 39.2 mm, 2 layers | 44 x 93 mm, 2 layers, four M3 holes |
| order | 5 boards, all 5 assembled: about $24 before shipping and duty | 5 boards, 2 assembled: about $35 |

![HOLYBRO 10 TO CUBE 8](docs/images/GPS_10to8_3d_iso.png)

| front | back |
|---|---|
| ![front](docs/images/GPS_10to8_pcb_front.png) | ![back](docs/images/GPS_10to8_pcb_back.png) |

![GPS ANY-TO-ANY](docs/images/GPS_AnyToAny_3d_iso.png)

| front | back |
|---|---|
| ![front](docs/images/GPS_AnyToAny_pcb_front.png) | ![back](docs/images/GPS_AnyToAny_pcb_back.png) |

## The pinout in one table

`docs/PINOUTS.md` has every port pin by pin. It is generated from `gen/pinout.py`, which
also draws the schematics, labels the silkscreen and checks the netlists. The sources are
quoted in `research/PINOUT_EVIDENCE.md`: the Pixhawk connector standard DS-009, its DS-010
reference schematic, the Cube carrier board's schematic (REV C), the Cube Orange FMU
schematic, ArduPilot's hwdef files, and Holybro's and CubePilot's documentation.

| pin | 10-pin (DS-009 "GPS + safety") | 8-pin (Cube GPS1) | 6-pin (DS-009 basic; Cube GPS2) |
|---|---|---|---|
| 1 | +5 V | +5 V | +5 V |
| 2 | FC TX | FC TX | FC TX |
| 3 | FC RX | FC RX | FC RX |
| 4 | I2C SCL | I2C SCL | I2C SCL |
| 5 | I2C SDA | I2C SDA | I2C SDA |
| 6 | SAFETY SW | SAFETY SW | GND |
| 7 | SAFETY LED | SAFETY LED | |
| 8 | VDD_3V3 | GND | |
| 9 | BUZZER- | | |
| 10 | GND | | |

Things that are easy to get wrong, and that the boards and their labels get right:

- **TX and RX** are named as the flight controller sees them, the way Pixhawk, CubePilot and
  ArduPilot print them: pin 2 is the FC's TX. Holybro's GPS tables name the *same wires*
  from the GPS's side (pin 2 "RX (in)", pin 3 "TX (out)"). Map pins by number, never by
  the words, or you swap the lines. The silkscreen says "FC TX" and "FC RX".
- **Ground moves:** it is pin 10 on the 10-pin, pin 8 on the 8-pin and pin 6 on the 6-pin.
  If you join pin 8 to pin 8, the GPS's 3.3 V pin is tied to ground.
- **The Cube's GPS1 has no 3.3 V.** A 10-pin GPS uses pin 8's 3.3 V for its safety
  button, its LED and its LED-driver chip (DS-010's reference design). The Cube's SAFETY
  input has a 1.5 k pull-down and reads the button as pressed when the GPS pulls it up to
  3.3 V. So both boards make 3.3 V for pin 8 with an XC6206 regulator, through a Schottky
  diode. The diode stops the regulator from driving a 10-pin flight controller's own 3.3 V
  when one is plugged in (about 3.05 V on our side, 3.3 V on theirs). Only Holybro's V1
  M8N/M9N/M10 and the original H-RTK F9P Rover Lite, Helical and Base use pins 6-9; on the
  current V2 modules they are not connected, and the 3.3 V is harmless.
- **The buzzer** (10-pin pin 9) has nowhere to go on a Cube's GPS1. The Cube's buzzer is
  driven from the carrier board. It is left open, and the GPS's buzzer stays silent.
- **Cables:** use straight GH cables (pin 1 to pin 1), as Holybro and CubePilot ship them.

## The case these were made for: Holybro H-RTK F9P on a Cube Orange

Both Holybro H-RTK F9P units in use here go through HOLYBRO 10 TO CUBE 8 to the Cube's GPS1. The
sources are Holybro's F9P pages (`research/PINOUT_EVIDENCE.md`, Q5).

| | H-RTK F9P Helical (SKU12018) | H-RTK F9P Rover Lite (SKU12017, 10-pin) | H-RTK ZED-F9P Rover (SKU12054, 10-pin) |
|---|---|---|---|
| its connector | a 10-pin GH **header** on the case (5V RX TX SCL SDA KEY LED 3V3 BUZ- GND) | a 26 cm pigtail with a 10-pin GH plug | a 40 cm pigtail with a 10-pin GH plug |
| into the adapter's J1 with | its own 10-pin to 10-pin cable (150 or 400 mm, in the box) | its pigtail | its pigtail |
| GNSS on the UART (Cube SERIAL3), RTK corrections over it | yes | yes | yes |
| compass on I2C | yes (IST8310) | yes (IST8310) | yes (RM3100) |
| RGB status LED (I2C) | yes | yes | yes (IS31FL3195: ArduPilot 4.4 or later) |
| safety switch and its LED | **yes**, from the adapter's 3.3 V on pin 8 | **yes**, the same | none fitted: set `BRD_SAFETY_DEFLT` = 0 |
| its buzzer | silent: a Cube's GPS1 has no buzzer line | silent | none fitted |
| 5 V current | about 250 mA (Holybro): the board's 0.5 mm tracks, two vias and the GH contacts carry over 1 A | same | same |

Holybro itself says the Rover Lite's 10-pin connector is "not compatible with CubePilot". Its
own Cube advice is the 6-pin GPS2 port, with a 10-to-6 cable (the Helical has one in the box) or
the "2nd GPS" version. That route needs no adapter but loses the safety switch. The adapter keeps
the switch and lets the GPS use GPS1, which ArduPilot already expects (SERIAL3, protocol 5).

**RTK yaw (moving baseline) needs both ports**, one F9P on GPS1 and one on GPS2. With two
Helicals on a Cube Orange:
- **Helical A** goes to GPS1 (SERIAL3) through HOLYBRO 10 TO CUBE 8. It is the moving-baseline
  base: `GPS1_TYPE` = 17 (`GPS_TYPE` before ArduPilot 4.6).
- **Helical B** goes to GPS2 (SERIAL4) with its own 10-to-6 cable from the box. It is the
  rover: `GPS2_TYPE` = 18 (`GPS_TYPE2` before 4.6).
- Also set `GPS_AUTO_CONFIG` = 1, `GPS_AUTO_SWITCH` = 1 (not 2), and `EK3_SRC1_YAW` = 2, or
  3 for compass fallback.
- Set the antenna offsets as ArduPilot's "GPS for Yaw" page describes.

ArduPilot carries the moving-baseline RTCM between the two units through the Cube, so no
cable is needed between their UART2 ports. With a crossover cable there instead, set
`GPS_DRV_OPTIONS` = 1. Both compasses work: one on each port's I2C bus.
(https://ardupilot.org/copter/docs/common-gps-for-yaw.html)

Before the first flight, `HANDBOOK.md` section 2: check with a meter that the cable is
straight and that pin 8 is not on ground.

## Here3, Here3+, Here4 and other DroneCAN GPS units

These are not serial GPS units: they are DroneCAN, with a 4-pin JST-GH CAN connector.
They need no adapter. Plug them into a flight controller's CAN1 or CAN2 port, which is
the same 4-pin GH on Holybro and CubePilot boards (DS-009: 1 +5 V, 2 CAN_H, 3 CAN_L,
4 GND), with any straight 4-pin GH cable. Only CubePilot's older Here2 (and Here+) is a
serial/I2C GPS with the 8-pin connector. The Here4's 10-pin module connector and the
6-pin "UART" on its breakout are not a documented plug-in serial GPS mode.

## Using them

**HOLYBRO 10 TO CUBE 8.**
1. The GPS's 10-pin plug goes into J1, on the edge labelled GPS 10-PIN.
2. An 8-pin GH cable goes from J2 to the Cube's GPS1.
3. In ArduPilot, GPS1 is SERIAL3, which defaults to GPS.

The board also works backwards: an 8-pin GPS (a Here2 in serial mode) on J2, with J1 cabled
to a Pixhawk's 10-pin GPS1.

**GPS ANY-TO-ANY.**
- Put the GPS on any header on the left and the flight controller on any header on the right.
  Electrically all six headers are one, so two of the same size also make a pass-through tap.
- J7 brings every signal out over a ground pin, for a logic analyser.
- A 3.3 V USB-serial cable on J7 can stand in for the flight controller, so you can configure
  a GPS with u-center: its TX to TX, its RX to RX, ground to GND. Unplug the flight
  controller first; the cable's 5 V can power the GPS through J7's 5V pin.
- The lamps: 5V means the port is powered; 3V3 means pin 8 has 3.3 V; TX and RX light while
  their line is low, so they flicker as bytes go by. Each lamp draws about 1 mA from the
  line's driver while the line is low and nothing while it is high.

`HANDBOOK.md` covers what to check when the boards arrive.

## Ordering (JLCPCB)

`ORDER.md` is the step-by-step list for the upload.

`mfg/release/GPS_10to8/` and `mfg/release/GPS_AnyToAny/` each hold one complete order:
- the Gerber zip;
- the BOM;
- `*_cpl_jlcpcb_upload.csv` (rotations corrected for JLCPCB's library, parts moved to their
  library's origins);
- `PLACEMENT_CHECKS.txt`, the parts to look at in JLCPCB's placement preview;
- `FABRICATION_NOTES.txt`, what to tick on the order form and the cost estimate.

Settings: 2 layers, 1.6 mm, lead-free HASL, green, economic PCBA on the top side. Nothing
is placed on the back.

The 10-pin header is genuine JST (SM10B-GHS-TB). JST's 8-pin side-entry header is out of
stock at JLCPCB, so the 8 and 6-pin headers are JUSHUO's GH-compatible GH125 parts. Their
mounting pads sit 0.3 mm further forward than JST's, and our footprints' pads are 0.3 mm
longer, so either solders.

## Building

`python3 build.py` makes everything from the sources in `gen/`:
- the library;
- both schematics, with ERC and the pinout check;
- both boards, with DRC at every severity;
- both releases;
- the documents and renders.

It needs KiCad 10 (`tools/kienv.py` finds it), Inkscape, and network access to JLCPCB's
parts API and EasyEDA. Everything it makes that you need to review or order is committed.
The steps, and how to run one of them or one board, are listed at the top of `build.py`.

| where | what |
|---|---|
| `gen/pinout.py` | the pin tables: the one source of truth |
| `gen/parts.py` | every part, with its LCSC code and why |
| `gen/schematic.py`, `gen/board.py`, `gen/silk.py`, `gen/library.py` | the generators |
| `tools/check_pinout.py` | every port pin in the netlist against `gen/pinout.py` |
| `hardware/` | the KiCad projects and the vendored library |
| `mfg/` | the JLCPCB release and its checks |
| `research/PINOUT_EVIDENCE.md` | the pin tables as their sources print them |
| `docs/` | PINOUTS.md, schematics (PDF), renders |
| `CLAUDE_CODE_CHAT.md` | how the design was made: every prompt and response |

## Design rules

The documents and code here cite `CLAUDE_PCB.md` by section number. That file is now
[ai-pcb-design](https://github.com/gallicchio/ai-pcb-design), a public guide to the lessons of
these boards; its [LEGACY.md](https://github.com/gallicchio/ai-pcb-design/blob/main/LEGACY.md)
says where each old section went.

## Licence

Hardware: CERN-OHL-P-2.0. Scripts: MIT. See `LICENSE`. KiCad's library parts are
CC-BY-SA 4.0 with the KiCad libraries' exception (`hardware/lib/README.md`).

By Jason Gallicchio and Claude, 2026.
