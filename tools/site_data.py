"""Build terrain, land-cover and overlay data for a site page (TSA, YYJ, YYC, ...).

Usage:  python3 tools/site_data.py SITE DOWNLOAD_DIR OUT_DIR

Writes OUT_DIR/h.b64 and OUT_DIR/lc.b64 (gzip + base64, the encoding the pages use) and
tools/<site>_overlay.json (rivers, aerodrome outline, runways, in local metres).
Needs only the Python standard library (it has its own small PNG decoder).

DOWNLOAD_DIR holds the inputs (not kept in the repo):
  ter_X_Y.png  AWS/Mapzen Terrain Tiles, Terrarium, zoom 11, for the site's tile range:
               https://s3.amazonaws.com/elevation-tiles-prod/terrarium/11/X/Y.png
  <tile>.tif   ESA WorldCover 2021 v200 tiles named in the site's 'wc' list:
               https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_<N..W..>_Map.tif
  R<id>.geojson  OSM rivers and the aerodrome relation, from Nominatim
               /lookup?osm_ids=R<id>&format=geojson&polygon_geojson=1&polygon_threshold=0.0002
  apt.osm      OSM API /api/0.6/map?bbox=... around the airport (for the runways); for a big airport
               (YYC) the Overpass API instead: way["aeroway"="runway"](bbox);(._;>;);out body;
"""
import array, base64, gzip, json, math, os, struct, sys, zlib
import xml.etree.ElementTree as ET

SITES = {
    'tsa': dict(
        name='Taipei Songshan', lat0=25.0696, lon0=121.5525, mz=110770,
        grid=(-40000, -42000, 641, 545),                       # OX, OZ, NX, NZ (125 m cells)
        tiles=(1712, 1718, 874, 878),                          # Terrarium x0, x1, y0, y1
        wc=[('wc.tif', 27, 120)],                              # file, top latitude, left longitude
        rivers=[('Tamsui River', 'R4549011'), ('Keelung River', 'R4549008'), ('Xindian River', 'R4549010'),
                ('Dahan River', 'R4549009'), ('Jingmei River', 'R10543062')],
        aerodrome='R5421750'),
    'yyj': dict(
        name='Victoria International', lat0=48.6469, lon0=-123.4258, mz=111204,
        grid=(-50000, -36000, 641, 545),                       # x -50..+30 km, z -36..+32 km
        tiles=(317, 324, 703, 709),
        wc=[('wc_N48W126.tif', 51, -126), ('wc_N48W123.tif', 51, -123)],
        rivers=[('Cowichan River', 'R11989719'), ('Chemainus River', 'R18194996'),
                ('Goldstream River', 'R19793439'), ('Sooke River', 'R20140654')],
        aerodrome='R1374701'),
    'yyc': dict(
        name='Calgary International', lat0=51.1219, lon0=-114.0133, mz=111251,
        grid=(-75000, -50000, 721, 609),                       # x -75..+15 km, z -50..+26 km: the foothills west
        tiles=(369, 376, 682, 688),
        wc=[('wc_N48W117.tif', 51, -117), ('wc_N51W117.tif', 54, -117),
            ('wc_N48W114.tif', 51, -114), ('wc_N51W114.tif', 54, -114)],
        rivers=[('Bow River', 'R9631291'), ('Elbow River', 'R12445149'), ('Sheep River', 'R15066674'),
                ('Highwood River', 'R14904423'), ('Fish Creek', 'R11183047'), ('Nose Creek', 'R12445151'),
                ('Ghost River', 'R16337331')],
        aerodrome='W234496840'),                               # a way, not a relation; runways via Overpass
}

site = sys.argv[1]; C = SITES[site]
DL, OUT = sys.argv[2], sys.argv[3]
HERE = os.path.dirname(os.path.abspath(__file__))
LAT0, LON0, MZ = C['lat0'], C['lon0'], C['mz']
MX = 111320 * math.cos(math.radians(LAT0))
S = 125; OX, OZ, NX, NZ = C['grid']


def png_rgb(path):
    """Decode an 8-bit RGB, non-interlaced PNG to bytes."""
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


