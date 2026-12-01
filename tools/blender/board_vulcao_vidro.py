"""Tabuleiro: Vulcao de Vidro.
Ilha de cinza lilas num mar de lava ROSA. No centro, um vulcao de vidro colorido em faixas
(turquesa, violeta, magenta, ambar) com cratera de lava rosa. Duas trilhas sobem ate a borda da
cratera e servem de atalho:
  * Trilha Norte da Cratera (oeste -> leste pela borda norte)  aresta "!heat_1|key"
  * Trilha Sul da Cratera  (leste -> oeste pela borda sul)    aresta "!heat_2|key"
O calor sobe a cada rodada e fecha as trilhas (sempre com aviso). Um desvio ao norte cruza a
enseada de lava por pontes de vidro ate a ilhota da loja. O carrinho de mina atravessa o tunel
sob o vulcao entre as estacoes mine_a (sul) e mine_b (norte).
Uso: blender -b -P tools/blender/board_vulcao_vidro.py
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
from lib import *
from lib_props import *
from board_common import *

BID = "vulcao_vidro"
reset()
L = Layout(BID)

# ---------------------------------------------------------------- medidas do vulcao
VC = (0.0, 0.6)          # centro do vulcao
V_BASE = 4.8             # raio da base
V_TOP = 2.2              # raio da borda da cratera
RIM_Z = 1.9              # altura da borda
CRATER_R = 1.55          # raio do lago de lava


def vol_z(r):
    if r <= V_TOP:
        return RIM_Z
    if r >= V_BASE:
        return 0.0
    return RIM_Z * (V_BASE - r) / (V_BASE - V_TOP)


def rp(r, ang_deg, dz=0.0):
    a = math.radians(ang_deg)
    x, y = VC[0] + math.cos(a) * r, VC[1] + math.sin(a) * r
    return (x, y, vol_z(r) + dz)


# ---------------------------------------------------------------- grafo
LW, LH, LR, LCY = 17.0, 13.6, 3.4, 0.4
loop_pts = sample_polyline(rounded_rect_path(0, LCY, LW, LH, LR), 1.58, closed=True)
loop = L.chain("L", [(p[0], p[1], 0.0) for p in loop_pts], ["blue"] * len(loop_pts))
L.link(loop[-1], loop[0])

used = set()


def pick(pt):
    k = min([k for k in loop if k not in used], key=lambda k: math.dist(L.nodes[k]["pos"][:2], pt[:2]))
    used.add(k)
    return k


a_in = pick((-8.5, 3.0))
a_out = pick((8.5, 3.0))
b_in = pick((8.5, -1.8))
b_out = pick((-8.5, -1.8))
c_in = pick((4.8, 7.2))
c_out = pick((-4.8, 7.2))


def flat_run(a, b, spacing=1.45):
    pts = sample_polyline([a, b], spacing)
    return [(p[0], p[1], 0.0) for p in pts[1:]]


def crater_route(prefix, entry, exit_, ang_up, ang_down, rim_angles, types, tag, cond):
    """Atalho que sobe pela encosta (ang_up), contorna a borda e desce (ang_down)."""
    pin = L.nodes[entry]["pos"]
    pout = L.nodes[exit_]["pos"]
    pts = flat_run(pin, rp(V_BASE, ang_up))
    pts.append(rp(3.5, ang_up, 0.06))
    for a in rim_angles:
        pts.append(rp(V_TOP, a, 0.06))
    pts.append(rp(3.5, ang_down, 0.06))
    down = [rp(V_BASE, ang_down)] + flat_run(rp(V_BASE, ang_down), pout)[:-1]
    pts += down
    ids = L.chain(prefix, pts, types[:len(pts)] + ["blue"] * max(0, len(pts) - len(types)), close_to=exit_)
    L.link(entry, ids[0], cond=cond)
    for k in ids:
        L.nodes[k]["tags"].append(tag)
    return ids


route_a = crater_route("A", a_in, a_out, 150, 30, [150, 110, 70, 30],
                       ["blue", "red", "blue", "event", "lucky", "item", "red", "event", "blue", "unlucky", "blue", "blue"],
                       "heat_route_1", "!heat_1|key")
route_b = crater_route("B", b_in, b_out, -30, -150, [-30, -70, -110, -150],
                       ["blue", "event", "blue", "red", "item", "duel", "lucky", "red", "blue", "event", "red", "blue"],
                       "heat_route_2", "!heat_2|key")

# desvio norte pelas pontes de vidro e ilhota da loja (sempre aberto)
c_poly = [L.nodes[c_in]["pos"], (5.1, 8.8, 0.25), (3.0, 9.75, 0.45), (0.0, 9.95, 0.45), (-3.0, 9.75, 0.45), (-5.1, 8.8, 0.25), L.nodes[c_out]["pos"]]
c_pts = sample_polyline(c_poly, 1.5)[1:-1]
c_types = ["blue", "lucky", "item", "blue", "shop", "blue", "event", "duel", "blue", "red"]
route_c = L.chain("C", c_pts, c_types[:len(c_pts)], close_to=c_out)
L.link(c_in, route_c[0])
for k in route_c:
    L.nodes[k]["tags"].append("glass_bridge")
shop_c = [k for k in route_c if L.nodes[k]["type"] == "shop"][0]
L.nodes[shop_c]["deco"] = (0.0, 1.55, 0.05)

# casas especiais do anel
specials = [
    ("start", (-2.6, -6.4)), ("station", (1.6, -6.4)), ("crystal_spot", (6.6, -6.2)), ("shop", (8.5, -4.6)),
    ("crystal_spot", (8.5, 0.6)), ("station", (0.0, 7.2)), ("crystal_spot", (-6.9, 6.9)), ("bank", (-8.5, 0.6)),
    ("crystal_spot", (-7.2, -5.6)), ("lucky", (4.0, -6.4)), ("duel", (-8.5, 5.0)), ("unlucky", (8.5, 5.2)),
    ("item", (-5.0, -6.4)), ("event", (8.0, -5.9)), ("event", (-2.5, 7.2)), ("item", (6.9, 6.9)), ("red", (-8.5, -3.6)),
    ("red", (8.5, -3.2)), ("event", (-8.5, 2.0)), ("red", (2.6, 7.2)),
]
for typ, pt in specials:
    k = pick(pt)
    L.nodes[k]["type"] = typ
    if typ == "station":
        L.nodes[k]["tags"].append("mine_a" if pt[1] < 0 else "mine_b")
# o resto do anel: ritmo azul com vermelhas e eventos esparsos
fill = ["blue", "blue", "red", "blue", "event", "blue", "blue", "item", "blue", "red", "blue", "lucky"]
fi = 0
for k in loop:
    if k in used:
        continue
    L.nodes[k]["type"] = fill[fi % len(fill)]
    fi += 1
# predios de loja/banco do lado de fora do anel
for k in loop:
    n = L.nodes[k]
    if n["type"] in ("shop", "bank"):
        p = n["pos"]
        d = math.hypot(p[0], p[1] - LCY) or 1
        n["deco"] = (p[0] / d * 1.9, (p[1] - LCY) / d * 1.9, 0.0)

# tipos trocados depois de criados: atualiza largada e lista de cristais
L.start = [k for k in L.order if L.nodes[k]["type"] == "start"][0]
L.crystal_spots = [k for k in L.order if L.nodes[k]["type"] == "crystal_spot"]

st_a = [k for k in loop if "mine_a" in L.nodes[k]["tags"]][0]
st_b = [k for k in loop if "mine_b" in L.nodes[k]["tags"]][0]
PA = L.nodes[st_a]["pos"]
PB = L.nodes[st_b]["pos"]
PORTAL_S = rp(V_BASE - 0.3, -90)
PORTAL_N = rp(V_BASE - 0.3, 90)
mine_path = [PA, (PA[0] - 0.4, PA[1] + 0.9, 0.0), (PORTAL_S[0], PORTAL_S[1] - 0.2, 0.0), (PORTAL_N[0], PORTAL_N[1] + 0.2, 0.0), (PB[0], PB[1] - 0.9, 0.0), PB]

counts = {}
for k, n in L.nodes.items():
    counts[n["type"]] = counts.get(n["type"], 0) + 1
steps = sum(v for t, v in counts.items() if t not in ("start", "shop", "crystal_spot", "junction", "station", "stall", "dock", "gate"))
print("VULCAO nos=%d contam=%d tipos=%s" % (len(L.nodes), steps, counts))

L.write({
    "flyover": [[[-18, 10, 15], [0, 0, 0]], [[0, 14, 19], [0, 1, 0]], [[17, 9, 8], [0, 1, 0]], [[8, 13, -15], [0, 1, -2]], [[0, 20, 15], [0, 0, 0]]],
    "overview": [[0, 25, 16], [0, 0, -0.5]],
    "mine_path": [to_godot(p) for p in mine_path],
    "heat_max": 5,
    "env": {"sky_top": "#33237E", "sky_horizon": "#FF8FC4", "ground": "#FF4FA3", "sun": [-48, -28], "sun_color": "#FFE6F0",
            "ambient": ["embers"], "fog": "#D97BB8", "fog_density": 0.0012, "saturation": 1.2, "ambient_energy": 0.55, "exposure": 0.95,
            "water_deep": "#FF2F8E", "water_shallow": "#FF9CCD"},
})

# ================================================================= diorama
ASH_TOP = "#6B5B95"      # cinza vulcanica lilas
ROCK = "#45306A"         # rocha violeta
ROCK_DK = "#2E2047"
GLASS = ["#35D6C8", "#8A4FFF", "#E2338C", "#FFB23F", "#5FD8FF", "#FF6BB5"]


def glass_mat(col, emit=0.25):
    return mat("glass_" + col, col, 0.08, 0.15, emit=col, emit_strength=emit)


def lava_mat(strength=2.2):
    return mat("lava_glow", "#FF5FB0", 0.3, emit="#FF3FA0", emit_strength=strength)


def shard(name, base, h, r, col, tilt=(0.0, 0.0), sides=6):
    """Prisma de cristal com ponta (formas facetadas, sem suavizar)."""
    x, y, z = base
    body = cyl(name + "_p", (0, 0, h * 0.35), r, h * 0.7, glass_mat(col), sides, smooth=False)
    tip = cone(name + "_t", (0, 0, h * 0.7 + h * 0.15), r, 0.0, h * 0.3, glass_mat(col), sides)
    for p in tip.data.polygons:
        p.use_smooth = False
    o = join([body, tip], name)
    o.rotation_euler = (tilt[0], tilt[1], 0)
    o.location = (x, y, z)
    apply_all(o)
    return o


def crystal_cluster(name, loc, s=1.0, cols=("#35D6C8", "#8A4FFF", "#FF6BB5")):
    x, y, z = loc
    parts = [sphere(name + "_rock", (x, y, z + 0.05 * s), 0.38 * s, (1.2, 1.0, 0.45), mat("rock_" + ROCK, ROCK, 0.85), 8, 5)]
    spec = [(0, 0, 1.1, 0.16, 0, 0), (0.18, 0.05, 0.75, 0.11, 0.35, 0.2), (-0.17, 0.08, 0.7, 0.1, -0.3, 0.25),
            (0.05, -0.18, 0.6, 0.1, 0.1, -0.4), (-0.06, 0.2, 0.5, 0.08, -0.2, 0.45)]
    for i, (dx, dy, h, r, tx, ty) in enumerate(spec):
        parts.append(shard(name + "_s%d" % i, (x + dx * s, y + dy * s, z), h * s, r * s, cols[i % len(cols)], (ty, tx)))
    return join(parts, name)


def geode(name, loc, s=1.0, inner="#8A4FFF", rot=0.0):
    """Meia-geode aberta: casca de rocha com cristais roxos dentro."""
    x, y, z = loc
    shell = sphere(name + "_shell", (0, 0, 0), 0.55 * s, (1, 1, 0.8), mat("rock_" + ROCK_DK, ROCK_DK, 0.85), 10, 6)
    inside = sphere(name + "_in", (0, -0.05 * s, 0.02), 0.47 * s, (1, 1, 0.72), glass_mat(inner, 0.6), 10, 6)
    parts = [shell, inside]
    for i in range(6):
        a = i * math.pi / 3
        parts.append(shard(name + "_c%d" % i, (math.cos(a) * 0.22 * s, -0.3 * s, math.sin(a) * 0.22 * s + 0.05), 0.28 * s, 0.05 * s, inner, (math.pi / 2, 0)))
    o = join(parts, name)
    for p in o.data.polygons:
        p.use_smooth = False
    o.rotation_euler = (0, 0, rot)
    o.location = (x, y, z + 0.25 * s)
    apply_all(o)
    return o


def glass_tree(name, loc, s=1.0, col="#35D6C8"):
    """Arvore de vidro: tronco retorcido de obsidiana e copa de prismas."""
    x, y, z = loc
    parts = [tube(name + "_trunk", [(x, y, z), (x + 0.08 * s, y, z + 0.5 * s), (x - 0.05 * s, y + 0.05 * s, z + 1.0 * s)], 0.08 * s, mat("obsidian", "#2B1F3D", 0.2, 0.3))]
    for i, (dx, dy, dz, r) in enumerate([(0, 0, 1.25, 0.42), (0.3, 0.1, 1.05, 0.3), (-0.28, -0.08, 1.1, 0.3), (0.05, 0.25, 1.5, 0.26)]):
        o = sphere(name + "_l%d" % i, (x + dx * s, y + dy * s, z + dz * s), r * s, (1, 1, 1.15), glass_mat(col, 0.35), 6, 4)
        for p in o.data.polygons:
            p.use_smooth = False
        parts.append(o)
    o = join(parts, name)
    set_origin(o, (x, y, z))
    return o


def glass_hut(name, loc, dome="#5FD8FF", trim="#FFB23F", rot=0.0, s=1.0):
    """Oficina de sopradores de vidro: base de tijolo, cupula de vidro, forno e chamine."""
    x, y, z = loc
    parts = [cyl(name + "_base", (0, 0, 0.35 * s), 0.75 * s, 0.7 * s, mat("brick_lilac", "#E9D8FF", 0.7), 20, bevel=0.04),
             sphere(name + "_dome", (0, 0, 0.7 * s), 0.74 * s, (1, 1, 0.85), glass_mat(dome, 0.3), 20, 12),
             torus(name + "_ring", (0, 0, 0.7 * s), 0.76 * s, 0.05 * s, mat("brass", "#E5B54A", 0.3, 0.8)),
             box(name + "_door", (0, -0.72 * s, 0.3 * s), (0.36 * s, 0.12, 0.56 * s), mat("door_" + trim, trim, 0.5), 0.05),
             cyl(name + "_chim", (0.42 * s, 0.3 * s, 1.35 * s), 0.11 * s, 0.9 * s, mat("brick", "#C9654A", 0.7), 10),
             sphere(name + "_furn", (0, -0.75 * s, 0.82 * s), 0.12 * s, (1.4, 0.5, 1), lava_mat(2.5), 10, 6)]
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        parts.append(sphere(name + "_vase%d" % k, (math.cos(a) * 0.95 * s, math.sin(a) * 0.95 * s, 0.14 * s), 0.13 * s, (1, 1, 1.3), glass_mat(GLASS[k], 0.3), 10, 8))
    o = join(parts, name)
    o.rotation_euler = (0, 0, rot)
    o.location = (x, y, z)
    apply_all(o)
    return o


def rails(name, pts, gauge=0.42):
    iron = mat("rail_iron", "#5A5873", 0.35, 0.7)
    wood = mat("sleeper", "#8A5A35", 0.8)
    parts = []
    for side in (-1, 1):
        rpts = []
        for i, p in enumerate(pts):
            q = pts[min(i + 1, len(pts) - 1)]
            o = pts[max(i - 1, 0)]
            dx, dy = q[0] - o[0], q[1] - o[1]
            d = math.hypot(dx, dy) or 1
            nx, ny = -dy / d, dx / d
            rpts.append((p[0] + nx * gauge / 2 * side, p[1] + ny * gauge / 2 * side, p[2] + 0.07))
        parts.append(tube(name + "_r%d" % side, rpts, 0.025, iron, 6))
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        seg = math.dist(a[:2], b[:2])
        n = max(1, int(seg / 0.35))
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        for k in range(n):
            t = k / n
            parts.append(box(name + "_sl", (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t + 0.03), (0.12, gauge + 0.2, 0.05), wood, 0.01, rot=(0, 0, ang)))
    return join(parts, name)


def minecart(name, loc, rot=0.0, ore="#FF6BB5"):
    x, y, z = loc
    parts = [box(name + "_tub", (0, 0, 0.36), (0.8, 0.55, 0.38), mat("cart_red", "#E2338C", 0.45, 0.2), 0.06),
             box(name + "_rim", (0, 0, 0.56), (0.86, 0.6, 0.05), mat("brass", "#E5B54A", 0.3, 0.8), 0.02)]
    for sx in (-0.26, 0.26):
        for sy in (-0.27, 0.27):
            parts.append(cyl(name + "_w", (sx, sy, 0.13), 0.12, 0.06, mat("rail_iron", "#5A5873", 0.35, 0.7), 12, rot=(math.pi / 2, 0, 0)))
    for k, (dx, dy) in enumerate([(-0.18, -0.08), (0.12, 0.1), (0.0, -0.05), (0.2, -0.12), (-0.15, 0.13)]):
        o = sphere(name + "_ore%d" % k, (dx, dy, 0.62), 0.12, (1, 1, 0.9), glass_mat([ore, "#35D6C8", "#FFB23F"][k % 3], 0.5), 6, 4)
        for p in o.data.polygons:
            p.use_smooth = False
        parts.append(o)
    o = join(parts, name)
    o.rotation_euler = (0, 0, rot)
    o.location = (x, y, z)
    return o


def mine_portal(name, loc, rot=0.0):
    x, y, z = loc
    wood = mat("beam_wood", "#9A6438", 0.75)
    parts = [box(name + "_hole", (0, 0.15, 0.6), (1.1, 0.4, 1.2), mat("tunnel_dark", "#1E1428", 0.9), 0.15)]
    for sx in (-0.65, 0.65):
        parts.append(box(name + "_post", (sx, -0.1, 0.7), (0.18, 0.2, 1.4), wood, 0.03))
    parts.append(box(name + "_lintel", (0, -0.1, 1.45), (1.6, 0.24, 0.22), wood, 0.03))
    parts.append(box(name + "_sign", (0, -0.24, 1.75), (0.8, 0.06, 0.3), mat("sign_cream", "#FFF6E5", 0.6), 0.03))
    parts.append(sphere(name + "_lamp", (0.65, -0.3, 1.25), 0.1, (1, 1, 1.2), mat("lamp_glow", "#FFE9A0", 0.2, emit="#FFE9A0", emit_strength=3.0), 10, 8))
    o = join(parts, name)
    o.rotation_euler = (0, 0, rot)
    o.location = (x, y, z)
    apply_all(o)
    return o


def salamander(name, loc, col="#FF8A2B", spot="#FFE94A", rot=0.0, s=1.0):
    """Salamandra de fogo fofinha (NPC decorativo)."""
    x, y, z = loc
    body = mat("sal_" + col, col, 0.5)
    parts = [sphere(name + "_body", (0, 0, 0.16 * s), 0.18 * s, (1.6, 0.9, 0.75), body, 14, 10),
             sphere(name + "_head", (0.3 * s, 0, 0.24 * s), 0.14 * s, (1.1, 1, 0.9), body, 14, 10),
             tube(name + "_tail", [(-0.25 * s, 0, 0.15 * s), (-0.45 * s, 0.1 * s, 0.12 * s), (-0.6 * s, 0.02 * s, 0.2 * s)], 0.05 * s, body, 8)]
    for sy in (-1, 1):
        parts.append(sphere(name + "_eye", (0.4 * s, sy * 0.07 * s, 0.31 * s), 0.035 * s, (1, 1, 1), mat("eye_black", "#1E1428", 0.3), 8, 6))
        for sx in (-0.12, 0.14):
            parts.append(sphere(name + "_leg", (sx * s, sy * 0.13 * s, 0.05 * s), 0.05 * s, (1.2, 1, 0.7), body, 8, 6))
    for k in range(3):
        parts.append(sphere(name + "_spot%d" % k, ((-0.12 + k * 0.12) * s, 0, 0.29 * s), 0.04 * s, (1, 1, 0.6), mat("spot_" + spot, spot, 0.4, emit=spot, emit_strength=0.8), 8, 6))
    o = join(parts, name)
    o.rotation_euler = (0, 0, rot)
    o.location = (x, y, z)
    apply_all(o)
    set_origin(o, (x, y, z))
    return o


def fire_moth(name, loc, s=1.0, wing="#FFB23F"):
    x, y, z = loc
    parts = [sphere(name + "_b", (x, y, z), 0.07 * s, (1, 1, 2.2), mat("moth_body", "#5A3A22", 0.6), 8, 6)]
    for sd in (-1, 1):
        parts.append(sphere(name + "_w", (x + sd * 0.16 * s, y, z + 0.04 * s), 0.14 * s, (1.2, 0.2, 1), mat("moth_" + wing, wing, 0.4, emit=wing, emit_strength=1.2), 10, 6, rot=(0, sd * 0.4, 0)))
    return join(parts, name)


def lava_fish(name, loc, rot=0.0):
    x, y, z = loc
    parts = [sphere(name + "_b", (0, 0, 0), 0.22, (1.5, 0.7, 0.9), mat("fish_glass", "#FFE94A", 0.15, emit="#FFB23F", emit_strength=0.6), 12, 8),
             cone(name + "_tail", (-0.32, 0, 0), 0.14, 0.0, 0.2, mat("fish_fin", "#FF6BB5", 0.4), 8, rot=(0, -math.pi / 2, 0))]
    for sy in (-1, 1):
        parts.append(sphere(name + "_eye", (0.2, sy * 0.11, 0.06), 0.035, (1, 1, 1), mat("eye_black", "#1E1428", 0.3), 8, 6))
    o = join(parts, name)
    o.rotation_euler = (0, -0.5, rot)
    o.location = (x, y, z)
    apply_all(o)
    return o


def mole_miner(name, loc, rot=0.0):
    """Toupeira mineira com capacete-lanterna e picareta."""
    x, y, z = loc
    fur = mat("mole_fur", "#8A6A9A", 0.8)
    parts = [sphere(name + "_body", (0, 0, 0.3), 0.26, (1, 0.9, 1.1), fur, 14, 10),
             sphere(name + "_snout", (0, -0.24, 0.36), 0.07, (1, 1, 1), mat("nose_pink", "#FF8AB5", 0.4), 10, 8),
             sphere(name + "_hat", (0, 0, 0.55), 0.17, (1, 1, 0.6), mat("helmet_yellow", "#FFC83D", 0.35), 14, 8),
             sphere(name + "_light", (0, -0.15, 0.6), 0.05, (1, 1, 1), mat("lamp_glow", "#FFE9A0", 0.2, emit="#FFE9A0", emit_strength=3.0), 8, 6),
             cyl(name + "_pick", (0.28, -0.05, 0.35), 0.025, 0.55, mat("trunk_#8A5A35", "#8A5A35", 0.8), 8, rot=(0.3, 0, 0)),
             box(name + "_head", (0.28, -0.13, 0.62), (0.08, 0.38, 0.06), mat("rail_iron", "#5A5873", 0.35, 0.7), 0.02)]
    for sx in (-1, 1):
        parts.append(sphere(name + "_eye", (sx * 0.08, -0.2, 0.43), 0.025, (1, 1, 1), mat("eye_black", "#1E1428", 0.3), 8, 6))
        parts.append(sphere(name + "_foot", (sx * 0.12, -0.08, 0.04), 0.07, (1, 1.3, 0.5), mat("nose_pink", "#FF8AB5", 0.4), 8, 6))
    o = join(parts, name)
    o.rotation_euler = (0, 0, rot)
    o.location = (x, y, z)
    apply_all(o)
    return o


def glass_snail(name, loc, shell="#8A4FFF", rot=0.0):
    x, y, z = loc
    parts = [sphere(name + "_foot", (0, 0, 0.06), 0.12, (2.2, 0.8, 0.5), mat("snail_body", "#FFE0B8", 0.6), 12, 8),
             sphere(name + "_shell", (-0.04, 0, 0.22), 0.16, (1, 0.8, 1), glass_mat(shell, 0.4), 12, 8),
             torus(name + "_spiral", (-0.04, 0.0, 0.22), 0.08, 0.025, glass_mat("#FFE94A", 0.4), rot=(math.pi / 2, 0, 0))]
    for sy in (-1, 1):
        parts.append(cyl(name + "_ant", (0.25, sy * 0.04, 0.18), 0.012, 0.16, mat("snail_body", "#FFE0B8", 0.6), 6, rot=(0, 0.3, 0)))
        parts.append(sphere(name + "_tip", (0.28, sy * 0.04, 0.26), 0.022, (1, 1, 1), mat("eye_black", "#1E1428", 0.3), 6, 4))
    o = join(parts, name)
    o.rotation_euler = (0, 0, rot)
    o.location = (x, y, z)
    apply_all(o)
    set_origin(o, (x, y, z))
    return o


def geyser(name, loc):
    x, y, z = loc
    parts = [cone(name + "_mound", (x, y, z + 0.15), 0.5, 0.18, 0.3, mat("rock_" + ROCK, ROCK, 0.85), 10),
             cyl(name + "_pool", (x, y, z + 0.31), 0.16, 0.03, lava_mat(2.0), 12)]
    return join(parts, name)


def steam(name, loc, s=1.0):
    x, y, z = loc
    m = mat("steam_white", "#FFF0F8", 0.9)
    return join([sphere(name + "_a", (x, y, z), 0.28 * s, (1, 1, 0.8), m, 10, 6),
                 sphere(name + "_b", (x + 0.18 * s, y + 0.05 * s, z + 0.3 * s), 0.22 * s, (1, 1, 0.8), m, 10, 6),
                 sphere(name + "_c", (x - 0.12 * s, y - 0.05 * s, z + 0.55 * s), 0.18 * s, (1, 1, 0.8), m, 10, 6)], name)


def signpost(name, loc, text_col="#E2338C", rot=0.0):
    x, y, z = loc
    wood = mat("beam_wood", "#9A6438", 0.75)
    parts = [cyl(name + "_pole", (0, 0, 0.55), 0.05, 1.1, wood, 8),
             box(name + "_board", (0.15, 0, 0.95), (0.6, 0.06, 0.24), mat("sign_cream", "#FFF6E5", 0.6), 0.03),
             extrude_shape(name + "_arrow", [(0.42, 0.0), (0.56, 0.12), (0.42, 0.24)], 0.07, loc=(0.0, 0.035, 0.83), material=mat("sign_" + text_col, text_col, 0.5), rot=(math.pi / 2, 0, 0)),
             sphere(name + "_flame", (0, 0, 1.18), 0.07, (1, 1, 1.4), lava_mat(2.0), 8, 6)]
    o = join(parts, name)
    o.rotation_euler = (0, 0, rot)
    o.location = (x, y, z)
    apply_all(o)
    return o


def glass_bridge(name, a, b, width=1.25, col="#5FD8FF"):
    """Ponte de vidro em arco com pilares de obsidiana."""
    ax, ay, az = a
    bx, by, bz = b
    L_ = math.hypot(bx - ax, by - ay)
    ang = math.atan2(by - ay, bx - ax)
    n = max(3, int(L_ / 0.45))
    parts = []
    for i in range(n):
        t = (i + 0.5) / n
        px, py, pz = ax + (bx - ax) * t, ay + (by - ay) * t, az + (bz - az) * t
        parts.append(box(name + "_tile%d" % i, (px, py, pz - 0.1), (L_ / n * 0.94, width, 0.1), glass_mat(GLASS[i % 4] if col is None else col, 0.35), 0.02, rot=(0, -math.atan2(bz - az, L_), ang)))
    for side in (-1, 1):
        ox, oy = -math.sin(ang) * width / 2 * side, math.cos(ang) * width / 2 * side
        pts = [(ax + (bx - ax) * t + ox, ay + (by - ay) * t + oy, az + (bz - az) * t + 0.42) for t in [k / 6 for k in range(7)]]
        parts.append(tube(name + "_rail%d" % side, pts, 0.035, mat("brass", "#E5B54A", 0.3, 0.8), 8))
        for k in range(4):
            t = k / 3
            px, py, pz = ax + (bx - ax) * t + ox, ay + (by - ay) * t + oy, az + (bz - az) * t
            parts.append(cyl(name + "_post", (px, py, pz + 0.2), 0.04, 0.45, mat("brass", "#E5B54A", 0.3, 0.8), 8))
    for t in (0.33, 0.66):
        px, py, pz = ax + (bx - ax) * t, ay + (by - ay) * t, az + (bz - az) * t
        parts.append(cyl(name + "_pier", (px, py, (pz - 0.15 - 0.9) / 2 + 0.0 - 0.0), 0.2, pz - 0.15 + 0.9, mat("obsidian", "#2B1F3D", 0.2, 0.3), 8))
    return join(parts, name)


def thermometer(name, loc):
    """Medidor de calor (a coluna dyn_heat_fill e escalada pelo jogo)."""
    x, y, z = loc
    frame = mat("thermo_frame", "#FFF6E5", 0.5)
    parts = [box(name + "_plinth", (x, y, z + 0.2), (1.0, 0.8, 0.4), mat("rock_" + ROCK, ROCK, 0.85), 0.08),
             sphere(name + "_bulb", (x, y, z + 0.7), 0.32, (1, 1, 1), lava_mat(2.4), 16, 12),
             cyl(name + "_tube", (x, y, z + 1.95), 0.17, 2.4, mat("thermo_glass", "#E8F7FF", 0.05, alpha=0.35), 16),
             cyl(name + "_cap", (x, y, z + 3.2), 0.2, 0.14, frame, 16, bevel=0.03)]
    for k in range(6):
        parts.append(box(name + "_tick%d" % k, (x + 0.24, y - 0.05, z + 0.95 + k * 0.42), (0.16, 0.06, 0.05), frame, 0.01))
    base = join(parts, name)
    # lampadas de nivel (dyn_heat_lamp_N) acendem conforme o calor
    for k in range(5):
        col = ["#FFE94A", "#FFB23F", "#FF8A2B", "#FF4A8A", "#FF2F8E"][k]
        sphere("dyn_heat_lamp_%d" % (k + 1), (x - 0.3, y - 0.12, z + 1.2 + k * 0.42), 0.09, (1, 1, 1), mat("heatlamp_%d" % k, col, 0.2, emit=col, emit_strength=3.0), 10, 8)
    fill = cyl("dyn_heat_fill", (x, y, z + 0.85 + 1.15), 0.11, 2.3, lava_mat(2.6), 12)
    set_origin(fill, (x, y, z + 0.85))
    return base


def barrier(name, loc, rot=0.0):
    """Barreira de vidro incandescente que sobe quando a trilha fecha (dyn_barrier_*)."""
    x, y, z = loc
    parts = []
    for k in range(5):
        dx = -0.6 + k * 0.3
        h = 0.9 + (0.25 if k % 2 == 0 else 0.0)
        parts.append(shard(name + "_sp%d" % k, (dx, 0, 0), h, 0.12, ["#FF2F8E", "#FF6BB5", "#FFB23F"][k % 3], (0, (k - 2) * 0.12)))
    parts.append(box(name + "_band", (0, 0, 0.3), (1.5, 0.18, 0.16), mat("obsidian", "#2B1F3D", 0.2, 0.3), 0.04))
    o = join(parts, name)
    o.rotation_euler = (0, 0, rot)
    o.location = (x, y, z)
    apply_all(o)
    set_origin(o, (x, y, z))
    return o


def lava_pool(name, loc, rx, ry):
    x, y, z = loc
    pts = [(x + math.cos(k * math.pi / 12) * rx, y + math.sin(k * math.pi / 12) * ry) for k in range(24)]
    water_plane(name, pts, z, "#FF4FA3")
    rim = []
    for k in range(10):
        a = k * math.pi / 5 + 0.2
        rim.append(rock(name + "_rim%d" % k, (x + math.cos(a) * rx * 1.05, y + math.sin(a) * ry * 1.05, z - 0.12), 0.55 + (k % 3) * 0.12, ROCK))
    return join(rim, name + "_rocks")


# ---------------------------------------------------------------- terreno
# mar de lava rosa
water_plane("lava_sea", rounded_rect_pts(0, 2, 80, 70, 10), -0.62, "#FF4FA3")
# ilha principal (cinza lilas) com contorno organico
island = [(-12.8, -7.4), (-6.0, -7.7), (2.0, -7.75), (8.5, -7.7), (12.6, -7.0), (13.6, -3.0), (13.4, 3.5), (12.4, 7.6),
          (8.0, 8.5), (6.0, 8.3), (4.6, 8.0), (2.6, 7.9), (0.0, 8.0), (-2.6, 7.9), (-4.6, 8.0), (-6.0, 8.3), (-8.0, 8.6), (-12.4, 7.8),
          (-13.6, 3.2), (-13.8, -3.4)]
ground_poly("ground_main", island, -0.08, 1.4, top=ASH_TOP, side=ROCK)
# praia sul, um degrau abaixo
ground_poly("ground_shore", [(-12.0, -11.6), (-4.0, -12.2), (4.0, -12.0), (11.5, -11.0), (12.8, -7.6), (12.4, -7.2), (-12.6, -7.2), (-13.0, -8.4)], -0.38, 0.9, top="#8E7BB8", side=ROCK_DK)
# terracos leste/oeste (nivel mais alto) com escadas
for sx in (-1, 1):
    pts = [(sx * 10.2, -4.0), (sx * 13.2, -4.4), (sx * 13.4, 4.2), (sx * 10.2, 4.4)]
    if sx < 0:
        pts = pts[::-1]
    ground_poly("terrace_%d" % sx, pts, 0.62, 1.2, top="#7D6BA8", side=ROCK)
    for k in range(3):
        h = (k + 1) * 0.2
        box("stair_%d_%d" % (sx, k), (sx * (9.55 + k * 0.24), 0.2, h / 2 - 0.05), (0.3, 1.2, h + 0.1), mat("rock_" + ROCK, ROCK, 0.85), 0.03)
# ilhota da loja na enseada norte
ground_disc("islet_shop", (0.0, 10.7, 0.33), 2.35, 1.1, top="#7D6BA8", side=ROCK)
# planalto norte (dois niveis) de onde caem cascatas de lava
ground_poly("mesa_north_1", [(-16, 12.6), (-6, 12.8), (-2.6, 13.4), (2.6, 13.4), (6, 12.8), (16, 12.6), (17, 19), (-17, 19)], 1.1, 2.0, top="#7D6BA8", side=ROCK)
ground_poly("mesa_north_2", [(-14, 15.4), (-4, 15.0), (4, 15.0), (14, 15.4), (15, 20), (-15, 20)], 2.6, 1.6, top="#8A78B5", side=ROCK_DK)
for k, x in enumerate((-8.5, 8.5)):
    tube("lavafall_flow_%d" % k, [(x, 12.9, 1.15), (x, 12.6, 0.6), (x, 12.3, -0.3)], 0.42, lava_mat(1.6))
# ilhotas de cristal no mar de lava
for k, (x, y, r) in enumerate([(-17.5, -4.0, 1.6), (17.8, -1.0, 1.8), (-15.5, 10.5, 1.3), (16.0, 9.5, 1.2), (-9.0, -15.0, 1.4), (9.5, -15.5, 1.5)]):
    ground_disc("islet_%d" % k, (x, y, -0.25), r, 0.8, top="#7D6BA8", side=ROCK_DK)
    crystal_cluster("islet_crystals_%d" % k, (x, y, -0.2), 1.3 + (k % 3) * 0.3, (GLASS[k % 6], GLASS[(k + 2) % 6], GLASS[(k + 4) % 6]))

# estrada (casas sobre pedras claras)
L.road("road", col="#FFE3C2", edge="#C98A5A")

# ---------------------------------------------------------------- vulcao de vidro
bands = [(0.0, 0.45, "#35D6C8"), (0.45, 0.95, "#5FD8FF"), (0.95, 1.4, "#8A4FFF"), (1.4, RIM_Z, "#E2338C")]
vparts = []
for i, (z0, z1, col) in enumerate(bands):
    r0 = V_BASE - z0 / RIM_Z * (V_BASE - V_TOP)
    r1 = V_BASE - z1 / RIM_Z * (V_BASE - V_TOP)
    c = cone("volcano_band%d" % i, (VC[0], VC[1], (z0 + z1) / 2 - 0.02), r0, r1, z1 - z0 + 0.02, glass_mat(col, 0.22), 14)
    for p in c.data.polygons:
        p.use_smooth = False
    vparts.append(c)
rim = torus("volcano_rim", (VC[0], VC[1], RIM_Z - 0.02), (V_TOP + CRATER_R) / 2 + 0.05, (V_TOP - CRATER_R) / 2 + 0.06, glass_mat("#FFB23F", 0.25), seg=28, mseg=10, scale=(1, 1, 0.45))
vparts.append(rim)
vparts.append(cyl("volcano_floor", (VC[0], VC[1], RIM_Z - 0.18), CRATER_R + 0.1, 0.2, mat("obsidian", "#2B1F3D", 0.2, 0.3), 24))
join(vparts, "volcano")
lava_pool_c = water_plane("crater_lava", [(VC[0] + math.cos(k * math.pi / 14) * CRATER_R, VC[1] + math.sin(k * math.pi / 14) * CRATER_R) for k in range(28)], RIM_Z - 0.1, "#FF4FA3")
sphere("glow_crater_core", (VC[0], VC[1], RIM_Z - 0.05), 0.55, (1, 1, 0.35), lava_mat(3.0), 16, 8)
for k, (dx, dy, z) in enumerate([(0.2, 0.1, 2.9), (-0.3, -0.2, 3.4), (0.1, -0.35, 3.9)]):
    sphere("bob_lava_blob_%d" % k, (VC[0] + dx, VC[1] + dy, z), 0.16 - k * 0.03, (1, 1, 1.2), lava_mat(3.0), 10, 8)
for k in range(3):
    steam("drift_smoke_%d" % k, (VC[0] + (k - 1) * 0.6, VC[1] + 0.2, 4.6 + k * 0.9), 1.6 + k * 0.3)
# grandes cristais saindo da encosta (longe das trilhas)
for k, ang in enumerate([-5, 60, 120, 185, 235, 300]):
    r = 3.9
    x, y, z = rp(r, ang)
    tilt_out = 0.45
    shard("volcano_shard_%d" % k, (x, y, z - 0.25), 1.4 + (k % 2) * 0.5, 0.26, GLASS[(k + 1) % 6],
          (math.sin(math.radians(ang)) * -tilt_out, math.cos(math.radians(ang)) * tilt_out))
# escadas de pedra nas trilhas da encosta
for ang in (150, 30, -30, -150):
    for k in range(5):
        r = V_BASE - 0.35 - k * 0.5
        x, y, z = rp(r, ang)
        box("vstair_%d_%d" % (ang, k), (x, y, z - 0.06), (0.5, 1.15, 0.18), mat("road_#FFE3C2", "#FFE3C2", 0.85), 0.03, rot=(0, 0, math.radians(ang)))
# portais do tunel e trilhos do carrinho
mine_portal("mine_portal_s", (PORTAL_S[0], PORTAL_S[1] - 0.3, 0.0), 0.0)
mine_portal("mine_portal_n", (PORTAL_N[0], PORTAL_N[1] + 0.3, 0.0), math.pi)
rails("rails_s", [(PA[0], PA[1] + 0.55, 0.0), (PA[0] - 0.4, PA[1] + 1.2, 0.0), (PORTAL_S[0] + 0.1, PORTAL_S[1] - 0.6, 0.0), (PORTAL_S[0], PORTAL_S[1] + 0.1, 0.0)])
rails("rails_n", [(PB[0], PB[1] - 0.55, 0.0), (PB[0] - 0.1, PB[1] - 1.0, 0.0), (PORTAL_N[0], PORTAL_N[1] - 0.1, 0.0)])
minecart("dyn_minecart", (PA[0] - 0.35, PA[1] + 1.15, 0.05), math.radians(60))
minecart("minecart_parked", (PB[0] + 1.3, PB[1] - 0.9, 0.0), 0.3, ore="#35D6C8")
# barreiras (sobem quando o calor fecha a trilha)
for tag, entry, ids in (("1", a_in, route_a), ("2", b_in, route_b)):
    p0 = L.nodes[entry]["pos"]
    p1 = L.nodes[ids[0]]["pos"]
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    mx, my = (p0[0] * 0.55 + p1[0] * 0.45), (p0[1] * 0.55 + p1[1] * 0.45)
    barrier("dyn_barrier_%s" % tag, (mx, my, 0.0), ang + math.pi / 2)
    # postes de aviso dos dois lados
    for sd in (-1, 1):
        ox, oy = -math.sin(ang) * 0.85 * sd, math.cos(ang) * 0.85 * sd
        join([cyl("warn_pole", (mx + ox, my + oy, 0.5), 0.05, 1.0, mat("rail_iron", "#5A5873", 0.35, 0.7), 8),
              sphere("warn_lamp", (mx + ox, my + oy, 1.08), 0.1, (1, 1, 1), lava_mat(2.5), 10, 8)], "warnpost_%s_%d" % (tag, sd))
# medidor de calor perto da largada
thermometer("thermometer", (-5.0, -8.9, -0.32))
signpost("sign_heat", (-3.6, -8.6, -0.32), rot=0.2)

# ---------------------------------------------------------------- pontes de vidro e ilhota da loja
bridge_pts = [L.nodes[k]["pos"] for k in route_c]
glass_bridge("glassbridge_e", (5.0, 8.2, 0.12), (2.3, 9.75, 0.42), col=None)
glass_bridge("glassbridge_w", (-2.3, 9.75, 0.42), (-5.0, 8.2, 0.12), col=None)
for k, (x, y) in enumerate([(-1.6, 11.8), (1.7, 11.9)]):
    crystal_cluster("islet_shop_cr_%d" % k, (x, y, 0.4), 0.9, (GLASS[k + 1], GLASS[k + 3], "#FFFFFF"))

# ---------------------------------------------------------------- vila dos vidreiros
for k, (x, y, z, d, rot) in enumerate([(-11.6, -1.6, 0.62, "#5FD8FF", -math.pi / 2), (-11.8, 2.4, 0.62, "#FF6BB5", -math.pi / 2),
                                       (11.6, -2.2, 0.62, "#FFB23F", math.pi / 2), (11.7, 2.0, 0.62, "#35D6C8", math.pi / 2),
                                       (-10.2, 6.9, 0.0, "#8A4FFF", math.pi * 0.8), (10.6, -8.8, -0.32, "#5FD8FF", math.pi * 0.2)]):
    glass_hut("glasshut_%d" % k, (x, y, z), d, "#E2338C" if k % 2 else "#FFB23F", rot, 1.0 + (k % 2) * 0.12)
# cristais e geodos espalhados
for k, (x, y, z, s) in enumerate([(-10.6, -6.8, 0.0, 1.0), (10.8, 5.6, 0.0, 1.1), (-3.6, -2.6, 0.0, 0.8), (3.8, 4.8, 0.0, 0.7),
                                  (-12.4, 5.2, 0.62, 1.2), (12.4, -0.2, 0.62, 1.0), (6.4, -8.3, -0.32, 0.9), (-8.6, -8.6, -0.32, 1.0),
                                  (-6.0, -3.6, 0.0, 0.7), (6.1, 1.0, 0.0, 0.6), (-1.2, -9.5, -0.32, 0.8), (12.6, -5.6, 0.0, 0.9)]):
    crystal_cluster("cluster_%d" % k, (x, y, z), s, (GLASS[k % 6], GLASS[(k + 3) % 6], GLASS[(k + 1) % 6]))
for k, (x, y, z, c, r) in enumerate([(-6.5, 1.0, 0.0, "#8A4FFF", 0.6), (6.4, -3.6, 0.0, "#35D6C8", 2.4), (-12.0, -3.4, 0.62, "#FF6BB5", 1.2), (2.6, -9.0, -0.32, "#FFB23F", 3.0)]):
    geode("geode_%d" % k, (x, y, z), 1.0, c, r)
for k, (x, y, c) in enumerate([(-6.4, -2.0, "#35D6C8"), (6.2, 3.6, "#FF6BB5"), (-11.0, 4.6, "#FFB23F"), (11.0, -4.8, "#8A4FFF"), (-2.6, 5.9, "#5FD8FF"), (5.6, -5.2, "#E2338C")]):
    glass_tree("sway_glasstree_%d" % k, (x, y, 0.62 if abs(x) > 10.5 else 0.0), 1.0 + (k % 3) * 0.15, c)
# poças de lava dentro do anel
lava_pool("pool_sw", (-5.6, -4.7, -0.01), 1.0, 0.6)
lava_pool("pool_ne", (5.4, 5.9, -0.01), 0.9, 0.5)
# geiseres com vapor
for k, (x, y) in enumerate([(-6.3, 4.3), (6.6, -1.6), (-10.9, -8.0), (3.2, -8.0)]):
    z = -0.32 if y < -7.5 else 0.0
    geyser("geyser_%d" % k, (x, y, z))
    steam("bob_steam_%d" % k, (x, y, z + 0.9), 0.8)
# pedras de obsidiana
for k, (x, y, z) in enumerate([(-9.4, -7.4, 0.0), (9.6, 6.4, 0.0), (-2.2, -7.25, 0.0), (1.4, 8.0, 0.0), (-13.0, -6.0, 0.0), (13.0, 5.8, 0.0), (-7.4, 8.2, 0.0), (7.8, -9.0, -0.32)]):
    rock("obsidian_rock_%d" % k, (x, y, z), 0.8 + (k % 3) * 0.25, "#3A2A55")
# placas e lanternas de chama
for k, (x, y, rot) in enumerate([(-9.6, 3.6, 0.0), (9.6, -2.6, math.pi), (5.7, 8.0, 0.4), (-0.4, -7.5, 0.0)]):
    signpost("signpost_%d" % k, (x, y, 0.0), GLASS[k], rot)
for k, (x, y) in enumerate([(-9.4, -4.2), (9.4, -4.0), (-9.4, 5.0), (9.4, 5.5), (-1.4, -7.4), (2.8, -7.4)]):
    join([cyl("flamelamp_pole", (x, y, 0.65), 0.045, 1.3, mat("obsidian", "#2B1F3D", 0.2, 0.3), 8),
          cone("flamelamp_cup", (x, y, 1.36), 0.08, 0.16, 0.14, mat("brass", "#E5B54A", 0.3, 0.8), 10),
          sphere("flamelamp_fire", (x, y, 1.5), 0.1, (1, 1, 1.5), lava_mat(3.0), 10, 8)], "flamelamp_%d" % k)
# vagonetas, minerios e picaretas perto das estacoes
for k, (x, y, c) in enumerate([(PA[0] + 1.6, PA[1] - 1.1, "#FF6BB5"), (PB[0] - 1.6, PB[1] - 1.2, "#35D6C8"), (PA[0] - 2.0, PA[1] - 1.2, "#FFB23F")]):
    z = -0.32 if y < -7.5 else 0.0
    crystal_cluster("ore_pile_%d" % k, (x, y, z), 0.6, (c, c, "#FFFFFF"))
crate("crate_mine_0", (PA[0] + 2.2, PA[1] - 1.4, -0.32), 0.8, 0.3)
crate("crate_mine_1", (PB[0] - 2.1, PB[1] - 0.4, 0.0), 0.8, 0.8)
barrel("barrel_mine_0", (PA[0] + 2.7, PA[1] - 0.9, -0.32), 0.8, "#E2338C")

# ---------------------------------------------------------------- planalto norte (fundo)
for k, (x, y, z, s) in enumerate([(-12, 14.2, 1.1, 1.6), (-7, 14.0, 1.1, 1.3), (7.5, 14.1, 1.1, 1.5), (12.5, 14.0, 1.1, 1.4),
                                  (-10, 17.0, 2.6, 2.2), (0, 16.8, 2.6, 2.6), (10, 17.0, 2.6, 2.0), (-4.5, 17.6, 2.6, 1.8), (5, 17.4, 2.6, 1.8)]):
    crystal_cluster("mesa_crystal_%d" % k, (x, y, z), s, (GLASS[(k + 2) % 6], GLASS[k % 6], GLASS[(k + 4) % 6]))
mine_portal("mesa_portal", (-3.0, 15.1, 1.1), math.pi)
mine_portal("mesa_portal_2", (3.2, 15.1, 1.1), math.pi)
rails("rails_mesa", [(-3.0, 14.5, 1.1), (-1.0, 13.9, 1.1), (1.2, 13.9, 1.1), (3.2, 14.5, 1.1)])
minecart("minecart_mesa", (0.1, 13.9, 1.12), 0.0, ore="#FFB23F")
glass_hut("mesa_hut", (-13.5, 16.6, 2.6), "#FFB23F", "#E2338C", 0.0, 1.4)
glass_hut("mesa_hut_2", (13.4, 16.6, 2.6), "#FF6BB5", "#35D6C8", 0.0, 1.3)

# ---------------------------------------------------------------- bichinhos e NPCs
for k, (x, y, z, c, rot) in enumerate([(-4.0, -8.3, -0.32, "#FF8A2B", 0.4), (7.4, -2.2, 0.0, "#FF4A8A", 2.2), (-7.0, 2.6, 0.0, "#FFB23F", -1.0),
                                       (1.0, 9.2, 0.45, "#35D6C8", 0.0), (12.0, 3.6, 0.62, "#FF8A2B", 3.0), (-1.8, 4.9, 0.0, "#8A4FFF", 1.2)]):
    salamander("sway_salamander_%d" % k, (x, y, z), c, "#FFE94A" if k % 2 == 0 else "#FFFFFF", rot, 1.15)
for k, (x, y, z) in enumerate([(-6, -6, 3.0), (7, 4, 3.6), (-8, 7, 3.2), (9, -7, 2.8), (0, -3, 4.4), (-11, 0, 3.4), (12, 1, 3.8)]):
    fire_moth("drift_moth_%d" % k, (x, y, z), 1.6, ["#FFB23F", "#FF6BB5", "#5FD8FF"][k % 3])
for k, (x, y, rot) in enumerate([(-16.0, -7.5, 0.3), (15.5, -6.0, 2.0), (-6.0, 10.0, 1.0), (6.5, 10.6, -1.2), (-15.0, 4.5, 2.6), (0.0, -14.0, 0.0)]):
    lava_fish("bob_lavafish_%d" % k, (x, y, -0.45), rot)
for k, (x, y, z, rot) in enumerate([(PA[0] + 1.0, PA[1] - 1.6, -0.32, 0.4), (PB[0] + 1.9, PB[1] - 0.2, 0.0, 2.6), (-2.0, 14.0, 1.1, 3.1)]):
    mole_miner("bob_mole_%d" % k, (x, y, z), rot)
for k, (x, y, z, c, rot) in enumerate([(-11.3, 0.4, 0.62, "#8A4FFF", 0.5), (10.8, 0.6, 0.62, "#FF6BB5", 2.0), (-3.4, 9.0, 0.0, "#35D6C8", 1.0)]):
    glass_snail("sway_snail_%d" % k, (x, y, z), c, rot)


# ---------------------------------------------------------------- fortaleza de vidro (decorativa, no alto do planalto norte)
from lib_castle import themed_castle
ground_poly("mesa_north_castle", [(-7.5, 19.0), (7.5, 19.0), (8.0, 27.0), (-8.0, 27.0)], 2.6, 1.8, top="#8A78B5", side=ROCK_DK)
themed_castle("castle_vulcao", "vulcao", (0.0, 23.4, 2.6), s=0.9)

merge_static()
uv_unwrap_all()
export_glb(os.path.join(ASSETS, "boards", BID, BID + ".glb"))
