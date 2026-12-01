"""Tabuleiro: Estacao Aurora.
Planalto nevado a noite sob a aurora boreal. Uma ferrovia contorna o tabuleiro com 4 estacoes
(tags st_1 sul, st_2 leste, st_3 norte, st_4 oeste). No centro, um lago congelado: a Travessia do
Lago (aresta "!degelo|key") so passa quando o gelo esta firme. Dentro do anel ha dois desvios
sempre abertos: a Vila dos Iglus (oeste) e a Feira de Inverno (leste, com loja).
As faixas da aurora existem em tres cores (drift_aurora_g/p/y) e o jogo mostra a da linha atual.
Uso: blender -b -P tools/blender/board_estacao_aurora.py
"""
import sys, os, math
import bmesh
sys.path.insert(0, os.path.dirname(__file__))
from lib import *
from lib_props import *
from board_common import *

BID = "estacao_aurora"
reset()
L = Layout(BID)

# ---------------------------------------------------------------- grafo
LW, LH, LR = 20.0, 13.0, 3.5
loop_pts = sample_polyline(rounded_rect_path(0, 0, LW, LH, LR), 1.56, closed=True)
loop = L.chain("L", [(p[0], p[1], 0.0) for p in loop_pts], ["blue"] * len(loop_pts))
L.link(loop[-1], loop[0])
used = set()


def pick(pt):
    k = min([k for k in loop if k not in used], key=lambda k: math.dist(L.nodes[k]["pos"][:2], pt[:2]))
    used.add(k)
    return k


LAKE_RX, LAKE_RY = 4.3, 3.7
# travessia do lago (norte -> sul), condicional
lake_in = pick((0.0, 6.5))
lake_out = pick((-1.6, -6.5))
pin = L.nodes[lake_in]["pos"]
pout = L.nodes[lake_out]["pos"]
lk_pts = sample_polyline([pin, (0.3, 4.6, 0), (-0.2, 1.5, 0), (0.3, -1.5, 0), (-0.4, -4.6, 0), pout], 1.55)[1:-1]
lk_types = ["blue", "event", "lucky", "red", "item", "blue", "unlucky", "blue"]
lake = L.chain("K", [(p[0], p[1], 0.0) for p in lk_pts], lk_types[:len(lk_pts)], close_to=lake_out)
L.link(lake_in, lake[0], cond="!degelo|key")
for k in lake:
    p = L.nodes[k]["pos"]
    L.nodes[k]["tags"].append("lake")
    if (p[0] / LAKE_RX) ** 2 + (p[1] / LAKE_RY) ** 2 < 1.05:
        L.nodes[k]["tags"].append("on_ice")

# vila dos iglus (desvio oeste, sempre aberto)
ig_in = pick((-10.0, 4.2))
ig_out = pick((-10.0, -4.2))
ig_pts = sample_polyline([L.nodes[ig_in]["pos"], (-7.2, 3.4, 0), (-6.8, 0.0, 0), (-7.2, -3.4, 0), L.nodes[ig_out]["pos"]], 1.5)[1:-1]
ig_types = ["blue", "item", "blue", "duel", "lucky", "blue", "event", "blue"]
igloo_path = L.chain("I", [(p[0], p[1], 0.0) for p in ig_pts], ig_types[:len(ig_pts)], close_to=ig_out)
L.link(ig_in, igloo_path[0])
# feira de inverno (desvio leste, sempre aberto, com loja)
fe_in = pick((10.0, -4.2))
fe_out = pick((10.0, 4.2))
fe_pts = sample_polyline([L.nodes[fe_in]["pos"], (7.2, -3.4, 0), (6.8, 0.0, 0), (7.2, 3.4, 0), L.nodes[fe_out]["pos"]], 1.5)[1:-1]
fe_types = ["blue", "event", "blue", "shop", "red", "blue", "item", "blue"]
fair_path = L.chain("F", [(p[0], p[1], 0.0) for p in fe_pts], fe_types[:len(fe_pts)], close_to=fe_out)
L.link(fe_in, fair_path[0])
fair_shop = [k for k in fair_path if L.nodes[k]["type"] == "shop"][0]
L.nodes[fair_shop]["deco"] = (-1.8, 0.0, 0.0)

STATIONS = [("st_1", (3.2, -6.5)), ("st_2", (10.0, 0.4)), ("st_3", (-3.2, 6.5)), ("st_4", (-10.0, -0.4))]
specials = [("start", (0.0, -6.5)), ("crystal_spot", (8.4, -6.0)), ("crystal_spot", (8.4, 6.0)), ("crystal_spot", (-8.4, 6.0)),
            ("crystal_spot", (-8.4, -6.0)), ("bank", (-5.4, -6.5)), ("shop", (-6.2, 6.5)), ("unlucky", (6.3, 6.5)),
            ("duel", (5.6, -6.5)), ("item", (-10.0, 2.0)), ("event", (3.2, 6.5)), ("lucky", (-10.0, -2.4)), ("red", (10.0, -2.2)),
            ("event", (-3.6, -6.5)), ("red", (1.4, 6.5)), ("item", (10.0, 2.4))]
for tag, pt in STATIONS:
    k = pick(pt)
    L.nodes[k]["type"] = "station"
    L.nodes[k]["tags"].append(tag)
for typ, pt in specials:
    k = pick(pt)
    L.nodes[k]["type"] = typ
fill = ["blue", "blue", "red", "blue", "event", "blue", "blue", "item", "blue", "red", "blue", "lucky"]
fi = 0
for k in loop:
    if k in used:
        continue
    L.nodes[k]["type"] = fill[fi % len(fill)]
    fi += 1
for k in loop:
    n = L.nodes[k]
    if n["type"] in ("shop", "bank"):
        p = n["pos"]
        d = math.hypot(p[0], p[1]) or 1
        n["deco"] = (-p[0] / d * 1.9, -p[1] / d * 1.9, 0.0)   # do lado de dentro (a ferrovia passa por fora)
L.start = [k for k in L.order if L.nodes[k]["type"] == "start"][0]
L.crystal_spots = [k for k in L.order if L.nodes[k]["type"] == "crystal_spot"]
st_nodes = {}
for k in loop:
    for tag, _ in STATIONS:
        if tag in L.nodes[k]["tags"]:
            st_nodes[tag] = k

# ---------------------------------------------------------------- ferrovia
TW, TH, TR = 27.0, 19.6, 4.6
rail = sample_polyline(rounded_rect_path(0, 0, TW, TH, TR, seg=8), 0.5, closed=True)
rail = [(p[0], p[1], 0.0) for p in rail]
stops = {}
for tag, nid in st_nodes.items():
    p = L.nodes[nid]["pos"]
    stops[nid] = min(range(len(rail)), key=lambda i: math.dist(rail[i][:2], p[:2]))

counts = {}
for k, n in L.nodes.items():
    counts[n["type"]] = counts.get(n["type"], 0) + 1
steps = sum(v for t, v in counts.items() if t not in ("start", "shop", "crystal_spot", "junction", "station", "stall", "dock", "gate"))
print("AURORA nos=%d contam=%d tipos=%s" % (len(L.nodes), steps, counts))

