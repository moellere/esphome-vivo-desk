"""Enclosure for the half-size Perma-Proto desk-bike controller (trimesh + manifold -> STL).

    python enclosure_half.py <out_dir>

Outputs:
  tray.stl      base: board seat with two M3 screw posts and a perimeter ledge, a
                keystone snap-in on the +X end wall, a USB-C power breakout port and
                shelf beside it, the ESP32-C6 Super Mini's USB-C exposed on the -X end
                wall, vents, and four hanging bosses for the lid screws
  lid.stl       flat lid carrying the OLED/EC11 module (window, bushing hole, key
                openings, four M3 posts); print upside down
  fit_test.stl  small coupon: three keystone opening sizes in the same panel, plus
                the two USB-C openings, to check fit before printing the tray
The keycaps are the same as the full-size enclosure's (../../enclosure/keycap.stl).

All mm, Z up. Origin: x, y = centre of the board (x toward column 30, y toward
row J / the TN rail); z = 0 at the underside of the tray floor.
A params.json in the output dir overrides any value in P.
"""
import numpy as np, trimesh, sys, json, os
from trimesh.creation import box, cylinder

OUT = sys.argv[1] if len(sys.argv) > 1 else "."

P = dict(
    # Adafruit half-size Perma-Proto (1609): 81 x 51 x 1.6, mounting holes (3.2 mm) at
    # columns 1 and 30 on the centre line
    board_x=81.0, board_y=51.0, board_t=1.6, mount_dx=73.66, clear=0.5,
    wall=2.5, floor=2.0, standoff=4.0,         # board underside 4 mm above the floor (solder-side wires)
    post_d=6.5, post_pilot=2.7,                # M3 self-tapping into the posts
    ledge_x=1.8, ledge_y=2.3,                  # perimeter ledge under the board edges, clear of every pad
    tall_parts=19.5,                           # standing TO-220s above the board top
    module_stack=22.0,                         # lid underside down to the bottom of the module + cable
    bay=36.0,                                  # cavity beyond the board's column-30 edge for the keystone body
    # keystone snap-in, +X end wall: standard opening in a 1.6 mm panel, latch up
    ks_w=14.7, ks_h=16.2, ks_panel=1.6, ks_relief=4.0, ks_y=12.0, ks_z=5.0,   # ks_z: opening bottom above the floor top
    ks_depth=33.0,                             # jack body behind the panel (for the fit check)
    # USB-C power breakout, +X end wall: receptacle slot, overmold pocket outside, shelf inside
    pwr_y=-14.0, pwr_z=7.0,                    # receptacle centre above the floor top
    pwr_slot=(9.6, 3.8), pwr_pocket=(13.0, 8.5), pwr_lip=0.8,
    pwr_pcb_t=1.6, pwr_rcpt_h=3.2, pwr_shelf=(16.0, 16.0),
    # ESP32-C6 Super Mini's USB-C, -X end wall. Module centre line is 1.27 mm below the
    # board centre (between rows C and G). Height: 8.5 socket + 2.5 header spacer + 1.0
    # PCB + half the 3.2 receptacle above the board top.
    esp_y=-1.27, esp_z_above_board=13.6, esp_open=(13.0, 8.5),
    esp_face_in=1.3,                           # receptacle face inside the board's column-1 edge
    vent_n=5, vent_w=2.0, vent_l=14.0,
    boss_d=7.0, boss_len=12.0, boss_pilot=2.7, lid_hole_d=3.4, head_d=6.5, head_t=1.5,
    lid_thk=2.5,
    # module cutouts (module coords: origin = centre of its 4-hole pattern, +x toward the encoder)
    mod_holes=[(-29.5, 14.6), (29.5, 14.6), (-29.5, -14.6), (29.5, -14.6)],
    mod_window=(-10.75, 2.0, 34.5, 19.0), window_bevel=1.0,
    mod_shaft=(20.9, -0.15), shaft_hole_d=7.6,
    mod_keys=[(20.95, 11.9), (20.95, -11.9)], key_w=12.0, key_h=7.5,
    mod_post_h=7.0, mod_post_d=6.5, mod_post_screw_d=2.7,
    mod_x=None,                                # module centre along the lid; None = centred
    # fit-test coupon: keystone openings to try (w, h)
    coupon_ks=[(14.5, 16.0), (14.7, 16.2), (14.9, 16.4)],
)
if os.path.exists(os.path.join(OUT, "params.json")):
    P.update(json.load(open(os.path.join(OUT, "params.json"))))


