#!/usr/bin/env python3
"""Desk-bike controller on an Adafruit half-size Perma-Proto (product 1609).

Draws a top view of the board with every part and wire placed by hole label,
plus the wire and parts tables, from the single PARTS / WIRES / EXTERNAL data
below. Writes layout.svg (and layout.png when cairosvg is installed) next to
this file.

Hole labels follow the board's silkscreen: columns 1-30 left to right, rows
J-F on the upper half and E-A on the lower half. Each numbered column is two
5-hole strips (F-J and A-E) that are not joined across the centre channel.
Rails: TN (top outer, -) TP (top inner, +) BN (bottom inner, -) BP (bottom
outer, +).

    python draw_layout.py            # writes layout.svg / layout.png
"""
from pathlib import Path

P = 30.0                      # px per 0.1 in hole pitch
MM = P / 2.54                 # px per mm
BOARD_W, BOARD_H = 81.0 * MM, 51.0 * MM
X0, Y0 = 70.0, 150.0          # board top-left corner on the canvas
COL0 = 1.45                   # first column's distance from the left edge, in pitches
ROW_OFF = {                   # row distance from the top edge, in pitches
    "TN": 1.54, "TP": 2.54,
    "J": 4.54, "I": 5.54, "H": 6.54, "G": 7.54, "F": 8.54,
    "E": 11.54, "D": 12.54, "C": 13.54, "B": 14.54, "A": 15.54,
    "BN": 17.54, "BP": 18.54,
}
CHANNEL = (ROW_OFF["F"] + ROW_OFF["E"]) / 2

NET_COLOUR = {
    "+5V": "#f4b6b0", "GND": "#b7c9ea", "3V3": "#f8d49b", "5V_ESP": "#f6cfe0",
    "GPIO": "#f3eda0", "BASE": "#e6e0c8", "GATE": "#bfe3bf", "OUT": "#d8c3ea",
}

# Strips with a net: (column, half) -> (net class, label). half "T" = F-J, "B" = A-E
STRIPS = {
    (1, "T"): ("5V_ESP", "5V in"), (2, "T"): ("GND", "GND"), (3, "T"): ("3V3", "3V3"),
    (4, "T"): ("GPIO", "GP20"), (5, "T"): ("GPIO", "GP19"), (6, "T"): ("GPIO", "GP18"),
    (7, "T"): ("GPIO", "PSH"), (8, "T"): ("GPIO", "GP14"), (9, "T"): ("GPIO", "TRB"),
    (10, "T"): ("GPIO", "GP8"), (11, "T"): ("GND", "GND"), (12, "T"): ("3V3", "3V3"),
    (16, "T"): ("GATE", "gate A"), (17, "T"): ("OUT", "MOTOR A"), (18, "T"): ("+5V", "+5V"),
    (19, "T"): ("OUT", "MOTOR B"),
    (23, "T"): ("GATE", "gate B"), (24, "T"): ("OUT", "MOTOR B"), (25, "T"): ("+5V", "+5V"),
    (4, "B"): ("GPIO", "GP1 TRB"), (5, "B"): ("GPIO", "GP2 IN1"), (6, "B"): ("GPIO", "GP3 IN2"), (7, "B"): ("GPIO", "GP4 PSH"),
    (9, "B"): ("GPIO", "GP6 pot"), (10, "B"): ("GPIO", "GP7 reed"),
    (11, "B"): ("3V3", "3V3"),
    (13, "B"): ("GPIO", "IN1"), (14, "B"): ("GND", "GND"), (15, "B"): ("BASE", "base A"),
    (16, "B"): ("GATE", "gate A"), (17, "B"): ("OUT", "MOTOR A"), (18, "B"): ("GND", "GND"),
    (20, "B"): ("GPIO", "IN2"), (21, "B"): ("GND", "GND"), (22, "B"): ("BASE", "base B"),
    (23, "B"): ("GATE", "gate B"), (24, "B"): ("OUT", "MOTOR B"), (25, "B"): ("GND", "GND"),
}
RAILS = {"TN": ("GND", "#2b6cd6"), "TP": ("+5V", "#d63a2b"),
         "BN": ("GND", "#2b6cd6"), "BP": ("+5V", "#d63a2b")}

