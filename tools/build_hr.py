"""Make a high-resolution imagery page (<CODE>_HR_sailplane.html) from a site page.

Usage:  python3 tools/build_hr.py SITE ORTHO_DIR        (SITE: yyj, tsa, rvss)

Reads <CODE>_sailplane.html and ORTHO_DIR/ortho.json (from tools/site_ortho.py) and writes
<CODE>_HR_sailplane.html: the same simulator, with the satellite image draped over the terrain.
Patches the page by exact text, so after changing the site page or build_site.py this may need
updating too.
"""
import json, os, sys

SITES = {
    'yyj': dict(src='YYJ_sailplane.html', out='YYJ_HR_sailplane.html', code='YYJ'),
    'tsa': dict(src='TSA_sailplane.html', out='TSA_HR_sailplane.html', code='TSA'),
    'rvss': dict(src='RVSS_sailplane.html', out='RVSS_HR_sailplane.html', code='RVSS'),
    'yyc': dict(src='YYC_sailplane.html', out='YYC_HR_sailplane.html', code='YYC'),
}
site = sys.argv[1]; C = SITES[site]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
page = open(os.path.join(ROOT, C['src']), encoding='utf-8').read()
O = json.load(open(os.path.join(sys.argv[2], 'ortho.json')))

CREDIT = ('Imagery: Sentinel-2 cloudless 2024 (https://s2maps.eu) by EOX IT Services GmbH, '
          'contains modified Copernicus Sentinel data 2024, CC BY-NC-SA 4.0.')


def sub(old, new, count=1):
    global page
    n = page.count(old)
    assert n == count, (n, old[:80])
    page = page.replace(old, new)


code = C['code']
sub(f'<title>Sailplane — {code}</title>', f'<title>Sailplane — {code} HR</title>')
sub(f'<h1 id="splashTitle">Sailplane — {code}</h1>', f'<h1 id="splashTitle">Sailplane — {code} HR</h1>')
sub('with drifting cumulus clouds,', 'with 10 m Sentinel-2 satellite imagery draped over the terrain, drifting cumulus clouds,')
sub('The terrain and land cover are real;', 'The terrain, land cover and the satellite picture of the ground are real;')
sub('<b>Where you are.</b> Real terrain and land cover around',
    '<b>Where you are.</b> Real terrain, land cover and satellite imagery (10 m, summer 2024) around')
sub('© OpenStreetMap contributors, ODbL.</p>', '© OpenStreetMap contributors, ODbL. ' + CREDIT + '</p>')

