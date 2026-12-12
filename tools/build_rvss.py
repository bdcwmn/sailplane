import re
src='/home/brianc/sailplane/sailplane.html'; dst='/home/brianc/sailplane/RVSS_sailplane.html'
s=open(src).read()
HB=open('h.b64').read(); LB=open('lc.b64').read()
def rep(old,new,count=1):
    global s
    n=s.count(old); assert n==count,(n,old[:80])
    s=s.replace(old,new)

# ---------- head / text ----------
rep('<title>Sailplane</title>','<title>Sailplane — RVSS</title>')
rep('with rolling hills, drifting cumulus clouds','over real terrain around the Rideau Valley Soaring School airfield at Kars, Ontario, and the Eardley Escarpment, with drifting cumulus clouds')
rep('sun-driven thermals marked by forming clouds','thermals that depend on the real land cover, marked by forming clouds')
rep('One key starts and stops a turn.','The arrow keys turn left and right.')
rep('<h1 id="splashTitle">Sailplane</h1>','<h1 id="splashTitle">Sailplane — RVSS</h1>')
rep("""      <p>You are on the upwind side of a ridge, wind from the west.</p>
      <p><b>Ridge lift:</b> fly along slopes that face into the wind.</p>
      <p><b>Thermals:</b> sun-facing slopes heat best; clouds mark them, then drift off.</p>""",
"""      <p>You release from tow at 2000 ft over the Rideau Valley Soaring School airfield near Kars, Ontario. The terrain and land cover are real; the wind is from the south-west.</p>
      <p><b>Thermals:</b> fields, villages and bare ground heat best, forest less, rivers and wetlands hardly at all. Clouds mark them, then drift off.</p>
      <p><b>Ridge:</b> the Eardley Escarpment, about 55 km north-north-west across the Ottawa River, faces the south-west wind.</p>""")
rep('<h2 id="helpTitle">Sailplane — how to fly</h2>','<h2 id="helpTitle">Sailplane at RVSS — how to fly</h2>')
rep('<tr><td>Map</td><td>North up. Yellow arrow is you; white dots are clouds.</td></tr>',
    '<tr><td>Map</td><td>North up, 76 × 80 km. Yellow arrow is you; white dots are clouds; the white bar is the RVSS runway.</td></tr>')
rep("""<p><b>Ridge lift.</b> The wind blows steadily from the west. Where it hits a slope it is pushed upward. Fly along the upwind face of ridges that lie across the wind.""",
"""<p><b>Where you are.</b> Real terrain and land cover around Kars, Ontario, south of Ottawa. The airfield is the Rideau Valley Soaring School strip (CPL3), runway 08/26, on the flat farmland west of the Rideau River. Land back on it for a proper landing; anywhere else is a landout.</p>
    <p><b>Ridge lift.</b> The wind blows steadily from the south-west. Where it hits a slope it is pushed upward. Around Kars the land is too flat for ridge lift; the real ridge is the Eardley Escarpment in Gatineau Park, about 50–55 km north-north-west, across the Ottawa River from Constance Bay and Lac Deschênes. Its face runs north-west to south-east, square to a south-west wind.""")
rep("""Slopes facing the sun and higher ground heat best; ground in a cloud's shadow heats poorly.""",
"""What the ground is made of matters most: ploughed fields, villages and bare ground heat best, grassland a little less, forest poorly, and rivers, lakes and wetlands hardly at all. Slopes facing the sun heat better; ground in a cloud's shadow heats poorly.""")
rep("""climb is weakest in each circle; straighten briefly toward the stronger side, then circle again. Climb until lift fades under cloudbase, then glide to the next cloud. The sun moves quickly, and thermals die away in the evening.</p>""","""climb is weakest in each circle; straighten briefly toward the stronger side, then circle again. Climb until lift fades under cloudbase, then glide to the next cloud. The sun moves quickly, and thermals die away in the evening.</p>
    <p class="src" style="font-size:12px;color:#8a96a6">Elevation: Mapzen/AWS Terrain Tiles (Canadian Digital Elevation Model, Natural Resources Canada). Land cover: © ESA WorldCover project 2021 / contains modified Copernicus Sentinel data (2021), CC BY 4.0.</p>""".replace('class="src"','class="src"'))
# move the attribution after the last paragraph instead
s=s.replace("""    <p class="src" style="font-size:12px;color:#8a96a6">""","""    <p hidden>""",1) if False else s

rep('<script>\n\'use strict\';','<script type="module">\n\'use strict\';')

