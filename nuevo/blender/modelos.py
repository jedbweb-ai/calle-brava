# Modelos de Calle Brava (versión nueva) hechos con Blender, sin ventana: `python3 nuevo/blender/modelos.py`
# (hace falta `pip install bpy`). Escribe nuevo/modelos.js, que el juego carga antes de su script.
#
# Ejes del juego: x = costado, y = arriba, z = largo (la trompa mira a -z). Medidas en metros.
# Adentro de Blender se trabaja con (x, -z, y) y al exportar se vuelve a los ejes del juego.
#
# Cada modelo sale como una sola malla con grupos por material (nombres de MAT) + piezas sueltas (rueda) + anclas.
import bpy, bmesh, math, json, base64, os, sys
import numpy as np
from mathutils import Vector, Matrix

MAT = ['pintura', 'techo', 'franja', 'vidrio', 'negro', 'cromo', 'faro', 'stop', 'interior', 'goma', 'llanta', 'tapizado', 'hueco', 'cristal']
SALIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'modelos.js')

def limpiar():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for n in MAT:
        bpy.data.materials.new(n)

def B(p):                      # punto del juego -> Blender
    return (p[0], -p[2], p[1])

def objeto(nombre, verts, caras, mats):
    """verts en ejes del juego, caras = listas de índices, mats = nombre de material por cara"""
    me = bpy.data.meshes.new(nombre)
    me.from_pydata([B(v) for v in verts], [], caras)
    for n in MAT:
        me.materials.append(bpy.data.materials[n])
    for f, m in zip(me.polygons, mats):
        f.material_index = MAT.index(m)
    me.update()
    ob = bpy.data.objects.new(nombre, me)
    bpy.context.collection.objects.link(ob)
    return ob

def activo(ob):
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob

def soldar(ob, d=0.0015):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=d)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=0.0005)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data); bm.free()

def bisel(ob, ancho, seg=2):
    m = ob.modifiers.new('bisel', 'BEVEL'); m.width = ancho; m.segments = seg; m.limit_method = 'ANGLE'; m.angle_limit = math.radians(40)
    activo(ob); bpy.ops.object.modifier_apply(modifier=m.name)

