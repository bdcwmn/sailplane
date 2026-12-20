# Sailplane

A simple browser sailplane (glider) soaring simulator in one HTML file: `sailplane.html`.
It has no dependencies and no build step, and works offline: open the file in any browser.

Published as a private Claude artifact: https://claude.ai/artifact/FJii6SDVWfMs6gHY3XhVKe
(slug `73d94a03-5b20-470e-85f7-767e6c4a1849`). Republish after changing the local file.

## Goals (original brief)

- Single-file HTML, browser based, cockpit view with a visible yaw string.
- Simple terrain with scattered hills, simple clouds, steady wind, simple sun position.
- Ridge lift where the wind meets hills at the right angle.
- Thermals where the sun heats the ground, especially sun-facing hill slopes.
- Clouds form over lift, then drift away with the wind.
- Airspeed, altimeter and climb-rate (vario) instruments; climb rate comes from local lift.
- Very simple controls: spacebar starts a turn, pressing it again returns to straight flight.

## Changes since the first version

1. **Wider view, look up:** 94° field of view, view tilted 7° up, holding ↑ looks up to 35° more.
2. **Rare strong thermals:** about 1 in 12, 4.5–8 m/s, wider, longer-lived, bigger cloud; magenta with `T`.
3. **Help screen:** HTML popup opened with `H` or the **? Help** button; it pauses the flight.
4. **Start screen:** an HTML splash with the painting `happy_landing_straight.jpg` (resized to 900 px
   and embedded as base64, so the page stays a single file) and the intro text. Clicking it or
   pressing any key launches the flight; R returns to it.
5. **Arrow keys turn:** ← turns left, → turns right; the opposite arrow during a turn flies
   straight. Space still starts or stops a turn, in the last direction turned.
6. **Units (U):** feet and knots by default (airspeed dial 0–140 kt, vario ±10 kt, altimeter
   1000 ft per turn of the long hand; HUD wind, height above ground and cloudbase, and the
   landed panel follow); U switches to metres, km/h and m/s. The physics stays in metres and
   m/s; only the display converts (`imperial`, `FT`, `KT`, `fmtAlt`, `fmtVs`, `fmtDist`).
   Added to both pages by `tools/add_units.py`.
7. **Gauge pod:** the full-width instrument panel is replaced by a small rounded pod just wide
   enough for the three gauges (`drawCockpit`, `podW`/`podT`), so the outside view shows on
   both sides of it, down to the bottom of the screen. The yaw string is taped just above the pod.
8. **Compass:** a liquid compass sits on top of the pod above the altimeter (`drawCompass`): a
   window onto a card marked every 5°, numbered every 30° (N, 3, 6, E, …), read at a red lubber
   line; marks crowd together toward the window's edges as on a drum. The card lags the heading
   and swings a little after a turn (a damped spring: 14 /s², 4.5 /s), and snaps on a restart.
   It reads like a heading tape (030 to the right of N), not reversed as a real wet compass
   reads, and shows true heading (no magnetic variation). It is in all seven desktop pages and
   the iPhone app, added by `python3 tools/add_compass.py`, which patches each page by exact
   text and skips pages that already have it: rerun it after rebuilding any page, then rerun
   `tools/make_iphone.py`.
9. **XCSoar vario tone:** the vario sound (S) follows the default tone of XCSoar, the
   open-source gliding computer (its `VarioSynthesiser` and `VarioSettings`; numbers only, no
   code taken). Climb rate clamped to ±5 m/s; a sine at 500 Hz at zero, rising linearly to
   1500 Hz at +5 m/s and falling to 200 Hz at −5 m/s. Climbing, it beeps two thirds on, one
   third off, the period shortening from 600 ms just above zero to 150 ms at +5 m/s; at zero
   and in sink the tone is steady. XCSoar's dead band (silent from −0.3 to +0.1 m/s) is an
   option, off at first as in XCSoar: **D** toggles it (`deadBand`), and on the iPhone the menu
   item "Quiet near zero". Beeps are timed on the audio clock, so time warp doesn't speed them
   up. Before this the sim beeped from +0.2 m/s and was silent from −2 to +0.2 m/s. Applied to
   all pages by `python3 tools/xcsoar_vario.py` (by exact text; skips pages that have it), then
   `tools/make_iphone.py`.
