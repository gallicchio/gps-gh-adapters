# CLAUDE_CODE_CHAT.md

Every prompt, verbatim (minor typos fixed), followed by the response, with the real time
range of the work (CLAUDE_PCB.md section 1).

---

## P1 (2026-10-08, 23:38 PDT)

> I have several Holybro serial GPS units, including some nice F9P ones. I also have some
> CubePilot units like Here3 and Here4. I often want to use them on a Cube Orange flight
> controller. But Holybro ones have either a 10 pin or a 6 pin connector. And the CubePilot
> ones have, I believe 8 pins. I want you to make one or more converter boards to allow
> either GPS with any of the 3 connector types to plug into a flight controller with any of
> the 3 connector types. One board that does any-to-any would be good to have around for
> debugging. The most common case is a Holybro 10-pin GPS to a CubeOrange flight
> controller's 8-pin (I think) GPS1, so make a second board for at least that. I understand
> that going to fewer pins means loss of I2C or "arm button" or "beeper" functionality, but
> that's fine for this use. Start a new git project in ~/mudd/pcbs, which will eventually be
> pushed as https://github.com/gallicchio/whatever-you-call-it. This should actually be one
> of the simplest PCBs you've designed. Getting the wiring right and capturing maximal
> information on the silkscreen will be the most important things. I can buy a JST-GH cable
> that is N-pin to N-pin N=6,8,10. But I don't want to make my own cable with different N's
> on each side. One problem that is motivating these PCBs is that there's no simple JST-GH
> gender changer -- all I can get to plug into a GH cable is a surface-mount GH receptacle.
> This is great for you designing a PCB, but it's been impossible for me who just wants to
> take a plug coming off of a Holybro GPS and plug it into the Cube Orange. Most
> importantly, follow all of the relevant advice in ~/OpticsPCBs/CLAUDE_PCB.md.

### P2 (2026-10-08, about 23:55 PDT, sent while P1's work was running)

> You should also be recording all of my prompts and all of your responses in a
> CLAUDE_CHAT.md like in the other projects. This is going to be an open source project
> with permissive license. The board should have the github page for the project if it can
> fit, even if it's very small. It would be nice if all pins of each connector could be
> labeled, again even if the labels are small. I'm just sick of looking this up over and
> over again to bodge together some strange cable that's actually a surface-mount GH
> receptacle on one side.

### Response to P1 and P2 (2026-10-08 23:38 PDT - 2026-10-09 01:05 PDT)

Two boards, rev A. Both are designed and checked, with JLCPCB releases ready to upload.
Nothing has been ordered, pushed or shared. The repository is
`~/mudd/pcbs/gps-gh-adapters` (its own git repository, committed as I went), to become
github.com/gallicchio/gps-gh-adapters.

- This file is the chat log. It is called `CLAUDE_CODE_CHAT.md`, the name GPiBridge,
  OWLternating Current and the OpticsPCBs boards use; say if you want `CLAUDE_CHAT.md`.
- Licence: CERN-OHL-P-2.0 for the hardware, MIT for the scripts (`LICENSE`,
  `LICENSE-HARDWARE.txt`), as GPiBridge.
- The URL is on the front of both boards (0.8 mm text) and on the back, with a QR code.
  Every pin of every connector has its own label beside it on the front. The back repeats
  them with pin numbers and longer names.

#### What I found first (research/PINOUT_EVIDENCE.md quotes every source)