# ---------- wind ----------
rep('const WIND_FROM_DEG = 265; ','const WIND_FROM_DEG = 210; ')

# ---------- terrain ----------
a=s.index('/* ---------------- terrain ---------------- */'); b=s.index('function hAt(x, z) {')
s=s[:a]+f"""/* ---------------- terrain: real data around RVSS ----------------
   Origin (0,0) = the RVSS / Kars-Rideau Valley Air Park strip, 45.1031 N 75.6282 W.
   Grid: 125 m spacing, x from -60 km to +16 km, z from -16 km to +64 km.
   Heights: whole metres, delta-coded along each row, gzipped, base64.
   Land cover: ESA WorldCover 2021 class codes (majority per cell), gzipped, base64. */
const HM_NX = 609, HM_NZ = 641, HM_S = 125, HM_OX = -60000, HM_OZ = -16000;
const HM_X1 = HM_OX + (HM_NX - 1) * HM_S, HM_Z1 = HM_OZ + (HM_NZ - 1) * HM_S;
const HEIGHT_DATA = '{HB}';
const LANDCOVER_DATA = '{LB}';
async function gunzip(b64) {{
  const bin = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
  const st = new Blob([bin]).stream().pipeThrough(new DecompressionStream('gzip'));
  return new Uint8Array(await new Response(st).arrayBuffer());
}}
const hm = new Float32Array(HM_NX * HM_NZ);
{{
  const raw = await gunzip(HEIGHT_DATA), dv = new DataView(raw.buffer);
  for (let j = 0; j < HM_NZ; j++) {{
    let v = 0;
    for (let i = 0; i < HM_NX; i++) {{ const o = j * HM_NX + i; v += dv.getInt16(o * 2, true); hm[o] = v; }}
  }}
}}
const lc = await gunzip(LANDCOVER_DATA);
// how well each kind of ground makes thermals (ESA WorldCover classes)
const LC_HEAT = {{ 10: 0.78, 20: 0.95, 30: 1.05, 40: 1.18, 50: 1.3, 60: 1.3, 70: 0.3, 80: 0.12, 90: 0.45, 95: 0.45, 100: 0.9 }};
const LC_COL = {{ 10: [50, 88, 46], 20: [108, 118, 68], 30: [122, 150, 76], 40: [150, 152, 86], 50: [146, 138, 130],
  60: [164, 154, 132], 70: [235, 240, 245], 80: [64, 96, 128], 90: [84, 112, 88], 95: [84, 112, 88], 100: [140, 140, 110] }};
// heating multiplier, smoothed over ~600 m: thermals come from patches of ground, not single fields
const heatGrid = new Float32Array(HM_NX * HM_NZ);
{{
  const tmp = new Float32Array(HM_NX * HM_NZ), R = 2;
  for (let k = 0; k < lc.length; k++) tmp[k] = LC_HEAT[lc[k]] ?? 1;
  for (let j = 0; j < HM_NZ; j++) for (let i = 0; i < HM_NX; i++) {{
    let sum = 0, n = 0;
    for (let b = -R; b <= R; b++) {{ const jj = j + b; if (jj < 0 || jj >= HM_NZ) continue;
      for (let a = -R; a <= R; a++) {{ const ii = i + a; if (ii < 0 || ii >= HM_NX) continue; sum += tmp[jj * HM_NX + ii]; n++; }} }}
    heatGrid[j * HM_NX + i] = sum / n;
  }}
}}
function cellIndex(x, z) {{
  const i = clamp(Math.round((x - HM_OX) / HM_S), 0, HM_NX - 1), j = clamp(Math.round((z - HM_OZ) / HM_S), 0, HM_NZ - 1);
  return j * HM_NX + i;
}}
const lcAt = (x, z) => lc[cellIndex(x, z)];
const heatMulAt = (x, z) => heatGrid[cellIndex(x, z)];

// the RVSS runway 08/26: 549 m x 30 m grass, about 068 deg true
const RWY = {{ x: 0, z: 0, len: 549, wid: 30, hdg: 68 * D2R }};
function onRunway(x, z, slack) {{
  const dx = x - RWY.x, dz = z - RWY.z;
  const along = dx * Math.sin(RWY.hdg) + dz * Math.cos(RWY.hdg), across = dx * Math.cos(RWY.hdg) - dz * Math.sin(RWY.hdg);
  return Math.abs(along) < RWY.len / 2 + slack && Math.abs(across) < RWY.wid / 2 + slack;
}}

"""+s[b:]
rep("""  let fx = (x - HM_O) / HM_S, fz = (z - HM_O) / HM_S;
  fx = clamp(fx, 0, HM_N - 1.0001); fz = clamp(fz, 0, HM_N - 1.0001);
  const i = fx | 0, j = fz | 0, tx = fx - i, tz = fz - j;
  const o = j * HM_N + i;
  const a = hm[o], b = hm[o + 1], c = hm[o + HM_N], d = hm[o + HM_N + 1];""",
"""  let fx = (x - HM_OX) / HM_S, fz = (z - HM_OZ) / HM_S;
  fx = clamp(fx, 0, HM_NX - 1.0001); fz = clamp(fz, 0, HM_NZ - 1.0001);
  const i = fx | 0, j = fz | 0, tx = fx - i, tz = fz - j;
  const o = j * HM_NX + i;
  const a = hm[o], b = hm[o + 1], c = hm[o + HM_NX], d = hm[o + HM_NX + 1];""")