def caja(mat, w, h, d, x, y, z, rx=0, ry=0, rz=0, bis=0):
    """caja en ejes del juego (ancho x, alto y, fondo z), girada alrededor de su centro"""
    v = [(sx * w / 2, sy * h / 2, sz * d / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    c = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    R = Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X') @ Matrix.Rotation(rz, 4, 'Z')
    v = [tuple(R @ Vector(p) + Vector((x, y, z))) for p in v]
    ob = objeto('caja', v, c, [mat] * 6)
    soldar(ob, 0.00001)
    if bis: bisel(ob, bis)
    return ob

def torno(mat, perfil, seg, x=0, y=0, z=0, eje='x', tapas=False):
    """perfil = [(a lo largo del eje, radio, material opcional)], gira alrededor del eje"""
    V, C, M = [], [], []
    n = len(perfil)
    for k in range(seg):
        a = k / seg * math.tau
        for p in perfil:
            c, s = math.cos(a) * p[1], math.sin(a) * p[1]
            V.append((x + p[0], y + c, z + s) if eje == 'x' else (x + c, y + p[0], z + s) if eje == 'y' else (x + c, y + s, z + p[0]))
    for k in range(seg):
        k2 = (k + 1) % seg
        for i in range(n - 1):
            C.append((k * n + i, k * n + i + 1, k2 * n + i + 1, k2 * n + i)); M.append(perfil[i][2] if len(perfil[i]) > 2 else mat)
    ob = objeto('torno', V, C, M)
    soldar(ob, 0.0004)
    return ob

def unir(obs, nombre):
    activo(obs[0])
    for o in obs: o.select_set(True)
    bpy.ops.object.join()
    obs[0].name = nombre
    return obs[0]

def suavizar(ob, grados=38):
    me = ob.data
    for p in me.polygons: p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(grados))
    me.update()

def exportar(ob, q=4096, filtro=None):
    """malla -> grupos por material: posiciones (Int16, 1/q m), normales (Int8) e índices (Uint16), en ejes del juego"""
    me = ob.data
    me.calc_loop_triangles()
    cn = me.corner_normals
    grupos = {}
    for t in me.loop_triangles:
        if filtro and not filtro(t.center.z): continue
        m = MAT[t.material_index]
        g = grupos.setdefault(m, {'mapa': {}, 'pos': [], 'nor': [], 'idx': []})
        for li in t.loops:
            co = me.vertices[me.loops[li].vertex_index].co
            no = cn[li].vector
            p = (round(co.x * q), round(co.z * q), round(-co.y * q))
            nn = (round(no.x * 127), round(no.z * 127), round(-no.y * 127))
            k = (p, nn)
            i = g['mapa'].get(k)
            if i is None:
                i = g['mapa'][k] = len(g['pos']) // 3
                g['pos'] += p; g['nor'] += nn
            g['idx'].append(i)
    out, tris = [], 0
    for m in MAT:
        if m not in grupos: continue
        g = grupos[m]
        assert len(g['pos']) // 3 < 65536
        b64 = lambda a, t: base64.b64encode(np.array(a, dtype=t).tobytes()).decode()
        out.append({'mat': m, 'pos': b64(g['pos'], '<i2'), 'nor': b64(g['nor'], 'i1'), 'idx': b64(g['idx'], '<u2')})
        tris += len(g['idx']) // 3
    return out, tris


# ---------- superficie de la carrocería: anillos (cortes a lo ancho) unidos a lo largo ----------
def curva(P, T, t, mono=False):
    """curva suave que pasa por los puntos P en los parámetros T (según la distancia entre puntos, así no hace rulos)"""
    n = len(P); i = n - 2
    for k in range(n - 1):
        if t <= T[k + 1]: i = k; break
    h = T[i + 1] - T[i]; u = (t - T[i]) / h if h > 1e-9 else 0
    def d(k):
        a, b = max(k - 1, 0), min(k + 1, n - 1)
        if mono and 0 < k < n - 1:   # sin pasarse de largo: para vehículos de tramos muy desparejos (colectivo)
            s0, s1 = (P[k] - P[a]) / max(T[k] - T[a], 1e-9), (P[b] - P[k]) / max(T[b] - T[k], 1e-9)
            return np.where(s0 * s1 > 0, 2 * s0 * s1 / np.where(s0 + s1 == 0, 1, s0 + s1), 0.0)
        return (P[b] - P[a]) / max(T[b] - T[a], 1e-9)
    h00, h10, h01, h11 = 2*u**3 - 3*u**2 + 1, u**3 - 2*u**2 + u, -2*u**3 + 3*u**2, u**3 - u**2
    return h00 * P[i] + h10 * h * d(i) + h01 * P[i + 1] + h11 * h * d(i + 1)

def anillo_cerrado(P, r, tension=0.5):
    n = len(P); i = int(math.floor(r)) % n; u = r - math.floor(r)
    p0, p1, p2, p3 = P[(i - 1) % n], P[i], P[(i + 1) % n], P[(i + 2) % n]
    d1, d2 = (p2 - p0) * tension, (p3 - p1) * tension
    h00, h10, h01, h11 = 2*u**3 - 3*u**2 + 1, u**3 - 2*u**2 + u, -2*u**3 + 3*u**2, u**3 - u**2
    return h00 * p1 + h10 * d1 + h01 * p2 + h11 * d2

def hacer_rueda(r, a):
    """cubierta con hombros redondeados + llanta de 5 rayos (eje a lo largo de x; el lado de afuera es +x)"""
    perfil = [(-a, r * 0.62, 'goma'), (-a, r * 0.9, 'goma'), (-a * 0.8, r * 0.975, 'goma'), (-a * 0.45, r, 'goma'), (a * 0.45, r, 'goma'), (a * 0.8, r * 0.975, 'goma'), (a, r * 0.9, 'goma'),
              (a, r * 0.66, 'llanta'), (a * 0.82, r * 0.62, 'negro'), (a * 0.25, r * 0.58, 'negro'), (a * 0.25, 0.001, 'negro')]
    partes = [torno('goma', perfil, 20)]
    for k in range(5):
        ray = caja('llanta', 0.035, r * 0.56, 0.062, a * 0.72, r * 0.33, 0, bis=0.012)
        ray.matrix_world = Matrix.Rotation(k / 5 * math.tau, 4, 'X'); activo(ray); bpy.ops.object.transform_apply(rotation=True); partes.append(ray)
    partes.append(torno('llanta', [(a * 0.6, 0.001), (a * 0.98, 0.001), (a * 0.98, 0.07), (a * 0.6, 0.085)], 10))
    partes.append(torno('negro', [(-a * 0.3, r * 0.54), (a * 0.2, r * 0.54), (a * 0.2, 0.001)], 14))
    for ob in partes: suavizar(ob, 35)
    return unir(partes, 'rueda')

def E11(filas):
    """estaciones de adelante hacia atrás: (z, piso, medio ancho, capó o cintura[, techo, medio ancho del techo])"""
    return [dict(z=f[0], yb=f[1], w=f[2], yt=f[3], g=1 if len(f) > 4 else 0, yr=f[4] if len(f) > 4 else 0, wr=f[5] if len(f) > 4 else 0) for f in filas]

def auto(P):
    """Arma un auto. P: E (11 estaciones: 0 cara de adelante, 4 base del parabrisas, 5-7 techo, 8 base de la luneta, 10 cara de atrás),
       rueda (r, a, x, zd, zt, arco), asiento (x, y, z, s) del chofer, y opciones: q (0 redondo .. 1 cuadrado), abierto, caja (pickup),
       luneta, vidrio_atras (hasta qué estación), faros ('rasgados' | 'redondos'), atras (asiento de atrás), extras(S, piezas, P)"""
    limpiar()
    E = P['E']; q = P.get('q', 0); L = lambda a, b: a + (b - a) * q
    abierto, pick = P.get('abierto'), P.get('caja')
    def medio(e):   # medio anillo, de abajo al medio hasta arriba al medio: 9 puntos (x, y)
        w, yb, yt = e['w'], e['yb'], e['yt']
        p = [(0, yb), (L(0.78, 0.9) * w, yb), (L(0.985, 1) * w, yb + L(0.13, 0.06)), (w, yb + (yt - yb) * 0.52), (L(0.975, 0.99) * w, yt - 0.05)]
        if e['g']:
            yr, wr = e['yr'], e['wr']
            p += [(0.93 * w, yt + 0.03), (wr + 0.035, yr - L(0.14, 0.08)), (wr * L(0.74, 0.88), yr - 0.02), (0, yr)]
        else:
            p += [(0.89 * w, yt), (0.87 * w, yt + 0.012), (0.48 * w, yt + L(0.04, 0.02)), (0, yt + L(0.05, 0.025))]
        return p
    AN = []
    for e in E:
        m = medio(e)
        AN.append([np.array([x, y, e['z']]) for x, y in m + [(-x, y) for x, y in m[-2:0:-1]]])
    NR = 16
    cache = {}
    def S(s, r):   # punto de la superficie: s = estación (0..10), r = vuelta del anillo (0..16)
        r = round(r % NR, 5)
        c = cache.get(r)
        if c is None:
            cols = [anillo_cerrado(AN[i], r) for i in range(len(AN))]
            T = [0.0]
            for i in range(1, len(cols)): T.append(T[-1] + max(float(np.linalg.norm(cols[i] - cols[i - 1])), 1e-4))
            c = cache[r] = (cols, T)
        cols, T = c
        s = min(max(s, 0), 10); i = min(int(math.floor(s)), 9); u = s - i
        return curva(cols, T, T[i] + (T[i + 1] - T[i]) * u, P.get('mono'))

    FR = [[0, .5], [0, .5], [0, .5], [0, .5], [0, .68], [0, .07, .5, .92], [0, .26], [0, .5]]
    rs = []
    for k in range(8): rs += [k + f for f in FR[k]]
    rs = rs + [8.0] + [16 - x for x in rs[:0:-1]]
    FS = [[0, .5], [0, .5], [0, .34, .67], [0, .34, .67], [0, .16, .5, .86], [0, .08, .5, .93], [0, .07, .5, .9], [0, .14, .5, .84], [0, .12, .5, .9] if pick else [0, .5], [0, .5]]
    if P.get('FS'):
        for k, v in P['FS'].items(): FS[k] = v
    ss = []
    for k in range(10): ss += [k + f for f in FS[k]]
    ss.append(10.0)
    if P.get('cortes'):   # cortes en lugares exactos del largo (parantes y puertas del colectivo), entre las estaciones 5 y 7
        def s_de_z(z):
            a, b = 5.0, 7.0
            for _ in range(40):
                m = (a + b) / 2
                if S(m, 4)[2] < z: a = m
                else: b = m
            return (a + b) / 2
        medio_ = sorted(set([5.0, 5.03, 6.0, 6.97] + [round(s_de_z(z), 4) for z in P['cortes']]))
        ss = [x for x in ss if x < 5] + medio_ + [x for x in ss if x >= 7]
    va = P.get('vidrio_atras', 7.5); luneta = P.get('luneta', True); faros = P.get('faros', 'rasgados')
    hueco = P.get('hueco', (4.3, 7.0))

    mat_fn = P.get('material')
    def material(s, r):   # s, r = centro de la cara
        ra = r if r <= 8 else 16 - r       # mitad derecha / izquierda, 0 abajo .. 8 arriba
        if mat_fn: return mat_fn(s, ra, r, S(s, r))
        if ra < 2: return 'negro'                                             # zócalo y piso
        if abierto:
            if ra > 5.07 and hueco[0] < s < hueco[1]: return 'hueco'
            if 4.68 < ra < 5 and 4 < s < 8: return 'cromo'
        elif pick and ra > 5.07 and 8.12 < s < 8.9: return 'hueco'
        else:
            pass
        if not abierto:
            if 4.68 < ra < 5: return 'cromo' if 4 < s < 8 else 'pintura'      # moldura de la cintura
            if 5 < ra < 6:                                                    # costado de la cabina
                if 4.16 < s < 5.93 or (va and 6.07 < s < va):
                    return 'vidrio' if 5.07 < ra < 5.92 else 'negro'
                return 'techo' if 4 < s < 8 and ra > 5.5 and E[5]['g'] and P.get('techo_parantes') else 'pintura'
            if ra > 6:
                if 4.16 < s < 4.86: return 'vidrio' if ra > 6.26 else 'negro' # parabrisas
                if luneta and 7.14 < s < 7.84: return 'vidrio' if ra > 6.26 else 'negro'
                if 5 < s < 7: return 'techo'
        if faros == 'rasgados' and s < 0.5 and 3 < ra < 4.68: return 'faro'
        if s > 9 and 3 < ra < 4.68: return 'stop'
        if 3.5 < ra < 4.68 and 1 < s < 9: return 'franja'
        return 'pintura'

    V, C, M = [], [], []
    def vert(p):
        V.append(tuple(p)); return len(V) - 1
    grid = [[vert(S(s, r)) for r in rs[:-1]] for s in ss]
    nr = len(rs) - 1
    for a in range(len(ss) - 1):
        for b in range(nr):
            b2 = (b + 1) % nr
            C.append((grid[a][b], grid[a + 1][b], grid[a + 1][b2], grid[a][b2]))
            M.append(material((ss[a] + ss[a + 1]) / 2, (rs[b] + rs[b + 1]) / 2))
    def tapa(a_fila, z_signo, frente):
        ring = [np.array(V[i]) for i in grid[a_fila]]
        e = E[0 if frente else 10]
        c = np.array([0, (e['yb'] + e['yt']) / 2, ring[0][2]])
        prev = grid[a_fila]
        for esc, nom in ((0.62, 'a'), (0.25, 'b'), (0.0, 'c')):
            if esc: cur = [vert(c + (p - c) * esc + np.array([0, 0, z_signo * 0.025 * (1 - esc)])) for p in ring]
            else: cur = [vert(c + np.array([0, 0, z_signo * 0.03]))] * nr
            for b in range(nr):
                b2 = (b + 1) % nr
                qd = (prev[b], cur[b], cur[b2], prev[b2]) if frente else (prev[b], prev[b2], cur[b2], cur[b])
                rm = (rs[b] + rs[b + 1]) / 2; ra = rm if rm <= 8 else 16 - rm
                if frente: m = 'faro' if faros == 'rasgados' and nom == 'a' and 3 < ra < 4.68 else 'negro' if nom != 'a' or ra < 3 else 'pintura'
                else: m = 'stop' if nom == 'a' and 3 < ra < 4.68 else 'negro' if ra < 2 else 'pintura'
                C.append(qd); M.append(m)
            prev = cur
    tapa(0, -1, True); tapa(len(ss) - 1, 1, False)
    casco = objeto('casco', V, C, M)
    soldar(casco)
    def afuera(ob):   # que todas las caras miren para afuera (si quedan al revés, la booleana y el dibujo salen mal)
        bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if bm.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(ob.data); bm.free()
    afuera(casco)

    R = P['rueda']; rr, ra_, rx_, zd, zt = R['r'], R.get('a', 0.115), R['x'], R['zd'], R['zt']
    for z in (zd, zt):   # pasarruedas: se cortan con un cilindro que atraviesa el auto (Blender: booleana exacta)
        ar = R.get('arco', rr + 0.08)
        cil = torno('negro', [(-1.5, 0.001), (-1.5, ar), (1.5, ar), (1.5, 0.001)], 28, 0, rr, z)
        bm = bmesh.new(); bm.from_mesh(cil.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(cil.data); bm.free()
        mod = casco.modifiers.new('arco', 'BOOLEAN'); mod.operation = 'DIFFERENCE'; mod.object = cil; mod.solver = 'EXACT'
        try: mod.material_mode = 'TRANSFER'
        except Exception: pass
        activo(casco); bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(cil)
    afuera(casco)
    bm = bmesh.new(); bm.from_mesh(casco.data)   # lo abierto (cabina del descapotable, caja de la camioneta) se saca después de cortar
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == MAT.index('hueco')], context='FACES')
    bm.to_mesh(casco.data); bm.free()
    suavizar(casco, 40)
    piezas = [casco]

    def pared(x0, z0, x1, z1, y0, y1, m='interior'):   # mira hacia la izquierda de (x0,z0)->(x1,z1)
        return objeto('pared', [(x0, y0, z0), (x1, y0, z1), (x1, y1, z1), (x0, y1, z0)], [(0, 1, 2, 3)], [m])
    def batea(x, z0, z1, y0, y1, m='interior', y1b=None):   # caja abierta arriba, con las caras hacia adentro
        y1b = y1 if y1b is None else y1b
        return [pared(-x, z1, -x, z0, y0, y1, m), pared(x, z0, x, z1, y0, y1, m), pared(-x, z0, x, z0, y0, y1, m), pared(x, z1, -x, z1, y0, y1b, m),
                objeto('piso', [(-x, y0, z0), (-x, y0, z1), (x, y0, z1), (x, y0, z0)], [(0, 1, 2, 3)], [m])]

    ax, ay, az, sc = P['asiento']
    cintura = E[5]['yt']; wc = E[5]['w']; z4 = E[4]['z']; yb = E[5]['yb']
    cerrado = not abierto
    if cerrado:   # techo y parantes por dentro
        Vi, Ci, Mi = [], [], []
        for a in range(len(ss) - 1):
            sm = (ss[a] + ss[a + 1]) / 2
            if not 4 < sm < 8: continue
            for b in range(nr):
                rm = (rs[b] + rs[b + 1]) / 2; ra = rm if rm <= 8 else 16 - rm
                if ra < 5 or material(sm, rm) in ('vidrio', 'hueco'): continue
                qd = [S(ss[a], rs[b]), S(ss[a], rs[b + 1]), S(ss[a + 1], rs[b + 1]), S(ss[a + 1], rs[b])]
                n = len(Vi); Vi += [tuple(p + (np.array([0, cintura + 0.2, (z4 + E[7]['z']) / 2]) - p) * 0.012) for p in qd]; Ci.append((n, n + 1, n + 2, n + 3)); Mi.append('interior')
        forro = objeto('forro', Vi, Ci, Mi); soldar(forro)
        bm = bmesh.new(); bm.from_mesh(forro.data)
        cen = Vector(B((0, cintura + 0.2, (z4 + E[7]['z']) / 2)))
        for f in bm.faces:
            if f.normal.dot(cen - f.calc_center_median()) < 0: f.normal_flip()
        bm.to_mesh(forro.data); bm.free(); suavizar(forro, 50); piezas.append(forro)
    # cabina: paredes, piso, tablero, volante, butacas
    if not P.get('sin_interior'):
        piso = max(yb + 0.1, ay + 0.5 * sc)
        zfin = P.get('cabina_fin', E[8]['z'] - 0.1 if cerrado else S(hueco[1], 8)[2] + 0.02)
        xin = 0.9 * wc
        piezas += batea(xin, z4 - 0.03, zfin, piso, cintura - 0.01, y1b=cintura + (0.05 if cerrado else -0.01))
        piezas.append(caja('interior', 1.8 * wc, 0.3, 0.46, 0, cintura - 0.06, z4 + 0.18, bis=0.05))
        piezas.append(caja('negro', 0.5, 0.12, 0.2, ax, cintura + 0.09, z4 + 0.3, rx=0.3, bis=0.03))
        yv, zv = cintura + 0.14, z4 + 0.45
        bpy.ops.mesh.primitive_torus_add(major_radius=0.17, minor_radius=0.022, major_segments=16, minor_segments=6)
        vol = bpy.context.object
        for n in MAT: vol.data.materials.append(bpy.data.materials[n])
        for f in vol.data.polygons: f.material_index = MAT.index('negro')
        vol.matrix_world = Matrix.Translation(B((ax, yv, zv))) @ Matrix.Rotation(math.radians(68), 4, 'X')
        activo(vol); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); suavizar(vol, 60); piezas.append(vol)
        piezas.append(caja('negro', 0.05, 0.05, 0.3, ax, yv - 0.07, zv - 0.11, rx=-0.4))
        yc = max(piso + 0.07, ay + 0.65 * sc)
        for sx in (-1, 1):
            x = sx * abs(ax) if ax else 0
            piezas.append(caja('tapizado', 0.5, 0.14, 0.56, x, yc, az - 0.09, bis=0.05))
            piezas.append(caja('tapizado', 0.48, 0.74 * sc, 0.13, x, yc + 0.4 * sc, az + 0.27, rx=0.12, bis=0.05))
            piezas.append(caja('tapizado', 0.26, 0.2, 0.1, x, yc + 0.9 * sc, az + 0.33, rx=0.12, bis=0.04))
        piezas.append(caja('interior', 0.3, yc - piso + 0.12, 1.1, 0, (yc + piso) / 2 + 0.05, az - 0.2, bis=0.04))
        if P.get('atras'):
            piezas.append(caja('tapizado', 1.6 * wc, 0.14, 0.5, 0, yc + 0.04, az + 0.95, bis=0.05))
            piezas.append(caja('tapizado', 1.6 * wc, 0.7 * sc, 0.13, 0, yc + 0.42 * sc, az + 1.31, rx=0.14, bis=0.05))
    if pick:   # caja de carga
        z0, z1 = S(8.12, 8)[2] + 0.02, S(8.9, 8)[2] - 0.02
        piezas += batea(0.88 * E[9]['w'], z0, z1, E[8]['yt'] - 0.42, E[8]['yt'] + 0.0, 'negro')

    # afuera: espejos, manijas, líneas de las puertas, parrilla, paragolpes, escape, limpiaparabrisas
    def linea(pts_sr, ancho=0.012, sale=0.004, m='negro'):   # cinta fina apoyada sobre la carrocería
        Pn = []
        for (s, r) in pts_sr:
            p = S(s, r); e = 0.01
            n = np.cross(S(s + e, r) - S(s - e, r), S(s, r + e) - S(s, r - e)); n /= np.linalg.norm(n)
            if n.dot(p - np.array([0, (E[5]['yb'] + E[5]['yt']) / 2 + 0.1, p[2]])) < 0: n = -n
            Pn.append((p + n * sale, n))
        V2, C2 = [], []
        for k, (p, n) in enumerate(Pn):
            t = Pn[min(k + 1, len(Pn) - 1)][0] - Pn[max(k - 1, 0)][0]; t /= np.linalg.norm(t)
            lado = np.cross(t, n); lado /= np.linalg.norm(lado)
            V2 += [tuple(p - lado * ancho / 2), tuple(p + lado * ancho / 2)]
        for k in range(len(Pn) - 1): C2.append((2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2))
        ob = objeto('linea', V2, C2, [m] * len(C2))
        bm = bmesh.new(); bm.from_mesh(ob.data)
        for f, k in zip(bm.faces, range(len(Pn) - 1)):
            nn = Pn[k][1]
            if f.normal.dot(Vector(B(nn))) < 0: f.normal_flip()
        bm.to_mesh(ob.data); bm.free()
        return ob
    lin = lambda a, b, n=9: [a + (b - a) * k / (n - 1) for k in range(n)]
    for sx, esp in (() if P.get('sin_lineas') else ((1, lambda r: r), (-1, lambda r: 16 - r))):
        piezas.append(linea([(4.06, esp(r)) for r in lin(2.0, 4.9)]))
        piezas.append(linea([(6.0, esp(r)) for r in lin(2.0, 4.66)]))
        piezas.append(linea([(s, esp(2.02)) for s in lin(4.06, 6.0)]))
        piezas.append(linea([(s, esp(5.02)) for s in lin(0.6, 4.0, 12)], ancho=0.008))
        p = S(4.32, esp(4.95))
        piezas.append(caja('pintura', 0.2, 0.13, 0.11, p[0] + sx * 0.15, p[1] + 0.06, p[2], ry=sx * -0.12, bis=0.035))
        piezas.append(caja('vidrio', 0.16, 0.09, 0.012, p[0] + sx * 0.15, p[1] + 0.06, p[2] + 0.058, ry=sx * -0.12))
        piezas.append(caja('negro', 0.12, 0.04, 0.06, p[0] + sx * 0.05, p[1] + 0.01, p[2]))
        p = S(5.55, esp(4.3))
        piezas.append(caja('cromo', 0.03, 0.035, 0.17, p[0] + sx * 0.012, p[1], p[2], bis=0.01))
    if not P.get('sin_lineas'): piezas.append(linea([(4.02, r) for r in lin(5.05, 10.95, 14)], ancho=0.03))
    if cerrado and luneta and not P.get('sin_lineas'): piezas.append(linea([(8.03, r) for r in lin(5.3, 10.7, 12)], ancho=0.01))
    e0, e10 = E[0], E[10]; zf, zb = e0['z'], e10['z']; ycf = (e0['yb'] + e0['yt']) / 2; alto_f = e0['yt'] - e0['yb']
    if P.get('parrilla', 'barras') == 'barras':
        piezas.append(caja('negro', 1.25 * e0['w'], alto_f * 0.52, 0.05, 0, ycf + 0.02, zf - 0.015, bis=0.02))
        for k in (-1, 0, 1): piezas.append(caja('cromo', 1.15 * e0['w'], 0.014, 0.02, 0, ycf + 0.02 + k * alto_f * 0.13, zf - 0.045))
    elif P['parrilla'] == 'ranuras':
        piezas.append(caja('negro', 0.9 * e0['w'], alto_f * 0.62, 0.05, 0, ycf + 0.04, zf - 0.015, bis=0.02))
        for k in range(-3, 4): piezas.append(caja('pintura', 0.05, alto_f * 0.56, 0.03, k * 0.105 * e0['w'], ycf + 0.04, zf - 0.04))
    if P.get('paragolpes') == 'cromo':
        for z, sg in ((zf, -1), (zb, 1)): piezas.append(caja('cromo', 2.2 * e0['w'], 0.11, 0.12, 0, e0['yb'] + 0.03, z + sg * 0.03, bis=0.04))
    else:
        piezas.append(caja('negro', 1.9 * e0['w'], 0.12, 0.08, 0, e0['yb'], zf + 0.01, bis=0.03))
        piezas.append(caja('negro', 2.0 * e10['w'], 0.14, 0.1, 0, e10['yb'] + 0.02, zb - 0.015, bis=0.03))
        for sx in (-1, 1): piezas.append(caja('faro', 0.16, 0.05, 0.03, sx * 0.78 * e0['w'], e0['yb'] + 0.01, zf - 0.025, bis=0.012))
    if faros == 'redondos':
        for sx in (-1, 1):
            rf = P.get('faro_r', 0.11)
            piezas.append(torno('faro', [(-0.05, 0.001), (-0.05, rf * 0.8, 'faro'), (-0.03, rf, 'cromo'), (0.04, rf, 'cromo')], 14, sx * 0.62 * e0['w'], ycf + alto_f * 0.22, zf, eje='z'))
    piezas.append(torno('cromo', [(0, 0.028), (0, 0.04), (0.2, 0.04), (0.2, 0.028)], 10, 0.55 * e10['w'], e10['yb'] - 0.06, zb - 0.14, eje='z'))
    yw, zw = E[4]['yt'] + 0.055, z4 + 0.09
    for x in (() if P.get('sin_lineas') else (-0.36, 0.24)): piezas.append(caja('negro', 0.5, 0.012, 0.022, x, yw, zw, ry=0.12, rz=0.02))
    if abierto:   # parabrisas suelto con su marco
        alto, atr = P.get('parabrisas', (0.5, 0.3))
        rsb = lin(5.45, 10.55, 9); base = [S(4.1, r) for r in rsb]
        tope = [np.array([p[0] * 0.9, p[1] + alto, p[2] + atr]) for p in base]
        tope_y = max(t[1] for t in tope)
        tope = [np.array([t[0], tope_y - 0.02 * abs(t[0]), t[2]]) for t in tope]
        Vg, Cg = [], []
        for bpt, t in zip(base, tope): Vg += [tuple(bpt), tuple(t)]
        for k in range(len(base) - 1): Cg += [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2), (2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1)]
        piezas.append(objeto('parabrisas', Vg, Cg, ['vidrio'] * len(Cg)))
        m = P.get('marco', 'cromo')
        for k in range(len(base) - 1):
            a, b = tope[k], tope[k + 1]; c = (a + b) / 2; d = b - a
            piezas.append(caja(m, float(np.linalg.norm(d)) + 0.01, 0.035, 0.035, c[0], c[1], c[2], ry=math.atan2(-d[2], d[0]), rz=0))
        for bpt, t in ((base[0], tope[0]), (base[-1], tope[-1])):
            c = (bpt + t) / 2; d = t - bpt
            piezas.append(caja(m, 0.04, float(np.linalg.norm(d)), 0.04, c[0], c[1], c[2], rx=math.atan2(d[2], d[1])))
    if P.get('extras'): P['extras'](S, piezas, P, caja, torno, linea, lin)
    rueda = hacer_rueda(rr, ra_)
    if P.get('auxilio'):   # rueda de auxilio colgada atrás
        activo(rueda); bpy.ops.object.duplicate(); aux = bpy.context.object
        aux.matrix_world = Matrix.Translation(B(P['auxilio'])) @ Matrix.Rotation(math.radians(-90), 4, 'Z')
        activo(aux); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); piezas.append(aux)
    for ob in piezas[1:]: suavizar(ob, 40)
    cuerpo = unir(piezas, 'auto')
    alto = max(max(e['yr'], e['yt']) for e in E)
    mr, tr = exportar(rueda)
    extra = {}
    if P.get('partir'):   # dos mallas: lo de abajo y lo de arriba (ventanas y techo del colectivo, que se esconden cuando viajás adentro)
        y = P['partir']
        malla, tris = exportar(cuerpo, filtro=lambda z: z <= y); ma, t2 = exportar(cuerpo, filtro=lambda z: z > y); tris += t2; extra['alto_malla'] = ma
    else: malla, tris = exportar(cuerpo)
    return {**extra, 'malla': malla, 'rueda': mr, 'tris': tris, 'trisRueda': tr, 'ruedas': [[sx * rx_, rr, z] for z in (zd, zt) for sx in (-1, 1)], 'radio': rr,
            'patente': [[0, e0['yb'] + (0.2 if P.get('paragolpes') == 'cromo' else 0.09 + alto_f * 0.0), zf - 0.035], [0, e10['yb'] + alto_f * 0.5, zb + 0.03]], 'alto': round(alto, 3)}


