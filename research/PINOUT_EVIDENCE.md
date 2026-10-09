# GPS JST-GH adapter: pinout evidence

Collected 2026-10-08/09. Every quote below comes from a file saved in
`../datasheets/` (named in each section). Pin numbers are JST-GH circuit numbers
("No. 1 circuit" in JST drawings, the red-wire pin in Pixhawk/Holybro/CubePilot docs).
The text marks inferences as **INFERENCE**. Where sources disagree, both versions are shown.

Signal-direction terms used here:
- "FC-side naming": the label names the flight controller's own signal (pin 2 = "TX (OUT)" of the FC).
- "GPS-side naming": the label names the GPS's own signal (pin 2 = "RX (in)" of the GPS).
Pin 2 carries data from the FC to the GPS and pin 3 carries data from the GPS to the FC. The two
conventions describe the same wire. Both are 1:1 cables.

---

## Q1. Pixhawk Connector Standard DS-009 (+ DS-010 reference schematic)

Sources:
- DS-009: https://github.com/pixhawk/Pixhawk-Standards/blob/master/DS-009%20Pixhawk%20Connector%20Standard.pdf
  (raw download URL used: `https://raw.githubusercontent.com/pixhawk/Pixhawk-Standards/master/DS-009%20Pixhawk%20Connector%20Standard.pdf`)
  -> `DS-009_Pixhawk_Connector_Standard.pdf` (rev 0.1.0, (c) 2020)
- DS-010 Pixhawk Autopilot Bus Standard, page 19 "GPS / Audio Interface" (reference baseboard schematic, an embedded image):
  https://github.com/pixhawk/Pixhawk-Standards/blob/master/DS-010%20Pixhawk%20Autopilot%20Bus%20Standard.pdf
  -> `DS-010_Pixhawk_Autopilot_Bus_Standard.pdf`, extracted image `DS-010_p19_GPS_Audio_Interface_reference_schematic.png`
- Also saved: `DS-011_...v5X...pdf`, `DS-012_...v6X...pdf`, `DS-018_...v6C...pdf` (MCU pin maps only, no connector tables).

### DS-009 "Full GPS plus Safety Switch Port" (verbatim; DS-009 gives no separate direction column)
> "This port is intended for combined serial plus I2C GPS units that include a safety switch and a user-facing LED."

| Pin | Signal | Volt |
|---|---|---|
| 1 (red) | VCC | +5V |
| 2 (blk) | TX (OUT) | +3.3V |
| 3 (blk) | RX (IN) | +3.3V |
| 4 (blk) | I2C1 SCL | +3.3V |
| 5 (blk) | I2C1 SDA | +3.3V |
| 6 (blk) | SAFETY SWITCH IN | +3.3V |
| 7 (blk) | SAFETY LED | +3.3V |
| 8 (blk) | VDD_3V3 (powers switch and led) | +3.3V |
| 9 (blk) | BUZZER (driven by a buzzer driver) | +5-24V |
| 10 (blk) | GND | GND |

### DS-009 "Basic GPS port" (verbatim)
> "This port is intended for combined serial plus I2C GPS units."

| Pin | Signal | Volt |
|---|---|---|
| 1 (red) | VCC | +5V |
| 2 (blk) | TX (OUT) | +3.3V |
| 3 (blk) | RX (IN) | +3.3V |
| 4 (blk) | I2C1 SCL | +3.3V |
| 5 (blk) | I2C1 SDA | +3.3V |
| 6 (blk) | GND | GND |

### DS-009 "CAN" (verbatim)
> "Recommended CAN transceivers: TJA1051TK3/118 or LTC2875. Ensure to twist the wires."

| Pin | Signal | Volt |
|---|---|---|
| 1 (red) | VCC | +5V |
| 2 (blk) | CAN_H | CAN high |
| 3 (blk) | CAN_L | CAN low |
| 4 (blk) | GND | GND |

### Cable convention (DS-009, Telemetry Port section; it is the only explicit statement)
> "This pinout should be used for any serial port. ... Cables should be 1:1 to the peripheral and TX / RX as well as
> CTS / RTS should be crossed on the peripheral side (e.g. a radio modem would have its RX port on pin 2, TX port on
> pin 3, RTS on port 4 and CTS on port 5)."

DS-009 also says the series is JST GH ("It uses the JST GH series which offers a latch lock mechanism").

### Safety-switch electrical convention (DS-009 does not state it; the DS-010 reference schematic shows it)
DS-010 p.19 schematic (`DS-010_p19_GPS_Audio_Interface_reference_schematic.png`), as read from the image:
- Note box: "FMU_VDD_3V3 for SAFETY_SWITCH, SAFETY_SWITCH_LED, and I2C UI LED chip. VDD_5V_PERIPH for BUZZER,
  UI LED drive current, and GPS components."
- J4 = **SM10B-GHS-TB(LF)(SN)**, "GPS1 Mag, Safety Switch, UI LEDs Side Entry JST GH".
- Pin 1 = GPS1_5V_FLT (VDD_5V_PERIPH through ferrite F2 NFM18PC104R1C3D); pins 2/3 = TX_GPS1/RX_GPS1 from
  USART1_TX_GPS1/USART1_RX_GPS1 through 220 R (R16/R17); pins 4/5 = SCL/SDA through 120 R; ESD array ESD7104MUTAG.
- Pin 6 SAFETY_SW -> IO_SAFETY_SWITCH_IN and FMU_SAFETY_SWITCH_IN (220 R each, R20/R21), with **R25 1K5 to GND**
  (a pull-down on the FC side).
- Pin 7 SAFETY_SW_LED -> FMU_**n**SAFETY_SWITCH_LED_OUT and IO_**n**SAFETY_SWITCH_LED_OUT (68 R each, R22/R23).
  The "n" marks the signal as active-low, so the FC sinks LED current.
- Pin 8 <- **FMU_VDD_3V3** through ferrite F4 (NFM18PC104R1C3D).
- Pin 9 "BUZZ-" = drain of **Q1 AO3400A** N-MOSFET (gate = BUZZER_1, R26 10K gate pull-down, source = GND). This is a
  low-side switch, so the FC sinks BUZZ- to GND.
- Pin 10 GND.

DS-010 X1 bus pin names (text, p.8) agree: `FMU_SAFETY_SWITCH_IN` (pin 21), `FMU_nSAFETY_SWITCH_LED_OUT` (pin 23), `BUZZER_1` (pin 4).

**Conclusion Q1:** Pin 8 is FC 3.3 V and exists only to power the peripheral's switch and LED (DS-010 adds "I2C UI LED chip").
Per the reference design, the switch closes pin 6 to pin 8 (3.3 V), against a 1K5 pull-down on the FC (active-high).
The LED runs from pin 8 (3.3 V) into pin 7, and the FC sinks pin 7 (active-low). The buzzer sits between 5 V and pin 9, which an FC N-FET sinks.
The cable is 1:1, and labels are FC-side.

