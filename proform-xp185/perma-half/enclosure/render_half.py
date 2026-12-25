"""Preview PNGs for the half-size enclosure, rendered with three.js in headless Chromium.

    THREE_JS=/path/to/three.min.js python render_half.py <dir with the STLs>

Needs Node with Playwright (and its Chromium) and three.js r160's build/three.min.js
(`npm pack three@0.160.0`). Writes tray.png, lid.png and assembly.png.
The board, the keystone jack and the module are drawn as plain stand-in blocks.
"""
import json, os, subprocess, sys, tempfile
import numpy as np, trimesh

D = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
THREE = os.environ.get("THREE_JS", "three.min.js")


def load(name):
    return trimesh.load(os.path.join(D, name))


def blk(sx, sy, sz, x, y, z0):
    b = trimesh.creation.box((sx, sy, sz)); b.apply_translation((x, y, z0 + sz / 2)); return b


def obj(m, colour, opacity=1.0, edges=True, dz=0.0):
    m = m.copy(); m.merge_vertices()
    m.update_faces(m.area_faces > 1e-4)          # slivers give EdgesGeometry stray lines
    m.apply_translation((0, 0, dz))
    sharp = m.face_adjacency_edges[m.face_adjacency_angles > np.radians(28)]   # feature edges only
    return dict(v=np.round(m.vertices, 3).ravel().tolist(), f=m.faces.ravel().tolist(),
                c=colour, o=opacity, e=np.round(m.vertices[sharp], 3).ravel().tolist() if edges else None)


tray, lid = load("tray.stl"), load("lid.stl")
zt = tray.bounds[1][2]                                   # lid underside
# lid.stl is exported face down for printing: turn it face up and set its 2.5 mm plate on the tray
lid.apply_transform(trimesh.transformations.rotation_matrix(np.pi, (1, 0, 0)))
lid.apply_translation((0, 0, zt + 2.5 - lid.bounds[1][2]))
board = blk(81, 51, 1.6, 0, 0, 6.0)
parts = [blk(9, 4.5, 19.5, x, y, 7.6) for x in (3.82, 21.6) for y in (14.0, -14.0)]   # TO-220s, columns 17 / 24, rows J / A
esp = blk(25.6, 18, 15.5, -25.4, -1.27, 7.6)   # C6 Super Mini on its sockets
ks = blk(33, 14.6, 20.2, 77.7 - 16.5, 12.0, 6.0)        # jack inside the cage (15 wide inside)
usb = blk(15, 12, 3.2, 69.0, -14.0, 7.4)
module = blk(66, 36, 19.3, (tray.bounds[0][0] + tray.bounds[1][0]) / 2, 0, zt - 22)   # PCB 5.2 mm behind the face

GREY, BLUE, GREEN, DARK, AMBER, PCB = "#d4d7dd", "#7f9fd6", "#2f8a4c", "#2b2f36", "#e0b040", "#1d3557"
scenes = {
    "tray": dict(w=1500, h=560, views=[
        dict(objs=[obj(tray, GREY)], cam=[150, -150, 120], title="+X end: keystone cage and USB-C power"),
        dict(objs=[obj(tray, GREY)], cam=[-160, 120, 110], title="-X end: ESP32-C6 Super Mini USB-C"),
        dict(objs=[obj(tray, GREY), obj(board, GREEN, 0.95)], cam=[0, -70, 240], title="top: board on its posts and ledge"),
    ]),
    "assembly": dict(w=1500, h=620, views=[
        dict(objs=[obj(tray, GREY, 0.35, True), obj(board, GREEN), obj(esp, PCB)] +
                  [obj(p, DARK) for p in parts] + [obj(ks, AMBER), obj(usb, "#9aa3ad")],
             cam=[150, -170, 150], title="inside: board, U1, TO-220s, keystone jack, USB-C breakout"),
        dict(objs=[obj(tray, GREY), obj(board, GREEN), obj(lid, BLUE, 1.0, True, 35), obj(module, PCB, 1.0, True, 35)],
             cam=[160, -170, 140], title="lid lifted 35 mm, module under it"),
    ]),
    "lid": dict(w=1100, h=560, views=[
        dict(objs=[obj(lid, BLUE)], cam=[60, -110, 160], title="lid, top"),
        dict(objs=[obj(lid, BLUE)], cam=[60, -110, -140], title="lid, underside: posts, encoder pocket, button recesses"),
    ]),
}

