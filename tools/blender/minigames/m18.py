"""m18 Pinturas Rivais: atelie ao ar livre com um piso de 14 x 10 ladrilhos para pintar.
Saidas:
  assets/minigames/m18/m18.glb         cenario + ladrilhos dyn_tile_<linha>_<coluna> (origem no centro do ladrilho)
  assets/minigames/m18/m18_bucket.glb  balde de tinta magico (bonus)
Ladrilho (Godot): centro x = -7.8 + c*1.2 (c 0..13), z = -5.4 + r*1.2 (r 0..9); topo em y = 0.1.
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
from lib import *
from lib_props import *
from board_common import set_origin
from duo_common import *

OUT = os.path.join(ASSETS, "minigames", "m18")
COLS, ROWS, TS = 14, 10, 1.2


def paint_can(name, x, y, t, s=1.0, tilt=0.0):
    col = TEAM[t]
    parts = [cyl(name + "_body", (x, y, 0.6 * s), 0.6 * s, 1.2 * s, mat("can_metal", "#D8DEEA", 0.35, 0.5), 28, bevel=0.03),
             cyl(name + "_label", (x, y, 0.55 * s), 0.615 * s, 0.6 * s, mat("team_" + col, col, 0.45), 28),
             torus(name + "_rim", (x, y, 1.2 * s), 0.58 * s, 0.05 * s, mat("can_metal", "#D8DEEA", 0.35, 0.5)),
             cyl(name + "_paint", (x, y, 1.17 * s), 0.55 * s, 0.04, mat("team_" + col, col, 0.45), 28)]
    # escorrido de tinta pela lateral
    for k, a in enumerate((0.4, 1.9, 3.6)):
        parts.append(tube(name + "_drip%d" % k, [(x + math.cos(a) * 0.61 * s, y + math.sin(a) * 0.61 * s, 1.2 * s),
                                                (x + math.cos(a) * 0.63 * s, y + math.sin(a) * 0.63 * s, (0.95 - k * 0.12) * s)], 0.06 * s, mat("team_" + col, col, 0.45)))
    parts.append(tube(name + "_handle", [(x - 0.6 * s, y, 1.1 * s), (x - 0.4 * s, y, 1.55 * s), (x, y, 1.7 * s), (x + 0.4 * s, y, 1.55 * s), (x + 0.6 * s, y, 1.1 * s)], 0.03 * s, mat("iron", "#3A3550", 0.4, 0.6)))
    o = join(parts, name)
    o.rotation_euler = (0, tilt, 0)
    return o


def brush(name, x, y, z, rot, col):
    parts = [cyl(name + "_handle", (0, 0, 0.9), 0.07, 1.6, mat("brush_wood", "#C98A4B", 0.6), 10),
             cyl(name + "_ferrule", (0, 0, 0.05), 0.11, 0.25, mat("can_metal", "#D8DEEA", 0.35, 0.5), 12),
             cone(name + "_bristle", (0, 0, -0.25), 0.12, 0.03, 0.4, mat("paint_" + col, col, 0.5), 12)]
    o = join(parts, name)
    o.location = (x, y, z)
    o.rotation_euler = rot
    return o


def easel(name, x, y, rot, canvas_cols):
    wood = mat("easel_wood", "#B87A4B", 0.6)
    parts = [cyl(name + "_l", (-0.4, 0, 0.9), 0.04, 1.9, wood, 8, rot=(0.12, 0.2, 0)),
             cyl(name + "_r", (0.4, 0, 0.9), 0.04, 1.9, wood, 8, rot=(0.12, -0.2, 0)),
             cyl(name + "_b", (0, 0.45, 0.85), 0.04, 1.8, wood, 8, rot=(-0.4, 0, 0)),
             box(name + "_shelf", (0, -0.12, 0.62), (1.0, 0.12, 0.05), wood, 0.02),
             box(name + "_canvas", (0, -0.15, 1.2), (1.0, 0.06, 0.8), mat("canvas", "#FFF6E5", 0.7), 0.03)]
    for k, c in enumerate(canvas_cols):
        parts.append(sphere(name + "_blob%d" % k, (-0.25 + k * 0.25, -0.19, 1.1 + (k % 2) * 0.2), 0.14, (1, 0.2, 0.8), mat("paint_" + c, c, 0.5), 12, 8))
    o = join(parts, name)
    o.location = (x, y, 0)
    o.rotation_euler = (0, 0, rot)
    return o


def splat(name, x, y, r, col):
    pts = []
    for k in range(14):
        a = k * math.tau / 14
        rr = r * (1.0 if k % 2 == 0 else 0.72) * (1.1 if k % 5 == 0 else 1.0)
        pts.append((math.cos(a) * rr, math.sin(a) * rr))
    return extrude_shape(name, pts, 0.02, loc=(x, y, 0.26), material=mat("paint_" + col, col, 0.5))


def scene():
    reset()
    # base em forma de paleta de pintor
    pal = []
    for k in range(40):
        a = k * math.tau / 40
        rx, ry = 12.2, 8.8
        x, y = math.cos(a) * rx, math.sin(a) * ry
        pal.append((x, y))
    ground_poly("palette", pal, 0.2, 1.0, top="#E8C27A", side="#B87A4B")
    # furo do dedao da paleta (decorativo, no canto de tras) e bolhas de tinta da paleta
    cyl("palette_hole", (-9.4, 6.0, 0.24), 0.9, 0.08, mat("grass_#5DCB4A", "#5DCB4A", 0.75), 24)
    for k, (x, y, c) in enumerate(((9.6, 5.2, "#FFC83D"), (10.6, 2.0, "#2DBE6C"), (10.4, -1.6, "#8A4FFF"), (9.2, -5.0, "#FF8A2B"), (-10.5, -2.6, "#FFB3D1"), (-9.6, -5.6, "#7DF9FF"))):
        sphere("palette_blob_%d" % k, (x, y, 0.26), 0.55, (1, 1, 0.3), mat("paint_" + c, c, 0.4), 18, 10)
    # moldura do piso de jogo
    w, h = COLS * TS, ROWS * TS
    for t, sx in ((0, -1), (1, 1)):
        box("frame_side_%d" % t, (sx * (w / 2 + 0.2), 0, 0.5), (0.35, h + 0.7, 0.3), tmat(t), 0.08)
    for sy in (-1, 1):
        box("frame_end_%d" % sy, (0, sy * (h / 2 + 0.2), 0.5), (w + 0.75, 0.35, 0.3), mat("frame_gold", GOLD, 0.35, 0.3), 0.08)
    box("grid_base", (0, 0, 0.22), (w + 0.1, h + 0.1, 0.3), mat("grid_base", "#5A3A22", 0.7), 0.05)
    # ladrilhos (dinamicos: o Godot recolore). Blender y = -z_godot
    for r in range(ROWS):
        for c in range(COLS):
            gx = -7.8 + c * TS
            gz = -5.4 + r * TS
            o = box("dyn_tile_%d_%d" % (r, c), (gx, -gz, 0.33), (1.1, 1.1, 0.16), mat("tile_cream", "#FFF6E5", 0.6), 0.05)
            set_origin(o, (gx, -gz, 0.41))
    # latas gigantes de cada equipe, pinceis e cavaletes
    paint_can("can_0", -11.0, 3.6, 0, 1.3)
    paint_can("can_0b", -10.8, -4.0, 0, 0.9, 0.2)
    paint_can("can_1", 11.0, 3.6, 1, 1.3)
    paint_can("can_1b", 10.8, -4.0, 1, 0.9, -0.2)
    brush("brush_0", -10.2, 1.0, 1.0, (0.3, -0.6, 0.2), BLUE)
    brush("brush_1", 10.2, 1.0, 1.0, (0.3, 0.6, -0.2), RED)
    easel("easel_a", -5.0, 8.2, 0.15, ["#2F7BFF", "#FFC83D", "#2DBE6C"])
    easel("easel_b", 5.0, 8.2, -0.15, ["#FF4A5A", "#8A4FFF", "#FFC83D"])
    for k, (x, y, r, c) in enumerate(((-11.0, 6.4, 0.6, BLUE), (11.2, 6.2, 0.6, RED), (-3.0, -7.9, 0.5, BLUE), (3.0, -7.9, 0.5, RED), (0, 8.0, 0.45, GOLD))):
        splat("deco_splat_%d" % k, x, y, r, c)
    # arco-iris ao fundo
    rb = ["#FF4A5A", "#FF8A2B", "#FFC83D", "#2DBE6C", "#2F7BFF", "#8A4FFF"]
    for k, c in enumerate(rb):
        torus("rainbow_%d" % k, (0, 13.5, -1.5), 12.0 - k * 0.55, 0.3, mat("rb_" + c, c, 0.5), rot=(math.pi / 2, 0, 0), seg=64)
    for sx in (-1, 1):
        cloud("rb_cloud_%d" % sx, (sx * 9.6, 13.0, 0.4), 2.0)
    # gramado em volta, arvores e estandartes
    ground_poly("lawn", rounded_rect_pts(0, 0, 44, 32, 6), 0.0, 1.0, top="#5DCB4A", side="#E8C27A")
    for k, (x, y, kind) in enumerate(((-16, 9, "round"), (-18, 2, "pine"), (-16, -7, "round"), (16, 9, "round"), (18, 2, "pine"), (16, -7, "round"),
                                     (-8, 12, "pine"), (8, 12, "pine"))):
        tree("tree_%d" % k, (x, y, 0.0), kind, 2.4, leaf=["#5DCB4A", "#3FA535", "#4CBF5A"][k % 3], s=1.2)
    for t, sx in ((0, -1), (1, 1)):
        banner_post("banner_%d_a" % t, (sx * 13.6, 5.0, 0.0), t, 2.8)
        banner_post("banner_%d_b" % t, (sx * 13.6, -5.0, 0.0), t, 2.8)
    finish_keep_tiles()
    export_glb(os.path.join(OUT, "m18.glb"))


def finish_keep_tiles():
    merge_static()
    uv_unwrap_all()


def bucket():
    reset()
    parts = [cyl("bk_body", (0, 0, 0.3), 0.32, 0.6, mat("can_metal", "#D8DEEA", 0.35, 0.5), 24, bevel=0.03)]
    rb = ["#FF4A5A", "#FFC83D", "#2DBE6C", "#2F7BFF", "#8A4FFF"]
    for k, c in enumerate(rb):
        parts.append(cyl("bk_band%d" % k, (0, 0, 0.1 + k * 0.1), 0.325, 0.1, mat("rb_" + c, c, 0.5), 24))
    parts.append(cyl("bk_paint", (0, 0, 0.6), 0.29, 0.04, mat("bk_white", "#FFFFFF", 0.3, emit="#FFFFFF", emit_strength=0.8), 24))
    parts.append(tube("bk_handle", [(-0.32, 0, 0.55), (-0.2, 0, 0.85), (0, 0, 0.92), (0.2, 0, 0.85), (0.32, 0, 0.55)], 0.025, mat("iron", "#3A3550", 0.4, 0.6)))
    parts.append(extrude_shape("bk_star", star_points(5, 0.16, 0.07), 0.03, loc=(0, 0, 0.66), material=mat("gold_knob", GOLD, 0.3, 0.8)))
    join(parts, "bucket")
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m18_bucket.glb"))


scene()
bucket()
