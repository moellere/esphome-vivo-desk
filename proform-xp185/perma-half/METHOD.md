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
| `enclosure/` | A printed tray and lid generated from the same board geometry, with its own fit check (see "Enclosure output" below). |
| `enclosure/compare_ref.py` | Measures a reference part by slicing it, and compares a generated feature against it by volume (see "Copying a reference part"). |
| `../enclosure/knob.py` | The encoder knob and a bore fit test, shared by both enclosures because the same module sits in both lids (see "Parts that mate with a component"). |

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
  - header rows taken as 0.6 in apart;
  - body 25.6 × 18 mm, with the USB-C receptacle on the component side at one short end.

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
- **A reference part from the user,** for the enclosure: `keystone_extended_locks.stl`, a 45 × 45 mm keystone plate they had already printed and used. It isn't committed here; it's the user's file. Its cage was copied into the tray rather than designed from the keystone standard (see "Copying a reference part").
- **The encoder's shaft type, asked of the user:** the EC11 is sold with a 6 mm D-shaft or a 6 mm knurled shaft with 18 teeth, and the knob's bore depends on which. The user's has the knurled shaft. Its length above the nut wasn't known, so the knob was designed not to depend on it.

## Data model

Everything is addressed by the hole label printed on the board, for example
`J16`, `C3` or `TP30`. Rails are `TN`/`TP`/`BN`/`BP` plus a column number.

```python
STRIPS   = {(col, "T"|"B"): (net_class, label)}            # tint + label per 5-hole strip
PARTS    = [(ref, kind, value, [holes in pin order], note)]
WIRES    = [(from_hole, to_hole, "top"|"under", note, heavy)]
EXTERNAL = [(tag, hole, colour, note)]                      # off-board conductors

U1_COLS    = range(1, 11)                                   # columns the module's pins occupy
MOD_BOTTOM = ["TX", "RX", "0", "1", "2", "3", "4", "5", "6", "7"]          # row C, USB end first
MOD_TOP    = ["5V", "GND", "3V3", "20", "19", "18", "15", "14", "9", "8"]  # row G
MOD_OMIT   = {"15", "9"}                                    # pins left off the module's header
```

- **Pin order is fixed per package**, so the hole list alone carries the
  pinout: TO-220 MOSFET = G D S, TO-92 = E B C, diode = K A, electrolytic = + −,
  and a header follows its own signal list.
- **Connectivity comes from holes, not from drawn lines.** A hole belongs to
  its strip (column plus half) or its rail. A wire joins two strips. A part
  pin is on whatever strip its hole is in. Strips joined this way form the
  nets.
- **The module is two pin lists plus an omit set.** A pin in `MOD_OMIT`
  is drawn but has no electrical contact, so its strip is free for another
  signal. The physical step that matches it (pull the pin from the header)
  is printed on the sheet and in the build notes.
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
   GP4 and GP1. The checker treats an omitted pin as connected to nothing.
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
   - Put the bulk capacitor on the rails at the bridge. It was first placed at the power entry (column 30), then moved to TP14/TN13, beside bridge A, to clear the corner by the port bay. The rails run the full length, so the net is unchanged.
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

## Re-targeting to a different module

The board went from an ESP32-S3 Super Mini to an ESP32-C6 Super Mini after
it was drawn. Steps for a swap like this:

1. **Read the new pin order from the vendor drawing,** not from a
   description. The first source found for the C6 gave conflicting pin
   counts; the vendor's pinout image settled it. The C6 has 10 pins per
   side where the S3 has 9, so the sockets, the module outline and every
   strip from column 10 onward moved.
2. **List the hazards per pin before assigning signals:**
   - ADC-capable pins (C6: GPIO0–6);
   - strapping pins and the level each needs at reset (C6: GP9 must be high);
   - on-board loads (C6: an LED on GP15, a WS2812 input on GP8);
   - pins the native USB or the UART log uses at boot (C6: TX/RX toggle at reset, so they suit neither bridge input).
3. **Assign signals by hazard, then by geometry:**
   - The bridge inputs go on plain GPIOs that stay low and quiet at boot (GP2, GP3).
   - The pot goes on ADC1 (GP6).
   - Pulled-up inputs that only matter after boot can take harmless strapping pins (GP4, GP8).
   - Pins whose load or strap would break a signal are left off the header (GP15, GP9).
   - Then keep the cable header on the strips the signals already occupy, and wire in only what doesn't line up.
