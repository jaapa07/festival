"""m13 Farol Perdido: lago enevoado ao entardecer cercado por 7 farois em ilhotas.
Saidas:
  assets/minigames/m13/m13.glb        cenario (farois dyn_lh_<k>, lampadas dyn_lamp_<k>)
  assets/minigames/m13/m13_boat_<t>.glb  barco da equipe t (proa para -Z no Godot)
  assets/minigames/m13/m13_arrow_<t>.glb seta de sinalizacao (aponta para -Z no Godot)
  assets/minigames/m13/m13_rocks.glb  tres rochas (rock_a, rock_b, rock_c) centradas na origem
Lago: Godot x -13..13, z -10..9.  Farois (Godot x,z):
  0 (-11.5,-8)  1 (0,-10.5)  2 (11.5,-8)  3 (-13.5,0)  4 (13.5,0)  5 (-10.2,6.8)  6 (10.2,6.8)
Cais de largada em (0, 10).
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
from lib import *
from lib_props import *
from board_common import set_origin
from duo_common import *

OUT = os.path.join(ASSETS, "minigames", "m13")
LH = [(-11.5, -8), (0, -10.5), (11.5, -8), (-13.5, 0), (13.5, 0), (-10.2, 6.8), (10.2, 6.8)]


def G(x, z):
    """posicao Godot (x, z) -> Blender (x, y)"""
    return (x, -z)


def lighthouse_iso(k, gx, gz):
    x, y = G(gx, gz)
    ground_disc("islet_%d" % k, (x, y, 0.15), 1.9, 1.0, top="#4E9A5A", side="#8C7A68")
    for j, a in enumerate((0.3, 2.2, 4.1)):
        rock("islet_rock_%d_%d" % (k, j), (x + math.cos(a) * 1.7, y + math.sin(a) * 1.7, -0.1), 0.55, rot=a)
    reed_clump("islet_reed_%d" % k, (x + 1.2, y - 1.0, 0.1), 0.9)
    cream = mat("lh_cream", "#FFF6E5", 0.5)
    teal = mat("lh_teal", "#2ED3C6", 0.5)
    parts = [cone("lh_tower", (x, y, 0.2 + 1.5), 0.75, 0.48, 3.0, cream, 24)]
    for s in range(3):
        parts.append(cyl("lh_stripe", (x, y, 0.2 + 0.55 + s * 0.95), 0.73 - s * 0.085, 0.32, teal, 24))
    parts.append(cyl("lh_deck", (x, y, 3.25), 0.72, 0.12, mat("iron", "#3A3550", 0.4, 0.6), 24, bevel=0.03))
    for a in range(10):
        ang = a * math.tau / 10
        parts.append(cyl("lh_rail", (x + math.cos(ang) * 0.66, y + math.sin(ang) * 0.66, 3.45), 0.025, 0.35, mat("iron", "#3A3550", 0.4, 0.6), 6))
    parts.append(torus("lh_railtop", (x, y, 3.62), 0.66, 0.025, mat("iron", "#3A3550", 0.4, 0.6)))
    parts.append(cone("lh_roof", (x, y, 4.35), 0.55, 0.0, 0.6, mat("lh_gold", GOLD, 0.35, 0.3), 16))
    parts.append(sphere("lh_tip", (x, y, 4.7), 0.08, (1, 1, 1), mat("gold_knob", GOLD, 0.3, 0.8), 8, 6))
    parts.append(box("lh_door", (x, y - 0.72, 0.65), (0.36, 0.12, 0.6), mat("door_#8A5A35", "#8A5A35"), 0.05))
    parts.append(box("lh_win", (x, y - 0.6, 1.9), (0.22, 0.1, 0.3), mat("win_dark", "#3A3550", 0.3), 0.04))
    lh = join(parts, "dyn_lh_%d" % k)
    set_origin(lh, (x, y, 0.2))
    # lampada separada (o Godot acende quando a equipe chega)
    lamp = join([cyl("lamp_glass", (x, y, 3.7), 0.36, 0.55, mat("lamp_glass", "#FFF2C4", 0.15), 16),
                 cyl("lamp_frame", (x, y, 3.7), 0.38, 0.06, mat("iron", "#3A3550", 0.4, 0.6), 16)], "dyn_lamp_%d" % k)
    set_origin(lamp, (x, y, 3.7))
    # numero do farol em placa
    box("lh_sign_%d" % k, (x + 0.9, y - 0.9, 0.55), (0.5, 0.06, 0.4), mat("sign_wood", "#D9A066", 0.6), 0.04)
    text_mesh("lh_num_%d" % k, str(k + 1), (x + 0.9, y - 0.94, 0.55), 0.32, 0.02, mat("txt_brown", BROWN, 0.5), rot=(math.pi / 2, 0, 0))


def scene():
    reset()
    # agua (o lago todo) e fundo escuro
    water_plane("lake", rounded_rect_pts(0, 0, 70, 50, 8), -0.05, "#3A6E9E")
    # margens: faixas de terra gramada nas bordas (norte, sul, leste, oeste)
    shore = [(-30, 11.6, 60, 6), (-30, -16.5, 60, 6)]
    ground_poly("shore_n", rounded_rect_pts(0, 15.5, 44, 6.0, 2.0), 0.2, 1.0, top="#3F8A55", side="#7A6A58")
    ground_poly("shore_s", rounded_rect_pts(0, -15.0, 44, 6.0, 2.0), 0.2, 1.0, top="#3F8A55", side="#7A6A58")
    ground_poly("shore_w", rounded_rect_pts(-19.5, 0, 6, 34, 2.0), 0.2, 1.0, top="#3F8A55", side="#7A6A58")
    ground_poly("shore_e", rounded_rect_pts(19.5, 0, 6, 34, 2.0), 0.2, 1.0, top="#3F8A55", side="#7A6A58")
    # pinheiros e arbustos autorados nas margens
    for k, (x, y) in enumerate(((-18, 14), (-14, 15.5), (-9, 14.3), (-4, 16), (3, 15), (8, 14.4), (13, 15.6), (17.5, 14),
                                (-19, 8), (-20, 3), (-19.5, -3), (-20, -9), (19, 8), (20, 3), (19.5, -3), (20, -9))):
        tree("pine_%d" % k, (x, y, 0.2), "pine" if k % 3 else "round", 2.4 + (k % 2) * 0.6, leaf=["#2E8B57", "#3FA56B", "#1F6E4A"][k % 3], s=1.2)
    for k, (x, y) in enumerate(((-16, 12.5), (-6, 12.8), (6, 13.0), (16, 12.6), (-17, -12.4), (17, -12.4))):
        bush("bush_%d" % k, (x, y, 0.2), "#2F8F4C", 1.1, flowers=["#FFB3D1", "#FFE94A"][k % 2])
    for k, (x, y) in enumerate(((-16, 5), (-15.6, -4), (15.8, 4.5), (15.5, -5), (-6, 11.4), (7, 11.6), (-9, -11.2), (9.5, -11.4))):
        reed_clump("reed_%d" % k, (x, y, -0.05), 1.1)
    for k, (x, y) in enumerate(((-7, 4), (6, -3), (-3, -5), (4, 6.5), (-9, -2), (9, 1), (1, 2), (-4, 8.5), (10, -5.5))):
        lily("lily_%d" % k, (x, y, -0.02), 0.9, flower=(k % 2 == 0))
    # cais de largada (sul, centro) com estandartes das equipes
    plank = mat("plank_light", "#D9A066", 0.7)
    plank2 = mat("plank_dark", "#A86B3C", 0.7)
    for i in range(10):
        box("dock_plank_%d" % i, (-4.5 + i * 1.0, -12.2, 0.32), (0.92, 3.2, 0.12), plank if i % 2 == 0 else plank2, 0.03)
    for sx in (-5.0, -1.5, 1.5, 5.0):
        for yy in (-13.6, -10.8):
            cyl("dock_post", (sx, yy, 0.0), 0.14, 1.2, mat("beam", "#7A4A2A", 0.7), 10)
    banner_post("banner_blue", (-4.6, -12.8, 0.38), 0, 2.6)
    banner_post("banner_red", (4.6, -12.8, 0.38), 1, 2.6)
    for t, sx in ((0, -2.6), (1, 2.6)):
        cyl("bollard_%d" % t, (sx, -10.9, 0.55), 0.18, 0.4, tmat(t), 12, bevel=0.03)
    lamp("dock_lamp_a", (-0.6, -11.2, 0.38), 1.8)
    lamp("dock_lamp_b", (0.6, -11.2, 0.38), 1.8)
    pennants("dock_pennants", (-4.6, -12.8, 2.9), (4.6, -12.8, 2.9), 14, sag=0.5)
    # farois
    for k, (gx, gz) in enumerate(LH):
        lighthouse_iso(k, gx, gz)
    # casinha do faroleiro na margem norte
    house("keeper_house", (-6.5, 15.2, 0.2), 1.6, 1.3, 1.3, wall="#FFF1DC", roof="#2ED3C6")
    house("keeper_shed", (7.0, 15.0, 0.2), 1.2, 1.0, 1.0, wall="#FFF1DC", roof="#8A4FFF")
    finish()
    export_glb(os.path.join(OUT, "m13.glb"))


def boats():
    for t in (0, 1):
        reset()
        b = rowboat("boat_%d" % t, t, 2.8, 1.4, 0.5, seats=2)
        # lanterna de proa
        lamp_parts = [cyl("bl_post", (0, 1.2, 0.75), 0.03, 0.7, mat("iron", "#3A3550", 0.4, 0.6), 8),
                      sphere("bl_glass", (0, 1.2, 1.15), 0.14, (1, 1, 1.2), mat("lamp_glow", "#FFF59A", 0.2, emit="#FFE94A", emit_strength=3.0), 12, 8)]
        join([b] + lamp_parts, "boat_%d" % t)
        uv_unwrap_all()
        export_glb(os.path.join(OUT, "m13_boat_%d.glb" % t))


def arrows():
    for t in (0, 1):
        reset()
        col = TEAM[t]
        pts = [(-0.28, -0.6), (0.28, -0.6), (0.28, 0.05), (0.62, 0.05), (0, 0.75), (-0.62, 0.05), (-0.28, 0.05)]
        a = extrude_shape("arrow_body", pts, 0.18, loc=(0, 0, -0.09), material=mat("arrow_" + col, col, 0.3, emit=col, emit_strength=0.8), bevel=0.04)
        rim = extrude_shape("arrow_rim", [(x * 1.18, y * 1.12 - 0.02) for x, y in pts], 0.1, loc=(0, 0, -0.05), material=mat("arrow_cream", CREAM, 0.4), bevel=0.03)
        join([a, rim], "arrow_%d" % t)
        uv_unwrap_all()
        export_glb(os.path.join(OUT, "m13_arrow_%d.glb" % t))


def rocks():
    reset()
    rock("rock_a", (0, 0, -0.35), 1.0, "#6F6A86", "#8C88A3", 0.0)
    r = rock("rock_b", (0, 0, -0.35), 0.85, "#7A6E86", "#988BA3", 1.3)
    r.location.x += 0  # mesmo centro
    rr = rock("rock_c", (0, 0, -0.35), 1.15, "#655F7A", "#837D99", 2.4)
    for o in list(bpy.data.objects):
        if o.type == "MESH":
            set_origin(o, (0, 0, 0))
    # afasta para exportar como filhos distintos sem sobrepor visualmente no preview
    bpy.data.objects["rock_b"].location.x = 3
    bpy.data.objects["rock_c"].location.x = 6
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m13_rocks.glb"))


scene()
boats()
arrows()
rocks()
