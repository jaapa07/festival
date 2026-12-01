"""Tabuleiro: Arquipelago de Coral.
Diorama de ilhas tropicais em niveis sobre um mar turquesa (bloco de mar com laterais em camadas).
  * Ilha A  "Praia do Sol"          (sul, praia baixa, inicio)
  * Ilha B  "Ilha das Palmeiras"    (leste, loja)
  * Ilha C  "Ilha da Cachoeira"     (norte, a mais alta, cachoeira em dois degraus)
  * Ilha D  "Rochedo do Farol"      (oeste, farol e banco)
  * Ilhota do Coral (centro), ligada por ponte de corda ao Farol e as Palmeiras.
Anel principal liga as quatro ilhas por pontes de corda. Na mare baixa (flag low_tide) abrem
bancos de areia: Praia -> Ilhota e Ilhota -> escadaria da Cachoeira (arestas "low_tide|key").
O no water_sea tem origem no fundo do mar: o Godot escala o eixo Y para a agua descer na mare baixa.
Uso: blender -b -P tools/blender/board_arquipelago_coral.py
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
from lib import *
from lib_props import *
from board_common import *

BID = "arquipelago_coral"
reset()
L = Layout(BID)

# ---------------------------------------------------------------- alturas
ZA, ZB, ZC, ZD, ZI, ZS = 0.35, 0.9, 2.2, 1.4, 0.55, -0.12
SEA_TOP, SEA_BED = 0.0, -1.7
HILL_Z = 3.0

# contornos das ilhas (XY do Blender), escritos a mao
ISLES = {
    "isle_a": ([(-8.6, -6.8), (-8.4, -9.4), (-5.8, -12.0), (-1.8, -13.3), (2.6, -13.2), (6.4, -11.9), (7.9, -9.4),
                (7.0, -7.1), (4.8, -6.6), (2.2, -6.4), (-0.6, -6.9), (-3.6, -6.6), (-6.4, -6.0)], ZA),
    "isle_b": ([(8.9, -5.6), (10.6, -6.7), (14.0, -5.9), (16.2, -2.7), (16.3, 1.2), (14.8, 4.6), (11.8, 6.0),
                (9.3, 5.6), (8.5, 3.4), (8.6, 0.0), (8.6, -3.4)], ZB),
    "isle_c": ([(-7.0, 8.0), (-4.8, 6.6), (-1.0, 6.3), (2.6, 6.4), (5.8, 6.4), (8.0, 7.8), (8.0, 10.2), (6.6, 12.9),
                (3.0, 14.3), (-1.4, 14.5), (-5.4, 13.3), (-7.8, 10.8)], ZC),
    "isle_d": ([(-8.6, 6.2), (-10.6, 7.0), (-13.6, 6.1), (-15.4, 2.8), (-15.3, -1.8), (-13.5, -5.0), (-10.8, -6.3),
                (-9.0, -5.3), (-8.4, -2.0), (-8.0, 1.8), (-8.0, 4.4)], ZD),
    "islet": ([(-2.6, -0.8), (-1.8, -2.5), (0.2, -3.1), (2.1, -2.3), (2.9, -0.3), (2.3, 1.8), (0.4, 2.6), (-1.6, 2.0)], ZI),
}
HILL = ((-2.4, 9.8), 1.55)  # colina da cachoeira sobre a Ilha C


def inside(pt, poly):
    x, y = pt[0], pt[1]
    c = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def region(pt):
    for k, (poly, z) in ISLES.items():
        if inside(pt, poly):
            return k
    return "sea"


def ground_z(x, y):
    if math.hypot(x - HILL[0][0], y - HILL[0][1]) < HILL[1]:
        return HILL_Z
    r = region((x, y))
    if r == "sea":
        return SEA_TOP
    return ISLES[r][1]


# ---------------------------------------------------------------- grafo
# anel principal (anti-horario a partir da praia). Pontos com z explicito: dentro das ilhas z constante,
# nos trechos entre ilhas a reta e uma ponte de corda (z interpolado).
loop_way = [(0.0, -11.2, ZA), (3.6, -10.8, ZA), (6.0, -8.9, ZA),
            (10.0, -5.0, ZB), (12.6, -4.8, ZB), (14.6, -2.2, ZB), (14.6, 1.2, ZB), (12.8, 3.8, ZB), (10.0, 4.6, ZB),
            (6.8, 8.0, ZC), (6.2, 10.6, ZC), (3.0, 12.4, ZC), (-1.0, 12.8, ZC), (-4.6, 11.2, ZC), (-5.6, 8.6, ZC),
            (-9.4, 5.4, ZD), (-11.6, 3.6, ZD), (-12.0, 0.4, ZD), (-11.6, -2.8, ZD), (-10.4, -5.0, ZD),
            (-7.0, -7.8, ZA), (-4.2, -10.4, ZA)]
BRIDGES_MAIN = [(2, 3), (8, 9), (14, 15), (19, 20)]  # indices de loop_way ligados por ponte
loop_pts = sample_polyline(loop_way, 1.7, closed=True)
N = len(loop_pts)
pattern = ["start", "blue", "event", "blue", "red", "blue", "item", "blue", "lucky", "blue", "red", "blue",
           "event", "blue", "unlucky", "blue", "duel", "blue", "red", "blue", "event", "item", "blue", "red",
           "blue", "lucky", "blue", "blue", "event", "red", "blue", "unlucky", "blue", "item", "blue", "red",
           "event", "blue", "blue", "red", "lucky", "blue", "event", "blue", "red", "blue", "blue", "item"]
while len(pattern) < N:
    pattern.insert(-2, "blue")
pattern = pattern[:N]
loop = L.chain("L", loop_pts, pattern)
L.link(loop[-1], loop[0])


def set_type(nid, t):
    L.nodes[nid]["type"] = t
    if t == "crystal_spot" and nid not in L.crystal_spots:
        L.crystal_spots.append(nid)


# um Cristal por ilha (sempre no anel principal, nunca em trecho condicional)
for pt in [(-4.2, -10.4), (14.6, -0.6), (-1.0, 12.8), (-11.8, -1.6)]:
    set_type(L.nearest(loop[1:], pt), "crystal_spot")
shop_id = L.nearest(loop, (12.6, -4.8))
set_type(shop_id, "shop")
bank_id = L.nearest(loop, (-11.6, 3.6))
set_type(bank_id, "bank")

# --- banco de areia sul (mare baixa): Praia -> Ilhota
fork_a = L.nearest(loop, (3.4, -10.8))
if L.nodes[fork_a]["type"] in ("crystal_spot", "shop", "start"):
    raise SystemExit("fork_a caiu em casa especial")
L.nodes[fork_a]["type"] = "blue"
islet = L.chain("I", [(1.2, -1.9, ZI), (-0.9, -1.0, ZI), (0.4, 1.0, ZI)], ["event", "duel", "blue"])
sand_s = L.chain("A", [(2.7, -8.0, ZA), (1.9, -5.1, ZS)], ["item", "blue"], close_to=islet[0])
L.link(fork_a, sand_s[0], cond="low_tide|key")
L.nodes[islet[0]]["type"] = "lucky"
# --- ponte longa do Farol -> Ilhota (sempre aberta)
fork_d = L.nearest(loop, (-12.0, 0.6))
e_start = (-9.6, 0.3, ZD)
e_end = (-2.4, -0.7, ZI)
d_pts = [e_start] + [tuple(e_start[j] + (e_end[j] - e_start[j]) * t for j in range(3)) for t in (0.27, 0.52, 0.77)]
dbr = L.chain("D", d_pts, ["blue", "red", "event", "blue"], close_to=islet[1])
L.link(fork_d, dbr[0])
# --- banco de areia norte (mare baixa) + escadaria: Ilhota -> Ilha da Cachoeira
join_c = L.nearest(loop, (3.6, 11.6))
sand_n = L.chain("N", [(0.8, 2.9, ZS), (1.3, 4.7, ZS), (2.2, 7.8, ZC)], ["blue", "lucky", "item"], close_to=join_c)
L.link(islet[2], sand_n[0], cond="low_tide|key")
# --- ponte Ilhota -> Palmeiras (sempre aberta)
join_b = L.nearest(loop, (11.4, 4.2))
b_start = (2.6, 1.4, ZI)
b_end = (9.6, 2.2, ZB)
b_pts = [b_start, tuple(b_start[j] + (b_end[j] - b_start[j]) * 0.5 for j in range(3)), b_end]
bbr = L.chain("B", b_pts, ["red", "blue", "event"], close_to=join_b)
L.link(islet[2], bbr[0])

# tags de regiao (ilha de cada casa) e tags especiais
for k in L.order:
    n = L.nodes[k]
    r = region(n["pos"])
    if k in sand_s[1:] + sand_n[:2]:
        r = "sand"
    elif r == "sea":
        r = "bridge"
    n["tags"].append(r)
for k in sand_s + sand_n:
    L.nodes[k]["tags"].append("tide_path")
L.nodes[fork_a]["tags"].append("tide_fork")
L.nodes[islet[2]]["tags"].append("tide_fork")

# predios de loja e banco: para fora da ilha
L.nodes[shop_id]["deco"] = (0.3, -1.8, 0.0)
L.nodes[bank_id]["deco"] = (-0.4, 1.8, 0.0)

cnt = sum(1 for k in L.order if L.nodes[k]["type"] not in ("start", "shop", "crystal_spot", "junction", "station", "stall", "dock", "gate"))
print("CORAL nos=%d contam=%d anel=%d cristais=%s" % (len(L.order), cnt, N, L.crystal_spots))

L.write({
    "flyover": [[[-22, 10, 18], [0, 0, 0]], [[20, 8, 14], [4, 0, -2]], [[16, 12, -16], [0, 0, 0]], [[0, 22, 17], [0, 0, 0]]],
    "overview": [[0, 27, 19], [0, 0, -0.5]],
    "env": {"sky_top": "#1E9BFF", "sky_horizon": "#C9F4FF", "ground": "#BFEFFF", "sun": [-55, -28],
            "ambient": ["sparkles"], "fog": "#C6F1FF", "saturation": 1.22, "exposure": 0.95,
            "water_deep": "#0E9FC6", "water_shallow": "#47F0E2"},
})

# ================================================================ diorama
SAND = "#F6DFA4"
WET = "#E2C487"


def scaled(pts, f, cx=None, cy=None):
    if cx is None:
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
    return [(cx + (x - cx) * f, cy + (y - cy) * f) for x, y in pts]


def layered_island(name, pts, ztop, top, bands, zbot=SEA_BED - 0.05, beach=None):
    """Ilha em camadas: topo + faixas de terra/areia levemente afuniladas para baixo."""
    parts = [extrude_shape(name + "_top", scaled(pts, 1.0), 0.16, loc=(0, 0, ztop - 0.12), material=mat("grass_" + top, top, 0.75), bevel=0.05)]
    h = ztop - 0.12 - zbot
    nb = len(bands)
    for i, col in enumerate(bands):
        z1 = ztop - 0.12 - h * i / nb
        z0 = ztop - 0.12 - h * (i + 1) / nb
        f = 1.0 - 0.025 * i - (0.012 if i % 2 else 0.0)
        parts.append(extrude_shape(name + "_band%d" % i, scaled(pts, f), z1 - z0 + 0.02, loc=(0, 0, z0), material=mat("soil_" + col, col, 0.85), bevel=0.04))
    if beach:
        parts.append(extrude_shape(name + "_beach", scaled(pts, beach), 0.5, loc=(0, 0, -0.42), material=mat("sand_" + SAND, SAND, 0.9), bevel=0.12))
        parts.append(extrude_shape(name + "_wet", scaled(pts, beach + 0.035), 0.4, loc=(0, 0, -0.75), material=mat("sand_wet", WET, 0.9), bevel=0.1))
    return join(parts, name)


# --- bloco do mar (diorama) com laterais em camadas
SEA_PTS = rounded_rect_pts(0.5, 0.0, 46.0, 38.0, 6.0)
seabed = [extrude_shape("seabed_top", SEA_PTS, 0.2, loc=(0, 0, SEA_BED - 0.2), material=mat("seabed", "#F3E0A8", 0.9), bevel=0.05)]
for i, (col, h) in enumerate([("#E9C985", 0.7), ("#D9A86A", 0.5), ("#C98E5A", 0.8), ("#A9775A", 0.6), ("#8C6A5A", 0.9)]):
    z0 = SEA_BED - 0.2 - sum(hh for _, hh in [("#E9C985", 0.7), ("#D9A86A", 0.5), ("#C98E5A", 0.8), ("#A9775A", 0.6), ("#8C6A5A", 0.9)][:i + 1])
    seabed.append(extrude_shape("seabed_band%d" % i, scaled(SEA_PTS, 1.0 - 0.006 * i, 0.5, 0.0), h + 0.01, loc=(0, 0, z0), material=mat("soil_" + col, col, 0.85), bevel=0.06))
join(seabed, "seabed")
# agua: caixa translucida do fundo ate a superficie; origem no fundo (o Godot escala Y na mare)
sea = extrude_shape("water_sea", scaled(SEA_PTS, 0.996, 0.5, 0.0), SEA_TOP - SEA_BED - 0.02, loc=(0, 0, SEA_BED + 0.02), material=mat("water_#2FD3E0", "#2FD3E0", 0.1, alpha=0.8))
set_origin(sea, (0, 0, SEA_BED + 0.02))
# borda de areia em volta do bloco (moldura do diorama)
rim_outer = rounded_rect_pts(0.5, 0.0, 46.8, 38.8, 6.3)
join([extrude_shape("rim_%d" % k, [rim_outer[k], rim_outer[(k + 1) % len(rim_outer)], SEA_PTS[(k + 1) % len(SEA_PTS)], SEA_PTS[k]], 0.25, loc=(0, 0, SEA_TOP - 0.05), material=mat("sand_" + SAND, SAND, 0.9)) for k in range(len(SEA_PTS))], "rim")

# --- ilhas
BANDS_A = ["#F2D59B", "#E8C27A", "#F2D59B", "#D9A25F", "#C98E5A"]
BANDS_B = ["#E8C27A", "#D9A25F", "#E8C27A", "#C98E5A", "#B07A55", "#9C6E55"]
BANDS_C = ["#E8C27A", "#D9A25F", "#F2D59B", "#C98E5A", "#E8C27A", "#B07A55", "#9C6E55", "#8C6A5A"]
BANDS_D = ["#C9B9A8", "#B3A190", "#D9C8B0", "#9C8E86", "#B3A190", "#8C7E78"]
layered_island("isle_a", ISLES["isle_a"][0], ZA, SAND, BANDS_A, beach=1.07)
# gramado no meio da praia
extrude_shape("isle_a_grass", [(-6.2, -7.4), (-3.2, -7.4), (-0.4, -7.9), (1.4, -7.2), (1.8, -8.8), (-1.0, -9.6), (-4.8, -9.4)], 0.06, loc=(0, 0, ZA + 0.02), material=mat("grass_#7FD35A", "#7FD35A", 0.75), bevel=0.03)
layered_island("isle_b", ISLES["isle_b"][0], ZB, "#5DCB4A", BANDS_B, beach=1.06)
layered_island("isle_c", ISLES["isle_c"][0], ZC, "#5DCB4A", BANDS_C, beach=1.045)
layered_island("isle_d", ISLES["isle_d"][0], ZD, "#9BD86A", BANDS_D, beach=1.05)
layered_island("islet", ISLES["islet"][0], ZI, SAND, BANDS_A[:3], beach=1.12)
# colina (segundo nivel) da Ilha C
hc, hr = HILL
hill_pts = [(hc[0] + math.cos(a * math.pi / 8) * hr * (1.0 + 0.08 * math.sin(a * 1.7)), hc[1] + math.sin(a * math.pi / 8) * hr) for a in range(16)]
layered_island("hill_c", hill_pts, HILL_Z, "#7FD35A", ["#E8C27A", "#D9A25F", "#C98E5A"], zbot=ZC - 0.1)

# --- estrada de areia/pedra sob as casas (so dentro das ilhas)
def paths():
    parts = []
    m = mat("road_#FFF1D2", "#FFF1D2", 0.85)
    me = mat("road_edge_#D9B98A", "#D9B98A", 0.85)
    for k in L.order:
        a = L.nodes[k]["pos"]
        ra = L.nodes[k]["tags"][0]
        if ra.startswith("isle") or ra == "islet":
            parts.append(cyl("pad", (a[0], a[1], a[2] - 0.02), 0.66, 0.06, m, 24))
            parts.append(cyl("pad_e", (a[0], a[1], a[2] - 0.05), 0.75, 0.05, me, 24))
        for nx in L.nodes[k]["next"]:
            b = L.nodes[nx]["pos"]
            rb = L.nodes[nx]["tags"][0]
            if ra != rb or not (ra.startswith("isle") or ra == "islet") or abs(a[2] - b[2]) > 0.05:
                continue
            Ln = math.dist(a[:2], b[:2])
            ang = math.atan2(b[1] - a[1], b[0] - a[0])
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, a[2] - 0.02)
            parts.append(box("road_seg", mid, (Ln, 0.95, 0.06), m, 0.025, rot=(0, 0, ang)))
            parts.append(box("road_edge", (mid[0], mid[1], mid[2] - 0.03), (Ln + 0.1, 1.12, 0.05), me, 0.02, rot=(0, 0, ang)))
    return join(parts, "paths")


paths()


# --- pontes de corda
def rope_bridge(name, a, b, width=1.25, posts=True):
    ax, ay, az = a
    bx, by, bz = b
    Lh = math.hypot(bx - ax, by - ay)
    ang = math.atan2(by - ay, bx - ax)
    pitch = math.atan2(bz - az, Lh)
    n = max(4, int(Lh / 0.32))
    wood = mat("plank_#C98A4B", "#C98A4B", 0.75)
    dark = mat("plank_#9A6438", "#9A6438", 0.75)
    rope = mat("rope", "#C9A87A")
    parts = []
    for i in range(n):
        t = (i + 0.5) / n
        p = (ax + (bx - ax) * t, ay + (by - ay) * t, az + (bz - az) * t - 0.07)
        parts.append(box(name + "_pl", p, (Lh / n * 0.82, width, 0.07), wood if i % 3 else dark, 0.015, rot=(0, -pitch, ang)))
    nx, ny = -math.sin(ang), math.cos(ang)
    for side in (-1, 1):
        ox, oy = nx * width / 2 * side, ny * width / 2 * side
        top = []
        low = []
        for i in range(n + 1):
            t = i / n
            base = (ax + (bx - ax) * t + ox, ay + (by - ay) * t + oy, az + (bz - az) * t)
            sag = math.sin(t * math.pi) * 0.22
            top.append((base[0], base[1], base[2] + 0.62 - sag))
            low.append((base[0], base[1], base[2] - 0.08))
        parts.append(tube(name + "_rope%d" % side, top, 0.03, rope))
        parts.append(tube(name + "_side%d" % side, low, 0.025, rope))
        for i in range(1, n, 3):
            parts.append(tube(name + "_hang", [low[i], top[i]], 0.012, rope))
        if posts:
            for i in (0, n):
                q = top[i]
                parts.append(cyl(name + "_post", (q[0], q[1], q[2] - 0.35), 0.07, 0.95, mat("trunk_#8A5A35", "#8A5A35", 0.8), 10))
                parts.append(sphere(name + "_knob", (q[0], q[1], q[2] + 0.14), 0.08, (1, 1, 1), mat("trunk_#8A5A35", "#8A5A35", 0.8), 8, 6))
    return join(parts, name)


lw = loop_way
for k, (i, j) in enumerate(BRIDGES_MAIN):
    rope_bridge("bridge_main_%d" % k, lw[i], lw[j])
rope_bridge("bridge_farol_ilhota", e_start, e_end)
rope_bridge("bridge_ilhota_palmeiras", b_start, b_end)
# pilar de pedra no meio da ponte longa
mid = tuple((e_start[j] + e_end[j]) / 2 for j in range(3))
join([cyl("pillar", (mid[0], mid[1], (SEA_BED + mid[2]) / 2 - 0.1), 0.55, mid[2] - SEA_BED - 0.2, mat("rock_#9C8E86", "#9C8E86", 0.85), 9, bevel=0.06),
      cyl("pillar_top", (mid[0], mid[1], mid[2] - 0.2), 0.62, 0.14, mat("grass_#7FD35A", "#7FD35A", 0.75), 9, bevel=0.04)], "pillar")

# --- bancos de areia (aparecem na mare baixa)
def sandbar(name, pts, w=1.6):
    parts = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        Ln = math.dist(a, b)
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        parts.append(box(name + "_s", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, -0.6), (Ln + w * 0.6, w, 0.84), mat("sand_" + SAND, SAND, 0.9), 0.3, rot=(0, 0, ang)))
        parts.append(box(name + "_w", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, -0.95), (Ln + w * 0.9, w + 0.5, 0.9), mat("sand_wet", WET, 0.9), 0.35, rot=(0, 0, ang)))
    for p in pts:
        parts.append(cyl(name + "_pad", (p[0], p[1], -0.2), 0.62, 0.06, mat("road_#FFF1D2", "#FFF1D2", 0.85), 20))
    return join(parts, name)


sandbar("sandbar_s", [(2.4, -6.8), (1.9, -5.1), (1.4, -3.2)])
sandbar("sandbar_n", [(0.6, 2.2), (0.8, 2.9), (1.3, 4.7), (1.6, 5.9)])
# conchas e estrelas nos bancos
# escadaria de pedra da Cachoeira (do banco norte ate o topo)
steps = []
sa, sb = (1.35, 5.0, -0.12), (1.85, 6.75, ZC)
for i in range(11):
    t = i / 10
    steps.append(box("stair", (sa[0] + (sb[0] - sa[0]) * t, sa[1] + (sb[1] - sa[1]) * t, (sa[2] + (sb[2] - sa[2]) * t) / 2 - 0.25),
                     (1.3, 0.34, max(0.2, sa[2] + (sb[2] - sa[2]) * t + 0.5 - (-0.25))), mat("rock_#C9B9A8", "#C9B9A8", 0.8), 0.04, rot=(0, 0, math.atan2(sb[1] - sa[1], sb[0] - sa[0]) - math.pi / 2)))
join(steps, "stairs_c")

# ================================================================ props tematicos
ROCK = "#9C8E86"


def seahorse(name, loc, s=1.0, col="#FF8A2B", belly="#FFD27A", face=0.0):
    x, y, z = loc
    m = mat("sh_" + col, col, 0.45)
    mb = mat("sh_" + belly, belly, 0.45)
    c, sn = math.cos(face), math.sin(face)

    def R(dx, dy, dz):
        return (x + dx * c - dy * sn, y + dx * sn + dy * c, z + dz)
    parts = [sphere(name + "_body", R(0, 0, 0.55 * s), 0.22 * s, (0.8, 0.75, 1.35), m, 16, 12),
             sphere(name + "_belly", R(0, -0.07 * s, 0.5 * s), 0.17 * s, (0.75, 0.6, 1.25), mb, 14, 10),
             sphere(name + "_head", R(0, 0.02 * s, 0.95 * s), 0.16 * s, (0.9, 1.0, 1.0), m, 14, 10),
             cyl(name + "_snout", R(0, -0.2 * s, 0.92 * s), 0.05 * s, 0.26 * s, m, 10, rot=(math.pi / 2, 0, face)),
             torus(name + "_snout_tip", R(0, -0.33 * s, 0.92 * s), 0.05 * s, 0.018 * s, m, rot=(math.pi / 2, 0, face), seg=12, mseg=6),
             cone(name + "_crest", R(0, 0.06 * s, 1.12 * s), 0.07 * s, 0.0, 0.14 * s, mb, 8),
             sphere(name + "_fin", R(0, 0.17 * s, 0.6 * s), 1, (0.03 * s, 0.12 * s, 0.17 * s), mb, 10, 8),
             tube(name + "_tail", [R(0, 0.05 * s, 0.32 * s), R(0, 0.12 * s, 0.12 * s), R(0, 0.06 * s, -0.04 * s), R(0, -0.1 * s, -0.06 * s), R(0, -0.16 * s, 0.06 * s), R(0, -0.08 * s, 0.12 * s)], 0.055 * s, m)]
    for sd in (-1, 1):
        parts.append(sphere(name + "_eye", R(sd * 0.11 * s, -0.05 * s, 0.99 * s), 0.05 * s, (1, 1, 1), mat("eye_white", "#FFFFFF", 0.3), 10, 8))
        parts.append(sphere(name + "_pupil", R(sd * 0.135 * s, -0.08 * s, 1.0 * s), 0.025 * s, (1, 1, 1), mat("eye_dark", "#2A1E3A", 0.3), 8, 6))
    for k in range(4):
        parts.append(torus(name + "_ring%d" % k, R(0, 0, (0.4 + k * 0.1) * s), (0.15 - abs(k - 1.5) * 0.015) * s, 0.012 * s, mb, rot=(0.25, 0, face), seg=16, mseg=6))
    return join(parts, name)


def fish(name, loc, s=1.0, col="#FFC83D", stripe="#FFFFFF", yaw=0.0, pitch=0.0):
    x, y, z = loc
    m = mat("fish_" + col, col, 0.4)
    parts = [sphere(name + "_body", (0, 0, 0), 1, (0.3 * s, 0.11 * s, 0.17 * s), m, 16, 10),
             extrude_shape(name + "_tail", [(-0.26 * s, 0), (-0.48 * s, 0.14 * s), (-0.44 * s, 0), (-0.48 * s, -0.14 * s)], 0.03 * s, loc=(0, 0.015 * s, 0), material=m, rot=(math.pi / 2, 0, 0)),
             sphere(name + "_fin", (0, 0, 0.15 * s), 1, (0.12 * s, 0.02 * s, 0.07 * s), m, 8, 6),
             torus(name + "_stripe", (0.04 * s, 0, 0), 0.155 * s, 0.025 * s, mat("fish_" + stripe, stripe, 0.4), rot=(0, math.pi / 2, 0), scale=(1, 0.7, 1.05), seg=16, mseg=6)]
    for sd in (-1, 1):
        parts.append(sphere(name + "_eye", (0.18 * s, sd * 0.08 * s, 0.04 * s), 0.035 * s, (1, 1, 1), mat("eye_white", "#FFFFFF", 0.3), 8, 6))
        parts.append(sphere(name + "_pupil", (0.2 * s, sd * 0.1 * s, 0.045 * s), 0.018 * s, (1, 1, 1), mat("eye_dark", "#2A1E3A", 0.3), 6, 6))
    o = join(parts, name)
    set_origin(o, (0, 0, 0))
    o.rotation_euler = (0, -pitch, yaw)
    o.location = (x, y, z)
    return o


def crab(name, loc, s=1.0, col="#FF5A4A", yaw=0.0):
    x, y, z = loc
    m = mat("crab_" + col, col, 0.45)
    parts = [sphere(name + "_body", (0, 0, 0.16 * s), 1, (0.26 * s, 0.2 * s, 0.12 * s), m, 16, 10)]
    for sd in (-1, 1):
        parts.append(cyl(name + "_stalk", (sd * 0.08 * s, -0.1 * s, 0.3 * s), 0.018 * s, 0.14 * s, m, 6))
        parts.append(sphere(name + "_eye", (sd * 0.08 * s, -0.1 * s, 0.38 * s), 0.045 * s, (1, 1, 1), mat("eye_white", "#FFFFFF", 0.3), 8, 6))
        parts.append(sphere(name + "_pupil", (sd * 0.08 * s, -0.14 * s, 0.39 * s), 0.022 * s, (1, 1, 1), mat("eye_dark", "#2A1E3A", 0.3), 6, 6))
        parts.append(tube(name + "_arm", [(sd * 0.2 * s, -0.08 * s, 0.16 * s), (sd * 0.32 * s, -0.2 * s, 0.22 * s)], 0.03 * s, m))
        parts.append(sphere(name + "_claw", (sd * 0.34 * s, -0.27 * s, 0.25 * s), 1, (0.09 * s, 0.07 * s, 0.07 * s), m, 10, 8))
        for k in range(3):
            parts.append(tube(name + "_leg", [(sd * 0.18 * s, (0.02 + k * 0.07) * s, 0.12 * s), (sd * 0.33 * s, (0.05 + k * 0.09) * s, 0.1 * s), (sd * 0.38 * s, (0.06 + k * 0.1) * s, 0.0)], 0.017 * s, m))
    o = join(parts, name)
    set_origin(o, (0, 0, 0))
    o.rotation_euler = (0, 0, yaw)
    o.location = (x, y, z)
    return o


def coral_branch(name, loc, s=1.0, col="#FF6B8A"):
    x, y, z = loc
    m = mat("coral_" + col, col, 0.55)
    parts = [tube(name + "_t", [(x, y, z), (x, y, z + 0.5 * s)], 0.07 * s, m)]
    for k in range(5):
        a = k * 2 * math.pi / 5 + 0.3
        h = (0.75 + 0.18 * (k % 3)) * s
        tip = (x + math.cos(a) * 0.32 * s, y + math.sin(a) * 0.32 * s, z + h)
        parts.append(tube(name + "_b%d" % k, [(x, y, z + 0.35 * s), (x + math.cos(a) * 0.18 * s, y + math.sin(a) * 0.18 * s, z + 0.55 * s), tip], 0.05 * s, m))
        parts.append(sphere(name + "_tip%d" % k, tip, 0.075 * s, (1, 1, 1), m, 10, 8))
    return join(parts, name)


def coral_fan(name, loc, s=1.0, col="#B07CFF", yaw=0.0):
    x, y, z = loc
    m = mat("coral_" + col, col, 0.6)
    parts = [sphere(name + "_fan", (x, y, z + 0.55 * s), 1, (0.5 * s, 0.05 * s, 0.45 * s), m, 18, 10, rot=(0, 0, yaw)),
             cyl(name + "_stem", (x, y, z + 0.1 * s), 0.06 * s, 0.25 * s, m, 8)]
    for k in range(3):
        parts.append(torus(name + "_rib%d" % k, (x, y, z + 0.55 * s), (0.2 + k * 0.12) * s, 0.02 * s, mat("coral_rib", "#E9D6FF", 0.5), rot=(math.pi / 2, 0, yaw), scale=(1, 1, 0.9), seg=20, mseg=6))
    return join(parts, name)


def brain_coral(name, loc, s=1.0, col="#7FE3A0"):
    x, y, z = loc
    m = mat("coral_" + col, col, 0.6)
    parts = [sphere(name + "_d", (x, y, z), 0.42 * s, (1, 1, 0.7), m, 18, 12)]
    for k in range(3):
        parts.append(torus(name + "_r%d" % k, (x, y, z + (0.08 + k * 0.06) * s), (0.36 - k * 0.1) * s, 0.035 * s, mat("coral_ridge", "#4FC98A", 0.6), seg=20, mseg=6))
    return join(parts, name)


def starfish(name, loc, s=1.0, col="#FF8A2B", yaw=0.0):
    x, y, z = loc
    return extrude_shape(name, [(px * s, py * s) for px, py in star_points(5, 0.26, 0.1, yaw)], 0.06 * s, loc=(x, y, z), material=mat("star_" + col, col, 0.5), bevel=0.02)


def shell(name, loc, s=1.0, col="#FFE3D6", yaw=0.0):
    x, y, z = loc
    m = mat("shell_" + col, col, 0.4)
    parts = []
    for k in range(7):
        a = yaw + (k - 3) * 0.28
        parts.append(sphere(name + "_r%d" % k, (x + math.cos(a + math.pi / 2) * 0.1 * s, y + math.sin(a + math.pi / 2) * 0.1 * s, z + 0.03 * s), 1, (0.035 * s, 0.13 * s, 0.035 * s), m, 8, 6, rot=(0, 0, a)))
    return join(parts, name)


def tiki_hut(name, loc, s=1.0, yaw=0.0, roof="#E0A85A"):
    x, y, z = loc
    parts = [cyl(name + "_wall", (x, y, z + 0.45 * s), 0.6 * s, 0.9 * s, mat("bamboo", "#E8C98A", 0.7), 16, bevel=0.02)]
    for k in range(12):
        a = k * math.pi / 6
        parts.append(cyl(name + "_pole", (x + math.cos(a) * 0.61 * s, y + math.sin(a) * 0.61 * s, z + 0.45 * s), 0.045 * s, 0.9 * s, mat("bamboo_dark", "#C9A060", 0.7), 6))
    parts.append(cone(name + "_roof", (x, y, z + 1.2 * s), 1.0 * s, 0.05 * s, 0.75 * s, mat("thatch_" + roof, roof, 0.9), 18))
    parts.append(cone(name + "_roof2", (x, y, z + 1.55 * s), 0.55 * s, 0.0, 0.5 * s, mat("thatch_#C98A4B", "#C98A4B", 0.9), 14))
    parts.append(torus(name + "_band", (x, y, z + 0.95 * s), 0.93 * s, 0.04 * s, mat("thatch_#C98A4B", "#C98A4B", 0.9), seg=24, mseg=6))
    dx, dy = math.cos(yaw - math.pi / 2), math.sin(yaw - math.pi / 2)
    parts.append(box(name + "_door", (x + dx * 0.58 * s, y + dy * 0.58 * s, z + 0.33 * s), (0.34 * s, 0.1 * s, 0.6 * s), mat("door_#8A5A35", "#8A5A35", 0.6), 0.04, rot=(0, 0, yaw)))
    parts.append(sphere(name + "_lamp", (x + dx * 0.75 * s, y + dy * 0.75 * s, z + 0.85 * s), 0.08 * s, (1, 1, 1.2), mat("lamp_glow", "#FFE9A0", 0.2, emit="#FFE9A0", emit_strength=3.0), 10, 8))
    return join(parts, name)


def umbrella(name, loc, a="#FF4A5A", b="#FFFFFF", tilt=0.15):
    x, y, z = loc
    parts = [cyl(name + "_pole", (x, y, z + 0.7), 0.03, 1.4, mat("pole", "#FFFFFF", 0.4), 8, rot=(tilt, 0, 0))]
    top = (x, y - math.sin(tilt) * 0.7, z + 1.4)
    for k in range(8):
        col = a if k % 2 == 0 else b
        ang = k * math.pi / 4
        parts.append(cone(name + "_w%d" % k, (top[0] + math.cos(ang) * 0.24, top[1] + math.sin(ang) * 0.24, top[2] - 0.05), 0.3, 0.02, 0.22, mat("umb_" + col, col, 0.5), 8, rot=(math.sin(ang) * 0.5 + tilt, -math.cos(ang) * 0.5, 0)))
    parts.append(sphere(name + "_top", (top[0], top[1], top[2] + 0.1), 0.05, (1, 1, 1), mat("gold_knob", "#FFC83D", 0.3, 0.8), 8, 6))
    parts.append(box(name + "_towel", (x + 0.5, y - 0.2, z + 0.02), (0.5, 1.0, 0.03), mat("towel_" + a, a, 0.7), 0.01, rot=(0, 0, 0.3)))
    parts.append(box(name + "_towel_s", (x + 0.5, y - 0.2, z + 0.035), (0.5, 0.18, 0.02), mat("towel_" + b, b, 0.7), 0.005, rot=(0, 0, 0.3)))
    return join(parts, name)


def sandcastle(name, loc, s=1.0):
    x, y, z = loc
    m = mat("sand_castle", "#F2D08A", 0.9)
    parts = [box(name + "_base", (x, y, z + 0.15 * s), (0.8 * s, 0.8 * s, 0.3 * s), m, 0.05)]
    for dx, dy in ((-0.35, -0.35), (0.35, -0.35), (-0.35, 0.35), (0.35, 0.35)):
        parts.append(cyl(name + "_t", (x + dx * s, y + dy * s, z + 0.3 * s), 0.14 * s, 0.6 * s, m, 12))
        parts.append(cone(name + "_c", (x + dx * s, y + dy * s, z + 0.68 * s), 0.16 * s, 0.0, 0.18 * s, m, 12))
    parts.append(cyl(name + "_keep", (x, y, z + 0.45 * s), 0.2 * s, 0.5 * s, m, 14))
    parts.append(cyl(name + "_flagp", (x, y, z + 0.85 * s), 0.012 * s, 0.4 * s, mat("pole", "#FFFFFF", 0.4), 6))
    parts.append(box(name + "_flag", (x + 0.08 * s, y, z + 0.98 * s), (0.16 * s, 0.01, 0.1 * s), mat("flag_#FF4A5A", "#FF4A5A"), 0.005))
    return join(parts, name)


def chest(name, loc, s=1.0, yaw=0.0):
    x, y, z = loc
    wood = mat("chest_wood", "#9A5A35", 0.7)
    gold_m = mat("gold_rim", "#FFC83D", 0.25, 0.85)
    parts = [box(name + "_b", (0, 0, 0.18 * s), (0.6 * s, 0.4 * s, 0.36 * s), wood, 0.03),
             cyl(name + "_lid", (0, 0, 0.36 * s), 0.2 * s, 0.6 * s, wood, 16, rot=(0, math.pi / 2, 0), scale=(1, 1, 1)),
             box(name + "_lock", (0, -0.21 * s, 0.32 * s), (0.1 * s, 0.04 * s, 0.12 * s), gold_m, 0.01)]
    for dx in (-0.22, 0.22):
        parts.append(box(name + "_band", (dx * s, 0, 0.3 * s), (0.06 * s, 0.44 * s, 0.5 * s), gold_m, 0.01))
    for k in range(5):
        parts.append(cyl(name + "_coin", ((-0.2 + k * 0.1) * s, (0.3 + (k % 2) * 0.1) * s, 0.02 * s), 0.07 * s, 0.025 * s, gold_m, 12))
    o = join(parts, name)
    set_origin(o, (0, 0, 0))
    o.rotation_euler = (0, 0, yaw)
    o.location = (x, y, z)
    return o


def pier(name, a, b, width=1.1, z=0.25):
    ax, ay = a
    bx, by = b
    Ln = math.hypot(bx - ax, by - ay)
    ang = math.atan2(by - ay, bx - ax)
    n = max(3, int(Ln / 0.3))
    parts = []
    for i in range(n):
        t = (i + 0.5) / n
        parts.append(box(name + "_pl", (ax + (bx - ax) * t, ay + (by - ay) * t, z), (Ln / n * 0.86, width, 0.08), mat("plank_#C98A4B", "#C98A4B", 0.75), 0.015, rot=(0, 0, ang)))
    nx, ny = -math.sin(ang), math.cos(ang)
    for i in range(0, n + 1, 3):
        t = i / n
        for sd in (-1, 1):
            parts.append(cyl(name + "_post", (ax + (bx - ax) * t + nx * width / 2 * sd, ay + (by - ay) * t + ny * width / 2 * sd, (z + SEA_BED) / 2 + 0.2), 0.07, z - SEA_BED + 0.4, mat("trunk_#8A5A35", "#8A5A35", 0.8), 10))
    return join(parts, name)


def big_rock(name, loc, s=1.0):
    """Rochedo grande com arco natural."""
    x, y, z = loc
    m = mat("rock_" + ROCK, ROCK, 0.85)
    md = mat("rock_#857772", "#857772", 0.85)
    parts = [sphere(name + "_a", (x, y, z + 1.2 * s), 1.3 * s, (1.0, 0.9, 1.9), m, 9, 7),
             sphere(name + "_b", (x + 1.1 * s, y + 0.4 * s, z + 0.6 * s), 1.0 * s, (1.0, 1.0, 1.3), md, 8, 6),
             sphere(name + "_c", (x - 0.6 * s, y + 0.6 * s, z + 2.6 * s), 0.8 * s, (1, 1, 1.2), m, 8, 6),
             torus(name + "_arch", (x - 2.4 * s, y - 0.4 * s, z - 0.2 * s), 1.2 * s, 0.42 * s, md, rot=(math.pi / 2, 0, 0.5), seg=14, mseg=7),
             sphere(name + "_d", (x + 0.3 * s, y - 0.5 * s, z + 3.6 * s), 0.5 * s, (1, 1, 0.8), mat("grass_#5DCB4A", "#5DCB4A", 0.75), 10, 7)]
    for o in parts:
        for p in o.data.polygons:
            p.use_smooth = False
    return join(parts, name)


def volcano(name, loc, s=1.0):
    x, y, z = loc
    parts = [cone(name + "_base", (x, y, z + 0.6 * s), 3.0 * s, 2.4 * s, 1.2 * s, mat("grass_#5DCB4A", "#5DCB4A", 0.75), 20),
             cone(name + "_cone", (x, y, z + 2.3 * s), 2.45 * s, 0.95 * s, 2.3 * s, mat("rock_#8C6A6A", "#8C6A6A", 0.85), 20),
             cone(name + "_band", (x, y, z + 1.55 * s), 2.6 * s, 2.0 * s, 0.4 * s, mat("rock_#A07A6A", "#A07A6A", 0.85), 20),
             torus(name + "_rim", (x, y, z + 3.45 * s), 0.9 * s, 0.16 * s, mat("rock_#6E5258", "#6E5258", 0.85), seg=20, mseg=8)]
    lava = mat("lava_orange", "#FF7A2B", 0.3, emit="#FF5A1F", emit_strength=3.0)
    for k, a in enumerate((0.4, 1.9, 3.6, 5.0)):
        pts = []
        for i in range(6):
            t = i / 5
            r = (0.95 + 1.5 * t) * s
            pts.append((x + math.cos(a + t * 0.25) * r, y + math.sin(a + t * 0.25) * r, z + (3.45 - 2.2 * t) * s + 0.04))
        parts.append(tube(name + "_flow%d" % k, pts, 0.12 * s * (1.0 - 0.1 * k), lava))
    for k in range(5):
        a = k * 1.3
        rock("%s_rk%d" % (name, k), (x + math.cos(a) * 2.7 * s, y + math.sin(a) * 2.7 * s, z + 0.9 * s), 0.8)
    body = join(parts, name)
    glow = cyl("glow_" + name + "_lava", (x, y, z + 3.4 * s), 0.82 * s, 0.12, lava, 20)
    puffs = []
    for k in range(3):
        puffs.append(sphere("bob_%s_smoke%d" % (name, k), (x + 0.2 * k * s, y - 0.1 * k * s, z + (4.2 + k * 0.75) * s), (0.42 + k * 0.14) * s, (1, 1, 0.85), mat("smoke", "#E8E2EA", 0.9), 12, 8))
    return body, glow, puffs


def jellyfish(name, loc, s=1.0, col="#FF9BD6"):
    x, y, z = loc
    m = mat("jelly_" + col, col, 0.3, emit=col, emit_strength=0.4)
    parts = [sphere(name + "_bell", (x, y, z), 0.3 * s, (1, 1, 0.7), m, 14, 10)]
    for k in range(5):
        a = k * 2 * math.pi / 5
        parts.append(tube(name + "_tent%d" % k, [(x + math.cos(a) * 0.15 * s, y + math.sin(a) * 0.15 * s, z - 0.1 * s), (x + math.cos(a + 0.5) * 0.2 * s, y + math.sin(a + 0.5) * 0.2 * s, z - 0.35 * s), (x + math.cos(a) * 0.15 * s, y + math.sin(a) * 0.15 * s, z - 0.6 * s)], 0.025 * s, m))
    return join(parts, name)


# ---- checagem de distancia das casas (props nao podem cobrir o caminho)
NODE_XY = [(L.nodes[k]["pos"][0], L.nodes[k]["pos"][1]) for k in L.order]


def free(x, y, r=1.0):
    return all(math.hypot(x - a, y - b) >= r for a, b in NODE_XY)


def place(fn, name, x, y, r=1.0, **kw):
    if not free(x, y, r):
        print("SKIP prop perto do caminho:", name, x, y)
        return None
    return fn(name, (x, y, ground_z(x, y)), **kw)


# ---- Ilha A: Praia do Sol
for k, (x, y, yaw) in enumerate([(-4.6, -8.1, 0.2), (5.4, -7.5, -0.3)]):
    place(tiki_hut, "hut_a%d" % k, x, y, 1.3, s=1.0, yaw=yaw)
for k, (x, y, a, b) in enumerate([(-6.4, -10.2, "#FF4A5A", "#FFFFFF"), (1.6, -12.7, "#2F7BFF", "#FFE94A"), (-0.6, -8.5, "#2DBE6C", "#FFFFFF")]):
    place(umbrella, "umbrella_%d" % k, x, y, 1.0, a=a, b=b)
place(sandcastle, "sandcastle", -2.4, -8.6, 0.9, s=1.0)
for k, (x, y) in enumerate([(-7.6, -8.6), (-6.6, -9.9), (6.6, -11.2), (2.4, -9.2), (-6.4, -6.9), (7.0, -8.2), (-1.0, -7.4)]):
    place(tree, "sway_palm_a%d" % k, x, y, 0.9, kind="palm", h=1.6, leaf=["#3FA535", "#5DCB4A"][k % 2], s=1.0 + (k % 3) * 0.1)
for k, (x, y, yaw) in enumerate([(-4.6, -8.3, 0.4), (3.7, -12.4, -0.5), (-7.2, -11.0, 1.1)]):
    place(crab, "sway_crab_%d" % k, x, y, 0.6, s=0.9, yaw=yaw, col=["#FF5A4A", "#FF8A2B", "#E2338C"][k])
for k, (x, y, c) in enumerate([(-5.0, -11.9, "#FF8A2B"), (0.8, -12.9, "#FF6B8A"), (6.2, -11.0, "#FFC83D"), (-1.4, -6.6, "#B07CFF")]):
    place(starfish, "starfish_%d" % k, x, y, 0.5, s=1.0, col=c, yaw=k * 0.7)
for k, (x, y) in enumerate([(-3.0, -13.1), (3.2, -13.0), (-6.8, -7.6), (1.2, -7.0)]):
    place(shell, "shell_%d" % k, x, y, 0.5, s=1.0, yaw=k)
# pier com barquinhos (sul da praia)
pier("pier_a", (-0.6, -13.3), (-0.6, -16.6))
sailboat("bob_boat_1", (1.2, -16.0, -0.12), 0.95, hull="#FF8A2B")
sailboat("bob_boat_2", (-2.6, -15.4, -0.12), 0.8, hull="#2F7BFF", sail="#FFF1DC")
# ---- Ilha B: Palmeiras
for k, (x, y) in enumerate([(9.4, -3.2), (12.2, -2.2), (15.4, -3.8), (15.6, 2.8), (11.6, 0.2), (13.2, 5.0), (9.4, 1.0), (11.2, -6.2), (10.0, 5.6)]):
    place(tree, "sway_palm_b%d" % k, x, y, 0.9, kind="palm", h=1.7, leaf=["#3FA535", "#5DCB4A", "#7FD35A"][k % 3], s=1.05 + (k % 2) * 0.12)
place(tiki_hut, "hut_b", 11.8, 1.8, 1.3, s=1.15, yaw=0.0, roof="#FFB23F")
for k, (x, y) in enumerate([(13.0, -2.4), (9.6, -1.4), (14.8, 3.6)]):
    place(bush, "bush_b%d" % k, x, y, 0.7, col="#3FA535", flowers=["#FF6B8A", "#FFE94A", "#FFFFFF"][k])
place(chest, "chest_b", 16.0, -0.8, 0.8, s=1.0, yaw=1.4)
# ---- Ilha C: Cachoeira (no topo, a colina e a lagoa)
for k, (x, y) in enumerate([(7.2, 11.6), (4.6, 13.6), (-4.4, 13.6), (-6.8, 10.8), (0.6, 10.4), (5.2, 7.4), (-6.2, 7.4), (2.0, 13.8), (-0.2, 8.4)]):
    place(tree, "sway_tree_c%d" % k, x, y, 0.9, kind="round" if k % 3 else "pine", h=1.5, leaf=["#5DCB4A", "#3FA535", "#7FD35A"][k % 3], s=1.0 + (k % 3) * 0.12)
for k, (x, y) in enumerate([(-3.4, 8.6), (-1.0, 8.9), (-3.3, 11.0), (-1.4, 11.0)]):
    tree("sway_tree_hill%d" % k, (x, y, HILL_Z), "round", 1.3, leaf=["#3FA535", "#7FD35A"][k % 2], s=0.85)
# lagoa no alto da colina + cachoeira em dois degraus + riacho
water_plane("pool", [(hc[0] + math.cos(a * math.pi / 6) * 0.8, hc[1] + 0.1 + math.sin(a * math.pi / 6) * 0.65) for a in range(12)], HILL_Z + 0.04, "#4FC3FF")
wf_x = -2.2
fall1 = box("water_fall_1", (wf_x, hc[1] - hr - 0.02, (HILL_Z + ZC) / 2 + 0.02), (0.9, 0.16, HILL_Z - ZC + 0.12), mat("water_fall", "#8FE8FF", 0.1, alpha=0.85), 0.05)
stream = box("water_stream", (wf_x, (hc[1] - hr + 6.35) / 2, ZC + 0.05), (0.9, hc[1] - hr - 6.35 + 0.2, 0.06), mat("water_fall", "#8FE8FF", 0.1, alpha=0.85), 0.03)
fall2 = box("water_fall_2", (wf_x, 6.05, (ZC + SEA_TOP) / 2), (1.0, 0.2, ZC - SEA_TOP + 0.2), mat("water_fall", "#8FE8FF", 0.1, alpha=0.85), 0.05)
for k in range(4):
    sphere("bob_foam_%d" % k, (wf_x - 0.4 + k * 0.27, 5.75 - (k % 2) * 0.2, 0.05), 0.2 + (k % 2) * 0.06, (1, 1, 0.6), mat("foam", "#FFFFFF", 0.6), 10, 8)
for k in range(2):
    sphere("bob_foam_top%d" % k, (wf_x - 0.2 + k * 0.4, hc[1] - hr - 0.25, ZC + 0.08), 0.14, (1, 1, 0.6), mat("foam", "#FFFFFF", 0.6), 10, 8)
for k, (x, y) in enumerate([(-3.0, 6.9), (-1.4, 6.8), (-4.0, 7.6)]):
    place(rock, "rock_c%d" % k, x, y, 0.5, s=0.9)
for k, (x, y) in enumerate([(6.6, 9.4), (-5.6, 12.4), (1.0, 12.0)]):
    place(bush, "bush_c%d" % k, x, y, 0.7, col="#3FA535", flowers=["#FF6B8A", "#FFE94A", "#B07CFF"][k])
# ---- Ilha D: Rochedo do Farol
lighthouse("lighthouse_d", (-14.0, 0.4, ZD), 1.15)
for k, (x, y) in enumerate([(-13.8, 4.4), (-10.2, 6.1), (-14.0, -3.6), (-9.4, -2.4), (-13.6, 2.4)]):
    place(tree, "sway_pine_d%d" % k, x, y, 0.9, kind="pine", h=1.5, leaf=["#3FA535", "#2E8A3A"][k % 2], s=1.0 + (k % 2) * 0.15)
for k, (x, y) in enumerate([(-9.2, 2.4), (-14.6, -1.8), (-12.6, -4.6), (-10.4, 6.6)]):
    place(rock, "rock_d%d" % k, x, y, 0.6, s=1.1)
for k, (x, y, c) in enumerate([(-15.0, 3.6, "#FF4A5A"), (-12.0, -5.6, "#2F7BFF")]):
    place(flag_pole, "sway_flag_d%d" % k, x, y, 0.6, h=2.0, col=c)
place(crate, "crate_d0", -9.0, -3.6, 0.6, s=0.9)
place(barrel, "barrel_d0", -8.9, -4.3, 0.5, s=0.9)
# ---- Ilhota do Coral (centro)
place(chest, "chest_islet", 2.0, -0.6, 0.8, s=1.1, yaw=-0.6)
place(tree, "sway_palm_islet", -1.4, 1.2, 0.9, kind="palm", h=1.6, leaf="#5DCB4A", s=1.1)
place(tree, "sway_palm_islet2", 1.7, 1.9, 0.8, kind="palm", h=1.4, leaf="#3FA535", s=0.95)
place(crab, "sway_crab_islet", -1.6, -1.9, 0.5, s=0.8, yaw=0.8, col="#FF8A2B")

# ================================================================ mar: corais, bichinhos, rochedo, vulcao
big_rock("rock_big", (-19.2, -6.8, SEA_BED), 1.5)
vb, vglow, vpuffs = volcano("volcano", (18.6, 9.0, SEA_BED + 1.6), 1.0)
layered_island("isle_volcano", [(16.0, 6.0), (19.0, 5.6), (21.6, 7.4), (21.8, 10.6), (19.4, 12.6), (16.4, 12.0), (15.2, 9.0)], 0.3, "#5DCB4A", BANDS_B)
for k, (x, y) in enumerate([(16.4, 7.0), (20.8, 11.6)]):
    tree("sway_palm_v%d" % k, (x, y, 0.3), "palm", 1.4, leaf="#3FA535", s=0.9)
# ilhotas de pedra extras
for k, (x, y, s) in enumerate([(-19.5, 6.0, 1.4), (19.6, -12.5, 1.6), (-18.5, 13.5, 1.2), (6.5, -16.0, 1.0), (-8.5, 15.8, 1.1)]):
    join([sphere("stack_%d_a" % k, (x, y, SEA_BED + 1.0 * s), 0.9 * s, (1, 0.9, 1.6), mat("rock_" + ROCK, ROCK, 0.85), 8, 6),
          sphere("stack_%d_b" % k, (x + 0.6 * s, y + 0.2, SEA_BED + 0.6 * s), 0.6 * s, (1, 1, 1.2), mat("rock_#857772", "#857772", 0.85), 7, 5),
          sphere("stack_%d_g" % k, (x, y, SEA_BED + 2.4 * s), 0.45 * s, (1.3, 1.1, 0.5), mat("grass_#5DCB4A", "#5DCB4A", 0.75), 10, 6)], "stack_%d" % k)
# recifes de coral (no fundo e furando a superficie perto das ilhas)
CORAL_COLS = ["#FF6B8A", "#FF8A2B", "#B07CFF", "#FFC83D", "#E2338C", "#5FD8FF"]
reef = [(-4.5, -4.2), (4.8, -4.4), (-5.6, 3.6), (5.0, 4.4), (-17.0, -4.0), (17.8, -6.4), (-3.6, 16.2), (11.0, 13.6), (-18.6, 9.5), (9.0, -12.6), (-11.0, -12.4), (13.2, -10.0), (-2.0, -15.4), (18.6, 1.2), (-6.2, 15.0)]
for k, (x, y) in enumerate(reef):
    if not free(x, y, 1.2):
        continue
    kind = k % 3
    zc = SEA_BED - 0.02
    s = 1.3 + (k % 4) * 0.25
    if kind == 0:
        coral_branch("coral_br%d" % k, (x, y, zc), s, CORAL_COLS[k % 6])
    elif kind == 1:
        coral_fan("coral_fan%d" % k, (x, y, zc), s, CORAL_COLS[(k + 2) % 6], yaw=k * 0.6)
    else:
        brain_coral("coral_brain%d" % k, (x, y, zc + 0.15), s, ["#7FE3A0", "#FFB3C7", "#FFE07A"][k % 3])
    coral_branch("coral_sm%d" % k, (x + 0.8, y + 0.5, zc), 0.9, CORAL_COLS[(k + 3) % 6])
# corais que furam a superficie (aparecem bem na mare baixa)
for k, (x, y) in enumerate([(-3.4, -5.4), (4.0, -5.6), (-4.0, 4.8), (3.8, 3.2), (-6.6, -3.0), (6.4, -2.6)]):
    if free(x, y, 1.0):
        coral_branch("coral_tall%d" % k, (x, y, SEA_BED), 2.0 + (k % 2) * 0.3, CORAL_COLS[k % 6])
# cavalos-marinhos (bob_) espiando acima da agua
for k, (x, y, c, b, f) in enumerate([(-5.0, -2.0, "#FF8A2B", "#FFD27A", 0.4), (5.6, -0.6, "#B07CFF", "#E9D6FF", -0.3), (-3.6, 3.0, "#2DBE6C", "#C8F7A8", 0.2),
                                     (8.0, -9.6, "#FF6B8A", "#FFE3D6", 0.0), (-16.4, 0.6, "#FFC83D", "#FFF1B0", 0.5), (17.6, -3.0, "#5FD8FF", "#D8F7FF", -0.4)]):
    if free(x, y, 1.0):
        seahorse("bob_seahorse_%d" % k, (x, y, -0.55), 1.15, col=c, belly=b, face=f)
# peixes saltando (dyn_: o Godot faz o arco do salto; fora dele ficam boiando)
for k, (x, y, c, st, yaw) in enumerate([(-6.0, -4.4, "#FFC83D", "#2F7BFF", 0.6), (6.4, 6.0, "#FF8A2B", "#FFFFFF", 2.2), (-17.4, -8.0, "#5FD8FF", "#FFFFFF", 1.2),
                                        (13.0, -12.6, "#FF6B8A", "#FFE94A", 0.0), (-6.8, 14.4, "#2DBE6C", "#FFE94A", -0.6), (19.0, -0.8, "#B07CFF", "#FFFFFF", 1.9)]):
    fish("dyn_fish_%d" % k, (x, y, -0.3), 1.3, col=c, stripe=st, yaw=yaw)
# peixinhos sob a agua (bob_) e aguas-vivas
for k, (x, y, c) in enumerate([(-9.0, 9.0, "#FFC83D"), (9.6, 9.6, "#FF6B8A"), (-12.6, -8.6, "#5FD8FF"), (12.0, -8.6, "#FF8A2B"), (-18.0, 2.0, "#2DBE6C"), (16.0, -9.0, "#FFE94A")]):
    fish("bob_fishu_%d" % k, (x, y, -1.0), 1.0, col=c, stripe="#FFFFFF", yaw=k * 1.1)
for k, (x, y, c) in enumerate([(-11.0, 10.0, "#FF9BD6"), (13.0, 8.4, "#C9A8FF"), (-19.0, -12.0, "#9DF3FF")]):
    jellyfish("bob_jelly_%d" % k, (x, y, -0.6), 1.2, c)
# baloes de ar quente, gaivotas
for k, (x, y, z, a, b) in enumerate([(-19.0, 11.0, 6.5, "#FF4A5A", "#FFF6E5"), (15.0, -14.0, 5.0, "#2DBE6C", "#FFE94A"), (21.0, 15.0, 8.0, "#2F7BFF", "#FFFFFF")]):
    balloon("bob_balloon_%d" % k, (x, y, z), 1.4, a, b)
for k, (x, y, z) in enumerate([(-6.0, 0.0, 5.0), (8.0, 8.0, 6.0), (-12.0, -8.0, 5.5), (4.0, -12.0, 4.8)]):
    gull("drift_gull_%d" % k, (x, y, z), 1.6)
# barco ancorado perto das Palmeiras
sailboat("bob_boat_3", (17.8, -8.0, -0.12), 1.0, hull="#E2338C")


# ---------------------------------------------------------------- castelo de areia e conchas (decorativo, ilhota a noroeste)
from lib_castle import themed_castle
layered_island("isle_castle", [(-17.6, 12.6), (-14.0, 11.4), (-10.6, 12.6), (-9.8, 16.0), (-11.6, 19.0), (-15.6, 19.4), (-18.0, 16.4)], 0.3, "#F4D9A0", BANDS_B)
themed_castle("castle_coral", "coral", (-13.9, 15.8, 0.3), s=0.72)

merge_static()
uv_unwrap_all()
export_glb(os.path.join(ASSETS, "boards", BID, BID + ".glb"))