4. **Move the dependent parts with the strips:** the 3V3 strip, the pull-up, the wiper capacitor and the pigtail landings each moved one column.
5. **Re-run every check:** the netlist check, firmware config and compile, the enclosure fit check, and a visual review of the new sheet.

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
  - Two-pin parts are labelled beside the part, with per-part overrides (`LABEL_BELOW`, `LABEL_LEFT`, `LABEL_RIGHT`) for the few that would collide.
  - An omitted module pin is drawn as a red X with its label in red, and the legend says which pins to leave off and why.
  - Each label was checked by rendering the PNG and reading it. No label may sit under a module or a stub.
- **Tables are generated from the same lists,** so a moved part updates the drawing and the tables together.
- **Output:** the SVG is written by hand-built strings with no dependencies. The PNG comes from `cairosvg` when it is installed.

## Verification

1. **Netlist check** (`check_netlist.py`), using union-find over holes, strips, rails, wires and pins:
   - Each expected net (for example `GATE_A = Q1.G, Q2.G, Q3.C, R1.1`) must be one connected group.
   - No two expected nets may share a group (a short).
   - Every placed pin must be named in an expected net or on the spare list (TX, RX, GP0, GP5). A pin that lands on a net without being listed in it is an error. A negative test showed why this matters: putting GP15 and GP9 back on the header joined them to PSH and TRB. Before this rule the check passed that layout; with it, the check fails.
   - A hole used twice is reported. It is allowed only where intended: here, the source-leg rail links start from the leg's own pad.

   It was run after every edit. Each move of the module or the header changed several strip-to-signal mappings at once, and the check caught each slip before it was drawn.
2. **Firmware agreement.** The GPIO numbers on the board (in the strip labels, the cable table and the off-board table) are the defaults in `desk-bike.yaml`. Both `esphome config` and a full `esphome compile` were run against them, with zero compiler warnings (ESP32-C6, ESP-IDF 6.1.1: flash 82 %, RAM 42 %). On the C6, ESPHome's strapping-pin warnings for GP4, GP5 and GP8 were reviewed and suppressed per pin with a comment: those pins idle high on pull-ups and are read only after boot.
3. **Visual review.** Each PNG was rendered and inspected for overlaps, hidden labels and parts drawn in the wrong orientation. That review found:
   - a TO-92 drawn flat-side up;
   - C1 colliding with a TO-220 tab;
   - labels hidden under the module.
4. **Physical caveats stated on the sheet.** The module's row spacing comes from a drawing rather than a measurement, so the legend says to test-fit the module in both sockets before soldering them.

## Enclosure output

`enclosure/enclosure_half.py` builds the printed tray and lid from the same
board geometry. All dimensions sit in one parameter dict, which a
`params.json` can override. The meshes come from trimesh + manifold3d
booleans, and `render_half.py` renders the previews with three.js in
headless Chromium.

- **Derived from the board:**
  - the cavity: board size plus clearance;
  - the screw posts on the two mounting holes;
  - an edge ledge that stays clear of every pad;
  - the height: board top, plus the tallest part, plus the stack under the module in the lid.
- **Derived from the module:**
  - the USB-C opening, at the module's end, its centre line and the height of its sockets;
  - the opening is sized for the cable's overmold, because the receptacle sits about 4 mm behind the outside of the wall.
- **Ports in a bay past the board:**
  - a keystone cage copied from the user's proven plate (see "Copying a reference part" below);
  - a USB-C power breakout with an outside pocket so the plug seats.
- **Fit check:** the tray and lid are intersected with stand-in blocks for:
  - the board and the parts on it;
  - the module;
  - the keystone jack, in the cage and behind it;
  - the breakout;
  - the module stack under the lid, and its glass, encoder and solder tips against the lid;
  - a USB-C plug.

  The blocks are also checked against each other, and the board must bear on its seat. A broken parameter set (bay too short) was used to confirm the check reports clashes. The C6 swap changed only the module stand-in and its receptacle offset; the STLs came out identical.

  **A stand-in must not be derived from the feature it checks.** The first stand-in for the jack in the cage was sized from the cage's own parameters (inside width minus a margin, between the ridges). A negative test with ridges 3 mm tall still printed FIT OK, because the stand-in shrank with them. The stand-in is now a fixed 14.5 × 19.8 mm jack body (`ks_jack`). With it, a 14 mm cage or 3 mm ridges are reported as clashes, and the real parameters pass.
