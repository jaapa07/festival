"""m28 Canhao de Confete: carrossel de festival visto de cima. No centro, um tambor fixo com o canhao
giratorio; ao redor, o piso do carrossel gira com postes de foguetinhos e xicaras; na borda fixa ficam a
tenda do trio (sul, +Z) e o suporte das bandeiras (norte, -Z).
Saidas:
  assets/minigames/m28/m28.glb         cenario. Partes moveis:
                                        dyn_carousel  (piso anel 2.4..7.2 + 6 postes em r=4.8; gira em Y, origem no centro)
                                        dyn_turret    (canhao; origem no centro a y=1.25; cano aponta para Godot +Z)
                                        dyn_canopy    (toldo listrado no alto do mastro central; gira junto com o carrossel)
  assets/minigames/m28/m28_flag.glb    bandeira portatil (origem na base do mastro)
Raios (Godot): tambor central 2.2 (bloqueia), carrossel 2.4..7.2, anel fixo 7.2..9.6, cerca em 9.9.
Coordenadas de autoria em Godot via G(x, y, z).
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import *
from lib_props import *
from board_common import set_origin

OUT = os.path.join(ASSETS, "minigames", "m28")
R_HUB = 2.2
R_IN = 2.4
R_CAR = 7.2
R_OUT = 9.6
POLE_R = 4.8


def G(x, y, z):
    return (x, -z, y)


def wedge_pts(r0, r1, a0, a1, n=6):
    pts = [(math.cos(a0) * r0, math.sin(a0) * r0)]
    for j in range(n + 1):
        a = a0 + (a1 - a0) * j / n
        pts.append((math.cos(a) * r1, math.sin(a) * r1))
    for j in range(n, -1, -1):
        a = a0 + (a1 - a0) * j / n
        pts.append((math.cos(a) * r0, math.sin(a) * r0))
    return pts[1:]


def rocket_seat(name, x, z, y, col):
    parts = [sphere(name + "_body", G(x, y, z), 0.42, (1, 1, 1.7), mat("rk_" + col, col, 0.4), 20, 12, rot=(math.pi / 2, 0, 0))]
    parts.append(cone(name + "_nose", G(x, y, z - 0.85), 0.3, 0.0, 0.5, mat("rk_nose", "#FFF6E5", 0.4), 16, rot=(-math.pi / 2, 0, 0)))
    for k in range(3):
        a = k * math.tau / 3
        parts.append(box(name + "_fin%d" % k, G(x + math.cos(a) * 0.38, y + math.sin(a) * 0.38, z + 0.55), (0.08, 0.3, 0.35), mat("rk_fin", "#FFC83D", 0.4), 0.03, rot=(0, 0, 0)))
    parts.append(cyl(name + "_window", G(x, y + 0.3, z - 0.2), 0.14, 0.06, mat("win", "#8FD8FF", 0.1, emit="#8FD8FF", emit_strength=0.4), 16))
    return parts


def teacup(name, x, z, y, col):
    parts = [cyl(name + "_cup", G(x, y, z), 0.5, 0.5, mat("cup_" + col, col, 0.4), 24, bevel=0.06),
             torus(name + "_rim", G(x, y + 0.25, z), 0.5, 0.05, mat("cup_rim", "#FFF6E5", 0.4)),
             torus(name + "_handle", G(x + 0.55, y, z), 0.16, 0.05, mat("cup_rim", "#FFF6E5", 0.4), rot=(math.pi / 2, 0, 0)),
             cyl(name + "_saucer", G(x, y - 0.27, z), 0.68, 0.06, mat("cup_rim", "#FFF6E5", 0.4), 24)]
    for k in range(5):
        a = k * math.tau / 5
        parts.append(sphere(name + "_dot%d" % k, G(x + math.cos(a) * 0.5, y + 0.02, z + math.sin(a) * 0.5), 0.06, (1, 1, 1), mat("cup_dot", "#FFF6E5", 0.4), 8, 6))
    return parts


def build_scene():
    reset()
    gold = mat("gold", "#FFC83D", 0.3, 0.6)
    cream = mat("cream", "#FFF6E5", 0.5)
    brass = mat("brass", "#E5B54A", 0.3, 0.7)
    # ---------------- carrossel (parte movel)
    car = [cyl("car_base", G(0, -0.2, 0), R_CAR, 0.4, mat("car_side", "#8A4FFF", 0.5), 72, bevel=0.06)]
    n = 24
    for k in range(n):
        a0 = k * math.tau / n
        a1 = (k + 1) * math.tau / n
        c = ["#FF8AD8", "#FFF6E5", "#7EC8FF", "#FFF6E5"][k % 4]
        car.append(extrude_shape("car_plank_%d" % k, wedge_pts(R_IN + 0.04, R_CAR - 0.1, a0 + 0.01, a1 - 0.01), 0.06, loc=(0, 0, -0.03), material=mat("car_w_" + c, c, 0.6), bevel=0.015))
    car.append(torus("car_rim", G(0, 0.0, 0), R_CAR, 0.12, gold, seg=96, mseg=10))
    for k in range(36):
        a = k * math.tau / 36
        car.append(sphere("car_bulb_%d" % k, G(math.cos(a) * (R_CAR + 0.02), 0.0, math.sin(a) * (R_CAR + 0.02)), 0.08, (1, 1, 1), mat("bulb", "#FFF59A", 0.2, emit="#FFE94A", emit_strength=4.0), 8, 6))
    seat_cols = ["#FF4A5A", "#2DBE6C", "#2F7BFF", "#FF8A2B", "#8A4FFF", "#27C4B0"]
    for k in range(6):
        a = k * math.tau / 6 + math.pi / 6
        x, z = math.cos(a) * POLE_R, math.sin(a) * POLE_R
        car.append(cyl("car_pole_%d" % k, G(x, 1.6, z), 0.1, 3.2, brass, 12))
        car.append(cyl("car_pole_base_%d" % k, G(x, 0.08, z), 0.32, 0.16, gold, 20, bevel=0.03))
        for j in range(5):
            car.append(torus("car_pole_twist_%d_%d" % (k, j), G(x, 0.5 + j * 0.55, z), 0.11, 0.03, mat("pole_red", "#FF4A5A", 0.4)))
        if k % 2 == 0:
            car += rocket_seat("car_rocket_%d" % k, x, z, 1.15, seat_cols[k])
        else:
            car += teacup("car_cup_%d" % k, x, z, 0.75, seat_cols[k])
    cr = join(car, "dyn_carousel")
    set_origin(cr, (0, 0, 0))
    # toldo no alto (gira junto)
    can = []
    for k in range(12):
        a0 = k * math.tau / 12
        a1 = (k + 1) * math.tau / 12
        c = "#FF4A5A" if k % 2 == 0 else "#FFF6E5"
        can.append(extrude_shape("canopy_%d" % k, [(0, 0), (math.cos(a0) * 1.6, math.sin(a0) * 1.6), (math.cos(a1) * 1.6, math.sin(a1) * 1.6)], 0.05, loc=(0, 0, 4.4), material=mat("canopy_" + c, c, 0.5)))
    for k in range(12):
        a = (k + 0.5) * math.tau / 12
        can.append(sphere("canopy_scallop_%d" % k, G(math.cos(a) * 1.55, 4.36, math.sin(a) * 1.55), 0.2, (1, 1, 0.5), mat("canopy_" + ("#FF4A5A" if k % 2 == 0 else "#FFF6E5"), "#FF4A5A" if k % 2 == 0 else "#FFF6E5", 0.5), 12, 8))
    can.append(sphere("canopy_top", G(0, 4.55, 0), 0.35, (1, 1, 1), gold, 16, 10))
    cnp = join(can, "dyn_canopy")
    set_origin(cnp, (0, 0, 0))
    # ---------------- tambor central fixo
    cyl("hub_drum", G(0, 0.55, 0), R_HUB, 1.3, mat("hub", "#FF4A5A", 0.45), 48, bevel=0.1)
    torus("hub_trim_low", G(0, 0.0, 0), R_HUB, 0.1, gold, seg=64)
    torus("hub_trim_top", G(0, 1.2, 0), R_HUB, 0.12, gold, seg=64)
    for k in range(16):
        a = k * math.tau / 16
        box("hub_panel_%d" % k, G(math.cos(a) * (R_HUB + 0.01), 0.6, math.sin(a) * (R_HUB + 0.01)), (0.08, 0.5, 0.7), cream if k % 2 else mat("hub_mirror", "#BFF6FF", 0.1, 0.3, emit="#BFF6FF", emit_strength=0.3), 0.03, rot=(0, 0, -a + math.pi / 2))
    cyl("hub_top", G(0, 1.22, 0), R_HUB - 0.1, 0.06, mat("hub_top", "#3A3550", 0.5, 0.3), 48)
    # mastro central (alto, fino) que segura o toldo
    cyl("mast", G(0, 2.8, 0), 0.12, 3.2, brass, 12)
    # ---------------- canhao (torre giratoria)
    tur = [cyl("t_base", G(0, 1.4, 0), 1.0, 0.35, mat("t_base", "#2F7BFF", 0.4), 32, bevel=0.06),
           torus("t_ring", G(0, 1.4, 0), 1.0, 0.08, gold, seg=48),
           sphere("t_body", G(0, 1.95, 0.0), 0.75, (1, 1, 0.8), mat("t_body", "#FFC83D", 0.35, 0.2), 24, 14),
           cyl("t_barrel", G(0, 2.05, 1.05), 0.36, 1.6, mat("t_barrel", "#8A4FFF", 0.4), 24, rot=(math.pi / 2, 0, 0)),
           torus("t_muzzle", G(0, 2.05, 1.85), 0.42, 0.1, gold, rot=(math.pi / 2, 0, 0)),
           cyl("t_bore", G(0, 2.05, 1.86), 0.28, 0.04, mat("t_bore", "#2A2440", 0.6), 20, rot=(math.pi / 2, 0, 0))]
    for k in range(3):
        tur.append(torus("t_band_%d" % k, G(0, 2.05, 0.5 + k * 0.45), 0.38, 0.05, mat("t_band", "#FF8AD8", 0.4), rot=(math.pi / 2, 0, 0)))
    for sx in (-1, 1):
        tur.append(cyl("t_wheel_%d" % sx, G(sx * 0.8, 1.75, 0.1), 0.42, 0.14, mat("t_wheel", "#FF4A5A", 0.5), 20, rot=(0, math.pi / 2, 0)))
        tur.append(cyl("t_hubcap_%d" % sx, G(sx * 0.88, 1.75, 0.1), 0.14, 0.06, gold, 12, rot=(0, math.pi / 2, 0)))
    # assento do artilheiro (atras do cano)
    tur.append(box("t_seat", G(0, 1.75, -0.8), (0.7, 0.18, 0.6), mat("t_seat", "#FF4A5A", 0.6), 0.06))
    tur.append(box("t_seat_back", G(0, 2.05, -1.1), (0.7, 0.6, 0.12), mat("t_seat", "#FF4A5A", 0.6), 0.05))
    # funil de confete em cima
    tur.append(cone("t_hopper", G(0, 2.65, 0.15), 0.18, 0.4, 0.45, mat("t_hopper", "#2DBE6C", 0.4), 20))
    for k, c in enumerate(["#FF4A5A", "#2F7BFF", "#FFF6E5", "#FF8AD8"]):
        tur.append(sphere("t_confetti_%d" % k, G(math.cos(k * 1.6) * 0.18, 2.9, 0.15 + math.sin(k * 1.6) * 0.18), 0.09, (1, 1, 0.5), mat("conf_" + c, c, 0.4), 8, 6))
    t = join(tur, "dyn_turret")
    set_origin(t, G(0, 1.25, 0))
    # ---------------- anel fixo de borda (caminho de pedra)
    cyl("outer_base", G(0, -0.3, 0), R_OUT + 0.4, 0.6, mat("outer_side", "#C9A87A", 0.8), 96, bevel=0.06)
    for k in range(48):
        a0 = k * math.tau / 48
        a1 = (k + 1) * math.tau / 48
        c = "#F2DDB0" if k % 2 else "#E2C48E"
        extrude_shape("path_%d" % k, wedge_pts(R_CAR + 0.08, R_OUT + 0.3, a0 + 0.005, a1 - 0.005, 3), 0.06, loc=(0, 0, -0.03), material=mat("path_" + c, c, 0.85), bevel=0.015)
    # gramado alem da cerca
    ground_disc("lawn", G(0, -0.32, 0), 26.0, 1.0, top="#5DCB4A", side="#E8C27A", verts=72)
    # cerca de bolinhas
    for k in range(60):
        a = k * math.tau / 60
        cyl("fence_post_%d" % k, G(math.cos(a) * 9.95, 0.35, math.sin(a) * 9.95), 0.06, 0.7, cream, 8)
        sphere("fence_ball_%d" % k, G(math.cos(a) * 9.95, 0.74, math.sin(a) * 9.95), 0.1, (1, 1, 1), mat("fence_ball", ["#FF4A5A", "#FFC83D", "#2F7BFF"][k % 3], 0.4) if False else gold, 8, 6)
    torus("fence_rail", G(0, 0.55, 0), 9.95, 0.04, cream, seg=120, mseg=6)
    # ---------------- tenda do trio (sul) com 3 ganchos de entrega
    bz = 8.45
    cyl("home_pad", G(0, 0.05, bz), 1.25, 0.1, mat("home_pad", "#2DBE6C", 0.4, emit="#2DBE6C", emit_strength=0.3), 40, bevel=0.03)
    torus("home_ring", G(0, 0.1, bz), 1.25, 0.06, gold, seg=48)
    text_mesh("home_txt", "ENTREGA", G(0, 0.12, bz + 0.05), 0.32, 0.03, cream, rot=(0, 0, 0))
    box("rack_bar", G(0, 2.1, bz + 1.15), (3.0, 0.14, 0.14), brass, 0.04)
    for sx in (-1, 1):
        cyl("rack_post_%d" % sx, G(sx * 1.5, 1.05, bz + 1.15), 0.09, 2.1, brass, 10)
    for k in range(3):
        cyl("rack_slot_%d" % k, G(-1.0 + k * 1.0, 1.9, bz + 1.15), 0.12, 0.3, mat("slot", "#2A2440", 0.5), 12)
    # ---------------- suporte das bandeiras (norte)
    fz = -8.45
    cyl("flag_pad", G(0, 0.05, fz), 1.25, 0.1, mat("flag_pad", "#FFC83D", 0.4, emit="#FFC83D", emit_strength=0.3), 40, bevel=0.03)
    torus("flag_ring", G(0, 0.1, fz), 1.25, 0.06, mat("flag_ring", "#FF4A5A", 0.4), seg=48)
    box("flag_crate", G(0, 0.35, fz - 0.6), (2.6, 0.5, 0.6), mat("flag_crate", "#B87A4B", 0.7), 0.08)
    for k in range(5):
        box("flag_crate_slat_%d" % k, G(-1.0 + k * 0.5, 0.35, fz - 0.29), (0.08, 0.45, 0.04), mat("flag_crate_d", "#8A5A35", 0.7), 0.01)
    # ---------------- arredores: barracas, lampioes, arvores, tendas
    for k, (x, z, c, r) in enumerate([(-12.0, 4.0, "#FF6BB5", 1.3), (12.0, 4.5, "#2DBE6C", -1.3), (-11.5, -5.5, "#2F7BFF", 1.9), (11.8, -5.0, "#FF8A2B", -1.9)]):
        stl = stall("stall_%d" % k, G(x, 0, z), c, r)
        set_origin(stl, G(x, 0, z))
        stl.scale = (1.7, 1.7, 1.7)
        apply_tf(stl)
    for k in range(8):
        a = k * math.tau / 8 + math.pi / 8
        lp = lamp("lamp_%d" % k, G(math.cos(a) * 10.6, 0, math.sin(a) * 10.6), 2.2)
    for k, (x, z, kind, s) in enumerate([(-15, -10, "round", 1.8), (15, -10, "round", 1.9), (-16.5, 1, "pine", 1.7), (16.5, 1.5, "pine", 1.6),
                                        (-6, -15, "round", 1.9), (6, -15.5, "pine", 1.8), (0, -17.5, "round", 2.1)]):
        tree("tree_%d" % k, G(x, 0, z), kind, 2.2, leaf=["#3FA535", "#5DCB4A", "#2E8B57"][k % 3], s=s)
    for k, (x, z, c) in enumerate([(-11.0, -12.5, "#FF4A5A"), (11.0, -12.5, "#8A4FFF")]):
        cyl("tent_%d" % k, G(x, 1.1, z), 2.2, 2.2, cream, 16)
        cone("tent_roof_%d" % k, G(x, 3.1, z), 2.5, 0.1, 1.8, mat("tent_roof_" + c, c, 0.5), 16)
        flag_pole("tent_flag_%d" % k, G(x, 4.0, z), 1.0, "#FFC83D")
    for k, (x, y, z, s) in enumerate([(-12, 10, -24, 3.0), (13, 11, -26, 3.4), (0, 13, -30, 2.8)]):
        cloud("cloud_%d" % k, G(x, y, z), s)
    for k, (x, y, z, a, b) in enumerate([(-8, 8, -22, "#2F7BFF", "#FFF6E5"), (9, 9, -23, "#FF8A2B", "#FFF6E5")]):
        balloon("air_balloon_%d" % k, G(x, y, z), 2.2, a, b)
    merge_static()
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m28.glb"))


def build_flag():
    reset()
    parts = [cyl("pole", (0, 0, 0.75), 0.04, 1.5, mat("pole", "#FFF6E5", 0.4), 10),
             sphere("knob", (0, 0, 1.52), 0.07, (1, 1, 1), mat("gold", "#FFC83D", 0.3, 0.6), 10, 8)]
    cloth = extrude_shape("cloth", [(0, 0), (0.7, -0.08), (0.62, -0.3), (0.72, -0.5), (0, -0.55)], 0.03, loc=(0.03, 0.015, 1.45), material=mat("cloth", "#FFC83D", 0.5), rot=(math.pi / 2, 0, 0))
    parts.append(cloth)
    st = extrude_shape("emblem", star_points(5, 0.14, 0.06), 0.02, loc=(0.32, -0.02, 1.18), material=mat("emblem", "#FF4A5A", 0.4), rot=(math.pi / 2, 0, 0))
    parts.append(st)
    join(parts, "flag")
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m28_flag.glb"))


build_scene()
build_flag()
