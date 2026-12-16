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

MAT = ['pintura', 'vidrio', 'negro', 'cromo', 'faro', 'stop', 'interior', 'goma', 'llanta', 'tapizado']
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

def exportar(ob, q=4096):
    """malla -> grupos por material: posiciones (Int16, 1/q m), normales (Int8) e índices (Uint16), en ejes del juego"""
    me = ob.data
    me.calc_loop_triangles()
    cn = me.corner_normals
    grupos = {}
    for t in me.loop_triangles:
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
def hermite(P, t, tension=0.5):
    """curva que pasa por los puntos P (lista de arrays) en los parámetros 0..n-1"""
    n = len(P); i = min(int(math.floor(t)), n - 2); u = t - i
    d = lambda k: (P[min(k + 1, n - 1)] - P[max(k - 1, 0)]) * tension * (1 if 0 < k < n - 1 else 2)
    h00, h10, h01, h11 = 2*u**3 - 3*u**2 + 1, u**3 - 2*u**2 + u, -2*u**3 + 3*u**2, u**3 - u**2
    return h00 * P[i] + h10 * d(i) + h01 * P[i + 1] + h11 * d(i + 1)

def anillo_cerrado(P, r, tension=0.5):
    n = len(P); i = int(math.floor(r)) % n; u = r - math.floor(r)
    p0, p1, p2, p3 = P[(i - 1) % n], P[i], P[(i + 1) % n], P[(i + 2) % n]
    d1, d2 = (p2 - p0) * tension, (p3 - p1) * tension
    h00, h10, h01, h11 = 2*u**3 - 3*u**2 + 1, u**3 - 2*u**2 + u, -2*u**3 + 3*u**2, u**3 - u**2
    return h00 * p1 + h10 * d1 + h01 * p2 + h11 * d2


