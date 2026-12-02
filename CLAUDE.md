# Calle Brava — memoria del proyecto

Juego 3D de calle en el navegador. Todo el juego vive en **un solo archivo: `index.html`**.

- Online: https://jedbweb-ai.github.io/calle-brava/ (GitHub Pages, rama `main`, carpeta raíz; se actualiza solo con cada push)
- Copia vieja en claude.ai: https://claude.ai/artifact/WxgbWgphkHETYPxrqa8x9j — quedó congelada; no actualizarla salvo que la persona lo pida.
- `.nojekyll` existe para que Pages sirva el HTML tal cual.
- **Calle Brava 2 — EN PAUSA desde el 2/12/2026** (la persona pidió dejarlo acá y volver a Calle Brava 1; retomarlo solo si lo pide). Último estado publicado: commit 5992352.
  Los cambios nuevos de Calle Brava 1 **no** se copian solos a CB2 (son archivos separados); si se retoma, ver qué traer del 1.
- **Calle Brava 2** (cooperativo de 2 en la misma compu, cámara compartida, control de Xbox): copia aparte en `calle-brava-2/index.html`,
  online en https://jedbweb-ai.github.io/calle-brava/calle-brava-2/. Todo lo nuevo del cooperativo va **solo ahí**; el `index.html` de la raíz (Calle Brava 1) no se toca salvo que la persona lo pida.
  Usa sus propias claves de `localStorage` (`calle-brava-2-settings`, `calle-brava-2-best`). Respaldo del juego original antes de empezar: rama `respaldo-calle-brava-1` (commit 01a11ce).
  Plan: 1) control de Xbox (Gamepad API) para un jugador, 2) jugador 2 con cámara compartida (punto medio, más alta y de arriba, se aleja según la distancia) y correa de ~80–100 m, a pie,
  3) jugador 2 de acompañante en tu auto disparando por la ventana, 4) su propio auto, locales, etc.
  **Hecho (pasos 1–3 en versión inicial)**, sección "de a dos" del `<script>` (antes de `frame()`): `coop`, `p2` (rig celeste, `p2.enAuto`, `p2.oculto`, `p2.gun`), `leerPad`/`padGlobal` (START o A en el menú arranca de a dos; START pausa),
  `updateP2` (stick izq. camina según la cámara, stick der. apunta, RT dispara, A piña, B patada, X recarga, Y sube/baja del auto del 1, LB/RB giran la cámara), `golpeP2`, `disparoP2`, `hurtP2` (desmayado vuelve a los 8 s al lado del 1),
  `subirP2`/`bajarP2` (si el 1 sube a un auto, el 2 se sube solo; si se aleja > 45 m manejando, se sube de nuevo), `camaraCoop` (punto medio, `back = 9 + d·0,62`, `alto = 10,5 + d·0,72`, mira un poco detrás del medio; manejando gira de a poco detrás del auto), correa `COOP_CORREA = 40`.
  Enemigos: `blancoDe(p)`/`blancoActual` en `updatePeds` y `shooterLogic` van contra el más cercano; balas enemigas, autos y explosiones también lastiman al 2. Carteles J1/J2 (`etiquetaCabeza`, tamaño fijo en pantalla), mira `#aim2`, panel `#p2hud`, flecha celeste en el minimapa.
  Si el 1 entra a un local, armería o avión, el 2 queda escondido y reaparece al salir. Jugando solo (`JUGAR`) todo sigue igual que en Calle Brava 1.
  Para probar sin control: en Playwright reemplazar `navigator.getGamepads` con un objeto falso (axes y buttons) desde `addInitScript`.
  **Locales de a dos:** cuando el 1 entra, el 2 entra con él (`entrarP2Sala`/`sacarP2Sala` desde `closeRoom`, `p2.dentro`, `updateP2Sala`, `roomHitP2`, `roomShootP2`); se esconden el techo y las lámparas y la cámara va de arriba (`camaraSalaCoop`, `coopCam.salaYaw`); correa adentro 9 m.
  Los de adentro van contra el más cercano (`blancoSala`, `roomFire(R, a, dist, TS)`); el cajero le paga a cualquiera de los dos y el 2 también junta bolsos y la caja (`cercaP2Sala`). Si el 2 estaba desmayado, espera afuera.
  **Auto propio del 2:** `manejarP2(c)` (Y al lado de un auto; si tiene chofer lo baja), `c.state = 'p2'`, controles en `p2.ci` (RT acelera, LT o B frena, stick izq. dobla, A dispara por la ventana, Y se baja). `esJug(c)` = auto de cualquiera de los dos (choques, daño, atropellos, búsqueda).
  El 1 no puede subirse al auto del 2. Si el 2 se aleja más de 75 m manejando, deja el auto y vuelve con el 1. Cámara: sigue al auto del 1, o al del 2 si el 1 va a pie; hasta 80 m de separación.
  **Policía de a dos:** `jugadoresCalle()`/`jugadorCercano(o)`: `copWitness` y `updatePolice` miran a los dos, `policeDrive` persigue al más cercano, `wanted.lx/lz` = el último que vieron. La búsqueda es compartida. El helicóptero sigue mirando solo al 1.
  **Tránsito (solo en CB2):** `spawnCar` usa también calles a 1–2 cuadras (no aparecen a menos de 42 m), tope de autos andando 14 en compu / 9 en celular (45 % en paseo y casitas), hasta 9 estacionados, uno nuevo cada 0,5–1,1 s; `setupCars` arranca con 10.
  Falta: control de Xbox para un solo jugador, que el 2 use la armería y los aviones.

## Reglas fijas

- Three.js **r128** desde cdnjs (`https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js`). No cambiar de versión.
- **No hay imágenes**: todas las texturas se pintan en `<canvas>` al cargar.
- Todo el texto del juego en **español rioplatense** (voseo: "tocá", "rajá", "apuntá").
- Nada de marcas, logos ni nombres de empresas reales (los bancos son "Banco de Barrio", "Banco del Sur", "Banco del Plata").
- Forma de trabajo pedida: probar en un navegador local antes de publicar y contar qué se probó y qué no.
- Publicar = commit + push a `main`; después confirmar el deploy con la API (`repos/jedbweb-ai/calle-brava/actions/runs`, "pages build and deployment": success), porque github.io no se puede abrir desde la nube.
- Crédito del autor: "Creado por Julián Domenech" con link a https://juliandomenech.com (pestaña nueva), al pie del menú de Pausa/Opciones (`.credit`). No sacarlo.

## Cómo probar localmente

