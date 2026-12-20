"""Make the iPhone / iPad versions in iphone/: touch controls, landscape layout, and a
service worker so they run offline once the app has been opened online.

    python3 tools/make_iphone.py

Reads sailplane.html, RVSS_sailplane.html, TSA_sailplane.html, YYJ_sailplane.html, YYC_sailplane.html
and the four *_HR_sailplane.html pages, and writes
  iphone/index.html            launcher: pick a site; shows when it is saved for offline use
  iphone/sailplane.html, rvss.html, tsa.html, yyj.html, yyc.html
  iphone/rvss_hr.html, tsa_hr.html, yyj_hr.html, yyc_hr.html   (satellite imagery, 4-8 MB each)
The ordinary pages are saved when the app is installed. The HR pages are too big to download
with every update, so each is saved the first time it is opened, and kept until it changes.
  iphone/manifest.webmanifest, iphone/sw.js, iphone/icon-180.png, icon-192.png, icon-512.png
Serve iphone/ over HTTPS (GitHub Pages, say): service workers need HTTPS (or localhost).
Patches by exact text; each replacement must match exactly once. Rerun after changing a page.
"""
import hashlib, json, math, os, re, struct, zlib

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.join(here, '..')
out = os.path.join(root, 'iphone')
os.makedirs(out, exist_ok=True)

PAGES = [  # source, output, launcher title, launcher blurb
    ('sailplane.html', 'sailplane.html', 'Sailplane', 'Rolling hills, ridges and thermals. The original.'),
    ('RVSS_sailplane.html', 'rvss.html', 'RVSS · Kars, Ontario', 'Rideau Valley Soaring School, the Rideau River and the Eardley Escarpment.'),
    ('TSA_sailplane.html', 'tsa.html', 'TSA · Taipei Songshan', 'The Taipei basin, its rivers, and Yangmingshan to the north.'),
    ('YYJ_sailplane.html', 'yyj.html', 'YYJ · Victoria, BC', 'The Saanich Peninsula, Saanich Inlet and the Malahat ridge.'),
    ('YYC_sailplane.html', 'yyc.html', 'YYC · Calgary, AB', 'The prairie, the foothills and the front ranges of the Rockies.'),
]
HR_PAGES = [  # the same sites with 10 m Sentinel-2 imagery: saved on first open, not on install
    ('RVSS_HR_sailplane.html', 'rvss_hr.html', 'RVSS HR', '6.8 MB'),
    ('TSA_HR_sailplane.html', 'tsa_hr.html', 'TSA HR', '7.6 MB'),
    ('YYJ_HR_sailplane.html', 'yyj_hr.html', 'YYJ HR', '4.4 MB'),
    ('YYC_HR_sailplane.html', 'yyc_hr.html', 'YYC HR', '8.2 MB'),
]
HR_CACHE = 'hr-imagery'   # not 'sailplane-…': an app update must not delete these

HEAD = """<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no,viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="Sailplane">
<meta name="theme-color" content="#0b0f15">
<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="icon-180.png">"""

