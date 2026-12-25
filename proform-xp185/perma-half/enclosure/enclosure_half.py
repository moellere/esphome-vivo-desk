"""Enclosure for the half-size Perma-Proto desk-bike controller (trimesh + manifold -> STL).

    python enclosure_half.py <out_dir>

Outputs:
  tray.stl      base: board seat with two M3 screw posts and a perimeter ledge, a
                keystone cage on the +X end wall (the geometry of the user's proven
                keystone plate, keystone_extended_locks.stl), a USB-C power breakout port and
                shelf beside it, the ESP32-C6 Super Mini's USB-C exposed on the -X end
                wall, vents, and four hanging bosses for the lid screws
  lid.stl       lid carrying the OLED/EC11 module close behind its face: window,
                encoder pocket and shaft hole, two button holes, four short M3 posts.
                Exported face down, ready to print
  button.stl    insert for the two tact switches (print 2), disc down
  lid_test.stl  the module's part of the lid only, to check the fit first
  fit_test.stl  three pieces cut from the tray itself (keystone cage, USB-C power
                port, ESP USB-C opening), printed upright like the tray, to check fit
                before printing the whole tray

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
    # keystone cage, +X end wall, measured from keystone_extended_locks.stl (a 45 x 45
    # plate): 15.0 x 16.0 opening in a 1.25 mm panel, 0.4 mm 45-degree chamfer on the
    # back of the long edges, a 10 mm sleeve (1 mm walls, inside 15 x 23: 1.5 mm past
    # the opening on one side, 5.5 mm on the latch side) with a 1.3 x 0.85 mm lock
    # ridge across each long wall 8.15 mm behind the panel. Latch side up.
    ks_w=15.0, ks_h=16.0, ks_panel=1.25, ks_chamfer=0.4, ks_y=12.0, ks_z=5.0,  # ks_z: opening bottom above the floor top
    ks_sleeve=10.0, ks_sleeve_wall=1.0, ks_short=1.5, ks_long=5.5,
    ks_ridge_at=8.15, ks_ridge_len=0.85, ks_ridge_h=1.3,
    ks_depth=33.0,                             # jack body behind the panel (for the fit check)
    ks_jack=(14.5, 19.8),                      # jack body w x h in the cage, bottom level with the opening (fit check)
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
    # The module sits as in thingiverse.com/thing:7062626: its PCB 5.2 mm behind the face,
    # a window bevelled over its full depth, a thin skin over the encoder, and round button
    # holes with a recess behind them for a flanged insert.
    mod_depth=5.2,                             # face to the module PCB's component side
    mod_window=(-11.0, 2.5, 32.0, 16.0), window_bevel=2.9,   # opening at the glass; bevel per side
    window_skin=3.0, window_frame=2.0,         # frame round the window, 2.2 mm off the PCB
    mod_shaft=(20.95, 0.0), shaft_hole_d=8.0, enc_pocket=(13.0, 14.0), enc_skin=0.5,
    mod_buttons=[(21.0, 12.0), (21.0, -12.0)], btn_hole_d=6.0, btn_recess_d=8.0, btn_skin=1.25,
    btn_disc_d=7.25, btn_disc_t=0.7, btn_stem_d=3.2, btn_stem_h=3.1,
    mod_post_d=6.5, mod_post_screw_d=2.7, mod_post_skin=0.7,
    # stand-ins for the fit check: heights above the PCB
    mod_glass=(-10.75, 0.0, 34.75, 23.25), mod_glass_h=2.1, mod_enc=(12.0, 13.4), mod_enc_h=4.5,
    mod_bushing=(7.0, 7.0), mod_tips_h=2.2,
    mod_x=None,                                # module centre along the lid; None = centred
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
# keystone: opening through a 1.25 mm panel. Behind the panel the wall is pocketed to
# the sleeve's inside outline, and the sleeve is added after the cuts (below).
ks_z0 = z_floor + P["ks_z"]
ks_w, ks_h, ky = P["ks_w"], P["ks_h"], P["ks_y"]
xb = ox1 - P["ks_panel"]                                     # back face of the panel
s_z0, s_z1 = ks_z0 - P["ks_short"], ks_z0 + ks_h + P["ks_long"]  # sleeve inside, bottom / top
cuts.append(bx(W * 3, ks_w, ks_h, ox1, ky, ks_z0))
cuts.append(bx(xb - cx1 + 0.02, ks_w, s_z1 - s_z0, (xb + cx1) / 2, ky, s_z0))
ch = P["ks_chamfer"]                                         # lead-in on the back of the long edges
cuts.append(trimesh.convex.convex_hull(np.array(
    [[x, ky + sy * ks_w / 2, zc + sz * hh / 2] for x, hh in ((xb + ch, ks_h), (xb - 0.01, ks_h + 2 * ch))
     for sy in (-1, 1) for sz in (-1, 1) for zc in (ks_z0 + ks_h / 2,)])))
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

# keystone sleeve: 1 mm walls from the panel back to 10 mm behind it, a lock ridge across
# each long wall, and a solid base under it down to the floor so it prints without support
# (the top wall then bridges 15 mm between the side walls).
sw_ = P["ks_sleeve_wall"]; x_end = xb - P["ks_sleeve"]
sleeve = diff(bx(xb - x_end, ks_w + 2 * sw_, s_z1 - s_z0 + 2 * sw_, (xb + x_end) / 2, ky, s_z0 - sw_),
              [bx(xb - x_end + 2, ks_w, s_z1 - s_z0, (xb + x_end) / 2, ky, s_z0)])
rx = xb - P["ks_ridge_at"] - P["ks_ridge_len"] / 2
ridges = [bx(P["ks_ridge_len"], ks_w + 0.02, P["ks_ridge_h"], rx, ky, s_z0 - 0.01),
          bx(P["ks_ridge_len"], ks_w + 0.02, P["ks_ridge_h"], rx, ky, s_z1 - P["ks_ridge_h"] + 0.01)]
base = bx(xb - x_end, ks_w + 2 * sw_, s_z0 - sw_ - z_floor + 0.02, (xb + x_end) / 2, ky, z_floor - 0.01)
tray = union([tray, sleeve, base] + ridges)

# ---------------------------------------------------------------- lid with the module
mod_x = mid_x if P["mod_x"] is None else P["mod_x"]
def m(xy): return (mod_x + xy[0], xy[1])

z_face = z_top + P["lid_thk"]
z_pcb = z_face - P["mod_depth"]                  # module PCB, component side
def behind(skin): return z_face - skin           # a height given as depth behind the face

lid = bx(out_x, out_y, P["lid_thk"], mid_x, 0, z_top)
wx, wy, ww, wh = P["mod_window"]; b, f = P["window_bevel"], 2 * P["window_frame"]
lid = union([lid, bx(ww + f, wh + f, P["window_skin"] - 1, *m((wx, wy)), behind(P["window_skin"]))] +
            [cyl(P["mod_post_d"], z_face - 0.5 - z_pcb, *m(h), z_pcb) for h in P["mod_holes"]])
lc = [cyl(P["mod_post_screw_d"], z_face - P["mod_post_skin"] - z_pcb + 0.3, *m(h), z_pcb - 0.3) for h in P["mod_holes"]]
zs, k = behind(P["window_skin"]), b / P["window_skin"]     # bevel, carried 0.5 mm past both faces
lc.append(frustum(ww - k, wh - k, ww + 2 * b + k, wh + 2 * b + k, zs - 0.5, z_face + 0.5, *m((wx, wy))))
lc.append(cyl(P["shaft_hole_d"], P["lid_thk"] * 3, *m(P["mod_shaft"]), z_top - P["lid_thk"]))
lc.append(bx(*P["enc_pocket"], 10, *m(P["mod_shaft"]), behind(P["enc_skin"]) - 10))
for q in P["mod_buttons"]:
    lc.append(cyl(P["btn_hole_d"], P["lid_thk"] * 3, *m(q), z_top - P["lid_thk"]))
    lc.append(cyl(P["btn_recess_d"], 10, *m(q), behind(P["btn_skin"]) - 10))
for (x, y) in bosses:
    lc.append(cyl(P["lid_hole_d"], P["lid_thk"] * 3, x, y, z_top - P["lid_thk"]))
    lc.append(cyl(P["head_d"], P["head_t"] + 0.01, x, y, z_top + P["lid_thk"] - P["head_t"]))
lid = diff(lid, lc)

lid_test = inter(lid, bx(70.0, 40.0, 40, mod_x, 0, z_top - 20))

# button insert: disc in the recess, stem out through the hole
button = union([cyl(P["btn_disc_d"], P["btn_disc_t"], sections=96),
                cyl(P["btn_stem_d"], P["btn_disc_t"] + P["btn_stem_h"], sections=96)])

# ---------------------------------------------------------------- fit-test pieces (cut from the tray, print upright)
pieces = [
    inter(tray, bx(ox1 - x_end + 3, ks_w + 2 * sw_ + 6, s_z1 + sw_ + 3, (ox1 + x_end - 3) / 2, ky, 0)),   # keystone cage
    inter(tray, bx(20.0, 20.0, z_floor + P["pwr_z"] + 8, ox1 - 10.0 + 0.5, P["pwr_y"], 0)),               # USB-C power
    inter(tray, bx(9.0, 20.0, ez + 8, ox0 + 4.5 - 0.5, P["esp_y"], 0)),                                    # ESP USB-C
]
x, laid = 0.0, []
for pc in pieces:
    pc = pc.copy(); lo, hi = pc.bounds
    pc.apply_translation((x - lo[0], -(lo[1] + hi[1]) / 2, -lo[2]))
    laid.append(pc); x += (hi[0] - lo[0]) + 6
coupon = trimesh.util.concatenate(laid)

# ---------------------------------------------------------------- fit check against part envelopes
env = {
    "board": bx(P["board_x"], P["board_y"], P["board_t"], 0, 0, z_board_bot),
    "parts on the board": bx(P["board_x"] - 0.2, P["board_y"] - 0.2, P["tall_parts"], 0, 0, z_board_top),
    "module + cable under the lid": bx(66.0, 36.0, P["module_stack"] - (P["mod_depth"] - P["lid_thk"]), mod_x, 0, z_top - P["module_stack"]),
    # inside the cage the jack sits between the ridges; behind the cage it is a plain block
    "keystone jack in the cage": bx(P["ks_sleeve"] - 0.1, P["ks_jack"][0], P["ks_jack"][1],
                                    xb - P["ks_sleeve"] / 2, ky, ks_z0 + 0.1),
    "keystone jack body": bx(P["ks_depth"] - P["ks_sleeve"], ks_w + 2, ks_h + 5, x_end - (P["ks_depth"] - P["ks_sleeve"]) / 2, ky, ks_z0 - 1),
    "USB-C breakout": bx(15.0, 12.0, P["pwr_pcb_t"] + P["pwr_rcpt_h"], cx1 - 7.5, P["pwr_y"], shelf_top),
    "ESP USB-C plug": bx(20.0, 12.4, 6.5, ox0 - 20.0 / 2 + W + C + P["esp_face_in"], P["esp_y"], ez - 3.25),
}
gx, gy, gw, gh = P["mod_glass"]; bd, bl = P["mod_bushing"]
env.update({
    "module PCB": bx(65.0, 35.0, 1.5, mod_x, 0, z_pcb - 1.5),
    "OLED glass": bx(gw, gh, P["mod_glass_h"], *m((gx, gy)), z_pcb),
    "encoder body": bx(*P["mod_enc"], P["mod_enc_h"], *m(P["mod_shaft"]), z_pcb),
    "encoder bushing": cyl(bd, bl, *m(P["mod_shaft"]), z_pcb + P["mod_enc_h"]),
    "header solder tips": bx(24.0, 1.5, P["mod_tips_h"], *m((-10.2, 15.6)), z_pcb),
})
problems = []
for name, e in env.items():
    limit = 0.5 if name in ("board", "parts on the board") else 0.05
    for part, mesh in (("tray", tray), ("lid", lid)):
        if name == "board" and part == "tray":
            continue                      # the board sits on the posts and the ledge by design
        v = inter(mesh, e).volume
        if v > limit:
            problems.append(f"{name} hits the {part}: {v:.1f} mm^3")
# the envelopes must not overlap each other either (the board and the parts on it are one stack)
names = list(env)
for i, a in enumerate(names):
    for bname in names[i + 1:]:
        if {a, bname} in ({"board", "parts on the board"},     # one stack
                          {"parts on the board", "ESP USB-C plug"},   # the plug mates with U1's receptacle
                          {"keystone jack in the cage", "keystone jack body"},  # one jack
                          {"module + cable under the lid", "module PCB"}):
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
                ("keystone opening", bx(P["ks_panel"], ks_w - 0.2, ks_h - 0.2, ox1 - P["ks_panel"] / 2, ky, ks_z0 + 0.1))):
    v = inter(tray, e).volume
    if v > 0.5:
        problems.append(f"{name} blocked: {v:.1f} mm^3")

# export the lid face down and the keycap flange down
lid.apply_transform(trimesh.transformations.rotation_matrix(np.pi, (1, 0, 0), (mid_x, 0, 0)))
lid_test.apply_transform(trimesh.transformations.rotation_matrix(np.pi, (1, 0, 0), (mod_x, 0, 0)))
for part in (lid, lid_test):
    part.apply_translation((0, 0, -part.bounds[0][2]))
for name, mesh in (("tray", tray), ("lid", lid), ("lid_test", lid_test), ("button", button), ("fit_test", coupon)):
    assert all(b.is_watertight for b in mesh.split(only_watertight=False)), name
    mesh.export(os.path.join(OUT, f"{name}.stl"))
    print(f"{name}: {np.round(mesh.bounds[1] - mesh.bounds[0], 1)} mm, {len(mesh.faces)} faces")
print(f"outside {out_x:.1f} x {out_y:.1f} x {z_top + P['lid_thk']:.1f} mm | board top z={z_board_top:.1f} | "
      f"lid underside z={z_top:.1f} | ESP USB-C centre z={ez:.1f} | keystone opening z={ks_z0:.1f}-{ks_z0 + P['ks_h']:.1f}")
print("FIT OK" if not problems else "FIT PROBLEMS:\n  " + "\n  ".join(problems))
sys.exit(1 if problems else 0)
