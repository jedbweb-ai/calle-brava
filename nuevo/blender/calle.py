# Cosas de la calle de Calle Brava (versión nueva) hechas con Blender: `python3 nuevo/blender/calle.py`
# Escribe nuevo/calle.js (window.CALLE): árboles (3 formas), palmera y faroles (de calle, con brazo, y de plaza).
# Ejes del juego (y arriba), cada modelo apoyado en y = 0 y centrado en su tronco o poste. El farol de calle tiene el
# brazo hacia -z (el juego lo gira hacia la calzada). Cada pieza es de un solo material y lleva su mapa (uv), porque
# hojas, corteza y palmas usan las texturas pintadas del juego.
import bpy, bmesh, math, json, base64, os, sys, random
import numpy as np
from mathutils import Vector, noise
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import modelos as M
from modelos import objeto, caja, torno, unir, suavizar, soldar, activo

M.MAT += ['tronco', 'hojas', 'palma', 'metal', 'luz', 'madera', 'piedra', 'chapa', 'lente']
SALIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'calle.js')

def J(co): return (co.x, co.z, -co.y)          # Blender -> juego

def uvs(ob, fn):
    """mapa de textura por vértice: fn(x, y, z en ejes del juego) -> (u, v)"""
    me = ob.data
    capa = me.uv_layers.new(name='uv')
    for l in me.loops:
        capa.data[l.index].uv = fn(*J(me.vertices[l.vertex_index].co))

def exportar(ob, q=4096):
    """como el de modelos.py pero de un solo grupo y con uv (Int16, 1/1024)"""
    me = ob.data; me.calc_loop_triangles(); cn = me.corner_normals; capa = me.uv_layers.active
    mapa, pos, nor, uv, idx = {}, [], [], [], []
    mat = M.MAT[me.loop_triangles[0].material_index]
    for t in me.loop_triangles:
        for li in t.loops:
            co = me.vertices[me.loops[li].vertex_index].co; no = cn[li].vector
            p = (round(co.x * q), round(co.z * q), round(-co.y * q)); n = (round(no.x * 127), round(no.z * 127), round(-no.y * 127))
            u = tuple(round(c * 1024) for c in capa.data[li].uv) if capa else (0, 0)
            k = (p, n, u); i = mapa.get(k)
            if i is None: i = mapa[k] = len(pos) // 3; pos += p; nor += n; uv += u
            idx.append(i)
    assert len(pos) // 3 < 65536
    b64 = lambda a, t: base64.b64encode(np.array(a, dtype=t).tobytes()).decode()
    return [{'mat': mat, 'pos': b64(pos, '<i2'), 'nor': b64(nor, 'i1'), 'uv': b64(uv, '<i2'), 'idx': b64(idx, '<u2')}], len(idx) // 3

def cano(mat, pts, radios, seg=8, tapa=True):
    """caño que sigue un camino: pts en ejes del juego, un radio por punto"""
    V, C = [], []
    P = [Vector(p) for p in pts]
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        a = d.cross(Vector((0, 0, 1)));  a = (a if a.length > 0.05 else d.cross(Vector((1, 0, 0)))).normalized(); b = d.cross(a)
        for k in range(seg):
            t = k / seg * math.tau; V.append(tuple(p + (a * math.cos(t) + b * math.sin(t)) * radios[i]))
    for i in range(len(P) - 1):
        for k in range(seg):
            k2 = (k + 1) % seg; C.append((i * seg + k, i * seg + k2, (i + 1) * seg + k2, (i + 1) * seg + k))
    if tapa: C.append(tuple((len(P) - 1) * seg + k for k in range(seg)))
    ob = objeto('cano', V, C, [mat] * len(C)); soldar(ob, 0.0004)
    return ob