- **Fit-test pieces:** the keystone cage and both USB-C openings, cut from the tray itself so they match it exactly, to confirm the critical dimensions before printing the whole tray.

  An earlier version printed a separate coupon with three keystone opening sizes, since no keystone had been proven yet. Cutting the pieces from the tray means the test print can't drift from the real part.
- **Printed parts list:** the user asked for a knob STL that had never been made. The enclosure had keycaps for the two keys, but nothing had been designed for the encoder. Every control on the module needs its printed part: a keycap per key and a knob per shaft.
- **Display depth:** the first lid copied the full-size enclosure's 7 mm module posts and passed the fit check, but the display sat far too deep and the user rejected the print. The check only finds clashes, so it can't tell that a part sits too far away. The depth now comes from a reference faceplate the user pointed to (module PCB 5.2 mm behind the face), with stand-ins for the glass and encoder. A 70 × 40 mm section of the lid was printed and approved before the full lid. A generator should treat the glass-to-face distance as a target with a limit.

## Copying a reference part

The user supplied the STL of a keystone plate they had printed and used. A
proven part settles questions a standard can't: how tight the opening is on
their printer, and where the lock ridges sit for their jacks. So its geometry
was copied, not re-derived. Steps:

1. **Measure by slicing.** `compare_ref.py sections` slices the STL midway between each pair of distinct vertex heights and prints each outline and hole. For this plate:

   | Depth from the front face (mm) | Section | Reading |
   |---|---|---|
   | 0–0.85 | 45 × 45 plate, 15.0 × 16.0 hole | opening |
   | 0.85–1.25 | hole grows to 16.8 tall | 0.4 mm 45° lead-in on the back of the 15 mm edges |
   | 1.25–11.25 | 17 × 25 ring, 15 × 23 hole | 10 mm sleeve, 1 mm walls; inside reaches 1.5 mm past the opening on one side and 5.5 mm on the other |
   | 9.4–10.25 | hole narrows to 20.4 tall | a 1.3 mm lock ridge across each long wall, rounded at its ends |

   Ray casts across the sleeve at several widths confirmed that the ridges run the full 15 mm.
2. **Record each value as a named parameter** (`ks_w`, `ks_h`, `ks_panel`, `ks_chamfer`, `ks_sleeve`, `ks_sleeve_wall`, `ks_short`, `ks_long`, `ks_ridge_at`, `ks_ridge_len`, `ks_ridge_h`), with a comment naming the source file. Measurements are relative to the panel's back face, which is where the tray's wall differs from the plate.
3. **Rebuild the feature in the host part:**
   - The opening is cut through a panel of the plate's thickness.
   - The thicker tray wall is pocketed behind it to the sleeve's inside outline.
   - The sleeve and ridges are added after the cuts.
   - Changes made only to suit printing: a solid base under the sleeve down to the floor, so the tray still prints open side up without supports, and square ridge ends.
4. **Compare by volume.** `compare_ref.py compare` moves the tray into the plate's frame, crops both to the cage region, and reports the volume found only in each. The result was 1.05 mm³ only in the plate and 0.95 mm³ only in the tray, out of 1,061 mm³; that is the rounding of the ridge ends. The previous tray, run through the same comparison, showed 789 mm³ missing and 62 mm³ extra, so the measure does tell a match from a mismatch.
5. **Orientation is an assumption to state.** The plate doesn't show which way up the jack goes. The tray puts the sleeve's long side up, as the latch side, and the build notes say so.

## Parts that mate with a component

The knob (`../enclosure/knob.py`) is the one part made to fit a component
rather than the board or the box. There was no reference part, so the
method differs from the keystone's:

1. **Ask for what the model can't tell.** The shaft type sets the bore, so it was asked (D-shaft or knurled). Where an answer wasn't available, the shaft's length, the design was made not to depend on it: the knob pushes on until it stops short of the bushing nut, and the split shaft holds it at any depth.
2. **Size from the neighbours.** The keycap stems are 11.9 mm above and below the shaft and 7 mm tall, so their nearest edges are 8.4 mm from the shaft's axis. A 15 mm knob leaves about 0.9 mm in plan, so it can't sit over the keys.
3. **Shape the bore for the shaft's two sections.**
   - An EC11 knurled shaft is toothed near its tip and plain lower down.
   - So the deepest 8 mm of the bore is an 18-tooth socket, 6.1 mm across the teeth with 0.5 mm deep teeth.
   - Below it is a 3 mm plain entry, Ø6.5, with a chamfer; teeth there would bind on the plain part of the shaft.
   - The script asserts at least 1.5 mm of solid material above the bore (3 mm as built).