# Parts: ref, kind, value, holes (in pin order), note
PARTS = [
    ("U1", "module", "ESP32-C6 Super Mini", [], "2x 1x10 sockets, USB-C at the left edge; no GP15 / GP9 pins"),
    ("CN1", "header", "1x9 male header", [f"I{c}" for c in range(4, 13)], "OLED/EC11 module cable"),
    ("Q1", "to220", "IRF4905", ["J16", "J17", "J18"], "P-FET A: G D S, tab toward the top edge"),
    ("Q2", "to220", "IRFZ44N", ["A16", "A17", "A18"], "N-FET A: G D S, tab toward the top edge"),
    ("Q3", "to92", "2N3904", ["C14", "C15", "C16"], "driver A: E B C"),
    ("Q4", "to220", "IRF4905", ["J23", "J24", "J25"], "P-FET B: G D S, tab toward the top edge"),
    ("Q5", "to220", "IRFZ44N", ["A23", "A24", "A25"], "N-FET B: G D S, tab toward the top edge"),
    ("Q6", "to92", "2N3904", ["C21", "C22", "C23"], "driver B: E B C"),
    ("R1", "res", "470R", ["G16", "G18"], "gate A pull-up to +5V"),
    ("R2", "res", "1k", ["D13", "D15"], "IN1 to base A"),
    ("R3", "res", "10k", ["E14", "E15"], "base A to GND (motor off at boot)"),
    ("R4", "res", "470R", ["G23", "G25"], "gate B pull-up to +5V"),
    ("R5", "res", "1k", ["D20", "D22"], "IN2 to base B"),
    ("R6", "res", "10k", ["E21", "E22"], "base B to GND (motor off at boot)"),
    ("R7", "res", "10k", ["B10", "B11"], "reed pull-up to 3V3"),
    ("C1", "elco", "470uF 10V", ["TP14", "TN13"], "bulk, + in TP14, stripe (-) in TN13"),
    ("C2", "cap", "100nF", ["I17", "I19"], "across the motor (MOTOR B brought to strip 19)"),
    ("C3", "cap", "100nF", ["A9", "BN9"], "pot wiper filter"),
    ("C4", "cap", "100nF", ["TP21", "TN21"], "bridge rail"),
    ("C5", "cap", "100nF", ["H11", "H12"], "3V3 at the module header"),
    ("D1", "diode", "1N5817", ["J1", "TP1"], "cathode (band) in J1: +5V rail to U1 5V, blocks USB backfeed"),
]

# Wires: from, to, side ("top" insulated jumper / "under" on the solder side), note, heavy
WIRES = [
    ("J2", "TN2", "top", "U1 GND to rail (hops TP)", False),
    ("J11", "TN11", "top", "header GND to rail (hops TP)", False),
    ("A14", "BN14", "top", "Q3 emitter to GND", False),
    ("A21", "BN21", "top", "Q6 emitter to GND", False),
    ("E16", "F16", "top", "gate A across the channel", False),
    ("E17", "F17", "top", "MOTOR A across the channel", True),
    ("E23", "F23", "top", "gate B across the channel", False),
    ("E24", "F24", "top", "MOTOR B across the channel", True),
    ("TN27", "BN27", "top", "GND: top rail to bottom rail", True),
    ("TP28", "BP28", "top", "+5V: top rail to bottom rail", True),
    ("I3", "G12", "under", "3V3 to the header VCC strip", False),
    ("H3", "E11", "under", "3V3 to the bottom 3V3 strip", False),
    ("A7", "H7", "under", "PSH (GP4) to the header", False),
    ("A4", "J9", "under", "TRB (GP1) to the header", False),
    ("B5", "B13", "under", "IN1 (GP2) to R2", False),
    ("B6", "B20", "under", "IN2 (GP3) to R5", False),
    ("G24", "G19", "under", "MOTOR B to strip 19, for C2", False),
    ("J18", "TP18", "under", "Q1 source to +5V", True),
    ("J25", "TP25", "under", "Q4 source to +5V", True),
    ("A18", "BN18", "under", "Q2 source to GND", True),
    ("A25", "BN25", "under", "Q5 source to GND", True),
]

