# Piezas de los personajes de Calle Brava (versión nueva) hechas con Blender: `python3 nuevo/blender/personas.py`
# Escribe nuevo/personas.js (window.PERSONA). El juego conserva el mismo esqueleto de siempre (cuerpo, cabeza, dos brazos,
# dos piernas, cada uno gira desde su hombro o cadera) y solo cambia las cajas por estas piezas; antebrazo y pierna de abajo
# van aparte para que el codo y la rodilla se doblen solos.
# Medidas en metros, ejes del juego (y arriba, el personaje mira a -z). Cada pieza está en las coordenadas de su grupo:
# torso, cuello, pollera y cinto en las del cuerpo; cabeza y pelo en las de la cabeza (su base está en y = 0);
# brazo desde el hombro, antebrazo desde el codo, muslo desde la cadera, pierna desde la rodilla.
import bpy, bmesh, math, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import modelos as M
from modelos import objeto, caja, unir, suavizar, exportar, soldar, activo

M.MAT += ['remera', 'remeraF', 'piel', 'cara', 'pantalon', 'zapato', 'pelo', 'cinto', 'color']
SALIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'personas.js')
CODO, RODILLA = -0.31, -0.43

def tubo(mat, secs, seg=14, e=2.5, tapas=(True, True)):
    """secs = [(y, rx, rz, cz, cx)] de abajo hacia arriba (cz, cx opcionales); cada corte es una elipse algo cuadrada (e).
    mat = nombre o función (ángulo del medio de la cara, y del medio) -> nombre"""
    V, C, Mt = [], [], []
    n = len(secs)
    for s in secs:
        y, rx, rz = s[0], s[1], s[2]; cz = s[3] if len(s) > 3 else 0; cx = s[4] if len(s) > 4 else 0
        for k in range(seg):
            a = (k + 0.5) / seg * math.tau; c, sn = math.cos(a), math.sin(a)
            V.append((cx + rx * math.copysign(abs(c) ** (2 / e), c), y, cz + rz * math.copysign(abs(sn) ** (2 / e), sn)))
    for i in range(n - 1):
        for k in range(seg):
            k2 = (k + 1) % seg
            C.append((i * seg + k, i * seg + k2, (i + 1) * seg + k2, (i + 1) * seg + k))
            Mt.append(mat((k + 1) / seg * math.tau, (secs[i][0] + secs[i + 1][0]) / 2) if callable(mat) else mat)
    m0 = mat(0, secs[0][0]) if callable(mat) else mat; m1 = mat(0, secs[-1][0]) if callable(mat) else mat
    if tapas[0]: C.append(tuple(range(seg))); Mt.append(m0)
    if tapas[1]: C.append(tuple((n - 1) * seg + k for k in range(seg))); Mt.append(m1)
    ob = objeto('tubo', V, C, Mt)
    soldar(ob, 0.00001)
    return ob

def listo(ob, grados=50):
    suavizar(ob, grados)
    out, tris = exportar(ob)
    return out, tris

def torso(fem):
    f = lambda a, y: 'remeraF' if abs(math.sin(a)) > 0.62 and 0.97 < y < 1.56 else 'remera'
    if fem: secs = [(0.93, .2, .12), (0.95, .262, .15), (1.02, .258, .15), (1.12, .222, .132), (1.22, .236, .14), (1.36, .262, .166, -.012), (1.46, .272, .158, -.006), (1.54, .27, .14), (1.585, .232, .122), (1.605, .13, .09)]
    else: secs = [(0.93, .2, .12), (0.95, .262, .152), (1.05, .258, .152), (1.16, .252, .15), (1.3, .272, .16), (1.44, .284, .164, -.004), (1.54, .282, .146), (1.585, .24, .124), (1.605, .13, .09)]
    return listo(tubo(f, secs, 16, 3.0))

def cabeza():
    cara = lambda a, y: 'cara' if math.sin(a) < -0.42 and 0.04 < y < 0.44 else 'piel'
    secs = [(0.03, .1, .11), (0.05, .15, .155), (0.1, .182, .188), (0.17, .196, .198), (0.3, .2, .2), (0.38, .197, .197), (0.425, .178, .178), (0.447, .12, .12)]
    p = [tubo(cara, secs, 20, 3.1)]
    for sx in (-1, 1): p.append(caja('piel', .035, .09, .06, sx * .203, .23, .01, bis=.014))      # orejas
    p.append(caja('piel', .036, .07, .04, 0, .215, -.203, rx=-.25, bis=.014))                      # nariz
    return listo(unir(p, 'cabeza'), 60)

