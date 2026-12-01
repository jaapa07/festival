"""m12 Kart de Papelao: circuito de papelao montado no chao de madeira de um quarto de brinquedos.
Saidas:
  assets/minigames/m12/m12.glb    cenario (pista com paredes de papelao, turbos, largada xadrez e decoracao)
  assets/minigames/m12/kart.glb   kart de caixa de papelao (origem no chao, frente para -Z do Godot).
                                  Material kart_paint e tingido com a cor do jogador no Godot.
A linha central (TRACK), a largura e os turbos (PADS) sao os mesmos de scripts/minigames/games/m12_kart_papelao.gd.
Coordenadas de autoria em Godot via G(x, y, z).
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import bmesh
from lib import *
from lib_props import *

OUT = os.path.join(ASSETS, "minigames", "m12")

TRACK = [(0, 18), (-18, 18), (-28, 10), (-31, -3), (-23, -16), (-10, -18), (0, -12.5), (10, -18), (23, -18), (31, -8), (29, 5), (18, 13)]
SEG_SAMPLES = 12
WIDTH = 6.0
PADS = [(0.13, 0.0), (0.33, 1.4), (0.55, -1.4), (0.74, 0.0), (0.9, 1.2)]


def G(x, y, z):
    return (x, -z, y)


def catmull(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return tuple(0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2 + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3) for k in range(2))


def sample_track():
    n = len(TRACK)
    pts = []
    for i in range(n):
        p0, p1, p2, p3 = TRACK[(i - 1) % n], TRACK[i], TRACK[(i + 1) % n], TRACK[(i + 2) % n]
        for j in range(SEG_SAMPLES):
            pts.append(catmull(p0, p1, p2, p3, j / SEG_SAMPLES))
    return pts


PTS = sample_track()
N = len(PTS)
CUM = [0.0]
for i in range(N):
    a, b = PTS[i], PTS[(i + 1) % N]
    CUM.append(CUM[-1] + math.dist(a, b))
L = CUM[-1]


def tangent(i):
    a, b = PTS[(i - 1) % N], PTS[(i + 1) % N]
    dx, dz = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dz)
    return dx / d, dz / d


def normal(i):
    tx, tz = tangent(i)
    return -tz, tx   # esquerda/direita consistente com o Godot


def at_s(s):
    s = s % L
    for i in range(N):
        if CUM[i + 1] >= s:
            f = (s - CUM[i]) / (CUM[i + 1] - CUM[i])
            a, b = PTS[i], PTS[(i + 1) % N]
            return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f), i
    return PTS[0], 0


def strip(name, inner, outer, y, material):
    """Faixa fechada entre duas listas de pontos (x, z)."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    vi = [bm.verts.new(G(p[0], y, p[1])) for p in inner]
    vo = [bm.verts.new(G(p[0], y, p[1])) for p in outer]
    for i in range(len(inner)):
        j = (i + 1) % len(inner)
        try:
            bm.faces.new((vi[i], vi[j], vo[j], vo[i]))
        except ValueError:
            pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(material)
    return o


reset()
card = mat("cardboard", "#C99A5E", 0.85)
card_d = mat("cardboard_dark", "#A87A42", 0.85)
tape = mat("tape", "#FFF6E5", 0.6)
red = mat("wall_red", "#FF4A5A", 0.6)
white = mat("wall_white", "#FFF6E5", 0.6)
floor_m = mat("floor_wood", "#A8683A", 0.6)
floor_d = mat("floor_wood_d", "#94582F", 0.6)

# chao de tacos de madeira
for i in range(-9, 10):
    box("floor_board_%d" % i, G(i * 4.4, -0.35, 0), (4.3, 70, 0.5), floor_m if i % 2 == 0 else floor_d, 0.08)
# tapete redondo no meio da pista
cyl("rug", G(0, -0.08, 2.0), 9.0, 0.08, mat("rug", "#7EC8FF", 0.9), 48)
torus("rug_border", G(0, -0.04, 2.0), 9.0, 0.18, mat("rug_border", "#2F7BFF", 0.9), seg=64, mseg=8, scale=(1, 1, 0.4))
# pista: base de papelao, bordas mais escuras e faixas de fita
left = [(PTS[i][0] + normal(i)[0] * WIDTH / 2, PTS[i][1] + normal(i)[1] * WIDTH / 2) for i in range(N)]
right = [(PTS[i][0] - normal(i)[0] * WIDTH / 2, PTS[i][1] - normal(i)[1] * WIDTH / 2) for i in range(N)]
left_b = [(PTS[i][0] + normal(i)[0] * (WIDTH / 2 + 0.9), PTS[i][1] + normal(i)[1] * (WIDTH / 2 + 0.9)) for i in range(N)]
right_b = [(PTS[i][0] - normal(i)[0] * (WIDTH / 2 + 0.9), PTS[i][1] - normal(i)[1] * (WIDTH / 2 + 0.9)) for i in range(N)]
strip("road", left, right, 0.0, card)
strip("road_edge_l", left_b, left, -0.01, card_d)
strip("road_edge_r", right, right_b, -0.01, card_d)
# fita tracejada no centro e "ondulado" do papelao
for i in range(0, N, 3):
    a = PTS[i]
    tx, tz = tangent(i)
    ang = math.atan2(-tz, tx)
    box("tape_%d" % i, G(a[0], 0.01, a[1]), (1.1, 0.25, 0.02), tape, 0.0, rot=(0, 0, ang))