---

## Q2. CubePilot Cube Orange / Orange+ carrier boards

Sources:
- Standard carrier, "Interface Specifications": https://docs.cubepilot.org/autopilot/the-cube/introduction/interface-specifications
  -> `cubepilot_docs_autopilot_the-cube_introduction_interface-specifications.md`
- Standard carrier reference schematic (ProfiCNC/CubePilot, CC0): https://github.com/proficnc/The-Cube/blob/master/CB_REV_C_Altium/Schematic%20Prints.PDF
  -> `ProfiCNC_The-Cube_CarrierBoard_REV_C_Schematic_Prints.pdf` (FULL_CB_Plugs_REV_C, 24/05/2018), crop `ProfiCNC_The-Cube_CarrierBoard_REV_C_p3_GPS1_GPS2_crop.png`
- Kore: https://docs.cubepilot.org/carrier-boards/kore-carrier-board -> `cubepilot_docs_carrier-boards_kore-carrier-board.md`
- ADS-B carrier: https://docs.cubepilot.org/carrier-boards/ads-b-carrier-board -> `cubepilot_docs_carrier-boards_ads-b-carrier-board.md`
- Mini carrier: https://docs.cubepilot.org/carrier-boards/mini-carrier-board -> `cubepilot_docs_carrier-boards_mini-carrier-board.md`
- Cube Red carrier: https://docs.cubepilot.org/carrier-boards/cube-red-standard-carrier-board-pinout -> `cubepilot_docs_carrier-boards_cube-red-standard-carrier-board-pinout.md`;
  https://docs.cubepilot.org/autopilot/cube-red/ports-standard-and-definition -> `cubepilot_docs_autopilot_cube-red_ports-standard-and-definition.md`
- ArduPilot wiki (secondary): https://github.com/ArduPilot/ardupilot_wiki/blob/master/common/source/docs/common-thecubeorange-overview.rst -> `ardupilot_wiki_common-thecubeorange-overview.rst.txt`
- PX4 docs (secondary): https://github.com/PX4/PX4-Autopilot/blob/main/docs/en/flight_controller/cubepilot_cube_orange.md -> `px4docs_flight_controller_cubepilot_cube_orange.md`
- Power Selection Module schematic (buzzer driver): https://github.com/proficnc/The-Cube/blob/master/PSM/PSM.pdf -> `ProfiCNC_The-Cube_PSM_Power_Selection_Module.pdf`, crop `ProfiCNC_The-Cube_PSM_LT3469_buzzer_driver_crop.png`

### Standard carrier, CubePilot doc (verbatim)
"UART GPS (autopilot side, I2C is the original "External" bus), UART 3 | Connector: GPS1"

| Pin | Name | I/O | Voltage | Wire Colour | Description |
|---|---|---|---|---|---|
| 1 | VCC_5V | IN | 5 V | RED | Supply to GPS from AP |
| 2 | GPS_TX | IN | 3.3 V - 5.0 V TTL | BLACK | TX of AP |
| 3 | GPS_RX | OUT | 3.3 V - 5.0 V TTL | BLACK | RX of AP |
| 4 | SCL | IN | 3.3 V | BLACK | I2C 1 SCL |
| 5 | SDA | IN/OUT | 3.3 V | BLACK | I2C 1 SDA |
| 6 | BUTTON | OUT | GND | BLACK | Signal shorted to GND on press |
| 7 | IO_LED_SAFET_PROT | OUT | GND | BLACK | LED Driver For Safety Button |
| 8 | GND | - | GND | BLACK | GND connection |

(The I/O column contradicts the Description column: pin 2 reads "IN" yet "TX of AP". Treat the Description column as authoritative, since it matches the schematic.)

"UART 4 (I2C2, the original "Internal" bus) | Port: GPS2"

| Pin | Name | I/O | Voltage | Wire Colour | Description |
|---|---|---|---|---|---|
| 1 | VCC_5V | OUT | 5 V | RED/GRAY | Supply to GPS from AP |
| 2 | MCU_TX | OUT | 3.3 V - 5.0 V TTL | YELLOW/BLACK | TX of AP |
| 3 | MCU_RX | IN | 3.3 V - 5.0 V TTL | GREEN/BLACK | RX of AP |
| 4 | SCL | OUT | 3.3 V - 5.0 V | GRAY/BLACK | I2C 2 SCL |
| 5 | SDA | IN | 3.3 V - 5.0 V | GRAY/BLACK | I2C 2 SDA |
| 6 | GND | - | GND | BLACK | GND connection |

"CAN (2 fitted) | Connector: CAN1, CAN2": 1 VCC_5V OUT 5 V / 2 CAN_H IN/OUT "12 V" / 3 CAN_L IN/OUT "12 V" / 4 GND.

"HMI (Buzzer, USB, LEDs) | Port: USB" (6-pin JST-GH on the carrier):

| Pin | Name | I/O | Voltage | Description |
|---|---|---|---|---|
| 1 | V BUS | OUT | 5 V | USB V BUS |
| 2 | OTG_DP1 | IN/OUT | 3.3 V | USB Data Positive (D+) |
| 3 | OTG_DM1 | IN/OUT | 3.3 V | USB Data Minus (D-) |
| 4 | GND | - | GND | GND |
| 5 | BUZZER_OUT | OUT | Battery Voltage | VBAT (8.4 - 42 V) |
| 6 | FMU_LED_AMBER | OUT | | Boot / Error LED (FW updates) |

### Standard carrier schematic (read from `..._p3_GPS1_GPS2_crop.png`)
- GPS1 = P107, **JST_GH_V8**, Digi-Key 455-1584-2-ND (= SM08B-GHS-TB), note "Default GPS port":
  1 VDD_5V_PERIPH (via Kyocera KNH16C104DA5TS EMI filter L104, PESD0402-140 TVS) / 2 SERIAL3_TX / 3 SERIAL3_RX /
  4 I2C_1_SCL / 5 I2C_1_SDA / 6 SAFETY / 7 IO-LED_SAFET_PROT / 8 GND.
- GPS2 = P109, **JST_GH_V6**, 455-1582-2-ND (= SM06B-GHS-TB): 1 VDD_5V_PERIPH / 2 SERIAL4_TX / 3 SERIAL4_RX /
  4 I2C_2_SCL / 5 I2C_2_SDA / 6 GND.
- The carrier passes SAFETY and IO-LED_SAFET_PROT straight through. The pull-down and LED resistor sit inside the Cube (Q3).
- USB/HMI header P201 (JST_GH_V6, 455-1582-2-ND): 1 VBUS / 2 OTG_DP1 / 3 OTG_DM1 / 4 (GND) / **5 BUZZER_OUT** / 6 FMU-LED_AMBER.
  BUZZER_OUT comes from the Power Selection Module's BUZZ_OUT.