def pelo(lado, atras, frente=0.4, extra=None):
    """casquete de pelo: baja hasta `frente` adelante, `lado` a los costados y `atras` en la nuca"""
    ys = [-0.24, -0.12, 0.0, 0.06, 0.12, 0.2, 0.3, 0.38, 0.435, 0.468, 0.482]
    def r(y):
        if y < 0.1: return .205, .2
        if y < 0.385: return .215, .214
        return {0.435: (.2, .2), 0.468: (.155, .155), 0.482: (.07, .07)}[y]
    secs = [(y, r(y)[0], r(y)[1], 0.012 if y < 0.42 else 0.006) for y in ys]
    ob = tubo('pelo', secs, 20, 3.1, (False, True))
    bm = bmesh.new(); bm.from_mesh(ob.data)
    def fuera(f):
        c = f.calc_center_median(); x, y, z = c.x, c.z, -c.y          # a ejes del juego
        a = math.atan2(z - 0.01, x); s = math.sin(a)
        bajo = frente if s < -0.5 else atras if s > 0.45 else lado
        return y < bajo
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if fuera(f)], context='FACES')
    bm.to_mesh(ob.data); bm.free()
    m = ob.modifiers.new('grosor', 'SOLIDIFY'); m.thickness = 0.03; m.offset = -1
    activo(ob); bpy.ops.object.modifier_apply(modifier=m.name)
    p = [ob] + (extra() if extra else [])
    return listo(unir(p, 'pelo'), 55)

def brazo():      # del hombro al codo; arriba 'remera' (la manga corta), abajo 'remeraF' (el resto de la manga: remera o piel)
    f = lambda a, y: 'remera' if y > -0.13 else 'remeraF'
    return listo(tubo(f, [(CODO - .04, .045, .05), (CODO - .02, .07, .076), (CODO + .03, .078, .084), (-.13, .084, .09), (-.02, .088, .094), (.03, .08, .085), (.055, .05, .055)], 12, 2.4))

def antebrazo():  # desde el codo (y = 0) hasta la muñeca
    return listo(tubo('remeraF', [(-.3, .04, .045), (-.285, .058, .064), (-.15, .07, .076), (-.02, .077, .083), (.03, .07, .076), (.045, .045, .05)], 12, 2.4))

def mano():       # en las coordenadas del antebrazo: centro en y = -0.35 (queda donde estaba la mano de cajas)
    p = [tubo('piel', [(-.44, .03, .045), (-.425, .042, .066), (-.37, .046, .074), (-.3, .044, .068), (-.275, .036, .05)], 10, 2.6)]
    p.append(caja('piel', .03, .075, .034, 0, -.35, -.078, rx=.35, bis=.012))   # pulgar, hacia adelante
    return listo(unir(p, 'mano'), 60)

def muslo():      # de la cadera a la rodilla
    return listo(tubo('pantalon', [(RODILLA - .05, .06, .065), (RODILLA - .025, .09, .1), (RODILLA + .04, .098, .108), (-.2, .106, .116), (-.04, .11, .12), (.02, .1, .11), (.045, .06, .07)], 12, 2.6))

def pierna():     # desde la rodilla (y = 0) hasta el tobillo
    return listo(tubo('pantalon', [(-.43, .06, .068), (-.41, .08, .09), (-.25, .09, .104, .008), (-.1, .096, .11, .006), (-.02, .098, .108), (.035, .09, .1), (.05, .06, .065)], 12, 2.6))

def pie():        # zapatilla, en las coordenadas de la pierna de abajo: suela en y = -0.51
    V, C = [], []
    # cortes a lo largo (z): (z, medio ancho, alto, redondeo)
    cortes = [(-.235, .05, .035), (-.215, .088, .07), (-.14, .104, .088), (-.04, .106, .11), (.04, .1, .135), (.095, .092, .135), (.118, .06, .09)]
    seg = 10
    for z, w, h in cortes:
        for k in range(seg):
            a = math.pi * k / (seg - 1)        # medio arco de un costado al otro, por arriba
            V.append((-w * math.cos(a) * (abs(math.cos(a)) ** -0.25 if abs(math.cos(a)) > 1e-6 else 0), -.51 + h * math.sin(a) ** 0.6, z))
    n = len(cortes)
    for i in range(n - 1):
        for k in range(seg - 1): C.append((i * seg + k, (i + 1) * seg + k, (i + 1) * seg + k + 1, i * seg + k + 1))
        C.append((i * seg, i * seg + seg - 1, (i + 1) * seg + seg - 1, (i + 1) * seg))        # suela
    C.append(tuple(range(seg))); C.append(tuple((n - 1) * seg + k for k in range(seg)))
    ob = objeto('pie', V, C, ['zapato'] * len(C)); soldar(ob, 0.00001)
    return listo(ob, 50)

def pollera():
    return listo(tubo('pantalon', [(0.56, .315, .205), (0.58, .31, .2), (0.8, .29, .178), (0.97, .268, .156), (1.0, .262, .152)], 16, 2.8, (False, False)), 60)

def cinto():
    return listo(tubo('cinto', [(0.918, .262, .153), (0.925, .268, .158), (0.985, .268, .158), (0.992, .262, .153)], 16, 3.0, (False, False)), 30)

