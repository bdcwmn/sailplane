// Sailplane service worker: keeps the whole app on the device so it runs offline.
// Made by tools/make_iphone.py; the cache name changes whenever any file changes.
const CACHE = 'sailplane-7c1bb1afaa44';
const FILES = ["./", "index.html", "sailplane.html", "rvss.html", "tsa.html", "yyj.html", "yyc.html", "manifest.webmanifest", "icon-180.png", "icon-192.png", "icon-512.png"];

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

// cache first: the saved copy answers at once, with or without a network
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  e.respondWith(caches.match(e.request, { ignoreSearch: true }).then(r => r || fetch(e.request)));
});