# ---------- los autos ----------
def x_deportivo(S, piezas, P, caja, torno, linea, lin):
    piezas.append(caja('negro', 1.7, 0.035, 0.34, 0, 1.12, 2.05, rx=-0.08, bis=0.012))
    for sx in (-1, 1): piezas.append(caja('negro', 0.05, 0.24, 0.12, sx * 0.62, 1.0, 2.05, bis=0.012))
    for sx in (-1, 1): piezas.append(caja('negro', 0.03, 0.12, 0.5, sx * 0.985, 0.5, 0.75, bis=0.01))

def x_super(S, piezas, P, caja, torno, linea, lin):
    piezas.append(caja('negro', 2.0, 0.04, 0.42, 0, 1.08, 2.2, rx=-0.1, bis=0.012))
    for sx in (-1, 1):
        piezas.append(caja('negro', 0.05, 0.3, 0.14, sx * 0.72, 0.94, 2.2, bis=0.012))
        piezas.append(caja('negro', 0.04, 0.2, 0.7, sx * 1.0, 0.52, 0.95, bis=0.012))      # tomas de aire del costado
    for k in range(4): piezas.append(caja('negro', 1.0, 0.012, 0.09, 0, 1.06 - k * 0.04, 1.15 + k * 0.2, rx=0.25))   # persiana del motor
    for sx in (-1, 1): piezas.append(torno('cromo', [(0, 0.04), (0, 0.055), (0.16, 0.055), (0.16, 0.04)], 10, sx * 0.22, 0.42, 2.3, eje='z'))