En la nube cdnjs y github.io suelen estar bloqueados. Bajar three r128 con `npm pack three@0.128.0` y, en Playwright,
interceptar `**/three.min.js` con `route.fulfill({ path: .../package/build/three.min.js })`; abortar `fonts.googleapis.com`.
Para manejar el juego desde el test, hacer una **copia** del HTML que agregue antes del cierre `})();` algo como
`window.__g = { player, get state(){return state}, get room(){return room}, bizSpots, enterBiz, ... }`. No commitear esa copia.
El botón `#enter` rebota (animación): clickearlo con `{ force: true }`.

## Mapa del código (secciones del `<script>`, en orden)

ciudad/grilla (`P=48`, `HALF=10`, `districtOf`, `zoneOf`, `specialOf`, `BANKS`, `lotObs`, `clampWalk`, `solidAt`) →
renderer y texturas en canvas → edificios por zona (`buildCentro`, `buildTowers`, `buildSpecial`, `buildBank`…) → `makeBlock`/`updateBlocks`
(la ciudad se genera por cuadras alrededor del jugador) → armas → personajes (`makePerson`, `randomRig`) → jugador → peatones →
autos → efectos/sonido (`sfx`) → combate (`startAttack`, `resolveHit`, `poseAttack`) → HUD/minimapa/mapa grande → input →
armería → armas de fuego → picadas → bandas → policía (`addHeat`, `policeDrive`, `updatePolice`, `dispatches`) → helicóptero →
aeropuerto/aviones → **negocios y robos** (`BIZ`, `bizOf`, `buildRoom`, `enterBiz`/`leaveBiz`, `startHeist`, `updateRoom*`) →
**trabajos** (`JOB_INFO`, `jobSpot`, `updateJob`, ambulancia) → **llamadas** (`startPhone`, `updateMedics`, `policeCalled`) → pausa/opciones → estado de juego → `frame()`.

## Cómo está hecho hoy (decisiones ya tomadas)

- **Controles a pie (estilo GTA):** la cámara manda. Arrastrar gira `player.aim` (continuo); se camina hacia donde mira la cámara.
  ▲ a pie: mantener = caminar (toque corto = unos pasos, `input.fwd`), dos toques rápidos = caminar solo (`player.walking`), otro toque frena (`fwdPress`); en auto/avión ▲ sigue siendo toggle de acelerador. W igual en teclado.
  ▼ caminar atrás mientras se mantiene (en auto: freno/marcha atrás), ◀ ▶ de costado (6,3 m/s), doble toque gira 90° alineado a la calle.
  `player.h` es solo la dirección cardinal derivada (la usan spawns y lógica de calles). Mira `#aim` = punto a 14 m al frente; tiros y golpes van ahí.
  En auto/avión arrastrar es mirada libre (`camLook`) que vuelve sola (con arma de fuego tarda 2,5 s en volver).
- **Mouse en la compu** (después del bloque de arrastre, `DESKTOP`, `lockMouse`, `syncMouseLock`): solo si `(hover: hover) and (pointer: fine)`. Pointer lock: el mouse queda tomado al tocar JUGAR / SEGUIR JUGANDO / cualquier clic mientras se juega, y mover gira la cámara sin clic (`movementX · 0,0032`, se ignoran saltos > 250 px) × `settings.mouseSens` (barra "Sensibilidad del mouse" en Opciones, 0,3–3, solo en compu).
  Clic izquierdo = DISPARAR (sin arma de fuego: piña), derecho = patada, rueda = piña; en auto/avión solo dispara. Esc suelta el mouse y pausa; fuera de `active()` se suelta solo. Cartel `#lockHint` si se juega sin el mouse tomado. En celular no cambia nada.
- **Aviones en tierra** (`updateAir`): ▼ (o S / PATADA) frena y, ya parado, mete marcha atrás hasta 5 m/s (apaga el motor); quietos giran igual (pivote); en reversa la dirección se invierte.
  Choques: se revisan el centro y la trompa (`AIR[t].nose`) y solo se frena un movimiento que **mete** un punto en algo sólido (salir siempre se puede, así no se traban); a más de 2 m/s rebota un poco para atrás. El cartel dice "MARCHA ATRÁS".
- **Acompañantes en los autos** (`CAPACIDAD`: de a 4 comunes, viejos, taxis, jeeps y colectivos; de a 2 el resto, en moto va atrás): `sentarAcomp(c, rig)` / `c.acomp`; el tránsito sale con 0–3 acompañantes y los patrulleros a veces de a dos.
  `driverOut` baja también a todos (`bajarAcomp`, quedan en `p.acompanantes`): si es un robo de auto, la mitad se enoja y la otra huye; si es patrullero, son policías; si explota o choca la moto, se desmayan todos.
  **Autos de banda** (`spawnAutoBanda`, `c.banda`, color de la banda, 2–4 pandilleros; máx. 2 a la vez, cada 25–40 s): si ven rivales a pie (< 16 m) o a vos siendo enemigo (< 20 m), frenan y se bajan todos (`bajarBanda`) y arrancan los cruces de siempre.
- **Picadas** (sección "street races"): ya no aparecen al azar ni se pueden apagar. Si te quedás parado ~1 s con el auto, un auto bueno (`CORREDORES`) que viene atrás se te arrima a la izquierda (`state 'arrima'`) y te desafía con el diálogo; si no hay ninguno, cada 12–22 s aparece uno atrás (`maybeChallenge`, `retoT`).
  En la picada corre el mismo minijuego de "casi" que en los trabajos (`race.casi = casiNuevo('picada', auto)`); el extra se muestra en el resultado.
- **Emoticones:** `pop(…, 'talk')` agrega a veces " xD", " :P", " ;)", "-_-"… (`EMOTIS`).
- **Disparar desde el auto:** con pistola o metralleta, el botón DISPARAR y la mira siguen en el auto; el tiro sale por la ventana hacia `camYaw + camLook` (`shotDir`), el personaje gira en el asiento y saca el brazo. Los tiros propios no dañan el auto propio.
- **Armas de fuego** (`GUNS`: pistola, metralleta, `fusil` de asalto, `ruso`, `bazuca`, `granada`, `humo`; cada una con `dmg`, `spread`, `reload`, `rocket` o `throw`): `player.guns` guarda todas las que llevás, cada una con sus balas; `player.gun` es la de la mano. Botón chico `#bW` arriba de DISPARAR (muestra la siguiente, en ciclo) o tecla Q (`swapGun`/`otherGun`).
  Bazuca: `lanzarCohete` (38 m/s, explota al tocar algo). Granadas: `tirarGranada` (parábola, rebota, a los 2 s `explosion` o `soltarHumo`); sin ammo se van del inventario (`quitarArma`). Humo: nube de 9 m por 15 s (`humos`) que corta `losClear`.
  `explosion(x, z, R, by, skip)` es la explosión genérica (también la usa `explodeCar`); si no la causó el jugador usa `asustar` en vez de `alarm`. Armería: fusiles, bazuca + "Cohetes", granadas (se suman), "Caja de balas" solo para armas de balas. Si la de la mano se queda sin balas, cambia sola a la otra. Agarrar del piso un arma que no tenés la suma y la pone en la mano; una que ya tenés solo suma un cargador a esa arma. Las balas de la armería van al arma de la mano.
