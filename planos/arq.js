/* Planos de arquitectura de Calle Brava.
   Acá se dibujan las plantas (como datos), se validan y se generan:
     node planos/arq.js            → valida y escribe planos/planos-arq.json
     node planos/arq.js --svg DIR  → además dibuja cada planta en DIR (un .svg por plano)
   El JSON se copia tal cual a `const PLANOS_ARQ = …` en index.html.

   Criterios de diseño (los de un estudio de arquitectura, adaptados al motor del juego):
   1. Zonificación: lo público al frente (hall, estar, comedor), el servicio pegado a lo público y al patio
      (cocina, lavadero), lo privado al fondo o arriba (dormitorios, baño) detrás de un paso.
   2. Núcleo húmedo: baño, cocina y lavadero comparten pared siempre que se puede.
   3. Circulación: nunca se cruza un dormitorio para llegar a otro cuarto; pasos cortos; los cuartos de
      servicio (cochera, máquinas, portería) cuelgan del hall.
   4. Lote argentino: angosto y profundo, entre medianeras, con patio, pasillo lateral o fondo con parrilla.
   5. Proporciones: cuartos entre 1:1 y 1:1,6. Medidas "de juego" = las reales × 1,3 aprox. (la cámara y los
      tiroteos necesitan aire): pasos de 2,2 m, pasillos comunes de 3 m, puertas de 1,4 a 2 m.
   6. Edificios: palier con portería, núcleo de escalera al fondo del pasillo, departamentos de verdad
      (estar con cocina, dormitorio, baño) y servicios comunes (cochera, medidores, administración, terraza).

   Reglas del motor: todo rectangular; X izquierda(−)/derecha(+), Z fondo(−)/calle(+); el salón de entrada
   está centrado en (0,0) y mide `salon.w` × `salon.d`; la planta alta no va encima sino más al fondo
   (`nivel: 1`, 3 m más arriba) y se llega por una escalera (`uso: 'escalera'`, `sube`). */
const fs = require('fs'), path = require('path');
const PLANOS = {};
let P = null;
const r1 = v => Math.round(v * 100) / 100;
function plano(tipo, nombre, idea, salon, fn) {
  P = { nombre, idea, salon, cuartos: [], puertas: [], gente: [], botin: [] };
  P._s = [-salon.w / 2, salon.w / 2, -salon.d / 2, salon.d / 2];
  fn(); delete P._s; (PLANOS[tipo] = PLANOS[tipo] || []).push(P); P = null;
}
function cuarto(uso, nombre, rect, extra) { const c = Object.assign({ uso, nombre, rect: rect.map(r1) }, extra || {}); P.cuartos.push(c); return c; }
const rectDe = n => { if (n === 'SALON') return P._s; const c = P.cuartos.find(q => q.nombre === n); if (!c) throw new Error(P.nombre + ': no existe el cuarto ' + n); return c.rect; };
/* puerta entre dos cuartos vecinos; `pos` = coordenada del centro sobre el borde compartido (si falta, al medio) */
function puerta(a, b, pos, ancho = 1.5) {
  const A = rectDe(a), B = rectDe(b), eq = (u, v) => Math.abs(u - v) < 0.011;
  for (const [xa, xb] of [[A[1], B[0]], [A[0], B[1]]]) if (eq(xa, xb)) { const lo = Math.max(A[2], B[2]), hi = Math.min(A[3], B[3]); if (hi - lo >= ancho + 0.49) { P.puertas.push([r1(xa), r1(pos === undefined ? (lo + hi) / 2 : pos), 'v', ancho]); return; } }
  for (const [za, zb] of [[A[3], B[2]], [A[2], B[3]]]) if (eq(za, zb)) { const lo = Math.max(A[0], B[0]), hi = Math.min(A[1], B[1]); if (hi - lo >= ancho + 0.49) { P.puertas.push([r1(pos === undefined ? (lo + hi) / 2 : pos), r1(za), 'h', ancho]); return; } }
  throw new Error(P.nombre + ': ' + a + ' y ' + b + ' no comparten un borde donde entre una puerta');
}
const gente = (cuartoN, rol, cantidad, frases) => P.gente.push({ cuarto: cuartoN, rol, cantidad, frases });
const botin = (cuartoN, nombre, monto) => P.botin.push({ cuarto: cuartoN, nombre, monto });
const PRIV_DEP = '¡EY! ¿QUÉ HACÉS EN MI DEPARTAMENTO?';
const FR_VEC = [['¡ESE ES MI DEPARTAMENTO!', '¡LLAMEN AL PORTERO!'], ['¡NO TENGO NADA, SOY JUBILADO!', '¡SOCORRO, VECINOS!'], ['¡LLEVATE LA TELE PERO NO ME HAGAS NADA!', '¡VOY A LLAMAR AL CONSORCIO!'], ['¡RECIÉN PAGUÉ LAS EXPENSAS, NO ME QUEDA UN MANGO!', '¡PORTERO! ¡PORTEROOO!']];
let nVec = 0;
/* un departamento de dos ambientes: estar con la cocina integrada, y atrás el dormitorio (del lado de la medianera) y el baño (del lado del pasillo) */
function dosAmbientes(letra, x0, x1, zf, pasillo, nivel) {
  const izq = Math.abs(rectDe(pasillo)[0] - x1) < 0.02, ze = zf - 5.6, zb = ze - 4.2, xm = izq ? x1 - 2.9 : x0 + 2.9, nv = nivel ? { nivel } : {};
  const E = 'DEPTO. ' + letra, Dn = 'DORMITORIO ' + letra, Bn = 'BAÑO ' + letra;
  cuarto('estar', E, [x0, x1, ze, zf], Object.assign({ privado: PRIV_DEP }, nv));
  cuarto('dormitorio', Dn, izq ? [x0, xm, zb, ze] : [xm, x1, zb, ze], Object.assign({ privado: '¡EY! ¡ESE ES MI DORMITORIO!' }, nv));
  cuarto('bano', Bn, izq ? [xm, x1, zb, ze] : [x0, xm, zb, ze], Object.assign({ piso: 'checker', privado: PRIV_DEP }, nv));
  puerta(pasillo, E, ze + 1.7, 1.5);
  puerta(E, Dn, izq ? x0 + 1.25 : x1 - 1.25, 1.4); puerta(E, Bn, izq ? x1 - 1.3 : x0 + 1.3, 1.3);
  gente(E, 'vecino', 1 + (nVec % 2), FR_VEC[nVec++ % FR_VEC.length]);
  botin(Dn, 'AHORROS DEL DEPTO. ' + letra, 500 + 100 * (nVec % 5));
  return zb;
}
const mono = (letra, r, pasillo, nivel, extra) => { const c = cuarto('depto', 'DEPTO. ' + letra, r, Object.assign(nivel ? { nivel } : {}, extra || {})); puerta(pasillo, c.nombre, r[2] + 1.9, 1.5); return c; };