10. **Airbrakes and landing** (`tools/add_landing.py`, all nine desktop pages, then
   `make_iphone.py`):
   - **Airbrakes (B):** closed, half, full; they move in about a second (`g.spoil` follows
     `spoiler`). Extra sink `SPOIL_SINK` × position: 2.5 m/s full, 1.2 half, so the glide at
     25 m/s goes from about 39:1 to 16:1 (half) and 8:1 (full). A blue lever on the pod above the
     airspeed dial (`drawBrakes`, mirroring the compass) shows them, and its knob flashes orange
     if they are out above 300 m. iPhone: a **Brakes** button above ☰, lit blue when open.
   - **Flare:** in the last `FLARE_H` = 8 m the sink rate eases to 35 % at touchdown, since there
     is no pitch control. Touchdown with the brakes closed is about 0.2 m/s, half 0.65, full 1.1.
   - **Touchdown** (`touchdown`) no longer ends the flight. The pilot is taken to straighten up
     with the rudder: the glider turns onto its track over the ground and rolls on at its ground
     speed. On the approach, crosswind drift is real (at YYC, 7.8 m/s across 17/35): point a
     little into the wind to track down the runway. Over 12° of bank at touchdown catches a wing
     tip: a ground loop, stopped at once. Water stops it at once.
   - **Ground roll** (state `'roll'`, `updateRoll`): slowed by surface friction (runway 0.04;
     land cover in `ROLL_MU`: grass 0.08, crops 0.1, bare 0.12, built-up 0.4, trees 0.8), air drag
     (g/39 × (1 + 4 × airbrake) × (airspeed/25)²) and, with full airbrake, the wheel brake (0.2 g).
     No steering on the ground; slopes are ignored. Measured at YYC into a 4.5 m/s headwind: full
     airbrake 62 m, closed 359 m; downwind, half airbrake, 632 m. The turn lamp reads "ROLLING".
   - **Result:** where it stops decides the title as before ("Landed at …" within 25 m of a
     runway, water, landout). The panel adds the touchdown sink rate (under 1 m/s smooth, under 2.5
     firm, else hard), the ground speed, into / across / down the wind, and the roll distance, or
     "off the runway" if it rolled off one it touched down on. The help has a Landing paragraph.
   - **Low view:** the renderer drops cells that reach behind the eye (no near-plane clipping),
     which on the runway left a haze-coloured hole at the bottom of the view. Below 60 m the view
     under the horizon is first filled with the colour of the ground 80 m ahead, read from the
     previous frame (`nearFill`); the terrain draws over it.

## Controls

| Key | Action |
|---|---|
| Any key / click | Launch from the start screen |
| ← | Turn left; if turning right, fly straight |
| → | Turn right; if turning left, fly straight |
| Space / tap | Start or stop a turn (last direction turned, default left) |
| Hold ↑ | Look up |
| W | Time warp 1/2/4/8× |
| T | Thermal markers and ridge/thermal lift breakdown (learning aid) |
| M | Map |
| U | Units: feet and knots (default), or metres, km/h and m/s |
| V | Vector overlay: rivers, airfield, labels (RVSS version only) |
| S | Vario sound |
| D | Vario dead band: quiet from −0.3 to +0.1 m/s |
| B | Airbrakes: closed, half, full (full also brakes the wheel on the ground) |
| P | Pause |
| R | Restart |
| H / Esc | Help |

## RVSS version: `RVSS_sailplane.html`

Published as a separate private Claude artifact: https://claude.ai/artifact/2jhTVzVSfSa7nSSHTM8c2c
(slug `0e0f4f37-e6c4-4782-a657-68e23a916061`). Republish after changing the local file.

A second single-file version flies over real terrain and land cover around the Rideau Valley
Soaring School airfield (Kars/Rideau Valley Air Park, CPL3, 45.1031 N 75.6282 W, grass runway
08/26, 549 m, about 068° true) and north to the Eardley Escarpment in Gatineau Park.

- **Area:** 76 × 80 km on the same 125 m grid; x from −60 to +16 km, z from −16 to +64 km, with
  the runway at (0, 0). Local flat projection around the airfield.
