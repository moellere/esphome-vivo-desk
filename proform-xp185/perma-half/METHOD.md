# Perma-Proto layout output: method and WireStudio handoff

This note covers how the half-size Perma-Proto layout in this folder was
made and checked, and what WireStudio would need in order to produce the
same output from its own project data. The worked example is the desk-bike
controller: an ESP32-C6 Super Mini, two discrete MOSFET half-bridges, an
OLED/EC11 header and a Cat-6 pigtail, all on an Adafruit half-size
Perma-Proto (product 1609).

## What was produced

| File | What it is |
|---|---|
| `draw_layout.py` | The single source: board geometry, strip nets, parts, wires and off-board wires, all as hole labels. It renders everything below. |
| `layout.svg` / `layout.png` | Top view of the board at a true scale (30 px per 0.1 in), plus a legend and four tables on the same sheet. |
| `check_netlist.py` | A netlist check over the same data. It prints `NETLIST OK` or lists the problems, and exits non-zero on a problem. |
| `../desk-bike.yaml` | Firmware pin map (`substitutions:`) kept in step with the board. Validated with `esphome config` and a full compile. |
| `../README.md` | Build notes for the board, using the same hole names. |

The sheet holds:

1. **The board drawing**, showing:
   - every hole;
   - the rails, in their real polarity;
   - each 5-hole strip tinted by the net it carries;
   - the parts drawn as simple outlines on their holes;
   - top-side jumpers as solid green lines and solder-side wires as dashed purple lines, with motor-current paths drawn thicker;
   - off-board wires as stubs running out to tagged labels (RJ1–RJ8, V+/V−).
2. **Off-board wires:** tag, hole, and the wire colour and function, with the RJ45 pinout in T568B.
3. **Jumpers and links:** from, to, side (top or under), and purpose, with the wire gauge on the current-carrying ones.
4. **Cable table:** the pin order of the 9-way module cable, mapping each pin to its hole, the module signal and the ESP GPIO.
5. **Parts:** ref, part, holes in pin order, and orientation notes.

## Inputs used

- **Board geometry,** taken from the Adafruit 1609 product page and photos:
  - 81 × 51 mm, 30 columns, rows J–F and E–A;
  - a 0.3 in centre channel;
  - each column is two 5-hole strips (F–J and A–E), not joined across the channel;
  - four rails: top outer −, top inner +, bottom inner −, bottom outer +;
  - mounting holes in the channel at columns 1 and 30.

  The rail polarity was read from the silkscreen in the product photo, not assumed.
- **Module pinout** (ESP32-C6 Super Mini), in physical order per header with USB at the top, read from the vendor's pinout drawing:
  - left header: TX, RX, GP0–GP7;
  - right header: 5V, GND, 3V3, GP20, GP19, GP18, GP15, GP14, GP9, GP8;
  - header rows taken as 0.6 in apart.

  Constraints added with it:
  - strapping pins 4, 5, 8, 9 and 15, with GP9 as the BOOT strap;
  - the ADC1 range, GPIO0–6, needed for the pot;
  - the on-board loads: the status LED on GP15 and the WS2812 data input on GP8.

  The layout was first drawn for an ESP32-S3 Super Mini (9-pin headers) and then re-pinned for the C6. The first web source for the C6 contradicted itself, so the vendor drawing was used.
- **Circuit netlist,** taken from the agreed schematic:
  - two half-bridges, each built from an IRF4905 P-FET, an IRFZ44N N-FET, a 2N3904 driver, a 470 Ω gate pull-up, a 1 kΩ base resistor and a 10 kΩ base pull-down;
  - a reed switch with a 10 kΩ pull-up;
  - a 100 nF filter on the pot wiper;
  - D1 (1N5817) feeding the module's 5V pin from the rail;
  - bulk and decoupling capacitors.
- **Connector pinouts:**
  - the OLED/EC11 module header order: CON SDA SCL PSH TRA TRB BAK GND VCC;
  - Cat-6 in T568B, with RJ45 pin n wired to harness pin n.
- **Build preferences from the user:**
  - the module is socketed and may sit at the board edge;
  - wires may run on the solder side;
  - the Cat-6 conductors are soldered straight to holes.

