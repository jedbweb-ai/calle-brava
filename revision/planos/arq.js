/* COPIA para `revision/` (23/12/2026): todo más grande y pasos más anchos (dos personas a la par). El original es planos/arq.js. Escribe revision/planos/planos-arq.json; con --embed lo copia a los dos index.html de revision/. */
/* Planos de arquitectura de Calle Brava (versión 2, 7/12/2026).
   Acá se dibujan las plantas (como datos), se amueblan, se validan y se generan:
     node planos/arq.js            → valida y escribe planos/planos-arq.json
     node planos/arq.js --svg DIR  → además dibuja cada planta en DIR (un .svg por plano)
   El JSON se copia tal cual a `const PLANOS_ARQ = …` en index.html.

   Criterios (salen de plantas reales de casas y departamentos):
   1. Cada planta es UN rectángulo compacto partido en ambientes, sin huecos ni tiras largas: se entra a un hall o al estar,
      y un pasillo corto reparte a dormitorios y baño. Nada de cuartos en fila uno detrás del otro.
   2. Lo social adelante (estar, comedor, cocina), lo privado atrás o arriba. El baño siempre sobre el pasillo.
   3. Ambientes grandes (medidas reales × 1,3 o más) para que se pueda caminar y pelear adentro.
   4. Cada ambiente va amueblado completo, como en un plano de revista: los muebles se ubican acá, uno por uno
      (`pared`, `centro`), sin tapar puertas y dejando paso; el juego solo los dibuja donde dice el plano.
   5. Escalera de verdad: caja de escalera en U, dos tramos con descanso (`cajaEscalera`). El motor es 2D, así que la planta
      alta queda al costado de la caja (como en los planos que muestran "planta baja | planta alta") y 3 m más arriba.
   6. Monoblock y edificio = palier, caja de escalera y pasillo con VARIOS departamentos, cada uno con estar-cocina,
      dormitorio y baño.

   Reglas del motor: todo rectangular; X izquierda(−)/derecha(+), Z fondo(−)/calle(+); el salón de entrada está centrado
   en (0,0) y mide `salon.w` × `salon.d`. Paredes: N = fondo, S = calle, W = izquierda, E = derecha. */
const fs = require('fs'), path = require('path');
const PLANOS = {};
let P = null, ESC = 1;   // ESC: cuánto se agranda lo que se dibuja (las viviendas se dibujaron primero y después se pidió más lugar: × 1,2)
const r1 = v => Math.round(v * 100) / 100;
function plano(tipo, nombre, idea, salon, fn) {
  salon = Object.assign({}, salon, { w: r1(2 * r1(salon.w / 2 * ESC)), d: r1(2 * r1(salon.d / 2 * ESC)) }); if (salon.mostrador) salon.mostrador = r1(salon.mostrador * ESC);
  P = { nombre, idea, salon, cuartos: [], puertas: [], gente: [], botin: [], _occ: {}, _fr: {}, _m: {}, _avisos: [] };
  P._s = [-salon.w / 2, salon.w / 2, -salon.d / 2, salon.d / 2];
  fn(); if (P.trasX !== undefined) P.trasX = r1(P.trasX * ESC); cerrar(); delete P._s; delete P._occ; delete P._fr; delete P._m; delete P._avisos; (PLANOS[tipo] = PLANOS[tipo] || []).push(P); P = null;
}
const PISO = { boveda: 'concreto', gerencia: 'parquet', sala: 'parquet', bodega: 'terra', cofres: 'marble', deposito: 'terra', oficina: 'parquet', camara: 'azulejo', laboratorio: 'azulejo', bano: 'azulejo', cocina: 'azulejo', lavadero: 'azulejo', dormitorio: 'parquet', pieza: 'parquet', living: 'parquet', estar: 'parquet', estudio: 'parquet', pasillo: 'parquet' };
function cuarto(uso, nombre, rect, extra) { const c = Object.assign({ uso, nombre, rect: rect.map(v => r1(v * ESC)) }, extra || {}); if (!extra || !extra.pisoFijo) { if (PISO[uso] && (!c.piso || c.piso === 'terra' || c.piso === 'checker' || c.piso === 'vinyl')) c.piso = PISO[uso]; } delete c.pisoFijo; P.cuartos.push(c); return c; }
const rectDe = n => { if (n === 'SALON') return P._s; const c = P.cuartos.find(q => q.nombre === n); if (!c) throw new Error(P.nombre + ': no existe el cuarto ' + n); return c.rect; };
/* puerta entre dos cuartos vecinos; `pos` = coordenada del centro sobre el borde compartido (si falta, al medio) */
function puerta(a, b, pos, ancho = 1.5, vano) {
  if (pos !== undefined) pos *= ESC; const pide = ancho; if (!vano) ancho = Math.min(2.6, r1(ancho * 1.28)); if (vano) ancho = r1((ancho + 0.3) * ESC - 0.3);
  const fin = p => { if (vano) p.push(1); P.puertas.push(p); };
  const A = rectDe(a), B = rectDe(b), eq = (u, v) => Math.abs(u - v) < 0.011;
  const cabe = (lo, hi) => { if (vano) return; const c = pos === undefined ? (lo + hi) / 2 : pos; ancho = r1(Math.max(pide, Math.min(ancho, 2 * Math.min(c - lo, hi - c) - 0.56))); };   // la puerta se agranda hasta donde da la pared
  for (const [xa, xb] of [[A[1], B[0]], [A[0], B[1]]]) if (eq(xa, xb)) { const lo = Math.max(A[2], B[2]), hi = Math.min(A[3], B[3]); if (hi > lo) cabe(lo, hi); if (hi - lo >= ancho + (vano ? 0.19 : 0.49)) { fin([r1(xa), r1(pos === undefined ? (lo + hi) / 2 : pos), 'v', ancho]); return; } }
  for (const [za, zb] of [[A[3], B[2]], [A[2], B[3]]]) if (eq(za, zb)) { const lo = Math.max(A[0], B[0]), hi = Math.min(A[1], B[1]); if (hi > lo) cabe(lo, hi); if (hi - lo >= ancho + (vano ? 0.19 : 0.49)) { fin([r1(pos === undefined ? (lo + hi) / 2 : pos), r1(za), 'h', ancho]); return; } }
  throw new Error(P.nombre + ': ' + a + ' y ' + b + ' no comparten un borde donde entre una puerta');
}
const gente = (cuartoN, rol, cantidad, frases) => P.gente.push({ cuarto: cuartoN, rol, cantidad, frases });
const botin = (cuartoN, nombre, monto) => P.botin.push({ cuarto: cuartoN, nombre, monto });
const PRIV_DEP = '¡EY! ¿QUÉ HACÉS EN MI DEPARTAMENTO?';
const FR_VEC = [['¡ESE ES MI DEPARTAMENTO!', '¡LLAMEN AL PORTERO!'], ['¡NO TENGO NADA, SOY JUBILADO!', '¡SOCORRO, VECINOS!'], ['¡LLEVATE LA TELE PERO NO ME HAGAS NADA!', '¡VOY A LLAMAR AL CONSORCIO!'], ['¡RECIÉN PAGUÉ LAS EXPENSAS, NO ME QUEDA UN MANGO!', '¡PORTERO! ¡PORTEROOO!']];
let nVec = 0;
/* ================= muebles: medidas [a lo largo de la pared, hacia adentro] ================= */
const MB = { cama2: [3.1, 2.25], cama1: [1.85, 2.1], placard: [2.4, 0.65], comoda: [1.3, 0.5], escritorio: [1.5, 1.25], sofa: [2.6, 0.95], sofa2: [1.9, 0.95], sillon: [0.95, 0.95],
  ratona: [1.2, 0.7], tele: [2.2, 0.5], biblio: [1.8, 0.42], mesa6: [2.9, 2.3], mesa4: [2.1, 2.1], mesada: [2.4, 0.65], cocina: [0.75, 0.65], heladera: [0.8, 0.72], isla: [2.0, 0.9],
  inodoro: [0.6, 0.75], bidet: [0.55, 0.65], vanitory: [1.1, 0.55], banera: [1.9, 0.85], ducha: [1.1, 1.1], lavarropas: [0.7, 0.65], pileta: [0.8, 0.6], tender: [1.6, 0.6], termo: [0.6, 0.6],
  planta: [0.6, 0.6], perchero: [0.5, 0.5], zapatero: [1.3, 0.45], consola: [1.4, 0.42], parrilla: [1.5, 0.8], mesaJardin: [1.9, 1.9], reposera: [0.75, 1.9], maceta: [0.7, 0.7],
  estante: [2.0, 0.5], cajas: [1.0, 0.9], archivero: [0.95, 0.55], locker: [1.2, 0.5], mesaTrabajo: [2.0, 0.8], cocinaInd: [1.6, 0.8], horno: [1.4, 1.0], heladeraCom: [1.5, 0.75],
  bolsas: [1.2, 0.8], carro: [0.7, 0.8], matafuego: [0.35, 0.3], cajones: [1.0, 0.7], barril: [0.75, 0.75], freezer: [1.6, 0.75],
  conserje: [2.0, 0.7], ascensor: [2.2, 0.3], boveda: [2.6, 0.45], bolsos: [1.4, 0.6], monitores: [2.4, 0.85], mesaReunion: [2.8, 2.0], vinoteca: [2.4, 0.5],
  ahorros: [0.75, 0.6], buzones: [2.0, 0.3], banco: [1.6, 0.5], bici: [1.7, 0.5], alfombra: [2.6, 1.7], cuadro: [1.0, 0.06] };
