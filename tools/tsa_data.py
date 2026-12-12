"""Build the terrain, land-cover and overlay data for TSA_sailplane.html (Taipei Songshan).

Usage:  python3 tools/tsa_data.py DOWNLOAD_DIR OUT_DIR

DOWNLOAD_DIR holds the inputs (not kept in the repo):
  ter_X_Y.png  AWS/Mapzen Terrain Tiles, Terrarium encoding, zoom 11, x 1712-1718, y 874-878
               https://s3.amazonaws.com/elevation-tiles-prod/terrarium/11/X/Y.png
  wc.tif       ESA WorldCover 2021 v200 tile N24E120
               https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N24E120_Map.tif
  R*.geojson   OSM rivers from Nominatim lookup (polygon_geojson=1, polygon_threshold=0.0002)
  R5421750.geojson  the aerodrome boundary (OSM relation 5421750)
Writes OUT_DIR/h.b64 and OUT_DIR/lc.b64 (gzip + base64, the encoding RVSS_sailplane.html uses)
and tools/tsa_overlay.json. Needs only the Python standard library.
"""
import base64, gzip, json, math, os, struct, sys, zlib, array

DL, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))

# local flat projection around the middle of runway 10/28
LAT0, LON0 = 25.0696, 121.5525
MX = 111320 * math.cos(math.radians(LAT0)); MZ = 110770
S, OX, OZ, NX, NZ = 125, -40000, -42000, 641, 545          # x -40..+40 km, z -42..+26 km