def x_jeep(S, piezas, P, caja, torno, linea, lin):
    for sx in (-1, 1):
        piezas.append(caja('negro', 0.08, 1.0, 0.08, sx * 0.84, 1.72, 0.75, bis=0.02))
        piezas.append(caja('negro', 0.08, 0.08, 1.05, sx * 0.84, 1.95, 1.22, rx=0.52, bis=0.02))
        piezas.append(caja('negro', 0.34, 0.07, 0.95, sx * 1.0, 1.05, -1.25, bis=0.025))   # guardabarros
        piezas.append(caja('negro', 0.3, 0.07, 0.95, sx * 1.0, 1.05, 1.25, bis=0.025))
        piezas.append(caja('negro', 0.24, 0.05, 1.3, sx * 1.02, 0.55, 0, bis=0.02))        # estribo
    piezas.append(caja('negro', 1.76, 0.08, 0.08, 0, 2.2, 0.75, bis=0.02))
    piezas.append(caja('negro', 1.9, 0.16, 0.14, 0, 0.72, -2.08, bis=0.03))                # paragolpes de hierro
    piezas.append(caja('negro', 1.9, 0.16, 0.14, 0, 0.72, 2.08, bis=0.03))

def x_camioneta(S, piezas, P, caja, torno, linea, lin):
    piezas.append(caja('negro', 1.5, 0.05, 0.05, 0, 2.02, 0.32, bis=0.015))
    for sx in (-1, 1): piezas.append(caja('negro', 0.05, 0.8, 0.05, sx * 0.75, 1.62, 0.32, bis=0.015))   # barra de la caja
    piezas.append(linea([(8.97, r) for r in lin(2.2, 13.8, 14)], ancho=0.012))             # portón de atrás

def x_viejo(S, piezas, P, caja, torno, linea, lin):
    for sx in (-1, 1): piezas.append(caja('cromo', 0.06, 0.03, 0.9, sx * 0.875, 0.74, 0.0, bis=0.01))   # moldura del costado

def x_ambulancia(S, piezas, P, caja, torno, linea, lin):
    piezas.append(linea([(7.6, r) for r in lin(2.3, 7.9, 10)], ancho=0.012)); piezas.append(linea([(7.6, r) for r in lin(8.1, 13.7, 10)], ancho=0.012))
    piezas.append(caja('negro', 0.02, 1.5, 0.02, 0, 1.3, 2.632))                           # junta de las dos puertas de atrás
    for sx in (-1, 1): piezas.append(caja('vidrio', 0.55, 0.4, 0.02, sx * 0.42, 1.8, 2.64))
    piezas.append(caja('cromo', 1.4, 0.05, 0.3, 0, 0.5, 2.75, bis=0.015))                  # estribo de atrás

AUTOS = {
    'comun': dict(E=E11([(-2.20, .36, .80, .79), (-2.12, .27, .90, .85), (-1.85, .24, .945, .89), (-1.38, .24, .95, .93), (-0.92, .24, .95, .98),
                         (-0.28, .24, .95, .99, 1.77, .73), (0.55, .24, .95, 1.00, 1.81, .76), (1.50, .24, .95, 1.01, 1.78, .73),
                         (2.00, .26, .94, 1.10), (2.15, .29, .90, 1.00), (2.20, .38, .80, .90)]),
                  rueda=dict(r=.355, x=.845, zd=-1.38, zt=1.38), asiento=(-.42, -.15, .35, .9), atras=True),
    'viejo': dict(E=E11([(-1.85, .40, .68, .80), (-1.78, .31, .78, .86), (-1.6, .28, .84, .90), (-1.3, .27, .86, .93), (-0.95, .27, .86, .97),
                         (-0.4, .27, .86, .98, 1.74, .62), (0.4, .27, .86, .99, 1.80, .66), (1.0, .27, .86, .99, 1.70, .60),
                         (1.6, .29, .84, .98), (1.79, .32, .78, .90), (1.85, .42, .68, .82)]),
                  rueda=dict(r=.33, x=.76, zd=-1.1, zt=1.1, a=.1), asiento=(-.42, -.12, .25, .88), atras=True, faros='redondos', paragolpes='cromo', extras=x_viejo),
    'deportivo': dict(E=E11([(-2.30, .31, .82, .60), (-2.2, .23, .92, .66), (-1.9, .2, .96, .78), (-1.42, .2, .97, .86), (-0.55, .2, .97, .87),
                             (0.15, .2, .97, .88, 1.31, .68), (0.7, .2, .97, .89, 1.34, .70), (1.25, .2, .97, .90, 1.27, .65),
                             (2.0, .22, .96, .94), (2.24, .25, .92, .86), (2.30, .34, .82, .76)]),
                      rueda=dict(r=.36, x=.865, zd=-1.42, zt=1.42, a=.13, arco=.41), asiento=(-.42, -.5, .5, .85), vidrio_atras=7.3, extras=x_deportivo),
    'superauto': dict(E=E11([(-2.60, .27, .82, .45), (-2.5, .21, .93, .52), (-2.1, .18, .98, .68), (-1.5, .18, 1.0, .80), (-0.75, .18, 1.0, .80),
                             (0.0, .18, 1.0, .81, 1.16, .66), (0.45, .18, 1.0, .82, 1.20, .68), (0.9, .18, 1.0, .83, 1.13, .63),
                             (1.9, .2, 1.0, .90), (2.3, .24, .95, .84), (2.40, .32, .85, .72)]),
                      rueda=dict(r=.34, x=.885, zd=-1.5, zt=1.45, a=.14, arco=.385), asiento=(-.42, -.56, .35, .82), vidrio_atras=None, extras=x_super),
    'descapotable': dict(E=E11([(-2.25, .35, .80, .67), (-2.17, .26, .90, .73), (-1.9, .23, .945, .82), (-1.38, .23, .95, .90), (-0.6, .23, .95, .92),
                                (0.0, .23, .95, .93), (0.8, .23, .95, .93), (1.45, .23, .95, .93),
                                (1.9, .25, .94, .92), (2.2, .28, .90, .84), (2.25, .37, .80, .74)]),
                         rueda=dict(r=.36, x=.845, zd=-1.38, zt=1.38, arco=.42), asiento=(-.42, -.3, .45, .9), abierto=True, hueco=(4.3, 6.75), parabrisas=(0.5, 0.32)),
    'jeep': dict(E=E11([(-2.0, .62, .86, 1.08), (-1.95, .55, .95, 1.14), (-1.7, .5, .98, 1.17), (-1.25, .5, .98, 1.19), (-0.75, .5, .98, 1.22),
                        (-0.3, .5, .98, 1.24), (0.6, .5, .98, 1.24), (1.4, .5, .98, 1.24),
                        (1.8, .5, .98, 1.24), (1.96, .55, .95, 1.2), (2.0, .62, .86, 1.12)]),
                 rueda=dict(r=.48, x=.9, zd=-1.25, zt=1.25, a=.15, arco=.57), asiento=(-.42, .12, .05, .9), q=1, abierto=True, hueco=(4.25, 7.6), parabrisas=(0.62, 0.12), marco='negro',
                 faros='redondos', parrilla='ranuras', paragolpes='no', auxilio=(0, 1.15, 2.13), atras=True, extras=x_jeep),
    'camioneta': dict(E=E11([(-2.5, .52, .86, 1.0), (-2.42, .46, .96, 1.07), (-2.2, .42, 1.0, 1.11), (-1.9, .42, 1.0, 1.14), (-1.55, .42, 1.0, 1.18),
                             (-1.0, .42, 1.0, 1.2, 2.02, .80), (-0.5, .42, 1.0, 1.2, 2.06, .82), (0.05, .42, 1.0, 1.2, 2.03, .80),
                             (0.22, .42, 1.0, 1.22), (2.4, .46, .98, 1.2), (2.5, .54, .9, 1.12)]),
                      rueda=dict(r=.42, x=.9, zd=-1.5, zt=1.5, a=.14, arco=.5), asiento=(-.42, .1, -.5, .9), q=.6, caja=True, vidrio_atras=6.9, cabina_fin=0.1, extras=x_camioneta),
    'ambulancia': dict(E=E11([(-2.65, .5, .9, 1.05), (-2.58, .44, 1.0, 1.12), (-2.45, .4, 1.04, 1.18), (-2.3, .4, 1.05, 1.24), (-2.15, .4, 1.05, 1.3),
                              (-1.7, .4, 1.05, 1.32, 2.25, .9), (0.0, .4, 1.05, 1.32, 2.35, .93), (2.5, .4, 1.05, 1.32, 2.33, .92),
                              (2.6, .4, 1.03, 1.3), (2.63, .44, 1.0, 1.2), (2.65, .5, .9, 1.1)]),
                       rueda=dict(r=.4, x=.92, zd=-1.75, zt=1.75, a=.13), asiento=(-.42, .2, -1.4, .9), q=.8, vidrio_atras=None, luneta=False, cabina_fin=-0.6, extras=x_ambulancia),
}

# ---------- motos ----------
def rueda_moto(r, a):
    perfil = [(-a * 0.6, 0.001, 'llanta'), (-a * 0.6, 0.05, 'llanta'), (-a * 0.3, r * 0.22, 'llanta'), (-a * 0.55, r * 0.62, 'llanta'), (-a, r * 0.68, 'goma'), (-a, r * 0.88, 'goma'), (-a * 0.6, r * 0.98, 'goma'), (0, r, 'goma'),
              (a * 0.6, r * 0.98, 'goma'), (a, r * 0.88, 'goma'), (a, r * 0.68, 'llanta'), (a * 0.55, r * 0.62, 'llanta'), (a * 0.3, r * 0.22, 'llanta'), (a * 0.6, 0.05, 'llanta'), (a * 0.6, 0.001)]
    ob = torno('goma', perfil, 20)
    partes = [ob, torno('cromo', [(-a * 1.1, 0.001), (-a * 1.1, r * 0.4), (-a * 0.9, r * 0.4), (-a * 0.9, 0.001)], 14)]   # disco de freno
    for o in partes: suavizar(o, 35)
    return unir(partes, 'rueda')

