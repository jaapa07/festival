"""Tabuleiro: Floresta dos Relogios.
Floresta encantada com arvores-relogio, cogumelos azuis/roxos, corujas e um riacho.
Grafo:
  * anel principal (sentido anti-horario, inicio no meio da borda sul);
  * Trilha da Colina (bifurcacao livre): sobe a colina do Grande Relogio e reencontra o anel no norte;
  * Trilha do Luar (atalho NOTURNO, aresta "night|key"): corta o meio da floresta de leste a oeste;
  * Tunel das Raizes (atalho NOTURNO, "night|key"): desce da colina direto para a Trilha do Luar.
Lojas: nos do tipo "stall" com tag "shop" (a regra do mapa abre a loja de dia e fecha a noite;
o motor trata o tipo "shop" antes das regras, por isso a loja noturna usa um tipo de passagem proprio).
Corujas: casas com tag "owl" mudam de efeito a noite (ver scripts/boards/floresta_relogios_rules.gd).
Uso: blender -b -P tools/blender/board_floresta_relogios.py
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
from mathutils import Matrix
from lib import *
from lib_props import *
from board_common import *

BID = "floresta_relogios"
reset()
L = Layout(BID)


# ---------------------------------------------------------------- utilitarios proprios
def catmull_closed(ctrl, per_seg=10):
    """Curva suave fechada (Catmull-Rom) passando pelos pontos de controle."""
    out = []
    n = len(ctrl)
    for i in range(n):
        p0, p1, p2, p3 = ctrl[(i - 1) % n], ctrl[i], ctrl[(i + 1) % n], ctrl[(i + 2) % n]
        for k in range(per_seg):
            t = k / per_seg
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in range(2)))
    return out


def catmull_open(ctrl, per_seg=10):
    pts = [ctrl[0]] + list(ctrl) + [ctrl[-1]]
    out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        for k in range(per_seg):
            t = k / per_seg
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in range(2)))
    out.append(ctrl[-1])
    return out


# colina do Grande Relogio (elipsoide achatado)
HILL_C = (1.4, 3.7)
HILL_R = (5.6, 3.5)
HILL_H = 0.75


def hill_z(x, y):
    dx = (x - HILL_C[0]) / HILL_R[0]
    dy = (y - HILL_C[1]) / HILL_R[1]
    d = dx * dx + dy * dy
    if d >= 1.0:
        return 0.0
    return max(0.0, (HILL_H + 0.05) * math.sqrt(1.0 - d) - 0.03)


def with_z(pts):
    return [(p[0], p[1], round(hill_z(p[0], p[1]), 3)) for p in pts]


def spinner(o, hub, clockwise=True):
    """Coloca a origem no eixo e, se clockwise, gira o objeto 180 graus (com a malha
    compensada) para que o giro positivo do BoardEnv seja no sentido horario visto de frente."""
    set_origin(o, hub)
    if clockwise:
        o.data.transform(Matrix.Rotation(math.pi, 4, "Z"))
        o.rotation_euler = (0, 0, math.pi)
    return o


def parent_keep(child, parent):
    bpy.context.view_layer.update()
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_world.inverted()


# ---------------------------------------------------------------- grafo
LOOP_CTRL = [(0, -7.6), (4.5, -7.9), (8.8, -7.0), (11.4, -4.2), (11.8, -0.5), (11.6, 3.2), (9.8, 6.6), (5.5, 8.2),
             (0.5, 8.6), (-4.5, 8.4), (-8.6, 7.2), (-11.3, 4.4), (-11.9, 0.5), (-11.4, -3.6), (-8.8, -6.6), (-4.6, -7.8)]
loop_pts = sample_polyline(catmull_closed(LOOP_CTRL, 12), 1.7, closed=True)
N = len(loop_pts)
loop = L.chain("L", with_z(loop_pts), ["blue"] * N)
L.link(loop[-1], loop[0])
L.nodes[loop[0]]["type"] = "start"
L.start = loop[0]


def set_type(ids, pt, typ, tag=None):
    k = L.nearest(ids, pt)
    L.nodes[k]["type"] = typ
    if typ == "crystal_spot" and k not in L.crystal_spots:
        L.crystal_spots.append(k)
    if tag:
        L.nodes[k]["tags"].append(tag)
    return k


# entradas e saidas das trilhas (precisam ficar como casas comuns)
e_moon = L.nearest(loop, (11.8, -1.7))
x_moon = L.nearest(loop, (-11.75, -2.1))
e_hill = L.nearest(loop, (11.7, 2.6))
x_hill = L.nearest(loop, (-3.4, 8.5))

# tipos do anel (escritos a mao por posicao)
loop_types = [
    ((2.0, -7.7), "blue"), ((3.4, -7.8), "red"), ((5.0, -7.9), "crystal_spot"), ((6.3, -7.7), "event"),
    ((7.6, -7.4), "blue"), ((8.8, -7.0), "stall"), ((10.2, -5.8), "lucky"), ((11.2, -4.4), "blue"),
    ((11.6, -3.0), "red"), ((11.8, 0.5), "crystal_spot"), ((11.7, 1.4), "item"), ((11.0, 4.6), "red"),
    ((10.2, 5.9), "blue"), ((9.0, 7.0), "duel"), ((7.6, 7.7), "blue"), ((6.2, 8.1), "red"), ((4.8, 8.3), "event"),
    ((3.4, 8.45), "blue"), ((2.0, 8.55), "crystal_spot"), ((0.6, 8.6), "unlucky"), ((-0.8, 8.6), "blue"),
    ((-2.2, 8.55), "item"), ((-4.9, 8.35), "blue"), ((-6.2, 8.0), "red"), ((-7.5, 7.6), "stall"),
    ((-8.8, 7.1), "event"), ((-10.0, 6.0), "blue"), ((-11.0, 4.8), "lucky"), ((-11.5, 3.4), "blue"),
    ((-11.8, 2.0), "crystal_spot"), ((-11.9, 0.6), "red"), ((-11.8, -0.8), "blue"), ((-11.3, -3.4), "event"),
    ((-10.6, -4.9), "bank"), ((-9.6, -6.0), "blue"), ((-8.4, -6.8), "unlucky"), ((-7.0, -7.4), "blue"),
    ((-5.6, -7.7), "red"), ((-4.2, -7.8), "item"), ((-2.8, -7.75), "blue"), ((-1.4, -7.7), "duel"),
]
used = set([loop[0], e_moon, x_moon, e_hill, x_hill])
for pt, typ in loop_types:
    k = L.nearest(loop, pt)
    if k in used:
        continue
    used.add(k)
    L.nodes[k]["type"] = typ
    if typ == "crystal_spot":
        L.crystal_spots.append(k)
    if typ == "stall":
        L.nodes[k]["tags"].append("shop")
# corujas no anel (de noite mudam o efeito)
for pt in [(11.6, -3.0), (10.2, 5.9), (-6.2, 8.0), (-11.9, 0.6), (-9.6, -6.0), (2.0, -7.7)]:
    k = L.nearest(loop, pt)
    if L.nodes[k]["type"] in ("blue", "red"):
        L.nodes[k]["tags"].append("owl")

# Trilha da Colina (livre): sobe a colina e reencontra o anel ao norte
hill_ctrl = [(10.3, 2.7), (7.4, 3.0), (4.3, 2.3), (1.4, 2.0), (-1.6, 2.5), (-3.3, 4.4), (-3.4, 6.9)]
hill_pts = sample_polyline(catmull_open(hill_ctrl, 10), 1.65)
hill_types = ["blue", "event", "blue", "lucky", "crystal_spot", "blue", "item", "red", "blue", "duel", "blue", "blue", "event"]
while len(hill_types) < len(hill_pts):
    hill_types.insert(-2, "blue")
hill_types = hill_types[:len(hill_pts)]
hill = L.chain("H", with_z(hill_pts), hill_types, close_to=x_hill)
L.link(e_hill, hill[0])
for k in hill:
    L.nodes[k]["tags"].append("hill")

# Trilha do Luar (noite): corta o centro de leste a oeste, cruzando o riacho
moon_ctrl = [(10.3, -1.6), (7.0, -2.5), (3.8, -1.7), (0.8, -1.4), (-2.4, -2.3), (-5.5, -1.9), (-8.4, -1.5), (-10.4, -2.0)]
moon_pts = sample_polyline(catmull_open(moon_ctrl, 10), 1.65)
moon_types = ["blue", "blue", "event", "blue", "item", "blue", "lucky", "blue", "blue", "red", "blue", "event", "blue", "blue", "blue"]
while len(moon_types) < len(moon_pts):
    moon_types.insert(-3, "blue")
moon_types = moon_types[:len(moon_pts)]
moon = L.chain("M", with_z(moon_pts), moon_types, close_to=x_moon)
L.link(e_moon, moon[0], cond="night|key")
for j, k in enumerate(moon):
    L.nodes[k]["tags"].append("moonpath")
    if L.nodes[k]["type"] == "blue" and j % 2 == 0:
        L.nodes[k]["tags"].append("owl")

# Tunel das Raizes (noite): da colina para a Trilha do Luar
root_from = L.nearest(hill, (1.4, 2.0))
root_to = L.nearest(moon, (1.2, -1.4))
if L.nodes[root_from]["type"] == "crystal_spot":
    root_from = L.order[L.order.index(root_from) + 1]
L.link(root_from, root_to, cond="night|key")
roots = []

# predio do banco (fora do anel)
for k in loop:
    n = L.nodes[k]
    if n["type"] == "bank":
        p = n["pos"]
        d = math.hypot(p[0], p[1]) or 1
        n["deco"] = (p[0] / d * 1.9, p[1] / d * 1.9, 0.0)

counted = sum(1 for k in L.nodes if L.nodes[k]["type"] not in ("start", "shop", "crystal_spot", "junction", "station", "stall", "dock", "gate"))
print("FLORESTA nos=%d contam=%d loop=%d hill=%d moon=%d cristais=%s" % (len(L.nodes), counted, N, len(hill), len(moon), L.crystal_spots))

L.write({
    "flyover": [[[-18, 10, 15], [0, 0, 0]], [[-4, 4, 4], [3, 1, -4]], [[14, 8, 6], [0, 0, 0]], [[0, 17, 15], [0, 0, 0]]],
    "overview": [[0, 25, 17], [0, 0, -0.5]],
    "env": {"sky_top": "#3F8FE0", "sky_horizon": "#BDE6C8", "ground": "#9CCFB0", "sun": [-48, -30], "sun_color": "#FFF1D6",
            "sun_energy": 1.1, "ambient": [], "fog": "#B9DDBF", "fog_density": 0.002, "saturation": 1.15,
            "ambient_energy": 0.5, "exposure": 0.86, "water_deep": "#2F86C9", "water_shallow": "#7FE0E8"},
})

# ---------------------------------------------------------------- materiais da floresta
M_BARK = mat("bark", "#7A4E2E", 0.85)
M_BARK_D = mat("bark_dark", "#5C3A22", 0.85)
M_FACE = mat("clock_face", "#FFF6E5", 0.5)
M_BRASS = mat("brass", "#E5B54A", 0.3, 0.8)
M_HAND = mat("clock_hand", "#3B2A4A", 0.4)
M_STEM = mat("mush_stem", "#F3E6D0", 0.7)
M_LEAF = [mat("leaf_f1", "#3FA535", 0.6), mat("leaf_f2", "#2E8B57", 0.6), mat("leaf_f3", "#5DCB4A", 0.6), mat("leaf_f4", "#2A9D7A", 0.6)]
MUSH_COLS = ["#3A7BFF", "#7A4FFF", "#2EB7E8", "#9B5CFF", "#4F5BFF"]


# ---------------------------------------------------------------- construtores proprios
def clock_face(name, c, r, numerals=True):
    """Mostrador voltado para -Y (frente) com centro c."""
    x, y, z = c
    parts = [cyl(name + "_face", (x, y, z), r, 0.06, M_FACE, 28, rot=(math.pi / 2, 0, 0)),
             torus(name + "_rim", (x, y - 0.03, z), r, r * 0.08, M_BRASS, rot=(math.pi / 2, 0, 0), seg=28, mseg=8)]
    if numerals:
        for k in range(12):
            a = k * math.pi / 6
            big = k % 3 == 0
            parts.append(box(name + "_tick", (x + math.sin(a) * r * 0.78, y - 0.04, z + math.cos(a) * r * 0.78),
                             (r * (0.1 if big else 0.06), 0.02, r * (0.18 if big else 0.1)), M_HAND, 0.005, rot=(0, a, 0)))
    return join(parts, name)


def clock_hands(name, c, r, idx, ang_h=1.0):
    """Ponteiro dos minutos (spin_*blade*, gira no BoardEnv) e das horas (dyn_hour_*, girado pela regra)."""
    x, y, z = c
    mh = join([box(name + "_m", (x, y - 0.07, z + r * 0.36), (r * 0.08, 0.02, r * 0.72), M_HAND, 0.01),
               sphere(name + "_hub", (x, y - 0.08, z), r * 0.09, (1, 0.5, 1), M_BRASS, 10, 6)], "spin_clock_blade_%d" % idx)
    spinner(mh, (x, y - 0.07, z))
    hh = box("dyn_hour_%d" % idx, (x, y - 0.09, z + r * 0.24), (r * 0.12, 0.02, r * 0.48), mat("hand_hour", "#C9654A", 0.4), 0.01)
    set_origin(hh, (x, y - 0.09, z))
    hh.rotation_euler = (0, ang_h, 0)
    return mh, hh


CLOCK_IDX = [0]


def clock_tree(name, loc, s=1.0, leaf=0, face_h=1.1):
    """Arvore-relogio: tronco grosso com mostrador na frente e copa em camadas."""
    x, y, z = loc
    parts = [cone(name + "_trunk", (x, y, z + 0.9 * s), 0.42 * s, 0.3 * s, 1.8 * s, M_BARK, 14)]
    for k in range(5):
        a = k * 2 * math.pi / 5 + 0.3
        parts.append(tube(name + "_root%d" % k, [(x + math.cos(a) * 0.25 * s, y + math.sin(a) * 0.25 * s, z + 0.35 * s),
                                                  (x + math.cos(a) * 0.55 * s, y + math.sin(a) * 0.55 * s, z + 0.08 * s),
                                                  (x + math.cos(a) * 0.75 * s, y + math.sin(a) * 0.75 * s, z - 0.05)], 0.08 * s, M_BARK_D))
    lm = M_LEAF[leaf % 4]
    parts.append(sphere(name + "_crown", (x, y, z + 2.25 * s), 0.95 * s, (1, 1, 0.8), lm, 18, 12))
    parts.append(sphere(name + "_crown2", (x + 0.55 * s, y + 0.15 * s, z + 1.95 * s), 0.6 * s, (1, 1, 0.85), lm, 14, 10))
    parts.append(sphere(name + "_crown3", (x - 0.55 * s, y + 0.1 * s, z + 2.0 * s), 0.62 * s, (1, 1, 0.85), lm, 14, 10))
    parts.append(sphere(name + "_crown4", (x, y + 0.2 * s, z + 2.8 * s), 0.55 * s, (1, 1, 0.9), lm, 14, 10))
    join(parts, name)
    fc = (x, y - 0.38 * s, z + face_h * s)
    clock_face(name + "_dial", fc, 0.36 * s)
    i = CLOCK_IDX[0]
    CLOCK_IDX[0] += 1
    clock_hands("clk%d" % i, fc, 0.36 * s, i, 0.6 + i * 0.9)


def mushroom(name, loc, s=1.0, col="#3A7BFF", glow=False, tilt=0.0):
    """Cogumelo de chapeu liso azul/roxo (sem pintas), com lamelas claras."""
    x, y, z = loc
    em = col if glow else None
    cap = mat("mcap_" + col + ("_g" if glow else ""), col, 0.35, emit=em, emit_strength=0.8)
    parts = [cyl(name + "_stem", (x, y, z + 0.25 * s), 0.09 * s, 0.5 * s, M_STEM, 12),
             sphere(name + "_cap", (x, y, z + 0.52 * s), 0.3 * s, (1, 1, 0.55), cap, 18, 10),
             cyl(name + "_gill", (x, y, z + 0.47 * s), 0.27 * s, 0.03 * s, mat("mgill", "#D9D0FF", 0.6), 18),
             torus(name + "_ring", (x, y, z + 0.38 * s), 0.1 * s, 0.025 * s, M_STEM, seg=14, mseg=6)]
    o = join(parts, name)
    o.rotation_euler = (tilt, 0, 0)
    return o


def mush_cluster(name, loc, s=1.0, k=0, glow=True):
    x, y, z = loc
    offs = [(0, 0, 1.0), (0.28, 0.12, 0.65), (-0.24, 0.18, 0.55), (0.1, -0.26, 0.45)]
    objs = []
    for j, (dx, dy, sc) in enumerate(offs):
        objs.append(mushroom(name + "_%d" % j, (x + dx * s, y + dy * s, z), sc * s, MUSH_COLS[(k + j) % len(MUSH_COLS)], glow))
    return join(objs, name)


def mushroom_house(name, loc, s=1.0, cap="#5A4FE0", door="#8A5A35", rot=0.0):
    """Casinha num cogumelo gigante (chapeu azul/roxo, sem pintas)."""
    x, y, z = loc
    parts = [cyl(name + "_body", (x, y, z + 0.55 * s), 0.55 * s, 1.1 * s, mat("mh_wall", "#F6EBD6", 0.7), 20, bevel=0.03),
             sphere(name + "_cap", (x, y, z + 1.25 * s), 0.95 * s, (1, 1, 0.55), mat("mcap_" + cap, cap, 0.35), 24, 12),
             cyl(name + "_gill", (x, y, z + 1.12 * s), 0.85 * s, 0.05 * s, mat("mgill", "#D9D0FF", 0.6), 24),
             box(name + "_door", (x, y - 0.53 * s, z + 0.3 * s), (0.3 * s, 0.08, 0.55 * s), mat("door_" + door, door, 0.6), 0.04),
             sphere(name + "_knob", (x + 0.08 * s, y - 0.58 * s, z + 0.3 * s), 0.03 * s, (1, 1, 1), M_BRASS, 8, 6)]
    for sx in (-1, 1):
        parts.append(cyl(name + "_win", (x + sx * 0.32 * s, y - 0.45 * s, z + 0.72 * s), 0.11 * s, 0.06, mat("win_warm", "#FFE9A0", 0.2, emit="#FFD86B", emit_strength=1.2), 14, rot=(math.pi / 2, 0, 0)))
        parts.append(torus(name + "_wf", (x + sx * 0.32 * s, y - 0.48 * s, z + 0.72 * s), 0.11 * s, 0.02 * s, M_BARK, rot=(math.pi / 2, 0, 0), seg=14, mseg=6))
    parts.append(cyl(name + "_chim", (x + 0.4 * s, y + 0.2 * s, z + 1.7 * s), 0.07 * s, 0.4 * s, M_BARK, 10))
    o = join(parts, name)
    o.rotation_euler = (0, 0, rot)
    return o


def owl(name, loc, s=1.0, body="#8A5A35", belly="#E8C27A", idx=0):
    """Coruja num poste. Olhos abertos (dyn_owleye_open_i) e fechados (dyn_owleye_shut_i) sao filhos do corpo."""
    x, y, z = loc
    post = cyl(name + "_post", (x, y, z + 0.4 * s), 0.12 * s, 0.8 * s, M_BARK_D, 10)
    bm = mat("owl_" + body, body, 0.7)
    parts = [sphere(name + "_body", (x, y, z + 1.05 * s), 0.26 * s, (1, 0.9, 1.15), bm, 16, 10),
             sphere(name + "_belly", (x, y - 0.11 * s, z + 1.0 * s), 0.19 * s, (1, 0.6, 1.1), mat("owlb_" + belly, belly, 0.7), 14, 8),
             sphere(name + "_head", (x, y, z + 1.42 * s), 0.22 * s, (1.1, 0.95, 0.9), bm, 16, 10),
             cone(name + "_beak", (x, y - 0.2 * s, z + 1.38 * s), 0.04 * s, 0.0, 0.08 * s, mat("beak_o", "#FFB23F", 0.4), 8, rot=(math.pi / 2 + 0.3, 0, 0))]
    for sx in (-1, 1):
        parts.append(cone(name + "_ear", (x + sx * 0.13 * s, y, z + 1.62 * s), 0.06 * s, 0.0, 0.14 * s, bm, 8, rot=(0, sx * 0.35, 0)))
        parts.append(sphere(name + "_wing", (x + sx * 0.23 * s, y + 0.02 * s, z + 1.02 * s), 0.12 * s, (0.5, 0.9, 1.4), mat("owlw", "#6B4226", 0.7), 10, 8))
        parts.append(sphere(name + "_foot", (x + sx * 0.08 * s, y - 0.08 * s, z + 0.8 * s), 0.05 * s, (1, 1.4, 0.5), mat("beak_o", "#FFB23F", 0.4), 8, 6))
    parts.append(cyl(name + "_cap", (x, y, z + 0.8 * s), 0.16 * s, 0.04 * s, M_BARK, 12))
    body_o = join([post] + parts, "sway_owl_%d" % idx)
    eyes_open = []
    eyes_shut = []
    for sx in (-1, 1):
        ex = x + sx * 0.085 * s
        eyes_open.append(cyl(name + "_eye", (ex, y - 0.18 * s, z + 1.45 * s), 0.075 * s, 0.03, mat("owl_eye", "#FFF6C0", 0.3, emit="#FFE94A", emit_strength=1.5), 14, rot=(math.pi / 2, 0, 0)))
        eyes_open.append(cyl(name + "_pupil", (ex, y - 0.2 * s, z + 1.45 * s), 0.035 * s, 0.02, mat("owl_pupil", "#2A1A30", 0.3), 10, rot=(math.pi / 2, 0, 0)))
        eyes_shut.append(box(name + "_lid", (ex, y - 0.19 * s, z + 1.44 * s), (0.11 * s, 0.02, 0.022 * s), mat("owl_lid", "#3B2A1E", 0.6), 0.008))
    eo = join(eyes_open, "dyn_owleye_open_%d" % idx)
    es = join(eyes_shut, "dyn_owleye_shut_%d" % idx)
    parent_keep(eo, body_o)
    parent_keep(es, body_o)
    return body_o


def squirrel(name, loc, s=1.0, rot=0.0, col="#D9822B"):
    x, y, z = loc
    m = mat("sq_" + col, col, 0.7)
    parts = [sphere(name + "_body", (x, y, z + 0.18 * s), 0.14 * s, (0.9, 1.1, 1.2), m, 12, 8),
             sphere(name + "_head", (x, y - 0.08 * s, z + 0.36 * s), 0.1 * s, (1, 1, 1), m, 12, 8),
             sphere(name + "_belly", (x, y - 0.1 * s, z + 0.17 * s), 0.08 * s, (1, 0.6, 1.2), mat("sq_belly", "#FFE3B8", 0.7), 10, 6),
             sphere(name + "_nut", (x, y - 0.17 * s, z + 0.24 * s), 0.05 * s, (1, 1, 1.2), mat("acorn", "#9A6A3A", 0.6), 8, 6),
             tube(name + "_tail", [(x, y + 0.1 * s, z + 0.1 * s), (x, y + 0.25 * s, z + 0.3 * s), (x, y + 0.2 * s, z + 0.5 * s), (x, y + 0.08 * s, z + 0.55 * s)], 0.07 * s, m)]
    for sx in (-1, 1):
        parts.append(cone(name + "_ear", (x + sx * 0.05 * s, y - 0.07 * s, z + 0.47 * s), 0.03 * s, 0.0, 0.06 * s, m, 6))
        parts.append(sphere(name + "_eye", (x + sx * 0.04 * s, y - 0.17 * s, z + 0.38 * s), 0.018 * s, (1, 1, 1), mat("eye_black", "#1E1424", 0.2), 8, 6))
    o = join(parts, name)
    o.rotation_euler = (0, 0, rot)
    return o


def snail(name, loc, s=1.0, shell="#9B5CFF", rot=0.0):
    x, y, z = loc
    parts = [sphere(name + "_foot", (x, y, z + 0.05 * s), 0.1 * s, (2.2, 0.8, 0.5), mat("snail_body", "#BFE3A0", 0.6), 12, 8),
             sphere(name + "_head", (x - 0.2 * s, y, z + 0.12 * s), 0.06 * s, (1, 1, 1.2), mat("snail_body", "#BFE3A0", 0.6), 10, 6),
             torus(name + "_shell", (x + 0.03 * s, y, z + 0.17 * s), 0.09 * s, 0.06 * s, mat("shell_" + shell, shell, 0.4), rot=(math.pi / 2, 0, 0), seg=16, mseg=8),
             sphere(name + "_shellc", (x + 0.03 * s, y, z + 0.17 * s), 0.06 * s, (1, 0.9, 1), mat("shell_" + shell, shell, 0.4), 10, 6)]
    for sy in (-1, 1):
        parts.append(tube(name + "_ant", [(x - 0.22 * s, y + sy * 0.02 * s, z + 0.16 * s), (x - 0.27 * s, y + sy * 0.05 * s, z + 0.26 * s)], 0.008 * s, mat("snail_body", "#BFE3A0", 0.6)))
    o = join(parts, name)
    o.rotation_euler = (0, 0, rot)
    return o


def butterfly(name, loc, s=1.0, col="#7FD8FF"):
    x, y, z = loc
    wm = mat("bfly_" + col, col, 0.4, emit=col, emit_strength=0.3)
    parts = [sphere(name + "_body", (x, y, z), 0.025 * s, (1, 4, 1), mat("bfly_body", "#2A1A30"), 8, 6)]
    for sx in (-1, 1):
        parts.append(sphere(name + "_w1", (x + sx * 0.09 * s, y - 0.03 * s, z + 0.02 * s), 0.08 * s, (1, 0.9, 0.12), wm, 10, 6, rot=(0, sx * 0.4, 0)))
        parts.append(sphere(name + "_w2", (x + sx * 0.07 * s, y + 0.06 * s, z + 0.01 * s), 0.055 * s, (1, 0.9, 0.12), wm, 10, 6, rot=(0, sx * 0.4, 0)))
    return join(parts, name)


def fern(name, loc, s=1.0, col="#2E8B57"):
    x, y, z = loc
    m = mat("fern_" + col, col, 0.6)
    parts = []
    for k in range(7):
        a = k * 2 * math.pi / 7
        parts.append(sphere(name + "_f%d" % k, (x + math.cos(a) * 0.22 * s, y + math.sin(a) * 0.22 * s, z + 0.14 * s), 0.25 * s, (1, 0.28, 0.06), m, 10, 6, rot=(0, -0.55, a)))
    return join(parts, name)


def gear(name, loc, r=0.5, teeth=10, col="#C9A24A", thick=0.12, rot=(0, 0, 0)):
    x, y, z = loc
    m = mat("gear_" + col, col, 0.35, 0.7)
    parts = [cyl(name + "_disc", (x, y, z), r, thick, m, 24),
             cyl(name + "_hub", (x, y, z), r * 0.25, thick * 1.6, mat("gear_hub", "#5A4636", 0.4, 0.5), 12)]
    for k in range(teeth):
        a = k * 2 * math.pi / teeth
        parts.append(box(name + "_t", (x + math.cos(a) * (r + 0.07), y + math.sin(a) * (r + 0.07), z), (0.16, r * 0.28, thick), m, 0.02, rot=(0, 0, a)))
    for k in range(4):
        a = k * math.pi / 2 + 0.4
        parts.append(cyl(name + "_hole", (x + math.cos(a) * r * 0.6, y + math.sin(a) * r * 0.6, z + thick * 0.4), r * 0.15, thick * 0.3, mat("gear_hub", "#5A4636", 0.4, 0.5), 10))
    o = join(parts, name)
    o.rotation_euler = rot
    return o


def grandfather_clock(name, loc, s=1.0, col="#8A4F2A", rot=0.0, idx=0):
    x, y, z = loc
    wood = mat("gfc_" + col, col, 0.6)
    parts = [box(name + "_base", (x, y, z + 0.25 * s), (0.5 * s, 0.35 * s, 0.5 * s), wood, 0.04),
             box(name + "_body", (x, y, z + 0.95 * s), (0.38 * s, 0.3 * s, 0.9 * s), wood, 0.04),
             box(name + "_glass", (x, y - 0.155 * s, z + 0.95 * s), (0.26 * s, 0.02, 0.7 * s), mat("gfc_glass", "#BFE8FF", 0.1, emit="#BFE8FF", emit_strength=0.2), 0.01),
             box(name + "_head", (x, y, z + 1.65 * s), (0.52 * s, 0.36 * s, 0.5 * s), wood, 0.05),
             cone(name + "_top", (x, y, z + 2.0 * s), 0.34 * s, 0.0, 0.25 * s, mat("gfc_roof", "#5A4FE0", 0.5), 4, rot=(0, 0, math.pi / 4))]
    join(parts, name)
    pend = join([cyl(name + "_rod", (x, y - 0.17 * s, z + 1.05 * s), 0.012 * s, 0.5 * s, M_BRASS, 6),
                 cyl(name + "_bob", (x, y - 0.17 * s, z + 0.8 * s), 0.07 * s, 0.03, M_BRASS, 14, rot=(math.pi / 2, 0, 0))], "sway_pendulum_%d" % idx)
    set_origin(pend, (x, y - 0.17 * s, z + 1.3 * s))
    fc = (x, y - 0.19 * s, z + 1.65 * s)
    clock_face(name + "_dial", fc, 0.18 * s, numerals=False)
    i = CLOCK_IDX[0]
    CLOCK_IDX[0] += 1
    clock_hands("clk%d" % i, fc, 0.18 * s, i, 2.0)


def hourglass(name, loc, s=1.0):
    x, y, z = loc
    wood = mat("hg_wood", "#8A5A35", 0.6)
    parts = [cyl(name + "_b", (x, y, z + 0.04 * s), 0.3 * s, 0.08 * s, wood, 16),
             cyl(name + "_t", (x, y, z + 0.96 * s), 0.3 * s, 0.08 * s, wood, 16),
             cone(name + "_g1", (x, y, z + 0.28 * s), 0.22 * s, 0.03 * s, 0.4 * s, mat("hg_glass", "#CFF6FF", 0.05, alpha=0.6), 16),
             cone(name + "_g2", (x, y, z + 0.72 * s), 0.03 * s, 0.22 * s, 0.4 * s, mat("hg_glass", "#CFF6FF", 0.05, alpha=0.6), 16),
             cone(name + "_sand", (x, y, z + 0.16 * s), 0.18 * s, 0.05 * s, 0.16 * s, mat("hg_sand", "#9DF3FF", 0.4, emit="#6FE0FF", emit_strength=0.8), 16)]
    for k in range(3):
        a = k * 2 * math.pi / 3
        parts.append(cyl(name + "_post", (x + math.cos(a) * 0.25 * s, y + math.sin(a) * 0.25 * s, z + 0.5 * s), 0.025 * s, 0.9 * s, wood, 8))
    return join(parts, name)


def stump(name, loc, r=0.4, h=0.4, top="#E8C27A"):
    x, y, z = loc
    return join([cyl(name + "_s", (x, y, z + h / 2), r, h, M_BARK, 14),
                 cyl(name + "_top", (x, y, z + h + 0.005), r * 0.92, 0.02, mat("stump_" + top, top, 0.7), 14),
                 torus(name + "_ring", (x, y, z + h + 0.02), r * 0.5, 0.012, mat("stump_ring", "#C99A5A", 0.7), seg=16, mseg=4)], name)


def log(name, a, b, r=0.22):
    return join([tube(name + "_l", [a, b], r, M_BARK),
                 cyl(name + "_e1", a, r * 0.95, 0.02, mat("stump_#E8C27A", "#E8C27A", 0.7), 14, rot=(0, math.pi / 2, math.atan2(b[1] - a[1], b[0] - a[0])))], name)


def lantern_post(name, loc, h=1.4, idx=0, col="#FFE9A0"):
    """Poste torto de galho com lanterna (dyn_lantern_i: a regra acende uma luz a noite)."""
    x, y, z = loc
    parts = [tube(name + "_pole", [(x, y, z), (x + 0.05, y, z + h * 0.6), (x + 0.2, y, z + h), (x + 0.4, y, z + h + 0.05)], 0.045, M_BARK_D),
             cyl(name + "_base", (x, y, z + 0.05), 0.12, 0.1, M_BARK_D, 10)]
    join(parts, name)
    lan = join([cyl(name + "_glass", (x + 0.4, y, z + h - 0.18), 0.09, 0.2, mat("lantern_glow", col, 0.2, emit=col, emit_strength=2.5), 8),
                cone(name + "_cap", (x + 0.4, y, z + h - 0.04), 0.12, 0.02, 0.1, mat("iron", "#3A3550", 0.4, 0.6), 8),
                cyl(name + "_bot", (x + 0.4, y, z + h - 0.3), 0.08, 0.04, mat("iron", "#3A3550", 0.4, 0.6), 8)], "dyn_lantern_%d" % idx)
    set_origin(lan, (x + 0.4, y, z + h - 0.18))
    return lan


def vine_gate(name, a, b, h=1.1):
    """Arco de cipos espinhosos que fecha uma trilha durante o dia (dyn_vines_*)."""
    ax, ay, az = a
    bx, by, bz = b
    m = mat("vine", "#2E7D3A", 0.6)
    parts = []
    for k in range(4):
        t = k / 3.0
        px, py = ax + (bx - ax) * t, ay + (by - ay) * t
        parts.append(tube(name + "_v%d" % k, [(px, py, az), (px + 0.1, py, az + h * 0.5), (px - 0.05, py, az + h)], 0.05, m))
    for zz in (0.35, 0.75):
        parts.append(tube(name + "_h%d" % int(zz * 10), [(ax, ay, az + zz), ((ax + bx) / 2, (ay + by) / 2, az + zz + 0.12), (bx, by, bz + zz)], 0.045, m))
    for k in range(6):
        t = (k + 0.5) / 6
        parts.append(sphere(name + "_leaf%d" % k, (ax + (bx - ax) * t, ay + (by - ay) * t, az + 0.2 + (k % 3) * 0.3), 0.1, (1.3, 0.5, 0.8), mat("leaf_f3", "#5DCB4A", 0.6), 8, 6))
        parts.append(sphere(name + "_bud%d" % k, (ax + (bx - ax) * t + 0.05, ay + (by - ay) * t, az + 0.45 + (k % 2) * 0.4), 0.05, (1, 1, 1), mat("bud", "#B07CFF", 0.4), 8, 6))
    o = join(parts, name)
    set_origin(o, ((ax + bx) / 2, (ay + by) / 2, az))
    return o


def node_xyz(k):
    return tuple(L.nodes[k]["pos"])


def side_of(k, dist=1.0, flip=False):
    """Ponto ao lado da casa (perpendicular ao caminho)."""
    n = L.nodes[k]
    p = n["pos"]
    nxt = L.nodes[n["next"][0]]["pos"]
    dx, dy = nxt[0] - p[0], nxt[1] - p[1]
    d = math.hypot(dx, dy) or 1
    sx, sy = -dy / d, dx / d
    if flip:
        sx, sy = -sx, -sy
    return (p[0] + sx * dist, p[1] + sy * dist, hill_z(p[0] + sx * dist, p[1] + sy * dist))


def _seg_dist(p, a, b):
    ax, ay, bx, by = a[0], a[1], b[0], b[1]
    vx, vy = bx - ax, by - ay
    L2 = vx * vx + vy * vy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - ax) * vx + (p[1] - ay) * vy) / L2))
    return math.hypot(p[0] - (ax + vx * t), p[1] - (ay + vy * t))


def free(x, y, r=0.85, label=""):
    """Confere se um prop decorativo fica longe do caminho (evita tampar casas)."""
    for k in L.order:
        a = L.nodes[k]["pos"]
        for nx in L.nodes[k]["next"]:
            if _seg_dist((x, y), a, L.nodes[nx]["pos"]) < r:
                print("CONFLITO", label, (x, y), "caminho", k, nx)
                return False
    return True


# ---------------------------------------------------------------- terreno
CREEK_X = [(-5.2, 11.5), (-5.6, 8.4), (-5.0, 5.0), (-5.6, 1.5), (-5.4, -1.9), (-4.8, -5.0), (-5.4, -7.7), (-5.0, -11.5)]
creek = catmull_open(CREEK_X, 8)
CW = 0.85  # meia largura do riacho


def creek_x(y):
    best = min(creek, key=lambda p: abs(p[1] - y))
    return best[0]


# contorno do planalto (organico) dividido pelo riacho
outline = catmull_closed([(0, -10.2), (7, -10.4), (12.3, -9.0), (14.3, -5), (14.6, 0.5), (14.0, 6), (11.4, 9.8), (5, 11.2),
                          (-1, 11.4), (-7.5, 10.8), (-12.6, 8.8), (-14.6, 3.5), (-14.7, -2.5), (-13.2, -7.6), (-7.5, -10.2)], 6)


def split_outline(pts, east=True):
    out = []
    for (x, y) in pts:
        cx = creek_x(y)
        if east:
            out.append((max(x, cx + CW), y))
        else:
            out.append((min(x, cx - CW), y))
    # remove pontos repetidos na margem
    clean = []
    for p in out:
        if not clean or math.dist(p, clean[-1]) > 0.05:
            clean.append(p)
    return clean


east_pts = split_outline(outline, True)
west_pts = split_outline(outline, False)
ground_poly("ground_east", east_pts, 0.0, 1.6, top="#4FB548", side="#7A4E2E", bevel=0.1)
ground_poly("ground_west", west_pts, 0.0, 1.6, top="#4FB548", side="#7A4E2E", bevel=0.1)
# camada de raizes/terra mais escura embaixo (profundidade do diorama)
ground_poly("ground_under", [(x * 1.03, y * 1.03) for (x, y) in outline], -1.5, 1.4, top="#5C3A22", side="#4A2E1A", bevel=0.12)
# leito e agua do riacho
bed = [(p[0] - CW - 0.1, p[1]) for p in creek] + [(p[0] + CW + 0.1, p[1]) for p in reversed(creek)]
ground_poly("creek_bed", bed, -0.55, 0.9, top="#3D7FA8", side="#5C3A22", bevel=0.04)
water_plane("creek", [(p[0] - CW - 0.05, p[1]) for p in creek] + [(p[0] + CW + 0.05, p[1]) for p in reversed(creek)], -0.3, "#3FA0E0")
# lagoa no sul do riacho, fora do tabuleiro
water_plane("pond", [(-5.0 + math.cos(a / 16 * 2 * math.pi) * 2.6, -12.2 + math.sin(a / 16 * 2 * math.pi) * 1.4) for a in range(16)], -0.9, "#3FA0E0")
for k in range(9):
    a = k * 0.7
    rock("bank_rock_%d" % k, (-5.0 + math.cos(a) * 2.8, -12.2 + math.sin(a) * 1.6, -1.1), 0.7, col="#8F8A9A")
# pedras nas margens do riacho
for k, y in enumerate([10.6, 9.6, 6.2, 4.0, 2.6, 0.2, -3.4, -5.6, -9.4, -10.4]):
    cx = creek_x(y)
    side = 1 if k % 2 else -1
    rock("creek_rock_%d" % k, (cx + side * (CW + 0.15), y, -0.15), 0.55 + (k % 3) * 0.15, col=["#9A96A6", "#B9B2A8", "#7E8C9A"][k % 3])

# colina do Grande Relogio
hill_mesh = sphere("hill", (HILL_C[0], HILL_C[1], -0.05), 1.0, (HILL_R[0], HILL_R[1], HILL_H + 0.05), mat("grass_hill", "#5DCB4A", 0.75), 40, 16)
# canteiro de flores na colina
for k, (x, y) in enumerate([(-0.4, 4.6), (3.6, 4.9), (5.2, 3.9), (-2.2, 3.6)]):
    bush("hill_bush_%d" % k, (x, y, hill_z(x, y) - 0.05), "#2E8B57", 0.9, flowers=["#9DF3FF", "#B07CFF", "#FFE94A", "#FF8AD8"][k])

# estrada de terra sob as casas
L.road("road", col="#D9B98A", edge="#9A6A3A", width=1.0)

# pontes sobre o riacho (anel norte, anel sul) e passarela de toras da Trilha do Luar
for nm, y in (("bridge_n", 8.45), ("bridge_s", -7.75)):
    cx = creek_x(y)
    bridge(nm, (cx - 1.4, y, 0.02), (cx + 1.4, y, 0.02), width=1.3, col="#9A6A3A", arch=0.22)
cxm = creek_x(-1.95)
log("moon_log_a", (cxm - 1.3, -1.6, -0.1), (cxm + 1.3, -1.6, -0.1), 0.2)
log("moon_log_b", (cxm - 1.3, -2.3, -0.1), (cxm + 1.3, -2.3, -0.1), 0.2)
box("moon_planks", (cxm, -1.95, 0.05), (2.6, 1.1, 0.08), mat("plank_#B87A4B", "#B87A4B", 0.7), 0.02)

# ---------------------------------------------------------------- Grande Relogio na colina
gx, gy = 1.6, 5.4
gz = hill_z(gx, gy) - 0.1
big = [cone("great_trunk", (gx, gy, gz + 1.6), 1.0, 0.7, 3.2, M_BARK, 20)]
for k in range(7):
    a = k * 2 * math.pi / 7 + 0.2
    big.append(tube("great_root%d" % k, [(gx + math.cos(a) * 0.6, gy + math.sin(a) * 0.6, gz + 0.8),
                                         (gx + math.cos(a) * 1.3, gy + math.sin(a) * 1.1, gz + 0.15),
                                         (gx + math.cos(a) * 1.8, gy + math.sin(a) * 1.4, gz - 0.15)], 0.16, M_BARK_D))
for k, (dx, dy, dz, r) in enumerate([(0, 0, 4.2, 1.9), (1.3, 0.3, 3.6, 1.2), (-1.4, 0.2, 3.7, 1.25), (0.2, 0.6, 5.0, 1.2), (0.8, -0.4, 4.6, 0.9), (-0.9, -0.3, 4.7, 0.9)]):
    big.append(sphere("great_crown%d" % k, (gx + dx, gy + dy, gz + dz), r, (1, 0.95, 0.8), M_LEAF[k % 4], 22, 14))
big.append(box("great_door", (gx, gy - 0.98, gz + 0.45), (0.55, 0.12, 0.9), mat("door_#5A4FE0", "#5A4FE0", 0.6), 0.1))
big.append(torus("great_door_arch", (gx, gy - 1.0, gz + 0.85), 0.3, 0.06, M_BRASS, rot=(math.pi / 2, 0, 0)))
join(big, "great_clock_tree")
fc = (gx, gy - 0.92, gz + 2.0)
clock_face("great_dial", fc, 0.75)
i = CLOCK_IDX[0]
CLOCK_IDX[0] += 1
clock_hands("clk%d" % i, fc, 0.75, i, 2.6)
# disco do dia/noite no topo (a regra gira 180 graus: sol <-> lua)
dial_c = (gx, gy - 0.6, gz + 6.4)
dd = [cyl("dn_disc", dial_c, 0.9, 0.1, mat("dn_sky_day", "#7EC8FF", 0.5), 32, rot=(math.pi / 2, 0, 0)),
      torus("dn_rim", (dial_c[0], dial_c[1] - 0.05, dial_c[2]), 0.9, 0.07, M_BRASS, rot=(math.pi / 2, 0, 0)),
      sphere("dn_sun", (dial_c[0], dial_c[1] - 0.08, dial_c[2] + 0.48), 0.28, (1, 0.4, 1), mat("dn_sun", "#FFD23F", 0.3, emit="#FFC83D", emit_strength=1.2), 16, 8)]
for k in range(8):
    a = k * math.pi / 4
    dd.append(cone("dn_ray%d" % k, (dial_c[0] + math.sin(a) * 0.4, dial_c[1] - 0.08, dial_c[2] + 0.48 + math.cos(a) * 0.4), 0.06, 0.0, 0.14, mat("dn_sun", "#FFD23F", 0.3, emit="#FFC83D", emit_strength=1.2), 6, rot=(0, a, 0)))
dd.append(cyl("dn_night", (dial_c[0], dial_c[1] - 0.06, dial_c[2] - 0.42), 0.62, 0.02, mat("dn_sky_night", "#2A2E7A", 0.5), 24, rot=(math.pi / 2, 0, 0)))
dd.append(sphere("dn_moon", (dial_c[0], dial_c[1] - 0.09, dial_c[2] - 0.48), 0.26, (1, 0.4, 1), mat("dn_moon", "#F4F1FF", 0.3, emit="#DDE6FF", emit_strength=1.0), 16, 8))
dd.append(sphere("dn_moon_cut", (dial_c[0] + 0.12, dial_c[1] - 0.12, dial_c[2] - 0.42), 0.2, (1, 0.4, 1), mat("dn_sky_night", "#2A2E7A", 0.5), 14, 8))
for k, (dx, dz) in enumerate([(-0.45, -0.25), (0.42, -0.2), (-0.2, -0.7), (0.3, -0.62)]):
    dd.append(sphere("dn_star%d" % k, (dial_c[0] + dx, dial_c[1] - 0.08, dial_c[2] + dz), 0.05, (1, 0.5, 1), mat("dn_star", "#FFF6C0", 0.3, emit="#FFF6C0", emit_strength=2.0), 8, 6))
dial = join(dd, "dyn_daynight_dial")
set_origin(dial, dial_c)
cyl("dn_post", (gx, gy - 0.4, gz + 5.6), 0.08, 1.0, M_BRASS, 10)
# engrenagens deitadas na colina (giram)
gear("spin_gear_0", (4.6, 5.6, hill_z(4.6, 5.6) + 0.02), 0.45, 9, "#C9A24A")
gear("spin_gear_1", (-1.3, 5.4, hill_z(-1.3, 5.4) + 0.02), 0.35, 8, "#B88A2B")

# ---------------------------------------------------------------- arvores-relogio e floresta
clock_trees = [(-9.0, 9.4, 1.0, 0), (6.6, 10.0, 1.1, 1), (13.2, 5.2, 1.0, 2), (-13.2, -5.6, 1.05, 3), (8.0, -9.4, 0.95, 1),
               (-7.8, 2.6, 0.9, 2), (6.6, 0.4, 0.85, 3)]
for k, (x, y, s, lf) in enumerate(clock_trees):
    if not free(x, y, 1.15, 'clocktree'): continue
    clock_tree("clocktree_%d" % k, (x, y, hill_z(x, y)), s, lf)
# arvores de fundo (pinheiros e copas redondas, com tons de floresta)
bg = [(-13.6, 7.6, "pine"), (-12.0, 9.8, "round"), (-4.0, 10.6, "pine"), (-1.6, 11.0, "round"), (2.8, 10.9, "pine"), (9.6, 9.8, "pine"),
      (12.6, 8.2, "round"), (14.0, 2.0, "pine"), (14.0, -2.2, "round"), (13.6, -7.4, "pine"), (10.8, -9.6, "round"), (2.6, -10.1, "pine"),
      (-2.0, -10.0, "round"), (-9.4, -9.6, "pine"), (-12.0, -8.8, "round"), (-14.2, -1.0, "pine"), (-14.0, 1.8, "round"), (-14.1, 5.0, "pine"),
      (-8.4, -4.0, "round"), (8.6, -4.6, "pine"), (4.6, -4.8, "round"), (-2.0, -4.6, "pine"), (-8.6, 4.4, "pine"), (8.8, 4.6, "round")]
for k, (x, y, kind) in enumerate(bg):
    if not free(x, y, 1.0, 'tree'): continue
    tree("sway_tree_%d" % k, (x, y, hill_z(x, y)), kind, 1.6 if kind == "pine" else 1.5, leaf=["#2E8B57", "#3FA535", "#2A9D7A", "#5DCB4A"][k % 4], trunk="#7A4E2E", s=1.0 + (k % 3) * 0.18)

# cogumelos azuis/roxos (aglomerados que pulsam e grandes isolados)
clusters = [(-3.0, -5.0), (3.2, -5.6), (9.8, -3.0), (-9.6, 1.0), (-7.2, 5.6), (4.4, 6.9), (-1.6, 7.0), (12.9, -0.6), (-13.0, 3.0),
            (-2.8, 0.4), (5.4, -0.2), (-1.0, -9.2), (6.0, -9.1), (12.4, 7.0), (-12.4, -3.2)]
for k, (x, y) in enumerate(clusters):
    if not free(x, y, 0.8, 'cluster'): continue
    mush_cluster("glow_mush_%d" % k, (x, y, hill_z(x, y)), 0.9 + (k % 3) * 0.2, k)
for k, (x, y, s) in enumerate([(-6.9, -4.3, 1.8), (8.4, 1.2, 1.6), (-10.0, 8.0, 1.7), (10.6, -8.4, 1.5), (-3.2, 10.2, 1.6)]):
    if not free(x, y, 1.0, 'giant'): continue
    mushroom("giant_mush_%d" % k, (x, y, hill_z(x, y)), s, MUSH_COLS[k % len(MUSH_COLS)], False)

# lojas noturnas (casas-cogumelo) ao lado das casas de loja; persianas fecham a noite
shop_nodes = [k for k in loop if "shop" in L.nodes[k]["tags"]]
for i, k in enumerate(shop_nodes):
    p = L.nodes[k]["pos"]
    d = math.hypot(p[0], p[1]) or 1
    hx, hy = p[0] + p[0] / d * 2.0, p[1] + p[1] / d * 2.0
    rot = math.atan2(-p[1], -p[0]) + math.pi / 2  # porta voltada para a casa
    mushroom_house("shop_house_%d" % i, (hx, hy, 0.0), 1.25, cap=["#3A7BFF", "#7A4FFF"][i], rot=rot)
    # placa de loja (bolsa de moedas) e persianas
    ox, oy = math.cos(rot - math.pi / 2), math.sin(rot - math.pi / 2)
    sign = join([cyl("shop_sign_post_%d" % i, (hx + ox * 1.1 + oy * 0.7, hy + oy * 1.1 - ox * 0.7, 0.6), 0.04, 1.2, M_BARK_D, 8),
                 box("shop_sign_%d" % i, (hx + ox * 1.1 + oy * 0.7, hy + oy * 1.1 - ox * 0.7, 1.15), (0.55, 0.06, 0.38), mat("shop_sign", "#2ED3C6", 0.5), 0.04),
                 sphere("shop_sign_bag_%d" % i, (hx + ox * 1.14 + oy * 0.7, hy + oy * 1.14 - ox * 0.7, 1.15), 0.12, (1, 0.5, 1), mat("shop_bag", "#FFF6E5", 0.5), 12, 8)], "shop_sign_%d" % i)
    sh = []
    for sx in (-1, 1):
        sh.append(box("shutter_%d" % i, (hx + ox * 0.62 + math.cos(rot) * sx * 0.4, hy + oy * 0.62 + math.sin(rot) * sx * 0.4, 0.9),
                      (0.34, 0.06, 0.34), mat("shutter", "#3B2A4A", 0.6), 0.03, rot=(0, 0, rot)))
    sh.append(box("shutter_door_%d" % i, (hx + ox * 0.7, hy + oy * 0.7, 0.38), (0.42, 0.06, 0.7), mat("shutter", "#3B2A4A", 0.6), 0.03, rot=(0, 0, rot)))
    sh.append(sphere("shutter_moon_%d" % i, (hx + ox * 0.76, hy + oy * 0.76, 0.5), 0.1, (1, 0.4, 1), mat("dn_moon", "#F4F1FF", 0.3, emit="#DDE6FF", emit_strength=1.0), 12, 8, rot=(0, 0, rot)))
    so = join(sh, "dyn_shutter_%d" % i)
    set_origin(so, (hx + ox * 0.7, hy + oy * 0.7, 0.0))

# corujas ao lado das casas marcadas
owl_nodes = [k for k in L.order if "owl" in L.nodes[k]["tags"]]
for i, k in enumerate(owl_nodes):
    sp = side_of(k, 0.95, flip=(L.nodes[k]["pos"][1] < -6 or "moonpath" in L.nodes[k]["tags"] and i % 2 == 0))
    owl("owl_%d" % i, sp, 0.75 + (i % 3) * 0.08, body=["#8A5A35", "#6B5A8A", "#A0703F", "#5A6A8A"][i % 4], idx=i)
print("corujas:", len(owl_nodes))

# cipos que fecham as trilhas noturnas de dia; cogumelos-lua que crescem a noite
mp0 = L.nodes[moon[0]]["pos"]
vine_gate("dyn_vines_0", (mp0[0] + 0.6, mp0[1] + 0.7, 0.0), (mp0[0] + 0.6, mp0[1] - 0.7, 0.0))
rp0 = L.nodes[root_from]["pos"]
rp1 = L.nodes[root_to]["pos"]
rmx, rmy = (rp0[0] + rp1[0]) / 2, (rp0[1] * 0.35 + rp1[1] * 0.65)
vine_gate("dyn_vines_1", (rmx - 0.7, rmy, hill_z(rmx, rmy)), (rmx + 0.7, rmy, hill_z(rmx, rmy)))
# arco de raizes do tunel
rx, ry = (rp0[0] + rp1[0]) / 2, (rp0[1] + rp1[1]) / 2
join([tube("root_arch_%d" % j, [(rx - 0.85, ry + j * 0.35, 0.0), (rx - 0.6, ry + j * 0.35, 1.0), (rx, ry + j * 0.35, 1.35), (rx + 0.6, ry + j * 0.35, 1.0), (rx + 0.85, ry + j * 0.35, 0.0)], 0.12, M_BARK_D) for j in range(-1, 2)], "root_arch")
for j, k in enumerate(moon + roots):
    if j % 2 == 0:
        sp = side_of(k, 0.75, flip=(j % 4 == 0))
        mushroom("dyn_moonshroom_%d" % j, sp, 0.6, ["#7FE0FF", "#B07CFF", "#9DB4FF"][j % 3], True)

# lanternas (acendem a noite)
lantern_spots = [(-1.3, -6.3), (11.0, -7.2), (12.9, 2.6), (8.0, 8.4), (-6.6, 9.2), (-12.9, -2.2), (-3.9, 1.4), (3.4, 0.9)]
for k, (x, y) in enumerate(lantern_spots):
    if not free(x, y, 0.75, 'lantern'): continue
    lantern_post("lantern_%d" % k, (x, y, hill_z(x, y)), 1.5, k)

# relogios de pendulo, ampulheta, tocos, troncos, samambaias
grandfather_clock("gfclock_0", (-7.6, -9.0, 0.0), 1.0, "#8A4F2A", 0, 0)
grandfather_clock("gfclock_1", (12.9, -5.3, 0.0), 0.9, "#6B3A6A", 0, 1)
grandfather_clock("gfclock_2", (-12.8, 6.6, 0.0), 0.95, "#4F3A8A", 0, 2)
hourglass("hourglass_0", (-2.0, 6.7, hill_z(-2.0, 6.7)), 1.0)
hourglass("hourglass_1", (10.0, 0.8, 0.0), 0.8)
STUMPS = [(-9.4, -3.6, 0.45), (3.0, -3.6, 0.35), (-3.4, -9.4, 0.4), (13.1, -2.9, 0.38), (-13.3, -0.8, 0.4), (-0.2, 10.5, 0.42)]
for k, (x, y, r) in enumerate(STUMPS):
    if not free(x, y, 0.9, 'stump'): continue
    stump("stump_%d" % k, (x, y, 0.0), r, 0.35 + (k % 2) * 0.15)
log("log_0", (6.2, -5.6, 0.2), (7.6, -5.3, 0.2), 0.2)
log("log_1", (-10.0, 3.0, 0.2), (-9.2, 4.4, 0.2), 0.2)
log("log_2", (0.6, -4.6, 0.18), (2.0, -4.9, 0.18), 0.18)
for k, (x, y) in enumerate([(-4.0, -6.1), (2.6, -6.2), (9.2, -0.2), (-10.0, -0.9), (-6.8, 6.4), (6.4, 6.6), (12.8, 4.0), (-13.0, -4.0), (0.6, -3.3), (-0.2, 9.9),
                            (11.2, 9.0), (-11.0, -9.0), (5.4, -3.3), (-6.4, 0.2), (8.8, 9.0), (2.4, -8.9)]):
    if not free(x, y, 0.75, 'fern'): continue
    fern("fern_%d" % k, (x, y, hill_z(x, y)), 0.9 + (k % 3) * 0.2, ["#2E8B57", "#3FA535", "#2A9D7A"][k % 3])
for k, (x, y) in enumerate([(-8.6, -8.4), (10.0, 8.6), (-13.0, 1.0), (13.2, 1.2), (2.2, -9.3), (-2.0, 9.6), (7.2, -5.9), (-7.8, 3.8)]):
    if not free(x, y, 0.8, 'bush'): continue
    bush("bush_%d" % k, (x, y, hill_z(x, y)), "#2E8B57", 1.0, flowers=["#9DF3FF", "#B07CFF", "#FFE94A", "#FF8AD8"][k % 4])
for k, (x, y) in enumerate([(-11.6, -6.4), (7.4, 3.8), (-0.4, -4.6), (11.6, 7.8), (-6.4, -2.9), (4.0, -9.6)]):
    if not free(x, y, 0.8, 'rock'): continue
    rock("rock_%d" % k, (x, y, hill_z(x, y) - 0.05), 0.8 + (k % 3) * 0.2, col=["#9A96A6", "#B9B2A8", "#8F9AA6"][k % 3])
# cerquinha de galhos na beira sul
fence("fence_s1", (-3.8, -9.6, 0.0), (-0.6, -9.7, 0.0), col="#B98A5A")
fence("fence_s2", (1.0, -9.8, 0.0), (4.2, -9.8, 0.0), col="#B98A5A")

# manchas de grama escura, trevos e florzinhas (quebram o verde liso do chao)
patches = [(-8.6, -3.2, 1.6, 0.9, 0.3), (6.0, -5.2, 1.8, 1.0, -0.2), (8.4, 5.0, 1.4, 0.8, 0.8), (-9.0, 4.8, 1.5, 1.0, -0.6), (-1.0, -5.2, 1.9, 0.9, 0.1),
           (3.6, -3.6, 1.2, 0.7, 0.5), (-12.4, -6.2, 1.2, 0.8, 0.9), (12.6, 5.8, 1.3, 0.8, -0.4), (-2.8, 9.9, 1.5, 0.6, 0.0), (9.8, -8.8, 1.3, 0.7, 0.3),
           (-7.6, 0.4, 1.0, 1.4, 0.0), (-3.6, -0.8, 0.8, 1.2, 0.2), (7.2, 0.0, 1.1, 0.7, 0.4), (-13.4, 1.8, 0.9, 1.5, 0.1)]
for k, (x, y, rx, ry, rot) in enumerate(patches):
    if not free(x, y, max(rx, ry) + 0.5, 'mancha'): continue
    o = cyl("grass_patch_%d" % k, (x, y, 0.035 + hill_z(x, y)), 1.0, 0.04, mat("grass_dark", "#3FA535", 0.8), 24, scale=(rx, ry, 1))
    o.rotation_euler = (0, 0, rot)
FLOWER_COLS = ["#9DF3FF", "#B07CFF", "#FFE94A", "#FF8AD8", "#FFFFFF"]
for k, (x, y) in enumerate([(-9.4, -1.0), (5.0, -6.0), (9.6, 7.4), (-6.8, 3.6), (0.4, -5.8), (-12.0, 5.8), (12.0, -6.8), (-1.6, 9.4), (8.0, -1.2), (-4.6, -6.0),
                            (3.0, 5.8), (-0.6, 3.9), (6.4, 4.6), (-10.8, -7.6), (12.9, 3.6)]):
    if not free(x, y, 0.6, 'flores'): continue
    fl = []
    for j in range(6):
        a = j * 1.05 + k
        r = 0.18 + (j % 3) * 0.12
        px, py = x + math.cos(a) * r, y + math.sin(a) * r
        fl.append(cyl("flw_stem_%d_%d" % (k, j), (px, py, hill_z(px, py) + 0.08), 0.012, 0.16, mat("leaf_f1", "#3FA535", 0.6), 5))
        fl.append(sphere("flw_%d_%d" % (k, j), (px, py, hill_z(px, py) + 0.18), 0.045, (1, 1, 0.6), mat("flower_" + FLOWER_COLS[(k + j) % 5], FLOWER_COLS[(k + j) % 5], 0.4), 8, 5))
    join(fl, "flowers_%d" % k)
for k, (x, y) in enumerate([(-6.2, -8.4), (2.6, -2.6), (10.4, 3.9), (-8.0, 8.2), (5.0, 9.6), (-10.6, 0.8), (-2.4, -1.0), (7.8, -8.6)]):
    if not free(x, y, 0.5, 'pedrinhas'): continue
    for j in range(3):
        rock("pebble_%d_%d" % (k, j), (x + (j - 1) * 0.22, y + (j % 2) * 0.15, hill_z(x, y) - 0.08), 0.28 + j * 0.06, col=["#9A96A6", "#B9B2A8", "#C9C2B8"][j])

# ---------------------------------------------------------------- bichinhos (NPCs decorativos)
for k, (rot, c) in enumerate([(0.4, "#D9822B"), (-0.3, "#B8662A"), (2.8, "#D9822B"), (1.2, "#C97A3A")]):
    st = STUMPS[[0, 1, 5, 3][k]]
    squirrel("sway_squirrel_%d" % k, (st[0], st[1], 0.35 + ([0, 1, 5, 3][k] % 2) * 0.15), 1.0, rot, c)
for k, (x, y, rot, c) in enumerate([(-2.0, -4.3, 0.3, "#9B5CFF"), (5.8, -0.6, 2.0, "#3A7BFF"), (-6.8, 0.9, -1.0, "#2EB7E8"), (9.4, -3.6, 0.8, "#B07CFF")]):
    if not free(x, y, 0.7, 'snail'): continue
    snail("sway_snail_%d" % k, (x, y, hill_z(x, y)), 1.2, c, rot)
for k, (x, y, z, c) in enumerate([(-2.0, 1.0, 2.0, "#7FD8FF"), (6.0, 5.8, 2.6, "#B07CFF"), (-8.0, -5.0, 1.8, "#FFE94A"), (8.4, -6.2, 2.2, "#9DF3FF"), (-9.0, 6.4, 2.4, "#FF8AD8")]):
    butterfly("drift_butterfly_%d" % k, (x, y, z), 1.5, c)
# peixinhos saltando no riacho
for k, y in enumerate([4.2, -4.2]):
    cx = creek_x(y)
    join([sphere("fish_b%d" % k, (cx, y, -0.2), 0.12, (1.8, 0.7, 1), mat("fish", "#FF8A2B", 0.4), 12, 8),
          cone("fish_t%d" % k, (cx + 0.26, y, -0.2), 0.1, 0.0, 0.14, mat("fish", "#FF8A2B", 0.4), 6, rot=(0, -math.pi / 2, 0))], "bob_fish_%d" % k)
# vagalumes-lanterna flutuando (globos de luz)
for k, (x, y, z) in enumerate([(-4.2, -0.6, 1.6), (4.8, 3.0, 2.4), (-9.2, -4.6, 1.4), (9.0, 6.8, 1.8), (0.0, -5.6, 1.4), (-7.0, 8.4, 1.6)]):
    sphere("bob_wisp_%d" % k, (x, y, z), 0.09, (1, 1, 1), mat("wisp", "#C9FFF4", 0.2, emit="#8FFFE8", emit_strength=3.0), 10, 8)


# ---------------------------------------------------------------- castelo-relogio na arvore gigante (decorativo, atras do planalto)
from lib_castle import themed_castle
ground_disc("castle_tree_isle", (0.0, 15.8, -0.1), 4.4, 1.6, top="#4FB548", side="#7A4E2E")
themed_castle("castle_floresta", "floresta", (0.0, 15.8, 0.0), s=0.85)

merge_static()
uv_unwrap_all()
export_glb(os.path.join(ASSETS, "boards", BID, BID + ".glb"))
