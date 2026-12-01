"""m27 Rei do Morro Giratorio: jardim de festival com um fosso de agua e, no centro, uma plataforma
giratoria com um morrinho gramado e a coroa dourada no topo.
Saidas:
  assets/minigames/m27/m27.glb   cenario estatico + dyn_turntable (origem no centro, no chao; gira em Y e inclina no Godot)
Perfil do morro (Godot, em relacao ao centro da plataforma; r = distancia horizontal):
  r <= 1.4: plato da coroa em y = 2.3
  1.4 < r < 3.6: encosta linear de 2.3 ate 0.25
  3.6 <= r <= 6.6: anel plano em y = 0.25
  r > 6.6: fosso (agua em y = -0.8)
Coordenadas de autoria em Godot via G(x, y, z).
"""
import sys, os, math
import bpy, bmesh
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import *
from lib_props import *
from board_common import set_origin

OUT = os.path.join(ASSETS, "minigames", "m27")
R_TOP = 1.4
R_FOOT = 3.6
R_EDGE = 6.6
Y_TOP = 2.3
Y_RING = 0.25


def G(x, y, z):
    return (x, -z, y)


def annulus(name, r_in, r_out, y_top, h, material, n=72):
    """Anel solido (coroa circular) com topo em y_top (Godot)."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rings = []
    for (r, z) in ((r_out, y_top), (r_in, y_top), (r_in, y_top - h), (r_out, y_top - h)):
        rings.append([bm.verts.new((math.cos(k * math.tau / n) * r, math.sin(k * math.tau / n) * r, z)) for k in range(n)])
    for a in range(4):
        b = (a + 1) % 4
        for k in range(n):
            k2 = (k + 1) % n
            bm.faces.new((rings[a][k], rings[a][k2], rings[b][k2], rings[b][k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(material)
    return o


def turntable():
    parts = []
    gold = mat("gold", "#FFC83D", 0.3, 0.6)
    cream = mat("tt_cream", "#FFF6E5", 0.5)
    # base em camadas
    parts.append(cyl("tt_base", G(0, -0.25, 0), R_EDGE, 1.0, mat("tt_side", "#8A4FFF", 0.5), 72, bevel=0.1))
    parts.append(torus("tt_bumper", G(0, 0.0, 0), R_EDGE, 0.16, gold, seg=96, mseg=10))
    parts.append(cyl("tt_under", G(0, -1.0, 0), R_EDGE - 0.8, 0.6, mat("tt_under", "#5A3A6A", 0.6), 48))
    # anel superior com gomos coloridos (estilo carrossel)
    n = 16
    for k in range(n):
        a0 = k * math.tau / n
        a1 = (k + 1) * math.tau / n
        pts = [(math.cos(a0) * R_FOOT, math.sin(a0) * R_FOOT)]
        for j in range(5):
            a = a0 + (a1 - a0) * j / 4
            pts.append((math.cos(a) * (R_EDGE - 0.12), math.sin(a) * (R_EDGE - 0.12)))
        pts.append((math.cos(a1) * R_FOOT, math.sin(a1) * R_FOOT))
        c = ["#FF8AD8", "#FFF6E5", "#7EC8FF", "#FFF6E5"][k % 4]
        parts.append(extrude_shape("tt_wedge_%d" % k, pts, 0.08, loc=(0, 0, Y_RING - 0.05), material=mat("tt_w_" + c, c, 0.6), bevel=0.02))
    # setas de giro pintadas
    for k in range(4):
        a = k * math.tau / 4 + 0.2
        r = 5.6
        tri = extrude_shape("tt_arrow_%d" % k, [(-0.35, -0.25), (0.35, -0.25), (0.0, 0.35)], 0.02, loc=(0, 0, 0), material=mat("arrow", "#FF4A5A", 0.5))
        tri.rotation_euler = (0, 0, a)
        tri.location = (math.cos(a) * r, math.sin(a) * r, Y_RING + 0.035)
        apply_all(tri)
        parts.append(tri)
    # morro: tronco de cone gramado com faixa de terra
    parts.append(cone("hill_soil", G(0, (Y_RING + Y_TOP) / 2 - 0.05, 0), R_FOOT + 0.05, R_TOP + 0.05, Y_TOP - Y_RING + 0.1, mat("soil", "#E8C27A", 0.85), 64))
    parts.append(cone("hill_grass", G(0, (Y_RING + Y_TOP) / 2 + 0.02, 0), R_FOOT - 0.05, R_TOP - 0.02, Y_TOP - Y_RING, mat("grass", "#5DCB4A", 0.75), 64))
    # degraus/marcos de pedra na encosta (decorativos, rentes)
    for k in range(8):
        a = k * math.tau / 8 + 0.2
        r = 2.5
        y = Y_TOP - (r - R_TOP) / (R_FOOT - R_TOP) * (Y_TOP - Y_RING)
        c = ["#FF4A5A", "#FFC83D", "#2DBE6C", "#2F7BFF"][k % 4]
        parts.append(sphere("hill_flower_%d" % k, G(math.cos(a) * r, y + 0.05, math.sin(a) * r), 0.16, (1, 1, 0.6), mat("hf_" + c, c, 0.4), 12, 8))
        parts.append(sphere("hill_leaf_%d" % k, G(math.cos(a) * (r + 0.25), y - 0.08, math.sin(a) * (r + 0.25)), 0.22, (1.3, 1, 0.5), mat("leaf", "#3FA535", 0.6), 12, 8))
    # plato da coroa
    parts.append(cyl("crown_pad", G(0, Y_TOP - 0.02, 0), R_TOP + 0.02, 0.1, gold, 48, bevel=0.03))
    parts.append(cyl("crown_inlay", G(0, Y_TOP + 0.02, 0), R_TOP - 0.35, 0.04, mat("crown_red", "#FF4A5A", 0.4), 48))
    st = extrude_shape("crown_star", star_points(5, 0.7, 0.3), 0.03, loc=(0, 0, Y_TOP + 0.03), material=cream)
    parts.append(st)
    # pontas da coroa ao redor do plato (baixinhas, so decoram a borda)
    for k in range(8):
        a = k * math.tau / 8
        px, pz = math.cos(a) * (R_TOP + 0.05), math.sin(a) * (R_TOP + 0.05)
        parts.append(cone("crown_spike_%d" % k, G(px, Y_TOP + 0.22, pz), 0.18, 0.02, 0.45, gold, 12))
        jc = ["#FF4A5A", "#2F7BFF", "#2DBE6C", "#8A4FFF"][k % 4]
        parts.append(sphere("crown_jewel_%d" % k, G(px, Y_TOP + 0.48, pz), 0.08, (1, 1, 1), mat("jewel_" + jc, jc, 0.1, emit=jc, emit_strength=0.8), 10, 8))
    tt = join(parts, "dyn_turntable")
    set_origin(tt, (0, 0, 0))


def build_scene():
    reset()
    turntable()
    # ---------------- fosso e jardim
    annulus("garden_soil", 10.6, 26.0, -0.12, 1.4, mat("soil_#E8C27A", "#E8C27A", 0.8))
    annulus("garden_grass", 10.7, 25.9, -0.02, 0.12, mat("grass_#5DCB4A", "#5DCB4A", 0.75))
    cyl("moat_bed", G(0, -1.6, 0), 10.0, 0.4, mat("moat_bed", "#3A6A9A", 0.8), 72)
    water_plane("moat", [(math.cos(k * math.tau / 72) * 10.0, math.sin(k * math.tau / 72) * 10.0) for k in range(72)], -0.8, "#4FC3FF")
    # muro do fosso (anel de pedra)
    for k in range(40):
        a = k * math.tau / 40
        box("moat_wall_%d" % k, G(math.cos(a) * 10.25, -0.35, math.sin(a) * 10.25), (1.65, 0.5, 0.9), mat("stone_" + str(k % 2), "#E2C48E" if k % 2 else "#F2DDB0", 0.85), 0.12, rot=(0, 0, -a + math.pi / 2))
    # eixo central sob a plataforma
    cyl("pivot_column", G(0, -1.4, 0), 1.0, 1.6, mat("pivot", "#3A3550", 0.4, 0.5), 32)
    # vitorias-regias e flores no fosso
    for k, (r, a, s) in enumerate([(8.2, 0.4, 0.7), (8.6, 1.5, 0.55), (8.0, 2.4, 0.6), (8.8, 3.3, 0.7), (8.1, 4.4, 0.5), (8.7, 5.3, 0.65)]):
        x, z = math.cos(a) * r, math.sin(a) * r
        cyl("lily_%d" % k, G(x, -0.76, z), s, 0.05, mat("lily", "#3FA535", 0.6), 20)
        sphere("lily_flower_%d" % k, G(x + 0.15, -0.65, z), 0.14, (1, 1, 0.7), mat("lily_f", "#FF8AD8", 0.4), 10, 8)
    # ---------------- bandeiras das equipes (azul a esquerda, vermelha a direita)
    for sx, col, name in ((-1, "#2F7BFF", "blue"), (1, "#FF4A5A", "red")):
        for j, dz in enumerate((-3.5, 0.0, 3.5)):
            x = sx * 11.6
            cyl("team_pole_%s_%d" % (name, j), G(x, 2.2, dz), 0.1, 4.4, mat("pole", "#FFFFFF", 0.4), 12)
            sphere("team_pole_top_%s_%d" % (name, j), G(x, 4.45, dz), 0.16, (1, 1, 1), mat("gold", "#FFC83D", 0.3, 0.6), 10, 8)
            box("team_banner_%s_%d" % (name, j), G(x - sx * 0.05, 3.3, dz), (0.08, 1.6, 1.1), mat("banner_" + name, col, 0.5), 0.04)
            box("team_banner_trim_%s_%d" % (name, j), G(x - sx * 0.05, 2.45, dz), (0.1, 0.12, 1.15), mat("gold", "#FFC83D", 0.3, 0.6), 0.02)
        # plataforma de retorno (decorativa, na beira do fosso)
        cyl("respawn_pad_%s" % name, G(sx * 10.9, 0.05, 0), 0.9, 0.12, mat("pad_" + name, col, 0.4, emit=col, emit_strength=0.4), 32, bevel=0.03)
    # ---------------- jardim do festival
    for k, (x, z, kind, s) in enumerate([(-14, -9, "round", 1.8), (14, -9, "round", 1.9), (-17, 2, "pine", 1.7), (17, 3, "pine", 1.6),
                                        (-9, -15, "pine", 1.8), (9, -15.5, "round", 1.7), (0, -18, "round", 2.2), (-19, -6, "round", 1.6), (19, -5, "round", 1.5)]):
        tree("tree_%d" % k, G(x, 0, z), kind, 2.2, leaf=["#3FA535", "#5DCB4A", "#2E8B57"][k % 3], s=s)
    for k in range(22):
        a = k * math.tau / 22 + 0.15
        r = 12.6
        if math.sin(a) > 0.55:
            continue
        bush("hedge_%d" % k, G(math.cos(a) * r, 0, math.sin(a) * r), "#3FA535", 1.8, ["#FFF6E5", "#FF8AD8", "#FFC83D"])
    # arco de entrada com o nome, no fundo
    for sx in (-1, 1):
        cyl("arch_col_%d" % sx, G(sx * 4.0, 2.2, -14.5), 0.35, 4.4, mat("arch_col", "#8A4FFF", 0.5), 16, bevel=0.03)
        sphere("arch_ball_%d" % sx, G(sx * 4.0, 4.65, -14.5), 0.4, (1, 1, 1), mat("gold", "#FFC83D", 0.3, 0.6), 16, 10)
    box("arch_top", G(0, 4.4, -14.5), (9.0, 0.8, 1.0), mat("arch_top", "#FFF6E5", 0.5), 0.2)
    text_mesh("arch_txt", "REI DO MORRO", G(0, 4.4, -13.95), 0.62, 0.06, mat("arch_txt", "#8A4FFF", 0.4), rot=(math.pi / 2, 0, 0))
    # torres de festival com cupula listrada
    for k, (x, z, c) in enumerate([(-15.5, -13.0, "#FF4A5A"), (15.5, -13.0, "#2F7BFF")]):
        cyl("tower_%d" % k, G(x, 2.5, z), 1.6, 5.0, mat("tower_wall", "#FFF1DC", 0.7), 24, bevel=0.05)
        cone("tower_roof_%d" % k, G(x, 6.0, z), 2.0, 0.1, 2.2, mat("roof_" + c, c, 0.5), 24)
        flag_pole("tower_flag_%d" % k, G(x, 7.0, z), 1.3, c)
        for j in range(3):
            box("tower_win_%d_%d" % (k, j), G(x + (j - 1) * 0.9, 3.2, z + 1.5), (0.5, 0.1, 0.8), mat("win", "#8FD8FF", 0.1, emit="#8FD8FF", emit_strength=0.3), 0.08)
    # baloes de ar quente ao longe
    for k, (x, y, z, a, b) in enumerate([(-11, 9, -22, "#FF4A5A", "#FFF6E5"), (12, 10.5, -24, "#2DBE6C", "#FFC83D"), (1, 12, -28, "#8A4FFF", "#FFF6E5")]):
        balloon("air_balloon_%d" % k, G(x, y, z), 2.4, a, b)
    for k, (x, z, s) in enumerate([(-16, -26, 3.0), (16, -28, 3.6), (-2, -32, 2.8)]):
        cloud("cloud_%d" % k, G(x, 13 + k, z), s)
    # barracas
    for k, (x, z, c, r) in enumerate([(-14.5, 8.0, "#FF6BB5", 2.2), (14.5, 8.5, "#FFC83D", -2.2)]):
        stl = stall("stall_%d" % k, G(x, 0, z), c, r)
        set_origin(stl, G(x, 0, z))
        stl.scale = (1.7, 1.7, 1.7)
        apply_tf(stl)
    merge_static()
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m27.glb"))


build_scene()
