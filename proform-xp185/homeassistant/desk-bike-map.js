// Home Assistant card: a map of the next milestone's route with the part you
// have ridden highlighted. It draws on Home Assistant's own <ha-map>, so the tiles
// and theme are HA's (checked on 2026.12; <ha-map> is internal and may change).
//
//   type: custom:desk-bike-map
//   entity: sensor.desk_bike_total_distance   # its `km` attribute is used
//
// Lifetime distance is laid along the route from its start, so at the unlock
// distance the marker is at the finish. The routes are a handful of waypoints
// joined by straight lines: right in shape, not turn by turn.
// Keep names and distances in step with the milestone table in desk-bike.yaml.
const ROUTES = [
  [21.6, "Length of Manhattan", "The Battery", "Inwood", [[40.703,-74.016],[40.7127,-74.0094],[40.7359,-73.9906],[40.758,-73.9855],[40.7681,-73.9819],[40.7937,-73.9723],[40.8075,-73.964],[40.8266,-73.9502],[40.8408,-73.9393],[40.865,-73.927],[40.8737,-73.911]]],
  [33.3, "English Channel", "Dover", "Cap Gris-Nez", [[51.115,1.325],[50.871,1.584]]],
  [38.4, "Pontchartrain Causeway", "Metairie", "Mandeville", [[30.02,-90.154],[30.365,-90.094]]],
  [42.2, "A marathon", "Marathon", "Athens", [[38.154,23.963],[38.118,23.968],[38.086,23.976],[38.019,23.996],[38.001,23.929],[38,23.881],[38.012,23.822],[37.9683,23.7411]]],
  [82, "Panama Canal", "Atlantic", "Pacific", [[9.38,-79.918],[9.273,-79.92],[9.18,-79.85],[9.13,-79.77],[9.117,-79.695],[9.05,-79.645],[9.017,-79.613],[8.996,-79.591],[8.943,-79.565],[8.89,-79.52]]],
  [117.5, "Hadrian's Wall", "Wallsend", "Bowness-on-Solway", [[54.988,-1.532],[54.969,-1.613],[54.996,-1.793],[55.03,-2.127],[55.013,-2.331],[54.99,-2.603],[54.899,-2.934],[54.952,-3.214]]],
  [160.9, "A century ride", "New York", "Philadelphia", [[40.7128,-74.006],[40.7357,-74.1724],[40.4862,-74.4518],[40.2171,-74.7429],[39.9526,-75.1652]]],
  [386, "Katy Trail", "Machens", "Clinton", [[38.902,-90.329],[38.781,-90.481],[38.628,-91.057],[38.73,-91.443],[38.59,-92.17],[38.979,-92.564],[38.974,-92.743],[38.704,-93.228],[38.369,-93.778]]],
  [446, "Grand Canyon", "Lees Ferry", "Grand Wash Cliffs", [[36.865,-111.588],[36.5,-111.86],[36.192,-111.8],[36.106,-112.095],[36.237,-112.35],[36.393,-112.629],[36.307,-112.762],[36.196,-113.084],[35.766,-113.372],[36.1,-113.935]]],
  [458, "Across Arkansas", "Fort Smith", "West Memphis", [[35.456,-94.43],[35.471,-93.467],[35.278,-93.134],[35.089,-92.442],[34.79,-92.26],[34.888,-91.194],[35.008,-90.79],[35.146,-90.185],[35.152,-90.064]]],
  [715, "Natchez Trace", "Natchez", "Nashville", [[31.56,-91.403],[31.96,-90.984],[32.399,-90.148],[33.058,-89.588],[34.258,-88.703],[34.839,-87.94],[35.522,-87.456],[36.035,-86.972]]],
  [1056, "Pacific Coast Highway", "Dana Point", "Leggett", [[33.467,-117.698],[33.77,-118.194],[34.01,-118.496],[34.198,-119.177],[34.421,-119.698],[35.283,-120.66],[36.27,-121.808],[36.6,-121.895],[36.974,-122.031],[37.775,-122.419],[38.333,-123.048],[39.308,-123.8],[39.865,-123.714]]],
  [1407, "Land's End to John o'Groats", "Land's End", "John o'Groats", [[50.066,-5.715],[50.718,-3.534],[51.455,-2.588],[52.707,-2.755],[53.763,-2.703],[54.893,-2.933],[55.864,-4.252],[56.82,-5.105],[57.478,-4.225],[58.637,-3.069]]],
  [3400, "A Tour de France", "Brest", "Paris", [[48.39,-4.486],[48.117,-1.678],[44.838,-0.579],[43.295,-0.371],[43.605,1.444],[43.611,3.877],[44.559,6.079],[45.092,6.07],[45.764,4.836],[48.573,7.752],[49.258,4.032],[48.87,2.308]]],
  [3537, "Appalachian Trail", "Springer Mountain", "Katahdin", [[34.627,-84.194],[35.563,-83.498],[36.634,-81.784],[37.37,-80.02],[39.325,-77.739],[40.15,-77.128],[40.979,-75.14],[41.313,-73.989],[42.638,-73.166],[43.605,-72.82],[43.702,-72.29],[44.271,-71.303],[45.233,-69.994],[45.904,-68.921]]],
  [3940, "Route 66", "Chicago", "Santa Monica", [[41.878,-87.63],[39.782,-89.65],[38.627,-90.199],[37.209,-93.292],[36.154,-95.993],[35.468,-97.516],[35.222,-101.831],[35.084,-106.65],[35.198,-111.651],[35.189,-114.053],[34.896,-117.017],[34.01,-118.496]]],
  [4490, "New York to LA", "New York", "Los Angeles", [[40.713,-74.006],[40.441,-79.996],[39.961,-82.999],[39.768,-86.158],[38.627,-90.199],[39.1,-94.579],[39.739,-104.99],[39.064,-108.551],[36.17,-115.14],[34.052,-118.244]]],
  [8850, "Great Wall (Ming)", "Hushan", "Jiayuguan", [[40.22,124.515],[40.009,119.754],[40.676,117.244],[40.354,116.02],[40.43,113.2],[39.44,111.5],[38.29,109.74],[38.487,106.23],[37.5,105.19],[37.93,102.64],[38.93,100.45],[39.801,98.216]]],
  [40075, "Around the Earth", "Start", "Finish", [[0,-179.9],[0,-90],[0,0],[0,90],[0,179.9]]],
];
const GREY = "#868e96", ORANGE = "#e8590c";
const FLAG = "M14.4,6L14,4H5V21H7V14H12.6L13,16H20V6H14.4Z";
const BIKE = "M5,20.5A3.5,3.5 0 0,1 1.5,17A3.5,3.5 0 0,1 5,13.5A3.5,3.5 0 0,1 8.5,17A3.5,3.5 0 0,1 5,20.5M5,12A5,5 0 0,0 0,17A5,5 0 0,0 5,22A5,5 0 0,0 10,17A5,5 0 0,0 5,12M14.8,10H19V8.2H15.8L13.86,4.93C13.57,4.43 13,4.1 12.4,4.1C11.93,4.1 11.5,4.29 11.2,4.6L7.5,8.29C7.19,8.6 7,9 7,9.5C7,10.13 7.33,10.66 7.85,10.97L11.2,13V18H13V11.5L10.75,9.85L13.07,7.5M19,20.5A3.5,3.5 0 0,1 15.5,17A3.5,3.5 0 0,1 19,13.5A3.5,3.5 0 0,1 22.5,17A3.5,3.5 0 0,1 19,20.5M19,12A5,5 0 0,0 14,17A5,5 0 0,0 19,22A5,5 0 0,0 24,17A5,5 0 0,0 19,12M16,4.8C17,4.8 17.8,4 17.8,3C17.8,2 17,1.2 16,1.2C15,1.2 14.2,2 14.2,3C14.2,4 15,4.8 16,4.8Z";