- **Plata inicial:** se arranca cada partida con $500 (`startGame`; `player.earned` arranca en 0) y con una **pistola cargada** (`equipGun('pistola')`).
- **Caminar:** velocidad a pie 4,6 → 6,2 m/s (sube con el tiempo de juego), de costado 6,8, para atrás 3,8; adentro de los locales 4,2.
- **Municipalidades** (reemplazan a las escuelas): especial `muni` en `SPECIALS` (edificio de columnas con escalinata, banderas) y la **Municipalidad central** `muniG` fija en `(0,-7)` con cúpula, frente a una **plaza grande** de dos cuadras `(0,-6)` y `(1,-6)` (`zoneOf`). Se roban como un local (`BIZ.muni` $1300–2200, `BIZ.muniG` $2800–4500, con guardias; adentro escritorios, bolsos de plata y un cartel de "TRANSPARENCIA"). Icono M en el mapa.
- **Minimapa:** no muestra a los civiles; solo policía (celeste) y pandilleros (color de la banda).
- **Flecha del jugador en los mapas** (`flechaJugador(g, x, y, k, anim)`): grande, rosa `#ff3d8b` con halo blanco y círculo que late (en el mapa grande el halo es fijo porque solo se redibuja al moverlo); ningún otro ícono usa ese color. Leyenda: "Flecha rosa: vos".
- **Mapa grande:** cuadrito "TU RELACIÓN CON LAS BANDAS" (actitud y puntos) y cada zona dice su actitud (ej. "ROJOS · AMIGOS").
- **Negocios robables:** kioscos, almacenes, farmacias, joyerías, casas de cambio (fachadas por `bizOf`, deterministas), minimercado de las nafta,
  supermercados y **3 bancos fijos**: chico `(-1,-1)` centro, mediano `(5,2)` paseo, grande `(6,-5)` microcentro.
  Interior = escena Three aparte (`room.scene`, `state === 'inside'`); el mundo de afuera se congela.
  **Interiores con varias habitaciones** (sección "interiores con varias habitaciones", antes de `buildRoom`): `planoDe(kind, W, D)` da los cuartos (el salón del mostrador es el 0, con la puerta a la calle en z = D/2) y las puertas `[x, z, 'h'|'v', ancho]`.
  **Tamaño de adentro (agrandado):** `buildRoom` multiplica `B.W`/`B.D` por `ESCALA_SALA = 1,35` (menos la comisaría, que tiene plano a medida); en `planoDe` el `Pp` interno pasa el pasillo a `ESC_PASILLO = 2` veces su ancho y los cuartos a `ESC_CUARTO = 1,6` de largo (`cx` y portón también se escalan); puertas más anchas (`PUERTA_P` 2,4 al pasillo, `PUERTA_C` hasta 1,6 a los cuartos, 1,7 la del personal, 2,2 los portones del fondo). Los números de abajo son los de antes de escalar.
  **Planos con pasillo largo** (`planoPasillo(W, D, { a, cx, izq, der, fondo, porton, piso })`, todo menos la comisaría): del salón (puerta del personal en la esquina derecha, al lado del hueco del mostrador) sale un pasillo; si `cx` queda en el borde derecho es un pasillo recto pegado a la pared con cuartos a la izquierda, si no es en L (tramo `pasillo` a lo ancho + tramo `pasillo2` hacia el fondo) con cuartos a los dos lados. Cada cuarto `[id, nombre, largo, extra]` guarda `lado`, `px`/`pz` (su puerta al pasillo); el último de cada lado se estira hasta el final del pasillo; `fondo` es un cuarto ancho al final (depósito del súper y del puerto, planta de la fábrica). La puerta trasera va al final del pasillo (`trasX`) o en el cuarto del fondo.
  Hoy: locales chicos = pasillo recto con oficina (caja chica), baño y depósito; súper = L con oficina, personal, baño, cámara de frío y depósito grande al fondo; banco chico = pasillo recto con gerencia, seguridad y bóveda; bancos grandes y municipalidades = L con gerencia/archivo/sala/seguridad/baño/bóveda o 3 oficinas (tesorería con caja) + baño + archivo + intendencia; hospital = 2 consultorios, administración, guardia y quirófano; iglesia = sacristía y despacho parroquial; hotel = 5 habitaciones + administración; oficinas = cubículos, gerencia, sala, baño; puerto/fábrica = oficina, baño, armas o vestuario/depósito y el cuarto grande al fondo.
  Los muebles van por tipo de cuarto en `amueblarCuartos` (contra la pared de afuera `X(k)`, lejos de la puerta). **Navegación por grilla** (`navGrilla` 0,4 m, `navCampo` = campo de distancias por destino, cacheado; `navPaso` lo usa en `roomStep` cuando el camino derecho está tapado), así nadie se traba detrás de cintas, bancos o escritorios. Si te metés en un cuarto privado y nadie te ve, el empleado más cercano va a fijarse (`a.vigila`).
  `armarPlano` arma pisos, paredes interiores (de los bordes de los cuartos, juntadas por línea y cortadas por puertas) y carteles sobre cada puerta; `amueblarPlano` pone muebles, gente (`R.extras`) y acciones (`R.acciones`, botón de contexto adentro).
  Moverse: `roomRoute` → `siguientePuerta` (BFS entre cuartos) + `rodearMostrador`; `cuartoActor` mantiene el cuarto de donde venía mientras cruza el marco; `roomStep` esquiva probando ángulos siempre del mismo lado.
  Paredes: `R.muros` frenan tiros y vista (`rayoMuros`, `muroEntre`); la cámara tampoco pasa por los dinteles (`R.dinteles`). NPC contra NPC adentro: `a.foe`, `roomFireA`, `roomKO(…, porVos=false)` no da plata ni cuenta.
  Hoy: todos los locales tienen **depósito** con caja chica ($500–900); bancos con **bóveda** (`ABRIR LA BÓVEDA`, $4000/8000/15000, dispara la alarma) y gerencia; municipalidades con pasillo, 3 oficinas con empleados (`oficinista`), intendencia con caja fuerte ($3000 / $7000) y archivo.
  **Comisaría** (`BIZ.comisaria`, `noRobo`; se entra por la puerta de cada comisaría, `s.spot`): recepción con mesa de entradas (trabajos turbios), oficinas, despacho del comisario con caja fuerte ($3500), calabozo con 3 celdas y presos (`ABRIR LAS CELDAS` → `abrirCeldas`, salen a pelear contra la policía y después se van),
  armería (`AGARRAR ARMAS`: fusil, metralleta, granadas y balas), vestuario (`PONERTE EL UNIFORME` → `ponerUniforme`/`player.disfraz`: si te buscan hasta nivel 2 te lo borra) y descanso. Pegar, tirar o robar algo → `comisariaHostil` (todos te tiran y quedás en nivel 3). Si entrás buscado, te reciben a los tiros.
  **Edificios nuevos para entrar** (`BIZ.hospital`, `iglesia`, `hotel`, `oficinas`; planos en `planoDe`, muebles del salón en `buildRoom` y de los cuartos en `amueblarNuevos`): hospital (sala de espera, guardia con camillas, quirófano con `AGARRAR REMEDIOS` = vida llena, administración con caja fuerte; lugar en `z0+19.2`),
  iglesia (nave con bancos, altar = mostrador con el cura, confesionario `CONFESARTE` = te limpia si buscado ≤ 1, sacristía con caja de limosnas; lugar en `z0+27.2`), hotel y oficinas como locales de fachada (`BIZ_POOL` de centro/torres/paseo: hotel con habitaciones y valijas `REVISAR LA VALIJA`, oficinas con cubículos, gerencia con caja fuerte y sala de reuniones). Extras con `frase` dicen algo propio al arrancar el asalto.
  **Charlas** (`CHARLA` por tipo, `updateCharla`): cada 5–8 s un cliente pide algo ("QUIERO UN CHICLE", "DAME UNA BIRRA") y el empleado contesta. **Zonas privadas**: detrás del mostrador o en cuartos de `PRIVADO` (o `cuarto.priv`) te avisan dos veces ("¿QUÉ HACÉS EN EL DEPÓSITO? ¡CHE!") y a la tercera llaman a la policía y los guardias se meten (en la comisaría se pone hostil; con uniforme no pasa nada).
  **Empleado que te sigue para atrás** (`seguirPrivado`, `R.seg`, `a.sigueJug`, `a.llamaT`; todo menos la comisaría, que sigue con sus avisos y se pone hostil): si te metés en una zona privada, el empleado más cercano te sigue ("¡EY! ¿A DÓNDE VAS?", a los 3,5 s "VOLVÉ PARA ADELANTE", a los 7 s "¡VOY A AVISAR A LA POLICÍA!") y a los 10 s agarra el celular (`phoneMat` en la mano) y llama: 3,5 s después salta la alarma y los guardias se meten. Si volvés antes: "BUENO... PORTATE BIEN, ¿EH?" y vuelve a lo suyo.
  Ojo con los muebles contra la pared de atrás del salón: la estantería de atrás del mostrador termina 0,5 m antes de la puerta del personal (con los pasillos agrandados la tapaba casi entera).
  **Coberturas**: `R.cober` = todo lo que está en `R.obs` y no es pared (mostradores, bancos, escritorios, estantes, `cajas`/`cobertura`); `tapadoPor` frena un tiro si el blanco está a ≤ 1,1 m de la cosa y el que tira está a más de 1,4 m (NPC → vos siempre, vos → NPC 65 %).
  **Policía que espera** (`decidirEspera`, `puestoEspera`, estado `espera`): de los que entran (el primero y los refuerzos), algunos (50 % / 40 %, máx. 2, siempre quedan ≥ 2 que se mandan) se apuestan agachados al costado de la próxima puerta de tu camino a la salida, del lado de afuera (o al lado de la puerta de la calle si estás en el salón), y dicen "¡TE TENEMOS RODEADO!". Saltan a tirar ("¡AHORA!") si pasás a < 4,5 m, si te ven a < 9 m, si les pegás o a los 30 s.
  **Refuerzos** (`updateRefuerzos`): con la policía adentro, cada 6–10 s entran 1–2 más (por adelante o por la puerta de atrás si está abierta; desde nivel 4 a veces militares) hasta 2 + nivel vivos y un tope total; van cuarto por cuarto con `roomRoute`.
  **Puertas traseras** (`TRASERAS`: nafta, súper, bancos, municipalidades, hospital, iglesia): `puertaTraseraLote` pone la puerta de chapa en la pared de atrás y un bizSpot `trasera` con el mismo id (cerrado compartido), `abierta` al 50 %; si está cerrada: `FORZAR LA PUERTA DE ATRÁS` (`forzarTrasera`; 40 % salta la alarma al rato). Adentro `armarTrasera` (`R.puertaT`, `R.spotT`): `SALIR POR ATRÁS` / `ABRIR LA PUERTA DE ATRÁS`; `leaveBiz(true)` te deja atrás y, si la policía estaba adentro, no te esperan en esa puerta. Entrando por atrás el empleado te dice "¿Y VOS POR DÓNDE ENTRASTE?".
  **Fachadas de locales**: en centro/torres/paseo `buildStorefront(…, banda)` tapa la planta baja pintada del lote con revoque, pilastras y cornisa (ancho calculado del lote según `alley`), así el local no se pisa con los negocios pintados del edificio.
  **Puerto e industria:** `buildPortYard`/`buildIndustrial` devuelven un lugar para entrar (`yardBiz` en `makeBlock`). En el puerto, los patios con galpón (45 %) tienen "DEPÓSITO FISCAL" (`BIZ.galpon`, pasillo libre de contenedores hasta la puerta): playón con pallets y autoelevador, depósito con plata escondida y un **auto especial** (superauto, deportivo, moto deportiva, jeep o descapotable) que te llevás con `LLEVARTE EL …` (`llevarseAuto`: sale afuera, blindado con 2,5× de vida), cuarto de armas (`AGARRAR ARMAS`: fusil, ruso, bazuca + 2 cohetes, granadas; con guardia) y oficina del jefe con caja fuerte $6000.
  En la zona industrial, las fábricas que no son "DEPÓSITO" ni "LOGÍSTICA" (`BIZ.fabrica`, puerta "OFICINA" en el frente): recepción de pedidos, planta con dos cintas y máquinas (cobertura) y operarios con casco, oficina del dueño con caja fuerte $4500 y depósito con caja de repuestos. Piso nuevo `concreto` en `roomFloorMat`.
  Plan para seguir: más edificios para entrar (súper con depósito grande, más pisos en hoteles/oficinas), que los NPCs se cubran solos en los tiroteos.
  **Botín (subido mucho):** kiosco $1600–2300 (12 s de pago), almacén/nafta $1800–2600 (13 s), farmacia $2000–2900 (14 s), súper $3000–4300 (16 s), joyería $3800–5200 y cambio $4200–6000 (18 s),
  municipalidad $5000–7500 (20 s) y la central $9000–13000 (24 s), bancos $5000–7000 / $8500–12000 / $16000–23000 (18/22/28 s). `BIZ[k].pay` = segundos que tarda en soltar todo mientras estés cerca del cajero.
  Pegar o APUNTAR arranca el asalto; cajeros pagan mientras estés cerca; clientes se tiran, huyen (pueden llamar a la policía) o pelean; guardias disparan.
  Alarma según `BIZ[kind].alarm` → llegan policías adentro; al salir: búsqueda, o sospecha + patrullero despachado al local. Local robado cerrado 150 s.
