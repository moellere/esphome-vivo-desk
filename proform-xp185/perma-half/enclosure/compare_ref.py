"""Measure a reference part and compare a generated feature against it.

    python compare_ref.py sections REF.stl [z ...]
    python compare_ref.py compare  REF.stl tray.stl OX1 KY KS_Z0 KS_H

sections: slices REF at each height (default: midway between its distinct vertex
heights) and prints each outline's bounds and area, plus every hole's bounds and size.
That is how the keystone plate's opening, panel, sleeve and ridges were read.

compare: moves the tray into the plate's frame (plate z = depth behind the front
face, plate y = up/down across the opening, with the long sleeve side at -y), crops
both to the cage region and prints the volume found only in each. The arguments
are the tray's outside +X face, the keystone centre y, the opening bottom z and the
opening height, all as printed by enclosure_half.py.
Needs trimesh, manifold3d, shapely and networkx.
"""
import sys
import numpy as np, trimesh


def sections(ref, zs):
    m = trimesh.load(ref)
    print(f"{ref}: bounds {np.round(m.bounds, 3).tolist()}, watertight {m.is_watertight}")
    if not zs:
        lv = np.unique(np.round(m.vertices[:, 2], 3))
        zs = [(a + b) / 2 for a, b in zip(lv, lv[1:])]
    for z in zs:
        s = m.section(plane_origin=(0, 0, z), plane_normal=(0, 0, 1))
        if s is None:
            continue
        p, T = s.to_2D()
        off = T[:2, 3]
        for poly in p.polygons_full:
            b = np.array(poly.bounds) + np.tile(off, 2)
            holes = []
            for h in poly.interiors:
                hb = np.array(h.bounds) + np.tile(off, 2)
                holes.append(f"[{hb[0]:.2f},{hb[1]:.2f} .. {hb[2]:.2f},{hb[3]:.2f}] {hb[2] - hb[0]:.2f} x {hb[3] - hb[1]:.2f}")
            print(f"z={z:7.3f}  outline [{b[0]:.2f},{b[1]:.2f} .. {b[2]:.2f},{b[3]:.2f}]  area {poly.area:8.1f}  holes: {'; '.join(holes) or '-'}")


def compare(ref, tray, ox1, ky, ks_z0, ks_h):
    plate, t = trimesh.load(ref), trimesh.load(tray)
    T = np.array([[0, 1, 0, -ky], [0, 0, -1, ks_z0 + ks_h / 2], [-1, 0, 0, ox1], [0, 0, 0, 1]], float)
    t.apply_transform(T)
    lo, hi = plate.bounds
    depth = hi[2] - lo[2]
    # the cage region: the sleeve's outside footprint, front face to the sleeve's end
    sl = plate.section(plane_origin=(0, 0, lo[2] + depth * 0.5), plane_normal=(0, 0, 1)).bounds
    crop = trimesh.creation.box(extents=(sl[1][0] - sl[0][0], sl[1][1] - sl[0][1], depth))
    crop.apply_translation(((sl[0][0] + sl[1][0]) / 2, (sl[0][1] + sl[1][1]) / 2, lo[2] + depth / 2))
    I = lambda a, b: trimesh.boolean.intersection([a, b], engine="manifold")
    D = lambda a, b: trimesh.boolean.difference([a, b], engine="manifold")
    a, b = I(plate, crop), I(t, crop)
    print(f"reference {a.volume:.1f} mm^3 | generated {b.volume:.1f} mm^3 | "
          f"only in reference {D(a, b).volume:.2f} | only in generated {D(b, a).volume:.2f}")


if __name__ == "__main__":
    cmd, ref, *rest = sys.argv[1:]
    if cmd == "sections":
        sections(ref, [float(z) for z in rest])
    elif cmd == "compare":
        compare(ref, rest[0], *map(float, rest[1:5]))
    else:
        sys.exit(__doc__)
