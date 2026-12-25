// Calle Brava Multijugador como app instalable: al instalarse guarda una copia de todo el juego;
// después siempre intenta traer lo último de internet y, si no hay conexión (o tarda más de 4 s), usa la copia guardada. Solo toca esta carpeta (cbm/)
// y lo de afuera que usa el juego.
const CACHE = 'calle-brava-rm-v2';
const RAIZ = new URL('./', self.location).href;
const PROPIOS = ['./', 'manifest.webmanifest', 'icono-192.png', 'icono-512.png', '../modelos.js', '../personas.js', '../calle.js', 'peerjs.min.js'];
const AJENOS = ['https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js', 'https://fonts.googleapis.com/css2?family=Bungee&family=Rubik:wght@400;600;800&display=swap'];
const guardar = (k, url, opt) => fetch(url, opt).then(r => { if (r && (r.ok || r.type === 'opaque')) return k.put(url, r); }).catch(() => {});
self.addEventListener('install', e => {
  self.skipWaiting();
  e.waitUntil(caches.open(CACHE).then(k => Promise.all([...PROPIOS.map(u => guardar(k, new URL(u, RAIZ).href, { cache: 'reload' })), ...AJENOS.map(u => guardar(k, u, { mode: 'no-cors' }))])));
});
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
function esDelJuego(url) {
  if (url === RAIZ || url === RAIZ + 'index.html' || url === RAIZ + 'manifest.webmanifest' || ['modelos.js', 'personas.js', 'calle.js'].some(f => url === new URL('../' + f, RAIZ).href) || url === RAIZ + 'peerjs.min.js' || /^.*\/icono-\d+(-mask)?\.png$/.test(url) && url.startsWith(RAIZ) && !url.slice(RAIZ.length).includes('/')) return true;
  return url.startsWith('https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/') || url.startsWith('https://fonts.googleapis.com/') || url.startsWith('https://fonts.gstatic.com/');
}
self.addEventListener('fetch', e => {
  const req = e.request, url = req.url.split('#')[0].split('?')[0];
  if (req.method !== 'GET' || !esDelJuego(url)) return;
  const copia = () => caches.open(CACHE).then(k => k.match(req, { ignoreSearch: true }).then(r => r || (url === RAIZ + 'index.html' ? k.match(RAIZ) : undefined)));
  const red = fetch(req).then(r => {
    if (r && (r.ok || r.type === 'opaque')) { const c = r.clone(); caches.open(CACHE).then(k => k.put(req, c)); }
    return r;
  });
  const lenta = new Promise(ok => setTimeout(ok, 4000)).then(copia).then(r => r || red);   // con señal muy mala no se queda esperando
  e.respondWith(Promise.race([red.catch(() => copia().then(r => r || Promise.reject(new Error('sin conexión')))), lenta]));
});