- **Elevation:** AWS/Mapzen Terrain Tiles (Terrarium PNG, zoom 11; in Canada the source is
  NRCan's CDEM), resampled to 125 m. The airfield comes out at 88 m (published 286 ft).
- **Land cover:** ESA WorldCover 2021, 10 m (read from its 20 m overview), majority class per
  125 m cell. Tiles N45W078 and N42W078 (the area crosses 45° N).
- **Embedding:** heights (whole metres, delta-coded per row) and land cover are gzipped and
  base64 in the page (about 360 KB), unpacked at load with `DecompressionStream`. The main
  script is a `type="module"` so it can `await` that.
- **Thermals from land cover:** `heating()` is multiplied by a land-cover factor smoothed over
  about 600 m (`LC_HEAT`): built-up and bare 1.3, cropland 1.18, grassland 1.05, shrub 0.95,
  forest 0.78, wetland 0.45, water 0.12.
- **Ground colours** come from the land cover (`LC_COL`), with a patchwork on farmland.
- **Wind:** from 210° at 7 m/s, square to the escarpment face (it runs about 120°/300°).
  Around Kars ridge lift is essentially zero; on the escarpment it reaches about 3 m/s at 80 m
  above the ground. The best part is roughly 50–55 km north-north-west of the field.
- **Vector overlay (V toggles, on by default):** rivers in blue (Rideau, Ottawa, and the St.
  Lawrence), the aerodrome boundary in yellow, the runway outline in white, plus labels:
  "RVSS 2.1 nm" (or km) on a stem over the field, and each river's name where it is nearest ahead.
  Lines are cut into ≤125 m pieces, bucketed per 1 km tile and drawn right after the terrain
  cell they lie in, so hills hide them correctly. Pieces beyond the drawn terrain (14 km) are
  drawn over the haze and fade with distance, out to 90 km. The St. Lawrence lies 20–30 km
  south of the terrain grid, so off the grid it sits at its water level (74 m) and the map shows
  "St. Lawrence n km ↓" at its bottom edge. Data: OpenStreetMap (Rideau relation 13207544,
  St. Lawrence 6122656, Ottawa 7765262, fetched through Nominatim simplified to 0.0003°;
  aerodrome way 91322409), stored in local metres in `tools/overlay.json`. OSM's runway way is
  1150 m long because it includes taxiways, so the sim keeps its own 549 m `RWY`.
- **Start and landing:** released from tow at 610 m (2000 ft) above the field, 4 km
  south-south-east of it at (1690, −3625) heading 335°, so the field is straight ahead and you
  fly on over it toward the escarpment. The view is tilted 4° down (`BASE_LOOK`) so the field
  sits in the windscreen above the panel.
  The runway is drawn as a mown strip and marked on the map. Touching down on it shows
  "Landed at RVSS"; in water, "Landed in the water"; elsewhere, "Landed out".
- **Rebuilding:** `tools/dem2grid.py` (elevation), `tools/wc2grid.py` (land cover) and
  `tools/build_rvss.py` (makes `RVSS_sailplane.html` from `sailplane.html` plus the encoded
  data), then `tools/add_overlay.py` (adds the vector overlay and the start position; run it
  once on a freshly built page), then `tools/add_units.py` (adds the RVSS-only unit labels and
  the downward view tilt; it skips the units part if `sailplane.html` already had it). They were run in a scratch folder with the downloaded tiles, which are not kept; paths
  inside them need adjusting. `build_rvss.py` patches `sailplane.html` by exact text, so after
  changing `sailplane.html` it may need updating too.
- **Data credits** (shown in the help): Mapzen/AWS Terrain Tiles (CDEM, Natural Resources
  Canada); © ESA WorldCover project 2021 / contains modified Copernicus Sentinel data (2021),
  CC BY 4.0; rivers and airfield outline © OpenStreetMap contributors, ODbL.

## TSA version: `TSA_sailplane.html`

Published as a separate private Claude artifact: https://claude.ai/artifact/DpYEgMnBuLmswYqmmDrYLc
Republish after changing the local file.

The same simulator over real terrain around Taipei Songshan Airport (TSA / RCSS), Taiwan. It is
made from `RVSS_sailplane.html`, so it has the units toggle, vector overlay and gauge pod too.

- **Area:** 80 × 68 km on the 125 m grid; x from −40 to +40 km, z from −42 to +26 km, with the
  middle of runway 10/28 at (0, 0) = 25.0696 N 121.5525 E. Includes the Taipei basin, Yangmingshan
  (north), the Linkou tableland (west), the mountains to the south and south-east up to about
  2100 m, and the sea along the north coast.
- **Elevation:** AWS/Mapzen Terrain Tiles (Terrarium, zoom 11, x 1712–1718, y 874–878). They hold
  bathymetry offshore, so heights are clamped at 0, and WorldCover water below 3 m is set to 0.
  The runway comes out at 2 m (published 5.5 m).
- **Land cover:** ESA WorldCover 2021 tile N24E120, 20 m overview, majority per cell; no-data
  (open sea) becomes water.
- **Runway:** 10/28, 2605 × 60 m asphalt, 092° true (OpenStreetMap way 678331011). Drawn grey,
  in 125 m pieces so it sorts correctly with the ground along its length.
- **Overlay:** Tamsui, Keelung, Xindian, Dahan and Jingmei rivers, and the aerodrome boundary
  (OSM relation 5421750), in `tools/tsa_overlay.json` (with the runway).
- **Wind and sun:** from 225° at 7 m/s (summer south-west monsoon), onto Yangmingshan's south-west
  slopes 10–15 km north of the airport. Sun for latitude 25°.
- **Start:** 2000 ft above the airport, 4 km south at (695, −3940), heading 350°, runway straight
  ahead. Touching down on the runway shows "Landed at Songshan".
- **Rebuilding:** see "Building a site page" below (site `tsa`).
- **Data credits** (shown in the help): Mapzen/AWS Terrain Tiles (SRTM and other public
  sources); © ESA WorldCover project 2021 / Copernicus Sentinel data, CC BY 4.0; rivers and airport
  outline © OpenStreetMap contributors, ODbL.

## YYJ version: `YYJ_sailplane.html`

Published as a separate private Claude artifact: https://claude.ai/artifact/8WHRGX7ZsSnvvr4xiy8ypv
Republish after changing the local file.

The simulator over real terrain around Victoria International Airport (YYJ / CYYJ), near Sidney
on the Saanich Peninsula, Vancouver Island, BC. Built the same way as TSA.

- **Area:** 80 × 68 km; x from −50 to +30 km, z from −36 to +32 km, origin at the airport
  reference point 48.6469 N 123.4258 W. Includes the Saanich Peninsula, Saanich Inlet, the Malahat
  ridge, the Sooke Hills, Victoria (24 km south), the Cowichan Valley and Duncan, part of the Gulf
  Islands and San Juan Island, and Juan de Fuca Strait. Highest ground about 1310 m (west).
- **Elevation:** Terrain Tiles x 317–324, y 703–709 (CDEM in Canada, USGS in the US). The airport
  comes out at 22 m (published 19 m). Mount Newton (about 220 m) is just south of the field.
- **Land cover:** WorldCover tiles N48W126 and N48W123 (the area crosses 123° W). Much of the
  peninsula's farmland is classed as grassland.
- **Runways:** three, all 61 m asphalt, from OpenStreetMap: 09/27 2133 m at 106° true (the main
  one), 03/21 1532 m at 044°, 14/32 1524 m at 152°. Touching down on any of them shows
  "Landed at Victoria".
- **Overlay:** Cowichan, Chemainus, Goldstream and Sooke rivers (the Koksilah has no OSM river
  relation, so it is left out), the aerodrome boundary (OSM relation 1374701) and the runways.
- **Wind and sun:** from 250° at 7 m/s, the usual summer flow up Juan de Fuca Strait, onto the
  west-facing slopes of the Malahat and the Sooke Hills 10–30 km west. Sun for latitude 48.6°.
- **Start:** 2000 ft above the airport, 4 km south-south-west at (−1099, −3587), heading 016°,
  so the runways are straight ahead (09/27 seen nearly side-on).

## YYC version: `YYC_sailplane.html`

Published as a separate private Claude artifact: https://claude.ai/artifact/G6EKvENizaXyhT2LRRFwRd
(slug `7a3402e4-17e8-402b-8c4b-37fabceaa51c`). Republish after changing the local file.

The simulator over real terrain around Calgary International Airport (YYC / CYYC), Alberta, with
the foothills and the front ranges of the Rockies to the west for ridge soaring. Built the same
way as TSA and YYJ, plus the "high site" changes below.

- **Area:** 90 × 76 km on the 125 m grid (721 × 609); x from −75 to +15 km, z from −50 to
  +26 km, origin at the airport reference point 51.1219 N 114.0133 W. The airport is near the
  east edge so the grid reaches west over the foothills to the front ranges (Kananaskis, the
  Ghost and Bow valleys), south to Okotoks and Black Diamond and north to Airdrie. Heights
  951–2972 m; the airport comes out at 1083 m (published 1084 m).
- **Elevation:** Terrain Tiles x 369–376, y 682–688 (CDEM). **Land cover:** four WorldCover
  tiles, N48W117, N51W117, N48W114 and N51W114 (the area crosses 51° N and 114° W).
- **Runways:** three, from OpenStreetMap through the Overpass API (the OSM map API's bbox
  around so big an airport is too heavy): 17L/35R 4267 × 60 m concrete at 000° true, 17R/35L
  3863 × 61 m and 11/29 2438 × 61 m asphalt (120° true). The old 08/26 closed in 2014.
- **Overlay:** the Bow, Elbow, Sheep, Highwood and Ghost rivers, Fish Creek and Nose Creek, and
  the aerodrome boundary (OSM way 234496840; a way, not a relation).
- **Wind and sun:** from 240° at **9 m/s** (17 kt; the other sites have 7): the foothill ridges
  run north-west to south-east, so this meets their south-west faces square on, close to
  Calgary's usual westerlies. At 7 m/s the foothills hardly soar. Sun for latitude 51.1°.
- **Ridge lift** (measured with the page's own `ridgeLift` at 150 m above the ground, 500 m
  apart): over 1 m/s nowhere east of about 35 km west; in patches of 1–2.6 m/s on the steeper
  foothill ridges 35–50 km out (1500–1900 m); 3–8 m/s almost everywhere on the front ranges
  55–75 km out. The near foothills (20–35 km) are too gentle at 125 m to hold a glider up.
- **High site:** the page was written for ground near sea level. `build_site.py` gives a site
  with `high=` a `SITE_BASE` (1083 m, the plains) and measures from it, not from sea level:
  cloudbase `CB_LO + CB_SPAN × day` = 1900–3500 m above sea level (6200–11,500 ft; 2400 m above
  the airport by mid-afternoon), sun heating `1 + (h − SITE_BASE) / 900`, ridge-lift depth
  `250 + 0.9 × (relief − SITE_BASE)` and the cloud-shadow offset. Rivers just off the grid are
  drawn at the ground at its edge instead of at sea level. Without these, heating would double
  on the plains and quadruple in the mountains, and cloudbase would be under the mountain tops.
- **Start:** 2000 ft above the airport, 4 km east-south-east at (4000, −1500), heading 280°,
  across the field toward the foothills.
- **HR version:** `YYC_HR_sailplane.html`, see "HR versions".
- **Not done:** the Rockies beyond the grid aren't drawn (terrain is drawn out to about 14 km anyway).
- **Rebuilding:** see "Building a site page" (site `yyc`).

## HR versions: `YYJ_HR_sailplane.html`, `TSA_HR_sailplane.html`, `RVSS_HR_sailplane.html`, `YYC_HR_sailplane.html`

Each is published as a separate private Claude artifact; republish after changing the local file.

| Page | Artifact | Slug | Size |
|---|---|---|---|
| `YYJ_HR_sailplane.html` | https://claude.ai/artifact/UnXp3ghMVrbmY7CvARAUnN | `e1023396-3b7d-4d5a-b8e9-4e0330542f5b` | 4.4 MB |
| `TSA_HR_sailplane.html` | https://claude.ai/artifact/2mhmRw1AMRx7yx4tSRBprQ | `0e56fccc-c851-4622-86de-47d3675345bd` | 7.6 MB |
| `RVSS_HR_sailplane.html` | https://claude.ai/artifact/5EKXGUvSJs9EtQTPWKBGk6 | `2240a35d-3ea6-4a61-b97b-10d46f9c462f` | 6.8 MB |
| `YYC_HR_sailplane.html` | https://claude.ai/artifact/6nP4yeiVj7SuZBAtXPPrfA | `2ed3c360-26ca-481e-aeba-cdb4e5ddb359` | 8.2 MB |

The YYJ, TSA, RVSS and YYC pages with a real satellite picture of the ground draped over the terrain,
in place of the flat land-cover colours. Same area, terrain, land cover (still used for thermals
and water landings), wind, runways and overlay. `sailplane.html` has made-up terrain, so it has
no HR version.

- **Imagery:** Sentinel-2 cloudless 2024 by EOX (https://s2maps.eu), 10 m pixels, a cloud-free
  summer mosaic. It is the sharpest open imagery that covers each whole area, across borders and
  out to sea; at YYJ, 2024 was clearly sharper than the 2021 and 2016 mosaics. Licence CC BY-NC-SA
  4.0 (non-commercial, share-alike; the 2016 mosaic is CC BY 4.0 if that ever matters). The credit
  is in the help.
- **Embedding:** the image is warped to the page's local grid at 10 m a pixel (YYJ and TSA
  8000 × 6800, RVSS 7600 × 8000, YYC 9000 × 7600), cut into blocks of 8 × 8 km (plus 2 px of
  overlap) and stored as WebP data URIs (YYJ 2.8 MB, TSA 5.2 MB, RVSS 4.6 MB, YYC 5.5 MB; open
  water compresses best). At load each
  block gets four smaller copies (20–160 m a pixel), and a mean colour per 125 m cell is taken for
  the map and for the flat fill under each cell. Decoded, the imagery takes about 300 MB of memory (YYC, 120 blocks: about 400 MB).
- **Drawing:** each terrain cell is filled with its mean colour as before (this hides cracks
  between cell sizes), then the photo is drawn over it with an affine map: two triangles a cell,
  near 125 m cells split into 2 × 2 or 4 × 4, far cells (beyond 3 cell widths) as one quad. Each
  cell uses the smallest image level whose pixels still cover 0.7 screen pixels (`TEX_PX`). Light
  and haze are applied first to the cell's patch in an atlas canvas (2048², filled each frame),
  so the triangles are drawn opaque: lighting a triangle after drawing it darkened its
  anti-aliased edges twice and showed seams. Beyond about 13 km (haze over 80 %) cells keep the
  flat colour. Slope shading is gentler (0.6 + 0.45 × sun on the slope) since the photo has its
  own light and shade; the land-cover patchwork and the per-cell brightness noise are gone.
- **Alignment:** checked on the warped images: the runway centres from OpenStreetMap (YYJ 09/27,
  Songshan 10/28, the RVSS strip; at YYC the edges of 17L/35R and 17R/35L) fall on the runways in
  the photo.
- **Strips:** `site_ortho.py` stitches, warps and cuts the imagery in strips of 4 block columns
  (32 km), each with its own projection fit. The whole YYC mosaic (15,600 × 13,000 px) would need
  about 1.6 GB of pixel cache, over this machine's ImageMagick policy limits (1 GiB memory, 2 GiB
  disk; `convert -list resource`), which failed with "cache resources exhausted". The strip
  joins don't show (checked at YYC).
