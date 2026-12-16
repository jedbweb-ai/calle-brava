# Prompt para pedirle planos a ChatGPT

Copiá todo lo que está debajo de la línea y pegalo en ChatGPT. Lo que devuelva (los bloques JSON), pegáselo a Claude.

---

Sos arquitecto y diseñador de niveles. Necesito PLANOS DE INTERIORES para un videojuego 3D de mundo abierto ambientado en una ciudad argentina (estilo low-poly). Otro programa va a leer tus planos y construir los lugares, así que el formato tiene que ser EXACTO.

## Cómo funciona el motor (respetalo sí o sí)

1. Todo es rectangular y alineado a los ejes. Unidades en metros, con un decimal como máximo.
2. Ejes: X es izquierda (−) / derecha (+). Z es fondo (−) / frente (+). La calle está del lado +Z.
3. Cada lugar tiene un SALÓN de entrada de tamaño fijo, centrado en (0, 0): ocupa X de −ANCHO/2 a +ANCHO/2 y Z de −FONDO/2 a +FONDO/2. La puerta de calle está en (0, +FONDO/2). El salón NO lo listás: ya existe.
4. Los demás cuartos van detrás del salón (Z menor que −FONDO/2) o a sus costados. Nunca delante.
5. Cada cuarto es un rectángulo `rect: [x0, x1, z0, z1]` con x0 < x1 y z0 < z1. Los cuartos NO se pueden superponer, y los vecinos tienen que compartir el borde exacto (mismo número).
6. Las puertas van sobre un borde compartido por dos cuartos (o por un cuarto y el salón): `[x, z, eje, ancho]`.
   - eje "h": la pared corre a lo largo de X y la puerta se cruza caminando en Z. `z` = el borde compartido, `x` = centro de la puerta.
   - eje "v": la pared corre a lo largo de Z y la puerta se cruza caminando en X. `x` = el borde compartido, `z` = centro de la puerta.
   - Ancho entre 1.2 y 2.4. El centro de la puerta tiene que estar a 0.9 m o más de las esquinas del cuarto.
7. Los cuartos con muebles (todo menos pasillos y escaleras) tienen que tener su puerta en una pared lateral (eje "v"), dando a un pasillo. O sea: pasillos que corren a lo largo de Z y cuartos a izquierda y derecha. Los muebles se ponen contra la pared opuesta a la puerta.
8. Medidas: pasillos de 3 a 4.5 m de ancho. Cuartos de 3.5 a 8 m por lado. Todos los cuartos tienen que ser alcanzables desde el salón.
9. PISOS Y ESCALERAS (importante): el motor es 2D por dentro. La planta alta NO va encima de la planta baja: va MÁS AL FONDO o AL COSTADO, y el juego la dibuja 3 m más arriba. Reglas:
   - `nivel: 0` = planta baja (por defecto), `nivel: 1` = primer piso, `nivel: 2` = segundo piso.
   - Ningún rectángulo de un nivel puede superponerse en planta con otro de otro nivel.
   - Una escalera es un cuarto con `uso: "escalera"`, de 3 a 4 m de ancho y 6 m de largo, con `sube`: "-z", "+z", "-x" o "+x" (hacia dónde sube). Su `nivel` es el de abajo.
   - La escalera se conecta con una puerta ancha (3 a 3.4) en cada punta: la de abajo a un pasillo del nivel de abajo y la de arriba a un pasillo del nivel de arriba. Esas dos puertas van en los extremos del eje por el que sube.
   - A un nivel superior solo se llega por escaleras.
10. Textos en español rioplatense, EN MAYÚSCULAS, con humor de barrio. Nada de marcas ni nombres de empresas reales.

## Usos de cuarto que ya existen (usá estos cuando sirvan)

pasillo, escalera, bano, dormitorio (cama, placard y caja con ahorros), pieza (pieza de los chicos), cocina, deposito, oficina, estudio, juegos (sala de juegos con pool), depto (un departamento completo de un vecino), expensas (administración del consorcio con caja), lavadero, terraza, hab (habitación de hotel), gerencia, sala (sala de reuniones), archivo, seguridad (monitores y guardia), admin, vestuario, armeria.

Podés inventar usos nuevos (por ejemplo: living, comedor, garage, patio, quincho, calabozo, sala_interrogatorios, oficina_comisario, mesa_de_entradas, sum, sala_de_maquinas, portería). Si inventás uno, agregá en ese cuarto un campo `muebles` con la lista de lo que lleva y dónde (ej. "mesa de pool al centro; barra contra la pared del fondo").

