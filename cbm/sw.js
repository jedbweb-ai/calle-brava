// Calle Brava Multijugador como app instalable: siempre intenta traer lo último de internet
// y solo si no hay conexión usa la copia guardada. Solo toca esta carpeta (cbm/)
// y lo de afuera que usa el juego.
const CACHE = 'calle-brava-m-v1';
const RAIZ = new URL('./', self.location).href;
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
function esDelJuego(url) {
  if (url === RAIZ || url === RAIZ + 'index.html' || url === RAIZ + 'manifest.webmanifest' || url === RAIZ + 'peerjs.min.js' || /^.*\/icono-\d+(-mask)?\.png$/.test(url) && url.startsWith(RAIZ) && !url.slice(RAIZ.length).includes('/')) return true;
  return url.startsWith('https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/') || url.startsWith('https://fonts.googleapis.com/') || url.startsWith('https://fonts.gstatic.com/');
}
self.addEventListener('fetch', e => {
  const req = e.request, url = req.url.split('#')[0].split('?')[0];
  if (req.method !== 'GET' || !esDelJuego(url)) return;
  e.respondWith(fetch(req).then(r => {
    if (r && (r.ok || r.type === 'opaque')) { const c = r.clone(); caches.open(CACHE).then(k => k.put(req, c)); }
    return r;
  }).catch(() => caches.match(req, { ignoreSearch: true }).then(r => r || Promise.reject(new Error('sin conexión')))));
});