CSS = """  /* ---- iPhone / iPad: touch controls, notch, short landscape screens ---- */
  html,body{touch-action:none;overscroll-behavior:none;-webkit-user-select:none;user-select:none;-webkit-touch-callout:none;-webkit-tap-highlight-color:transparent}
  #help .card{-webkit-user-select:text;user-select:text;touch-action:pan-y}
  #help,#splash{z-index:30}
  #helpBtn{display:none}
  .tb{position:fixed;z-index:5;display:flex;align-items:center;justify-content:center;padding:0;margin:0;
    border:1px solid rgba(255,255,255,.4);background:rgba(14,18,26,.42);color:#fff;touch-action:none;cursor:pointer}
  .tb.on{background:rgba(255,207,74,.5);border-color:#ffcf4a}
  .tb svg{width:42%;height:42%;fill:currentColor}
  #tLeft,#tRight{width:84px;height:84px;border-radius:50%;bottom:calc(12px + env(safe-area-inset-bottom))}
  #tLeft{left:calc(12px + env(safe-area-inset-left))}
  #tRight{right:calc(12px + env(safe-area-inset-right))}
  #tMenu,#tLook{height:44px;min-width:58px;padding:0 14px;border-radius:22px;font:600 16px system-ui,sans-serif;bottom:calc(110px + env(safe-area-inset-bottom))}
  #tMenu{left:calc(12px + env(safe-area-inset-left))}
  #tLook{right:calc(12px + env(safe-area-inset-right))}
  #tLook svg{width:18px;height:18px;margin-right:6px}
  #tBrake{height:44px;min-width:58px;padding:0 14px;border-radius:22px;font:600 16px system-ui,sans-serif;
    left:calc(12px + env(safe-area-inset-left));bottom:calc(166px + env(safe-area-inset-bottom))}
  #tBrake.on{background:rgba(47,125,225,.6);border-color:#7fb2ff}
  #menu{position:fixed;inset:0;z-index:25;display:none;align-items:center;justify-content:center;background:rgba(4,8,14,.62);
    padding:max(10px,env(safe-area-inset-top)) max(10px,env(safe-area-inset-right)) max(10px,env(safe-area-inset-bottom)) max(10px,env(safe-area-inset-left))}
  #menu.open{display:flex}
  #menu .card{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px;width:100%;max-width:560px;max-height:100%;overflow:auto;
    background:#141a22;border:1px solid #3a4250;border-radius:12px;padding:12px;box-shadow:0 20px 60px rgba(0,0,0,.5)}
  #menu button,#menu a{height:48px;border-radius:10px;border:1px solid #3a4250;background:#222a35;color:#fff;font:600 15px system-ui,sans-serif;
    display:flex;align-items:center;justify-content:center;text-decoration:none;cursor:pointer}
  #menu button.on{border-color:#ffcf4a;color:#ffcf4a}
  #rotate{display:none;position:fixed;inset:0;z-index:50;background:#0b0f15;color:#dde6ef;flex-direction:column;align-items:center;justify-content:center;
    text-align:center;padding:24px;font:18px/1.5 system-ui,sans-serif}
  #rotate svg{width:72px;height:72px;margin-bottom:14px;fill:none;stroke:#ffcf4a;stroke-width:3}
  @media (orientation:portrait) and (pointer:coarse){#rotate{display:flex}}
  @media (max-height:500px){
    #splash{font-size:14px;padding:max(8px,env(safe-area-inset-top)) max(8px,env(safe-area-inset-right)) 8px max(8px,env(safe-area-inset-left))}
    #splash .card{padding:14px;gap:10px 18px;max-height:calc(100vh - 16px)}
    #splash img{width:min(200px,32vw)}
    #splash h1{font-size:22px;margin-bottom:4px}
    #splash .txt{flex-basis:300px}
    #help{padding:8px max(8px,env(safe-area-inset-right)) 8px max(8px,env(safe-area-inset-left))}
    #help .card{padding:12px 16px;font-size:14px;max-height:calc(100vh - 16px)}
    #help h2{font-size:20px}
  }
"""

TRI = '<svg viewBox="0 0 10 10"><path d="M{0}"/></svg>'
BODY = """<div id="safeProbe" style="position:fixed;left:0;top:0;visibility:hidden;pointer-events:none;
  padding:env(safe-area-inset-top) env(safe-area-inset-right) env(safe-area-inset-bottom) env(safe-area-inset-left)"></div>
<button class="tb" id="tLeft" aria-label="Turn left">""" + TRI.format('7.5 1 L1.5 5 L7.5 9 Z') + """</button>
<button class="tb" id="tRight" aria-label="Turn right">""" + TRI.format('2.5 1 L8.5 5 L2.5 9 Z') + """</button>
<button class="tb" id="tMenu" aria-label="Menu">☰</button>
<button class="tb" id="tBrake" aria-label="Airbrakes: closed, half, full">Brakes</button>
<button class="tb" id="tLook" aria-label="Hold to look up">""" + TRI.format('1 8 L5 2 L9 8 Z') + """Look</button>
<div id="menu" role="dialog" aria-modal="true" aria-label="Menu">
  <div class="card">
    <button data-act="pause"></button>
    <button data-act="warp"></button>
    <button data-act="map"></button>
    <button data-act="overlay"></button>
    <button data-act="therm"></button>
    <button data-act="units"></button>
    <button data-act="sound"></button>
    <button data-act="dead"></button>
    <button data-act="help">Help</button>
    <button data-act="restart">Restart</button>
    <a href="index.html">All sites</a>
    <button data-act="close">Close</button>
  </div>
</div>
<div id="rotate"><svg viewBox="0 0 48 48"><rect x="14" y="4" width="20" height="40" rx="4"/><path d="M6 30 a18 18 0 0 0 18 14 M24 44 l-5 -3 M24 44 l-4 4"/></svg>
  Turn your phone sideways to fly.</div>
"""