## Data model

Everything is addressed by the hole label printed on the board, for example
`J16`, `C3` or `TP30`. Rails are `TN`/`TP`/`BN`/`BP` plus a column number.

```python
STRIPS   = {(col, "T"|"B"): (net_class, label)}            # tint + label per 5-hole strip
PARTS    = [(ref, kind, value, [holes in pin order], note)]
WIRES    = [(from_hole, to_hole, "top"|"under", note, heavy)]
EXTERNAL = [(tag, hole, colour, note)]                      # off-board conductors
```

- **Pin order is fixed per package**, so the hole list alone carries the
  pinout: TO-220 MOSFET = G D S, TO-92 = E B C, diode = K A, electrolytic = + −,
  and a header follows its own signal list.
- **Connectivity comes from holes, not from drawn lines.** A hole belongs to
  its strip (column plus half) or its rail. A wire joins two strips. A part
  pin is on whatever strip its hole is in. Strips joined this way form the
  nets.
- **Net classes** (+5V, GND, 3V3, module 5V, GPIO, base, gate, motor out)
  drive the strip tint and the legend. These are presentation only; the
  checker works from the connectivity.

## Placement method

The layout was placed by hand, guided by the rules below. They are written
as checks a tool could run or apply.

1. **Module first.** A DIP-style module straddles the channel when its
   header-row spacing lets each row land on a different half (here rows C
   and G). Each module pin then owns one 5-hole strip, which leaves up to 4
   free holes per pin for its connections. Put it at an edge so USB is
   reachable. If it covers a mounting hole, it has to be socketed.
2. **Headers in the far end's pin order.** Put the module-cable header on
   the strips its signals already occupy, in the order of the module at the
   other end, so the cable is a straight 1:1 lead. Run a wire only for the
   signals that don't line up (here PSH, TRB, GND and VCC).
   **Pins with an on-board load or a boot strap are left off the header.**
   The C6's GP15 drives an LED that would hold a pulled-up input low, and
   GP9 must be high at reset. Pulling those two pins from the module's
   header frees strips 7 and 9 for PSH and TRB, which are wired up from
   GP4 and GP5. The checker treats an omitted pin as connected to nothing.
3. **Height clearance.** No header or tall part may sit under a socketed
   module or inside its outline. The first pass put the header in row H,
   under the raised module's edge, and it moved to row I.
4. **Power stage in repeated columns.** Each half-bridge takes 6 columns:
   - the P-FET in row J and the N-FET in row A, in the same 3 columns (G D S);
   - the driver transistor and its resistors in the bottom half beside them;
   - the gate and drain (motor) nets cross the channel on short jumpers;
   - the source legs reach the rails from their own pads.

   The second bridge is a copy of the first, shifted 7 columns.
5. **Physical orientation is stated, not implied.** Each TO-220 has its
   tab toward the top edge, and each TO-92 its flat face toward row A. Both
   appear in the drawing and in the notes, because a reversed TO-220 swaps
   G and S on the board.
6. **Rails.**
   - Tie the top and bottom rails with heavy jumpers near the power entry.
   - Put the bulk capacitor right at the entry.
   - Add one 100 nF capacitor at the bridge.
   - Leave no 3V3 rail when only a few points need 3V3: wire those strips from the module's 3V3 strip instead.
7. **Off-board conductors.**
   - Each conductor lands on a free hole of the strip it belongs to.
   - Signal/return pairs stay next to each other, as in the cable's twisted pairs.
   - Filter parts sit at the landing point: here the wiper capacitor sits at the wiper hole and the pull-up at the reed hole.
8. **Wire side.**
   - Short jumpers that cross the channel, and heavy current links, go on top.
   - Long signal runs that would cross parts go underneath.
   - A solder-side wire may pass under the module; a top jumper may not.

## Rendering conventions

- **Scale:** 30 px per 0.1 in. Board outline, hole positions and rails are drawn to scale from the measured offsets: first column 1.45 pitches from the left edge, rows as listed in `ROW_OFF`.
- **Draw order:**
  1. board and rails;
  2. strip tints;
  3. holes;
  4. off-board stubs;
  5. parts;
  6. top jumpers;
  7. labels;
  8. tables.

  Solder-side wires are drawn dashed and semi-transparent so the parts stay readable.
