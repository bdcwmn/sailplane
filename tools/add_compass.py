#!/usr/bin/env python3
"""Add a magnetic (wet) compass to the cockpit of every desktop page.

The compass sits on top of the instrument pod, above the altimeter: a window onto a card that
turns with the heading, read against a fixed lubber line. The card swings a little after a
turn (a damped spring), like a real liquid compass. It shows true heading: the sim has no
magnetic variation.

Patches by exact text, and skips a page that already has the compass, so it is safe to rerun
and to run after rebuilding any page. Then rerun tools/make_iphone.py for the iPhone app.

    python3 tools/add_compass.py
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = ['sailplane.html', 'RVSS_sailplane.html', 'TSA_sailplane.html', 'YYJ_sailplane.html',
         'RVSS_HR_sailplane.html', 'TSA_HR_sailplane.html', 'YYJ_HR_sailplane.html']
MARK = 'function drawCompass('

COMPASS_JS = r"""// magnetic compass on top of the pod: a card seen through a window, read at the lubber line
const compass = { card: null, vel: 0, t: 0 };
function drawCompass(cx, by, r) {
  // the card lags the heading and swings a little (damped spring); snaps after a restart
  const hdg = g.hdg / D2R, dt = simT - compass.t;
  compass.t = simT;
  if (compass.card === null || dt < 0 || dt > 2) { compass.card = hdg; compass.vel = 0; }
  else {
    const n = Math.ceil(dt / 0.02), h = dt / n;
    for (let i = 0; i < n; i++) {
      const err = ((hdg - compass.card) % 360 + 540) % 360 - 180;
      compass.vel += (14 * err - 4.5 * compass.vel) * h;
      compass.card += compass.vel * h;
    }
    compass.card = (compass.card % 360 + 360) % 360;
  }
  const w = r * 1.5, hgt = r * 0.62, x0 = cx - w / 2, y0 = by - hgt;
  // housing
  const hz = ctx.createLinearGradient(0, y0 - r * 0.08, 0, by);
  hz.addColorStop(0, '#3a3f47'); hz.addColorStop(1, '#141619');
  ctx.fillStyle = hz; ctx.strokeStyle = '#4a4f58'; ctx.lineWidth = 1.5;
  ctx.beginPath(); ctx.roundRect(x0 - r * 0.1, y0 - r * 0.08, w + r * 0.2, hgt + r * 0.16, r * 0.14); ctx.fill(); ctx.stroke();
  // window onto the card: a cylinder, so marks crowd together toward the edges
  ctx.save();
  ctx.beginPath(); ctx.roundRect(x0, y0, w, hgt, r * 0.08); ctx.clip();
  const cg = ctx.createLinearGradient(x0, 0, x0 + w, 0);
  cg.addColorStop(0, '#0b0c0e'); cg.addColorStop(0.25, '#1d2024'); cg.addColorStop(0.5, '#25292e');
  cg.addColorStop(0.75, '#1d2024'); cg.addColorStop(1, '#0b0c0e');
  ctx.fillStyle = cg; ctx.fillRect(x0, y0, w, hgt);
  const SPAN = 50;  // degrees each side of the lubber line that show
  const X = d => cx + Math.sin(d / SPAN * Math.PI / 2) * w / 2;
  const NAMES = { 0: 'N', 90: 'E', 180: 'S', 270: 'W' };
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  const first = Math.ceil((compass.card - SPAN) / 5) * 5;
  for (let a = first; a <= compass.card + SPAN; a += 5) {
    const d = a - compass.card, x = X(d), deg = (a % 360 + 360) % 360;
    const fade = Math.cos(d / SPAN * Math.PI / 2);
    ctx.globalAlpha = 0.35 + 0.65 * fade;
    ctx.strokeStyle = '#e8e8e8'; ctx.lineWidth = deg % 10 ? 1 : 1.6;
    ctx.beginPath(); ctx.moveTo(x, y0 + hgt); ctx.lineTo(x, y0 + hgt - (deg % 10 ? hgt * 0.16 : hgt * 0.28)); ctx.stroke();
    if (deg % 30 === 0) {
      const txt = NAMES[deg] || String(deg / 10);
      ctx.fillStyle = NAMES[deg] ? '#ffd23a' : '#f0f0f0';
      ctx.font = `700 ${Math.round(hgt * (NAMES[deg] ? 0.46 : 0.38) * (0.6 + 0.4 * fade))}px system-ui,sans-serif`;
      ctx.fillText(txt, x, y0 + hgt * 0.36);
    }
  }
  ctx.globalAlpha = 1;
  // lubber line
  ctx.strokeStyle = '#ff5a3a'; ctx.lineWidth = 2;
  ctx.beginPath(); ctx.moveTo(cx, y0 - 1); ctx.lineTo(cx, y0 + hgt + 1); ctx.stroke();
  // glass highlight
  const gl = ctx.createLinearGradient(0, y0, 0, y0 + hgt);
  gl.addColorStop(0, 'rgba(255,255,255,0.16)'); gl.addColorStop(0.4, 'rgba(255,255,255,0.02)'); gl.addColorStop(1, 'rgba(255,255,255,0)');
  ctx.fillStyle = gl; ctx.fillRect(x0, y0, w, hgt);
  ctx.restore();
}

function drawCockpit() {"""

DRAW_OLD = "  drawAlt(W / 2 + sp, cy, r, g.y);\n"
DRAW_NEW = DRAW_OLD + "  drawCompass(W / 2 + sp, podT + r * 0.06, r);\n"


def patch(path):
    s = open(path, encoding='utf-8').read()
    if MARK in s:
        return 'already has it'
    for old in ('\nfunction drawCockpit() {', DRAW_OLD):
        if s.count(old) != 1:
            sys.exit(f'{path}: expected one {old.strip()!r}, found {s.count(old)}')
    s = s.replace('\nfunction drawCockpit() {', '\n' + COMPASS_JS, 1).replace(DRAW_OLD, DRAW_NEW, 1)
    s = s.replace('variometer and yaw string', 'variometer, compass and yaw string', 1)  # search tag
    open(path, 'w', encoding='utf-8').write(s)
    return 'added'


for p in PAGES:
    print(f'{p}: {patch(os.path.join(ROOT, p))}')
