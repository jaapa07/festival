"""Construtores de props autorados reutilizaveis (casas, arvores, farol, baloes, pontes...).
Cada funcao cria objetos na cena e retorna o objeto unido. Coordenadas no espaco do Blender
(Z para cima). Nomes com prefixos especiais sao animados no Godot (ver scripts/boards/board_env.gd):
  spin_*  gira no eixo Y do Godot     bob_*   flutua para cima/baixo
  sway_*  balanca levemente           drift_* deriva em circulo lento
"""
import math
from lib import *


def P(x, y, z=0.0):
    return (x, y, z)


def house(name, loc, w=1.2, d=1.0, h=1.0, wall="#FFF1DC", roof="#FF6B5A", door="#8A5A35", rot=0.0, chimney=True, window="#8FD8FF"):
    x, y, z = loc
    parts = [box(name + "_wall", (x, y, z + h / 2), (w, d, h), mat("wall_" + wall, wall, 0.7), 0.06)]
    rh = h * 0.6
    parts.append(extrude_shape(name + "_roof", [(-w / 2 - 0.12, 0), (w / 2 + 0.12, 0), (0, rh)], d + 0.2, loc=(x, y + d / 2 + 0.1, z + h - 0.02), material=mat("roof_" + roof, roof, 0.5), rot=(math.pi / 2, 0, 0), bevel=0.03))
    parts.append(box(name + "_door", (x, y - d / 2 - 0.01, z + 0.32), (0.3, 0.06, 0.6), mat("door_" + door, door, 0.6), 0.03))
    parts.append(sphere(name + "_knob", (x + 0.08, y - d / 2 - 0.05, z + 0.32), 0.03, (1, 1, 1), mat("gold_knob", "#FFC83D", 0.3, 0.8), 8, 6))
    for sx in (-1, 1):
        parts.append(box(name + "_win", (x + sx * w * 0.3, y - d / 2 - 0.01, z + h * 0.62), (0.24, 0.05, 0.24), mat("win_" + window, window, 0.1, emit=window, emit_strength=0.3), 0.02))
        parts.append(box(name + "_sill", (x + sx * w * 0.3, y - d / 2 - 0.04, z + h * 0.62 - 0.14), (0.3, 0.08, 0.04), mat("sill", "#FFFFFF"), 0.01))
    if chimney:
        parts.append(box(name + "_chim", (x + w * 0.25, y, z + h + rh * 0.55), (0.16, 0.16, 0.4), mat("brick", "#C9654A", 0.7), 0.02))
    o = join(parts, name)
    o.rotation_euler = (0, 0, rot)
    return o


def tree(name, loc, kind="round", h=1.4, leaf="#5DCB4A", trunk="#8A5A35", s=1.0, spots=False):
    x, y, z = loc
    parts = [cyl(name + "_trunk", (x, y, z + h * 0.3 * s), 0.09 * s, h * 0.6 * s, mat("trunk_" + trunk, trunk, 0.8), 10)]
    lm = mat("leaf_" + leaf, leaf, 0.6)
    if kind == "round":
        parts.append(sphere(name + "_leaf", (x, y, z + h * 0.75 * s), 0.45 * s, (1, 1, 0.95), lm, 16, 10))
        parts.append(sphere(name + "_leaf2", (x + 0.22 * s, y - 0.1 * s, z + h * 0.62 * s), 0.3 * s, (1, 1, 1), lm, 14, 10))
        parts.append(sphere(name + "_leaf3", (x - 0.2 * s, y + 0.12 * s, z + h * 0.68 * s), 0.32 * s, (1, 1, 1), lm, 14, 10))
    elif kind == "pine":
        for i, r in enumerate((0.5, 0.4, 0.28)):
            parts.append(cone(name + "_cone%d" % i, (x, y, z + (0.55 + i * 0.35) * h * 0.6 * s), r * s, 0.0, 0.55 * s, lm, 12))
    elif kind == "palm":
        parts[0] = tube(name + "_trunk", [(x, y, z), (x + 0.1 * s, y, z + 0.6 * s * h), (x + 0.25 * s, y, z + 1.2 * s * h)], 0.07 * s, mat("trunk_palm", "#B98A5A", 0.8))
        top = (x + 0.25 * s, y, z + 1.2 * s * h)
        for a in range(6):
            ang = a * math.pi / 3
            parts.append(sphere(name + "_frond%d" % a, (top[0] + math.cos(ang) * 0.35 * s, top[1] + math.sin(ang) * 0.35 * s, top[2] - 0.05), 1, (0.38 * s, 0.12 * s, 0.04 * s), lm, 12, 6, rot=(0, 0.35, ang)))
        parts.append(sphere(name + "_coco", (top[0], top[1], top[2] - 0.08), 0.08 * s, (1, 1, 1), mat("coconut", "#7A4A2A"), 8, 6))
    elif kind == "mushroom":
        parts[0] = cyl(name + "_stem", (x, y, z + 0.3 * s * h), 0.12 * s, 0.6 * s * h, mat("stem", "#FFF1DC", 0.7), 12)
        parts.append(sphere(name + "_cap", (x, y, z + 0.65 * s * h), 0.42 * s, (1, 1, 0.5), mat("cap_" + leaf, leaf, 0.4), 18, 10))
        for k in (range(4) if spots else []):
            a = k * math.pi / 2 + 0.4
            parts.append(sphere(name + "_dot%d" % k, (x + math.cos(a) * 0.22 * s, y + math.sin(a) * 0.22 * s, z + 0.78 * s * h), 0.06 * s, (1, 1, 0.4), mat("cap_dot", "#FFFFFF"), 8, 6))
    return join(parts, name)