# Off-board wires: tag, hole, colour(s) (stripe, base), label
EXTERNAL = [
    ("RJ1", "H17", ("#ffffff", "#f28c28"), "RJ45 1 white/orange: motor A"),
    ("RJ2", "H24", ("#f28c28", "#f28c28"), "RJ45 2 orange: motor B"),
    ("RJ3", "C11", ("#ffffff", "#2e9e44"), "RJ45 3 white/green: pot supply 3V3"),
    ("RJ4", "B9", ("#2b6cd6", "#2b6cd6"), "RJ45 4 blue: pot wiper"),
    ("RJ5", "H2", ("#ffffff", "#2b6cd6"), "RJ45 5 white/blue: pot GND"),
    ("RJ6", "BN26", ("#2e9e44", "#2e9e44"), "RJ45 6 green: chassis GND"),
    ("RJ7", "A10", ("#ffffff", "#8b5a2b"), "RJ45 7 white/brown: reed switch"),
    ("RJ8", "BN10", ("#8b5a2b", "#8b5a2b"), "RJ45 8 brown: reed return"),
    ("V+", "BP30", ("#d63a2b", "#d63a2b"), "USB-C breakout VBUS (+5V)"),
    ("V-", "BN30", ("#222222", "#222222"), "USB-C breakout GND"),
]

# ESP32-C6 Super Mini, USB-C toward column 1. Seen from above with USB at the
# top, its left header is TX RX 0-7 and its right header 5V GND 3V3 20 19 18
# 15 14 9 8; turned USB-left, the right header faces up (row G) and the left
# one down. GP15 (on-board LED) and GP9 (BOOT strap) have their header pins
# left off, so strips 7 and 9 carry PSH and TRB from GP4 / GP1 instead.
U1_COLS = range(1, 11)
MOD_BOTTOM = ["TX", "RX", "0", "1", "2", "3", "4", "5", "6", "7"]              # row C
MOD_TOP = ["5V", "GND", "3V3", "20", "19", "18", "15", "14", "9", "8"]         # row G
MOD_OMIT = {"15", "9"}
J1_COLS = range(4, 13)
LABEL_BELOW = set()
LABEL_RIGHT = {"R7", "C2"}
LABEL_LEFT = {"C3"}
HEADER = ["CON", "SDA", "SCL", "PSH", "TRA", "TRB", "BAK", "GND", "VCC"]


def col_x(c):
    return X0 + (COL0 + c - 1) * P


def row_y(r):
    return Y0 + ROW_OFF[r] * P


def hole(label):
    for r in ("TN", "TP", "BN", "BP"):
        if label.startswith(r) and label[len(r):].isdigit():
            return col_x(int(label[len(r):])), row_y(r)
    return col_x(int(label[1:])), row_y(label[0])


class Svg:
    def __init__(self, w, h):
        self.w, self.h, self.out = w, h, []

    def add(self, s):
        self.out.append(s)

    def text(self, x, y, s, size=12, anchor="start", weight="normal", fill="#222",
             rotate=None, family="DejaVu Sans"):
        s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        tr = f' transform="rotate({rotate} {x:.1f} {y:.1f})"' if rotate is not None else ""
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{family}" font-size="{size}" '
                 f'text-anchor="{anchor}" font-weight="{weight}" fill="{fill}"{tr}>{s}</text>')

    def line(self, x1, y1, x2, y2, stroke="#222", width=2, dash=None, cap="round", opacity=1):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}" '
                 f'stroke-width="{width}" stroke-linecap="{cap}" opacity="{opacity}"{d}/>')

    def rect(self, x, y, w, h, fill="none", stroke="none", width=1, rx=0, opacity=1, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" '
                 f'fill="{fill}" stroke="{stroke}" stroke-width="{width}" opacity="{opacity}"{d}/>')

    def circle(self, x, y, r, fill="none", stroke="none", width=1, opacity=1):
        self.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{fill}" stroke="{stroke}" '
                 f'stroke-width="{width}" opacity="{opacity}"/>')

    def path(self, d, fill="none", stroke="#222", width=2, dash=None, opacity=1):
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" '
                 f'stroke-linecap="round" opacity="{opacity}"{da}/>')

    def render(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}">\n<rect width="100%" height="100%" fill="#ffffff"/>\n'
                + "\n".join(self.out) + "\n</svg>\n")