def moto(dep):
    limpiar()
    c, t = [], []   # cuerpo y dirección (horquilla, manubrio, faro: giran con el volante)
    R, ZF, ZT = 0.38, -0.78, 0.72
    c.append(caja('negro', .3, .34, .46, 0, .5, -.05, bis=.05))                       # motor
    c.append(caja('cromo', .34, .2, .22, 0, .68, -.12, rx=-.3, bis=.03))              # cilindros
    c.append(caja('negro', .07, .07, .95, 0, .74, .1, rx=.12))                        # cuadro
    c.append(caja('negro', .06, .5, .06, 0, .74, -.42, rx=.5))
    c.append(caja('negro', .5, .03, .06, 0, .4, .12))                                 # pedalines
    for sx in (-1, 1):
        c.append(caja('negro', .04, .07, .66, sx * .1, .41, .42, rx=-.05))            # basculante
        if not dep: c.append(caja('cromo', .04, .44, .04, sx * .13, .63, .6, rx=-.4, bis=.01))
    c.append(torno('cromo', [(0, .001), (0, .045), (.95, .05), (.95, .03), (.9, .03)], 10, .17, .36, .02, eje='z'))   # escape
    c.append(caja('cromo', .05, .05, .4, .15, .42, -.14, rx=.25))
    c.append(caja('negro', .17, .03, .52, 0, .8, .74, rx=-.18))                       # guardabarros de atrás
    if dep:
        c.append(caja('pintura', .4, .3, .56, 0, .9, -.14, bis=.11))                  # tanque ancho
        c.append(caja('pintura', .34, .4, .56, 0, .56, -.12, bis=.1))                 # carenado de abajo
        c.append(caja('tapizado', .26, .08, .4, 0, .93, .32, bis=.03))
        c.append(caja('pintura', .26, .16, .46, 0, 1.02, .66, rx=-.28, bis=.05))      # cola levantada
        c.append(caja('stop', .14, .05, .03, 0, 1.07, .9, rx=-.28))
    else:
        c.append(caja('pintura', .34, .26, .52, 0, .9, -.18, bis=.1))                 # tanque
        c.append(caja('tapizado', .3, .1, .68, 0, .9, .37, bis=.04))                  # asiento
        c.append(caja('pintura', .22, .1, .26, 0, .88, .76, rx=-.12, bis=.04))
        c.append(caja('stop', .14, .06, .03, 0, .88, .9))
    for sx in (-1, 1): t.append(caja('cromo', .045, .78, .045, sx * .1, .73, -.64, rx=.38, bis=.012))   # horquilla
    t.append(caja('pintura', .14, .04, .5, 0, .8, ZF, bis=.015))                      # guardabarros de adelante
    t.append(caja('negro', .26, .05, .08, 0, 1.06, -.51))
    if dep:
        t.append(caja('pintura', .46, .42, .34, 0, 1.0, -.66, bis=.12))               # carenado de adelante
        t.append(caja('vidrio', .34, .24, .02, 0, 1.28, -.62, rx=-.55))
        for sx in (-1, 1): t.append(caja('faro', .13, .06, .03, sx * .1, .98, -.835, bis=.012))
        t.append(caja('negro', .56, .035, .035, 0, 1.08, -.44))
        for sx in (-1, 1): t.append(caja('goma', .12, .05, .05, sx * .3, 1.08, -.44, bis=.015))
    else:
        t.append(torno('faro', [(-.07, .001, 'faro'), (-.07, .085, 'cromo'), (-.05, .1, 'cromo'), (.05, .1, 'cromo'), (.09, .001)], 14, 0, .98, -.68, eje='z'))
        t.append(caja('negro', .16, .08, .06, 0, 1.1, -.58))
        t.append(caja('negro', .7, .035, .035, 0, 1.15, -.46))
        for sx in (-1, 1):
            t.append(caja('goma', .12, .05, .05, sx * .33, 1.15, -.46, bis=.015))
            t.append(caja('cromo', .02, .18, .02, sx * .27, 1.25, -.46)); t.append(caja('cromo', .1, .07, .02, sx * .29, 1.35, -.455, bis=.01))
    for o in c + t: suavizar(o, 40)
    cuerpo, dire = unir(c, 'moto'), unir(t, 'dir')
    rueda = rueda_moto(R, 0.06)
    m1, t1 = exportar(cuerpo); m2, t2 = exportar(dire); mr, tr = exportar(rueda)
    return {'malla': m1, 'horquilla': m2, 'rueda': mr, 'tris': t1 + t2, 'trisRueda': tr, 'ruedas': [[0, R, ZF], [0, R, ZT]], 'radio': R, 'eje': -0.55,
            'patente': [[0, 0.72 if not dep else 0.86, 0.95]], 'alto': 1.2}


# ---------- colectivo: la carrocería de afuera en dos mallas (abajo y arriba); el interior lo arma el juego ----------
BUS_PARANTES = [-2.97, -1.55, -0.2, 0.52, 1.98, 3.3]
BUS_PUERTAS = [(-4.35, -3.05), (0.6, 1.9)]
def mat_bus(s, ra, r, p):
    z, y = p[2], p[1]; derecha = r < 8
    if ra < 2: return 'negro'
    en_puerta = derecha and any(a < z < b for a, b in BUS_PUERTAS)
    if 5 <= s <= 7:
        if en_puerta and 2 < ra < 5.92: return 'hueco'
        if 5.07 < ra < 5.92:
            if s < 5.03 or s > 6.97 or any(abs(z - c) < 0.08 for c in BUS_PARANTES) or abs(z + 4.39) < 0.045: return 'techo'
            return 'vidrio'
        if ra > 5: return 'techo'
    if ra > 6:
        if 4.16 < s < 4.62: return 'vidrio' if ra > 6.26 else 'negro'
        if 4.62 < s < 4.86: return 'negro'
        if 7.14 < s < 7.6: return 'vidrio' if ra > 6.26 else 'negro'
    if 4 < s < 8 and ra > 5: return 'techo'
    if 4.68 < ra < 5: return 'techo'
    if s < 0.5 and 3 < ra < 4.68: return 'faro'
    if s > 9 and 3 < ra < 4.68: return 'stop'
    if 3.5 < ra < 4.68: return 'franja'
    return 'pintura'

AUTOS['colectivo'] = dict(E=E11([(-4.85, .5, 1.2, 1.38), (-4.83, .42, 1.27, 1.42), (-4.8, .36, 1.3, 1.45), (-4.76, .35, 1.3, 1.47), (-4.72, .35, 1.3, 1.5),
                                 (-4.6, .35, 1.3, 1.5, 3.08, 1.24), (0, .35, 1.3, 1.5, 3.12, 1.25), (4.6, .35, 1.3, 1.5, 3.08, 1.24),
                                 (4.74, .35, 1.3, 1.5), (4.82, .42, 1.27, 1.42), (4.85, .5, 1.2, 1.38)]),
                          rueda=dict(r=.5, x=1.1, zd=-3.1, zt=3.0, a=.17, arco=.6), asiento=(-.62, .12, -3.9, 1), q=1, mono=True, material=mat_bus, sin_interior=True, sin_lineas=True,
                          FS={4: [0, .16, .62, .86], 7: [0, .14, .6, .84]}, cortes=sorted([-4.435, -4.35] + [c + d for c in BUS_PARANTES for d in (-.08, .08)]), partir=1.51)

# ---------- máquinas de la obra: grúa con garra y topadora (piezas sueltas, como las motos; lo que se mueve va en mallas aparte) ----------
PLUMA_L = math.hypot(5.4 - 2.3, 7.4 - 0.85)   # largo de la pluma: de su eje (0, 2.3, -0.85) a la punta (GARRA_Y, GARRA_D del juego)

def _lista(piezas, nombre, grados=40, q=4096):
    for o in piezas: suavizar(o, grados)
    return exportar(unir(piezas, nombre), q)

def grua():
    limpiar()
    c = [caja('negro', 2.2, .4, 7.0, 0, .8, .1, bis=.04)]                                                  # chasis
    c += [caja('negro', 2.44, .26, .24, 0, .76, -3.62, bis=.05), caja('negro', 2.3, .2, .16, 0, .76, 3.66, bis=.04)]   # paragolpes
    # cabina: mitad de abajo de chapa, parantes, techo y vidrios
    c += [caja('pintura', 2.4, .95, 1.9, 0, 1.52, -2.6, bis=.07), caja('pintura', 2.44, .12, 1.96, 0, 2.82, -2.6, bis=.045)]
    for sx in (-1, 1):
        for z in (-3.5, -1.7): c.append(caja('pintura', .1, .8, .1, sx * 1.15, 2.38, z, bis=.02))
        c.append(caja('vidrio', .03, .74, 1.7, sx * 1.17, 2.38, -2.6))
        c.append(caja('negro', .05, .5, .04, sx * 1.36, 2.3, -3.35)); c.append(caja('cromo', .03, .26, .16, sx * 1.4, 2.42, -3.37, bis=.01))   # espejos
        c.append(caja('faro', .34, .17, .05, sx * .86, 1.3, -3.545, bis=.02)); c.append(caja('stop', .3, .14, .05, sx * .9, .98, 3.72, bis=.02))
        c.append(caja('negro', .2, .05, .7, sx * 1.22, .62, -1.95)); c.append(caja('negro', .2, .05, .7, sx * 1.22, .92, -1.95))             # estribos
        c.append(caja('negro', .5, .1, 1.5, sx * 1.12, 1.16, -2.5, bis=.03))                               # guardabarros de adelante
    c += [caja('vidrio', 2.16, .74, .03, 0, 2.38, -3.5), caja('vidrio', 2.16, .74, .03, 0, 2.38, -1.7)]
    c += [caja('negro', 1.5, .42, .05, 0, 1.38, -3.545, bis=.015)] + [caja('cromo', 1.4, .035, .03, 0, 1.24 + k * .095, -3.575) for k in range(4)]   # parrilla
    c += [caja('tapizado', .6, .5, .6, sx * .5, 1.75, -2.3, bis=.06) for sx in (-1, 1)] + [caja('negro', 2.1, .3, .3, 0, 2.0, -3.3, bis=.05)]        # butacas y tablero
    c.append(torno('cromo', [(1.95, .001), (1.95, .075), (3.15, .075), (3.2, .095), (3.3, .095), (3.3, .001)], 12, .95, 0, -1.45, eje='y'))           # escape
    # plataforma, torreta, contrapeso
    c += [caja('pintura', 2.4, .3, 4.6, 0, 1.15, 1.2, bis=.045), caja('negro', 2.0, .8, .8, 0, 1.7, 3.2, bis=.09), caja('pintura', 2.04, .14, .84, 0, 1.52, 3.2, bis=.03)]
    c += [caja('negro', 2.42, .03, .1, 0, 1.31, z) for z in (-.9, -.1, .7, 1.5, 2.3)]
    c.append(torno('llanta', [(1.28, .001), (1.28, .8), (1.42, .8), (1.46, .7), (2.05, .7), (2.12, .6), (2.12, .001)], 20, 0, 0, -.85, eje='y'))      # torreta
    for sx in (-1, 1): c.append(caja('negro', .12, .75, .8, sx * .42, 2.25, -.85, bis=.04))               # orejas del eje de la pluma
    c.append(torno('cromo', [(-.48, .001), (-.48, .1), (.48, .1), (.48, .001)], 12, 0, 2.3, -.85))
    c.append(torno('llanta', [(-.3, .001), (-.3, .26), (-.26, .3), (-.26, .2), (.26, .2), (.26, .3), (.3, .26), (.3, .001)], 14, 0, 1.75, .35))       # tambor del cable
    c.append(torno('cromo', [(-.7, .001), (-.7, .27), (-.62, .3), (.62, .3), (.7, .27), (.7, .001)], 14, -1.0, .72, .2, eje='z'))                     # tanque
    for sx in (-1, 1):
        for z in (-1.3, 3.0):                                                                              # patas de apoyo
            c += [caja('llanta', .62, .26, .42, sx * 1.45, .95, z, bis=.04), caja('llanta', .26, .7, .26, sx * 1.75, .5, z, bis=.03), caja('negro', .5, .07, .5, sx * 1.75, .1, z, bis=.02)]
        c.append(caja('negro', .46, .1, 1.9, sx * 1.12, 1.2, 2.05, bis=.03))                               # guardabarros de atrás
    m, t = _lista(c, 'grua')
    L = PLUMA_L
    b = [caja('pintura', .6, .6, L * .62, 0, 0, -L * .31, bis=.05), caja('llanta', .42, .42, L * .45, 0, 0, -L * .76, bis=.035), caja('negro', .7, .56, .7, 0, 0, -L, bis=.07)]
    b += [caja('negro', .64, .64, .12, 0, 0, -z, bis=.02) for z in (.25, L * .3, L * .6)]
    for sx in (-1, 1): b += [caja('negro', .02, .3, L * .5, sx * .305, 0, -L * .31)]
    b.append(torno('cromo', [(-.2, .001), (-.2, .24), (-.14, .27), (-.14, .18), (.14, .18), (.14, .27), (.2, .24), (.2, .001)], 14, 0, -.05, -L))   # polea
    mb, tb = _lista(b, 'pluma')
    gc = [caja('negro', .9, .4, .9, 0, .95, 0, bis=.09), caja('pintura', .5, .3, .5, 0, 1.25, 0, bis=.06), torno('cromo', [(1.38, .001), (1.38, .1), (1.5, .1), (1.5, .001)], 10, 0, 0, 0, eje='y')]
    gc += [caja('cromo', .2, .12, .12, sx * .28, .8, sz * .36, bis=.02) for sx in (-1, 1) for sz in (-1, 1)]
    mg, tg = _lista(gc, 'garra')
    d = [caja('cromo', .14, .5, .2, 0, -.22, -.03, rx=-.12, bis=.03), caja('cromo', .14, .5, .19, 0, -.62, -.02, rx=.2, bis=.03), caja('cromo', .13, .13, .34, 0, -.9, .12, rx=-.25, bis=.03),
         torno('negro', [(-.09, .001), (-.09, .07), (.09, .07), (.09, .001)], 8, 0, 0, 0)]
    md, td = _lista(d, 'dedo')
    mr, tr = exportar(hacer_rueda(.55, .2))
    return {'malla': m, 'pluma': mb, 'garra': mg, 'dedo': md, 'rueda': mr, 'tris': t + tb + tg + td * 4, 'trisRueda': tr, 'radio': .55,
            'ruedas': [[sx * 1.1, .55, z] for z in (-2.5, 1.4, 2.7) for sx in (-1, 1)], 'patente': [[0, .76, -3.745], [0, 1.2, 3.745]], 'alto': 2.88}