# ---- load the imagery: blocks, their smaller (mip) levels, and mean colours per 125 m cell ----
tiles = [dict(x=t['x'], z1=t['z1'], w=t['w'], h=t['h'], d=t['d']) for t in O['tiles']]
LOAD = '''const lc = await gunzip(LANDCOVER_DATA);
/* ---------------- satellite imagery ----------------
   Sentinel-2 cloudless 2024 (EOX), warped onto the local grid at OR_RES m per pixel, cut into
   OR_BLOCK m squares from the south-west corner, row by row northwards. Each block image has a
   little overlap; (x, z1) is the local position of its top-left (north-west) corner. */
const OR_RES = %(res)d, OR_BLOCK = %(block)d, OR_NX = %(nx)d, OR_NZ = %(nz)d;
const ORTHO = %(tiles)s;
const orBlocks = await Promise.all(ORTHO.map(async t => {
  const im = new Image(); im.src = t.d; await im.decode();
  // smaller copies for distant ground (mip levels): 10, 20, 40, 80, 160 m per pixel
  const lv = [im]; let w = t.w, h = t.h;
  for (let L = 1; L <= 4; L++) {
    w = Math.max(1, Math.round(w / 2)); h = Math.max(1, Math.round(h / 2));
    const cv = document.createElement('canvas'); cv.width = w; cv.height = h;
    const cx = cv.getContext('2d'); cx.imageSmoothingQuality = 'high'; cx.drawImage(lv[L - 1], 0, 0, w, h);
    lv.push(cv);
  }
  return { x: t.x, z1: t.z1, w: t.w, lv };
}));
for (const t of ORTHO) t.d = null;
function orBlockAt(x, z) {
  const i = Math.floor((x - HM_OX) / OR_BLOCK), j = Math.floor((z - HM_OZ) / OR_BLOCK);
  return i >= 0 && i < OR_NX && j >= 0 && j < OR_NZ ? orBlocks[j * OR_NX + i] : null;
}
// mean image colour of each 125 m cell (same indexing as the heights), for distant ground and the map
const orCol = new Uint8Array(HM_NX * HM_NZ * 3);
{
  const cv = document.createElement('canvas'); cv.width = HM_NX; cv.height = HM_NZ;
  const cx = cv.getContext('2d'); cx.imageSmoothingQuality = 'high';
  for (let k = 0; k < ORTHO.length; k++) {
    const t = ORTHO[k], b = orBlocks[k];
    cx.drawImage(b.lv[2], (t.x - HM_OX + HM_S / 2) / HM_S, (HM_Z1 + HM_S / 2 - t.z1) / HM_S, t.w * OR_RES / HM_S, t.h * OR_RES / HM_S);
  }
  const px = cx.getImageData(0, 0, HM_NX, HM_NZ).data;
  for (let j = 0; j < HM_NZ; j++) for (let i = 0; i < HM_NX; i++) {
    const o = ((HM_NZ - 1 - j) * HM_NX + i) * 4, q = (j * HM_NX + i) * 3;
    orCol[q] = px[o]; orCol[q + 1] = px[o + 1]; orCol[q + 2] = px[o + 2];
  }
}''' % dict(res=O['res'], block=O['block'], nx=O['nx'], nz=O['nz'], tiles=json.dumps(tiles, separators=(',', ':')))
sub('const lc = await gunzip(LANDCOVER_DATA);', LOAD)

# ---- ground colour: the image's mean colour over the cell ----
i0 = page.index('// colour from land cover; farmland gets a patchwork of crops, hay and bare soil')
i1 = page.index('/* ---------------- map (pre-rendered)')
page = page[:i0] + '''// colour from the satellite image: its mean over a square of side s around (x, z)
function groundColor(x, z, s = 125) {
  const n = Math.max(1, Math.round(s / 125)), r = [0, 0, 0];
  for (let a = 0; a < n; a++) for (let b = 0; b < n; b++) {
    const q = cellIndex(x + (a + 0.5 - n / 2) * 125, z + (b + 0.5 - n / 2) * 125) * 3;
    r[0] += orCol[q]; r[1] += orCol[q + 1]; r[2] += orCol[q + 2];
  }
  const nn = n * n;
  return [r[0] / nn, r[1] / nn, r[2] / nn];
}

''' + page[i1:]
sub('const NEAR = 2, RANGE = 14000;', '''const NEAR = 2, RANGE = 14000;
// atlas for the lit patches of photo drawn each frame (see render)
const ATLAS = 2048, atlasCv = document.createElement('canvas');
atlasCv.width = atlasCv.height = ATLAS;
const atl = atlasCv.getContext('2d');''')
sub('    const c = groundColor(x, z), o = (py * MAP_W + px) * 4;', '    const c = groundColor(x, z, 250), o = (py * MAP_W + px) * 4;')

# ---- terrain cells: gentler shading (the photo has its own light and shade), texture info ----
sub('    let lit = (0.38 + 0.75 * Math.max(0, nd) * (sunLit > 0 ? 1 : 0)) * (0.3 + 0.7 * dayF);',
    '    // the photo already holds the real light and shade, so slopes are only shaded gently\n'
    '    let lit = (0.6 + 0.45 * Math.max(0, nd) * (sunLit > 0 ? 1 : 0)) * (0.3 + 0.7 * dayF);')
