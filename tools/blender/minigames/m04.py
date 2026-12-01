"""m04 Mosaico da Memoria: patio de um templo de mosaicos com um painel gigante de 4 simbolos.
Saida: assets/minigames/m04/m04.glb
Painel (Godot z=-5): dyn_sym_0 Sol (cima), dyn_sym_1 Folha (direita), dyn_sym_2 Gota (baixo), dyn_sym_3 Flor (esquerda).
Cada jogador p (Godot x = -4.5,-1.5,1.5,4.5) tem um mini-painel no chao: dyn_pad_<p>_<s> (mesma ordem).
Pivos no centro de cada peca. Blender y = -Godot z.
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import *
from lib_props import *
from board_common import set_origin

reset()
stone = mat("stone", "#F1D9A8", 0.75)
stone_d = mat("stone_dark", "#D9B27A", 0.75)
cream = mat("tile_cream", "#FFF6E5", 0.5)
SYM_COL = ["#FFC83D", "#2DBE6C", "#2F7BFF", "#FF4A5A"]


def symbol(kind, cx, cy, cz, s, col, front=-1):
    """Simbolo em relevo virado para -Y (frente) com escala s, centro (cx,cy,cz)."""
    m = mat("sym_" + col, col, 0.35)
    y = cy + front * 0.02
    parts = []
    if kind == 0:  # sol
        parts.append(cyl("sun_disc", (cx, y, cz), 0.22 * s, 0.1 * s, m, 24, rot=(math.pi / 2, 0, 0)))
        for k in range(8):
            a = k * math.pi / 4
            parts.append(cone("sun_ray", (cx + math.cos(a) * 0.34 * s, y, cz + math.sin(a) * 0.34 * s), 0.07 * s, 0.0, 0.14 * s, m, 8,
                              rot=(0, math.pi / 2 - a, 0)))
    elif kind == 1:  # folha
        parts.append(sphere("leaf", (cx, y, cz), 1, (0.36 * s, 0.06 * s, 0.2 * s), m, 20, 10, rot=(0, -0.6, 0)))
        parts.append(tube("leaf_vein", [(cx - 0.36 * s * 0.82, y + front * 0.05 * s, cz - 0.2 * s * 0.55), (cx + 0.3 * s * 0.82, y + front * 0.05 * s, cz + 0.3 * s * 0.55)], 0.018 * s, mat("vein", "#FFFFFF", 0.5)))
        parts.append(tube("leaf_stem", [(cx - 0.3 * s, y, cz - 0.2 * s), (cx - 0.42 * s, y, cz - 0.32 * s)], 0.025 * s, m))
    elif kind == 2:  # gota
        parts.append(sphere("drop_ball", (cx, y, cz - 0.08 * s), 0.22 * s, (1, 0.45, 1), m, 20, 12))
        parts.append(cone("drop_tip", (cx, y, cz + 0.16 * s), 0.19 * s, 0.0, 0.3 * s, m, 20, scale=(1, 0.45, 1)))
        parts.append(sphere("drop_shine", (cx - 0.07 * s, y + front * 0.08 * s, cz - 0.04 * s), 0.05 * s, (1, 0.5, 1.5), mat("shine", "#FFFFFF", 0.2), 8, 6))
    else:  # flor
        for k in range(5):
            a = k * 2 * math.pi / 5 + math.pi / 2
            parts.append(sphere("petal", (cx + math.cos(a) * 0.2 * s, y, cz + math.sin(a) * 0.2 * s), 0.14 * s, (1, 0.45, 1), m, 14, 8))
        parts.append(sphere("flower_c", (cx, y + front * 0.03 * s, cz), 0.11 * s, (1, 0.5, 1), mat("sym_center", "#FFC83D", 0.35), 12, 8))
    return parts


# ---------------------------------------------------------------- chao de mosaico
ground_disc("courtyard", (0, 0, 0), 13, 1.2, top="#E2C48E", side="#B98A52", verts=64)
tile_cols = ["#2F7BFF", "#FFC83D", "#FF4A5A", "#2DBE6C", "#8A4FFF", "#FFFFFF"]
for ring, (r, n, sz) in enumerate([(9.6, 52, 0.62), (10.4, 56, 0.55), (11.2, 60, 0.6)]):
    for k in range(n):
        a = k * 2 * math.pi / n
        col = tile_cols[(k + ring * 2) % len(tile_cols)] if ring != 1 else ("#FFF6E5" if k % 2 else "#5A3A22")
        box("mos_%d_%d" % (ring, k), (math.cos(a) * r, math.sin(a) * r, 0.07), (sz, sz, 0.06), mat("mos_" + col, col, 0.45), 0.02, rot=(0, 0, a + math.pi / 4))
# faixa central do patio (onde ficam os jogadores)
box("stage_strip", (0, -1.6, 0.05), (12.4, 3.4, 0.08), mat("strip", "#C99A62", 0.7), 0.06)
for k in range(13):
    col = tile_cols[k % 4]
    box("strip_tile_%d" % k, (-6.0 + k, -3.4, 0.09), (0.42, 0.42, 0.04), mat("mos_" + col, col, 0.45), 0.02, rot=(0, 0, math.pi / 4))

# ---------------------------------------------------------------- painel principal
PANEL_Y = 5.0
PANEL_Z = 3.6
box("panel_back", (0, PANEL_Y + 0.25, PANEL_Z), (5.0, 0.4, 4.6), stone, 0.18)
box("panel_frame_top", (0, PANEL_Y, PANEL_Z + 2.45), (5.6, 0.7, 0.5), stone_d, 0.15)
box("panel_frame_bot", (0, PANEL_Y, PANEL_Z - 2.45), (5.6, 0.7, 0.5), stone_d, 0.15)
for sx in (-1, 1):
    box("panel_frame_side", (sx * 2.65, PANEL_Y, PANEL_Z), (0.5, 0.7, 4.6), stone_d, 0.15)
    sphere("panel_gem", (sx * 2.65, PANEL_Y - 0.4, PANEL_Z + 2.45), 0.22, (1, 0.6, 1), mat("gem", "#8A4FFF", 0.2, emit="#B07CFF", emit_strength=1.0), 16, 10)
# frontao triangular
extrude_shape("panel_pediment", [(-3.1, 0), (3.1, 0), (0, 1.3)], 0.6, loc=(0, PANEL_Y + 0.3, PANEL_Z + 2.7), material=mat("terracotta", "#E8775A", 0.6), rot=(math.pi / 2, 0, 0), bevel=0.05)
# degraus ate o painel
for k in range(3):
    box("panel_step_%d" % k, (0, PANEL_Y - 0.9 + k * 0.35, 0.15 + k * 0.3), (5.8 - k * 0.4, 1.2, 0.3), stone if k % 2 == 0 else stone_d, 0.06)
SYM_POS = [(0, 1.15), (1.15, 0), (0, -1.15), (-1.15, 0)]
for s, (dx, dz) in enumerate(SYM_POS):
    cx, cz = dx, PANEL_Z + dz
    parts = [box("sym_base", (cx, PANEL_Y - 0.1, cz), (1.05, 0.25, 1.05), cream, 0.12),
             box("sym_border", (cx, PANEL_Y - 0.02, cz), (1.15, 0.2, 1.15), mat("sym_border_" + SYM_COL[s], SYM_COL[s], 0.5), 0.1)]
    parts += symbol(s, cx, PANEL_Y - 0.26, cz, 1.25, SYM_COL[s])
    o = join(parts, "dyn_sym_%d" % s)
    set_origin(o, (cx, PANEL_Y - 0.1, cz))
# centro do painel: olho de mosaico (losango)
box("panel_center", (0, PANEL_Y - 0.1, PANEL_Z), (0.6, 0.2, 0.6), mat("center_gem", "#FFF6E5", 0.3, emit="#FFE9A0", emit_strength=0.5), 0.1, rot=(0, math.pi / 4, 0))

# ---------------------------------------------------------------- mini-paineis dos jogadores
PAD = [(0, 0.55), (0.55, 0), (0, -0.55), (-0.55, 0)]   # (dx, dy blender) para cima/direita/baixo/esquerda
for p in range(4):
    px = -4.5 + p * 3.0
    py = -1.0          # Godot z = 1.0
    cyl("pad_base_%d" % p, (px, py, 0.08), 1.0, 0.12, stone_d, 32, bevel=0.03)
    for s, (dx, dy) in enumerate(PAD):
        cx, cy = px + dx, py + dy
        parts = [box("pad_tile", (cx, cy, 0.2), (0.48, 0.48, 0.14), cream, 0.05),
                 box("pad_border", (cx, cy, 0.16), (0.52, 0.52, 0.1), mat("sym_border_" + SYM_COL[s], SYM_COL[s], 0.5), 0.04)]
        # simbolo deitado sobre a peca (virado para cima, "topo" apontando para o painel)
        so = join(symbol(s, 0, 0, 0, 0.42, SYM_COL[s]), "pad_sym")
        set_origin(so, (0, 0, 0))
        so.rotation_euler = (-math.pi / 2, 0, 0)
        so.location = (cx, cy, 0.29)
        apply_all(so)
        parts.append(so)
        o = join(parts, "dyn_pad_%d_%d" % (p, s))
        set_origin(o, (cx, cy, 0.27))
    # pedestal onde o jogador fica
    cyl("ped_%d" % p, (px, -2.4, 0.06), 0.62, 0.12, mat("ped_ring", "#FFF6E5", 0.5), 32, bevel=0.03)

# ---------------------------------------------------------------- arquitetura do templo
def column(name, x, y, h=4.2):
    parts = [cyl(name + "_base", (x, y, 0.2), 0.55, 0.4, stone_d, 24, bevel=0.05),
             cyl(name + "_shaft", (x, y, 0.4 + h / 2), 0.38, h, stone, 20),
             cyl(name + "_cap", (x, y, 0.5 + h), 0.6, 0.3, stone_d, 24, bevel=0.05)]
    for k in range(8):
        a = k * math.pi / 4
        parts.append(cyl(name + "_flute", (x + math.cos(a) * 0.37, y + math.sin(a) * 0.37, 0.4 + h / 2), 0.05, h * 0.92, mat("stone_light", "#FFF0D0", 0.7), 8))
    parts.append(torus(name + "_band", (x, y, 0.4 + h * 0.75), 0.4, 0.05, mat("band_gold", "#FFC83D", 0.3, 0.5)))
    return join(parts, name)


for (x, y) in [(-8.5, 5.5), (-5.0, 7.5), (5.0, 7.5), (8.5, 5.5), (-10.5, 0.5), (10.5, 0.5)]:
    column("col_%d_%d" % (x, y), x, y)
# arquitrave ligando as colunas do fundo
for (a, b) in [((-8.5, 5.5), (-5.0, 7.5)), ((5.0, 7.5), (8.5, 5.5))]:
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    box("lintel", (mx, my, 5.05), (L + 1.0, 0.8, 0.5), stone_d, 0.1, rot=(0, 0, math.atan2(b[1] - a[1], b[0] - a[0])))
# muro do fundo com janelas em arco
box("back_wall", (0, 9.5, 2.2), (22, 0.8, 4.4), stone, 0.15)
for k in range(5):
    x = -8 + k * 4
    box("window_%d" % k, (x, 9.05, 2.4), (1.2, 0.2, 1.8), mat("window_sky", "#7EC8FF", 0.2, emit="#C9ECFF", emit_strength=0.4), 0.08)
    cyl("window_arch_%d" % k, (x, 9.05, 3.3), 0.6, 0.2, mat("window_sky", "#7EC8FF", 0.2, emit="#C9ECFF", emit_strength=0.4), 24, rot=(math.pi / 2, 0, 0))
for k in range(12):
    col = tile_cols[k % 4]
    box("wall_tile_%d" % k, (-10.0 + k * 1.82, 9.05, 0.6), (0.5, 0.15, 0.5), mat("mos_" + col, col, 0.45), 0.03, rot=(0, math.pi / 4, 0))

# estandartes nas colunas
for (x, y, c) in [(-5.0, 7.0, "#2F7BFF"), (5.0, 7.0, "#FF4A5A"), (-8.5, 5.0, "#2DBE6C"), (8.5, 5.0, "#FFC83D")]:
    join([box("banner", (x, y, 3.0), (0.9, 0.06, 1.8), mat("banner_" + c, c, 0.6), 0.02),
          extrude_shape("banner_tip", [(-0.45, 0), (0.45, 0), (0, -0.4)], 0.06, loc=(x, y + 0.03, 2.1), material=mat("banner_" + c, c, 0.6), rot=(math.pi / 2, 0, 0)),
          box("banner_rod", (x, y, 3.95), (1.1, 0.1, 0.1), mat("band_gold", "#FFC83D", 0.3, 0.5), 0.03)], "sway_banner_%d" % x)

# braseiros com chama
for (x, y) in [(-3.6, 4.0), (3.6, 4.0)]:
    cyl("brazier_leg_%d" % x, (x, y, 0.6), 0.12, 1.2, mat("bronze", "#B8763A", 0.35, 0.7), 12)
    cone("brazier_bowl_%d" % x, (x, y, 1.35), 0.25, 0.55, 0.4, mat("bronze", "#B8763A", 0.35, 0.7), 20)
    join([cone("flame_a", (x, y, 1.85), 0.35, 0.0, 0.8, mat("flame", "#FFB23F", 0.2, emit="#FF8A2B", emit_strength=3.0), 12),
          cone("flame_b", (x, y, 1.75), 0.2, 0.0, 0.5, mat("flame_in", "#FFE94A", 0.2, emit="#FFE94A", emit_strength=4.0), 10)], "glow_flame_%d" % x)

# vasos e plantas
for (x, y, c) in [(-11, -5, "#FF6BB5"), (11, -5, "#FFC83D"), (-7.5, -8.5, "#8A4FFF"), (7.5, -8.5, "#2F7BFF"), (-12, 4, "#FF4A5A"), (12, 4, "#2DBE6C")]:
    cyl("pot_%d_%d" % (x, y), (x, y, 0.4), 0.45, 0.8, mat("terracotta", "#E8775A", 0.6), 20, bevel=0.06)
    torus("pot_rim_%d_%d" % (x, y), (x, y, 0.8), 0.45, 0.06, mat("terracotta_d", "#C9654A", 0.6))
    bush("pot_plant_%d_%d" % (x, y), (x, y, 0.8), "#3FA535", 1.2, flowers=c)
for (x, y) in [(-15, 9), (15, 9), (-16, 2), (16, 1)]:
    tree("cypress_%d" % x, (x, y, 0), "pine", 3.6, leaf="#3FA535", s=1.3)
for i, (x, y, z, s) in enumerate([(-14, 25, 10, 2.2), (2, 30, 12, 2.6), (16, 26, 9, 2.0)]):
    cloud("cloud_%d" % i, (x, y, z), s)

merge_static()
uv_unwrap_all()
export_glb(os.path.join(ASSETS, "minigames", "m04", "m04.glb"))