/* ================= CASA DE BARRIO ================= */
plano('casa', 'CASA DE BARRIO CON COCHERA Y PATIO', 'Estar al frente, dormitorios sobre un paso con el baño enfrente, cocina-comedor al fondo que sale al patio, y pasillo lateral descubierto desde la cochera',
  { w: 7, d: 7.6, uso: 'living' }, () => {
  cuarto('garage', 'COCHERA', [3.5, 8.3, -3.8, 3.8], { piso: 'concreto', fondo: '+x' });
  cuarto('pasillo', 'PASO', [0.6, 2.8, -12.6, -3.8], { piso: 'terra' });
  cuarto('dormitorio', 'DORMITORIO PRINCIPAL', [-3.5, 0.6, -8.2, -3.8], { piso: 'terra', privado: '¡EY! ¡ESE ES MI DORMITORIO!' });
  cuarto('pieza', 'SEGUNDO DORMITORIO', [-3.5, 0.6, -12.6, -8.2], { piso: 'terra' });
  cuarto('bano', 'BAÑO', [2.8, 5.8, -7.0, -3.8], { piso: 'checker' });
  cuarto('lavadero', 'LAVADERO', [2.8, 5.8, -12.6, -7.0], { piso: 'checker' });
  cuarto('cocina', 'COCINA COMEDOR', [-3.5, 2.8, -17.4, -12.6], { piso: 'checker' });
  cuarto('patio', 'PATIO', [2.8, 8.3, -17.4, -12.6], { piso: 'pasto', abierto: true, fondo: '-z' });
  cuarto('pasillo', 'PASILLO LATERAL', [5.8, 8.3, -12.6, -3.8], { piso: 'concreto', abierto: true });
  puerta('SALON', 'COCHERA', 1.2, 1.5); puerta('SALON', 'PASO', 1.7, 1.6);
  puerta('PASO', 'DORMITORIO PRINCIPAL', -5.4); puerta('PASO', 'SEGUNDO DORMITORIO', -10.2);
  puerta('PASO', 'BAÑO', -5.6, 1.3); puerta('PASO', 'LAVADERO', -9.8, 1.4);
  puerta('PASO', 'COCINA COMEDOR', 1.7, 1.6); puerta('COCINA COMEDOR', 'PATIO', -13.7, 1.5);
  puerta('COCHERA', 'PASILLO LATERAL', 7.05, 1.5); puerta('PASILLO LATERAL', 'PATIO', 7.05, 1.5);
  gente('COCINA COMEDOR', 'vecino', 1, ['¡ESTABA HACIENDO MILANESAS!', '¡LA COMIDA SE ME QUEMA Y ENCIMA ESTO!']);
  botin('DORMITORIO PRINCIPAL', 'AHORROS DE LA FAMILIA', 1300);
});
plano('casa', 'CASA CHORIZO RECICLADA', 'Lote angosto y profundo: los cuartos van en fila contra una medianera y todos abren a la galería descubierta; al fondo, la parrilla',
  { w: 5.6, d: 5.6, uso: 'living' }, () => {
  cuarto('garage', 'COCHERA', [2.8, 7.2, -2.8, 2.8], { piso: 'concreto' });
  cuarto('patio', 'GALERÍA', [0.8, 7.2, -20.4, -2.8], { piso: 'terra', abierto: true, fondo: '+x' });
  cuarto('dormitorio', 'DORMITORIO PRINCIPAL', [-2.8, 0.8, -7.6, -2.8], { piso: 'terra', privado: '¡EY! ¡ESE ES MI DORMITORIO!' });
  cuarto('pieza', 'SEGUNDO DORMITORIO', [-2.8, 0.8, -12.4, -7.6], { piso: 'terra' });
  cuarto('bano', 'BAÑO', [-2.8, 0.8, -15.4, -12.4], { piso: 'checker' });
  cuarto('cocina', 'COCINA COMEDOR', [-2.8, 0.8, -20.4, -15.4], { piso: 'checker' });
  cuarto('terraza', 'FONDO CON PARRILLA', [-2.8, 7.2, -25.4, -20.4], { piso: 'pasto', abierto: true });
  puerta('SALON', 'COCHERA', 0.4, 1.5); puerta('SALON', 'GALERÍA', 1.8, 1.3); puerta('COCHERA', 'GALERÍA', 3.7, 1.2);
  puerta('GALERÍA', 'DORMITORIO PRINCIPAL', -4.6); puerta('GALERÍA', 'SEGUNDO DORMITORIO', -9.6);
  puerta('GALERÍA', 'BAÑO', -13.9, 1.3); puerta('GALERÍA', 'COCINA COMEDOR', -17.6, 1.6);
  puerta('GALERÍA', 'FONDO CON PARRILLA', 2.4, 1.8);
  gente('FONDO CON PARRILLA', 'vecino', 2, ['¡JUSTO CUANDO PRENDÍ EL FUEGO!', '¡EL ASADO NO SE TOCA!']);
  botin('DORMITORIO PRINCIPAL', 'AHORROS DE LA FAMILIA', 1100);
});
plano('casa', 'CASA DE DOS PLANTAS', 'Abajo lo social y el servicio (estar, cocina con patio, toilette, cochera); arriba, por la escalera, los dormitorios, el baño y una terraza',
  { w: 7, d: 7.2, uso: 'living' }, () => {
  cuarto('garage', 'COCHERA', [3.5, 7.9, -3.6, 3.6], { piso: 'concreto' });
  cuarto('cocina', 'COCINA', [-3.5, 1.0, -8.0, -3.6], { piso: 'checker', fondo: '-x' });
  cuarto('pasillo', 'PASO', [1.0, 4.4, -8.0, -3.6], { piso: 'terra' });
  cuarto('bano', 'TOILETTE', [4.4, 7.9, -8.0, -3.6], { piso: 'checker' });
  cuarto('patio', 'PATIO', [-3.5, 1.0, -14.0, -8.0], { piso: 'pasto', abierto: true, fondo: '-x' });
  cuarto('escalera', 'ESCALERA', [1.0, 4.4, -14.0, -8.0], { sube: '-z' });
  cuarto('pasillo', 'PASO DE ARRIBA', [1.0, 4.4, -23.0, -14.0], { piso: 'terra', nivel: 1 });
  cuarto('dormitorio', 'DORMITORIO PRINCIPAL', [-3.5, 1.0, -19.0, -14.0], { piso: 'terra', nivel: 1, privado: '¡EY! ¡ESE ES MI DORMITORIO!' });
  cuarto('bano', 'BAÑO', [-3.5, 1.0, -23.0, -19.0], { piso: 'checker', nivel: 1 });
  cuarto('pieza', 'SEGUNDO DORMITORIO', [4.4, 7.9, -18.6, -14.0], { piso: 'terra', nivel: 1 });
  cuarto('terraza', 'TERRAZA', [4.4, 7.9, -23.0, -18.6], { piso: 'terra', nivel: 1, abierto: true });
  puerta('SALON', 'COCHERA', 1.0, 1.5); puerta('SALON', 'COCINA', -1.5, 1.8); puerta('SALON', 'PASO', 2.3, 1.6);
  puerta('PASO', 'TOILETTE', -5.6, 1.3); puerta('COCINA', 'PATIO', -0.4, 1.5);
  puerta('PASO', 'ESCALERA', 2.7, 2.8); puerta('ESCALERA', 'PASO DE ARRIBA', 2.7, 2.8);
  puerta('PASO DE ARRIBA', 'DORMITORIO PRINCIPAL', -16.2); puerta('PASO DE ARRIBA', 'BAÑO', -21.2, 1.3);
  puerta('PASO DE ARRIBA', 'SEGUNDO DORMITORIO', -16.4); puerta('PASO DE ARRIBA', 'TERRAZA', -22.0, 1.4);
  botin('DORMITORIO PRINCIPAL', 'AHORROS DE LA FAMILIA', 1500);
});