def bush(name, loc, col="#3FA535", s=1.0, flowers=None):
    x, y, z = loc
    m = mat("bush_" + col, col, 0.65)
    parts = [sphere(name + "_b0", (x, y, z + 0.18 * s), 0.3 * s, (1.2, 1, 0.8), m, 14, 8),
             sphere(name + "_b1", (x + 0.25 * s, y + 0.05 * s, z + 0.14 * s), 0.22 * s, (1, 1, 0.9), m, 12, 8),
             sphere(name + "_b2", (x - 0.24 * s, y - 0.04 * s, z + 0.14 * s), 0.22 * s, (1, 1, 0.9), m, 12, 8)]
    if flowers:
        cols = flowers if isinstance(flowers, (list, tuple)) else [flowers]
        for k in range(5):
            fm = mat("flower_" + cols[k % len(cols)], cols[k % len(cols)], 0.4)
            a = k * 1.3
            parts.append(sphere(name + "_f%d" % k, (x + math.cos(a) * 0.25 * s, y + math.sin(a) * 0.18 * s, z + 0.32 * s), 0.05 * s, (1, 1, 1), fm, 8, 6))
    return join(parts, name)


def rock(name, loc, s=1.0, col="#B9B2A8"):
    x, y, z = loc
    o = sphere(name, (x, y, z + 0.15 * s), 0.35 * s, (1.2, 1.0, 0.7), mat("rock_" + col, col, 0.85), 7, 5)
    for p in o.data.polygons:
        p.use_smooth = False
    return o


def crate(name, loc, s=1.0, rot=0.0):
    x, y, z = loc
    w = mat("crate_wood", "#C98A4B", 0.7)
    d = mat("crate_dark", "#8A5A35", 0.7)
    parts = [box(name + "_c", (x, y, z + 0.25 * s), (0.5 * s, 0.5 * s, 0.5 * s), w, 0.03)]
    for sx in (-1, 1):
        parts.append(box(name + "_band", (x, y + sx * 0.255 * s, z + 0.25 * s), (0.5 * s, 0.02, 0.1 * s), d, 0.01))
    o = join(parts, name)
    o.rotation_euler = (0, 0, rot)
    return o


def barrel(name, loc, s=1.0, col="#B87A4B"):
    x, y, z = loc
    parts = [cyl(name + "_b", (x, y, z + 0.3 * s), 0.22 * s, 0.6 * s, mat("barrel_" + col, col, 0.7), 16)]
    for hz in (0.1, 0.5):
        parts.append(torus(name + "_hoop", (x, y, z + hz * s), 0.225 * s, 0.015 * s, mat("hoop", "#5A5873", 0.4, 0.6)))
    return join(parts, name)


