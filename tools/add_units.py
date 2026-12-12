"""Add a units toggle (U): feet and knots (the default) or metres, km/h and m/s.

Patches sailplane.html and RVSS_sailplane.html by exact text; each replacement must match
exactly once. A file that already has the toggle is skipped, so after rebuilding
RVSS_sailplane.html from a sailplane.html that has it, this only adds the RVSS-only parts.
For RVSS it also tilts the default view down (BASE_LOOK) so the field shows at the start.

    python3 tools/add_units.py
"""
import os

here = os.path.dirname(os.path.abspath(__file__))


def patch(path, reps):
    s = open(path).read()
    for old, new in reps:
        n = s.count(old)
        assert n == 1, (path, n, old[:90])
        s = s.replace(old, new)
    open(path, 'w').write(s)


COMMON = [
    # state and formatting helpers
    ("let warp = 1, showThermals = false, showMap = true, soundOn = false, showHelp = false;\n",
     """let warp = 1, showThermals = false, showMap = true, soundOn = false, showHelp = false;
let imperial = true;                       // U toggles: feet and knots, or metres, km/h and m/s
const FT = 3.28084, KT = 1.94384;          // feet per metre, knots per m/s
const fmtAlt = m => imperial ? `${Math.round(m * FT)} ft` : `${Math.round(m)} m`;
const fmtVs = v => (v >= 0 ? '+' : '') + (imperial ? v * KT : v).toFixed(1);
const vsUnit = () => imperial ? 'kt' : 'm/s';
const fmtDist = m => imperial ? `${(m / 1852).toFixed(1)} nm` : `${(m / 1000).toFixed(1)} km`;
"""),
    # airspeed: knots dial 0-140, same arcs as the km/h dial
    ("""function drawASI(cx, cy, r, kmh) {
  drawDialFace(cx, cy, r, 'AIRSPEED', 'km/h');
  const A = v => Math.PI * 0.75 + clamp(v, 0, 250) / 250 * Math.PI * 1.5;
  arc(cx, cy, r * 0.9, A(65), A(160), r * 0.07, '#2fa84f');
  arc(cx, cy, r * 0.9, A(160), A(220), r * 0.07, '#e0b020');
  arc(cx, cy, r * 0.9, A(220), A(250), r * 0.07, '#d03030');
  for (let v = 0; v <= 250; v += 10) tick(cx, cy, r * 0.97, A(v), v % 50 ? r * 0.08 : r * 0.16, v % 50 ? 1 : 2);
  for (let v = 0; v <= 250; v += 50) label(cx, cy, r * 0.66, A(v), String(v), Math.round(r * 0.16));
  needle(cx, cy, r * 0.88, A(kmh), r * 0.05, '#f4f4f4'); hub(cx, cy, r);
}""", """function drawASI(cx, cy, r, kmh) {
  drawDialFace(cx, cy, r, 'AIRSPEED', imperial ? 'knots' : 'km/h');
  // the dial is scaled in the unit shown; the coloured arcs keep the same km/h limits
  const k = imperial ? 1 / 1.852 : 1, top = imperial ? 140 : 250, minor = imperial ? 5 : 10, major = imperial ? 20 : 50;
  const A = v => Math.PI * 0.75 + clamp(v, 0, top) / top * Math.PI * 1.5;
  arc(cx, cy, r * 0.9, A(65 * k), A(160 * k), r * 0.07, '#2fa84f');
  arc(cx, cy, r * 0.9, A(160 * k), A(220 * k), r * 0.07, '#e0b020');
  arc(cx, cy, r * 0.9, A(220 * k), A(top), r * 0.07, '#d03030');
  for (let v = 0; v <= top; v += minor) tick(cx, cy, r * 0.97, A(v), v % major ? r * 0.08 : r * 0.16, v % major ? 1 : 2);
  for (let v = 0; v <= top; v += major) label(cx, cy, r * 0.66, A(v), String(v), Math.round(r * 0.16));
  needle(cx, cy, r * 0.88, A(kmh * k), r * 0.05, '#f4f4f4'); hub(cx, cy, r);
}"""),
    # vario: knots dial +-10, or m/s +-5
    ("""  drawDialFace(cx, cy, r, 'VARIO', 'm/s');
  const A = x => Math.PI + clamp(x, -5.3, 5.3) / 5 * Math.PI * 0.85;
  for (let x = -5; x <= 5; x += 0.5) tick(cx, cy, r * 0.97, A(x), Number.isInteger(x) ? r * 0.16 : r * 0.08, Number.isInteger(x) ? 2 : 1);
  for (let x = -5; x <= 5; x++) label(cx, cy, r * 0.68, A(x), String(Math.abs(x)), Math.round(r * 0.16));""",
     """  drawDialFace(cx, cy, r, 'VARIO', imperial ? 'knots' : 'm/s');
  if (imperial) v *= KT;
  const full = imperial ? 10 : 5, step = imperial ? 1 : 0.5, lab = imperial ? 2 : 1;
  const A = x => Math.PI + clamp(x, -full * 1.06, full * 1.06) / full * Math.PI * 0.85;
  for (let x = -full; x <= full; x += step) { const big = x % lab === 0; tick(cx, cy, r * 0.97, A(x), big ? r * 0.16 : r * 0.08, big ? 2 : 1); }
  for (let x = -full; x <= full; x += lab) label(cx, cy, r * 0.68, A(x), String(Math.abs(x)), Math.round(r * 0.16));"""),
    # altimeter: feet (long hand 1000 ft per turn) or metres
    ("""  drawDialFace(cx, cy, r, 'ALTITUDE', 'metres MSL');""",
     """  drawDialFace(cx, cy, r, 'ALTITUDE', imperial ? 'feet MSL' : 'metres MSL');
  if (imperial) alt *= FT;"""),
    # HUD
    ("`Wind  from ${WIND_FROM_DEG}° at ${WIND_SPEED} m/s`,",
     "`Wind  from ${WIND_FROM_DEG}° at ${imperial ? Math.round(WIND_SPEED * KT) + ' kt' : WIND_SPEED + ' m/s'}`,"),
    ("AGL ${Math.round(agl)} m`,", "AGL ${fmtAlt(agl)}`,"),
    ("`Cloudbase ~${Math.round(cloudBase)} m   Warp", "`Cloudbase ~${imperial ? Math.round(cloudBase * FT / 100) * 100 + ' ft' : Math.round(cloudBase) + ' m'}   Warp"),
    ("lines.push(`Lift: ridge ${g.ridge >= 0 ? '+' : ''}${g.ridge.toFixed(1)}  thermal ${g.therm >= 0 ? '+' : ''}${g.therm.toFixed(1)} m/s`);",
     "lines.push(`Lift: ridge ${fmtVs(g.ridge)}  thermal ${fmtVs(g.therm)} ${vsUnit()}`);"),
    ("Max altitude ${Math.round(maxAlt)} m`", "Max altitude ${fmtAlt(maxAlt)}`"),
    # vario readout moved left so it clears the "10" label of the knots dial
    ("v.toFixed(1), cx + r * 0.3, cy + r * 0.32);", "v.toFixed(1), cx + r * 0.16, cy + r * 0.32);"),
    # key
    ("  else if (l === 'm') showMap = !showMap;\n", "  else if (l === 'm') showMap = !showMap;\n  else if (l === 'u') imperial = !imperial;\n"),
    # help
    ("""          <tr><td><kbd>M</kbd></td><td>Map on / off</td></tr>""",
     """          <tr><td><kbd>M</kbd></td><td>Map on / off</td></tr>
          <tr><td><kbd>U</kbd></td><td>Units: feet and knots, or metres, km/h and m/s</td></tr>"""),
    ("<td>Speed through the air, km/h. About 90 straight, a little more in a turn.</td>",
     "<td>Speed through the air, in knots (or km/h). About 49 kt (90 km/h) straight, a little more in a turn.</td>"),
    ("<td>Climb (+) or sink (−) in m/s. This is the one to watch.</td>",
     "<td>Climb (+) or sink (−), in knots (or m/s; 1 m/s is about 2 kt). This is the one to watch.</td>"),
    ("<td>Height above sea level. Long hand 1000 m per turn, short hand 10 000 m.</td>",
     "<td>Height above sea level, in feet (or metres). Long hand 1000 per turn, short hand 10 000.</td>"),
    ("much stronger (5–8 m/s)", "much stronger (10–16 kt, 5–8 m/s)"),
    ("<kbd>S</kbd> vario sound, <kbd>H</kbd> full help.</p>", "<kbd>S</kbd> vario sound, <kbd>U</kbd> units, <kbd>H</kbd> full help.</p>"),
]