SAFE_JS = """
// iPhone notch and home bar: read the safe-area insets from a hidden probe
const SAFE = { l: 0, r: 0, t: 0, b: 0 };
function readSafe() {
  const cs = getComputedStyle(document.getElementById('safeProbe'));
  SAFE.l = parseFloat(cs.paddingLeft) || 0; SAFE.r = parseFloat(cs.paddingRight) || 0;
  SAFE.t = parseFloat(cs.paddingTop) || 0; SAFE.b = parseFloat(cs.paddingBottom) || 0;
}
readSafe();
addEventListener('resize', () => { readSafe(); setTimeout(readSafe, 300); });
"""

TOUCH_JS = """/* ---------------- touch controls (iPhone / iPad) ---------------- */
let menuOpen = false;
function restart() { resetWorld(); resetGlider(); state = 'start'; paused = false; splashEl.classList.add('open'); }
const hasOverlay = typeof showOverlay !== 'undefined';
function press(id, fn) {
  document.getElementById(id).addEventListener('pointerdown', e => { e.preventDefault(); e.stopPropagation(); fn(); });
}
// a turn button starts a turn that way; either one, tapped during a turn, flies straight
function touchTurn(dir) {
  if (state === 'start') { launch(); return; }
  if (state !== 'fly') return;
  if (turning) turning = false; else { turnDir = dir; turning = true; }
}
press('tLeft', () => touchTurn(-1));
press('tRight', () => touchTurn(1));
{
  const b = document.getElementById('tLook');
  b.addEventListener('pointerdown', e => { e.preventDefault(); e.stopPropagation(); lookUpHeld = true; try { b.setPointerCapture(e.pointerId); } catch (_) {} });
  for (const ev of ['pointerup', 'pointercancel', 'lostpointercapture']) b.addEventListener(ev, () => { lookUpHeld = false; });
}
const menuEl = document.getElementById('menu');
function setMenu(on) { menuOpen = on; menuEl.classList.toggle('open', on); if (on) { lookUpHeld = false; refreshMenu(); } }
press('tMenu', () => setMenu(true));
// airbrakes: each tap moves the lever a step, closed, half, full, closed
press('tBrake', () => { spoiler = spoiler >= 1 ? 0 : spoiler + 0.5; });
if (!hasOverlay) menuEl.querySelector('[data-act=overlay]').remove();
function refreshMenu() {
  const set = (a, txt, on) => { const b = menuEl.querySelector(`[data-act=${a}]`); if (b) { b.textContent = txt; b.classList.toggle('on', !!on); } };
  set('pause', paused ? 'Resume' : 'Pause', paused);
  set('warp', `Time warp ${warp}×`, warp > 1);
  set('map', `Map ${showMap ? 'on' : 'off'}`, showMap);
  if (hasOverlay) set('overlay', `Overlay ${showOverlay ? 'on' : 'off'}`, showOverlay);
  set('therm', `Thermals ${showThermals ? 'shown' : 'hidden'}`, showThermals);
  set('units', imperial ? 'Units: ft, kt' : 'Units: m, km/h', false);
  set('sound', `Vario sound ${soundOn ? 'on' : 'off'}`, soundOn);
  set('dead', `Quiet near zero ${deadBand ? 'on' : 'off'}`, deadBand);
}
menuEl.addEventListener('click', e => {
  const b = e.target.closest('[data-act]');
  if (!b) { if (e.target === menuEl) setMenu(false); return; }
  switch (b.dataset.act) {
    case 'pause': paused = !paused; break;
    case 'warp': warp = warp >= 8 ? 1 : warp * 2; break;
    case 'map': showMap = !showMap; break;
    case 'overlay': if (hasOverlay) showOverlay = !showOverlay; break;
    case 'therm': showThermals = !showThermals; break;
    case 'units': imperial = !imperial; break;
    case 'sound': soundOn = !soundOn; initAudio(); if (ac && ac.state === 'suspended') ac.resume(); break;
    case 'dead': deadBand = !deadBand; break;
    case 'help': setMenu(false); setHelp(true); return;
    case 'restart': setMenu(false); restart(); return;
    case 'close': setMenu(false); return;
  }
  refreshMenu();
});
// an app update may reload the page only when no flight would be lost (see SW_REG)
window.safeToReload = () => state !== 'fly' && state !== 'roll' && !menuOpen && !showHelp;
// light up the button of the turn in progress
const tL = document.getElementById('tLeft'), tR = document.getElementById('tRight'), tLk = document.getElementById('tLook');
const tB = document.getElementById('tBrake');
function touchUI() {
  tL.classList.toggle('on', state === 'fly' && turning && turnDir < 0);
  tR.classList.toggle('on', state === 'fly' && turning && turnDir > 0);
  tLk.classList.toggle('on', lookUpHeld);
  tB.classList.toggle('on', spoiler > 0);
  const bt = spoiler >= 1 ? 'Brakes full' : spoiler > 0 ? 'Brakes ½' : 'Brakes';
  if (tB.textContent !== bt) tB.textContent = bt;
}

"""

