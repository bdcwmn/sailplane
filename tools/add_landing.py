#!/usr/bin/env python3
"""Add airbrakes, an automatic flare and a ground roll to every desktop page.

- Airbrakes (B): closed, half, full. They add 1.2 or 2.5 m/s of sink (the glide goes from
  about 39:1 to about 8:1 at 25 m/s) and open or close over about a second. A blue lever on the
  pod, above the airspeed dial, shows them; it flashes if they are out above 300 m.
- Flare: in the last 8 m above the ground the sink rate eases off, to 35 % at touchdown.
- Ground roll: touchdown no longer ends the flight. The pilot is taken to straighten up with
  the rudder as the wheel touches (there is no rudder control), so the glider rolls along its
  track over the ground at its ground speed. On the approach, drift in a crosswind is real:
  point a little into the wind to track down the runway. The roll is slowed by friction of the surface under it,
  air drag (more with the airbrakes out) and, with full airbrake, the wheel brake. Touching down
  in a turn (over 12 deg of bank) catches a wing tip: a ground loop, stopping at once. Water
  stops it at once. No steering on the ground, and slopes are ignored.
- The landed panel adds the touchdown sink rate (smooth / firm / hard), the ground speed and the
  wind on landing, and how far it rolled, or that it ran off the runway. Where it stops decides
  "Landed at ..." as before.

Patches by exact text and skips a page that already has it. Then rerun tools/make_iphone.py.

    python3 tools/add_landing.py
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = ['sailplane.html', 'RVSS_sailplane.html', 'TSA_sailplane.html', 'YYJ_sailplane.html', 'YYC_sailplane.html',
         'RVSS_HR_sailplane.html', 'TSA_HR_sailplane.html', 'YYJ_HR_sailplane.html', 'YYC_HR_sailplane.html']
MARK = 'function touchdown('

# the original page ends the flight in one line; the site pages also work out where it landed
END_A = "  if (g.y <= gh) { g.y = gh; state = 'landed'; turning = false; }\n"
WHERE_A = "function whereLanded() {}   // made-up terrain: always a landout\n"
# (the RVSS page calls its field 'rvss'; build_site.py renames it 'home' by exact text, so the
# landedWhere line is moved unchanged)
END_B = re.compile(r"  if \(g\.y <= gh\) \{\n    g\.y = gh; state = 'landed'; turning = false;\n(    landedWhere = [^\n]*\n)  \}\n")
END_NEW = "  if (g.y <= gh) { g.y = gh; touchdown(); }\n"

LANDING_JS = r"""/* ---------------- airbrakes, flare, touchdown and ground roll ---------------- */
const SPOIL_SINK = 2.5;      // m/s of extra sink with full airbrake (half: about 1.2)
const FLARE_H = 8;           // m above the ground where the automatic flare starts
const ROLL_MU = { 10: 0.8, 20: 0.3, 30: 0.08, 40: 0.1, 50: 0.4, 60: 0.12, 70: 0.05, 90: 0.3, 95: 0.8, 100: 0.15 };  // land cover: trees stop it fast
let spoiler = 0;             // airbrake lever: 0 closed, 0.5 half, 1 full
let land = null;             // the landing: touchdown, roll, result
function surfaceAt(x, z) {
  if (typeof onRunway === 'function' && onRunway(x, z, 0)) return 'rwy';
  return typeof lcAt === 'function' ? lcAt(x, z) : 30;
}
function touchdown() {
  // the pilot straightens up with the rudder as the wheel touches: it rolls along its track
  const gx = g.V * Math.sin(g.hdg) + windX, gz = g.V * Math.cos(g.hdg) + windZ;
  g.hdg = (Math.atan2(gx, gz) + Math.PI * 2) % (Math.PI * 2);
  const sx = Math.sin(g.hdg), sz = Math.cos(g.hdg), surf = surfaceAt(g.x, g.z);
  land = { vs: Math.max(0, -g.vs), gs: Math.hypot(gx, gz), head: -(windX * sx + windZ * sz), dist: 0,
           rwy: surf === 'rwy', off: false, loop: Math.abs(g.bank) > 12 * D2R };
  g.gs = land.gs;
  turning = false; g.vs = 0;
  if (land.loop || surf === 80) g.gs = 0;  // a wing tip caught, or in the water: stops at once
  state = 'roll';
  if (g.gs < 0.3) stopRoll();
}
function updateRoll(dt) {
  simT += dt;
  const sx = Math.sin(g.hdg), sz = Math.cos(g.hdg), surf = surfaceAt(g.x, g.z);
  if (surf === 80) { stopRoll(); return; }
  const air = Math.max(0, g.gs + land.head);                  // airspeed along the heading
  const mu = surf === 'rwy' ? 0.04 : (ROLL_MU[surf] ?? 0.1);
  const brake = g.spoil > 0.9 ? 0.2 : 0;                       // full airbrake works the wheel brake
  const drag = 9.81 / 39 * (1 + 4 * g.spoil) * (air / 25) ** 2;
  g.gs = Math.max(0, g.gs - (9.81 * (mu + brake) + drag) * dt);
  const d = g.gs * dt;
  g.x += sx * d; g.z += sz * d; land.dist += d;
  g.y = hAt(g.x, g.z);
  g.spoil += (spoiler - g.spoil) * Math.min(1, dt * 2);
  g.V = air; g.bank *= Math.max(0, 1 - dt * 3); g.slip *= Math.max(0, 1 - dt * 3); g.turb = 0.02;
  g.vario += (0 - g.vario) * Math.min(1, dt / 0.9);
  if (land.rwy && typeof onRunway === 'function' && !onRunway(g.x, g.z, 5)) land.off = true;
  if (g.gs < 0.3) stopRoll();
}
function stopRoll() { state = 'landed'; turning = false; g.gs = 0; whereLanded(); }
function landingLines() {
  if (!land) return [];
  const r = land.vs < 1 ? 'smooth' : land.vs < 2.5 ? 'firm' : 'hard';
  const vs = imperial ? `${Math.round(land.vs * 196.85 / 10) * 10} ft/min` : `${land.vs.toFixed(1)} m/s`;
  const gs = imperial ? `${Math.round(land.gs * KT)} kt` : `${Math.round(land.gs * 3.6)} km/h`;
  const w = land.head > 1.5 ? 'into wind' : land.head < -1.5 ? 'downwind' : 'across the wind';
  return [`Touchdown ${vs} (${r}), ${gs} over the ground, ${w}`,
          land.loop ? 'A wing tip caught the ground in the turn: ground loop'
            : `Rolled ${fmtAlt(land.dist)}${land.off ? ', off the runway' : ''}`];
}
// the airbrake lever, on the pod above the airspeed dial
function drawBrakes(cx, by, r) {
  const w = r * 1.5, hgt = r * 0.62, x0 = cx - w / 2, y0 = by - hgt;
  const hz = ctx.createLinearGradient(0, y0 - r * 0.08, 0, by);
  hz.addColorStop(0, '#3a3f47'); hz.addColorStop(1, '#141619');
  ctx.fillStyle = hz; ctx.strokeStyle = '#4a4f58'; ctx.lineWidth = 1.5;
  ctx.beginPath(); ctx.roundRect(x0 - r * 0.1, y0 - r * 0.08, w + r * 0.2, hgt + r * 0.16, r * 0.14); ctx.fill(); ctx.stroke();
  ctx.fillStyle = '#0d0e10'; ctx.beginPath(); ctx.roundRect(x0, y0, w, hgt, r * 0.08); ctx.fill();
  const open = g.spoil > 0.05;
  ctx.fillStyle = open ? '#7fb2ff' : '#9aa0a8'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.font = `600 ${Math.round(hgt * 0.24)}px system-ui,sans-serif`;
  ctx.fillText(spoiler >= 1 ? 'AIRBRAKES FULL' : spoiler > 0 ? 'AIRBRAKES HALF' : 'AIRBRAKES', cx, y0 + hgt * 0.26);
  const sx0 = x0 + w * 0.14, sx1 = x0 + w * 0.86, sy = y0 + hgt * 0.66;
  ctx.strokeStyle = '#000'; ctx.lineWidth = hgt * 0.16; ctx.lineCap = 'round';
  ctx.beginPath(); ctx.moveTo(sx0, sy); ctx.lineTo(sx1, sy); ctx.stroke(); ctx.lineCap = 'butt';
  ctx.strokeStyle = '#6b717b'; ctx.lineWidth = 1;
  for (const f of [0, 0.5, 1]) { const x = sx0 + (sx1 - sx0) * f; ctx.beginPath(); ctx.moveTo(x, sy - hgt * 0.2); ctx.lineTo(x, sy - hgt * 0.12); ctx.stroke(); }
  // out above 300 m: the knob flashes orange (a common mistake is to leave them out)
  const warn = open && state === 'fly' && g.y - hAt(g.x, g.z) > 300 && (simT % 1) < 0.5;
  ctx.fillStyle = '#2f7de1'; ctx.strokeStyle = warn ? '#ff9a2a' : '#cfe0ff'; ctx.lineWidth = warn ? 3 : 1.5;
  ctx.beginPath(); ctx.arc(sx0 + (sx1 - sx0) * g.spoil, sy, hgt * 0.17, 0, 6.283); ctx.fill(); ctx.stroke();
}

