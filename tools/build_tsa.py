"""Make TSA_sailplane.html (Taipei Songshan) from RVSS_sailplane.html.

    python3 tools/build_tsa.py DATA_DIR

DATA_DIR holds h.b64 and lc.b64 written by tools/tsa_data.py; the overlay comes from
tools/tsa_overlay.json. Everything else (renderer, units, overlay code, gauge pod) is taken
from RVSS_sailplane.html, so rebuild this after changing that page. Patches by exact text;
each replacement must match exactly once.
"""
import json, os, re, sys

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.join(here, '..')
s = open(os.path.join(root, 'RVSS_sailplane.html')).read()
HB = open(os.path.join(sys.argv[1], 'h.b64')).read().strip()
LB = open(os.path.join(sys.argv[1], 'lc.b64')).read().strip()
ov = json.load(open(os.path.join(here, 'tsa_overlay.json')))


def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, (n, old[:90])
    s = s.replace(old, new)


def rep_re(pat, new):
    global s
    s, n = re.subn(pat, lambda m: new, s)
    assert n == 1, (n, pat)


# ---------- data ----------
rep_re(r"const HEIGHT_DATA = '[^']*';", f"const HEIGHT_DATA = '{HB}';")
rep_re(r"const LANDCOVER_DATA = '[^']*';", f"const LANDCOVER_DATA = '{LB}';")
rep("const HM_NX = 609, HM_NZ = 641, HM_S = 125, HM_OX = -60000, HM_OZ = -16000;",
    "const HM_NX = 641, HM_NZ = 545, HM_S = 125, HM_OX = -40000, HM_OZ = -42000;")
rep("""/* ---------------- terrain: real data around RVSS ----------------
   Origin (0,0) = the RVSS / Kars-Rideau Valley Air Park strip, 45.1031 N 75.6282 W.
   Grid: 125 m spacing, x from -60 km to +16 km, z from -16 km to +64 km.""",
    """/* ---------------- terrain: real data around Taipei Songshan ----------------
   Origin (0,0) = the middle of Songshan (RCSS / TSA) runway 10/28, 25.0696 N 121.5525 E.
   Grid: 125 m spacing, x from -40 km to +40 km, z from -42 km to +26 km. The sea is height 0.""")
rep_re(r'const OVL_DATA = \{.*?\};\n', 'const OVL_DATA = ' + json.dumps({'rivers': ov['rivers'], 'airfield': ov['airfield']}, separators=(',', ':')) + ';\n')
rep("""   The St. Lawrence lies 20-30 km south of the terrain grid, so it is drawn beyond the terrain. */""",
    """   Rivers of the Taipei basin: the Tamsui and its branches, the Keelung, Xindian, Dahan and Jingmei. */""")
rep("const OVL_RIVERS = { 'Rideau River': { w: 90, lo: 2, hi: 7 }, 'Ottawa River': { w: 700, lo: 2, hi: 5 }, 'St. Lawrence River': { w: 1200, lo: 2, hi: 5 } };",
    "const OVL_RIVERS = { 'Tamsui River': { w: 400, lo: 2, hi: 7 }, 'Keelung River': { w: 120, lo: 2, hi: 6 }, 'Xindian River': { w: 200, lo: 2, hi: 6 },\n"
    "  'Dahan River': { w: 200, lo: 2, hi: 6 }, 'Jingmei River': { w: 50, lo: 1.5, hi: 5 } };")
rep("const ovlH = (x, z) => inGrid(x, z) ? hAt(x, z) + 2 : 74;   // off the grid: St. Lawrence water level",
    "const ovlH = (x, z) => inGrid(x, z) ? hAt(x, z) + 2 : 2;    // off the grid: sea level")