def cyl(d, h, x=0, y=0, z0=0, sections=48):
    c = cylinder(radius=d / 2, height=h, sections=sections)
    c.apply_translation((x, y, z0 + h / 2))
    return c


def cone(d0, d1, h, x=0, y=0, z0=0, sections=48):
    """truncated cone, diameter d0 at z0 -> d1 at z0 + h"""
    a = np.linspace(0, 2 * np.pi, sections, endpoint=False)
    ring = lambda r, z: np.c_[r * np.cos(a) + x, r * np.sin(a) + y, np.full(sections, z)]
    m = trimesh.convex.convex_hull(np.vstack([ring(max(d0, 0.05) / 2, z0), ring(d1 / 2, z0 + h)]))
    return m


def bx(sx, sy, sz, x=0, y=0, z0=0):
    b = box((sx, sy, sz))
    b.apply_translation((x, y, z0 + sz / 2))
    return b


def frustum(w0, h0, w1, h1, z0, z1, x=0, y=0):
    v = np.array([[-w0/2, -h0/2, z0], [w0/2, -h0/2, z0], [w0/2, h0/2, z0], [-w0/2, h0/2, z0],
                  [-w1/2, -h1/2, z1], [w1/2, -h1/2, z1], [w1/2, h1/2, z1], [-w1/2, h1/2, z1]]) + [x, y, 0]
    return trimesh.convex.convex_hull(v)


def union(ms):
    return trimesh.boolean.union(ms, engine="manifold")


def diff(a, ms):
    return trimesh.boolean.difference([a] + ms, engine="manifold")


def inter(a, b):
    return trimesh.boolean.intersection([a, b], engine="manifold")


# ---------------------------------------------------------------- geometry
W, C = P["wall"], P["clear"]
bx2, by2 = P["board_x"] / 2, P["board_y"] / 2
cx0, cx1 = -bx2 - C, bx2 + P["bay"]             # cavity x extent
cy = by2 + C                                     # cavity half-width
ox0, ox1, oy = cx0 - W, cx1 + W, cy + W          # outside
z_floor = P["floor"]
z_board_bot = z_floor + P["standoff"]
z_board_top = z_board_bot + P["board_t"]
z_top = z_board_top + P["tall_parts"] + P["module_stack"]   # lid underside = top of the walls
out_x, out_y = ox1 - ox0, 2 * oy
mid_x = (ox0 + ox1) / 2

# ---------------------------------------------------------------- tray
tray = diff(bx(out_x, out_y, z_top, mid_x), [bx(cx1 - cx0, 2 * cy, z_top, (cx0 + cx1) / 2, 0, z_floor)])

adds = []
# board seat: screw posts at the two mounting holes, perimeter ledge under the edges
mx = P["mount_dx"] / 2
for sx in (-1, 1):
    adds.append(cyl(P["post_d"], P["standoff"] + 0.01, sx * mx, 0, z_floor - 0.01))
ring = diff(bx(P["board_x"] + 2 * C, P["board_y"] + 2 * C, P["standoff"], 0, 0, z_floor - 0.01),
            [bx(P["board_x"] - 2 * P["ledge_x"], P["board_y"] - 2 * P["ledge_y"], P["standoff"] + 1, 0, 0, z_floor - 0.5)])
adds.append(ring)
# hanging lid bosses in the four cavity corners, 45-degree cone underneath (prints without support)
r = P["boss_d"] / 2
bosses = [(x, y) for x in (cx0 + r, cx1 - r) for y in (-cy + r, cy - r)]
for (x, y) in bosses:
    adds.append(cyl(P["boss_d"], P["boss_len"], x, y, z_top - P["boss_len"]))
    adds.append(cone(0.1, P["boss_d"], r * 1.0, x, y, z_top - P["boss_len"] - r))
# USB-C power breakout shelf
shelf_top = z_floor + P["pwr_z"] - P["pwr_rcpt_h"] / 2 - P["pwr_pcb_t"]
sx_, sy_ = P["pwr_shelf"]
adds.append(bx(sx_, sy_, shelf_top - z_floor + 0.01, cx1 - sx_ / 2, P["pwr_y"], z_floor - 0.01))
tray = union([tray] + adds)