L.write({
    "flyover": [[[0, 6, 26], [0, 10, -40]], [[-20, 10, 14], [0, 0, 0]], [[-6, 14, -18], [0, 0, 0]], [[18, 10, -6], [0, 0, 0]], [[0, 20, 16], [0, 0, 0]]],
    "overview": [[0, 26, 17], [0, 0, -0.5]],
    "rail_path": [to_godot(p) for p in rail],
    "rail_stops": stops,
    "env": {"sky_top": "#070C2E", "sky_horizon": "#1B4C74", "ground": "#0B1440", "sun": [-42, 30], "sun_color": "#CFE0FF", "sun_energy": 1.05,
            "ambient": ["snow"], "fog": "#26407A", "fog_density": 0.0014, "saturation": 1.15, "ambient_energy": 1.05, "exposure": 1.05,
            "water_deep": "#123E7A", "water_shallow": "#4FA8E0"},
})

# ================================================================= diorama
SNOW = "#F4F8FF"
SNOW_SH = "#D6E6FF"
ICE = "#BDEBFF"
ROCK = "#5A6C9A"
WOOD = "#9A6438"
WARM = "#FFD27A"


def snow_mat():
    return mat("snow", SNOW, 0.85)


def warm_glow(strength=2.5):
    return mat("warm_window", WARM, 0.2, emit="#FFB84A", emit_strength=strength)


def superellipse(a, b, n, cx=0.0, cy=0.0, k=4.0):
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        c, s_ = math.cos(t), math.sin(t)
        pts.append((cx + a * math.copysign(abs(c) ** (2 / k), c), cy + b * math.copysign(abs(s_) ** (2 / k), s_)))
    return pts


