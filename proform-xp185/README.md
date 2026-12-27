# ProForm XP 185 U under-desk bike (ESPHome)

Turns a ProForm XP 185 U (Sears 831.21741.0 / ICON PFCCEX01210) into an
under-desk bike controlled by an ESP32 running ESPHome, with a small
OLED + rotary encoder module as the local UI and everything exposed to Home
Assistant.

**The original console and handlebars are left intact.** The only thing the
build touches is the 8-pin harness coming up from the base: unplug it from the
console, plug it into the new controller. Put the harness back and the bike is
stock again.

The bike has no lower control board and no serial bus: the console *is* the
controller. It drives a 6 V gearmotor that moves the magnetic brake, reads that
motor's feedback potentiometer, counts a crank reed switch, and amplifies the
grip pulse pads. `desk-bike.yaml` reproduces the first three from an ESP32 and
takes heart rate from a BLE chest strap instead of the grips.

> ⚠️ Not affiliated with ICON / ProForm. Check everything with a meter before
> applying power; you are responsible for your own hardware.

## Bill of materials

| Part | Notes |
|---|---|
| ESP32 board | **Default:** ESP32‑C6 Super Mini on a half‑size Perma‑Proto ([below](#half-size-perma-proto-build-esp32-c6-super-mini)). The ESP32‑S3 Super Mini, Waveshare ESP32‑S3‑Zero, ESP32‑DevKitC V4 (breadboard build) and ESP32‑C3 Super Mini have their pin maps as comments in the YAML. |
| 1.3" OLED + EC11 encoder module (Estardyn, SH1116 driver, I2C) | The same module as the scroller project: SDA, SCL, VCC, GND, encoder A/B, PSH, CON (KEY1), BAK (KEY0). |
| H‑bridge | **Recommended:** two MOSFET half‑bridges from IRF4905 + IRFZ44N + 2N3904 (below). Alternatives: a DRV8833/TB6612 module, or a dual 5 V relay board. |
| 5 V supply | USB‑C receptacle with **5.1 kΩ from CC1 and CC2 to GND**, 2 A or better. 470 µF + 100 nF at the bridge's motor rail, 100 nF across the motor. |
| Mating connector for the harness | Whatever the console used (an 8‑pin JST‑XH‑style header on the console PCB), or splice a pigtail. |
| BLE heart‑rate strap (optional) | Anything exposing the standard Heart Rate Service. |
| Resistors | 2 × 10 kΩ (GPIO pull‑downs on the bridge inputs), 2 × 470 Ω, 2 × 1 kΩ, 2 × 5.1 kΩ (USB‑C CC). |

## Circuit

### 8‑pin harness from the base (measured on this bike)

| Pin | Bike wire | Function | Goes to |
|---|---|---|---|
| 1 | blue | Motor A | bridge output A |
| 2 | yellow | Motor B | bridge output B |
| 3 | red | Pot supply | **3V3** (not 5 V, so the wiper stays inside the ADC range) |
| 4 | white | Pot wiper | `pin_pot` (GPIO6) |
| 5 | black | Pot ground | GND |
| 6 | green/white | Chassis ground | GND (common with 5 and 8 on the console PCB) |
| 7 | green | Reed switch | `pin_reed` (GPIO7); 10 kΩ pull‑up to 3V3 on the board, internal pull‑up also on |
| 8 | gray | Reed switch return | GND |

The colours are in connector order on this bike. Meter yours before connecting:
a few ohms between 1 and 2 (motor), the highest pot reading between 3 and 5,
and both motor wires open to everything else.

Pins 1/2 reverse polarity across the motor to move the magnets toward or away
from the flywheel. The console's own bridge used one 2N4401 + 2N4403 per
side, so the motor's stall current is under 600 mA.

### ESP32 pin map (defaults in the YAML `substitutions:`)

| Signal | ESP32‑C6 Super Mini (default) | DevKitC V4 (breadboard) | Notes |
|---|---|---|---|
| Bridge IN1 | GPIO2 | GPIO18 | 10 kΩ pull‑down so the motor can't run during boot |
| Bridge IN2 | GPIO3 | GPIO19 | same |
| Pot wiper | GPIO6 | GPIO34 | ADC1 |
| Reed switch | GPIO7 | GPIO27 | other side to GND |
| OLED SDA / SCL | GPIO19 / GPIO18 | GPIO21 / GPIO22 | 3V3 and GND to the module |
| Encoder A / B | GPIO14 / GPIO1 | GPIO16 / GPIO17 | internal pull‑ups |
| Encoder push (PSH) | GPIO4 | GPIO25 | internal pull‑up |
| Back (BAK / KEY0) | GPIO8 | GPIO26 | internal pull‑up |
| Confirm (CON / KEY1) | GPIO20 | GPIO33 | internal pull‑up |

For the DevKitC, set `esp_board: esp32dev` and the pins from the comment
block in the YAML; the S3 Super Mini and S3‑Zero maps are there too.
On the C6, GPIO4 and GPIO8 are strapping pins. They are safe for
the encoder and buttons because those idle high on pull‑ups and are only
read after boot. GPIO9 (BOOT strap) and GPIO15 (on‑board LED) are not used.

### Recommended bridge: two MOSFET half‑bridges

![H-bridge schematic](wirestudio/hbridge-schematic.png)

(Editable SVG: `wirestudio/hbridge-schematic.svg`.)

Three parts per half‑bridge, no heat, nearly the full 5 V at the motor, and
the FET body diodes handle flyback. Build two, one per motor pin.

| Part | Pin | Connects to |
|---|---|---|
| IRF4905 (P‑MOSFET) | source | +5 V rail |
| IRF4905 | drain | MOTOR pin (harness 1 or 2) |
| IRF4905 | gate | node D |
| IRFZ44N (N‑MOSFET) | source | GND |
| IRFZ44N | drain | MOTOR pin |
| IRFZ44N | gate | node D |
| R1 470 Ω | | node D to +5 V |
| Q1 2N3904 (or 2N2222 / BC337) | collector | node D |
| Q1 | emitter | GND |
| Q1 | base | R2 1 kΩ to ESP GPIO (IN1 or IN2) |
| R3 10 kΩ | | ESP GPIO to GND |

GPIO **high** → Q1 on → node D ≈ 0 V → P‑FET on, N‑FET off → motor pin at
5 V. GPIO **low** → Q1 off → node D pulled to 5 V → P‑FET off, N‑FET on →
motor pin at GND. A floating GPIO at boot reads low through R3, so both pins
start grounded. TO‑220 pinout, flat face toward you, legs down, left→right:
**G‑D‑S**, tab = drain. 2N3904 flat face toward you: **E‑B‑C**. IRF9540
substitutes for the IRF4905. Do not use the 600 V FQPF parts on the low
side; their 3–5 V threshold is too high for a 5 V gate.

| IN1 | IN2 | Pin 1 | Pin 2 | Motor |
|---|---|---|---|---|
| low | low | GND | GND | off (dynamic brake) |
| high | low | +5 V | GND | direction A |
| low | high | GND | +5 V | direction B |
| high | high | +5 V | +5 V | off |

No combination passes current through a leg. The YAML still passes through
all‑off for one 50 ms tick before reversing.

### Alternative: dual relay board

Two SPDT relays: relay 1 COM → motor pin 1, relay 2 COM → motor pin 2, both
NO → +5 V, both NC → GND, VCC/JD‑VCC → 5 V, IN1/IN2 → the bridge GPIOs. Most
boards are active‑low: set `bridge_active_low: "true"`. If a relay clicks in
during boot, add 10 kΩ from that IN pin to 5 V.

### Power and grounding

One 5 V supply feeds everything. The ESP takes its 3.3 V from its own
regulator; the pot is fed from that 3.3 V. Make a single star ground at the
bridge/ESP; the harness grounds (5, 6, 8) and the chassis all land there.
Bring the motor rail in through the 470 µF + 100 nF pair at the bridge.

### Layout (perfboard)

Left to right, matching signal flow:

1. **USB‑C receptacle** with the two 5.1 kΩ CC resistors, feeding a 5 V rail
   along the top edge and GND along the bottom.
2. **Bridge** next to the harness connector: the two TO‑220 pairs side by
   side, their 2N3904 drivers and 470 Ω / 1 kΩ / 10 kΩ in front of them, the
   470 µF across the rails right there.
3. **Harness header** (8‑pin) on the edge: 1/2 to the bridge outputs, 3 to
   3V3, 4 to `pin_pot`, 5/6/8 to GND, 7 to `pin_reed`.
4. **ESP32** in the middle, GPIO side facing the bridge.
5. **OLED/encoder module** on a 4‑pin + 5‑pin header (or a short ribbon) so it
   can mount on the desk edge; keep the I2C leads under ~30 cm.

### WireStudio design

`wirestudio/design.json` models the whole controller for
[wirestudio](https://github.com/moellere/WireStudio): board, I2C bus, OLED,
encoder, three keys, pot ADC, reed input, and the MOSFET bridge as an
`hbridge_mosfet` component. That component and the library subcircuit
support it relies on shipped in WireStudio 0.3x
([WireStudio#262](https://github.com/moellere/WireStudio/pull/262)). The same
design is saved on the studio at wirestudio.dorktool.com as `desk-bike`.

| File | What it is |
|---|---|
| `wiring.txt` | pin map, passives, power budget; validates with no warnings in strict mode |
| `bom.csv` | every part with designators: Q1/Q4 IRF4905, Q2/Q5 IRFZ44N, Q3/Q6 2N3904, R1–R6, C1, C2, J1 motor terminal, J2 USB-C with R7/R8 and C3 |
| `desk-bike.skidl.py` | run with SKiDL to get `desk-bike.kicad_sch` |
| `cpl.csv` | JLCPCB pick-and-place positions |
| `desk-bike.kicad_pcb` | placed and autorouted board (Freerouting through wirestudio: 179 segments, 7 vias, every pad bound to its net) |
| `desk-bike-fab.zip` | JLCPCB upload bundle from the routed board: Gerbers, drill, BOM, CPL |

```
wirestudio-generate proform-xp185/wirestudio/design.json --strict \
  --out-ascii proform-xp185/wirestudio/wiring.txt
```

The USB-C input and its CC resistors are the `psu` instance of the
`usb_c_power_in` library part (WireStudio 0.39.0,
[#298](https://github.com/moellere/WireStudio/pull/298)): J2, R7/R8 5.1k, C3
10 µF, VBUS on the 5 V rail. The 8-pin harness connector needs passthrough connector
pins and a `net` connection target
([WireStudio#300](https://github.com/moellere/WireStudio/issues/300)); until
then add it in KiCad. The YAML wirestudio renders is a skeleton;
`desk-bike.yaml` is the real firmware (control loop, display pages, ride
tracking).

## Half-size Perma-Proto build (ESP32-C6 Super Mini)

![Half-size Perma-Proto layout](perma-half/layout.png)

(Editable SVG: `perma-half/layout.svg`. `perma-half/draw_layout.py` holds
every part and wire by hole label and draws the picture and the tables from
that data; edit it there and re-run. `perma-half/METHOD.md` describes how
the layout was made and checked.)

The whole controller fits an Adafruit half‑size Perma‑Proto (product 1609,
81 × 51 mm). Holes are named by the board's own silkscreen: columns 1–30,
rows J–F above the centre channel and E–A below. Each column is two 5‑hole
strips, F–J and A–E, and they are not joined across the channel.

- **U1, ESP32‑C6 Super Mini**, plugs into two 1×10 female headers at C1–C10
  and G1–G10, USB‑C at the left edge for flashing. Unplug it to reach the
  left mounting screw. Its header rows are taken as 0.6 in (15.24 mm)
  apart, so they straddle the channel on rows C and G: **test‑fit the
  module in the two sockets before soldering them.** Row G carries 5V, GND,
  3V3, GP20, 19, 18, 15, 14, 9, 8; row C carries TX, RX, GP0…GP7.
- **Leave two pins off the module:** when you solder the male header to
  the module's 5V/GND/3V3 side, pull the pins for **GP15** and **GP9** out
  of the strip first (or pull those two contacts out of the G7 and G9
  socket positions). GP15 drives the on‑board LED, which would hold a
  pulled‑up input low. GP9 is the BOOT strap, so an encoder phase sitting
  low at power‑up would stop the board booting. Strips 7 and 9 then carry
  PSH and TRB from GP4 and GP1 instead.
- **CN1**, a 1×9 male header at I4–I12, is in the OLED/EC11 module's own pin
  order (CON SDA SCL PSH TRA TRB BAK GND VCC), so the cable is a straight
  9‑way Dupont lead. CON, SDA, SCL, TRA and BAK (GP20, 19, 18, 14, 8) reach
  it through their own strips. PSH (GP4) and TRB (GP1) come up on the
  solder side, A7–H7 and A4–J9. GND comes from the rail (J11–TN11) and VCC
  from the 3V3 strip (I3–G12, solder side). **Meter CN1's GND pin to U1's
  GND before first power:** a GND jumper landed on the + rail instead of
  TN11 still half works from the module's USB (the display comes up, then
  goes blank with I2C errors), and puts 5 V on the module's ground when the
  power port is used.
- **Rails:** both + rails are 5 V and both − rails are GND, tied at columns
  27 and 28. The USB‑C breakout comes in at BP30 / BN30. U1's GND strip
  links to the top − rail at J2–TN2. There is no 3V3 rail: 3V3 is U1's
  strip at column 3, wired on the solder side to the CN1 VCC strip (G12)
  and to bottom strip 11 (E11), which serves the pot supply and R7.
- **D1 (1N5817)**, cathode in J1, anode in TP1, feeds U1's 5V pin from the
  rail. It lets you plug a laptop into the module while the supply is
  connected without back‑feeding either one, and the laptop can't drive
  the motor. A 1N4001 also works (U1 then sees about 4.2 V, still fine for
  its LDO).
- **Bridge:** half‑bridge A in columns 13–18, B in 20–25. Each P‑FET stands
  in row J and its N‑FET in row A, in the same three columns (G D S). Short
  jumpers carry the gate and motor nets across the channel. Every TO‑220
  stands with its metal tab toward the top edge. The 2N3904 drivers sit in
  row C with the flat face toward row A. IN1 (GP2) and IN2 (GP3) run on the
  solder side from B5 / B6 to B13 / B20. The 10 kΩ boot pull‑down goes from
  base to emitter rather than from the GPIO to GND. The effect is the same:
  a floating GPIO leaves the transistor off and both motor pins grounded.
- **C1 (470 µF)** stands across the top rails at columns 13–14: + lead in
  TP14, stripe (−) lead in TN13. An 8 mm can clears Q1. A 10 mm can may touch
  Q1's top corner, so lean it slightly toward column 12.
- **C2 (100 nF across the motor)** stands in I17–I19 at 5.08 mm spacing.
  A solder‑side wire from G24 to G19 brings MOTOR B to strip 19, so the
  capacitor doesn't have to reach across the seven columns between the two
  motor outputs. C2 and the other 100 nF capacitors are non‑polar ceramics
  (X7R, 50 V, marked 104); C2 has to be, because the bridge reverses the
  voltage across the motor.
- **Source links:** the source leg of each MOSFET is linked to its rail on
  the solder side, from the leg's own pad (or bend the leg over to the rail
  pad).
- **Cat‑6 pigtail (T568B), RJ45 pin = harness pin:** 1 white/orange H17
  (motor A), 2 orange H24 (motor B), 3 white/green C11 (pot 3V3), 4 blue B9
  (wiper, GP6, 100 nF to GND at A9), 5 white/blue H2 (pot GND, at U1's GND
  strip), 6 green BN26 (chassis), 7 white/brown A10 (reed, GP7, 10 kΩ
  pull‑up R7), 8 brown BN10 (reed return). Each signal stays twisted with
  its return. These are the Cat‑6 colours. The bike's own
  wires use different ones (see the harness table), so go by pin number: a blue
  bike wire is motor A, but the blue Cat‑6 wire is the wiper.

The full wire list, jumper list and parts list are printed under the
drawing. A netlist check run over the same data confirms every net and finds
no shorts.

Its printed enclosure is in [`perma-half/enclosure/`](perma-half/enclosure/README.md):
a 122.5 × 57 × 51.6 mm tray and lid with a keystone cage for the Cat‑6
harness, a USB‑C power port, the Super Mini's USB‑C exposed at the other end,
and the OLED/encoder module in the lid. Print `fit_test.stl` first.

![Half-size enclosure](perma-half/enclosure/tray.png)

## Breadboard build (830-point)

![Breadboard layout](wirestudio/breadboard-layout.png)

(Editable SVG: `wirestudio/breadboard-layout.svg`; the wire list is printed on
the drawing.)

The ESP32‑DevKitC V4's pin rows are 1.0 in apart, so on a single 830‑point
board only **one** free tie point exists per pin, along one header. The
layout puts the module in rows **i** and **a** with the 3V3‑side header on
row i, so row **j** serves 5V, GND, 3V3, GPIO34, 27, 25, 26 and 33. The six
signals on the other header (GPIO16, 17, 18, 19, 21, 22) are reached by
seating a jumper in hole **e** of that column *before* pressing the module
in; it runs under the board and exits at the centre channel.

- Rails: + = 5 V, − = GND on both edges, joined at column 63; 5 V in from the
  USB‑C breakout at column 1. C1 470 µF (col 24) and C3 100 nF (col 53)
  across the bottom rail. A 3V3 mini‑bus is column 22 (rows f–j).
- Bridge on the bottom block: Q1/Q2/Q3 in columns 25–35, Q4/Q5/Q6 in
  40–50, standing TO‑220s with G‑D‑S in adjacent columns of row b, GPIO
  nodes at columns 36 and 51.
- RJ45 breakout in row j, columns 54–61 (pins 1–8, T568B colours); C2
  100 nF between the two motor pins (g57–g58).
- OLED/encoder cable on a 9‑pin header in row j, columns 25–33.

## Printed enclosure

See [`enclosure/`](enclosure/README.md): a parametric base + lid around the Perma‑Proto snap‑in tray, with a keystone port for the Cat‑6 harness extension, a USB‑C slot and the OLED/encoder module in the lid.

![Enclosure base](enclosure/base.png)

## The local UI

| Control | Action |
|---|---|
| Encoder turn | resistance level 1–8 (also `number.desk_bike_resistance_level` in HA) |
| Encoder push, short | next display page |
| Encoder push, hold 1–3 s | reset ride time and distance |
| Back | drop to level 1 (coast) and remember the previous level |
| Confirm | return to the remembered level |

Pages: **Ride** (level, rpm, ride clock, distance, time of day, heart rate),
**Goals** (odometer, next milestone, progress bar), **Heart rate** (large, plus strap status), **Brake** (pot voltage, target,
moving/idle, fault — the calibration page).

## Calibration

The brake is positioned by **burst‑and‑settle**: the motor runs for a short
burst, stops, waits 100 ms, and only then is the pot read (8‑sample average,
no motor current flowing, so no ground bounce and no coasting error). The
loop then decides the next burst, shorter as it gets close, and stops when
the settled reading is within `deadband_v` of the target. A move that
doesn't advance the wiper for `max_stalled_bursts` bursts, or runs past
`stall_timeout_ms`, raises **Brake Motor Fault**.

The motor is only driven while the pot looks connected. Every 2 s, and before
each move, the loop checks that the wiper is between `pot_min_v` and
`pot_max_v` and that it doesn't follow the ESP's internal pull‑up and
pull‑down by more than `pot_open_swing_v` (an unplugged wiper floats at a
believable voltage, so the range alone would miss it). If the check fails, the
OLED shows **NO BRAKE**, Brake Motor Fault is on and the motor stays off. The
last level asked for, including the one restored at boot, is applied as soon as
the pot checks out, so **plugging the harness in while powered moves the
brake.**

Levels map to wiper voltages through the eight‑entry `level_volts` table.
Magnetic drag rises steeply as the gap closes, so the useful tension lives in
the last part of the travel; a linear spread puts most levels where you feel
almost nothing. Measure the two ends, then bunch the levels toward the heavy
end:

1. Flash with the defaults and open the **Brake** page (or Home Assistant).
2. Press **Brake Jog IN1** a few times and watch the voltage. If it *rises*,
   leave `in1_raises_pot: "true"`; if it falls, set `"false"`.
3. Jog to the lightest position you want as level 1 and note the voltage, v1.
4. Jog the other way until the motor stalls at the heavy end, back off a few
   hundredths of a volt, note the voltage, v8. Pedal: this is level 8.
5. Fill `level_volts` with eight values from v1 to v8. A good start is
   `v1 + (v8 - v1) * sqrt((i - 1) / 7)` for i = 1..8, which is what the
   default table is for v1 = 0.40, v8 = 2.90. Then ride a few minutes at each
   level and move individual entries until the steps feel even.
6. Re‑flash.

If a level change ends in **Brake Motor Fault**, the Brake page shows the
settled position, the target and the burst count: a target outside the
measured range, the wrong `in1_raises_pot`, or a jam are the usual causes.
Change the level again to clear it.

## Distance, odometer and milestones

Distance is what a bike with a **27.5 in tire** would cover: 2.194 m per wheel
turn. A tire size alone doesn't give distance per pedal stroke, so there is
also a virtual `gear_ratio` (wheel turns per crank turn). The default 2.1 is
about a 34T x 16T gear: 4.61 m per stroke, 12 mph at 70 rpm. Change either
substitution to taste; `use_miles` switches the OLED and milestone text.

- **Ride Distance / Ride Time / Speed** are per session (hold the encoder to
  reset).
- **Odometer** is lifetime distance. The crank count behind it is stored in
  flash (written at most every 5 minutes) so it survives reboots and OTA
  updates. It is `total_increasing` with `device_class: distance`, which is
  what Home Assistant's utility meter needs.
  `desk_bike_package.yaml` is a ready package with daily, weekly, monthly
  and yearly meters. Copy it into `<config>/packages/` keeping an underscore
  name: HA uses the filename as the package slug and rejects hyphens.
- **Milestones** unlock on lifetime distance: Length of Manhattan, English
  Channel, Pontchartrain Causeway, a marathon, Panama Canal, Hadrian's Wall
  (117.5 km), a century ride, Katy Trail, Grand Canyon, Across Arkansas
  (I-40, 458 km), Natchez Trace, Pacific Coast Highway, Land's End to John
  o'Groats, a Tour de France, Appalachian Trail, Route 66, New York to LA,
  the Ming Great Wall, and around the Earth. The list is one table in the
  YAML; keep it sorted if you add your own.
  Each unlock publishes **Last Milestone**, shows a 15 s banner on the OLED,
  and fires the HA event `esphome.desk_bike_milestone` (`title`,
  `odometer_km`) for automations. **Next Milestone** and **Milestone
  Progress** show what's coming; the OLED's *Goals* page has the same with a
  progress bar.

## What Home Assistant keeps

`desk_bike_package.yaml` stores the numbers in Home Assistant, so a reboot,
power cut or reflash of the bike doesn't lose them. The firmware needs nothing
extra.

| Entity | What it holds |
|---|---|
| Saved Level | The last resistance level. Set again when the bike comes back from a reboot; after a mere connection drop the bike's own level wins |
| Total Distance, Total Ride Time | Running totals that only go up, built from the increases in the bike's readings |
| Current Ride Time / Distance | This ride, carried across a reboot |
| Last Ride Time / Distance | The last finished ride; long‑term statistics keep their history |
| Ride Log | Number of rides, with the latest 50 in its `rides` attribute (end time, minutes, km, miles) |
| Distance Today / This Week / Month / Year | Utility meters on Total Distance |

A ride ends after 15 minutes without pedaling, or at once on Reset Ride. Rides
under a minute aren't logged. The OLED still shows the bike's own ride clock,
which restarts at 0:00 with the bike.

### Dashboard

[`homeassistant/`](homeassistant/) has a dashboard with the next milestone on a
map, the current ride, totals, distance and time per day, and recent rides.

1. Copy `desk-bike-map.js` to `<config>/www/desk-bike/`.
2. Under **Settings → Dashboards → ⋮ → Resources**, add
   `/local/desk-bike/desk-bike-map.js` as a JavaScript module.
3. Create an empty dashboard, open its raw configuration editor and paste
   `dashboard.yaml` (check the entity ids, as for the package).

The map lays your lifetime distance along the milestone's real route: orange is
ridden, grey is still to go. Routes are a few waypoints joined by straight
lines. The names and distances mirror the milestone table in `desk-bike.yaml`,
so change both together.

## Heart rate

Set `hrm_mac`. On boot with the strap on, the ESPHome log lists nearby BLE
devices with their MACs. The **Heart rate** page shows whether the strap is
connected. (The grip electrodes on the handlebars are not used; they need
both hands on the bars, which doesn't fit desk use. An AD8232 version lives
in this repo's history if you ever want it.)

## Entities

| Entity | Type | Purpose |
|---|---|---|
| Resistance Level | number 1–8 | Sets the brake |
| Cadence, Crank Revolutions | sensor | From the reed switch |
| Ride Time, Ride Distance, Speed | sensor | Session counters; Reset Ride button clears them |
| Odometer | sensor | Lifetime distance, kept in flash; source for HA utility meters |
| Last Milestone, Next Milestone, Milestone Progress | text / sensor | Distance achievements |
| Pedaling | binary | Cadence > 0 |
| Heart Rate | sensor | From the BLE strap |
| Button, Back, Confirm | binary | The module's keys, for your own automations |
| Brake Position, Brake Moving, Brake Motor Fault | diagnostics | Loop state |
| Brake Jog IN1 / IN2 / Stop | buttons | Calibration and manual override |

## Config layout

`desk-bike.yaml` follows the same shape as the scroller project: `common/
base.yaml` and `common/sensor.yaml` are merged in, fonts come from
`common/fonts/` (slkscr, BebasNeue‑Regular, arial). Remember that a
`base.yaml` brings wifi/api/ota/logger in through `packages:`, which
deep‑merge, so the `wifi:` block here only adds `fast_connect` and
`power_save_mode: none`. Keys merged with `<<:` do not deep‑merge, so this
file's `sensor:` list replaces `sensor.yaml`'s; uptime and Wi‑Fi signal are
repeated in it.

## Not included (yet)

- **Bluetooth FTMS** so Zwift or similar can read cadence and set resistance.
  ESPHome's `esp32_ble_server` can host the service, but the ESP would then be
  a BLE central (strap) and peripheral (FTMS) at once, so budget memory.
- A power estimate. The console's watts were a lookup of level × cadence; do
  the same in a template sensor once you have numbers you trust.