- PSM schematic: ALARM -> 9K09 -> **LT3469** (+IN); OUT pin 1 = BUZZER_OUT. Annotation: "Component values taken directly from
  the LTC evaluation design. Note that the ALARM input should idle low to minimise power dissipation." BUZZER_OUT is therefore a
  boosted, actively driven piezo output. It is not an open-drain "BUZZER-" pin.

### Kore carrier (verbatim)
GPS1 (SER3/I2C1), J2: "1. 5V / 2. Serial 3 TX / 3. Serial 3 RX / 4. SCL1 / 5. SDA1 / 6. Safety Button / 7. Safety LED / 8. GND"
GPS2 (SER4/I2C2), J18: "1. 5V / 2. Serial 4 TX / 3. Serial 4 RX / 4. SCL2 / 5. SDA2 / 6. GND"
CAN1 J16 / CAN2 J6: "1. 5V / 2. CANx_H / 3. CANx_L / 4. GND"
Buzzer: "The carrier board includes a piezoelectric buzzer mounted on its underside. Thus, no external buzzer is needed."

### ADS-B carrier
The page has no pin tables. It says: "The specifications and external connections remain the same [as the original board], but with the following changes:
Integration of uAvionix ADS-B IN receiver ... Removal of Intel Edison bay and Debug USB ports ... Correct labeling of CAN ports".
**INFERENCE:** GPS1/GPS2/CAN/USB(buzzer) follow the standard carrier.

### CONTRADICTION: Mini carrier and Cube Red carrier pages swap TX/RX on GPS1
Mini carrier (verbatim rows, in the order printed):
```
| 1 | VCC_5V        | IN  | 5 V | RED | VCC Power Supply To GPS From AP |
| 3 | SERIAL_3_TX   | OUT | 3.3 V - 5.0 V TTL | BLACK | UART 3 TX (Transmit Data) |
| 2 | SERIAL_3_RX   | IN  | 3.3 V - 5.0 V TTL | BLACK | UART 3 RX (Receive Data)  |
| 4 | I2C_1_SCL ... | 5 | I2C_1_SDA ...
| 6 | BUTTON        |     | GND | BLACK | Signal shorted to GND on press |
| 7 | IO_LED_SAFET_PROT | | GND | BLACK | LED Driver For Safety Button |
| 8 | GND |
```
The Cube Red carrier page prints the same 1,3,2 ordering (pin 3 = SERIAL_3_TX, pin 2 = SERIAL_3_RX).
Both pages give GPS2 as pin 2 TX / pin 3 RX. Against them stand the standard-carrier schematic, the standard-carrier doc,
the Kore doc, the ArduPilot wiki, PX4 docs and the Here2 pinout, which all put AP TX on pin 2. This looks like a doc error, but it is
**unverified**. Before relying on an adapter with a mini-carrier or Cube Red carrier, check with a scope or meter which pin idles
high from the FC.

### Other secondary sources for GPS1 (Cube Orange)
- ArduPilot wiki: 1 VCC +5V / 2 TX (OUT) / 3 RX (IN) / 4 SCL I2C2 / 5 SDA I2C2 / 6 Button GND / 7 button LED GND / 8 GND.
- PX4 docs: same, with "6 (blk) | Safety Button | GND", "7 (blk) | Button LED | GND", and the comment `<!-- check is i2c2 -->`.
- I2C bus numbering disagrees (CubePilot "I2C 1" vs wiki/PX4 "I2C2"). ArduPilot's CubeOrange hwdef has `I2C_ORDER I2C2 I2C1`.
  This does not affect wiring.

**Conclusion Q2:** Cube GPS1 is **8-pin** (SM08B-GHS-TB) and GPS2 is **6-pin** (SM06B-GHS-TB). GPS1 pins 6/7 are SAFETY (button input) and
IO-LED_SAFET_PROT (safety-LED driver), at 3.3 V logic. **GPS1 has no 3.3 V pin.** The buzzer is not on any GPS port. On the
standard (and, by inference, ADS-B) carrier it is pin 5 "BUZZER_OUT" of the 6-pin USB/HMI GH header, an LT3469 piezo-driver output
at battery-level voltage. Kore and ADS-B have an on-board piezo. CubePilot's "Signal shorted to GND on press" wording conflicts with the
hardware and firmware (Q3).

---

## Q3. Cube safety button / LED polarity (firmware + module schematic)

Sources:
- `libraries/AP_HAL_ChibiOS/hwdef/iomcu/hwdef.inc` (included by `iomcu/hwdef.dat` (F100) and `iomcu-f103/hwdef.dat`):
  https://github.com/ArduPilot/ardupilot/blob/master/libraries/AP_HAL_ChibiOS/hwdef/iomcu/hwdef.inc -> `ardupilot_hwdef_iomcu_hwdef.inc.txt`
  (+ `ardupilot_hwdef_iomcu_hwdef.dat.txt`, `ardupilot_hwdef_iomcu-f103_hwdef.dat.txt`)
- IOMCU firmware: https://github.com/ArduPilot/ardupilot/blob/master/libraries/AP_IOMCU/iofirmware/iofirmware.cpp -> `ardupilot_AP_IOMCU_iofirmware_iofirmware.cpp.txt`
- CubeOrange: https://github.com/ArduPilot/ardupilot/blob/master/libraries/AP_HAL_ChibiOS/hwdef/CubeOrange/hwdef.dat (only `include hwdef.inc`) and `.../CubeOrange/hwdef.inc`
  -> `ardupilot_hwdef_CubeOrange_hwdef.dat.txt`, `ardupilot_hwdef_CubeOrange_hwdef.inc.txt`. CubeOrangePlus/hwdef.dat has `include ../CubeOrange/hwdef.inc` -> `ardupilot_hwdef_CubeOrangePlus_hwdef.dat.txt`
- FMU-side safety handling (non-IOMCU pins): https://github.com/ArduPilot/ardupilot/blob/master/libraries/AP_HAL_ChibiOS/RCOutput.cpp -> `ardupilot_AP_HAL_ChibiOS_RCOutput.cpp.txt`
- Cube Yellow/Orange module schematic ("Cube Yellow and Cube Orange", Rev A, 8/02/2019): https://github.com/proficnc/The-Cube/blob/master/FMU_F7H7/Schematic%20Print/Schematic%20Prints.PDF
  -> `ProfiCNC_The-Cube_FMU_F7H7_REV_2A_Schematic_Prints.pdf`, crops `..._p5_SAFETY_pulldown_LED_resistor_crop.png`, `..._p4_IOMCU_PB5_SAFETY_PB13_LED_crop.png`
- PX4 cross-check: https://github.com/PX4/PX4-Autopilot/blob/main/boards/px4/io-v2/src/board_config.h -> `PX4_boards_px4_io-v2_src_board_config.h.txt`;
  https://github.com/PX4/PX4-Autopilot/blob/main/src/modules/px4iofirmware/safety_button.cpp -> `PX4_src_modules_px4iofirmware_safety_button.cpp.txt`