- **Map:** the right canopy bow shows faintly through the map, which is drawn at 90 % opacity;
  it is easier to see over the darker photo colours (on every page, not an imagery fault).
- **Speed:** in headless Firefox (software drawing) a frame of the 3D view takes 25–34 ms,
  against 10 ms for the land-cover pages. Not tested in a browser with GPU canvas or on a phone.
  The iPhone app has them too (`rvss_hr.html` and so on), saved when first opened: see below.
- **Rebuilding:** download the EOX tiles at zoom 14 (URL in `tools/site_ortho.py`; it prints the
  tile range when tiles are missing: YYJ x 2543–2593, y 5630–5673; TSA x 13705–13742,
  y 7000–7032; RVSS x 4715–4759, y 5849–5896; YYC x 2953–3013, y 5458–5508; 1250–3100 tiles,
  14–29 MB a site), then
  `python3 tools/site_ortho.py <site> <tiles> <out>` (needs ImageMagick 7; about 2 minutes;
  writes `<out>/ortho.json`), then `python3 tools/build_hr.py <site> <out>` (site `yyj`, `tsa`,
  `rvss` or `yyc`), which makes the page from the site's land-cover page by exact-text patches. Rebuild it
  after rebuilding that page.

## Building a site page (TSA, YYJ, YYC)