| question | answer | source |
|---|---|---|
| Cube Orange GPS1 | **8-pin** GH: 5V, TX, RX, SCL, SDA, SAFETY, SAFETY-LED, GND. **No 3.3 V pin.** GPS2 is 6-pin | Cube carrier REV C schematic, P107/P109 |
| Holybro 10-pin | Pixhawk DS-009 "GPS + safety": 5V, TX, RX, SCL, SDA, SW, LED, **VDD_3V3**, BUZZER-, GND | DS-009; Holybro tables |
| 6-pin | DS-009 "basic GPS": pins 1-5, GND | DS-009 |
| TX/RX naming | Pixhawk, Cube and ArduPilot name pin 2 the FC's TX; **Holybro names the same pin "RX (in)"**, from the GPS's side. Same wire | DS-009; Holybro |
| safety button | pressed = pulled **up to 3.3 V** (1.5 k pull-down in the Cube; ArduPilot IOMCU `PULLDOWN`). CubePilot's own table ("shorted to GND") is wrong | Cube Orange FMU schematic; ArduPilot hwdef |
| what pin 8 powers | the GPS's switch, its LED and its I2C LED-driver chip | DS-010 reference schematic |
| Here3, Here3+, Here4 | **DroneCAN only, 4-pin CAN.** No adapter needed: any straight 4-pin GH cable to CAN1/CAN2, same on Holybro and Cube | CubePilot manuals |
| your premise "lose I2C" | you lose nothing on I2C: pins 4-5 are on all three ports. Going to 8-pin loses only VDD_3V3 (which I put back) and the buzzer; going to 6-pin also loses the switch and LED | the tables above |

#### The two boards

| | HOLYBRO 10 TO CUBE 8 | GPS ANY-TO-ANY |
|---|---|---|
| headers | J1 10-pin (genuine JST SM10B), J2 8-pin (JUSHUO GH125) | 10/8/6-pin a side; 2x10 2.54 mm J7 |
| wiring | pins 1-7 straight; 10-pin GND (10) to 8-pin GND (8); BUZZER- open | every pin to its signal's bus line |
| extra | XC6206 3.3 V + B5819W into J1 pin 8 | the same; 5V, 3V3, TX, RX lamps |
| size | 28 x 39.2 mm, 2 layers | 44 x 93 mm, 2 layers, 4 M3 holes |
| JLCPCB | 6 placements, 2 Extended; 5 boards, 5 assembled, ~$24 | 19 placements, 4 Extended; 5 boards, 2 assembled, ~$35 |
| checks | ERC 0, DRC 0 (every severity, parity), pinout 18/18, silkscreen 0 | ERC 0, DRC 0, pinout 58/58, silkscreen 0 |

![10 to 8](docs/images/GPS_10to8_3d_iso.png)

| front | back |
|---|---|
| ![](docs/images/GPS_10to8_pcb_front.png) | ![](docs/images/GPS_10to8_pcb_back.png) |

![any to any](docs/images/GPS_AnyToAny_3d_iso.png)

| front | back |
|---|---|
| ![](docs/images/GPS_AnyToAny_pcb_front.png) | ![](docs/images/GPS_AnyToAny_pcb_back.png) |

#### Decisions, with the trade-off

| decision | why | cost |
|---|---|---|
| put 3.3 V on the 10-pin's pin 8 (XC6206 + Schottky) | without it, a Holybro GPS's safety switch, its LED and its LED-driver chip are dead on a Cube, and an unpowered chip sits on the I2C bus. The Schottky keeps the regulator off a 10-pin FC's own 3.3 V, so the board also works backwards | 4 Basic parts, about $0.20 a board; pin 8 gets ~3.05 V, not 3.3 |
| JUSHUO GH clones for 8 and 6 pins | JST's own SM08B is out of stock at JLCPCB (0), its SM06B nearly (118). Signal pads identical to JST's; the mounting pads were 0.3 mm off, so I stretched ours to take either part | a clone, not JST; the 10-pin is genuine JST |
| side-entry headers at opposite edges | the dongle lies in line with the cables | the order reversal: two vias a net (below) |
| copper planned by hand, no router | two headers on one side always meet in reverse order. Each net goes down its own column on the bottom layer. The second header's rows sit half a pitch off the first's, so every crossing clears by 0.225 mm. SDA, the middle pin, needs no via | none |
| passive TX/RX lamps on the hub, not a 74LVC2G14 | the gate's VCC pin sits between its outputs, so its supply had no way out through the bus columns. An R + LED from 3.3 V into the line lights while the line is low | ~1 mA load on a line, only while it is low |
| J7's signals on its even pins | turned so the signal row faces the bus, the footprint puts pin 2 on the left, so the signals read 5V, TX ... GND left to right over a ground row | pin 1 of J7 is a ground pin |
| board sizes | room for every label, a notes band, and a via-free band for the QR code on the back | bigger than strictly needed |

