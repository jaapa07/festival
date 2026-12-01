"""m11 Tiro ao Balao: barraca de tiro ao alvo numa feira sobre colinas, com roda-gigante e tendas ao fundo.
Saidas:
  assets/minigames/m11/m11.glb             cenario (balcao em z=0.5, jogadores atras dele em z=1.6; baloes sobem no plano z=-12)
  assets/minigames/m11/balloon_<cor>.glb   baloes red, blue, green, purple, gold (origem no centro do balao, raio ~0.6)
Coordenadas de autoria em Godot via G(x, y, z).
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import *
from lib_props import *

OUT = os.path.join(ASSETS, "minigames", "m11")


def G(x, y, z):
    return (x, -z, y)


reset()
wood = mat("wood", "#B8753F", 0.6)
cream = mat("cream", "#FFF6E5", 0.5)
red = mat("booth_red", "#FF4A5A", 0.5)
blue = mat("booth_blue", "#2F7BFF", 0.5)
gold = mat("gold", "#FFC83D", 0.3, 0.7)

# balcao da barraca com paineis listrados
box("counter_top", G(0, 1.15, 0.5), (23.0, 1.1, 0.2), wood, 0.08)
for i in range(-11, 11):
    box("counter_panel_%d" % i, G(i + 0.5, 0.5, 0.0), (0.98, 0.15, 1.1), red if i % 2 == 0 else cream, 0.05)
box("counter_base", G(0, 0.5, 0.6), (23.0, 0.9, 1.1), mat("counter_back", "#A86B3C", 0.6), 0.05)
box("floor", G(0, -0.1, 3.0), (24.0, 6.0, 0.2), mat("floor_planks", "#D9A066", 0.65), 0.05)
for i in range(-12, 12):
    box("floor_line_%d" % i, G(i + 0.5, 0.005, 3.0), (0.04, 6.0, 0.02), mat("floor_line", "#A86B3C", 0.6), 0.0)
# colunas e toldo listrado no alto (moldura do quadro)
for sx in (-1, 1):
    cyl("post_%d" % sx, G(sx * 11.6, 4.3, 0.5), 0.28, 8.8, cream, 20, bevel=0.04)
    sphere("post_top_%d" % sx, G(sx * 11.6, 8.8, 0.5), 0.4, (1, 1, 1), gold, 16, 10)
box("awning_beam", G(0, 8.6, 0.5), (24.0, 0.5, 0.45), wood, 0.1)
for i in range(-12, 12):
    c = red if i % 2 == 0 else cream
    box("awning_%d" % i, G(i + 0.5, 9.1, 1.4), (1.0, 2.2, 0.08), c, 0.02, rot=(math.radians(-24), 0, 0))
    sphere("awning_scallop_%d" % i, G(i + 0.5, 8.55, 2.4), 0.5, (1.0, 0.12, 0.55), c, 16, 8)
# lampadas no balcao
for i in range(-11, 12):
    sphere("bulb_%d" % i, G(i, 1.32, 0.0), 0.1, (1, 1, 1), mat("bulb", "#FFE94A", 0.2, emit="#FFE94A", emit_strength=2.5), 8, 6)

# colinas e ceu da feira ao fundo
ground_poly("hill_front", [(-40, 9.5), (40, 9.5), (40, 13), (-40, 13)], -0.4, 4.0, top="#5DCB4A", side="#E8C27A")
for i, (x, z, r, h, c) in enumerate([(-14, -9.5, 6.0, 0.8, "#5DCB4A"), (-4, -10.5, 5.0, 0.6, "#3FA535"), (7, -9.8, 6.5, 0.9, "#5DCB4A"), (17, -10.4, 5.5, 0.7, "#3FA535"),
                                        (-22, -26, 12.0, 4.0, "#7FD86A"), (0, -30, 14.0, 3.0, "#6CCB55"), (24, -27, 12.0, 5.0, "#7FD86A")]):
    sphere("hill_%d" % i, G(x, -1.5, z), r, (1.6, 0.9, 0.28 + h * 0.06), mat("hill_" + c, c, 0.8), 32, 16)
ground_disc("fairground", G(0, -1.2, -24), 40, 1.0, top="#8FD06A", side="#E8C27A")
# roda-gigante original (raios + cabines coloridas)
cx, cy, cz = 16.0, 9.0, -30.0
torus("wheel_rim", G(cx, cy, cz), 7.0, 0.22, mat("wheel", "#FF6BB5", 0.4), rot=(math.pi / 2, 0, 0), seg=64)
torus("wheel_rim2", G(cx, cy, cz), 6.4, 0.1, cream, rot=(math.pi / 2, 0, 0), seg=64)
for k in range(12):
    a = k * math.pi / 6
    tube("wheel_spoke_%d" % k, [G(cx, cy, cz), G(cx + math.cos(a) * 7.0, cy + math.sin(a) * 7.0, cz)], 0.08, cream, 6)
    gc = ["#FFC83D", "#2F7BFF", "#2DBE6C", "#FF4A5A"][k % 4]
    box("gondola_%d" % k, G(cx + math.cos(a) * 7.0, cy + math.sin(a) * 7.0 - 0.8, cz), (1.0, 1.0, 0.9), mat("gondola_" + gc, gc, 0.5), 0.2)
cyl("wheel_hub", G(cx, cy, cz), 0.8, 1.0, gold, 24, rot=(math.pi / 2, 0, 0))
for sx in (-1, 1):
    tube("wheel_leg_%d" % sx, [G(cx + sx * 5.0, -1.0, cz + 0.6), G(cx, cy, cz + 0.6)], 0.25, cream, 8)
# tendas listradas
for i, (x, z, c) in enumerate([(-15, -22, "#FF4A5A"), (-8, -26, "#2F7BFF"), (-21, -18, "#FFC83D")]):
    cyl("tent_body_%d" % i, G(x, 1.0, z), 2.6, 2.6, cream, 24)
    for k in range(8):
        cone("tent_roof_%d_%d" % (i, k), G(x, 3.3, z), 3.0, 0.0, 2.0, mat("tent_" + c, c, 0.5), 3, rot=(0, 0, k * math.pi / 4))
    cone("tent_roof_%d" % i, G(x, 3.3, z), 2.9, 0.0, 2.05, cream, 16)
    flag_pole("tent_flag_%d" % i, G(x, 4.2, z), 1.2, c)
for i, (x, y, z, s) in enumerate([(-18, 14, -26, 3.0), (-4, 16, -34, 3.5), (10, 18, -38, 2.6), (24, 13, -22, 2.2), (-26, 9, -20, 2.4)]):
    cloud("cloud_%d" % i, G(x, y, z), s)
for i, (x, y, z, c) in enumerate([(-19, 6, -20, "#FF6B8A"), (21, 7, -21, "#7DF9FF")]):
    balloon("bob_hotair_%d" % i, G(x, y, z), 1.6, a=c)
merge_static()
uv_unwrap_all()
export_glb(os.path.join(OUT, "m11.glb"))

# ------------------------------------------------------------------ baloes
COLS = {"red": ("#FF4A5A", "#FFB3BA"), "blue": ("#2F7BFF", "#A9C9FF"), "green": ("#2DBE6C", "#A8EBC4"),
        "purple": ("#8A4FFF", "#D4BFFF"), "gold": ("#FFC83D", "#FFF3B0")}
for name, (c, hi) in COLS.items():
    reset()
    shiny = name == "gold"
    m = mat("balloon_" + name, c, 0.2, 0.6 if shiny else 0.0, emit=c if shiny else None, emit_strength=0.6)
    parts = [sphere("bl_body", G(0, 0, 0), 0.6, (1, 1, 1.15), m, 28, 18),
             sphere("bl_shine", G(-0.22, 0.28, 0.42), 0.13, (1, 1.4, 0.5), mat("balloon_shine", "#FFFFFF", 0.1, emit="#FFFFFF", emit_strength=0.6), 10, 8),
             cone("bl_knot", G(0, -0.74, 0), 0.12, 0.03, 0.18, m, 12),
             tube("bl_string", [G(0, -0.82, 0), G(0.08, -1.2, 0), G(-0.06, -1.6, 0), G(0.04, -2.0, 0)], 0.015, mat("string", "#FFF6E5", 0.6), 6)]
    if shiny:
        for k in range(5):
            a = k * 2 * math.pi / 5
            parts.append(sphere("bl_gem", G(math.cos(a) * 0.62, 0.05, math.sin(a) * 0.62), 0.07, (1, 1, 1), mat("gem", "#FFFFFF", 0.1, emit="#FFF6A0", emit_strength=2.0), 8, 6))
        parts.append(torus("bl_band", G(0, 0.05, 0), 0.62, 0.03, mat("band", "#FFF3B0", 0.2, 0.8)))
    join(parts, "balloon_" + name)
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "balloon_%s.glb" % name))