4. **Print orientation:** top face down, so the blind bore opens upward and needs no support.
5. **Sweep the fit when nothing is proven.** Small teeth are near an FDM printer's resolution, and the true fit depends on the printer. `knob_fit_test.stl` has three sleeves with the same bore at −0.1, +0.1 and +0.3 mm on the diameter, marked with 1–3 grooves. The user picks the one that presses on firmly and sets `fit`. This is the opposite case to the keystone: there a proven part fixed the size, and here a short test print does.
6. **Verify the bore by slicing:** 6.10 mm across the teeth and 5.10 mm at the roots over 8 mm, then 6.50 mm at the entry. Both STLs are watertight. Neither has been printed yet.

## What WireStudio would need

| Need | Notes |
|---|---|
| Board profiles for strip-type protoboards | Holes, strip groups, rails with polarity, the channel, mounting holes and silkscreen labels. Half-size and full-size Perma-Proto first; an 830-point breadboard is the same model with a different profile. |
| Module footprints with physical pin order | Pin name per header position, pins per side, header-row spacing, body outline, USB end and height, ADC pins, strapping pins with the level each needs at reset, and pins with on-board loads (LEDs, WS2812, buttons). This repo needed the C6 Super Mini, the S3 Super Mini, the Waveshare S3-Zero, the C3 Super Mini and the DevKitC V4. |
| Omitted pins | Mark a module pin as left off the header, so it connects to nothing, frees its strip, appears as a build step and is checked by the netlist. |
| Module swap | Re-target a placed board to another module: re-map signals by the hazards in "Re-targeting", then move the dependent parts and re-run the checks. |
| Package pin-order and orientation rules | TO-220 G D S with the tab side, TO-92 E B C with the flat side, diode K A, electrolytic + −. These rules generate the orientation notes. |
| Placement input | At minimum, accept hand placement as hole labels (the data model above). Auto-placement can come later using the rules in "Placement method". |
| Strip nets derived from the netlist | Colour each strip from the net its pins resolve to, rather than hand-labelling it. |
| DRC on the placed board | The checks:<ul><li>net continuity and shorts;</li><li>pins not named in any net (catches an omitted pin left in place);</li><li>holes used twice;</li><li>a header or tall part under a socketed module;</li><li>a top jumper crossing a part;</li><li>a strapping pin whose signal can be at the wrong level at reset (an encoder phase on GP9);</li><li>an on-board load on a pulled-up input (the LED on GP15);</li><li>a boot-noisy pin (TX) driving an output stage;</li><li>a pot on a non-ADC1 pin.</li></ul> |
| Off-board conductor model | Connector, pin, wire colour standard (T568B), the hole each lands on, and pairing (signal and return). |
| Output sheet | SVG and PNG with the drawing, legend and the four tables, plus the netlist report. |
| Enclosure (optional) | Tray and lid generated from the board profile, the module footprint and part-height envelopes, with the fit check and fit-test pieces cut from the real parts. Stand-ins for the fit check are fixed part sizes, never derived from the feature they check. |
| Mating parts for components | For each control on a module, a printed part keyed to it: a keycap per key, and a knob per encoder or pot shaft. The component library records the shaft profile (D-flat, knurled with tooth count, plain) and the shaft length where known, plus the positions of neighbouring controls, which set the part's maximum size. Generate the part with a fit-sweep coupon when no proven reference exists. Flag a control with no mating part in the printed parts list. |
| Reference parts | Accept an STL the user has proven for a feature (a keystone plate, a connector bezel), measure it by slicing, store the values as named parameters with the source, rebuild the feature in the host part, and report the volume difference against the reference after alignment. Ask for one whenever a feature's fit depends on the user's printer or hardware. |
| Firmware round trip | Emit or check the ESPHome `substitutions:` pin map against the placed board so they can't drift apart. |

The data in `draw_layout.py` is a ready-made fixture for all of these: one
board, 21 parts, 21 jumpers and links, 10 off-board wires and 21 expected
nets, all currently passing.
