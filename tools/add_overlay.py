"""Add the vector overlay (Rideau, St. Lawrence and Ottawa rivers, RVSS airfield outline) to
RVSS_sailplane.html, and start the flight 4 km south-south-east of the field, heading for it.

Run after build_rvss.py:  python3 tools/add_overlay.py
Reads tools/overlay.json (OpenStreetMap data already converted to local metres).
Patches by exact text, like build_rvss.py; each replacement must match exactly once.
"""
import json, os

here = os.path.dirname(os.path.abspath(__file__))
dst = os.path.join(here, '..', 'RVSS_sailplane.html')
s = open(dst).read()
ov = json.load(open(os.path.join(here, 'overlay.json')))
assert 'OVL_DATA' not in s, 'overlay already added'


def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, (n, old[:80])
    s = s.replace(old, new)


data = json.dumps({'rivers': ov['rivers'], 'airfield': ov['airfield']}, separators=(',', ':'))

# ---------- overlay data and geometry ----------
rep("""  return Math.abs(along) < RWY.len / 2 + slack && Math.abs(across) < RWY.wid / 2 + slack;
}
""", """  return Math.abs(along) < RWY.len / 2 + slack && Math.abs(across) < RWY.wid / 2 + slack;
}

/* ---------------- vector overlay: rivers and the airfield ----------------
   From OpenStreetMap (© OpenStreetMap contributors, ODbL), in local metres [x, z].
   The St. Lawrence lies 20-30 km south of the terrain grid, so it is drawn beyond the terrain. */
const OVL_DATA = """ + data + """;
const OVL_RIVER_COL = [70, 205, 255], OVL_FIELD_COL = [255, 214, 64];
// real width (m) sets the line width up close; lo/hi clamp it in pixels
const OVL_RIVERS = { 'Rideau River': { w: 90, lo: 2, hi: 7 }, 'Ottawa River': { w: 700, lo: 2, hi: 5 }, 'St. Lawrence River': { w: 1200, lo: 2, hi: 5 } };
let showOverlay = true, ovlFrame = 0;
const inGrid = (x, z) => x >= HM_OX && x <= HM_X1 && z >= HM_OZ && z <= HM_Z1;
const ovlH = (x, z) => inGrid(x, z) ? hAt(x, z) + 2 : 74;   // off the grid: St. Lawrence water level
// lines are cut into pieces of at most 125 m so they follow the ground and sort with the terrain cells
const ovlPieces = [], ovlBuckets = new Map();
const ovlKey = (x, z) => (Math.floor(x / 1000) + 1000) * 4000 + Math.floor(z / 1000) + 1000;
function addOvlLine(pts, style) {
  for (let i = 0; i + 1 < pts.length; i++) {
    const [ax, az] = pts[i], [bx, bz] = pts[i + 1];
    const n = Math.max(1, Math.ceil(Math.hypot(bx - ax, bz - az) / 125));
    for (let k = 0; k < n; k++) {
      const x1 = ax + (bx - ax) * k / n, z1 = az + (bz - az) * k / n;
      const x2 = ax + (bx - ax) * (k + 1) / n, z2 = az + (bz - az) * (k + 1) / n;
      const p = { x1, z1, y1: ovlH(x1, z1), x2, z2, y2: ovlH(x2, z2), mx: (x1 + x2) / 2, mz: (z1 + z2) / 2, s: style, fr: -1 };
      ovlPieces.push(p);
      const key = ovlKey(p.mx, p.mz);
      if (!ovlBuckets.has(key)) ovlBuckets.set(key, []);
      ovlBuckets.get(key).push(p);
    }
  }
}
for (const [name, lines] of Object.entries(OVL_DATA.rivers)) {
  const st = { ...OVL_RIVERS[name], c: OVL_RIVER_COL, name };
  for (const l of lines) addOvlLine(l, st);
}
addOvlLine([...OVL_DATA.airfield, OVL_DATA.airfield[0]], { w: 8, lo: 1.5, hi: 4, c: OVL_FIELD_COL });
{   // runway outline
  const sa = Math.sin(RWY.hdg), ca = Math.cos(RWY.hdg), L = RWY.len / 2, Wd = RWY.wid / 2;
  const P = [[-L, -Wd], [L, -Wd], [L, Wd], [-L, Wd], [-L, -Wd]].map(([u, v]) => [RWY.x + u * sa + v * ca, RWY.z + u * ca - v * sa]);
  addOvlLine(P, { w: 4, lo: 1.5, hi: 3, c: [255, 255, 255] });
}
// for the map: where the St. Lawrence comes closest to the bottom edge
const STL_NEAR = (() => {
  let best = null;
  for (const l of OVL_DATA.rivers['St. Lawrence River'] || []) for (const [x, z] of l)
    if (x > HM_OX && x < HM_X1 && (!best || z > best[1])) best = [x, z];
  return best;
})();
""")