def bola(mat, c, r, sub=2, ruido=0.0, esc=(1, 1, 1), semilla=0):
    """bola deformada con ruido (copa de árbol); c y esc en ejes del juego"""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
    for v in bm.verts:
        n = noise.noise(v.co * 1.7 + Vector((semilla * 7.3, semilla * 3.1, 0)))
        v.co *= 1 + n * ruido
    V = [(c[0] + v.co.x * r * esc[0], c[1] + v.co.z * r * esc[1], c[2] - v.co.y * r * esc[2]) for v in bm.verts]
    C = [tuple(v.index for v in f.verts) for f in bm.faces]; bm.free()
    ob = objeto('bola', V, C, [mat] * len(C))
    bmf = bmesh.new(); bmf.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bmf, faces=bmf.faces); bmf.to_mesh(ob.data); bmf.free()
    return ob

def listo(obs, nombre, grados, uv):
    ob = unir(obs, nombre) if len(obs) > 1 else obs[0]
    suavizar(ob, grados); uvs(ob, uv)
    return exportar(ob)

UV_CORTEZA = lambda x, y, z: ((x + z) * 1.1, y * 0.45)
UV_HOJAS = lambda x, y, z: ((x + z * 0.62) * 0.3, (y + z * 0.35) * 0.3)

def arbol(n):
    """n = 0 redondo y lleno, 1 alto, 2 ancho y bajo. Tronco con raíces y tres ramas; la copa va aparte (se mece)."""
    rnd = random.Random(11 + n)
    alto = (2.0, 2.5, 1.75)[n]; R = (1.45, 1.2, 1.7)[n]; yc = alto + (0.85, 1.15, 0.6)[n]
    dobla = (0.10, -0.07, 0.14)[n]
    tr = cano('tronco', [(0, -0.02, 0), (0, 0.16, 0), (dobla * 0.25, alto * 0.45, 0.02), (dobla * 0.8, alto * 0.8, -0.03), (dobla, alto + 0.25, 0)],
              [0.3, 0.19, 0.155, 0.135, 0.1], 8)
    piezas = [tr]
    for k in range(3):                                   # ramas que se meten en la copa
        a = k * math.tau / 3 + 0.5 + n; r = R * 0.6
        p0 = (dobla * 0.7, alto * 0.72 + k * 0.1, 0)
        p1 = (dobla + math.cos(a) * r * 0.5, alto + 0.25 + k * 0.08, math.sin(a) * r * 0.5)
        p2 = (dobla + math.cos(a) * r, yc + 0.05, math.sin(a) * r)
        piezas.append(cano('tronco', [p0, p1, p2], [0.085, 0.06, 0.03], 5))
    for k in range(4):                                   # raíces
        a = k * math.tau / 4 + 0.4 * n
        piezas.append(cano('tronco', [(math.cos(a) * 0.1, 0.22, math.sin(a) * 0.1), (math.cos(a) * 0.3, 0.05, math.sin(a) * 0.3), (math.cos(a) * 0.46, -0.03, math.sin(a) * 0.46)], [0.09, 0.07, 0.035], 5))
    tronco, t1 = listo(piezas, 'tronco', 60, UV_CORTEZA)
    copas = [bola('hojas', (0, 0, 0), R * 0.78, 2, 0.28, (1, (0.86, 1.12, 0.7)[n], 1), n)]
    m = (5, 4, 6)[n]
    for k in range(m):
        a = k * math.tau / m + rnd.uniform(-0.25, 0.25); d = R * rnd.uniform(0.5, 0.62); rr = R * rnd.uniform(0.5, 0.6)
        y = rnd.uniform(-0.35, 0.15) * R * (1.3 if n == 1 else 0.8)
        copas.append(bola('hojas', (math.cos(a) * d, y, math.sin(a) * d), rr, 2, 0.3, (1, 0.85, 1), n * 10 + k + 1))
    copas.append(bola('hojas', (rnd.uniform(-0.2, 0.2), R * (0.62 if n == 1 else 0.42), rnd.uniform(-0.2, 0.2)), R * 0.5, 2, 0.3, (1, 0.9, 1), n * 10 + 9))
    copa, t2 = listo(copas, 'copa', 75, UV_HOJAS)
    return {'tronco': tronco, 'copa': copa, 'en': [round(dobla, 3), round(yc, 3), 0], 'alto': round(yc + R, 2), 'tris': t1 + t2}

