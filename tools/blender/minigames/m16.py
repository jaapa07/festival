"""m16 Cabo de Guerra no Lago: dois piers de madeira frente a frente sobre um lago de vitorias-regias.
Saidas:
  assets/minigames/m16/m16.glb       cenario (pier azul x -12..-3, pier vermelho x 3..12; agua entre eles)
  assets/minigames/m16/m16_rope.glb  corda de x=-11 a 11 com fita dourada no centro (origem no centro)
  assets/minigames/m16/m16_drum.glb  tambor do ritmo (origem na base)
Godot: borda dos piers em x = +-3.0, topo do piso em y = 0.45.
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
from lib import *
from lib_props import *
from board_common import set_origin
from duo_common import *

OUT = os.path.join(ASSETS, "minigames", "m16")
DECK = 0.45


def pier(t, sx):
    col = TEAM[t]
    plank = mat("plank_light", "#D9A066", 0.7)
    plank2 = mat("plank_dark", "#B87A4B", 0.7)
    # tabuas (no sentido Y), de |x| 3 ate 12.5
    n = 19
    for i in range(n):
        x = sx * (3.25 + i * 0.5)
        box("pier_%d_%d" % (t, i), (x, 0, DECK - 0.07), (0.47, 4.2, 0.14), plank if i % 2 == 0 else plank2, 0.03)
    for yy in (-1.95, 1.95):
        box("pier_beam_%d_%d" % (t, yy > 0), (sx * 7.75, yy, DECK - 0.22), (9.5, 0.25, 0.2), mat("beam", "#7A4A2A", 0.7), 0.04)
    for k in range(5):
        x = sx * (3.3 + k * 2.2)
        for yy in (-2.0, 2.0):
            cyl("pier_post_%d_%d_%d" % (t, k, yy > 0), (x, yy, 0.0), 0.16, 1.6, mat("beam", "#7A4A2A", 0.7), 10, bevel=0.03)
            cyl("pier_cap_%d_%d_%d" % (t, k, yy > 0), (x, yy, 0.82), 0.19, 0.08, mat("team_" + col, col, 0.45), 12)
    # borda da equipe na ponta do pier (faixa de perigo)
    box("pier_edge_%d" % t, (sx * 3.12, 0, DECK + 0.005), (0.22, 4.2, 0.03), mat("edge_cream", CREAM, 0.5), 0.01)
    for k in range(4):
        box("pier_edge_stripe_%d_%d" % (t, k), (sx * 3.12, -1.6 + k * 1.05, DECK + 0.02), (0.23, 0.5, 0.02), mat("team_" + col, col, 0.45), 0.01)
    # estandartes e varal de bandeirolas da equipe
    banner_post("banner_%d_a" % t, (sx * 11.6, 1.7, DECK), t, 2.8)
    banner_post("banner_%d_b" % t, (sx * 11.6, -1.7, DECK), t, 2.8)
    pennants("pennants_%d" % t, (sx * 11.6, 1.7, DECK + 2.7), (sx * 11.6, -1.7, DECK + 2.7), 6, cols=(col, CREAM), sag=0.3)
    # boias salva-vidas e barril
    torus("lifering_%d" % t, (sx * 10.6, -2.18, 0.95), 0.32, 0.1, mat("team_" + col, col, 0.45), rot=(math.pi / 2, 0, 0))
    barrel("barrel_%d" % t, (sx * 12.0, -1.0, DECK), 0.8)
    crate("crate_%d" % t, (sx * 12.1, 0.4, DECK), 0.7, 0.3)
    # chao firme atras do pier
    ground_disc("shore_%d" % t, (sx * 15.5, 0, 0.35), 3.6, 1.0, top="#5DCB4A", side="#E8C27A")


def scene():
    reset()
    water_plane("lake", rounded_rect_pts(0, 0, 60, 40, 8), -0.1, "#4FC3FF")
    # leito do lago (fundo visivel sob a agua)
    cyl("lakebed", (0, 0, -1.4), 1.0, 0.4, mat("lakebed", "#2F8FB0", 0.9), 48, scale=(28, 18, 1))
    pier(0, -1)
    pier(1, 1)
    # margens ao fundo e na frente
    ground_poly("shore_back", rounded_rect_pts(0, 11.5, 46, 7, 3), 0.35, 1.2, top="#5DCB4A", side="#E8C27A")
    ground_poly("shore_front_l", rounded_rect_pts(-15, -10.5, 14, 4, 1.8), 0.25, 1.0, top="#5DCB4A", side="#E8C27A")
    ground_poly("shore_front_r", rounded_rect_pts(15, -10.5, 14, 4, 1.8), 0.25, 1.0, top="#5DCB4A", side="#E8C27A")
    for k, (x, y, kind, h) in enumerate(((-16, 11, "round", 2.6), (-11, 12.5, "pine", 3.0), (-6.5, 11.5, "round", 2.2), (6.5, 11.8, "round", 2.4),
                                        (11, 12.2, "pine", 2.8), (16, 11, "round", 2.6), (-19, 4, "pine", 2.6), (19, 4, "pine", 2.6),
                                        (-19, -4, "round", 2.2), (19, -4, "round", 2.2))):
        tree("tree_%d" % k, (x, y, 0.35), kind, h, leaf=["#5DCB4A", "#3FA535", "#4CBF5A"][k % 3], s=1.2)
    for k, (x, y) in enumerate(((-2, 9.2), (2.5, 9.0), (-13.5, 9), (13.5, 9.2))):
        bush("bush_%d" % k, (x, y, 0.35), "#3FA535", 1.2, flowers=["#FFB3D1", "#FFE94A", "#FFFFFF", "#8FC0FF"][k])
    # palanque do juiz com o tambor (o tambor e um glb a parte, aqui so a base)
    ground_disc("judge_island", (0, 7.6, 0.4), 2.2, 1.2, top="#5DCB4A", side="#E8C27A")
    box("judge_stage", (0, 7.6, 0.6), (3.0, 2.0, 0.4), mat("stage_wood", "#C98A4B", 0.6), 0.08)
    for sx in (-1, 1):
        cyl("judge_pole_%d" % sx, (sx * 1.4, 8.4, 1.9), 0.07, 2.6, mat("pole", "#FFFFFF", 0.4), 10)
    box("judge_awning", (0, 8.0, 3.25), (3.3, 1.6, 0.12), mat("awn_gold", GOLD, 0.5), 0.05, rot=(-0.25, 0, 0))
    pennants("judge_pennants", (-1.4, 8.4, 3.0), (1.4, 8.4, 3.0), 6, sag=0.15)
    # agua: vitorias-regias, juncos e um patinho de madeira
    for k, (x, y) in enumerate(((-1.5, 2.5), (1.8, -2.0), (0.5, 4.5), (-2.2, -4.0), (6, 4.8), (-6, 4.6), (7, -4.6), (-7.5, -5), (2.2, 2.0), (-0.8, -2.8))):
        lily("lily_%d" % k, (x, y, -0.06), 0.9, flower=(k % 2 == 0))
    for k, (x, y) in enumerate(((-3.5, 5.6), (3.6, 5.8), (-3.4, -5.8), (3.5, -5.5), (-9, 5), (9, 5.5))):
        reed_clump("reed_%d" % k, (x, y, -0.1), 1.2)
    for k, (x, y, c) in enumerate(((-1.2, -6.5, "#FFE94A"), (1.6, -7.2, "#FFE94A"))):
        sphere("duck_body_%d" % k, (x, y, 0.05), 0.35, (1.2, 0.9, 0.7), mat("duck_" + c, c, 0.5), 16, 10)
        sphere("duck_head_%d" % k, (x + 0.3, y, 0.42), 0.2, (1, 1, 1), mat("duck_" + c, c, 0.5), 14, 10)
        cone("duck_beak_%d" % k, (x + 0.52, y, 0.4), 0.08, 0.0, 0.18, mat("beak_y", "#FF8A2B", 0.5), 10, rot=(0, math.pi / 2, 0))
    finish()
    export_glb(os.path.join(OUT, "m16.glb"))


def rope():
    reset()
    pts = [(x * 0.5, 0, 0.0) for x in range(-22, 23)]
    parts = [tube("rope_main", pts, 0.07, mat("rope", "#E8CFA0", 0.8))]
    for k in range(-20, 21, 2):
        parts.append(torus("rope_twist", (k * 0.5, 0, 0), 0.07, 0.025, mat("rope_dark", "#C9A86A", 0.8), rot=(0, math.pi / 2, 0)))
    # fita central dourada e laco
    parts.append(cyl("rope_band", (0, 0, 0), 0.11, 0.3, mat("gold_ribbon", GOLD, 0.35, 0.2), 12, rot=(0, math.pi / 2, 0)))
    parts.append(extrude_shape("rope_flag", [(-0.15, 0), (0.15, 0), (0.15, -0.6), (0, -0.45), (-0.15, -0.6)], 0.03, loc=(0, 0.015, -0.05), material=mat("gold_ribbon", GOLD, 0.35, 0.2), rot=(math.pi / 2, 0, 0)))
    # marcas das equipes perto de cada ponta (pegadores)
    for t, sx in ((0, -1), (1, 1)):
        for k in range(2):
            parts.append(cyl("rope_grip", (sx * (5.2 + k * 1.6), 0, 0), 0.1, 0.4, tmat(t), 12, rot=(0, math.pi / 2, 0)))
    join(parts, "rope")
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m16_rope.glb"))


def drum():
    reset()
    parts = [cyl("drum_body", (0, 0, 0.6), 0.75, 1.0, mat("drum_red", "#E2338C", 0.4), 32, bevel=0.04),
             cyl("drum_top", (0, 0, 1.12), 0.72, 0.04, mat("drum_skin", "#FFF6E5", 0.6), 32),
             torus("drum_rim_t", (0, 0, 1.1), 0.75, 0.05, mat("gold_knob", GOLD, 0.3, 0.8)),
             torus("drum_rim_b", (0, 0, 0.1), 0.75, 0.05, mat("gold_knob", GOLD, 0.3, 0.8))]
    for k in range(8):
        a = k * math.tau / 8
        parts.append(cyl("drum_rope", (math.cos(a) * 0.76, math.sin(a) * 0.76, 0.6), 0.02, 1.0, mat("rope", "#E8CFA0", 0.8), 6, rot=(0.0, 0.25 * (1 if k % 2 else -1), a)))
    for sx in (-1, 1):
        parts.append(cyl("drum_stick", (sx * 0.35, -0.25, 1.4), 0.03, 0.8, mat("stick", "#C98A4B", 0.6), 8, rot=(0.6, sx * 0.5, 0)))
        parts.append(sphere("drum_stick_ball", (sx * 0.5, -0.45, 1.68), 0.07, (1, 1, 1), mat("stick_ball", CREAM, 0.5), 10, 8))
    join(parts, "drum")
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m16_drum.glb"))


scene()
rope()
drum()