const SIN_OBS = new Set(['alfombra', 'cuadro']), ALTOS = new Set(['ascensor', 'boveda', 'monitores', 'vinoteca', 'estante', 'locker', 'horno', 'heladeraCom', 'carro', 'archivero', 'placard', 'heladera', 'biblio', 'ducha', 'perchero', 'termo', 'planta', 'buzones', 'tele']);
const G = 0.13, DIR = [[0, 1], [1, 0], [0, -1], [-1, 0]];   // giro 0 = el frente del mueble mira a +z (pared N), 1 = a +x (pared W), 2 = a −z (pared S), 3 = a −x (pared E)
const cruza = (a, b, m = 0) => a[0] < b[1] + m && a[1] > b[0] - m && a[2] < b[3] + m && a[3] > b[2] - m;
function sitio(n) {
  if (P._m[n]) return P._m[n];
  const r = rectDe(n), zonas = [], f = 1.5;
  for (const [x, z, o, an] of P.puertas) { const h = an / 2 + 0.25;
    if (o === 'h' && x > r[0] && x < r[1]) { if (Math.abs(z - r[2]) < 0.02) zonas.push([x - h, x + h, r[2], r[2] + f, 'N']); else if (Math.abs(z - r[3]) < 0.02) zonas.push([x - h, x + h, r[3] - f, r[3], 'S']); }
    if (o === 'v' && z > r[2] && z < r[3]) { if (Math.abs(x - r[0]) < 0.02) zonas.push([r[0], r[0] + f, z - h, z + h, 'W']); else if (Math.abs(x - r[1]) < 0.02) zonas.push([r[1] - f, r[1], z - h, z + h, 'E']); } }
  if (n === 'SALON') zonas.push([-1.3, 1.3, r[3] - 1.9, r[3], 'S']);
  else if (P.trasX !== undefined && Math.abs(r[2] - Math.min(...P.cuartos.map(c => c.rect[2]))) < 0.02 && P.trasX > r[0] + 0.9 && P.trasX < r[1] - 0.9) zonas.push([P.trasX - 1, P.trasX + 1, r[2], r[2] + 1.6, 'N']);   // la puerta de atrás, en la pared del fondo
  return P._m[n] = { n, r, zonas, occ: [], fr: [], m: [], pers: [] };
}
/* ¿con un mueble más en `q`, se sigue pudiendo caminar entre todas las puertas del cuarto (y hasta lo que hay para abrir)? */
function conecta(S, q) {
  const [x0, x1, z0, z1] = S.r, st = 0.2, rad = 0.5, oc = [...S.occ.filter(c => !c.cuadro).map(c => c.q), q], nx = Math.round((x1 - x0) / st) + 1, nz = Math.round((z1 - z0) / st) + 1;
  const pts = S.zonas.map(z => z[4] === 'N' ? [(z[0] + z[1]) / 2, z0 + 0.72] : z[4] === 'S' ? [(z[0] + z[1]) / 2, z1 - 0.72] : z[4] === 'W' ? [x0 + 0.72, (z[2] + z[3]) / 2] : [x1 - 0.72, (z[2] + z[3]) / 2]).concat(S.acc || []);
  if (!pts.length) return true;
  const libre = (x, z) => x >= x0 + rad && x <= x1 - rad && z >= z0 + rad && z <= z1 - rad && !oc.some(o => x > o[0] - rad && x < o[1] + rad && z > o[2] - rad && z < o[3] + rad);
  const vis = new Uint8Array(nx * nz), I = (x, z) => [Math.round((x - x0) / st), Math.round((z - z0) / st)], c0 = I(...pts[0]), cola = [c0]; if (!libre(x0 + c0[0] * st, z0 + c0[1] * st)) return false; vis[c0[0] + c0[1] * nx] = 1;
  while (cola.length) { const [i, j] = cola.pop(); for (const [di, dj] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const a = i + di, b = j + dj; if (a < 0 || b < 0 || a >= nx || b >= nz || vis[a + b * nx] || !libre(x0 + a * st, z0 + b * st)) continue; vis[a + b * nx] = 1; cola.push([a, b]); } }
  let tot = 0, ok = 0; for (let a = 0; a < nx; a++) for (let b = 0; b < nz; b++) if (libre(x0 + a * st, z0 + b * st)) { tot++; if (vis[a + b * nx]) ok++; }
  if (ok < tot * 0.86) return false;   // que no quede un rincón encerrado
  return pts.every(p => { const [i, j] = I(...p); for (let a = i - 2; a <= i + 2; a++) for (let b = j - 2; b <= j + 2; b++) if (a >= 0 && b >= 0 && a < nx && b < nz && vis[a + b * nx]) return true; return false; });
}
const OPU = { N: 'S', S: 'N', W: 'E', E: 'W' };
function orden(S) {   // paredes de la mejor a la peor para apoyar muebles: primero las que no tienen puertas, y de esas la más larga
  const [x0, x1, z0, z1] = S.r, n = w => S.zonas.filter(q => q[4] === w).length;
  return ['N', 'S', 'W', 'E'].map(w => [w, (w === 'N' || w === 'S' ? x1 - x0 : z1 - z0) - 100 * n(w) + (n(OPU[w]) ? 0.3 : 0)]).sort((a, b) => b[1] - a[1]).map(q => q[0]);
}
function anotar(S, t, q, r, w, d, f, o) {
  const p = { t, x: r1((q[0] + q[1]) / 2), z: r1((q[2] + q[3]) / 2), r, w: r1(w), d, q };
  if (o && o.x) p.e = o.x;
  if (!SIN_OBS.has(t)) { S.occ.push({ q, alto: ALTOS.has(t) }); if (f && !(o && o.sinFr)) S.fr.push(f); } else if (t === 'cuadro') S.occ.push({ q, cuadro: true, alto: true });
  S.m.push(p); return p;
}
/* un mueble apoyado contra una pared; `al` = dónde a lo largo (0 a 1) o `o.en` = coordenada; se corre solo hasta que no tape puertas ni otros muebles */
function pared(S, t, walls, al = 0.5, o = {}) {
  const w = o.L || MB[t][0], d = MB[t][1], [x0, x1, z0, z1] = S.r, sin = SIN_OBS.has(t);
  for (const W of walls) {
    const hz = W === 'N' || W === 'S', lo = (hz ? x0 : z0) + G + 0.04, hi = (hz ? x1 : z1) - G - 0.04; if (hi - lo < w) continue;
    const pref = o.en === undefined ? lo + w / 2 + (hi - lo - w) * al : o.en, C = [];
    for (let u = lo + w / 2; u <= hi - w / 2 + 1e-6; u += 0.05) {
      const q = W === 'N' ? [u - w / 2, u + w / 2, z0 + G, z0 + G + d] : W === 'S' ? [u - w / 2, u + w / 2, z1 - G - d, z1 - G] : W === 'W' ? [x0 + G, x0 + G + d, u - w / 2, u + w / 2] : [x1 - G - d, x1 - G, u - w / 2, u + w / 2], k = 0.8;
      const f = W === 'N' ? [q[0], q[1], q[3], q[3] + k] : W === 'S' ? [q[0], q[1], q[2] - k, q[2]] : W === 'W' ? [q[1], q[1] + k, q[2], q[3]] : [q[0] - k, q[0], q[2], q[3]];
      if (t === 'cuadro') { if (S.zonas.some(z => z[4] === W && cruza(z, q, 0.1)) || S.occ.some(c => c.alto && cruza(c.q, q, 0.25))) continue; }
      else if (t === 'ahorros' && S.occ.some(c => !c.cuadro && cruza(c.q, [f[0] - 0.3, f[1] + 0.3, f[2] - 0.3, f[3] + 0.3]))) continue;
      else if (!sin && (S.zonas.some(z => cruza(z, q)) || S.occ.some(c => !c.cuadro && cruza(c.q, q, 0.06)) || S.occ.some(c => !c.cuadro && cruza(c.q, f, -0.02)) || S.fr.some(s => cruza(s, q, -0.02)))) continue;
      C.push({ u, q, f });
    }
    C.sort((a, b) => Math.abs(a.u - pref) - Math.abs(b.u - pref));
    const best = C.find(c => sin || conecta(S, c.q));
    if (best) { if (t === 'ahorros') (S.acc = S.acc || []).push([(best.f[0] + best.f[1]) / 2, (best.f[2] + best.f[3]) / 2]); return anotar(S, t, best.q, 'NWSE'.indexOf(W), w, d, best.f, o); }
  }
  if (!o.opc) P._avisos.push(S.n + ': no entra ' + t); return null;
}
/* un mueble suelto, lo más cerca posible de (tx, tz) */
function centro(S, t, tx, tz, rot = 0, o = {}) {
  const w = o.L || MB[t][0], d = o.D || MB[t][1], [a, b] = rot % 2 ? [d, w] : [w, d], [x0, x1, z0, z1] = S.r, mg = o.mg === undefined ? 0.75 : o.mg, sin = SIN_OBS.has(t), sep = o.sep === undefined ? 0.65 : o.sep;
  const C = [];
  for (let x = x0 + mg + a / 2; x <= x1 - mg - a / 2 + 1e-6; x += 0.1) for (let z = z0 + mg + b / 2; z <= z1 - mg - b / 2 + 1e-6; z += 0.1) {
    const q = [x - a / 2, x + a / 2, z - b / 2, z + b / 2];
    if (!sin && (S.zonas.some(zq => cruza(zq, q)) || S.occ.some(c => !c.cuadro && cruza(c.q, q, sep)) || (!o.sinFr && S.fr.some(s => cruza(s, q))))) continue;
    const dist = Math.hypot(x - tx, z - tz); if (!o.max || dist <= o.max) C.push({ dist, q });
  }
  C.sort((p, q) => p.dist - q.dist); const best = C.find(c => sin || conecta(S, c.q));
  if (!best) { if (!o.opc) P._avisos.push(S.n + ': no entra ' + t + ' (suelto)'); return null; }
  return anotar(S, t, best.q, rot, MB[t][0] === w ? w : w, d, null, Object.assign({ sinFr: true }, o));
}
const largoP = (S, W) => W === 'N' || W === 'S' ? S.r[1] - S.r[0] : S.r[3] - S.r[2];
const cuadros = (S, n = 2) => { const O = orden(S); for (let k = 0; k < n; k++) pared(S, 'cuadro', [O[k % 4], O[(k + 1) % 4]], k ? 0.3 : 0.6, { opc: 1 }); };

/* ---- recetas por ambiente ---- */
function rDormitorio(n, c) {
  const S = sitio(n), O = c.cab ? [c.cab, ...orden(S).filter(w => w !== c.cab)] : orden(S), area = (S.r[1] - S.r[0]) * (S.r[3] - S.r[2]);
  const cama = pared(S, 'cama2', O, 0.5);
  if (cama) { const dv = DIR[cama.r]; centro(S, 'alfombra', cama.x + dv[0] * 1.5, cama.z + dv[1] * 1.5, cama.r, { mg: 0.3 }); }
  const resto = O.filter(w => !cama || 'NWSE'[cama.r] !== w);
  if (P.botin.some(b => b.cuarto === n)) pared(S, 'ahorros', [...resto].reverse().concat(O[0]), 0.92);
  pared(S, 'placard', [...resto, O[0]], 0.5, { opc: 1 }) || pared(S, 'placard', [...resto, O[0]], 0.5, { L: 1.6 });
  pared(S, 'comoda', [...resto].reverse().concat(O[0]), 0.2, { opc: 1 });
  if (area > 27) pared(S, 'escritorio', [...resto, O[0]], 0.85, { opc: 1 });
  pared(S, 'planta', ['N', 'S', 'W', 'E'], 0, { opc: 1 }); cuadros(S, 2);
}
function rPieza(n, c) {
  const S = sitio(n), O = c.cab ? [c.cab, ...orden(S).filter(w => w !== c.cab)] : orden(S);
  const a = pared(S, 'cama1', O, 0.08), w0 = a ? 'NWSE'[a.r] : O[0];
  if (largoP(S, w0) >= 5) pared(S, 'cama1', [w0], 0.92, { opc: 1 });
  const resto = O.filter(w => w !== w0);
  pared(S, 'placard', [...resto, w0], 0.5); if (P.botin.some(b => b.cuarto === n)) pared(S, 'ahorros', [...resto].reverse().concat(w0), 0.95);
  pared(S, 'escritorio', [...resto].reverse().concat(w0), 0.3, { opc: 1 }); pared(S, 'biblio', [...resto, w0], 0.9, { opc: 1 });
  centro(S, 'alfombra', (S.r[0] + S.r[1]) / 2, (S.r[2] + S.r[3]) / 2, 0, { mg: 0.3 }); cuadros(S, 1);
}
function rBano(n, c) {
  const S = sitio(n), O = orden(S), w = S.r[1] - S.r[0], d = S.r[3] - S.r[2], chico = w * d < 10 || c.toilette;
  if (!chico) { if (!pared(S, 'banera', O, 0, { opc: 1 })) pared(S, 'ducha', O, 0); }
  else if (!c.toilette) pared(S, 'ducha', O, 0, { opc: 1 });
  pared(S, 'vanitory', [...O.slice(1), O[0]], 0.5);
  const ino = pared(S, 'inodoro', [...O.slice(1), O[0]], 1);
  if (ino && !chico) pared(S, 'bidet', ['NWSE'[ino.r]], 1, { opc: 1 });
  if (!chico) pared(S, 'planta', ['N', 'S', 'W', 'E'], 1, { opc: 1 });
}
function rCocina(n, c) {
  const S = sitio(n), O = orden(S), w = S.r[1] - S.r[0], d = S.r[3] - S.r[2], k = O[0], L = largoP(S, k);
  pared(S, 'heladera', [k, O[1]], 0);
  pared(S, 'mesada', [k, O[1]], 0, { L: Math.min(3.6, Math.max(1.6, L - 2.6)) });
  pared(S, 'cocina', [k, O[1]], 0);
  pared(S, 'mesada', [O[1], O[2]], 0.5, { L: 2.2, opc: 1 });
  const cx = (S.r[0] + S.r[1]) / 2, cz = (S.r[2] + S.r[3]) / 2;
  if (Math.min(w, d) >= 5.6) centro(S, 'mesa6', cx, cz, w > d ? 0 : 1, { opc: 1 }) || centro(S, 'mesa4', cx, cz, 0, { opc: 1 });
  else if (Math.min(w, d) >= 4.6) centro(S, 'mesa4', cx, cz, 0, { opc: 1 }) || centro(S, 'isla', cx, cz, w > d ? 0 : 1, { opc: 1 });
  else centro(S, 'isla', cx, cz, w > d ? 0 : 1, { opc: 1 });
  pared(S, 'planta', ['N', 'S', 'W', 'E'], 1, { opc: 1 }); cuadros(S, 1);
}
function rLavadero(n) {
  const S = sitio(n), O = orden(S);
  pared(S, 'lavarropas', O, 0); pared(S, 'pileta', O, 0); pared(S, 'termo', [...O.slice(1), O[0]], 0, { opc: 1 }); pared(S, 'tender', [...O.slice(1), O[0]], 0.6, { opc: 1 });
}
function rEstudio(n) {
  const S = sitio(n), O = orden(S);
  pared(S, 'escritorio', O, 0.5); pared(S, 'biblio', [...O.slice(1), O[0]], 0.25); pared(S, 'biblio', [...O.slice(1), O[0]], 0.8, { opc: 1 });
  pared(S, 'sillon', [...O].reverse(), 0.1, { opc: 1 }); pared(S, 'planta', ['N', 'S', 'W', 'E'], 1, { opc: 1 });
  centro(S, 'alfombra', (S.r[0] + S.r[1]) / 2, (S.r[2] + S.r[3]) / 2, 0, { mg: 0.3 }); cuadros(S, 2);
}
function rPasillo(n) {
  const S = sitio(n), O = orden(S), w = S.r[1] - S.r[0], d = S.r[3] - S.r[2], larga = w > d ? ['N', 'S'] : ['W', 'E'];
  if (Math.min(w, d) >= 2.6) pared(S, 'consola', larga, 0.5, { opc: 1 });
  pared(S, 'planta', w > d ? ['W', 'E'] : ['N', 'S'], 0.5, { opc: 1 });
  for (const [k, al] of [[0, 0.2], [1, 0.75], [0, 0.85]]) pared(S, 'cuadro', [larga[k], larga[1 - k]], al, { opc: 1 });
}
function rPatio(n, c) {
  const S = sitio(n), O = orden(S), cx = (S.r[0] + S.r[1]) / 2, cz = (S.r[2] + S.r[3]) / 2, w = S.r[1] - S.r[0], d = S.r[3] - S.r[2];
  if (c.uso === 'patio') pared(S, 'parrilla', O, 0.85, { opc: 1 });
  if (Math.min(w, d) >= 4.2) centro(S, 'mesaJardin', cx - (w > 9 ? w / 5 : 0), cz, 0, { opc: 1 });
  if (w * d > 30) { pared(S, 'reposera', O, 0.25, { opc: 1 }); pared(S, 'reposera', O, 0.4, { opc: 1 }); }
  pared(S, 'tender', [...O].reverse(), 0.1, { opc: 1 });
  for (const [W, al] of [['N', 0], ['N', 1], ['S', 0], ['S', 1], ['W', 0.5], ['E', 0.5]]) pared(S, 'maceta', [W], al, { opc: 1 });
}
/* estar-comedor de una casa: la tele contra una pared, el sillón suelto mirándola con la ratona y un sillón; del otro lado, la mesa */
function rLiving(n, tvW, esSalon) {
  const S = sitio(n), [x0, x1, z0, z1] = S.r, cx = (x0 + x1) / 2, cz = (z0 + z1) / 2, an = tvW === 'W' || tvW === 'E' ? x1 - x0 : z1 - z0, dist = an >= 7.6 ? 3.3 : 2.9;
  const tv = pared(S, 'tele', [tvW, OPU[tvW]], 0.5);
  if (tv) {
    const dv = DIR[tv.r], pv = [dv[1], dv[0]], rs = (tv.r + 2) % 4;
    centro(S, 'alfombra', tv.x + dv[0] * 1.95, tv.z + dv[1] * 1.95, rs, { mg: 0.2, L: 3.2, D: 2.4 });
    centro(S, 'sofa', tv.x + dv[0] * dist, tv.z + dv[1] * dist, rs, { mg: 0.2, max: 1.2 });
    centro(S, 'ratona', tv.x + dv[0] * 1.85, tv.z + dv[1] * 1.85, rs, { sep: 0.35, mg: 0.3 });
    for (const sg of [1, -1]) if (centro(S, 'sillon', tv.x + dv[0] * 1.9 + pv[0] * sg * 2.15, tv.z + dv[1] * 1.9 + pv[1] * sg * 2.15, sg > 0 ? (tv.r + 1) % 4 : (tv.r + 3) % 4, { sep: 0.3, mg: 0.25, opc: 1, max: 0.9 })) break;
    const mx = tv.x + dv[0] * (dist + 3.1), mz = tv.z + dv[1] * (dist + 3.1);
    centro(S, 'mesa6', dv[0] ? mx : cx, dv[1] ? mz : cz, dv[0] ? 1 : 0, { opc: 1, max: 2.2, sep: 0.7 }) || centro(S, 'mesa4', dv[0] ? mx : cx, dv[1] ? mz : cz, 0, { opc: 1, sep: 0.6, max: 2.6 }) || centro(S, 'mesa4', cx - dv[0] * 0.5, cz - dv[1] * 0.5 + (dv[0] ? (S.zonas.some(q => q[4] === 'S') ? -1.6 : 1.6) : 0), 0, { opc: 1, sep: 0.6 });
  }
  const O = orden(S);
  pared(S, 'biblio', O, 0.15, { opc: 1 }); pared(S, 'consola', O, 0.85, { opc: 1 });
  if (esSalon) { pared(S, 'zapatero', ['S'], 0.2, { opc: 1 }); pared(S, 'perchero', ['S', 'W', 'E'], 0.8, { opc: 1 }); }
  pared(S, 'planta', ['N', 'S', 'W', 'E'], 0, { opc: 1 }); pared(S, 'planta', ['S', 'N', 'E', 'W'], 1, { opc: 1 }); cuadros(S, 3);
}
function rHall(n) {
  const S = sitio(n), O = orden(S), [x0, x1, z0, z1] = S.r;
  pared(S, 'zapatero', ['W', 'E'], 0.85, { opc: 1 }); pared(S, 'perchero', ['E', 'W'], 0.92, { opc: 1 }); pared(S, 'consola', ['E', 'W', 'N'], 0.1, { opc: 1 });
  pared(S, 'planta', ['N', 'W', 'E'], 1, { opc: 1 }); centro(S, 'alfombra', 0, (z0 + z1) / 2 + 0.6, 1, { mg: 0.3, L: 3.0, D: 1.8 }); cuadros(S, 2);
}
function rPalier(n) {
  const S = sitio(n), [x0, x1, z0, z1] = S.r;
  if (P.salon.porteria) {   // hall de un edificio: el escritorio del portero a un costado, ascensor, buzones y un rincón para esperar
    if (centro(S, 'conserje', x0 + 1.75, z0 + 1.75, 0, { mg: 0.2 })) P.salon.clerk = [r1(x0 + 1.75), r1(z0 + 0.75)];
    pared(S, 'ascensor', ['N'], 0.85); pared(S, 'buzones', ['W', 'E'], 0.8); const so = pared(S, 'sofa2', ['E', 'W'], 0.85, { opc: 1 });
    if (so) centro(S, 'ratona', so.x - 1.4, so.z, 1, { opc: 1, sep: 0.3, mg: 0.3 });
    centro(S, 'alfombra', 0, (z0 + z1) / 2 + 0.8, 1, { mg: 0.3, L: 3.4, D: 2.0 }); pared(S, 'consola', ['E', 'W'], 0.15, { opc: 1 }); pared(S, 'matafuego', ['N', 'W'], 0.3, { opc: 1 });
    pared(S, 'planta', ['S', 'W', 'E'], 0.02, { opc: 1 }); pared(S, 'planta', ['S', 'E', 'W'], 0.98, { opc: 1 }); pared(S, 'planta', ['N', 'E'], 1, { opc: 1 }); cuadros(S, 2); return;
  }
  pared(S, 'buzones', ['W', 'E'], 0.9); pared(S, 'banco', ['E', 'W'], 0.9, { opc: 1 }); pared(S, 'planta', ['S', 'W', 'E'], 0.02, { opc: 1 }); pared(S, 'planta', ['S', 'E', 'W'], 0.98, { opc: 1 });
  pared(S, 'bici', ['W', 'E', 'N'], 0.1, { opc: 1 }); pared(S, 'cuadro', ['E', 'W'], 0.2, { opc: 1 });
}
/* estar con la cocina integrada (departamentos): mesada con heladera y cocina sobre una pared, mesa cerca, sillón y tele */
function rEstar(n, c) {
  const S = sitio(n), O = orden(S), [x0, x1, z0, z1] = S.r, cx = (x0 + x1) / 2, cz = (z0 + z1) / 2, k = c.cocinaW || O[0];
  const he = pared(S, 'heladera', [k], 0), me = pared(S, 'mesada', [k], 0, { L: Math.min(2.6, Math.max(1.4, largoP(S, k) - 4.2)) }); pared(S, 'cocina', [k], 0);
  const resto = O.filter(w => w !== k), sw = c.sofaW || resto[0];
  const so = pared(S, 'sofa2', [sw, ...resto], 0.75);
  if (so) { const dv = DIR[so.r], W2 = OPU['NWSE'[so.r]], hz = W2 === 'N' || W2 === 'S';
    centro(S, 'alfombra', so.x + dv[0] * 1.5, so.z + dv[1] * 1.5, so.r, { mg: 0.2 });
    centro(S, 'ratona', so.x + dv[0] * 1.45, so.z + dv[1] * 1.45, so.r, { sep: 0.3, mg: 0.3, opc: 1 });
    pared(S, 'tele', [W2, ...O], 0.5, { en: hz ? so.x : so.z }); }
  if (me) { const dv = DIR[me.r]; centro(S, 'mesa4', me.x + dv[0] * 2.6, me.z + dv[1] * 2.6, 0, { opc: 1, sep: 0.6 }); }
  pared(S, 'planta', ['N', 'S', 'W', 'E'], 1, { opc: 1 }); cuadros(S, 2);
}
/* ---- trastienda de locales y bares ---- */
function rVarios(n, c, L) {   // una lista de [mueble, pared preferida (0 = la mejor), dónde a lo largo, opciones]
  const S = sitio(n), O = orden(S);
  if (P.botin.some(b => b.cuarto === n)) pared(S, 'ahorros', [O[1], O[0], O[2], O[3]], 0.9);
  for (const [t, k, al, o] of L) pared(S, t, [O[k % 4], O[(k + 1) % 4], O[(k + 2) % 4], O[(k + 3) % 4]], al, Object.assign({ opc: 1 }, o || {}));
  return S;
}
function rDeposito(n, c) {
  const S = sitio(n), O = orden(S), cx = (S.r[0] + S.r[1]) / 2, cz = (S.r[2] + S.r[3]) / 2, w = S.r[1] - S.r[0], d = S.r[3] - S.r[2], t = c.tipo;
  rVarios(n, c, [['estante', 0, 0.5, { L: Math.min(4.2, Math.max(1.6, largoP(S, O[0]) - 1.2)) }], ['estante', 1, 0.5, { L: Math.min(3.2, Math.max(1.6, largoP(S, O[1]) - 1.6)) }],
    [t === 'bar' ? 'barril' : t === 'pan' ? 'bolsas' : 'cajas', 2, 0.1], [t === 'bar' ? 'barril' : 'cajas', 2, 0.3], [t === 'bar' || t === 'cafe' ? 'cajones' : t === 'pan' ? 'bolsas' : 'cajas', 2, 0.9],
    [t === 'frio' || t === 'bar' ? 'freezer' : 'cajas', 3, 0.5], ['cajones', 3, 0.1], ['matafuego', 3, 0.95]]);
  if (w * d > 60) { for (const fx of [0.22, 0.5, 0.78]) for (const fz of [0.36, 0.7]) centro(S, 'cajas', S.r[0] + w * fx, S.r[2] + d * fz, 0, { L: 2.2, D: 1.3, opc: 1, mg: 1.6, max: 2.5, sep: 1.1 }); pared(S, 'estante', O, 0.15, { L: 3, opc: 1 }); pared(S, 'estante', O, 0.85, { L: 3, opc: 1 }); }
  else if (!c.paso && Math.min(w, d) >= 4.8) centro(S, 'cajas', cx, cz, 0, { L: 1.5, D: 1.2, opc: 1, mg: 1.3 });
}
/* ---- bancos, súper y restaurante ---- */
function rBoveda(n) { const S = sitio(n), O = orden(S);
  pared(S, 'boveda', ['N', ...O], 0.5, { x: { label: 'ABRIR LA BÓVEDA', boveda: 1 } });
  for (const [k, al] of [[1, 0.15], [1, 0.8], [2, 0.5]]) pared(S, 'bolsos', [O[k], O[(k + 1) % 4]], al, { opc: 1 });
  pared(S, 'locker', [...O].reverse(), 0.5, { L: 2, opc: 1 }); }