def palmera():
    """tronco curvo con anillos y un penacho de palmas arqueadas (van aparte: se mecen)"""
    H, cx = 5.0, 0.3
    pts, rad = [], []
    for i in range(15):
        t = i / 14; pts.append((cx * t * t, H * t - 0.02, 0)); rad.append((0.25 - 0.1 * t) * (1.1 if i % 2 else 0.95) + (0.09 if i == 0 else 0))
    piezas = [cano('tronco', pts, rad, 8)]
    for k in range(4):
        a = k * math.tau / 4 + 0.6
        piezas.append(bola('tronco', (cx + math.cos(a) * 0.16, H - 0.16, math.sin(a) * 0.16), 0.13, 1))
    tronco, t1 = listo(piezas, 'tronco', 50, lambda x, y, z: ((x + z) * 1.3, y * 0.6))
    V, C, U = [], [], []
    def palma(a, largo, sube, cae):
        ca, sa = math.cos(a), math.sin(a); n = 6; b0 = len(V)
        for i in range(n + 1):
            t = i / n; d = 0.1 + largo * t; y = sube * t - cae * t * t
            w = 0.34 * math.sin(math.pi * min(1, t * 1.15 + 0.08)) ** 0.7 * (1 - 0.55 * t) + 0.02
            for s, dy in ((-1, -0.11), (0, 0.0), (1, -0.11)):
                V.append((ca * d - sa * s * w, y + dy * (1 - 0.5 * t), sa * d + ca * s * w)); U.append((t * 0.96 + 0.02, 0.5 + s * 0.48))
        for i in range(n):
            for j in range(2):
                p = b0 + i * 3 + j; C.append((p, p + 1, p + 4, p + 3))
    for k in range(7): palma(k * math.tau / 7, 2.3, 0.75, 1.55)
    for k in range(5): palma(k * math.tau / 5 + 0.4, 1.7, 1.25, 0.9)
    ob = objeto('palmas', V, C, ['palma'] * len(C))
    suavizar(ob, 80)
    capa = ob.data.uv_layers.new(name='uv')
    for l in ob.data.loops: capa.data[l.index].uv = U[l.vertex_index]
    copa, t2 = exportar(ob)
    return {'tronco': tronco, 'copa': copa, 'en': [cx, H - 0.08, 0], 'alto': 5.6, 'tris': t1 + t2}

UV0 = lambda x, y, z: (0, 0)

def farol():
    """farol de calle: base, poste que se afina, brazo curvo hacia -z y cabezal con la luz abajo"""
    base = torno('metal', [(0, 0.2), (0.05, 0.2), (0.09, 0.15), (0.5, 0.115), (0.56, 0.135), (0.62, 0.1), (2.2, 0.075), (4.25, 0.055)], 10, eje='y')
    pts, rad = [], []
    for i in range(9):
        t = i / 8; a = t * math.pi / 2
        pts.append((0, 4.2 + math.sin(a) * 0.55, -(1 - math.cos(a)) * 1.05)); rad.append(0.055 - 0.012 * t)
    brazo = cano('metal', pts, rad, 8)
    cab = caja('metal', 0.36, 0.13, 0.78, 0, 4.75, -1.36, bis=0.045)
    cuello = caja('metal', 0.14, 0.1, 0.2, 0, 4.75, -1.0)
    aro = torno('metal', [(4.18, 0.085), (4.2, 0.1), (4.26, 0.1), (4.28, 0.07)], 10, eje='y')
    metal, t1 = listo([base, brazo, cab, cuello, aro], 'farol', 40, UV0)
    luz, t2 = listo([caja('luz', 0.27, 0.05, 0.6, 0, 4.675, -1.38, bis=0.02)], 'luz', 40, UV0)
    return {'metal': metal, 'luz': luz, 'alto': 4.8, 'tris': t1 + t2}

