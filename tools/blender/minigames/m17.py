"""m17 Barco a Remo: raia dupla num rio entre margens floridas, com portico de chegada.
Saidas:
  assets/minigames/m17/m17.glb         cenario. Raia azul x -5..-0.5 (centro -2.75), vermelha 0.5..5 (centro 2.75).
                                       Largada em z=0, chegada (Godot) em z=-42.
  assets/minigames/m17/m17_boat_<t>.glb  barco da equipe t com remos separados oar_l / oar_r (pivo na forqueta)
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
from lib import *
from lib_props import *
from board_common import set_origin
from duo_common import *

OUT = os.path.join(ASSETS, "minigames", "m17")
FINISH = 42.0


def scene():
    reset()
    water_plane("river", rounded_rect_pts(0, 21, 16, 70, 2), -0.05, "#4FC3FF")
    cyl("riverbed", (0, 21, -1.0), 1.0, 0.3, mat("riverbed", "#2F8FB0", 0.9), 32, scale=(8, 36, 1))
    # margens (esquerda e direita) com relevo em degraus
    for sx in (-1, 1):
        ground_poly("bank_%d" % sx, rounded_rect_pts(sx * 11.5, 21, 9, 72, 1.5), 0.4, 1.4, top="#5DCB4A", side="#E8C27A")
        ground_poly("bank_hi_%d" % sx, rounded_rect_pts(sx * 15.5, 21, 6, 70, 1.5), 1.2, 0.8, top="#3FA535", side="#E8C27A")
        # pedrinhas na beira
        for k in range(18):
            rock("bank_rock_%d_%d" % (sx, k), (sx * (7.2 + (k % 3) * 0.2), -6 + k * 4.0 + (k % 2) * 1.3, 0.1), 0.35 + (k % 3) * 0.08, rot=k * 0.9)
    # arvores, casas e torcida de bandeiras ao longo do rio
    for k in range(10):
        y = -4 + k * 5.2
        for sx in (-1, 1):
            tree("tree_%d_%d" % (sx, k), (sx * (10.5 + (k % 2) * 1.6), y + sx * 1.2, 0.4), "round" if (k + (sx > 0)) % 2 else "pine",
                 2.2 + (k % 3) * 0.3, leaf=["#5DCB4A", "#3FA535", "#4CBF5A"][k % 3], s=1.2)
    for k, (x, y, roof) in enumerate(((-14, 6, "#FF6B5A"), (14, 12, "#5A6CFF"), (-14.5, 24, "#2DBE6C"), (14.5, 30, "#FFC83D"), (-14, 38, "#8A4FFF"))):
        house("house_%d" % k, (x, y, 1.2), 1.6, 1.4, 1.4, roof=roof)
    for k in range(7):
        y = 2 + k * 6.0
        for t, sx in ((0, -1), (1, 1)):
            flag_pole("cheer_flag_%d_%d" % (t, k), (sx * 8.3, y, 0.4), 2.0, TEAM[t])
    for k, (x, y) in enumerate(((-9, 3), (9, 9), (-9, 17), (9, 25), (-9, 33), (9, 41))):
        bush("bush_%d" % k, (x, y, 0.4), "#3FA535", 1.2, flowers=["#FFB3D1", "#FFE94A", "#FFFFFF"][k % 3])
    # cais de largada (atras dos barcos)
    for i in range(14):
        box("start_plank_%d" % i, (-6.5 + i * 1.0, -3.2, 0.25), (0.92, 2.2, 0.12), mat("plank_light", "#D9A066", 0.7) if i % 2 == 0 else mat("plank_dark", "#A86B3C", 0.7), 0.03)
    for sx in (-6.8, -0.5, 0.5, 6.8):
        cyl("start_post", (sx, -2.2, 0.0), 0.15, 1.1, mat("beam", "#7A4A2A", 0.7), 10)
    banner_post("start_banner_0", (-4.5, -3.6, 0.3), 0, 2.4)
    banner_post("start_banner_1", (4.5, -3.6, 0.3), 1, 2.4)
    # divisoria das raias: corda com boias brancas/douradas
    pts = [(0, -2 + k * 2.0, 0.08) for k in range(23)]
    tube("lane_rope", pts, 0.03, mat("rope", "#E8CFA0", 0.8))
    for k in range(23):
        c = GOLD if k % 2 else "#FFFFFF"
        sphere("lane_float_%d" % k, (0, -2 + k * 2.0, 0.08), 0.18, (1, 1, 0.8), mat("float_" + c, c, 0.4), 12, 8)
    # bordas externas das raias com boias da cor da equipe
    for t, sx in ((0, -1), (1, 1)):
        for k in range(12):
            sphere("edge_float_%d_%d" % (t, k), (sx * 5.6, k * 4.0, 0.08), 0.2, (1, 1, 0.8), mat("team_" + TEAM[t], TEAM[t], 0.45), 12, 8)
    # placas de distancia
    for k, d in enumerate((10, 20, 30)):
        for sx in (-1, 1):
            cyl("dist_post_%d_%d" % (k, sx), (sx * 7.4, d, 0.9), 0.06, 1.4, mat("pole", "#FFFFFF", 0.4), 8)
            box("dist_sign_%d_%d" % (k, sx), (sx * 7.4, d, 1.7), (0.9, 0.08, 0.5), mat("sign_wood", "#D9A066", 0.6), 0.04)
            text_mesh("dist_txt_%d_%d" % (k, sx), "%dm" % (42 - d), (sx * 7.4, d - 0.06, 1.7), 0.3, 0.02, mat("txt_brown", BROWN, 0.5), rot=(math.pi / 2, 0, 0))
    # portico de chegada com faixa xadrez e boias gigantes de cada equipe
    for sx in (-1, 1):
        cyl("finish_col_%d" % sx, (sx * 6.6, FINISH, 2.0), 0.3, 4.4, mat("arch_col", "#FFFFFF", 0.4), 16, bevel=0.03)
        sphere("finish_ball_%d" % sx, (sx * 6.6, FINISH, 4.35), 0.42, (1, 1, 1), mat("gold_knob", GOLD, 0.3, 0.8), 16, 10)
    box("finish_top", (0, FINISH, 3.9), (13.6, 0.5, 0.8), mat("arch_top", "#FF6BB5", 0.4), 0.12)
    text_mesh("finish_txt", "CHEGADA", (0, FINISH - 0.27, 3.9), 0.55, 0.05, mat("arch_txt", "#FFFFFF", 0.4), rot=(math.pi / 2, 0, 0))
    for i in range(14):
        for j in range(2):
            c = "#FFFFFF" if (i + j) % 2 == 0 else "#2A2440"
            box("finish_chk_%d_%d" % (i, j), (-6.5 + i * 1.0, FINISH - 0.27, 3.35 - j * 0.35), (1.0, 0.04, 0.35), mat("chk_" + c, c, 0.5), 0.0)
    buoy("finish_buoy_0", (-2.75, FINISH + 1.8, 0.0), BLUE, 1.6)
    buoy("finish_buoy_1", (2.75, FINISH + 1.8, 0.0), RED, 1.6)
    pennants("finish_pennants", (-6.6, FINISH, 4.4), (6.6, FINISH, 4.4), 14, sag=0.8)
    # vitorias-regias nas bordas
    for k in range(12):
        sx = -1 if k % 2 else 1
        lily("lily_%d" % k, (sx * (6.3 + (k % 3) * 0.3), 3 + k * 3.4, -0.03), 0.8, flower=(k % 3 == 0))
    finish()
    export_glb(os.path.join(OUT, "m17.glb"))


def boat(t):
    reset()
    rowboat("hull", t, 3.0, 1.45, 0.5, seats=2)
    for sx, nm in ((-1, "oar_l"), (1, "oar_r")):
        wood = mat("oar_wood", "#C98A4B", 0.6)
        piv = (sx * 0.72, 0.0, 0.5)
        shaft = cyl(nm + "_shaft", (sx * 1.35, 0.0, 0.42), 0.04, 1.5, wood, 8, rot=(0, math.pi / 2 + sx * 0.12, 0))
        blade = box(nm + "_blade", (sx * 2.05, 0.0, 0.32), (0.5, 0.06, 0.24), mat("oar_blade_" + TEAM[t], TEAM[t], 0.45), 0.03, rot=(0, sx * 0.12, 0))
        grip = cyl(nm + "_grip", (sx * 0.62, 0.0, 0.52), 0.05, 0.25, mat("handle_dark", "#5A3A22", 0.5), 8, rot=(0, math.pi / 2, 0))
        lock = torus(nm + "_lock", piv, 0.07, 0.025, mat("gold_knob", GOLD, 0.3, 0.8), rot=(math.pi / 2, 0, 0))
        o = join([shaft, blade, grip, lock], nm)
        set_origin(o, piv)
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m17_boat_%d.glb" % t))


scene()
boat(0)
boat(1)
