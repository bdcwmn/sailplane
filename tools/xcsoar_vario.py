#!/usr/bin/env python3
"""Make the vario sound follow XCSoar's default vario tone, in every desktop page.

XCSoar (open-source gliding computer, src/Audio/VarioSynthesiser and VarioSettings) maps the
climb rate, clamped to +-5 m/s, to a sine tone: 500 Hz at zero, rising linearly to 1500 Hz at
+5 m/s and falling to 200 Hz at -5 m/s. While climbing the tone is cut into beeps, two thirds
on and one third off, with a period of 600 ms just above zero shortening linearly to 150 ms
at +5 m/s. At zero and below the tone is steady. Its dead band (silence from -0.3 to +0.1 m/s)
is off by default; here D (or the iPhone menu) turns it on. Only the numbers are taken; the
code is our own.

Beep timing runs on the audio clock, so it is real time whatever the time warp.

Two steps (the tone, then the dead band option), each by exact text; a page that already has
a step skips it. Then rerun tools/make_iphone.py.

    python3 tools/xcsoar_vario.py
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = ['sailplane.html', 'RVSS_sailplane.html', 'TSA_sailplane.html', 'YYJ_sailplane.html',
         'RVSS_HR_sailplane.html', 'TSA_HR_sailplane.html', 'YYJ_HR_sailplane.html']

OLD = """function updateAudio() {
  if (!ac) return;
  let target = 0, freq = 400;
  const v = g.vario;
  if (soundOn && state === 'fly' && !paused) {
    if (v > 0.2) { freq = 520 + v * 130; target = ((simT * (1.6 + v * 0.8)) % 1) < 0.55 ? 0.07 : 0; }
    else if (v < -2) { freq = 320 + v * 15; target = 0.035; }
  }
  osc.frequency.setTargetAtTime(freq, ac.currentTime, 0.03);
  gain.gain.setTargetAtTime(target, ac.currentTime, 0.012);
}"""

NEW = """// XCSoar's default vario tone: climb rate clamped to +-5 m/s; 500 Hz at zero, up to 1500 Hz at
// +5 and down to 200 Hz at -5; climbing beeps 2/3 on, 1/3 off, the period shortening from
// 600 ms near zero to 150 ms at +5; a steady tone at zero and below. Timed on the audio clock.
let beepPh = 0, audioT = 0;
function updateAudio() {
  if (!ac) return;
  const now = ac.currentTime, dt = clamp(now - audioT, 0, 0.1);
  audioT = now;
  const v = clamp(g.vario, -5, 5), freq = v > 0 ? 500 + v * 200 : 500 + v * 60;
  let target = 0;
  if (soundOn && state === 'fly' && !paused) {
    if (v > 0) { beepPh = (beepPh + dt / (0.15 + (5 - v) * 0.09)) % 1; target = beepPh < 2 / 3 ? 0.06 : 0; }
    else { beepPh = 0; target = 0.06; }
  }
  osc.frequency.setTargetAtTime(freq, now, 0.008);
  gain.gain.setTargetAtTime(target, now, 0.005);
}"""

HELP_OLD = 'Vario sound: beeps in lift, low tone in strong sink'
HELP_NEW = 'Vario sound (as XCSoar): beeps in lift, higher and faster the stronger it is; a steady tone at zero and in sink, lower the faster you sink'


DEAD = [
    ('let beepPh = 0, audioT = 0;',
     'let beepPh = 0, audioT = 0, deadBand = false;  // D: XCSoar\'s dead band, quiet from -0.3 to +0.1 m/s'),
    ("    if (v > 0) { beepPh",
     "    if (deadBand && v >= -0.3 && v <= 0.1) beepPh = 0;\n    else if (v > 0) { beepPh"),
    ("  else if (l === 's') {",
     "  else if (l === 'd') deadBand = !deadBand;\n  else if (l === 's') {"),
    (HELP_NEW + '</td></tr>',
     HELP_NEW + '</td></tr>\n          <tr><td><kbd>D</kbd></td><td>Vario dead band (as XCSoar, off at first): the sound goes quiet'
     ' from −0.3 to +0.1 m/s (−0.6 to +0.2 kt), so it does not drone in still air</td></tr>'),
]
STEPS = [('let beepPh', [(OLD, NEW), (HELP_OLD, HELP_NEW)]), ('deadBand', DEAD)]


def patch(path):
    s = open(path, encoding='utf-8').read()
    done = []
    for mark, reps in STEPS:
        if mark in s:
            continue
        for old, new in reps:
            if s.count(old) != 1:
                sys.exit(f'{path}: expected one {old[:40]!r}..., found {s.count(old)}')
            s = s.replace(old, new, 1)
        done.append(mark)
    open(path, 'w', encoding='utf-8').write(s)
    return f'patched {done}' if done else 'already has it'


for p in PAGES:
    print(f'{p}: {patch(os.path.join(ROOT, p))}')