#### Self-critical review: the likeliest reasons a board would not work

| risk | how likely | what mitigates it |
|---|---|---|
| a **reversed GH cable** (pin 1 to pin N) puts 5 V on ground and reverse-powers the GPS | the biggest real-world risk | "GH CABLES: STRAIGHT, PIN 1 TO PIN 1" on the board; `HANDBOOK.md` meter check before power |
| JLCPCB places a GH header turned round | low | rotation 0 predicted from their own drawings (pads, mounting pads, pin-1 dot all agree); `PLACEMENT_CHECKS.txt` says what to look for in the preview |
| the JUSHUO 8-pin's latch does not grip a Holybro/CubePilot plug well | low | GH-compatible part, widely used; genuine JST would cost a re-spin when JLCPCB has it |
| TX/RX swapped on your carrier board | very low for the standard carrier | the wiring follows the REV C schematic and DS-009. Two CubePilot web pages (Mini, Cube Red carriers) show TX/RX swapped in their tables; the hub's J7 lets a logic analyser settle it in a minute |
| D1 placed backwards | low | only the 3.3 V on pin 8 would go missing (the switch); nothing is damaged |
| a GPS's TX too weak for the hub's lamp | very low | 1 mA while low; a 1 k series resistor in a GPS still leaves a valid low (~0.55 V) |
| a USB-serial cable's 5 V on J7 fighting the FC's 5 V | user error | "UNPLUG THE FLIGHT CONTROLLER FIRST" on the board and in the README |

#### Also done
- `build.py` makes everything in 43 s, deterministically (rebuilds are byte-identical,
  Gerber zips included).
- `tools/check_pinout.py` checks every port pin in each netlist against `gen/pinout.py`,
  and the release refuses to run if it fails.
- `docs/PINOUTS.md` is generated from the pin tables, with drawings of each header and plug.
- `HANDBOOK.md` covers checks on arrival; `DESIGN_REVIEW_PROMPT.md` is a brief for outside
  reviewers.
- The lessons are added to `~/OpticsPCBs/CLAUDE_PCB.md`, uncommitted (shared repository):
  - same-side headers reverse order;
  - knockout QR codes;
  - the text-stroke clamp;
  - JLCPCB's GH stock;
  - vendor tables against schematics;
  - deterministic Gerbers;
  - open source by default.

#### For you to decide (also in the gitignored `QUESTIONS.md`)
1. Quantities: as above, or more of the 10-to-8?
2. Push to github.com/gallicchio/gps-gh-adapters when you are ready (I have not).
3. `CLAUDE_CHAT.md` or `CLAUDE_CODE_CHAT.md`?
4. In JLCPCB's preview, look at J1/J2 (and J1-J7 on the hub) and D1. Nothing is on the back.

---

## P3 (2026-10-09, about 02:25 PDT)

> Quantities are fine. Don't push. I'll push after I order. I want to make sure that this
> will work for my most common case, which is a Holybro H-RTK F9P Helical and a Holybro
> H-RTK F9P Rover, each going to a Cube Orange.

### Response (02:25 - 02:38 PDT)

Not pushed; nothing will be until you say. Quantities stay as they are.

**Yes, the HOLYBRO 10 TO CUBE 8 board works for both, on the Cube's GPS1.** I checked it against
Holybro's own pages and drawings for these units, which the research had already saved (README,
new section "The case these were made for"):

| | Helical (SKU12018) | Rover Lite (SKU12017) | ZED-F9P Rover (SKU12054) |
|---|---|---|---|
| connector | 10-pin GH header on the case; the box has 10-to-10 cables (150, 400 mm) and a 10-to-6 | 10-pin pigtail | 10-pin pigtail |
| pins 1-5, 10 | Pixhawk standard: through the adapter as is | same | same |
| pins 6-8 (switch, its LED, 3V3) | used: the switch and LED work from the adapter's 3.3 V | used: same | not connected: no switch; set `BRD_SAFETY_DEFLT` = 0 |
| pin 9 (buzzer) | silent on a Cube | silent | not connected |
| current | about 250 mA | about 250 mA | about 250 mA |