sub('''    if (lcAt(x0 + s / 2, z0 + s / 2) !== 80) lit *= 0.95 + 0.1 * hash2(Math.round(x0 / 125), Math.round(z0 / 125));
    let col = groundColor(x0 + s / 2, z0 + s / 2);
    col = [col[0] * lit, col[1] * lit, col[2] * lit];
    col = mixc(col, sc.fog, 1 - Math.exp(-dist / 8000));''',
    '''    let col = groundColor(x0 + s / 2, z0 + s / 2, s);
    const fogA = 1 - Math.exp(-dist / 8000);
    col = [col[0] * lit, col[1] * lit, col[2] * lit];
    col = mixc(col, sc.fog, fogA);''')
sub('''    items.push({ d: dd, t: 0, p: pts, c: rgb(col) });''',
    '''    // the photo goes on top of the flat colour (which fills any cracks between cell sizes).
    // Light and haze are one translucent fill over it: photo * m + fog * fogA
    const blk = fogA < 0.8 ? orBlockAt(x0 + 1, z0 + 1) : null;   // beyond about 13 km the haze hides the detail
    let tx = null;
    if (blk) {
      const m = Math.min(lit, 1) * (1 - fogA), al = 1 - m;
      const ov = al < 0.004 ? null : `rgba(${Math.min(255, sc.fog[0] * fogA / al) | 0},${Math.min(255, sc.fog[1] * fogA / al) | 0},${Math.min(255, sc.fog[2] * fogA / al) | 0},${al.toFixed(3)})`;
      tx = { blk, x0, z0, s, dd, ov };
    }
    items.push({ d: dd, t: 0, p: pts, c: rgb(col), tx });''')