for i in range(1, N, 2):
    a = PTS[i]
    tx, tz = tangent(i)
    ang = math.atan2(-tz, tx) + math.pi / 2
    for side in (-1, 1):
        nx, nz = normal(i)
        c = (a[0] + nx * side * 1.8, a[1] + nz * side * 1.8)
        box("corr_%d_%d" % (i, side), G(c[0], 0.006, c[1]), (1.6, 0.05, 0.01), card_d, 0.0, rot=(0, 0, ang))
# muretas de papelao listradas nas duas bordas
for side, edge in ((1, left_b), (-1, right_b)):
    for i in range(N):
        a, b = edge[i], edge[(i + 1) % N]
        mx, mz = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        Lseg = math.dist(a, b) + 0.12
        ang = math.atan2(-(b[1] - a[1]), b[0] - a[0])
        box("wall_%d_%d" % (side, i), G(mx, 0.35, mz), (Lseg, 0.35, 0.7), red if (i // 2) % 2 == 0 else white, 0.08, rot=(0, 0, ang))
# largada/chegada xadrez em s = 0
p0 = PTS[0]
tx, tz = tangent(0)
nx, nz = normal(0)
for k in range(-6, 6):
    for r in range(2):
        c = (p0[0] + nx * (k + 0.5) * 0.5 + tx * (r - 0.5) * 0.5, p0[1] + nz * (k + 0.5) * 0.5 + tz * (r - 0.5) * 0.5)
        box("check_%d_%d" % (k, r), G(c[0], 0.012, c[1]), (0.5, 0.5, 0.02), mat("chk_w" if (k + r) % 2 == 0 else "chk_b", "#FFFFFF" if (k + r) % 2 == 0 else "#2A2440", 0.5), 0.0, rot=(0, 0, math.atan2(-tz, tx)))
# portico de largada feito de rolos de papel e caixa
for side in (-1, 1):
    c = (p0[0] + nx * side * (WIDTH / 2 + 1.6), p0[1] + nz * side * (WIDTH / 2 + 1.6))
    cyl("arch_roll_%d" % side, G(c[0], 2.2, c[1]), 0.6, 4.4, mat("roll", "#FFF6E5", 0.7), 24)
    cyl("arch_roll_core_%d" % side, G(c[0], 4.42, c[1]), 0.3, 0.06, card_d, 16)
box("arch_top", G(p0[0], 4.9, p0[1]), (WIDTH + 4.6, 1.0, 1.3), card, 0.15, rot=(0, 0, math.atan2(-nz, nx)))
text_mesh("arch_txt", "LARGADA", G(p0[0] + tx * 0.52, 4.9, p0[1] + tz * 0.52), 0.8, 0.08, mat("arch_txt", "#FF4A5A", 0.5), rot=(math.pi / 2, 0, math.atan2(-nz, nx)))
# turbos: setas brilhantes no chao
for k, (f, lat) in enumerate(PADS):
    (px, pz), i = at_s(f * L)
    tx, tz = tangent(i)
    nx, nz = normal(i)
    cx, cz = px + nx * lat, pz + nz * lat
    ang = math.atan2(-tz, tx)
    box("pad_base_%d" % k, G(cx, 0.02, cz), (2.6, 2.2, 0.04), mat("pad", "#2A2440", 0.4), 0.1, rot=(0, 0, ang))
    for j in range(3):
        o = (j - 1) * 0.7
        pts = [(-0.25, 0.75), (0.25, 0.75), (0.75, 0.0), (0.25, -0.75), (-0.25, -0.75), (0.25, 0.0)]
        rot_pts = []
        for (ux, uy) in pts:
            ux += o
            # ux ao longo da pista (tangente), uy ao longo da normal
            wx = cx + tx * ux + nx * uy
            wz = cz + tz * ux + nz * uy
            rot_pts.append((wx, -wz))
        extrude_shape("pad_arrow_%d_%d" % (k, j), rot_pts, 0.05, loc=(0, 0, 0.03), material=mat("pad_arrow", "#FFC83D", 0.3, emit="#FF8A2B", emit_strength=2.0))
# decoracao: lapis gigantes, copos de papel, blocos e caixas
for i, (x, z, rot, c) in enumerate([(-6, 6, 0.4, "#FF4A5A"), (6, 7, -0.6, "#2F7BFF"), (-14, -6, 1.2, "#2DBE6C")]):
    parts = [cyl("pencil_body", G(x, 0.5, z), 0.5, 7.0, mat("pencil_" + c, c, 0.5), 6, rot=(0, math.pi / 2, rot)),
             cone("pencil_tip", G(x + math.cos(rot) * 4.2, 0.5, z - math.sin(rot) * 4.2), 0.5, 0.0, 1.4, mat("pencil_wood", "#FFD9A0", 0.6), 6, rot=(0, math.pi / 2, rot))]
    join(parts, "pencil_%d" % i)
for i, (x, z, c) in enumerate([(14, 0, "#FF6BB5"), (-20, 2, "#FFC83D"), (40, 14, "#7DF9FF"), (-40, -12, "#2DBE6C")]):
    cone("cup_%d" % i, G(x, 1.6, z), 1.4, 1.9, 3.2, mat("cup_" + c, c, 0.5), 24)
    torus("cup_rim_%d" % i, G(x, 3.2, z), 1.9, 0.12, mat("cup_rim", "#FFFFFF", 0.5), seg=32)
for i, (x, z, s, c) in enumerate([(4, -1, 1.6, "#FF4A5A"), (5.8, -0.4, 1.2, "#FFC83D"), (4.8, -0.6, 1.0, "#2DBE6C"),
                                     (-38, 18, 2.4, "#2F7BFF"), (40, -22, 2.2, "#8A4FFF"), (-36, -24, 2.0, "#FF8A2B")]):
    y = s / 2 if i != 2 else 1.6 + 0.5
    box("block_%d" % i, G(x, y, z), (s, s, s), mat("block_" + c, c, 0.5), 0.12)
for i, (x, z, w, h) in enumerate([(-42, 0, 6, 5), (44, 2, 5, 6), (0, -30, 8, 4), (-20, -30, 5, 3), (24, 28, 7, 4)]):
    box("cbox_%d" % i, G(x, h / 2, z), (w, w * 0.8, h), card, 0.12)
    box("cbox_tape_%d" % i, G(x, h + 0.01, z), (w + 0.02, 0.6, 0.04), mat("brown_tape", "#E0B070", 0.4), 0.02)
merge_static()
uv_unwrap_all()
export_glb(os.path.join(OUT, "m12.glb"))

# ------------------------------------------------------------------ kart
reset()
card = mat("cardboard", "#C99A5E", 0.85)
card_d = mat("cardboard_dark", "#A87A42", 0.85)
paint = mat("kart_paint", "#FFFFFF", 0.5)
cap = mat("bottlecap", "#3B3F55", 0.4, 0.4)
parts = [box("k_body", G(0, 0.42, 0), (1.3, 1.9, 0.55), card, 0.06),
         box("k_inner", G(0, 0.62, 0.15), (1.0, 1.1, 0.25), card_d, 0.04),
         box("k_stripe", G(0, 0.5, -0.96), (1.31, 0.04, 0.22), paint, 0.02),
         box("k_stripe_l", G(-0.66, 0.5, 0), (0.04, 1.91, 0.22), paint, 0.02),
         box("k_stripe_r", G(0.66, 0.5, 0), (0.04, 1.91, 0.22), paint, 0.02),
         box("k_flap_front", G(0, 0.86, -0.75), (1.2, 0.45, 0.05), card, 0.02, rot=(math.radians(-35), 0, 0)),
         box("k_flap_l", G(-0.72, 0.82, 0.25), (0.05, 0.9, 0.4), card, 0.02, rot=(0, math.radians(-20), 0)),
         box("k_flap_r", G(0.72, 0.82, 0.25), (0.05, 0.9, 0.4), card, 0.02, rot=(0, math.radians(20), 0)),
         box("k_tape", G(0, 0.7, -0.95), (0.3, 0.05, 0.5), mat("brown_tape", "#E0B070", 0.4), 0.01),
         cyl("k_wheel_axle_f", G(0, 0.22, -0.62), 0.05, 1.5, card_d, 8, rot=(0, math.pi / 2, 0)),
         cyl("k_wheel_axle_b", G(0, 0.22, 0.62), 0.05, 1.5, card_d, 8, rot=(0, math.pi / 2, 0)),
         cyl("k_steer", G(0, 0.85, -0.35), 0.03, 0.5, mat("straw", "#FF6BB5", 0.4), 8, rot=(math.radians(-55), 0, 0)),
         torus("k_wheel_ring", G(0, 1.02, -0.5), 0.2, 0.04, mat("straw", "#FF6BB5", 0.4), rot=(math.radians(35), 0, 0), seg=20, mseg=6)]
for sx in (-1, 1):
    for sz in (-1, 1):
        parts.append(cyl("k_wheel", G(sx * 0.75, 0.24, sz * 0.62), 0.25, 0.16, cap, 20, rot=(0, math.pi / 2, 0), bevel=0.03))
        parts.append(cyl("k_wheel_hub", G(sx * 0.84, 0.24, sz * 0.62), 0.1, 0.02, paint, 12, rot=(0, math.pi / 2, 0)))
# canudo-escapamento atras
parts.append(cyl("k_exhaust", G(0.35, 0.45, 1.0), 0.08, 0.3, mat("straw", "#FF6BB5", 0.4), 10, rot=(math.pi / 2, 0, 0)))
join(parts, "kart")
uv_unwrap_all()
export_glb(os.path.join(OUT, "kart.glb"))
print("TRACK_LENGTH", L, "SAMPLES", N)