- "H-RTK F9P Rover" is two products: the **Rover Lite** of the original series (with a safety
  switch) and the newer **ZED-F9P Rover** with the RM3100 compass (no switch). The adapter
  suits both. Only the safety-switch line in the table differs.
- Holybro writes of the Rover Lite's 10-pin version: "Connector not compatible with
  CubePilot". This board is the missing piece for exactly that.
- **Current:** Holybro rates these units at about 250 mA, not the 150 mA I had assumed. The
  board carries it easily: the 5 V path is 0.5 mm wide with two vias, about 15 mOhm, a 4 mV
  drop; the GH contacts are rated 1 A. I corrected the number in the schematic's note and the
  comments. The boards themselves are unchanged and the rebuilt files are identical.
- **TX/RX:** the Helical's header and Holybro's tables say pin 2 "RX (in)", which is the same
  wire as the Cube's pin 2 "TX". The adapter joins pin 2 to pin 2, so it is right.
- **ArduPilot:** GPS1 is SERIAL3, protocol 5 (GPS) by default; auto-configuration handles the
  F9P at its 115200 default. RTK corrections from the ground station go to the GPS over the
  same UART. The compass is on GPS1's I2C. The ZED-F9P Rover's LED driver (IS31FL3195) needs
  ArduPilot 4.4 or later.
- **The buzzer:** the GPS's buzzer stays silent because a Cube's GPS1 has no buzzer line. On a
  standard or ADS-B carrier, the Cube's own tones come from its USB/HMI port's buzzer output;
  the Kore carrier has one on board. Do not join the GPS's pin 9 to that output: it is a
  battery-voltage piezo driver, not the open-drain sink the GPS expects.
