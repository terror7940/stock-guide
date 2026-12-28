const CACHE_NAME = "stock-guide-v7";
const CORE_ASSETS = [
  "./",
  "./index.html",
  "./manifest.webmanifest",
  "./icon-192.png",
  "./icon-512.png",
  "./data/stocks.json",
  "./data/charts.json"
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(CORE_ASSETS)).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = req.url;

  // Network-first for market data (query strings like ?t=123 included) so fresh prices/charts show up right away.
  // Offline fallback ignores the cache-busting query string and uses the last stored copy.
  if (url.includes("/data/stocks.json") || url.includes("/data/charts.json")) {
    event.respondWith(
      fetch(req, { cache: "no-store" }).then((res) => {
        if (res && res.ok) {
          const copy = res.clone();
          const key = new URL(req.url);
          key.search = "";
          caches.open(CACHE_NAME).then((cache) => cache.put(key.href, copy));
        }
        return res;
      }).catch(() =>
        caches.match(req, { ignoreSearch: true }).then((cached) => cached || caches.match(new URL(req.url).pathname, { ignoreSearch: true }))
      )
    );
    return;
  }

  // Network-first for HTML so installed PWAs pick up updates right away
  if (req.mode === "navigate" || url.split("?")[0].endsWith("/index.html") || url.split("?")[0].endsWith("/")) {
    event.respondWith(
      fetch(req).then((res) => {
        const copy = res.clone();
        caches.open(CACHE_NAME).then((cache) => cache.put(req, copy));
        return res;
      }).catch(() => caches.match(req, { ignoreSearch: true }))
    );
    return;
  }

  event.respondWith(
    caches.match(req, { ignoreSearch: true }).then((cached) => cached || fetch(req))
  );
});
