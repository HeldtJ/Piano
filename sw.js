'use strict';

const CACHE_VERSION = 'v10';
const CORE_CACHE = 'pianopractice-core-' + CACHE_VERSION;

const CORE_ASSETS = [
  './',
  './index.html',
  './manifest.webmanifest',
  './icons/icon-192.png',
  './icons/icon-512.png',
  './icons/icon-512-maskable.png',
  './icons/apple-touch-icon.png',
  './icons/favicon-32.png',
  './favicon.ico'
];

function resolveScopedUrl(rel) {
  return new URL(rel, self.registration.scope).href;
}

self.addEventListener('install', (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(CORE_CACHE);
    await Promise.all(
      CORE_ASSETS.map(async (rel) => {
        const fullUrl = resolveScopedUrl(rel);
        const res = await fetch(new Request(fullUrl, { cache: 'no-store' }));
        if (!res.ok) {
          throw new Error('Falha ao armazenar recurso inicial: ' + fullUrl + ' (' + res.status + ')');
        }
        await cache.put(fullUrl, res);
      })
    );
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(
      keys
        .filter((key) => key.startsWith('pianopractice-') && key !== CORE_CACHE)
        .map((key) => caches.delete(key))
    );
    await self.clients.claim();
  })());
});

self.addEventListener('message', (event) => {
  if (event.data && event.data.type === 'SKIP_WAITING') {
    self.skipWaiting();
  }
});

async function handleNetworkFirst(request, cacheKey, fallbackUrl, mirrorUrl) {
  const cache = await caches.open(CORE_CACHE);
  const prevRes = await cache.match(cacheKey);
  try {
    const netRes = await fetch(new Request(request, { cache: 'no-store' }));
    if (netRes && netRes.ok) {
      try {
        await cache.put(cacheKey, netRes.clone());
        if (mirrorUrl && mirrorUrl !== cacheKey) {
          await cache.put(mirrorUrl, netRes.clone());
        }
      } catch (_) {}
      return netRes;
    }
    if (prevRes) return prevRes;
    if (fallbackUrl) {
      const fb = await cache.match(fallbackUrl);
      if (fb) return fb;
    }
    return netRes;
  } catch (err) {
    if (prevRes) return prevRes;
    if (fallbackUrl) {
      const fb = await cache.match(fallbackUrl);
      if (fb) return fb;
    }
    return new Response('', { status: 503, statusText: 'Offline' });
  }
}

async function handleCoreAsset(request, cacheKey) {
  const cache = await caches.open(CORE_CACHE);
  const cachedRes = await cache.match(cacheKey);
  if (cachedRes) return cachedRes;
  try {
    const netRes = await fetch(new Request(request, { cache: 'no-store' }));
    if (netRes && netRes.ok) {
      try {
        await cache.put(cacheKey, netRes.clone());
      } catch (_) {}
    }
    return netRes;
  } catch (err) {
    return new Response('', { status: 503, statusText: 'Offline' });
  }
}

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;

  const reqUrl = new URL(req.url);
  if (reqUrl.origin !== self.location.origin) return;

  const scopeUrl = new URL(self.registration.scope);
  if (!reqUrl.pathname.startsWith(scopeUrl.pathname)) return;

  const relPath = reqUrl.pathname.slice(scopeUrl.pathname.length);
  const cacheKey = reqUrl.origin + reqUrl.pathname;

  if (
    req.mode === 'navigate' ||
    relPath === '' ||
    relPath === 'index.html' ||
    relPath === 'manifest.webmanifest'
  ) {
    const fallbackUrl =
      relPath === 'manifest.webmanifest' ? null
        : relPath === 'index.html' ? resolveScopedUrl('./')
        : resolveScopedUrl('./index.html');
    const mirrorUrl =
      relPath === '' ? resolveScopedUrl('./index.html')
        : relPath === 'index.html' ? resolveScopedUrl('./')
        : null;
    event.respondWith(handleNetworkFirst(req, cacheKey, fallbackUrl, mirrorUrl));
    return;
  }

  event.respondWith(handleCoreAsset(req, cacheKey));
});