def topadora():
    limpiar()
    c = []
    for sx in (-1, 1):
        c.append(caja('goma', .7, .92, 4.3, sx * 1.25, .46, .25, bis=.3))                                  # oruga
        for k in range(12):
            z = -1.55 + k * .33
            c += [caja('negro', .74, .05, .13, sx * 1.25, .93, z + .25 - .01), caja('negro', .74, .05, .13, sx * 1.25, -.005 + .02, z + .25)]
        c.append(caja('negro', .08, .34, 3.3, sx * 1.6, .46, .25, bis=.02))                                # bastidor de la oruga
        c.append(caja('pintura', .76, .07, 3.9, sx * 1.25, 1.0, .3, bis=.02))                              # guardabarros
        c.append(caja('faro', .3, .16, .05, sx * .6, 1.5, -2.265, bis=.02)); c.append(caja('stop', .26, .14, .05, sx * .62, 1.5, 2.265, bis=.02))
        c.append(caja('faro', .22, .14, .08, sx * .7, 3.05, -.12, bis=.02))
        for z in (.05, 1.75): c.append(caja('negro', .1, 1.4, .1, sx * .88, 2.5, z, bis=.02))              # parantes
        c.append(caja('vidrio', .03, 1.05, 1.6, sx * .88, 2.42, .9))
        c.append(caja('negro', .14, .05, .7, sx * 1.02, 1.5, .0))                                          # estribo
    c += [caja('pintura', 1.9, 1.0, 3.4, 0, 1.35, .55, bis=.09), caja('pintura', 1.7, .8, 1.5, 0, 1.25, -1.5, bis=.11), caja('pintura', 1.74, .1, 1.3, 0, 1.68, -1.5, bis=.035)]
    c += [caja('negro', 1.3, .56, .05, 0, 1.25, -2.245, bis=.015)] + [caja('cromo', 1.2, .035, .03, 0, 1.05 + k * .1, -2.275) for k in range(5)]   # parrilla
    c += [caja('negro', .05, .5, .9, sx * .86, 1.3, -1.5) for sx in (-1, 1)]                               # rejillas del motor
    c.append(torno('cromo', [(1.7, .001), (1.7, .075), (2.55, .075), (2.6, .1), (2.72, .1), (2.72, .001)], 12, .55, 0, -1.5, eje='y'))   # escape
    c.append(torno('negro', [(1.7, .001), (1.7, .14), (2.0, .14), (2.05, .1), (2.05, .001)], 12, -.5, 0, -1.3, eje='y'))                  # filtro de aire
    c += [caja('pintura', 2.04, .13, 1.98, 0, 3.22, .9, bis=.05), caja('vidrio', 1.7, 1.05, .03, 0, 2.42, .05), caja('vidrio', 1.7, 1.05, .03, 0, 2.42, 1.75)]
    c += [caja('tapizado', .62, .16, .6, 0, 1.93, 1.0, bis=.05), caja('tapizado', .62, .7, .14, 0, 2.3, 1.36, rx=-.1, bis=.05), caja('negro', .5, .5, .25, 0, 2.05, .25, bis=.05)]
    c += [caja('negro', .05, .5, .05, sx * .3, 2.1, .45, rx=.3) for sx in (-1, 1)]                         # palancas
    c += [caja('negro', .2, .9, .2, 0, .6, 2.55, bis=.03), caja('negro', .8, .2, .6, 0, 1.0, 2.5, bis=.04), caja('cromo', .14, .3, .14, 0, .12, 2.6, rx=.3, bis=.02)]   # escarificador
    m, t = _lista(c, 'topadora')
    b = [caja('pintura', 3.3, .5, .2, 0, .34, -.04, rx=-.22, bis=.03), caja('pintura', 3.3, .5, .2, 0, .78, 0, bis=.03), caja('pintura', 3.3, .46, .2, 0, 1.17, -.06, rx=.3, bis=.03),
         caja('cromo', 3.34, .14, .4, 0, .08, -.1, rx=-.15, bis=.02), caja('pintura', 3.3, .1, .3, 0, 1.36, -.02, bis=.03)]
    for sx in (-1, 1):
        b += [caja('pintura', .1, 1.3, .5, sx * 1.66, .72, -.14, bis=.03), caja('negro', .22, .3, 2.0, sx * 1.05, .55, 1.05, bis=.04), caja('cromo', .14, .14, 1.4, sx * .5, 1.15, .8, rx=-.5, bis=.03),
              caja('negro', .2, .9, .16, sx * 1.05, .7, .16, bis=.03)]
    b += [caja('negro', .08, 1.1, .12, x, .72, .13) for x in (-.5, .5)]
    mp, tp = _lista(b, 'pala')
    r = .34
    rd = [torno('llanta', [(-.03, .001), (-.03, r), (.03, r), (.03, r * .8), (.06, r * .74), (.06, r * .3), (.1, r * .26), (.1, .001)], 16)]
    for k in range(8):
        dn = caja('llanta', .06, .1, .11, 0, r + .02, 0, bis=.015); dn.matrix_world = Matrix.Rotation(k / 8 * math.tau, 4, 'X'); activo(dn); bpy.ops.object.transform_apply(rotation=True); rd.append(dn)
    for k in range(4):
        ag = caja('negro', .02, .12, .12, .065, r * .52, 0, bis=.02); ag.matrix_world = Matrix.Rotation((k + .5) / 4 * math.tau, 4, 'X'); activo(ag); bpy.ops.object.transform_apply(rotation=True); rd.append(ag)
    mr, tr = _lista(rd, 'rueda', 35)
    return {'malla': m, 'pala': mp, 'rueda': mr, 'tris': t + tp, 'trisRueda': tr, 'radio': r, 'fijas': 1,
            'ruedas': [[sx * 1.635, .46, z] for z in (-1.42, .25, 1.92) for sx in (-1, 1)], 'patente': [[0, .95, 2.82]], 'alto': 3.3}

# ---------- aviones y helicóptero: fuselaje por cortes a lo largo, alas con perfil, hélices y rotores aparte ----------
def fuse(mat, secs, seg=16, e=2.2):
    """secs = [(z, rx, ry, cy)] de la trompa a la cola; mat = nombre o función (seno del ángulo: 1 arriba, -1 abajo; z del medio) -> nombre"""
    V, C, Mt = [], [], []
    n = len(secs)
    for z, rx, ry, cy in secs:
        for k in range(seg):
            a = (k + .5) / seg * math.tau; c, sn = math.cos(a), math.sin(a)
            V.append((rx * math.copysign(abs(c) ** (2 / e), c), cy + ry * math.copysign(abs(sn) ** (2 / e), sn), z))
    for i in range(n - 1):
        for k in range(seg):
            k2 = (k + 1) % seg
            C.append((i * seg + k, i * seg + k2, (i + 1) * seg + k2, (i + 1) * seg + k))
            Mt.append(mat(math.sin((k + 1) / seg * math.tau), (secs[i][0] + secs[i + 1][0]) / 2) if callable(mat) else mat)
    C.append(tuple(range(seg))); Mt.append(Mt[0]); C.append(tuple((n - 1) * seg + k for k in range(seg))); Mt.append(Mt[-2])
    ob = objeto('fuse', V, C, Mt); soldar(ob, 0.00001)
    return ob

PERFIL = [(-.5, 0), (-.4, .4), (-.12, .5), (.5, .07), (.5, -.07), (-.12, -.42), (-.4, -.36)]
def ala(mat, secs, vertical=False, punta=None):
    """secs = [((x, y, z) del medio de la cuerda, cuerda, grosor)] de la raíz a la punta; vertical = deriva (el grosor va a lo ancho)"""
    V, C, Mt = [], [], []; n = len(PERFIL)
    for (x, y, z), c, t in secs:
        for dz, dy in PERFIL: V.append((x + dy * t, y, z + dz * c) if vertical else (x, y + dy * t, z + dz * c))
    for i in range(len(secs) - 1):
        for k in range(n):
            k2 = (k + 1) % n
            C.append((i * n + k, i * n + k2, (i + 1) * n + k2, (i + 1) * n + k)); Mt.append(punta if punta and i == len(secs) - 2 and len(secs) > 2 else mat)
    C.append(tuple(range(n))); Mt.append(mat); C.append(tuple((len(secs) - 1) * n + k for k in range(n))); Mt.append(punta or mat)
    ob = objeto('ala', V, C, Mt); soldar(ob, 0.00001)
    return ob

def alas(mat, secs, punta=None):   # las dos alas: secs para el lado +x
    esp = [((-p[0], p[1], p[2]), c, t) for p, c, t in secs]
    return [ala(mat, secs, punta=punta), ala(mat, esp, punta=punta)]

def rueda_av(x, z, alto, r=.36, w=.11, doble=False):
    o = []
    for dx in ((-w * 1.3, w * 1.3) if doble else (0,)):
        o.append(torno('goma', [(-w, .001, 'llanta'), (-w, r * .55, 'goma'), (-w, r * .8), (-w * .5, r), (w * .5, r), (w, r * .8), (w, r * .55, 'llanta'), (w, .001)], 14, x + dx, r, z))
    o.append(caja('cromo', .12 if alto > 1 else .09, alto, .12 if alto > 1 else .09, x, r + alto / 2, z, bis=.02))
    return o