SW_REG = """<script>
// offline: the service worker keeps every page of the app on the phone after the first visit.
// Updates: the phone looks for a new version at every launch and whenever the app comes back to
// the front. A new worker takes over only once it has saved every file (sw.js: skipWaiting,
// clients.claim); the page then reloads itself, but only when no flight would be lost: on the
// site list, a start screen or after landing (window.safeToReload), never mid-flight.
if ('serviceWorker' in navigator && (location.protocol === 'https:' || /^(localhost|127\\.0\\.0\\.1)$/.test(location.hostname))) {
  const sw = navigator.serviceWorker, hadWorker = !!sw.controller;
  let fresh = false;
  const reloadIfSafe = () => {
    if (!fresh || (window.safeToReload && !window.safeToReload())) return;
    fresh = false;
    try { sessionStorage.setItem('swUpdated', '1'); } catch (e) {}
    location.reload();
  };
  sw.register('sw.js').then(reg => {
    reg.update().catch(() => {});
    document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') reg.update().catch(() => {}); });
  }).catch(() => {});
  sw.addEventListener('controllerchange', () => { if (hadWorker) { fresh = true; reloadIfSafe(); } });  // not on the first install
  setInterval(reloadIfSafe, 1000);  // mid-flight: waits for the start screen or a landing
  try {
    if (sessionStorage.getItem('swUpdated')) {
      sessionStorage.removeItem('swUpdated');
      const t = document.createElement('div');
      t.textContent = 'Updated to the latest version';
      t.style.cssText = 'position:fixed;left:50%;top:calc(52px + env(safe-area-inset-top));transform:translateX(-50%);z-index:60;'
        + 'padding:8px 16px;border-radius:18px;background:rgba(10,14,22,.85);color:#ffcf4a;font:600 14px system-ui,sans-serif;'
        + 'pointer-events:none;transition:opacity .6s';
      document.body.appendChild(t);
      setTimeout(() => { t.style.opacity = '0'; }, 3000);
      setTimeout(() => t.remove(), 3800);
    }
  } catch (e) {}
}
</script>
"""

SPLASH_KEYS = """      <p><b>◀ ▶</b> start a turn that way; tap either one again to fly straight. Hold <b>▲ Look</b> to look up at the clouds.
        <b>Brakes</b> opens the airbrakes for landing. <b>☰</b> has pause, time warp, the map, units, vario sound (and quiet near zero) and help.</p>
      <p class="go">Tap to launch</p>"""

HELP_TOUCH = """    <p><b>On a phone or tablet.</b> Hold it sideways. Tap <b>◀</b> or <b>▶</b> to start a turn that way, and tap either one again to fly straight. Hold <b>▲ Look</b> to look up. <b>Brakes</b> steps the airbrakes closed, half, full. <b>☰</b> opens the menu: pause, time warp, map, overlay, thermal markers, units, vario sound, quiet near zero (the vario dead band), help and restart. Tapping the view also starts or stops a turn.</p>
"""


