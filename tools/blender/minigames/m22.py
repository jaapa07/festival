"""m22 Robo Gigante: patio de engrenagens com piso de 5 faixas e um robo gigante original.
Saidas:
  assets/minigames/m22/m22.glb         cenario (piso x -8..8, Godot z -5..6 em 5 faixas de 2.2 m; doca do robo em z=-9.5)
                                       engrenagens animadas: dyn_gear_<k> (giram no eixo do proprio objeto, Blender Y)
  assets/minigames/m22/m22_robot.glb   robo (origem no chao, olha para Godot +Z):
                                       dyn_arm_L / dyn_arm_R (pivo no ombro), dyn_leg_L / dyn_leg_R (pivo no quadril),
                                       dyn_head (pivo no pescoco). Corpo estatico em "static".
  assets/minigames/m22/m22_roller.glb  rolo de varredura (eixo ao longo de Godot Z, 12 m, raio 0.42)
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import *
from lib_props import *
from board_common import set_origin

OUT = os.path.join(ASSETS, "minigames", "m22")
BAND = 2.2


def gear(name, loc, r, teeth, depth, col, rot=(math.pi / 2, 0, 0)):
    m = mat("gear_" + col, col, 0.4, 0.5)
    pts = []
    for k in range(teeth * 4):
        a = k * math.tau / (teeth * 4)
        rr = r if (k % 4) in (1, 2) else r * 0.84
        pts.append((math.cos(a) * rr, math.sin(a) * rr))
    g = extrude_shape(name + "_g", pts, depth, loc=(0, 0, -depth / 2), material=m, bevel=0.03)
    hub = cyl(name + "_hub", (0, 0, 0), r * 0.28, depth * 1.6, mat("iron", "#3A3550", 0.4, 0.6), 20)
    parts = [g, hub]
    for k in range(5):
        a = k * math.tau / 5
        parts.append(cyl(name + "_hole%d" % k, (math.cos(a) * r * 0.55, math.sin(a) * r * 0.55, 0), r * 0.13, depth * 1.2, mat("gear_hole", "#2A2440", 0.6), 12))
    o = join(parts, name)
    o.rotation_euler = rot
    o.location = loc
    apply_all(o)
    set_origin(o, loc)
    return o


def build_scene():
    reset()
    steel_a = mat("tile_a", "#7A8BA8", 0.5, 0.3)
    steel_b = mat("tile_b", "#8FA0BC", 0.5, 0.3)
    rivet = mat("rivet", "#C9D2E0", 0.3, 0.7)
    # base do piso
    box("platform", (0, 0.5, -0.4), (17.6, 12.4, 0.8), mat("platform", "#4A5470", 0.6, 0.2), 0.15)
    for b in range(5):
        y0 = 5.0 - BAND * (b + 1)
        for t in range(8):
            x = -7.0 + t * 2.0
            box("tile_%d_%d" % (b, t), (x, y0 + BAND / 2, 0.0), (1.94, BAND - 0.06, 0.1), steel_a if (b + t) % 2 == 0 else steel_b, 0.04)
            for dx, dy in ((-0.8, -0.85), (0.8, -0.85), (-0.8, 0.85), (0.8, 0.85)):
                sphere("rv_%d_%d" % (b, t), (x + dx, y0 + BAND / 2 + dy * BAND / 2.2, 0.06), 0.05, (1, 1, 0.5), rivet, 6, 4)
    # faixa de perigo na borda
    hy = mat("hazard_y", "#FFC83D", 0.5)
    hk = mat("hazard_k", "#2A2440", 0.5)
    for k in range(18):
        x = -8.5 + k
        for yy in (-6.45, 5.45):
            box("hz_%d_%d" % (k, int(yy)), (x + 0.5, yy, -0.05), (1.0, 0.5, 0.12), hy if k % 2 == 0 else hk, 0.02)
    for k in range(13):
        y = -6.0 + k
        for xx in (-8.55, 8.55):
            box("hzs_%d_%d" % (k, int(xx)), (xx, y + 0.5, -0.05), (0.5, 1.0, 0.12), hy if k % 2 == 0 else hk, 0.02)
    # corrimao de canos (frente e laterais)
    pipe = mat("pipe", "#FF6B5A", 0.4, 0.3)
    for xx in (-9.0, 9.0):
        tube("rail_side_%d" % int(xx), [(xx, -6.6, 0.9), (xx, 6.0, 0.9)], 0.08, pipe)
        for k in range(7):
            cyl("rail_post_%d_%d" % (int(xx), k), (xx, -6.6 + k * 2.1, 0.45), 0.07, 0.9, mat("iron", "#3A3550", 0.4, 0.6), 8)
    tube("rail_front", [(-9.0, -6.6, 0.9), (9.0, -6.6, 0.9)], 0.08, pipe)
    # doca do robo
    cyl("dock", (0, 9.5, -0.1), 3.6, 0.4, mat("dock", "#3A3550", 0.5, 0.3), 48, bevel=0.06)
    for k in range(16):
        a = k * math.tau / 16
        box("dock_hz_%d" % k, (math.cos(a) * 3.3, 9.5 + math.sin(a) * 3.3, 0.12), (0.5, 0.3, 0.06), hy if k % 2 == 0 else hk, 0.01, rot=(0, 0, a + math.pi / 2))
    box("dock_bridge", (0, 6.4, -0.15), (4.0, 2.6, 0.5), mat("platform", "#4A5470", 0.6, 0.2), 0.1)
    # parede do fundo com engrenagens
    wall = mat("factory_wall", "#C9654A", 0.75)
    box("back_wall", (0, 16.5, 4.0), (34, 1.2, 8.0), wall, 0.2)
    for k in range(8):
        box("wall_window_%d" % k, (-14 + k * 4, 15.85, 5.6), (2.2, 0.2, 1.4), mat("win", "#9DF3FF", 0.1, emit="#9DF3FF", emit_strength=0.6), 0.1)
        box("wall_pillar_%d" % k, (-16 + k * 4, 15.8, 4.0), (0.6, 0.4, 8.0), mat("pillar", "#A84A3A", 0.7), 0.08)
    gear("dyn_gear_0", (-9.5, 15.6, 3.6), 2.6, 12, 0.5, "#FFC83D")
    gear("dyn_gear_1", (-5.6, 15.5, 6.0), 1.6, 9, 0.5, "#27C4B0")
    gear("dyn_gear_2", (9.0, 15.6, 3.8), 2.8, 13, 0.5, "#FFC83D")
    gear("dyn_gear_3", (12.8, 15.5, 6.6), 1.4, 8, 0.5, "#27C4B0")
    # chamines
    for k, (x, h) in enumerate([(-14, 11), (14, 12), (-3.5, 13)]):
        cyl("stack_%d" % k, (x, 18.5, h / 2), 1.0, h, mat("stack", "#8A86A0", 0.6), 24)
        for j in range(2):
            cyl("stack_band_%d_%d" % (k, j), (x, 18.5, h - 0.8 - j * 1.2), 1.04, 0.45, mat("stack_band", "#FF4A5A" if j == 0 else "#FFF6E5", 0.5), 24)
    # caixas, barris, conteineres e guindaste
    for k, (x, y, r) in enumerate([(-11, 2, 0.3), (-11.6, 3.0, -0.2), (11.2, -1, 0.1), (11.5, 0.2, 0.5), (-12, -4, 0.0)]):
        crate("crate_%d" % k, (x, y, 0.0), 1.6, r)
    for k, (x, y) in enumerate([(10.8, 3.5), (11.6, 4.2), (10.6, 5.0), (-10.6, -1.5)]):
        barrel("drum_%d" % k, (x, y, 0.0), 1.6, ["#2F7BFF", "#2DBE6C", "#FF4A5A", "#FFC83D"][k])
    for k, (x, y, col) in enumerate([(-14, 8, "#2F7BFF"), (14.5, 8.5, "#2DBE6C")]):
        box("container_%d" % k, (x, y, 1.4), (3.0, 6.0, 2.8), mat("cont_" + col, col, 0.6), 0.1)
        for j in range(7):
            box("container_rib_%d_%d" % (k, j), (x - 1.55 * (1 if x > 0 else -1), y - 2.7 + j * 0.9, 1.4), (0.1, 0.3, 2.6), mat("cont_rib_" + col, col, 0.6), 0.03)
    cyl("crane_post", (-15, 0, 5.0), 0.45, 10.0, mat("crane", "#FFC83D", 0.5), 16)
    box("crane_arm", (-11.5, 0, 9.8), (8.0, 0.7, 0.7), mat("crane", "#FFC83D", 0.5), 0.1)
    tube("crane_cable", [(-8.2, 0, 9.5), (-8.2, 0, 6.0)], 0.04, mat("iron", "#3A3550", 0.4, 0.6))
    box("crane_hook_block", (-8.2, 0, 5.8), (0.6, 0.4, 0.5), mat("iron", "#3A3550", 0.4, 0.6), 0.08)
    torus("crane_hook", (-8.2, 0, 5.3), 0.25, 0.07, mat("iron", "#3A3550", 0.4, 0.6), rot=(math.pi / 2, 0, 0))
    # luzes de alerta
    for k, (x, y) in enumerate([(-9, 6.2), (9, 6.2), (-9, -6.6), (9, -6.6)]):
        cyl("beacon_post_%d" % k, (x, y, 0.7), 0.1, 1.4, mat("iron", "#3A3550", 0.4, 0.6), 8)
        sphere("beacon_%d" % k, (x, y, 1.55), 0.22, (1, 1, 1.2), mat("beacon", "#FF8A2B", 0.2, emit="#FF8A2B", emit_strength=3.0), 12, 8)
    # colinas e predios ao fundo
    for k, (x, y, r) in enumerate([(-24, 30, 9), (0, 36, 12), (24, 30, 9)]):
        sphere("hill_%d" % k, (x, y, -2), r, (1.4, 1, 0.6), mat("hill", "#5DCB4A", 0.8), 24, 12)
    for k, (x, y, w, h, col) in enumerate([(-20, 22, 6, 6, "#FFF1DC"), (19, 23, 7, 5, "#FFE3D0"), (-8, 26, 5, 7, "#E8E0F5")]):
        box("bldg_%d" % k, (x, y, h / 2), (w, 4, h), mat("bldg_" + col, col, 0.7), 0.15)
        for j in range(3):
            extrude_shape("saw_%d_%d" % (k, j), [(0, 0), (w / 3, 0), (w / 3, 1.2)], 4.0, loc=(x - w / 2 + j * w / 3, y + 2, h), material=mat("roof_saw", "#5A6CFF", 0.5), rot=(math.pi / 2, 0, 0))
    for k, (x, y, z, s) in enumerate([(-18, 40, 14, 3.0), (16, 44, 16, 3.5)]):
        cloud("cloud_%d" % k, (x, y, z), s)
    merge_static()
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m22.glb"))


def build_robot():
    reset()
    orange = mat("rb_orange", "#FF8A2B", 0.45, 0.2)
    teal = mat("rb_teal", "#27C4B0", 0.45, 0.2)
    navy = mat("rb_navy", "#3A3550", 0.45, 0.4)
    cream = mat("rb_cream", "#FFF6E5", 0.5)
    yellow = mat("rb_yellow", "#FFC83D", 0.45, 0.2)
    rivet = mat("rb_rivet", "#E5B54A", 0.3, 0.8)
    eye = mat("rb_eye", "#7DF9FF", 0.1, emit="#7DF9FF", emit_strength=3.5)
    glow = mat("rb_core", "#7DF9FF", 0.1, emit="#3FE0FF", emit_strength=3.0)
    dark = mat("rb_dark", "#1B1F4A", 0.6)

    def rivets(prefix, pts):
        return [sphere("%s_rv%d" % (prefix, k), p, 0.07, (1, 1, 1), rivet, 8, 6) for k, p in enumerate(pts)]

    # ---------------- pernas (com pes)
    for side, sx in (("L", -1), ("R", 1)):
        x = sx * 1.05
        parts = [box("foot", (x, -0.25, 0.32), (1.35, 2.0, 0.64), yellow, 0.18),
                 box("toe", (x, -1.15, 0.22), (1.25, 0.4, 0.44), navy, 0.12)]
        for k in range(4):
            parts.append(box("tread", (x, -0.95 + k * 0.5, 0.04), (1.38, 0.18, 0.1), navy, 0.03))
        parts += [cyl("shin", (x, 0, 1.3), 0.44, 1.3, navy, 20),
                  torus("shin_ring", (x, 0, 1.1), 0.45, 0.07, orange),
                  sphere("knee", (x, 0, 2.05), 0.56, (1, 1, 1), orange, 20, 12),
                  cyl("thigh", (x, 0, 2.6), 0.5, 1.0, teal, 20)]
        parts += rivets("knee", [(x + 0.4 * math.cos(a), -0.4 * math.sin(a) - 0.1, 2.05 + 0.25) for a in (0.6, 1.2, 1.9, 2.5)])
        leg = join(parts, "dyn_leg_" + side)
        set_origin(leg, (x, 0, 3.0))
    # ---------------- corpo estatico
    body = [box("pelvis", (0, 0, 3.25), (2.9, 1.7, 0.9), navy, 0.25),
            torus("waist_gear", (0, 0, 3.75), 1.25, 0.16, yellow),
            box("torso", (0, 0, 5.25), (3.9, 2.7, 2.9), orange, 0.45),
            box("belly_band", (0, 0, 4.15), (4.0, 2.8, 0.35), teal, 0.12),
            box("chest_plate", (0, -1.36, 5.4), (2.5, 0.16, 1.7), cream, 0.1),
            cyl("core", (0, -1.48, 5.5), 0.5, 0.16, glow, 28, rot=(math.pi / 2, 0, 0)),
            torus("core_ring", (0, -1.5, 5.5), 0.55, 0.08, navy, rot=(math.pi / 2, 0, 0))]
    for k, x in enumerate((-0.85, 0.85)):
        body.append(cyl("dial_%d" % k, (x, -1.48, 5.85), 0.22, 0.08, mat("dial", "#FFFFFF", 0.4), 20, rot=(math.pi / 2, 0, 0)))
        body.append(box("needle_%d" % k, (x + 0.05, -1.54, 5.9), (0.03, 0.02, 0.18), mat("needle", "#FF4A5A", 0.4), 0.0, rot=(0, 0.6 - k * 1.2, 0)))
    for k in range(4):
        body.append(box("vent_%d" % k, (-0.6 + k * 0.4, -1.47, 4.85), (0.22, 0.05, 0.5), dark, 0.03))
    body += rivets("chest", [(-1.15 + k * 0.46, -1.45, 6.18) for k in range(6)] + [(-1.15 + k * 0.46, -1.45, 4.62) for k in range(6)])
    body += rivets("torso_side", [(sx * 1.96, -0.9 + k * 0.6, 6.2) for sx in (-1, 1) for k in range(4)])
    # mochila com escapamentos
    body.append(box("backpack", (0, 1.65, 5.2), (2.6, 0.8, 2.2), teal, 0.25))
    for sx in (-1, 1):
        body.append(cyl("exhaust_%d" % sx, (sx * 0.8, 1.85, 6.8), 0.25, 1.6, navy, 16))
        body.append(torus("exhaust_rim_%d" % sx, (sx * 0.8, 1.85, 7.6), 0.25, 0.06, yellow))
    # ombros
    for sx in (-1, 1):
        body.append(sphere("shoulder_%d" % sx, (sx * 2.35, 0, 6.2), 0.8, (1, 1, 0.9), teal, 24, 14))
        body.append(torus("shoulder_ring_%d" % sx, (sx * 2.35, 0, 6.05), 0.78, 0.07, yellow))
        body += rivets("shoulder_%d" % sx, [(sx * 2.35 + 0.55 * math.cos(a), 0.55 * math.sin(a), 6.62) for a in [k * math.tau / 6 for k in range(6)]])
    join(body, "robot_body")
    # ---------------- bracos (pivo no ombro)
    for side, sx in (("L", -1), ("R", 1)):
        x = sx * 2.6
        parts = [cyl("upper", (x, 0, 5.35), 0.38, 1.5, navy, 18),
                 sphere("elbow", (x, 0, 4.5), 0.5, (1, 1, 1), orange, 18, 12),
                 cyl("fore", (x, 0, 3.75), 0.45, 1.3, orange, 20),
                 torus("cuff", (x, 0, 3.15), 0.5, 0.1, teal),
                 box("fist", (x, -0.05, 2.55), (1.15, 1.15, 1.05), yellow, 0.3)]
        for k in range(3):
            parts.append(cyl("knuckle_%d" % k, (x, -0.62, 2.2 + k * 0.32), 0.14, 0.9, navy, 12, rot=(0, math.pi / 2, 0)))
        parts.append(box("thumb", (x - sx * 0.62, -0.2, 2.75), (0.25, 0.5, 0.55), yellow, 0.1))
        parts += rivets("fore", [(x + 0.45 * math.cos(a), 0.45 * math.sin(a), 4.2) for a in [k * math.tau / 6 for k in range(6)]])
        arm = join(parts, "dyn_arm_" + side)
        set_origin(arm, (sx * 2.35, 0, 6.2))
    # ---------------- cabeca (pivo no pescoco)
    head = [cyl("neck", (0, 0, 6.95), 0.45, 0.6, navy, 16),
            box("head", (0, 0, 7.75), (2.3, 1.9, 1.45), cream, 0.4),
            box("visor", (0, -0.9, 7.8), (1.95, 0.2, 0.75), teal, 0.15),
            box("jaw", (0, -0.6, 7.13), (1.6, 0.9, 0.3), orange, 0.1)]
    for sx in (-1, 1):
        head.append(cyl("eye_%d" % sx, (sx * 0.5, -1.02, 7.82), 0.3, 0.16, eye, 24, rot=(math.pi / 2, 0, 0)))
        head.append(torus("eye_rim_%d" % sx, (sx * 0.5, -1.06, 7.82), 0.32, 0.06, navy, rot=(math.pi / 2, 0, 0)))
        head.append(cyl("ear_%d" % sx, (sx * 1.2, 0, 7.75), 0.32, 0.25, orange, 16, rot=(0, math.pi / 2, 0)))
        head.append(cyl("ear_bolt_%d" % sx, (sx * 1.35, 0, 7.75), 0.12, 0.2, rivet, 10, rot=(0, math.pi / 2, 0)))
    for k in range(5):
        head.append(box("grille_%d" % k, (-0.4 + k * 0.2, -1.07, 7.13), (0.09, 0.05, 0.2), dark, 0.02))
    head.append(cyl("antenna", (0.7, 0.55, 8.75), 0.05, 0.7, navy, 8))
    head.append(sphere("antenna_bulb", (0.7, 0.55, 9.15), 0.17, (1, 1, 1), mat("rb_bulb", "#FF4A5A", 0.2, emit="#FF4A5A", emit_strength=3.0), 12, 8))
    # cabine de vidro onde o piloto senta
    head.append(cyl("cockpit_ring", (0, 0.1, 8.5), 0.95, 0.12, yellow, 32))
    head.append(cyl("cockpit_seat", (0, 0.35, 8.65), 0.45, 0.2, mat("seat", "#FF4A5A", 0.6), 16))
    head += rivets("head", [(-0.95 + k * 0.38, -0.97, 8.38) for k in range(6)])
    h = join(head, "dyn_head")
    set_origin(h, (0, 0, 6.7))
    dome = sphere("dyn_head_glass", (0, 0.1, 8.55), 0.95, (1, 1, 0.85), mat("rb_glass", "#BFF6FF", 0.05, alpha=0.3), 24, 12)
    set_origin(dome, (0, 0, 6.7))
    merge_static("static")
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m22_robot.glb"))


def build_roller():
    reset()
    parts = []
    n = 12
    for k in range(n):
        y = -6.0 + (k + 0.5) * 1.0
        parts.append(cyl("seg_%d" % k, (0, y, 0), 0.42, 1.0, mat("roll_y" if k % 2 == 0 else "roll_k", "#FFC83D" if k % 2 == 0 else "#2A2440", 0.45, 0.2), 20, rot=(math.pi / 2, 0, 0)))
    for sy in (-1, 1):
        parts.append(cyl("cap_%d" % sy, (0, sy * 6.05, 0), 0.5, 0.14, mat("roll_glow", "#FF8A2B", 0.2, emit="#FF8A2B", emit_strength=3.0), 20, rot=(math.pi / 2, 0, 0)))
        for k in range(4):
            a = k * math.pi / 2
            parts.append(box("spike_%d_%d" % (sy, k), (math.cos(a) * 0.5, sy * 6.1, math.sin(a) * 0.5), (0.18, 0.12, 0.18), mat("roll_k", "#2A2440", 0.45, 0.2), 0.04))
    for k in range(6):
        y = -5.0 + k * 2.0
        parts.append(torus("ring_%d" % k, (0, y, 0), 0.43, 0.05, mat("roll_ring", "#FF4A5A", 0.4), rot=(math.pi / 2, 0, 0)))
    join(parts, "roller")
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m22_roller.glb"))


build_scene()
build_robot()
build_roller()
