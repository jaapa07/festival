"""m09 Labirinto Inclinado: quatro bandejas-labirinto de madeira sobre suportes de cardan,
numa mesa de oficina de brinquedos no jardim.
Saidas:
  assets/minigames/m09/m09.glb     cenario (mesa, suportes, jardim). Bandejas centradas em x = -9.3, -3.1, 3.1, 9.3; topo do suporte em y = 0.9.
  assets/minigames/m09/maze.glb    bandeja do labirinto (origem no centro do piso, piso em y=0). Mesmo MAZE do script Godot.
  assets/minigames/m09/marble.glb  bolinha de gude (raio 0.17), material marble_paint e tingido no Godot.
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import *
from lib_props import *

OUT = os.path.join(ASSETS, "minigames", "m09")

MAZE = ["###########",
        "#S.......O#",
        "########.##",
        "#O.......##",
        "##.########",
        "##.......O#",
        "########.##",
        "#O.......##",
        "##.########",
        "##.......G#",
        "###########"]
CELL = 0.45
BOARDS_X = [-9.3, -3.1, 3.1, 9.3]


def G(x, y, z):
    return (x, -z, y)


def cell_xz(r, c):
    return ((c - 5) * CELL, (r - 5) * CELL)


# ------------------------------------------------------------------ cenario
reset()
wood = mat("table_wood", "#D9A066", 0.65)
wood_d = mat("table_wood_d", "#A86B3C", 0.65)
cream = mat("cream", "#FFF6E5", 0.5)
gold = mat("gold", "#FFC83D", 0.3, 0.7)
# mesa comprida de oficina
box("table_top", G(0, -0.2, 0), (27.5, 8.4, 0.4), wood, 0.15)
for i in range(-13, 14, 2):
    box("table_plank_%d" % i, G(i, 0.005, 0), (0.05, 8.2, 0.02), wood_d, 0.0)
for sx in (-1, 1):
    for sz in (-1, 1):
        box("table_leg_%d_%d" % (sx, sz), G(sx * 12.8, -2.2, sz * 3.6), (0.7, 0.7, 3.8), wood_d, 0.12)
# suportes de cardan sob cada bandeja
for k, bx in enumerate(BOARDS_X):
    cyl("stand_base_%d" % k, G(bx, 0.12, 0), 1.3, 0.24, mat("stand_" + str(k), ["#2F7BFF", "#FF4A5A", "#2DBE6C", "#FFC83D"][k], 0.45), 32, bevel=0.06)
    cyl("stand_pole_%d" % k, G(bx, 0.5, 0), 0.22, 0.6, cream, 16)
    sphere("stand_joint_%d" % k, G(bx, 0.82, 0), 0.32, (1, 1, 1), gold, 18, 12)
    # pedestal do jogador atras da bandeja
    cyl("player_step_%d" % k, G(bx, 0.55, -3.45), 0.8, 1.1, cream, 28, bevel=0.06)
    torus("player_step_ring_%d" % k, G(bx, 1.1, -3.45), 0.8, 0.06, gold, seg=32)
# grama, cerca, arvores e bandeirinhas
ground_poly("lawn", [(-40, -30), (40, -30), (40, 30), (-40, 30)], -4.1, 1.0, top="#5DCB4A", side="#E8C27A")
for i, (x, z) in enumerate([(-17, -9), (-12, -13), (-4, -15), (5, -14), (13, -12), (18, -8), (-20, -2), (21, 0)]):
    tree("tree_%d" % i, G(x, -4.1, z), "round" if i % 2 else "pine", 3.6, leaf=["#3FA535", "#5DCB4A", "#2E8B57"][i % 3], s=2.2)
for i, (x, z) in enumerate([(-15, 5), (15, 6), (-9, -9), (9, -9)]):
    bush("bush_%d" % i, G(x, -4.1, z), "#3FA535", 2.4, flowers=["#FF6BB5", "#FFE94A", "#FFFFFF", "#B07CFF"][i])
# bandeirinhas penduradas entre dois postes
for sx in (-1, 1):
    cyl("flag_pole_%d" % sx, G(sx * 14.5, 0.5, -6.5), 0.15, 9.0, cream, 12)
pts = []
for k in range(25):
    t = k / 24
    x = -14.5 + 29 * t
    pts.append(G(x, 4.6 - math.sin(t * math.pi) * 1.4, -6.5))
tube("bunting_rope", pts, 0.04, mat("rope", "#C9A87A"))
fcols = ["#FF4A5A", "#FFC83D", "#2DBE6C", "#2F7BFF", "#FF6BB5", "#8A4FFF"]
for k in range(1, 24):
    x, yb, zb = pts[k]
    extrude_shape("bunting_%d" % k, [(-0.35, 0), (0.35, 0), (0, -0.75)], 0.04, loc=(x, yb, zb - 0.05), material=mat("bunt_" + fcols[k % 6], fcols[k % 6], 0.6), rot=(math.pi / 2, 0, 0))
# blocos de brinquedo empilhados nas pontas da mesa
for k, (x, z, c, s) in enumerate([(-13.0, 3.2, "#FF4A5A", 0.8), (-13.0, 3.2, "#2F7BFF", 0.6), (13.0, 3.2, "#FFC83D", 0.8), (13.2, 2.2, "#2DBE6C", 0.6)]):
    y = 0.4 if k % 2 == 0 else 1.1
    box("block_%d" % k, G(x, y, z if k % 2 == 0 else z - 0.1), (s, s, s), mat("block_" + c, c, 0.5), 0.08)
merge_static()
uv_unwrap_all()
export_glb(os.path.join(OUT, "m09.glb"))

# ------------------------------------------------------------------ bandeja
reset()
gold = mat("gold", "#FFC83D", 0.3, 0.7)
cream = mat("cream", "#FFF6E5", 0.5)
tray = mat("tray_floor", "#FFE9C4", 0.6)
wall = mat("maze_wall", "#4A5BEF", 0.45)
frame = mat("tray_frame", "#B8753F", 0.55)
half = 11 * CELL / 2
box("tray_base", G(0, -0.1, 0), (11 * CELL + 0.5, 11 * CELL + 0.5, 0.2), frame, 0.08)
box("tray_floor", G(0, -0.005, 0), (11 * CELL - 0.02, 11 * CELL - 0.02, 0.02), tray, 0.0)
# paredes: cada sequencia horizontal de '#' vira um bloco unico (visual limpo)
for r, row in enumerate(MAZE):
    c = 0
    while c < len(row):
        if row[c] == "#":
            c0 = c
            while c < len(row) and row[c] == "#":
                c += 1
            x0, z = cell_xz(r, c0)
            x1, _ = cell_xz(r, c - 1)
            L = (c - c0) * CELL
            box("w_%d_%d" % (r, c0), G((x0 + x1) / 2, 0.2, z), (L, CELL, 0.4), wall, 0.06)
        else:
            c += 1
for r, row in enumerate(MAZE):
    for c, ch in enumerate(row):
        x, z = cell_xz(r, c)
        if ch == "O":
            cyl("hole_%d_%d" % (r, c), G(x, 0.006, z), 0.2, 0.01, mat("hole", "#1A1028", 0.9), 24)
            torus("hole_rim_%d_%d" % (r, c), G(x, 0.012, z), 0.21, 0.025, mat("hole_rim", "#FF4A5A", 0.5), seg=24, mseg=6)
        elif ch == "G":
            cyl("goal_%d_%d" % (r, c), G(x, 0.006, z), 0.2, 0.01, mat("goal_hole", "#1A1028", 0.9), 24)
            torus("goal_rim", G(x, 0.02, z), 0.22, 0.04, gold, seg=24, mseg=8)
            cyl("goal_flag_pole", G(x + 0.17, 0.35, z - 0.17), 0.015, 0.7, cream, 6)
            extrude_shape("goal_flag", [(0, 0), (0.28, -0.08), (0, -0.18)], 0.01, loc=G(x + 0.17, 0.7, z - 0.17), material=mat("goal_flag", "#FF4A5A", 0.5), rot=(math.pi / 2, 0, 0))
        elif ch == "S":
            extrude_shape("start_star", [(px + x, py - z) for px, py in star_points(5, 0.18, 0.08)], 0.01, loc=(0, 0, 0.003), material=mat("start", "#2DBE6C", 0.5))
        elif ch == "." and (r + c) % 2 == 0:
            cyl("dot_%d_%d" % (r, c), G(x, 0.002, z), 0.035, 0.006, mat("dot", "#F2C98A", 0.6), 10)
# moldura elevada nas bordas
for sx in (-1, 1):
    box("frame_x_%d" % sx, G(sx * (half + 0.15), 0.2, 0), (0.3, 11 * CELL + 0.6, 0.5), frame, 0.08)
    box("frame_z_%d" % sx, G(0, 0.2, sx * (half + 0.15)), (11 * CELL + 0.6, 0.3, 0.5), frame, 0.08)
merge_static("maze")
uv_unwrap_all()
export_glb(os.path.join(OUT, "maze.glb"))

# ------------------------------------------------------------------ bolinha
reset()
paint = mat("marble_paint", "#FFFFFF", 0.1, 0.1)
parts = [sphere("marble", G(0, 0, 0), 0.17, (1, 1, 1), paint, 24, 16),
         torus("marble_swirl", G(0, 0, 0), 0.165, 0.025, mat("marble_swirl", "#FFFFFF", 0.1, emit="#FFFFFF", emit_strength=0.3), rot=(0.6, 0.3, 0), seg=24, mseg=6)]
join(parts, "marble")
uv_unwrap_all()
export_glb(os.path.join(OUT, "marble.glb"))