cuts = []
for sx in (-1, 1):
    cuts.append(cyl(P["post_pilot"], P["standoff"] + 0.5, sx * mx, 0, z_floor - 1.2))
for (x, y) in bosses:
    cuts.append(cyl(P["boss_pilot"], P["boss_len"] + 0.5, x, y, z_top - P["boss_len"]))
# keystone: through opening + relief from the inside so the latch sees a 1.6 mm panel
ks_z0 = z_floor + P["ks_z"]
cuts.append(bx(W * 3, P["ks_w"], P["ks_h"], ox1, P["ks_y"], ks_z0))
rel = W - P["ks_panel"]
cuts.append(bx(rel + 0.02, P["ks_w"] + 2 * P["ks_relief"], P["ks_h"] + 2 * P["ks_relief"],
               cx1 + rel / 2 - 0.01, P["ks_y"], max(ks_z0 - P["ks_relief"], z_floor + 0.4)))
# USB-C power: receptacle slot through, overmold pocket from the outside leaving a thin lip
pz = z_floor + P["pwr_z"]
sw, sh = P["pwr_slot"]
cuts.append(bx(W * 3, sw, sh, ox1, P["pwr_y"], pz - sh / 2))
pw, ph = P["pwr_pocket"]
cuts.append(bx(W - P["pwr_lip"] + 0.01, pw, ph, ox1 - (W - P["pwr_lip"]) / 2 + 0.005, P["pwr_y"], pz - ph / 2))
# ESP32-C6 Super Mini USB-C: overmold-sized opening straight through the -X wall
ez = z_board_top + P["esp_z_above_board"]
ew, eh = P["esp_open"]
cuts.append(bx(W * 3, ew, eh, ox0, P["esp_y"], ez - eh / 2))
# vents high on both long walls, over the bridge
for i in range(P["vent_n"]):
    vx = -10 + i * 9.0
    for s in (-1, 1):
        cuts.append(bx(P["vent_w"], W * 3, P["vent_l"], vx, s * oy, z_top - P["vent_l"] - 5))
tray = diff(tray, cuts)

# ---------------------------------------------------------------- lid with the module
mod_x = mid_x if P["mod_x"] is None else P["mod_x"]
def m(xy): return (mod_x + xy[0], xy[1])

lid = bx(out_x, out_y, P["lid_thk"], mid_x, 0, z_top)
lid = union([lid] + [cyl(P["mod_post_d"], P["mod_post_h"], *m(h), z_top - P["mod_post_h"]) for h in P["mod_holes"]])
lc = [cyl(P["mod_post_screw_d"], P["mod_post_h"] + 0.5, *m(h), z_top - P["mod_post_h"] - 0.3) for h in P["mod_holes"]]
wx, wy, ww, wh = P["mod_window"]; b = P["window_bevel"]
lc.append(frustum(ww, wh, ww, wh, z_top - 1, z_top + P["lid_thk"] - b, *m((wx, wy))))
lc.append(frustum(ww, wh, ww + 2 * b, wh + 2 * b, z_top + P["lid_thk"] - b - 0.01, z_top + P["lid_thk"] + 0.5, *m((wx, wy))))
lc.append(cyl(P["shaft_hole_d"], P["lid_thk"] * 3, *m(P["mod_shaft"]), z_top - P["lid_thk"]))
for k in P["mod_keys"]:
    lc.append(bx(P["key_w"], P["key_h"], P["lid_thk"] * 3, *m(k), z_top - P["lid_thk"]))
for (x, y) in bosses:
    lc.append(cyl(P["lid_hole_d"], P["lid_thk"] * 3, x, y, z_top - P["lid_thk"]))
    lc.append(cyl(P["head_d"], P["head_t"] + 0.01, x, y, z_top + P["lid_thk"] - P["head_t"]))
lid = diff(lid, lc)

# ---------------------------------------------------------------- fit-test coupon (prints flat, panel face down)
n = len(P["coupon_ks"])
cw = 6 + n * 22 + 2 * 18
coupon = bx(cw, 30, W)
cc, x = [], -cw / 2 + 6
for i, (kw, kh) in enumerate(P["coupon_ks"]):
    x += 11
    cc.append(bx(kw, kh, W * 3, x, 1, -W))
    cc.append(bx(kw + 2 * P["ks_relief"], kh + 2 * P["ks_relief"], rel + 0.01, x, 1, P["ks_panel"]))
    for j in range(i + 1):               # 1, 2, 3 dimples under each opening = its size index
        cc.append(cyl(1.6, 0.8, x - 3 + 3 * j, -12.5, W - 0.6))
    x += 11
