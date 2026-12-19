"""Make a site page (TSA_sailplane.html, YYJ_sailplane.html, ...) from RVSS_sailplane.html.

    python3 tools/build_site.py SITE DATA_DIR

DATA_DIR holds h.b64 and lc.b64 written by tools/site_data.py; rivers, the aerodrome outline
and the runways come from tools/<site>_overlay.json. Everything else (renderer, units,
overlay code, gauge pod) is taken from RVSS_sailplane.html, so rebuild the site pages after
changing that page. Patches by exact text; each replacement must match exactly once.
"""
import json, os, re, sys

SITES = {
    'tsa': dict(
        out='TSA_sailplane.html', code='TSA', where='Songshan',
        grid=(-40000, -42000, 641, 545), origin='the middle of Songshan (RCSS / TSA) runway 10/28, 25.0696 N 121.5525 E',
        wind=225, lat=25,
        start=(695, -3940, 350, '4 km south of the airport, heading straight for it (and on toward Yangmingshan)'),
        river_w={'Tamsui River': (400, 2, 7), 'Keelung River': (120, 2, 6), 'Xindian River': (200, 2, 6),
                 'Dahan River': (200, 2, 6), 'Jingmei River': (50, 1.5, 5)},
        river_note='Rivers of the Taipei basin: the Tamsui and its branches, the Keelung, Xindian, Dahan and Jingmei.',
        search='over real terrain around Taipei Songshan Airport (TSA) in the Taipei basin, Yangmingshan and the surrounding mountains,',
        splash="""      <p>You release from tow at 2000 ft, 4 km south of Taipei Songshan Airport, with the runway straight ahead across the Keelung River. The terrain and land cover are real; the wind is from the south-west.</p>
      <p><b>Thermals:</b> the city and bare ground heat best, farmland next, the forested mountains less, rivers and the sea hardly at all. Clouds mark them, then drift off.</p>
      <p><b>Ridge:</b> Yangmingshan, the volcanic massif 10–15 km north of the airport, faces the south-west wind.</p>""",
        map_size='80 × 68 km', rivers_list='Tamsui, Keelung, Xindian, Dahan, Jingmei',
        where_you_are="""    <p><b>Where you are.</b> Real terrain and land cover around Taipei, Taiwan. The airport is Taipei Songshan (TSA / RCSS), runway 10/28, 2605 m, in the middle of the city on the south bank of the Keelung River. Land back on the runway for a proper landing; anywhere else is a landout, and the sea and rivers are water.</p>
    <p><b>Ridge lift.</b> The wind blows steadily from the south-west, like the summer monsoon. Where it hits a slope it is pushed upward. The basin floor is flat, so look to the mountains: Yangmingshan (Datun, Qixing, about 1100 m) rises 10–15 km north of the airport, its south-west slopes square to the wind, and the Linkou tableland and the ranges to the south-east give more. Lift is strongest when the wind meets the slope head-on and fades as you climb well above the hilltop. Avoid the downwind side, where the air sinks.</p>
""",
        ground='the city, farmland and bare ground heat best, grassland a little less, forest poorly, and rivers, the sea and wetlands hardly at all.',
        elev_src='SRTM and other public sources'),
    'yyj': dict(
        out='YYJ_sailplane.html', code='YYJ', where='Victoria',
        grid=(-50000, -36000, 641, 545), origin='Victoria International Airport (YYJ / CYYJ), 48.6469 N 123.4258 W',
        wind=250, lat=48.6,
        start=(-1099, -3587, 16, '4 km south-south-west of the airport, heading straight for it'),
        river_w={'Cowichan River': (60, 2, 6), 'Chemainus River': (40, 1.5, 5), 'Goldstream River': (15, 1.5, 4),
                 'Sooke River': (30, 1.5, 5)},
        river_note='Rivers of southern Vancouver Island: the Cowichan, Chemainus, Goldstream and Sooke.',
        search='over real terrain around Victoria International Airport (YYJ) on the Saanich Peninsula, the Malahat and the Sooke Hills, Vancouver Island,',
        splash="""      <p>You release from tow at 2000 ft, 4 km south-south-west of Victoria International Airport on the Saanich Peninsula, with the field straight ahead. The terrain and land cover are real; the wind is from the west-south-west.</p>
      <p><b>Thermals:</b> towns, fields and bare ground heat best, the forested hills less, the sea, lakes and rivers hardly at all. Clouds mark them, then drift off.</p>
      <p><b>Ridge:</b> the Malahat ridge across Saanich Inlet and the Sooke Hills beyond, 10–30 km west, face the wind.</p>""",
        map_size='80 × 68 km', rivers_list='Cowichan, Chemainus, Goldstream, Sooke',
        where_you_are="""    <p><b>Where you are.</b> Real terrain and land cover around Victoria, British Columbia. The airport is Victoria International (YYJ / CYYJ) near Sidney on the Saanich Peninsula, with three runways: 09/27 (2133 m), 03/21 and 14/32. Saanich Inlet lies to the west, Haro Strait and the Gulf Islands to the east, and Victoria about 24 km south. Land back on any runway for a proper landing; anywhere else is a landout, and the sea, lakes and rivers are water.</p>
    <p><b>Ridge lift.</b> The wind blows steadily from the west-south-west, the usual summer flow up Juan de Fuca Strait. Where it hits a slope it is pushed upward. The peninsula is low, so look west across Saanich Inlet: the Malahat ridge (300–500 m) runs north–south along its far shore, and the Sooke Hills and the mountains past Shawnigan and Cowichan Lakes rise higher still, their west-facing slopes into the wind. Lift is strongest when the wind meets the slope head-on and fades as you climb well above the hilltop. Avoid the downwind side, where the air sinks.</p>
""",
        ground='towns, farmland and bare ground heat best, grassland a little less, forest poorly, and the sea, lakes, rivers and wetlands hardly at all.',
        elev_src='Canadian Digital Elevation Model, Natural Resources Canada; USGS'),
    'yyc': dict(
        out='YYC_sailplane.html', code='YYC', where='Calgary',
        grid=(-75000, -50000, 721, 609), origin='Calgary International Airport (YYC / CYYC) reference point, 51.1219 N 114.0133 W',
        wind=240, wind_speed=9, lat=51.1,
        start=(4000, -1500, 280, '4 km east-south-east of the airport, heading across it toward the foothills'),
        # a high site: the plains are at about 1080 m, so cloudbase, heating, ridge depth and cloud
        # shadows are measured from there, not from sea level (see "high site" below)
        high=dict(base=1083, cb=(1900, 1600)),
        river_w={'Bow River': (100, 2, 7), 'Elbow River': (40, 1.5, 5), 'Sheep River': (35, 1.5, 5),
                 'Highwood River': (40, 1.5, 5), 'Fish Creek': (10, 1.5, 4), 'Nose Creek': (8, 1.5, 4),
                 'Ghost River': (25, 1.5, 4)},
        river_note='Rivers around Calgary: the Bow and Elbow through the city, the Ghost, Sheep and Highwood from the foothills, Fish Creek and Nose Creek.',
        search='over real terrain around Calgary International Airport (YYC), Alberta, the prairie, the foothills and the front ranges of the Rocky Mountains,',
        splash="""      <p>You release from tow at 2000 ft, 4 km east-south-east of Calgary International Airport, heading west across the field. The terrain and land cover are real; the wind is from the west-south-west at 17 kt. Cloudbase is high: up to 11,500 ft.</p>
      <p><b>Thermals:</b> the city, farmland and bare ground heat best, the forested foothills less, lakes and rivers hardly at all. Clouds mark them, then drift off.</p>
      <p><b>Ridge:</b> the steeper foothills, 35–50 km west, and the front ranges of the Rockies, 55–75 km west, face the wind.</p>""",
        map_size='90 × 76 km', rivers_list='Bow, Elbow, Ghost, Sheep, Highwood, Fish Creek, Nose Creek',
        where_you_are="""    <p><b>Where you are.</b> Real terrain and land cover around Calgary, Alberta. The airport is Calgary International (YYC / CYYC), 1084 m (3557 ft) above sea level on the prairie north-east of the city, with three runways: 17L/35R (4267 m), 17R/35L (3863 m) and 11/29 (2438 m). Downtown and the Bow River are about 9 km south-south-west, Cochrane 30 km west-north-west, Okotoks 43 km south. Land back on any runway for a proper landing; anywhere else is a landout, and lakes and rivers are water.</p>
    <p><b>Ridge lift.</b> The wind blows steadily from the west-south-west at 9 m/s (17 kt), a little stronger than at the other sites. Where it hits a slope it is pushed upward. The prairie around the airport is nearly flat, so head west: the foothills begin 20–30 km out, ridge after ridge running north-west to south-east with their south-west faces into the wind. The near ones are gentle; the steeper ridges 35–50 km out, 1500–1900 m high, give patches of 1–2.5 m/s. Beyond them the front ranges of the Rockies rise to nearly 3000 m, 55–75 km west-south-west, with the steepest faces and the strongest lift of all. Lift is strongest when the wind meets the slope head-on and fades as you climb well above the hilltop. Avoid the downwind side, where the air sinks.</p>
""",
        ground='the city, farmland and bare ground heat best, grassland a little less, forest poorly, and lakes, rivers and wetlands hardly at all.',
        elev_src='Canadian Digital Elevation Model, Natural Resources Canada'),
}

