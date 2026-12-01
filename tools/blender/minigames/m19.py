"""m19 Guardiao da Ponte: ponte de tabuas sobre um desfiladeiro ao por do sol, com 5 fileiras de alcapoes.
Saidas:
  assets/minigames/m19/m19.glb       cenario estatico (penhascos, ponte com vaos dos alcapoes, torre do guardiao)
  assets/minigames/m19/m19_door.glb  uma folha de alcapao (pivo na dobradica, estende-se em +X ate 2.98 m)
Layout (Godot): ponte x -3..3, de z=0 ate z=-24. Fileiras de alcapao com 3.2 m de profundidade,
centros em z = -3.6, -8.0, -12.4, -16.8, -21.2 (Blender y = -z). Chegada em z <= -24.
Torre do guardiao em (7.2, 3.0, -12).
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import *
from lib_props import *
from board_common import set_origin

OUT = os.path.join(ASSETS, "minigames", "m19")
ROWS = [3.6 + k * 4.4 for k in range(5)]   # centros (Blender y)
ROW_D = 3.2
HALF_W = 3.0


def mesa(name, cx, cy, w, d, z_top, layers, cols):
    """Rocha em camadas (estilo mesa de desfiladeiro) com cantos arredondados."""
    parts = []
    z = z_top
    for k in range(layers):
        h = 1.3 + (k % 2) * 0.5
        shrink = (k % 3) * 0.25
        parts.append(box(name + "_l%d" % k, (cx + (0.2 if k % 2 else -0.15), cy, z - h / 2), (w - shrink, d - shrink * 0.6, h), mat("rock_" + cols[k % len(cols)], cols[k % len(cols)], 0.85), 0.25))
        z -= h
    return join(parts, name)


def build_scene():
    reset()
    rockc = ["#E07A4B", "#C65A3A", "#F0A065", "#B8503A"]
    # ---------------- penhascos de largada e chegada
    mesa("cliff_start", 0, -7.5, 26, 15, 0.0, 8, rockc)
    mesa("cliff_goal", 0, 31.5, 26, 15, 0.0, 8, ["#F0A065", "#E07A4B", "#B8503A", "#C65A3A"])
    # topo de terra batida + grama seca
    box("start_top", (0, -6.5, 0.0), (25.6, 13, 0.16), mat("dirt", "#E8C27A", 0.9), 0.06)
    box("goal_top", (0, 30.5, 0.0), (25.6, 13, 0.16), mat("dirt", "#E8C27A", 0.9), 0.06)
    # paredes do canion nas laterais (fora da area de jogo)
    for sx in (-1, 1):
        for k, (yy, w, h) in enumerate([(-2, 7, 3.0), (6, 6, 5.0), (13, 7, 2.5), (20, 6, 4.5), (27, 7, 3.5)]):
            mesa("wall_%d_%d" % (sx, k), sx * (16 + (k % 2) * 1.5), yy, w, 8, h, 9, rockc[k % 4:] + rockc[:k % 4])
    # rio la embaixo
    water_plane("river", rounded_rect_pts(0, 12, 22, 70, 4), -13.0, "#3FB8E8")
    for k, (x, y) in enumerate([(-6, 4), (5, 9), (-3, 15), (7, 21), (-8, 19), (2, 2)]):
        rock("river_rock_%d" % k, (x, y, -13.1), 2.4, "#9A6A55")
    # ---------------- ponte
    beam = mat("beam", "#7A4A2A", 0.7)
    plank_a = mat("plank_light", "#D9A066", 0.7)
    plank_b = mat("plank_dark", "#B98050", 0.7)
    iron = mat("iron", "#3A3550", 0.4, 0.6)
    for sx in (-1, 1):
        box("girder_%d" % sx, (sx * 3.25, 12, -0.32), (0.4, 24.6, 0.5), beam, 0.08)
        box("girder_low_%d" % sx, (sx * 3.25, 12, -1.2), (0.25, 24.0, 0.25), beam, 0.05)
    # trelicas sob a ponte
    for k in range(13):
        y = k * 2.0
        box("cross_%d" % k, (0, y, -0.75), (6.7, 0.18, 0.18), beam, 0.04)
        for sx in (-1, 1):
            box("strut_%d_%d" % (k, sx), (sx * 3.25, y + 1.0, -0.8), (0.14, 0.14, 1.1), beam, 0.03, rot=(0.6 * sx, 0, 0))
    # segmentos solidos de tabuas (entre as fileiras)
    solid = [(0.0, 2.0)]
    for k, c in enumerate(ROWS):
        a = c + ROW_D / 2
        b = (ROWS[k + 1] - ROW_D / 2) if k + 1 < len(ROWS) else 24.0
        solid.append((a, b))
    for si, (a, b) in enumerate(solid):
        n = max(1, int(round((b - a) / 0.5)))
        for i in range(n):
            y = a + (i + 0.5) * (b - a) / n
            box("plank_%d_%d" % (si, i), (0, y, -0.06), (6.3, (b - a) / n - 0.04, 0.12), plank_a if (i + si) % 2 == 0 else plank_b, 0.03)
    # molduras dos vaos de alcapao com faixas de perigo
    hz_y = mat("hazard_y", "#FFC83D", 0.5)
    hz_k = mat("hazard_k", "#3A2E3A", 0.5)
    for k, c in enumerate(ROWS):
        for sy in (-1, 1):
            y = c + sy * (ROW_D / 2 + 0.07)
            box("frame_%d_%d" % (k, sy), (0, y, -0.05), (6.5, 0.14, 0.14), iron, 0.03)
            for j in range(12):
                box("stripe_%d_%d_%d" % (k, sy, j), (-2.75 + j * 0.5, y - sy * 0.25, 0.005), (0.25, 0.28, 0.02), hz_y if j % 2 == 0 else hz_k, 0.0)
        # numero da fileira pintado na viga
        for sx in (-1, 1):
            text_mesh("rownum_%d_%d" % (k, sx), str(k + 1), (sx * 3.25, c, -0.05), 0.42, 0.04, mat("num", "#FFF6E5", 0.4), rot=(0, 0, 0))
            cyl("hinge_post_%d_%d" % (k, sx), (sx * 3.1, c, -0.1), 0.08, ROW_D, iron, 10, rot=(math.pi / 2, 0, 0))
    # corrimao: postes e cordas (laterais)
    rope = mat("rope", "#E8CFA0", 0.8)
    for sx in (-1, 1):
        pts = []
        for k in range(13):
            y = k * 2.0
            cyl("post_%d_%d" % (sx, k), (sx * 3.35, y, 0.45), 0.08, 1.1, beam, 8)
            sphere("post_cap_%d_%d" % (sx, k), (sx * 3.35, y, 1.02), 0.1, (1, 1, 1), mat("brass", "#E5B54A", 0.3, 0.8), 10, 8)
            pts.append((sx * 3.35, y, 0.95 - (0.15 if k % 2 else 0)))
        tube("rail_rope_%d" % sx, pts, 0.035, rope)
        # bandeirolas penduradas
        for k in range(12):
            col = ["#FF4A5A", "#FFC83D", "#2F7BFF", "#2DBE6C"][k % 4]
            extrude_shape("pennant_%d_%d" % (sx, k), [(-0.18, 0), (0.18, 0), (0, -0.35)], 0.02, loc=(sx * 3.4, k * 2.0 + 1.0, 0.85), material=mat("pen_" + col, col, 0.5), rot=(math.pi / 2, 0, math.pi / 2))
    # ---------------- torre do guardiao (lado direito)
    tx, ty = 7.2, 12.0
    mesa("tower_rock", tx, ty, 4.2, 4.2, 2.6, 12, rockc)
    cyl("tower_floor", (tx, ty, 2.75), 2.2, 0.3, mat("stone", "#D8C3A5", 0.8), 32, bevel=0.06)
    for k in range(10):
        a = k * math.pi / 5
        box("crenel_%d" % k, (tx + math.cos(a) * 2.0, ty + math.sin(a) * 2.0, 3.15), (0.5, 0.5, 0.5), mat("stone", "#D8C3A5", 0.8), 0.08, rot=(0, 0, a))
    # alavanca e painel de controle
    box("console", (tx - 1.2, ty, 3.3), (0.5, 1.4, 0.8), mat("console", "#5A3A6A", 0.5), 0.1)
    for k in range(5):
        sphere("console_btn_%d" % k, (tx - 1.48, ty - 0.5 + k * 0.25, 3.55), 0.08, (1, 1, 0.6), mat("btn_%d" % k, ["#FF4A5A", "#FFC83D", "#2DBE6C", "#2F7BFF", "#8A4FFF"][k], 0.3, emit=["#FF4A5A", "#FFC83D", "#2DBE6C", "#2F7BFF", "#8A4FFF"][k], emit_strength=1.5), 10, 8)
    cyl("lever_rod", (tx - 1.2, ty + 0.5, 3.95), 0.05, 0.9, iron, 8, rot=(0.4, 0, 0))
    sphere("lever_knob", (tx - 1.2, ty + 0.68, 4.38), 0.14, (1, 1, 1), mat("knob_red", "#FF4A5A", 0.3), 12, 8)
    # estandarte da torre
    cyl("tower_pole", (tx + 1.4, ty + 1.0, 4.6), 0.06, 3.6, beam, 8)
    extrude_shape("tower_flag", [(0, 0), (1.3, -0.3), (0, -0.8)], 0.03, loc=(tx + 1.4, ty + 1.0, 6.3), material=mat("flag_purple", "#8A4FFF", 0.5), rot=(math.pi / 2, 0, 0))
    # ---------------- arcos de largada e chegada
    def arch(name, y, col, label):
        parts = []
        for sx in (-1, 1):
            parts.append(cyl(name + "_col", (sx * 3.9, y, 1.5), 0.25, 3.0, mat("arch_col_" + col, col, 0.4), 16, bevel=0.03))
            parts.append(sphere(name + "_ball", (sx * 3.9, y, 3.15), 0.32, (1, 1, 1), mat("brass", "#E5B54A", 0.3, 0.8), 14, 10))
        parts.append(box(name + "_top", (0, y, 3.0), (8.3, 0.4, 0.7), mat("arch_top_" + col, col, 0.4), 0.12))
        parts.append(text_mesh(name + "_txt", label, (0, y - 0.22, 3.0), 0.55, 0.05, mat("arch_txt", "#FFFFFF", 0.4), rot=(math.pi / 2, 0, 0)))
        return join(parts, name)
    # largada: dois mastros com bandeiras (sem travessa, para nao tapar a camera)
    for sx in (-1, 1):
        flag_pole("start_flag_%d" % sx, (sx * 3.9, -0.6, 0.0), 2.6, "#2F7BFF")
        cyl("start_base_%d" % sx, (sx * 3.9, -0.6, 0.15), 0.3, 0.3, mat("brass", "#E5B54A", 0.3, 0.8), 16)
    box("start_sign", (-5.6, -1.5, 0.9), (1.8, 0.12, 0.8), mat("sign", "#2F7BFF", 0.5), 0.08, rot=(0, 0, 0.3))
    text_mesh("start_sign_txt", "PONTE", (-5.62, -1.6, 0.9), 0.38, 0.04, mat("arch_txt", "#FFFFFF", 0.4), rot=(math.pi / 2, 0, 0.3))
    cyl("start_sign_post", (-5.6, -1.4, 0.3), 0.06, 0.6, beam, 8)
    arch("arch_goal", 24.6, "#2DBE6C", "CHEGADA")
    for i in range(14):
        for j in range(2):
            box("check_%d_%d" % (i, j), (-3.25 + i * 0.5, 24.35 + j * 0.5, 0.09), (0.5, 0.5, 0.02), mat("chk_w" if (i + j) % 2 == 0 else "chk_b", "#FFFFFF" if (i + j) % 2 == 0 else "#2A2440", 0.5), 0.0)
    # ---------------- enfeites do deserto
    cact = mat("cactus", "#3FA56B", 0.6)
    for k, (x, y, s) in enumerate([(-7, -3, 1.0), (-10, -8, 1.3), (8.5, -4, 0.9), (-6.5, 28, 1.2), (9, 29, 1.0), (-11, 32, 0.8), (11.5, -9, 1.1)]):
        parts = [cyl("cac_b", (x, y, 0.8 * s), 0.28 * s, 1.6 * s, cact, 12, bevel=0.05),
                 sphere("cac_t", (x, y, 1.6 * s), 0.28 * s, (1, 1, 1), cact, 12, 8)]
        for sd in (-1, 1):
            parts.append(cyl("cac_arm", (x + sd * 0.42 * s, y, (0.9 + 0.2 * (sd > 0)) * s), 0.16 * s, 0.6 * s, cact, 10))
            parts.append(box("cac_link", (x + sd * 0.28 * s, y, (0.65 + 0.2 * (sd > 0)) * s), (0.35 * s, 0.26 * s, 0.22 * s), cact, 0.08))
        parts.append(sphere("cac_flower", (x, y, 1.9 * s), 0.11 * s, (1, 1, 0.6), mat("flower_pink", "#FF6BB5", 0.4), 10, 6))
        join(parts, "cactus_%d" % k)
    for k, (x, y) in enumerate([(-5, -2), (5, -2.5), (-9, -5), (6, 27), (-4.5, 27.5), (4.8, -6)]):
        rock("deco_rock_%d" % k, (x, y, 0.05), 1.0 + (k % 3) * 0.3, "#C98A6A")
        bush("deco_bush_%d" % k, (x + 1.2, y + 0.4, 0.05), "#8BBF4A", 0.9, ["#FFC83D", "#FF6BB5"][k % 2])
    for k, (x, y) in enumerate([(-4.6, -2.5), (4.6, -2.5), (-4.6, 26.5), (4.6, 26.5)]):
        lamp("lamp_%d" % k, (x, y, 0.05), 1.8, "#FFD27A")
    crate("crate_a", (-6, 1.0, 0.05), 1.2, 0.3)
    crate("crate_b", (-6.4, 2.0, 0.05), 1.0, -0.2)
    barrel("barrel_a", (6.0, 1.2, 0.05), 1.3, "#B87A4B")
    # baloes e sol ao fundo
    balloon("balloon_a", (-14, 46, 8), 2.2, "#FF4A5A", "#FFF6E5")
    balloon("balloon_b", (17, 52, 11), 2.6, "#2F7BFF", "#FFC83D")
    sphere("sun", (-6, 90, 9), 8.0, (1, 1, 1), mat("sun", "#FFD27A", 0.5, emit="#FFB25A", emit_strength=1.6), 24, 16)
    for k, (x, y, z, s) in enumerate([(-22, 60, 14, 3), (20, 70, 18, 3.5), (2, 80, 22, 4)]):
        cloud("cloud_%d" % k, (x, y, z), s, "#FFE3D0")
    merge_static()
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m19.glb"))


def build_door():
    reset()
    wood = mat("door_wood", "#C98A4B", 0.7)
    wood2 = mat("door_wood2", "#B07040", 0.7)
    iron = mat("iron", "#3A3550", 0.4, 0.6)
    parts = []
    n = 6
    for i in range(n):
        y = -ROW_D / 2 + (i + 0.5) * ROW_D / n
        parts.append(box("dp_%d" % i, (1.49, y, -0.07), (2.96, ROW_D / n - 0.03, 0.14), wood if i % 2 == 0 else wood2, 0.03))
    for x in (0.6, 2.3):
        parts.append(box("band", (x, 0, 0.005), (0.14, ROW_D - 0.08, 0.02), iron, 0.01))
        for yy in (-1.2, 0.0, 1.2):
            parts.append(sphere("rivet", (x, yy, 0.02), 0.04, (1, 1, 0.5), mat("brass", "#E5B54A", 0.3, 0.8), 8, 6))
    parts.append(box("tip", (2.86, 0, 0.0), (0.2, ROW_D - 0.06, 0.03), mat("door_tip", "#FF4A5A", 0.5), 0.01))
    for yy in (-1.1, 1.1):
        parts.append(cyl("hinge", (0.05, yy, -0.06), 0.07, 0.4, iron, 10, rot=(math.pi / 2, 0, 0)))
    d = join(parts, "door_leaf")
    set_origin(d, (0, 0, 0))
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m19_door.glb"))


build_scene()
build_door()