def farolPlaza():
    """farol de plaza: columna con base y un farolito arriba (luz para todos lados)"""
    col = torno('metal', [(0, 0.22), (0.06, 0.22), (0.1, 0.16), (0.42, 0.12), (0.5, 0.15), (0.56, 0.09), (1.4, 0.07), (1.46, 0.095), (1.52, 0.065), (3.45, 0.05), (3.5, 0.11), (3.56, 0.13), (3.6, 0.05)], 10, eje='y')
    techo = torno('metal', [(4.1, 0.25), (4.13, 0.27), (4.2, 0.17), (4.3, 0.06), (4.36, 0.07), (4.42, 0.0)], 8, eje='y')
    pz = [col, techo]
    for k in range(4):
        a = k * math.tau / 4 + math.pi / 4
        pz.append(cano('metal', [(math.cos(a) * 0.13, 3.58, math.sin(a) * 0.13), (math.cos(a) * 0.235, 4.12, math.sin(a) * 0.235)], [0.014, 0.014], 4, False))
    metal, t1 = listo(pz, 'farol', 40, UV0)
    luz, t2 = listo([torno('luz', [(3.6, 0.0), (3.6, 0.11), (3.85, 0.2), (4.1, 0.215), (4.1, 0.0)], 8, eje='y')], 'luz', 60, UV0)
    return {'metal': metal, 'luz': luz, 'alto': 4.4, 'tris': t1 + t2}

# ---------- semáforo (cada pieza aparte: el juego estira el brazo y repite la cabeza), parada, banco, fuente y papelero ----------
# El semáforo usa el marco del juego: el poste en el origen, el brazo hacia +x y las luces mirando a -z.
def semaforo():
    poste, t1 = listo([torno('metal', [(0, 0.26), (0.08, 0.26), (0.14, 0.2), (0.5, 0.16), (0.58, 0.18), (0.64, 0.125), (3.0, 0.1), (5.26, 0.085), (5.34, 0.1), (5.4, 0.05), (5.42, 0.0)], 10, eje='y')], 'poste', 40, UV0)
    pts, rad = [(0, -0.75, 0), (0.25, -0.3, 0), (0.6, -0.06, 0), (1.0, 0, 0)], [0.06, 0.06, 0.062, 0.065]
    brazo, t2 = listo([torno('metal', [(0, 0.068), (1, 0.058), (1.0, 0.0)], 8, eje='x')], 'brazo', 40, UV0)
    codo, t3 = listo([cano('metal', pts, rad, 6, False)], 'codo', 60, UV0)        # refuerzo curvo entre el poste y el brazo (no se estira)
    pz = [caja('chapa', 0.42, 1.28, 0.26, 0, 0, 0, bis=0.05), caja('chapa', 0.66, 1.52, 0.03, 0, 0, 0.12, bis=0.012), caja('chapa', 0.16, 0.2, 0.2, 0, 0.72, 0.02)]
    for q in (-1, 0, 1):                                                           # una visera sobre cada luz
        V, C = [], []; n = 7
        for i in range(n + 1):
            a = math.pi * i / n; cx, cy = math.cos(a) * 0.165, math.sin(a) * 0.165
            V += [(cx, q * 0.4 + cy - 0.01, -0.13), (cx * 0.96, q * 0.4 + cy * 0.9 - 0.035, -0.33)]
        for i in range(n): C += [(i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2), (i * 2 + 2, i * 2 + 3, i * 2 + 1, i * 2)]
        pz.append(objeto('visera', V, C, ['chapa'] * len(C)))
    cabeza, t4 = listo(pz, 'cabeza', 50, UV0)
    lente, t5 = listo([torno('lente', [(-0.012, 0.0), (0.0, 0.085), (0.02, 0.13), (0.04, 0.132)], 12, eje='z')], 'lente', 60, UV0)
    return {'poste': poste, 'brazo': brazo, 'codo': codo, 'cabeza': cabeza, 'lente': lente, 'tris': t1 + t2 + t3 + t4 + t5}