function rSeguridad(n) { const S = sitio(n), O = orden(S);
  pared(S, 'monitores', O, 0.5, { opc: 1 }) || pared(S, 'monitores', O, 0.5, { L: 1.8 }); pared(S, 'locker', [O[1], O[2], O[0]], 0.15, { opc: 1 }); pared(S, 'archivero', [O[1], O[2], O[0]], 0.85, { opc: 1 }); pared(S, 'matafuego', [...O].reverse(), 0.5, { opc: 1 }); }
function rGerencia(n) { const S = sitio(n), O = orden(S), cx = (S.r[0] + S.r[1]) / 2, cz = (S.r[2] + S.r[3]) / 2;
  const e = pared(S, 'escritorio', O, 0.5); if (P.botin.some(b => b.cuarto === n)) pared(S, 'ahorros', [O[1], O[2], O[0]], 0.9);
  pared(S, 'biblio', [O[1], O[2]], 0.3, { opc: 1 }); pared(S, 'biblio', [O[2], O[1]], 0.7, { opc: 1 }); pared(S, 'sofa2', [O[2], O[1], O[3]], 0.2, { opc: 1 }); pared(S, 'archivero', [O[1], O[2]], 0.92, { opc: 1 });
  centro(S, 'alfombra', cx, cz, 0, { mg: 0.4 }); pared(S, 'planta', ['N', 'S', 'W', 'E'], 0, { opc: 1 }); pared(S, 'planta', ['S', 'N', 'E', 'W'], 1, { opc: 1 }); cuadros(S, 3); }
function rSala(n) { const S = sitio(n), O = orden(S), w = S.r[1] - S.r[0], d = S.r[3] - S.r[2];
  centro(S, 'mesaReunion', (S.r[0] + S.r[1]) / 2, (S.r[2] + S.r[3]) / 2, w >= d ? 0 : 1, { mg: 1.0 }); pared(S, 'tele', w >= d ? ['W', 'E'] : ['N', 'S'], 0.5, { opc: 1 }); if (Math.min(w, d) >= 5.5) pared(S, 'consola', [O[1], O[2]], 0.5, { opc: 1 });
  pared(S, 'planta', ['N', 'S', 'W', 'E'], 0, { opc: 1 }); pared(S, 'planta', ['S', 'N', 'E', 'W'], 1, { opc: 1 }); cuadros(S, 2); }
function rArchivo(n, c) { const S = sitio(n), O = orden(S);
  if (P.botin.some(b => b.cuarto === n)) pared(S, 'ahorros', [O[1], O[2], O[0]], 0.9);
  for (const [k, al] of [[0, 0.25], [0, 0.75], [1, 0.3], [2, 0.5], [1, 0.8]]) pared(S, c.uso === 'cofres' ? 'locker' : 'estante', [O[k], O[(k + 1) % 4]], al, { L: c.uso === 'cofres' ? 2.4 : 2.2, opc: 1 });
  pared(S, 'archivero', [O[3], O[2]], 0.2, { opc: 1 }); centro(S, 'mesaTrabajo', (S.r[0] + S.r[1]) / 2, (S.r[2] + S.r[3]) / 2, 0, { opc: 1, mg: 1.5, L: 1.8, D: 0.9 }); }
function rBodega(n) { const S = sitio(n), O = orden(S);
  pared(S, 'vinoteca', [O[0]], 0.5, { L: Math.min(4.2, largoP(S, O[0]) - 1) }); pared(S, 'vinoteca', [O[1], O[2]], 0.5, { L: 2.4, opc: 1 });
  for (const al of [0.1, 0.35, 0.6]) pared(S, 'barril', [O[2], O[3], O[1]], al, { opc: 1 }); pared(S, 'cajones', [O[3], O[2]], 0.9, { opc: 1 }); pared(S, 'cajones', [O[3], O[2]], 0.6, { opc: 1 }); }
function rPersonal(n) { const S = sitio(n), O = orden(S);
  pared(S, 'locker', [O[0]], 0.2, { L: 2.4 }); pared(S, 'heladera', [O[1], O[0]], 0, { opc: 1 }); pared(S, 'mesada', [O[1], O[2]], 0.6, { L: 2, opc: 1 }); pared(S, 'banco', [O[2], O[3]], 0.5, { opc: 1 });
  centro(S, 'mesa4', (S.r[0] + S.r[1]) / 2, (S.r[2] + S.r[3]) / 2, 0, { opc: 1, mg: 1.1 }); pared(S, 'planta', ['N', 'S', 'W', 'E'], 1, { opc: 1 }); cuadros(S, 1); }
function rCamaraG(n, c) { const S = sitio(n), O = orden(S);
  pared(S, 'estante', [O[0]], 0.5, { L: Math.min(5, largoP(S, O[0]) - 1.2) }); pared(S, 'freezer', [O[1], O[2]], 0.2, { opc: 1 }); pared(S, 'freezer', [O[1], O[2]], 0.8, { opc: 1 });
  pared(S, 'estante', [O[2], O[1]], 0.5, { L: 2.4, opc: 1 }); pared(S, 'cajas', [O[3], O[2]], 0.2, { opc: 1 }); pared(S, 'heladeraCom', [O[3], O[1]], 0.8, { opc: 1 }); }
function rOficina(n, c) {
  const S = sitio(n), O = orden(S);
  pared(S, 'escritorio', O, 0.5); if (P.botin.some(b => b.cuarto === n)) pared(S, 'ahorros', [O[1], O[2], O[0], O[3]], 0.9);
  pared(S, 'archivero', [O[1], O[2], O[0]], 0.1, { opc: 1 }); pared(S, 'archivero', [O[1], O[2], O[0]], 0.3, { opc: 1 }); pared(S, 'biblio', [O[2], O[1], O[3]], 0.5, { opc: 1 });
  pared(S, 'sillon', [...O].reverse(), 0.15, { opc: 1 }); pared(S, 'planta', ['N', 'S', 'W', 'E'], 1, { opc: 1 }); cuadros(S, 2);
}
function rCocinaLocal(n, c) {
  const S = sitio(n), O = orden(S), cx = (S.r[0] + S.r[1]) / 2, cz = (S.r[2] + S.r[3]) / 2, pan = c.tipo === 'pan', k = O[0];
  if (P.botin.some(b => b.cuarto === n)) pared(S, 'ahorros', [O[2], O[1], O[3], O[0]], 0.92);
  if (pan) { pared(S, 'horno', [k, O[1]], 0.15); pared(S, 'horno', [k, O[1]], 0.5, { opc: 1 }); pared(S, 'carro', [k, O[1]], 0.9, { opc: 1 }); pared(S, 'bolsas', [O[1], O[2]], 0.1, { opc: 1 }); }
  else { pared(S, 'cocinaInd', [k, O[1]], 0.2); pared(S, 'cocinaInd', [k, O[1]], 0.5, { opc: 1 }); pared(S, 'freezer', [k, O[1]], 0.9, { opc: 1 }); }
  pared(S, 'heladeraCom', [O[1], O[2], k], 0); pared(S, 'mesada', [O[1], O[2], k], 0.6, { L: 2.6, opc: 1 }); pared(S, 'pileta', [O[2], O[1], O[3]], 0.2, { opc: 1 }); pared(S, 'carro', [O[2], O[3]], 0.8, { opc: 1 });
  const ww = S.r[1] - S.r[0], dd = S.r[3] - S.r[2], gr = ww * dd > 55;
  if (gr) { pared(S, 'cocinaInd', [k, O[1]], 0.75, { opc: 1 }); pared(S, 'heladeraCom', [O[1], O[2], k], 1, { opc: 1 }); pared(S, 'mesada', [O[2], O[3]], 0.5, { L: 3, opc: 1 });
    for (const f of [0.3, 0.7]) centro(S, 'mesaTrabajo', ww >= dd ? S.r[0] + ww * f : cx, ww >= dd ? cz : S.r[2] + dd * f, ww >= dd ? 0 : 1, { opc: 1, mg: 1.6, L: 2.6, D: 1.0, max: 2.5, sep: 1.1 }); }
  else centro(S, 'mesaTrabajo', cx, cz, ww > dd ? 0 : 1, { opc: 1, mg: 1.5, L: 2.4, D: 1.0 });
  pared(S, 'matafuego', O.slice().reverse(), 0.5, { opc: 1 });
}
function rServicio(n) { const S = sitio(n), w = S.r[1] - S.r[0], d = S.r[3] - S.r[2], larga = w > d ? ['N', 'S'] : ['W', 'E'];
  pared(S, 'locker', larga, 0.12, { opc: 1 }); pared(S, 'cajas', [larga[1], larga[0]], 0.5, { opc: 1 }); pared(S, 'matafuego', larga, 0.75, { opc: 1 }); pared(S, 'cuadro', larga, 0.45, { opc: 1 }); }