- **Callejones** (`alleyOf`, `lotRects`): la cara de cada edificio que mira al callejón usa `alleyWallMat(h, ancho, v)` (vía `conCallejon(mats, L, alley, h)`, índices de la caja 0 +x, 1 −x, 4 +z, 5 −z) en centro, paseo y microcentro: pared gris gastada, planta baja de piedra, pocas ventanas chicas (algunas con reja), balconcitos de hierro con macetas, escaleras de incendio en zigzag, caños, aires, ropa colgada, puerta de servicio de chapa y algún garabato. Sin negocios ni balcones de calle.
- **Predios caminables** (iglesia, hospital, escuela, bancos, nafta, súper, zona industrial y patios del puerto): solo bloquea lo que tiene volumen (`lotObs`).
  Industrial y puerto se arman al azar, así que sus obstáculos (galpones, contenedores, tanques, chimeneas, cercas) se guardan en `yardObs` al construir la cuadra.
- **Trabajos (taxi y ambulancia)**, sección `jobs` (`JOB_INFO`, `offerJob`, `updateJob`, `drawJob`): al subir a un taxi o ambulancia se ofrece un turno (diálogo `#jobDlg`).
  Cada llamada: punto en una vereda (`jobSpot`), luz amarilla (`beam`, compartida con las picadas) y flecha en `#raceNav`; frenar a menos de 8 m sube al pasajero/herido.
  Taxi: destino al azar 140–330 m, tarifa 25 + 0,22/m, propina 30 % si llegás rápido y sin chocar (`jobBump`). Ambulancia: herido tirado + alguien pidiendo ayuda, tiempo límite, siempre al hospital más cercano (`nearestHospital`), 70 + 0,35/m.
  Bajarse del vehículo termina el turno. **Minijuego** (`casiCasi`): con pasajero arriba y a más de 7 m/s, pasar a 0–1,7 m de gente, autos, postes/árboles (`streetProps`) o árboles de la sierra sin tocarlos paga (4 + 3·combo) × `bonoPoli()`, combo que se corta a los 5 s o al chocar; el pasajero opina (`FRASES_CASI`, `FRASES_CHOQUE`, `FRASES_POLI`, `pasajeroDice`), y si pisás a alguien: "¡UY, SE DESMAYÓ!… NO, LO MATASTE".
  **Bonus por persecución:** el viaje se paga × (1 + 0,6 × nivel de búsqueda) (`bonoPoli`). Ambulancia = tipo de auto `ambulancia` (estacionada bajo el techito de cada hospital por `parkAmbulances`, y alguna en el tránsito). Las picadas no aparecen durante un turno.
  Hospitales: 3 por sorteo al este + 2 fijos al oeste (`HOSPITALS`: barrio `(-5,-3)` y centro `(-2,-5)`).