def lamp(name, loc, h=1.6, light="#FFE9A0"):
    x, y, z = loc
    iron = mat("iron", "#3A3550", 0.4, 0.6)
    parts = [cyl(name + "_pole", (x, y, z + h / 2), 0.04, h, iron, 10),
             cyl(name + "_base", (x, y, z + 0.06), 0.12, 0.12, iron, 12),
             box(name + "_lamp", (x, y, z + h + 0.1), (0.2, 0.2, 0.24), mat("lamp_glow", light, 0.2, emit=light, emit_strength=3.0), 0.03),
             cone(name + "_cap", (x, y, z + h + 0.27), 0.17, 0.0, 0.12, iron, 4, rot=(0, 0, math.pi / 4))]
    return join(parts, name)


def fence(name, a, b, col="#FFFFFF", h=0.4):
    ax, ay, az = a
    bx, by, bz = b
    L = math.hypot(bx - ax, by - ay)
    n = max(2, int(L / 0.4))
    m = mat("fence_" + col, col, 0.6)
    parts = []
    for i in range(n + 1):
        t = i / n
        parts.append(box(name + "_p%d" % i, (ax + (bx - ax) * t, ay + (by - ay) * t, az + h / 2), (0.07, 0.07, h), m, 0.015))
    ang = math.atan2(by - ay, bx - ax)
    for hz in (0.15, 0.32):
        parts.append(box(name + "_rail", ((ax + bx) / 2, (ay + by) / 2, az + hz * h / 0.4), (L, 0.04, 0.05), m, 0.01, rot=(0, 0, ang)))
    return join(parts, name)


def balloon(name, loc, s=1.0, a="#FF4A5A", b="#FFF6E5"):
    """Balao de ar quente com listras (nome deve comecar com bob_ para flutuar)."""
    x, y, z = loc
    parts = []
    for k in range(8):
        ang = k * math.pi / 4
        col = a if k % 2 == 0 else b
        parts.append(sphere(name + "_g%d" % k, (x, y, z + 1.4 * s), 0.8 * s, (1, 1, 1.15), mat("balloon_" + col, col, 0.4), 16, 12))
        break
    # gomos: faixas verticais como toros finos
    for k in range(6):
        parts.append(torus(name + "_stripe%d" % k, (x, y, z + 1.4 * s), 0.81 * s, 0.035 * s, mat("balloon_" + b, b, 0.4), rot=(math.pi / 2, 0, k * math.pi / 6), scale=(1, 1, 1.15)))
    parts.append(torus(name + "_ring", (x, y, z + 0.66 * s), 0.3 * s, 0.03 * s, mat("brass", "#E5B54A", 0.3, 0.8)))
    for k in range(4):
        ang = k * math.pi / 2 + math.pi / 4
        parts.append(tube(name + "_rope%d" % k, [(x + math.cos(ang) * 0.3 * s, y + math.sin(ang) * 0.3 * s, z + 0.66 * s), (x + math.cos(ang) * 0.2 * s, y + math.sin(ang) * 0.2 * s, z + 0.3 * s)], 0.01 * s, mat("rope", "#C9A87A")))
    parts.append(box(name + "_basket", (x, y, z + 0.2 * s), (0.42 * s, 0.42 * s, 0.3 * s), mat("basket", "#B87A4B", 0.8), 0.05))
    return join(parts, name)


def dirigible(name, loc, s=1.0, body="#FFC83D", fin="#FF6B5A"):
    x, y, z = loc
    parts = [sphere(name + "_hull", (x, y, z), 1.0 * s, (1.8, 0.7, 0.7), mat("blimp_" + body, body, 0.4), 24, 14)]
    for k in range(4):
        ang = k * math.pi / 2
        parts.append(box(name + "_fin%d" % k, (x - 1.6 * s, y + math.cos(ang) * 0.4 * s, z + math.sin(ang) * 0.4 * s), (0.5 * s, 0.05 * s, 0.4 * s), mat("fin_" + fin, fin, 0.5), 0.02, rot=(ang, 0, 0)))
    parts.append(box(name + "_gond", (x, y, z - 0.75 * s), (0.9 * s, 0.35 * s, 0.25 * s), mat("gond", "#8A5A35", 0.6), 0.06))
    parts.append(cyl(name + "_prop", (x - 0.55 * s, y, z - 0.75 * s), 0.18 * s, 0.03, mat("iron", "#3A3550", 0.4, 0.6), 12, rot=(0, math.pi / 2, 0)))
    for k in range(3):
        parts.append(box(name + "_win%d" % k, (x - 0.25 * s + k * 0.25 * s, y - 0.18 * s, z - 0.72 * s), (0.12 * s, 0.02, 0.1 * s), mat("win_#8FD8FF", "#8FD8FF", 0.1, emit="#8FD8FF", emit_strength=0.3), 0.01))
    parts.append(torus(name + "_band", (x + 0.3 * s, y, z), 0.71 * s, 0.03 * s, mat("blimp_band", fin, 0.4), rot=(0, math.pi / 2, 0)))
    return join(parts, name)


