// Sailplane service worker: keeps the whole app on the device so it runs offline.
// Made by tools/make_iphone.py; the cache name changes whenever any file changes.
const CACHE = 'sailplane-280089b882e0';
const FILES = ["./", "index.html", "sailplane.html", "rvss.html", "tsa.html", "yyj.html", "yyc.html", "manifest.webmanifest", "icon-180.png", "icon-192.png", "icon-512.png"];
// HR pages: saved in their own cache the first time each is opened, under name?v=<hash of the page>
const HR_CACHE = 'hr-imagery';
const HR = {"rvss_hr.html": "9dd66f5e168b", "tsa_hr.html": "8bca776f284d", "yyj_hr.html": "24462f680e13", "yyc_hr.html": "9b1978640023"};

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE)
    .then(c => c.addAll(FILES.map(f => new Request(f, { cache: 'reload' }))))
    .then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k.startsWith('sailplane-') && k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

// an HR page: the saved copy of this version, else download and save it (dropping older
// versions), else, offline, any older version that is still saved
async function hrPage(name) {
  const c = await caches.open(HR_CACHE), key = new URL(name + '?v=' + HR[name], self.registration.scope).href;
  const hit = await c.match(key);
  if (hit) return hit;
  const old = (await c.keys()).filter(r => new URL(r.url).pathname.endsWith('/' + name));
  try {
    const r = await fetch(new Request(name, { cache: 'reload' }));
    if (r.ok) { await c.put(key, r.clone()); for (const o of old) await c.delete(o); }
    return r;
  } catch (err) {
    if (old.length) return c.match(old[0]);
    return new Response(`<!DOCTYPE html><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Not saved yet</title><body style="margin:0;padding:24px;background:#0b0f15;color:#dde6ef;font:17px/1.5 system-ui,sans-serif">
<h1 style="font-size:22px;color:#fff">Not saved on this device yet</h1>
<p>The high-resolution sites download the first time they are opened. Open this one once with
a connection; after that it flies without Wi-Fi.</p><p><a href="index.html" style="color:#7fb2ff">All sites</a></p>`,
      { status: 503, headers: { 'Content-Type': 'text/html; charset=utf-8' } });
  }
}

// cache first: the saved copy answers at once, with or without a network
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  const name = new URL(e.request.url).pathname.split('/').pop();
  if (HR[name]) { e.respondWith(hrPage(name)); return; }
  e.respondWith(caches.open(CACHE).then(c => c.match(e.request, { ignoreSearch: true })).then(r => r || fetch(e.request)));
});
