const CACHE_NAME = 'turbo-fury-3d-v14';
const CORE_ASSETS = [
  './',
  './index.html',
  './manifest.json',
  './shared_profile.js',
  './podium_overlay.js',
  './assets/podium/podium_base.png',
  './assets/podium/driver_1st.png',
  './assets/podium/driver_2nd.png',
  './assets/podium/driver_3rd.png',
  './assets/podium/crowd_celebration.png',
  './vendor/three.min.js',
  './icons/icon-192.png',
  './icons/icon-512.png',
  './modes/arcade.html',
  './modes/interlagos.html',
  './modes/classic.html',
  './modes/madmax.html'
];

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then(cache => cache.addAll(CORE_ASSETS))
      .then(() => self.skipWaiting())
      .catch(() => self.skipWaiting())
  );
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(k => k !== CACHE_NAME).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

// Network-First: sempre entrega a versão mais recente quando online/local, e cai para o cache 100% offline sem internet!
self.addEventListener('fetch', event => {
  if (event.request.method !== 'GET') return;
  event.respondWith(
    fetch(event.request).then(res => {
      if (res && res.status === 200 && res.type === 'basic') {
        const clone = res.clone();
        caches.open(CACHE_NAME).then(c => c.put(event.request, clone)).catch(() => {});
      }
      return res;
    }).catch(() => caches.match(event.request))
  );
});
