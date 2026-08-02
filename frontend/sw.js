// StudyTrack service worker - makes the dashboard installable and lets the
// static shell (HTML/CSS/JS/icons) load instantly, even offline.
//
// Deliberately NOT cached: any request to the FastAPI backend (/students/,
// /courses/, /notes/, /assistant/..., /docs). Roster and note data must
// always be fresh - caching API responses would show stale grades/notes
// after an edit. Bump CACHE_NAME whenever a static asset changes so old
// clients pick up the new version instead of serving a stale cached copy.
const CACHE_NAME = "studytrack-shell-v1";
const SHELL_ASSETS = [
  "/",
  "/index.html",
  "/style.css",
  "/app.js",
  "/manifest.json",
  "/icons/icon-192.png",
  "/icons/icon-512.png",
];

// API paths that must always hit the network, never the cache.
const API_PREFIXES = ["/students", "/courses", "/notes", "/assistant", "/docs", "/openapi.json"];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(SHELL_ASSETS))
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((names) =>
      Promise.all(
        names
          .filter((name) => name !== CACHE_NAME)
          .map((name) => caches.delete(name))
      )
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);

  // Never intercept API calls - always go straight to the network so data
  // is never stale. If the network is down, let the request fail normally;
  // app.js already shows a visible error banner for that case.
  if (API_PREFIXES.some((prefix) => url.pathname.startsWith(prefix))) {
    return;
  }

  // Cache-first for the static shell: instant loads, works offline.
  event.respondWith(
    caches.match(event.request).then((cached) => {
      return (
        cached ||
        fetch(event.request).then((response) => {
          // Only cache successful same-origin GET responses.
          if (event.request.method === "GET" && response.ok) {
            const responseClone = response.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(event.request, responseClone));
          }
          return response;
        })
      );
    })
  );
});
