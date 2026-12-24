"""Knob for the OLED/EC11 module's encoder: 6 mm knurled (18-tooth) shaft.

    python knob.py <out_dir>

Outputs:
  knob.stl           the knob; print it top face down, bore up, no supports
  knob_fit_test.stl  three short sleeves with the bore at -0.1, +0.1 (the default)
                     and +0.3 mm on the diameter, marked with 1, 2 and 3 grooves
                     down the side, to find the press fit on your printer

The same module sits in both lids (../enclosure and ../perma-half/enclosure), so
this knob fits both. It is 15 mm across, which leaves about 0.9 mm in plan between
it and the keycap stems 11.9 mm above and below the shaft.

All mm. Origin: the knob's axis; z = 0 at the knob's bottom face (the shaft end),
z up to its top. A params.json in the output dir overrides any value in P.
"""
import json, os, sys
import numpy as np, trimesh
from shapely.geometry import Point, Polygon

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(OUT, exist_ok=True)

P = dict(
    # outside
    knob_d=15.0, knob_h=14.0,
    flutes=20, flute_r=0.9,             # round grip grooves, centred 0.25 mm outside the rim
    top_chamfer=1.0, bottom_chamfer=0.5,
    # shaft: EC11 knurled, 6.0 mm over the teeth, 18 teeth about 0.5 mm deep
    shaft_d=6.0, shaft_teeth=18, tooth_depth=0.5,
    fit=0.1,                            # added to the bore's diameter (all of it)
    knurl_depth=8.0,                    # the toothed bore, at the bottom of the hole
    lead_depth=3.0, lead_d=6.4,         # plain entry above the toothed part
    entry_chamfer=0.5,
    # fit test: one sleeve per fit value
    test_fits=[-0.1, 0.1, 0.3], test_d=11.0,
)
if os.path.exists(os.path.join(OUT, "params.json")):
    P.update(json.load(open(os.path.join(OUT, "params.json"))))


def extrude(poly, h, z0=0.0):
    m = trimesh.creation.extrude_polygon(poly, h); m.apply_translation((0, 0, z0)); return m


def union(ms): return trimesh.boolean.union(ms, engine="manifold")
def diff(a, ms): return trimesh.boolean.difference([a] + ms, engine="manifold")
def inter(a, b): return trimesh.boolean.intersection([a, b], engine="manifold")


def cone(d0, d1, z0, z1, n=96):
    """solid frustum from diameter d0 at z0 to d1 at z1"""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    pts = [[d / 2 * np.cos(t), d / 2 * np.sin(t), z] for d, z in ((d0, z0), (d1, z1)) for t in a]
    return trimesh.convex.convex_hull(np.array(pts))


def star(d_tip, teeth, depth):
    """the shaft's knurl as a polygon: triangular teeth, tips on d_tip"""
    r1, r0 = d_tip / 2, d_tip / 2 - depth
    pts = []
    for i in range(teeth * 2):
        t = np.pi * i / teeth
        r = r1 if i % 2 == 0 else r0
        pts.append((r * np.cos(t), r * np.sin(t)))
    return Polygon(pts)


def bore(fit, z0):
    """the hole, from z0 (the open end, at the knob's bottom) upward"""
    d = P["shaft_d"] + fit
    hole = [extrude(star(d, P["shaft_teeth"], P["tooth_depth"]), P["knurl_depth"] + 0.01, z0 + P["lead_depth"] - 0.005),
            extrude(Point(0, 0).buffer(P["lead_d"] / 2 + fit / 2, 64), P["lead_depth"] + 0.02, z0 - 0.01)]
    c = P["entry_chamfer"]
    hole.append(cone(P["lead_d"] + fit + 2 * c + 0.02, P["lead_d"] + fit - 0.02, z0 - 0.01, z0 + c))
    return hole


def body(d, h, flutes, grooves=0):
    r = d / 2
    outline = Point(0, 0).buffer(r, 128)
    cuts = [Point((r + 0.25) * np.cos(t), (r + 0.25) * np.sin(t)).buffer(P["flute_r"], 32)
            for t in np.linspace(0, 2 * np.pi, flutes, endpoint=False)] if flutes else []
    # fit-test marks: narrow grooves grouped on one side
    cuts += [Point(r * np.cos(t), r * np.sin(t)).buffer(0.5, 16) for t in (np.arange(grooves) - (grooves - 1) / 2) * 0.35]
    for c in cuts:
        outline = outline.difference(c)
    m = extrude(outline, h)
    tc, bc = P["top_chamfer"], P["bottom_chamfer"]
    big = d + 4
    trim = union([cone(d - 2 * bc, big, 0, (big - d) / 2 + bc),
                  cone(big, big, (big - d) / 2 + bc - 0.01, h - (big - d) / 2 - tc + 0.01),
                  cone(big, d - 2 * tc, h - (big - d) / 2 - tc, h)])
    return inter(m, trim)


knob = diff(body(P["knob_d"], P["knob_h"], P["flutes"]), bore(P["fit"], 0.0))
solid_top = P["knob_h"] - P["lead_depth"] - P["knurl_depth"]
assert solid_top >= 1.5, f"only {solid_top:.1f} mm left above the bore"

th = P["lead_depth"] + P["knurl_depth"] + 1.5
sleeves = []
for i, f in enumerate(P["test_fits"]):
    s = diff(body(P["test_d"], th, 0, grooves=i + 1), bore(f, 0.0))
    s.apply_translation(((i - (len(P["test_fits"]) - 1) / 2) * (P["test_d"] + 4), 0, 0))
    sleeves.append(s)
test = trimesh.util.concatenate(sleeves)

# both are printed top face down: flip so the bed is z = 0
for name, mesh in (("knob", knob), ("knob_fit_test", test)):
    mesh = mesh.copy()
    mesh.apply_transform(trimesh.transformations.rotation_matrix(np.pi, (1, 0, 0)))
    mesh.apply_translation((0, 0, -mesh.bounds[0][2]))
    assert all(b.is_watertight for b in mesh.split(only_watertight=False)), name
    mesh.export(os.path.join(OUT, f"{name}.stl"))
    print(f"{name}: {np.round(mesh.extents, 2)} mm, {len(mesh.faces)} faces")
print(f"bore: {P['shaft_teeth']} teeth on {P['shaft_d'] + P['fit']:.2f} mm, {P['knurl_depth']:.1f} deep, "
      f"under a {P['lead_d'] + P['fit']:.2f} mm entry {P['lead_depth']:.1f} deep; {solid_top:.1f} mm solid above")
