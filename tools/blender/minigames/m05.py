"""m05 Torre de Caixas: cais do porto ao entardecer, 4 pilares no mar e um guindaste-portico.
Saidas: assets/minigames/m05/m05.glb, caixa_a.glb, caixa_b.glb, caixa_c.glb (pivo no centro da caixa).
Pilares (topo em Godot y=0) em x = -6.6, -2.2, 2.2, 6.6. Portico com viga em Godot y=12.
dyn_trolley_<k>: carrinho na viga (pivo no centro do carrinho). dyn_hook_<k>: garra (pivo no topo).
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import *
from lib_props import *
from board_common import set_origin

OUT = os.path.join(ASSETS, "minigames", "m05")
LANES = [-6.6, -2.2, 2.2, 6.6]
LANE_COL = ["#2F7BFF", "#FF4A5A", "#2DBE6C", "#FFC83D"]
BEAM_Z = 12.0

reset()
wood = mat("deck_wood", "#D9A066", 0.7)
wood_d = mat("deck_dark", "#A86B3C", 0.7)
stone = mat("pier_stone", "#B9B2C8", 0.85)
stone_d = mat("pier_stone_d", "#8E86A8", 0.85)
iron = mat("iron", "#3A3550", 0.4, 0.6)

# mar e fundo
water_plane("harbor", rounded_rect_pts(0, 10, 90, 70, 10), -4.5, "#3FB8D8")
box("sea_floor", (0, 10, -8), (90, 70, 0.4), mat("sea_floor", "#2B6C9B", 0.9), 0.0)

# pilares com deck
for k, x in enumerate(LANES):
    cyl("pillar_%d" % k, (x, 0, -3.4), 1.0, 6.2, stone, 20, bevel=0.06)
    for hz in (-5.6, -3.6, -1.6):
        cyl("pillar_ring_%d_%d" % (k, hz), (x, 0, hz), 1.05, 0.25, stone_d, 20)
    cyl("pillar_algae_%d" % k, (x, 0, -4.4), 1.04, 0.4, mat("algae", "#2E8B57", 0.8), 20)
    for j in range(5):
        box("deck_plank_%d_%d" % (k, j), (x, -1.04 + j * 0.52, -0.2), (2.7, 0.48, 0.4), wood if j % 2 == 0 else wood_d, 0.04)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl("deck_post_%d" % k, (x + sx * 1.25, sy * 1.25, -0.1), 0.12, 0.5, mat("post", "#7A4A2A", 0.7), 10)
    # faixa colorida de cada pista na frente do deck
    box("lane_band_%d" % k, (x, -1.36, -0.28), (2.75, 0.06, 0.22), mat("lane_" + LANE_COL[k], LANE_COL[k], 0.5), 0.02)
    # sacada do operador (onde o jogador fica) com alavanca
    box("balcony_%d" % k, (x, -2.25, -0.2), (1.5, 1.1, 0.4), wood_d, 0.05)
    for sx in (-1, 1):
        box("balcony_beam_%d" % k, (x + sx * 0.5, -1.55, -0.45), (0.16, 0.6, 0.2), mat("post", "#7A4A2A", 0.7), 0.03)
    box("console_%d" % k, (x + 0.48, -2.05, 0.35), (0.42, 0.42, 0.7), mat("console", "#5A6CFF", 0.5), 0.06)
    box("console_screen_%d" % k, (x + 0.48, -2.27, 0.55), (0.3, 0.04, 0.22), mat("console_glow", "#9DF3FF", 0.2, emit="#9DF3FF", emit_strength=1.2), 0.02)
    cyl("lever_%d" % k, (x + 0.48, -1.95, 0.9), 0.04, 0.45, iron, 8, rot=(0.4, 0, 0))
    sphere("lever_knob_%d" % k, (x + 0.48, -2.04, 1.12), 0.09, (1, 1, 1), mat("knob_" + LANE_COL[k], LANE_COL[k], 0.4), 12, 8)
    # boia salva-vidas pendurada
    torus("lifering_%d" % k, (x - 0.9, -1.38, -0.75), 0.28, 0.09, mat("float_red", "#FF4A5A", 0.4), rot=(math.pi / 2, 0, 0))

# portico do guindaste (amarelo e vermelho)
crane_y = mat("crane_yellow", "#FFC83D", 0.45, 0.2)
crane_r = mat("crane_red", "#FF4A5A", 0.45, 0.2)
for sx in (-1, 1):
    x = sx * 10.2
    for sy in (-1, 1):
        box("crane_leg_%d_%d" % (sx, sy), (x, sy * 1.1 + 2.2, BEAM_Z / 2 - 2.5), (0.5, 0.5, BEAM_Z + 4.6), crane_y, 0.08)
    for hz in range(0, 13, 3):
        box("crane_brace_%d_%d" % (sx, hz), (x, 2.2, hz - 1.5), (0.3, 2.6, 0.25), crane_r, 0.05)
    cyl("crane_foot_%d" % sx, (x, 2.2, -4.6), 1.6, 1.0, stone, 24, bevel=0.06)
    box("crane_cab_%d" % sx, (x, 2.2, BEAM_Z + 1.1), (1.6, 2.0, 1.4), crane_r, 0.12)
    box("crane_win_%d" % sx, (x, 1.18, BEAM_Z + 1.25), (1.0, 0.06, 0.6), mat("cab_glass", "#8FD8FF", 0.1, emit="#8FD8FF", emit_strength=0.3), 0.04)
for sy in (-1, 1):
    box("crane_beam_%d" % sy, (0, 2.2 + sy * 0.55, BEAM_Z + 0.25), (21.0, 0.35, 0.5), crane_y, 0.08)
box("crane_beam_top", (0, 2.2, BEAM_Z + 0.65), (21.0, 1.5, 0.25), crane_r, 0.06)
for k in range(14):
    x = -9.5 + k * 1.46
    box("crane_truss_%d" % k, (x, 2.2, BEAM_Z + 0.25), (0.12, 1.2, 0.12), crane_r, 0.02, rot=(0.6 if k % 2 else -0.6, 0, 0))

# carrinhos e garras
for k, x in enumerate(LANES):
    parts = [box("trolley_body", (x, 2.2, BEAM_Z - 0.3), (1.2, 1.4, 0.55), mat("trolley_" + LANE_COL[k], LANE_COL[k], 0.45, 0.2), 0.1)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(cyl("wheel", (x + sx * 0.4, 2.2 + sy * 0.55, BEAM_Z), 0.16, 0.12, iron, 12, rot=(math.pi / 2, 0, 0)))
    parts.append(cyl("reel", (x, 2.2, BEAM_Z - 0.65), 0.22, 0.9, iron, 14, rot=(0, math.pi / 2, 0)))
    o = join(parts, "dyn_trolley_%d" % k)
    set_origin(o, (x, 2.2, BEAM_Z - 0.3))
    # garra (o Godot coloca embaixo da corda)
    hp = [cyl("hook_top", (x, 0, 0.0), 0.18, 0.25, iron, 14),
          box("hook_bar", (x, 0, -0.2), (1.3, 0.22, 0.14), mat("hook_" + LANE_COL[k], LANE_COL[k], 0.45, 0.2), 0.04)]
    for sx in (-1, 1):
        hp.append(box("hook_claw", (x + sx * 0.6, 0, -0.45), (0.12, 0.22, 0.5), iron, 0.03))
        hp.append(box("hook_tip", (x + sx * 0.53, 0, -0.7), (0.22, 0.22, 0.1), iron, 0.03))
    ho = join(hp, "dyn_hook_%d" % k)
    set_origin(ho, (x, 0, 0.0))
    ho.location = (x, 2.0, 7.0)

# regua de altura atras das pistas
for k, x in enumerate([-4.4, 0.0, 4.4]):
    cyl("ruler_pole_%d" % k, (x, 2.0, 3.6), 0.1, 8.0, mat("ruler", "#FFF6E5", 0.5), 12)
    for h in range(1, 9):
        c = "#FF4A5A" if h % 2 else "#2F7BFF"
        box("ruler_tick_%d_%d" % (k, h), (x, 1.92, h - 0.4), (0.5, 0.08, 0.08), mat("tick_" + c, c, 0.5), 0.02)
        if k == 1:
            text_mesh("ruler_num_%d" % h, "%d" % h, (x + 0.55, 1.9, h - 0.4), 0.38, 0.04, mat("ruler_txt", "#5A3A22", 0.5), rot=(math.pi / 2, 0, 0))

# cais do fundo com armazens, guindastes pequenos, barris e farol
ground_poly("back_dock", [(-24, 9), (24, 9), (24, 16), (-24, 16)], 0.6, 5.0, top="#C9A87A", side="#8E86A8")
for k in range(16):
    box("dock_edge_%d" % k, (-22.5 + k * 3.0, 9.0, 0.55), (2.9, 0.3, 0.3), wood_d, 0.05)
for (x, c, r) in [(-14, "#FFF1DC", "#FF6B5A"), (-8.5, "#E8F7FF", "#2F7BFF"), (8.0, "#FFF6E5", "#2DBE6C"), (14.0, "#FFE9F4", "#8A4FFF")]:
    house("warehouse_%d" % x, (x, 12.5, 0.6), 4.0, 3.0, 2.6, wall=c, roof=r, chimney=False)
house("harbor_office", (0.5, 13.0, 0.6), 2.4, 2.0, 2.0, wall="#FFF6E5", roof="#FFC83D")
for (x, y) in [(-11, 10.2), (-10.3, 10.6), (5.0, 10.3), (11.0, 10.4), (11.6, 10.9), (-3.5, 10.4)]:
    barrel("barrel_%d_%d" % (x * 10, y * 10), (x, y, 0.6), 1.0, "#B87A4B")
for (x, y, s) in [(-6.0, 10.4, 1.4), (-5.2, 10.6, 1.0), (3.0, 10.6, 1.2), (16.5, 10.6, 1.3), (17.3, 10.4, 1.0)]:
    crate("stack_crate_%d" % (x * 10), (x, y, 0.6), s, rot=0.2)
lighthouse("lighthouse", (-19, 12.5, 0.6), 2.0)
for (x, y) in [(-17, 9.4), (-1, 9.4), (17, 9.4)]:
    lamp("dock_lamp_%d" % x, (x, y, 0.6), 2.0)
sailboat("sail_a", (-16, 4, -4.5), 2.0, hull="#2F7BFF", sail="#FFF6E5")
sailboat("sail_b", (16.5, 5, -4.5), 2.2, hull="#FF8A2B", sail="#FFFFFF")
for i, (x, y, z) in enumerate([(-8, 6, 13.5), (5, 8, 14.5), (13, 3, 12.5), (-14, 2, 11)]):
    gull("bob_gull_%d" % i, (x, y, z), 2.0)
for i, (x, y, z, s) in enumerate([(-20, 30, 14, 3.0), (-2, 34, 17, 3.4), (18, 30, 13, 2.8)]):
    cloud("cloud_%d" % i, (x, y, z), s, "#FFE9F4")
sphere("sunset_sun", (8, 60, 6), 6.0, (1, 1, 1), mat("sun_disc", "#FFB23F", 0.5, emit="#FF8A2B", emit_strength=2.0), 32, 16)

merge_static()
uv_unwrap_all()
export_glb(os.path.join(OUT, "m05.glb"))


# ------------------------------------------------------------------ caixas
def crate_glb(path, size, body, band, label):
    reset()
    w, d, h = size
    parts = [box("crate_body", (0, 0, 0), (w, d, h), mat("crate_" + body, body, 0.65), 0.06)]
    bm = mat("crate_band_" + band, band, 0.6)
    for sx in (-1, 1):
        parts.append(box("crate_slat", (sx * (w / 2 - 0.08), 0, 0), (0.12, d + 0.02, h + 0.02), bm, 0.03))
        parts.append(box("crate_slat_b", (0, sx * (d / 2 - 0.08), 0), (w + 0.02, 0.12, h + 0.02), bm, 0.03))
    # diagonal na frente e atras
    L = math.hypot(w - 0.2, h - 0.1)
    for sy in (-1, 1):
        parts.append(box("crate_diag", (0, sy * (d / 2 + 0.005), 0), (L, 0.05, 0.1), bm, 0.02, rot=(0, -math.atan2(h - 0.1, w - 0.2) * sy, 0)))
    parts.append(text_mesh("crate_mark", label, (0.0, -d / 2 - 0.035, h * 0.18), min(h, w) * 0.32, 0.03, mat("crate_mark", "#FFF6E5", 0.5), rot=(math.pi / 2, 0, 0)))
    join(parts, "crate")
    uv_unwrap_all()
    export_glb(os.path.join(OUT, path))


crate_glb("caixa_a.glb", (1.2, 1.2, 0.6), "#E8A25A", "#8A5A35", "*")
crate_glb("caixa_b.glb", (1.0, 1.0, 0.7), "#5FA8FF", "#2A4E8A", "+")
crate_glb("caixa_c.glb", (1.4, 1.0, 0.5), "#7FD86A", "#2E7D3A", "o")