const EXTRA_R = {
  camara: [['estante', 0, 0.5, { L: 2.6 }], ['freezer', 1, 0.3], ['estante', 2, 0.5, { L: 1.8 }], ['cajas', 3, 0.1]],
  laboratorio: [['mesada', 0, 0.5, { L: 2.6 }], ['heladeraCom', 1, 0.2], ['estante', 2, 0.5, { L: 1.8 }], ['mesaTrabajo', 3, 0.5, { L: 1.6 }]],
  taller: [['mesaTrabajo', 0, 0.5, { L: 2.4 }], ['estante', 1, 0.3, { L: 1.8 }], ['archivero', 2, 0.2], ['mesaTrabajo', 3, 0.5, { L: 1.6 }]],
  tesoro: [['estante', 0, 0.5, { L: 2.4 }], ['archivero', 1, 0.2], ['archivero', 1, 0.5], ['mesaTrabajo', 2, 0.5, { L: 1.6 }]] };
const RECETA = { boveda: rBoveda, seguridad: rSeguridad, gerencia: rGerencia, sala: rSala, archivo: rArchivo, cofres: rArchivo, bodega: rBodega, personal: rPersonal, camaraG: rCamaraG, deposito: rDeposito, oficina: rOficina, camara: (n, c) => c.tipo === 'super' ? rCamaraG(n, c) : rVarios(n, c, EXTRA_R.camara), laboratorio: (n, c) => rVarios(n, c, EXTRA_R.laboratorio), taller: (n, c) => rVarios(n, c, EXTRA_R.taller), tesoro: (n, c) => rVarios(n, c, EXTRA_R.tesoro),
  dormitorio: rDormitorio, pieza: rPieza, bano: rBano, cocina: (n, c) => c.tipo ? rCocinaLocal(n, c) : rCocina(n, c), lavadero: rLavadero, estudio: rEstudio, patio: rPatio, terraza: rPatio, estar: rEstar,
  living: (n, c) => rLiving(n, c.tv || 'W'), pasillo: (n, c) => { if (c.caja) sitio(n); else if (c.serv) rServicio(n); else rPasillo(n); } };

/* al terminar de dibujar un plano: se amuebla, se para a la gente en lugares libres y se revisa que todo se alcance caminando */
function cerrar() {
  const s = P.salon;
  if (s.uso === 'living') rLiving('SALON', s.tv || 'W', true); else if (s.uso === 'hall') rHall('SALON'); else if (s.uso === 'palier') rPalier('SALON');
  for (const c of P.cuartos) if (RECETA[c.uso] && !c.sinMuebles) RECETA[c.uso](c.nombre, c);
  /* botín: va en la caja de ahorros que puso la receta */
  P.botin = P.botin.filter(b => { const S = P._m[b.cuarto], p = S && S.m.find(q => q.t === 'ahorros' && !q.e); if (!p) return true; p.e = { label: b.nombre, monto: b.monto }; return false; });
  const libreEn = (S, x, z, m) => !S.occ.some(c => !c.cuadro && x > c.q[0] - m && x < c.q[1] + m && z > c.q[2] - m && z < c.q[3] + m) && !S.zonas.some(q => x > q[0] && x < q[1] && z > q[2] && z < q[3]);
  const parar = (S, tx, tz, n) => { const [x0, x1, z0, z1] = S.r, L = [], out = [];
    for (let x = x0 + 0.8; x <= x1 - 0.8; x += 0.3) for (let z = z0 + 0.8; z <= z1 - 0.8; z += 0.3) if (libreEn(S, x, z, 0.6)) L.push([x, z]);
    L.sort((a, b) => Math.hypot(a[0] - tx, a[1] - tz) - Math.hypot(b[0] - tx, b[1] - tz));
    for (const q of L) { if (out.length >= n) break; if (!out.some(o => Math.hypot(o[0] - q[0], o[1] - q[1]) < 1.4)) out.push([r1(q[0]), r1(q[1])]); }
    return out; };
  P.gente = P.gente.filter(g => { const S = P._m[g.cuarto]; if (!S) return true; const [x0, x1, z0, z1] = S.r;
    for (const q of parar(S, (x0 + x1) / 2, (z0 + z1) / 2, g.cantidad || 1)) S.pers.push({ rol: g.rol, x: q[0], z: q[1], frases: g.frases }); return false; });
  if (s.uso && P._m.SALON) { if (!s.clerk) { const q = parar(P._m.SALON, 0.8, -s.d / 2 + 2.2, 1)[0]; if (q) s.clerk = q; } s.sinM = true; delete s.porteria; }
  /* ¿se llega caminando a todos lados? grilla de 0,2 m, el cuerpo ocupa 0,36 */
  const R = [P._s, ...P.cuartos.map(c => c.rect)], B = [Math.min(...R.map(r => r[0])), Math.max(...R.map(r => r[1])), Math.min(...R.map(r => r[2])), Math.max(...R.map(r => r[3]))], st = 0.2, rad = 0.36;
  const nx = Math.ceil((B[1] - B[0]) / st), nz = Math.ceil((B[3] - B[2]) / st), ocs = Object.values(P._m).flatMap(S => S.occ.filter(c => !c.cuadro).map(c => c.q));
  const libre = (x, z) => { if (ocs.some(q => x > q[0] - rad && x < q[1] + rad && z > q[2] - rad && z < q[3] + rad)) return false;
    if (R.some(r => x >= r[0] + rad && x <= r[1] - rad && z >= r[2] + rad && z <= r[3] - rad)) return true;
    return P.puertas.some(([px, pz, o, an]) => o === 'h' ? Math.abs(x - px) <= an / 2 - rad + 0.05 && Math.abs(z - pz) <= rad + 0.1 : Math.abs(z - pz) <= an / 2 - rad + 0.05 && Math.abs(x - px) <= rad + 0.1); };
  const vis = new Uint8Array(nx * nz), ix = x => Math.round((x - B[0]) / st), iz = z => Math.round((z - B[2]) / st), cola = [[ix(0), iz(s.d / 2 - 0.6)]]; vis[cola[0][0] + cola[0][1] * nx] = 1;
  while (cola.length) { const [i, j] = cola.pop(); for (const [di, dj] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const a = i + di, b = j + dj; if (a < 0 || b < 0 || a >= nx || b >= nz || vis[a + b * nx]) continue; if (!libre(B[0] + a * st, B[2] + b * st)) continue; vis[a + b * nx] = 1; cola.push([a, b]); } }
  const llega = (x, z, m = 0) => { for (let a = ix(x - m); a <= ix(x + m); a++) for (let b = iz(z - m); b <= iz(z + m); b++) if (a >= 0 && b >= 0 && a < nx && b < nz && vis[a + b * nx]) return true; return false; };
  for (const [px, pz, o] of P.puertas) for (const sg of [-1, 1]) if (!llega(o === 'h' ? px : px + sg * 0.7, o === 'h' ? pz + sg * 0.7 : pz, 0.2)) P._avisos.push('no se llega a la puerta (' + px + ', ' + pz + ') del lado ' + sg);
  for (const S of Object.values(P._m)) {
    for (const q of S.pers) if (!llega(q.x, q.z, 0.2)) P._avisos.push(S.n + ': persona encerrada');
    for (const p of S.m) if (p.e) { const dv = DIR[p.r]; p.e.ax = r1(p.x + dv[0] * (p.d / 2 + 0.7)); p.e.az = r1(p.z + dv[1] * (p.d / 2 + 0.7)); if (!llega(p.e.ax, p.e.az, 0.3)) P._avisos.push(S.n + ': no se llega a ' + p.e.label); }
    let tot = 0, ok = 0; const [x0, x1, z0, z1] = S.r; for (let x = x0 + 0.5; x < x1 - 0.4; x += st) for (let z = z0 + 0.5; z < z1 - 0.4; z += st) if (libre(x, z)) { tot++; if (llega(x, z)) ok++; }
    if (tot && ok / tot < 0.7) P._avisos.push(S.n + ': queda un rincón sin acceso (' + Math.round(100 * ok / tot) + ' % del piso libre)');
  }
  const sal = S => S.m.map(p => { const a = [p.t, p.x, p.z, p.r, p.w, p.d]; if (p.e) a.push(p.e); return a; });
  for (const c of P.cuartos) { const S = P._m[c.nombre]; if (S) { c.m = sal(S); if (S.pers.length) c.pers = S.pers; } for (const k of ['tv', 'cab', 'caja', 'cocinaW', 'sofaW', 'toilette', 'sinMuebles', 'tipo', 'serv', 'paso']) delete c[k]; }
  if (P._m.SALON) s.m = sal(P._m.SALON);
  if (P._avisos.length) { console.log('⚠ ' + P.nombre + '\n   ' + P._avisos.join('\n   ')); AVISOS += P._avisos.length; }
}
let AVISOS = 0;

/* ================= piezas que se repiten ================= */
/* caja de escalera en U: arranque, primer tramo, descanso a media altura, segundo tramo de vuelta y descanso de llegada (del lado `sal`) */
function cajaEscalera(x0, x1, zc, sal, niv = 0, pre = '') {
  const xm = (x0 + x1) / 2, A = sal === 'E' ? [x0, xm] : [xm, x1], Bn = sal === 'E' ? [xm, x1] : [x0, xm], an = xm - x0 - 0.3, N = k => pre + k;
  cuarto('pasillo', N('ESCALERA'), [A[0], A[1], zc - 2.2, zc], { piso: 'terra', nivel: niv, caja: 1 });
  cuarto('escalera', N('PRIMER TRAMO'), [A[0], A[1], zc - 5.2, zc - 2.2], { sube: '-z', alto: 1.5, nivel: niv });
  cuarto('pasillo', N('DESCANSO'), [x0, x1, zc - 7.4, zc - 5.2], { piso: 'vinyl', pisoFijo: 1, nivel: niv + 0.5, caja: 1 });
  cuarto('escalera', N('SEGUNDO TRAMO'), [Bn[0], Bn[1], zc - 5.2, zc - 2.2], { sube: '+z', alto: 1.5, nivel: niv + 0.5 });
  cuarto('pasillo', N('LLEGADA'), [Bn[0], Bn[1], zc - 2.2, zc], { piso: 'terra', nivel: niv + 1, caja: 1 });
  puerta(N('ESCALERA'), N('PRIMER TRAMO'), (A[0] + A[1]) / 2, an, 1); puerta(N('PRIMER TRAMO'), N('DESCANSO'), (A[0] + A[1]) / 2, an, 1);
  puerta(N('DESCANSO'), N('SEGUNDO TRAMO'), (Bn[0] + Bn[1]) / 2, an, 1); puerta(N('SEGUNDO TRAMO'), N('LLEGADA'), (Bn[0] + Bn[1]) / 2, an, 1);
  return an;
}
/* un departamento de dos ambientes sobre un pasillo que pasa por delante (z = zf): estar con cocina, y atrás dormitorio y baño */
function deptoFondo(letra, x0, x1, zf, pasillo, niv, banoDer, o = {}) {
  /* living-comedor al frente con la cocina separada al costado; atrás, el dormitorio, el baño (se entra desde el living) y el lavadero (desde la cocina) */
  const ze = zf - 5.6, zb = ze - 4.6, w = x1 - x0, nv = niv ? { nivel: niv } : {}, E = 'DEPTO. ' + letra, Dn = 'DORMITORIO ' + letra, Bn = 'BAÑO ' + letra, Cn = 'COCINA ' + letra, Ln = 'LAVADERO ' + letra;
  const X = (a, b) => banoDer ? [x0 + a, x0 + b] : [x1 - b, x1 - a], xx = u => banoDer ? x0 + u : x1 - u;
  cuarto('living', E, [...X(0, 6.3), ze, zf], Object.assign({ privado: PRIV_DEP, tv: banoDer ? 'W' : 'E', piso: 'parquet' }, nv, o.tomado ? { tomado: true } : {}));
  cuarto('cocina', Cn, [...X(6.3, w), ze, zf], Object.assign({ privado: PRIV_DEP }, nv));
  cuarto('dormitorio', Dn, [...X(0, 4.4), zb, ze], Object.assign({ privado: '¡EY! ¡ESE ES MI DORMITORIO!' }, nv));
  cuarto('bano', Bn, [...X(4.4, 6.8), zb, ze], Object.assign({ piso: 'checker', privado: PRIV_DEP }, nv));
  cuarto('lavadero', Ln, [...X(6.8, w), zb, ze], Object.assign({ privado: PRIV_DEP }, nv));
  puerta(pasillo, E, xx(3.2), 1.5); puerta(E, Cn, ze + 2.6, 1.4); puerta(E, Dn, xx(2.2), 1.4); puerta(E, Bn, xx(5.35), 1.3); puerta(Cn, Ln, xx((6.8 + w) / 2), 1.3);
  if (o.tomado) { gente(E, 'guardia', 2, ['¡ACÁ NO ENTRA NADIE!', '¿QUIÉN TE MANDÓ? ¡HABLÁ!']); botin(Dn, 'AGARRAR EL BOLSO ESCONDIDO', 2800); }
  else { gente(E, 'vecino', 1 + (nVec % 2), FR_VEC[nVec++ % FR_VEC.length]); botin(Dn, 'ABRIR LA CAJA DE LOS AHORROS', 500 + 100 * (nVec % 5)); }
}
/* lo mismo, pero al costado de un palier o pasillo (x = xp): estar pegado al pasillo, y más afuera dormitorio (adelante) y baño (atrás) */
function deptoLado(letra, xp, sg, z0, z1, pasillo, zPuerta, o = {}) {
  /* adelante, el living-comedor (pegado al palier) y el dormitorio; atrás, cocina, baño y lavadero */
  const zm = z0 + 3.4, xe = xp + sg * 6.6, xf = xp + sg * 11, E = 'DEPTO. ' + letra, Dn = 'DORMITORIO ' + letra, Bn = 'BAÑO ' + letra, Cn = 'COCINA ' + letra, Ln = 'LAVADERO ' + letra, X = (a, b) => [Math.min(xp + sg * a, xp + sg * b), Math.max(xp + sg * a, xp + sg * b)];
  cuarto('living', E, [...X(0, 6.6), zm, z1], { privado: PRIV_DEP, tv: 'S', piso: 'parquet' });
  cuarto('dormitorio', Dn, [...X(6.6, 11), zm, z1], { privado: '¡EY! ¡ESE ES MI DORMITORIO!' });
  cuarto('bano', Bn, [...X(0, 2.6), z0, zm], { piso: 'checker', privado: PRIV_DEP });
  cuarto('cocina', Cn, [...X(2.6, 6.6), z0, zm], { privado: PRIV_DEP });
  cuarto('lavadero', Ln, [...X(6.6, 11), z0, zm], { privado: PRIV_DEP });
  puerta(pasillo, E, zPuerta, 1.5); puerta(E, Dn, zm + 1.6, 1.4); puerta(E, Bn, xp + sg * 1.3, 1.3); puerta(E, Cn, xp + sg * 4.6, 1.4); puerta(Cn, Ln, z0 + 1.7, 1.3);
  gente(E, 'vecino', 1 + (nVec % 2), FR_VEC[nVec++ % FR_VEC.length]); botin(Dn, 'ABRIR LA CAJA DE LOS AHORROS', 500 + 100 * (nVec % 5));
  return xf;
}
const DORM = { piso: 'terra', privado: '¡EY! ¡ESE ES MI DORMITORIO!' };

