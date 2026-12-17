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

M.MAT += ['tronco', 'hojas', 'palma', 'metal', 'luz']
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

if __name__ == '__main__':
    M.limpiar()
    out = {}
    for k, f in (('arbol0', lambda: arbol(0)), ('arbol1', lambda: arbol(1)), ('arbol2', lambda: arbol(2)), ('palmera', palmera), ('farol', farol), ('farolPlaza', farolPlaza)):
        out[k] = f(); print(k, 'triángulos:', out[k].pop('tris'), flush=True)
    if len(sys.argv) > 1 and sys.argv[1].endswith('.blend'): bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sys.argv[1]))
    with open(SALIDA, 'w') as f:
        f.write('/* Cosas de la calle hechas con Blender (nuevo/blender/calle.py). No editar a mano. */\nwindow.CALLE = ' + json.dumps(out, separators=(',', ':')) + ';\n')
    print('archivo:', os.path.getsize(SALIDA) // 1024, 'KB')
