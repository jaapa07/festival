"""Pecas autoradas compartilhadas pelos minigames em dupla (m13..m18).
Coordenadas do Blender (Z para cima, +Y = fundo da cena; no Godot +Y vira -Z).
Cores das equipes: azul #2F7BFF (equipe 0) e vermelho #FF4A5A (equipe 1).
"""
import math
import bmesh
from lib import *
from lib_props import *

BLUE = "#2F7BFF"
RED = "#FF4A5A"
TEAM = (BLUE, RED)
TEAM_LIGHT = ("#8FC0FF", "#FFA3AC")
CREAM = "#FFF6E5"
BROWN = "#5A3A22"
GOLD = "#FFC83D"


def tmat(t, rough=0.45):
    c = TEAM[t]
    return mat("team_" + c, c, rough)


def cut_above(o, z):
    """Remove a parte da malha acima de z e fecha o buraco (casco/tigela)."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, z), plane_no=(0, 0, 1), clear_outer=True)
    bmesh.ops.holes_fill(bm, edges=bm.edges[:], sides=0)
    bm.to_mesh(o.data)
    bm.free()
    return o


def hull_shape(name, loc, length, width, depth, material):
    """Casco arredondado (meio elipsoide) com o topo plano em loc.z."""
    x, y, z = loc
    o = sphere(name, (0, 0, 0), 1.0, (width / 2, length / 2, depth), material, 32, 16)
    cut_above(o, 0.0)
    # bico levemente puxado para cima
    for v in o.data.vertices:
        fy = v.co.y / (length / 2)
        if fy > 0.4:
            v.co.z += (fy - 0.4) * depth * 0.45
    o.location = (x, y, z)
    apply_all(o)
    return o


def rowboat(name, t, length=3.0, width=1.35, depth=0.5, seats=2, oars=False):
    """Barco a remo no centro da origem, proa para +Y. Casco creme com faixa da equipe."""
    col = TEAM[t]
    parts = [hull_shape(name + "_hull", (0, 0, 0.32), length, width, depth, mat("hull_cream", "#FFF1DC", 0.5))]
    parts.append(hull_shape(name + "_band", (0, 0, 0.18), length * 1.02, width * 1.03, depth * 0.62, mat("team_" + col, col, 0.45)))
    parts.append(torus(name + "_rim", (0, 0, 0.33), 1.0, 0.07, mat("rim_wood", "#A86B3C", 0.6), scale=(width / 2 - 0.02, length / 2 - 0.05, 1.0)))
    parts.append(cyl(name + "_floor", (0, 0, 0.34), 1.0, 0.04, mat("deck_wood", "#D9A066", 0.7), 32, scale=(width / 2 - 0.12, length / 2 - 0.2, 1)))
    for k in range(seats):
        yy = -length * 0.22 + k * length * 0.44 / max(1, seats - 1) if seats > 1 else 0.0
        parts.append(box(name + "_seat%d" % k, (0, yy, 0.42), (width * 0.82, 0.28, 0.08), mat("seat_wood", "#A86B3C", 0.6), 0.03))
    # bandeirinha da equipe na popa e lanterna na proa
    parts.append(cyl(name + "_mast", (0, -length * 0.45, 0.8), 0.03, 0.9, mat("pole", "#FFFFFF", 0.4), 8))
    parts.append(extrude_shape(name + "_flag", [(0, 0), (0.45, -0.12), (0, -0.28)], 0.02, loc=(0, -length * 0.45, 1.24),
                               material=mat("team_" + col, col, 0.45), rot=(math.pi / 2, 0, math.pi / 2)))
    parts.append(sphere(name + "_knob", (0, -length * 0.45, 1.27), 0.05, (1, 1, 1), mat("gold_knob", GOLD, 0.3, 0.8), 8, 6))
    # numero/emblema na lateral: estrela da equipe
    for sx in (-1, 1):
        parts.append(extrude_shape(name + "_star%d" % sx, star_points(5, 0.16, 0.07), 0.03,
                                   loc=(sx * (width / 2 + 0.02), length * 0.18, 0.2), material=mat("star_cream", CREAM, 0.4),
                                   rot=(0, sx * math.pi / 2, 0)))
    if oars:
        for sx in (-1, 1):
            parts.append(oar(name + "_oar%d" % sx, (sx * (width / 2 + 0.5), 0.1, 0.42), sx))
    return join(parts, name)


def oar(name, loc, side=1):
    x, y, z = loc
    wood = mat("oar_wood", "#C98A4B", 0.6)
    shaft = cyl(name + "_shaft", (x, y, z), 0.04, 1.6, wood, 8, rot=(0, math.pi / 2 + side * 0.25, 0))
    blade = box(name + "_blade", (x + side * 0.72, y, z - 0.2), (0.45, 0.04, 0.2), wood, 0.03, rot=(0, side * 0.25, 0))
    return join([shaft, blade], name)


def buoy(name, loc, col=RED, s=1.0):
    x, y, z = loc
    parts = [sphere(name + "_ball", (x, y, z + 0.2 * s), 0.55 * s, (1, 1, 0.8), mat("buoy_" + col, col, 0.4), 20, 12),
             cyl(name + "_band", (x, y, z + 0.28 * s), 0.53 * s, 0.18 * s, mat("buoy_white", "#FFFFFF", 0.4), 20),
             cone(name + "_top", (x, y, z + 0.9 * s), 0.18 * s, 0.05 * s, 0.7 * s, mat("buoy_" + col, col, 0.4), 12),
             sphere(name + "_lamp", (x, y, z + 1.3 * s), 0.13 * s, (1, 1, 1), mat("lamp_glow", "#FFF59A", 0.2, emit="#FFE94A", emit_strength=3.0), 12, 8)]
    return join(parts, name)


def rock(name, loc, s=1.0, col="#8E8AA0", top="#A9A5BA", rot=0.0):
    """Rocha arredondada empilhada (3 calombos autorados)."""
    x, y, z = loc
    c = math.cos(rot)
    sn = math.sin(rot)
    def R(dx, dy):
        return (x + dx * c - dy * sn, y + dx * sn + dy * c)
    parts = []
    for (dx, dy, dz, r, sc) in ((0, 0, 0.1, 0.75, (1.0, 0.9, 0.85)), (0.45, 0.25, 0.0, 0.5, (1.0, 1.0, 0.8)), (-0.35, -0.3, 0.0, 0.45, (1.1, 0.9, 0.7))):
        px, py = R(dx * s, dy * s)
        parts.append(sphere(name + "_b", (px, py, z + dz * s), r * s, sc, mat("rock_" + col, col, 0.85), 14, 10))
    px, py = R(0.05 * s, -0.05 * s)
    parts.append(sphere(name + "_t", (px, py, z + 0.55 * s), 0.38 * s, (1, 1, 0.5), mat("rock_" + top, top, 0.85), 12, 8))
    return join(parts, name)


def reed_clump(name, loc, s=1.0):
    x, y, z = loc
    parts = []
    for k, (dx, dy, h, a) in enumerate(((0, 0, 1.0, 0.0), (0.12, 0.05, 0.8, 0.2), (-0.1, 0.08, 0.9, -0.25), (0.05, -0.12, 0.7, 0.1))):
        parts.append(cyl(name + "_s%d" % k, (x + dx * s, y + dy * s, z + h * s / 2), 0.025 * s, h * s, mat("reed", "#3FA535", 0.7), 6, rot=(a * 0.4, a, 0)))
        parts.append(cyl(name + "_c%d" % k, (x + dx * s + math.sin(a) * h * 0.2 * s, y + dy * s, z + h * s), 0.05 * s, 0.22 * s, mat("cattail", "#8A5A35", 0.7), 8, rot=(a * 0.4, a, 0)))
    return join(parts, name)


def lily(name, loc, s=1.0, flower=True):
    x, y, z = loc
    pad = cyl(name + "_pad", (x, y, z), 0.45 * s, 0.04, mat("lily_pad", "#4CBF5A", 0.6), 20)
    parts = [pad]
    if flower:
        for k in range(5):
            a = k * math.tau / 5
            parts.append(sphere(name + "_p%d" % k, (x + math.cos(a) * 0.09 * s, y + math.sin(a) * 0.09 * s, z + 0.08 * s), 0.08 * s, (1.4, 0.7, 0.6), mat("lily_petal", "#FFB3D1", 0.5), 10, 6, rot=(0, 0, a)))
        parts.append(sphere(name + "_c", (x, y, z + 0.1 * s), 0.05 * s, (1, 1, 1), mat("gold_knob", GOLD, 0.3, 0.8), 8, 6))
    return join(parts, name)


def pennants(name, a, b, n=10, cols=(BLUE, GOLD, RED, "#FFFFFF"), sag=0.4):
    """Varal de bandeirolas entre a e b."""
    parts = []
    pts = []
    for k in range(n + 1):
        f = k / n
        px = a[0] + (b[0] - a[0]) * f
        py = a[1] + (b[1] - a[1]) * f
        pz = a[2] + (b[2] - a[2]) * f - math.sin(f * math.pi) * sag
        pts.append((px, py, pz))
    parts.append(tube(name + "_line", pts, 0.015, mat("rope", "#E8CFA0", 0.8)))
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    for k in range(n):
        f = (k + 0.5) / n
        px = a[0] + (b[0] - a[0]) * f
        py = a[1] + (b[1] - a[1]) * f
        pz = a[2] + (b[2] - a[2]) * f - math.sin(f * math.pi) * sag
        c = cols[k % len(cols)]
        tri = extrude_shape(name + "_f%d" % k, [(-0.14, 0), (0.14, 0), (0, -0.32)], 0.01, loc=(0, 0, 0), material=mat("flag_" + c, c, 0.5), rot=(math.pi / 2, 0, 0))
        tri.rotation_euler = (0, 0, ang)
        tri.location = (px, py, pz)
        apply_all(tri)
        parts.append(tri)
    return join(parts, name)


def banner_post(name, loc, t, h=2.4, label=None):
    """Mastro com estandarte vertical da equipe."""
    x, y, z = loc
    col = TEAM[t]
    parts = [cyl(name + "_pole", (x, y, z + h / 2), 0.05, h, mat("pole_wood", "#8A5A35", 0.6), 10),
             sphere(name + "_top", (x, y, z + h + 0.06), 0.09, (1, 1, 1), mat("gold_knob", GOLD, 0.3, 0.8), 10, 8),
             box(name + "_bar", (x, y, z + h - 0.08), (0.8, 0.06, 0.06), mat("pole_wood", "#8A5A35", 0.6), 0.02)]
    pts = [(-0.36, 0), (0.36, 0), (0.36, -1.0), (0, -0.78), (-0.36, -1.0)]
    parts.append(extrude_shape(name + "_cloth", pts, 0.03, loc=(x, y - 0.03, z + h - 0.1), material=mat("team_" + col, col, 0.45), rot=(math.pi / 2, 0, 0)))
    parts.append(extrude_shape(name + "_emb", star_points(5, 0.16, 0.07), 0.02, loc=(x, y - 0.07, z + h - 0.48), material=mat("star_cream", CREAM, 0.4), rot=(math.pi / 2, 0, 0)))
    return join(parts, name)


def big_cloud(name, loc, s=1.0):
    return cloud(name, loc, s)


def floating_island(name, loc, r, h=1.6, top="#5DCB4A", side="#E8C27A", under="#C9955A"):
    """Ilha flutuante: disco gramado + cone de terra por baixo."""
    x, y, z = loc
    parts = [ground_disc(name + "_disc", (x, y, z), r, 0.5, top, side)]
    parts.append(cone(name + "_under", (x, y, z - 0.5 - h / 2), r * 0.95, r * 0.2, h, mat("soil_" + under, under, 0.85), 32))
    return join(parts, name)


def finish():
    merge_static()
    uv_unwrap_all()