def lighthouse(name, loc, s=1.0):
    x, y, z = loc
    parts = [cone(name + "_tower", (x, y, z + 1.4 * s), 0.6 * s, 0.4 * s, 2.8 * s, mat("lh_white", "#FFFFFF", 0.5), 24)]
    for k in range(3):
        parts.append(cyl(name + "_stripe%d" % k, (x, y, z + (0.5 + k * 0.9) * s), (0.58 - k * 0.07) * s, 0.3 * s, mat("lh_red", "#FF4A5A", 0.5), 24))
    parts.append(cyl(name + "_deck", (x, y, z + 2.85 * s), 0.6 * s, 0.1 * s, mat("iron", "#3A3550", 0.4, 0.6), 24))
    parts.append(cyl(name + "_lamp", (x, y, z + 3.15 * s), 0.32 * s, 0.5 * s, mat("lh_light", "#FFF59A", 0.1, emit="#FFE94A", emit_strength=4.0), 16))
    parts.append(cone(name + "_roof", (x, y, z + 3.6 * s), 0.42 * s, 0.0, 0.45 * s, mat("lh_red", "#FF4A5A", 0.5), 16))
    parts.append(box(name + "_door", (x, y - 0.55 * s, z + 0.3 * s), (0.3 * s, 0.1, 0.55 * s), mat("door_#8A5A35", "#8A5A35"), 0.04))
    return join(parts, name)


def windmill(name, loc, s=1.0, wall="#FFF1DC", roof="#5A6CFF"):
    """Retorna (corpo, pas). As pas devem se chamar spin_* para girar."""
    x, y, z = loc
    body = join([cone(name + "_body", (x, y, z + 1.0 * s), 0.6 * s, 0.42 * s, 2.0 * s, mat("wall_" + wall, wall, 0.7), 16),
                 cone(name + "_roof", (x, y, z + 2.3 * s), 0.5 * s, 0.0, 0.7 * s, mat("roof_" + roof, roof, 0.5), 16),
                 box(name + "_door", (x, y - 0.55 * s, z + 0.3 * s), (0.3 * s, 0.1, 0.55 * s), mat("door_#8A5A35", "#8A5A35"), 0.04)], name)
    blades = []
    hub = (x, y - 0.55 * s, z + 1.8 * s)
    for k in range(4):
        ang = k * math.pi / 2
        blades.append(box(name + "_blade%d" % k, (hub[0] + math.cos(ang) * 0.7 * s, hub[1], hub[2] + math.sin(ang) * 0.7 * s), (1.2 * s, 0.04, 0.26 * s), mat("blade", "#FFFFFF", 0.6), 0.02, rot=(0, -ang, 0)))
    blades.append(cyl(name + "_hub", hub, 0.12 * s, 0.1, mat("iron", "#3A3550", 0.4, 0.6), 12, rot=(math.pi / 2, 0, 0)))
    bl = join(blades, "spin_" + name + "_blades")
    bpy.context.scene.cursor.location = hub
    bpy.ops.object.select_all(action="DESELECT")
    bl.select_set(True)
    bpy.context.view_layer.objects.active = bl
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    bpy.context.scene.cursor.location = (0, 0, 0)
    return body, bl