- **Placing labels:**
  - TO-220 labels go inside the body, and TO-92 labels to the left.
  - Two-pin parts are labelled beside the part, with per-part overrides (`LABEL_BELOW`, `LABEL_LEFT`) for the few that would collide.
  - Each label was checked by rendering the PNG and reading it. No label may sit under a module or a stub.
- **Tables are generated from the same lists,** so a moved part updates the drawing and the tables together.
- **Output:** the SVG is written by hand-built strings with no dependencies. The PNG comes from `cairosvg` when it is installed.

## Verification

1. **Netlist check** (`check_netlist.py`), using union-find over holes, strips, rails, wires and pins:
   - Each expected net (for example `GATE_A = Q1.G, Q2.G, Q3.C, R1.1`) must be one connected group.
   - No two expected nets may share a group (a short).
   - Every placed pin must be named in an expected net or on the spare list (TX, RX, GP0, GP1). A pin that lands on a net without being listed in it is an error. A negative test showed why this matters: putting GP15 and GP9 back on the header joined them to PSH and TRB. Before this rule the check passed that layout; with it, the check fails.
   - A hole used twice is reported. It is allowed only where intended: here, the source-leg rail links start from the leg's own pad.

   It was run after every edit. Each move of the module or the header changed several strip-to-signal mappings at once, and the check caught each slip before it was drawn.
2. **Firmware agreement.** The GPIO numbers on the board (in the strip labels, the cable table and the off-board table) are the defaults in `desk-bike.yaml`. Both `esphome config` and a full `esphome compile` were run against them, with zero compiler warnings. On the C6, ESPHome's strapping-pin warnings for GP4, GP5 and GP8 were reviewed and suppressed per pin with a comment: those pins idle high on pull-ups and are read only after boot.
3. **Visual review.** Each PNG was rendered and inspected for overlaps, hidden labels and parts drawn in the wrong orientation. That review found:
   - a TO-92 drawn flat-side up;
   - C1 colliding with a TO-220 tab;
   - labels hidden under the module.
4. **Physical caveats stated on the sheet.** The module's row spacing comes from a drawing rather than a measurement, so the legend says to test-fit the module in both sockets before soldering them.

## What WireStudio would need

| Need | Notes |
|---|---|
| Board profiles for strip-type protoboards | Holes, strip groups, rails with polarity, the channel, mounting holes and silkscreen labels. Half-size and full-size Perma-Proto first; an 830-point breadboard is the same model with a different profile. |
| Module footprints with physical pin order | Pin name per header position, header-row spacing, body outline, USB end, and the strapping and ADC pins. This repo needed the C6 Super Mini, the S3 Super Mini, the Waveshare S3-Zero, the C3 Super Mini and the DevKitC V4. The footprint should also record pins with on-board loads (LEDs, buttons). |
| Package pin-order and orientation rules | TO-220 G D S with the tab side, TO-92 E B C with the flat side, diode K A, electrolytic + −. These rules generate the orientation notes. |
| Placement input | At minimum, accept hand placement as hole labels (the data model above). Auto-placement can come later using the rules in "Placement method". |
| Strip nets derived from the netlist | Colour each strip from the net its pins resolve to, rather than hand-labelling it. |
| DRC on the placed board | Net continuity, shorts, unassigned pins, holes used twice, header or tall parts under a socketed module, a top jumper crossing a part, a strap pin used as an output that must be low at boot, and a pot on a non-ADC1 pin. |
| Off-board conductor model | Connector, pin, wire colour standard (T568B), the hole each lands on, and pairing (signal and return). |
| Output sheet | SVG and PNG with the drawing, legend and the four tables, plus the netlist report. |
| Firmware round trip | Emit or check the ESPHome `substitutions:` pin map against the placed board so they can't drift apart. |

The data in `draw_layout.py` is a ready-made fixture for all of these: one
board, 21 parts, 20 jumpers and links, 10 off-board wires and 21 expected
nets, all currently passing.
