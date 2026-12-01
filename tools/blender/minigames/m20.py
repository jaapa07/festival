"""m20 Cacador de Cometas: ilha flutuante noturna com mosaico de estrela e um observatorio ao fundo.
Saidas:
  assets/minigames/m20/m20.glb        cenario (ilha jogavel raio 8 centrada na origem, observatorio em Godot z=-13.5)
  assets/minigames/m20/m20_comet.glb  cometa (nucleo na origem, cauda para cima)
  assets/minigames/m20/m20_star.glb   estrelinha coletavel (centro na origem, de pe)
Varanda do cacador em Godot (0, 1.75, -10.6).
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import *
from lib_props import *

OUT = os.path.join(ASSETS, "minigames", "m20")


def center_origin(o):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
    o.location = (0, 0, 0)


def build_scene():
    reset()
    # ---------------- ilha principal
    ground_disc("island", (0, 0, 0), 9.2, 1.2, top="#4FB878", side="#8A6A9A", verts=64)
    cone("island_under", (0, 0, -4.6), 9.0, 1.2, 7.0, mat("under_rock", "#6A4A7A", 0.85), 32)
    cone("island_under2", (0, 0, -9.0), 2.2, 0.0, 3.0, mat("under_rock2", "#5A3A6A", 0.85), 16)
    crys = mat("crystal_hang", "#7DF9FF", 0.2, emit="#7DF9FF", emit_strength=1.6)
    for k, (x, y, s) in enumerate([(5, 2, 1.0), (-4, 4, 1.3), (2, -6, 0.9), (-6, -3, 1.1), (6.5, -4, 0.8), (-1, 7, 1.0), (0, -2, 1.4)]):
        cone("hang_crystal_%d" % k, (x, y, -1.8 - s * 0.9), 0.35 * s, 0.0, 1.8 * s, crys, 6, rot=(math.pi, 0, 0))
    # mosaico de estrela no chao
    extrude_shape("floor_star_navy", star_points(8, 6.8, 3.2), 0.05, loc=(0, 0, 0.06), material=mat("mosaic_navy", "#2F3A7A", 0.5), bevel=0.02)
    extrude_shape("floor_star_gold", star_points(8, 3.0, 1.5), 0.05, loc=(0, 0, 0.1), material=mat("mosaic_gold", "#FFC83D", 0.35, 0.3), bevel=0.02)
    cyl("floor_center", (0, 0, 0.14), 0.9, 0.05, mat("mosaic_white", "#FFF6E5", 0.4), 32)
    # pedras de meio-fio na borda
    for k in range(32):
        a = k * math.tau / 32
        sphere("curb_%d" % k, (math.cos(a) * 8.75, math.sin(a) * 8.75, 0.12), 0.3, (1.2, 0.9, 0.6), mat("curb", "#E8E0F5", 0.7), 10, 6, rot=(0, 0, a))
    # postes de luz e arbustos na borda
    for k in range(8):
        a = k * math.tau / 8 + math.pi / 8
        if abs(math.sin(a) - 1.0) < 0.3:
            continue
        lamp("lamp_%d" % k, (math.cos(a) * 9.0, math.sin(a) * 9.0, 0.06), 1.9, "#FFE9A0")
        bush("bush_%d" % k, (math.cos(a + 0.2) * 9.0, math.sin(a + 0.2) * 9.0, 0.06), "#3FA56B", 1.0, ["#FF6BB5", "#FFC83D", "#9DF3FF"][k % 3])
    # ---------------- ponte de terra e saliencia do observatorio
    box("land_bridge", (0, 10.2, -0.45), (3.2, 3.0, 1.0), mat("soil_#8A6A9A", "#8A6A9A", 0.8), 0.15)
    box("land_bridge_top", (0, 10.2, 0.04), (3.3, 3.0, 0.12), mat("grass_#4FB878", "#4FB878", 0.75), 0.05)
    ground_disc("ledge", (0, 13.5, 0), 4.4, 1.2, top="#4FB878", side="#8A6A9A", verts=48)
    cone("ledge_under", (0, 13.5, -3.0), 4.2, 0.5, 4.4, mat("under_rock", "#6A4A7A", 0.85), 24)
    # observatorio
    wall = mat("obs_wall", "#FFF6E5", 0.6)
    trim = mat("obs_trim", "#2F7BFF", 0.5)
    cyl("obs_body", (0, 13.8, 1.8), 2.6, 3.6, wall, 40, bevel=0.05)
    for z in (0.25, 3.45):
        torus("obs_band_%d" % int(z * 10), (0, 13.8, z), 2.62, 0.12, trim)
    sphere("obs_dome", (0, 13.8, 3.6), 2.55, (1, 1, 0.92), mat("obs_dome", "#7C6CFF", 0.35, 0.2), 32, 16)
    box("obs_slit", (0, 11.6, 4.6), (0.7, 1.2, 2.2), mat("obs_slit", "#1B1F4A", 0.5), 0.1, rot=(0.5, 0, 0))
    cyl("obs_scope", (0, 11.2, 5.2), 0.35, 2.6, mat("brass", "#E5B54A", 0.3, 0.8), 16, rot=(-1.0, 0, 0))
    cyl("obs_scope_lens", (0, 10.1, 5.9), 0.42, 0.25, mat("lens", "#9DF3FF", 0.1, emit="#9DF3FF", emit_strength=1.5), 16, rot=(-1.0, 0, 0))
    for k in range(5):
        a = math.pi * 0.15 + k * math.pi * 0.17 + math.pi
        box("obs_window_%d" % k, (math.cos(a) * 2.62, 13.8 + math.sin(a) * 2.62, 2.2), (0.45, 0.1, 0.7), mat("obs_win", "#FFE9A0", 0.2, emit="#FFD27A", emit_strength=2.0), 0.08, rot=(0, 0, a + math.pi / 2))
    # varanda do cacador
    box("balcony", (0, 10.7, 1.6), (3.8, 1.8, 0.25), mat("balcony", "#B87A4B", 0.7), 0.06)
    for sx in (-1, 1):
        box("balcony_leg_%d" % sx, (sx * 1.6, 10.3, 0.75), (0.25, 0.25, 1.5), mat("balcony", "#B87A4B", 0.7), 0.05)
    for k in range(9):
        x = -1.8 + k * 0.45
        cyl("rail_post_%d" % k, (x, 9.85, 2.05), 0.04, 0.7, mat("rail", "#FFF6E5", 0.5), 8)
    box("rail_top", (0, 9.85, 2.42), (3.8, 0.1, 0.08), mat("rail", "#FFF6E5", 0.5), 0.03)
    # escada da varanda
    for k in range(5):
        box("stair_%d" % k, (2.4, 10.2 + k * 0.0, 0.16 + k * 0.3), (0.9, 0.5, 0.12), mat("balcony", "#B87A4B", 0.7), 0.03)
    # canhao de cometas (luneta de latao)
    brass = mat("brass", "#E5B54A", 0.3, 0.8)
    cyl("cannon_base", (1.3, 10.8, 1.95), 0.45, 0.4, mat("iron", "#3A3550", 0.4, 0.6), 16)
    cyl("cannon_tube", (1.3, 10.5, 2.75), 0.32, 1.6, brass, 16, rot=(-0.55, 0, 0))
    torus("cannon_ring_a", (1.3, 10.3, 3.1), 0.36, 0.06, mat("cannon_red", "#FF4A5A", 0.4), rot=(-0.55, 0, 0))
    torus("cannon_ring_b", (1.3, 10.75, 2.4), 0.36, 0.06, mat("cannon_red", "#FF4A5A", 0.4), rot=(-0.55, 0, 0))
    cyl("cannon_mouth", (1.3, 10.05, 3.45), 0.36, 0.2, mat("cannon_glow", "#FFB23F", 0.2, emit="#FF8A2B", emit_strength=2.5), 16, rot=(-0.55, 0, 0))
    # pilha de cometas de reserva
    for k, (x, y) in enumerate([(-1.2, 10.9), (-0.8, 11.2), (-1.5, 11.3)]):
        sphere("ammo_%d" % k, (x, y, 1.98), 0.22, (1, 1, 1), mat("comet_rock", "#6A5A7A", 0.9), 8, 6)
    # ---------------- ilhotas ao redor
    isl = [(-15, 3, -1.5, 2.8, "pine"), (15, 5, -1.0, 3.0, "round"), (-12, -11, -2.0, 2.4, "round"), (13, -10, -2.5, 2.6, "pine"), (-17, 14, 0.5, 2.2, "round"), (16, 16, 1.0, 2.4, "pine")]
    for k, (x, y, z, r, kind) in enumerate(isl):
        ground_disc("islet_%d" % k, (x, y, z), r, 0.8, top="#4FB878", side="#8A6A9A", verts=32)
        cone("islet_under_%d" % k, (x, y, z - 2.0), r * 0.95, 0.2, 2.6, mat("under_rock", "#6A4A7A", 0.85), 16)
        tree("islet_tree_%d" % k, (x - 0.4, y + 0.3, z), kind, 2.4, leaf=["#2E8B57", "#3FA56B", "#5DCB4A"][k % 3], s=1.2)
        lamp("islet_lamp_%d" % k, (x + 0.8, y - 0.5, z), 1.4, "#9DF3FF")
    for k, (x, y, z, s) in enumerate([(-10, -16, -4, 2.5), (11, -18, -5, 3.0), (-20, 0, -5, 3.0), (20, 2, -4.5, 2.6), (0, -20, -6, 3.5)]):
        cloud("cloud_%d" % k, (x, y, z), s, "#C9C2FF")
    # ---------------- ceu: lua crescente, planeta com anel, estrelas fixas
    moon_pts = []
    for k in range(25):
        a = -math.pi / 2 + k * math.pi / 24
        moon_pts.append((math.cos(a) * 4.0, math.sin(a) * 4.0))
    for k in range(25):
        a = math.pi / 2 - k * math.pi / 24
        moon_pts.append((math.cos(a) * 2.2 + 0.2, math.sin(a) * 3.6))
    extrude_shape("moon", moon_pts, 0.8, loc=(-18, 45, 20), material=mat("moon", "#FFF6C9", 0.5, emit="#FFF2B0", emit_strength=1.4), rot=(math.pi / 2, 0, 0.3))
    sphere("planet", (22, 50, 16), 3.0, (1, 1, 1), mat("planet", "#FF8A6B", 0.6), 24, 16)
    torus("planet_ring", (22, 50, 16), 4.6, 0.25, mat("planet_ring", "#FFD27A", 0.5), rot=(1.2, 0.3, 0), scale=(1, 1, 0.3))
    sky_stars = [(-30, 40, 25), (-22, 55, 30), (-8, 60, 28), (5, 52, 34), (12, 62, 26), (30, 44, 30), (36, 30, 22), (-36, 28, 20),
                 (-14, 70, 18), (18, 72, 20), (0, 75, 32), (-28, 62, 14), (28, 64, 12), (8, 45, 38), (-4, 42, 30), (40, 50, 18)]
    for k, (x, y, z) in enumerate(sky_stars):
        s = 0.35 + (k % 3) * 0.15
        extrude_shape("skystar_%d" % k, star_points(4, s * 2, s * 0.6), 0.1, loc=(x, y, z), material=mat("skystar", "#FFFFFF", 0.3, emit="#FFF6C9", emit_strength=3.0), rot=(math.pi / 2, 0, 0))
    merge_static()
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m20.glb"))


def build_comet():
    reset()
    rock_m = mat("comet_rock", "#6A5A7A", 0.9)
    core = sphere("core", (0, 0, 0), 0.55, (1, 1, 1), rock_m, 10, 7)
    for p in core.data.polygons:
        p.use_smooth = False
    parts = [core]
    hot = mat("comet_hot", "#FFB23F", 0.3, emit="#FF8A2B", emit_strength=3.0)
    for k, (x, y, z) in enumerate([(0.45, 0.2, 0.1), (-0.3, 0.4, -0.2), (0.1, -0.5, 0.15), (-0.4, -0.25, 0.25), (0.2, 0.1, -0.5)]):
        parts.append(sphere("crack_%d" % k, (x, y, z), 0.13, (1, 1, 0.5), hot, 8, 6))
    parts.append(cone("tail_outer", (0, 0, 1.25), 0.62, 0.05, 2.2, mat("comet_tail", "#FF6B3A", 0.3, emit="#FF6B3A", emit_strength=2.5), 16))
    parts.append(cone("tail_inner", (0, 0, 1.0), 0.42, 0.04, 1.6, mat("comet_tail_in", "#FFE94A", 0.3, emit="#FFE94A", emit_strength=3.5), 12))
    for k in range(3):
        a = k * math.tau / 3
        parts.append(torus("swirl_%d" % k, (math.cos(a) * 0.15, math.sin(a) * 0.15, 0.7 + k * 0.45), 0.5 - k * 0.12, 0.04, mat("comet_tail_in", "#FFE94A", 0.3, emit="#FFE94A", emit_strength=3.5), rot=(0.3, 0.2 * k, 0)))
    c = join(parts, "comet")
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m20_comet.glb"))


def build_star():
    reset()
    st = extrude_shape("star_body", star_points(5, 0.45, 0.2), 0.16, loc=(0, 0, 0), material=mat("star_gold", "#FFD84A", 0.3, 0.2, emit="#FFC83D", emit_strength=0.9), bevel=0.04, rot=(math.pi / 2, 0, 0))
    center_origin(st)
    inner = extrude_shape("star_inner", star_points(5, 0.22, 0.1), 0.2, loc=(0, 0, 0), material=mat("star_white", "#FFF6E5", 0.3, emit="#FFF6E5", emit_strength=1.2), rot=(math.pi / 2, 0, 0))
    center_origin(inner)
    join([st, inner], "star")
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m20_star.glb"))


build_scene()
build_comet()
build_star()
