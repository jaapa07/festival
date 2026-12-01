"""m14 Correio Aereo: praca dos correios numa ilha flutuante entre as nuvens.
Saidas:
  assets/minigames/m14/m14.glb          cenario (moinho com pas spin_*)
  assets/minigames/m14/m14_package.glb  encomenda comum (alcas nos lados +-X)
  assets/minigames/m14/m14_package_gold.glb  encomenda dourada (vale 2)
  assets/minigames/m14/m14_balloon.glb  balao de entrega (fio ate a origem)
Praca jogavel (Godot): x -10.5..10.5, z -6.5..6.5. Caixa postal azul em (-9.6, 0), vermelha em (9.6, 0).
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
from lib import *
from lib_props import *
from board_common import set_origin
from duo_common import *

OUT = os.path.join(ASSETS, "minigames", "m14")


def mailbox(name, x, y, t, face):
    """Caixa postal gigante com topo arredondado, fenda e bandeirinha."""
    col = TEAM[t]
    m = mat("team_" + col, col, 0.4)
    dark = mat("team_dark_" + col, "#1F4FB0" if t == 0 else "#B82A3A", 0.5)
    parts = [box(name + "_body", (x, y, 1.0), (1.5, 1.2, 1.6), m, 0.12),
             cyl(name + "_dome", (x, y, 1.8), 0.6, 1.5, m, 24, rot=(0, math.pi / 2, 0), scale=(1, 1.0, 1)),
             box(name + "_base", (x, y, 0.12), (1.8, 1.5, 0.24), dark, 0.06),
             box(name + "_slot", (x + face * 0.76, y, 1.45), (0.06, 0.8, 0.12), mat("slot_dark", "#2A2440", 0.5), 0.02),
             box(name + "_plate", (x + face * 0.76, y, 0.85), (0.04, 0.8, 0.45), mat("plate_cream", CREAM, 0.4), 0.03)]
    # envelope em relevo na placa
    parts.append(box(name + "_env", (x + face * 0.79, y, 0.85), (0.03, 0.5, 0.3), mat("env_white", "#FFFFFF", 0.4), 0.02))
    parts.append(extrude_shape(name + "_envflap", [(-0.25, 0.15), (0.25, 0.15), (0, -0.02)], 0.02, loc=(x + face * 0.81, y, 0.85),
                               material=mat("env_line", "#B9B2A8", 0.5), rot=(math.pi / 2, 0, math.pi / 2)))
    # bandeira lateral levantada
    parts.append(box(name + "_flagarm", (x, y - 0.66 * face, 1.9), (0.08, 0.06, 0.9), mat("gold_knob", GOLD, 0.3, 0.8), 0.02))
    parts.append(box(name + "_flag", (x + 0.2 * face, y - 0.66 * face, 2.3), (0.45, 0.05, 0.3), mat("flag_gold", GOLD, 0.4), 0.03))
    return join(parts, name)


def post_office(name, x, y, t, face):
    col = TEAM[t]
    house(name, (x - face * 1.6, y + 2.6, 0.0), 2.0, 1.6, 1.6, wall="#FFF1DC", roof=col, door="#8A5A35", chimney=False)
    text_mesh(name + "_sign", "CORREIO", (x - face * 1.6, y + 1.75, 1.95), 0.32, 0.04, mat("txt_brown", BROWN, 0.5), rot=(math.pi / 2, 0, 0))


def scene():
    reset()
    # ilha flutuante principal
    plat = rounded_rect_pts(0, 0, 25, 16, 3.5)
    ground_poly("plaza_ground", plat, 0.0, 1.2, top="#7FD66A", side="#E8C27A")
    cone("plaza_under", (0, 0, -3.6), 9.5, 2.0, 4.8, mat("soil_under", "#C9955A", 0.85), 40, scale=(1.35, 0.85, 1))
    for k, (x, y, r) in enumerate(((-7, -4, 1.6), (6, 3.5, 1.3), (1, -2, 1.8), (-3, 4.5, 1.2))):
        cone("under_rock_%d" % k, (x, y, -2.4), r, 0.3, 3.2, mat("soil_under2", "#B38250", 0.85), 16)
    # piso de lajotas cremes na area central (caminho entre as caixas)
    for i in range(-5, 6):
        for j in range(-3, 4):
            c = "#FFF1DC" if (i + j) % 2 == 0 else "#F3DDB8"
            box("tile_%d_%d" % (i, j), (i * 1.7, j * 1.7, 0.07), (1.6, 1.6, 0.06), mat("tile_" + c, c, 0.7), 0.04)
    # rosa-dos-ventos no centro
    extrude_shape("compass", star_points(4, 1.6, 0.45), 0.04, loc=(0, 0, 0.1), material=mat("compass_gold", GOLD, 0.4))
    cyl("compass_ring", (0, 0, 0.1), 2.0, 0.03, mat("compass_ring", "#5A3A22", 0.5), 40)
    cyl("compass_in", (0, 0, 0.115), 1.92, 0.03, mat("tile_#FFF1DC", "#FFF1DC", 0.7), 40)
    extrude_shape("compass2", star_points(4, 1.6, 0.45), 0.05, loc=(0, 0, 0.12), material=mat("compass_gold", GOLD, 0.4))
    # areas das equipes: tapete colorido diante de cada caixa
    for t, sx in ((0, -1), (1, 1)):
        extrude_shape("team_mat_%d" % t, rounded_rect_pts(sx * 9.4, 0, 2.6, 4.2, 0.6), 0.05, loc=(0, 0, 0.09), material=tmat(t))
        extrude_shape("team_mat_in_%d" % t, rounded_rect_pts(sx * 9.4, 0, 2.1, 3.7, 0.45), 0.05, loc=(0, 0, 0.1), material=mat("mat_cream", CREAM, 0.6))
        mailbox("mailbox_%d" % t, sx * 10.3, 0, t, -sx)
        post_office("office_%d" % t, sx * 10.3, 0, t, -sx)
        banner_post("banner_%d_a" % t, (sx * 9.2, 3.0, 0.1), t, 2.6)
        banner_post("banner_%d_b" % t, (sx * 9.2, -3.0, 0.1), t, 2.6)
        for k in range(4):
            balloon("bob_balloon_%d_%d" % (t, k), (sx * (11.2 + (k % 2) * 0.5), -6 + k * 3.6, 2.6 + (k % 2) * 0.7), 0.7, TEAM[t], CREAM)
    # cerca baixa ao redor (bordas)
    for (a, b) in (((-11.8, -7.2), (11.8, -7.2)), ((-11.8, 7.2), (-4, 7.2)), ((4, 7.2), (11.8, 7.2)), ((-12.2, -6.8), (-12.2, 6.8)), ((12.2, -6.8), (12.2, 6.8))):
        fence("fence", (a[0], a[1], 0.05), (b[0], b[1], 0.05), "#FFFFFF", 0.45)
    # mastro do correio aereo no fundo + varal de cartas
    for sx in (-4, 4):
        cyl("mast_%d" % sx, (sx, 7.4, 2.0), 0.12, 4.0, mat("pole_wood", "#8A5A35", 0.6), 12)
        sphere("mast_top_%d" % sx, (sx, 7.4, 4.05), 0.18, (1, 1, 1), mat("gold_knob", GOLD, 0.3, 0.8), 12, 8)
    pennants("letters_line", (-4, 7.4, 3.8), (4, 7.4, 3.8), 12, cols=("#FFFFFF", "#FFF1DC", GOLD, "#FFFFFF"), sag=0.6)
    stall("stamp_stall", (0, 8.4, 0.0), "#2DBE6C", 0.0, goods=("#FFC83D", "#FFFFFF", "#8A4FFF"))
    # pilhas de encomendas decorativas
    for k, (x, y) in enumerate(((-6.5, 6.6), (6.6, 6.4), (-7.5, -6.5), (7.4, -6.6))):
        crate("deco_crate_%d" % k, (x, y, 0.1), 0.8, 0.3 * k)
        crate("deco_crate_t_%d" % k, (x + 0.15, y, 0.9), 0.6, 0.7 * k)
    for k, (x, y) in enumerate(((-3.5, -6.8), (3.5, -6.8), (-11.0, 6.0), (11.0, 6.0))):
        lamp("lamp_%d" % k, (x, y, 0.1), 1.8)
    for k, (x, y) in enumerate(((-9.5, 6.3), (9.5, -6.2), (-1.5, 6.8), (1.8, -6.6))):
        bush("bush_%d" % k, (x, y, 0.1), "#3FA535", 1.2, flowers=["#FFB3D1", "#FFE94A", "#FFFFFF", "#8FC0FF"][k])
    # moinho de vento (pas giram) e dirigivel postal ao fundo
    _, bl = windmill("windmill", (-8.5, 11.5, -0.2), 1.6)
    set_origin(bl, (-8.5, 11.5 - 0.55 * 1.6, -0.2 + 1.8 * 1.6))
    dirigible("bob_airship", (7, 16, 6.5), 2.2, "#FFF1DC", "#2DBE6C")
    # ilhas menores ao redor e nuvens abaixo
    for k, (x, y, z, r) in enumerate(((-17, 8, -2.0, 2.4), (17, 9, -1.0, 2.0), (-16, -9, -3.5, 1.8), (18, -7, -2.5, 2.6))):
        floating_island("islet_%d" % k, (x, y, z), r)
        tree("islet_tree_%d" % k, (x, y, z), "round", 1.6, s=1.2)
    for k, (x, y, z, s) in enumerate(((-14, -12, -4, 2.6), (12, -13, -5, 3.0), (0, -15, -6, 3.2), (-20, 2, -5, 2.4), (21, 1, -6, 2.8), (-9, 15, -3, 2.0), (12, 13, -2, 2.2))):
        cloud("cloud_%d" % k, (x, y, z), s)
    finish()
    export_glb(os.path.join(OUT, "m14.glb"))


def package(gold):
    reset()
    kraft = mat("kraft_gold" if gold else "kraft", "#FFD45A" if gold else "#D9A066", 0.6)
    ribbon = mat("ribbon_pink" if gold else "ribbon_red", "#E2338C" if gold else "#FF4A5A", 0.4)
    parts = [box("pk_body", (0, 0, 0.42), (1.1, 0.85, 0.8), kraft, 0.08),
             box("pk_rib1", (0, 0, 0.42), (1.13, 0.16, 0.83), ribbon, 0.04),
             box("pk_rib2", (0, 0, 0.42), (0.16, 0.88, 0.83), ribbon, 0.04),
             torus("pk_bow_a", (-0.13, 0, 0.88), 0.12, 0.04, ribbon, rot=(math.pi / 2, 0, 0.3)),
             torus("pk_bow_b", (0.13, 0, 0.88), 0.12, 0.04, ribbon, rot=(math.pi / 2, 0, -0.3)),
             box("pk_label", (0, -0.43, 0.3), (0.5, 0.02, 0.26), mat("label_cream", CREAM, 0.4), 0.02)]
    # alcas laterais (cada parceiro segura uma)
    for sx in (-1, 1):
        parts.append(torus("pk_handle_%d" % sx, (sx * 0.6, 0, 0.55), 0.17, 0.045, mat("handle_dark", "#5A3A22", 0.5), rot=(math.pi / 2, 0, math.pi / 2)))
    if gold:
        parts.append(extrude_shape("pk_star", star_points(5, 0.16, 0.07), 0.02, loc=(0, -0.45, 0.3), material=mat("gold_knob", GOLD, 0.3, 0.8), rot=(math.pi / 2, 0, 0)))
    else:
        parts.append(box("pk_stamp", (0.14, -0.445, 0.32), (0.12, 0.01, 0.14), mat("stamp_blue", "#2DBE6C", 0.4), 0.01))
    join(parts, "package")
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m14_package_gold.glb" if gold else "m14_package.glb"))


def delivery_balloon():
    reset()
    parts = [sphere("bl_body", (0, 0, 2.6), 0.75, (1, 1, 1.15), mat("bl_white", "#FFFFFF", 0.4), 24, 16)]
    for k in range(6):
        a = k * math.tau / 6
        c = ("#2DBE6C", GOLD, "#8A4FFF")[k % 3]
        parts.append(sphere("bl_stripe", (math.cos(a) * 0.05, math.sin(a) * 0.05, 2.6), 0.76, (0.25, 1, 1.15), mat("bl_" + c, c, 0.4), 16, 12, rot=(0, 0, a)))
    parts.append(cone("bl_knot", (0, 0, 1.68), 0.08, 0.02, 0.15, mat("bl_white", "#FFFFFF", 0.4), 8))
    parts.append(tube("bl_string", [(0, 0, 1.62), (0.05, 0, 1.2), (0, 0, 0.9)], 0.015, mat("rope", "#E8CFA0", 0.8)))
    join(parts, "balloon")
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m14_balloon.glb"))


scene()
package(False)
package(True)
delivery_balloon()