rep("""// for the map: where the St. Lawrence comes closest to the bottom edge
const STL_NEAR = (() => {
  let best = null;
  for (const l of OVL_DATA.rivers['St. Lawrence River'] || []) for (const [x, z] of l)
    if (x > HM_OX && x < HM_X1 && (!best || z > best[1])) best = [x, z];
  return best;
})();
""", "")
rep("""    if (STL_NEAR) {   // the St. Lawrence is south of the map
      const p = M(STL_NEAR[0], HM_OZ), dS = HM_OZ - STL_NEAR[1];
      ctx.font = '600 10px system-ui,sans-serif'; ctx.fillStyle = 'rgb(150,225,255)'; ctx.textAlign = 'center';
      const tx = clamp(p[0], x0 + 62, x0 + MW - 62), txt = `St. Lawrence ${imperial ? Math.round(dS / 1852) + ' nm' : Math.round(dS / 1000) + ' km'} ↓`;
      ctx.lineWidth = 3; ctx.strokeStyle = 'rgba(0,0,0,0.6)'; ctx.strokeText(txt, tx, y0 + MS - 4); ctx.fillText(txt, tx, y0 + MS - 4);
    }
""", "")

# ---------- runway, wind, sun, start ----------
rep("""// the RVSS runway 08/26: 549 m x 30 m grass, about 068 deg true
const RWY = { x: 0, z: 0, len: 549, wid: 30, hdg: 68 * D2R };""",
    """// Songshan runway 10/28: 2605 m x 60 m asphalt, 092 deg true (from OpenStreetMap)
const RWY = { x: 0, z: 0, len: 2605, wid: 60, hdg: 92.2 * D2R };""")
rep("const WIND_FROM_DEG = 210; ", "const WIND_FROM_DEG = 225; ")
rep("const LAT = 45 * D2R, DEC = 15 * D2R;", "const LAT = 25 * D2R, DEC = 15 * D2R;")
rep("const START = { x: 1690, z: -3625, hdg: 335 * D2R };   // 4 km south-south-east of the field, heading straight for it (and on toward the escarpment)",
    "const START = { x: 695, z: -3940, hdg: 350 * D2R };   // 4 km south of the airport, heading straight for it (and on toward Yangmingshan)")
# a long asphalt runway: grey, and cut into 125 m pieces so each sorts with the ground beside it
rep("""  // the RVSS runway: a mown strip, drawn just after the ground under it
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
  }""", """  // the Songshan runway: asphalt, in 125 m pieces each drawn just after the ground under it
  {
    const sa = Math.sin(RWY.hdg), ca = Math.cos(RWY.hdg), Wd = RWY.wid / 2, n = Math.ceil(RWY.len / 125), seg = RWY.len / n;
    const lit = (0.38 + 0.75 * sunLit) * (0.3 + 0.7 * dayF);
    for (let k = 0; k < n; k++) {
      const u0 = -RWY.len / 2 + k * seg, u1 = u0 + seg, pts = [];
      let ok = true;
      for (const [u, v] of [[u0, -Wd], [u1, -Wd], [u1, Wd], [u0, Wd]]) {
        const x = RWY.x + u * sa + v * ca, z = RWY.z + u * ca - v * sa, q = cam(x, hAt(x, z) + 0.3, z);
        if (q[2] < NEAR) { ok = false; break; }
        pts.push(f * q[0] / q[2], -f * q[1] / q[2]);
      }
      const um = (u0 + u1) / 2, mx = RWY.x + um * sa, mz = RWY.z + um * ca, dist = Math.hypot(mx - ex, mz - ez);
      if (ok && dist < RANGE) {
        const col = mixc([118 * lit, 118 * lit, 114 * lit], sc.fog, 1 - Math.exp(-dist / 8000));
        items.push({ d: Math.hypot(dist, hAt(mx, mz) - ey) - 60, t: 0, p: pts, c: rgb(col) });
      }
    }
  }""")

# ---------- names ----------
rep("landedWhere = onRunway(g.x, g.z, 25) ? 'rvss'", "landedWhere = onRunway(g.x, g.z, 25) ? 'tsa'")
rep("landedWhere === 'rvss' ? 'Landed at RVSS'", "landedWhere === 'tsa' ? 'Landed at Songshan'")
rep("`RVSS  ${fmtDist(fd)}`", "`TSA  ${fmtDist(fd)}`")
rep("""  {   // RVSS runway, drawn larger than scale so it shows""", """  {   // the runway, drawn larger than scale so it shows""")
rep("ctx.fillText('RVSS', p[0] + 7, p[1] + 12);", "ctx.fillText('TSA', p[0] + 7, p[1] + 12);")