UV_MADERA = lambda x, y, z: (x * 0.45 + z * 0.2, (y + z) * 1.6)

def parada():
    """refugio de colectivo en el marco del juego: la calle hacia +x, largo a lo largo de z. Techo curvo en voladizo, fondo de vidrio y banco."""
    X0, X1, L = -1.38, 0.5, 1.66
    me = []
    for z in (-L + 0.06, 0, L - 0.06):
        pts = [(X0 + 0.04, 0, z), (X0 + 0.04, 2.2, z), (X0 + 0.14, 2.42, z), (X0 + 0.4, 2.55, z), (0.0, 2.62, z), (X1 - 0.03, 2.56, z)]
        me.append(cano('metal', pts, [0.055, 0.05, 0.048, 0.045, 0.04, 0.03], 6))
        me.append(caja('metal', 0.2, 0.03, 0.2, X0 + 0.04, 0.015, z))
    for y in (0.32, 2.14): me.append(caja('metal', 0.05, 0.05, 2 * L - 0.1, X0 + 0.04, y, 0))
    for z in (-1.1, 1.1): me += [caja('metal', 0.06, 0.4, 0.06, X0 + 0.3, 0.2, z), caja('metal', 0.3, 0.05, 0.06, X0 + 0.2, 0.41, z)]
    me.append(cano('metal', [(X1 - 0.06, 0, L + 0.5), (X1 - 0.06, 3.15, L + 0.5)], [0.05, 0.045], 6))          # poste del cartel
    metal, t1 = listo(me, 'metal', 45, UV0)
    V, C = [], []; n = 8                                                                                         # techo: chapa curva
    for i in range(n + 1):
        t = i / n; x = X0 - 0.06 + (X1 - X0 + 0.1) * t; y = 2.5 + 0.2 * math.sin(math.pi * (0.12 + 0.76 * t)) - 0.02
        V += [(x, y, -L), (x, y, L), (x, y - 0.05, -L), (x, y - 0.05, L)]
    for i in range(n):
        a, b = i * 4, i * 4 + 4; C += [(a, a + 1, b + 1, b), (a + 2, b + 2, b + 3, a + 3), (a, b, b + 2, a + 2), (a + 1, a + 3, b + 3, b + 1)]
    C += [(0, 2, 3, 1), (n * 4, n * 4 + 1, n * 4 + 3, n * 4 + 2)]
    techo, t2 = listo([objeto('techo', V, C, ['pintura'] * len(C))], 'techo', 60, UV0)
    vidrio, t3 = listo([caja('vidrio', 0.025, 1.7, 2 * L - 0.2, X0 + 0.04, 1.24, 0), caja('vidrio', 0.9, 1.7, 0.025, X0 + 0.5, 1.24, -L + 0.06)], 'vidrio', 40, UV0)
    banco, t4 = listo([caja('madera', 0.14, 0.04, 2.5, X0 + 0.16 + k * 0.155, 0.455, 0, bis=0.012) for k in range(3)], 'banco', 40, UV_MADERA)
    return {'metal': metal, 'techo': techo, 'vidrio': vidrio, 'banco': banco, 'cartel': [X1 - 0.06, L + 0.5], 'tris': t1 + t2 + t3 + t4}