### ArduPilot iomcu/hwdef.inc (verbatim)
```
# safety button and LED. These do not use the same names
# as those for FMU-only boards as we want to handle them specially
# inside the iofirmware
PB5 SAFETY_INPUT INPUT PULLDOWN
PB13 SAFETY_LED OUTPUT HIGH OPENDRAIN
```
### iofirmware.cpp `AP_IOMCU_FW::safety_update()` (verbatim excerpts)
```
    bool safety_pressed = palReadLine(HAL_GPIO_PIN_SAFETY_INPUT);
...
    if (safety_button_counter == 10) {
        // safety has been pressed for 1 second, change state
...
    led_counter = (led_counter+1) % 16;
    const uint16_t led_pattern = reg_status.flag_safety_off?0xFFFF:0x5500;
    palWriteLine(HAL_GPIO_PIN_SAFETY_LED, (led_pattern & (1U << led_counter))?0:1);
```
So the button reads as pressed when the input is HIGH, and the LED lights when the pin is driven LOW (open-drain sink).
Caveat (same file): with `AP_IOMCU_PROFILED_SUPPORT_ENABLED` (defined in CubeOrange hwdef.inc) and ProfiLED control enabled,
the firmware does `palSetLineMode(HAL_GPIO_PIN_SAFETY_INPUT, PAL_MODE_OUTPUT_PUSHPULL); palSetLineMode(HAL_GPIO_PIN_SAFETY_LED, PAL_MODE_OUTPUT_PUSHPULL);`.
Pins 6/7 then become push-pull outputs (ProfiLED clock/data). This mode is opt-in.

### CubeOrange hwdef.inc (verbatim)
```
# UART for IOMCU
IOMCU_UART USART6
# UART4 serial GPS
PA0 UART4_TX UART4
PA1 UART4_RX UART4 NODMA
...
# PWM output for buzzer
PA15 TIM2_CH1 TIM2 GPIO(77) ALARM
...
define HAL_HAVE_SAFETY_SWITCH 1
```
(This file defines no FMU SAFETY_IN or LED_SAFETY pin; on the Cube the IOMCU handles safety.)

### FMU-side equivalent (RCOutput.cpp, used by boards that define SAFETY_IN/LED_SAFETY on the FMU)
```
    bool safety_pressed = palReadLine(HAL_GPIO_PIN_SAFETY_IN);
...
    palWriteLine(HAL_GPIO_PIN_LED_SAFETY, (led_pattern & (1U << led_counter))?0:1);
```
### Cube Orange module schematic
- Sheet 5 (LEDs): `SAFETY -- R26 1K5 -- GND` (pull-down). `IO-LED_SAFETY(active-low bar) -- R25 68R -- IO-LED_SAFET_PROT(active-low bar)`.
- Sheet 4 (IO MCU, "ST STM32F101/103 48pin LQFP"): pin 41 **PB5 = SAFETY**, pin 26 **PB13 = IO-LED_SAFETY**, with no series resistor.
  (The 220R R12/R14 there belong to PB6/PB12, not to the safety nets.)
### PX4 cross-check
```
#define GPIO_LED_SAFETY (GPIO_OUTPUT|GPIO_CNF_OUTOD|GPIO_MODE_50MHz|GPIO_OUTPUT_SET|GPIO_PORTB|GPIO_PIN13) // IO-LED_SAFETY
#define LED_SAFETY(on_true) stm32_gpiowrite(GPIO_LED_SAFETY, !(on_true))
#define GPIO_BTN_SAFETY (GPIO_INPUT|GPIO_CNF_INFLOAT|GPIO_MODE_INPUT|GPIO_PORTB|GPIO_PIN5)
...
	const bool safety_button_pressed = px4_arch_gpioread(GPIO_BTN_SAFETY);
```

