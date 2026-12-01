"""Tabuleiro: Mercado Flutuante.
Feira sobre barcos coloridos numa lagoa cercada por um cais de pedra (norte), praia (sul) e ilhotas.
Grafo:
  * anel principal sobre piers e barcos (sentido anti-horario, inicio no pier sul);
  * Canal do Leilao (atalho condicional "!barge|key"): corta o meio pela praca flutuante;
    fecha quando a Barcaca Grande atravessa o canal (flag "barge", com aviso 1 rodada antes);
  * Rota das Canoas (bifurcacao livre) pelo lado oeste de dentro da lagoa.
4 bancas (tipo "stall", tags stall_0..3): ao passar, investe-se moedas; quem mais investir em cada
banca ganha 1 cristal no fim (ver scripts/boards/mercado_flutuante_rules.gd).
Uso: blender -b -P tools/blender/board_mercado_flutuante.py
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
from lib import *
from lib_props import *
from board_common import *

BID = "mercado_flutuante"
reset()
L = Layout(BID)
DECK_Z = 0.1


def catmull_closed(ctrl, per_seg=10):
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


def z3(pts, z=DECK_Z):
    return [(p[0], p[1], z) for p in pts]


# ---------------------------------------------------------------- grafo
LOOP_CTRL = [(0, -7.3), (5.8, -7.4), (10.4, -5.9), (12.1, -1.8), (11.8, 2.8), (9.4, 6.4), (3.8, 7.7), (-2.6, 7.75),
             (-8.4, 6.9), (-11.7, 3.4), (-12.1, -1.6), (-10.3, -5.8), (-5.6, -7.3)]
loop_pts = sample_polyline(catmull_closed(LOOP_CTRL, 12), 1.5, closed=True)
N = len(loop_pts)
loop = L.chain("L", z3(loop_pts), ["blue"] * N)
L.link(loop[-1], loop[0])
L.nodes[loop[0]]["type"] = "start"
L.start = loop[0]

e_canal = L.nearest(loop, (1.6, -7.35))
x_canal = L.nearest(loop, (-1.2, 7.75))
e_west = L.nearest(loop, (-8.6, 6.8))
x_west = L.nearest(loop, (-9.4, -6.3))

loop_types = [
    ((3.2, -7.4), "red"), ((4.8, -7.45), "crystal_spot"), ((6.4, -7.3), "event"), ((8.0, -6.8), "stall:0"),
    ((9.5, -6.2), "blue"), ((10.8, -5.2), "item"), ((11.7, -3.8), "blue"), ((12.1, -2.2), "red"), ((12.1, -0.6), "crystal_spot"),
    ((12.0, 1.0), "lucky"), ((11.6, 2.6), "blue"), ((10.8, 4.2), "stall:1"), ((9.9, 5.6), "duel"), ((8.6, 6.6), "blue"),
    ((7.1, 7.2), "red"), ((5.6, 7.5), "event"), ((4.0, 7.7), "shop"), ((2.4, 7.75), "blue"), ((0.8, 7.75), "unlucky"),
    ((-2.6, 7.75), "crystal_spot"), ((-4.2, 7.6), "stall:2"), ((-5.8, 7.4), "blue"), ((-7.2, 7.15), "item"),
    ((-10.0, 5.6), "blue"), ((-11.0, 4.3), "red"), ((-11.7, 2.8), "event"), ((-12.0, 1.2), "bank"), ((-12.1, -0.4), "blue"),
    ((-12.0, -2.0), "crystal_spot"), ((-11.5, -3.6), "lucky"), ((-10.8, -5.0), "red"),
    ((-7.8, -6.9), "blue"), ((-6.2, -7.25), "duel"), ((-4.6, -7.35), "red"), ((-3.0, -7.35), "item"), ((-1.4, -7.3), "blue"),
]
used = set([loop[0], e_canal, x_canal, e_west, x_west])
for pt, typ in loop_types:
    k = L.nearest(loop, pt)
    if k in used:
        continue
    used.add(k)
    if typ.startswith("stall:"):
        L.nodes[k]["type"] = "stall"
        L.nodes[k]["tags"].append("stall_" + typ.split(":")[1])
        continue
    L.nodes[k]["type"] = typ
    if typ == "crystal_spot":
        L.crystal_spots.append(k)

# Canal do Leilao (condicional): sobe do pier sul, passa pelo pontao e pela praca flutuante
canal_pts = [(1.6, -5.75), (1.6, -3.05), (1.7, -1.45), (2.15, 0.15), (1.6, 1.75), (0.55, 3.05), (-0.25, 4.55), (-0.75, 6.1)]
canal_types = ["blue", "lucky", "event", "blue", "item", "blue", "red", "blue"]
canal = L.chain("C", z3(canal_pts), canal_types, close_to=x_canal)
L.link(e_canal, canal[0], cond="!barge|key")
for k in canal:
    L.nodes[k]["tags"].append("canal")

# Rota das Canoas (livre): pelo lado de dentro, a oeste
west_ctrl = [(-7.4, 5.4), (-6.8, 3.6), (-6.6, 1.6), (-6.8, -0.4), (-7.2, -2.4), (-7.9, -4.3)]
west_pts = sample_polyline(catmull_open(west_ctrl, 10), 1.6)
west_types = ["blue", "event", "blue", "stall:3", "lucky", "blue", "duel", "blue", "red", "blue"]
west_types = (west_types + ["blue"] * 10)[:len(west_pts)]
west = []
for i, (p, t) in enumerate(zip(z3(west_pts), west_types)):
    tt = "stall" if t.startswith("stall") else t
    k = L.add("W%d" % i, tt, p)
    if t.startswith("stall"):
        L.nodes[k]["tags"].append("stall_3")
    west.append(k)
for i in range(len(west) - 1):
    L.link(west[i], west[i + 1])
L.link(west[-1], x_west)
L.link(e_west, west[0])

for k in loop:
    n = L.nodes[k]
    if n["type"] in ("shop", "bank"):
        p = n["pos"]
        d = math.hypot(p[0], p[1]) or 1
        n["deco"] = (p[0] / d * 2.0, p[1] / d * 2.0, -DECK_Z)

PASS = ("start", "shop", "crystal_spot", "junction", "station", "stall", "dock", "gate")
counted = sum(1 for k in L.nodes if L.nodes[k]["type"] not in PASS)
print("MERCADO nos=%d contam=%d loop=%d canal=%d oeste=%d cristais=%s" % (len(L.nodes), counted, N, len(canal), len(west), L.crystal_spots))
print("BANCAS", [(k, L.nodes[k]["tags"]) for k in L.order if L.nodes[k]["type"] == "stall"])

L.write({
    "flyover": [[[18, 8, 14], [0, 0, 0]], [[6, 3, 7], [1, 0, -1]], [[-14, 7, 6], [0, 0, 0]], [[0, 17, 15], [0, 0, 0]]],
    "overview": [[0, 25, 17], [0, 0, -0.5]],
    "env": {"sky_top": "#2F7FE0", "sky_horizon": "#CFEAFF", "ground": "#CFEAFF", "sun": [-42, -55], "sun_color": "#FFE6C2",
            "sun_energy": 1.15, "ambient": [], "fog": "#D8EEFF", "fog_density": 0.0018, "saturation": 1.16,
            "ambient_energy": 0.5, "exposure": 0.86, "water_deep": "#1584C9", "water_shallow": "#5EE0D6"},
})

# ---------------------------------------------------------------- materiais
WOOD = [mat("plank_a", "#B87A4B", 0.75), mat("plank_b", "#A86A3E", 0.75), mat("plank_c", "#C98A55", 0.75)]
POST = mat("pier_post", "#7A4E2E", 0.8)
ROPE = mat("rope", "#C9A87A")
STONE = mat("quay_stone", "#E9D9B8", 0.85)
GOLD = mat("brass", "#E5B54A", 0.3, 0.8)
PAPER = ["#FF4A5A", "#FFC83D", "#2DBE6C", "#FF8A2B", "#E2338C", "#2F7BFF"]


def on_land(x, y):
    return y > 6.95 or y < -8.45 or abs(x) > 13.15


# ---------------------------------------------------------------- construtores proprios
def pier_edge(name, a, b, width=1.15):
    """Passarela de tabuas entre dois pontos sobre a agua."""
    L_ = math.dist(a[:2], b[:2])
    if L_ < 0.05:
        return None
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    n = max(2, int(L_ / 0.3))
    parts = []
    for i in range(n):
        t = (i + 0.5) / n
        parts.append(box(name + "_pl%d" % i, (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, DECK_Z - 0.09), (L_ / n * 0.9, width, 0.08), WOOD[i % 3], 0.012, segs=1, rot=(0, 0, ang)))
    sx, sy = -math.sin(ang), math.cos(ang)
    for s_ in (-1, 1):
        parts.append(box(name + "_beam", ((a[0] + b[0]) / 2 + sx * s_ * width * 0.42, (a[1] + b[1]) / 2 + sy * s_ * width * 0.42, DECK_Z - 0.18), (L_, 0.1, 0.1), POST, 0.01, segs=1, rot=(0, 0, ang)))
    return join(parts, name)


def pier_posts(name, p, ang, width=1.15):
    sx, sy = -math.sin(ang), math.cos(ang)
    parts = []
    for s_ in (-1, 1):
        parts.append(cyl(name + "_p", (p[0] + sx * s_ * width * 0.5, p[1] + sy * s_ * width * 0.5, -0.4), 0.08, 1.2, POST, 10))
        parts.append(cyl(name + "_cap", (p[0] + sx * s_ * width * 0.5, p[1] + sy * s_ * width * 0.5, 0.22), 0.09, 0.04, mat("post_cap", "#5C3A22"), 10))
    return join(parts, name)


def stone_edge(name, a, b, width=1.2):
    L_ = math.dist(a[:2], b[:2])
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    return box(name, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0.06), (L_ + 0.4, width, 0.06), mat("paver", "#D8C29A", 0.85), 0.02, rot=(0, 0, ang))


def boat_platform(name, p, ang, col="#2F7BFF", s=1.0):
    """Casco de barco sob a casa (a casa fica no convés)."""
    x, y, _ = p
    parts = [sphere(name + "_hull", (x, y, -0.12), 1, (1.0 * s, 0.62 * s, 0.3), mat("hull_" + col, col, 0.45), 20, 10),
             cyl(name + "_deck", (x, y, DECK_Z - 0.07), 0.58 * s, 0.06, WOOD[0], 24, scale=(1.55, 1, 1)),
             torus(name + "_stripe", (x, y, -0.02), 0.62 * s, 0.035, mat("hull_trim", "#FFF6E5", 0.5), scale=(1.58, 0.98, 1), seg=28, mseg=6)]
    o = join(parts, name)
    o.rotation_euler = (0, 0, ang)
    return o


def canoe(name, loc, col="#FF8A2B", rot=0.0, goods=None, awning=None, s=1.0):
    """Canoa colorida com mercadorias e toldo opcional (nome bob_* para balancar na agua)."""
    x, y, z = loc
    parts = [sphere(name + "_hull", (x, y, z), 1, (0.9 * s, 0.32 * s, 0.2 * s), mat("hull_" + col, col, 0.45), 18, 8),
             box(name + "_seat", (x, y, z + 0.08 * s), (1.2 * s, 0.5 * s, 0.04), WOOD[1], 0.01),
             torus(name + "_rim", (x, y, z + 0.08 * s), 0.9 * s, 0.03 * s, mat("hull_trim", "#FFF6E5", 0.5), scale=(1, 0.36, 1), seg=24, mseg=6)]
    for i, g in enumerate(goods or []):
        parts.append(sphere(name + "_g%d" % i, (x - 0.4 * s + i * 0.27 * s, y, z + 0.18 * s), 0.11 * s, (1, 1, 0.9), mat("good_" + g, g, 0.4), 10, 8))
    if awning:
        for sx in (-0.45, 0.45):
            parts.append(cyl(name + "_pole", (x + sx * s, y, z + 0.45 * s), 0.025 * s, 0.75 * s, WOOD[1], 6))
        for i in range(4):
            c = awning if i % 2 == 0 else "#FFFFFF"
            parts.append(box(name + "_aw%d" % i, (x - 0.39 * s + i * 0.26 * s, y, z + 0.84 * s), (0.26 * s, 0.7 * s, 0.03), mat("awn_" + c, c, 0.5), 0.01))
    o = join(parts, name)
    o.rotation_euler = (0, 0, rot)
    return o


def paper_lantern(name, loc, col="#FF4A5A", s=1.0):
    x, y, z = loc
    return join([sphere(name + "_b", (x, y, z), 0.14 * s, (1, 1, 1.25), mat("plant_" + col, col, 0.4, emit=col, emit_strength=1.4), 12, 8),
                 cyl(name + "_t", (x, y, z + 0.17 * s), 0.06 * s, 0.04, GOLD, 8),
                 cyl(name + "_bt", (x, y, z - 0.17 * s), 0.06 * s, 0.04, GOLD, 8)], name)


def lantern_string(name, a, b, n=6, sag=0.45):
    """Varal de lanternas de papel entre dois postes."""
    pts = []
    for i in range(13):
        t = i / 12
        pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t - math.sin(t * math.pi) * sag))
    parts = [tube(name + "_cord", pts, 0.015, ROPE)]
    for i in range(n):
        t = (i + 0.5) / n
        p = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t - math.sin(t * math.pi) * sag - 0.2)
        parts.append(paper_lantern(name + "_l%d" % i, p, PAPER[i % len(PAPER)], 0.9))
    for p in (a, b):
        parts.append(cyl(name + "_post", (p[0], p[1], p[2] / 2 - 0.2), 0.05, p[2] + 0.4, POST, 8))
    return join(parts, name)


def canal_house(name, loc, w=1.4, h=2.2, wall="#FF8A6B", roof="#5A6CFF", awning="#FFC83D", rot=0.0):
    """Casa estreita de beira de canal com toldo listrado e janelas."""
    x, y, z = loc
    parts = [box(name + "_wall", (x, y, z + h / 2), (w, 1.1, h), mat("wall_" + wall, wall, 0.7), 0.06),
             extrude_shape(name + "_roof", [(-w / 2 - 0.1, 0), (w / 2 + 0.1, 0), (0, 0.65)], 1.25, loc=(x, y + 0.62, z + h - 0.02), material=mat("roof_" + roof, roof, 0.5), rot=(math.pi / 2, 0, 0), bevel=0.03),
             box(name + "_door", (x, y - 0.56, z + 0.36), (0.36, 0.06, 0.66), mat("door_#8A5A35", "#8A5A35", 0.6), 0.04)]
    for row in range(2):
        for sx in (-1, 1):
            zz = z + h * (0.58 + row * 0.22)
            if row == 0 and abs(sx) == 1 and w < 1.2:
                continue
            parts.append(box(name + "_win", (x + sx * w * 0.27, y - 0.56, zz), (0.26, 0.05, 0.3), mat("win_warm", "#FFE9A0", 0.2, emit="#FFD86B", emit_strength=0.6), 0.02))
            parts.append(box(name + "_sh", (x + sx * w * 0.27 + sx * 0.18, y - 0.57, zz), (0.08, 0.04, 0.32), mat("shut_" + roof, roof, 0.5), 0.01))
    for i in range(5):
        c = awning if i % 2 == 0 else "#FFFFFF"
        parts.append(box(name + "_aw%d" % i, (x - w * 0.4 + i * w * 0.2, y - 0.8, z + 0.95), (w * 0.2, 0.55, 0.04), mat("awn_" + c, c, 0.5), 0.01, rot=(math.radians(-22), 0, 0)))
    for i in range(3):
        parts.append(sphere(name + "_pot%d" % i, (x - 0.3 + i * 0.3, y - 0.62, z + h * 0.58 - 0.2), 0.07, (1, 1, 0.8), mat("flower_" + PAPER[i], PAPER[i], 0.5), 8, 6))
    o = join(parts, name)
    o.rotation_euler = (0, 0, rot)
    return o


def stall_boat(idx, p, ang, col, goods, title_col):
    """Barco-banca grande ao lado da casa de banca. Bandeira e placa (dyn_) mudam para a cor do lider."""
    x, y = p
    parts = [sphere("sb%d_hull" % idx, (x, y, -0.15), 1, (1.5, 0.75, 0.38), mat("hull_" + col, col, 0.45), 22, 10),
             cyl("sb%d_deck" % idx, (x, y, 0.06), 0.72, 0.08, WOOD[2], 24, scale=(1.95, 1, 1)),
             torus("sb%d_trim" % idx, (x, y, 0.02), 0.74, 0.04, GOLD, scale=(1.98, 0.99, 1), seg=28, mseg=6),
             box("sb%d_counter" % idx, (x, y + 0.15, 0.4), (1.6, 0.5, 0.6), WOOD[0], 0.05)]
    for sx in (-0.75, 0.75):
        for sy in (-0.35, 0.45):
            parts.append(cyl("sb%d_post" % idx, (x + sx, y + sy, 0.85), 0.04, 1.6, WOOD[1], 8))
    for i in range(7):
        c = col if i % 2 == 0 else "#FFFFFF"
        parts.append(box("sb%d_aw%d" % (idx, i), (x - 0.84 + i * 0.28, y + 0.05, 1.72), (0.28, 1.25, 0.05), mat("awn_" + c, c, 0.5), 0.01, rot=(math.radians(-12), 0, 0)))
    for i in range(7):
        parts.append(cone("sb%d_frill%d" % (idx, i), (x - 0.84 + i * 0.28, y - 0.6, 1.58), 0.1, 0.0, 0.12, mat("awn_" + col, col, 0.5), 3, rot=(math.pi, 0, 0)))
    for i, g in enumerate(goods):
        for j in range(2):
            parts.append(sphere("sb%d_g%d%d" % (idx, i, j), (x - 0.55 + i * 0.37, y + 0.05 + j * 0.2, 0.8 + j * 0.06), 0.12, (1, 1, 0.9), mat("good_" + g, g, 0.4), 10, 8))
    for k in range(3):
        parts.append(paper_lantern("sb%d_lan%d" % (idx, k), (x - 0.6 + k * 0.6, y - 0.55, 1.35), PAPER[(idx + k) % len(PAPER)], 0.8))
    o = join(parts, "stallboat_%d" % idx)
    o.rotation_euler = (0, 0, ang)
    apply_all(o)
    # mastro com bandeira do lider e placa
    fx, fy = x + 1.05 * math.cos(ang) - 0.2 * math.sin(ang), y + 1.05 * math.sin(ang) + 0.2 * math.cos(ang)
    join([cyl("sb%d_mast" % idx, (fx, fy, 1.3), 0.04, 2.6, mat("pole", "#FFFFFF", 0.4), 8),
          sphere("sb%d_knob" % idx, (fx, fy, 2.63), 0.07, (1, 1, 1), GOLD, 8, 6)], "stallmast_%d" % idx)
    flag = extrude_shape("dyn_stallflag_%d" % idx, [(0, 0), (0.75, -0.18), (0.62, -0.32), (0.75, -0.48), (0, -0.55)], 0.03,
                         loc=(fx, fy + 0.015, 2.55), material=mat("flag_neutral", "#FFF6E5", 0.5), rot=(math.pi / 2, 0, 0))
    set_origin(flag, (fx, fy, 2.3))
    o2 = join([box("sb%d_sign" % idx, (x, y - 0.3, 2.2), (1.2, 0.08, 0.36), mat("sign_neutral", "#FFF6E5", 0.5), 0.05),
               box("sb%d_signframe" % idx, (x, y - 0.26, 2.2), (1.32, 0.06, 0.46), mat("sign_frame", "#5A3A22", 0.6), 0.05)], "dyn_stallsign_%d" % idx)
    set_origin(o2, (x, y, 2.2))
    o2.rotation_euler = (0, 0, ang)
    return o


# ---------------------------------------------------------------- terreno: moldura de terra e lagoa
def ring_piece(name, pts, top="#E8C27A", side="#C98A4B"):
    return ground_poly(name, pts, 0.05, 1.4, top=top, side=side, bevel=0.08)


SAND = "#F2D49B"
# lagoa (fundo)
ground_poly("lagoon_floor", rounded_rect_pts(0, -0.6, 30.0, 20.6, 4.0), -0.95, 0.9, top="#5FC9B8", side="#C98A4B", bevel=0.1)
water_plane("lagoon", rounded_rect_pts(0, -0.6, 29.6, 20.2, 4.0), -0.25, "#1F9FD6")
# cais de pedra ao norte (onde fica a rua do mercado)
quay = catmull_open([(-16.4, 6.9), (-12.0, 6.95), (-6.0, 6.95), (0, 6.95), (6.0, 6.95), (12.0, 6.95), (16.4, 6.9)], 4) + [(16.4, 12.0), (-16.4, 12.0)]
ground_poly("quay", quay, 0.05, 1.5, top="#E9D9B8", side="#B9A88A", bevel=0.08)
for k in range(18):
    x = -15.6 + k * 1.84
    box("quay_edge_%d" % k, (x, 6.98, 0.08), (1.7, 0.34, 0.18), mat("quay_edge", "#CDB894", 0.85), 0.05)
# praia ao sul
beach = [(16.4, -8.45), (12.0, -8.55), (6.0, -8.45), (0, -8.5), (-6.0, -8.45), (-12.0, -8.55), (-16.4, -8.45), (-16.4, -12.4), (16.4, -12.4)]
ground_poly("beach", catmull_open(beach[:7], 4) + beach[7:], 0.0, 1.4, top=SAND, side="#C98A4B", bevel=0.1)
# ilhotas leste e oeste
ground_poly("islet_w", rounded_rect_pts(-15.4, -0.8, 4.6, 15.8, 1.6), 0.05, 1.4, top="#7FD35A", side="#C98A4B", bevel=0.1)
ground_poly("islet_e", rounded_rect_pts(15.4, -0.8, 4.6, 15.8, 1.6), 0.05, 1.4, top="#7FD35A", side="#C98A4B", bevel=0.1)
for k, (x, y) in enumerate([(-13.4, 5.4), (-13.3, -6.6), (13.4, 5.6), (13.4, -6.4)]):
    rock("corner_rock_%d" % k, (x, y, -0.3), 1.2, col="#B9B2A8")

# ---------------------------------------------------------------- passarelas e plataformas
done = set()
for k in L.order:
    a = L.nodes[k]["pos"]
    for nx in L.nodes[k]["next"]:
        if (k, nx) in done:
            continue
        done.add((k, nx))
        b = L.nodes[nx]["pos"]
        if on_land(*a[:2]) and on_land(*b[:2]):
            stone_edge("paver_%s_%s" % (k, nx), a, b)
        elif abs(a[0] - 1.6) < 0.2 and abs(b[0] - 1.6) < 0.2 and a[1] < -4 and b[1] > -4:
            continue  # pontao movel
        else:
            pier_edge("pier_%s_%s" % (k, nx), a, b)
RIGHT_BOATS = ["#2F7BFF", "#FF4A5A", "#2DBE6C", "#FFC83D", "#E2338C", "#FF8A2B", "#5A6CFF"]
bi = 0
for k in L.order:
    p = L.nodes[k]["pos"]
    if on_land(p[0], p[1]):
        continue
    nxt = L.nodes[L.nodes[k]["next"][0]]["pos"]
    ang = math.atan2(nxt[1] - p[1], nxt[0] - p[0])
    # barcos sob as casas do lado leste do anel, na Rota das Canoas e na praca
    if (p[0] > 9.0 and -5.5 < p[1] < 6.2) or k.startswith("W"):
        boat_platform("boatplat_%s" % k, p, ang, RIGHT_BOATS[bi % len(RIGHT_BOATS)], 1.0)
        bi += 1
    elif math.hypot(p[0] - 0.1, p[1] - 0.2) < 2.45:
        continue  # sobre a praca flutuante
    else:
        pier_posts("posts_%s" % k, p, ang)
        cyl("pad_%s" % k, (p[0], p[1], DECK_Z - 0.08), 0.68, 0.08, WOOD[2], 24)

# pontao movel do canal (duas metades com dobradica)
cy0, cy1 = -5.75, -3.05
mid = (cy0 + cy1) / 2
for nm, ya, yb, hinge in (("dyn_pontoon_s", cy0 + 0.45, mid, cy0 + 0.45), ("dyn_pontoon_n", mid, cy1 - 0.45, cy1 - 0.45)):
    pts = []
    n = 4
    for i in range(n):
        t = (i + 0.5) / n
        yy = ya + (yb - ya) * t
        pts.append(box(nm + "_pl%d" % i, (1.6, yy, DECK_Z - 0.09), (1.15, abs(yb - ya) / n * 0.9, 0.08), WOOD[i % 3], 0.012, segs=1))
    pts.append(sphere(nm + "_float", (1.6, (ya + yb) / 2, -0.22), 1, (0.55, abs(yb - ya) / 2, 0.16), mat("float_red", "#FF4A5A", 0.5), 14, 8))
    o = join(pts, nm)
    set_origin(o, (2.15, hinge, DECK_Z))
for y in (cy0 + 0.25, cy1 - 0.25):
    for sx in (-0.65, 0.65):
        cyl("pontoon_post", (1.6 + sx, y, -0.3), 0.1, 1.4, POST, 10)
        sphere("pontoon_post_cap", (1.6 + sx, y, 0.42), 0.12, (1, 1, 1), mat("float_red", "#FF4A5A", 0.5), 10, 8)
# canal da barcaca: boias marcando o caminho
for k, x in enumerate([3.5, 5.5, 7.5, 9.5, 11.0]):
    for yy in (-5.2, -3.6):
        sphere("bob_buoy_%d_%d" % (k, int(yy < -4)), (x, yy, -0.2), 0.16, (1, 1, 0.9), mat("buoy_" + ("#FF4A5A" if k % 2 else "#FFFFFF"), "#FF4A5A" if k % 2 else "#FFFFFF", 0.4), 12, 8)

# Barcaca Grande (entra no canal quando a flag "barge" liga)
bx, by = 4.6, -4.4
barge = [sphere("barge_hull", (bx, by, -0.12), 1, (2.3, 0.75, 0.4), mat("hull_#5A6CFF", "#5A6CFF", 0.45), 24, 10),
         box("barge_deck", (bx, by, 0.12), (3.8, 1.1, 0.1), WOOD[0], 0.04),
         box("barge_cabin", (bx + 1.1, by, 0.55), (1.0, 0.85, 0.8), mat("wall_#FFF1DC", "#FFF1DC", 0.7), 0.06),
         box("barge_roof", (bx + 1.1, by, 1.0), (1.2, 1.0, 0.1), mat("roof_#FF4A5A", "#FF4A5A", 0.5), 0.04),
         cyl("barge_chim", (bx + 1.3, by + 0.2, 1.3), 0.1, 0.5, mat("iron", "#3A3550", 0.4, 0.6), 10),
         box("barge_win", (bx + 1.1, by - 0.44, 0.6), (0.5, 0.04, 0.3), mat("win_#8FD8FF", "#8FD8FF", 0.1, emit="#8FD8FF", emit_strength=0.3), 0.02)]
for i in range(3):
    barge.append(box("barge_crate%d" % i, (bx - 1.3 + i * 0.6, by + (0.15 if i % 2 else -0.15), 0.42), (0.5, 0.5, 0.5), mat("crate_wood", "#C98A4B", 0.7), 0.03))
barge.append(sphere("barge_melons", (bx - 0.4, by, 0.32), 0.25, (1.4, 1, 0.6), mat("good_#2DBE6C", "#2DBE6C", 0.4), 12, 8))
barge.append(torus("barge_ring", (bx - 1.8, by, 0.35), 0.18, 0.05, mat("float_red", "#FF4A5A", 0.5), rot=(0, math.pi / 2, 0)))
bo = join(barge, "dyn_barge")
set_origin(bo, (bx, by, 0.0))

# ---------------------------------------------------------------- praca flutuante do leilao
pc = (0.1, 0.2)
cyl("plaza_float", (pc[0], pc[1], -0.2), 2.4, 0.4, mat("plaza_side", "#C98A55", 0.7), 40, bevel=0.05)
cyl("plaza_top", (pc[0], pc[1], 0.02), 2.45, 0.08, mat("plaza_floor", "#F4E3C3", 0.75), 40)
for k in range(16):
    a = k * 2 * math.pi / 16
    sphere("plaza_fender_%d" % k, (pc[0] + math.cos(a) * 2.48, pc[1] + math.sin(a) * 2.48, -0.05), 0.14, (1, 1, 1.3), mat("float_red", "#FF4A5A", 0.5) if k % 2 else mat("fender_w", "#FFF6E5", 0.5), 10, 8)
pav = []
for k in range(6):
    a = k * math.pi / 3
    pav.append(cyl("pav_col", (pc[0] + math.cos(a) * 1.1, pc[1] + math.sin(a) * 1.1, 0.8), 0.07, 1.6, mat("pav_col", "#FFFFFF", 0.5), 10))
pav.append(cone("pav_roof", (pc[0], pc[1], 1.95), 1.55, 0.15, 0.7, mat("roof_#E2338C", "#E2338C", 0.5), 6))
pav.append(cone("pav_roof2", (pc[0], pc[1], 2.45), 0.35, 0.0, 0.5, mat("roof_#FFC83D", "#FFC83D", 0.5), 6))
pav.append(cyl("pav_bell_frame", (pc[0], pc[1], 1.45), 0.25, 0.06, GOLD, 12))
pav.append(cone("pav_bell", (pc[0], pc[1], 1.25), 0.22, 0.08, 0.3, GOLD, 14))
pav.append(cyl("pav_podium", (pc[0], pc[1], 0.3), 0.45, 0.5, mat("podium", "#5A6CFF", 0.5), 16))
pav.append(box("pav_hammer", (pc[0], pc[1], 0.6), (0.4, 0.1, 0.1), WOOD[1], 0.02))
join(pav, "auction_pavilion")
wv = [box("vane_arrow", (pc[0], pc[1], 2.95), (0.7, 0.04, 0.05), GOLD, 0.01),
      cone("vane_tip", (pc[0] + 0.38, pc[1], 2.95), 0.07, 0.0, 0.14, GOLD, 6, rot=(0, math.pi / 2, 0)),
      sphere("vane_fish", (pc[0] - 0.3, pc[1], 3.08), 0.12, (1.5, 0.4, 0.8), mat("good_#FF8A2B", "#FF8A2B", 0.4), 10, 6)]
vane = join(wv, "spin_weathervane")
set_origin(vane, (pc[0], pc[1], 2.95))
cyl("vane_rod", (pc[0], pc[1], 2.75), 0.025, 0.5, GOLD, 6)
# bandeirolas da praca
for k in range(6):
    a = k * math.pi / 3
    b_ = (k + 1) * math.pi / 3
    pts = []
    for i in range(9):
        t = i / 8
        aa = a + (b_ - a) * t
        pts.append((pc[0] + math.cos(aa) * 1.12, pc[1] + math.sin(aa) * 1.12, 1.55 - math.sin(t * math.pi) * 0.18))
    parts = [tube("bunting_cord_%d" % k, pts, 0.01, ROPE)]
    for i in range(1, 8, 2):
        q = pts[i]
        parts.append(cone("bunting_flag_%d_%d" % (k, i), (q[0], q[1], q[2] - 0.08), 0.08, 0.0, 0.14, mat("awn_" + PAPER[(k + i) % 6], PAPER[(k + i) % 6], 0.5), 3, rot=(math.pi, 0, aa)))
    join(parts, "bunting_%d" % k)

# ---------------------------------------------------------------- bancas
STALLS = [("#FF4A5A", ["#FF4A5A", "#FFC83D", "#2DBE6C", "#FF8A2B"]),   # frutas
          ("#2F7BFF", ["#8FD8FF", "#C9D3E6", "#5ECBFF", "#FFB23F"]),   # peixes
          ("#E2338C", ["#FFE94A", "#FF6BB5", "#B07CFF", "#FF8A2B"]),   # lanternas
          ("#FFC83D", ["#FFB6D9", "#FFF6E5", "#8A5A35", "#FF6BB5"])]   # doces
for k in L.order:
    if L.nodes[k]["type"] != "stall":
        continue
    idx = int([t for t in L.nodes[k]["tags"] if t.startswith("stall_")][0].split("_")[1])
    p = L.nodes[k]["pos"]
    nxt = L.nodes[L.nodes[k]["next"][0]]["pos"]
    ang = math.atan2(nxt[1] - p[1], nxt[0] - p[0])
    # barco do lado de fora (para o lado da agua livre)
    sx, sy = -math.sin(ang), math.cos(ang)
    side = 1.0
    test = (p[0] + sx * 2.0, p[1] + sy * 2.0)
    if on_land(*test) or math.hypot(test[0] - pc[0], test[1] - pc[1]) < 3.0:
        side = -1.0
    if idx == 3:
        side = -1.0 if (p[0] + sx * 2.0) > p[0] else 1.0  # rota oeste: barco do lado de dentro da lagoa
    bpos = (p[0] + sx * side * 2.05, p[1] + sy * side * 2.05)
    face = ang + (0 if side > 0 else math.pi)
    if on_land(*bpos):
        bpos = (p[0] + sx * side * 1.7, p[1] + sy * side * 1.7)
    stall_boat(idx, bpos, face, STALLS[idx][0], STALLS[idx][1], STALLS[idx][0])
    pier_edge("stall_gang_%d" % idx, (p[0] + sx * side * 0.55, p[1] + sy * side * 0.55, DECK_Z), (bpos[0] - sx * side * 0.6, bpos[1] - sy * side * 0.6, DECK_Z), width=0.6)

# ---------------------------------------------------------------- cais norte: casas, toldos, cafe
house_cols = [("#FF8A6B", "#5A6CFF", "#FFC83D"), ("#FFE7A8", "#E2338C", "#2DBE6C"), ("#8FD8FF", "#FF4A5A", "#FFFFFF"), ("#C9F2B0", "#8A4FFF", "#FF8A2B"),
              ("#FFC6E0", "#2F7BFF", "#FFE94A"), ("#FFF1DC", "#2DBE6C", "#FF4A5A"), ("#FFD9A8", "#5A6CFF", "#E2338C"), ("#E8F7FF", "#FF8A2B", "#2F7BFF"),
              ("#FFE7A8", "#FF4A5A", "#5ECBFF")]
for k in range(9):
    x = -13.2 + k * 3.3
    canal_house("quayhouse_%d" % k, (x, 10.1 + (k % 2) * 0.35, 0.05), 1.5 + (k % 3) * 0.25, 2.0 + (k % 4) * 0.35, *house_cols[k])
for k, (x, y) in enumerate([(-9.6, 8.7), (6.6, 8.75), (12.6, 8.6)]):
    parts = [cyl("cafe_table_%d" % k, (x, y, 0.4), 0.3, 0.05, mat("table", "#FFFFFF", 0.5), 16),
             cyl("cafe_leg_%d" % k, (x, y, 0.22), 0.04, 0.4, mat("iron", "#3A3550", 0.4, 0.6), 8),
             cyl("cafe_pole_%d" % k, (x, y, 0.9), 0.025, 1.4, mat("iron", "#3A3550", 0.4, 0.6), 8),
             cone("cafe_umb_%d" % k, (x, y, 1.55), 0.85, 0.05, 0.35, mat("awn_" + PAPER[k * 2], PAPER[k * 2], 0.5), 8)]
    for sx in (-1, 1):
        parts.append(cyl("cafe_stool_%d" % k, (x + sx * 0.55, y, 0.22), 0.14, 0.06, mat("stool", "#FF8A2B", 0.5), 12))
        parts.append(cyl("cafe_stoolleg_%d" % k, (x + sx * 0.55, y, 0.1), 0.03, 0.2, mat("iron", "#3A3550", 0.4, 0.6), 6))
    join(parts, "cafe_%d" % k)
for k, (x, y) in enumerate([(-14.4, 8.4), (-11.3, 8.6), (-4.0, 8.75), (2.4, 8.9), (9.6, 8.7), (14.6, 8.2)]):
    crate("quay_crate_%d" % k, (x, y, 0.05), 0.9, rot=k * 0.5)
for k, (x, y) in enumerate([(-14.0, 8.9), (-0.8, 8.95), (10.1, 9.0), (15.0, 8.8)]):
    barrel("quay_barrel_%d" % k, (x, y, 0.05), 0.9, col=["#B87A4B", "#2F7BFF", "#FF6B5A", "#2DBE6C"][k])
# varais de lanternas sobre a rua do mercado e nos piers
lantern_string("lanterns_q0", (-12.4, 8.2, 2.3), (-5.6, 8.2, 2.3), 8, 0.5)
lantern_string("lanterns_q1", (4.6, 8.3, 2.3), (11.6, 8.3, 2.3), 8, 0.5)
lantern_string("lanterns_s0", (-5.2, -8.2, 2.0), (-0.8, -8.2, 2.0), 5, 0.35)
lantern_string("lanterns_s1", (3.0, -8.25, 2.0), (7.6, -8.25, 2.0), 5, 0.35)

# ---------------------------------------------------------------- praia sul e ilhotas
for k, (x, y, c) in enumerate([(-12.6, -10.4, "#FF4A5A"), (-2.6, -10.6, "#FFC83D"), (10.6, -10.3, "#2F7BFF"), (14.6, -9.6, "#2DBE6C")]):
    canoe("beached_canoe_%d" % k, (x, y, 0.12), c, rot=0.4 * (k - 1.5), s=1.2)
for k, (x, y, c) in enumerate([(-9.0, -10.2, "#FF8A2B"), (4.6, -10.5, "#E2338C"), (13.0, -11.2, "#5ECBFF")]):
    join([cyl("umb_pole_%d" % k, (x, y, 0.7), 0.03, 1.4, mat("pole", "#FFFFFF", 0.4), 8),
          cone("umb_top_%d" % k, (x, y, 1.45), 0.9, 0.05, 0.35, mat("awn_" + c, c, 0.5), 10),
          box("umb_towel_%d" % k, (x + 0.6, y - 0.2, 0.02), (0.6, 1.0, 0.02), mat("towel_" + c, c, 0.6), 0.01, rot=(0, 0, 0.3))], "umbrella_%d" % k)
# rede de pesca secando
join([cyl("net_post_a", (-6.4, -10.6, 0.6), 0.05, 1.2, POST, 8), cyl("net_post_b", (-4.6, -10.6, 0.6), 0.05, 1.2, POST, 8),
      box("net", (-5.5, -10.6, 0.75), (1.8, 0.03, 0.7), mat("net", "#5ECBFF", 0.8, alpha=0.7), 0.01),
      sphere("net_float1", (-6.0, -10.63, 1.1), 0.07, (1, 1, 1), mat("float_red", "#FF4A5A", 0.5), 8, 6),
      sphere("net_float2", (-5.0, -10.63, 1.1), 0.07, (1, 1, 1), mat("float_red", "#FF4A5A", 0.5), 8, 6)], "fish_net")
# palafitas nas ilhotas
for k, (x, y, w, r) in enumerate([(-15.4, 4.4, "#FFF1DC", "#2DBE6C"), (-15.6, -4.6, "#FFE7CC", "#E2338C"), (15.5, 3.4, "#E8F7FF", "#FF8A2B"), (15.4, -3.6, "#FFF1DC", "#5A6CFF")]):
    rot = -math.pi / 2 if x < 0 else math.pi / 2
    house("islethouse_%d" % k, (x, y, 0.05), 1.4, 1.1, 1.1, wall=w, roof=r, rot=rot)
for k, (x, y) in enumerate([(-15.0, 0.6), (-15.8, 7.0), (15.2, 6.4), (15.8, -0.4), (-15.6, -7.6), (15.6, -7.4)]):
    tree("sway_tree_%d" % k, (x, y, 0.05), "round" if k % 2 else "pine", 1.5, leaf=["#5DCB4A", "#3FA535", "#7FD35A"][k % 3], s=1.0)
# roda d'agua no leste (gira)
join([box("mill_wall", (14.9, 0.9, 0.9), (1.6, 1.4, 1.7), mat("wall_#FFE7CC", "#FFE7CC", 0.7), 0.06),
      extrude_shape("mill_roof", [(-0.95, 0), (0.95, 0), (0, 0.8)], 1.6, loc=(14.9, 1.7, 1.73), material=mat("roof_#2F7BFF", "#2F7BFF", 0.5), rot=(math.pi / 2, 0, 0), bevel=0.03)], "watermill")
wheel = [torus("wheel_rim", (13.95, 0.9, 0.55), 0.75, 0.06, POST, rot=(0, math.pi / 2, 0))]
for k in range(8):
    a = k * math.pi / 4
    wheel.append(box("wheel_paddle%d" % k, (13.95, 0.9 + math.cos(a) * 0.6, 0.55 + math.sin(a) * 0.6), (0.4, 0.06, 0.35), WOOD[0], 0.02, rot=(a, 0, 0)))
wheel.append(cyl("wheel_hub", (13.95, 0.9, 0.55), 0.12, 0.5, mat("iron", "#3A3550", 0.4, 0.6), 12, rot=(0, math.pi / 2, 0)))
wo = join(wheel, "dyn_waterwheel")
set_origin(wo, (13.95, 0.9, 0.55))

# ---------------------------------------------------------------- vida na lagoa (NPCs e animados)
def duck(name, loc, s=1.0, col="#FFE94A"):
    x, y, z = loc
    m = mat("duck_" + col, col, 0.5)
    return join([sphere(name + "_body", (x, y, z), 0.16 * s, (1.4, 1, 0.8), m, 14, 8),
                 sphere(name + "_head", (x + 0.17 * s, y, z + 0.16 * s), 0.09 * s, (1, 1, 1), m, 12, 8),
                 cone(name + "_beak", (x + 0.27 * s, y, z + 0.15 * s), 0.035 * s, 0.0, 0.08 * s, mat("beak_o", "#FF8A2B", 0.4), 8, rot=(0, math.pi / 2, 0)),
                 sphere(name + "_eye1", (x + 0.22 * s, y + 0.06 * s, z + 0.19 * s), 0.015 * s, (1, 1, 1), mat("eye_black", "#1E1424"), 6, 4),
                 sphere(name + "_eye2", (x + 0.22 * s, y - 0.06 * s, z + 0.19 * s), 0.015 * s, (1, 1, 1), mat("eye_black", "#1E1424"), 6, 4),
                 cone(name + "_tail", (x - 0.22 * s, y, z + 0.06 * s), 0.06 * s, 0.0, 0.1 * s, m, 6, rot=(0, -math.pi / 2 - 0.5, 0))], name)


def frog_pad(name, loc, s=1.0, frog=True):
    x, y, z = loc
    pad = join([cyl(name + "_pad", (x, y, z), 0.45 * s, 0.03, mat("lily", "#3FA535", 0.6), 20),
                sphere(name + "_flower", (x + 0.2 * s, y + 0.1 * s, z + 0.06), 0.08 * s, (1, 1, 0.7), mat("lilyf", "#FF8AD8", 0.4), 10, 6)], "lilypad_" + name)
    if not frog:
        return pad
    gm = mat("frog", "#7FD35A", 0.5)
    parts = [sphere(name + "_fb", (x - 0.05 * s, y, z + 0.1 * s), 0.13 * s, (1.1, 1, 0.75), gm, 12, 8),
             sphere(name + "_fbelly", (x + 0.02 * s, y, z + 0.08 * s), 0.1 * s, (1, 0.9, 0.6), mat("frogb", "#E8F7B0", 0.5), 10, 6)]
    for sy in (-1, 1):
        parts.append(sphere(name + "_eyeb", (x + 0.04 * s, y + sy * 0.07 * s, z + 0.2 * s), 0.045 * s, (1, 1, 1), gm, 10, 6))
        parts.append(sphere(name + "_eye", (x + 0.07 * s, y + sy * 0.075 * s, z + 0.21 * s), 0.022 * s, (1, 1, 1), mat("eye_black", "#1E1424"), 8, 6))
        parts.append(sphere(name + "_leg", (x - 0.1 * s, y + sy * 0.12 * s, z + 0.05 * s), 0.06 * s, (1.4, 0.7, 0.5), gm, 8, 6))
    return join(parts, "sway_frog_" + name)


def cat(name, loc, s=1.0, col="#FF8A2B", rot=0.0):
    x, y, z = loc
    m = mat("cat_" + col, col, 0.6)
    parts = [sphere(name + "_body", (x, y, z + 0.14 * s), 0.18 * s, (1.4, 1, 0.75), m, 14, 8),
             sphere(name + "_head", (x + 0.24 * s, y, z + 0.22 * s), 0.12 * s, (1, 1, 0.9), m, 12, 8),
             tube(name + "_tail", [(x - 0.22 * s, y, z + 0.12 * s), (x - 0.35 * s, y + 0.12 * s, z + 0.08 * s), (x - 0.25 * s, y + 0.25 * s, z + 0.06 * s)], 0.035 * s, m)]
    for sy in (-1, 1):
        parts.append(cone(name + "_ear", (x + 0.27 * s, y + sy * 0.07 * s, z + 0.33 * s), 0.04 * s, 0.0, 0.08 * s, m, 6))
        parts.append(box(name + "_eye", (x + 0.35 * s, y + sy * 0.05 * s, z + 0.23 * s), (0.01, 0.04 * s, 0.01), mat("eye_black", "#1E1424"), 0.003))
    o = join(parts, name)
    o.rotation_euler = (0, 0, rot)
    return o


for k, (x, y, c) in enumerate([(-3.4, 3.4, "#FFE94A"), (-3.0, -3.6, "#FFFFFF"), (6.2, 2.0, "#FFE94A"), (5.6, -1.2, "#FFFFFF")]):
    duck("drift_duck_%d" % k, (x, y, -0.18), 1.2, c)
for k, (x, y, f) in enumerate([(-4.2, 0.0, True), (-3.6, -1.0, False), (5.0, 4.6, True), (4.2, 5.2, False), (-9.4, 2.4, True), (8.6, -2.6, True), (-10.2, -2.6, False)]):
    frog_pad("pad%d" % k, (x, y, -0.22), 1.0, f)
for k, (x, y) in enumerate([(-2.6, 5.0), (7.2, 0.6), (-4.4, -5.4), (6.8, 4.4)]):
    join([sphere("fish_b%d" % k, (x, y, -0.1), 0.13, (1.8, 0.7, 1), mat("good_#FF8A2B" if k % 2 else "fish_b", "#FF8A2B" if k % 2 else "#5A6CFF", 0.4), 12, 8),
          cone("fish_t%d" % k, (x + 0.27, y, -0.1), 0.11, 0.0, 0.14, mat("good_#FF8A2B" if k % 2 else "fish_b", "#FF8A2B" if k % 2 else "#5A6CFF", 0.4), 6, rot=(0, -math.pi / 2, 0))], "bob_fish_%d" % k)
cat("sway_cat_0", (-11.3, 8.6, 0.05), 1.2, "#FF8A2B", 0.3)
cat("sway_cat_1", (14.6, 8.2 + 0.0, 0.5), 1.0, "#8A8AA0", -0.4)
# canoas de vendedores ancoradas balancando
for k, (x, y, c, rot, aw) in enumerate([(-3.6, 5.6, "#FF4A5A", 0.2, "#FFC83D"), (5.6, -2.6, "#2DBE6C", -0.4, "#FF4A5A"), (-4.0, -2.4, "#FFC83D", 1.2, None),
                                         (4.0, 3.2, "#5A6CFF", 0.8, "#2DBE6C"), (-9.6, -0.6, "#E2338C", 1.5, None), (8.8, 0.8, "#FF8A2B", 1.7, "#2F7BFF")]):
    canoe("bob_canoe_%d" % k, (x, y, -0.18), c, rot, goods=[PAPER[(k + j) % 6] for j in range(4)], awning=aw, s=1.1)
# lanternas de papel flutuando na agua
for k, (x, y) in enumerate([(-1.8, -4.8), (-5.0, 2.0), (3.4, 1.0), (7.0, -4.0), (-2.2, 4.2), (6.4, 5.6), (-5.6, -5.4)]):
    join([cyl("floatlan_base_%d" % k, (x, y, -0.2), 0.14, 0.05, WOOD[2], 10), paper_lantern("floatlan_%d_l" % k, (x, y, -0.02), PAPER[k % 6], 0.8)], "bob_floatlantern_%d" % k)
# caixotes de frutas boiando
for k, (x, y) in enumerate([(-1.4, 2.6), (4.8, -3.0)]):
    join([crate("floatcrate_%d" % k, (x, y, -0.3), 0.8, rot=k), sphere("floatcrate_f%d" % k, (x, y, 0.15), 0.12, (1, 1, 1), mat("good_#FF4A5A", "#FF4A5A", 0.4), 10, 8)], "bob_crate_%d" % k)


# ---------------------------------------------------------------- palacio de toldos sobre barcos (decorativo, doca atras do cais)
from lib_castle import themed_castle
ground_poly("castle_basin_rim", rounded_rect_pts(0.0, 17.6, 15.0, 11.6, 3.0), 0.05, 1.5, top="#E9D9B8", side="#B9A88A", bevel=0.08)
ground_poly("castle_basin_floor", rounded_rect_pts(0.0, 17.8, 12.6, 9.2, 2.4), -0.6, 0.5, top="#5FC9B8", side="#C98A4B", bevel=0.06)
water_plane("castle_basin", rounded_rect_pts(0.0, 17.8, 12.8, 9.4, 2.4), 0.0, "#1F9FD6")
themed_castle("castle_mercado", "mercado", (0.0, 17.8, 0.0), s=0.95)

merge_static()
uv_unwrap_all()
export_glb(os.path.join(ASSETS, "boards", BID, BID + ".glb"))