def auto_comun():
    limpiar()
    # estaciones de adelante hacia atrás: z, piso, medio ancho, altura del capó o cintura, cabina (0/1), techo, medio ancho del techo
    E = [
        dict(z=-2.20, yb=0.36, w=0.80, yt=0.79, g=0),   # 0 cara de adelante
        dict(z=-2.12, yb=0.27, w=0.90, yt=0.85, g=0),   # 1
        dict(z=-1.85, yb=0.24, w=0.945, yt=0.89, g=0),  # 2
        dict(z=-1.38, yb=0.24, w=0.95, yt=0.93, g=0),   # 3 eje delantero
        dict(z=-0.92, yb=0.24, w=0.95, yt=0.98, g=0),   # 4 base del parabrisas
        dict(z=-0.28, yb=0.24, w=0.95, yt=0.99, g=1, yr=1.77, wr=0.73),  # 5 arriba del parabrisas
        dict(z=0.55,  yb=0.24, w=0.95, yt=1.00, g=1, yr=1.81, wr=0.76),  # 6 parante del medio
        dict(z=1.50,  yb=0.24, w=0.95, yt=1.01, g=1, yr=1.78, wr=0.73),  # 7 fin del techo
        dict(z=2.00,  yb=0.26, w=0.94, yt=1.10, g=0),   # 8 base de la luneta
        dict(z=2.15,  yb=0.29, w=0.90, yt=1.00, g=0),   # 9
        dict(z=2.20,  yb=0.38, w=0.80, yt=0.90, g=0),   # 10 cara de atrás
    ]
    def medio(e):   # medio anillo, de abajo al medio hasta arriba al medio: 9 puntos (x, y)
        w, yb, yt = e['w'], e['yb'], e['yt']
        p = [(0, yb), (0.78 * w, yb), (0.985 * w, yb + 0.13), (w, yb + 0.36), (0.975 * w, yt - 0.05)]
        if e['g']:
            yr, wr = e['yr'], e['wr']
            p += [(0.93 * w, yt + 0.03), (wr + 0.035, yr - 0.14), (wr * 0.74, yr - 0.02), (0, yr)]
        else:
            p += [(0.89 * w, yt), (0.87 * w, yt + 0.012), (0.48 * w, yt + 0.04), (0, yt + 0.05)]
        return p
    AN = []
    for e in E:
        m = medio(e)
        full = m + [(-x, y) for x, y in m[-2:0:-1]]          # 16 puntos
        AN.append([np.array([x, y, e['z']]) for x, y in full])
    NR = 16
    def S(s, r):   # punto de la superficie: s = estación (0..10), r = vuelta del anillo (0..16)
        r = r % NR
        cols = [anillo_cerrado(AN[i], r) for i in range(len(AN))]
        return hermite(cols, s)

    # dónde se corta la malla (fracciones dentro de cada tramo): filas finas donde van marcos y parantes
    FR = [[0, .5], [0, .5], [0, .5], [0, .5], [0, .68], [0, .07, .5, .92], [0, .26], [0, .5]]
    rs = []
    for k in range(8): rs += [k + f for f in FR[k]]
    rs = rs + [8.0] + [16 - x for x in rs[:0:-1]]            # vuelta completa, espejada
    FS = [[0, .5], [0, .5], [0, .34, .67], [0, .34, .67], [0, .16, .5, .86], [0, .08, .5, .93], [0, .07, .5, .9], [0, .14, .5, .84], [0, .5], [0, .5]]
    ss = []
    for k in range(10): ss += [k + f for f in FS[k]]
    ss.append(10.0)

    def material(s, r):   # s, r = centro de la cara
        ra = r if r <= 8 else 16 - r       # mitad derecha / izquierda, 0 abajo .. 8 arriba
        if ra < 2: return 'negro'                                             # zócalo y piso
        if 4.68 < ra < 5: return 'cromo' if 4 < s < 8 else 'pintura'          # moldura de la cintura
        if 5 < ra < 6:                                                        # costado de la cabina
            if 4.16 < s < 5.93 or 6.07 < s < 7.5:
                return 'vidrio' if 5.07 < ra < 5.92 else 'negro'
            return 'pintura'
        if ra > 6:
            if 4.16 < s < 4.86: return 'vidrio' if ra > 6.26 else 'negro'     # parabrisas
            if 7.14 < s < 7.84: return 'vidrio' if ra > 6.26 else 'negro'     # luneta
        if s < 0.5 and 3 < ra < 4.68: return 'faro'
        if s > 9 and 3 < ra < 4.68: return 'stop'
        return 'pintura'

    V, C, M = [], [], []
    idx = {}
    def vert(p):
        V.append(tuple(p)); return len(V) - 1
    grid = [[vert(S(s, r)) for r in rs[:-1]] for s in ss]
    nr = len(rs) - 1
    for a in range(len(ss) - 1):
        for b in range(nr):
            b2 = (b + 1) % nr
            C.append((grid[a][b], grid[a + 1][b], grid[a + 1][b2], grid[a][b2]))
            M.append(material((ss[a] + ss[a + 1]) / 2, (rs[b] + rs[b + 1]) / 2))
    # tapas: anillos que se achican hacia el centro de la cara, apenas abombadas
    def tapa(a_fila, z_signo, frente):
        ring = [np.array(V[i]) for i in grid[a_fila]]
        c = np.array([0, (E[a_fila and 10]['yb'] + E[a_fila and 10]['yt']) / 2, ring[0][2]])
        prev = grid[a_fila]
        for esc, nom in ((0.62, 'a'), (0.25, 'b'), (0.0, 'c')):
            if esc:
                cur = [vert(c + (p - c) * esc + np.array([0, 0, z_signo * 0.025 * (1 - esc)])) for p in ring]
            else:
                cur = [vert(c + np.array([0, 0, z_signo * 0.03]))] * nr
            for b in range(nr):
                b2 = (b + 1) % nr
                q = (prev[b], cur[b], cur[b2], prev[b2]) if frente else (prev[b], prev[b2], cur[b2], cur[b])
                rm = (rs[b] + rs[b + 1]) / 2; ra = rm if rm <= 8 else 16 - rm
                if frente: m = 'faro' if nom == 'a' and 3 < ra < 4.68 else 'negro' if nom != 'a' or ra < 3 else 'pintura'
                else: m = 'stop' if nom == 'a' and 3 < ra < 4.68 else 'negro' if ra < 2 else 'pintura'
                C.append(q); M.append(m)
            prev = cur
    tapa(0, -1, True); tapa(len(ss) - 1, 1, False)
    # las caras de la grilla quedan mirando para adentro o para afuera según el orden: se corrige al soldar (recalc)
    casco = objeto('casco', V, C, M)
    soldar(casco)

    # pasarruedas: se cortan con un cilindro que atraviesa el auto (Blender: booleana exacta)
    RUEDA_R, RUEDA_Z, RUEDA_Y, RUEDA_X = 0.355, 1.38, 0.355, 0.845
    for z in (-RUEDA_Z, RUEDA_Z):
        cil = torno('negro', [(-1.3, 0.001), (-1.3, 0.435), (1.3, 0.435), (1.3, 0.001)], 28, 0, RUEDA_Y, z)
        bm = bmesh.new(); bm.from_mesh(cil.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(cil.data); bm.free()
        mod = casco.modifiers.new('arco', 'BOOLEAN'); mod.operation = 'DIFFERENCE'; mod.object = cil; mod.solver = 'EXACT'
        try: mod.material_mode = 'TRANSFER'
        except Exception: pass
        activo(casco); bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(cil)
    suavizar(casco, 40)

    piezas = [casco]
    # adentro: lo que se ve por los vidrios (techo y parantes por dentro, paredes, piso, tablero, butacas, volante)
    Vi, Ci, Mi = [], [], []
    for a in range(len(ss) - 1):
        sm = (ss[a] + ss[a + 1]) / 2
        if not 4 < sm < 8: continue
        for b in range(nr):
            rm = (rs[b] + rs[b + 1]) / 2; ra = rm if rm <= 8 else 16 - rm
            if ra < 5 or material(sm, rm) == 'vidrio': continue
            q = [S(ss[a], rs[b]), S(ss[a], rs[b + 1]), S(ss[a + 1], rs[b + 1]), S(ss[a + 1], rs[b])]
            c = sum(q) / 4
            n = len(Vi); Vi += [tuple(p + (np.array([0, 1.2, 0.5]) - p) * 0.012) for p in q]; Ci.append((n, n + 1, n + 2, n + 3)); Mi.append('interior')
    forro = objeto('forro', Vi, Ci, Mi); soldar(forro)
    bm = bmesh.new(); bm.from_mesh(forro.data)
    for f in bm.faces:   # que miren hacia adentro de la cabina
        c = f.calc_center_median(); hacia = Vector((0, -0.5, 1.2)) - c
        if f.normal.dot(hacia) < 0: f.normal_flip()
    bm.to_mesh(forro.data); bm.free(); suavizar(forro, 50); piezas.append(forro)
    def pared(x0, z0, x1, z1, y0, y1, m='interior'):   # mira hacia la izquierda de (x0,z0)->(x1,z1)
        return objeto('pared', [(x0, y0, z0), (x1, y0, z1), (x1, y1, z1), (x0, y1, z0)], [(0, 1, 2, 3)], [m])
    piezas += [pared(-0.87, 1.9, -0.87, -0.95, 0.4, 0.99), pared(0.87, -0.95, 0.87, 1.9, 0.4, 0.99),
               pared(-0.87, -0.95, 0.87, -0.95, 0.4, 0.99), pared(0.87, 1.9, -0.87, 1.9, 0.4, 1.06)]
    piezas.append(objeto('piso', [(-0.87, 0.42, -0.95), (-0.87, 0.42, 1.9), (0.87, 0.42, 1.9), (0.87, 0.42, -0.95)], [(0, 1, 2, 3)], ['interior']))
    piezas.append(caja('interior', 1.72, 0.3, 0.46, 0, 0.93, -0.74, bis=0.05))                       # tablero
    piezas.append(caja('negro', 0.5, 0.12, 0.2, -0.42, 1.08, -0.62, rx=0.3, bis=0.03))               # visera de los relojes
    piezas.append(caja('interior', 0.3, 0.34, 1.3, 0, 0.6, 0.15, bis=0.04))                          # consola del medio
    vol = torno('negro', [(0.0, 0.0)], 4)  # (se reemplaza abajo)
    bpy.data.objects.remove(vol)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.17, minor_radius=0.022, major_segments=16, minor_segments=6)
    vol = bpy.context.object
    for n in MAT: vol.data.materials.append(bpy.data.materials[n])
    for f in vol.data.polygons: f.material_index = MAT.index('negro')
    vol.matrix_world = Matrix.Translation(B((-0.42, 1.13, -0.47))) @ Matrix.Rotation(math.radians(68), 4, 'X')
    activo(vol); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); suavizar(vol, 60); piezas.append(vol)
    piezas.append(caja('negro', 0.05, 0.05, 0.3, -0.42, 1.06, -0.58, rx=-0.4))                       # columna del volante
    for sx in (-1, 1):                                                                               # butacas de adelante
        piezas.append(caja('tapizado', 0.5, 0.14, 0.56, sx * 0.42, 0.5, 0.26, bis=0.05))
        piezas.append(caja('tapizado', 0.48, 0.74, 0.13, sx * 0.42, 0.9, 0.62, rx=0.12, bis=0.05))
        piezas.append(caja('tapizado', 0.26, 0.2, 0.1, sx * 0.42, 1.4, 0.68, rx=0.12, bis=0.04))
    piezas.append(caja('tapizado', 1.5, 0.14, 0.5, 0, 0.54, 1.3, bis=0.05))                          # asiento de atrás
    piezas.append(caja('tapizado', 1.5, 0.7, 0.13, 0, 0.92, 1.66, rx=0.14, bis=0.05))
    piezas.append(caja('interior', 1.6, 0.04, 0.3, 0, 1.07, 1.86))                                   # bandeja de atrás

    # afuera: espejos, manijas, líneas de las puertas, parrilla, paragolpes, escape, limpiaparabrisas
    for sx in (-1, 1):
        piezas.append(caja('pintura', 0.2, 0.13, 0.11, sx * 1.05, 1.06, -0.72, ry=sx * -0.12, bis=0.035))
        piezas.append(caja('vidrio', 0.16, 0.09, 0.012, sx * 1.05, 1.06, -0.662, ry=sx * -0.12))
        piezas.append(caja('negro', 0.12, 0.04, 0.06, sx * 0.95, 1.01, -0.72))
        p = S(5.55, 4.3 if sx > 0 else 16 - 4.3)
        piezas.append(caja('cromo', 0.03, 0.035, 0.17, p[0] + sx * 0.012, p[1], p[2], bis=0.01))     # manija
    def linea(pts_sr, ancho=0.012, sale=0.004, m='negro'):   # cinta fina apoyada sobre la carrocería
        Vl, Cl = [], []
        for (s, r) in pts_sr:
            p = S(s, r); e = 0.01
            ts, tr = S(s + e, r) - S(s - e, r), S(s, r + e) - S(s, r - e)
            n = np.cross(ts, tr); n /= np.linalg.norm(n)
            if n.dot(p - np.array([0, 0.9, p[2]])) < 0: n = -n
            Vl.append(p + n * sale)
        V2, C2 = [], []
        for k, p in enumerate(Vl):
            t = Vl[min(k + 1, len(Vl) - 1)] - Vl[max(k - 1, 0)]; t /= np.linalg.norm(t)
            s, r = pts_sr[k]; e = 0.01
            n = np.cross(S(s + e, r) - S(s - e, r), S(s, r + e) - S(s, r - e)); n /= np.linalg.norm(n)
            lado = np.cross(t, n); lado /= np.linalg.norm(lado)
            V2 += [tuple(p - lado * ancho / 2), tuple(p + lado * ancho / 2)]
        for k in range(len(Vl) - 1):
            C2.append((2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2))
        ob = objeto('linea', V2, C2, [m] * len(C2))
        bm = bmesh.new(); bm.from_mesh(ob.data)
        for f in bm.faces:
            c = f.calc_center_median()
            if f.normal.dot(c - Vector((0, c.y, 0.9))) < 0: f.normal_flip()
        bm.to_mesh(ob.data); bm.free()
        return ob
    lin = lambda a, b, n=9: [a + (b - a) * k / (n - 1) for k in range(n)]
    for esp in (lambda r: r, lambda r: 16 - r):
        piezas.append(linea([(4.06, esp(r)) for r in lin(2.0, 4.9)]))                    # borde de adelante de la puerta
        piezas.append(linea([(6.0, esp(r)) for r in lin(2.0, 4.66)]))                    # borde de atrás de la puerta
        piezas.append(linea([(s, esp(2.02)) for s in lin(4.06, 6.0)]))                   # borde de abajo
        piezas.append(linea([(s, esp(5.02)) for s in lin(0.6, 4.0, 12)], ancho=0.008))   # junta del capó
    piezas.append(linea([(4.02, r) for r in lin(5.05, 10.95, 14)], ancho=0.03, m='negro'))   # rejilla al pie del parabrisas
    piezas.append(linea([(8.03, r) for r in lin(5.3, 10.7, 12)], ancho=0.01))                # junta del portón
    piezas.append(caja('negro', 1.0, 0.2, 0.05, 0, 0.57, -2.215, bis=0.02))                  # parrilla
    for y in (0.52, 0.57, 0.62): piezas.append(caja('cromo', 0.92, 0.014, 0.02, 0, y, -2.245))
    piezas.append(caja('negro', 1.5, 0.12, 0.08, 0, 0.36, -2.19, bis=0.03))                  # toma de aire de abajo
    piezas.append(caja('negro', 1.6, 0.14, 0.1, 0, 0.4, 2.185, bis=0.03))                    # paragolpes de atrás
    for sx in (-1, 1): piezas.append(caja('faro', 0.16, 0.05, 0.03, sx * 0.62, 0.37, -2.225, bis=0.012))   # antiniebla
    esc = torno('cromo', [(0, 0.028), (0, 0.04), (0.2, 0.04), (0.2, 0.028)], 10, 0.52, 0.3, 2.06, eje='z'); piezas.append(esc)
    for sx, ang in ((-0.3, 0.5), (0.3, 0.5)):                                                # limpiaparabrisas
        p = S(4.1, 8 - sx * 4)
        piezas.append(caja('negro', 0.5, 0.012, 0.022, sx - 0.06, 1.035, -0.83, ry=0.12, rz=0.02))
    piezas.append(caja('negro', 0.025, 0.13, 0.025, 0, 1.87, 1.25, rx=0.5))                  # antena
    piezas.append(caja('stop', 0.5, 0.03, 0.03, 0, 1.745, 1.62, bis=0.01))                   # tercera luz de freno

    for ob in piezas[1:]: suavizar(ob, 40)
    cuerpo = unir(piezas, 'comun')
    malla, tris = exportar(cuerpo)

    # rueda: cubierta con hombros redondeados + llanta de 5 rayos (eje a lo largo de x; el lado de afuera es +x)
    r, a = RUEDA_R, 0.115
    perfil = [(-a, r * 0.62, 'goma'), (-a, r * 0.9, 'goma'), (-a * 0.8, r * 0.975, 'goma'), (-a * 0.45, r, 'goma'), (a * 0.45, r, 'goma'), (a * 0.8, r * 0.975, 'goma'), (a, r * 0.9, 'goma'),
              (a, r * 0.66, 'llanta'), (a * 0.82, r * 0.62, 'negro'), (a * 0.25, r * 0.58, 'negro'), (a * 0.25, 0.001, 'negro')]
    cub = torno('goma', perfil, 20)
    partes = [cub]
    for k in range(5):
        ang = k / 5 * math.tau
        ray = caja('llanta', 0.035, r * 0.56, 0.062, a * 0.72, r * 0.33, 0, bis=0.012)
        ray.matrix_world = Matrix.Rotation(ang, 4, 'X'); activo(ray); bpy.ops.object.transform_apply(rotation=True); partes.append(ray)
    partes.append(torno('llanta', [(a * 0.6, 0.001), (a * 0.98, 0.001), (a * 0.98, 0.07), (a * 0.6, 0.085)], 10))
    partes.append(torno('negro', [(-a * 0.3, 0.19), (a * 0.2, 0.19), (a * 0.2, 0.001)], 14))    # disco de freno al fondo
    for ob in partes: suavizar(ob, 35)
    rueda = unir(partes, 'rueda')
    bm = bmesh.new(); bm.from_mesh(rueda.data)
    for f in bm.faces:
        if f.material_index == MAT.index('goma') or True:
            c = f.calc_center_median()
    bm.to_mesh(rueda.data); bm.free()
    mr, tr = exportar(rueda)
    return {'malla': malla, 'rueda': mr, 'tris': tris, 'trisRueda': tr,
            'ruedas': [[sx * RUEDA_X, RUEDA_Y, z] for z in (-RUEDA_Z, RUEDA_Z) for sx in (-1, 1)], 'radio': RUEDA_R,
            'patente': [[0, 0.44, -2.232], [0, 0.62, 2.228]], 'largo': 4.4}


if __name__ == '__main__':
    modelos = {'comun': auto_comun()}
    with open(SALIDA, 'w') as f:
        f.write('/* Modelos hechos con Blender (nuevo/blender/modelos.py). No editar a mano. */\nwindow.MODELOS = ' + json.dumps(modelos, separators=(',', ':')) + ';\n')
    for k, m in modelos.items():
        print(k, 'triángulos:', m['tris'], '+ rueda', m['trisRueda'], 'x4 | archivo:', os.path.getsize(SALIDA) // 1024, 'KB')
    if len(sys.argv) > 1:
        bpy.ops.wm.save_as_mainfile(filepath=sys.argv[1])