- **Armas de fuego en el piso:** `spawnPickup` tira 14 % pistolas y 6 % metralletas; los **policías desmayados siempre sueltan algo**: pistola (55 %) o una caja de balas de pistola (`'balas'`, `cajaBalas`; suma un cargador si tenés pistola, si no queda en el piso); bandas y patoteros sueltan la pistola el 40 %.
  Si no tenés arma de fuego, la agarrás con el cargador lleno; si ya tenés, solo suma un cargador a la reserva (tope 5 cargadores; si está llena, queda en el piso).
- **Daño de autos** (sección antes de "guns"): `c.hp`/`c.maxHp` (`carMaxHp`, subido un 30 %: motos 46, común 130, camioneta/ambulancia 154, patrullero 139, colectivo 197). Daño por tiros (pistola 12, metralleta 7, enemigos 4, helicóptero 6),
  choques entre autos (`(fuerza-3)·3`, repartido por peso), paredes (`(fuerza-5)·2`) y postes (6). Bajo 50 % humo gris, bajo 25 % negro; en 0 `explodeCar`:
  radio 6,5 m, desmaya gente, lastima al jugador (2–3 corazones), voltea árboles/faroles, empuja y daña autos cercanos (explosiones en cadena), queda carcasa negra en llamas que no se puede usar.
  Si lo causó el jugador, suma búsqueda. Manejando, el cartel de arriba muestra "DAÑO x %".
- **Llamadas por celular** (sección "phone calls"): un NPC que llama se queda quieto con la mano en la oreja (`p.phone`, celular en `armR`) y dice la frase en globo.
  Ambulancia: si hay un desmayado hace más de 4 s cerca del jugador, el 60 % de las veces alguien llama; llega una ambulancia (`state 'medic'`, para en el carril del lado del herido),
  bajan dos enfermeros (`medicRig`, `p.medic`), se arrodillan y hacen RCP 4,5 s: 60 % se levanta ("¡ME SALVARON!"), 40 % no ("UY... ESTE ESTÁ MUERTO", `p.muerto`). Después van caminando al siguiente desmayado a menos de 45 m de la ambulancia ("¡HAY OTRO MÁS!"), uno por uno hasta que no quede nadie; al final se llevan a todos los que no se salvaron (`E.muertos`). Una ambulancia a la vez, pausa de 20–35 s entre ambulancias.
  Policía: en `alarm()`, el 30 % de los testigos que huirían llaman (máx. una llamada cada 12 s); al cortar suman 2,5 de sospecha y a los 5–9 s pasa un patrullero (`spawnPatrolCarTowards`) que te reconoce si te ve.