### Here2's own button power
- Here2 pinout (PX4 docs `px4docs_gps_compass_gps_hex_here2.md`, https://github.com/PX4/PX4-Autopilot/blob/main/docs/en/gps_compass/gps_hex_here2.md):
  "The Here2 GPS comes with an 8 pin connector that can be inserted directly into the Pixhawk 2 `GPS` UART port."
  | pin | Here2 GPS |
  |---|---|
  | 1 | VCC_5V |
  | 2 | GPS_RX |
  | 3 | GPS_TX |
  | 4 | SCL |
  | 5 | SDA |
  | 6 | BUTTON |
  | 7 | BUTTON_LED |
  | 8 | GND |
- Here2 firmware board files (https://github.com/CubePilot/Here2, `boards/com.hex.here_2.1/board.h/.c` -> `CubePilot_Here2_fw_*.txt`)
  define only the SPI, CAN, GPS UART and I2C-slave pins. The button and LED are not MCU-controlled, so they are passive pass-throughs to the connector.
- No Here2 schematic is published. **INFERENCE:** the Cube offers no 3.3 V on GPS1, holds SAFETY low with 1K5, and reads it active-high.
  So the Here2 button must pull pin 6 up to a supply generated inside the Here2 (its own 3.3 V rail, or possibly 5 V, which is unknown). Likewise the
  Here2 LED anode must sit on a Here2-internal rail, with the cathode sunk by the Cube via pin 7.

**Conclusion Q3:** Cube SAFETY (GPS1 pin 6) is active-HIGH, with a 1.5 k pull-down in the Cube plus an MCU pull-down. The safety LED (pin 7) is active-LOW,
open-drain sink through 68 ohm. This matches DS-009/DS-010 exactly. CubePilot's "Signal shorted to GND on press" is wrong for these hardware revisions.
Here2 must self-supply its button/LED (inferred, not documented).

---

## Q4. Here2 / Here3 / Here3+ / Here4 connectors

Sources: `cubepilot_docs_here-2_here-2-can-mode-instruction.md` (https://docs.cubepilot.org/here-2/here-2-can-mode-instruction),
`cubepilot_docs_here__here_v2-user-manual.md` (https://docs.cubepilot.org/here+/here+v2-user-manual),
`cubepilot_docs_here-3_here-3-manual.md` (https://docs.cubepilot.org/here-3/here-3-manual),
`cubepilot_docs_here-4_here-4-manual.md` (https://docs.cubepilot.org/here-4/here-4-manual),
`cubepilot_docs_here-4_here-4-base.md`, `cubepilot_docs_herepro_herepro-manual.md`, `ardupilot_hwdef_Here4AP_hwdef.dat.txt`
(https://github.com/ArduPilot/ardupilot/blob/master/libraries/AP_HAL_ChibiOS/hwdef/Here4AP/hwdef.dat), `px4docs_gps_compass_gps_hex_here2.md`.

**Here2:** dual mode, serial+I2C (8-pin, fits Cube GPS1, table in Q3) or CAN (4-pin).
> "Here2 Default factory setting is CAN mode with DroneCAN Protocol. ... The safety switch is not workable under CAN mode"
> "Connect the 4p CAN cable in Here2 with the CAN2 port in the Cube controller."
> "How to use I2C mode: Here2 also supports the traditional serial port + I2C communication. To use this mode, please disassemble the Here2 housing,
> Put the lever switch for CAN and Serial+I2C to Serial+I2C position ... Connect the here2 with GPS1 port of the Cube flight controller."
Here+ V2 kit lists "here+ RTK Rover Connecting Cable (serial + I2C)" and "(CAN)" as separate cables.

**Here3 / Here3+:** CAN only ("Communication Protocol DroneCAN 1Mbit/s" (Here 3) / "DroneCAN 8Mbit/s" (Here3+)). The manual shows two 4-pin cables:

| Pin | Definition | Cable colour (CAN1) | Cable colour (CAN2) |
|---|---|---|---|
| 1 | VCC_5V | red | grey |
| 2 | CAN_H | brown | blue |
| 3 | CAN_L | orange | white |
| 4 | GND | black | green |

> "Note: Current firmware only support CAN 1, CAN 2 is not supported."
> "There is no external safety switch on Here 3 / Here 3+. You can set BRD_SAFETYENABLE to 0 ... or connect an physical external safety switch"

**Here4:** CAN in normal use. The module itself has a 10-pin and an 11-pin connector that break out through a splitter board:
"Connector 1": 1 5V_IN / 2 CAN1_H / 3 CAN1_L / 4 CAN2_H / 5 CAN2_L / 6 SERIAL_RX / 7 SERIAL_TX / 8 I2C_SCL / 9 I2C_SDA / 10 GND
(the cased-version "10 Pin in" table names pins 6/7 GPS_TX/GPS_RX instead).
Breakout "CAN": 1 5V / 2 CAN_H / 3 CAN_L / 4 GND. Breakout "UART": 1 5V / 2 GPS_TX / 3 GPS_RX / 4 I2C_SCL / 5 I2C_SDA / 6 GND, with the note:
> "The UART pinout shown above applies when using Here 4 as a GPS unit, with the pin labels indicating connections to a flight controller.
> When using Here 4 as a flight controller, the pinout changes: GPS_TX becomes UART_RX, and GPS_RX becomes UART_TX."
User manual: "Connect the 4pin CAN cable from Here 4 to CAN1 or CAN2 on flight control." "There is no safety switch."
The stock Here4 firmware (AP_Periph `Here4AP` hwdef: `env AP_PERIPH 1`, `define HAL_PERIPH_GPS_PORT_DEFAULT 3`,
`SERIAL_ORDER USART1 UART4 UART8 USART2`, `# GPS / PD5 USART2_TX / PD6 USART2_RX`) runs the u-blox on an internal UART and reports over DroneCAN.
**INFERENCE:** the external UART is not a plug-in NMEA/UBX GPS port in stock firmware; the docs use it for serial firmware loading and for FC mode.
Here4 Base: USB only (1 VCC_5V / 2 usb-dp / 3 usb-dn / 4 GND / 5 GND). HerePro: CAN (2x), no safety switch.

**Conclusion Q4:** Only Here2 (and Here+/Here) is a serial+I2C GPS for Cube GPS1 (8-pin, with button + LED). Here3, Here3+, Here4 and HerePro are
DroneCAN 4-pin devices with no safety switch. Here4 has a 10-pin module connector and a 6-pin "UART" on its breakout, but no Pixhawk 8- or 10-pin GPS
cable, and no documented plug-in UART GPS mode.

---

## Q5. Holybro GPS modules

Sources (all docs.holybro.com pages saved as `.md`; pinout drawings saved under `datasheets/holybro_img/`):
- Standard M10/M9N/M8N: https://docs.holybro.com/gps-and-rtk-system/m8n-m9n-m10-gps/standard-m10-m9n-m8n-gps/pinout (+ /overview, /change-logs)
  -> `holybro_docs_m8n-m9n-m10-gps_standard-m10-m9n-m8n-gps_*.md`, images `holybro_img/..._pinout__0_V1GPS_pinout.jpg`, `..._pinout__1_M9N-V2_pinout.jpg`
- Micro M10/M9N: .../micro-m10-m9n-gps/pinout -> `holybro_docs_m8n-m9n-m10-gps_micro-m10-m9n-gps_*.md`, `holybro_img/..._micro-m10-m9n-gps_pinout__0_image.png`
- DroneCAN M9N/M8N: .../dronecan-m9n-m8n/pinout -> `..._dronecan-m9n-m8n_pinout.md`, `holybro_img/..._DroneCAN-GPS_PIN-MAP.jpg`
- H-RTK F9P (original, IST8310/BMM150), Standard UART (Rover Lite, Helical, Base): https://docs.holybro.com/gps-and-rtk-system/f9p-h-rtk-series/standard-f9p-uart/pinout
  -> `holybro_docs_f9p-h-rtk-series_standard-f9p-uart_pinout.md` (+ rover-lite, helical, base, h-rtk-with-cubepilot-controller), images `holybro_img/..._standard-f9p-uart_pinout__{0,1,2}*.jpg`
- H-RTK F9P DroneCAN: .../f9p-h-rtk-series/dronecan-f9p/pinout -> `..._dronecan-f9p_pinout.md`, images `holybro_img/..._dronecan-f9p_pinout__*.jpg`
- H-RTK ZED-F9P (RM3100) series incl. Ultralight-style 10/6/CAN: https://docs.holybro.com/gps-and-rtk-system/zed-f9p-h-rtk-series/pinout
  -> `holybro_docs_zed-f9p-h-rtk-series_pinout.md` (+ using-with-cubepilot-controller), images `holybro_img/..._zed-f9p-h-rtk-series_pinout__*.png`
- H-RTK NEO-F9P (RM3100): `holybro_docs_h-rtk-neo-f9p-series-rm3100-compass_*.md`, `holybro_img/..._neo-f9p-rover-pinout__0_NEO-F9P_Rover.jpg`
- PX4 docs (secondary): `px4docs_gps_compass_gps_holybro_m8n_m9n.md`

### Standard M8N/M9N/M10 — V1 (drawing `V1GPS_pinout.jpg`, listed top to bottom = pin 1 to pin 10)
"JST GHR1.25mm 10pin cable": VCC 5V(red) / RX / TX / SCL / SDA / SAFETY_SWITCH / SAFETY_SWITCH_LED / VDD_3V3 / BUZZER- / GND
"JST GHR1.25mm 6pin cable": VCC 5V (red) / RX / TX / SCL / SDA / GND
"Molex1.25mm 6pin & 4pin & 3pin Version": [VCC 5V, RX, TX, NC, NC, GND] + [NC, SCL, SDA, NC] + **[VDD_3V3, SWITCH_LED, SWITCH]**
(The 3-pin switch plug mirrors the Pixhawk 1 "SWITCH" port, which the FC powers: ArduPilot wiki `common-pixhawk-overview`
lists SWITCH as "1 (red) VCC +3.3V / 2 (blk) !IO_LED_SAFETY GND / 3 (blk) SAFETY GND".)

### Standard M9N/M10 — V2 (current; drawing `M9N-V2_pinout.jpg`)
"UART 10 Pin Version", JST GHR1.25mm 10Pin: VCC 5V (red) / RX / TX / SCL / SDA / **NC / NC / NC / NC** / GND
"UART 6 Pin Version": VCC 5V (red) / RX / TX / SCL / SDA / GND
Change log (verbatim): "M9N & M10 V1->V2 Changes ... Removed buzzer and safety switch to reduce EM/RF interference ... Removed safety switch LED and GPS Fix LED
... Only the RGB UI LED controlled by the flight controller is present ... Legacy Pixhawk Molex 6+4+3 connector option no longer available".
Spec: "Port Type JST-GH-10P", "Input Voltage 4.7-5.2V", "Low noise 3.3V regulator". (The overview still lists "Onboard Buzzer / Safety Switch" in the spec table, which applies to V1.)

### Micro M10 / M9N (photo `image.png`)
6-pin JST-GH: VCC 5V / RX / TX / SCL / SDA / GND ("Pinout is the same for Micro M9N GPS Module"; spec "Port Type JST-GH-6P"). No switch, LED or buzzer pins.

### H-RTK F9P (Rover Lite, Helical, Base), Standard UART (verbatim table)
"Standard GPS Port"

| Pin | Signal | Voltage |
|---|---|---|
| 1(red) | VCC | Power +5V |
| 2 | RX(in) | TTL 3.3V |
| 3 | TX(out) | TTL 3.3V |
| 4 | SCL1 | TTL 3.3V |
| 5 | SDA1 | TTL 3.3V |
| 6 | SAFETY_SWITCH | TTL 3.3V |
| 7 | SAFETY_SWITCH_LED | TTL 3.3V |
| 8 | VDD_3V3 | Power +3.3V |
| 9 | BUZZER- | Open drain Output 0~5V |
| 10 | GND | GND |

"2nd GPS Port (For "2nd GPS" version)": 1(red) VCC Power +5V / 2 RX(in) / 3 TX(out) / 4 SCL1 / 5 SDA1 / 6 GND
"UART 2 Port (Available in Helical Version)": 1(red) VCC / 2 RX2 (in) / 3 TX2 (out) / 4 NC / 5 PPS 3.3V / 6 GND
The Base drawing labels the 10-pin silkscreen "5V RX TX SCL SDA KEY LED 3V3 BUZ- GND" and marks UART2 "Pin 6 <- 1".
The "2nd GPS" (6-pin) drawing still shows the physical "Safety switch" and "tri-colored LED indicator" on the case.
Holybro, "H-RTK with CubePilot Controller" (verbatim): "The Standard H-RTK F9P GPS can be used with CubePilot controller by connecting to **GPS 2** port. ...
Note: GPS2 port on both Pixhawk & Cube does not support Safety Switch function." The figure shows the 6-pin "2nd GPS" version on Cube GPS2.

### H-RTK ZED-F9P (RM3100) and NEO-F9P (RM3100) series
"UART 10 Pin GPS Port" table is identical to the F9P table above, including 8 VDD_3V3 and 9 "BUZZER- | Open drain Output 0~5V".
**But** the drawings (`H-RTK_F9P_Rover_v2_-_UART_(10Pin).png`, `NEO-F9P_Rover.jpg`) label pins 6-9 **NC**:
VCC 5V (red) / RX / TX / SCL / SDA / NC / NC / NC / NC / GND. **CONTRADICTION** between Holybro's table and its drawing. The drawing matches
the "no external safety switch" note: "Note: This GPS does not have an external safety switch; you should disable the safety switch function".
"UART 6 Pin GPS Port": VCC / RX(in) / TX(out) / SCL1 / SDA1 / GND. "CAN1 & CAN2 Port": 1(red/orange) VCC +5V / 2 CAN1/2_H / 3 CAN1/2_L / 4 GND.
Holybro for Cube: "the UART 6-pin can be connected to the GPS2 port" or the CAN version to CAN1/CAN2.

### DroneCAN models (M8N/M9N DroneCAN, DroneCAN F9P Rover/Helical)
"GHR1.25mm 4Pin": VCC5V (Red) / CAN-H / CAN-L / GND. "Pinout is the same for all Holybro DroneCAN GPS". (The DroneCAN F9P board photo also shows an internal
10-pin debug header "3V3, TX, RX, SWD_IO, SWD_CK, SWO, PB9, PB4, NRST, GND", a 5-pin USB header and a 4-pin CAN header. These are internal, not cable connectors.)

### Does the Holybro 10-pin GPS use pin 8 (FC 3.3 V) for its switch/LED?
- No Holybro GPS schematic is published. The download pages contain only CAD/3D files.
- Evidence it does: (a) DS-009 defines pin 8 as "VDD_3V3 (powers switch and led)", and DS-010 shows the FC supplying FMU_VDD_3V3 there.
  (b) Holybro labels pin 8 "VDD_3V3 | Power +3.3V" on the GPS's own pinout. (c) The legacy Molex variant routes **VDD_3V3, SWITCH_LED, SWITCH** together
  on a 3-pin plug, i.e. the switch and its LED are a self-contained module powered by the FC's 3.3 V.
- Evidence the rest of the GPS does not need pin 8: Holybro sells 6-pin variants of the same units (no pin 8) and lists an onboard "Low noise 3.3V regulator".
- **INFERENCE:** on V1 M8N/M9N/M10 and original H-RTK F9P units, the safety switch and its LED are powered from pin 8 (FC 3V3), while GNSS, compass and RGB LED
  run from the GPS's own regulator on pin 1 (5 V). Whether pin 8 is isolated from the GPS's internal 3.3 V rail is **unknown** (see risks).
- Buzzer: Holybro's GPS pin 9 is "BUZZER- | Open drain Output 0~5V", and Holybro FCs label pin 9 "BUZZER- | 0~5V". Together with the DS-010 low-side
  AO3400A driver, this means the buzzer sits between +5 V (inside the GPS) and pin 9, which the FC sinks (**INFERENCE**, very likely).

**Conclusion Q5:** Holybro GPS pin 2 = RX(in) and pin 3 = TX(out), i.e. GPS-side naming of the same 1:1 wiring. Only V1 M8N/M9N/M10 and the original H-RTK F9P Rover Lite/Helical/Base
use pins 6-9 (switch, LED, 3V3, BUZZER-). M9N/M10 V2 and ZED/NEO-F9P (RM3100) 10-pin cables have pins 6-9 NC per the drawings (Holybro's own ZED table disagrees).
Micro and 6-pin variants are basic 6-pin. DroneCAN variants are 4-pin CAN.

---

## Q6. Holybro flight controllers: GPS1 / GPS2 / CAN

Sources: `holybro_docs_FC_pixhawk-baseboards_pixhawk-baseboard-v1-ports.md`, `..._v2-ports.md`, `..._pixhawk-mini-baseboard-ports.md` (Pixhawk 5X/6X baseboards,
https://docs.holybro.com/autopilot/pixhawk-baseboards/...), `holybro_docs_FC_pixhawk-6c_pixhawk-6c-ports.md` (https://docs.holybro.com/autopilot/pixhawk-6c/pixhawk-6c-ports),
`holybro_docs_FC_pix32-v6_pix32-v6-baseboard-ports.md`, `..._pix32-v6-mini-base-ports.md`, `Holybro_Durandal_Pinouts_v1.0.pdf`
(https://cdn.shopifycdn.net/s/files/1/0604/5905/7341/files/Durandal_Pinouts_v1.0.pdf?v=1693983344), `px4docs_flight_controller_durandal.md`,
`pixhawk-Hardware_FMUv5_Pixhawk4-Pinouts.pdf` (https://github.com/pixhawk/Hardware/blob/master/FMUv5/Pixhawk4-Pinouts.pdf, Holybro Pixhawk 4).
ArduPilot hwdefs: `ardupilot_hwdef_Pixhawk6X_hwdef.dat.txt`, `..._Pixhawk6C_...`, `..._Durandal_...`, `..._fmuv5_...` (Pixhawk4 includes fmuv5), `..._Pix32v5_...`.

GPS1 (10-pin), Pixhawk 6X baseboard v1 / v2 / mini (verbatim, identical on all three):

| Pin | Signal | Volt |
|---|---|---|
| 1(red) | VCC | +5V |
| 2 | TX1(out) | +3.3V |
| 3(black) | RX1(in) | +3.3V |
| 4(black) | SCL1 | +3.3V |
| 5(black) | SDA1 | +3.3V |
| 6(black) | SAFETY_SWITCH | +3.3V |
| 7(black) | SAFETY_SWITCH_LED | +3.3V |
| 8(black) | VDD_3V3 | +3.3V |
| 9(black) | BUZZER- | 0~5V |
| 10(black) | GND | GND |

- Pixhawk 6C and Pix32 v6 (baseboard and mini-base): identical except pin 8 is named **IO_VDD_3V3**, and Pix32 v6 calls pins 4/5 I2C1_SCL1/I2C1_SDA1.
- Durandal (Holybro PDF): 1 VCC +5V / 2 TX(out) / 3 RX(in) / 4 SCL1 / 5 SDA1 / 6 SAFETY_SWITCH / 7 SAFETY_SWITCH_LED / 8 VDD_3V3 / 9 BUZZER- "0V/5V" / 10 GND.
- Pixhawk 4 (Pinouts PDF): 1 VCC +5V / 2 TX(out) / 3 RX(in) / 4 SCL1 / 5 SDA1 / 6 SAFETY_SWITCH / 7 SAFETY_SWITCH_LED / 8 VDD_3V3 / 9 BUZZER "+5V" / 10 GND.

GPS2 (6-pin): 6X "1(red) VCC +5V / 2 TX8(out) / 3 RX8(in) / 4 SCL2 / 5 SDA2 / 6 GND". 6C/Pix32 v6: "UART8_TX(out) / UART8_RX(in) / I2C2_SCL / I2C2_SDA".
Pix32 v6 mini-base calls it "TEL4/GPS2". Durandal: "TELEM4 I2CB" 6-pin (TX(out)/RX(in)/SCL2/SDA2). Pixhawk 4: "UART & I2C B port" (TX(out)/RX(in)/SCL2/SDA2).
CAN (4-pin) on all: "1(red) VCC +5V / 2 CANH / 3 CANL / 4 GND". Holybro prints "+3.3V" in the volt column; CubePilot prints "12 V". These are only column labels for the same signals.
Firmware: the Pixhawk6X hwdef has `PD10 LED_SAFETY OUTPUT` and `PF5 SAFETY_IN INPUT PULLDOWN` (FMU-side copies, same polarity as Q3). 6X/6C/Durandal/Pixhawk4 also have IOMCUs.
Buzzer PWM: 6X `PF9 TIM14_CH1 ... ALARM`, 6C `PB0 TIM3_CH3 ... ALARM`, Durandal `PE5 TIM15_CH1 ... ALARM`, fmuv5 `PE5 TIM9_CH1 ... ALARM`.

**Conclusion Q6:** All of these Holybro FCs follow DS-009 exactly: 10-pin GPS1 with 3V3 on pin 8 and BUZZER- on pin 9, 6-pin GPS2, 4-pin CAN, FC-side TX on pin 2.

---

## Q7. JST GH (headers, housing, land pattern)

Sources: JST GH catalogue https://www.jst-mfg.com/product/pdf/eng/eGH.pdf -> `JST_GH_series_eGH.pdf` (6 pp, PDF dated Apr 2026);
product page https://www.jst-mfg.com/product/detail_e.php?series=105 (redirects to index.php?series=105&lang=2) -> `JST_GH_series_product_page.html`;
crops `JST_GH_eGH_p2_land_pattern_zoom.png`, `JST_GH_eGH_p3_header_pin1_crop.png`, `JST_GH_eGH_p3_housing_pin1_crop.png`.

Specs (verbatim): "Current rating: 1.0 A AC/DC (AWG #26)", "Voltage rating: 50 V AC/DC", "Temperature range: -40 C to +105 C",
"Contact resistance: Initial value/ 30 mOhm max.", "Applicable wire range: AWG #30 to AWG #26, Insulation O.D. 0.76 mm to 1.0 mm",
contact SSHL-002T-P0.2.

Header part numbers and dims (p.3): A = (n-1) x 1.25 mm (pin-1 to pin-n), B = overall width = A + 4.5 mm.

| n | Top entry | Side entry | A | B |
|---|---|---|---|---|
| 4 | BM04B-GHS-TBT | SM04B-GHS-TB | 3.75 | 8.25 |
| 6 | BM06B-GHS-TBT | SM06B-GHS-TB | 6.25 | 10.75 |
| 8 | BM08B-GHS-TBT | SM08B-GHS-TB | 8.75 | 13.25 |
| 10 | BM10B-GHS-TBT | SM10B-GHS-TB | 11.25 | 15.75 |

- Top entry (BMxxB-GHS-TBT) side view: depth 4.25 mm, tail protrusion 0.7, height 4.05 (+0.15 under).
- Side entry (SMxxB-GHS-TB) side view: depth 4.05 mm, tail protrusion 0.8, height 4.25 (+0.1).
- Housing GHR-xxV-S: same A; B = A + 2.5 (e.g. GHR-10V-S A 11.25 / B 13.75; GHR-08V-S 8.75/11.25; GHR-06V-S 6.25/8.75; GHR-04V-S 3.75/6.25).
  Housing depth 4.15 mm, height 5.7 mm. "Housings are designed to prevent incorrect mating."

Pin-1 identification:
- **Top-entry header:** the front-view drawing shows a **triangle mark "▽" on the top face at the No. 1 circuit end**. "No. 1 circuit" is the right-hand pin in JST's front view.
- **Side-entry header:** no molded mark is drawn. "No. 1 circuit" is the **left-hand** pin in JST's front view (looking into the mating opening, PCB at the bottom).
- **Housing:** No. 1 circuit is called out at one end in the drawing. No molded mark is described in the text. In practice pin 1 is the red wire per all vendor docs.

Land pattern (p.2, verbatim note: "The PC board layout figure shown is viewed from the connector mounting surface." "Tolerance for the PCB pattern pitch shall be ± 0.05 and shall not accumulate.").
Signal pads sit in one row along the tail edge, with two mounting (reinforcement) pads on the mating-face side:

| Dimension | Top entry (BM..-TBT) | Side entry (SM..-TB) |
|---|---|---|
| Signal pad width / pitch | 0.6±0.05 / 1.25±0.05 | 0.6±0.05 / 1.25±0.05 |
| Overall: signal pad far edge -> mount pad far edge | 5.6±0.1 | 5.4±0.1 |
| Signal pad near edge -> mount pad far edge | 3.9±0.1 | 3.7±0.1 |
| => signal pad length | 1.7 | 1.7 |
| Mount pad length | 2.8±0.1 | 2.7±0.1 |
| Mount pad width | 1±0.1 | 1±0.1 |
| Outermost signal-pad centre -> mount pad inner edge | 1.35±0.1 | 1.35±0.1 |
| Mount pad outer edge -> header outline | (0.1) | (0.1) |
| Header outline inset from mount pad far edge | (0.3) | (0.25) |
| No. 1 circuit position in land-pattern view (pads row at top, mount pads below) | **right-hand end** | **left-hand end** |

**Conclusion Q7:** The datasheet is saved. Both footprints share pad width, pitch and pad length (0.6 / 1.25 / 1.7) and mount-pad width (1.0, inner edge 1.35 from the end-pin centre).
They differ in mount-pad length (2.8 vs 2.7) and row-to-mount spacing (5.6/3.9 vs 5.4/3.7). Pin 1 sits at opposite ends of the pad row between top-entry and side-entry
in the same top-view orientation. Do not swap TBT for TB without remapping.

---

## Cross-cutting findings that affect a passive 1:1 same-signal-name adapter

1. **No TX/RX swap is needed.** Every vendor uses a 1:1 cable: pin 2 = FC TX -> GPS RX, pin 3 = GPS TX -> FC RX.
   Holybro and Here2 labels are GPS-side (pin 2 "RX(in)"/"GPS_RX"); Pixhawk/Cube labels are FC-side (pin 2 "TX (OUT)"/"TX of AP").
   Map **by pin number** 1->1 ... 5->5, not by matching the text "TX" to "TX". The one exception is the CubePilot mini-carrier and Cube Red carrier pages,
   which print pin 3 = SERIAL_3_TX (unverified; likely a doc error).
2. **GND moves:** Cube GPS1 pin 8 = GND; DS-009 pin 10 = GND and pin 8 = VDD_3V3. A naive 1->1 for pins 1-8 would tie the Holybro GPS's VDD_3V3 pin to Cube GND.
   That is harmless only if the GPS's pin 8 connects to nothing but the switch and LED, which is **unknown**. Route 10-pin pin 10 <-> 8-pin pin 8.
3. **Cube GPS1 provides no 3.3 V.** A V1 Holybro or original H-RTK F9P switch and LED need FC 3V3 on pin 8 (inferred). Through a passive adapter on a Cube, the switch cannot assert SAFETY
   and the LED cannot light. Options: leave pins 6/7/8 open and disable the safety switch in firmware, or add a 3.3 V source (no longer passive).
   Do not feed 5 V to pin 8: it would put 5 V on the IOMCU PB5 SAFETY input (5 V tolerance not verified).
   Current V2 M9N/M10 and ZED/NEO-F9P(RM3100) cables leave pins 6-9 NC, so none of this applies to them.
4. **Buzzer cannot pass through Cube GPS1.** DS-009 pin 9 is a sinking "BUZZER-" (buzzer powered from 5 V inside the GPS). The Cube has no such pin.
   Its buzzer output is the 6-pin USB/HMI header pin 5 "BUZZER_OUT", an LT3469 boosted piezo drive at "Battery Voltage". **Never connect GPS pin 9 to Cube BUZZER_OUT.** Leave pin 9 NC.
5. **Reverse adapter (Here2 8-pin -> Holybro 10-pin GPS1):** 1-5 straight, Here2 6 -> 6, Here2 7 -> 7, Here2 8 (GND) -> 10, and leave FC pins 8 (3V3) and 9 (BUZZER-) unconnected.
   Polarity is the same on both sides (active-high button with FC pull-down, active-low LED sink, Holybro FCs also use IOMCU/FMU code from Q3).
   This works if the Here2 sources its own button pull-up voltage (inferred from the fact that it works on the Cube).
6. **CAN is identical everywhere** (1 5V, 2 CAN_H, 3 CAN_L, 4 GND on 4-pin GH) for Cube, Holybro FCs, Here2-CAN, Here3/3+/4, HerePro and Holybro DroneCAN GPS.
   No adapter is needed beyond a straight GH-4 cable.
7. **Holybro's own Cube guidance** is to use the 6-pin "2nd GPS" variant on Cube **GPS2**, or the CAN variant, rather than adapting 10-pin to GPS1.
8. ArduPilot ProfiLED-on-IOMCU mode (opt-in) turns GPS1 pins 6/7 into push-pull outputs, which could fight a GPS's switch. Leave it disabled when a switch is attached.

## Files in `../datasheets/` NOT fetched by this research
The directory also holds files this research did not download (presumably added by another process):
`B5819W_C8598.pdf`, `JST_eGH.pdf`, `JST_SM10B-GHS-TB_C2683602.pdf`, `JUSHUO_GH125-S06DCA-00_C2886769.pdf`, `JUSHUO_GH125-S08DCA-00_C2886771.pdf`,
`KT-0805G_C2297.pdf`, `KT-0805Y_C2296.pdf`, `PZ254V-12-20P_C492427.pdf`, `SN74LVC2G14_C37361.pdf`, `XC6206P332MR_C5446.pdf`, `txt/`. This research did not touch them.
Also saved but not useful: `pixhawk-Hardware_FMUv2_PX4FMUv2.4.5.pdf` (vector-only, no text layer; FMU board only), `ProfiCNC_The-Cube_FMU_REV_1B_Schematic_Prints.pdf` (older F4 Cube).