def bridge(name, a, b, width=1.2, col="#B87A4B", rails=True, arch=0.0):
    """Ponte de tabuas de a ate b (pontos 3D)."""
    ax, ay, az = a
    bx, by, bz = b
    L = math.hypot(bx - ax, by - ay)
    ang = math.atan2(by - ay, bx - ax)
    n = max(3, int(L / 0.3))
    parts = []
    wood = mat("plank_" + col, col, 0.7)
    for i in range(n):
        t = (i + 0.5) / n
        h = math.sin(t * math.pi) * arch
        px, py, pz = ax + (bx - ax) * t, ay + (by - ay) * t, az + (bz - az) * t + h
        parts.append(box(name + "_pl%d" % i, (px, py, pz), (L / n * 0.9, width, 0.08), wood, 0.015, rot=(0, 0, ang)))
    if rails:
        rope = mat("rope", "#C9A87A")
        for side in (-1, 1):
            ox, oy = -math.sin(ang) * width / 2 * side, math.cos(ang) * width / 2 * side
            pts = []
            for i in range(n + 1):
                t = i / n
                pts.append((ax + (bx - ax) * t + ox, ay + (by - ay) * t + oy, az + (bz - az) * t + math.sin(t * math.pi) * arch + 0.45))
            parts.append(tube(name + "_rail%d" % side, pts, 0.03, rope))
            for i in (0, n):
                t = i / n
                parts.append(cyl(name + "_post%d%d" % (side, i), (ax + (bx - ax) * t + ox, ay + (by - ay) * t + oy, az + (bz - az) * t + 0.25), 0.06, 0.6, wood, 10))
    return join(parts, name)


def cloud(name, loc, s=1.0, col="#FFFFFF"):
    x, y, z = loc
    m = mat("cloud_" + col, col, 0.9)
    parts = [sphere(name + "_c0", (x, y, z), 0.8 * s, (1.4, 1, 0.7), m, 16, 10),
             sphere(name + "_c1", (x + 0.8 * s, y, z - 0.1 * s), 0.6 * s, (1.2, 1, 0.8), m, 14, 8),
             sphere(name + "_c2", (x - 0.8 * s, y + 0.1 * s, z - 0.1 * s), 0.55 * s, (1.2, 1, 0.8), m, 14, 8),
             sphere(name + "_c3", (x + 0.2 * s, y + 0.2 * s, z + 0.35 * s), 0.55 * s, (1, 1, 0.9), m, 14, 8)]
    return join(parts, name)


def sailboat(name, loc, s=1.0, hull="#FF8A2B", sail="#FFFFFF"):
    x, y, z = loc
    parts = [sphere(name + "_hull", (x, y, z + 0.1 * s), 1, (0.7 * s, 0.28 * s, 0.22 * s), mat("hull_" + hull, hull, 0.5), 16, 8),
             box(name + "_deck", (x, y, z + 0.2 * s), (1.1 * s, 0.4 * s, 0.06 * s), mat("plank_#B87A4B", "#B87A4B", 0.7), 0.02),
             cyl(name + "_mast", (x, y, z + 0.8 * s), 0.03 * s, 1.2 * s, mat("trunk_#8A5A35", "#8A5A35", 0.8), 8),
             extrude_shape(name + "_sail", [(0.05, 0.3), (0.6, 0.3), (0.05, 1.3)], 0.02, loc=(x, y, z), material=mat("sail_" + sail, sail, 0.6), rot=(math.pi / 2, 0, 0)),
             box(name + "_flag", (x + 0.1 * s, y, z + 1.45 * s), (0.2 * s, 0.01, 0.1 * s), mat("flag_" + hull, hull), 0.005)]
    return join(parts, name)


def flag_pole(name, loc, h=2.0, col="#FF4A5A"):
    x, y, z = loc
    return join([cyl(name + "_pole", (x, y, z + h / 2), 0.035, h, mat("pole", "#FFFFFF", 0.4), 8),
                 sphere(name + "_top", (x, y, z + h + 0.04), 0.06, (1, 1, 1), mat("gold_knob", "#FFC83D", 0.3, 0.8), 8, 6),
                 extrude_shape(name + "_flag", [(0, 0), (0.6, -0.15), (0, -0.35)], 0.02, loc=(x, y, z + h - 0.02), material=mat("flag_" + col, col), rot=(math.pi / 2, 0, 0))], name)