const badge = (icon, color) => {
  const e = document.createElement("div");
  e.style.cssText = `width:30px;height:30px;box-sizing:border-box;border-radius:50%;border:2px solid #fff;background:${color};box-shadow:0 1px 4px #0006;display:grid;place-items:center`;
  e.innerHTML = `<svg viewBox="0 0 24 24" width="18" height="18" fill="#fff"><path d="${icon}"/></svg>`;
  return e;
};

// <ha-map> is loaded on demand; making a map card pulls it in.
let ready;
const loadMap = () => ready ||= (async () => {
  (await window.loadCardHelpers()).createCardElement({ type: "map", entities: ["zone.home"] });
  await customElements.whenDefined("ha-map");
})();

const metres = ([a, b], [c, d]) => {
  const r = Math.PI / 180, s = (x) => Math.sin((x * r) / 2) ** 2;
  return 12742000 * Math.asin(Math.sqrt(s(c - a) + Math.cos(a * r) * Math.cos(c * r) * s(d - b)));
};

class DeskBikeMap extends HTMLElement {
  setConfig(c) {
    if (!c.entity) throw new Error("entity is required");
    this._c = c;
  }
  getCardSize() { return 8; }
  getGridOptions() { return { columns: 12, rows: 8, min_rows: 5 }; }