- **Bandas** (sección "bandas"): `GANGS` rojo, azul, amarillo; cada una con `zonas` (grande r 75 + chica r 40, centradas en esquinas; grafitis y tachos en esas esquinas), `rep` (−100..100, arranca en 0; `actitud`: ≤ −25 enemigo, ≥ 25 amigo) y `aggro`.
  Bajar a uno (solo si lo hizo el jugador, `knockOut(…, award)`) le resta 12 con esa banda y suma 3 con las otras (`repBanda`). Enemigos: te tiran apenas te ven en su zona. Amigos: sus miembros pelean contra las otras bandas que te atacan.
  Miembros por zona (`spawnGangster(k, Z)`, 7 en la grande, 4 en la chica), **rondas** de 2–3 por la ciudad (`spawnRonda`, `p.ronda`; cada uno con su carril de vereda a 1 m, si no caminan encimados), y **cruces** entre bandas (`buscarEncuentro`, `peleaB`, `updatePeleaB`): insultos (`INSULTOS`), 60 % tiros (si no se van); un testigo llama (`'polbandas'`), los policías a pie cercanos se meten y llega un patrullero (`patrulleroHacia`). Nada de eso te suma búsqueda.
  **Policía en las peleas de bandas:** el testigo llama y a los 5–8 s llega un patrullero (`E.pc`, lista `E.pcs`); los policías van contra los pandilleros, nunca contra vos. Con la policía metida, cada 11–17 s (`E.refT`) llega otro patrullero (hasta 3 + uno por auto de banda) y a veces (50 %) un auto de la banda que va perdiendo (`autoBandaHacia`, `E.autosB`, máx. 2) que se baja a pelear. La pelea dura hasta 110 s si vino la policía.
  **Balas perdidas de NPCs** (`b.npc`): si no le pegan a nadie, rompen autos o pegan en la pared y nunca se cuentan como tuyas (antes caían en la lógica de tus tiros: autos que explotaban te sumaban búsqueda, desmayados y bronca de las bandas).
  Jefe de cada banda (`spawnJefe`, rombo amarillo, también en el minimapa) en la zona grande: "HABLAR CON …" ofrece misión. Reputación en la Pausa (`#repBox`, `dibujarRep`).
- **Misiones** (`mision`, `generarMision`, `ofrecerMision` → `#misDlg`, `updateMision`, `objetivoMision`/`drawMision` con la flecha y la luz, `ctxMision` para acciones a pie, `completarMision`/`fallarMision`):
  de banda: `matar` (5 de una o 5 + 5 de dos bandas, cuenta en `contarBaja`), `robar` (robá un local y volvé al jefe), `entrega` (paquete con emboscada `emboscada`), `buscar` (el primo te sigue a pie `p.sigue` o sube al auto). Suman +20 con esa banda.
  **Trabajos turbios de la policía** (sin búsqueda): mesa de entradas al lado de cada comisaría (`mesaComisaria`, te dan un patrullero `c.prestado`) o subirte a un patrullero estacionado. Tipos: `matar` 5 + 5, `plantar` (dejá el paquete y alejate 90 m mientras te tiran), `bomba` (ponela, alejate, un pandillero se sube y explota), `persecucion` (un auto `c.fugitivo` sale rajando) y `arresto` (se entrega, pelea o se escapa en auto; desmayado paga 80 %). Mientras dure, `addHeat` no cuenta salvo contra policías.
- **Incidentes entre NPCs** (`incidentes`, `incidenteNPC`, `updateIncidentes`): si un auto de NPC atropella a alguien, frena, el chofer baja (`p.culpable`; 35 % pistola, 35 % arma de mano) y se excusa; los testigos gritan, uno llama a la policía (`'polnpc'`, no te suma búsqueda) y la ambulancia viene siempre (`vic.incidente`).
  Llega un patrullero (`state 'respond'`, `respondDrive`), bajan dos policías: 45 % se entrega (manos arriba `p.manos`, se lo llevan) y si no pelea (`p.foe` + `foeLogic`; tiros de NPC `npcShootAt`/`b.npc` que pegan a cualquiera). Si gana el NPC, se va en su auto.
  Algunos patoteros andan con pistola (`p.pistol`, `darPistola`) y te tiran si se enojan.
- **Policía:** solo persigue si un policía te ve (o sospecha que se borra sola). Si te bajás del auto cerca de un patrullero, el chofer tarda 1,4–2,8 s en bajarse (`c.bajarT`, `c.reaccion` en `policeDrive`). Patrulleros: 10,5 + 1,2 × nivel, aceleración 8.
  **5 niveles** (`setWantedLevel`, calor hasta 30: 2/6/11/17/24). Autos por nivel: 1→1, 2→2, 3→3, 4→3 + 2 militares, 5→4 + 3 militares (`spawnPoliceCar(military)`).
  **Policía militar** (nivel 4+): jeep verde oliva con balizas (`c.military`, 240 de vida), bajan de a tres (`makeSoldier`, `soldierRig`, fusil, `p.military`, hp 9), disparan siempre y en ráfaga; sueltan fusil 35 %.
  Patrullas a pie: cada 24–40 s, máx. 2; desde nivel 3 cada 8–12 s, máx. 3; nivel 5 máx. 5. Si no te ven van al último lugar donde te vieron (`wanted.lx/lz`, `policeGoal`).
  Nadie dispara sin línea de vista (`losClear`), y el **humo** la corta. **Helicóptero** solo en nivel 5 y **apagado por defecto** (`settings.heli = false`; migración `settings.v5` lo apagó una vez para todos).
- **Sonido de la ciudad (de a poco):** el motor propio va bajito (≈ 0,03–0,05) y con el pasabajos tope en 620 Hz, para que a mucha velocidad no chille; motores continuos (`updateMotores`, llamado en cada cuadro; 5 voces `vozMotor`: sierra + cuadrada + ruido grave por un pasabajos, con paneo).
  Voz 0 = tu auto (sube de tono con la velocidad y "cambia de marcha" cada 7 m/s, más fuerte con el acelerador); voces 1–4 = los 4 autos con chofer más cercanos (< 45 m), volumen por distancia, cada auto conserva su voz.
  Tono por tipo en `MOTOR` (motos agudas, colectivo/camioneta graves, deportivos con más brío). Se callan en pausa, menú, locales y armería, y con el sonido apagado. Próximos: ambiente, bocinas, gente, sirenas lejanas, pájaros en la sierra…
