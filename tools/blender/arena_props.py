"""Props de cenario das arenas de minigame: arquibancada festiva (com bandeirolas) e torre de holofote.
Uso: blender -b -P tools/blender/arena_props.py
Saidas: assets/props/arena/bleacher.glb, assets/props/arena/light_tower.glb
Arquibancada: 6 m de largura, 3 degraus (degrau i: frente em y=i*0.8, altura (i+1)*0.5), frente virada para -Y.
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import bpy
from lib import *

OUT = os.path.join(ASSETS, "props", "arena")
W = 6.0
TIERS = 3
DEPTH = 0.8
RISE = 0.5


def save(name):
    uv_unwrap_all()
    export_glb(os.path.join(OUT, name + ".glb"))


def bleacher():
    reset()
    wood = mat("bl_wood", "#C98A55", 0.6)
    wood_dark = mat("bl_wood_dark", "#8A5A35", 0.65)
    white = mat("bl_white", "#FFF6E5", 0.45)
    seat_cols = [mat("bl_seat_r", "#FF4A5A", 0.4), mat("bl_seat_y", "#FFC83D", 0.4), mat("bl_seat_b", "#2F7BFF", 0.4)]
    gold = mat("bl_gold", "#FFC83D", 0.25, 0.85)
    parts = []
    for i in range(TIERS):
        h = (i + 1) * RISE
        y0 = i * DEPTH
        parts.append(box("tier%d" % i, (0, y0 + DEPTH / 2, h / 2), (W, DEPTH, h), wood, 0.03))
        # assento colorido na borda da frente do degrau
        parts.append(box("seat%d" % i, (0, y0 + 0.18, h + 0.05), (W - 0.1, 0.32, 0.1), seat_cols[i % 3], 0.03))
        # listras brancas na face da frente
        for k in range(6):
            parts.append(box("stripe%d_%d" % (i, k), (-W / 2 + 0.5 + k * 1.0, y0 - 0.005, h - RISE / 2), (0.5, 0.02, RISE * 0.7), white, 0.01))
    back_y = TIERS * DEPTH
    top = TIERS * RISE
    # encosto traseiro
    parts.append(box("back", (0, back_y + 0.06, top + 0.45), (W, 0.12, 0.9), wood_dark, 0.03))
    # laterais com corrimao
    for s in (-1, 1):
        x = s * (W / 2 + 0.06)
        parts.append(box("side%d" % s, (x, back_y / 2, top / 2 + 0.1), (0.12, back_y + 0.1, top + 0.2), wood_dark, 0.03))
        parts.append(tube("rail%d" % s, [(x, -0.1, 0.9), (x, back_y, top + 0.9)], 0.04, gold, 8))
    # mastros com flamulas nas pontas de tras
    flag_cols = ["#FF4A5A", "#2DBE6C", "#2F7BFF", "#B07CFF"]
    for n, s in enumerate((-1, 1)):
        x = s * (W / 2 - 0.15)
        parts.append(cyl("pole%d" % n, (x, back_y + 0.2, top + 1.6), 0.05, 3.2, white, 10))
        parts.append(sphere("pole_top%d" % n, (x, back_y + 0.2, top + 3.25), 0.1, (1, 1, 1), gold, 12, 8))
        parts.append(extrude_shape("pennant%d" % n, [(0, 0), (0.9, -0.22), (0, -0.45)], 0.03,
                                   loc=(x + 0.05 * s, back_y + 0.2, top + 3.05), material=mat("bl_flag%d" % n, flag_cols[n * 2], 0.45),
                                   rot=(math.pi / 2, 0, 0 if s > 0 else math.pi)))
    # varal de bandeirinhas entre os mastros (catenaria)
    pts = []
    n_flags = 11
    x0, x1 = -(W / 2 - 0.15), (W / 2 - 0.15)
    zt = top + 2.75
    for k in range(21):
        t = k / 20
        pts.append((x0 + (x1 - x0) * t, back_y + 0.2, zt - math.sin(t * math.pi) * 0.45))
    parts.append(tube("string", pts, 0.012, wood_dark, 6))
    for k in range(n_flags):
        t = (k + 0.5) / n_flags
        x = x0 + (x1 - x0) * t
        z = zt - math.sin(t * math.pi) * 0.45
        parts.append(extrude_shape("bunt%d" % k, [(-0.16, 0), (0.16, 0), (0, -0.34)], 0.015,
                                   loc=(x, back_y + 0.2, z), material=mat("bl_bunt%d" % (k % 4), flag_cols[k % 4], 0.45), rot=(math.pi / 2, 0, 0)))
    # toldo listrado sobre a fileira de tras
    for k in range(8):
        parts.append(box("awn%d" % k, (-W / 2 + W / 16 + k * W / 8, back_y - 0.35, top + 2.05), (W / 8, 1.0, 0.05),
                         seat_cols[0] if k % 2 == 0 else white, 0.01, rot=(math.radians(-14), 0, 0)))
    for k in range(8):
        parts.append(sphere("scal%d" % k, (-W / 2 + W / 16 + k * W / 8, back_y - 0.86, top + 1.93), 0.2, (1, 0.35, 0.6),
                            seat_cols[0] if k % 2 == 0 else white, 12, 8))
    for s in (-1, 1):
        parts.append(cyl("awn_post%d" % s, (s * (W / 2 - 0.1), back_y - 0.8, top + 1.0), 0.04, 1.95, white, 8))
    merge_static("bleacher")
    save("bleacher")


def light_tower():
    reset()
    metal = mat("lt_metal", "#5A6280", 0.4, 0.6)
    white = mat("lt_white", "#FFF6E5", 0.45)
    lamp = mat("lt_lamp", "#FFF6C8", 0.2, emit="#FFF2B3", emit_strength=3.0)
    red = mat("lt_red", "#FF4A5A", 0.4)
    parts = []
    # trelica de 3 pernas
    for k in range(3):
        a = k * math.tau / 3
        parts.append(tube("leg%d" % k, [(math.cos(a) * 0.55, math.sin(a) * 0.55, 0), (math.cos(a) * 0.18, math.sin(a) * 0.18, 5.6)], 0.06, metal, 8))
    for j in range(6):
        z = 0.5 + j * 0.85
        r = 0.55 - (z / 5.6) * 0.37
        pts = [(math.cos(k * math.tau / 3) * r, math.sin(k * math.tau / 3) * r, z) for k in range(4)]
        parts.append(tube("ring%d" % j, pts, 0.03, white if j % 2 else red, 6, closed_ends=False))
    # cabeca com 4 refletores virados para -Y
    parts.append(box("head", (0, 0, 5.9), (1.5, 0.35, 0.9), metal, 0.05))
    for k in range(4):
        x = -0.54 + (k % 2) * 1.08 * 1.0 if False else (-0.5 + (k % 2) * 1.0)
        z = 5.7 + (k // 2) * 0.42
        parts.append(cyl("lamp_case%d" % k, (x * 0.7, -0.2, z), 0.2, 0.15, white, 18, rot=(math.pi / 2, 0, 0)))
        parts.append(cyl("lamp%d" % k, (x * 0.7, -0.28, z), 0.16, 0.03, lamp, 18, rot=(math.pi / 2, 0, 0)))
    merge_static("light_tower")
    save("light_tower")


def castle_far():
    """Castelo do Festival simplificado para o horizonte das arenas (poucos materiais, frente -Y)."""
    reset()
    wall = mat("cf_wall", "#FFF0D8", 0.6)
    stone = mat("cf_stone", "#E8C9A0", 0.65)
    roof_a = mat("cf_roof_a", "#FF6FA8", 0.45)
    roof_b = mat("cf_roof_b", "#5BA8FF", 0.45)
    gold = mat("cf_gold", "#FFC83D", 0.3, 0.6)
    win = mat("cf_win", "#4A3A7A", 0.4, emit="#FFD27A", emit_strength=0.6)
    parts = []
    # muralha frontal com ameias
    parts.append(box("wall", (0, 0, 1.6), (9.0, 1.2, 3.2), wall, 0.08))
    for k in range(9):
        parts.append(box("crn%d" % k, (-4.0 + k * 1.0, 0, 3.45), (0.5, 1.25, 0.5), stone, 0.04))
    parts.append(cyl("gate", (0, -0.62, 1.0), 0.9, 0.1, stone, 20, rot=(math.pi / 2, 0, 0)))
    parts.append(box("gate_lo", (0, -0.62, 0.45), (1.8, 0.1, 0.9), win, 0.02))
    # torreoes nas pontas
    for sx, rm in ((-4.6, roof_a), (4.6, roof_b)):
        parts.append(cyl("tw%d" % sx, (sx, 0, 2.4), 1.0, 4.8, wall, 20))
        parts.append(cone("rf%d" % sx, (sx, 0, 5.8), 1.25, 0.0, 2.2, rm, 20))
        parts.append(box("tw_win%d" % sx, (sx, -0.98, 3.3), (0.35, 0.1, 0.7), win, 0.02))
        parts.append(tube("pole%d" % sx, [(sx, 0, 6.8), (sx, 0, 7.7)], 0.04, gold, 6))
        parts.append(box("flag%d" % sx, (sx + 0.35, 0, 7.45), (0.7, 0.04, 0.4), rm, 0.01))
    # torre central (donjon)
    parts.append(box("keep", (0, 1.6, 4.6), (4.2, 2.6, 6.0), wall, 0.1))
    for k in range(3):
        parts.append(box("keep_win%d" % k, (-1.2 + k * 1.2, 0.28, 5.4), (0.45, 0.1, 0.9), win, 0.02))
    parts.append(cyl("spire", (0, 1.6, 9.0), 1.3, 2.8, wall, 20))
    parts.append(cone("spire_roof", (0, 1.6, 11.6), 1.6, 0.0, 2.6, roof_b, 20))
    parts.append(sphere("orb", (0, 1.6, 13.05), 0.3, material=gold, seg=12, rings=8))
    for sx in (-1.9, 1.9):
        parts.append(cyl("turret%d" % sx, (sx, 2.6, 8.4), 0.55, 1.8, stone, 16))
        parts.append(cone("turret_roof%d" % sx, (sx, 2.6, 10.1), 0.75, 0.0, 1.6, roof_a, 16))
    merge_static("castle_far")
    save("castle_far")


os.makedirs(OUT, exist_ok=True)
castle_far()
bleacher()
light_tower()
print("ARENA PROPS OK")