def draw_board(s):
    s.rect(X0, Y0, BOARD_W, BOARD_H, fill="#f7f6f0", stroke="#888", width=2, rx=10)
    # net tint behind used strips
    for (c, half), (net, _) in STRIPS.items():
        rows = ("J", "F") if half == "T" else ("E", "A")
        y1, y2 = row_y(rows[0]), row_y(rows[1])
        s.rect(col_x(c) - 0.42 * P, y1 - 0.42 * P, 0.84 * P, y2 - y1 + 0.84 * P,
               fill=NET_COLOUR[net], rx=6)
    # strip outlines (show which holes are joined)
    for c in range(1, 31):
        for top, bot in (("J", "F"), ("E", "A")):
            y1, y2 = row_y(top), row_y(bot)
            s.rect(col_x(c) - 0.36 * P, y1 - 0.36 * P, 0.72 * P, y2 - y1 + 0.72 * P,
                   stroke="#cfcab8", width=1, rx=5)
    # rails
    for r, (net, colour) in RAILS.items():
        y = row_y(r)
        s.rect(col_x(1) - 0.45 * P, y - 0.38 * P, col_x(30) - col_x(1) + 0.9 * P, 0.76 * P,
               fill=NET_COLOUR[net], rx=6, opacity=0.8)
        guide = y - 0.5 * P if r in ("TN", "BN") else y + 0.5 * P
        s.line(col_x(1) - 0.4 * P, guide, col_x(30) + 0.4 * P, guide, stroke=colour, width=1.5)
    for r in RAILS:
        for c in range(1, 31):
            hx, hy = hole(f"{r}{c}")
            s.circle(hx, hy, 0.21 * P, fill="#c9a227")
            s.circle(hx, hy, 0.09 * P, fill="#5a4a1a")
    for c in range(1, 31):
        for r in "JIHGFEDCBA":
            hx, hy = hole(f"{r}{c}")
            s.circle(hx, hy, 0.21 * P, fill="#c9a227")
            s.circle(hx, hy, 0.09 * P, fill="#5a4a1a")
    # silkscreen
    for c in range(1, 31):
        s.text(col_x(c), row_y("J") - 0.62 * P, str(c), size=10, anchor="middle", fill="#555")
        s.text(col_x(c), row_y("A") + 0.9 * P, str(c), size=10, anchor="middle", fill="#555")
    for r in "JIHGFEDCBA":
        s.text(X0 + 0.55 * P, row_y(r) + 4, r, size=11, anchor="middle", fill="#555", weight="bold")
        s.text(X0 + BOARD_W - 0.55 * P, row_y(r) + 4, r, size=11, anchor="middle", fill="#555",
               weight="bold")
    for r, (net, colour) in RAILS.items():
        sign = "-" if r in ("TN", "BN") else "+"
        s.text(X0 + 0.55 * P, row_y(r) + 5, sign, size=15, anchor="middle", fill=colour, weight="bold")
        s.text(X0 + BOARD_W + 6, row_y(r) + 4, f"{r} {net}", size=11, fill=colour, weight="bold")
    # mounting holes
    for c in (1, 30):
        s.circle(col_x(c), Y0 + CHANNEL * P, 1.6 * MM, fill="#ffffff", stroke="#888", width=1.5)


