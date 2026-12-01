"""m02 Ponte de Espuma: lagoa de espuma ao entardecer com 61 plataformas hexagonais de espuma.
Saida: assets/minigames/m02/m02.glb
Objetos dyn_hex_<k> tem pivo no centro do topo (Godot z=0 e o topo). O Godot afunda cada um.
Objetos dyn_float_<k> (boias) recebem os jogadores que cairam na agua.
Grade hexagonal "flat-top" (anel 0..4), espacamento R=0.95, topo em z=0. Agua em z=-0.7.
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import *
from lib_props import *
from board_common import set_origin

reset()

R_LAYOUT = 0.95
TILE_R = 0.86
FOAM = [("#FF8FC0", "#E0609E"), ("#6FE8B8", "#2DBE8C"), ("#FFDC5A", "#E8A830"), ("#7FCBFF", "#3F8FE0"), ("#BE9CFF", "#8A5FE0")]
cream = mat("foam_cream", "#FFF6E5", 0.85)
bubble_m = mat("foam_bubble", "#FFFFFF", 0.4)


def hex_tile(name, cx, cy, cols):
    top_c, side_c = cols
    body = cyl(name + "_body", (cx, cy, -0.42), TILE_R, 0.84, mat("foam_side_" + side_c, side_c, 0.8), 6, bevel=0.1)
    top = cyl(name + "_top", (cx, cy, -0.02), TILE_R * 0.84, 0.08, mat("foam_top_" + top_c, top_c, 0.75), 6, bevel=0.03)
    parts = [body, top]
    # bolhinhas de espuma nos cantos (alternadas, desenho fixo)
    for k in (0, 2, 4):
        a = k * math.pi / 3
        parts.append(sphere(name + "_bub%d" % k, (cx + math.cos(a) * TILE_R * 0.78, cy + math.sin(a) * TILE_R * 0.78, -0.05), 0.11, (1, 1, 0.8), bubble_m, 10, 6))
    # faixa lateral de espuma mais clara
    parts.append(cyl(name + "_band", (cx, cy, -0.3), TILE_R + 0.015, 0.1, mat("foam_band", "#FFFFFF", 0.7), 6))
    o = join(parts, name)
    set_origin(o, (cx, cy, 0.0))
    return o


k = 0
for q in range(-4, 5):
    for r in range(-4, 5):
        s = -q - r
        if max(abs(q), abs(r), abs(s)) > 4:
            continue
        ring = max(abs(q), abs(r), abs(s))
        x = 1.5 * R_LAYOUT * q
        y = math.sqrt(3) * R_LAYOUT * (r + q / 2.0)
        hex_tile("dyn_hex_%d" % k, x, y, FOAM[(q + 2 * r) % len(FOAM)])
        k += 1
print("HEX TILES", k)

# agua da lagoa e fundo de areia
water_plane("lagoon", rounded_rect_pts(0, 6, 80, 70, 10), -0.7, "#7FE0F0")
box("lagoon_floor", (0, 6, -3.2), (80, 70, 0.4), mat("sand_floor", "#F3D9A8", 0.9), 0.0)

# boias de espectador (laterais, visiveis pela camera)
for i, (x, fy) in enumerate([(-7.6, 2.2), (7.6, 2.2), (-7.6, -1.6), (7.6, -1.6)]):
    parts = [torus("float_ring", (x, fy, -0.62), 0.55, 0.2, mat("float_red", "#FF4A5A", 0.4))]
    for a in range(4):
        ang = a * math.pi / 2
        parts.append(sphere("float_band", (x + math.cos(ang) * 0.55, fy + math.sin(ang) * 0.55, -0.62), 0.215, (1.0, 1.0, 1.0), mat("float_white", "#FFFFFF", 0.4), 12, 8))
    o = join(parts, "dyn_float_%d" % i)
    set_origin(o, (x, fy, -0.5))

# boias-poste ao redor da arena (marcam o limite)
for i in range(10):
    a = i * 2 * math.pi / 10 + 0.3
    x, y = math.cos(a) * 8.6, math.sin(a) * 8.6
    if y < -6.5 or any(math.hypot(x - fx, y - fy) < 2.0 for fx, fy in [(-7.6, 2.2), (7.6, 2.2), (-7.6, -1.6), (7.6, -1.6)]):
        continue
    parts = [cyl("buoy_base", (x, y, -0.5), 0.38, 0.6, mat("buoy_w", "#FFFFFF", 0.5), 16, bevel=0.06),
             cyl("buoy_band", (x, y, -0.35), 0.4, 0.16, mat("buoy_pink", "#FF6BB5", 0.5), 16),
             cone("buoy_top", (x, y, 0.15), 0.3, 0.08, 0.7, mat("buoy_pink", "#FF6BB5", 0.5), 16),
             sphere("buoy_lamp", (x, y, 0.6), 0.14, (1, 1, 1), mat("buoy_glow", "#FFE94A", 0.2, emit="#FFE94A", emit_strength=3.0), 12, 8)]
    join(parts, "sway_buoy_%d" % i)

# ilha do fundo: praia com cabanas, arvores de espuma e fonte
ground_poly("back_island", [(-16, 11), (-9, 9.2), (0, 8.6), (9, 9.2), (16, 11), (18, 16), (10, 19), (0, 20), (-10, 19), (-18, 16)], -0.2, 1.5, top="#F6DFA8", side="#E8C27A")
house("hut_a", (-9, 14, -0.2), 1.6, 1.4, 1.3, wall="#FFF1DC", roof="#FF6BB5", rot=0.15)
house("hut_b", (-5.5, 15.5, -0.2), 1.4, 1.2, 1.2, wall="#E8F7FF", roof="#2F7BFF", rot=0.05)
house("hut_c", (8.5, 14.2, -0.2), 1.6, 1.4, 1.3, wall="#FFF6E5", roof="#2DBE6C", rot=-0.12)
house("hut_d", (5.0, 16.0, -0.2), 1.3, 1.1, 1.1, wall="#FFE9F4", roof="#FFC83D", rot=-0.05, chimney=False)
for (x, y, c, s) in [(-13, 13, "#FFFFFF", 1.3), (-11.5, 16.5, "#FFD1E8", 1.1), (-2.8, 12.2, "#FFFFFF", 1.0), (2.8, 12.4, "#FFD1E8", 1.0),
                     (12.5, 12.8, "#FFFFFF", 1.3), (11.5, 16.8, "#D1F4FF", 1.1), (-7.5, 11.0, "#D1F4FF", 0.9), (7.2, 11.2, "#FFFFFF", 0.9)]:
    tree("foamtree_%d_%d" % (x, y), (x, y, -0.2), "round", 2.0, leaf=c, trunk="#C98A4B", s=s)
for (x, y) in [(-15, 11.5), (15, 11.5), (-4, 10), (4, 10.2), (0, 18.5)]:
    bush("shore_bush_%d" % x, (x, y, -0.2), "#8FF0C8", 1.2, flowers="#FF6BB5")

# fonte de espuma central (concha em camadas)
fparts = [cyl("fount_base", (0, 14.5, 0.1), 2.0, 0.6, mat("shell_pink", "#FFB3D1", 0.5), 32, bevel=0.1),
          cyl("fount_rim", (0, 14.5, 0.45), 1.8, 0.15, mat("foam_cream", "#FFF6E5", 0.85), 32),
          cyl("fount_col", (0, 14.5, 1.2), 0.35, 1.6, mat("shell_pink", "#FFB3D1", 0.5), 16),
          cyl("fount_bowl", (0, 14.5, 2.05), 1.1, 0.25, mat("shell_lilac", "#C9A8FF", 0.5), 24, bevel=0.06)]
for a in range(10):
    ang = a * 2 * math.pi / 10
    fparts.append(sphere("fount_scallop", (math.cos(ang) * 1.05, 14.5 + math.sin(ang) * 1.05, 2.12), 0.22, (1, 1, 0.6), mat("shell_lilac", "#C9A8FF", 0.5), 10, 6))
join(fparts, "foam_fountain")
join([sphere("fount_foam_a", (0, 14.5, 2.5), 0.7, (1, 1, 0.7), bubble_m, 18, 10),
      sphere("fount_foam_b", (0.35, 14.3, 2.9), 0.45, (1, 1, 0.9), bubble_m, 14, 8),
      sphere("fount_foam_c", (-0.3, 14.7, 3.1), 0.38, (1, 1, 0.9), bubble_m, 14, 8),
      sphere("fount_foam_d", (0, 14.5, 3.45), 0.3, (1, 1, 1), bubble_m, 12, 8)], "bob_fountain_foam")

# arco-iris atras da ilha (meio enterrado)
for i, c in enumerate(["#FF4A5A", "#FF8A2B", "#FFC83D", "#2DBE6C", "#2F7BFF", "#8A4FFF"]):
    torus("rainbow_%d" % i, (0, 23, -1.0), 13.0 - i * 0.55, 0.28, mat("rb_" + c, c, 0.4, emit=c, emit_strength=0.4), rot=(math.pi / 2, 0, 0), seg=64, mseg=10)

# rochas de coral rosa nas laterais
for (x, y, s, c) in [(-11, -2, 1.8, "#FF8FB8"), (-12.5, 2.5, 2.2, "#FFB3D1"), (-10.5, 6, 1.4, "#C9A8FF"), (11, -1.5, 1.9, "#FFB3D1"),
                     (12.8, 3.0, 2.3, "#FF8FB8"), (10.6, 6.4, 1.3, "#9ED8FF"), (-9.5, -6.5, 1.2, "#C9A8FF"), (9.6, -6.0, 1.3, "#FF8FB8")]:
    rock("coral_%d_%d" % (x, y), (x, y, -1.0), s, c)
    sphere("coral_foam_%d_%d" % (x, y), (x + 0.2, y, -0.2 + s * 0.35), 0.25 * s, (1.2, 1, 0.6), bubble_m, 12, 8)

# barquinhos e boias de borracha
sailboat("boat_a", (-14.5, 5, -0.75), 1.6, hull="#FF6BB5", sail="#FFF6E5")
sailboat("boat_b", (15, 7, -0.75), 1.5, hull="#2F7BFF", sail="#FFE27A")
for (x, y, c) in [(-8.2, 8.0, "#FFC83D"), (8.4, 8.4, "#2DBE6C"), (-13, -5, "#2F7BFF"), (13.5, -4.5, "#FF4A5A")]:
    parts = [torus("ring_%d" % x, (x, y, -0.66), 0.6, 0.22, mat("ring_" + c, c, 0.4))]
    for a in range(4):
        ang = a * math.pi / 2
        parts.append(sphere("ring_w", (x + math.cos(ang) * 0.6, y + math.sin(ang) * 0.6, -0.66), 0.225, (1.15, 1.15, 1.0), mat("float_white", "#FFFFFF", 0.4), 12, 8))
    join(parts, "sway_ring_%d" % int(x))

# bolhas gigantes de sabao flutuando
for i, (x, y, z, r) in enumerate([(-9, 3, 3.5, 0.9), (-6.5, 9, 5.0, 1.2), (7, 9.5, 4.5, 1.0), (10, 2, 3.2, 0.8), (-12, 9, 6, 1.4),
                                  (12.5, 10, 6.5, 1.3), (-3, 11, 6.5, 0.7), (3.5, 12, 7.2, 0.9)]):
    join([sphere("bubble_%d" % i, (x, y, z), r, (1, 1, 1), mat("soap_bubble", "#E8F7FF", 0.05, emit="#D8F0FF", emit_strength=0.3, alpha=0.35), 24, 16),
          sphere("bubble_hl_%d" % i, (x - r * 0.4, y - r * 0.5, z + r * 0.4), r * 0.18, (1, 1, 0.6), mat("bubble_hl", "#FFFFFF", 0.1, emit="#FFFFFF", emit_strength=1.0), 10, 6)],
         "bob_bubble_%d" % i)

for i, (x, y, z, s) in enumerate([(-16, 26, 9, 2.4), (-4, 30, 11, 2.0), (10, 28, 10, 2.6), (20, 24, 8, 1.8)]):
    cloud("cloud_%d" % i, (x, y, z), s, "#FFFFFF")

merge_static()
uv_unwrap_all()
export_glb(os.path.join(ASSETS, "minigames", "m02", "m02.glb"))