site = sys.argv[1]; C = SITES[site]
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.join(here, '..')
s = open(os.path.join(root, 'RVSS_sailplane.html')).read()
HB = open(os.path.join(sys.argv[2], 'h.b64')).read().strip()
LB = open(os.path.join(sys.argv[2], 'lc.b64')).read().strip()
ov = json.load(open(os.path.join(here, f'{site}_overlay.json')))
CODE, WHERE = C['code'], C['where']
OX, OZ, NX, NZ = C['grid']; S = 125


def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, (n, old[:90])
    s = s.replace(old, new)


def rep_re(pat, new):
    global s
    s, n = re.subn(pat, lambda m: new, s, flags=re.S)
    assert n == 1, (n, pat)



# ---------- data ----------
rep_re(r"const HEIGHT_DATA = '[^']*';", f"const HEIGHT_DATA = '{HB}';")
rep_re(r"const LANDCOVER_DATA = '[^']*';", f"const LANDCOVER_DATA = '{LB}';")
rep("const HM_NX = 609, HM_NZ = 641, HM_S = 125, HM_OX = -60000, HM_OZ = -16000;",
    f"const HM_NX = {NX}, HM_NZ = {NZ}, HM_S = 125, HM_OX = {OX}, HM_OZ = {OZ};")
rep("""/* ---------------- terrain: real data around RVSS ----------------
   Origin (0,0) = the RVSS / Kars-Rideau Valley Air Park strip, 45.1031 N 75.6282 W.
   Grid: 125 m spacing, x from -60 km to +16 km, z from -16 km to +64 km.""",
    f"""/* ---------------- terrain: real data around {WHERE} ----------------
   Origin (0,0) = {C['origin']}.
   Grid: 125 m spacing, x from {OX // 1000} km to {(OX + (NX - 1) * S) // 1000} km, z from {OZ // 1000} km to {(OZ + (NZ - 1) * S) // 1000} km. The sea is height 0.""")