def make_page(src, dst):
    s = open(os.path.join(root, src)).read()

    def rep(old, new):
        nonlocal s
        n = s.count(old); assert n == 1, (src, n, old[:70]); s = s.replace(old, new)

    def rep_re(pat, new):
        nonlocal s
        s, n = re.subn(pat, lambda m: new, s, flags=re.S); assert n == 1, (src, n, pat)

    rep('<meta name="viewport" content="width=device-width,initial-scale=1">', HEAD)
    rep('</style>', CSS + '</style>')
    rep('<button id="helpBtn" title="Help (H)">? Help</button>', '<button id="helpBtn" title="Help (H)">? Help</button>\n' + BODY)
    rep_re(r'      <p><kbd>←</kbd> turn left.*?<p class="go">Click or press any key to launch</p>', SPLASH_KEYS)
    rep('    <div class="grid">', HELP_TOUCH + '    <div class="grid">')
    rep("addEventListener('resize', resize);", "addEventListener('resize', resize);" + SAFE_JS)
    # bigger gauges on a short landscape screen; HUD and map clear of the notch
    rep('const pt = H * 0.72;', 'const pt = H * (H < 500 ? 0.66 : 0.72);')
    rep('hudBox(12, 12, lines);', 'hudBox(12 + SAFE.l, 12, lines);')
    rep('Math.min(240, W * 0.24)', 'Math.min(240, W * 0.24, H * 0.36)')
    s, n = re.subn(r'x0 = W - (MS|MW) - 12, y0 = 12;', lambda m: f'x0 = W - {m.group(1)} - 12 - SAFE.r, y0 = 12;', s); assert n == 1, (src, 'map x0')
    rep('Press R to fly again', 'Tap to fly again')
    rep("  else if (state === 'fly') turning = !turning;", "  else if (state === 'fly') turning = !turning;\n  else if (state === 'landed') restart();")
    rep('if (!paused && !showHelp) {', 'if (!paused && !showHelp && !menuOpen) {')
    rep('/* ---------------- main loop ---------------- */', TOUCH_JS + '/* ---------------- main loop ---------------- */')
    rep('  drawMap();\n', '  drawMap();\n  touchUI();\n')
    rep('</body>', SW_REG + '</body>')
    open(os.path.join(out, dst), 'w').write(s)
    return s


# ---------- icons: a white glider on a sky gradient, drawn with 4x4 supersampling ----------
def png(path, size):
    def inside(px, py, poly):
        c = False
        for i in range(len(poly)):
            (x1, y1), (x2, y2) = poly[i], poly[i - 1]
            if (y1 > py) != (y2 > py) and px < (x2 - x1) * (py - y1) / (y2 - y1) + x1: c = not c
        return c
    # in a 0..1 square: long thin wings, fuselage, tail
    shapes = [
        [(0.04, 0.47), (0.50, 0.42), (0.96, 0.47), (0.96, 0.50), (0.50, 0.475), (0.04, 0.50)],
        [(0.47, 0.30), (0.50, 0.26), (0.53, 0.30), (0.515, 0.80), (0.485, 0.80)],
        [(0.40, 0.78), (0.60, 0.78), (0.60, 0.805), (0.40, 0.805)],
    ]
    rows = []
    for y in range(size):
        row = bytearray([0])
        t = y / (size - 1)
        sky = [int(40 + 60 * t), int(90 + 80 * t), int(170 + 60 * t)]
        for x in range(size):
            hit = 0
            for sy in range(4):
                for sx in range(4):
                    px, py = (x + (sx + .5) / 4) / size, (y + (sy + .5) / 4) / size
                    if any(inside(px, py, sh) for sh in shapes): hit += 1
            a = hit / 16
            row += bytes(int(sky[k] * (1 - a) + 255 * a) for k in range(3))
        rows.append(bytes(row))
    raw = zlib.compress(b''.join(rows), 9)
    chunk = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', size, size, 8, 2, 0, 0, 0))
                           + chunk(b'IDAT', raw) + chunk(b'IEND', b''))


for sz in (180, 192, 512):
    p = os.path.join(out, f'icon-{sz}.png')
    if not os.path.exists(p): png(p, sz)