Site pages are built from `RVSS_sailplane.html`, so they share its renderer, units toggle,
overlay and gauge pod. Rebuild them after changing that page.

1. Download the inputs into a folder: the Terrarium tiles and WorldCover tiles for the site
   (ranges and file names are in `SITES` in `tools/site_data.py`), the river and aerodrome
   GeoJSON from Nominatim `lookup` (`polygon_geojson=1&polygon_threshold=0.0002`) saved as
   `R<relation id>.geojson`, and `apt.osm` from the OSM API `map?bbox=` around the airport (for
   the runways).
2. `python3 tools/site_data.py <site> <downloads> <out>`: pure Python (with a small PNG
   decoder), about 10 s. Writes `<out>/h.b64`, `<out>/lc.b64` and `tools/<site>_overlay.json`
   (rivers, aerodrome outline, runways grouped by `ref`, longest first).
3. `python3 tools/build_site.py <site> <out>`: writes `<CODE>_sailplane.html`. The site's grid,
   wind, latitude, start, river widths and all the page text are in `SITES` in this script.

To add a site, add an entry to `SITES` in both scripts. Pick the grid so the airport is near
the middle and the interesting ridges are inside, and check `tools/<site>_overlay.json` for the
runways.

## iPhone / iPad version: `iphone/`

