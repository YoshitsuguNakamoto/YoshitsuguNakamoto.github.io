// Offline support: keep the app files in a cache; use the network first (skipping the browser cache) so updates arrive.
const CACHE = "ortho-notebook-v18";
const FILES = ["./", "./index.html", "./manifest.json", "./icon-180.png", "./icon-192.png", "./icon-512.png", "../nakamon.png"];
self.addEventListener("install", e => { e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES))); self.skipWaiting(); });
self.addEventListener("activate", e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k))))); self.clients.claim(); });
self.addEventListener("fetch", e => {
  if (e.request.method !== "GET" || new URL(e.request.url).origin !== location.origin) return;
  if (e.request.headers.has("range") || /\.(mp4|m4v|mov)$/i.test(new URL(e.request.url).pathname)) return;   // videos: let the browser stream them (range requests), never cache

  e.respondWith(fetch(e.request.url, {cache: "no-cache"}).then(r => r.redirected ? fetch(e.request) : r).then(r => { const c = r.clone(); caches.open(CACHE).then(x => x.put(e.request, c)); return r; })
    .catch(() => caches.match(e.request, {ignoreSearch: true})));
});