/* ================= CASAS ================= */
ESC = 1.44;
plano('casa', 'CASA DE PASILLO CENTRAL', 'Adelante lo social en fila: cocina-comedor, estar (se entra acá) y escritorio. Un pasillo cruza la casa de lado a lado y atrás quedan los dormitorios con el baño en el medio; el principal, en suite',
  { w: 7.6, d: 6.4, uso: 'living', tv: 'E', piso: 'parquet' }, () => {
  cuarto('cocina', 'COCINA COMEDOR', [-9.6, -3.8, -3.2, 3.2], { piso: 'checker' });
  cuarto('estudio', 'ESCRITORIO', [3.8, 9.6, -3.2, 3.2], { piso: 'terra' });
  cuarto('pasillo', 'PASILLO', [-9.6, 9.6, -5.8, -3.2], { piso: 'terra' });
  cuarto('pieza', 'SEGUNDO DORMITORIO', [-9.6, -4.4, -11.2, -5.8], { piso: 'terra', cab: 'W' });
  cuarto('bano', 'BAÑO', [-4.4, -1.0, -11.2, -5.8], { piso: 'checker' });
  cuarto('dormitorio', 'DORMITORIO PRINCIPAL', [-1.0, 5.6, -11.2, -5.8], Object.assign({ cab: 'N' }, DORM));
  cuarto('bano', 'BAÑO EN SUITE', [5.6, 9.6, -11.2, -5.8], { piso: 'checker', privado: '¡EY! ¡ESE ES MI BAÑO!' });
  puerta('SALON', 'PASILLO', 0, 2.0); puerta('SALON', 'COCINA COMEDOR', 0.6, 2.4); puerta('SALON', 'ESCRITORIO', -2.1, 1.5); puerta('COCINA COMEDOR', 'PASILLO', -8.2, 1.5);
  puerta('PASILLO', 'SEGUNDO DORMITORIO', -5.6, 1.5); puerta('PASILLO', 'BAÑO', -2.7, 1.4); puerta('PASILLO', 'DORMITORIO PRINCIPAL', 4.2, 1.5);
  puerta('DORMITORIO PRINCIPAL', 'BAÑO EN SUITE', -7.0, 1.4);
  gente('COCINA COMEDOR', 'vecino', 1, ['¡ESTABA HACIENDO MILANESAS!', '¡LA COMIDA SE ME QUEMA Y ENCIMA ESTO!']);
  botin('DORMITORIO PRINCIPAL', 'ABRIR LA CAJA DE LOS AHORROS', 1300); botin('SEGUNDO DORMITORIO', 'ROMPER LA ALCANCÍA', 260);
});
plano('casa', 'CASA DE DOS PLANTAS CON HALL', 'Hall de entrada al medio: a un lado el estar-comedor, al otro la cocina con su lavadero. Al fondo del hall, la escalera en U con el toilette al lado. Arriba, un pasillo con los dormitorios, el baño y un balcón',
  { w: 4.8, d: 7.2, uso: 'hall', piso: 'parquet' }, () => {
  cuarto('living', 'ESTAR COMEDOR', [2.4, 10.6, -3.6, 3.6], { piso: 'terra', tv: 'E' });
  cuarto('cocina', 'COCINA', [-10.0, -2.4, -3.6, 3.6], { piso: 'checker' });
  const an = cajaEscalera(-2.4, 2.4, -3.6, 'E');
  cuarto('bano', 'TOILETTE', [-5.6, -2.4, -6.8, -3.6], { piso: 'checker', toilette: 1 });
  cuarto('lavadero', 'LAVADERO', [-10.0, -5.6, -6.8, -3.6], { piso: 'checker' });
  cuarto('pasillo', 'PASILLO DE ARRIBA', [2.4, 14.4, -6.4, -3.6], { piso: 'terra', nivel: 1 });
  cuarto('dormitorio', 'DORMITORIO PRINCIPAL', [2.4, 8.6, -12.2, -6.4], Object.assign({ nivel: 1, cab: 'N' }, DORM));
  cuarto('bano', 'BAÑO', [8.6, 11.8, -12.2, -6.4], { piso: 'checker', nivel: 1 });
  cuarto('pieza', 'SEGUNDO DORMITORIO', [11.8, 17.0, -12.2, -6.4], { piso: 'terra', nivel: 1, cab: 'E' });
  cuarto('terraza', 'BALCÓN', [14.4, 17.0, -6.4, -3.6], { piso: 'terra', nivel: 1, abierto: true });
  puerta('SALON', 'ESTAR COMEDOR', 0.4, 2.2); puerta('SALON', 'COCINA', 0.4, 1.6); puerta('SALON', 'ESCALERA', -1.2, an, 1);
  puerta('ESCALERA', 'TOILETTE', -4.7, 1.3); puerta('COCINA', 'LAVADERO', -7.8, 1.4);
  puerta('LLEGADA', 'PASILLO DE ARRIBA', -4.75, 1.5);
  puerta('PASILLO DE ARRIBA', 'DORMITORIO PRINCIPAL', 6.6, 1.5); puerta('PASILLO DE ARRIBA', 'BAÑO', 10.2, 1.4); puerta('PASILLO DE ARRIBA', 'SEGUNDO DORMITORIO', 13.1, 1.5); puerta('PASILLO DE ARRIBA', 'BALCÓN', -5.0, 1.4);
  gente('ESTAR COMEDOR', 'vecino', 1, ['¡ESTABA MIRANDO EL PARTIDO!', '¡LLEVATE LA TELE PERO NO ME HAGAS NADA!']);
  botin('DORMITORIO PRINCIPAL', 'ABRIR LA CAJA DE LOS AHORROS', 1500); botin('SEGUNDO DORMITORIO', 'ROMPER LA ALCANCÍA', 280);
});
plano('casa', 'CASA CON COCHERA Y PATIO', 'Estar al frente entre la cochera y el dormitorio principal; atrás, la cocina-comedor grande que sale al patio con parrilla, y un pasillo corto que reparte al baño, al lavadero y al segundo dormitorio',
  { w: 8, d: 6.8, uso: 'living', tv: 'E', piso: 'parquet' }, () => {
  cuarto('garage', 'COCHERA', [-8.8, -4, -3.4, 3.4], { piso: 'concreto' });
  cuarto('dormitorio', 'DORMITORIO PRINCIPAL', [4, 9.6, -3.4, 3.4], Object.assign({ cab: 'E' }, DORM));
  cuarto('cocina', 'COCINA COMEDOR', [-8.8, -1.2, -10.8, -3.4], { piso: 'checker' });
  cuarto('pasillo', 'PASILLO', [-1.2, 9.6, -5.8, -3.4], { piso: 'terra' });
  cuarto('lavadero', 'LAVADERO', [-1.2, 1.8, -10.8, -5.8], { piso: 'checker' });
  cuarto('bano', 'BAÑO', [1.8, 5.0, -10.8, -5.8], { piso: 'checker' });
  cuarto('pieza', 'SEGUNDO DORMITORIO', [5.0, 9.6, -10.8, -5.8], { piso: 'terra', cab: 'E' });
  cuarto('patio', 'PATIO', [-8.8, 9.6, -16.2, -10.8], { piso: 'pasto', abierto: true });
  puerta('SALON', 'COCHERA', 1.2, 1.5); puerta('SALON', 'COCINA COMEDOR', -2.6, 2.2); puerta('SALON', 'PASILLO', 1.4, 1.8);
  puerta('PASILLO', 'DORMITORIO PRINCIPAL', 6.8, 1.5); puerta('COCINA COMEDOR', 'LAVADERO', -8.6, 1.4); puerta('PASILLO', 'BAÑO', 3.4, 1.4); puerta('PASILLO', 'SEGUNDO DORMITORIO', 7.4, 1.5);
  puerta('COCINA COMEDOR', 'PATIO', -5, 1.8);
  gente('PATIO', 'vecino', 2, ['¡JUSTO CUANDO PRENDÍ EL FUEGO!', '¡EL ASADO NO SE TOCA!']);
  botin('DORMITORIO PRINCIPAL', 'ABRIR LA CAJA DE LOS AHORROS', 1200); botin('SEGUNDO DORMITORIO', 'ROMPER LA ALCANCÍA', 240);
});

/* ================= CASITAS ================= */
plano('casita', 'CASITA DE DOS DORMITORIOS', 'Estar-comedor al frente con la cocina al lado, abierta; atrás, un pasito con el baño al fondo y un dormitorio a cada lado',
  { w: 7.6, d: 6.4, uso: 'living', tv: 'W', piso: 'parquet' }, () => {
  cuarto('cocina', 'COCINA', [3.8, 8.6, -3.2, 3.2], { piso: 'checker' });
  cuarto('dormitorio', 'DORMITORIO', [-3.8, 1.4, -9, -3.2], Object.assign({ cab: 'W' }, DORM, { piso: 'vinyl' }));
  cuarto('pasillo', 'PASO', [1.4, 4.6, -5.8, -3.2]);
  cuarto('bano', 'BAÑO', [1.4, 4.6, -9, -5.8], { piso: 'checker' });
  cuarto('pieza', 'SEGUNDO DORMITORIO', [4.6, 8.6, -9, -3.2], { cab: 'E' });
  puerta('SALON', 'COCINA', 0.8, 2.0); puerta('SALON', 'PASO', 2.6, 1.5); puerta('PASO', 'DORMITORIO', -4.5, 1.4); puerta('PASO', 'BAÑO', 3.0, 1.3); puerta('PASO', 'SEGUNDO DORMITORIO', -4.5, 1.4);
  botin('DORMITORIO', 'ABRIR LA CAJA DE LOS AHORROS', 800);
});
plano('casita', 'CASITA CON PATIO', 'Estar al frente con el dormitorio al costado; atrás la cocina, que sale al patio, y un pasito que lleva al baño y al lavadero',
  { w: 7.2, d: 6, uso: 'living', tv: 'W', piso: 'parquet' }, () => {
  cuarto('dormitorio', 'DORMITORIO', [3.6, 9.0, -2.4, 3], Object.assign({ cab: 'E' }, DORM, { piso: 'vinyl' }));
  cuarto('cocina', 'COCINA', [-3.6, 1.2, -8.4, -3], { piso: 'checker' });
  cuarto('pasillo', 'PASO', [1.2, 3.6, -8.4, -3]);
  cuarto('bano', 'BAÑO', [3.6, 9.0, -5.6, -2.4], { piso: 'checker' });
  cuarto('lavadero', 'LAVADERO', [3.6, 9.0, -8.4, -5.6], { piso: 'checker' });
  cuarto('patio', 'PATIO', [-3.6, 9.0, -13.4, -8.4], { piso: 'pasto', abierto: true });
  puerta('SALON', 'DORMITORIO', 0.6, 1.4); puerta('SALON', 'COCINA', -1.2, 2.2); puerta('SALON', 'PASO', 2.4, 1.5);
  puerta('PASO', 'BAÑO', -4.3, 1.3); puerta('PASO', 'LAVADERO', -7.0, 1.3); puerta('COCINA', 'PATIO', -1.2, 1.6);
  botin('DORMITORIO', 'ABRIR LA CAJA DE LOS AHORROS', 700);
});