Z = 11; TX0, TX1, TY0, TY1 = C['tiles']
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


def load_wc(path, top, left):
    """Class lookup in a WorldCover COG, from its first overview (20 m)."""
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


wcs = [(top, left, load_wc(os.path.join(DL, f), top, left)) for f, top, left in C['wc']]


def cls(lat, lon):
    for top, left, fn in wcs:
        if top - 3 <= lat < top and left <= lon < left + 3: return fn(lat, lon)
    raise ValueError((lat, lon))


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

# heights: 3x3 anti-aliased samples; the sea (and bathymetry) is set to 0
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
print('heights', mn, mx, 'origin', hts[(-OZ // S) * NX + (-OX // S)])

delta = array.array('h')
for j in range(NZ):
    prev = 0
    for i in range(NX):
        v = hts[j * NX + i]; delta.append(v - prev); prev = v
open(os.path.join(OUT, 'h.b64'), 'w').write(base64.b64encode(gzip.compress(delta.tobytes(), 9, mtime=0)).decode())
open(os.path.join(OUT, 'lc.b64'), 'w').write(base64.b64encode(gzip.compress(bytes(lc), 9, mtime=0)).decode())
open(os.path.join(OUT, 'heights.i16'), 'wb').write(hts.tobytes()); open(os.path.join(OUT, 'landcover.u8'), 'wb').write(bytes(lc))

# ---------- overlay: rivers, aerodrome, runways ----------
xy = lambda lon, lat: [round((lon - LON0) * MX), round((lat - LAT0) * MZ)]
X0, X1, Z0, Z1 = OX - 5000, OX + (NX - 1) * S + 5000, OZ - 5000, OZ + (NZ - 1) * S + 5000
rivers = {}
for name, f in C['rivers']:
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
g = json.load(open(os.path.join(DL, C['aerodrome'] + '.geojson')))['features'][0]['geometry']
ring = g['coordinates'][0] if g['type'] == 'Polygon' else max((p[0] for p in g['coordinates']), key=len)
airfield = [xy(*c) for c in ring]

# runways: OSM runway ways grouped by ref; ends = the two points farthest apart
t = ET.parse(os.path.join(DL, 'apt.osm')).getroot()
nodes = {n.get('id'): (float(n.get('lon')), float(n.get('lat'))) for n in t.iter('node')}
by_ref = {}
for w in t.iter('way'):
    tg = {k.get('k'): k.get('v') for k in w.iter('tag')}
    if tg.get('aeroway') != 'runway': continue
    r = by_ref.setdefault(tg.get('ref', w.get('id')), {'pts': [], 'tags': tg})
    r['pts'] += [xy(*nodes[nd.get('ref')]) for nd in w.iter('nd')]
runways = []
for ref, r in by_ref.items():
    P = r['pts']
    a, b = max(((p, q) for p in P for q in P), key=lambda pq: math.hypot(pq[0][0] - pq[1][0], pq[0][1] - pq[1][1]))
    if a[0] > b[0]: a, b = b, a                                  # a = west end
    L = math.hypot(b[0] - a[0], b[1] - a[1]); hdg = math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360
    tg = r['tags']
    runways.append({'ref': ref, 'x': round((a[0] + b[0]) / 2), 'z': round((a[1] + b[1]) / 2),
                    'len': float(tg.get('length', round(L))), 'wid': float(tg.get('width', 45)), 'hdg': round(hdg, 1),
                    'surface': tg.get('surface', 'asphalt')})
runways.sort(key=lambda r: -r['len'])                             # longest first: the main runway
print('runways', runways)
json.dump({'source': f'OpenStreetMap (c) OpenStreetMap contributors, ODbL. Rivers {C["rivers"]}, aerodrome {C["aerodrome"]}, '
           f'runways from the OSM map API (via Nominatim, simplified 0.0002 deg). Local metres: x east, z north from {LAT0} N {LON0} E.',
           'rivers': rivers, 'airfield': airfield, 'runways': runways},
          open(os.path.join(HERE, f'{site}_overlay.json'), 'w'), separators=(',', ':'))