# ---------- heating uses land cover ----------
rep("""  h *= 1 + hAt(x, z) / 900;
  if (inCloudShadow(x, z)) h *= 0.35;""","""  h *= 1 + hAt(x, z) / 900;
  h *= heatMulAt(x, z);                 // land cover: fields and towns heat well, forest less, water hardly
  if (inCloudShadow(x, z)) h *= 0.35;""")

# ---------- glider start: released from tow over the field ----------
rep("const START = { x: 1900, z: -2500, hdg: 0 };","const START = { x: -400, z: -300, hdg: 330 * D2R };   // just south-west of the field, heading toward the escarpment")
rep("  g.y = Math.max(760, hAt(g.x, g.z) + 450);","  g.y = hAt(g.x, g.z) + 610;   // released from aerotow at 2000 ft above the field")
rep("""  if (g.y <= gh) { g.y = gh; state = 'landed'; turning = false; }""",
"""  if (g.y <= gh) {
    g.y = gh; state = 'landed'; turning = false;
    landedWhere = onRunway(g.x, g.z, 25) ? 'rvss' : lcAt(g.x, g.z) === 80 ? 'water' : 'out';
  }""")
rep("let flightTime = 0, maxAlt = 0;","let flightTime = 0, maxAlt = 0, landedWhere = 'out';")

# ---------- colours ----------
rep("""function groundColor(h) {
  const t = clamp(h / 550, 0, 1);
  return t < 0.5 ? mixc([84, 128, 60], [112, 132, 70], t * 2) : mixc([112, 132, 70], [140, 128, 100], (t - 0.5) * 2);
}
function hash2(x, z) { const h = Math.sin(x * 0.10353 + z * 0.0627) * 43758.5453; return h - Math.floor(h); }""",
"""function hash2(x, z) { const h = Math.sin(x * 0.10353 + z * 0.0627) * 43758.5453; return h - Math.floor(h); }
// colour from land cover; farmland gets a patchwork of crops, hay and bare soil
function groundColor(x, z) {
  const k = lcAt(x, z), c = LC_COL[k] || LC_COL[30];
  if (k === 40) {
    const r = hash2(Math.floor(x / 375), Math.floor(z / 250));
    return r < 0.3 ? mixc(c, [168, 138, 96], 0.55) : r < 0.6 ? mixc(c, [110, 150, 70], 0.5) : c;
  }
  return c;
}""")
rep("""    const c = groundColor(h), o = (py * MAP_PX + px) * 4;""","""    const c = groundColor(x, z), o = (py * MAP_W + px) * 4;""")
rep("""    let col = groundColor(hAvg);""","""    let col = groundColor(x0 + s / 2, z0 + s / 2);""")
rep("""    lit *= 0.95 + 0.1 * hash2(Math.round(x0 / 125), Math.round(z0 / 125));""","""    if (lcAt(x0 + s / 2, z0 + s / 2) !== 80) lit *= 0.95 + 0.1 * hash2(Math.round(x0 / 125), Math.round(z0 / 125));""")

# ---------- map ----------
rep("""const MAP_PX = 240;
const mapCv = document.createElement('canvas');
mapCv.width = mapCv.height = MAP_PX;""","""const MAP_PX = 240, MAP_W = Math.round(MAP_PX * (HM_X1 - HM_OX) / (HM_Z1 - HM_OZ));   // map canvas: height x width
const mapCv = document.createElement('canvas');
mapCv.width = MAP_W; mapCv.height = MAP_PX;""")
rep("""  const m = mapCv.getContext('2d'), img = m.createImageData(MAP_PX, MAP_PX);
  for (let py = 0; py < MAP_PX; py++) for (let px = 0; px < MAP_PX; px++) {
    const x = -20000 + (px + 0.5) / MAP_PX * 40000, z = 20000 - (py + 0.5) / MAP_PX * 40000;""",
"""  const m = mapCv.getContext('2d'), img = m.createImageData(MAP_W, MAP_PX);
  for (let py = 0; py < MAP_PX; py++) for (let px = 0; px < MAP_W; px++) {
    const x = HM_OX + (px + 0.5) / MAP_W * (HM_X1 - HM_OX), z = HM_Z1 - (py + 0.5) / MAP_PX * (HM_Z1 - HM_OZ);""")