rep_re(r'const OVL_DATA = \{.*?\};\n', 'const OVL_DATA = ' + json.dumps({'rivers': ov['rivers'], 'airfield': ov['airfield']}, separators=(',', ':')) + ';\n')
rep("""   The St. Lawrence lies 20-30 km south of the terrain grid, so it is drawn beyond the terrain. */""",
    f"""   {C['river_note']} */""")
rep("const OVL_RIVERS = { 'Rideau River': { w: 90, lo: 2, hi: 7 }, 'Ottawa River': { w: 700, lo: 2, hi: 5 }, 'St. Lawrence River': { w: 1200, lo: 2, hi: 5 } };",
    "const OVL_RIVERS = {\n" + ',\n'.join(f"  '{n}': {{ w: {w}, lo: {lo}, hi: {hi} }}" for n, (w, lo, hi) in C['river_w'].items()) + "\n};")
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

# ---------- runways (any number; the first, longest, is the main one) ----------
rws = ',\n'.join(f"  {{ ref: '{r['ref']}', x: {r['x']}, z: {r['z']}, len: {r['len']:g}, wid: {r['wid']:g}, hdg: {r['hdg']} * D2R }}" for r in ov['runways'])
rep("""// the RVSS runway 08/26: 549 m x 30 m grass, about 068 deg true
const RWY = { x: 0, z: 0, len: 549, wid: 30, hdg: 68 * D2R };
function onRunway(x, z, slack) {
  const dx = x - RWY.x, dz = z - RWY.z;
  const along = dx * Math.sin(RWY.hdg) + dz * Math.cos(RWY.hdg), across = dx * Math.cos(RWY.hdg) - dz * Math.sin(RWY.hdg);
  return Math.abs(along) < RWY.len / 2 + slack && Math.abs(across) < RWY.wid / 2 + slack;
}""", f"""// runways (from OpenStreetMap): centre, length, width, true heading; the first is the main one
const RWYS = [
{rws}
];
const RWY = RWYS[0];
function onRunway(x, z, slack) {{
  return RWYS.some(r => {{
    const dx = x - r.x, dz = z - r.z;
    const along = dx * Math.sin(r.hdg) + dz * Math.cos(r.hdg), across = dx * Math.cos(r.hdg) - dz * Math.sin(r.hdg);
    return Math.abs(along) < r.len / 2 + slack && Math.abs(across) < r.wid / 2 + slack;
  }});
}}""")
rep("""{   // runway outline
  const sa = Math.sin(RWY.hdg), ca = Math.cos(RWY.hdg), L = RWY.len / 2, Wd = RWY.wid / 2;
  const P = [[-L, -Wd], [L, -Wd], [L, Wd], [-L, Wd], [-L, -Wd]].map(([u, v]) => [RWY.x + u * sa + v * ca, RWY.z + u * ca - v * sa]);
  addOvlLine(P, { w: 4, lo: 1.5, hi: 3, c: [255, 255, 255] });
}""", """for (const r of RWYS) {   // runway outlines
  const sa = Math.sin(r.hdg), ca = Math.cos(r.hdg), L = r.len / 2, Wd = r.wid / 2;
  const P = [[-L, -Wd], [L, -Wd], [L, Wd], [-L, Wd], [-L, -Wd]].map(([u, v]) => [r.x + u * sa + v * ca, r.z + u * ca - v * sa]);
  addOvlLine(P, { w: 4, lo: 1.5, hi: 3, c: [255, 255, 255] });
}""")
# asphalt, in 125 m pieces so each sorts with the ground beside it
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
  }""", """  // the runways: asphalt, in 125 m pieces each drawn just after the ground under it
  for (const r of RWYS) {
    const sa = Math.sin(r.hdg), ca = Math.cos(r.hdg), Wd = r.wid / 2, n = Math.ceil(r.len / 125), seg = r.len / n;
    const lit = (0.38 + 0.75 * sunLit) * (0.3 + 0.7 * dayF);
    for (let k = 0; k < n; k++) {
      const u0 = -r.len / 2 + k * seg, u1 = u0 + seg, pts = [];
      let ok = true;
      for (const [u, v] of [[u0, -Wd], [u1, -Wd], [u1, Wd], [u0, Wd]]) {
        const x = r.x + u * sa + v * ca, z = r.z + u * ca - v * sa, q = cam(x, hAt(x, z) + 0.3, z);
        if (q[2] < NEAR) { ok = false; break; }
        pts.push(f * q[0] / q[2], -f * q[1] / q[2]);
      }
      const um = (u0 + u1) / 2, mx = r.x + um * sa, mz = r.z + um * ca, dist = Math.hypot(mx - ex, mz - ez);
      if (ok && dist < RANGE) {
        const col = mixc([118 * lit, 118 * lit, 114 * lit], sc.fog, 1 - Math.exp(-dist / 8000));
        items.push({ d: Math.hypot(dist, hAt(mx, mz) - ey) - 60, t: 0, p: pts, c: rgb(col) });
      }
    }
  }""")
rep("""  {   // RVSS runway, drawn larger than scale so it shows
    const p = M(RWY.x, RWY.z), ux = Math.sin(RWY.hdg) * 5, uy = -Math.cos(RWY.hdg) * 5;
    ctx.strokeStyle = '#fff'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(p[0] - ux, p[1] - uy); ctx.lineTo(p[0] + ux, p[1] + uy); ctx.stroke();
    ctx.font = '600 10px system-ui,sans-serif'; ctx.fillStyle = '#fff'; ctx.textAlign = 'left'; ctx.fillText('RVSS', p[0] + 7, p[1] + 12);
  }""", f"""  {{   // the runways, drawn larger than scale so they show
    ctx.strokeStyle = '#fff'; ctx.lineWidth = 3;
    for (const r of RWYS) {{
      const p = M(r.x, r.z), hl = Math.max(4, r.len * k * 0.8), ux = Math.sin(r.hdg) * hl, uy = -Math.cos(r.hdg) * hl;
      ctx.beginPath(); ctx.moveTo(p[0] - ux, p[1] - uy); ctx.lineTo(p[0] + ux, p[1] + uy); ctx.stroke();
    }}
    const p = M(RWY.x, RWY.z);
    ctx.font = '600 10px system-ui,sans-serif'; ctx.fillStyle = '#fff'; ctx.textAlign = 'left'; ctx.fillText('{CODE}', p[0] + 9, p[1] + 12);
  }}""")

# ---------- wind, sun, start ----------
rep("const WIND_FROM_DEG = 210; ", f"const WIND_FROM_DEG = {C['wind']}; ")
if 'wind_speed' in C:
    rep("const WIND_SPEED = 7;               // m/s", f"const WIND_SPEED = {C['wind_speed']};               // m/s")
rep("const LAT = 45 * D2R, DEC = 15 * D2R;", f"const LAT = {C['lat']} * D2R, DEC = 15 * D2R;")
sx, sz, sh, snote = C['start']
rep("const START = { x: 1690, z: -3625, hdg: 335 * D2R };   // 4 km south-south-east of the field, heading straight for it (and on toward the escarpment)",
    f"const START = {{ x: {sx}, z: {sz}, hdg: {sh} * D2R }};   // {snote}")

# ---------- names ----------
rep("landedWhere = onRunway(g.x, g.z, 25) ? 'rvss'", "landedWhere = onRunway(g.x, g.z, 25) ? 'home'")
rep("landedWhere === 'rvss' ? 'Landed at RVSS'", f"landedWhere === 'home' ? 'Landed at {WHERE}'")
rep("`RVSS  ${fmtDist(fd)}`", f"`{CODE}  ${{fmtDist(fd)}}`")

# ---------- text ----------
rep('<title>Sailplane — RVSS</title>', f'<title>Sailplane — {CODE}</title>')
rep('over real terrain around the Rideau Valley Soaring School airfield at Kars, Ontario, and the Eardley Escarpment,', C['search'])
rep('<h1 id="splashTitle">Sailplane — RVSS</h1>', f'<h1 id="splashTitle">Sailplane — {CODE}</h1>')
rep("""      <p>You release from tow at 2000 ft, 4 km south-south-east of the Rideau Valley Soaring School airfield near Kars, Ontario, with the field straight ahead. The terrain and land cover are real; the wind is from the south-west.</p>
      <p><b>Thermals:</b> fields, villages and bare ground heat best, forest less, rivers and wetlands hardly at all. Clouds mark them, then drift off.</p>
      <p><b>Ridge:</b> the Eardley Escarpment, about 55 km north-north-west across the Ottawa River, faces the south-west wind.</p>""", C['splash'])
rep('<h2 id="helpTitle">Sailplane at RVSS — how to fly</h2>', f'<h2 id="helpTitle">Sailplane at {WHERE} — how to fly</h2>')
rep("North up, 76 × 80 km. Yellow arrow is you; white dots are clouds; the white bar is the RVSS runway; blue lines are the rivers.",
    f"North up, {C['map_size']}. Yellow arrow is you; white dots are clouds; white bars are the runways; blue lines are the rivers.")
rep("Rivers in blue (Rideau, Ottawa, and the St. Lawrence far to the south), the airfield boundary in yellow and the runway in white",
    f"Rivers in blue ({C['rivers_list']}), the airport boundary in yellow and the runways in white")
rep_re(r'    <p><b>Where you are\.</b>.*?</p>\n    <p><b>Ridge lift\.</b>.*?</p>\n', C['where_you_are'])
rep("What the ground is made of matters most: ploughed fields, villages and bare ground heat best, grassland a little less, forest poorly, and rivers, lakes and wetlands hardly at all.",
    "What the ground is made of matters most: " + C['ground'])
rep("Elevation: Mapzen/AWS Terrain Tiles (Canadian Digital Elevation Model, Natural Resources Canada).",
    f"Elevation: Mapzen/AWS Terrain Tiles ({C['elev_src']}).")
rep("Rivers and airfield outline: © OpenStreetMap contributors, ODbL.", "Rivers, airport outline and runways: © OpenStreetMap contributors, ODbL.")

# ---------- high site: measure from the plains, not from sea level ----------
# The page was made for ground near sea level: cloudbase is a fixed height above sea level,
# heating grows with height above sea level, and ridge-lift depth and cloud shadows treat height
# above sea level as height above the ground. At a high site these are measured from SITE_BASE.
if 'high' in C:
    B = C['high']['base']; lo, span = C['high']['cb']
    rep("let cloudBase = 1600;",
        f"const SITE_BASE = {B};              // height of the plains, m; heating and ridge depth count from here\n"
        f"const CB_LO = {lo}, CB_SPAN = {span};   // cloudbase above sea level: early morning, and its rise by mid-afternoon\n"
        "let cloudBase = CB_LO + CB_SPAN * 0.7;")
    rep("(700 + 1300 * dayF)", "(CB_LO + CB_SPAN * dayF)")
    rep("cloudBase = 700 + 1300 * dayFactor();", "cloudBase = CB_LO + CB_SPAN * dayFactor();")
    rep("h *= 1 + hAt(x, z) / 900;", "h *= 1 + Math.max(0, hAt(x, z) - SITE_BASE) / 900;")
    rep("const k = Math.max(0, c.base - 150) / Math.max(0.08, sun.y);",
        "const k = Math.max(0, c.base - SITE_BASE - 150) / Math.max(0.08, sun.y);")
    rep("const L = 250 + 0.9 * relief;", "const L = 250 + 0.9 * Math.max(0, relief - SITE_BASE);")
    rep("const ovlH = (x, z) => inGrid(x, z) ? hAt(x, z) + 2 : 2;    // off the grid: sea level",
        "const ovlH = (x, z) => hAt(clamp(x, HM_OX, HM_X1), clamp(z, HM_OZ, HM_Z1)) + 2;   // off the grid: the ground at the edge")

bad = [m.group(0) for m in re.finditer(r'RVSS|Rideau|Lawrence|Kars|Eardley', s)]
assert not bad, bad[:5]
open(os.path.join(root, C['out']), 'w').write(s)
print('ok', C['out'], len(s))