/* ================= MONOBLOCK: un edificio con varios departamentos ================= */
function monoblock(nombre, idea, o) {
  plano('depto', nombre, idea, { w: 5.2, d: 7.6, uso: 'palier' }, () => {
    const xa = deptoLado('A', -2.6, -1, -3.8, 3.8, 'SALON', 1.2), xb = o.local ? 0 : deptoLado('B', 2.6, 1, -3.8, 3.8, 'SALON', 1.2);
    if (o.local) { cuarto('sala_de_maquinas', 'MEDIDORES Y BOMBAS', [2.6, 8.0, -3.8, 3.8], { piso: 'concreto' }); puerta('SALON', 'MEDIDORES Y BOMBAS', 1.2, 1.4); }
    const an = cajaEscalera(-2.6, 2.6, -3.8, 'E'); puerta('SALON', 'ESCALERA', -1.3, an, 1);
    const L = o.tres ? 27 : 18;
    cuarto('pasillo', 'PALIER DE ARRIBA', [2.6, 2.6 + L, -6.8, -3.8], { piso: 'vinyl', nivel: 1, pisoFijo: 1 }); puerta('LLEGADA', 'PALIER DE ARRIBA', -4.9, 1.5);
    deptoFondo('C', 2.6, 11.6, -6.8, 'PALIER DE ARRIBA', 1, true); deptoFondo('D', 11.6, 20.6, -6.8, 'PALIER DE ARRIBA', 1, false);
    if (o.tres) deptoFondo('E', 20.6, 29.6, -6.8, 'PALIER DE ARRIBA', 1, true);
    cuarto('terraza', 'TENDEDERO', [2.6 + L, 6.8 + L, -6.8, -3.8], { piso: 'concreto', nivel: 1, abierto: true }); puerta('PALIER DE ARRIBA', 'TENDEDERO', -5.3, 1.5);
  });
}
monoblock('MONOBLOCK DE CUATRO DEPARTAMENTOS', 'Palier de entrada con los buzones y un departamento a cada lado; por la escalera en U se sube al palier de arriba, con otros dos departamentos y el tendedero', {});
monoblock('MONOBLOCK DE TIRA', 'Planta baja con un departamento y el cuarto de medidores; arriba, un pasillo largo con tres departamentos en fila y el tendedero al final', { local: 1, tres: 1 });

/* ================= EDIFICIO DE DEPARTAMENTOS ================= */
function edificio(nombre, idea, o) {
  plano('edificio', nombre, idea, { w: 8, d: 7, uso: 'palier', porteria: 1, piso: 'marble' }, () => {
    cuarto('porteria', 'PORTERÍA', [-10.6, -4, -3.5, 3.5], { privado: '¿QUÉ BUSCÁS EN LA PORTERÍA?' });
    if (o.local) cuarto('local', 'LOCAL EN ALQUILER', [4, 10.6, -3.5, 3.5], { privado: '¡EL LOCAL ESTÁ CERRADO!' }); else cuarto('garage', 'COCHERA', [4, 10.6, -3.5, 3.5], { piso: 'concreto' });
    cuarto('pasillo', 'PASILLO', [-2.2, 2.2, -17.8, -3.5], { piso: 'checker', pisoFijo: 1 });
    for (const [l, sg] of [['A', -1], ['B', 1]]) {   // planta baja: living-comedor con la cocina al costado; atrás, baño y dormitorio
      const X = (a, b) => [Math.min(a, b), Math.max(a, b)], E = 'DEPTO. ' + l, Dn = 'DORMITORIO ' + l, Bn = 'BAÑO ' + l, Cn = 'COCINA ' + l;
      cuarto('living', E, [...X(sg * 2.2, sg * 7.8), -9, -3.5], { privado: PRIV_DEP, tv: 'S', piso: 'parquet' });
      cuarto('cocina', Cn, [...X(sg * 7.8, sg * 10.6), -9, -3.5], { privado: PRIV_DEP });
      cuarto('bano', Bn, [...X(sg * 2.2, sg * 4.8), -13.6, -9], { piso: 'checker', privado: PRIV_DEP });
      cuarto('dormitorio', Dn, [...X(sg * 4.8, sg * 10.6), -13.6, -9], { privado: '¡EY! ¡ESE ES MI DORMITORIO!' });
      puerta('PASILLO', E, -5.6, 1.5); puerta(E, Cn, -6.2, 1.4); puerta(E, Dn, sg * 6.4, 1.4); puerta(E, Bn, sg * 3.5, 1.3);
      gente(E, 'vecino', 1 + (nVec % 2), FR_VEC[nVec++ % FR_VEC.length]); botin(Dn, 'ABRIR LA CAJA DE LOS AHORROS', 500 + 100 * (nVec % 5));
    }
    cuarto('expensas', 'ADMINISTRACIÓN', [-10.6, -2.2, -17.8, -13.6]);
    cuarto('sala_de_maquinas', 'SALA DE MÁQUINAS', [2.2, 10.6, -17.8, -13.6], { piso: 'concreto' });
    const an = cajaEscalera(-2.2, 2.2, -17.8, 'E');
    cuarto('pasillo', 'PRIMER PISO', [2.2, 20.2, -20.8, -17.8], { piso: 'checker', nivel: 1, pisoFijo: 1 });
    deptoFondo('C', 2.2, 11.2, -20.8, 'PRIMER PISO', 1, true); deptoFondo('D', 11.2, 20.2, -20.8, 'PRIMER PISO', 1, false, { tomado: o.tomado });
    cuarto('terraza', 'TERRAZA COMÚN', [10.6, 20.2, -17.8, -13.6], { piso: 'terra', nivel: 1, abierto: true });
    puerta('SALON', 'PORTERÍA', 1.2, 1.4); puerta('SALON', o.local ? 'LOCAL EN ALQUILER' : 'COCHERA', 1.2, 1.5); puerta('SALON', 'PASILLO', 0, 2.0);
    puerta('PASILLO', 'ADMINISTRACIÓN', -15.7, 1.5); puerta('PASILLO', 'SALA DE MÁQUINAS', -15.7, 1.5);
    puerta('PASILLO', 'ESCALERA', -1.1, an, 1); puerta('LLEGADA', 'PRIMER PISO', -18.9, 1.5); puerta('PRIMER PISO', 'TERRAZA COMÚN', 15.4, 1.6);
  });
}
edificio('EDIFICIO CON COCHERA', 'Palier con portería y cochera; un pasillo ancho con un departamento a cada lado, la administración y la sala de máquinas, y al fondo la escalera en U al primer piso, con dos departamentos más y la terraza común', {});
edificio('EDIFICIO CON LOCAL', 'Como el anterior, con un local en alquiler al frente; en el primer piso, uno de los departamentos está tomado', { local: 1, tomado: 1 });


/* ================= LOCALES CHICOS Y BARES =================
   El salón de ventas (mostrador, góndolas, mesas) lo arma el juego como siempre; acá va todo lo de atrás, pensado como una trastienda de verdad.
   Dos plantas por rubro:
   A) "pasillo de servicio": detrás del salón, un pasillo a lo ancho con el baño en la punta; sobre el pasillo, en fila, el depósito, el cuarto propio del rubro y la oficina (o la cocina).
   B) "trastienda": se pasa del mostrador directo al depósito (o a la cocina), que ocupa todo el ancho, y al fondo quedan la oficina, el cuarto del rubro y el baño. */
ESC = 1.26;
const PRIV_OF = '¡EY! ¡LA OFICINA ES SOLO PARA EL PERSONAL!';
const RUBRO = {
  kiosco: { w: 9.45, d: 8.8 },
  almacen: { w: 12.15, d: 10.8, x: ['camara', 'CÁMARA DE FRÍO', '¡EY! ¡LA CÁMARA DE FRÍO ES SOLO PARA EMPLEADOS!'] },
  farmacia: { w: 12.15, d: 10.8, x: ['laboratorio', 'LABORATORIO', '¡EY! ¡AL LABORATORIO NO SE PUEDE PASAR!'] },
  joyeria: { w: 12.15, d: 10.8, x: ['taller', 'TALLER DE JOYERÍA', '¡EY! ¡EL TALLER ES PRIVADO!', 'ABRIR LA CAJA DE LAS JOYAS', [1200, 2000]] },
  cambio: { w: 12.15, d: 10.8, x: ['tesoro', 'TESORO', '¡EY! ¡AL TESORO NO ENTRA NADIE!', 'ABRIR LA CAJA FUERTE', [1500, 2500]] },
  nafta: { w: 14.85, d: 9.45, tras: 1 },
  bar: { w: 13.5, d: 10.8, g: 'bar' }, cafe: { w: 13.5, d: 10.8, g: 'cafe' }, panaderia: { w: 12.15, d: 9.45, g: 'pan' } };
const FR_COC = [['¡SE ME QUEMA TODO!', '¡A LA COCINA NO SE PUEDE PASAR!'], ['¡LAS MILANESAS NO, POR FAVOR!', '¡YO SOLO COCINO ACÁ!'], ['¡NO TOQUES LAS OLLAS!', '¡LLAMEN AL DUEÑO!']];
let nCoc = 0;
function local(tipo, variante) {
  const o = RUBRO[tipo], w2 = o.w / 2, zs = -o.d / 2, g = o.g, xs = w2 - 1.35 / ESC, nomC = g === 'pan' ? 'CUADRA' : 'COCINA', B = 2.8;
  const cocina = r => { cuarto('cocina', nomC, r, { tipo: g, paso: variante === 'B' }); gente(nomC, 'empleado', 1, g === 'pan' ? ['¡EL PAN SE ME QUEMA!', '¡ESTOY AMASANDO DESDE LAS CUATRO!'] : FR_COC[nCoc++ % 3]); botin(nomC, 'ABRIR LA CAJA DE LA COCINA', [400, 800]); };
  const oficina = r => { cuarto('oficina', 'OFICINA', r, { privado: PRIV_OF }); botin('OFICINA', 'ABRIR LA CAJA CHICA', [500, 900]); };
  const extra = r => { const x = o.x; cuarto(x[0], x[1], r, { privado: x[2] }); if (x[3]) botin(x[1], x[3], x[4]); };
  if (variante === 'A') plano(tipo, (g ? 'CON COCINA' : 'CON OFICINA') + ' SOBRE EL PASILLO DE SERVICIO', 'Detrás del mostrador, un pasillo de servicio a lo ancho del local con el baño en la punta; sobre el pasillo dan, en fila, el depósito' + (o.x ? ', ' + o.x[1].toLowerCase() : '') + (g ? ' y la cocina' : ' y la oficina'), { w: o.w, d: o.d, nombre: g ? 'SALÓN' : 'SALÓN DE VENTAS' }, () => {
    const zp = zs - 2.8, zf = zp - 5.2;
    cuarto('bano', 'BAÑO', [-w2, -w2 + B, zp, zs], { toilette: 1 });
    cuarto('pasillo', 'PASILLO DE SERVICIO', [-w2 + B, w2, zp, zs], { piso: 'vinyl', pisoFijo: 1, serv: 1 });
    const xo = w2 - (g ? 6.4 : o.w < 10 ? 3.8 : 4.2), xe = o.x ? xo - 3.0 : xo;
    cuarto('deposito', 'DEPÓSITO', [-w2, xe, zf, zp], { tipo: g || (tipo === 'almacen' ? 'frio' : '') });
    if (o.x) extra([xe, xo, zf, zp]);
    if (g) cocina([xo, w2, zf, zp]); else oficina([xo, w2, zf, zp]);
    puerta('SALON', 'PASILLO DE SERVICIO', xs, 1.6); puerta('PASILLO DE SERVICIO', 'BAÑO', zs - 1.4, 1.3);
    puerta('PASILLO DE SERVICIO', 'DEPÓSITO', (-w2 + B + xe) / 2, 1.6); if (o.x) puerta('PASILLO DE SERVICIO', o.x[1], (xe + xo) / 2, 1.4);
    puerta('PASILLO DE SERVICIO', g ? nomC : 'OFICINA', (xo + w2) / 2 - 0.6, g ? 1.8 : 1.5);
    if (o.tras) P.trasX = r1((-w2 + xe) / 2);
  });
  else plano(tipo, g ? 'CON COCINA A LA VISTA Y DEPÓSITO AL FONDO' : 'CON TRASTIENDA', g ? 'Del mostrador se pasa directo a la cocina, que ocupa todo el ancho del local; al fondo, el depósito y el baño del personal' : 'Del mostrador se pasa directo al depósito, que ocupa todo el ancho; al fondo quedan la oficina' + (o.x ? ', ' + o.x[1].toLowerCase() : '') + ' y el baño', { w: o.w, d: o.d, nombre: g ? 'SALÓN' : 'SALÓN DE VENTAS' }, () => {
    const zt = zs - (g ? 5.6 : 5.2), zf = zt - 4.6, n1 = g ? nomC : 'DEPÓSITO';
    if (g) cocina([-w2, w2, zt, zs]); else cuarto('deposito', 'DEPÓSITO', [-w2, w2, zt, zs], { tipo: tipo === 'almacen' ? 'frio' : '', paso: 1 });
    const xb = w2 - B, xt = o.tras ? xb - 2.6 : xb, xe = o.x ? -w2 + 4.2 : -w2;
    cuarto('bano', 'BAÑO', [xb, w2, zf, zt], { toilette: 1 });
    if (o.tras) { cuarto('pasillo', 'SALIDA DE SERVICIO', [xt, xb, zf, zt], { piso: 'vinyl', pisoFijo: 1, caja: 1 }); puerta(n1, 'SALIDA DE SERVICIO', (xt + xb) / 2, 1.6); P.trasX = r1((xt + xb) / 2); }
    if (o.x) { extra([-w2, xe, zf, zt]); puerta(n1, o.x[1], -w2 + 2.1, 1.4); }
    if (g) cuarto('deposito', 'DEPÓSITO', [xe, xt, zf, zt], { tipo: g }); else oficina([xe, xt, zf, zt]);
    puerta('SALON', n1, xs, 1.6); puerta(n1, g ? 'DEPÓSITO' : 'OFICINA', (xe + xt) / 2, 1.5); puerta(n1, 'BAÑO', xb + B / 2, 1.3);
  });
}
for (const t in RUBRO) { local(t, 'A'); local(t, 'B'); }

/* ================= RESTAURANTE, SÚPER Y BANCOS =================
   Igual que en los locales chicos: el salón lo arma el juego y acá va la parte de atrás. Dos plantas por lugar.
   Restaurante: A) la cocina grande detrás de la barra y, al costado, un pasillo de servicio con bodega, oficina y baño del personal; B) cocina a todo lo ancho y, al fondo, bodega, depósito, oficina y baño.
   Súper: A) pasillo de servicio con el comedor del personal y la oficina; el depósito grande con el portón de descarga y, saliendo del depósito, la cámara de frío; B) depósito a todo lo ancho y al fondo cámara, personal, oficina, salida de servicio y baño.
   Bancos: la bóveda SIEMPRE queda detrás de la sala de seguridad (se entra por ahí). A) pasillo de servicio y en fila bóveda, seguridad, (archivo, sala de reuniones) y gerencia; B) banco chico: pasillo al costado con la gerencia (con su baño) y la seguridad con la bóveda;
   bancos mediano y grande: sala y gerencia detrás del salón, un pasillo al fondo y sobre él bóveda, seguridad, archivo o cajas de seguridad, comedor y baño. */
