const CACHE_VERSION = "disastero-v1.0.0";
const OFFLINE_ASSETS = [
  "/offline",
  "/manifest.json",
  "/icons/icon-192.png",
  "/icons/icon-512.png",
  "/brand/disastero-mark.png",
  "/brand/disastero-logo.png",
  "/offline-guidance.json",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_VERSION).then((cache) => cache.addAll(OFFLINE_ASSETS)).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE_VERSION).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const { request } = event;
  if (request.method !== "GET") return;
  const url = new URL(request.url);

  // Never serve cached forecasts or live alerts as current when offline
  if (url.pathname.includes("/api/v1/weather/forecast") || url.pathname.includes("/api/v1/alerts")) {
    return;
  }

  if (request.mode === "navigate") {
    event.respondWith(
      fetch(request).catch(() => caches.match("/offline").then((r) => r || Response.error()))
    );
    return;
  }

  if (url.origin === self.location.origin) {
    event.respondWith(
      caches.match(request).then(
        (cached) =>
          cached ||
          fetch(request).then((resp) => {
            if (resp && resp.status === 200 && url.pathname.startsWith("/_next/static")) {
              const clone = resp.clone();
              caches.open(CACHE_VERSION).then((c) => c.put(request, clone));
            }
            return resp;
          })
      )
    );
  }
});