/* ================= CASITA ================= */
plano('casita', 'CASITA CON ENTRADA DE AUTO', 'Estar-comedor al frente, cocina y baño espalda con espalda, dormitorio al fondo y un retiro lateral para el auto que lleva al patio',
  { w: 6.4, d: 5.6, uso: 'living' }, () => {
  cuarto('garage', 'ENTRADA DE AUTO', [3.2, 7.4, -9.8, 2.8], { piso: 'concreto', abierto: true, fondo: '+x' });
  cuarto('cocina', 'COCINA', [-3.2, 1.0, -6.8, -2.8], { piso: 'checker' });
  cuarto('pasillo', 'PASO', [1.0, 3.2, -9.8, -2.8]);
  cuarto('bano', 'BAÑO', [-3.2, 1.0, -9.8, -6.8], { piso: 'checker' });
  cuarto('dormitorio', 'DORMITORIO', [-3.2, 3.2, -14.4, -9.8], { privado: '¡EY! ¡ESE ES MI DORMITORIO!' });
  cuarto('patio', 'PATIO', [3.2, 7.4, -14.4, -9.8], { piso: 'pasto', abierto: true });
  puerta('SALON', 'ENTRADA DE AUTO', 0.6, 1.5); puerta('SALON', 'COCINA', -1.4, 1.7); puerta('SALON', 'PASO', 2.1, 1.5);
  puerta('PASO', 'BAÑO', -8.3, 1.3); puerta('PASO', 'DORMITORIO', 2.1, 1.4); puerta('PASO', 'ENTRADA DE AUTO', -6.6, 1.4);
  puerta('ENTRADA DE AUTO', 'PATIO', 5.6, 1.6);
  botin('DORMITORIO', 'CAJA DE LOS AHORROS', 800);
});
plano('casita', 'CASITA EN L', 'Dormitorio al costado del estar, y atrás un pasito que reparte a la cocina (con patio) y al baño',
  { w: 7.2, d: 5.4, uso: 'living' }, () => {
  cuarto('dormitorio', 'DORMITORIO', [-8.0, -3.6, -2.7, 2.7], { privado: '¡EY! ¡ESE ES MI DORMITORIO!' });
  cuarto('cocina', 'COCINA', [-3.6, 0.6, -7.0, -2.7], { piso: 'checker', fondo: '+x' });
  cuarto('pasillo', 'PASO', [0.6, 3.6, -5.0, -2.7]);
  cuarto('bano', 'BAÑO', [0.6, 3.6, -8.2, -5.0], { piso: 'checker' });
  cuarto('patio', 'PATIO', [-8.0, -3.6, -10.6, -2.7], { piso: 'pasto', abierto: true, fondo: '-x' });
  cuarto('lavadero', 'LAVADERO', [-3.6, 0.6, -10.6, -7.0], { piso: 'checker' });
  puerta('SALON', 'DORMITORIO', 0.9, 1.4); puerta('SALON', 'COCINA', -1.6, 1.7); puerta('SALON', 'PASO', 2.1, 1.5);
  puerta('PASO', 'BAÑO', 2.1, 1.3); puerta('COCINA', 'PATIO', -4.6, 1.5); puerta('PATIO', 'LAVADERO', -8.8, 1.4);
  botin('DORMITORIO', 'CAJA DE LOS AHORROS', 700);
});