## Formato de salida

Un bloque JSON por plano, exactamente así:

```json
{
  "tipo": "edificio",
  "nombre": "Edificio con patio y planta alta",
  "idea": "Una frase que cuente qué tiene de especial",
  "cuartos": [
    { "uso": "pasillo", "nombre": "PASILLO", "rect": [-2, 2, -16.7, -4.7], "piso": "checker" },
    { "uso": "depto", "nombre": "DEPTO. A", "rect": [-6.7, -2, -10.7, -4.7] },
    { "uso": "escalera", "nombre": "ESCALERA", "rect": [-2, 2, -22.7, -16.7], "sube": "-z" },
    { "uso": "pasillo", "nombre": "PRIMER PISO", "rect": [-2, 2, -34.7, -22.7], "nivel": 1 },
    { "uso": "quincho", "nombre": "QUINCHO", "rect": [2, 6.7, -28.7, -22.7], "nivel": 1, "muebles": "parrilla contra la pared del fondo; mesa larga al centro con 6 sillas" }
  ],
  "puertas": [ [0, -4.7, "h", 2.4], [-2, -7.7, "v", 1.5], [0, -16.7, "h", 3.4], [0, -22.7, "h", 3.4], [2, -25.7, "v", 1.5] ],
  "gente": [ { "cuarto": "DEPTO. A", "rol": "vecino", "cantidad": 2, "frases": ["¡LLAMEN AL PORTERO!", "¡ESE ES MI DEPARTAMENTO!"] } ],
  "botin": [ { "cuarto": "QUINCHO", "nombre": "CAJA DEL ASADO", "monto": 600 } ]
}
```

Campos opcionales por cuarto: `piso` ("vinyl", "checker", "terra", "marble" o "concreto"), `nivel`, `privado` (frase que te dicen si entrás sin permiso), `muebles`.
Roles de `gente`: vecino, empleado, guardia, cliente, policia, preso.
Después de cada JSON, dibujá el plano en ASCII (un croquis simple) para que yo lo pueda revisar a ojo.

## Tamaño del salón de cada tipo (ANCHO × FONDO, en metros)

| tipo | qué es | ANCHO | FONDO |
|---|---|---|---|
| casa | casa de familia de barrio | 12.2 | 10.1 |
| casita | casita chica | 10.1 | 8.8 |
| depto | departamento en un monoblock | 10.1 | 8.8 |
| edificio | edificio de departamentos (el salón es el palier con el portero) | 13.5 | 9.5 |
| comisaria | comisaría (el salón es la recepción con la mesa de entradas) | 14 | 9 |
| mansion | mansión (el salón es el living-comedor grande) | 20.3 | 14.9 |
| hotel | hotel (el salón es el lobby) | 16.2 | 12.2 |

## Qué necesito

- casa: 4 planos distintos (uno con planta alta).
- casita: 3 planos.
- depto (monoblock): 3 planos. Uno tiene que ser la entrada a un monoblock con escalera y varios departamentos chicos por piso.
- edificio: 4 planos, por lo menos 3 con escalera y uno con dos pisos altos (nivel 1 y 2). Variá: con patio interno, con terraza, con cochera, con local al fondo, con sala de máquinas, con un departamento tomado, etc.
- comisaria: 3 planos (recepción, oficinas, despacho del comisario con caja fuerte, calabozo con celdas, armería, vestuario, sala de descanso; uno con planta alta).
- mansion: 3 planos, todos con escalera (dormitorio principal con caja fuerte arriba).
- hotel: 2 planos con habitaciones en planta alta.

Que no se parezcan entre sí: cambiá la forma del recorrido (pasillo recto, en L, en U, con patio en el medio), la cantidad de cuartos y dónde está lo valioso.

## Antes de entregar, revisá cada plano

- [ ] Ningún rectángulo se superpone con otro (de ningún nivel) ni con el salón.
- [ ] Cada puerta está sobre un borde que comparten exactamente dos cuartos, y lejos de las esquinas.
- [ ] Todos los cuartos se alcanzan desde el salón.
- [ ] Los cuartos con muebles tienen su puerta en una pared lateral (eje "v").
- [ ] Cada escalera tiene sus dos puertas y une un pasillo de abajo con uno de arriba.
- [ ] Los números de los bordes compartidos coinciden exactamente.
