"""m03 Colheita Lunar: horta na superficie da lua, com crateras, arvores de frutas lunares e 4 cestos.
Saidas: assets/minigames/m03/m03.glb (cenario), fruta.glb (fruta lunar), fruta_dourada.glb (vale 3).
Area jogavel no Godot: x -9..9, z -6.5..6.5 (Blender y = -z). Cestos dyn_basket_<k> (pivo na base):
  0 fundo-esquerda, 1 fundo-direita, 2 frente-esquerda, 3 frente-direita.
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import *
from lib_props import *
from board_common import set_origin

OUT = os.path.join(ASSETS, "minigames", "m03")

# ------------------------------------------------------------------ cenario
reset()
ground_poly("moon_ground", rounded_rect_pts(0, 0, 23, 17, 3.0), 0.0, 1.6, top="#A99FD8", side="#6A5E9E")
ground_poly("moon_shelf", rounded_rect_pts(0, 5.5, 40, 30, 6.0), -0.9, 2.0, top="#8E84C4", side="#5A4E8E")

# crateras (aro baixo + fundo mais escuro), posicoes escolhidas a mao
rim = mat("crater_rim", "#C9C1EA", 0.9)
pit = mat("crater_pit", "#8A7FC0", 0.95)
for (x, y, r) in [(-3.5, 1.5, 1.1), (4.2, -2.0, 0.9), (0.5, 3.2, 0.7), (-5.0, -3.0, 0.8), (2.8, 2.6, 0.55), (-1.0, -3.6, 0.6),
                  (6.5, 1.0, 0.65), (-7.0, 1.6, 0.5)]:
    torus("crater_rim_%d_%d" % (x * 10, y * 10), (x, y, 0.03), r, 0.1, rim, scale=(1, 1, 0.35), seg=28, mseg=8)
    cyl("crater_pit_%d_%d" % (x * 10, y * 10), (x, y, 0.035), r - 0.05, 0.02, pit, 28)
for (x, y, r) in [(-15, 9, 2.0), (14, 12, 2.4), (-13, -8, 1.6), (16, 2, 1.4)]:
    torus("far_crater_%d" % x, (x, y, -0.85), r, 0.25, mat("crater_rim2", "#C9C1EA", 0.9), scale=(1, 1, 0.4), seg=32, mseg=8)

# pedrinhas luminosas marcando a borda da area
glow_stone = mat("glow_stone", "#9DF3FF", 0.3, emit="#9DF3FF", emit_strength=1.6)
pts = rounded_rect_pts(0, 0, 21.6, 15.6, 2.6, seg=3)
for k, (x, y) in enumerate(pts):
    sphere("edge_stone_%d" % k, (x, y, 0.08), 0.13, (1.2, 1, 0.6), glow_stone if k % 2 == 0 else mat("edge_stone_l", "#E8E2FF", 0.6), 8, 6)


def moon_tree(name, x, y, h, lean, fruit_col):
    parts = [tube(name + "_trunk", [(x, y, 0), (x + lean * 0.3, y, h * 0.45), (x + lean, y + 0.1, h * 0.85), (x + lean * 0.7, y, h)], 0.12, mat("moon_bark", "#6A4E9E", 0.7))]
    parts.append(sphere(name + "_crown", (x + lean * 0.7, y, h + 0.4), 0.85, (1.2, 1.1, 0.8), mat("moon_leaf", "#7FD8C9", 0.6), 18, 10))
    parts.append(sphere(name + "_crown2", (x + lean * 0.7 + 0.5, y - 0.2, h + 0.15), 0.55, (1, 1, 0.8), mat("moon_leaf2", "#5BBFB5", 0.6), 14, 8))
    for k in range(5):
        a = k * 1.25 + 0.3
        parts.append(sphere(name + "_fruit%d" % k, (x + lean * 0.7 + math.cos(a) * 0.85, y + math.sin(a) * 0.7, h + 0.05 - (k % 2) * 0.2), 0.13, (1, 1, 1.15),
                            mat("tree_fruit_" + fruit_col, fruit_col, 0.3, emit=fruit_col, emit_strength=1.8), 10, 8))
    return join(parts, name)


for (x, y, h, l, c) in [(-12.5, 4.5, 2.6, 0.5, "#9DF3FF"), (-13.5, -1.5, 2.2, -0.4, "#FFE27A"), (-12.2, -6.0, 2.4, 0.3, "#9DF3FF"),
                        (12.5, 5.0, 2.5, -0.5, "#FFE27A"), (13.2, -0.5, 2.8, 0.4, "#9DF3FF"), (12.4, -6.2, 2.1, -0.3, "#9DF3FF"),
                        (-6.5, 10.5, 2.8, 0.6, "#FFE27A"), (6.8, 10.8, 2.6, -0.6, "#9DF3FF")]:
    moon_tree("moontree_%d_%d" % (x, y), x, y, h, l, c)

# cristais lunares
for (x, y, s, c) in [(-10.5, 8.0, 1.0, "#B07CFF"), (10.0, 8.8, 1.2, "#7DF9FF"), (-11.0, -9.0, 0.9, "#7DF9FF"), (11.2, -9.2, 1.0, "#B07CFF"),
                     (-2.5, 10.0, 0.8, "#7DF9FF"), (3.0, 10.3, 0.9, "#B07CFF")]:
    parts = []
    for k, (dx, dy, hh, tilt) in enumerate([(0, 0, 1.4, 0), (0.35, 0.1, 0.9, 0.35), (-0.3, 0.15, 1.0, -0.3), (0.05, -0.3, 0.7, 0.2)]):
        parts.append(cone("crys%d" % k, (x + dx * s, y + dy * s, hh * s * 0.5 - 0.1), 0.22 * s, 0.0, hh * s, mat("crys_" + c, c, 0.15, emit=c, emit_strength=1.2), 6, rot=(tilt, tilt * 0.5, 0)))
    join(parts, "crystal_%d_%d" % (x, y))

# estufa-observatorio ao fundo
obs = [cyl("obs_base", (0, 11.5, 0.5), 2.6, 1.0, mat("obs_wall", "#FFF6E5", 0.6), 32, bevel=0.08),
       cyl("obs_band", (0, 11.5, 1.05), 2.65, 0.15, mat("obs_band", "#8A4FFF", 0.5), 32),
       box("obs_door", (0, 8.9, 0.45), (0.8, 0.12, 0.9), mat("obs_door", "#5A3A22", 0.6), 0.06)]
join(obs, "observatory")
sphere("obs_dome", (0, 11.5, 1.1), 2.45, (1, 1, 0.85), mat("obs_glass", "#C9F0FF", 0.05, emit="#9DE8FF", emit_strength=0.4, alpha=0.45), 32, 16)
join([cyl("tel_tube", (0.6, 11.0, 2.4), 0.25, 2.2, mat("tel", "#FFC83D", 0.3, 0.6), 16, rot=(0.6, 0.4, 0)),
      cyl("tel_lens", (1.15, 10.2, 3.2), 0.3, 0.1, mat("tel_lens", "#7DF9FF", 0.1, emit="#7DF9FF", emit_strength=1.5), 16, rot=(0.6, 0.4, 0))], "telescope")

# postes com lampada de lua crescente
for (x, y) in [(-10.5, 7.2), (10.5, 7.2), (-10.5, -7.4), (10.5, -7.4), (0, -8.6)]:
    iron = mat("lamp_iron", "#3A3550", 0.4, 0.6)
    parts = [cyl("lp_pole", (x, y, 1.0), 0.06, 2.0, iron, 10), cyl("lp_base", (x, y, 0.08), 0.18, 0.16, iron, 12)]
    parts.append(torus("lp_moon", (x, y, 2.3), 0.28, 0.09, mat("lp_glow", "#FFE94A", 0.2, emit="#FFE94A", emit_strength=3.0), rot=(math.pi / 2, 0, 0)))
    parts.append(box("lp_cut", (x + 0.12, y, 2.32), (0.3, 0.3, 0.42), iron, 0.05))
    join(parts, "lamp_%d_%d" % (x, y))

# cestos dos jogadores
BASKETS = [(-8.0, 5.5), (8.0, 5.5), (-8.0, -5.5), (8.0, -5.5)]
wick = mat("wicker", "#C98A4B", 0.8)
wick_d = mat("wicker_dark", "#8A5A35", 0.8)
for k, (x, y) in enumerate(BASKETS):
    parts = [cyl("bk_mat", (x, y, 0.03), 1.25, 0.06, mat("bk_mat", "#FFF6E5", 0.7), 32, bevel=0.02),
             cone("bk_body", (x, y, 0.38), 0.62, 0.78, 0.7, wick, 24)]
    for hz in (0.18, 0.42, 0.66):
        parts.append(torus("bk_band", (x, y, hz), 0.66 + hz * 0.22, 0.04, wick_d, seg=24, mseg=6))
    parts.append(torus("bk_rim", (x, y, 0.74), 0.8, 0.08, wick_d, seg=28, mseg=8))
    parts.append(cyl("bk_fill", (x, y, 0.62), 0.7, 0.06, mat("bk_inside", "#5A3A22", 0.9), 24))
    for sx in (-1, 1):
        parts.append(tube("bk_handle", [(x + sx * 0.8, y, 0.74), (x + sx * 0.55, y, 1.25), (x, y, 1.42), (x - sx * 0.0, y, 1.42)], 0.05, wick_d))
    o = join(parts, "dyn_basket_%d" % k)
    set_origin(o, (x, y, 0))

# ceu: planeta com aneis e astros distantes
join([sphere("planet", (-22, 45, 22), 7.0, (1, 1, 1), mat("planet", "#5FB8FF", 0.6), 32, 20),
      sphere("planet_land", (-24.5, 41, 24), 3.0, (1.3, 0.4, 0.9), mat("planet_land", "#2DBE6C", 0.7), 20, 12),
      torus("planet_ring", (-22, 45, 22), 10.5, 0.6, mat("planet_ring", "#FFC83D", 0.4, emit="#FFC83D", emit_strength=0.4), rot=(1.2, 0.3, 0), scale=(1, 1, 0.15), seg=64)], "spin_planet")
sphere("small_moon", (26, 50, 30), 2.2, (1, 1, 1), mat("small_moon", "#FF9EC8", 0.6, emit="#FF9EC8", emit_strength=0.3), 20, 12)
star = mat("star_glow", "#FFFFFF", 0.2, emit="#FFFFFF", emit_strength=4.0)
for k in range(46):
    a = k * 2.399
    r = 30 + (k * 7) % 25
    sphere("star_%d" % k, (math.cos(a) * r, 20 + abs(math.sin(a)) * r, 10 + (k * 13) % 30), 0.12 + (k % 3) * 0.05, (1, 1, 1), star, 6, 4)

merge_static()
uv_unwrap_all()
export_glb(os.path.join(OUT, "m03.glb"))


# ------------------------------------------------------------------ frutas
def fruit(path, body_col, leaf_col, glow):
    reset()
    b = mat("fruit_" + body_col, body_col, 0.25, emit=body_col, emit_strength=glow)
    parts = [sphere("fruit_body", (0, 0, 0.32), 0.3, (1, 1, 1.12), b, 24, 16),
             sphere("fruit_lobe_a", (0.13, 0, 0.42), 0.18, (1, 1, 1), b, 14, 10),
             sphere("fruit_lobe_b", (-0.13, 0, 0.42), 0.18, (1, 1, 1), b, 14, 10),
             sphere("fruit_shine", (-0.1, -0.22, 0.42), 0.06, (1, 0.5, 1.4), mat("fruit_shine", "#FFFFFF", 0.1, emit="#FFFFFF", emit_strength=2.0), 8, 6),
             cyl("fruit_stem", (0, 0, 0.7), 0.03, 0.16, mat("fruit_stem", "#6A4E9E", 0.7), 8)]
    lm = mat("fruit_leaf_" + leaf_col, leaf_col, 0.5)
    parts.append(sphere("leaf_a", (0.14, 0, 0.76), 1, (0.17, 0.07, 0.025), lm, 12, 6, rot=(0, -0.4, 0)))
    parts.append(sphere("leaf_b", (-0.12, 0.04, 0.74), 1, (0.13, 0.06, 0.025), lm, 12, 6, rot=(0, 0.5, 0.4)))
    join(parts, "fruit")
    uv_unwrap_all()
    export_glb(os.path.join(OUT, path))


fruit("fruta.glb", "#9DF3FF", "#2DBE6C", 1.4)
fruit("fruta_dourada.glb", "#FFC83D", "#FF6BB5", 2.2)
