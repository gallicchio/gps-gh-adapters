"""The pin tables: the one source of truth for what each GPS port carries.

The schematic symbols (gen/library.py), the schematic's nets (gen/schematic.py), the
silkscreen labels at every pin (gen/silk.py), the pin map printed on the back of the
boards, README's tables and tools/check_pinout.py all read this file.  Nothing else
names a pin.

Every table is quoted, with its source, in research/PINOUT_EVIDENCE.md.  The short
version:

  10-pin  Pixhawk Connector Standard DS-009, "Full GPS plus Safety Switch Port";
          Holybro's GPS modules (M8N/M9N/M10, H-RTK F9P) and flight controllers
          (Pixhawk 6X, 6C, 4: GPS1).
  8-pin   CubePilot's GPS1 on the Cube carrier boards (carrier REV C schematic, P107).
  6-pin   DS-009 "Basic GPS Port": the Cube's GPS2, Pixhawk 6X/6C GPS2, and the 6-pin
          cables of Holybro's GPS modules.

Pins 1-5 are the same on all three; the 8-pin is the 10-pin without VDD_3V3 and
BUZZER-, and the 6-pin is pins 1-5 and ground.  So an adapter joins pins of the same
signal and nothing else: no crossover, no swap.

TX and RX are named as the flight controller sees them, as Pixhawk, CubePilot and
ArduPilot print them: pin 2 is the FC's TX, which the GPS receives.  Holybro's GPS
tables name the same wires from the GPS's side (pin 2 "RX (in)", pin 3 "TX (out)"):
the same pins, not a swap.  The silkscreen says "FC TX" and "FC RX" so neither
reading can mislead.
"""

# signal key -> how it is named in each place
#   net       the net name on the schematic and the board
#   pin_name  the connector symbol's pin name
#   silk      the label printed beside the pin (short: the pins are 1.25 mm apart)
#   what      one line for the pin map and README
SIGNALS = {
    "5V":  dict(net="+5V", pin_name="+5V", silk="5V",
                what="5 V supply, from the flight controller to the GPS"),
    "TX":  dict(net="TX_FC_TO_GPS", pin_name="FC-TX→GPS-RX", silk="FC TX",
                what="UART: the flight controller transmits, the GPS receives (3.3 V)"),
    "RX":  dict(net="RX_GPS_TO_FC", pin_name="FC-RX←GPS-TX", silk="FC RX",
                what="UART: the GPS transmits, the flight controller receives (3.3 V)"),
    "SCL": dict(net="I2C_SCL", pin_name="SCL", silk="SCL",
                what="I2C clock: the GPS's compass and LED driver (3.3 V)"),
    "SDA": dict(net="I2C_SDA", pin_name="SDA", silk="SDA",
                what="I2C data (3.3 V)"),
    "SW":  dict(net="SAFETY_SW", pin_name="SAFETY-SW", silk="SW",
                what="safety button: the GPS pulls it to 3.3 V when pressed (FC pulls down)"),
    "LED": dict(net="SAFETY_LED", pin_name="SAFETY-LED", silk="LED",
                what="safety button's LED: the flight controller sinks it"),
    "3V3": dict(net="VDD_3V3", pin_name="VDD_3V3", silk="3V3",
                what="3.3 V for the safety button and its LED (from a 10-pin FC, or this board)"),
    "BZ":  dict(net="BUZZER_N", pin_name="BUZZER-", silk="BZ-",
                what="buzzer: the GPS's buzzer hangs from 5 V; the flight controller sinks it"),
    "GND": dict(net="GND", pin_name="GND", silk="GND",
                what="ground"),
}

# connector key -> part (gen/parts.py), pins in order from pin 1, and what it is
CONNECTORS = {
    "10": dict(part="GH10", pins=["5V", "TX", "RX", "SCL", "SDA", "SW", "LED", "3V3", "BZ", "GND"],
               title="10-PIN GPS PORT", short="10-PIN",
               descr="Pixhawk DS-009 'GPS + safety switch' port: Holybro GPS modules and Pixhawk 6X/6C GPS1",
               fits_gps="Holybro M8N, M9N, M10, H-RTK F9P (10-pin cable)",
               fits_fc="Pixhawk 6X, 6C, 4 and other DS-009 boards: GPS1"),
    "8": dict(part="GH8", pins=["5V", "TX", "RX", "SCL", "SDA", "SW", "LED", "GND"],
              title="8-PIN CUBE GPS1", short="8-PIN",
              descr="CubePilot GPS1 (Cube carrier boards); CubePilot's serial GPS (Here2 in serial mode)",
              fits_gps="CubePilot Here2 (serial mode), Here+ ",
              fits_fc="Cube Orange, Orange+, Black, Purple on CubePilot carriers: GPS1"),
    "6": dict(part="GH6", pins=["5V", "TX", "RX", "SCL", "SDA", "GND"],
              title="6-PIN GPS PORT", short="6-PIN",
              descr="Pixhawk DS-009 'basic GPS' port: Cube GPS2, Pixhawk GPS2, Holybro 6-pin GPS cables",
              fits_gps="Holybro GPS modules with the 6-pin cable",
              fits_fc="Cube GPS2; Pixhawk 6X, 6C GPS2"),
}

# rails, for the power symbols: name -> drawn as a ground (bar below) or not (arrow up)
RAILS = {"+5V": False, "GND": True, "VDD_3V3": False, "+3V3_LDO": False}


def net(sig):
    return SIGNALS[sig]["net"]


def pins_of(key):
    """[(pin number, signal key)] of one connector, pin 1 first."""
    return [(i + 1, s) for i, s in enumerate(CONNECTORS[key]["pins"])]

# which port each board's connectors are, and the pins each board leaves open on purpose
PORTS = {
    "cube": {"J1": "10", "J2": "8"},
    "any": {"J1": "10", "J2": "8", "J3": "6", "J4": "10", "J5": "8", "J6": "6"},
}
GPS_SIDE = {"cube": ["J1"], "any": ["J1", "J2", "J3"]}
OPEN = {"cube": {("J1", 9): "BUZZER-: the Cube's 8-pin GPS1 has no buzzer line"}, "any": {}}
DEBUG_HEADER = {"any": "J7"}            # even pin 2k carries the 10-pin port's pin k; odd pins ground
