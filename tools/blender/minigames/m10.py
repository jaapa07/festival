"""m10 Pique-Neve: arena circular de gelo sobre um lago congelado, com bancos de neve, pinheiros nevados,
iglu e bonecos de neve na margem.
Saida: assets/minigames/m10/m10.glb
  - Disco central de gelo (raio 5.8, topo em y=0).
  - Anel externo (5.8..8.0) dividido em 8 pedacos dyn_ring_<k> (pivo no centro de cada pedaco) que racham no meio da partida.
Coordenadas de autoria em Godot via G(x, y, z).
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import *
from lib_props import *
from board_common import set_origin

OUT = os.path.join(ASSETS, "minigames", "m10")
R_IN = 5.8
R_OUT = 8.0


def G(x, y, z):
    return (x, -z, y)


reset()
ice = mat("ice", "#8FD8F5", 0.2, 0.05)
ice_side = mat("ice_side", "#3FA2D8", 0.2, 0.05)
ice_line = mat("ice_line", "#E9FBFF", 0.1, emit="#FFFFFF", emit_strength=0.3)
snow = mat("snow", "#FFFFFF", 0.85)
snow_shadow = mat("snow_blue", "#C9DCF5", 0.85)
wood = mat("wood", "#8A5A35", 0.7)

# disco central
cyl("ice_core", G(0, -0.45, 0), R_IN - 0.03, 0.9, ice, 64, bevel=0.08)
cyl("ice_core_under", G(0, -1.25, 0), R_IN - 0.4, 0.8, ice_side, 48, bevel=0.1)
# marcas no gelo: circulo central e riscos de patins
torus("ice_ring_mark", G(0, 0.005, 0), 2.0, 0.05, ice_line, seg=64, mseg=6, scale=(1, 1, 0.2))
torus("ice_ring_mark2", G(0, 0.005, 0), 4.2, 0.04, ice_line, seg=64, mseg=6, scale=(1, 1, 0.2))
extrude_shape("ice_snowflake", [(px, py) for px, py in star_points(6, 0.9, 0.35)], 0.01, loc=(0, 0, 0.004), material=mat("flake_mark", "#5FC2EE", 0.2))
for k, (a, r0, r1) in enumerate([(0.3, 1.2, 3.4), (1.9, 2.5, 4.9), (3.4, 0.8, 2.9), (4.6, 2.2, 5.0), (5.5, 3.0, 4.6)]):
    pts = [G(math.cos(a + t * 0.25) * (r0 + (r1 - r0) * t), 0.0, math.sin(a + t * 0.25) * (r0 + (r1 - r0) * t)) for t in (0, 0.33, 0.66, 1.0)]
    tube("skate_mark_%d" % k, pts, 0.025, ice_line, 6)

# anel externo em 8 pedacos (racham no meio da partida)
for k in range(8):
    a0 = k * math.pi / 4 + 0.012
    a1 = (k + 1) * math.pi / 4 - 0.012
    pts = []
    n = 10
    for j in range(n + 1):
        a = a0 + (a1 - a0) * j / n
        pts.append((math.cos(a) * R_OUT, -math.sin(a) * R_OUT))
    for j in range(n, -1, -1):
        a = a0 + (a1 - a0) * j / n
        pts.append((math.cos(a) * (R_IN + 0.03), -math.sin(a) * (R_IN + 0.03)))
    top = extrude_shape("ring_top_%d" % k, pts, 0.9, loc=(0, 0, -0.9), material=ice, bevel=0.06)
    # neve acumulada na borda de fora
    am = (a0 + a1) / 2
    lumps = [top]
    for j in range(3):
        a = a0 + (a1 - a0) * (j + 0.5) / 3
        lumps.append(sphere("ring_snow", G(math.cos(a) * (R_OUT - 0.25), 0.05, math.sin(a) * (R_OUT - 0.25)), 0.38, (1.2, 1.2, 0.45), snow, 12, 8))
    lumps.append(cone("ring_icicle", G(math.cos(am) * (R_OUT - 0.1), -1.2, math.sin(am) * (R_OUT - 0.1)), 0.18, 0.0, 0.7, ice_side, 8, rot=(math.pi, 0, 0)))
    o = join(lumps, "dyn_ring_%d" % k)
    set_origin(o, G(math.cos(am) * (R_IN + R_OUT) / 2, 0, math.sin(am) * (R_IN + R_OUT) / 2))

# lago escuro e margens nevadas
water_plane("lake", [(math.cos(a * math.pi / 24) * 30, math.sin(a * math.pi / 24) * 30) for a in range(48)], -1.3, "#1F4F9A")
shore = []
for k in range(24):
    a = k * math.pi / 12
    r = 15.5 + (k % 3) * 1.2
    shore.append((math.cos(a) * r, math.sin(a) * r))
ring_pts = shore
outer = [(math.cos(k * math.pi / 12) * 40, math.sin(k * math.pi / 12) * 40) for k in range(24)]
# margem: varios montes de neve formando uma praia redonda
for k in range(24):
    a = k * math.pi / 12
    r = 17.0 + (k % 3) * 1.0
    sphere("bank_%d" % k, G(math.cos(a) * r, -1.4, math.sin(a) * r), 3.2 + (k % 2) * 0.8, (1.4, 1.0, 0.55), snow if k % 2 else snow_shadow, 16, 10)
cyl("snowfield", G(0, -2.0, 0), 40, 1.2, snow, 48)
# pinheiros nevados
for i, (x, z, s) in enumerate([(-15, -12, 2.4), (-9, -17, 2.8), (0, -19, 2.2), (9, -17, 2.6), (15, -12, 2.4), (-19, -4, 2.2), (19, -3, 2.3), (-18, 6, 2.0), (18, 7, 2.0)]):
    tree("pine_%d" % i, G(x, -0.6, z), "pine", 2.6, leaf="#2E8B57", s=s)
    for j, hh in enumerate((1.3, 2.0, 2.6)):
        cone("pine_snow_%d_%d" % (i, j), G(x, -0.6 + hh * s * 0.62, z), (0.36 - j * 0.09) * s, 0.0, 0.22 * s, snow, 12)
# iglu
cx, cz = -12.5, -9.0
sphere("igloo", G(cx, -0.6, cz), 2.6, (1, 1, 0.8), snow, 24, 14)
cyl("igloo_door", G(cx + 1.6, -0.2, cz + 1.4), 0.9, 2.0, snow, 16, rot=(math.pi / 2, 0, -0.9))
cyl("igloo_hole", G(cx + 2.35, -0.2, cz + 2.05), 0.6, 0.3, mat("igloo_dark", "#24345A", 0.8), 16, rot=(math.pi / 2, 0, -0.9))
for k in range(3):
    torus("igloo_brick_%d" % k, G(cx, -0.1 + k * 0.6, cz), 2.45 - k * 0.45, 0.04, snow_shadow, seg=40, mseg=6)
# bonecos de neve com cachecol (originais)
for i, (x, z, c) in enumerate([(12.0, -9.5, "#FF4A5A"), (-14.5, 2.5, "#2F7BFF"), (14.0, 3.0, "#FFC83D")]):
    parts = [sphere("sm_b", G(x, 0.2, z), 1.0, (1, 1, 0.95), snow, 20, 12),
             sphere("sm_m", G(x, 1.6, z), 0.72, (1, 1, 1), snow, 18, 12),
             sphere("sm_h", G(x, 2.7, z), 0.52, (1, 1, 1), snow, 18, 12),
             torus("sm_scarf", G(x, 2.2, z), 0.5, 0.14, mat("scarf_" + c, c, 0.6), seg=24, mseg=8),
             cone("sm_nose", G(x, 2.75, z + 0.55), 0.09, 0.0, 0.45, mat("carrot", "#FF8A2B", 0.5), 10, rot=(math.pi / 2, 0, 0)),
             cyl("sm_hat", G(x, 3.3, z), 0.38, 0.5, mat("hat", "#3B3F55", 0.5), 16),
             cyl("sm_brim", G(x, 3.07, z), 0.55, 0.06, mat("hat", "#3B3F55", 0.5), 16)]
    for sx in (-1, 1):
        parts.append(sphere("sm_eye", G(x + sx * 0.17, 2.85, z + 0.45), 0.06, (1, 1, 1), mat("coal", "#2A2440", 0.5), 8, 6))
        parts.append(tube("sm_arm", [G(x + sx * 0.6, 1.7, z), G(x + sx * 1.3, 2.3, z), G(x + sx * 1.5, 2.6, z + 0.1)], 0.05, wood, 6))
    join(parts, "snowman_%d" % i)
# placa de madeira
box("sign_board", G(0, 1.4, -14.5), (6.5, 0.25, 1.6), wood, 0.12)
for sx in (-1, 1):
    cyl("sign_post_%d" % sx, G(sx * 2.6, -0.2, -14.5), 0.12, 3.0, wood, 10)
text_mesh("sign", "PIQUE-NEVE", G(0, 1.4, -14.35), 0.85, 0.12, snow, rot=(math.pi / 2, 0, 0))
sphere("sign_snow", G(0, 2.25, -14.5), 1.0, (3.2, 0.3, 0.25), snow, 16, 8)
merge_static()
uv_unwrap_all()
export_glb(os.path.join(OUT, "m10.glb"))