/* ================= DEPARTAMENTO DE MONOBLOCK ================= */
plano('depto', 'TRES AMBIENTES CON BALCÓN', 'Estar con balcón, cocina con lavadero atrás, y un paso que reparte a los dos dormitorios y al baño',
  { w: 6, d: 5.4, uso: 'living' }, () => {
  cuarto('terraza', 'BALCÓN', [3.0, 6.4, -2.7, 2.7], { piso: 'terra', abierto: true });
  cuarto('cocina', 'COCINA', [-3.0, 0.3, -6.5, -2.7], { piso: 'checker' });
  cuarto('lavadero', 'LAVADERO', [-3.0, 0.3, -9.4, -6.5], { piso: 'checker' });
  cuarto('pasillo', 'PASO', [0.3, 2.5, -12.4, -2.7]);
  cuarto('bano', 'BAÑO', [-3.0, 0.3, -12.4, -9.4], { piso: 'checker' });
  cuarto('dormitorio', 'DORMITORIO PRINCIPAL', [2.5, 6.4, -7.4, -2.7], { privado: '¡EY! ¡ESE ES MI DORMITORIO!' });
  cuarto('pieza', 'SEGUNDO DORMITORIO', [2.5, 6.4, -12.4, -7.4]);
  puerta('SALON', 'BALCÓN', -1.6, 1.6); puerta('SALON', 'COCINA', -1.4, 1.6); puerta('SALON', 'PASO', 1.4, 1.5);
  puerta('PASO', 'LAVADERO', -7.9, 1.3); puerta('PASO', 'BAÑO', -10.9, 1.3);
  puerta('PASO', 'DORMITORIO PRINCIPAL', -4.6); puerta('PASO', 'SEGUNDO DORMITORIO', -9.6);
  botin('DORMITORIO PRINCIPAL', 'CAJA DE LOS AHORROS', 650);
});
plano('depto', 'DOS AMBIENTES CON VESTIDOR', 'Cocina al costado del estar, y un pasito de distribución con el baño a un lado y el dormitorio en suite con vestidor al fondo',
  { w: 5.6, d: 5.2, uso: 'living' }, () => {
  cuarto('cocina', 'COCINA', [-6.0, -2.8, -2.6, 2.6], { piso: 'checker' });
  cuarto('terraza', 'BALCÓN', [2.8, 6.0, -2.6, 2.6], { piso: 'terra', abierto: true });
  cuarto('pasillo', 'PASO', [-2.8, 2.8, -4.9, -2.6]);
  cuarto('bano', 'BAÑO', [-6.0, -2.8, -5.8, -2.6], { piso: 'checker' });
  cuarto('dormitorio', 'DORMITORIO', [-2.8, 2.8, -9.6, -4.9], { privado: '¡EY! ¡ESE ES MI DORMITORIO!' });
  cuarto('vestidor', 'VESTIDOR', [2.8, 6.0, -9.6, -4.9], { privado: '¡EY! ¡ESE ES MI VESTIDOR!' });
  puerta('SALON', 'COCINA', 0.8, 1.5); puerta('SALON', 'BALCÓN', -1.5, 1.6); puerta('SALON', 'PASO', 0, 1.6);
  puerta('PASO', 'BAÑO', -3.75, 1.3); puerta('PASO', 'DORMITORIO', -1.4, 1.4); puerta('DORMITORIO', 'VESTIDOR', -6.2, 1.3);
  botin('DORMITORIO', 'CAJA DE LOS AHORROS', 600);
});