rep("""  const MS = Math.min(240, W * 0.24), x0 = W - MS - 12, y0 = 12;
  const M = (x, z) => [x0 + (x + 20000) / 40000 * MS, y0 + (20000 - z) / 40000 * MS];
  const k = MS / 40000;
  ctx.globalAlpha = 0.9; ctx.drawImage(mapCv, x0, y0, MS, MS); ctx.globalAlpha = 1;
  ctx.save(); ctx.beginPath(); ctx.rect(x0, y0, MS, MS); ctx.clip();""",
"""  const MS = Math.min(240, W * 0.24), MW = MS * MAP_W / MAP_PX, x0 = W - MW - 12, y0 = 12;
  const k = MS / (HM_Z1 - HM_OZ);
  const M = (x, z) => [x0 + (x - HM_OX) * k, y0 + (HM_Z1 - z) * k];
  ctx.globalAlpha = 0.9; ctx.drawImage(mapCv, x0, y0, MW, MS); ctx.globalAlpha = 1;
  ctx.save(); ctx.beginPath(); ctx.rect(x0, y0, MW, MS); ctx.clip();
  {   // RVSS runway, drawn larger than scale so it shows
    const p = M(RWY.x, RWY.z), ux = Math.sin(RWY.hdg) * 5, uy = -Math.cos(RWY.hdg) * 5;
    ctx.strokeStyle = '#fff'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(p[0] - ux, p[1] - uy); ctx.lineTo(p[0] + ux, p[1] + uy); ctx.stroke();
    ctx.font = '600 10px system-ui,sans-serif'; ctx.fillStyle = '#fff'; ctx.textAlign = 'left'; ctx.fillText('RVSS', p[0] + 7, p[1] + 12);
  }""")
rep("""  ctx.strokeStyle = 'rgba(255,255,255,0.6)'; ctx.strokeRect(x0, y0, MS, MS);""","""  ctx.strokeStyle = 'rgba(255,255,255,0.6)'; ctx.strokeRect(x0, y0, MW, MS);""")
rep("""  ctx.fillText('N', x0 + MS - 12, y0 + 14);""","""  ctx.fillText('N', x0 + MW - 12, y0 + 14);""")

# ---------- runway in the 3D view ----------
rep("""  // clouds
  for (const c of clouds) {
    if (c.r < 20) continue;""","""  // the RVSS runway: a mown strip, drawn just after the ground under it
  {
    const sa = Math.sin(RWY.hdg), ca = Math.cos(RWY.hdg), L = RWY.len / 2, Wd = RWY.wid / 2, pts = [];
    let ok = true;
    for (const [u, v] of [[-L, -Wd], [L, -Wd], [L, Wd], [-L, Wd]]) {
      const x = RWY.x + u * sa + v * ca, z = RWY.z + u * ca - v * sa, q = cam(x, hAt(x, z) + 0.3, z);
      if (q[2] < NEAR) { ok = false; break; }
      pts.push(f * q[0] / q[2], -f * q[1] / q[2]);
    }
    const dx = RWY.x - ex, dz = RWY.z - ez, dist = Math.hypot(dx, dz);
    if (ok && dist < RANGE) {
      const lit = (0.38 + 0.75 * sunLit) * (0.3 + 0.7 * dayF);
      const col = mixc([150 * lit, 185 * lit, 105 * lit], sc.fog, 1 - Math.exp(-dist / 8000));
      items.push({ d: Math.hypot(dist, hAt(RWY.x, RWY.z) - ey) - 400, t: 0, p: pts, c: rgb(col) });
    }
  }

  // clouds
  for (const c of clouds) {
    if (c.r < 20) continue;""")

# ---------- landed message ----------
rep("""    centerPanel('Landed out', [""","""    centerPanel(landedWhere === 'rvss' ? 'Landed at RVSS' : landedWhere === 'water' ? 'Landed in the water' : 'Landed out', [""")
open(dst,'w').write(s)
print('ok', len(s))