def turbina(x, y, z0, z1, r, m='llanta'):
    L = z1 - z0
    return [torno(m, [(0, r * .78, 'cromo'), (L * .04, r * .93, 'cromo'), (L * .12, r), (L * .6, r), (L * .92, r * .7), (L, r * .5, 'negro'), (L * .8, .001)], 16, x, y, z0, eje='z'),
            torno('negro', [(L * .05, r * .8), (L * .1, .001)], 16, x, y, z0, eje='z'), torno('cromo', [(-L * .02, .001), (L * .06, r * .28), (L * .1, r * .3)], 10, x, y, z0, eje='z')]

def helice(largo, palas=2, cubo='cromo'):
    o = [torno(cubo, [(-.34, .001), (-.2, .1), (0, .15), (.12, .15), (.12, .001)], 12, eje='z')]
    for k in range(palas):
        b = caja('negro', .17, largo / 2, .035, 0, largo / 4 + .05, 0, ry=.4, bis=.012)
        b.matrix_world = Matrix.Rotation(k / palas * math.tau, 4, 'Y'); activo(b); bpy.ops.object.transform_apply(rotation=True); o.append(b)   # eje Y de Blender = -z del juego
    return o

def ventanillas(x, y, z0, z1, paso, giro, alto=.3, largo=.4):
    return [caja('cristal', .05, alto, largo, sx * x, y, z0 + k * paso, rz=-sx * giro, bis=.02) for sx in (-1, 1) for k in range(int((z1 - z0) / paso) + 1)]

def _av(piezas, nombre, extra, hel=None, grados=42, q=4096):   # q = pasos por metro al guardar (los aviones grandes no entran con 4096: ±8 m)
    m, t = _lista(piezas, nombre, grados, q)
    d = {'malla': m, 'tris': t, 'trisRueda': 0, 'q': q}; d.update(extra)
    if hel: d['helice'], th = _lista(hel, 'helice', 40, q); d['trisRueda'] = th
    return d

def avioneta():
    limpiar()
    def f(sn, z): return 'vidrio' if -2.05 < z < 0.3 and sn > .3 else 'franja' if (abs(sn + .15) < .2 and z > -3.3) or z < -3.45 else 'pintura'
    c = [fuse(f, [(-3.8, .1, .1, 1.6), (-3.72, .42, .42, 1.6), (-3.3, .56, .56, 1.6), (-2.2, .68, .7, 1.62), (-1.9, .7, .82, 1.72), (-1.2, .7, .86, 1.76), (0.1, .68, .84, 1.76), (0.5, .62, .68, 1.7), (1.4, .44, .46, 1.72), (3.3, .13, .2, 1.85), (3.6, .04, .08, 1.88)], 16, 2.6)]
    c += alas('pintura', [((0, 2.6, -.6), 1.7, .2), ((4.7, 2.62, -.6), 1.5, .16), ((5.25, 2.63, -.55), 1.3, .12)], 'franja')
    for sx in (-1, 1): c.append(caja('pintura', .07, 1.9, .16, sx * 1.42, 1.86, -.6, rz=sx * .98, bis=.02))                     # montantes
    c += alas('pintura', [((0, 1.9, 3.05), 1.1, .1), ((1.8, 1.9, 3.15), .7, .07)])
    c.append(ala('franja', [((0, 1.95, 3.0), 1.3, .1), ((0, 3.3, 3.35), .7, .06)], True))
    c += rueda_av(-1, -.6, .5) + rueda_av(1, -.6, .5) + rueda_av(0, -2.8, .55)
    for sx in (-1, 1): c.append(caja('pintura', .1, .08, .9, sx * .95, .42, -.62, bis=.03))
    c.append(torno('cromo', [(0, .001), (0, .05), (.9, .05), (.9, .001)], 8, .45, 1.05, -2.6, eje='z'))                          # escape
    return _av(c, 'avioneta', {'helices': [[0, 1.6, -3.86]], 'alto': 3.3}, helice(2.4))

def jet():
    limpiar()
    def f(sn, z): return 'cristal' if -5.25 < z < -4.3 and sn > .28 else 'franja' if -.42 < sn < -.12 and z > -5 else 'pintura'
    c = [fuse(f, [(-6.3, .04, .04, 1.75), (-6.0, .3, .3, 1.78), (-5.25, .62, .62, 1.84), (-4.3, .86, .88, 1.9), (-3, .9, .9, 1.9), (2.5, .9, .9, 1.9), (4, .7, .72, 2.0), (5.1, .3, .34, 2.2), (5.4, .06, .08, 2.25)], 18, 2.1)]
    c += ventanillas(.84, 2.3, -3.2, 1.6, .8, .45)
    c += alas('pintura', [((0, 1.3, .3), 3.0, .26), ((5.6, 1.45, 1.5), 1.3, .13), ((6.0, 1.9, 1.75), .8, .08)], 'franja')
    for sx in (-1, 1): c += turbina(sx * 1.38, 2.42, 2.2, 4.6, .46) + [caja('pintura', .5, .12, 1.2, sx * 1.0, 2.35, 3.4, bis=.03)]
    c.append(ala('franja', [((0, 2.6, 4.2), 2.2, .16), ((0, 4.75, 5.0), 1.3, .1)], True))
    c += alas('pintura', [((0, 4.75, 5.0), 1.3, .1), ((2.1, 4.78, 5.3), .7, .06)])
    c += rueda_av(-1.2, .8, .6) + rueda_av(1.2, .8, .6) + rueda_av(0, -4, .6)
    return _av(c, 'jet', {'alto': 4.8})

def linea():
    limpiar()
    def f(sn, z): return 'cristal' if -16.9 < z < -15.6 and .2 < sn < .75 else 'franja' if -.62 < sn < -.3 or (z > 12.5 and sn < -.3) else 'pintura'
    c = [fuse(f, [(-17.9, .1, .1, 3.0), (-17.6, .7, .7, 3.05), (-16.9, 1.25, 1.3, 3.2), (-15.6, 1.65, 1.75, 3.34), (-13.5, 1.8, 1.9, 3.4), (10, 1.8, 1.9, 3.4), (13.5, 1.5, 1.6, 3.7), (16.5, .8, .9, 4.2), (18, .2, .3, 4.5), (18.3, .05, .08, 4.55)], 20, 2.1)]
    c += ventanillas(1.74, 4.06, -13.5, 11.5, 1.0, .36, .36, .46)
    for sx in (-1, 1): c.append(caja('cristal', .05, 1.5, .8, sx * 1.8, 3.4, -14.6, bis=.05))                                  # puertas
    c += alas('pintura', [((0, 2.5, .2), 7.0, .7), ((6, 2.7, 1.6), 4.4, .44), ((13.2, 3.0, 3.6), 2.2, .22), ((14.0, 3.9, 4.1), 1.3, .12)], 'franja')
    for sx in (-1, 1): c += turbina(sx * 6, 1.55, -2.5, 1.2, .88) + [caja('pintura', .22, .7, 2.2, sx * 6, 2.3, .2, bis=.05)]
    c.append(ala('franja', [((0, 5.0, 14.0), 5.4, .4), ((0, 10.6, 16.9), 2.4, .2)], True))
    c += alas('pintura', [((0, 4.7, 15.4), 3.4, .3), ((5.0, 4.95, 16.8), 1.5, .14)])
    c += rueda_av(-2.4, 2.5, 1.3, .44, .14, True) + rueda_av(2.4, 2.5, 1.3, .44, .14, True) + rueda_av(0, -12.5, 1.3, .4, .12, True)
    c.append(caja('pintura', 3.9, .7, 6.5, 0, 2.2, 1.0, bis=.3))                                                               # carenado del ala
    return _av(c, 'linea', {'alto': 10.6}, grados=40, q=1024)

def carga():
    limpiar()
    def f(sn, z): return 'cristal' if -13.3 < z < -12.1 and .25 < sn < .8 else 'franja' if -.6 < sn < -.3 else 'pintura'
    c = [fuse(f, [(-13.9, .15, .15, 2.9), (-13.6, .9, .9, 2.95), (-13.0, 1.5, 1.55, 3.15), (-12.1, 1.9, 2.0, 3.32), (-10.5, 2.1, 2.1, 3.4), (8, 2.1, 2.1, 3.4), (11, 1.8, 1.75, 3.9), (14.5, 1.0, 1.0, 4.9), (15.7, .3, .4, 5.3), (15.9, .08, .1, 5.35)], 20, 2.4)]
    c += alas('techo', [((0, 5.75, -1), 4.6, .55), ((10, 5.75, -1), 3.6, .4), ((14.2, 5.75, -.9), 2.8, .3), ((15, 5.75, -.85), 2.4, .24)], 'franja')
    c.append(caja('techo', 3.2, .6, 5.4, 0, 5.5, -1, bis=.25))
    for x in (-10, -5, 5, 10): c += [torno('techo', [(0, .3, 'cromo'), (.25, .58), (.7, .64), (2.6, .6), (3.4, .3), (3.5, .001)], 14, x, 5.25, -4.25, eje='z')]
    c.append(ala('techo', [((0, 5.4, 12.6), 4.6, .4), ((0, 11.3, 13.7), 3.0, .26)], True))
    c += alas('pintura', [((0, 11.3, 13.7), 3.2, .28), ((5.5, 11.3, 14.0), 2.0, .16)], 'franja')
    for sx in (-1, 1):
        c.append(caja('techo', 1.2, 1.4, 6, sx * 2.4, 1.45, 1, bis=.42))
        c += rueda_av(sx * 2.4, 0, .5, .4, .14, True) + rueda_av(sx * 2.4, 2.2, .5, .4, .14, True)
    c += rueda_av(0, -10.5, 1.0, .4, .12, True)
    c.append(caja('negro', 3.0, .05, .05, 0, 2.2, 15.2))
    return _av(c, 'carga', {'helices': [[x, 5.25, -4.3] for x in (-10, -5, 5, 10)], 'alto': 11.4}, helice(3.3, 4), grados=40, q=1024)

def biplano():
    limpiar()
    def f(sn, z): return 'franja' if z < -2.2 else 'negro' if sn > .78 and -.15 < z < .85 else 'pintura'
    c = [fuse(f, [(-3.25, .3, .3, 1.5), (-3.15, .56, .56, 1.5), (-2.2, .6, .6, 1.5), (-1, .58, .6, 1.5), (-.15, .56, .58, 1.5), (.85, .5, .52, 1.52), (1.8, .32, .36, 1.62), (2.8, .1, .16, 1.72), (2.95, .03, .05, 1.74)], 16, 2.5)]
    c += alas('franja', [((0, 1.05, -.8), 1.4, .15), ((3.8, 1.12, -.8), 1.3, .12), ((4.0, 1.13, -.78), 1.0, .08)])
    c += alas('franja', [((0, 2.6, -1.0), 1.4, .15), ((3.8, 2.6, -1.0), 1.3, .12), ((4.0, 2.6, -.98), 1.0, .08)])
    for sx in (-1, 1):
        for sz in (-1.35, -.45): c.append(caja('negro', .06, 1.52, .1, sx * 3, 1.84, sz + (.1 if sz > -1 else 0), bis=.015))
        c.append(caja('negro', .03, 1.9, .03, sx * 3, 1.84, -.9, rx=.55))
        for sz in (-1.3, -.6): c.append(caja('negro', .05, .62, .08, sx * .42, 2.28, sz, rz=sx * -.2, bis=.012))
    c += alas('franja', [((0, 1.72, 2.5), 1.0, .08), ((1.5, 1.72, 2.6), .6, .05)])
    c.append(ala('pintura', [((0, 1.72, 2.5), 1.1, .08), ((0, 2.85, 2.8), .6, .05)], True))
    c.append(caja('vidrio', .7, .34, .03, 0, 2.18, -.2, rx=-.5))                                                               # parabrisas
    c += rueda_av(-.8, -1.2, .6) + rueda_av(.8, -1.2, .6) + rueda_av(0, 2.6, .25, .14, .05)
    for sx in (-1, 1): c.append(caja('franja', .16, .3, .9, sx * .8, .5, -1.2, bis=.07))                                        # carenados de las ruedas
    return _av(c, 'biplano', {'helices': [[0, 1.5, -3.3]], 'alto': 2.9}, helice(2.2))