/* ================= EDIFICIO DE DEPARTAMENTOS ================= */
const PALIER = { w: 8, d: 7, mostrador: 3.4 };
plano('edificio', 'EDIFICIO CON PATIO DE AIRE Y LUZ', 'Palier con portería y medidores; en planta baja un dos ambientes, cochera, administración y patio; por la escalera, un piso con cuatro departamentos y la terraza común',
  PALIER, () => {
  cuarto('porteria', 'PORTERÍA', [-8, -4, -3.5, 3.5], { privado: '¿QUÉ BUSCÁS EN LA PORTERÍA?' });
  cuarto('sala_de_maquinas', 'MEDIDORES Y BOMBAS', [4, 8, -3.5, 3.5], { piso: 'concreto' });
  cuarto('pasillo', 'PASILLO', [-1.5, 1.5, -17.5, -3.5], { piso: 'checker' });
  const zb = dosAmbientes('A', -8, -1.5, -3.5, 'PASILLO');
  cuarto('patio', 'PATIO DE AIRE Y LUZ', [-8, -1.5, -17.5, zb], { piso: 'concreto', abierto: true });
  cuarto('garage', 'COCHERA', [1.5, 8, -12.3, -3.5], { piso: 'concreto' });
  cuarto('expensas', 'ADMINISTRACIÓN', [1.5, 8, -17.5, -12.3]);
  cuarto('escalera', 'ESCALERA', [-1.5, 1.5, -23.5, -17.5], { sube: '-z' });
  cuarto('pasillo', 'PRIMER PISO', [-1.5, 1.5, -38.1, -23.5], { piso: 'checker', nivel: 1 });
  const zb1 = dosAmbientes('B', -8, -1.5, -23.5, 'PRIMER PISO', 1);
  mono('C', [-8, -1.5, -38.1, zb1], 'PRIMER PISO', 1);
  mono('D', [1.5, 8, -28.3, -23.5], 'PRIMER PISO', 1); mono('E', [1.5, 8, -33.1, -28.3], 'PRIMER PISO', 1);
  cuarto('terraza', 'TERRAZA COMÚN', [1.5, 8, -38.1, -33.1], { piso: 'terra', nivel: 1, abierto: true });
  puerta('SALON', 'PORTERÍA', 1.2, 1.4); puerta('SALON', 'MEDIDORES Y BOMBAS', -1.6, 1.4); puerta('SALON', 'PASILLO', 0, 2.0);
  puerta('PASILLO', 'PATIO DE AIRE Y LUZ', -15.6, 1.6); puerta('PASILLO', 'COCHERA', -6.2, 1.8); puerta('PASILLO', 'ADMINISTRACIÓN', -14.6, 1.5);
  puerta('PASILLO', 'ESCALERA', 0, 2.4); puerta('ESCALERA', 'PRIMER PISO', 0, 2.4); puerta('PRIMER PISO', 'TERRAZA COMÚN', -35.4, 1.6);
});
plano('edificio', 'EDIFICIO DE TRES PLANTAS', 'Planta baja de servicios (local, cochera, bauleras, administración) y dos pisos altos de departamentos, uno arriba del otro por la misma escalera',
  PALIER, () => {
  cuarto('local', 'LOCAL EN ALQUILER', [-8, -4, -3.5, 3.5], { privado: '¡EL LOCAL ESTÁ CERRADO!' });
  cuarto('porteria', 'PORTERÍA', [4, 8, -3.5, 3.5], { privado: '¿QUÉ BUSCÁS EN LA PORTERÍA?' });
  cuarto('pasillo', 'PASILLO', [-1.5, 1.5, -13.1, -3.5], { piso: 'checker' });
  cuarto('garage', 'COCHERA', [-8, -1.5, -13.1, -3.5], { piso: 'concreto' });
  cuarto('expensas', 'ADMINISTRACIÓN', [1.5, 8, -8.3, -3.5]);
  cuarto('sala_de_maquinas', 'SALA DE MÁQUINAS', [1.5, 8, -13.1, -8.3], { piso: 'concreto' });
  cuarto('escalera', 'ESCALERA', [-1.5, 1.5, -19.1, -13.1], { sube: '-z' });
  cuarto('pasillo', 'PRIMER PISO', [-1.5, 1.5, -28.9, -19.1], { piso: 'checker', nivel: 1 });
  mono('A', [-8, -1.5, -24.0, -19.1], 'PRIMER PISO', 1); mono('B', [-8, -1.5, -28.9, -24.0], 'PRIMER PISO', 1);
  dosAmbientes('C', 1.5, 8, -19.1, 'PRIMER PISO', 1);
  cuarto('escalera', 'ESCALERA AL SEGUNDO', [-1.5, 1.5, -34.9, -28.9], { sube: '-z', nivel: 1 });
  cuarto('pasillo', 'SEGUNDO PISO', [-1.5, 1.5, -44.7, -34.9], { piso: 'checker', nivel: 2 });
  dosAmbientes('D', -8, -1.5, -34.9, 'SEGUNDO PISO', 2);
  mono('E', [1.5, 8, -39.8, -34.9], 'SEGUNDO PISO', 2, { tomado: true });
  cuarto('terraza', 'TERRAZA', [1.5, 8, -44.7, -39.8], { piso: 'terra', nivel: 2, abierto: true });
  puerta('SALON', 'LOCAL EN ALQUILER', 1.2, 1.4); puerta('SALON', 'PORTERÍA', 1.2, 1.4); puerta('SALON', 'PASILLO', 0, 2.0);
  puerta('PASILLO', 'COCHERA', -6.4, 1.8); puerta('PASILLO', 'ADMINISTRACIÓN', -6.2, 1.5); puerta('PASILLO', 'SALA DE MÁQUINAS', -10.9, 1.5);
  puerta('PASILLO', 'ESCALERA', 0, 2.4); puerta('ESCALERA', 'PRIMER PISO', 0, 2.4);
  puerta('PRIMER PISO', 'ESCALERA AL SEGUNDO', 0, 2.4); puerta('ESCALERA AL SEGUNDO', 'SEGUNDO PISO', 0, 2.4);
  puerta('SEGUNDO PISO', 'TERRAZA', -42.2, 1.6);
  gente('DEPTO. E', 'guardia', 2, ['¡ACÁ NO ENTRA NADIE!', '¿QUIÉN TE MANDÓ? ¡HABLÁ!']);
  botin('DEPTO. E', 'BOLSO ESCONDIDO', 2800);
});
plano('edificio', 'PASAJE CON PATIO CENTRAL', 'Un zaguán lleva a un patio largo con macetas; a los costados, cuatro departamentos chicos, el lavadero y la administración; al fondo, la escalera a la terraza con parrilla',
  { w: 6, d: 7, mostrador: 2.6 }, () => {
  cuarto('local', 'LOCAL EN ALQUILER', [-9.5, -3, -3.5, 3.5], { privado: '¡EL LOCAL ESTÁ CERRADO!' });
  cuarto('garage', 'COCHERA', [3, 9.5, -3.5, 3.5], { piso: 'concreto' });
  cuarto('pasillo', 'PATIO CENTRAL', [-3, 3, -17.9, -3.5], { piso: 'terra', abierto: true });
  mono('A', [-9.5, -3, -8.3, -3.5], 'PATIO CENTRAL'); mono('B', [-9.5, -3, -13.1, -8.3], 'PATIO CENTRAL');
  cuarto('lavadero', 'LAVADERO', [-9.5, -3, -17.9, -13.1], { piso: 'checker' });
  mono('C', [3, 9.5, -8.3, -3.5], 'PATIO CENTRAL'); mono('D', [3, 9.5, -13.1, -8.3], 'PATIO CENTRAL');
  cuarto('expensas', 'ADMINISTRACIÓN', [3, 9.5, -17.9, -13.1]);
  cuarto('escalera', 'ESCALERA', [-1.6, 1.6, -23.9, -17.9], { sube: '-z' });
  cuarto('terraza', 'TERRAZA CON PARRILLA', [-6, 6, -31.9, -23.9], { piso: 'terra', nivel: 1, abierto: true });
  puerta('SALON', 'LOCAL EN ALQUILER', 1.2, 1.4); puerta('SALON', 'COCHERA', 1.2, 1.5); puerta('SALON', 'PATIO CENTRAL', 0, 2.2);
  puerta('PATIO CENTRAL', 'LAVADERO', -15.4, 1.5); puerta('PATIO CENTRAL', 'ADMINISTRACIÓN', -15.4, 1.5);
  puerta('PATIO CENTRAL', 'ESCALERA', 0, 2.6); puerta('ESCALERA', 'TERRAZA CON PARRILLA', 0, 2.6);
  gente('TERRAZA CON PARRILLA', 'vecino', 2, ['¡EL ASADO DEL CONSORCIO NO!', '¡LLAMEN AL ADMINISTRADOR!']);
});

