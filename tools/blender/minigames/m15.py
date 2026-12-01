"""m15 Cozinha Orbital: cozinha de uma estacao espacial, dividida em duas metades (azul a esquerda, vermelha a direita).
Saidas:
  assets/minigames/m15/m15.glb      cenario
  assets/minigames/m15/m15_ing.glb  5 ingredientes (ing_0..ing_4) com origem na base; espalhados em X so para o preview
Ingredientes: 0 pao, 1 tomate, 2 queijo, 3 alface, 4 uva-cometa.
Posicoes (Godot): dispensers da equipe azul em x = -(1.9 + k*1.7), z = -4.6 (k = 0..4); vermelha espelhada.
Bancada de montagem azul em (-5.2, 0, 2.6), vermelha em (5.2, 0, 2.6). Quadro de pedidos sobre o divisor x=0.
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
from lib import *
from lib_props import *
from board_common import set_origin
from duo_common import *

OUT = os.path.join(ASSETS, "minigames", "m15")
ING_COLS = ["#E8C27A", "#FF4A5A", "#FFC83D", "#2DBE6C", "#8A4FFF"]


def ingredient(k, x, y, z, s=1.0):
    """Cria o ingrediente k com base em (x, y, z)."""
    if k == 0:  # pao
        parts = [sphere("bread", (x, y, z + 0.18 * s), 0.3 * s, (1.3, 0.85, 0.65), mat("bread", "#E8B26A", 0.6), 18, 12)]
        for j in range(3):
            parts.append(box("bread_cut", (x - 0.18 * s + j * 0.18 * s, y, z + 0.36 * s), (0.05 * s, 0.32 * s, 0.03 * s), mat("bread_cut", "#FFF1DC", 0.6), 0.01, rot=(0, 0, 0.4)))
    elif k == 1:  # tomate
        parts = [sphere("tomato", (x, y, z + 0.24 * s), 0.25 * s, (1, 1, 0.85), mat("tomato", "#FF4A3A", 0.35), 18, 12)]
        parts.append(extrude_shape("tomato_leaf", star_points(5, 0.13 * s, 0.05 * s), 0.03, loc=(x, y, z + 0.44 * s), material=mat("leaf", "#2DBE6C", 0.5)))
        parts.append(cyl("tomato_stem", (x, y, z + 0.5 * s), 0.025 * s, 0.1 * s, mat("leaf", "#2DBE6C", 0.5), 6))
    elif k == 2:  # queijo (fatia triangular com furos)
        parts = [extrude_shape("cheese", [(-0.3 * s, -0.2 * s), (0.3 * s, -0.2 * s), (0.0, 0.3 * s)], 0.3 * s, loc=(x, y, z), material=mat("cheese", "#FFC83D", 0.5), bevel=0.03)]
        for (dx, dz) in ((-0.1, 0.12), (0.08, 0.2), (0.0, 0.08)):
            parts.append(sphere("hole", (x + dx * s, y - 0.2 * s, z + dz * s), 0.045 * s, (1, 0.5, 1), mat("cheese_hole", "#E0A520", 0.5), 8, 6))
    elif k == 3:  # alface
        parts = []
        for j in range(5):
            a = j * math.tau / 5
            parts.append(sphere("lettuce", (x + math.cos(a) * 0.12 * s, y + math.sin(a) * 0.12 * s, z + 0.2 * s), 0.17 * s, (1, 1, 0.8), mat("lettuce", "#4CD964" if j % 2 else "#2DBE6C", 0.6), 12, 8))
        parts.append(sphere("lettuce_c", (x, y, z + 0.3 * s), 0.16 * s, (1, 1, 0.9), mat("lettuce_c", "#B6F28A", 0.6), 12, 8))
    else:  # uva-cometa (cacho roxo com rabinho brilhante)
        parts = []
        for j, (dx, dy, dz) in enumerate(((0, 0, 0.45), (-0.1, 0, 0.36), (0.1, 0, 0.36), (0, -0.08, 0.27), (-0.08, 0.06, 0.25), (0.08, 0.06, 0.25), (0, 0, 0.14))):
            parts.append(sphere("grape", (x + dx * s, y + dy * s, z + dz * s), 0.1 * s, (1, 1, 1), mat("grape", "#8A4FFF", 0.3), 10, 8))
        parts.append(cone("grape_tail", (x, y, z + 0.62 * s), 0.05 * s, 0.0, 0.2 * s, mat("grape_glow", "#C9A8FF", 0.2, emit="#C9A8FF", emit_strength=2.0), 8))
    return join(parts, "ing_%d" % k)


def dispenser(name, x, y, t, k):
    col = TEAM[t]
    parts = [cyl(name + "_base", (x, y, 0.35), 0.62, 0.7, mat("steel", "#D8DEEA", 0.35, 0.5), 24, bevel=0.06),
             cyl(name + "_band", (x, y, 0.6), 0.64, 0.12, mat("team_" + col, col, 0.4), 24),
             cyl(name + "_top", (x, y, 0.74), 0.5, 0.08, mat("steel_dark", "#7D86A0", 0.4, 0.6), 24),
             cyl(name + "_light", (x, y, 0.3), 0.64, 0.06, mat("ing_glow_%d" % k, ING_COLS[k], 0.3, emit=ING_COLS[k], emit_strength=1.5), 24)]
    # cupula de vidro com o ingrediente exposto
    parts.append(sphere(name + "_dome", (x, y, 0.8), 0.48, (1, 1, 0.9), mat("glass", "#CFF6FF", 0.05, alpha=0.35), 20, 12))
    parts.append(ingredient(k, x, y, 0.82, 0.9))
    # tubo do teto
    parts.append(cyl(name + "_tube", (x, y + 0.45, 2.0), 0.08, 2.6, mat("steel", "#D8DEEA", 0.35, 0.5), 10))
    o = join(parts, name)
    return o


def counter(name, cx, cy, w, d, top_col="#FFFFFF", side_col="#B9C2D8"):
    return join([box(name + "_side", (cx, cy, 0.45), (w, d, 0.9), mat("ctr_side_" + side_col, side_col, 0.5, 0.2), 0.08),
                 box(name + "_top", (cx, cy, 0.93), (w + 0.1, d + 0.1, 0.08), mat("ctr_top_" + top_col, top_col, 0.3), 0.04)], name)


def scene():
    reset()
    # plataforma da estacao: piso redondo-retangular metalico com borda e luzes
    ground_poly("deck", rounded_rect_pts(0, 0, 23, 15, 3.0), 0.0, 0.8, top="#E9EEF7", side="#8C96B3")
    torus("deck_rim", (0, 0, 0.0), 1.0, 0.12, mat("deck_rim", "#5A6CFF", 0.4, 0.3), scale=(11.6, 7.6, 1))
    # piso de ladrilhos tingidos por equipe
    for i in range(12):
        for j in range(7):
            x = -9.9 + i * 1.8
            y = -5.4 + j * 1.8
            if abs(x) < 1.0:
                continue
            t = 0 if x < 0 else 1
            c = TEAM_LIGHT[t] if (i + j) % 2 == 0 else "#F4F7FF"
            box("ftile_%d_%d" % (i, j), (x, y, 0.07), (1.7, 1.7, 0.05), mat("ftile_" + c, c, 0.5), 0.04)
    # divisor central: bancada comprida (ninguem atravessa)
    counter("divider", 0, 0, 1.0, 12.6, "#FFFFFF", "#8C96B3")
    for k in range(5):
        sphere("divider_light_%d" % k, (0, -5 + k * 2.5, 1.02), 0.12, (1, 1, 0.6), mat("glow_gold", "#FFE94A", 0.2, emit="#FFE94A", emit_strength=2.5), 12, 8)
    # parede do fundo com janelas redondas mostrando o espaco
    box("back_wall", (0, 6.6, 1.8), (23.5, 0.5, 3.6), mat("wall_white", "#F4F7FF", 0.5, 0.1), 0.15)
    box("back_wall_band", (0, 6.32, 2.9), (23.5, 0.1, 0.25), mat("deck_rim", "#5A6CFF", 0.4, 0.3), 0.05)
    for k in range(7):
        x = -9 + k * 3
        torus("porthole_%d" % k, (x, 6.33, 1.9), 0.65, 0.12, mat("steel_dark", "#7D86A0", 0.4, 0.6), rot=(math.pi / 2, 0, 0))
        cyl("porthole_glass_%d" % k, (x, 6.36, 1.9), 0.62, 0.05, mat("space_glass", "#2A2F6A", 0.1, emit="#3A3F8A", emit_strength=0.4), 24, rot=(math.pi / 2, 0, 0))
        sphere("porthole_star_%d" % k, (x + 0.2, 6.3, 2.1), 0.06, (1, 1, 1), mat("star_glow", "#FFFFFF", 0.2, emit="#FFFFFF", emit_strength=3.0), 6, 4)
    # quadro de pedidos (moldura) acima do divisor
    box("board_frame", (0, 5.9, 3.3), (5.2, 0.2, 1.8), mat("board_frame", "#3A3550", 0.4, 0.5), 0.1)
    box("board_screen", (0, 5.78, 3.3), (4.9, 0.05, 1.55), mat("board_screen", "#1B1F4A", 0.2, emit="#1B1F4A", emit_strength=0.5), 0.05)
    text_mesh("board_title", "PEDIDOS", (0, 5.74, 4.32), 0.32, 0.04, mat("txt_cream", CREAM, 0.4), rot=(math.pi / 2, 0, 0))
    # dispensers e bancadas de montagem
    for t, sx in ((0, -1), (1, 1)):
        for k in range(5):
            dispenser("disp_%d_%d" % (t, k), sx * (1.9 + k * 1.7), 4.6, t, k)
        # estacao de montagem: bancada redonda com anel da equipe e travessa
        x, y = sx * 5.2, -2.6
        cyl("station_%d" % t, (x, y, 0.45), 1.05, 0.9, mat("steel", "#D8DEEA", 0.35, 0.5), 32, bevel=0.06)
        torus("station_ring_%d" % t, (x, y, 0.9), 1.02, 0.08, tmat(t))
        cyl("station_plate_%d" % t, (x, y, 0.95), 0.8, 0.06, mat("plate_white", "#FFFFFF", 0.3), 32, bevel=0.02)
        banner_post("banner_%d" % t, (sx * 10.4, 4.6, 0.05), t, 2.8)
        banner_post("banner_%d_b" % t, (sx * 10.4, -4.8, 0.05), t, 2.8)
        # forno/robo-chef decorativo no canto da frente
        x2 = sx * 9.6
        box("oven_%d" % t, (x2, -0.2, 0.6), (1.1, 1.2, 1.2), mat("steel", "#D8DEEA", 0.35, 0.5), 0.1)
        box("oven_door_%d" % t, (x2 - sx * 0.56, -0.2, 0.55), (0.04, 0.9, 0.7), mat("oven_glass", "#FFB23F", 0.2, emit="#FF8A2B", emit_strength=1.2), 0.03)
        cyl("oven_knob_%d" % t, (x2 - sx * 0.57, -0.2, 1.05), 0.07, 0.06, tmat(t), 12, rot=(0, math.pi / 2, 0))
        # prateleira de pratos
        for j in range(4):
            cyl("plate_stack_%d_%d" % (t, j), (sx * 9.6, 2.2, 0.1 + j * 0.07), 0.35, 0.05, mat("plate_white", "#FFFFFF", 0.3), 20)
    # planeta com anel e luas ao fundo (abaixo da estacao)
    sphere("planet", (6, 22, -6), 7.0, (1, 1, 1), mat("planet", "#FF8A5B", 0.6), 40, 24)
    torus("planet_ring", (6, 22, -6), 10.0, 0.5, mat("planet_ring", "#FFE1A8", 0.5), rot=(0.35, 0.2, 0), scale=(1, 1, 0.25))
    sphere("moon_a", (-14, 18, 2), 1.6, (1, 1, 1), mat("moon", "#C9D6FF", 0.7), 24, 16)
    sphere("moon_b", (-20, 8, -4), 0.9, (1, 1, 1), mat("moon_b", "#A88BEB", 0.7), 20, 12)
    # estrelas autoradas (posicoes fixas)
    stars = [(-18, 14, 6), (-12, 20, 9), (-4, 24, 8), (3, 25, 10), (14, 19, 8), (19, 12, 5), (-21, 2, 3), (21, 0, 2), (-16, -8, -2),
             (17, -9, -1), (-8, 26, 4), (10, 27, 3), (-24, 10, 0), (24, 6, 1)]
    for k, (x, y, z) in enumerate(stars):
        extrude_shape("star_%d" % k, star_points(4, 0.35, 0.1), 0.05, loc=(x, y, z), material=mat("star_glow", "#FFFFFF", 0.2, emit="#FFFFFF", emit_strength=3.0), rot=(math.pi / 2, 0, 0))
    # antenas e paineis solares nas laterais
    for sx in (-1, 1):
        box("solar_arm_%d" % sx, (sx * 13.2, 0, 0.0), (3.0, 0.2, 0.2), mat("steel_dark", "#7D86A0", 0.4, 0.6), 0.05)
        for j in range(3):
            box("solar_%d_%d" % (sx, j), (sx * 15.4, -2.2 + j * 2.2, 0.0), (2.4, 2.0, 0.08), mat("solar", "#2A3F9E", 0.2, 0.4), 0.04)
    finish()
    export_glb(os.path.join(OUT, "m15.glb"))


def ingredients():
    reset()
    for k in range(5):
        o = ingredient(k, k * 1.0, 0, 0, 1.0)
        set_origin(o, (k * 1.0, 0, 0))
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m15_ing.glb"))


scene()
ingredients()
