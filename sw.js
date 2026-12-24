'use strict';
const VERSION = 'dictionary-v1';
const SHELL = ['./', 'index.html', 'app.js', 'manifest.webmanifest', 'icon-180.png', 'icon-512.png', 'data/files.json'];

self.addEventListener('install', event => {
  event.waitUntil((async () => {
    const store = await caches.open(VERSION);
    await store.addAll(SHELL);
    const files = await (await store.match('data/files.json')).json();
    // A few at a time; anything already saved is skipped, so a dropped download resumes.
    for (let i = 0; i < files.length; i += 4) {
      await Promise.all(files.slice(i, i + 4).map(async f => (await store.match(f)) || store.add(f)));
    }
    self.skipWaiting();
  })());
});

self.addEventListener('activate', event => {
  event.waitUntil((async () => {
    for (const name of await caches.keys()) if (name.startsWith('dictionary-') && name !== VERSION) await caches.delete(name);
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', event => {
  if (event.request.method !== 'GET') return;
  event.respondWith(caches.open(VERSION).then(store => store.match(event.request, { ignoreSearch: true }))
    .then(hit => hit || fetch(event.request)));
});