- **Difusión:** se hizo una imagen promocional para historia de Instagram con ChatGPT (estilo póster de mundo abierto) a partir de capturas verticales sin HUD; para capturas nuevas, ocultar `#hud,#controls,#hint,#zone,#aim,#raceNav,#heist,#enter,.pop` y usar 540×960 con deviceScaleFactor 2.
- Opciones guardadas en `localStorage['calle-brava-settings']`; récord en `localStorage['calle-brava-best']`.

## La ciudad hoy (agrandada de a poco sobre la cuadrícula de 48 m)

- **Bordes:** al oeste, pasando la calle `XW = -13P`, playa y mar; al este, pasando `XE = 13P`, rambla de cemento con murito y mar; al sur la costa de siempre;
  al norte, pasando `ZN = -13P`, la **sierra**. `fuera(x, z, m)` dice si un punto pasó la última calle (spawns, giros de los autos, arena).
  `enArena` frena los autos solo en las playas. `planTurn` no deja doblar hacia afuera de la ciudad.
- **Villa Obrera** (`obrero`, i −13..−10, j −6..1): monoblocks (`buildMonoblocks`, `monoMat`) y canchitas caminables (`cancha` en `specialOf`/`buildSpecial`/`lotObs`).
- **La sierra** (`sierra`, z < ZN − HALF, hasta `SHORE_N = -1010`; se achicó y se rehízo): sección "la sierra" del código.
  Relieve = `hgtBase` (loma + `CERROS`) + planitos (`PLANOS_S`: `PUEBLO`, `MIRADOR_S`, `CAMPING`) + hoya del `LAGO` + cauce del `ARROYO` (`baseS`);
  `armarRelieveSierra` lo precalcula en una grilla de 2 m (`SIERRA_H`, `hgtGrid`) y **las rutas lo aplanan** (banquina + talud). `hgt()` usa la grilla en la sierra.
  Rutas en `RUTAS_S` (control → `curvaS`, puntos cada 3 m, alturas suavizadas en `alturasRutas`, búsqueda con `rutaCerca`):
  `lazo` (circuito asfaltado: sale de la calle x = 0, cruza el pueblo, sube el Cerro Alto, vuelve por la costa norte con puente sobre el arroyo, baja por el bosque y entra por x = −8P),
  `mirador` (desvío al mirador), `sendero` y `camping` (tierra, angostos). Barandas automáticas donde hay barranco y carteles de curva.
  Zonas: Pueblo del Valle (casitas `casitaS`, plaza con capilla, **almacén robable** `almacen@77,-77`, surtidor, vecinos `spawnAldeanos` y autos estacionados),
  el lago (muelle y botes), el bosque cerrado al oeste (`bosqueF`, árboles cada ~5,4 m: el auto apenas pasa), camping con cabañas y carpas, Cerro Alto pelado con piedras y antenas.
  Obstáculos en `OBS_S` (grilla de 16 m: círculos, cajas y segmentos) → `empujarSierra` (desde `clampWalk`) y `solidoSierra` (desde `solidAt`).
  Árboles y piedras en mallas combinadas por zona de 64 m (`mallasCombinadas`), suelo en parches de 128 m; `updateSierraChunks` muestra solo lo cercano. Lo estático se fusiona por material (`fusionarGrupo`).
  Mapas: `SMAPA` (dibujo de la sierra a 4 m/px) + `dibujarSierraEn`. Nombres de zona: pueblo, lago, mirador, camping, bosque, cerro.
  **Picadas en la sierra:** si te desafían en la sierra, se corre por el lazo hasta una salida a la ciudad (`rutaPicadaSierra`, `setupRaceSierra`).
  **Pueblo del Valle (agrandado):** tres calles de asfalto (`lazo` en z −730, `puebloN` −778, `puebloS` −682) y dos de tierra (`tierra1` x 100, `tierra2` x 180); plaza con capilla, plaza con glorieta,
  **banco mediano robable** (`bancoM@78,-78`, `buildBank` girado), dos almacenes (`almacen@77,-77`, `almacen@79,-77`), surtidor. Casas `casitaS(…, tipo)`: 0 una planta, 1 dos plantas, 2 con galería, 3 moderna techo plano, 4 en L; filas por calle (`fila`) y por camino de tierra (`columna`), sin pisar calles (`sobreRuta`) ni lo reservado.
  **Camping** (r 44): 5 cabañas, 8 carpas, 2 fogones con troncos, mesas, baño químico, tendedero, camioneta; campistas con mochila (`grupoCharla(…, 'campista', true)`: 30 % armados, con pistola o bate).
  **Carteles:** `cartelS` (tablero con texto de los dos lados y postes hasta el piso en cada punta) y `cartelRuta` (al costado de una ruta). Barandas y carteles de curva no se ponen sobre otra ruta (`otraRuta`).
  Ojo: `zoneOf` nunca devuelve 'plaza' en la sierra (antes armaba árboles y faroles de plaza encima de la ruta).
- **Autopista del Sur elevada** (`AU`, `auElev`, `deckAt`, `nivelEntidad`, `armarAutopistaSur`): por el medio de la fila j = 3 (zona `bajoau`, estacionamientos debajo),
  a 5 m, con bajadas en las dos costas y en el cruce a nivel con la calle x = 0. Autos y jugador tienen `nivel`/`y`; arriba circulan autos `state 'au'` (`spawnAutoAU`).
  Ojo: todo choque con cosas de la calle (postes/árboles `streetProps`, postes que caen en `propImpact`, peatones, minijuego de casi) tiene que ignorar a los autos con `nivel` (si no, hay choques fantasma arriba).
  **Subidas y bajadas a mitad de camino** (`AU_RAMPAS`, `hRampaAU`, `anchoRampaAU`, `rampaAUEn`, `armarRampasAU`): carriles de 6 m pegados a cada lado del tablero, con una bajada y una subida por mano en dos cruces:
  `x = HWX` (enlace con la autopista de abajo) y `x = -8P` (no en `-6P`: ahí están las paredes de los Azules). Cada una: `low` en el suelo junto a la calle, sube 5 m en 30 m (`high`) y 25 m de carril de incorporación (`end`, se angosta los últimos 12 m).
  `nivelEntidad` maneja `o.rampa` (parte que sube, con muro contra el tablero). Ojo: adentro del tablero se queda arriba aunque la altura sea < 1,2 (partes bajas de las entradas del centro y las costas; si no, se baja y se sube en el mismo cuadro y nadie puede subir).
  **Tiros arriba de la autopista:** si disparás con `player.nivel`, la bala y el cohete guardan su altura (`b.ya`, `k.ya`), pasan por encima de la gente de abajo y solo le pegan a autos del mismo piso (y los tiros de abajo no les pegan a los autos de arriba). La superficie de las rampas laterales se dibuja de los dos lados (en las del norte los triángulos quedaban al revés y no se veían).
  Los aviones apoyan sobre la autopista y sus rampas (`pisoAU` en `updateAir`) si están a su altura o más arriba; por abajo pasan. donde ya está a la altura del tablero, la baranda del tablero se abre. Carteles SUBIDA/SALIDA. No se ponen árboles, faroles, armerías ni autos de decorado en la entrada o debajo (`cercaRampaAU`).
  Los carteles de la autopista de abajo (`gantry`) no van en j = 3 (atravesaban la elevada).