def bancoPlaza():
    """banco de plaza: listones de madera (asiento y respaldo inclinado hacia +z) y costados de hierro con apoyabrazos"""
    W = 2.2; md = []
    for k in range(4): md.append(caja('madera', W, 0.035, 0.105, 0, 0.5 - k * 0.006, -0.21 + k * 0.125, bis=0.012))
    for k in range(3): md.append(caja('madera', W, 0.105, 0.035, 0, 0.66 + k * 0.135, 0.265 + k * 0.045, rx=-0.32, bis=0.012))
    madera, t1 = listo(md, 'madera', 40, UV_MADERA)
    fe = []
    for sx in (-1, 1):
        x = sx * (W / 2 - 0.16)
        fe.append(cano('metal', [(x, 0, -0.3), (x, 0.3, -0.26), (x, 0.47, -0.2), (x, 0.47, 0.2), (x, 0.62, 0.27), (x, 1.02, 0.4)], [0.035, 0.03, 0.028, 0.028, 0.028, 0.022], 5))
        fe.append(cano('metal', [(x, 0.47, 0.16), (x, 0.24, 0.3), (x, 0, 0.38)], [0.028, 0.03, 0.035], 5))
        fe.append(cano('metal', [(x, 0.47, -0.24), (x, 0.7, -0.27), (x, 0.74, -0.14), (x, 0.72, 0.3)], [0.024, 0.022, 0.024, 0.02], 5))
    metal, t2 = listo(fe, 'metal', 60, UV0)
    return {'madera': madera, 'metal': metal, 'tris': t1 + t2}

def fuente():
    """fuente de plaza de piedra: pileta con borde, columna torneada y plato de arriba (el agua la pone el juego)"""
    pf = [(0, 2.72), (0.1, 2.72), (0.14, 2.62), (0.52, 2.58), (0.6, 2.66), (0.74, 2.66), (0.78, 2.56), (0.78, 2.3), (0.62, 2.22), (0.6, 0.62), (0.72, 0.56), (0.86, 0.42), (1.0, 0.3), (1.08, 0.36), (1.2, 0.27), (1.9, 0.2), (2.0, 0.3), (2.12, 0.5), (2.24, 0.9), (2.3, 1.08), (2.42, 1.16), (2.54, 1.16), (2.56, 1.02), (2.46, 0.96), (2.44, 0.0)]
    piedra, t = listo([torno('piedra', pf, 24, eje='y')], 'fuente', 35, lambda x, y, z: ((x + z) * 0.22, y * 0.3 + (x - z) * 0.08))
    return {'piedra': piedra, 'tris': t}

def papelero():
    """papelero colgado del poste del farol (hacia +x)"""
    pz = [torno('chapa', [(0.62, 0.0), (0.62, 0.13), (0.66, 0.15), (1.08, 0.18), (1.1, 0.19), (1.12, 0.18), (1.1, 0.165), (0.68, 0.135)], 10, x=0.27, eje='y'),
          caja('chapa', 0.12, 0.04, 0.05, 0.1, 1.02, 0), caja('chapa', 0.12, 0.04, 0.05, 0.1, 0.74, 0)]
    chapa, t = listo(pz, 'papelero', 40, UV0)
    return {'chapa': chapa, 'tris': t}

if __name__ == '__main__':
    M.limpiar()
    out = {}
    for k, f in (('arbol0', lambda: arbol(0)), ('arbol1', lambda: arbol(1)), ('arbol2', lambda: arbol(2)), ('palmera', palmera), ('farol', farol), ('farolPlaza', farolPlaza), ('semaforo', semaforo), ('parada', parada), ('bancoPlaza', bancoPlaza), ('fuente', fuente), ('papelero', papelero)):
        out[k] = f(); print(k, 'triángulos:', out[k].pop('tris'), flush=True)
    if len(sys.argv) > 1 and sys.argv[1].endswith('.blend'): bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sys.argv[1]))
    with open(SALIDA, 'w') as f:
        f.write('/* Cosas de la calle hechas con Blender (nuevo/blender/calle.py). No editar a mano. */\nwindow.CALLE = ' + json.dumps(out, separators=(',', ':')) + ';\n')
    print('archivo:', os.path.getsize(SALIDA) // 1024, 'KB')