def cuello():
    return listo(tubo('piel', [(1.57, .085, .085), (1.7, .08, .082)], 12, 2.2, (False, False)))

# ---------- accesorios (gorra, bandana y anteojos en las coordenadas de la cabeza; mochila y bolso en las del cuerpo) ----------
def gorra():
    p = [tubo('color', [(0.40, .25, .25, .008), (0.47, .25, .25, .008), (0.525, .228, .228, .008), (0.56, .165, .165, .008), (0.575, .06, .06, .008)], 18, 3.0),
         tubo('color', [(0.432, .19, .14, -.3), (0.44, .2, .15, -.3), (0.455, .2, .15, -.3), (0.462, .19, .14, -.3)], 14, 2.6),      # visera
         tubo('color', [(0.575, .03, .03, .008), (0.59, .025, .025, .008)], 8, 2)]                                                    # botón
    return listo(unir(p, 'gorra'), 50)

def bandana():
    p = [tubo('color', [(0.345, .245, .245, .008), (0.355, .252, .252, .008), (0.445, .252, .252, .008), (0.455, .245, .245, .008)], 18, 3.0, (False, False)),
         caja('color', .12, .16, .07, 0, .36, .285, rx=.15, bis=.025), caja('color', .05, .2, .03, .05, .27, .3, rz=.3, bis=.012), caja('color', .05, .18, .03, -.04, .28, .3, rz=-.25, bis=.012)]
    return listo(unir(p, 'bandana'), 50)

def anteojos():
    p = [caja('cinto', .15, .085, .02, sx * .09, .27, -.213, bis=.008) for sx in (-1, 1)]
    p.append(caja('cinto', .05, .02, .015, 0, .285, -.213))
    for sx in (-1, 1): p.append(caja('cinto', .012, .018, .21, sx * .207, .285, -.11))
    return listo(unir(p, 'anteojos'), 40)

def capucha():
    return listo(caja('remera', .46, .21, .21, 0, .05, .2, rx=.2, bis=.08), 60)

def mochila():
    p = [caja('color', .4, .48, .19, 0, 1.3, .265, bis=.055), caja('color', .28, .2, .07, 0, 1.2, .375, bis=.025), caja('cinto', .3, .02, .03, 0, 1.47, .365)]
    for sx in (-1, 1):
        p += [caja('cinto', .05, .44, .014, sx * .17, 1.36, -.172, rx=-.03), caja('cinto', .05, .014, .36, sx * .17, 1.607, 0), caja('cinto', .05, .2, .014, sx * .19, 1.08, -.08, rx=1.0)]
    return listo(unir(p, 'mochila'), 50)

def bolso():
    p = [caja('color', .12, .3, .34, -.36, .98, 0, bis=.04), caja('color', .13, .1, .3, -.36, 1.1, 0, bis=.03), caja('color', .035, .62, .035, -.3, 1.36, 0, rz=-.06, bis=.01)]
    return listo(unir(p, 'bolso'), 50)

if __name__ == '__main__':
    M.limpiar()
    cola = lambda: [tubo('pelo', [(-.02, .03, .03, .3), (.02, .055, .055, .29), (.2, .062, .062, .25), (.3, .05, .05, .225), (.34, .03, .03, .21)], 10, 2.2)]
    rodete = lambda: [tubo('pelo', [(.47, .06, .06, .12), (.5, .105, .105, .12), (.58, .115, .115, .12), (.65, .1, .1, .12), (.68, .05, .05, .12)], 12, 2.2)]
    piezas = dict(torso=torso(False), torsoF=torso(True), cuello=cuello(), cabeza=cabeza(),
                  pelo_short=pelo(.3, .17), pelo_bob=pelo(.16, .05), pelo_long=pelo(.05, -.15), pelo_pony=pelo(.3, .17, extra=cola), pelo_bun=pelo(.3, .17, extra=rodete),
                  brazo=brazo(), antebrazo=antebrazo(), mano=mano(), muslo=muslo(), pierna=pierna(), pie=pie(), pollera=pollera(), cinto=cinto(),
                  gorra=gorra(), bandana=bandana(), anteojos=anteojos(), capucha=capucha(), mochila=mochila(), bolso=bolso())
    total = 0
    for k, (out, tris) in piezas.items(): print(k, tris); total += tris
    sal = {k: v[0] for k, v in piezas.items()}; sal['codo'] = CODO; sal['rodilla'] = RODILLA
    with open(SALIDA, 'w') as f:
        f.write('/* Piezas de los personajes hechas con Blender (nuevo/blender/personas.py). No editar a mano. */\nwindow.PERSONA = ' + json.dumps(sal, separators=(',', ':')) + ';\n')
    if len(sys.argv) > 1 and sys.argv[1].endswith('.blend'): bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sys.argv[1]))
    print('archivo:', os.path.getsize(SALIDA) // 1024, 'KB')