function fila(x0, x1, z0, z1, L) { let x = x0; const out = {}; L.forEach(([uso, nombre, an, ex], k) => { const xb = k === L.length - 1 ? x1 : x + an; cuarto(uso, nombre, [x, xb, z0, z1], ex); out[nombre] = (x + xb) / 2; x = xb; }); return out; }
const PRIV_SEG = '¡ALTO! ¡ZONA DE SEGURIDAD!', PRIV_PER = '¡EY! ¡ESTO ES SOLO PARA EL PERSONAL!', PRIV_SALA = '¡EY! ¡ESTAMOS EN REUNIÓN!';
const cocineros = (n, k) => gente(n, 'empleado', k, FR_COC[nCoc++ % 3]);
for (const v of ['A', 'B']) plano('restaurante', v === 'A' ? 'CON COCINA DETRÁS DE LA BARRA Y PASILLO DE SERVICIO' : 'CON COCINA A TODO LO ANCHO', v === 'A' ? 'De la barra se pasa a la cocina grande; de la cocina sale un pasillo de servicio con el baño del personal, la bodega y la oficina' : 'La cocina ocupa todo el ancho detrás del salón; al fondo, la bodega, el depósito, la oficina y el baño', { w: 21.6, d: 16.2, nombre: 'SALÓN' }, () => {
  const w2 = 10.8, zs = -8.1, xs = w2 - 1.35 / ESC;
  if (v === 'A') {
    cuarto('cocina', 'COCINA', [0.8, w2, zs - 7, zs], { tipo: 'resto' });
    cuarto('pasillo', 'PASILLO DE SERVICIO', [-w2, 0.8, zs - 2.8, zs], { piso: 'vinyl', pisoFijo: 1, serv: 1 });
    const F = fila(-w2, 0.8, zs - 7, zs - 2.8, [['bano', 'BAÑO DEL PERSONAL', 2.6, { toilette: 1 }], ['bodega', 'BODEGA', 4.4], ['oficina', 'OFICINA', 0, { privado: PRIV_OF }]]);
    puerta('SALON', 'COCINA', xs, 1.6); puerta('COCINA', 'PASILLO DE SERVICIO', zs - 1.4, 1.5);
    puerta('PASILLO DE SERVICIO', 'BAÑO DEL PERSONAL', F['BAÑO DEL PERSONAL'], 1.3); puerta('PASILLO DE SERVICIO', 'BODEGA', F.BODEGA, 1.5); puerta('PASILLO DE SERVICIO', 'OFICINA', F.OFICINA, 1.5);
  } else {
    cuarto('cocina', 'COCINA', [-w2, w2, zs - 6, zs], { tipo: 'resto', paso: 1 });
    const F = fila(-w2, w2, zs - 10.6, zs - 6, [['bodega', 'BODEGA', 6.4], ['deposito', 'DEPÓSITO', 6.4, { tipo: 'bar' }], ['oficina', 'OFICINA', 6, { privado: PRIV_OF }], ['bano', 'BAÑO DEL PERSONAL', 0, { toilette: 1 }]]);
    puerta('SALON', 'COCINA', xs, 1.6); for (const n in F) puerta('COCINA', n, F[n], n[0] === 'B' && n[1] === 'A' ? 1.3 : 1.5);
  }
  cocineros('COCINA', 2); botin('COCINA', 'ABRIR LA CAJA DE LA COCINA', [500, 900]); botin('OFICINA', 'ABRIR LA CAJA FUERTE', [1200, 1900]);
});
for (const v of ['A', 'B']) plano('super', v === 'A' ? 'CON DEPÓSITO Y CÁMARA DE FRÍO AL COSTADO' : 'CON DEPÓSITO A TODO LO ANCHO', v === 'A' ? 'Pasillo de servicio detrás de las cajas, con el baño en la punta, el comedor del personal y la oficina; el depósito grande tiene el portón de descarga y de ahí se entra a la cámara de frío' : 'Detrás del salón, el depósito a todo lo ancho; al fondo, la cámara de frío, el comedor del personal, la oficina, la salida de servicio y el baño', { w: 20.25, d: 14.85, nombre: 'SALÓN DE VENTAS' }, () => {
  const w2 = 10.125, zs = -7.425, xs = w2 - 1.35 / ESC;
  if (v === 'A') {
    cuarto('bano', 'BAÑO', [-w2, -w2 + 2.8, zs - 3, zs], { toilette: 1 });
    cuarto('pasillo', 'PASILLO DE SERVICIO', [-w2 + 2.8, w2, zs - 3, zs], { piso: 'vinyl', pisoFijo: 1, serv: 1 });
    cuarto('deposito', 'DEPÓSITO', [-w2, 2, zs - 11, zs - 3], { tipo: 'super' });
    const F = fila(2, w2, zs - 7, zs - 3, [['personal', 'COMEDOR DEL PERSONAL', 4.1, { privado: PRIV_PER }], ['oficina', 'OFICINA', 0, { privado: PRIV_OF }]]);
    cuarto('camara', 'CÁMARA DE FRÍO', [2, w2, zs - 11, zs - 7], { tipo: 'super', privado: '¡EY! ¡LA CÁMARA DE FRÍO ES SOLO PARA EMPLEADOS!' });
    puerta('SALON', 'PASILLO DE SERVICIO', xs, 1.6); puerta('PASILLO DE SERVICIO', 'BAÑO', zs - 1.5, 1.3); puerta('PASILLO DE SERVICIO', 'DEPÓSITO', -2.6, 2.2);
    for (const n in F) puerta('PASILLO DE SERVICIO', n, F[n], 1.5); puerta('DEPÓSITO', 'CÁMARA DE FRÍO', zs - 9, 1.6); P.trasX = -5;
  } else {
    cuarto('deposito', 'DEPÓSITO', [-w2, w2, zs - 7, zs], { tipo: 'super', paso: 1 });
    const F = fila(-w2, w2, zs - 11.6, zs - 7, [['camara', 'CÁMARA DE FRÍO', 5.6, { tipo: 'super', privado: '¡EY! ¡LA CÁMARA DE FRÍO ES SOLO PARA EMPLEADOS!' }], ['personal', 'COMEDOR DEL PERSONAL', 4.25, { privado: PRIV_PER }], ['oficina', 'OFICINA', 5, { privado: PRIV_OF }], ['pasillo', 'SALIDA DE SERVICIO', 2.6, { piso: 'vinyl', pisoFijo: 1, caja: 1 }], ['bano', 'BAÑO', 0, { toilette: 1 }]]);
    puerta('SALON', 'DEPÓSITO', xs, 1.6); for (const n in F) puerta('DEPÓSITO', n, F[n], n === 'BAÑO' ? 1.3 : 1.5); P.trasX = r1(F['SALIDA DE SERVICIO']);
  }
  botin('OFICINA', 'ABRIR LA CAJA CHICA', [700, 1200]);
});
function banco(n, v) {
  const tipo = 'banco' + 'CMG'[n - 1], w = [13.5, 18.9, 27][n - 1], d = [10.8, 13.5, 18.9][n - 1], w2 = w / 2, zs = -d / 2, xs = w2 - 1.35 / ESC;
  const BOV = ['boveda', 'BÓVEDA', 0, {}], SEG = ['seguridad', 'SEGURIDAD', 0, { privado: PRIV_SEG }], GER = ['gerencia', 'GERENCIA', 0, {}], SALA = ['sala', 'SALA DE REUNIONES', 0, { privado: PRIV_SALA }], ARC = ['archivo', 'ARCHIVO', 0, {}], BAN = ['bano', 'BAÑO', 0, { toilette: 1 }];
  const an = (q, a) => [q[0], q[1], a, q[3]], fin = () => { gente('SEGURIDAD', 'seguridad', 1, ['¡ALTO AHÍ!', '¡TIRÁ EL ARMA!']); gente('GERENCIA', 'gerente', 1, ['¡NO SÉ LA CLAVE DE LA BÓVEDA!', '¡LLÉVESE TODO, PERO NO DISPARE!']); botin('GERENCIA', 'ABRIR LA CAJA FUERTE DE LA GERENCIA', [1500, 2600]); };
  if (v === 'A') plano(tipo, 'CON PASILLO DE SERVICIO', 'Detrás de las cajas, un pasillo de servicio con el baño en la punta; sobre el pasillo dan la gerencia' + (n > 1 ? ', la sala de reuniones' : '') + (n > 2 ? ', el archivo' : '') + ' y la sala de seguridad, y recién desde seguridad se entra a la bóveda', { w, d, nombre: 'SALÓN' }, () => {
    const zp = zs - (n > 1 ? 3.2 : 3), zf = zp - [5.2, 5.6, 6][n - 1];
    cuarto('bano', 'BAÑO', [-w2, -w2 + 2.8, zp, zs], { toilette: 1 });
    cuarto('pasillo', 'PASILLO DE SERVICIO', [-w2 + 2.8, w2, zp, zs], { piso: 'marble', pisoFijo: 1, serv: 1 });
    const F = fila(-w2, w2, zf, zp, n === 1 ? [an(BOV, 4.6), an(SEG, 3.9), GER] : n === 2 ? [an(BOV, 5), an(SEG, 3.8), an(SALA, 5.1), GER] : [an(BOV, 6), an(SEG, 4.2), an(ARC, 5), an(SALA, 5.8), GER]);
    puerta('SALON', 'PASILLO DE SERVICIO', xs, 1.6); puerta('PASILLO DE SERVICIO', 'BAÑO', (zp + zs) / 2, 1.3);
    for (const k in F) if (k !== 'BÓVEDA') puerta('PASILLO DE SERVICIO', k, F[k], 1.5);
    puerta('SEGURIDAD', 'BÓVEDA', (zf + zp) / 2 + 0.9, 1.5); P.trasX = r1(F.SEGURIDAD); fin();
  });
  else if (n === 1) plano(tipo, 'CON PASILLO AL COSTADO', 'Un pasillo al costado lleva a la salida de atrás; sobre el pasillo, la gerencia (con su baño) y la sala de seguridad, que es el único paso a la bóveda', { w, d, nombre: 'SALÓN' }, () => {
    const xp = w2 - 3, z1 = zs - 4.8, z2 = zs - 9.8;
    cuarto('pasillo', 'PASILLO DE SERVICIO', [xp, w2, z2, zs], { piso: 'marble', pisoFijo: 1, serv: 1 });
    cuarto('bano', 'BAÑO', [-w2, -w2 + 2.8, z1, zs], { toilette: 1 }); cuarto('gerencia', 'GERENCIA', [-w2 + 2.8, xp, z1, zs]);
    cuarto('boveda', 'BÓVEDA', [-w2, -w2 + 5, z2, z1]); cuarto('seguridad', 'SEGURIDAD', [-w2 + 5, xp, z2, z1], { privado: PRIV_SEG });
    puerta('SALON', 'PASILLO DE SERVICIO', xs, 1.6); puerta('PASILLO DE SERVICIO', 'GERENCIA', zs - 2.4, 1.5); puerta('GERENCIA', 'BAÑO', zs - 2.4, 1.3);
    puerta('PASILLO DE SERVICIO', 'SEGURIDAD', z1 - 2.5, 1.5); puerta('SEGURIDAD', 'BÓVEDA', z1 - 2.5, 1.5); P.trasX = r1(w2 - 1.5); fin();
  });
  else plano(tipo, 'CON PASILLO AL FONDO', 'Detrás del salón, ' + (n > 2 ? 'el archivo, ' : '') + 'la sala de reuniones y la gerencia; un pasillo los separa de la zona de seguridad: la sala de seguridad con la bóveda detrás, ' + (n > 2 ? 'las cajas de seguridad, el comedor del personal' : 'el archivo') + ' y el baño', { w, d, nombre: 'SALÓN' }, () => {
    const xp = w2 - 3.2, z1 = zs - 5.2, z2 = z1 - 3.2, z3 = z2 - (n > 2 ? 6 : 5.6);
    cuarto('pasillo', 'PASILLO', [xp, w2, z1, zs], { piso: 'marble', pisoFijo: 1, caja: 1 });
    cuarto('pasillo', 'PASILLO DEL FONDO', [-w2, w2, z2, z1], { piso: 'marble', pisoFijo: 1, serv: 1 });
    const F1 = fila(-w2, xp, z1, zs, n === 2 ? [an(SALA, 7), GER] : [an(ARC, 7), an(SALA, 8), GER]);
    const F2 = fila(-w2, w2, z3, z2, n === 2 ? [an(BOV, 5.6), an(SEG, 4.4), an(ARC, 6.1), BAN] : [an(BOV, 7), an(SEG, 5), ['cofres', 'CAJAS DE SEGURIDAD', 7, { privado: '¡EY! ¡LAS CAJAS DE SEGURIDAD SON PRIVADAS!' }], ['personal', 'COMEDOR DEL PERSONAL', 5.2, { privado: PRIV_PER }], BAN]);
    puerta('SALON', 'PASILLO', xs, 1.6); puerta('PASILLO', 'PASILLO DEL FONDO', w2 - 1.6, 2.9, 1);
    for (const k in F1) puerta('PASILLO DEL FONDO', k, F1[k], 1.5); for (const k in F2) if (k !== 'BÓVEDA') puerta('PASILLO DEL FONDO', k, F2[k], k === 'BAÑO' ? 1.3 : 1.5);
    puerta('SEGURIDAD', 'BÓVEDA', (z3 + z2) / 2 + 0.9, 1.5); P.trasX = r1(F2.SEGURIDAD); if (n > 2) botin('CAJAS DE SEGURIDAD', 'ABRIR LAS CAJAS DE SEGURIDAD', [2500, 4000]); fin();
  });
}
for (const n of [1, 2, 3]) { banco(n, 'A'); banco(n, 'B'); }