- **One thing to know about the Helical:** it ships with a 10-to-6 cable, so on a Cube it can
  also go straight to GPS2 with no adapter (Holybro's own advice), at the cost of the safety
  switch.
- **One open risk** (already in the review table): two CubePilot web pages (the Mini and Cube
  Red carriers) print GPS1's TX and RX swapped. The standard carrier's schematic, its own page,
  the Kore page, ArduPilot and PX4 all agree with the adapter. If yours is a Mini carrier, check
  it on the hub's J7 before trusting the 10-to-8.

Which Rover is it, and which carrier board are your Cubes on (standard, ADS-B, Kore or Mini)?
Neither changes the boards; they decide the switch setting and whether the TX/RX caveat applies.

---

## P4 (2026-10-09, about 14:35 PDT)

> I have answered in ANSWERS.md. Take it all the way such that I can upload the board or boards.

ANSWERS.md (gitignored; the answers, verbatim, against the questions in QUESTIONS.md):

> 1. Quantities. Yes, go with what you assumed.
> 2. I do want an any-to-any board. At least for debugging. Maybe not for the drone. The power,
>    TX, and RX should work any-to-any. It would be nice is the compass worked where applicable.
>    The other things are less important if they end up making it too complicated.
> 3. If CLAUDE_CODE_CHAT.md is the name the other projects use, keep it.
> 4. I have created https://github.com/gallicchio/gps-gh-adapters and git cloned gps-gh-adapters
>    into a new subdirectory. Do whatever you need to do to move that git info into the top
>    directory, such that the one you've been working on becomes the repo. Then you can remove
>    the newly-empty subdirectory. You can commit, but I'll push.
> 5. Mask colour: green (yes).
> 6. Which "H-RTK F9P": I have mostly the "Holybro H-RTK F9P Helical" units, but one Holybro
>    H-RTK F9P Rover Lite, probably original. If the details matter, it means you're caring too
>    much about the safety switch and other stuff. Power, ground, TX, RX, and compass are the most
>    important ones.
> 7. Which carrier are the Cube Oranges on? Usually ADS-B. If you write "TX from FC", I will
>    assume that that is the line that is driven from the flight controller and looked at by the
>    GPS.

### P4a (sent while P4's work was running)

> Even though the Helical can be plugged into GPS2, to do RTK Yaw, I need one into GPS1 and one
> into GPS2.

### Response (14:35 - 14:55 PDT)

**Both boards are ready to upload.** `ORDER.md` is the list. Each release folder's
`UPLOAD_CHECK.txt` reads READY TO UPLOAD.

| | folder | boards / assembled | about |
|---|---|---|---|
| HOLYBRO 10 TO CUBE 8 | `mfg/release/GPS_10to8/` | 5 / 5 | $24 |
| GPS ANY-TO-ANY | `mfg/release/GPS_AnyToAny/` | 5 / 2 | $34 |

- **The repository.** Your clone had no commits, so instead of copying its `.git` over this
  one (which would have lost the history) I gave this repository its settings:
  - the branch renamed `master` -> `main`;
  - remote `origin` = `git@github.com:gallicchio/gps-gh-adapters.git`, with `main` tracking
    `origin/main`, as your clone had;
  - the empty clone removed.
  Nothing is pushed. The first push is yours: `git push -u origin main`, then
  `git push --tags` once you tag the order.
- **Your priorities against the boards.** Power, ground, TX, RX and I2C (compass) are on pins 1-5
  and ground of every port, and both boards carry them. The any-to-any joins them between
  every pair of its six headers, so the compass works wherever both ends have I2C, which is
  every port. Nothing about the safety switch can disturb them:
  - its 3.3 V comes from its own regulator, through a diode, onto pin 8 only.
  I left it in; no change to the boards.
- **Your ADS-B carrier.** CubePilot says its connections are the standard carrier's, which is
  what the adapter follows. The TX/RX caveat (Mini and Cube Red carrier pages) does not apply.
  The silkscreen's "FC TX" means what you said: driven by the flight controller, read by the GPS.
  "FC RX" is driven by the GPS. The back says it in words: "TX: FC TO GPS", "RX: GPS TO FC".
- **RTK yaw.** Two Helicals on one Cube Orange:
  - **A** on GPS1 through the 10-to-8 board, as the moving-baseline base: `GPS1_TYPE` = 17.
  - **B** on GPS2 with its own 10-to-6 cable from the box, as the rover: `GPS2_TYPE` = 18.
  - `GPS_AUTO_SWITCH` = 1 and `EK3_SRC1_YAW` = 2 or 3.
  - ArduPilot relays the moving-baseline RTCM through the Cube, so no cable between the units'
    UART2 ports.
  - Each Helical's compass is on its own port's I2C bus, so the two never collide.
  The README has the details with ArduPilot's page. The Rover Lite has only its 10-pin pigtail.
  To put it on GPS2 you would need a 10-to-6 adapter: the any-to-any board does it (J1 to J6).
  A small dedicated 10-to-6 board is a short job if you want one for the drone.
- **The upload-readiness pass (new `mfg/upload_check.py`, run by `build.py`).** It reads each
  release folder back and checks:
  - every layer and both drill files are in the zip;
  - the job file says 2 layers, 1.6 mm, and the right size;
  - the outline from the Edge.Cuts Gerber;
  - PTH and NPTH hole counts against the board (21 and 0; 85 and 4);
  - one paste opening per SMD pad (31; 85), and the bottom paste empty;
  - the BOM against the CPL;
  - the hand-solder list empty;
  - stock refreshed at 14:42 today, at least ten times every need;
  - DRC and ERC 0;
  - no absolute paths.
  Its first run caught its own over-strict size check (KiCad's job file measures over the
  outline's 0.1 mm line).
- **FABRICATION_NOTES.txt.** It now starts with the order-form settings: green, LeadFree
  HASL, 1.6 mm, tented vias, Remove Mark; Economic PCBA, top side; **Confirm Parts
  Placement: yes**, because the GH headers', D1's and J7's rotations are predicted from
  JLCPCB's drawings and have not been seen in a preview.