def draw_module(s):
    x1, x2 = col_x(U1_COLS[0]) - 1.35 * MM, col_x(U1_COLS[-1]) + 1.35 * MM
    yc, yg = row_y("C"), row_y("G")
    y1, y2 = yg - 1.38 * MM, yc + 1.38 * MM
    s.rect(x1, y1, x2 - x1, y2 - y1, fill="#1d3557", stroke="#0b1a2e", width=2, rx=6, opacity=0.93)
    # USB-C receptacle overhanging the column-1 end
    ym = (y1 + y2) / 2
    s.rect(x1 - 1.2 * MM, ym - 4.5 * MM, 7.3 * MM, 9.0 * MM, fill="#b8bcc2", stroke="#666", rx=4)
    s.text(x1 + 2.4 * MM, ym + 4, "USB-C", size=10, anchor="middle", rotate=-90, fill="#222",
           weight="bold")
    s.text((x1 + x2) / 2 + 30, ym - 8, "U1  ESP32-C6 Super Mini", size=13, anchor="middle",
           fill="#ffffff", weight="bold")
    s.text((x1 + x2) / 2 + 30, ym + 10, "in 2 x 1x10 sockets", size=10, anchor="middle",
           fill="#dbe7f5")
    for i, c in enumerate(U1_COLS):
        for y, lab, dy in ((yc, MOD_BOTTOM[i], -0.62 * P), (yg, MOD_TOP[i], 0.82 * P)):
            if y == yg and lab in MOD_OMIT:          # pin left off the module's header
                s.circle(col_x(c), y, 0.26 * P, fill="none", stroke="#ff6b5b", width=2)
                s.line(col_x(c) - 6, y - 6, col_x(c) + 6, y + 6, stroke="#ff6b5b", width=2)
                s.line(col_x(c) - 6, y + 6, col_x(c) + 6, y - 6, stroke="#ff6b5b", width=2)
                s.text(col_x(c), y + dy, lab, size=10, anchor="middle", fill="#ff9f94", weight="bold")
                continue
            s.circle(col_x(c), y, 0.26 * P, fill="#e0c060", stroke="#7a6420", width=1.5)
            s.text(col_x(c), y + dy, lab, size=10, anchor="middle", fill="#ffe9a8", weight="bold")


def draw_header(s):
    y = row_y("I")
    a, b = J1_COLS[0], J1_COLS[-1]
    s.rect(col_x(a) - 0.45 * P, y - 0.45 * P, col_x(b) - col_x(a) + 0.9 * P, 0.9 * P,
           fill="#222", rx=3, opacity=0.85)
    for i, c in enumerate(J1_COLS):
        s.rect(col_x(c) - 0.13 * P, y - 0.13 * P, 0.26 * P, 0.26 * P, fill="#e6c34a")
    s.text(col_x(a) - 0.6 * P, y + 4, "CN1", size=12, anchor="end", fill="#000", weight="bold")
    for i, c in enumerate(J1_COLS):
        s.text(col_x(c), y - 0.55 * P, HEADER[i], size=8, anchor="middle", fill="#000",
               weight="bold")


def draw_to220(s, ref, value, holes):
    (gx, gy), (dx, _), (sx, _) = (hole(h) for h in holes)
    cx = dx
    # every TO-220 stands with its metal tab toward the board's top edge
    w, back, front = 10.16 * MM, 2.5 * MM, 1.9 * MM
    s.rect(cx - w / 2, gy - back, w, back + front, fill="#2d2d2d", stroke="#000", width=1.5, rx=2,
           opacity=0.88)
    s.rect(cx - w / 2, gy - back, w, 1.3 * MM, fill="#a9adb3", stroke="#555", width=1)
    for (hx, hy), lab in zip((hole(h) for h in holes), "GDS"):
        s.circle(hx, hy, 0.2 * P, fill="#d9d9d9", stroke="#555")
        s.text(hx, hy + 4, lab, size=9, anchor="middle", fill="#000", weight="bold")
    s.text(cx, gy - 0.42 * P, f"{ref} {value}", size=10, anchor="middle", fill="#ffffff",
           weight="bold")