/* ================= validación ================= */
const SALON_DEF = { casa: [12.2, 10.1], casita: [10.1, 8.8], depto: [10.1, 8.8], edificio: [13.5, 9.5] };
function validar(tipo, J) {
  const err = [], w = (J.salon && J.salon.w) || SALON_DEF[tipo][0], d = (J.salon && J.salon.d) || SALON_DEF[tipo][1];
  const R = [{ n: 'SALON', r: [-w / 2, w / 2, -d / 2, d / 2], niv: 0 }, ...J.cuartos.map(c => ({ n: c.nombre, r: c.rect, niv: c.nivel || 0, c }))];
  const nombres = new Set(); for (const q of R) { if (nombres.has(q.n)) err.push('nombre repetido: ' + q.n); nombres.add(q.n); }
  for (const q of R) { const [x0, x1, z0, z1] = q.r; if (!(x1 - x0 >= 2.1 && z1 - z0 >= 2.1)) err.push(q.n + ': muy chico (' + r1(x1 - x0) + ' × ' + r1(z1 - z0) + ')'); if (q.c && q.r[3] > d / 2 + 0.01) err.push(q.n + ': pasa la línea de la calle'); }
  for (let i = 0; i < R.length; i++) for (let j = i + 1; j < R.length; j++) { const a = R[i].r, b = R[j].r; if (Math.min(a[1], b[1]) - Math.max(a[0], b[0]) > 0.02 && Math.min(a[3], b[3]) - Math.max(a[2], b[2]) > 0.02) err.push('se pisan: ' + R[i].n + ' y ' + R[j].n); }
  const en = (x, z) => R.filter(q => x > q.r[0] && x < q.r[1] && z > q.r[2] && z < q.r[3]);
  const g = new Map(R.map(q => [q.n, []]));
  for (const [x, z, o, an] of J.puertas) {
    const A = en(o === 'h' ? x : x - 0.3, o === 'h' ? z - 0.3 : z), B = en(o === 'h' ? x : x + 0.3, o === 'h' ? z + 0.3 : z);
    if (A.length !== 1 || B.length !== 1) { err.push('puerta en (' + x + ', ' + z + ') no une dos cuartos'); continue; }
    const a = A[0], b = B[0];
    for (const q of [a, b]) { const [lo, hi] = o === 'h' ? [q.r[0], q.r[1]] : [q.r[2], q.r[3]], v = o === 'h' ? x : z; if (v - an / 2 < lo + 0.25 || v + an / 2 > hi - 0.25) err.push('puerta ' + a.n + ' / ' + b.n + ' muy cerca de la esquina de ' + q.n); }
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
const COLOR = { salon: '#f6e7c8', pasillo: '#e9e4da', escalera: '#d9c7a8', bano: '#cfe6ee', cocina: '#f3d9b0', lavadero: '#d8e8dc', dormitorio: '#e5d4ea', pieza: '#e5d4ea', vestidor: '#eadfee', garage: '#d6d6d6', patio: '#cfe5c2', terraza: '#dcecc8', depto: '#f2dcc4', estar: '#f2dcc4', expensas: '#e3dccb', porteria: '#e3dccb', local: '#eadfd0', sala_de_maquinas: '#d0d4da' };
function dibujar(tipo, J) {
  const w = J.salon.w, d = J.salon.d, S = 26, M = 34;
  const R = [{ n: (J.salon.uso === 'living' ? 'ESTAR COMEDOR' : 'PALIER'), r: [-w / 2, w / 2, -d / 2, d / 2], uso: 'salon', niv: 0 }, ...J.cuartos.map(c => ({ n: c.nombre, r: c.rect, uso: c.uso, niv: c.nivel || 0, ab: c.abierto, sube: c.sube }))];
  const x0 = Math.min(...R.map(q => q.r[0])), x1 = Math.max(...R.map(q => q.r[1])), z0 = Math.min(...R.map(q => q.r[2])), z1 = Math.max(...R.map(q => q.r[3]));
  const X = x => M + (x - x0) * S, Y = z => 78 + (z - z0) * S, W = (x1 - x0) * S + M * 2, H = (z1 - z0) * S + 78 + 64;
  let s = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" font-family="Helvetica, Arial, sans-serif"><rect width="${W}" height="${H}" fill="#fbfaf6"/>`;
  s += `<text x="${M}" y="30" font-size="17" font-weight="700" fill="#22202b">${J.nombre}</text><text x="${M}" y="50" font-size="11" fill="#5a5666">${tipo.toUpperCase()} · ${r1(x1 - x0)} × ${r1(z1 - z0)} m · ${R.length} ambientes</text>`;
  for (const q of R) {
    const [a, b, c, e] = q.r, pw = (b - a) * S, ph = (e - c) * S;
    s += `<rect x="${X(a)}" y="${Y(c)}" width="${pw}" height="${ph}" fill="${COLOR[q.uso] || '#eee'}"/>`;
    if (q.ab) for (let k = 8; k < pw + ph; k += 12) s += `<line x1="${X(a) + Math.max(0, k - ph)}" y1="${Y(c) + Math.min(ph, k)}" x2="${X(a) + Math.min(pw, k)}" y2="${Y(c) + Math.max(0, k - pw)}" stroke="#9cc48a" stroke-width="1" opacity="0.55"/>`;
    if (q.uso === 'escalera') for (let k = 1; k < 12; k++) s += `<line x1="${X(a)}" y1="${Y(c + (e - c) * k / 12)}" x2="${X(b)}" y2="${Y(c + (e - c) * k / 12)}" stroke="#8a7350" stroke-width="1"/>`;
    s += `<rect x="${X(a)}" y="${Y(c)}" width="${pw}" height="${ph}" fill="none" stroke="#22202b" stroke-width="${q.uso === 'salon' ? 4 : 3}"/>`;
    const palabras = q.n.split(' '), lineas = []; let l = '';
    for (const p of palabras) { if ((l + ' ' + p).trim().length * 6.2 > pw - 8 && l) { lineas.push(l); l = p; } else l = (l + ' ' + p).trim(); } lineas.push(l);
    lineas.forEach((t, k) => { s += `<text x="${X((a + b) / 2)}" y="${Y((c + e) / 2) + (k - (lineas.length - 1) / 2) * 12 - 2}" font-size="10" font-weight="700" text-anchor="middle" fill="#22202b">${t}</text>`; });
    s += `<text x="${X((a + b) / 2)}" y="${Y((c + e) / 2) + (lineas.length + 1) * 6 + 4}" font-size="8.5" text-anchor="middle" fill="#6a6676">${r1(b - a)} × ${r1(e - c)}${q.niv ? ' · piso ' + q.niv : ''}</text>`;
  }
  for (const [x, z, o, an] of J.puertas) s += o === 'h' ? `<rect x="${X(x - an / 2)}" y="${Y(z) - 3}" width="${an * S}" height="6" fill="#fbfaf6"/><line x1="${X(x - an / 2)}" y1="${Y(z)}" x2="${X(x + an / 2)}" y2="${Y(z)}" stroke="#c9483a" stroke-width="2"/>` : `<rect x="${X(x) - 3}" y="${Y(z - an / 2)}" width="6" height="${an * S}" fill="#fbfaf6"/><line x1="${X(x)}" y1="${Y(z - an / 2)}" x2="${X(x)}" y2="${Y(z + an / 2)}" stroke="#c9483a" stroke-width="2"/>`;
  s += `<rect x="${X(-0.9)}" y="${Y(d / 2) - 4}" width="${1.8 * S}" height="8" fill="#fbfaf6"/><line x1="${X(-0.9)}" y1="${Y(d / 2)}" x2="${X(0.9)}" y2="${Y(d / 2)}" stroke="#2f7a4a" stroke-width="4"/>`;
  s += `<text x="${X(0)}" y="${Y(d / 2) + 20}" font-size="11" font-weight="700" text-anchor="middle" fill="#2f7a4a">▲ ENTRADA · CALLE</text>`;
  s += `<text x="${M}" y="${H - 12}" font-size="9.5" fill="#6a6676">Rojo: puertas · Rayado verde: a cielo abierto · "piso 1/2": planta alta (el juego la dibuja al fondo, 3 m más arriba)</text></svg>`;
  return s;
}

let mal = 0, total = 0;
for (const tipo in PLANOS) for (const J of PLANOS[tipo]) { total++; const e = validar(tipo, J); if (e.length) { mal++; console.log('✗ ' + tipo + ' · ' + J.nombre + '\n   ' + e.join('\n   ')); } }
console.log(total + ' planos, ' + mal + ' con errores');
if (mal) process.exit(1);
fs.writeFileSync(path.join(__dirname, 'planos-arq.json'), JSON.stringify(PLANOS));
const k = process.argv.indexOf('--svg');
if (k > 0) { const dir = process.argv[k + 1]; fs.mkdirSync(dir, { recursive: true }); for (const tipo in PLANOS) PLANOS[tipo].forEach((J, n) => fs.writeFileSync(path.join(dir, tipo + '-' + (n + 1) + '.svg'), dibujar(tipo, J))); console.log('dibujos en ' + dir); }
