"""m21 Esconde-Esconde no Bau: enseada pirata ao entardecer com 6 baus em arco.
Saidas:
  assets/minigames/m21/m21.glb        cenario (praia, penhasco com caverna, naufragio, tochas, tesouros)
  assets/minigames/m21/m21_chest.glb  bau: corpo estatico + dyn_lid (pivo na dobradica de tras, Godot (0, 0.7, -0.475))
Baus em Godot x = -6.25..6.25 (passo 2.5), z = -2.4 + 0.05 x^2. Cacador em (0, 0, 3.6).
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import *
from lib_props import *
from board_common import set_origin

OUT = os.path.join(ASSETS, "minigames", "m21")
XS = [-6.25, -3.75, -1.25, 1.25, 3.75, 6.25]


def chest_y(x):
    return 2.4 - 0.05 * x * x


def torch(name, loc, h=1.8):
    x, y, z = loc
    wood = mat("torch_wood", "#7A4A2A", 0.8)
    parts = [cyl(name + "_pole", (x, y, z + h / 2), 0.07, h, wood, 8),
             cone(name + "_cup", (x, y, z + h + 0.08), 0.12, 0.2, 0.2, mat("iron", "#3A3550", 0.4, 0.6), 10),
             cone(name + "_flame", (x, y, z + h + 0.38), 0.17, 0.0, 0.45, mat("flame", "#FFB23F", 0.2, emit="#FF8A2B", emit_strength=4.0), 10),
             cone(name + "_flame2", (x, y, z + h + 0.32), 0.1, 0.0, 0.3, mat("flame_in", "#FFE94A", 0.2, emit="#FFE94A", emit_strength=5.0), 8)]
    for k in range(3):
        parts.append(torus(name + "_wrap%d" % k, (x, y, z + h - 0.3 - k * 0.12), 0.08, 0.02, mat("rope", "#C9A87A", 0.8)))
    return join(parts, name)


def coin_pile(name, loc, s=1.0):
    x, y, z = loc
    gold = mat("gold_coin", "#FFC83D", 0.3, 0.7)
    parts = [sphere(name + "_heap", (x, y, z), 0.6 * s, (1.2, 1.0, 0.45), gold, 18, 10)]
    for k, (dx, dy, dz, r) in enumerate([(0.5, 0.2, 0.06, 0.0), (-0.45, -0.3, 0.05, 0.6), (0.1, -0.55, 0.04, 1.2), (-0.2, 0.45, 0.2, 0.3), (0.25, 0.0, 0.3, 0.9)]):
        parts.append(cyl(name + "_c%d" % k, (x + dx * s, y + dy * s, z + dz * s), 0.13 * s, 0.03 * s, gold, 14, rot=(r, 0.3, 0)))
    parts.append(sphere(name + "_gem", (x + 0.1 * s, y - 0.1 * s, z + 0.3 * s), 0.1 * s, (1, 1, 1), mat("gem_red", "#FF4A5A", 0.1, emit="#FF4A5A", emit_strength=0.8), 8, 6))
    return join(parts, name)


def build_scene():
    reset()
    # ---------------- areia, mar e penhasco
    ground_poly("beach", rounded_rect_pts(0, 3, 34, 22, 5), 0.0, 1.0, top="#E6C27F", side="#C9A46A")
    water_plane("sea", rounded_rect_pts(0, 6, 90, 70, 10), -0.5, "#3FC8E8")
    # faixa de espuma ao redor da praia
    for k in range(18):
        a = k * math.tau / 18
        sphere("foam_%d" % k, (math.cos(a) * 17.2, 3 + math.sin(a) * 11.2, -0.42), 1.2, (1.6, 0.6, 0.12), mat("foam", "#FFFFFF", 0.6), 12, 6, rot=(0, 0, a))
    rockm = [mat("cliff_a", "#B9A58A", 0.85), mat("cliff_b", "#9C8870", 0.85), mat("cliff_c", "#CDBB9C", 0.85)]
    cliff = [(-13, 11, 9, 4, 6), (-6.5, 12.5, 6, 4, 8), (6.5, 12.5, 6, 4, 8), (13, 11, 9, 4, 6), (-16, 5, 4, 8, 4.5), (16, 5, 4, 8, 4.5)]
    for k, (x, y, w, d, h) in enumerate(cliff):
        for j in range(3):
            box("cliff_%d_%d" % (k, j), (x + (j - 1) * 0.4, y + j * 0.3, h * (j + 0.5) / 3), (w - j * 0.8, d - j * 0.5, h / 3 + 0.1), rockm[(k + j) % 3], 0.35)
    # arco da caverna no centro
    for sx in (-1, 1):
        box("cave_pillar_%d" % sx, (sx * 2.6, 12.8, 3.0), (2.0, 3.0, 6.0), rockm[1], 0.4)
    box("cave_top", (0, 12.8, 6.6), (7.4, 3.2, 1.6), rockm[0], 0.5)
    box("cave_dark", (0, 13.9, 2.8), (3.4, 0.4, 5.6), mat("cave_dark", "#2A1F2A", 0.9), 0.1)
    for k, (x, z) in enumerate([(-0.8, 0.4), (0.7, 0.3), (0.0, 0.5)]):
        coin_pile("cave_gold_%d" % k, (x, 12.9, z), 0.8)
    # placa do jogo
    for sx in (-1, 1):
        cyl("sign_post_%d" % sx, (sx * 1.6, 10.6, 1.2), 0.1, 2.4, mat("torch_wood", "#7A4A2A", 0.8), 8)
    box("sign_board", (0, 10.55, 2.2), (4.2, 0.15, 0.9), mat("sign", "#D9A066", 0.7), 0.08)
    text_mesh("sign_txt", "ESCONDE-ESCONDE", (0, 10.45, 2.2), 0.42, 0.04, mat("sign_txt", "#5A3A22", 0.5), rot=(math.pi / 2, 0, 0))
    # ---------------- naufragio a esquerda
    hull = mat("hull", "#A86B3C", 0.7)
    sphere("wreck_hull", (-11, 7.5, 0.5), 1.0, (3.2, 1.4, 1.2), hull, 24, 12, rot=(0.2, -0.35, 0.5))
    for k in range(5):
        torus("wreck_rib_%d" % k, (-12.6 + k * 0.8, 7.0 + k * 0.25, 0.7), 1.25, 0.08, mat("hull_dark", "#7A4A2A", 0.7), rot=(0, math.pi / 2, 0.3), scale=(1, 1, 1))
    cyl("wreck_mast", (-10.4, 7.8, 2.6), 0.14, 4.2, mat("torch_wood", "#7A4A2A", 0.8), 10, rot=(0.25, -0.15, 0))
    extrude_shape("wreck_sail", [(0, 0), (1.6, -0.4), (1.3, -1.8), (0.2, -1.6), (0.5, -0.9)], 0.03, loc=(-10.2, 7.7, 4.2), material=mat("sail_torn", "#FFF1DC", 0.7), rot=(math.pi / 2, 0, -0.3))
    flag_pole("wreck_flag", (-10.8, 7.9, 4.4), 1.0, "#2A2440")
    # ---------------- palmeiras, tochas e tesouros
    for k, (x, y, s) in enumerate([(-14, 1, 1.4), (-12.5, -3, 1.2), (13.5, 0, 1.4), (12, -4, 1.1), (10, 8, 1.3), (-8, 9.5, 1.0)]):
        tree("palm_%d" % k, (x, y, 0.0), "palm", 2.6, leaf=["#3FA535", "#5DCB4A"][k % 2], s=s)
    for k, x in enumerate([-7.8, -5.0, -2.5, 2.5, 5.0, 7.8]):
        torch("torch_%d" % k, (x, chest_y(x * 0.95) + 1.6, 0.0), 1.7)
    for k, (x, y, s) in enumerate([(-9, 3.5, 1.0), (9, 3.0, 1.1), (4.5, 6.5, 0.8)]):
        coin_pile("pile_%d" % k, (x, y, 0.05), s)
    barrel("barrel_a", (8.6, 6.0, 0.0), 1.4, "#B87A4B")
    barrel("barrel_b", (9.4, 5.4, 0.0), 1.2, "#8A5A35")
    crate("crate_a", (-8.6, 6.5, 0.0), 1.6, 0.4)
    crate("crate_b", (-9.4, 5.6, 0.0), 1.2, -0.3)
    for k, (x, y) in enumerate([(-6, -3.5), (5.5, -4.2), (-2.5, -5.5), (8, -1.5), (-10, -1), (2, -6.4)]):
        extrude_shape("starfish_%d" % k, star_points(5, 0.3, 0.12), 0.06, loc=(x, y, 0.02), material=mat("starfish", ["#FF8A2B", "#FF6B8A"][k % 2], 0.6), bevel=0.02)
        cone("shell_%d" % k, (x + 0.6, y + 0.3, 0.12), 0.14, 0.0, 0.25, mat("shell", "#FFE3D0", 0.5), 10, rot=(1.2, 0, k))
    torus("rope_coil_a", (7, -3, 0.08), 0.35, 0.07, mat("rope", "#C9A87A", 0.8))
    torus("rope_coil_b", (7, -3, 0.2), 0.28, 0.07, mat("rope", "#C9A87A", 0.8))
    # ---------------- pedestais dos baus e tapete do cacador
    for k, x in enumerate(XS):
        y = chest_y(x)
        cyl("pad_%d" % k, (x, y, 0.05), 1.0, 0.12, mat("pad", "#C98A4B", 0.7), 32, bevel=0.03)
        torus("pad_ring_%d" % k, (x, y, 0.11), 0.95, 0.04, mat("gold_coin", "#FFC83D", 0.3, 0.7))
    cyl("hunter_rug", (0, -3.6, 0.04), 1.1, 0.06, mat("rug", "#8A4FFF", 0.6), 32)
    extrude_shape("hunter_rug_star", star_points(5, 0.8, 0.35), 0.04, loc=(0, -3.6, 0.06), material=mat("gold_coin", "#FFC83D", 0.3, 0.7))
    # sol poente e nuvens
    sphere("sun", (8, 70, 6), 7.0, (1, 1, 1), mat("sun", "#FFD27A", 0.5, emit="#FF9A5A", emit_strength=1.6), 24, 16)
    for k, (x, y, z, s) in enumerate([(-25, 50, 12, 3.0), (22, 55, 14, 3.5), (-5, 65, 18, 4.0)]):
        cloud("cloud_%d" % k, (x, y, z), s, "#FFD8C0")
    sailboat("boat_far", (20, 30, -0.45), 2.0, "#FF4A5A", "#FFF6E5")
    merge_static()
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m21.glb"))


def build_chest():
    reset()
    wood = mat("chest_wood", "#B8743E", 0.7)
    wood_d = mat("chest_wood_d", "#8A5230", 0.7)
    gold = mat("chest_gold", "#FFC83D", 0.3, 0.7)
    dark = mat("chest_inside", "#3A2418", 0.9)
    W, D, H = 1.3, 0.95, 0.7
    parts = [box("body", (0, 0, H / 2), (W, D, H), wood, 0.06),
             box("trim", (0, 0, 0.06), (W + 0.06, D + 0.06, 0.12), wood_d, 0.03),
             box("inside", (0, 0, H - 0.02), (W - 0.14, D - 0.14, 0.06), dark, 0.0)]
    for x in (-0.45, 0.45):
        parts.append(box("band_%d" % int(x * 10), (x, 0, H / 2), (0.1, D + 0.04, H + 0.02), gold, 0.02))
    parts.append(box("lockplate", (0, -D / 2 - 0.03, H - 0.12), (0.26, 0.05, 0.3), gold, 0.03))
    parts.append(box("keyhole", (0, -D / 2 - 0.06, H - 0.15), (0.05, 0.02, 0.1), mat("keyhole", "#2A1F2A", 0.5), 0.01))
    for k, (x, y) in enumerate([(-0.3, 0.1), (0.2, -0.15), (0.35, 0.2), (-0.1, -0.2)]):
        parts.append(cyl("in_coin_%d" % k, (x, y, H + 0.0), 0.11, 0.03, gold, 12, rot=(0.2 * k, 0.1, 0)))
    join(parts, "chest_body")
    # tampa abaulada com pivo na dobradica de tras
    lid = [box("lid_base", (0, 0, H + 0.09), (W + 0.02, D + 0.02, 0.18), wood, 0.05),
           cyl("lid_round", (0, 0, H + 0.17), D / 2, W, wood, 24, rot=(0, math.pi / 2, 0), scale=(1, 1, 1)),
           box("lid_flap", (0, -D / 2 - 0.04, H + 0.08), (0.2, 0.05, 0.2), gold, 0.02)]
    lid[1].scale = (1, 1, 0.42)
    apply_tf(lid[1])
    for x in (-0.45, 0.45):
        c = cyl("lid_band", (x, 0, H + 0.17), D / 2 + 0.02, 0.1, gold, 24, rot=(0, math.pi / 2, 0))
        c.scale = (1, 1, 0.44)
        apply_tf(c)
        lid.append(c)
    lid.append(sphere("lid_gem", (0, -D / 2 - 0.07, H + 0.1), 0.06, (1, 1, 1), mat("gem_red", "#FF4A5A", 0.1, emit="#FF4A5A", emit_strength=0.8), 8, 6))
    l = join(lid, "dyn_lid")
    set_origin(l, (0, D / 2, H))
    merge_static()
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m21_chest.glb"))


build_scene()
build_chest()