/* ================= validación ================= */
const SALON_DEF = {};
function validar(tipo, J) {
  const err = [], w = (J.salon && J.salon.w) || SALON_DEF[tipo][0], d = (J.salon && J.salon.d) || SALON_DEF[tipo][1];
  const R = [{ n: 'SALON', r: [-w / 2, w / 2, -d / 2, d / 2], niv: 0 }, ...J.cuartos.map(c => ({ n: c.nombre, r: c.rect, niv: c.nivel || 0, c }))];
  const nombres = new Set(); for (const q of R) { if (nombres.has(q.n)) err.push('nombre repetido: ' + q.n); nombres.add(q.n); }
  for (const q of R) { const [x0, x1, z0, z1] = q.r; if (!(x1 - x0 >= 2.1 && z1 - z0 >= 2.1)) err.push(q.n + ': muy chico (' + r1(x1 - x0) + ' × ' + r1(z1 - z0) + ')'); if (q.c && q.r[3] > d / 2 + 0.01) err.push(q.n + ': pasa la línea de la calle'); }
  for (let i = 0; i < R.length; i++) for (let j = i + 1; j < R.length; j++) { const a = R[i].r, b = R[j].r; if (Math.min(a[1], b[1]) - Math.max(a[0], b[0]) > 0.02 && Math.min(a[3], b[3]) - Math.max(a[2], b[2]) > 0.02) err.push('se pisan: ' + R[i].n + ' y ' + R[j].n); }
  const en = (x, z) => R.filter(q => x > q.r[0] && x < q.r[1] && z > q.r[2] && z < q.r[3]);
  const g = new Map(R.map(q => [q.n, []]));
  for (const [x, z, o, an, vano] of J.puertas) {
    const A = en(o === 'h' ? x : x - 0.3, o === 'h' ? z - 0.3 : z), B = en(o === 'h' ? x : x + 0.3, o === 'h' ? z + 0.3 : z);
    if (A.length !== 1 || B.length !== 1) { err.push('puerta en (' + x + ', ' + z + ') no une dos cuartos'); continue; }
    const a = A[0], b = B[0];
    for (const q of [a, b]) { const [lo, hi] = o === 'h' ? [q.r[0], q.r[1]] : [q.r[2], q.r[3]], v = o === 'h' ? x : z; if (v - an / 2 < lo + (vano ? 0.09 : 0.25) || v + an / 2 > hi - (vano ? 0.09 : 0.25)) err.push('puerta ' + a.n + ' / ' + b.n + ' muy cerca de la esquina de ' + q.n); }
    const esc = a.c && a.c.uso === 'escalera' || b.c && b.c.uso === 'escalera';
    if (!esc && a.niv !== b.niv) err.push('puerta entre niveles distintos sin escalera: ' + a.n + ' / ' + b.n);
    g.get(a.n).push(b.n); g.get(b.n).push(a.n);
  }
  const visto = new Set(['SALON']), cola = ['SALON']; while (cola.length) for (const v of g.get(cola.shift())) if (!visto.has(v)) { visto.add(v); cola.push(v); }
  for (const q of R) if (!visto.has(q.n)) err.push('no se llega a ' + q.n);
  for (const q of J.cuartos) if (q.uso === 'escalera') { const n = J.puertas.filter(p => p[2] === (q.sube[1] === 'z' ? 'h' : 'v') && (q.sube[1] === 'z' ? p[0] > q.rect[0] && p[0] < q.rect[1] && (Math.abs(p[1] - q.rect[2]) < 0.02 || Math.abs(p[1] - q.rect[3]) < 0.02) : p[1] > q.rect[2] && p[1] < q.rect[3] && (Math.abs(p[0] - q.rect[0]) < 0.02 || Math.abs(p[0] - q.rect[1]) < 0.02))).length; if (n !== 2) err.push(q.nombre + ': la escalera necesita una puerta en cada punta'); }
  for (const x of [...J.gente, ...J.botin]) if (!nombres.has(x.cuarto)) err.push('gente o botín en un cuarto que no existe: ' + x.cuarto);
  return err;
}

/* ================= dibujo ================= */
const COLOR = { salon: '#f6e7c8', pasillo: '#e9e4da', escalera: '#d9c7a8', bano: '#cfe6ee', cocina: '#f3d9b0', lavadero: '#d8e8dc', dormitorio: '#e5d4ea', pieza: '#e5d4ea', vestidor: '#eadfee', garage: '#d6d6d6', patio: '#cfe5c2', terraza: '#dcecc8', depto: '#f2dcc4', estar: '#f2dcc4', expensas: '#e3dccb', porteria: '#e3dccb', local: '#eadfd0', sala_de_maquinas: '#d0d4da', deposito: '#e6d8bf', oficina: '#dfe3ee', camara: '#cfe6ee', laboratorio: '#dcefe2', taller: '#eadfd0', tesoro: '#efe3b8', boveda: '#efe3b8', seguridad: '#e6d0d0', gerencia: '#dfe3ee', sala: '#e3e9dc', archivo: '#e6dccb', cofres: '#efe3b8', bodega: '#e2cfc4', personal: '#dcefe2' };
function dibujar(tipo, J) {
  const w = J.salon.w, d = J.salon.d, S = 26, M = 34;
  const R = [{ n: (J.salon.nombre || { living: 'ESTAR COMEDOR', hall: 'HALL DE ENTRADA' }[J.salon.uso] || 'PALIER'), r: [-w / 2, w / 2, -d / 2, d / 2], uso: 'salon', niv: 0 }, ...J.cuartos.map(c => ({ n: c.nombre, r: c.rect, uso: c.uso, niv: c.nivel || 0, ab: c.abierto, sube: c.sube }))];
  const x0 = Math.min(...R.map(q => q.r[0])), x1 = Math.max(...R.map(q => q.r[1])), z0 = Math.min(...R.map(q => q.r[2])), z1 = Math.max(...R.map(q => q.r[3]));
  const X = x => M + (x - x0) * S, Y = z => 78 + (z - z0) * S, W = (x1 - x0) * S + M * 2, H = (z1 - z0) * S + 78 + 64;
  let s = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" font-family="Helvetica, Arial, sans-serif"><rect width="${W}" height="${H}" fill="#fbfaf6"/>`;
  s += `<text x="${M}" y="30" font-size="17" font-weight="700" fill="#22202b">${J.nombre}</text><text x="${M}" y="50" font-size="11" fill="#5a5666">${tipo.toUpperCase()} · ${r1(x1 - x0)} × ${r1(z1 - z0)} m · ${R.length} ambientes</text>`;
  for (const q of R) {
    const [a, b, c, e] = q.r, pw = (b - a) * S, ph = (e - c) * S;
    s += `<rect x="${X(a)}" y="${Y(c)}" width="${pw}" height="${ph}" fill="${COLOR[q.uso] || '#eee'}"/>`;
    if (q.ab) for (let k = 8; k < pw + ph; k += 12) s += `<line x1="${X(a) + Math.max(0, k - ph)}" y1="${Y(c) + Math.min(ph, k)}" x2="${X(a) + Math.min(pw, k)}" y2="${Y(c) + Math.max(0, k - pw)}" stroke="#9cc48a" stroke-width="1" opacity="0.55"/>`;
    if (q.uso === 'escalera') { for (let k = 1; k < 12; k++) s += `<line x1="${X(a)}" y1="${Y(c + (e - c) * k / 12)}" x2="${X(b)}" y2="${Y(c + (e - c) * k / 12)}" stroke="#8a7350" stroke-width="1"/>`; s += `<text x="${X((a + b) / 2)}" y="${Y(q.sube === '-z' ? c + 0.5 : e - 0.3)}" font-size="13" text-anchor="middle" fill="#5a4a30">${q.sube === '-z' ? '▲' : '▼'}</text>`; }
    s += `<rect x="${X(a)}" y="${Y(c)}" width="${pw}" height="${ph}" fill="none" stroke="#22202b" stroke-width="${q.uso === 'salon' ? 4 : 3}"/>`;
  }
  const CM = { conserje: '#8a5a34', ascensor: '#8f98a3', boveda: '#9aa3ad', bolsos: '#8a6a44', monitores: '#33303c', mesaReunion: '#c98f55', vinoteca: '#7a2a3a', estante: '#8a6a4a', cajas: '#c9a070', archivero: '#8a8f9a', locker: '#5b6aa8', mesaTrabajo: '#c9ccd2', cocinaInd: '#555', horno: '#6a6670', heladeraCom: '#fff', bolsas: '#e8dcb5', carro: '#bbb', matafuego: '#d62828', cajones: '#a9845c', barril: '#7a5a3a', freezer: '#eef', cama2: '#b9a4d6', cama1: '#b9a4d6', placard: '#8a6a4a', comoda: '#a9845c', escritorio: '#a9845c', sofa: '#5b7fb8', sofa2: '#5b7fb8', sillon: '#5b7fb8', ratona: '#c9a070', tele: '#33303c', biblio: '#8a6a4a', mesa6: '#c98f55', mesa4: '#c98f55', mesada: '#d9d2c2', cocina: '#555', heladera: '#fff', isla: '#d9d2c2', inodoro: '#fff', bidet: '#fff', vanitory: '#e8f4f8', banera: '#fff', ducha: '#bfe3ee', lavarropas: '#fff', pileta: '#ddd', tender: '#bbb', termo: '#ddd', planta: '#4f9a4a', maceta: '#4f9a4a', perchero: '#6b4a32', zapatero: '#a9845c', consola: '#a9845c', parrilla: '#6a5a55', mesaJardin: '#e8e2d2', reposera: '#f0c040', ahorros: '#e0b030', buzones: '#888', banco: '#a9845c', bici: '#c9483a', alfombra: '#d9a9a0', cuadro: '#c9483a' };
  const mue = L => { for (const [t, x, z, r, w, d, e] of L || []) { const a = r % 2 ? d : w, b = r % 2 ? w : d; s += `<rect x="${X(x - a / 2)}" y="${Y(z - b / 2)}" width="${a * S}" height="${b * S}" rx="3" fill="${CM[t] || '#999'}" stroke="#44404c" stroke-width="${t === 'alfombra' ? 0 : 0.8}" opacity="${t === 'alfombra' ? 0.5 : 1}"/>`; if (t !== 'alfombra' && t !== 'cuadro' && a * S > 26) s += `<text x="${X(x)}" y="${Y(z) + 3}" font-size="6.5" text-anchor="middle" fill="#22202b">${t}</text>`; if (e) s += `<circle cx="${X(e.ax)}" cy="${Y(e.az)}" r="4" fill="#ffe000" stroke="#444"/>`; } };
  const per = L => { for (const q of L || []) s += `<circle cx="${X(q.x)}" cy="${Y(q.z)}" r="7" fill="#ff3d8b" stroke="#fff"/>`; };
  const alf = L => (L || []).slice().sort((a, b) => (b[0] === 'alfombra') - (a[0] === 'alfombra'));
  if (J.salon.nombre) { const cw = w - 1.3, cz = -d / 2 + 2.1; s += `<rect x="${X(-w / 2)}" y="${Y(cz - 0.38)}" width="${cw * S}" height="${0.76 * S}" fill="#c98f55" stroke="#44404c"/><text x="${X(-w / 2 + cw / 2)}" y="${Y(cz) + 3}" font-size="8" text-anchor="middle" fill="#22202b">mostrador</text><circle cx="${X(-w / 2 + cw / 2)}" cy="${Y(cz - 0.95)}" r="7" fill="#ff3d8b" stroke="#fff"/>`; }
  mue(alf(J.salon.m)); if (J.salon.clerk) per([{ x: J.salon.clerk[0], z: J.salon.clerk[1] }]);
  for (const c of J.cuartos) { mue(alf(c.m)); per(c.pers); }
  for (const q of R) {
    const [a, b, c, e] = q.r, pw = (b - a) * S;
    const palabras = q.n.split(' '), lineas = []; let l = '';
    for (const p of palabras) { if ((l + ' ' + p).trim().length * 6.2 > pw - 8 && l) { lineas.push(l); l = p; } else l = (l + ' ' + p).trim(); } lineas.push(l);
    lineas.forEach((t, k) => { s += `<text x="${X((a + b) / 2)}" y="${Y((c + e) / 2) + (k - (lineas.length - 1) / 2) * 12 - 2}" font-size="10" font-weight="700" text-anchor="middle" fill="#22202b" stroke="#fbfaf6" stroke-width="2.5" paint-order="stroke">${t}</text>`; });
    s += `<text x="${X((a + b) / 2)}" y="${Y((c + e) / 2) + (lineas.length + 1) * 6 + 4}" font-size="8.5" text-anchor="middle" fill="#6a6676">${r1(b - a)} × ${r1(e - c)}${q.niv ? ' · piso ' + q.niv : ''}</text>`;
  }
  for (const [x, z, o, an, vano] of J.puertas) s += o === 'h' ? `<rect x="${X(x - an / 2)}" y="${Y(z) - 3}" width="${an * S}" height="6" fill="#fbfaf6"/>` + (vano ? '' : `<line x1="${X(x - an / 2)}" y1="${Y(z)}" x2="${X(x + an / 2)}" y2="${Y(z)}" stroke="#c9483a" stroke-width="2"/>`) : `<rect x="${X(x) - 3}" y="${Y(z - an / 2)}" width="6" height="${an * S}" fill="#fbfaf6"/>` + (vano ? '' : `<line x1="${X(x)}" y1="${Y(z - an / 2)}" x2="${X(x)}" y2="${Y(z + an / 2)}" stroke="#c9483a" stroke-width="2"/>`);
  s += `<rect x="${X(-0.9)}" y="${Y(d / 2) - 4}" width="${1.8 * S}" height="8" fill="#fbfaf6"/><line x1="${X(-0.9)}" y1="${Y(d / 2)}" x2="${X(0.9)}" y2="${Y(d / 2)}" stroke="#2f7a4a" stroke-width="4"/>`;
  s += `<text x="${X(0)}" y="${Y(d / 2) + 20}" font-size="11" font-weight="700" text-anchor="middle" fill="#2f7a4a">▲ ENTRADA · CALLE</text>`;
  s += `<text x="${M}" y="${H - 12}" font-size="9.5" fill="#6a6676">Rojo: puertas · Rayado verde: a cielo abierto · Rosa: gente · Amarillo: algo para abrir · "piso 1": planta alta (se sube por la escalera en U)</text></svg>`;
  return s;
}

let mal = 0, total = 0;
for (const tipo in PLANOS) for (const J of PLANOS[tipo]) { total++; const e = validar(tipo, J); if (e.length) { mal++; console.log('✗ ' + tipo + ' · ' + J.nombre + '\n   ' + e.join('\n   ')); } }
console.log(total + ' planos, ' + mal + ' con errores');
if (mal) process.exit(1);
fs.writeFileSync(path.join(__dirname, 'planos-arq.json'), JSON.stringify(PLANOS));
const k = process.argv.indexOf('--svg');
if (k > 0) { const dir = process.argv[k + 1]; fs.mkdirSync(dir, { recursive: true }); for (const tipo in PLANOS) PLANOS[tipo].forEach((J, n) => fs.writeFileSync(path.join(dir, tipo + '-' + (n + 1) + '.svg'), dibujar(tipo, J))); console.log('dibujos en ' + dir); }

if (process.argv.includes('--embed')) for (const n of ['../index.html', '../cbm/index.html']) { const h = path.join(__dirname, n); let t = fs.readFileSync(h, 'utf8'); const i = t.indexOf('const PLANOS_ARQ = '), j = t.indexOf('\n', i); if (i < 0) continue; t = t.slice(0, i) + 'const PLANOS_ARQ = ' + JSON.stringify(PLANOS) + ';' + t.slice(j); fs.writeFileSync(h, t); }