# ---------- start: 4 km south-south-east of the field, heading straight for it ----------
rep("const START = { x: -400, z: -300, hdg: 330 * D2R };   // just south-west of the field, heading toward the escarpment",
    "const START = { x: 1690, z: -3625, hdg: 335 * D2R };   // 4 km south-south-east of the field, heading straight for it (and on toward the escarpment)")
rep("  g.y = hAt(g.x, g.z) + 610;   // released from aerotow at 2000 ft above the field",
    "  g.y = hAt(RWY.x, RWY.z) + 610;   // released from aerotow at 2000 ft above the field")

# ---------- 3D view: overlay pieces sort right after the terrain cell they lie in ----------
rep("""    const dy = hAvg - ey;
    items.push({ d: Math.sqrt(dist * dist + dy * dy), t: 0, p: pts, c: rgb(col) });
  }""", """    const dy = hAvg - ey, dd = Math.sqrt(dist * dist + dy * dy);
    items.push({ d: dd, t: 0, p: pts, c: rgb(col) });
    if (showOverlay) {
      const bucket = ovlBuckets.get(ovlKey(x0 + 1, z0 + 1));
      if (bucket) for (const op of bucket)
        if (op.mx >= x0 && op.mx < x0 + s && op.mz >= z0 && op.mz < z0 + s) { op.fr = ovlFrame; addOvlPiece(op, dd - 0.01, 0.92); }
    }
  }
  function addOvlPiece(op, d, a) {
    let q1 = cam(op.x1, op.y1, op.z1), q2 = cam(op.x2, op.y2, op.z2);
    if (q1[2] < NEAR && q2[2] < NEAR) return;
    if (q1[2] < NEAR || q2[2] < NEAR) {
      const t = (NEAR - q1[2]) / (q2[2] - q1[2]);
      const qc = [q1[0] + t * (q2[0] - q1[0]), q1[1] + t * (q2[1] - q1[1]), NEAR];
      if (q1[2] < NEAR) q1 = qc; else q2 = qc;
    }
    const zm = (q1[2] + q2[2]) / 2, st = op.s;
    const w = clamp(f * st.w / zm, st.lo, st.hi);
    items.push({ d, t: 3, p: [f * q1[0] / q1[2], -f * q1[1] / q1[2], f * q2[0] / q2[2], -f * q2[1] / q2[2]], w,
      c: `rgba(${st.c[0]},${st.c[1]},${st.c[2]},${a})` });
  }""")
rep("""    addCell(x0, z0, s, dist);
  }""", """    addCell(x0, z0, s, dist);
  }
  ovlFrame++;""")
rep("""      visit(i * B, j * B, B);
""", """      visit(i * B, j * B, B);
  // overlay beyond the drawn terrain (the far rivers): over the haze, fading with distance
  if (showOverlay) for (const op of ovlPieces) {
    if (op.fr === ovlFrame) continue;
    const dist = Math.hypot(op.mx - ex, op.mz - ez);
    if (dist < RANGE - 1500 || dist > 90000) continue;
    addOvlPiece(op, Math.hypot(dist, op.y1 - ey), clamp(0.85 - (dist - RANGE) / 60000, 0.3, 0.85));
  }
""")
rep("""    } else {
      ctx.strokeStyle = it.s > 4.5""", """    } else if (it.t === 3) {
      const p = it.p;
      ctx.strokeStyle = it.c; ctx.lineWidth = it.w; ctx.lineCap = 'round';
      ctx.beginPath(); ctx.moveTo(p[0], p[1]); ctx.lineTo(p[2], p[3]); ctx.stroke();
      ctx.lineWidth = 1; ctx.lineCap = 'butt';
    } else {
      ctx.strokeStyle = it.s > 4.5""")