  set hass(h) {
    this._miles = h.config.unit_system.length === "mi";
    const km = Number(h.states[this._c.entity]?.attributes.km);
    if (!Number.isFinite(km) || km === this._km) return;
    this._km = km;
    this._draw();
  }

  connectedCallback() { if (this._km !== undefined) this._draw(); }

  async _draw() {
    await loadMap();
    if (!this.isConnected) return;
    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" }).innerHTML = `
        <style>
          :host { display: block; height: 100% }
          ha-card { display: flex; flex-direction: column; overflow: hidden; height: 100%; min-height: 380px }
          .head { padding: 12px 16px 10px }
          .row { display: flex; justify-content: space-between; gap: 12px; align-items: baseline }
          .name { font-size: 1.25em; font-weight: 500 }
          .sub { color: var(--secondary-text-color) }
          .bar { height: 6px; border-radius: 3px; background: var(--divider-color); margin-top: 8px; overflow: hidden }
          .fill { height: 100%; background: ${ORANGE} }
          ha-map { flex: 1; min-height: 280px; height: auto; z-index: 0 }
        </style>
        <ha-card><div class="head">
          <div class="row"><span class="name"></span><span class="pct"></span></div>
          <div class="row sub"><span class="done"></span><span class="left"></span></div>
          <div class="row sub"><span class="ends"></span></div>
          <div class="bar"><div class="fill"></div></div>
        </div></ha-card>`;
      this._map = document.createElement("ha-map");
      this._map.zoom = 16;
      this._you = badge(BIKE, ORANGE);
      this._end = badge(FLAG, "#2f9e44");
      this.shadowRoot.querySelector("ha-card").append(this._map);
    }
    const set = (q, t) => { this.shadowRoot.querySelector(q).textContent = t; };
    const [goal, name, from, to, pts] = ROUTES.find((r) => this._km < r[0]) ?? ROUTES.at(-1);
    const f = Math.min(this._km / goal, 1);
    const dist = (km) => this._miles ? `${(km / 1.609344).toFixed(1)} mi` : `${km.toFixed(1)} km`;
    set(".name", name);
    set(".pct", `${(100 * f).toFixed(0)}%`);
    set(".done", `${dist(this._km)} of ${dist(goal)}`);
    set(".left", `${dist(Math.max(goal - this._km, 0))} to go`);
    set(".ends", `${from} → ${to}`);
    this.shadowRoot.querySelector(".fill").style.width = `${100 * f}%`;

    // Where the ridden share of the route's length ends.
    const seg = pts.slice(1).map((p, i) => metres(pts[i], p));
    let left = f * seg.reduce((a, b) => a + b, 0), i = 0;
    while (i < seg.length - 1 && left > seg[i]) left -= seg[i++];
    const t = Math.min(left / seg[i], 1), a = pts[i], b = pts[i + 1];
    const you = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];

    const path = (p, color) => ({ color, points: p.map((point) => ({ point, tooltip: name })) });
    this._map.paths = [path([you, ...pts.slice(i + 1)], GREY), path([...pts.slice(0, i + 1), you], ORANGE)];
    this._map.editableLocations = [
      { id: "finish", location: pts.at(-1), title: to, element: this._end, elementSize: [30, 30] },
      { id: "you", location: you, title: "You", element: this._you, elementSize: [30, 30] },
    ];
    if (this._name !== name) {
      this._name = name;
      await this._map.updateComplete;
      // Past half the globe the map would fit the short way round: show the world.
      const wide = Math.abs(pts.at(-1)[1] - pts[0][1]) > 180;
      this._map.fitBounds(wide ? [[-55, -88], [55, 88]] : pts, { zoom: 16, pad: 0.1 });
    }
  }
}
customElements.define("desk-bike-map", DeskBikeMap);
(window.customCards ||= []).push({ type: "desk-bike-map", name: "Desk Bike Map", description: "Progress along the next milestone's route" });
