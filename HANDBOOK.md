# HANDBOOK: when the boards arrive

Each check needs at most a multimeter. The flight controller is never connected until
the meter checks pass.

## 1. Look

1. Every GH header's mouth is at the board edge, with the slot facing out.
2. D1, the B5819W, has its cathode band toward the trace that goes to the 10-pin header's
   pin 8:
   - HOLYBRO 10 TO CUBE 8: on the left;
   - ANY-TO-ANY: at the bottom.
3. U1, the XC6206 (SOT-23), has its pin-1 corner by the silk triangle.
4. On the ANY-TO-ANY, the four LEDs each have their cathode at the silk bar.

## 2. Meter, unpowered (continuity)

On the HOLYBRO 10 TO CUBE 8, probe the contacts through a short GH cable plugged into each
header, or touch the header's contacts from the open end.

| from | to | expect |
|---|---|---|
| J1 pin 1 (5V) | J2 pin 1 | 0 ohm |
| J1 pin 2 (FC TX) | J2 pin 2 | 0 ohm |
| J1 pin 3 (FC RX) | J2 pin 3 | 0 ohm |
| J1 pin 10 (GND) | J2 pin 8 (GND) | 0 ohm |
| J1 pin 8 (3V3) | J2 pin 8 (GND) | **not** 0: open, or diode-like |
| J1 pin 1 (5V) | J2 pin 8 (GND) | not a short (the 1 uF capacitors charge: it climbs) |
| J1 pin 9 (BZ-) | anything | open |

On the ANY-TO-ANY, the same pin of every header and J7's even pin for that signal read
0 ohm to each other. Every odd pin of J7 is ground.

## 3. Powered, no GPS

1. Plug J2 into the Cube's GPS1 with an 8-pin cable. On the ANY-TO-ANY, use whichever
   right-hand header matches the flight controller.
2. J1 pin 8 to ground should read about 3.0-3.1 V (3.3 V from the XC6206, less the
   Schottky's 0.2-0.25 V at light load). J1 pin 1 should read 5 V.
3. On the ANY-TO-ANY:
   - the 5V and 3V3 lamps light;
   - TX lights only while the flight controller is sending;
   - RX stays dark with no GPS (the line floats or idles high).

## 4. With the GPS

1. Plug the GPS in.
2. ArduPilot should find it on GPS1, which is SERIAL3 on a Cube (default protocol 5, GPS),
   and its compass on I2C.
3. A Holybro GPS with a safety switch (the V1 modules, or the original H-RTK F9P units) should
   show the safety LED blinking, and pressing the switch should arm the outputs.

If the GPS is silent, swap nothing by hand: check the cable is straight (pin 1 to pin 1)
with the meter first.

On the ANY-TO-ANY, the RX lamp flickers once a second or more as the GPS reports. A logic
analyser on J7's FC RX pin (pin 6) shows its bytes.

## 5. If something is wrong

- Look up the signal in `docs/PINOUTS.md`, and the board's netlist in
  `hardware/<board>/checks/netlist.net`.
- `tools/check_pinout.py` prints every pin of every header with its net.