- **Aeropuerto** (agrandado otra vez: `AP` z de `-7P + HALF + 3` —pegado a la autopista norte `HWZ = -7P`, no se puede subir más— hasta `3P`; `districtOf` i −9..−6, j −7..2; pista en `RWX = -400`, terminal con mangas, torre, dos hangares).
  Aviones (`AIR`, constructores en `AVIONES`): avioneta, jet, helicóptero y nuevos **avión de línea** (`linea`, 2 en las mangas), **avión de carga** (`carga`, 4 hélices en `a.props`, frente al hangar de carga) y **biplano acrobático** (`biplano`, muy ágil). `AIR[t].alto` = altura de cámara, `salida` = dónde te deja al bajarte. Piezas fijas fusionadas con `fusionarGrupo`.
  `armarAeropuertoNuevo`: luces de pista, hangar "CARGAS" con plataforma, tanques de combustible, radar que gira (`spinners`), escalera, camión de combustible y carritos de valijas (obstáculos en `AP_OBS`).
  **Parque de saltos** (`PARQUE`, `RAMPAS` con perfil `[distancia, altura]`, `hRampa(x, z)`, zona "PARQUE DE SALTOS", rampas naranjas en el mapa grande): salto chico + bajada, mesa, lomitas, **megarrampa** con pozo de 21 m (hay que llegar a fondo arrancando del otro lado de la pista) y dos de vuelta; tribuna y cartel al este.
  `hRampa` se suma a la altura de autos (`alt` en `updateCars`), peatones, aviones y `yDe`. Saltos: `saltoAuto(c, piso, dt)` (`c.aire`, `c.yv`, `c.vy`, gravedad 16).
  La velocidad para arriba sale de la **pendiente de la rampa justo debajo del auto** en la dirección en que va (no del promedio de las ruedas, que se redondea en la punta); en la punta conserva el envión un instante; tope `0,32·velocidad + 0,5`.
  **Despega siempre que el piso baje más rápido que su caída natural** (`yv + vy·dt − g·dt²/2 > piso`, con `vy > 0,5`); antes dependía de cuánto bajaba el piso en un cuadro y a veces se quedaba pegado a la bajada.
  Los saltos no tienen partes planas arriba. En el aire la trompa baja de a poco (`c.cab`, entre −0,16 y 0,22). Al aterrizar, golpe > 16 daña; si es tu auto y volaste > 0,5 s paga `aireT·35` ($ doble en MEGASALTO > 1,3 s). `player.ySalto` levanta la cámara.
  **Minimapa del aeropuerto:** las cuadras del aeropuerto no se dibujan como manzanas; se pinta aparte el playón, la pista con sus rayas, las calles de rodaje, edificios (`AP_OBS`), el parque de saltos y las rampas.
- **Tránsito y gente (más vivo):** `spawnCar` usa también calles a 1–2 cuadras (no aparecen a menos de 42 m); hasta 10 autos andando en compu / 7 en celular (45 % en paseo y casitas), hasta 6 estacionados, uno cada 0,8–1,6 s; `setupCars` arranca con 6. Peatones: hasta 16 (26 en el paseo), aparecen más seguido.
- **Puerto** más ancho (`PORT` hasta 12P, 4 grúas, 3 buques).

## Intento de mapa nuevo "San Aurelio" (descartado)

Se intentó reemplazar la ciudad por un atlas externo (isla con barrios girados, diagonales y autopistas con tréboles). Quedó en la rama
`mapa-nuevo` (código, conversor `herramientas/convertir_mapa.py` y visor) y se publicó un rato, pero se volvió atrás: la ciudad quedaba vacía
(cuadras del atlas de ~45 m con calles al ancho del juego dejan lotes chicos o triangulares y mucho asfalto) y las sendas peatonales
de esquinas muy juntas se pisaban. **Plan acordado:** agrandar esta ciudad de a poco, sobre la misma cuadrícula de 48 m, una cosa por vez y probando.
De esa rama se pueden reusar ideas (relieve con sierra y lago, autopistas elevadas con `nivel`, nombres de barrio en el cartel, mapa grande pintado en canvas, recorridos de policía por calle), no el mapa.

## Pendiente / ideas acordadas para más adelante

- [ ] **Helicóptero divertido:** hoy solo se lo pierde metiéndose en callejones. Pensar formas de escapar o pelearlo (esconderse bajo techos/túneles, derribarlo, que se vaya tras un tiempo, etc.).
- [ ] **Dificultad de la policía:** seguir afinando con juego real (ya se bajó la velocidad de patrulleros).
- [ ] Sierra: probar en celular real el rendimiento del bosque denso (con gráficos por software rinde ~la mitad que la sierra vieja). Ideas: tránsito por el lazo, que el helicóptero no te vea bajo el bosque.
- [ ] Opcional: abrir los jardines de barrio residencial y casitas (hoy cerrados por ligustrinas/cercas).
- [ ] Ideas para trabajos: más tipos (policía, bomberos, delivery), racha de viajes con bonus, que los heridos aparezcan después de peleas reales.
- [ ] Idea: que la estación de servicio repare el auto (hoy el daño solo se "cura" cambiando de vehículo).
- [ ] No probado aún: refuerzos y coberturas jugando de verdad (solo en pruebas automáticas), arrastre táctil en celular real, metralleta dentro de los locales, rendimiento en celulares de gama baja (súper y banco grande tienen muchos objetos), entrar con auto a los predios abiertos.