def draw_to92(s, ref, value, holes):
    pts = [hole(h) for h in holes]
    cx = pts[1][0]
    y = pts[0][1]
    r = 2.3 * MM
    fy = y + 0.8 * MM          # flat face, toward the A side
    s.path(f"M {cx - r:.1f} {fy:.1f} A {r:.1f} {r:.1f} 0 0 1 {cx + r:.1f} {fy:.1f} Z",
           fill="#333", stroke="#000", width=1.2, opacity=0.85)
    for (hx, hy), lab in zip(pts, "EBC"):
        s.circle(hx, hy, 0.17 * P, fill="#d9d9d9", stroke="#555")
        s.text(hx, hy - 0.3 * P, lab, size=9, anchor="middle", fill="#ffffff", weight="bold")
    lx = pts[0][0] - 0.45 * P
    s.rect(lx - 62, y - 9, 64, 16, fill="#ffffff", opacity=0.85, rx=3)
    s.text(lx, y + 4, f"{ref} {value}", size=10, anchor="end", fill="#000", weight="bold")


def two_pin(s, kind, ref, value, holes):
    (x1, y1), (x2, y2) = hole(holes[0]), hole(holes[1])
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    s.line(x1, y1, x2, y2, stroke="#8a8a8a", width=2.5)
    for x, y in ((x1, y1), (x2, y2)):
        s.circle(x, y, 0.15 * P, fill="#bdbdbd", stroke="#666")
    horiz = abs(x2 - x1) >= abs(y2 - y1)
    if kind == "res":
        L = min(0.9 * P, max(abs(x2 - x1), abs(y2 - y1)) * 0.75)
        if horiz:
            s.rect(mx - L / 2, my - 0.17 * P, L, 0.34 * P, fill="#d9b98a", stroke="#7a5a2a", rx=4)
        else:
            s.rect(mx - 0.17 * P, my - L / 2, 0.34 * P, L, fill="#d9b98a", stroke="#7a5a2a", rx=4)
        lx, ly = (mx, my - 0.3 * P) if horiz else (mx + 0.32 * P, my + 4)
        anchor = "middle" if horiz else "start"
        if ref in LABEL_BELOW:
            ly = my + 0.62 * P
        if ref in LABEL_RIGHT:
            lx, ly, anchor = max(x1, x2) + 0.2 * P, my + 0.55 * P + 4, "start"
        s.text(lx, ly, f"{ref} {value}", size=10, anchor=anchor, fill="#5a3a10", weight="bold")
    elif kind == "cap":
        s.circle(mx, my, 0.27 * P, fill="#e8a33a", stroke="#9a6010")
        left = ref in LABEL_LEFT
        lx = mx - 0.38 * P if left else mx + 0.38 * P
        if ref in LABEL_RIGHT:                     # clear of the far pad
            lx = max(x1, x2) + 0.25 * P
        s.text(lx, my + 4, f"{ref} {value}", size=10, anchor="end" if left else "start",
               fill="#7a4a00", weight="bold")
    elif kind == "elco":
        s.circle(mx, my, 4.0 * MM, fill="#20304a", stroke="#000", width=1.5, opacity=0.85)
        s.text(mx, my - 2, ref, size=11, anchor="middle", fill="#fff", weight="bold")
        s.text(mx, my + 12, value.split()[0], size=9, anchor="middle", fill="#dbe7f5")
        s.text(x1 + 0.35 * P, y1 + 5, "+", size=13, fill="#ff6b5b", weight="bold")
    elif kind == "diode":
        s.rect(mx - 0.18 * P, my - 0.42 * P, 0.36 * P, 0.84 * P, fill="#222", rx=3)
        band_y = my - 0.42 * P if y1 < y2 else my + 0.3 * P
        s.rect(mx - 0.18 * P, band_y, 0.36 * P, 0.12 * P, fill="#e6e6e6")
        s.text(mx - 0.32 * P, my + 4, f"{ref} {value}", size=10, anchor="end", fill="#222",
               weight="bold")