# ---------- text ----------
rep('<title>Sailplane — RVSS</title>', '<title>Sailplane — TSA</title>')
rep('over real terrain around the Rideau Valley Soaring School airfield at Kars, Ontario, and the Eardley Escarpment,',
    'over real terrain around Taipei Songshan Airport (TSA) in the Taipei basin, Yangmingshan and the surrounding mountains,')
rep('<h1 id="splashTitle">Sailplane — RVSS</h1>', '<h1 id="splashTitle">Sailplane — TSA</h1>')
rep("""      <p>You release from tow at 2000 ft, 4 km south-south-east of the Rideau Valley Soaring School airfield near Kars, Ontario, with the field straight ahead. The terrain and land cover are real; the wind is from the south-west.</p>
      <p><b>Thermals:</b> fields, villages and bare ground heat best, forest less, rivers and wetlands hardly at all. Clouds mark them, then drift off.</p>
      <p><b>Ridge:</b> the Eardley Escarpment, about 55 km north-north-west across the Ottawa River, faces the south-west wind.</p>""",
    """      <p>You release from tow at 2000 ft, 4 km south of Taipei Songshan Airport, with the runway straight ahead across the Keelung River. The terrain and land cover are real; the wind is from the south-west.</p>
      <p><b>Thermals:</b> the city and bare ground heat best, farmland next, the forested mountains less, rivers and the sea hardly at all. Clouds mark them, then drift off.</p>
      <p><b>Ridge:</b> Yangmingshan, the volcanic massif 10–15 km north of the airport, faces the south-west wind.</p>""")
rep('<h2 id="helpTitle">Sailplane at RVSS — how to fly</h2>', '<h2 id="helpTitle">Sailplane at Songshan — how to fly</h2>')
rep("North up, 76 × 80 km. Yellow arrow is you; white dots are clouds; the white bar is the RVSS runway; blue lines are the rivers.",
    "North up, 80 × 68 km. Yellow arrow is you; white dots are clouds; the white bar is the Songshan runway; blue lines are the rivers.")
rep("Rivers in blue (Rideau, Ottawa, and the St. Lawrence far to the south), the airfield boundary in yellow",
    "Rivers in blue (Tamsui, Keelung, Xindian, Dahan, Jingmei), the airport boundary in yellow")
rep_re(r'    <p><b>Where you are\.</b>.*?</p>\n    <p><b>Ridge lift\.</b>.*?</p>\n',
       """    <p><b>Where you are.</b> Real terrain and land cover around Taipei, Taiwan. The airport is Taipei Songshan (TSA / RCSS), runway 10/28, 2605 m, in the middle of the city on the south bank of the Keelung River. Land back on the runway for a proper landing; anywhere else is a landout, and the sea and rivers are water.</p>
    <p><b>Ridge lift.</b> The wind blows steadily from the south-west, like the summer monsoon. Where it hits a slope it is pushed upward. The basin floor is flat, so look to the mountains: Yangmingshan (Datun, Qixing, about 1100 m) rises 10–15 km north of the airport, its south-west slopes square to the wind, and the Linkou tableland and the ranges to the south-east give more. Lift is strongest when the wind meets the slope head-on and fades as you climb well above the hilltop. Avoid the downwind side, where the air sinks.</p>
""")
rep("What the ground is made of matters most: ploughed fields, villages and bare ground heat best, grassland a little less, forest poorly, and rivers, lakes and wetlands hardly at all.",
    "What the ground is made of matters most: the city, farmland and bare ground heat best, grassland a little less, forest poorly, and rivers, the sea and wetlands hardly at all.")
rep("Elevation: Mapzen/AWS Terrain Tiles (Canadian Digital Elevation Model, Natural Resources Canada).",
    "Elevation: Mapzen/AWS Terrain Tiles (SRTM and other public sources).")

assert 'RVSS' not in s and 'Rideau' not in s and 'Lawrence' not in s, [m.start() for m in re.finditer('RVSS|Rideau|Lawrence', s)][:5]
open(os.path.join(root, 'TSA_sailplane.html'), 'w').write(s)
print('ok', len(s))