"""

HELP_ROW = ('<tr><td><kbd>B</kbd></td><td>Airbrakes: closed, half, full (the blue lever on the pod). Use them on the '
            'approach to steepen the glide; full airbrake also works the wheel brake after touchdown</td></tr>')
HELP_LANDING = """    <p><b>Landing.</b> Line up with a runway, into the wind if you can, and arrive a little high. Open the airbrakes (<kbd>B</kbd>) to steepen the glide: half doubles the sink, full gives a glide of about 8 to 1; close them if you are falling short. Keep the wings level near the ground: touching down in a turn catches a wing tip. The glider flares by itself in the last few metres, then rolls out; full airbrake works the wheel brake. A touchdown under 1 m/s (200 ft/min) is smooth, over 2.5 m/s hard. Close the airbrakes after use: the lever flashes if they are out high up.</p>
"""

COMMON = [
    ("  const sink = polarSink(g.V) * Math.pow(n, 1.5);",
     "  g.spoil += (spoiler - g.spoil) * Math.min(1, dt * 2);   // the airbrakes take about a second to move\n"
     "  const sink = polarSink(g.V) * Math.pow(n, 1.5) + SPOIL_SINK * g.spoil;"),
    ("  g.vs = lift - sink;\n  g.y += g.vs * dt;",
     "  g.vs = lift - sink;\n"
     "  const agl0 = g.y - hAt(g.x, g.z);   // automatic flare: the sink eases off in the last few metres\n"
     "  if (agl0 < FLARE_H && g.vs < 0) g.vs *= 0.35 + 0.65 * Math.max(0, agl0) / FLARE_H;\n"
     "  g.y += g.vs * dt;"),
    ("function resetGlider() {\n",
     "function resetGlider() {\n  spoiler = 0; g.spoil = 0; g.gs = 0; land = null;\n"),
    ("  else if (l === 'd') deadBand",
     "  else if (l === 'b') spoiler = spoiler >= 1 ? 0 : spoiler + 0.5;\n  else if (l === 'd') deadBand"),
    ("  drawCompass(W / 2 + sp, podT + r * 0.06, r);\n",
     "  drawCompass(W / 2 + sp, podT + r * 0.06, r);\n  drawBrakes(W / 2 - sp, podT + r * 0.06, r);\n"),
    ("    else if (state === 'start') { simT += dt; updateWorld(dt); }",
     "    else if (state === 'roll') for (let i = 0; i < warp && state === 'roll'; i++) { updateRoll(dt); updateWorld(dt); }\n"
     "    else if (state === 'start') { simT += dt; updateWorld(dt); }"),
    (", 'Press R to fly again']", ", ...landingLines(), 'Press R to fly again']"),
    ("  const txt = turning ?",
     "  const txt = state === 'roll' ? `ROLLING  ${imperial ? Math.round(g.gs * KT) + ' kt' : Math.round(g.gs * 3.6) + ' km/h'}` : turning ?"),
    ("so it does not drone in still air</td></tr>", "so it does not drone in still air</td></tr>\n          " + HELP_ROW),
    ("<kbd>S</kbd> vario sound, ", "<kbd>S</kbd> vario sound, <kbd>B</kbd> airbrakes, "),
    ('    <div class="grid">', HELP_LANDING + '    <div class="grid">'),
    ("function drawCockpit() {", LANDING_JS + "function drawCockpit() {"),
]


# Low down, the ground cells that reach behind the eye are dropped (the renderer has no near-plane
# clipping), which left a hole of haze colour at the bottom of the view on the runway. Below 60 m
# the view below the horizon is first filled with the colour of the ground 80 m ahead, read from
# the previous frame; the terrain is drawn over it, so the fill only shows in that hole.
NEAR_FILL = [
    ("  ctx.fillStyle = rgb(sc.fog); ctx.fillRect(-BIG, hy, BIG * 2, BIG * 2);\n",
     "  ctx.fillStyle = rgb(sc.fog); ctx.fillRect(-BIG, hy, BIG * 2, BIG * 2);\n"
     "  if (nearFill && ey - hAt(ex, ez) < 60) { ctx.fillStyle = nearFill; ctx.fillRect(-BIG, hy + 3, BIG * 2, BIG * 2); }\n"),
    ("  if (insideCloud(g.x, g.z, g.y)) { ctx.fillStyle = 'rgba(232,236,240,0.92)'; ctx.fillRect(0, 0, W, H); }\n}",
     "  // low down: the colour of the ground 80 m ahead, to fill the hole near the eye next frame\n"
     "  nearFill = null;\n"
     "  if (ey - hAt(ex, ez) < 60) {\n"
     "    const py = Math.round((cy0 + f * Math.tan(Math.atan2(ey - hAt(ex, ez), 80) - PITCH)) * DPR), px = Math.round(W * 0.42 * DPR);\n"
     "    if (py > 0 && py < ctx.canvas.height - 2) {\n"
     "      const d = ctx.getImageData(px, py, 2, 2).data;\n"
     "      nearFill = `rgb(${(d[0] + d[4] + d[8] + d[12]) >> 2},${(d[1] + d[5] + d[9] + d[13]) >> 2},${(d[2] + d[6] + d[10] + d[14]) >> 2})`;\n"
     "    }\n"
     "  }\n"
     "  if (insideCloud(g.x, g.z, g.y)) { ctx.fillStyle = 'rgba(232,236,240,0.92)'; ctx.fillRect(0, 0, W, H); }\n}\n"
     "let nearFill = null;"),
]


def patch(path):
    s = open(path, encoding='utf-8').read()
    if MARK in s:
        if 'nearFill' in s:
            return 'already has it'
        for old, new in NEAR_FILL:
            if s.count(old) != 1:
                sys.exit(f'{path}: expected one {old[:50]!r}, found {s.count(old)}')
            s = s.replace(old, new, 1)
        open(path, 'w', encoding='utf-8').write(s)
        return 'added the near fill'
    m = END_B.findall(s)
    if len(m) == 1:
        where = "function whereLanded() {   // where it stopped\n" + m[0][2:] + "}\n"
        s = END_B.sub(END_NEW, s)
        reps = [("function insideCloud(", where + "function insideCloud(")]
    elif s.count(END_A) == 1:
        reps = [(END_A, END_NEW), ("function insideCloud(", WHERE_A + "function insideCloud(")]
    else:
        sys.exit(f'{path}: touchdown code not found')
    for old, new in reps + COMMON + NEAR_FILL:
        if s.count(old) != 1:
            sys.exit(f'{path}: expected one {old[:50]!r}, found {s.count(old)}')
        s = s.replace(old, new, 1)
    open(path, 'w', encoding='utf-8').write(s)
    return 'added'


for p in PAGES:
    print(f'{p}: {patch(os.path.join(ROOT, p))}')