def draw_wire(s, a, b, side, heavy):
    (x1, y1), (x2, y2) = hole(a), hole(b)
    if side == "under":
        s.path(f"M {x1:.1f} {y1:.1f} L {x2:.1f} {y2:.1f}", stroke="#7d3cc2",
               width=4 if heavy else 2.5, dash="7 5", opacity=0.9)
    else:
        colour = "#1f8f4e" if not heavy else "#0b5d2e"
        # arch long jumpers slightly so they read as wires, not traces
        if abs(x2 - x1) + abs(y2 - y1) > 1.5 * P:
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            off = 0.35 * P
            if abs(x2 - x1) > abs(y2 - y1):
                cx, cy = mx, my - off
            else:
                cx, cy = mx + off, my
            s.path(f"M {x1:.1f} {y1:.1f} Q {cx:.1f} {cy:.1f} {x2:.1f} {y2:.1f}", stroke=colour,
                   width=5 if heavy else 3.5)
        else:
            s.line(x1, y1, x2, y2, stroke=colour, width=5 if heavy else 3.5)
    for x, y in ((x1, y1), (x2, y2)):
        s.circle(x, y, 0.13 * P, fill="#ffffff", stroke="#333", width=1)


def draw_external(s):
    # stubs leave the hole toward the nearest edge; tags sit just outside the board
    for tag, h, (stripe, base), label in EXTERNAL:
        x, y = hole(h)
        top = h[0] in "JIHGF" or h.startswith("T")
        ey = Y0 - 0.9 * P if top else Y0 + BOARD_H + 0.9 * P
        ex = x + {"V+": 0.7 * P, "V-": -0.7 * P}.get(tag, 0.0)
        s.line(x, y, ex, ey, stroke="#444", width=7, opacity=0.9)
        s.line(x, y, ex, ey, stroke=base, width=5)
        if stripe != base:
            s.line(x, y, ex, ey, stroke=stripe, width=5, dash="6 6", cap="butt")
        s.circle(x, y, 0.16 * P, fill=base, stroke="#222", width=1.2)
        ty = ey - 6 if top else ey + 16
        s.rect(ex - 17, ty - 12, 34, 16, fill="#fff", stroke="#444", rx=4)
        s.text(ex, ty + 1, tag, size=10, anchor="middle", weight="bold")


def table(s, x, y, title, rows, widths, size=11):
    s.text(x, y, title, size=13, weight="bold")
    y += 8
    lh = size + 6
    for i, row in enumerate(rows):
        yy = y + (i + 1) * lh
        if i == 0:
            s.rect(x - 4, yy - size - 1, sum(widths) + 8, lh, fill="#eef0f3")
        cx = x
        for w, cell in zip(widths, row):
            s.text(cx, yy, str(cell), size=size, weight="bold" if i == 0 else "normal")
            cx += w
    return y + (len(rows) + 1) * lh