RVSS = [
    ("`RVSS  ${(fd / 1000).toFixed(1)} km`", "`RVSS  ${fmtDist(fd)}`"),
    ("const p = M(STL_NEAR[0], HM_OZ), km = Math.round((HM_OZ - STL_NEAR[1]) / 1000);",
     "const p = M(STL_NEAR[0], HM_OZ), dS = HM_OZ - STL_NEAR[1];"),
    ("txt = `St. Lawrence ${km} km ↓`;", "txt = `St. Lawrence ${imperial ? Math.round(dS / 1852) + ' nm' : Math.round(dS / 1000) + ' km'} ↓`;"),
    ("const BASE_LOOK = 7 * D2R;          // default view tilted slightly up",
     "const BASE_LOOK = -4 * D2R;         // default view tilted a little down, so the field shows ahead at the start"),
]

for name in ('sailplane.html', 'RVSS_sailplane.html'):
    path = os.path.join(here, '..', name)
    if 'let imperial = true;' in open(path).read():
        print(name, 'already has the units toggle')
    else:
        patch(path, COMMON)
        print(name, 'units added')
    if name.startswith('RVSS'):
        if 'fmtDist(fd)' in open(path).read():
            print(name, 'RVSS parts already done')
        else:
            patch(path, RVSS)
            print(name, 'RVSS parts added')