JS = r"""
const S = __SCENE__;
const W = S.w / S.views.length, H = S.h;
document.body.style.margin = 0; document.body.style.background = '#ffffff';
for (const v of S.views) {
  const wrap = document.createElement('div'); wrap.style.cssText = `display:inline-block;position:relative;width:${W}px;height:${H}px`;
  const cap = document.createElement('div'); cap.textContent = v.title;
  cap.style.cssText = 'position:absolute;top:10px;width:100%;text-align:center;font:600 16px DejaVu Sans,sans-serif;color:#222';
  const r = new THREE.WebGLRenderer({antialias: true, preserveDrawingBuffer: true});
  r.setSize(W, H); r.setClearColor(0xffffff); wrap.appendChild(r.domElement); wrap.appendChild(cap); document.body.appendChild(wrap);
  const scene = new THREE.Scene();
  scene.add(new THREE.HemisphereLight(0xffffff, 0x8890a0, 1.6));
  const d1 = new THREE.DirectionalLight(0xffffff, 1.6); d1.position.set(0.5, -0.8, 1.2); scene.add(d1);
  const d2 = new THREE.DirectionalLight(0xffffff, 0.5); d2.position.set(-1, 0.6, -0.4); scene.add(d2);
  const box = new THREE.Box3();
  for (const o of v.objs) {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(o.v, 3)); g.setIndex(o.f);
    g.computeVertexNormals();
    const m = new THREE.MeshStandardMaterial({color: o.c, flatShading: true, roughness: 0.75, metalness: 0.0,
      transparent: o.o < 1, opacity: o.o, side: THREE.DoubleSide, depthWrite: o.o >= 1,
      polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1});
    const mesh = new THREE.Mesh(g, m); scene.add(mesh); box.expandByObject(mesh);
    const eg = new THREE.BufferGeometry();
    if (o.e) eg.setAttribute('position', new THREE.Float32BufferAttribute(o.e, 3));
    if (o.e) scene.add(new THREE.LineSegments(eg,
      new THREE.LineBasicMaterial({color: 0x30343c, transparent: true, opacity: o.o < 1 ? 0.35 : 0.8})));
  }
  const c = box.getCenter(new THREE.Vector3()), size = box.getSize(new THREE.Vector3()).length();
  const cam = new THREE.PerspectiveCamera(30, W / H, 1, 5000);
  const dir = new THREE.Vector3(...v.cam).normalize();
  cam.position.copy(c.clone().add(dir.multiplyScalar(size * 2.35)));
  cam.up.set(0, 0, 1); if (Math.abs(v.cam[0]) < 1e-6 && Math.abs(v.cam[1]) < 1e-6) cam.up.set(0, 1, 0);
  cam.lookAt(c); r.render(scene, cam);
}
window.DONE = true;
"""

NODE = r"""
const { chromium } = require('playwright');
(async () => {
  const [html, png, w, h] = process.argv.slice(2);
  const b = await chromium.launch({args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']});
  const p = await b.newPage({viewport: {width: +w, height: +h}, deviceScaleFactor: 1});
  await p.goto('file://' + html); await p.waitForFunction('window.DONE === true');
  await p.screenshot({path: png}); await b.close();
})();
"""

with tempfile.TemporaryDirectory() as tmp:
    nodejs = os.path.join(tmp, "shot.js"); open(nodejs, "w").write(NODE)
    three = open(THREE).read()
    for name, sc in scenes.items():
        html = os.path.join(tmp, f"{name}.html")
        open(html, "w").write(f"<!doctype html><meta charset=utf-8><body><script>{three}</script>"
                              f"<script>{JS.replace('__SCENE__', json.dumps(sc))}</script>")
        out = os.path.join(D, f"{name}.png")
        subprocess.run(["node", nodejs, html, out, str(sc["w"]), str(sc["h"])], check=True)
        print("wrote", out)