def ring_ground(name, outer, inner, z, h, basin, top_col, side_col, basin_col):
    """Plataforma com furo (para o lago): topo em anel, paredes externa e interna."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    n = len(outer)
    ot = [bm.verts.new((x, y, z)) for x, y in outer]
    ob = [bm.verts.new((x, y, z - h)) for x, y in outer]
    it = [bm.verts.new((x, y, z)) for x, y in inner]
    ib = [bm.verts.new((x, y, z - basin)) for x, y in inner]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((ot[i], ot[j], it[j], it[i])).material_index = 0
        bm.faces.new((ob[i], ob[j], ot[j], ot[i])).material_index = 1
        bm.faces.new((it[i], it[j], ib[j], ib[i])).material_index = 2
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    for m in (mat("snow_top_" + top_col, top_col, 0.85), mat("cliff_" + side_col, side_col, 0.8), mat("basin_" + basin_col, basin_col, 0.6)):
        o.data.materials.append(m)
    return o


def path_road(name, width=1.0, col="#E9C9A0", edge="#9A6438"):
    """Passarela de tabuas sob as casas (pula as casas sobre o gelo do lago)."""
    parts = []
    m = mat("board_" + col, col, 0.8)
    me = mat("board_edge_" + edge, edge, 0.8)
    for k in L.order:
        a = L.nodes[k]["pos"]
        if "on_ice" in L.nodes[k]["tags"]:
            continue
        for nx in L.nodes[k]["next"]:
            if "on_ice" in L.nodes[nx]["tags"]:
                continue
            b = L.nodes[nx]["pos"]
            Ld = math.dist(a[:2], b[:2])
            if Ld < 0.05 or Ld > 4.0:
                continue
            ang = math.atan2(b[1] - a[1], b[0] - a[0])
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, -0.02)
            parts.append(box(name + "_seg", mid, (Ld + width * 0.5, width, 0.06), m, 0.025, rot=(0, 0, ang)))
            parts.append(box(name + "_edge", (mid[0], mid[1], -0.05), (Ld + width * 0.6, width + 0.18, 0.05), me, 0.02, rot=(0, 0, ang)))
        parts.append(cyl(name + "_pad", (a[0], a[1], -0.02), width * 0.62, 0.06, m, 20))
    return join(parts, name)


def snowy_pine(name, loc, s=1.0, leaf="#2F8F6A"):
    x, y, z = loc
    parts = [cyl(name + "_trunk", (x, y, z + 0.2 * s), 0.1 * s, 0.4 * s, mat("trunk_" + WOOD, WOOD, 0.8), 8)]
    for i, (r, h, dz) in enumerate([(0.75, 0.8, 0.55), (0.58, 0.7, 1.0), (0.4, 0.6, 1.4)]):
        parts.append(cone(name + "_c%d" % i, (x, y, z + dz * s), r * s, 0.0, h * s, mat("pine_" + leaf, leaf, 0.7), 9))
        parts.append(cone(name + "_s%d" % i, (x, y, z + (dz + h * 0.22) * s), r * 0.72 * s, 0.0, h * 0.62 * s, snow_mat(), 9))
    o = join(parts, name)
    set_origin(o, (x, y, z))
    return o


def log_cabin(name, loc, w=1.6, d=1.2, h=0.95, roof="#C9454A", rot=0.0):
    x, y, z = loc
    logs = mat("logs", "#B7774A", 0.8)
    parts = []
    for k in range(5):
        parts.append(box(name + "_log%d" % k, (0, 0, h * (k + 0.5) / 5), (w, d, h / 5 * 1.02), logs, 0.06))
    parts.append(extrude_shape(name + "_roof", [(-w / 2 - 0.2, 0), (w / 2 + 0.2, 0), (0, h * 0.75)], d + 0.3, loc=(0, d / 2 + 0.15, h - 0.02), material=mat("roof_" + roof, roof, 0.6), rot=(math.pi / 2, 0, 0), bevel=0.03))
    parts.append(extrude_shape(name + "_roofsnow", [(-w / 2 - 0.22, 0.06), (w / 2 + 0.22, 0.06), (0, h * 0.75 + 0.12)], d + 0.34, loc=(0, d / 2 + 0.17, h + 0.02), material=snow_mat(), rot=(math.pi / 2, 0, 0), bevel=0.04))
    parts.append(box(name + "_door", (0, -d / 2 - 0.02, 0.33), (0.32, 0.06, 0.62), mat("door_dark", "#6A3F24", 0.6), 0.03))
    for sx in (-1, 1):
        parts.append(box(name + "_win", (sx * w * 0.3, -d / 2 - 0.02, h * 0.55), (0.28, 0.05, 0.26), warm_glow(2.2), 0.02))
    parts.append(box(name + "_chim", (w * 0.28, 0.1, h + h * 0.6), (0.2, 0.2, 0.5), mat("stone_chim", "#8A93B0", 0.8), 0.03))
    parts.append(box(name + "_chimsnow", (w * 0.28, 0.1, h + h * 0.6 + 0.27), (0.24, 0.24, 0.07), snow_mat(), 0.03))
    o = join(parts, name)
    o.rotation_euler = (0, 0, rot)
    o.location = (x, y, z)
    apply_all(o)
    return o


def igloo(name, loc, s=1.0, rot=0.0):
    x, y, z = loc
    ice = mat("igloo_ice", "#EAF6FF", 0.5)
    parts = [sphere(name + "_dome", (0, 0, 0), 0.8 * s, (1, 1, 0.85), ice, 18, 10)]
    for k in range(3):
        parts.append(torus(name + "_row%d" % k, (0, 0, (0.18 + k * 0.2) * s), (0.79 - k * 0.09 - k * k * 0.03) * s, 0.018 * s, mat("igloo_line", "#BFD8F2", 0.6)))
    parts.append(cyl(name + "_tunnel", (0, -0.75 * s, 0.22 * s), 0.3 * s, 0.6 * s, ice, 14, rot=(math.pi / 2, 0, 0)))
    parts.append(cyl(name + "_door", (0, -1.06 * s, 0.2 * s), 0.2 * s, 0.03, warm_glow(2.0), 12, rot=(math.pi / 2, 0, 0)))
    o = join(parts, name)
    o.rotation_euler = (0, 0, rot)
    o.location = (x, y, z)
    apply_all(o)
    return o


def snowman(name, loc, scarf="#E2338C", rot=0.0, s=1.0):
    x, y, z = loc
    parts = [sphere(name + "_b0", (0, 0, 0.32 * s), 0.34 * s, (1, 1, 0.95), snow_mat(), 16, 10),
             sphere(name + "_b1", (0, 0, 0.78 * s), 0.25 * s, (1, 1, 0.95), snow_mat(), 16, 10),
             sphere(name + "_b2", (0, 0, 1.12 * s), 0.18 * s, (1, 1, 1), snow_mat(), 14, 10),
             cone(name + "_nose", (0, -0.24 * s, 1.12 * s), 0.035 * s, 0.0, 0.16 * s, mat("carrot", "#FF8A2B", 0.5), 8, rot=(math.pi / 2, 0, 0)),
             torus(name + "_scarf", (0, 0, 0.97 * s), 0.17 * s, 0.05 * s, mat("scarf_" + scarf, scarf, 0.6)),
             cyl(name + "_hat", (0, 0, 1.36 * s), 0.13 * s, 0.22 * s, mat("hat_dark", "#2B2D4A", 0.5), 14),
             cyl(name + "_brim", (0, 0, 1.26 * s), 0.2 * s, 0.03 * s, mat("hat_dark", "#2B2D4A", 0.5), 14)]
    for sx in (-1, 1):
        parts.append(sphere(name + "_eye", (sx * 0.06 * s, -0.16 * s, 1.17 * s), 0.025 * s, (1, 1, 1), mat("coal", "#1E1E2A", 0.4), 8, 6))
        parts.append(tube(name + "_arm", [(sx * 0.22 * s, 0, 0.82 * s), (sx * 0.45 * s, 0.02 * s, 0.98 * s), (sx * 0.55 * s, 0, 1.1 * s)], 0.018 * s, mat("trunk_" + WOOD, WOOD, 0.8), 6))
    o = join(parts, name)
    o.rotation_euler = (0, 0, rot)
    o.location = (x, y, z)
    apply_all(o)
    set_origin(o, (x, y, z))
    return o


def arctic_fox(name, loc, rot=0.0, s=1.0):
    x, y, z = loc
    fur = mat("fox_white", "#FFFFFF", 0.7)
    parts = [sphere(name + "_body", (0, 0, 0.22 * s), 0.2 * s, (1.5, 0.85, 0.85), fur, 14, 10),
             sphere(name + "_head", (0.3 * s, 0, 0.38 * s), 0.14 * s, (1.1, 1, 1), fur, 14, 10),
             cone(name + "_snout", (0.45 * s, 0, 0.35 * s), 0.07 * s, 0.0, 0.14 * s, fur, 10, rot=(0, math.pi / 2, 0)),
             sphere(name + "_nose", (0.52 * s, 0, 0.36 * s), 0.025 * s, (1, 1, 1), mat("coal", "#1E1E2A", 0.4), 6, 4),
             tube(name + "_tail", [(-0.26 * s, 0, 0.25 * s), (-0.45 * s, 0.05 * s, 0.35 * s), (-0.55 * s, 0.12 * s, 0.5 * s)], 0.09 * s, fur, 10)]
    for sy in (-1, 1):
        parts.append(cone(name + "_ear", (0.28 * s, sy * 0.08 * s, 0.53 * s), 0.05 * s, 0.0, 0.12 * s, fur, 6))
        parts.append(sphere(name + "_eye", (0.4 * s, sy * 0.06 * s, 0.42 * s), 0.022 * s, (1, 1, 1), mat("coal", "#1E1E2A", 0.4), 6, 4))
        for sx in (-0.15, 0.15):
            parts.append(cyl(name + "_leg", (sx * s, sy * 0.09 * s, 0.07 * s), 0.035 * s, 0.14 * s, fur, 8))
    o = join(parts, name)
    o.rotation_euler = (0, 0, rot)
    o.location = (x, y, z)
    apply_all(o)
    set_origin(o, (x, y, z))
    return o


def snowy_owl(name, loc, rot=0.0):
    x, y, z = loc
    w = mat("owl_white", "#F7F9FF", 0.7)
    parts = [cyl(name + "_post", (0, 0, 0.5), 0.07, 1.0, mat("trunk_" + WOOD, WOOD, 0.8), 8),
             sphere(name + "_body", (0, 0, 1.2), 0.2, (1, 0.9, 1.15), w, 14, 10),
             sphere(name + "_head", (0, -0.02, 1.48), 0.15, (1, 1, 0.9), w, 14, 10)]
    for sx in (-1, 1):
        parts.append(sphere(name + "_eye", (sx * 0.06, -0.13, 1.5), 0.04, (1, 1, 1), mat("owl_eye", "#FFC83D", 0.3, emit="#FFC83D", emit_strength=0.8), 8, 6))
        parts.append(sphere(name + "_wing", (sx * 0.17, 0.02, 1.18), 0.1, (0.5, 0.9, 1.4), mat("owl_spot", "#C9D2E8", 0.7), 8, 6))
    parts.append(cone(name + "_beak", (0, -0.16, 1.45), 0.025, 0.0, 0.06, mat("beak_dark", "#3A3550", 0.5), 6, rot=(math.pi / 2, 0, 0)))
    o = join(parts, name)
    o.rotation_euler = (0, 0, rot)
    o.location = (x, y, z)
    apply_all(o)
    set_origin(o, (x, y, z))
    return o


def reindeer(name, loc, rot=0.0, coat="#A8754A"):
    x, y, z = loc
    c = mat("deer_" + coat, coat, 0.7)
    light = mat("deer_belly", "#F2E2C8", 0.7)
    parts = [sphere(name + "_body", (0, 0, 0.62), 0.3, (1.5, 0.8, 0.8), c, 14, 10),
             cyl(name + "_neck", (0.36, 0, 0.84), 0.09, 0.35, c, 10, rot=(0, 0.5, 0)),
             sphere(name + "_head", (0.5, 0, 1.02), 0.13, (1.3, 0.9, 0.9), c, 12, 8),
             sphere(name + "_nose", (0.66, 0, 1.0), 0.05, (1, 1, 1), mat("nose_pink", "#FF8AB5", 0.4), 8, 6),
             sphere(name + "_belly", (0, 0, 0.52), 0.24, (1.3, 0.75, 0.5), light, 12, 8)]
    for sy in (-1, 1):
        parts.append(tube(name + "_antler", [(0.48, sy * 0.06, 1.12), (0.44, sy * 0.18, 1.35), (0.36, sy * 0.25, 1.48)], 0.022, mat("antler", "#E8D6B0", 0.6), 6))
        parts.append(tube(name + "_tine", [(0.44, sy * 0.18, 1.35), (0.56, sy * 0.24, 1.44)], 0.018, mat("antler", "#E8D6B0", 0.6), 6))
        for sx in (-0.3, 0.3):
            parts.append(cyl(name + "_leg", (sx, sy * 0.13, 0.25), 0.045, 0.5, c, 8))
    parts.append(torus(name + "_collar", (0.38, 0, 0.82), 0.1, 0.025, mat("collar_red", "#E2334A", 0.5), rot=(0, 0.6, 0)))
    o = join(parts, name)
    o.rotation_euler = (0, 0, rot)
    o.location = (x, y, z)
    apply_all(o)
    set_origin(o, (x, y, z))
    return o


def seal(name, loc, rot=0.0):
    x, y, z = loc
    m = mat("seal_grey", "#9AA8C8", 0.5)
    parts = [sphere(name + "_body", (0, 0, 0.15), 0.2, (1.6, 0.9, 0.75), m, 14, 10),
             sphere(name + "_head", (0.28, 0, 0.32), 0.13, (1, 1, 1), m, 12, 8)]
    for sy in (-1, 1):
        parts.append(sphere(name + "_eye", (0.36, sy * 0.06, 0.37), 0.025, (1, 1, 1), mat("coal", "#1E1E2A", 0.4), 6, 4))
        parts.append(sphere(name + "_flip", (0.05, sy * 0.18, 0.08), 0.08, (1.3, 0.6, 0.3), m, 8, 6))
    parts.append(sphere(name + "_nose", (0.41, 0, 0.32), 0.025, (1, 1, 1), mat("coal", "#1E1E2A", 0.4), 6, 4))
    o = join(parts, name)
    o.rotation_euler = (0, 0, rot)
    o.location = (x, y, z)
    apply_all(o)
    return o


def station_house(name, loc, col="#2DBE6C", rot=0.0):
    """Estacao de trem: plataforma, casinha com relogio, banco, lampiao e placa colorida."""
    x, y, z = loc
    parts = [box(name + "_plat", (0, 0, 0.12), (3.4, 1.4, 0.24), mat("platform_stone", "#B8C2DC", 0.8), 0.05),
             box(name + "_edge", (0, 0.66, 0.25), (3.4, 0.12, 0.04), mat("edge_yellow", "#FFC83D", 0.5), 0.01),
             box(name + "_house", (0, -0.25, 0.85), (1.6, 0.8, 1.1), mat("wall_cream", "#FFF1DC", 0.7), 0.06),
             extrude_shape(name + "_roof", [(-1.15, 0), (1.15, 0), (0, 0.6)], 1.2, loc=(0, 0.35, 1.38), material=mat("roof_" + col, col, 0.55), rot=(math.pi / 2, 0, 0), bevel=0.03),
             extrude_shape(name + "_roofsnow", [(-1.17, 0.05), (1.17, 0.05), (0, 0.68)], 1.24, loc=(0, 0.37, 1.42), material=snow_mat(), rot=(math.pi / 2, 0, 0), bevel=0.04),
             cyl(name + "_clock", (0, 0.17, 1.62), 0.2, 0.06, mat("clock_face", "#FFFFFF", 0.4), 20, rot=(math.pi / 2, 0, 0)),
             box(name + "_hand", (0, 0.21, 1.66), (0.03, 0.02, 0.14), mat("coal", "#1E1E2A", 0.4), 0.0),
             box(name + "_door", (0, 0.17, 0.63), (0.36, 0.05, 0.62), mat("door_dark", "#6A3F24", 0.6), 0.03),
             box(name + "_bench", (1.15, 0.2, 0.42), (0.7, 0.28, 0.06), mat("plank_" + WOOD, WOOD, 0.7), 0.02),
             box(name + "_sign", (-1.2, 0.2, 1.35), (0.7, 0.06, 0.3), mat("sign_" + col, col, 0.4, emit=col, emit_strength=0.8), 0.03),
             cyl(name + "_signpole", (-1.2, 0.2, 0.75), 0.04, 1.0, mat("iron", "#3A3550", 0.4, 0.6), 8)]
    for sx in (-0.55, 0.55):
        parts.append(box(name + "_win", (sx, 0.16, 0.95), (0.3, 0.05, 0.3), warm_glow(2.2), 0.02))
    for sx in (-0.35, 0.35):
        parts.append(cyl(name + "_bleg", (1.15 + sx, 0.2, 0.32), 0.03, 0.18, mat("iron", "#3A3550", 0.4, 0.6), 6))
    parts.append(cyl(name + "_lamppole", (1.55, 0.45, 0.95), 0.04, 1.4, mat("iron", "#3A3550", 0.4, 0.6), 8))
    parts.append(sphere(name + "_lamp", (1.55, 0.45, 1.72), 0.12, (1, 1, 1.2), warm_glow(3.0), 10, 8))
    o = join(parts, name)
    o.rotation_euler = (0, 0, rot)
    o.location = (x, y, z)
    apply_all(o)
    return o


def rail_loop(name, pts, gauge=0.5):
    iron = mat("rail_steel", "#6A7290", 0.3, 0.8)
    wood = mat("sleeper_dark", "#6A4A35", 0.8)
    parts = []
    n = len(pts)
    for side in (-1, 1):
        rp_ = []
        for i in range(n + 1):
            p = pts[i % n]
            q = pts[(i + 1) % n]
            o = pts[(i - 1) % n]
            dx, dy = q[0] - o[0], q[1] - o[1]
            d = math.hypot(dx, dy) or 1
            rp_.append((p[0] - dy / d * gauge / 2 * side, p[1] + dx / d * gauge / 2 * side, 0.1))
        parts.append(tube(name + "_r%d" % side, rp_, 0.035, iron, 6, closed_ends=False))
    for i in range(0, n):
        p = pts[i]
        q = pts[(i + 1) % n]
        ang = math.atan2(q[1] - p[1], q[0] - p[0])
        parts.append(box(name + "_sl", (p[0], p[1], 0.03), (0.14, gauge + 0.3, 0.06), wood, 0.01, rot=(0, 0, ang)))
    # leito de cascalho
    for i in range(0, n, 2):
        p = pts[i]
        q = pts[(i + 2) % n]
        ang = math.atan2(q[1] - p[1], q[0] - p[0])
        parts.append(box(name + "_bed", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, -0.03), (math.dist(p[:2], q[:2]) + 0.1, gauge + 0.55, 0.06), mat("gravel", "#8A93B0", 0.9), 0.02, rot=(0, 0, ang)))
    return join(parts, name)


def locomotive(name, loc):
    x, y, z = loc
    red = mat("loco_red", "#E2334A", 0.4, 0.2)
    dark = mat("loco_dark", "#2B2D4A", 0.4, 0.4)
    brass = mat("brass", "#E5B54A", 0.3, 0.8)
    parts = [box(name + "_chassis", (0, 0, 0.3), (1.7, 0.7, 0.16), dark, 0.03),
             cyl(name + "_boiler", (0.25, 0, 0.66), 0.32, 1.1, red, 18, rot=(0, math.pi / 2, 0)),
             cyl(name + "_front", (0.82, 0, 0.66), 0.3, 0.06, dark, 18, rot=(0, math.pi / 2, 0)),
             sphere(name + "_light", (0.86, 0, 0.82), 0.09, (0.6, 1, 1), warm_glow(4.0), 10, 8),
             cyl(name + "_stack", (0.55, 0, 1.12), 0.1, 0.4, dark, 12),
             cone(name + "_stacktop", (0.55, 0, 1.36), 0.12, 0.18, 0.12, dark, 12),
             box(name + "_cab", (-0.5, 0, 0.85), (0.65, 0.72, 0.9), red, 0.05),
             box(name + "_cabroof", (-0.5, 0, 1.33), (0.8, 0.86, 0.08), dark, 0.03),
             cyl(name + "_dome", (0.15, 0, 1.0), 0.1, 0.12, brass, 12),
             cone(name + "_plow", (1.0, 0, 0.25), 0.3, 0.02, 0.3, mat("plow_yellow", "#FFC83D", 0.5), 4, rot=(0, math.pi / 2, 0))]
    for sy in (-1, 1):
        parts.append(box(name + "_cabwin", (-0.5, sy * 0.37, 0.98), (0.3, 0.02, 0.26), warm_glow(1.6), 0.01))
        for sx in (-0.5, 0.0, 0.5):
            parts.append(cyl(name + "_wheel", (sx, sy * 0.3, 0.2), 0.16, 0.06, brass if sx == 0.0 else dark, 14, rot=(math.pi / 2, 0, 0)))
    steam_m = mat("steam_white", "#FFFFFF", 0.9)
    parts.append(sphere(name + "_puff1", (0.55, 0, 1.62), 0.18, (1, 1, 0.8), steam_m, 10, 6))
    parts.append(sphere(name + "_puff2", (0.35, 0.05, 1.9), 0.24, (1, 1, 0.8), steam_m, 10, 6))
    o = join(parts, name)
    o.location = (x, y, z)
    return o


def wagon(name, loc, col):
    x, y, z = loc
    body = mat("wagon_" + col, col, 0.45)
    dark = mat("loco_dark", "#2B2D4A", 0.4, 0.4)
    parts = [box(name + "_chassis", (0, 0, 0.3), (1.1, 0.66, 0.12), dark, 0.03),
             box(name + "_body", (0, 0, 0.7), (1.0, 0.7, 0.7), body, 0.06),
             box(name + "_roof", (0, 0, 1.1), (1.1, 0.8, 0.1), mat("snow", SNOW, 0.85), 0.04),
             box(name + "_link", (0.62, 0, 0.3), (0.2, 0.08, 0.06), dark, 0.01)]
    for sy in (-1, 1):
        for sx in (-0.25, 0.25):
            parts.append(box(name + "_win", (sx, sy * 0.36, 0.78), (0.26, 0.02, 0.24), warm_glow(1.8), 0.01))
            parts.append(cyl(name + "_wheel", (sx * 1.4, sy * 0.3, 0.2), 0.13, 0.05, dark, 12, rot=(math.pi / 2, 0, 0)))
    o = join(parts, name)
    o.location = (x, y, z)
    return o


def aurora_ribbon(name, center, length, height, col, phase=0.0, amp=2.5, rot=0.0, alpha=0.55):
    """Cortina de aurora: faixa ondulada vertical, emissiva e translucida."""
    cx, cy, cz = center
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    n = 36
    bot, top = [], []
    for i in range(n + 1):
        t = i / n
        xx = -length / 2 + length * t
        yy = math.sin(t * 2 * math.pi * 1.3 + phase) * amp
        zb = math.sin(t * 2 * math.pi * 2.1 + phase * 1.7) * 0.8
        hh = height * (0.55 + 0.45 * math.sin(t * math.pi) * (0.8 + 0.2 * math.sin(t * 9 + phase)))
        bot.append(bm.verts.new((xx, yy, zb)))
        top.append(bm.verts.new((xx, yy + 0.3, zb + hh)))
    for i in range(n):
        bm.faces.new((bot[i], bot[i + 1], top[i + 1], top[i]))
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat("aurora_" + col, col, 0.5, emit=col, emit_strength=2.0, alpha=alpha))
    o.rotation_euler = (0, 0, rot)
    o.location = (cx, cy, cz)
    return o


def aurora_curtain(name, center, length, height, col, phase=0.0, amp=2.5, rot=0.0):
    """Cortina com tres camadas: borda inferior brilhante, corpo e veu superior bem transparente."""
    parts = [aurora_ribbon(name + "_edge", center, length, height * 0.16, col, phase, amp, rot, 0.75),
             aurora_ribbon(name + "_body", (center[0], center[1] + 0.1, center[2] + height * 0.12), length, height * 0.55, col, phase, amp, rot, 0.38),
             aurora_ribbon(name + "_veil", (center[0], center[1] + 0.2, center[2] + height * 0.5), length * 0.96, height * 0.6, col, phase, amp, rot, 0.16)]
    return join(parts, name)


def mountain(name, loc, r, h, col="#6C7DB0"):
    x, y, z = loc
    body = cone(name + "_m", (x, y, z + h / 2), r, r * 0.08, h, mat("mount_" + col, col, 0.85), 9)
    cap = cone(name + "_cap", (x, y, z + h * 0.78), r * 0.36, r * 0.02, h * 0.44, snow_mat(), 9)
    o = join([body, cap], name)
    for p in o.data.polygons:
        p.use_smooth = False
    return o


def ice_floe(name, loc, r, sides=7, h=0.16, col=ICE, rot=0.0):
    x, y, z = loc
    pts = []
    for i in range(sides):
        a = rot + i * 2 * math.pi / sides
        rr = r * (0.86 + 0.14 * math.cos(i * 2.3))
        pts.append((math.cos(a) * rr, math.sin(a) * rr))
    o = extrude_shape(name, pts, h, loc=(x, y, z - h), material=mat("ice_" + col, col, 0.08, 0.1), bevel=0.04)
    set_origin(o, (x, y, z))
    return o


def gas_lamp(name, loc, s=1.0):
    x, y, z = loc
    iron = mat("iron", "#3A3550", 0.4, 0.6)
    return join([cyl(name + "_pole", (x, y, z + 0.8 * s), 0.045 * s, 1.6 * s, iron, 8),
                 box(name + "_cage", (x, y, z + 1.72 * s), (0.22 * s, 0.22 * s, 0.28 * s), warm_glow(3.0), 0.04),
                 cone(name + "_cap", (x, y, z + 1.93 * s), 0.2 * s, 0.0, 0.16 * s, iron, 4, rot=(0, 0, math.pi / 4)),
                 cone(name + "_snow", (x, y, z + 1.98 * s), 0.14 * s, 0.0, 0.1 * s, snow_mat(), 4, rot=(0, 0, math.pi / 4))], name)


def market_stall(name, loc, col="#8A4FFF", rot=0.0):
    x, y, z = loc
    wood = mat("plank_" + WOOD, WOOD, 0.7)
    parts = [box(name + "_counter", (0, 0, 0.4), (1.3, 0.6, 0.8), wood, 0.05)]
    for sx in (-0.6, 0.6):
        parts.append(cyl(name + "_post", (sx, -0.25, 1.0), 0.04, 1.2, wood, 8))
    parts.append(extrude_shape(name + "_roof", [(-0.8, 0), (0.8, 0), (0, 0.45)], 1.0, loc=(0, 0.45, 1.58), material=mat("roof_" + col, col, 0.5), rot=(math.pi / 2, 0, 0), bevel=0.02))
    parts.append(extrude_shape(name + "_rsnow", [(-0.82, 0.05), (0.82, 0.05), (0, 0.52)], 1.04, loc=(0, 0.47, 1.62), material=snow_mat(), rot=(math.pi / 2, 0, 0), bevel=0.03))
    for k in range(6):
        parts.append(sphere(name + "_bulb%d" % k, (-0.6 + k * 0.24, -0.32, 1.5 - abs(k - 2.5) * 0.04), 0.045, (1, 1, 1), mat("bulb_%d" % (k % 3), ["#FFE94A", "#FF6BB5", "#5FD8FF"][k % 3], 0.2, emit=["#FFE94A", "#FF6BB5", "#5FD8FF"][k % 3], emit_strength=3.0), 8, 6))
    for k, g in enumerate(["#E2334A", "#2DBE6C", "#FFC83D"]):
        parts.append(cyl(name + "_mug%d" % k, (-0.35 + k * 0.35, -0.1, 0.88), 0.07, 0.14, mat("mug_" + g, g, 0.5), 10))
    o = join(parts, name)
    o.rotation_euler = (0, 0, rot)
    o.location = (x, y, z)
    apply_all(o)
    return o


def sled(name, loc, rot=0.0):
    x, y, z = loc
    parts = [box(name + "_seat", (0, 0, 0.22), (1.0, 0.5, 0.06), mat("sled_red", "#E2334A", 0.5), 0.03)]
    for sy in (-0.22, 0.22):
        parts.append(tube(name + "_run", [(-0.55, sy, 0.05), (0.45, sy, 0.05), (0.6, sy, 0.15), (0.55, sy, 0.28)], 0.025, mat("brass", "#E5B54A", 0.3, 0.8), 6))
        for sx in (-0.3, 0.3):
            parts.append(cyl(name + "_strut", (sx, sy, 0.14), 0.02, 0.16, mat("brass", "#E5B54A", 0.3, 0.8), 6))
    for k, (dx, c) in enumerate([(-0.25, "#2F7BFF"), (0.12, "#2DBE6C")]):
        parts.append(box(name + "_gift%d" % k, (dx, 0, 0.4), (0.3, 0.3, 0.28), mat("gift_" + c, c, 0.5), 0.03))
        parts.append(box(name + "_ribbon%d" % k, (dx, 0, 0.4), (0.06, 0.32, 0.3), mat("ribbon_y", "#FFE94A", 0.4), 0.01))
    o = join(parts, name)
    o.rotation_euler = (0, 0, rot)
    o.location = (x, y, z)
    apply_all(o)
    return o


def water_tower(name, loc):
    x, y, z = loc
    wood = mat("plank_" + WOOD, WOOD, 0.7)
    parts = [cyl(name + "_tank", (x, y, z + 2.2), 0.7, 1.0, mat("tank_teal", "#2E8FA0", 0.6), 16),
             cone(name + "_roof", (x, y, z + 2.95), 0.8, 0.0, 0.5, mat("roof_#C9454A", "#C9454A", 0.6), 16),
             cone(name + "_roofsnow", (x, y, z + 3.05), 0.6, 0.0, 0.38, snow_mat(), 16),
             tube(name + "_spout", [(x + 0.6, y, z + 1.9), (x + 1.1, y, z + 1.6), (x + 1.2, y, z + 1.3)], 0.06, mat("iron", "#3A3550", 0.4, 0.6), 8)]
    for sx in (-0.45, 0.45):
        for sy in (-0.45, 0.45):
            parts.append(cyl(name + "_leg", (x + sx, y + sy, z + 0.85), 0.07, 1.7, wood, 8))
    return join(parts, name)


def signal_post(name, loc, rot=0.0):
    x, y, z = loc
    parts = [cyl(name + "_pole", (0, 0, 0.8), 0.05, 1.6, mat("iron", "#3A3550", 0.4, 0.6), 8),
             box(name + "_head", (0, 0, 1.55), (0.22, 0.12, 0.5), mat("loco_dark", "#2B2D4A", 0.4, 0.4), 0.04),
             sphere(name + "_red", (0, -0.07, 1.68), 0.06, (1, 0.4, 1), mat("sig_red", "#FF4A5A", 0.2, emit="#FF4A5A", emit_strength=3.0), 8, 6),
             sphere(name + "_green", (0, -0.07, 1.45), 0.06, (1, 0.4, 1), mat("sig_green", "#5DFF8A", 0.2, emit="#5DFF8A", emit_strength=3.0), 8, 6)]
    o = join(parts, name)
    o.rotation_euler = (0, 0, rot)
    o.location = (x, y, z)
    apply_all(o)
    return o


def observatory(name, loc):
    x, y, z = loc
    parts = [cyl(name + "_base", (x, y, z + 0.6), 1.1, 1.2, mat("wall_cream", "#FFF1DC", 0.7), 20, bevel=0.04),
             sphere(name + "_dome", (x, y, z + 1.2), 1.05, (1, 1, 0.9), mat("dome_silver", "#C9D2E8", 0.3, 0.5), 20, 10),
             box(name + "_slit", (x, y - 0.55, z + 1.75), (0.32, 0.9, 0.5), mat("coal", "#1E1E2A", 0.4), 0.04, rot=(0.6, 0, 0)),
             cyl(name + "_scope", (x, y - 0.7, z + 2.05), 0.13, 1.1, mat("brass", "#E5B54A", 0.3, 0.8), 12, rot=(0.9, 0, 0)),
             box(name + "_door", (x, y - 1.08, z + 0.4), (0.4, 0.08, 0.7), mat("door_dark", "#6A3F24", 0.6), 0.03)]
    for k in range(4):
        a = math.pi * (0.15 + k * 0.23)
        parts.append(box(name + "_win%d" % k, (x + math.cos(a + math.pi) * 1.1, y + math.sin(a + math.pi) * 1.1, z + 0.75), (0.24, 0.24, 0.24), warm_glow(2.0), 0.03))
    return join(parts, name)


# ---------------------------------------------------------------- terreno
outer = superellipse(16.8, 13.4, 96, k=5.0)
inner = superellipse(LAKE_RX, LAKE_RY, 96, k=2.0)
ring_ground("ground_main", outer, inner, -0.02, 1.6, 0.55, SNOW, "#7E92C8", "#7FB8E6")
cyl("lake_bed", (0, 0, -0.6), max(LAKE_RX, LAKE_RY) + 0.3, 0.1, mat("lakebed", "#1B3E78", 0.6), 32, scale=(1, LAKE_RY / LAKE_RX, 1))
water_plane("lake", [(math.cos(k * math.pi / 24) * LAKE_RX, math.sin(k * math.pi / 24) * LAKE_RY) for k in range(48)], -0.2, "#3A80C8")
# campo de neve mais baixo ao redor (nivel inferior) e penhascos de gelo
ground_poly("snowfield_low", superellipse(46, 40, 64, k=3.0), -1.6, 1.0, top=SNOW_SH, side="#7E92C8")
# morro norte (nivel superior) com o observatorio
ground_poly("hill_north", [(-16, 13.8), (-6, 12.6), (0, 12.2), (6, 12.6), (16, 13.8), (14, 18.5), (-14, 18.5)], 1.2, 2.8, top=SNOW, side="#7E92C8")
ground_poly("hill_north_2", [(5, 15.0), (12.5, 14.6), (13.5, 18), (6, 18)], 2.4, 1.3, top=SNOW, side="#8FA3D6")
for k in range(4):
    box("hill_stair_%d" % k, (-9.0, 12.0 + k * 0.42, -0.02 + (k + 1) * 0.3 - 0.15), (1.4, 0.45, 0.3 + 0.02), mat("platform_stone", "#B8C2DC", 0.8), 0.04)
# montes de neve na borda do lago
for k in range(16):
    a = k * math.pi / 8 + 0.15
    if abs(math.cos(a)) < 0.25:
        continue   # deixa livre a passagem da travessia (norte/sul)
    sphere("lake_bank_%d" % k, (math.cos(a) * (LAKE_RX + 0.3), math.sin(a) * (LAKE_RY + 0.3), -0.05), 0.5 + (k % 3) * 0.12, (1.4, 1, 0.45), snow_mat(), 12, 6)

# passarela de tabuas sob as casas
path_road("road")

# gelo do lago: placas grandes e blocos sob as casas da travessia (dyn_ = o jogo afunda no degelo)
for k in lake:
    if "on_ice" in L.nodes[k]["tags"]:
        p = L.nodes[k]["pos"]
        ice_floe("dyn_floe_%s" % k, (p[0], p[1], -0.01), 0.78, 8, 0.2, "#DDF6FF", rot=0.3 * len(k))
for k, (x, y, r, rot) in enumerate([(-2.6, 1.6, 1.5, 0.2), (2.5, 1.9, 1.4, 1.0), (-2.4, -1.8, 1.45, 0.6), (2.6, -1.6, 1.5, 1.4),
                                    (-3.6, 0.0, 0.9, 0.3), (3.7, 0.2, 0.8, 0.9), (1.2, 3.0, 0.7, 0.0), (-1.4, -3.0, 0.75, 0.5)]):
    ice_floe("dyn_icesheet_%d" % k, (x, y, -0.04), r, 7, 0.12, ICE, rot)
for k, (x, y) in enumerate([(-1.6, 0.4), (1.7, -0.3)]):
    torus("icehole_%d" % k, (x, y, -0.03), 0.35, 0.07, mat("ice_" + ICE, ICE, 0.08, 0.1))

# ---------------------------------------------------------------- ferrovia, estacoes e trem
rail_loop("railway", rail)
st_cols = {"st_1": "#2DBE6C", "st_2": "#8A4FFF", "st_3": "#FFC83D", "st_4": "#5FD8FF"}
for tag, nid in st_nodes.items():
    p = L.nodes[nid]["pos"]
    q = rail[stops[nid]]
    dd = math.dist(p[:2], q[:2]) or 1
    dx, dy = (q[0] - p[0]) / dd, (q[1] - p[1]) / dd
    station_house("station_%s" % tag, ((p[0] + q[0]) / 2 - dx * 0.1, (p[1] + q[1]) / 2 - dy * 0.1, 0.0), st_cols[tag], math.atan2(-dx, dy))
    signal_post("signal_%s" % tag, (q[0] + dx * 0.75 - dy * 1.9, q[1] + dy * 0.75 + dx * 1.9, 0.0), math.atan2(-dx, dy))
p0 = rail[stops[st_nodes["st_1"]]]
locomotive("dyn_train", (p0[0] + 0.8, p0[1], 0.0))
for k, (tag, col) in enumerate([("g", "#2DBE6C"), ("p", "#8A4FFF"), ("y", "#FFC83D")]):
    wagon("dyn_car_%s" % tag, (p0[0] - 0.65 - k * 1.25, p0[1], 0.0), col)
water_tower("water_tower", (15.2, -7.5, -0.02))
for k, (x, y) in enumerate([(-15.4, -7.0), (15.3, 6.5)]):
    for j in range(3):
        sphere("coal_%d_%d" % (k, j), (x + j * 0.35, y + (j % 2) * 0.3, 0.1), 0.35, (1, 1, 0.6), mat("coal", "#1E1E2A", 0.4), 8, 5)

# ---------------------------------------------------------------- vila, feira e arredores
for k, (x, y, r) in enumerate([(-6.0, 2.4, -0.4), (-5.8, -1.0, -1.4), (-5.6, -3.9, -2.2), (-8.6, 0.9, 1.6)]):
    igloo("igloo_%d" % k, (x, y, -0.02), 0.95 + (k % 2) * 0.2, r + math.pi / 2)
for k, (x, y, c, r) in enumerate([(5.6, -2.6, "#E2334A", -math.pi / 2), (5.4, 2.2, "#2F7BFF", -math.pi / 2), (8.4, -0.6, "#2DBE6C", math.pi / 2)]):
    market_stall("stall_%d" % k, (x, y, -0.02), c, r)
for k, (x, y, w, roof, rot) in enumerate([(-14.4, -2.8, 1.7, "#C9454A", -math.pi / 2), (-14.6, 2.6, 1.5, "#2F7BFF", -math.pi / 2),
                                          (14.6, -2.9, 1.6, "#8A4FFF", math.pi / 2), (5.0, -11.6, 1.8, "#2DBE6C", 0.0),
                                          (-5.4, -11.7, 1.6, "#FF8A2B", 0.0), (-13.0, 10.8, 1.5, "#E2338C", math.pi * 0.85)]):
    log_cabin("cabin_%d" % k, (x, y, -0.02), w, 1.2, 0.95, roof, rot)
observatory("observatory", (9.0, 16.3, 2.4))
for k in range(4):
    box("obs_stair_%d" % k, (8.6, 14.0 + k * 0.32, 1.2 + (k + 1) * 0.3 - 0.15), (1.0, 0.36, 0.3), mat("platform_stone", "#B8C2DC", 0.8), 0.04)
pines = [(-12.2, -8.6), (-15.5, -10.2), (12.6, -8.8), (16.0, -10.5), (-16.5, 0.5), (16.6, 0.8), (-12.0, 8.4), (12.5, 8.7), (-3.6, 12.8),
         (3.4, 13.0), (-11.6, 14.8), (-6.0, 15.6), (1.6, 16.5), (-1.8, -11.4), (1.4, -12.1), (-8.4, -3.2), (8.6, 3.0), (-17.2, -6.0), (17.4, 4.6),
         (-18.0, 8.0), (18.4, -4.2), (-9.5, 11.0), (14.6, 11.2)]
def ground_z(x, y):
    if y > 12.4 and abs(x) < 15:
        return 1.2
    if (abs(x) / 16.8) ** 5 + (abs(y) / 13.4) ** 5 < 0.97:
        return -0.02
    return -1.6


for k, (x, y) in enumerate(pines):
    z = ground_z(x, y)
    snowy_pine("sway_pine_%d" % k, (x, y, z), 0.95 + (k % 4) * 0.18, ["#2F8F6A", "#237A5A", "#3BA57A"][k % 3])
for k, (x, y) in enumerate([(-11.6, -5.0), (11.5, -5.2), (-11.6, 5.2), (11.5, 5.0), (-4.6, -8.1), (4.4, -8.1), (-4.5, 8.1), (4.6, 8.1)]):
    gas_lamp("gaslamp_%d" % k, (x, y, -0.02), 1.0)
sled("sled_0", (-2.8, -8.6, -0.02), 0.3)
sled("sled_1", (12.0, 2.2, -0.02), 1.8)
for k, (x, y, s) in enumerate([(-13.6, -7.4, 1.0), (13.8, 7.6, 1.2), (-7.6, 9.3, 0.8), (7.8, -9.4, 0.9), (2.4, 9.3, 0.7), (-15.0, 5.6, 1.1)]):
    sphere("snowpile_%d" % k, (x, y, 0.0), 0.6 * s, (1.5, 1.1, 0.55), snow_mat(), 12, 6)
for k, (x, y) in enumerate([(-9.6, -9.2), (9.8, 9.4), (-16.0, 11.5), (15.8, -12.0)]):
    for j in range(3):
        cone("icespike_%d_%d" % (k, j), (x + j * 0.3, y + (j - 1) * 0.25, 0.35 + j * 0.1), 0.18, 0.0, 0.8 + j * 0.25, mat("ice_" + ICE, ICE, 0.08, 0.1), 6)
# montanhas distantes
for k, (x, y, r, h) in enumerate([(-30, 34, 9, 15), (-12, 40, 11, 19), (8, 42, 12, 22), (26, 36, 9, 16), (40, 18, 8, 12), (-42, 16, 8, 13),
                                   (-40, -14, 7, 10), (42, -10, 7, 11), (-20, -40, 8, 10), (22, -42, 9, 12)]):
    mountain("mountain_%d" % k, (x, y, -1.6), r, h, ["#6C7DB0", "#5A6C9A", "#7E92C8"][k % 3])
# ceu: lua e estrelas
sphere("moon", (-38, 60, 38), 3.2, (1, 1, 1), mat("moon_glow", "#FFF6D8", 0.4, emit="#FFF2C8", emit_strength=2.2), 24, 14)
stars = []
for k in range(90):
    a = k * 2.399963
    rr = 0.35 + 0.6 * ((k * 37) % 90) / 90.0
    el = math.radians(18 + 62 * ((k * 53) % 90) / 90.0)
    d = 95
    x = math.cos(a) * math.cos(el) * d
    y = math.sin(a) * math.cos(el) * d
    if y < -20:
        y = -y * 0.6
    stars.append(sphere("star_%d" % k, (x, y + 20, math.sin(el) * d * 0.7), rr, (1, 1, 1), mat("star_glow", "#FFFFFF", 0.3, emit="#E8F0FF", emit_strength=3.0), 6, 4))
join(stars, "starfield")
# auroras: tres conjuntos de cores (o jogo mostra so o da linha atual)
for tag, cols in (("g", ("#3DFFB0", "#5DFF8A", "#2DE0C8")), ("p", ("#B07CFF", "#E266FF", "#8A6BFF")), ("y", ("#FFE36B", "#FFB84A", "#C8FF6B"))):
    for k, (cx, cy, cz, Ln, h, ph, rot) in enumerate([(-8, 52, 18, 76, 16, 0.0, 0.05), (12, 64, 25, 86, 18, 1.7, -0.08), (-2, 44, 29, 60, 12, 3.1, 0.1)]):
        aurora_curtain("drift_aurora_%s_%d" % (tag, k), (cx, cy, cz), Ln, h, cols[k], ph + (ord(tag) % 5), 4.0, rot)

# ---------------------------------------------------------------- bichinhos e NPCs
for k, (x, y, c, r, s) in enumerate([(-2.2, -8.9, "#E2338C", 0.2, 1.0), (7.3, 9.2, "#2F7BFF", 2.6, 0.9), (-7.9, -0.9, "#2DBE6C", 1.4, 0.8), (12.4, -0.2, "#FFC83D", 1.6, 1.0)]):
    snowman("sway_snowman_%d" % k, (x, y, -0.02), c, r, s)
for k, (x, y, r) in enumerate([(-12.8, -1.0, 0.5), (3.1, -9.0, 2.6), (-4.3, 9.6, -0.6), (13.0, 4.0, 3.6), (6.8, -4.6, 1.0)]):
    arctic_fox("bob_fox_%d" % k, (x, y, -0.02), r, 1.2)
for k, (x, y, r) in enumerate([(-16.0, -3.6, 1.6), (16.2, 3.4, -1.5), (-6.8, 14.2, 3.1)]):
    z = 1.2 if y > 12.4 else -0.02
    snowy_owl("sway_owl_%d" % k, (x, y, z), r)
for k, (x, y, r, c) in enumerate([(-15.8, 8.6, 0.4, "#A8754A"), (-14.4, 8.0, 2.8, "#8A5A35"), (15.6, -8.2, 3.6, "#B88A5A")]):
    reindeer("sway_reindeer_%d" % k, (x, y, -0.02), r, c)
for k, (x, y, r) in enumerate([(-1.6, 0.4, 0.5), (1.7, -0.3, 2.8)]):
    seal("bob_seal_%d" % k, (x, y, -0.18), r)
for k, (x, y, z) in enumerate([(-8, -4, 5.5), (9, 6, 6.2), (0, 12, 7.0), (-12, 6, 6.0)]):
    gull("drift_snowbird_%d" % k, (x, y, z), 1.5)


# ---------------------------------------------------------------- palacio de gelo (decorativo, sobre a colina norte)
from lib_castle import themed_castle
ground_poly("hill_castle", [(-14.5, 17.5), (-1.0, 17.5), (-0.5, 26.5), (-15.0, 26.5)], 1.2, 2.8, top=SNOW, side="#7E92C8")
themed_castle("castle_aurora", "aurora", (-7.6, 22.0, 1.2), s=0.9)

merge_static()
uv_unwrap_all()
export_glb(os.path.join(ASSETS, "boards", BID, BID + ".glb"))
