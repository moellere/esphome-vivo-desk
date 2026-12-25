#!/usr/bin/env python3
"""Netlist check for the half-size Perma-Proto layout.

Loads the PARTS / WIRES / EXTERNAL data from draw_layout.py, joins every hole
to its 5-hole strip or rail, joins strips through wires (union-find), then
checks that each expected net is one connected group, that no two nets are
shorted, that every placed pin lands on an expected net (or is a listed
spare), and flags any hole used twice.

    python check_netlist.py      # prints NETLIST OK or the problems found
"""
import sys, importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location("L", Path(__file__).with_name("draw_layout.py"))
L = importlib.util.module_from_spec(spec); spec.loader.exec_module(L)

parent = {}
def find(a):
    parent.setdefault(a, a)
    while parent[a] != a:
        parent[a] = parent[parent[a]]; a = parent[a]
    return a
def union(a, b): parent[find(a)] = find(b)

def node(h):
    for r in ("TN", "TP", "BN", "BP"):
        if h.startswith(r) and h[len(r):].isdigit():
            return f"rail:{r}"
    col = int(h[1:]); half = "T" if h[0] in "FGHIJ" else "B"
    return f"strip:{col}{half}"

used = {}
def occupy(h, who):
    if h in used: print(f"note: hole {h} used twice: {used[h]} and {who}")
    used[h] = who

pins = {}
# U1
for i, c in enumerate(L.U1_COLS):
    pins[f"U1.{L.MOD_BOTTOM[i]}"] = f"C{c}"
    if L.MOD_TOP[i] not in L.MOD_OMIT:          # pins left off the module touch nothing
        pins[f"U1.{L.MOD_TOP[i]}"] = f"G{c}"
for ref, kind, value, holes, _ in L.PARTS:
    names = {"to220": "GDS", "to92": "EBC"}.get(kind)
    if kind == "header": names = L.HEADER
    elif kind in ("res", "cap"): names = ["1", "2"]
    elif kind == "elco": names = ["+", "-"]
    elif kind == "diode": names = ["K", "A"]
    for n, h in zip(names or [], holes):
        pins[f"{ref}.{n}"] = h
for p, h in pins.items():
    occupy(h, p); union(p, node(h))
for a, b, side, note, _ in L.WIRES:
    occupy(a, f"wire {a}-{b}"); occupy(b, f"wire {a}-{b}")
    union(node(a), node(b))
for tag, h, _, _ in L.EXTERNAL:
    occupy(h, tag); union(tag, node(h))

expect = {
 "+5V": ["V+", "C1.+", "C4.1", "R1.2", "R4.2", "D1.A", "Q1.S", "Q4.S"],
 "GND": ["V-", "C1.-", "C4.2", "U1.GND", "CN1.GND", "C5.1", "Q3.E", "R3.1", "Q2.S", "Q6.E", "R6.1",
         "Q5.S", "RJ5", "RJ6", "RJ8", "C3.2"],
 "3V3": ["U1.3V3", "CN1.VCC", "C5.2", "RJ3", "R7.2"],
 "5V_ESP": ["U1.5V", "D1.K"],
 "REED": ["U1.7", "R7.1", "RJ7"],
 "POT": ["U1.6", "RJ4", "C3.1"],
 "IN1": ["U1.2", "R2.1"], "IN2": ["U1.3", "R5.1"],
 "BASE_A": ["Q3.B", "R2.2", "R3.2"], "BASE_B": ["Q6.B", "R5.2", "R6.2"],
 "GATE_A": ["Q1.G", "Q2.G", "Q3.C", "R1.1"], "GATE_B": ["Q4.G", "Q5.G", "Q6.C", "R4.1"],
 "OUT_A": ["Q1.D", "Q2.D", "RJ1", "C2.1"], "OUT_B": ["Q4.D", "Q5.D", "RJ2", "C2.2"],
 "CON": ["U1.20", "CN1.CON"], "SDA": ["U1.19", "CN1.SDA"], "SCL": ["U1.18", "CN1.SCL"],
 "PSH": ["U1.4", "CN1.PSH"], "TRA": ["U1.14", "CN1.TRA"], "TRB": ["U1.1", "CN1.TRB"],
 "BAK": ["U1.8", "CN1.BAK"],
}
ok = True
roots = {}
for net, members in expect.items():
    rs = {find(m) for m in members}
    if len(rs) != 1:
        ok = False; print(f"!! {net} split:", {m: find(m) for m in members})
    roots[net] = find(members[0])
if len(set(roots.values())) != len(roots):
    ok = False
    inv = {}
    for n, r in roots.items(): inv.setdefault(r, []).append(n)
    print("!! shorted nets:", [v for v in inv.values() if len(v) > 1])
# every pin lands on an expected net (or is a known spare)
spare = {"U1.TX", "U1.RX", "U1.0", "U1.5"}
listed = {m for members in expect.values() for m in members}
for p in pins:
    if p not in listed and p not in spare:
        ok = False; print("!! pin not in any expected net or the spare list:", p)
        continue
    if p in spare: 
        r = find(p)
        if r in roots.values(): ok = False; print("!! spare pin on a net:", p)
        continue
    if find(p) not in roots.values():
        ok = False; print("!! pin on no expected net:", p)
print("NETLIST OK" if ok else "NETLIST PROBLEMS")
sys.exit(0 if ok else 1)
