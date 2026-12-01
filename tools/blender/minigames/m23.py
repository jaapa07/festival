"""m23 Duelo de Reflexo: campina ao entardecer com uma trilha de terra, duas marcas de duelo e a lanterna do sinal.
Saidas:
  assets/minigames/m23/m23.glb          cenario (marcas de duelo em Godot x = -4 e +4, z = 0)
  assets/minigames/m23/m23_lantern.glb  poste da lanterna (origem na base; dyn_bulb = miolo que acende)
  assets/minigames/m23/m23_wand.glb     varinha-flor do "saque" (origem na base do cabo, aponta para +Y Godot)
A lanterna fica em Godot (0, 0, -2.6).
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import *
from lib_props import *

OUT = os.path.join(ASSETS, "minigames", "m23")


def sunflower(name, loc, h=1.2):
    x, y, z = loc
    parts = [cyl(name + "_stem", (x, y, z + h / 2), 0.035, h, mat("stem_green", "#3FA535", 0.7), 8)]
    parts.append(sphere(name + "_leaf", (x + 0.12, y, z + h * 0.45), 1, (0.16, 0.05, 0.07), mat("stem_green", "#3FA535", 0.7), 10, 6, rot=(0, -0.5, 0)))
    for k in range(10):
        a = k * math.tau / 10
        parts.append(sphere(name + "_pt%d" % k, (x + math.cos(a) * 0.17, y - 0.03, z + h + math.sin(a) * 0.17), 1, (0.09, 0.03, 0.05), mat("petal_y", "#FFC83D", 0.5), 8, 6, rot=(0, -a, 0)))
    parts.append(cyl(name + "_center", (x, y - 0.05, z + h), 0.11, 0.06, mat("sf_center", "#7A4A2A", 0.8), 14, rot=(math.pi / 2, 0, 0)))
    return join(parts, name)


def build_scene():
    reset()
    ground_disc("meadow", (0, 2, 0), 18, 1.2, top="#7FD45E", side="#C9965A", verts=64)
    box("path", (0, 0, 0.03), (13.5, 2.0, 0.06), mat("dirt", "#E8C27A", 0.9), 0.05)
    for k in range(9):
        x = -6 + k * 1.5
        sphere("path_stone_%d" % k, (x, 1.15 * (1 if k % 2 else -1), 0.06), 0.18, (1.3, 1, 0.4), mat("stone", "#D8C3A5", 0.8), 10, 6)
    # marcas do duelo
    for sx, col in ((-1, "#2F7BFF"), (1, "#FF4A5A")):
        cyl("mark_%d" % sx, (sx * 4, 0, 0.07), 0.85, 0.06, mat("mark_" + col, col, 0.5), 40)
        cyl("mark_in_%d" % sx, (sx * 4, 0, 0.09), 0.7, 0.06, mat("mark_cream", "#FFF6E5", 0.5), 40)
        extrude_shape("mark_star_%d" % sx, star_points(5, 0.5, 0.22), 0.05, loc=(sx * 4, 0, 0.1), material=mat("mark_" + col, col, 0.5))
        # bandeirinha atras de cada duelista
        flag_pole("duel_flag_%d" % sx, (sx * 5.6, 1.6, 0.0), 2.2, col)
    # cerca ao fundo e arbustos floridos
    fence("fence_back", (-9, 7, 0.0), (9, 7, 0.0), "#FFF6E5", 0.6)
    for k, (x, y) in enumerate([(-8, 5), (-5.5, 6), (-2.5, 6.2), (2.2, 6.1), (5.5, 5.8), (8.2, 4.8), (-9.5, 1), (9.5, 1.5)]):
        bush("bush_%d" % k, (x, y, 0.0), ["#3FA535", "#5DCB4A"][k % 2], 1.3, ["#FF6BB5", "#FFFFFF", "#FFC83D", "#B07CFF"][k % 4])
    for k, (x, y, h) in enumerate([(-7, 6.5, 1.5), (-6.4, 6.6, 1.3), (6.8, 6.4, 1.6), (7.4, 6.2, 1.2), (-1.5, 7.4, 1.4), (1.2, 7.5, 1.5)]):
        sunflower("sunflower_%d" % k, (x, y, 0.0), h)
    # canteiros de flores pequenas na frente
    for k in range(14):
        x = -7.5 + k * 1.15
        y = -2.3 - (k % 2) * 0.5
        col = ["#FF6BB5", "#FFC83D", "#FFFFFF", "#B07CFF"][k % 4]
        cyl("fl_stem_%d" % k, (x, y, 0.15), 0.02, 0.3, mat("stem_green", "#3FA535", 0.7), 6)
        for j in range(5):
            a = j * math.tau / 5
            sphere("fl_p_%d_%d" % (k, j), (x + math.cos(a) * 0.07, y + math.sin(a) * 0.07, 0.32), 0.055, (1, 1, 0.5), mat("flower_" + col, col, 0.5), 8, 6)
        sphere("fl_c_%d" % k, (x, y, 0.33), 0.04, (1, 1, 0.6), mat("fl_center", "#FFE94A", 0.5), 8, 6)
    # varal de bandeirinhas entre dois mastros altos
    for sx in (-1, 1):
        cyl("bunting_pole_%d" % sx, (sx * 7.5, 3.5, 2.0), 0.08, 4.0, mat("pole_wood", "#A86B3C", 0.7), 10)
    pts = [(-7.5 + k * 0.75, 3.5, 3.9 - math.sin(k / 20 * math.pi) * 0.8) for k in range(21)]
    tube("bunting_rope", pts, 0.02, mat("rope", "#C9A87A", 0.8))
    for k in range(1, 20):
        col = ["#FF4A5A", "#FFC83D", "#2DBE6C", "#2F7BFF", "#FF6BB5"][k % 5]
        x, y, z = pts[k]
        extrude_shape("bunt_%d" % k, [(-0.22, 0), (0.22, 0), (0, -0.4)], 0.02, loc=(x, y, z), material=mat("bunt_" + col, col, 0.5), rot=(math.pi / 2, 0, 0))
    # colinas, moinho, arvores e sol poente
    for k, (x, y, r, col) in enumerate([(-18, 22, 10, "#5DCB4A"), (0, 28, 13, "#3FA535"), (18, 22, 10, "#5DCB4A")]):
        sphere("hill_%d" % k, (x, y, -3), r, (1.5, 1, 0.55), mat("hill_" + col, col, 0.8), 28, 12)
    windmill("mill", (-11, 16, 1.8), 2.0)
    for k, (x, y, kind) in enumerate([(-12, 8, "round"), (11, 9, "pine"), (13, 5, "round"), (-14, 3, "pine"), (9, 13, "round")]):
        tree("tree_%d" % k, (x, y, 0.0), kind, 2.4, leaf=["#2E8B57", "#3FA56B", "#5DCB4A"][k % 3], s=1.4)
    stall("stall_a", (-4.5, 9.5, 0.0), "#FF6BB5", 0.1)
    stall("stall_b", (4.8, 9.8, 0.0), "#2F7BFF", -0.1)
    sphere("sun", (4, 60, 5), 7.0, (1, 1, 1), mat("sun", "#FFD27A", 0.5, emit="#FF8A5A", emit_strength=1.8), 24, 16)
    for k, (x, y, z, s) in enumerate([(-20, 45, 10, 3), (16, 50, 12, 3.5), (-4, 55, 16, 4)]):
        cloud("cloud_%d" % k, (x, y, z), s, "#FFD0B8")
    merge_static()
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m23.glb"))


def build_lantern():
    reset()
    wood = mat("lt_wood", "#7A4A2A", 0.75)
    iron = mat("iron", "#3A3550", 0.4, 0.6)
    parts = []
    for k, (r, z) in enumerate([(0.55, 0.12), (0.42, 0.34)]):
        parts.append(cyl("base_%d" % k, (0, 0, z), r, 0.24, mat("lt_stone", "#B9B2A8", 0.85), 16, bevel=0.04))
    parts.append(cyl("pole", (0, 0, 2.1), 0.11, 3.6, wood, 12))
    for z in (1.0, 2.2, 3.4):
        parts.append(torus("pole_band", (0, 0, z), 0.12, 0.03, mat("brass", "#E5B54A", 0.3, 0.8)))
    parts.append(tube("arm", [(0, 0, 3.7), (0, -0.35, 3.95), (0, -0.85, 3.95), (0, -1.0, 3.75)], 0.04, iron))
    parts.append(sphere("pole_top", (0, 0, 3.95), 0.14, (1, 1, 1), mat("brass", "#E5B54A", 0.3, 0.8), 12, 8))
    # corpo da lanterna (papel com costelas)
    parts.append(tube("hang", [(0, -1.0, 3.75), (0, -1.0, 3.45)], 0.02, iron))
    parts.append(sphere("shade", (0, -1.0, 2.95), 0.5, (1, 1, 1.15), mat("lt_paper", "#FFE3B0", 0.6, alpha=0.55), 24, 14))
    for k in range(4):
        parts.append(torus("rib_%d" % k, (0, -1.0, 2.95), 0.5, 0.02, iron, rot=(math.pi / 2, 0, k * math.pi / 4), scale=(1, 1, 1.15)))
    parts.append(cyl("cap_top", (0, -1.0, 3.5), 0.26, 0.12, mat("lt_red", "#FF4A5A", 0.5), 16))
    parts.append(cyl("cap_bot", (0, -1.0, 2.38), 0.22, 0.1, mat("lt_red", "#FF4A5A", 0.5), 16))
    parts.append(tube("tassel", [(0, -1.0, 2.33), (0, -1.0, 2.0)], 0.03, mat("lt_red", "#FF4A5A", 0.5)))
    join(parts, "lantern_post")
    sphere("dyn_bulb", (0, -1.0, 2.95), 0.3, (1, 1, 1.1), mat("lt_bulb", "#FFE94A", 0.3, emit="#FFC83D", emit_strength=1.0), 18, 12)
    merge_static()
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m23_lantern.glb"))


def build_wand():
    reset()
    parts = [cyl("handle", (0, 0, 0.25), 0.035, 0.5, mat("wd_wood", "#A86B3C", 0.6), 10),
             torus("ring_a", (0, 0, 0.05), 0.04, 0.012, mat("brass", "#E5B54A", 0.3, 0.8)),
             torus("ring_b", (0, 0, 0.45), 0.04, 0.012, mat("brass", "#E5B54A", 0.3, 0.8))]
    pet = mat("wd_petal", "#FF6BB5", 0.4)
    for k in range(6):
        a = k * math.tau / 6
        parts.append(sphere("petal_%d" % k, (math.cos(a) * 0.1, 0, 0.6 + math.sin(a) * 0.1), 1, (0.075, 0.025, 0.05), pet, 10, 6, rot=(0, -a, 0)))
    parts.append(sphere("center", (0, -0.01, 0.6), 0.055, (1, 0.6, 1), mat("wd_center", "#FFE94A", 0.4, emit="#FFE94A", emit_strength=0.8), 10, 8))
    parts.append(sphere("leaf", (0.06, 0, 0.5), 1, (0.08, 0.02, 0.035), mat("stem_green", "#3FA535", 0.7), 8, 6, rot=(0, 0.6, 0)))
    join(parts, "wand")
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m23_wand.glb"))


build_scene()
build_lantern()
build_wand()