def gull(name, loc, s=1.0):
    x, y, z = loc
    w = mat("gull_white", "#FFFFFF", 0.6)
    parts = [sphere(name + "_body", (x, y, z), 1, (0.18 * s, 0.07 * s, 0.07 * s), w, 12, 8),
             sphere(name + "_head", (x + 0.15 * s, y, z + 0.04 * s), 0.06 * s, (1, 1, 1), w, 10, 8),
             cone(name + "_beak", (x + 0.23 * s, y, z + 0.03 * s), 0.02 * s, 0.0, 0.07 * s, mat("beak_y", "#FFB23F"), 8, rot=(0, math.pi / 2, 0))]
    for sd in (-1, 1):
        parts.append(box(name + "_wing", (x, y + sd * 0.2 * s, z + 0.05 * s), (0.14 * s, 0.32 * s, 0.015), w, 0.005, rot=(sd * 0.3, 0, 0)))
    return join(parts, name)


def stall(name, loc, col="#FF6BB5", rot=0.0, goods=("#FF4A5A", "#FFC83D", "#2DBE6C")):
    x, y, z = loc
    wood = mat("stall_wood", "#B87A4B", 0.7)
    parts = [box(name + "_counter", (x, y, z + 0.4), (1.3, 0.6, 0.8), wood, 0.05)]
    for sx in (-0.6, 0.6):
        parts.append(cyl(name + "_post", (x + sx, y - 0.25, z + 1.0), 0.04, 1.2, wood, 8))
    for i in range(5):
        c = col if i % 2 == 0 else "#FFFFFF"
        parts.append(box(name + "_aw%d" % i, (x - 0.52 + i * 0.26, y, z + 1.6), (0.26, 0.9, 0.05), mat("awn_" + c, c, 0.5), 0.01, rot=(math.radians(-15), 0, 0)))
    for i, g in enumerate(goods):
        parts.append(sphere(name + "_g%d" % i, (x - 0.35 + i * 0.35, y - 0.05, z + 0.92), 0.13, (1, 1, 1), mat("good_" + g, g, 0.4), 12, 8))
    o = join(parts, name)
    o.rotation_euler = (0, 0, rot)
    return o


def ground_disc(name, loc, r, h, top="#5DCB4A", side="#E8C27A", verts=48):
    """Ilha/plataforma redonda com topo gramado e lateral de terra (estilo diorama)."""
    x, y, z = loc
    side_o = cyl(name + "_side", (x, y, z - h / 2), r, h, mat("soil_" + side, side, 0.8), verts, bevel=0.06)
    top_o = cyl(name + "_top", (x, y, z + 0.02), r + 0.04, 0.12, mat("grass_" + top, top, 0.75), verts, bevel=0.05)
    return join([side_o, top_o], name)


def ground_poly(name, pts, z, h, top="#5DCB4A", side="#E8C27A", bevel=0.08):
    """Plataforma de contorno arbitrario (lista de pontos XY), topo em z."""
    side_o = extrude_shape(name + "_side", pts, h, loc=(0, 0, z - h), material=mat("soil_" + side, side, 0.8), bevel=bevel)
    top_o = extrude_shape(name + "_top", pts, 0.12, loc=(0, 0, z - 0.06), material=mat("grass_" + top, top, 0.75), bevel=bevel * 0.6)
    top_o.scale = (1.0, 1.0, 1.0)
    return join([side_o, top_o], name)


def rounded_rect_pts(cx, cy, w, h, r, seg=6):
    pts = []
    corners = [(cx + w / 2 - r, cy + h / 2 - r, 0), (cx - w / 2 + r, cy + h / 2 - r, math.pi / 2),
               (cx - w / 2 + r, cy - h / 2 + r, math.pi), (cx + w / 2 - r, cy - h / 2 + r, 3 * math.pi / 2)]
    for (ox, oy, a0) in corners:
        for k in range(seg + 1):
            a = a0 + k * (math.pi / 2) / seg
            pts.append((ox + math.cos(a) * r, oy + math.sin(a) * r))
    return pts


def water_plane(name, pts, z, col="#4FC3FF"):
    """Superficie de agua (o Godot aplica shader de agua em objetos water_*)."""
    o = extrude_shape("water_" + name, pts, 0.02, loc=(0, 0, z), material=mat("water_" + col, col, 0.1, alpha=0.85))
    return o