# labels: the field, and each river where it is nearest ahead; drawn upright on top of the view
rep("""  ctx.restore();

  if (insideCloud(g.x, g.z, g.y))""", """  if (showOverlay) {
    const tag = (wx, wy, wz, text, col, stem) => {
      const q = cam(wx, wy, wz);
      if (q[2] < 50) return;
      const X = f * q[0] / q[2], Y = -f * q[1] / q[2];
      ctx.save(); ctx.translate(X, Y); ctx.rotate(g.bank);
      ctx.font = '600 13px system-ui,sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'bottom';
      ctx.lineWidth = 3; ctx.strokeStyle = 'rgba(0,0,0,0.55)'; ctx.fillStyle = col;
      if (stem) {
        ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(0, -stem); ctx.stroke();
        ctx.lineWidth = 1.5; ctx.strokeStyle = col; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(0, -stem); ctx.stroke();
        ctx.lineWidth = 3; ctx.strokeStyle = 'rgba(0,0,0,0.55)';
      }
      ctx.strokeText(text, 0, -stem - 3); ctx.fillText(text, 0, -stem - 3);
      ctx.restore();
    };
    const fd = Math.hypot(RWY.x - ex, RWY.z - ez);
    if (fd > 250) tag(RWY.x, hAt(RWY.x, RWY.z), RWY.z, `RVSS  ${(fd / 1000).toFixed(1)} km`, 'rgb(255,214,64)', 26);
    const best = {};
    for (const op of ovlPieces) {
      const nm = op.s.name; if (!nm) continue;
      const q = cam(op.mx, op.y1, op.mz);
      if (q[2] < 800 || Math.abs(q[0]) > q[2] * 0.6 || Math.abs(q[1]) > q[2] * 0.6) continue;
      if (!best[nm] || q[2] < best[nm][0]) best[nm] = [q[2], op];
    }
    for (const nm in best) {
      const op = best[nm][1];
      tag(op.mx, op.y1, op.mz, nm, 'rgb(150,225,255)', 0);
    }
  }
  ctx.restore();

  if (insideCloud(g.x, g.z, g.y))""")

# ---------- map ----------
rep("""  {   // RVSS runway, drawn larger than scale so it shows""", """  if (showOverlay) {   // rivers and the airfield outline
    ctx.lineJoin = 'round';
    ctx.strokeStyle = 'rgb(70,205,255)'; ctx.lineWidth = 1.6;
    for (const lines of Object.values(OVL_DATA.rivers)) for (const l of lines) {
      ctx.beginPath();
      l.forEach(([x, z], i) => { const p = M(x, z); if (i) ctx.lineTo(p[0], p[1]); else ctx.moveTo(p[0], p[1]); });
      ctx.stroke();
    }
    if (STL_NEAR) {   // the St. Lawrence is south of the map
      const p = M(STL_NEAR[0], HM_OZ), km = Math.round((HM_OZ - STL_NEAR[1]) / 1000);
      ctx.font = '600 10px system-ui,sans-serif'; ctx.fillStyle = 'rgb(150,225,255)'; ctx.textAlign = 'center';
      const tx = clamp(p[0], x0 + 62, x0 + MW - 62), txt = `St. Lawrence ${km} km ↓`;
      ctx.lineWidth = 3; ctx.strokeStyle = 'rgba(0,0,0,0.6)'; ctx.strokeText(txt, tx, y0 + MS - 4); ctx.fillText(txt, tx, y0 + MS - 4);
    }
  }
  {   // RVSS runway, drawn larger than scale so it shows""")
rep("""          <tr><td>Map</td><td>North up, 76 × 80 km. Yellow arrow is you; white dots are clouds; the white bar is the RVSS runway.</td></tr>""",
    """          <tr><td>Map</td><td>North up, 76 × 80 km. Yellow arrow is you; white dots are clouds; the white bar is the RVSS runway; blue lines are the rivers.</td></tr>
          <tr><td>Overlay</td><td>Rivers in blue (Rideau, Ottawa, and the St. Lawrence far to the south), the airfield boundary in yellow and the runway in white, with labels. <kbd>V</kbd> turns it off.</td></tr>""")

# ---------- key and help ----------
rep("""  else if (l === 'm') showMap = !showMap;""", """  else if (l === 'm') showMap = !showMap;
  else if (l === 'v') showOverlay = !showOverlay;""")
rep("""          <tr><td><kbd>M</kbd></td><td>Map on / off</td></tr>""", """          <tr><td><kbd>M</kbd></td><td>Map on / off</td></tr>
          <tr><td><kbd>V</kbd></td><td>Vector overlay on / off: rivers, airfield outline and labels</td></tr>""")
rep("""      <p>You release from tow at 2000 ft over the Rideau Valley Soaring School airfield near Kars, Ontario.""",
    """      <p>You release from tow at 2000 ft, 4 km south-south-east of the Rideau Valley Soaring School airfield near Kars, Ontario, with the field straight ahead.""")
rep("""Land cover: © ESA WorldCover project 2021 / contains modified Copernicus Sentinel data (2021), CC BY 4.0.""",
    """Land cover: © ESA WorldCover project 2021 / contains modified Copernicus Sentinel data (2021), CC BY 4.0. Rivers and airfield outline: © OpenStreetMap contributors, ODbL.""")

open(dst, 'w').write(s)
print('ok', len(s))