def main():
    W, H = 1700, 1270
    s = Svg(W, H)
    s.text(X0, 40, "Desk-bike controller on a half-size Perma-Proto, ESP32-C6 Super Mini", size=22,
           weight="bold")
    s.text(X0, 66, "Top view, component side. Holes are named by the board's silkscreen (column "
           "1-30, row A-J); each column is two 5-hole strips, F-J and A-E, not joined across "
           "the channel.", size=12, fill="#444")
    s.text(X0, 84, "Solid green = insulated jumper on top. Dashed purple = wire on the solder "
           "side. Thick = motor current. Tags RJ1-RJ8 are the Cat-6 pigtail (T568B), V+/V- "
           "the USB-C breakout.", size=12, fill="#444")

    draw_board(s)
    for ref, kind, value, holes, _ in PARTS:
        if kind in ("res", "cap", "elco", "diode"):
            two_pin(s, kind, ref, value, holes)
    for a, b, side, _, heavy in WIRES:
        if side == "under":
            draw_wire(s, a, b, side, heavy)
    draw_header(s)
    draw_module(s)
    for ref, kind, value, holes, _ in PARTS:
        if kind == "to92":
            draw_to92(s, ref, value, holes)
    for a, b, side, _, heavy in WIRES:
        if side == "top":
            draw_wire(s, a, b, side, heavy)
    draw_external(s)
    for ref, kind, value, holes, _ in PARTS:
        if kind == "to220":
            draw_to220(s, ref, value, holes)

    # net legend, right of the board
    lx, ly = X0 + BOARD_W + 80, Y0 + 10
    s.text(lx, ly, "Strip colours", size=13, weight="bold")
    legend = [("+5V", "+5V"), ("GND", "GND"), ("3V3", "3V3"), ("5V_ESP", "U1 5V (after D1)"),
              ("GPIO", "ESP signal"), ("BASE", "driver base"), ("GATE", "FET gates"),
              ("OUT", "motor output")]
    for i, (net, lab) in enumerate(legend):
        yy = ly + 14 + i * 22
        s.rect(lx, yy, 26, 16, fill=NET_COLOUR[net], stroke="#999", rx=3)
        s.text(lx + 34, yy + 13, lab, size=12)
    yy = ly + 14 + len(legend) * 22 + 16
    s.line(lx, yy, lx + 26, yy, stroke="#1f8f4e", width=3.5)
    s.text(lx + 34, yy + 4, "jumper, top side", size=12)
    s.path(f"M {lx} {yy + 22} L {lx + 26} {yy + 22}", stroke="#7d3cc2", width=2.5, dash="7 5")
    s.text(lx + 34, yy + 26, "wire, solder side", size=12)
    yy += 52
    for line in ("Every TO-220 stands with its metal",
                 "tab toward the top edge (J side),",
                 "printed face toward the A side.",
                 "TO-92: flat face toward the A side.",
                 "",
                 "U1 plugs into two 1x10 female",
                 "headers (C1-C10, G1-G10). Its USB-C",
                 "sits at the left edge for flashing.",
                 "Unplug it to reach the left",
                 "mounting screw. Test-fit the",
                 "module in both sockets before",
                 "soldering them (rows 0.6 in apart).",
                 "Leave GP15 (LED) and GP9 (BOOT)",
                 "off the module's top header (red X):",
                 "strips 7 and 9 carry PSH / TRB.",
                 "",
                 "Source legs (S) of Q1, Q2, Q4, Q5:",
                 "link each from its own pad to the",
                 "rail on the solder side."):
        s.text(lx, yy, line, size=12, fill="#333")
        yy += 17

    # tables
    ty = Y0 + BOARD_H + 80
    rows = [("Tag", "Hole", "Wire")] + [(t, h, lab) for t, h, _, lab in EXTERNAL]
    end1 = table(s, X0, ty, "Off-board wires", rows, [46, 56, 300])
    hdr = [("CN1 pin", "Hole", "Module", "ESP")]
    esp = ["GP20", "GP19", "GP18", "GP4", "GP14", "GP1", "GP8", "GND", "3V3"]
    hdr += [(str(i + 1), f"I{c}", HEADER[i], esp[i]) for i, c in enumerate(J1_COLS)]
    end1 = table(s, X0, end1 + 18, "OLED/EC11 cable (straight 9-way, same order both ends)", hdr,
                 [56, 56, 70, 60])
    rows = [("From", "To", "Side", "Purpose")]
    rows += [(a, b, "top" if side == "top" else "under", note + (" (22 AWG)" if heavy else ""))
             for a, b, side, note, heavy in WIRES]
    table(s, X0 + 450, ty, "Jumpers and links", rows, [52, 52, 52, 300])
    rows = [("Ref", "Part", "Holes", "Note")]
    def span(holes):
        if not holes:
            return "C1-10, G1-10"
        return f"{holes[0]}-{holes[-1][1:]}" if len(holes) > 3 else " ".join(holes)
    rows += [(ref, value, span(holes), note) for ref, _, value, holes, note in PARTS]
    table(s, X0 + 960, ty, "Parts", rows, [36, 150, 100, 0], size=10)
    # parts notes column is long; draw it as a second line under each row instead
    path = Path(__file__).with_name("layout.svg")
    path.write_text(s.render())
    try:
        import cairosvg
        cairosvg.svg2png(url=str(path), write_to=str(path.with_suffix(".png")))
    except ImportError:
        print("cairosvg not installed: wrote the SVG only")
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
