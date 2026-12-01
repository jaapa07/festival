"""m26 Pula-Corda Gigante: picadeiro de circo-oficina com tapete de pulo listrado, arquibancadas,
holofotes e cortinas; dois robos-tambor giram uma corda gigante.
Saidas:
  assets/minigames/m26/m26.glb          cenario (picadeiro de raio 12, topo em y=0; tapete x -3.8..3.8, z -0.8..0.8;
                                        banco dos eliminados em z=3.4)
  assets/minigames/m26/m26_robot_a.glb  robo-tambor turquesa (origem no chao, olha para Godot +Z)
  assets/minigames/m26/m26_robot_b.glb  robo-tambor rosa
                                        partes moveis: dyn_crank (pivo no cubo da manivela, gira no eixo Godot Z local;
                                        o punho fica 1.2 m acima do cubo), dyn_head (pivo no pescoco)
  assets/minigames/m26/m26_rope.glb     corda (origem no eixo de giro; perfil r(x) = 3.05 - 0.02686 x^2 para cima,
                                        x de -8.3 a 8.3; robos em x = +-10.35). O Godot gira em rotation.x.
Coordenadas de autoria em Godot via G(x, y, z).
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import *
from lib_props import *
from board_common import set_origin

OUT = os.path.join(ASSETS, "minigames", "m26")
ROPE_R = 3.05
ROPE_K = 0.02686
HAND_X = 8.3


def G(x, y, z):
    return (x, -z, y)


def build_scene():
    reset()
    sand = mat("ring_sand", "#E8B878", 0.9)
    red = mat("ring_red", "#FF4A5A", 0.5)
    cream = mat("ring_cream", "#FFF6E5", 0.5)
    gold = mat("gold", "#FFC83D", 0.3, 0.6)
    navy = mat("navy", "#2A2440", 0.6)
    # ---------------- picadeiro
    cyl("arena_floor_base", G(0, -0.62, 0), 26.0, 1.0, mat("floor_wood", "#B87A4B", 0.8), 64)
    cyl("ring_floor", G(0, -0.06, 0), 12.0, 0.12, sand, 72, bevel=0.03)
    for k in range(28):
        a = k * math.tau / 28
        box("ring_wall_%d" % k, G(math.cos(a) * 12.3, 0.35, math.sin(a) * 12.3), (0.6, 2.75, 0.7), red if k % 2 == 0 else cream, 0.12, rot=(0, 0, -a))
    torus("ring_wall_top", G(0, 0.72, 0), 12.3, 0.16, gold, seg=96, mseg=10)
    # estrelas pintadas no chao de areia
    for k, (x, z, s, c) in enumerate([(-6, -5, 0.9, "#FFC83D"), (6.5, -4.5, 0.8, "#FF8AD8"), (-5.5, 4.5, 0.7, "#7EC8FF"), (5.8, 5.2, 0.9, "#2DBE6C")]):
        st = extrude_shape("floor_star_%d" % k, star_points(5, s, s * 0.45), 0.02, loc=(0, 0, 0), material=mat("fstar_" + c, c, 0.6))
        st.location = G(x, 0.0, z)
        apply_all(st)
    # ---------------- tapete de pulo (listras)
    box("mat_base", G(0, 0.02, 0), (8.2, 2.2, 0.08), navy, 0.04)
    cols = ["#FF4A5A", "#FFC83D", "#2DBE6C", "#2F7BFF", "#8A4FFF", "#FF8A2B", "#FF8AD8", "#27C4B0"]
    for k in range(8):
        x = -3.5 + k
        box("mat_stripe_%d" % k, G(x, 0.07, 0), (0.98, 1.95, 0.05), mat("mat_" + cols[k], cols[k], 0.6), 0.03)
    for sz in (-1, 1):
        box("mat_edge_%d" % sz, G(0, 0.09, sz * 1.0), (8.2, 0.12, 0.06), cream, 0.02)
    # trilhas da corda (marcas de giro) nas laterais do tapete
    for sx in (-1, 1):
        torus("crank_mark_%d" % sx, G(sx * 5.6, 0.01, 0), 1.0, 0.04, mat("mark", "#E2C48E", 0.8), seg=48, mseg=6, scale=(1, 1, 0.3))
    # ---------------- pedestais dos robos
    for sx in (-1, 1):
        cyl("pedestal_%d" % sx, G(sx * 10.35, 0.15, 0), 1.9, 0.3, mat("ped", "#3A3550", 0.4, 0.4), 32, bevel=0.06)
        torus("pedestal_rim_%d" % sx, G(sx * 10.35, 0.3, 0), 1.9, 0.07, gold, seg=48)
        for k in range(8):
            a = k * math.tau / 8
            sphere("ped_bulb_%d_%d" % (sx, k), G(sx * 10.35 + math.cos(a) * 1.75, 0.35, math.sin(a) * 1.75), 0.08, (1, 1, 1), mat("bulb", "#FFF59A", 0.2, emit="#FFE94A", emit_strength=4.0), 8, 6)
    # ---------------- banco dos eliminados (frente)
    for k, x in enumerate((-2.6, 2.6)):
        box("bench_seat_%d" % k, G(x, 0.45, 3.5), (2.8, 0.6, 0.12), mat("bench", "#B87A4B", 0.7), 0.04)
        for sx in (-1, 1):
            box("bench_leg_%d_%d" % (k, sx), G(x + sx * 1.2, 0.2, 3.5), (0.12, 0.5, 0.4), navy, 0.03)
    # ---------------- arquibancadas no fundo e laterais
    for row in range(5):
        r = 14.0 + row * 1.1
        h = 0.6 + row * 0.75
        for k in range(14):
            a = math.pi + 0.18 + k * (math.pi - 0.36) / 13
            c = ["#2F7BFF", "#FF4A5A", "#FFC83D", "#2DBE6C"][(k + row) % 4]
            box("seat_%d_%d" % (row, k), G(math.cos(a) * r, h, math.sin(a) * r), (2.2, 0.9, 0.5), mat("seat_" + c, c, 0.6), 0.1, rot=(0, 0, -a + math.pi / 2))
    box("stand_back", G(0, 3.5, -20.5), (40, 1.0, 7.0), mat("stand_back", "#5A3A6A", 0.7), 0.2)
    # torcida estilizada: pompons/bandeirolas nas arquibancadas (sem rostos)
    for k in range(18):
        a = math.pi + 0.25 + k * (math.pi - 0.5) / 17
        r = 15.1 + (k % 3) * 1.1
        h = 1.9 + (k % 3) * 0.75
        c = ["#FF8AD8", "#FFC83D", "#7EC8FF", "#FF8A2B"][k % 4]
        flag_pole("stand_flag_%d" % k, G(math.cos(a) * r, h, math.sin(a) * r), 1.0, c)
    # ---------------- cortinas e portal ao fundo
    for sx in (-1, 1):
        for j in range(5):
            cyl("curtain_%d_%d" % (sx, j), G(sx * (4.8 + j * 0.55), 4.5, -19.6), 0.32, 9.0, mat("curtain", "#C8203A", 0.6), 12)
    box("portal_top", G(0, 9.2, -19.6), (13.0, 1.0, 1.2), gold, 0.2)
    text_mesh("portal_txt", "PULA-CORDA", G(0, 9.2, -18.95), 0.8, 0.08, mat("portal_txt", "#FFF6E5", 0.4), rot=(math.pi / 2, 0, 0))
    box("portal_inside", G(0, 4.5, -20.0), (8.0, 0.4, 9.0), mat("portal_dark", "#2A2440", 0.8), 0.1)
    for k in range(9):
        sphere("portal_bulb_%d" % k, G(-6.0 + k * 1.5, 9.85, -19.0), 0.14, (1, 1, 1), mat("bulb", "#FFF59A", 0.2, emit="#FFE94A", emit_strength=4.0), 8, 6)
    # ---------------- holofotes (torres) e mastros com bandeirolas
    for k, (x, z) in enumerate([(-13.5, -8.0), (13.5, -8.0), (-14.5, 6.0), (14.5, 6.0)]):
        cyl("tower_%d" % k, G(x, 4.0, z), 0.22, 8.0, mat("tower", "#5A5873", 0.4, 0.6), 12)
        for j in range(4):
            torus("tower_ring_%d_%d" % (k, j), G(x, 1.0 + j * 2.0, z), 0.24, 0.05, gold)
        box("spot_box_%d" % k, G(x, 8.2, z), (0.9, 0.9, 0.9), navy, 0.15)
        cyl("spot_lens_%d" % k, G(x - math.copysign(0.45, x), 8.1, z + (0.2 if z < 0 else -0.2)), 0.36, 0.12, mat("spot_lens", "#FFF59A", 0.1, emit="#FFF2B3", emit_strength=4.0), 20, rot=(0, math.pi / 2, 0))
    # varal de bandeirinhas entre as torres do fundo
    pts = []
    for i in range(17):
        t = i / 16
        pts.append(G(-13.5 + 27 * t, 7.6 - math.sin(t * math.pi) * 1.6, -8.0))
    tube("pennant_cord", pts, 0.03, mat("cord", "#FFF6E5", 0.6))
    for i in range(1, 16):
        t = i / 16
        c = cols[i % len(cols)]
        tri = extrude_shape("pennant_%d" % i, [(-0.3, 0), (0.3, 0), (0, -0.6)], 0.02, loc=(0, 0, 0), material=mat("flag_" + c, c, 0.5), rot=(math.pi / 2, 0, 0))
        tri.location = G(-13.5 + 27 * t, 7.6 - math.sin(t * math.pi) * 1.6, -8.0)
        apply_all(tri)
    # caixotes e tambores de circo nas laterais
    for k, (x, z, c) in enumerate([(-11.0, 4.0, "#FF4A5A"), (11.0, 4.5, "#2F7BFF"), (-10.5, -6.0, "#FFC83D"), (10.6, -5.8, "#2DBE6C")]):
        cyl("circus_drum_%d" % k, G(x, 0.45, z), 0.8, 0.9, mat("cdrum_" + c, c, 0.5), 24, bevel=0.05)
        cyl("circus_drum_top_%d" % k, G(x, 0.92, z), 0.82, 0.08, cream, 24)
        for j in range(8):
            a = j * math.tau / 8
            sphere("circus_drum_dot_%d_%d" % (k, j), G(x + math.cos(a) * 0.81, 0.45, z + math.sin(a) * 0.81), 0.08, (1, 1, 1), gold, 8, 6)
    merge_static()
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m26.glb"))


def build_robot(tag, main, accent):
    reset()
    body = mat("rb_main_" + tag, main, 0.45, 0.15)
    acc = mat("rb_acc_" + tag, accent, 0.45, 0.15)
    cream = mat("rb_cream", "#FFF6E5", 0.5)
    navy = mat("rb_navy", "#2A2440", 0.5, 0.3)
    brass = mat("rb_brass", "#FFC83D", 0.3, 0.7)
    eye = mat("rb_eye", "#7DF9FF", 0.1, emit="#7DF9FF", emit_strength=3.5)
    # pernas curtas e pes redondos
    parts = []
    for sx in (-1, 1):
        parts.append(cyl("leg_%d" % sx, G(sx * 0.75, 0.75, 0), 0.32, 1.0, navy, 16))
        parts.append(sphere("foot_%d" % sx, G(sx * 0.8, 0.25, 0.25), 0.55, (1, 1.3, 0.55), acc, 18, 10))
        for j in range(3):
            torus("leg_ring_%d_%d" % (sx, j), G(sx * 0.75, 0.5 + j * 0.25, 0), 0.33, 0.04, brass)
            parts.append(bpy.context.active_object)
    # corpo-tambor
    parts.append(cyl("drum", G(0, 2.6, 0), 1.55, 2.6, body, 40, bevel=0.1))
    for y in (1.35, 3.85):
        parts.append(torus("drum_hoop_%d" % int(y * 10), G(0, y, 0), 1.6, 0.12, cream, seg=48))
    # cordas em zigue-zague do tambor
    for k in range(12):
        a0 = k * math.tau / 12
        a1 = a0 + math.tau / 24
        parts.append(tube("lace_%d" % k, [G(math.cos(a0) * 1.58, 1.45, math.sin(a0) * 1.58), G(math.cos(a1) * 1.58, 3.75, math.sin(a1) * 1.58)], 0.035, brass))
    # painel frontal e botoes
    parts.append(box("panel", G(0, 2.6, 1.5), (1.4, 1.1, 0.2), cream, 0.08))
    for k, c in enumerate(["#FF4A5A", "#FFC83D", "#2DBE6C"]):
        parts.append(sphere("button_%d" % k, G(-0.4 + k * 0.4, 2.8, 1.62), 0.12, (1, 1, 0.6), mat("btn_" + c, c, 0.3), 12, 8))
    parts.append(box("speaker", G(0, 2.35, 1.61), (0.9, 0.3, 0.04), navy, 0.02))
    # ombro do lado oposto (braco que acena)
    parts.append(sphere("shoulder_l", G(-1.7, 3.3, 0), 0.42, (1, 1, 1), acc, 16, 10))
    parts.append(cyl("arm_l", G(-1.95, 2.6, 0.1), 0.2, 1.2, navy, 12, rot=(0, 0, 0.0)))
    parts.append(sphere("hand_l", G(-1.95, 1.9, 0.15), 0.32, (1, 1, 1), acc, 16, 10))
    # suporte da manivela (no peito, para a frente)
    parts.append(cyl("crank_mount", G(0, 2.85, 1.75), 0.38, 0.5, navy, 20, rot=(math.pi / 2, 0, 0)))
    join(parts, "robot_body")
    # cabeca: cupula com visor
    head = [cyl("neck", G(0, 4.1, 0), 0.4, 0.4, navy, 16),
            sphere("dome", G(0, 4.45, 0), 1.15, (1, 1, 0.8), acc, 28, 16),
            box("visor", G(0, 4.65, 0.88), (1.5, 0.5, 0.3), navy, 0.15),
            box("visor_eye", G(0, 4.65, 1.02), (1.25, 0.28, 0.06), eye, 0.08)]
    for sx in (-1, 1):
        head.append(cyl("ear_%d" % sx, G(sx * 1.1, 4.55, 0), 0.25, 0.3, cream, 16, rot=(0, math.pi / 2, 0)))
        head.append(tube("antenna_%d" % sx, [G(sx * 0.5, 5.3, 0), G(sx * 0.7, 5.9, -0.1)], 0.04, navy))
        head.append(sphere("antenna_ball_%d" % sx, G(sx * 0.7, 5.95, -0.1), 0.13, (1, 1, 1), mat("rb_bulb", "#FF4A5A", 0.2, emit="#FF4A5A", emit_strength=3.0), 10, 8))
    h = join(head, "dyn_head")
    set_origin(h, G(0, 4.0, 0))
    # manivela: cubo no peito, braco radial ate o punho (1.2 m acima)
    cr = [cyl("crank_hub", G(0, 2.85, 2.05), 0.3, 0.2, brass, 20, rot=(math.pi / 2, 0, 0)),
          box("crank_arm", G(0, 3.45, 2.15), (0.28, 1.4, 0.14), acc, 0.06),
          cyl("crank_grip", G(0, 4.05, 2.25), 0.12, 0.35, cream, 12, rot=(math.pi / 2, 0, 0)),
          sphere("crank_fist", G(0, 4.05, 2.35), 0.34, (1, 1, 1), acc, 16, 10)]
    c = join(cr, "dyn_crank")
    set_origin(c, G(0, 2.85, 2.05))
    merge_static()
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m26_robot_%s.glb" % tag))


def build_rope():
    reset()
    cols = [mat("rope_r", "#FF4A5A", 0.6), mat("rope_w", "#FFF6E5", 0.6), mat("rope_y", "#FFC83D", 0.6)]
    parts = []
    n = 44
    xs = [-HAND_X + 2 * HAND_X * i / n for i in range(n + 1)]
    for i in range(n):
        a = xs[i]
        b = xs[i + 1]
        pa = G(a, ROPE_R - ROPE_K * a * a, 0)
        pb = G(b, ROPE_R - ROPE_K * b * b, 0)
        parts.append(tube("rope_seg_%d" % i, [pa, pb], 0.09, cols[i % 3], 10))
    for sx in (-1, 1):
        parts.append(sphere("rope_knot_%d" % sx, G(sx * HAND_X, ROPE_R - ROPE_K * HAND_X ** 2, 0), 0.16, (1, 1, 1), cols[0], 12, 8))
    join(parts, "rope")
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m26_rope.glb"))


build_scene()
build_robot("a", "#27C4B0", "#FF8A2B")
build_robot("b", "#FF6BB5", "#2F7BFF")
build_rope()
