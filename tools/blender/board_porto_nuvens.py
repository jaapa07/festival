"""Tabuleiro: Porto das Nuvens.
Cidade portuaria sobre nuvens. Anel principal + dois atalhos com pontes levadicas
(norte aberta quando flag bridge_n = true; sul aberta quando false). Docas do dirigivel.
Uso: blender -b -P tools/blender/board_porto_nuvens.py
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
from lib import *
from lib_props import *
from board_common import *

BID = "porto_nuvens"
reset()
L = Layout(BID)

# ---------------------------------------------------------------- grafo
W, H, R = 18.0, 12.0, 2.6
loop_pts = sample_polyline(rounded_rect_path(0, 0, W, H, R), 1.36, closed=True)
N = len(loop_pts)
# tipos do anel (indice 0 = inicio, no meio da borda inferior; sentido anti-horario)
pattern = ["start", "blue", "blue", "event", "blue", "red", "item", "crystal_spot", "blue", "lucky",
           "blue", "shop", "blue", "red", "blue", "duel", "blue", "event", "blue", "crystal_spot",
           "blue", "dock", "blue", "red", "item", "blue", "unlucky", "blue", "event", "crystal_spot",
           "blue", "blue", "red", "bank", "blue", "lucky", "crystal_spot", "red", "event", "blue", "shop", "blue"]
while len(pattern) < N:
    pattern.insert(-3, "blue")
pattern = pattern[:N]
# doca B na borda inferior esquerda
pos = [(p[0], p[1], 0.0) for p in loop_pts]
loop = L.chain("L", pos, pattern)
L.link(loop[-1], loop[0])
# renomeia a doca da esquerda: garante uma doca na borda inferior-esquerda
for k in loop:
    n = L.nodes[k]
    if n["type"] == "dock":
        n["tags"].append("dock_a")
dock_b = L.nearest(loop, (-5.0, -6.0))
L.nodes[dock_b]["type"] = "dock"
L.nodes[dock_b]["tags"].append("dock_b")

# atalho SUL: da borda direita (subindo) para a esquerda (descendo), y = -2.3
right_s = L.nearest(loop, (9.0, -2.3))
left_s = L.nearest(loop, (-9.0, -2.3))
s_pts = sample_polyline([(7.6, -2.3), (-7.6, -2.3)], 1.38)
s_types = ["blue", "red", "blue", "item", "blue", "blue", "event", "blue", "lucky", "blue", "red", "blue", "blue"][:len(s_pts)]
south = L.chain("S", [(p[0], p[1], 0.0) for p in s_pts], s_types, close_to=left_s)
L.link(right_s, south[0], cond="!bridge_n|key")
# atalho NORTE: da borda esquerda (descendo) para a direita (subindo), y = +2.3
left_n = L.nearest(loop, (-9.0, 2.3))
right_n = L.nearest(loop, (9.0, 2.3))
n_pts = sample_polyline([(-7.6, 2.3), (7.6, 2.3)], 1.38)
n_types = ["blue", "blue", "event", "blue", "red", "blue", "blue", "unlucky", "blue", "item", "blue", "blue", "red"][:len(n_pts)]
north = L.chain("N", [(p[0], p[1], 0.0) for p in n_pts], n_types, close_to=right_n)
L.link(left_n, north[0], cond="bridge_n|key")
for k in south:
    L.nodes[k]["tags"].append("bridge_s")
for k in north:
    L.nodes[k]["tags"].append("bridge_n")

# decoracao de loja/banco: predio do lado de fora do anel
for k in loop:
    n = L.nodes[k]
    if n["type"] in ("shop", "bank"):
        p = n["pos"]
        d = math.hypot(p[0], p[1]) or 1
        n["deco"] = (p[0] / d * 1.9, p[1] / d * 1.9, 0.0)

L.write({
    "flyover": [[[ -16, 9, 14], [0, 0, 0]], [[16, 7, 10], [0, 0, 0]], [[10, 14, -14], [0, 0, 0]], [[0, 16, 14], [0, 0, 0]]],
    "overview": [[0, 24, 16], [0, 0, 0]],
    "env": {"sky_top": "#3E9BFF", "sky_horizon": "#BFE6FF", "ground": "#DDEFFF", "sun": [-52, -35], "ambient": ["sparkles"], "fog": "#CFEAFF", "saturation": 1.18},
})

# ---------------------------------------------------------------- terreno
water = "#5ECBFF"
stone_top = "#F4E3C3"
side = "#FFFFFF"
plats = []
# duas metades separadas pelo canal central
plats.append(ground_poly("ground_west", rounded_rect_pts(-6.4, 0, 11.6, 17.0, 3.0), 0.0, 1.0, top="#9BE07A", side="#F1E6D2"))
plats.append(ground_poly("ground_east", rounded_rect_pts(6.4, 0, 11.6, 17.0, 3.0), 0.0, 1.0, top="#9BE07A", side="#F1E6D2"))
water_plane("canal", rounded_rect_pts(0, 0, 4.4, 20.0, 1.0), -0.35, water)
# leito do canal
ground_poly("canal_bed", rounded_rect_pts(0, 0, 4.0, 18.6, 1.0), -0.6, 0.5, top="#7FD4F0", side="#F1E6D2")
# nuvens sob o porto (o porto flutua)
cl = 0
for x in range(-12, 13, 3):
    for y in (-9.5, 9.5):
        cloud("cloud_under_%d" % cl, (x + (y > 0) * 1.2, y, -1.3 - (cl % 3) * 0.2), 1.6 + (cl % 2) * 0.4)
        cl += 1
for y in range(-8, 9, 3):
    for x in (-13, 13):
        cloud("cloud_under_%d" % cl, (x, y, -1.4 - (cl % 3) * 0.2), 1.7)
        cl += 1
# nuvens distantes que derivam
for k, (x, y, z, s) in enumerate([(-22, 14, 2, 2.5), (24, 10, 1, 2.2), (-20, -16, -2, 2.8), (22, -14, 0, 2.4), (0, 24, 3, 3.0)]):
    cloud("drift_cloud_%d" % k, (x, y, z), s)

# estrada sob as casas
L.road("road", col="#EFE4CF", edge="#C9B591")

# pontes fixas (topo e base do anel cruzando o canal)
bridge("bridge_top", (-2.4, 6.0, 0.02), (2.4, 6.0, 0.02), width=1.5, col="#B87A4B", arch=0.25)
bridge("bridge_bottom", (-2.4, -6.0, 0.02), (2.4, -6.0, 0.02), width=1.5, col="#B87A4B", arch=0.25)
# pontes levadicas (duas metades cada, pivo na margem)
for tag, yy in (("n", 2.3), ("s", -2.3)):
    for side_sign, hinge_x in ((-1, -2.2), (1, 2.2)):
        half = box("draw_%s_%s" % (tag, "l" if side_sign < 0 else "r"), ((hinge_x + 0.0) / 2 * 1.0 + (0 if side_sign < 0 else 0), yy, 0.0), (2.2, 1.4, 0.12), mat("draw_wood", "#C98A4B", 0.7), 0.03)
        half.location = (hinge_x / 2, yy, 0.0)
        apply_all(half)
        for k in range(5):
            pass
        set_origin(half, (hinge_x, yy, 0.0))
    # torres das pontes levadicas
    for x in (-2.5, 2.5):
        for dy in (-0.85, 0.85):
            join([cyl("tower_%s" % tag, (x, yy + dy, 0.6), 0.16, 1.2, mat("tower_stone", "#E8DCC4", 0.7), 12, bevel=0.02),
                  cone("tower_cap_%s" % tag, (x, yy + dy, 1.35), 0.22, 0.0, 0.35, mat("roof_#5A6CFF", "#5A6CFF", 0.5), 12)], "tower_%s_%d" % (tag, int(x * 10 + dy * 10)))

# ilhota do farol no canal
ground_disc("islet", (0, 0, -0.1), 1.3, 0.8, top="#9BE07A", side="#E8DCC4")
lighthouse("lighthouse", (0, 0, 0.0), 1.1)
for k in range(5):
    a = k * 1.25
    rock("islet_rock_%d" % k, (math.cos(a) * 1.4, math.sin(a) * 1.4, -0.35), 0.6)

# barquinhos no canal
sailboat("bob_boat_1", (0.5, -4.2, -0.38), 0.8, hull="#FF8A2B")
sailboat("bob_boat_2", (-0.6, 4.1, -0.38), 0.75, hull="#2F7BFF")

# docas do dirigivel
def dock(name, p, rot):
    x, y = p
    parts = [box(name + "_deck", (x, y, 0.05), (2.4, 1.6, 0.18), mat("plank_#B87A4B", "#B87A4B", 0.7), 0.04)]
    for dx in (-1.0, 1.0):
        for dy in (-0.65, 0.65):
            parts.append(cyl(name + "_post", (x + dx, y + dy, -0.3), 0.1, 1.0, mat("trunk_#8A5A35", "#8A5A35"), 10))
    parts.append(cyl(name + "_mast", (x, y + 0.5, 1.2), 0.08, 2.4, mat("iron", "#3A3550", 0.4, 0.6), 10))
    parts.append(torus(name + "_ring", (x, y + 0.5, 2.3), 0.25, 0.05, mat("brass", "#E5B54A", 0.3, 0.8)))
    o = join(parts, name)
    o.rotation_euler = (0, 0, rot)
    return o

da = [k for k in loop if "dock_a" in L.nodes[k]["tags"]][0]
db = dock_b
pa = L.nodes[da]["pos"]
pb = L.nodes[db]["pos"]
dock("dock_a", (pa[0], pa[1] + 2.0), 0)
dock("dock_b", (pb[0], pb[1] - 2.0), 0)
dirigible("bob_blimp", (pa[0] + 0.5, pa[1] + 2.4, 3.2), 1.0)

# casas coloridas ao redor
house_specs = [(-11.5, 3.5, "#FFF1DC", "#FF6B5A"), (-11.6, -1.0, "#E8F7FF", "#2F7BFF"), (-11.2, -4.6, "#FFF1DC", "#2DBE6C"),
               (11.4, -4.5, "#FFE7CC", "#8A4FFF"), (11.6, 0.4, "#FFF1DC", "#FF8A2B"), (-7.0, -7.9, "#E8F7FF", "#FF6B5A"),
               (6.8, 7.9, "#FFF1DC", "#2F7BFF"), (-3.6, 0.0, "#FFE7CC", "#E2338C"), (3.6, 0.6, "#FFF1DC", "#2DBE6C"),
               (-6.0, 0.0, "#E8F7FF", "#FFC83D"), (6.2, -0.6, "#FFE7CC", "#5A6CFF")]
for k, (x, y, w, r) in enumerate(house_specs):
    rot = 0 if abs(y) > 6 else (math.pi / 2 if x < 0 else -math.pi / 2)
    if abs(x) < 7 and abs(y) < 2:
        rot = 0
    house("house_%d" % k, (x, y, 0.0), 1.3 + (k % 3) * 0.15, 1.1, 1.0 + (k % 2) * 0.35, wall=w, roof=r, rot=rot)

# arvores, arbustos, flores
trees = [(-10.6, 6.2), (-8.0, 7.6), (10.6, 6.0), (11.8, 3.2), (-11.8, 0.9), (10.4, -7.2), (-10.4, -7.0), (-4.5, -3.8), (4.6, 4.1), (-4.8, 4.0), (4.9, -3.9), (-7.4, -0.9), (7.6, 0.9)]
for k, (x, y) in enumerate(trees):
    tree("sway_tree_%d" % k, (x, y, 0.0), "round" if k % 3 else "pine", 1.4, leaf=["#5DCB4A", "#3FA535", "#7FD35A"][k % 3], s=0.9 + (k % 3) * 0.12)
for k, (x, y) in enumerate([(-6.2, 3.6), (6.0, -3.5), (-2.9, -4.4), (3.0, 4.4), (-9.2, -3.9), (9.4, 3.9), (8.6, -7.6), (-8.6, 7.6)]):
    bush("bush_%d" % k, (x, y, 0.0), "#3FA535", 1.0, flowers=["#FF6B8A", "#FFE94A", "#FFFFFF"][k % 3])
# carga do porto
for k, (x, y) in enumerate([(3.4, -7.4), (3.9, -7.6), (-3.6, 7.6), (-4.1, 7.3), (8.2, 4.8), (-8.4, -4.9)]):
    crate("crate_%d" % k, (x, y, 0.0), 0.9, rot=k * 0.4)
for k, (x, y) in enumerate([(3.2, -8.2), (-3.4, 8.2), (8.8, 5.2), (-8.9, -5.4)]):
    barrel("barrel_%d" % k, (x, y, 0.0), 0.9, col=["#B87A4B", "#2F7BFF", "#FF6B5A", "#2DBE6C"][k])
for k, (x, y) in enumerate([(-2.8, 5.0), (2.8, 5.0), (-2.8, -5.0), (2.8, -5.0), (-10.2, -3.0), (10.2, 3.0), (-10.2, 3.0), (10.2, -3.0)]):
    lamp("lamp_%d" % k, (x, y, 0.0), 1.5)
for k, (x, y, c) in enumerate([(-12.5, 7.2, "#FF4A5A"), (12.5, -7.2, "#2F7BFF"), (12.6, 7.4, "#FFC83D"), (-12.6, -7.4, "#2DBE6C")]):
    flag_pole("sway_flag_%d" % k, (x, y, 0.0), 2.2, c)
# baloes de ar quente ao redor
for k, (x, y, z, a, b) in enumerate([(-15, 8, 4, "#FF4A5A", "#FFF6E5"), (15.5, -6, 5, "#2F7BFF", "#FFE94A"), (-14, -10, 2.5, "#2DBE6C", "#FFFFFF"), (13, 11, 6, "#E2338C", "#FFFFFF")]):
    balloon("bob_balloon_%d" % k, (x, y, z), 1.3, a, b)
# gaivotas
for k, (x, y, z) in enumerate([(-4, 10, 4.5), (5, -10, 5.0), (12, 2, 6.0), (-12, -2, 5.5)]):
    gull("drift_gull_%d" % k, (x, y, z), 1.6)
# cercas na beira
fence("fence_w", (-12.2, -6.0, 0.0), (-12.2, 6.0, 0.0))
fence("fence_e", (12.2, -6.0, 0.0), (12.2, 6.0, 0.0))


# ---------------------------------------------------------------- castelo-farol de nuvens (decorativo, atras do porto)
from lib_castle import themed_castle
themed_castle("castle_porto", "porto", (0.0, 15.8, 0.3), s=0.9)

merge_static()
uv_unwrap_all()
export_glb(os.path.join(ASSETS, "boards", BID, BID + ".glb"))