def heli():
    limpiar()
    def f(sn, z): return 'vidrio' if z < -1.25 and sn > -.25 else 'franja' if sn < -.3 else 'pintura'
    c = [fuse(f, [(-3.25, .12, .1, -.25), (-3.1, .5, .42, -.2), (-2.5, .92, .8, -.05), (-1.25, 1.1, .95, 0), (.6, 1.1, .95, 0), (1.6, .9, .82, .08), (2.2, .5, .5, .3), (2.5, .26, .26, .42)], 18, 2.4)]
    c.append(fuse('pintura', [(2.3, .26, .26, .44), (6.3, .13, .14, .5), (6.6, .05, .06, .5)], 10, 2.2))
    c.append(ala('franja', [((0, .5, 6.1), 1.2, .1), ((0, 1.9, 6.5), .7, .06)], True)); c += alas('pintura', [((0, .5, 5.2), .6, .06), ((.8, .5, 5.25), .4, .04)])
    c.append(caja('pintura', 1.3, .55, 2.2, 0, 1.0, .3, bis=.2)); c.append(torno('cromo', [(1.1, .001), (1.1, .11), (1.48, .09), (1.48, .001)], 10, 0, 0, 0, eje='y'))   # motor y mástil
    for sx in (-1, 1):
        c.append(torno('negro', [(-1.95, .001), (-1.9, .07), (1.9, .07), (1.95, .001)], 8, sx * .95, -1.35, 0, eje='z')); c.append(caja('negro', .08, .08, .3, sx * .95, -1.27, -2.05, rx=.5))
        for z in (-1, 1): c.append(caja('negro', .08, .62, .1, sx * .9, -1.06, z, rz=sx * .12, bis=.02))
        c.append(caja('cristal', .04, .5, .8, sx * 1.1, .15, .2, bis=.05))
    m, t = _lista(c, 'heli')
    r = [torno('negro', [(.0, .001), (0, .16), (.34, .16), (.42, .08), (.42, .001)], 12, eje='y')]
    for k in range(4):
        b = caja('negro', 4.7, .05, .36, 2.55, .2, 0, rx=.06, bis=.015); b.matrix_world = Matrix.Rotation(k / 4 * math.tau, 4, 'Z'); activo(b); bpy.ops.object.transform_apply(rotation=True); r.append(b)
    mr, tr = _lista(r, 'rotor')
    q = [caja('negro', .05, 2.0, .2, 0, 0, 0, ry=.3, bis=.012), torno('cromo', [(-.08, .001), (-.08, .09), (.06, .09), (.06, .001)], 8)]
    mq, tq = _lista(q, 'cola')
    return {'malla': m, 'rotor': mr, 'cola': mq, 'tris': t + tq, 'trisRueda': tr, 'alto': 1.5}

# ---------- tren: carrocería de la locomotora y de los vagones en dos mallas (abajo y arriba, como el colectivo); el interior lo arma el juego ----------
# Coordenadas del vagón del juego: adelante = +z, piso en y = 0.62, ancho 4.2. La puerta (1,6 m, a los dos lados) va a 1,25 m de una punta.
T_X, T_CORTE = 2.13, 1.62
T_PERFIL = [(T_X, .45), (T_X, .62), (T_X, T_CORTE), (T_X, 1.74), (T_X, 2.68), (T_X, 2.96), (2.03, 3.16), (1.62, 3.37), (.86, 3.49), (0, 3.53)]
def vagon_tren(L, loco):
    limpiar()
    h = L / 2; pu = (-1 if loco else 1) * (h - 1.25); d0, d1 = pu - .8, pu + .8
    perfil = T_PERFIL + [(-x, y) for x, y in reversed(T_PERFIL[:-1])]; n = len(perfil); nb = len(T_PERFIL) - 1
    pil = [-h + .1 + k * 1.6 for k in range(int(L / 1.6) + 1)]
    zs = sorted(set([round(z, 3) for z in [-h, h, d0, d1, pu - .63, pu - .13, pu + .13, pu + .63] + [c + e for c in pil for e in (-.15, .15)] if -h <= z <= h]))
    def tira(arriba):
        V, C, Mt = [], [], []
        for z in zs:
            for x, y in perfil: V.append((x, y, z))
        for j in range(len(zs) - 1):
            zm = (zs[j] + zs[j + 1]) / 2; puerta = d0 < zm < d1
            for i in range(n - 1):
                b = i if i < nb else n - 2 - i          # banda: 0 zócalo, 1 chapa de abajo, 2 faja, 3 ventanas, 4 dintel, 5+ techo
                if b <= 1:
                    if arriba != (puerta and b == 1): continue
                    m = 'negro' if b == 0 else 'techo'
                else:
                    if not arriba: continue
                    if b == 3:
                        if puerta: m = 'cristal' if .13 < abs(zm - pu) < .63 else 'techo'
                        else: m = 'techo' if any(abs(zm - c) < .15 for c in pil) or abs(zm) > h - .25 else 'cristal'
                    else: m = 'techo' if b in (2, 4) else 'llanta'
                C.append((j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i)); Mt.append(m)
                if b == 1 and not arriba: Mt[-1] = 'pintura'
        usados = sorted(set(k for c in C for k in c)); mapa = {k: q for q, k in enumerate(usados)}
        return objeto('tira', [V[k] for k in usados], [tuple(mapa[k] for k in c) for c in C], Mt)
    ab, ar = [tira(False)], [tira(True)]
    for sx in (-1, 1):
        for z in (d0, d1): ar.append(caja('negro', .03, 2.1, .05, sx * (T_X + .005), 1.68, z))                    # marco de la puerta
        ar.append(caja('negro', .03, 2.1, .03, sx * (T_X + .005), 1.68, pu)); ar.append(caja('cromo', .05, .3, .04, sx * (T_X + .02), 1.55, pu + .1, bis=.012))
        ar.append(caja('negro', .03, .05, 1.6, sx * (T_X + .005), 2.72, pu))
    for sz in ((-1,) if loco else (-1, 1)):                                                                  # puntas con el paso al otro vagón
        for sx in (-1, 1):
            ab.append(caja('pintura', 1.5, 1.0, .1, sx * 1.36, 1.12, sz * (h - .0), bis=.02)); ar.append(caja('techo', 1.5, 1.72, .1, sx * 1.36, 2.48, sz * (h - .0), bis=.02))
            ar.append(caja('negro', .12, 2.3, .34, sx * .62, 1.8, sz * (h + .16), bis=.04))                        # fuelle
        ar.append(caja('negro', 1.36, .12, .34, 0, 3.0, sz * (h + .16), bis=.04)); ar.append(caja('techo', 4.2, .5, .1, 0, 3.2, sz * h, bis=.02))
        ab.append(caja('negro', 1.36, .06, .5, 0, .62, sz * (h + .16)))
    for z in ((-.6, 2.2) if loco else (-2.8, 2.4)): ar.append(caja('llanta', 1.9, .24, 2.2, 0, 3.6, z, bis=.07))                  # equipos del techo
    ar += [caja('llanta', .1, .1, L - 1.2, sx * 1.2, 3.52, 0) for sx in (-1, 1)]
    if loco:   # frente: trompa baja redondeada, parabrisas inclinado, faros y paragolpes amarillo
        ab += [caja('pintura', 4.26, 1.0, .14, 0, 1.12, h, bis=.03), caja('pintura', 3.9, .95, 1.0, 0, 1.1, h + .28, bis=.3), caja('franja', 4.3, .3, .5, 0, .66, h + .42, bis=.1), caja('negro', 1.5, .45, .5, 0, .32, h + .5, bis=.08)]
        for sx in (-1, 1):
            ab.append(torno('faro', [(.0, .17, 'cromo'), (.04, .2, 'cromo'), (.1, .2, 'cromo'), (.1, .15, 'faro'), (.12, .001)], 14, sx * 1.35, 1.2, h + .7, eje='z'))
            ab.append(caja('stop', .22, .1, .05, sx * 1.35, .92, h + .775, bis=.02))
            ar.append(caja('techo', .3, 1.1, .16, sx * 1.98, 2.24, h + .02, rx=.16, bis=.04))
        ar += [caja('cristal', 3.7, 1.02, .06, 0, 2.24, h + .0, rx=.16), caja('techo', 4.26, .46, .3, 0, 2.98, h - .12, bis=.1), caja('techo', 4.26, .14, .2, 0, 1.69, h + .06, bis=.04),
               caja('negro', .06, 1.02, .08, 0, 2.24, h + .02, rx=.16), caja('faro', .5, .14, .06, 0, 3.0, h + .04, bis=.03)]
        for sx in (-1, 1): ar.append(caja('negro', 1.4, .03, .04, sx * .8, 1.95, h + .1, rz=sx * .5))              # limpiaparabrisas
    m1, t1 = _lista(ab, 'abajo', 40); m2, t2 = _lista(ar, 'arriba', 40)
    return {'malla': m1, 'alto_malla': m2, 'tris': t1 + t2, 'trisRueda': 0}

def trenLoco(): return vagon_tren(8.4, True)
def trenCoche(): return vagon_tren(11.2, False)

if __name__ == '__main__':
    solo = [a for a in sys.argv[1:] if a in AUTOS]
    modelos = {}
    for k, dep in (('moto', False), ('motoDep', True)): AUTOS[k] = dep
    AUTOS['grua'] = grua; AUTOS['topadora'] = topadora
    for f in (avioneta, jet, linea, carga, biplano, heli, trenLoco, trenCoche): AUTOS[f.__name__] = f
    solo = [a for a in sys.argv[1:] if a in AUTOS]
    for k, P in AUTOS.items():
        if solo and k not in solo: continue
        modelos[k] = moto(P) if isinstance(P, bool) else P() if callable(P) else auto(P)
        print(k, 'triángulos:', modelos[k]['tris'], '+ rueda', modelos[k]['trisRueda'], 'x4', flush=True)
    for m in modelos.values(): m.pop('tris'); m.pop('trisRueda')
    if not solo or '--escribir' in sys.argv:
        with open(SALIDA, 'w') as f:
            f.write('/* Modelos hechos con Blender (nuevo/blender/modelos.py). No editar a mano. */\nwindow.MODELOS = ' + json.dumps(modelos, separators=(',', ':')) + ';\n')
        print('archivo:', os.path.getsize(SALIDA) // 1024, 'KB')