DRAW = r'''  // The photo is draped over each cell as triangles, each drawn with an affine map from the image
  // (close enough to the true perspective at these sizes). First every cell's patch of photo is
  // copied into an atlas and lit and hazed there, so the triangles are drawn opaque: lighting a
  // triangle after drawing it would darken its anti-aliased edges twice and show seams.
  const TEX_PX = 0.7;   // use the smallest image level whose pixels still cover this many screen pixels
  let ax = 0, ay = 0, rowH = 0;
  for (const it of items) {
    const T = it.tx;
    if (!T) continue;
    const b = T.blk, px0 = f * OR_RES / T.dd;
    let L = 0;
    while (L < 4 && (px0 * (1 << L) < TEX_PX || T.s / (OR_RES << L) > 120)) L++;
    const src = b.lv[L], scl = src.width / (b.w * OR_RES);
    const u0 = Math.max(0, Math.floor((T.x0 - b.x) * scl) - 1), u1 = Math.min(src.width, Math.ceil((T.x0 + T.s - b.x) * scl) + 1);
    const v0 = Math.max(0, Math.floor((b.z1 - T.z0 - T.s) * scl) - 1), v1 = Math.min(src.height, Math.ceil((b.z1 - T.z0) * scl) + 1);
    const w = u1 - u0, h = v1 - v0;
    if (w <= 0 || h <= 0) { it.tx = null; continue; }
    if (ax + w > ATLAS) { ax = 0; ay += rowH; rowH = 0; }
    if (ay + h > ATLAS) { it.tx = null; continue; }   // atlas full: this cell keeps its flat colour
    atl.drawImage(src, u0, v0, w, h, ax, ay, w, h);
    if (T.ov) { atl.fillStyle = T.ov; atl.fillRect(ax, ay, w, h); }
    T.scl = scl; T.ou = ax - u0 + (T.x0 - b.x) * scl; T.ov0 = ay - v0 + (b.z1 - T.z0) * scl;
    ax += w; rowH = Math.max(rowH, h);
  }
  function drawTex(T) {
    const s = T.s, scl = T.scl;
    const k = s === 125 ? (T.dd < 300 ? 4 : T.dd < 700 ? 2 : 1) : 1, st = s / k;
    const Q = [];
    for (let b2 = 0; b2 <= k; b2++) for (let a = 0; a <= k; a++) {
      const x = T.x0 + a * st, z = T.z0 + b2 * st, q = cam(x, hAt(x, z), z);
      Q.push(q[2] < NEAR ? null : [f * q[0] / q[2], -f * q[1] / q[2], T.ou + a * st * scl, T.ov0 - b2 * st * scl]);
    }
    // far away a cell is small on screen: one quad, mapped from three of its corners, is enough
    const quad = T.dd > s * 3;
    for (let b2 = 0; b2 < k; b2++) for (let a = 0; a < k; a++) {
      const p0 = Q[b2 * (k + 1) + a], p1 = Q[b2 * (k + 1) + a + 1], p2 = Q[(b2 + 1) * (k + 1) + a + 1], p3 = Q[(b2 + 1) * (k + 1) + a];
      if (!p0 || !p1 || !p2 || !p3) continue;
      if (quad) texPoly(p0, p1, p3, [p0, p1, p2, p3]);
      else { texPoly(p0, p1, p2, [p0, p1, p2]); texPoly(p0, p2, p3, [p0, p2, p3]); }
    }
  }
  // draw the image mapped by the affine transform that takes A, B, C to their screen points,
  // inside the polygon pts
  function texPoly(A, B, C, pts) {
    const du1 = B[2] - A[2], dv1 = B[3] - A[3], du2 = C[2] - A[2], dv2 = C[3] - A[3];
    const det = du1 * dv2 - du2 * dv1;
    if (Math.abs(det) < 1e-9) return;
    const X1 = B[0] - A[0], Y1 = B[1] - A[1], X2 = C[0] - A[0], Y2 = C[1] - A[1];
    if (Math.abs(X1 * Y2 - X2 * Y1) < 0.05) return;            // edge-on: nothing to see
    const ta = (X1 * dv2 - X2 * dv1) / det, tc = (X2 * du1 - X1 * du2) / det;
    const tb = (Y1 * dv2 - Y2 * dv1) / det, td = (Y2 * du1 - Y1 * du2) / det;
    const te = A[0] - ta * A[2] - tc * A[3], tf = A[1] - tb * A[2] - td * A[3];
    // clip to the triangle grown by about half a pixel, so neighbours overlap and leave no gaps
    let cx = 0, cy = 0;
    for (const P of pts) { cx += P[0] / pts.length; cy += P[1] / pts.length; }
    ctx.save();
    ctx.beginPath();
    for (const P of pts) {
      const dx = P[0] - cx, dy = P[1] - cy, g2 = 0.7 / (Math.hypot(dx, dy) + 1e-6);
      ctx.lineTo(P[0] + dx * g2, P[1] + dy * g2);
    }
    ctx.clip();
    ctx.transform(ta, tb, tc, td, te, tf);
    let u0 = 1e9, v0 = 1e9, u1 = -1e9, v1 = -1e9;
    for (const P of pts) { u0 = Math.min(u0, P[2]); u1 = Math.max(u1, P[2]); v0 = Math.min(v0, P[3]); v1 = Math.max(v1, P[3]); }
    u0 = Math.floor(u0) - 1; v0 = Math.floor(v0) - 1; u1 = Math.ceil(u1) + 1; v1 = Math.ceil(v1) + 1;
    ctx.drawImage(atlasCv, u0, v0, u1 - u0, v1 - v0, u0, v0, u1 - u0, v1 - v0);
    ctx.restore();
  }

  items.sort((a, b) => b.d - a.d);'''
sub('  items.sort((a, b) => b.d - a.d);', DRAW)
sub('''      ctx.closePath(); ctx.fill(); ctx.stroke();
    } else if (it.t === 1) {''', '''      ctx.closePath(); ctx.fill(); ctx.stroke();
      if (it.tx) drawTex(it.tx);
    } else if (it.t === 1) {''')

out = os.path.join(ROOT, C['out'])
open(out, 'w', encoding='utf-8').write(page)
print(f'wrote {out}: {len(page.encode()) / 1e6:.2f} MB')
