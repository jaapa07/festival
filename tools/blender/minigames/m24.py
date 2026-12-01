"""m24 Duelo de Braco de Ferro: tenda de festival com mesa de queda de braco no centro.
Saidas:
  assets/minigames/m24/m24.glb       cenario (mesa no centro, banquinhos em Godot x = -1.35 e +1.35)
  assets/minigames/m24/m24_arms.glb  bracos: no vazio "dyn_grip" (pivo na linha dos cotovelos, altura 0.86) com
                                     filhos sleeve_a (lado -X), sleeve_b (lado +X) e hands (luvas entrelacadas).
                                     Girar dyn_grip no eixo X do Godot inclina as maos para +Z ou -Z.
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import *
from lib_props import *

OUT = os.path.join(ASSETS, "minigames", "m24")
TOP = 0.8


def build_scene():
    reset()
    # piso de tabuas circular
    for k in range(15):
        y = -7 + k + 0.5
        w = 2 * math.sqrt(max(0.5, 49 - y * y))
        box("floor_%d" % k, (0, y, -0.05), (w, 0.96, 0.1), mat("floor_a" if k % 2 else "floor_b", "#C98A4B" if k % 2 else "#B87A40", 0.75), 0.03)
    cyl("rug", (0, 0, 0.02), 2.6, 0.04, mat("rug_purple", "#8A4FFF", 0.7), 48)
    torus("rug_trim", (0, 0, 0.04), 2.55, 0.06, mat("rug_gold", "#FFC83D", 0.5))
    # paredes listradas da tenda (aberta na frente, onde fica a camera: Blender -Y)
    for k in range(28):
        a = k * math.tau / 28
        if math.sin(a) < -0.45:
            continue
        col = "#FF4A5A" if k % 2 == 0 else "#FFF6E5"
        box("wall_%d" % k, (math.cos(a) * 7.0, math.sin(a) * 7.0, 1.9), (1.62, 0.12, 3.8), mat("tent_" + col, col, 0.7), 0.04, rot=(0, 0, a + math.pi / 2))
    cone("roof", (0, 0, 5.6), 7.4, 0.25, 3.6, mat("tent_roof", "#FF4A5A", 0.65), 28)
    for k in range(14):
        a = k * math.tau / 14
        tube("roof_seam_%d" % k, [(math.cos(a) * 7.4, math.sin(a) * 7.4, 3.8), (math.cos(a) * 0.25, math.sin(a) * 0.25, 7.4)], 0.05, mat("tent_cream", "#FFF6E5", 0.7))
    # sanefa recortada na borda do teto
    for k in range(28):
        a = k * math.tau / 28
        col = "#FFC83D" if k % 2 == 0 else "#2F7BFF"
        extrude_shape("valance_%d" % k, [(-0.8, 0), (0.8, 0), (0, -0.5)], 0.04, loc=(math.cos(a) * 7.35, math.sin(a) * 7.35, 3.85), material=mat("val_" + col, col, 0.6), rot=(math.pi / 2, 0, a + math.pi / 2))
    # varais de bandeirinhas
    for k in range(6):
        a = k * math.tau / 6 + 0.3
        pts = [(math.cos(a) * r, math.sin(a) * r, 3.6 + (7.0 - r) * 0.35 - math.sin(r / 7 * math.pi) * 0.4) for r in (0.4, 2.0, 3.6, 5.2, 6.8)]
        tube("garland_%d" % k, pts, 0.02, mat("rope", "#C9A87A", 0.8))
        for j in range(1, 4):
            x, y, z = pts[j]
            col = ["#FF4A5A", "#FFC83D", "#2DBE6C", "#2F7BFF"][(k + j) % 4]
            extrude_shape("gpen_%d_%d" % (k, j), [(-0.18, 0), (0.18, 0), (0, -0.32)], 0.02, loc=(x, y, z), material=mat("bunt_" + col, col, 0.5), rot=(math.pi / 2, 0, a + math.pi / 2))
    # lampioes pendurados
    for k, (x, y) in enumerate([(-2.5, 1.5), (2.5, 1.5), (0, 3.5)]):
        tube("lamp_cord_%d" % k, [(x, y, 5.4), (x, y, 3.3)], 0.015, mat("iron", "#3A3550", 0.4, 0.6))
        sphere("lamp_glow_%d" % k, (x, y, 3.1), 0.25, (1, 1, 1.1), mat("lamp_glow", "#FFE9A0", 0.2, emit="#FFD27A", emit_strength=3.0), 16, 10)
        cone("lamp_hat_%d" % k, (x, y, 3.38), 0.32, 0.05, 0.18, mat("lamp_hat", "#2F7BFF", 0.5), 16)
    # mesa de braco de ferro
    wood = mat("table_wood", "#A86B3C", 0.6)
    cyl("table_top", (0, 0, TOP - 0.07), 0.78, 0.14, wood, 40, bevel=0.03)
    torus("table_rim", (0, 0, TOP - 0.07), 0.78, 0.04, mat("brass", "#E5B54A", 0.3, 0.8))
    cyl("table_leg", (0, 0, 0.35), 0.18, 0.7, mat("table_dark", "#7A4A2A", 0.7), 16)
    cyl("table_base", (0, 0, 0.06), 0.5, 0.12, mat("table_dark", "#7A4A2A", 0.7), 24, bevel=0.03)
    for sx in (-1, 1):
        cyl("elbow_pad_%d" % sx, (sx * 0.36, 0, TOP + 0.02), 0.15, 0.05, mat("pad_white", "#FFF6E5", 0.7), 20)
    for sy, col in ((-1, "#2DBE6C"), (1, "#2DBE6C")):
        cyl("win_pad_%d" % sy, (0, sy * 0.58, TOP + 0.015), 0.13, 0.04, mat("pad_target", "#FFC83D", 0.5), 20)
        torus("win_ring_%d" % sy, (0, sy * 0.58, TOP + 0.03), 0.13, 0.02, mat("pad_ring", "#FF4A5A", 0.5))
    for sx in (-1, 1):
        cyl("handle_post_%d" % sx, (sx * 0.12, sx * 0.0, TOP + 0.1), 0.02, 0.2, mat("iron", "#3A3550", 0.4, 0.6), 8)
    # banquinhos (plataformas onde os duelistas ficam)
    for sx, col in ((-1, "#2F7BFF"), (1, "#FF4A5A")):
        cyl("stool_%d" % sx, (sx * 1.35, 0, 0.17), 0.42, 0.34, mat("stool_" + col, col, 0.55), 24, bevel=0.04)
        torus("stool_trim_%d" % sx, (sx * 1.35, 0, 0.34), 0.42, 0.035, mat("brass", "#E5B54A", 0.3, 0.8))
    # medidor de forca (martelo de feira) ao fundo
    cyl("tester_pole", (3.2, 5.2, 2.0), 0.16, 4.0, mat("tester_white", "#FFF6E5", 0.5), 16)
    for k in range(8):
        col = ["#2DBE6C", "#8BD13A", "#FFC83D", "#FF8A2B", "#FF4A5A", "#E2338C", "#8A4FFF", "#2F7BFF"][k]
        box("tester_mark_%d" % k, (3.2, 5.0, 0.6 + k * 0.42), (0.36, 0.06, 0.18), mat("tm_" + col, col, 0.5), 0.02)
    sphere("tester_bell", (3.2, 5.2, 4.2), 0.32, (1, 1, 0.8), mat("brass", "#E5B54A", 0.3, 0.8), 16, 10)
    box("tester_base", (3.2, 5.2, 0.15), (0.9, 0.9, 0.3), mat("table_dark", "#7A4A2A", 0.7), 0.05)
    # placa
    box("sign", (-2.6, 5.9, 2.6), (3.4, 0.15, 0.9), mat("sign_cream", "#FFF6E5", 0.6), 0.1)
    box("sign_frame", (-2.6, 5.97, 2.6), (3.6, 0.1, 1.1), mat("sign_brown", "#5A3A22", 0.6), 0.08)
    text_mesh("sign_txt", "BRAÇO DE FERRO", (-2.6, 5.8, 2.6), 0.3, 0.04, mat("sign_txt", "#E2338C", 0.5), rot=(math.pi / 2, 0, 0))
    # barris, caixotes, bancos com plateia de pelucias
    barrel("barrel_a", (-5.0, 3.0, 0.0), 1.5, "#B87A4B")
    barrel("barrel_b", (-5.5, 2.0, 0.0), 1.3, "#8A5A35")
    crate("crate_a", (5.2, 2.6, 0.0), 1.5, 0.3)
    crate("crate_b", (5.6, 1.6, 0.0), 1.2, -0.2)
    for sx in (-1, 1):
        box("bench_%d" % sx, (sx * 3.6, 3.3, 0.35), (2.4, 0.5, 0.12), mat("table_wood", "#A86B3C", 0.6), 0.04, rot=(0, 0, sx * 0.4))
        for j in range(3):
            px = sx * 3.6 + (j - 1) * 0.7 * math.cos(sx * 0.4)
            py = 3.3 + (j - 1) * 0.7 * math.sin(sx * 0.4)
            col = ["#FFB3C7", "#9DF3FF", "#FFE08A"][(j + (sx > 0)) % 3]
            # pelucia: corpinho redondo com orelhas
            sphere("plush_b_%d_%d" % (sx, j), (px, py, 0.62), 0.22, (1, 1, 1.05), mat("plush_" + col, col, 0.8), 14, 10)
            sphere("plush_h_%d_%d" % (sx, j), (px, py, 0.95), 0.17, (1, 1, 1), mat("plush_" + col, col, 0.8), 14, 10)
            for e in (-1, 1):
                sphere("plush_e_%d_%d_%d" % (sx, j, e), (px + e * 0.11, py, 1.1), 0.06, (1, 1, 1), mat("plush_" + col, col, 0.8), 8, 6)
                sphere("plush_eye_%d_%d_%d" % (sx, j, e), (px + e * 0.06, py - 0.15, 0.97), 0.025, (1, 1, 1), mat("plush_eye", "#2A2440", 0.4), 6, 4)
        cyl("bench_leg_%d" % sx, (sx * 3.6, 3.3, 0.15), 0.08, 0.3, mat("table_dark", "#7A4A2A", 0.7), 8)
    # mastro central
    cyl("center_pole", (0, 2.2, 3.5), 0.12, 7.0, mat("table_dark", "#7A4A2A", 0.7), 12)
    merge_static()
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m24.glb"))


def build_arms():
    reset()
    grip = bpy.data.objects.new("dyn_grip", None)
    bpy.context.collection.objects.link(grip)
    grip.location = (0, 0, TOP + 0.06)
    objs = []
    for side, sx in (("a", -1), ("b", 1)):
        elbow = (sx * 0.36, 0, TOP + 0.06)
        wrist = (sx * 0.08, 0, TOP + 0.6)
        parts = [sphere("elbow", elbow, 0.1, (1, 1, 1), None, 14, 10),
                 tube("fore", [elbow, wrist], 0.085, None, 14),
                 torus("cuff", (sx * 0.1, 0, TOP + 0.55), 0.09, 0.03, None, rot=(0, -sx * 0.45, 0))]
        o = join(parts, "sleeve_" + side)
        o.data.materials.clear()
        o.data.materials.append(mat("sleeve_" + side, "#2F7BFF" if side == "a" else "#FF4A5A", 0.6))
        objs.append(o)
    glove = mat("glove", "#FFFFFF", 0.6)
    hp = []
    for sx in (-1, 1):
        hp.append(sphere("palm", (sx * 0.05, 0, TOP + 0.68), 0.1, (0.8, 1.0, 1.1), glove, 14, 10))
        for k in range(3):
            hp.append(sphere("finger", (-sx * 0.04, -0.06 + k * 0.06, TOP + 0.73 + sx * 0.01), 0.045, (1.2, 1, 1), glove, 10, 8))
        hp.append(sphere("thumb", (sx * 0.02, -0.09, TOP + 0.78), 0.04, (1, 1, 1.4), glove, 10, 8))
    hands = join(hp, "hands")
    objs.append(hands)
    bpy.context.view_layer.update()
    for o in objs:
        o.parent = grip
        o.matrix_parent_inverse = grip.matrix_world.inverted()
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m24_arms.glb"))


build_scene()
build_arms()