def png_rgb(path):
    """Decode an 8-bit RGB, non-interlaced PNG to bytes (no PIL on this machine)."""
    d = open(path, 'rb').read(); p = 8; idat = b''
    while p < len(d):
        n, typ = struct.unpack('>I4s', d[p:p + 8])
        if typ == b'IHDR': w, h, bd, ct = struct.unpack('>IIBB', d[p + 8:p + 18])
        elif typ == b'IDAT': idat += d[p + 8:p + 8 + n]
        p += 12 + n
    assert bd == 8 and ct == 2, (path, bd, ct)
    raw = zlib.decompress(idat); bpp = 3; stride = w * bpp
    out = bytearray(h * stride); prev = bytearray(stride)
    for y in range(h):
        f = raw[y * (stride + 1)]; line = bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            a = line[i - bpp] if i >= bpp else 0; b = prev[i]; c = prev[i - bpp] if i >= bpp else 0
            if f == 1: line[i] = (line[i] + a) & 255
            elif f == 2: line[i] = (line[i] + b) & 255
            elif f == 3: line[i] = (line[i] + (a + b) // 2) & 255
            elif f == 4:
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        out[y * stride:(y + 1) * stride] = line; prev = line
    return out


Z, TX0, TX1, TY0, TY1 = 11, 1712, 1718, 874, 878
tiles = {(x, y): png_rgb(os.path.join(DL, f'ter_{x}_{y}.png')) for x in range(TX0, TX1 + 1) for y in range(TY0, TY1 + 1)}


def elev(px, py):
    t = tiles[(TX0 + px // 256, TY0 + py // 256)]; o = ((py % 256) * 256 + px % 256) * 3
    return t[o] * 256 + t[o + 1] + t[o + 2] / 256 - 32768


def sample(lat, lon):
    n = 2 ** Z
    fx = ((lon + 180) / 360 * n - TX0) * 256 - .5
    r = math.radians(lat); fy = ((1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2 * n - TY0) * 256 - .5
    i, j = int(fx), int(fy); tx, ty = fx - i, fy - j
    a, b, c, e = elev(i, j), elev(i + 1, j), elev(i, j + 1), elev(i + 1, j + 1)
    return (a + (b - a) * tx) * (1 - ty) + (c + (e - c) * tx) * ty


# ---------- land cover: WorldCover overview level (20 m) ----------
def load_wc(path, top, left):
    data = open(path, 'rb').read()
    u = lambda fmt, o: struct.unpack('<' + fmt, data[o:o + struct.calcsize(fmt)])
    off = u('I', 4)[0]; ifds = []
    while off:
        n = u('H', off)[0]; tags = {}
        for e in range(n):
            p = off + 2 + e * 12; tag, typ, cnt = u('HHI', p)
            sz = {3: 2, 4: 4}.get(typ, 1) * cnt
            vo = p + 8 if sz <= 4 else u('I', p + 8)[0]
            if typ in (3, 4): tags[tag] = u(('H' if typ == 3 else 'I') * cnt, vo)
        ifds.append(tags); off = u('I', off + 2 + n * 12)[0]
    t = ifds[1]; W = t[256][0]; TW = t[322][0]; offs = t[324]; cnts = t[325]; tpr = math.ceil(W / TW)
    deg = 3 / W; cache = {}

    def tile(r, c):
        k = (r, c)
        if k not in cache:
            i = r * tpr + c; cache[k] = zlib.decompress(data[offs[i]:offs[i] + cnts[i]])
        return cache[k]

    def cls(lat, lon):
        row = int((top - lat) / deg); col = int((lon - left) / deg)
        return tile(row // TW, col // TW)[(row % TW) * TW + col % TW]
    return cls


cls = load_wc(os.path.join(DL, 'wc.tif'), 27, 120)
lc = bytearray(); hist = {}
for j in range(NZ):
    for i in range(NX):
        cnt = {}
        for a in (-50, -25, 0, 25, 50):
            for b in (-50, -25, 0, 25, 50):
                c = cls(LAT0 + (OZ + j * S + b) / MZ, LON0 + (OX + i * S + a) / MX); cnt[c] = cnt.get(c, 0) + 1
        m = max(cnt, key=cnt.get)
        if m == 0: m = 80          # no data: open sea
        lc.append(m); hist[m] = hist.get(m, 0) + 1
print('land cover', sorted(hist.items()))

# ---------- heights: 3x3 anti-aliased samples; the sea (and bathymetry) is set to 0 ----------
hts = array.array('h'); mn, mx = 1e9, -1e9
for j in range(NZ):
    zz = OZ + j * S
    for i in range(NX):
        xx = OX + i * S; acc = 0
        for a in (-42, 0, 42):
            for b in (-42, 0, 42):
                acc += sample(LAT0 + (zz + b) / MZ, LON0 + (xx + a) / MX)
        h = max(0.0, acc / 9)
        if lc[j * NX + i] == 80 and h < 3: h = 0.0
        hts.append(int(round(h))); mn = min(mn, h); mx = max(mx, h)
print('heights', mn, mx, 'runway', hts[(-OZ // S) * NX + (-OX // S)])

delta = array.array('h')
for j in range(NZ):
    prev = 0
    for i in range(NX):
        v = hts[j * NX + i]; delta.append(v - prev); prev = v
open(os.path.join(OUT, 'h.b64'), 'w').write(base64.b64encode(gzip.compress(delta.tobytes(), 9, mtime=0)).decode())
open(os.path.join(OUT, 'lc.b64'), 'w').write(base64.b64encode(gzip.compress(bytes(lc), 9, mtime=0)).decode())
open(os.path.join(OUT, 'heights.i16'), 'wb').write(hts.tobytes()); open(os.path.join(OUT, 'landcover.u8'), 'wb').write(bytes(lc))

# ---------- overlay: rivers and the aerodrome ----------
xy = lambda lon, lat: [round((lon - LON0) * MX), round((lat - LAT0) * MZ)]
RIV = [('Tamsui River', 'R4549011'), ('Keelung River', 'R4549008'), ('Xindian River', 'R4549010'),
       ('Dahan River', 'R4549009'), ('Jingmei River', 'R10543062')]
X0, X1, Z0, Z1 = OX - 5000, OX + (NX - 1) * S + 5000, OZ - 5000, OZ + (NZ - 1) * S + 5000
rivers = {}
for name, f in RIV:
    g = json.load(open(os.path.join(DL, f + '.geojson')))['features'][0]['geometry']
    lines = g['coordinates'] if g['type'] == 'MultiLineString' else [g['coordinates']]
    res = []
    for l in lines:
        cur = []
        for c in l:
            p = xy(*c)
            if X0 < p[0] < X1 and Z0 < p[1] < Z1: cur.append(p)
            elif cur: res.append(cur); cur = []
        if len(cur) > 1: res.append(cur)
    rivers[name] = [r for r in res if len(r) > 1]
    print(name, [len(r) for r in rivers[name]])
g = json.load(open(os.path.join(DL, 'R5421750.geojson')))['features'][0]['geometry']
ring = g['coordinates'][0] if g['type'] == 'Polygon' else g['coordinates'][0][0]
airfield = [xy(*c) for c in ring]
json.dump({'source': 'OpenStreetMap (c) OpenStreetMap contributors, ODbL. Rivers: Tamsui R4549011, Keelung R4549008, '
           'Xindian R4549010, Dahan R4549009, Jingmei R10543062 (via Nominatim, simplified 0.0002 deg); aerodrome '
           'relation 5421750. Local metres: x east, z north from 25.0696 N 121.5525 E.',
           'rivers': rivers, 'airfield': airfield}, open(os.path.join(HERE, 'tsa_overlay.json'), 'w'), separators=(',', ':'))
print('airfield points', len(airfield))