x += 9
cc.append(bx(sw, sh, W * 3, x, 0, -W))
cc.append(bx(pw, ph, W - P["pwr_lip"] + 0.01, x, 0, -0.01))
x += 18
cc.append(bx(ew, eh, W * 3, x, 0, -W))
coupon = diff(coupon, cc)

# ---------------------------------------------------------------- fit check against part envelopes
env = {
    "board": bx(P["board_x"], P["board_y"], P["board_t"], 0, 0, z_board_bot),
    "parts on the board": bx(P["board_x"] - 0.2, P["board_y"] - 0.2, P["tall_parts"], 0, 0, z_board_top),
    "module + cable under the lid": bx(66.0, 36.0, P["module_stack"] - P["mod_post_h"], mod_x, 0, z_top - P["module_stack"]),
    "keystone jack body": bx(P["ks_depth"], P["ks_w"] + 2, P["ks_h"] + 4, cx1 + rel - P["ks_depth"] / 2, P["ks_y"], ks_z0 - 1),
    "USB-C breakout": bx(15.0, 12.0, P["pwr_pcb_t"] + P["pwr_rcpt_h"], cx1 - 7.5, P["pwr_y"], shelf_top),
    "ESP USB-C plug": bx(20.0, 12.4, 6.5, ox0 - 20.0 / 2 + W + C + P["esp_face_in"], P["esp_y"], ez - 3.25),
}
problems = []
for name, e in env.items():
    for part, mesh in (("tray", tray), ("lid", lid)):
        if name == "board" and part == "tray":
            continue                      # the board sits on the posts and the ledge by design
        v = inter(mesh, e).volume
        if v > 0.5:
            problems.append(f"{name} hits the {part}: {v:.1f} mm^3")
# the envelopes must not overlap each other either (the board and the parts on it are one stack)
names = list(env)
for i, a in enumerate(names):
    for bname in names[i + 1:]:
        if {a, bname} in ({"board", "parts on the board"},     # one stack
                          {"parts on the board", "ESP USB-C plug"}):  # the plug mates with U1's receptacle
            continue
        v = inter(env[a], env[bname]).volume
        if v > 0.5:
            problems.append(f"{a} overlaps {bname}: {v:.1f} mm^3")
# the board must bear on the ledge and posts, not float
seat = inter(tray, bx(P["board_x"], P["board_y"], 0.6, 0, 0, z_board_bot - 0.6)).volume
if seat < 50:
    problems.append(f"board seat too small: {seat:.1f} mm^3")
# the plug path through the -X wall and the keystone opening must be clear
for name, e in (("ESP USB-C plug path", bx(W + C + P["esp_face_in"] + 1, 12.4, 6.5, ox0 + (W + C) / 2, P["esp_y"], ez - 3.25)),
                ("keystone opening", bx(W, P["ks_w"] - 0.2, P["ks_h"] - 0.2, ox1 - W / 2, P["ks_y"], ks_z0 + 0.1))):
    v = inter(tray, e).volume
    if v > 0.5:
        problems.append(f"{name} blocked: {v:.1f} mm^3")

for name, mesh in (("tray", tray), ("lid", lid), ("fit_test", coupon)):
    assert mesh.is_watertight, name
    mesh.export(os.path.join(OUT, f"{name}.stl"))
    print(f"{name}: {np.round(mesh.bounds[1] - mesh.bounds[0], 1)} mm, {len(mesh.faces)} faces")
print(f"outside {out_x:.1f} x {out_y:.1f} x {z_top + P['lid_thk']:.1f} mm | board top z={z_board_top:.1f} | "
      f"lid underside z={z_top:.1f} | ESP USB-C centre z={ez:.1f} | keystone opening z={ks_z0:.1f}-{ks_z0 + P['ks_h']:.1f}")
print("FIT OK" if not problems else "FIT PROBLEMS:\n  " + "\n  ".join(problems))
sys.exit(1 if problems else 0)
