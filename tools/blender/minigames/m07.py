"""m07 Pinball do Cometa: mesa de pinball cosmica octogonal com 4 gols (um por jogador).
Saidas:
  assets/minigames/m07/m07.glb      cenario (mesa, trilhos, gols, planetas-bumper dyn_bumper_<k>)
  assets/minigames/m07/flipper.glb  palheta (origem no pivo, aponta para +X do Godot)
  assets/minigames/m07/comet.glb    bola-cometa (raio 0.32, origem no centro)
Coordenadas de autoria: helper G(x, y, z) recebe coordenadas Godot e converte para Blender.
Mesa: area de jogo |x|,|z| <= 8, cantos chanfrados (octogono com vertices em 5/8). Gols em |u| < 2 no meio de cada lado.
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import *
from lib_props import *
from board_common import set_origin

OUT = os.path.join(ASSETS, "minigames", "m07")


def G(x, y, z):
    return (x, -z, y)


def g2(x, z):
    return (x, -z)


H = 8.0
OCT = [(5, 8), (8, 5), (8, -5), (5, -8), (-5, -8), (-8, -5), (-8, 5), (-5, 8)]


def octagon(scale_add):
    pts = []
    for (x, z) in OCT:
        k = 1.0 + scale_add / 8.0
        pts.append(g2(x * k, z * k))
    return pts


def side_frame(k):
    a = k * math.pi / 2
    n = (math.sin(a), math.cos(a))
    t = (math.cos(a), -math.sin(a))
    return n, t


def at(k, u, nn):
    n, t = side_frame(k)
    return (t[0] * u + n[0] * nn, t[1] * u + n[1] * nn)


# ------------------------------------------------------------------ cenario
reset()
navy = mat("table_navy", "#22285E", 0.6)
field = mat("field", "#2F3A8F", 0.45)
field2 = mat("field_ring", "#3E4CB0", 0.45)
rail = mat("rail_cream", "#FFF6E5", 0.4)
neon_p = mat("neon_pink", "#FF6BB5", 0.2, emit="#FF6BB5", emit_strength=2.5)
neon_c = mat("neon_cyan", "#7DF9FF", 0.2, emit="#7DF9FF", emit_strength=2.5)
gold = mat("gold", "#FFC83D", 0.3, 0.7)
starm = mat("star_y", "#FFE94A", 0.3, emit="#FFE94A", emit_strength=1.2)
pocket = mat("pocket", "#141033", 0.7)
purple = mat("purple", "#8A4FFF", 0.5)

# corpo da mesa e campo
extrude_shape("table_body", octagon(1.2), 1.4, loc=(0, 0, -1.45), material=navy, bevel=0.25)
extrude_shape("table_field", octagon(0.25), 0.1, loc=(0, 0, -0.1), material=field, bevel=0.04)
# aneis concentricos decorativos no campo
for r, m in ((6.2, field2), (3.6, field2)):
    torus("field_ring_%d" % int(r), G(0, 0.0, 0), r, 0.06, m, seg=64, mseg=6, scale=(1, 1, 0.3))
# estrelas e constelacoes coladas no campo (posicoes autorais)
STARS = [(-4.6, 1.2, 0.55), (4.4, -1.4, 0.5), (-1.3, -5.2, 0.45), (1.6, 5.4, 0.45), (-5.6, -3.0, 0.35), (5.8, 3.2, 0.35),
         (-2.6, 3.8, 0.3), (2.4, -3.6, 0.3), (0.0, 6.6, 0.3), (0.0, -6.6, 0.3), (6.6, 0.0, 0.3), (-6.6, 0.0, 0.3)]
for i, (x, z, s) in enumerate(STARS):
    extrude_shape("fstar_%d" % i, [(px + x, py - z) for px, py in star_points(5, s, s * 0.45)], 0.03, loc=(0, 0, 0.0), material=starm)
# luas e planetinhas pintados
for i, (x, z, r, c) in enumerate([(-3.6, -1.6, 0.5, "#FF8A2B"), (3.4, 1.8, 0.42, "#2DBE6C"), (-1.4, 2.6, 0.3, "#FF6BB5"), (1.8, -2.4, 0.34, "#7DF9FF")]):
    cyl("paint_planet_%d" % i, G(x, 0.005, z), r, 0.02, mat("paint_" + c, c, 0.5), 24)

# trilhos (bordas do octogono), interrompidos nos gols
def rail_seg(name, a, b, h=0.55):
    ax, az = a
    bx, bz = b
    L = math.hypot(bx - ax, bz - az)
    ang = math.atan2(-(bz - az), bx - ax)
    mx, mz = (ax + bx) / 2, (az + bz) / 2
    box(name, G(mx, h / 2, mz), (L, 0.36, h), rail, 0.12, rot=(0, 0, ang))
    box(name + "_neon", G(mx, h + 0.05, mz), (L, 0.12, 0.08), neon_p if "diag" in name else neon_c, 0.03, rot=(0, 0, ang))


for k in range(4):
    # lados com o vao do gol (|u|<2)
    for sgn in (-1, 1):
        a = at(k, sgn * 2.25, H + 0.18)
        b = at(k, sgn * 5.0, H + 0.18)
        rail_seg("rail_%d_%d" % (k, sgn), a, b)
    # diagonais dos cantos
    a = at(k, 5.0, H + 0.18)
    b = at((k + 1) % 4, -5.0, H + 0.18)
    rail_seg("rail_diag_%d" % k, a, b)
    # postes do gol (dourados) e bolsao escuro
    for sgn in (-1, 1):
        x, z = at(k, sgn * 2.05, H)
        cyl("post_%d_%d" % (k, sgn), G(x, 0.35, z), 0.25, 0.7, gold, 20, bevel=0.04)
        sphere("post_top_%d_%d" % (k, sgn), G(x, 0.78, z), 0.16, (1, 1, 1), neon_c, 12, 8)
    cx, cz = at(k, 0, H + 1.3)
    rot = -k * math.pi / 2
    box("pocket_%d" % k, G(cx, -0.12, cz), (4.6, 2.6, 0.2), pocket, 0.08, rot=(0, 0, rot))
    box("pocket_back_%d" % k, G(*(lambda p: (p[0], 0.25, p[1]))(at(k, 0, H + 2.7))), (5.0, 0.4, 0.8), purple, 0.12, rot=(0, 0, rot))
    for sgn in (-1, 1):
        px, pz = at(k, sgn * 2.45, H + 1.4)
        box("pocket_side_%d_%d" % (k, sgn), G(px, 0.25, pz), (0.4, 2.8, 0.8), purple, 0.12, rot=(0, 0, rot))
    # pedestal do jogador atras do gol
    px, pz = at(k, 0, H + 4.2)
    cyl("pedestal_%d" % k, G(px, -0.3, pz), 1.1, 0.6, mat("pedestal", "#5A3A8A", 0.5), 32, bevel=0.08)
    torus("pedestal_ring_%d" % k, G(px, 0.0, pz), 1.1, 0.06, gold, seg=40)

# ninho do cometa no centro (lancador)
cyl("nest_base", G(0, 0.02, 0), 1.25, 0.12, mat("nest", "#1A1640", 0.6), 40, bevel=0.04)
torus("nest_ring", G(0, 0.1, 0), 1.25, 0.09, gold, seg=48)
for i in range(8):
    a = i * math.pi / 4
    sphere("nest_light_%d" % i, G(math.cos(a) * 1.25, 0.2, math.sin(a) * 1.25), 0.11, (1, 1, 1), neon_p if i % 2 else neon_c, 10, 8)

# planetas-bumper (cada um e um objeto dyn_ com pivo no centro, para pulsar ao ser atingido)
BUMPERS = [(-3.2, -3.2, "#FF4A5A"), (3.2, -3.2, "#FFC83D"), (3.2, 3.2, "#2DBE6C"), (-3.2, 3.2, "#2F7BFF")]
for i, (x, z, c) in enumerate(BUMPERS):
    parts = [cyl("bump_base", G(x, 0.12, z), 0.85, 0.24, mat("bump_base", "#FFF6E5", 0.4), 32, bevel=0.05),
             sphere("bump_planet", G(x, 0.62, z), 0.62, (1, 1, 1), mat("planet_" + c, c, 0.35), 28, 18),
             torus("bump_ring", G(x, 0.66, z), 0.95, 0.07, mat("planet_ring", "#FFF6E5", 0.3, emit="#FFF6E5", emit_strength=0.6), rot=(0.35, 0.2, 0), seg=48),
             sphere("bump_crater1", G(x + 0.25, 0.95, z - 0.2), 0.14, (1, 1, 0.5), mat("crater_" + c, c, 0.6), 10, 6)]
    o = join(parts, "dyn_bumper_%d" % i)
    set_origin(o, G(x, 0, z))

# ilha flutuante sob a mesa + nuvens
ground_disc("island", G(0, -1.5, 0), 13.5, 2.2, top="#7E6BD8", side="#4A3A8A", verts=64)
for i, (x, z, s) in enumerate([(-15, -6, 2.0), (16, -8, 2.4), (-17, 7, 1.8), (15, 9, 2.2), (0, -19, 2.6), (-9, -17, 1.6), (10, -17, 1.8)]):
    cloud("cloud_%d" % i, G(x, -2.5 + (i % 3) * 0.6, z), s, "#E8DFFF")
# postes-luminaria nos 4 cantos (arcade)
for i, (x, z) in enumerate([(-9.6, -9.6), (9.6, -9.6), (9.6, 9.6), (-9.6, 9.6)]):
    cyl("corner_pole_%d" % i, G(x, 1.4, z), 0.16, 3.6, mat("pole", "#FFF6E5", 0.4), 16)
    sphere("corner_lamp_%d" % i, G(x, 3.4, z), 0.45, (1, 1, 1), neon_p if i % 2 else neon_c, 20, 12)
    torus("corner_lamp_ring_%d" % i, G(x, 3.4, z), 0.55, 0.05, gold, rot=(math.pi / 2, 0, 0))
# planetas distantes ao fundo
sphere("far_planet", G(-24, 14, -38), 6.0, (1, 1, 1), mat("far_planet", "#FF8A6B", 0.6), 32, 20)
torus("far_planet_ring", G(-24, 14, -38), 9.0, 0.35, mat("far_ring", "#FFD6A0", 0.5), rot=(1.2, 0.3, 0), seg=64)
sphere("far_moon", G(26, 18, -40), 3.2, (1, 1, 1), mat("far_moon", "#BFD7FF", 0.6), 28, 16)
# letreiro
text_mesh("sign", "COMETA", G(0, 2.2, -13.2), 1.6, 0.25, mat("sign", "#FFE94A", 0.3, emit="#FFC83D", emit_strength=1.5), rot=(math.pi / 2, 0, 0))
merge_static()
uv_unwrap_all()
export_glb(os.path.join(OUT, "m07.glb"))

# ------------------------------------------------------------------ palheta
reset()
paint = mat("flip_paint", "#FFFFFF", 0.35)
L = 3.7
parts = [cyl("flip_hub", G(0, 0.3, 0), 0.34, 0.5, mat("flip_hub", "#FFC83D", 0.3, 0.7), 24, bevel=0.05)]
# corpo afinando do pivo ate a ponta
body = []
for i in range(6):
    t = i / 5.0
    r = 0.3 - 0.12 * t
    body.append(cyl("flip_seg", G(t * (L - 0.2), 0.28, 0), r, 0.4, paint, 20, bevel=0.04))
parts += body
parts.append(box("flip_plate", G(L * 0.48, 0.28, 0), (L * 0.95, 0.38, 0.38), paint, 0.15))
parts.append(box("flip_stripe", G(L * 0.5, 0.49, 0), (L * 0.8, 0.12, 0.04), mat("flip_stripe", "#FFF6E5", 0.3, emit="#FFF6E5", emit_strength=0.8), 0.02))
join(parts, "flipper")
uv_unwrap_all()
export_glb(os.path.join(OUT, "flipper.glb"))

# ------------------------------------------------------------------ cometa
reset()
core = sphere("comet_core", G(0, 0, 0), 0.32, (1, 1, 1), mat("comet", "#FFF3B0", 0.2, emit="#FFD84A", emit_strength=2.5), 24, 16)
crust = []
for i, (x, y, z) in enumerate([(0.18, 0.18, 0.12), (-0.2, 0.1, 0.16), (0.05, -0.2, -0.2), (-0.12, 0.2, -0.16)]):
    crust.append(sphere("comet_rock", G(x, y, z), 0.11, (1, 1, 0.7), mat("comet_rock", "#FF9A3D", 0.5, emit="#FF6B2B", emit_strength=1.0), 10, 6))
join([core] + crust, "comet")
uv_unwrap_all()
export_glb(os.path.join(OUT, "comet.glb"))
