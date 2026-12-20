// TerraCheck service worker: caches the app shell and the pinned CDN libraries so repeat visits start instantly and the
// app (import, drawing, geometry QA) keeps working offline. Remote GIS services, basemap tiles and place search are never
// cached here — intersection results must always come from the live services.
const VERSION = 'terracheck-v1';
const SHELL = `${VERSION}-shell`;      // same-origin files: index.html, layer registry, icons
const LIBS = `${VERSION}-libs`;        // version-pinned CDN files (immutable) and web fonts
const SHELL_FILES = ['./', './index.html', './layer-registry.json', './terracheck-icon.png'];
const IMMUTABLE_HOSTS = new Set(['cdn.jsdelivr.net', 'fonts.gstatic.com']);
const FONT_CSS_HOST = 'fonts.googleapis.com';

self.addEventListener('install', event => {
  event.waitUntil((async () => {
    const cache = await caches.open(SHELL);
    // one missing file must not block installation
    await Promise.all(SHELL_FILES.map(url => cache.add(new Request(url, { cache: 'reload' })).catch(() => {})));
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', event => {
  event.waitUntil((async () => {
    for (const key of await caches.keys()) if (!key.startsWith(VERSION)) await caches.delete(key);
    await self.clients.claim();
  })());
});

const cacheable = response => response && (response.ok || response.type === 'opaque');

async function cacheFirst(request) {
  const cache = await caches.open(LIBS);
  const hit = await cache.match(request);
  if (hit) return hit;
  const response = await fetch(request);
  if (cacheable(response)) cache.put(request, response.clone()).catch(() => {});
  return response;
}

// Network first (so a new deploy is picked up immediately), cache when offline.
async function networkFirst(request, cacheName) {
  const cache = await caches.open(cacheName);
  try {
    const response = await fetch(request);
    if (response.ok) cache.put(request, response.clone()).catch(() => {});
    return response;
  } catch (error) {
    const hit = await cache.match(request, { ignoreSearch: request.mode === 'navigate' });
    if (hit) return hit;
    throw error;
  }
}

// Cached copy immediately, refreshed in the background for the next visit.
async function staleWhileRevalidate(request, cacheName, event) {
  const cache = await caches.open(cacheName);
  const hit = await cache.match(request);
  const refresh = fetch(request).then(response => {
    if (response.ok) cache.put(request, response.clone()).catch(() => {});
    return response;
  });
  if (hit) { event.waitUntil(refresh.catch(() => {})); return hit; }
  return refresh;
}

self.addEventListener('fetch', event => {
  const { request } = event;
  if (request.method !== 'GET') return;
  const url = new URL(request.url);
  if (url.origin === self.location.origin) {
    if (request.mode === 'navigate' || url.pathname.endsWith('.html') || url.pathname.endsWith('/')) {
      event.respondWith(networkFirst(request, SHELL));
    } else if (/\.(json|ya?ml|png|svg|pdf)$/i.test(url.pathname)) {
      // the registry changes rarely; a new version is used from the next visit on
      event.respondWith(staleWhileRevalidate(request, SHELL, event));
    }
    return;
  }
  if (IMMUTABLE_HOSTS.has(url.hostname)) { event.respondWith(cacheFirst(request)); return; }
  if (url.hostname === FONT_CSS_HOST) { event.respondWith(staleWhileRevalidate(request, LIBS, event)); return; }
  // everything else (GIS services, basemap tiles, search) goes straight to the network
});