json.dump({'name': 'Sailplane', 'short_name': 'Sailplane', 'start_url': './', 'scope': './', 'display': 'fullscreen',
           'orientation': 'landscape', 'background_color': '#0b0f15', 'theme_color': '#0b0f15',
           'icons': [{'src': f'icon-{s}.png', 'sizes': f'{s}x{s}', 'type': 'image/png'} for s in (180, 192, 512)]},
          open(os.path.join(out, 'manifest.webmanifest'), 'w'), indent=1)

cards = '\n'.join(f'    <a class="site" href="{d}"><b>{t}</b><span>{b}</span></a>' for _, d, t, b in PAGES)
site_of = {d: (t, b) for _, d, t, b in PAGES}
hr_cards = '\n'.join(f'    <a class="site" href="{d}"><b>{site_of[d.replace("_hr", "")][0]} · HR</b>'
                     f'<span>{site_of[d.replace("_hr", "")][1]}</span><small data-hr="{d}">{mb}, downloads when opened</small></a>'
                     for _, d, _, mb in HR_PAGES)
open(os.path.join(out, 'index.html'), 'w').write(f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
{HEAD}
<title>Sailplane</title>
<style>
  :root{{color-scheme:dark}}
  html,body{{margin:0;min-height:100%;background:#0b0f15;color:#dde6ef;font:16px/1.45 system-ui,-apple-system,sans-serif;-webkit-tap-highlight-color:transparent}}
  main{{max-width:760px;margin:0 auto;padding:max(16px,env(safe-area-inset-top)) max(16px,env(safe-area-inset-right)) max(16px,env(safe-area-inset-bottom)) max(16px,env(safe-area-inset-left))}}
  h1{{margin:4px 0 2px;font-size:26px;color:#fff}}
  .sub{{margin:0 0 14px;color:#9aa6b4}}
  .list{{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,320px),1fr));gap:10px}}
  .site{{display:block;padding:14px 16px;border-radius:12px;background:#141a22;border:1px solid #3a4250;color:inherit;text-decoration:none}}
  .site:active{{background:#1d2530}}
  .site b{{display:block;color:#fff;font-size:18px}}
  .site span{{color:#9aa6b4;font-size:14px}}
  #off{{margin:14px 0 0;font-size:14px;color:#9aa6b4}}
  #off.ok{{color:#7dff8a}}
  .how{{margin-top:10px;font-size:14px;color:#9aa6b4}}
  h2{{margin:22px 0 2px;font-size:19px;color:#fff}}
  .site small{{display:block;margin-top:2px;font-size:13px;color:#9aa6b4}}
  .site small.ok{{color:#7dff8a}}
</style>
</head>
<body>
<main>
  <h1>Sailplane</h1>
  <p class="sub">A glider simulator. Pick where to fly; hold the phone sideways.</p>
  <div class="list">
{cards}
  </div>
  <p id="off">Checking offline storage…</p>
  <h2>High resolution</h2>
  <p class="sub">The same sites draped in 10 m satellite imagery. Each is a large download, saved
    on the phone the first time you open it; after that it works without Wi-Fi too. The imagery
    needs about 300 MB of memory: best on a recent iPhone or iPad.</p>
  <div class="list">
{hr_cards}
  </div>
  <p class="how">To keep it on the iPhone: in Safari, tap Share, then <b>Add to Home Screen</b>. Open it once from the home screen while online; after that it flies without Wi-Fi.</p>
</main>
{SW_REG}<script>
// show whether every page is saved for offline use yet
const FILES = {json.dumps([d for _, d, _, _ in PAGES])};
const off = document.getElementById('off');
let tries = 0;
async function check() {{
  if (!('serviceWorker' in navigator) || !window.caches) {{ off.textContent = 'This browser cannot save the app for offline use.'; return; }}
  if (!/^https:$/.test(location.protocol) && !/^(localhost|127\\.0\\.0\\.1)$/.test(location.hostname)) {{ off.textContent = 'Offline use needs the app served over HTTPS.'; return; }}
  let have = 0;
  for (const f of FILES) if (await caches.match(f, {{ ignoreSearch: true }})) have++;
  if (have === FILES.length) {{ off.textContent = '✓ Saved on this device: works without Wi-Fi.'; off.className = 'ok'; return; }}
  off.textContent = `Saving for offline use… ${{have}} of ${{FILES.length}}`;
  if (++tries < 120) setTimeout(check, 1000);
}}
check();
// which HR pages are saved (any version: an older one still flies offline)
async function checkHR() {{
  if (!window.caches) return;
  const c = await caches.open('{HR_CACHE}'), keys = (await c.keys()).map(r => new URL(r.url).pathname.split('/').pop());
  for (const el of document.querySelectorAll('[data-hr]'))
    if (keys.includes(el.dataset.hr)) {{ el.textContent = '✓ Saved on this device'; el.className = 'ok'; }}
}}
checkHR();
</script>
</body>
</html>
""")

for src, dst, _, _ in PAGES + HR_PAGES:
    make_page(src, dst)
HR = {d: hashlib.sha256(open(os.path.join(out, d), 'rb').read()).hexdigest()[:12] for _, d, _, _ in HR_PAGES}

# service worker: the cache name carries a hash of the app's files, so a rebuild replaces the old cache
FILES = ['./', 'index.html'] + [d for _, d, _, _ in PAGES] + ['manifest.webmanifest', 'icon-180.png', 'icon-192.png', 'icon-512.png']
h = hashlib.sha256()
for f in FILES[1:]: h.update(open(os.path.join(out, f), 'rb').read())
h.update(json.dumps(HR).encode())   # a changed HR page also makes a new worker, which fetches it anew
open(os.path.join(out, 'sw.js'), 'w').write(f"""// Sailplane service worker: keeps the whole app on the device so it runs offline.
// Made by tools/make_iphone.py; the cache name changes whenever any file changes.
const CACHE = 'sailplane-{h.hexdigest()[:12]}';
const FILES = {json.dumps(FILES)};
// HR pages: saved in their own cache the first time each is opened, under name?v=<hash of the page>
const HR_CACHE = '{HR_CACHE}';
const HR = {json.dumps(HR)};

self.addEventListener('install', e => {{
  e.waitUntil(caches.open(CACHE)
    .then(c => c.addAll(FILES.map(f => new Request(f, {{ cache: 'reload' }}))))
    .then(() => self.skipWaiting()));
}});

self.addEventListener('activate', e => {{
  e.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k.startsWith('sailplane-') && k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
}});

// an HR page: the saved copy of this version, else download and save it (dropping older
// versions), else, offline, any older version that is still saved
async function hrPage(name) {{
  const c = await caches.open(HR_CACHE), key = new URL(name + '?v=' + HR[name], self.registration.scope).href;
  const hit = await c.match(key);
  if (hit) return hit;
  const old = (await c.keys()).filter(r => new URL(r.url).pathname.endsWith('/' + name));
  try {{
    const r = await fetch(new Request(name, {{ cache: 'reload' }}));
    if (r.ok) {{ await c.put(key, r.clone()); for (const o of old) await c.delete(o); }}
    return r;
  }} catch (err) {{
    if (old.length) return c.match(old[0]);
    return new Response(`<!DOCTYPE html><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Not saved yet</title><body style="margin:0;padding:24px;background:#0b0f15;color:#dde6ef;font:17px/1.5 system-ui,sans-serif">
<h1 style="font-size:22px;color:#fff">Not saved on this device yet</h1>
<p>The high-resolution sites download the first time they are opened. Open this one once with
a connection; after that it flies without Wi-Fi.</p><p><a href="index.html" style="color:#7fb2ff">All sites</a></p>`,
      {{ status: 503, headers: {{ 'Content-Type': 'text/html; charset=utf-8' }} }});
  }}
}}

// cache first: the saved copy answers at once, with or without a network
self.addEventListener('fetch', e => {{
  if (e.request.method !== 'GET') return;
  const name = new URL(e.request.url).pathname.split('/').pop();
  if (HR[name]) {{ e.respondWith(hrPage(name)); return; }}
  e.respondWith(caches.open(CACHE).then(c => c.match(e.request, {{ ignoreSearch: true }})).then(r => r || fetch(e.request)));
}});
""")
print('ok', sorted(os.listdir(out)), 'cache', h.hexdigest()[:12])
