"""Make orthoimagery texture tiles for a high-resolution site page (YYJ_HR, TSA_HR, RVSS_HR).

Usage:  python3 tools/site_ortho.py SITE TILE_DIR OUT_DIR

TILE_DIR holds EOX Sentinel-2 cloudless 2024 tiles (Web Mercator, zoom 14), named X_Y.jpg:
  https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless-2024_3857/default/g/14/Y/X.jpg
for the site's tile range (printed by this script when a tile is missing).

Steps (needs ImageMagick 7 `convert`):
  1. stitch the tiles into one Web Mercator image;
  2. warp it onto the page's local flat grid (x east, z north, metres from the airport) at
     RES metres per pixel, north up, with a polynomial fitted to the exact projection;
  3. cut it into BLOCK-metre squares (plus PAD pixels of overlap on every side, so
     smoothing works at the edges) and encode each as WebP.
Writes OUT_DIR/ortho.json: {res, block, nx, nz, tiles: [{x, z1, w, h, d}], row by row from the south},
where (x, z1) is the local position of the block image's top-left corner and d its WebP data URI.
"""
import base64, json, math, os, subprocess, sys

SITES = {
    'yyj': dict(lat0=48.6469, lon0=-123.4258, mz=111204, area=(-50000, -36000, 30000, 32000)),
    'tsa': dict(lat0=25.0696, lon0=121.5525, mz=110770, area=(-40000, -42000, 40000, 26000)),
    'rvss': dict(lat0=45.1031, lon0=-75.6282, mz=110574, area=(-60000, -16000, 16000, 64000)),
}
Z = 14; RES = 10; BLOCK = 8000; PAD = 2; QUALITY = 72

site = sys.argv[1]; C = SITES[site]
TD, OUT = sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
LAT0, LON0, MZ = C['lat0'], C['lon0'], C['mz']
MX = 111320 * math.cos(math.radians(LAT0))
X0, Z0, X1, Z1 = C['area']


def merc(lat, lon):
    n = 2 ** Z; r = math.radians(lat)
    return (lon + 180) / 360 * n, (1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2 * n


tx0, ty1f = merc(LAT0 + (Z0 - 500) / MZ, LON0 + (X0 - 500) / MX)
tx1f, ty0 = merc(LAT0 + (Z1 + 500) / MZ, LON0 + (X1 + 500) / MX)
TX0, TY0, TX1, TY1 = int(tx0), int(ty0), int(tx1f), int(ty1f)
missing = [(x, y) for x in range(TX0, TX1 + 1) for y in range(TY0, TY1 + 1)
           if not os.path.exists(os.path.join(TD, f'{x}_{y}.jpg'))]
if missing:
    sys.exit(f'{len(missing)} tiles missing; need x {TX0}-{TX1}, y {TY0}-{TY1} at zoom {Z}')

big = os.path.join(OUT, 'merc.mpc')
if not os.path.exists(big):
    rows = []
    for y in range(TY0, TY1 + 1):
        rows += ['('] + [os.path.join(TD, f'{x}_{y}.jpg') for x in range(TX0, TX1 + 1)] + ['+append', ')']
    subprocess.run(['convert', '-limit', 'memory', '2GiB', '-limit', 'disk', '8GiB'] + rows + ['-append', big], check=True)

# control points: mercator pixel -> local pixel, on a 9 x 9 grid
W, H = (X1 - X0) // RES, (Z1 - Z0) // RES
cps = []
for a in range(9):
    for b in range(9):
        x = X0 + (X1 - X0) * a / 8; z = Z0 + (Z1 - Z0) * b / 8
        mx, my = merc(LAT0 + z / MZ, LON0 + x / MX)
        cps.append(f'{(mx - TX0) * 256:.3f},{(my - TY0) * 256:.3f} {(x - X0) / RES:.3f},{(Z1 - z) / RES:.3f}')
local = os.path.join(OUT, 'local.png')
subprocess.run(['convert', '-limit', 'memory', '2GiB', '-limit', 'disk', '8GiB', big,
                '-virtual-pixel', 'edge', '-define', f'distort:viewport={W}x{H}+0+0',
                '-distort', 'Polynomial', '3 ' + ' '.join(cps), '+repage', local], check=True)

# blocks, from the south-west corner, row by row northwards
NBX, NBZ = math.ceil((X1 - X0) / BLOCK), math.ceil((Z1 - Z0) / BLOCK)
B = BLOCK // RES; tiles = []; total = 0
for j in range(NBZ):
    for i in range(NBX):
        # the block plus PAD pixels on every side (where the image has them)
        left = max(0, i * B - PAD); right = min(W, (i + 1) * B + PAD)
        bottom = min(H, H - j * B + PAD); top = max(0, H - (j + 1) * B - PAD)
        w, h = right - left, bottom - top
        f = os.path.join(OUT, f'b_{i}_{j}.webp')
        subprocess.run(['convert', local, '-crop', f'{w}x{h}+{left}+{top}', '+repage',
                        '-quality', str(QUALITY), '-define', 'webp:method=6', f], check=True)
        d = open(f, 'rb').read(); total += len(d)
        tiles.append(dict(x=X0 + left * RES, z1=Z1 - top * RES, w=w, h=h,
                          d='data:image/webp;base64,' + base64.b64encode(d).decode()))
json.dump(dict(res=RES, block=BLOCK, nx=NBX, nz=NBZ, tiles=tiles), open(os.path.join(OUT, 'ortho.json'), 'w'))
print(f'{W}x{H} px, {len(tiles)} blocks, {total / 1e6:.1f} MB WebP')
