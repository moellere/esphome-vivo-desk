# Full-size build (archived)

The first version of the desk-bike controller: an ESP32‑DevKitC V4 on an
830‑point breadboard or full‑size Perma‑Proto, with its enclosure and a
WireStudio PCB. It was replaced by the
[half‑size build](../../README.md#half-size-perma-proto-build-esp32-c6-super-mini)
and is kept for reference. The firmware still has this board's pin map as a
comment, but nothing here is maintained.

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

## WireStudio design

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
wirestudio-generate proform-xp185/archive/full-size/wirestudio/design.json --strict \
  --out-ascii proform-xp185/archive/full-size/wirestudio/wiring.txt
```

The USB-C input and its CC resistors are the `psu` instance of the
`usb_c_power_in` library part (WireStudio 0.39.0,
[#298](https://github.com/moellere/WireStudio/pull/298)): J2, R7/R8 5.1k, C3
10 µF, VBUS on the 5 V rail. The 8-pin harness connector needs passthrough connector
pins and a `net` connection target
([WireStudio#300](https://github.com/moellere/WireStudio/issues/300)); until
then add it in KiCad. The YAML wirestudio renders is a skeleton;
[`desk-bike.yaml`](../../desk-bike.yaml) is the real firmware (control loop, display pages, ride
tracking).