A web app for the phone in landscape, made by `python3 tools/make_iphone.py` from the five
land-cover desktop pages and the four HR pages (rerun it after changing any of them). It works
offline once opened online.

Live at **https://bdcwmn.github.io/sailplane/iphone/** (GitHub Pages from `main`, repository
https://github.com/bdcwmn/sailplane, public). To update the phones: rebuild with
`make_iphone.py`, commit and push; Pages republishes in a minute or two, and each phone picks up
the new version the next time it opens the app with a connection.

- **Files:** `index.html` (launcher: pick a site; shows "Saved on this device" once everything is
  cached), `sailplane.html`, `rvss.html`, `tsa.html`, `yyj.html`, `yyc.html`, `manifest.webmanifest`, `sw.js`,
  and `icon-180/192/512.png` (a white glider on a sky gradient, drawn by the script).
  HR: `rvss_hr.html`, `tsa_hr.html`, `yyj_hr.html`, `yyc_hr.html`, listed under "High
  resolution" in the launcher.
- **HR pages:** 4.4–8.2 MB each (27 MB together), so they are not saved on install, which would
  download them again with every update. `sw.js` saves each in its own cache, `hr-imagery`
  (not named `sailplane-…`, so an update's clean-up leaves it), the first time it is opened, under
  `name?v=<hash of the page>`. A rebuild that changes an HR page changes its hash in `sw.js`; the
  next open then downloads the new version and deletes the old. Offline, the saved version opens
  (an older one if that is all there is); one never opened shows "Not saved on this device yet".
  The launcher marks each one saved. The imagery needs about 300 MB of memory (YYC 400 MB):
  not yet tried on a real phone, where an older iPhone may reload the page under that load.
- **Touch controls:** ◀ and ▶ (84 px, bottom corners, beside the gauge pod) start a turn that way;
  either one during a turn flies straight, and the active one lights up. Hold **▲ Look** to look
  up. **Brakes** (above ☰) steps the airbrakes closed, half, full. **☰** opens a menu (pause, time warp, map, overlay, thermal markers, units, vario sound,
  quiet near zero (the vario dead band), help, restart, all sites); the sim pauses while it is open. Tapping the view still toggles a
  turn, and after a landing it restarts. The keyboard still works (iPad with a keyboard).
- **Layout:** `viewport-fit=cover`; the HUD, map and buttons stay clear of the notch and home
  bar (safe-area insets, read into `SAFE` from a hidden probe). On screens under 500 px tall the
  gauges are larger (`pt` at 66 % of the height) and the map is at most 36 % of the height.
  Holding the phone upright shows "Turn your phone sideways".
- **Offline:** `sw.js` caches every file on install and answers from the cache first. Its cache
  name holds a hash of the files, so a rebuild makes phones fetch the new version (on the next
  launch with a connection) and drops the old cache. The pages register it only over HTTPS or on
  localhost. Needs iOS 16.4 or later (`DecompressionStream`).
- **Self-refresh:** each page (`SW_REG` in `make_iphone.py`) asks for a new `sw.js` at launch
  and whenever the app comes back to the front, which matters because iOS keeps home-screen
  apps suspended rather than relaunching them. The new worker takes over only once it has saved
  every file; the page then reloads itself, showing "Updated to the latest version" for 3 s,
  but only when no flight would be lost: on the site list, a start screen or after landing,
  never mid-flight, with the menu or help open (`window.safeToReload`). A version found during
  a flight waits for the landing or restart. Not on the first install. Phones that have the
  app from before this (2026-12-19) need one manual relaunch to get it: open the app online,
  wait a few seconds, swipe it away and open it again.
- **Testing updates:** headless Firefox's `--screenshot` mode can't show this, since it stops
  the page from navigating. Drive Firefox through Marionette instead (`firefox --headless
  --marionette`, a few lines of Python speaking its JSON protocol on port 2828): install, change
  the cache name in `sw.js` and the page's title on the server, relaunch, and poll the title.
- **Installing:** serve `iphone/` over HTTPS (for example GitHub Pages), open it in Safari, tap
  Share → Add to Home Screen, and open it once from the home screen while online.
- **Tested** with headless Firefox at 844 × 390 (iPhone 14 landscape): flight view, menu, start
  screen and launcher; the service worker cached all files, and with the web server stopped
  the pages still loaded from the cache. Confirmed working on an iPhone on 2026-12-12. HR pages
  (Marionette, 2026-12-19): not saved on install; saved on first open and marked in the launcher;
  opened offline from the cache; a never-opened one shows the "Not saved" page; a changed hash
  replaced the saved copy with the new version.

## Files

- `sailplane.html`: the simulator (generated terrain).
- `RVSS_sailplane.html`: the simulator over real terrain around RVSS.
- `TSA_sailplane.html`: the simulator over real terrain around Taipei Songshan.
- `YYJ_sailplane.html`: the simulator over real terrain around Victoria International, BC.
- `YYC_sailplane.html`: the simulator over real terrain around Calgary International, Alberta, with the foothills and the front ranges.
- `YYJ_HR_sailplane.html`, `TSA_HR_sailplane.html`, `RVSS_HR_sailplane.html`, `YYC_HR_sailplane.html`: the same four with 10 m Sentinel-2 satellite imagery draped over the terrain.
- `iphone/`: the iPhone / iPad web app (touch controls, offline), made by `tools/make_iphone.py`.
- `tools/`: scripts that prepared the RVSS, TSA and YYJ terrain, land-cover, imagery and overlay data, and build the pages.
- `happy_landing.jpeg`: original photo of the painted wooden square.
- `happy_landing_straight.jpg`: that photo straightened, cropped to the wood and brightened
  (1400×1400, EXIF and GPS removed). The start screen embeds a 900 px copy of it.

## How it works

World units are metres and seconds; x = east, z = north, y = up.

- **Rendering:** Canvas 2D software renderer, no WebGL and no libraries. Terrain is a
  quadtree of cells: 125 m near the glider, up to 1000 m out to 14 km, drawn back to front
  (painter's algorithm). Bank is a rotation of the whole canvas. Each cell's outline is sampled
  every 125 m along its edges, so there are no cracks between cells of different sizes; keep that
  if you change the terrain renderer.
- **Terrain:** Gaussian hills and elongated ridges from a seeded RNG, so the terrain is the same
  every time. The ridges mostly lie across the wind. Heights are precomputed into a 321×321
  heightmap at 125 m spacing; `hAt()` interpolates it.
- **Wind:** steady, `WIND_FROM_DEG` / `WIND_SPEED`.
- **Ridge lift:** the wind velocity dotted with the terrain slope, averaged with the slope just
  downwind. It decays with height above ground over a depth that scales with hill height. The
  downwind side of a hill gives sink at 0.8× strength.
- **Sun:** solar elevation and azimuth for latitude 45° and declination 15°. The clock starts at
  11:00 and runs `TIME_SCALE` (12×) faster than flight time.
- **Heating:** sun on the slope (from the slope's angle to the sun) plus overall sun height,
  boosted on high ground and cut to 35% in cloud shadow.
- **Thermals:** they spawn near the glider where heating is high. Each grows over 40 s, holds,
  and fades over its last 60 s; lifetime is 5–12 min. The lift has a Gaussian core with a ring of
  sinking air around it. The column leans downwind (`RISE` = 3 m/s) and the lift fades out
  approaching cloudbase.
- **Clouds:** a cloud forms 45 s after a thermal starts (if it is strong enough) and sits on top
  of the column. When the thermal dies, the cloud breaks free, drifts with the wind and fades over
  4–7 min. Clouds cast shadows offset by the sun's position. Inside a cloud the view goes white.
- **Glider:** 25 m/s cruise, 35° bank in turns, turn rate g·tan(bank)/V. Sink is a simple
  polar times (load factor)^1.5. Vertical speed = lift − sink. The vario lags about 0.9 s.
- **Yaw string:** swings briefly when rolling in or out of a turn (adverse yaw), plus turbulence
  that grows with lift strength and how fast the lift changes.
- **Landing:** touching the ground ends the flight; R restarts.

## Settings worth changing

Constants in the script of `sailplane.html`:

| Constant | Default | Effect |
|---|---|---|
| `WIND_FROM_DEG`, `WIND_SPEED` | 265°, 7 m/s | Wind direction and strength |
| `TIME_SCALE` | 12 | How fast the sun moves |
| `tod` (in `resetWorld`) | 11.0 | Start time of day |
| `STRONG_CHANCE` | 0.08 | Share of strong thermals |
| `RISE` | 3.0 | Thermal lean (lower = more lean) |
| `BANK` | 35° | Bank angle in turns |
| `HALF_FOV` | 47° | Half the horizontal field of view (42 gives less edge distortion) |
| `BASE_LOOK` | 7° (RVSS: −4°) | Default upward tilt of the view; the RVSS page looks 4° down so the field shows ahead at the start, even in a wide window |
| `START` | ridge upwind face | Launch position and heading |

## Testing

There is no Node on this machine. Check the page with headless Firefox (set `HOME` to a
scratch folder so it gets a clean profile):

```sh
HOME=/tmp/fx firefox --headless --no-remote --screenshot shot.png --window-size=1280,800 file:///path/to/test.html
```

The RVSS page unpacks its data asynchronously, so a `file://` screenshot is taken before the
first frame and comes out black. Serve the test copy from a small local HTTP server that also
answers a `/slow` image request after a few seconds, and add `<img src="/slow">` to the page:
the screenshot then waits for the load event.

For testing, use a copy of the page with an inline `window.onerror` handler that writes errors
onto the page, and with `state = 'fly'` set and the `#splash` overlay closed, so it skips the start screen.

For anything that needs time or input (landings, the iPhone buttons, the self-refresh), drive
Firefox through Marionette (`firefox --headless --marionette`, a short Python client speaking its
JSON protocol on port 2828; `WebDriver:ExecuteScript` runs in the page). Add
`window.dbg = s => eval(s);` to a test copy just before the main loop: it reaches the page's own
variables (`g`, `state`, `spoiler`, `land`, ...) even where they live inside the async loader.
The landing tests placed the glider 40 m above a runway, crabbed so it tracks down it, and read
`land`, `landedWhere` and `landingLines()` after the roll.
