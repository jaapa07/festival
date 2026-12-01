"""m08 Panelaco: frigideira gigante sobre um fogao de brinquedo numa cozinha-diorama.
Saidas:
  assets/minigames/m08/m08.glb            cenario (frigideira com fundo em y=0, raio interno 7)
  assets/minigames/m08/<ingrediente>.glb  tomate, queijo, ovo, cenoura, pao, milho (dourado), pimenta
Coordenadas de autoria em Godot via G(x, y, z).
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import *
from lib_props import *
from board_common import set_origin

OUT = os.path.join(ASSETS, "minigames", "m08")


def G(x, y, z):
    return (x, -z, y)


# ------------------------------------------------------------------ cenario
reset()
iron = mat("pan_iron", "#3B3F55", 0.45, 0.4)
iron_in = mat("pan_inner", "#3A3F5C", 0.4, 0.3)
copper = mat("copper", "#E0844A", 0.35, 0.6)
wood = mat("handle_wood", "#B8753F", 0.6)
cream = mat("cream", "#FFF6E5", 0.5)
red = mat("stove_red", "#FF4A5A", 0.45)
tile_a = mat("tile_a", "#BFE8FF", 0.4)
tile_b = mat("tile_b", "#FFFFFF", 0.4)
counter = mat("counter", "#2DBE6C", 0.5)
counter_top = mat("counter_top", "#FFE9C4", 0.55)

# frigideira: fundo, parede curva e borda
cyl("pan_floor", G(0, -0.15, 0), 7.25, 0.3, iron_in, 64, bevel=0.05)
for k in range(5):
    r = 7.25 + k * 0.12
    torus("pan_wall_%d" % k, G(0, 0.1 + k * 0.16, 0), r, 0.16, iron, seg=72, mseg=10)
torus("pan_lip", G(0, 0.85, 0), 7.85, 0.2, copper, seg=72, mseg=12)
cyl("pan_under", G(0, -0.5, 0), 7.6, 0.5, iron, 64, bevel=0.12)
# marcas de grelha no fundo (sulcos claros)
for i in range(-3, 4):
    box("pan_groove_%d" % i, G(i * 1.8, 0.005, 0), (0.12, math.sqrt(max(0.1, 7.0 ** 2 - (i * 1.8) ** 2)) * 2 - 0.4, 0.02), mat("groove", "#55607F", 0.35, 0.3), 0.01)
# cabo
handle = [box("handle_neck", G(9.2, 0.6, -2.2), (3.2, 0.7, 0.5), iron, 0.15, rot=(0, 0, math.radians(25))),
          box("handle_grip", G(13.6, 0.9, -4.3), (6.0, 1.0, 0.8), wood, 0.35, rot=(0, 0, math.radians(25))),
          torus("handle_ring", G(16.9, 1.0, -5.85), 0.45, 0.12, copper, rot=(math.pi / 2, 0, math.radians(25)))]
for k in range(3):
    handle.append(cyl("handle_rivet_%d" % k, G(11.4 + k * 1.6, 1.42, -3.2 - k * 0.75), 0.12, 0.08, copper, 12))
join(handle, "pan_handle")

# fogao de brinquedo embaixo
box("stove_body", G(0, -3.2, 0), (18.5, 18.5, 4.6), cream, 0.6)
box("stove_top", G(0, -0.95, 0), (19.0, 19.0, 0.3), mat("stove_top", "#2B2D3F", 0.4, 0.3), 0.12)
# chamas da boca (dyn_ para tremular) — anel de gotas laranja sob a frigideira
flames = []
for k in range(16):
    a = k * math.pi / 8
    x, z = math.cos(a) * 6.2, math.sin(a) * 6.2
    flames.append(cone("flame_%d" % k, G(x, -0.85, z), 0.32, 0.0, 0.7, mat("flame", "#FFB23F", 0.2, emit="#FF7A2B", emit_strength=3.0), 12))
    flames.append(sphere("flame_core_%d" % k, G(x, -0.88, z), 0.22, (1, 1, 0.8), mat("flame_core", "#FFE94A", 0.2, emit="#FFE94A", emit_strength=3.0), 10, 6))
f = join(flames, "dyn_flames")
set_origin(f, G(0, -0.85, 0))
# botoes do fogao na frente
for k, c in enumerate(["#FF4A5A", "#FFC83D", "#2F7BFF", "#2DBE6C"]):
    x = -6 + k * 4
    cyl("knob_%d" % k, G(x, -2.4, 9.35), 0.75, 0.5, mat("knob_" + c, c, 0.4), 24, rot=(math.pi / 2, 0, 0), bevel=0.08)
    box("knob_tick_%d" % k, G(x, -2.0, 9.62), (0.14, 0.1, 0.5), cream, 0.03)
box("oven_door", G(0, -4.3, 9.27), (12, 0.2, 2.2), mat("oven_glass", "#2B2D3F", 0.2, 0.2), 0.3)
box("oven_handle", G(0, -3.0, 9.6), (8, 0.3, 0.3), copper, 0.12)

# bancada e parede de azulejos ao fundo
box("counter_l", G(-20, -3.3, -2), (20, 26, 4.8), counter, 0.5)
box("counter_r", G(20, -3.3, -2), (20, 26, 4.8), counter, 0.5)
box("counter_top_l", G(-20, -0.8, -2), (20.6, 26.6, 0.4), counter_top, 0.18)
box("counter_top_r", G(20, -0.8, -2), (20.6, 26.6, 0.4), counter_top, 0.18)
for i in range(-14, 15):
    for j in range(0, 9):
        box("tile_%d_%d" % (i, j), G(i * 2.0, -0.5 + j * 2.0, -15.2), (1.9, 0.2, 1.9), tile_a if (i + j) % 2 == 0 else tile_b, 0.1)
# prateleira com potes
box("shelf", G(-9, 9.0, -14.4), (12, 1.6, 0.3), wood, 0.08)
for k, (c, h) in enumerate([("#FF6B8A", 1.6), ("#FFC83D", 2.1), ("#7DF9FF", 1.4), ("#2DBE6C", 1.9), ("#B07CFF", 1.5)]):
    x = -13.5 + k * 2.2
    cyl("jar_%d" % k, G(x, 9.15 + h / 2, -14.4), 0.7, h, mat("jar_" + c, c, 0.3), 24, bevel=0.06)
    cyl("jar_lid_%d" % k, G(x, 9.15 + h + 0.15, -14.4), 0.75, 0.3, cream, 24, bevel=0.06)
# janela com cortinas
box("window_frame", G(10, 9.0, -14.9), (9, 0.5, 6), cream, 0.2)
box("window_glass", G(10, 9.0, -14.7), (8, 0.2, 5), mat("win_sky", "#9FE0FF", 0.1, emit="#C9ECFF", emit_strength=0.6), 0.05)
box("window_bar", G(10, 9.0, -14.55), (0.3, 0.2, 5), cream, 0.05)
for sx in (-1, 1):
    box("curtain_%d" % sx, G(10 + sx * 4.6, 9.3, -14.2), (1.6, 0.4, 6.4), mat("curtain", "#FF8A6B", 0.7), 0.3)
# utensilios gigantes de enfeite (espatula e batedor) apoiados na bancada
join([box("spat_blade", G(-14, 0.2, 6), (3.0, 4.0, 0.25), mat("spat", "#FF6BB5", 0.4), 0.3, rot=(0, 0, 0.5)),
      box("spat_handle", G(-16.5, 0.2, 9.8), (0.8, 6.0, 0.45), wood, 0.2, rot=(0, 0, 0.5))], "spatula")
whisk = [cyl("whisk_handle", G(15, 0.25, 7.5), 0.4, 5.0, wood, 16, rot=(math.pi / 2, 0, 0.9))]
for k in range(4):
    whisk.append(torus("whisk_loop_%d" % k, G(13.1, 0.4, 5.4), 1.3, 0.06, mat("steel", "#D8DCE8", 0.25, 0.8), rot=(0, math.pi / 2, k * math.pi / 4 + 0.9), scale=(1, 1, 1.6)))
join(whisk, "whisk")
# saleiro e pimenteiro
for sx, c in ((-1, "#FFFFFF"), (1, "#3B3F55")):
    cyl("shaker_%d" % sx, G(-12 + sx * 1.5, 1.2, -6), 0.8, 3.2, mat("shaker_" + c, c, 0.4), 24, bevel=0.1)
    sphere("shaker_top_%d" % sx, G(-12 + sx * 1.5, 2.8, -6), 0.8, (1, 1, 0.6), mat("steel", "#D8DCE8", 0.25, 0.8), 20, 10)
# tomates e folhas decorativos na bancada
for k, (x, z) in enumerate([(13, -6), (14.6, -4.8), (12.2, -4.2)]):
    sphere("deco_tomato_%d" % k, G(x, 0.55, z), 0.75, (1, 1, 0.85), mat("tomato", "#FF4A3A", 0.35), 20, 12)
    cone("deco_leaf_%d" % k, G(x, 1.2, z), 0.35, 0.0, 0.2, mat("leaf", "#2DBE6C", 0.5), 6)
merge_static()
uv_unwrap_all()
export_glb(os.path.join(OUT, "m08.glb"))


# ------------------------------------------------------------------ ingredientes (origem no centro)
def item(name, build):
    reset()
    parts = build()
    join(parts, name)
    uv_unwrap_all()
    export_glb(os.path.join(OUT, name + ".glb"))


item("tomato", lambda: [
    sphere("t_body", G(0, 0, 0), 0.5, (1, 0.85, 1), mat("tomato", "#FF4A3A", 0.3), 24, 16),
    extrude_shape("t_leaf", [(px, py) for px, py in star_points(5, 0.32, 0.1)], 0.06, loc=G(0, 0.42, 0), material=mat("leaf", "#2DBE6C", 0.5)),
    cyl("t_stem", G(0, 0.52, 0), 0.04, 0.16, mat("leaf", "#2DBE6C", 0.5), 8)])

item("cheese", lambda: [
    extrude_shape("c_wedge", [(-0.55, -0.35), (0.55, -0.35), (-0.55, 0.45)], 0.5, loc=G(0, -0.25, 0), material=mat("cheese", "#FFD23F", 0.5), bevel=0.06),
    sphere("c_hole1", G(-0.2, 0.0, 0.18), 0.1, (1, 1, 1), mat("cheese_hole", "#E5A92A", 0.6), 10, 8),
    sphere("c_hole2", G(0.1, 0.12, 0.05), 0.08, (1, 1, 1), mat("cheese_hole", "#E5A92A", 0.6), 10, 8),
    sphere("c_hole3", G(-0.35, 0.25, 0.0), 0.07, (1, 1, 1), mat("cheese_hole", "#E5A92A", 0.6), 10, 8)])

item("egg", lambda: [
    sphere("e_shell", G(0, 0, 0), 0.42, (0.85, 1.15, 0.85), mat("egg", "#FFF6E5", 0.4), 24, 16),
    sphere("e_spot", G(0.18, 0.15, 0.25), 0.08, (1, 1, 0.4), mat("egg_spot", "#F2D8B0", 0.5), 8, 6)])

item("carrot", lambda: [
    cone("ca_body", G(0, -0.1, 0), 0.24, 0.02, 0.95, mat("carrot", "#FF8A2B", 0.45), 16, rot=(math.pi, 0, 0)),
    cone("ca_leaf1", G(0.06, 0.55, 0), 0.08, 0.0, 0.4, mat("leaf", "#2DBE6C", 0.5), 6, rot=(0, 0.3, 0)),
    cone("ca_leaf2", G(-0.06, 0.55, 0), 0.08, 0.0, 0.4, mat("leaf", "#2DBE6C", 0.5), 6, rot=(0, -0.3, 0)),
    torus("ca_ring1", G(0, 0.1, 0), 0.2, 0.025, mat("carrot_d", "#E56A1A", 0.5), seg=16, mseg=6),
    torus("ca_ring2", G(0, -0.15, 0), 0.15, 0.022, mat("carrot_d", "#E56A1A", 0.5), seg=16, mseg=6)])

item("bread", lambda: [
    box("b_crumb", G(0, -0.05, 0), (0.75, 0.55, 0.4), mat("bread_in", "#FFE4A8", 0.7), 0.15),
    sphere("b_crust", G(0, 0.12, 0), 0.45, (0.95, 0.68, 0.55), mat("bread", "#D9893F", 0.6), 20, 12),
    box("b_cut1", G(-0.15, 0.36, 0), (0.06, 0.4, 0.05), mat("bread_in", "#FFE4A8", 0.7), 0.02),
    box("b_cut2", G(0.15, 0.36, 0), (0.06, 0.4, 0.05), mat("bread_in", "#FFE4A8", 0.7), 0.02)])

def corn():
    gold = mat("corn_gold", "#FFD23F", 0.25, 0.5, emit="#FFC83D", emit_strength=0.8)
    parts = [sphere("co_body", G(0, 0, 0), 0.3, (1, 1.8, 1), gold, 20, 14)]
    for k in range(8):
        a = k * math.pi / 4
        for j in range(4):
            parts.append(sphere("co_k", G(math.cos(a) * 0.27, -0.35 + j * 0.24, math.sin(a) * 0.27), 0.07, (1, 1, 1), gold, 8, 6))
    for sx in (-1, 1):
        parts.append(sphere("co_husk", G(sx * 0.22, -0.2, 0), 0.25, (0.45, 1.6, 0.6), mat("husk", "#7EDB5A", 0.5), 14, 10, rot=(0, sx * 0.3, 0)))
    parts.append(extrude_shape("co_star", [(px, py) for px, py in star_points(5, 0.22, 0.1)], 0.05, loc=G(0, 0.75, 0.0), material=mat("star_y", "#FFF6A0", 0.2, emit="#FFE94A", emit_strength=2.0), rot=(math.pi / 2, 0, 0)))
    return parts

item("corn", corn)

item("pepper", lambda: [
    tube("p_body", [G(0, 0.35, 0), G(0.12, 0.05, 0), G(0.08, -0.3, 0), G(-0.12, -0.55, 0)], 0.2, mat("pepper", "#E8202F", 0.25), 16),
    cyl("p_cap", G(0, 0.45, 0), 0.18, 0.12, mat("pepper_cap", "#2DBE6C", 0.5), 12),
    tube("p_stem", [G(0, 0.5, 0), G(0.05, 0.7, 0), G(0.18, 0.78, 0)], 0.05, mat("pepper_cap", "#2DBE6C", 0.5), 8),
    sphere("p_eye1", G(-0.08, 0.15, 0.17), 0.05, (1, 1, 1), mat("pepper_eye", "#FFFFFF", 0.3), 8, 6),
    sphere("p_eye2", G(0.1, 0.15, 0.17), 0.05, (1, 1, 1), mat("pepper_eye", "#FFFFFF", 0.3), 8, 6),
    box("p_brow1", G(-0.08, 0.24, 0.19), (0.1, 0.02, 0.025), mat("pepper_brow", "#3B1520", 0.5), 0.005, rot=(0, -0.4, 0)),
    box("p_brow2", G(0.1, 0.24, 0.19), (0.1, 0.02, 0.025), mat("pepper_brow", "#3B1520", 0.5), 0.005, rot=(0, 0.4, 0))])
