"""m25 Chuva de Moedas: praca de festival ao entardecer com piso de mosaico, coreto, roda-gigante,
barracas, bandeirinhas e lampioes.
Saidas:
  assets/minigames/m25/m25.glb        cenario (piso jogavel: disco de raio 8.4 em Godot, topo em y=0)
                                      dyn_wheel: roda-gigante (gira no eixo Godot Z, pivo no cubo)
  assets/minigames/m25/m25_coin.glb   moeda (em pe, gira no eixo vertical)
  assets/minigames/m25/m25_gem.glb    gema lapidada
  assets/minigames/m25/m25_bomb.glb   bomba de confete (pavio no topo)
Coordenadas de autoria em Godot via G(x, y, z).
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import *
from lib_props import *
from board_common import set_origin

OUT = os.path.join(ASSETS, "minigames", "m25")
R_PLAY = 8.4


def G(x, y, z):
    return (x, -z, y)


def bunting(name, a, b, sag, cols):
    """Varal de bandeirinhas triangulares entre dois pontos (Godot)."""
    parts = []
    n = 12
    pts = []
    for i in range(n + 1):
        t = i / n
        p = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - math.sin(t * math.pi) * sag, a[2] + (b[2] - a[2]) * t)
        pts.append(G(*p))
    parts.append(tube(name + "_cord", pts, 0.025, mat("cord", "#FFF6E5", 0.6)))
    ang = math.atan2(-(b[2] - a[2]), b[0] - a[0])
    for i in range(1, n):
        t = i / n
        p = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - math.sin(t * math.pi) * sag, a[2] + (b[2] - a[2]) * t)
        c = cols[i % len(cols)]
        tri = extrude_shape(name + "_f%d" % i, [(-0.2, 0), (0.2, 0), (0, -0.42)], 0.02, loc=(0, 0, 0), material=mat("flag_" + c, c, 0.5), rot=(math.pi / 2, 0, 0))
        tri.location = G(*p)
        tri.rotation_euler = (0, 0, ang)
        apply_all(tri)
        parts.append(tri)
    return join(parts, name)


def build_scene():
    reset()
    stone = mat("plaza_stone", "#F2DDB0", 0.85)
    stone_d = mat("plaza_stone_d", "#E2C48E", 0.85)
    gold = mat("gold", "#FFC83D", 0.3, 0.6)
    white = mat("white", "#FFF6E5", 0.6)
    # ---------------- chao ao redor e praca
    ground_disc("lawn", G(0, -0.25, 0), 24.0, 1.4, top="#5DCB4A", side="#E8C27A", verts=64)
    cyl("plaza_base", G(0, -0.2, 0), R_PLAY + 0.5, 0.42, mat("curb", "#C9A87A", 0.8), 72, bevel=0.08)
    cyl("plaza_top", G(0, -0.06, 0), R_PLAY + 0.25, 0.12, stone, 72, bevel=0.04)
    # anel de pedras arredondadas (paralelepipedos) em 3 aneis
    for ring, (r, n) in enumerate([(2.9, 18), (5.4, 32), (7.7, 44)]):
        for k in range(n):
            a = (k + 0.5 * (ring % 2)) * math.tau / n
            c = ["#FF8A9A", "#FFC83D", "#7EC8FF", "#2DBE6C"][(k + ring) % 4] if ring != 1 else ("#FFF6E5" if k % 2 else "#E2C48E")
            box("tile_%d_%d" % (ring, k), G(math.cos(a) * r, 0.01, math.sin(a) * r), (0.62, 0.42, 0.06), mat("tile_" + c, c, 0.7), 0.05, rot=(0, 0, -a))
    # mosaico central: sol-estrela dourado com raios
    extrude_shape("mosaic_star", star_points(8, 1.9, 0.9), 0.04, loc=(0, 0, 0.0), material=gold, bevel=0.02)
    cyl("mosaic_core", G(0, 0.03, 0), 0.75, 0.04, mat("mosaic_red", "#FF4A5A", 0.5), 32)
    torus("mosaic_ring", G(0, 0.02, 0), 2.25, 0.05, stone_d, seg=64, mseg=6, scale=(1, 1, 0.4))
    torus("mosaic_ring2", G(0, 0.02, 0), 4.15, 0.05, stone_d, seg=64, mseg=6, scale=(1, 1, 0.4))
    torus("plaza_rim", G(0, 0.02, 0), R_PLAY + 0.15, 0.12, mat("rim", "#B87A4B", 0.7), seg=96, mseg=8)
    # ---------------- lampioes e varais de bandeirinhas
    posts = []
    for k in range(10):
        a = k * math.tau / 10 + 0.31
        p = (math.cos(a) * (R_PLAY + 0.9), 0.0, math.sin(a) * (R_PLAY + 0.9))
        posts.append(p)
        cyl("post_%d" % k, G(p[0], 1.6, p[2]), 0.09, 3.2, mat("post", "#5A3A22", 0.6), 12)
        cyl("post_base_%d" % k, G(p[0], 0.15, p[2]), 0.22, 0.3, mat("post_base", "#3A3550", 0.5, 0.4), 16, bevel=0.03)
        sphere("post_lamp_%d" % k, G(p[0], 3.35, p[2]), 0.28, (1, 1, 1.1), mat("lamp_glow", "#FFE9A0", 0.2, emit="#FFD36A", emit_strength=3.0), 16, 10)
        cone("post_cap_%d" % k, G(p[0], 3.68, p[2]), 0.3, 0.05, 0.25, mat("post_cap", "#FF4A5A", 0.5), 16)
    cols = ["#FF4A5A", "#FFC83D", "#2DBE6C", "#2F7BFF", "#FF8AD8", "#FF8A2B"]
    for k in range(10):
        a = posts[k]
        b = posts[(k + 1) % 10]
        bunting("flags_%d" % k, (a[0], 3.15, a[2]), (b[0], 3.15, b[2]), 0.6, cols[k % 3:] + cols[:k % 3])
    # ---------------- coreto (fundo)
    cz = -12.5
    cyl("bandstand_base", G(0, 0.4, cz), 3.0, 0.8, white, 8, bevel=0.08)
    cyl("bandstand_step", G(0, 0.15, cz + 2.9), 1.2, 0.3, white, 8, bevel=0.05)
    for k in range(8):
        a = k * math.tau / 8 + math.pi / 8
        cyl("bandstand_col_%d" % k, G(math.cos(a) * 2.6, 2.0, cz + math.sin(a) * 2.6), 0.12, 2.4, mat("col_white", "#FFFFFF", 0.4), 12)
        box("bandstand_rail_%d" % k, G(math.cos(a + 0.39) * 2.45, 1.05, cz + math.sin(a + 0.39) * 2.45), (0.08, 1.9, 0.08), mat("rail_pink", "#FF8AD8", 0.5), 0.02, rot=(0, 0, -(a + 0.39) + math.pi / 2))
    cone("bandstand_roof", G(0, 3.9, cz), 3.4, 0.2, 1.6, mat("roof_red", "#FF4A5A", 0.5), 8)
    for k in range(8):
        a = k * math.tau / 8
        box("roof_stripe_%d" % k, G(math.cos(a) * 1.7, 3.95, cz + math.sin(a) * 1.7), (2.9, 0.18, 0.05), white, 0.02, rot=(0, math.radians(-26), -a))
    sphere("bandstand_top", G(0, 4.85, cz), 0.3, (1, 1, 1), gold, 16, 10)
    torus("bandstand_trim", G(0, 3.15, cz), 3.25, 0.1, gold, seg=8, mseg=8)
    # ---------------- roda-gigante (fundo esquerda) -- roda separada em dyn_wheel
    wx, wy, wz = -13.5, 6.2, -9.5
    for sx in (-1, 1):
        tube("wheel_leg_%d_a" % sx, [G(wx - 2.6, 0, wz + sx * 0.9), G(wx, wy, wz + sx * 0.9)], 0.16, mat("wheel_leg", "#2F7BFF", 0.4))
        tube("wheel_leg_%d_b" % sx, [G(wx + 2.6, 0, wz + sx * 0.9), G(wx, wy, wz + sx * 0.9)], 0.16, mat("wheel_leg", "#2F7BFF", 0.4))
    parts = [torus("w_rim", (0, 0, 0), 5.0, 0.12, mat("wheel_rim", "#FFF6E5", 0.4), rot=(0, math.pi / 2, 0)),
             torus("w_rim2", (0, 0, 0), 4.6, 0.07, mat("wheel_rim2", "#FF8AD8", 0.4), rot=(0, math.pi / 2, 0)),
             cyl("w_hub", (0, 0, 0), 0.5, 2.0, gold, 20, rot=(0, math.pi / 2, 0))]
    for k in range(12):
        a = k * math.tau / 12
        parts.append(tube("w_spoke", [(0, 0, 0), (0, math.cos(a) * 5.0, math.sin(a) * 5.0)], 0.05, mat("wheel_rim", "#FFF6E5", 0.4)))
        c = ["#FF4A5A", "#FFC83D", "#2DBE6C", "#8A4FFF"][k % 4]
        parts.append(sphere("w_cab", (0, math.cos(a) * 5.0, math.sin(a) * 5.0 - 0.5), 0.45, (1, 1, 0.9), mat("cab_" + c, c, 0.4), 14, 10))
        parts.append(sphere("w_bulb", (0, math.cos(a + 0.26) * 5.0, math.sin(a + 0.26) * 5.0), 0.1, (1, 1, 1), mat("bulb", "#FFF59A", 0.2, emit="#FFE94A", emit_strength=4.0), 8, 6))
    wheel = join(parts, "dyn_wheel")
    wheel.rotation_euler = (0, 0, math.radians(90))
    apply_tf(wheel)
    wheel.location = G(wx, wy, wz)
    # ---------------- tenda listrada do carrossel (fundo direita)
    tx, tz = 13.0, -9.5
    cyl("tent_wall", G(tx, 1.2, tz), 3.2, 2.4, mat("tent_cream", "#FFF6E5", 0.6), 16)
    cone("tent_roof", G(tx, 3.4, tz), 3.6, 0.15, 2.2, mat("tent_red", "#FF4A5A", 0.5), 16)
    for k in range(8):
        a = k * math.tau / 8
        box("tent_stripe_%d" % k, G(tx + math.cos(a) * 3.21, 1.2, tz + math.sin(a) * 3.21), (0.5, 0.05, 2.4), mat("tent_red", "#FF4A5A", 0.5), 0.0, rot=(0, 0, -a + math.pi / 2))
        sphere("tent_ball_%d" % k, G(tx + math.cos(a) * 3.55, 2.35, tz + math.sin(a) * 3.55), 0.14, (1, 1, 1), gold, 10, 8)
    flag_pole("tent_flag", G(tx, 4.4, tz), 1.2, "#FFC83D")
    box("tent_door", G(tx - 0.6, 0.9, tz + 3.0), (1.3, 0.2, 1.8), mat("tent_dark", "#5A3A22", 0.6), 0.1)
    # ---------------- barracas, baloes e enfeites
    stalls = [(-9.8, 5.0, "#FF6BB5", 1.2), (-11.0, -1.0, "#2F7BFF", 1.5), (10.5, 3.0, "#2DBE6C", -1.3), (11.0, -3.5, "#FF8A2B", -1.6),
              (-6.0, -11.0, "#8A4FFF", 0.2), (6.5, -11.5, "#FFC83D", -0.2)]
    for k, (x, z, c, r) in enumerate(stalls):
        st = stall("stall_%d" % k, G(x, 0, z), c, r)
        set_origin(st, G(x, 0, z))
        st.scale = (1.8, 1.8, 1.8)
        apply_tf(st)
    for k, (x, z, c) in enumerate([(-8.5, -8.5, "#FF4A5A"), (9.0, -8.0, "#2F7BFF"), (-12.5, 2.5, "#FFC83D"), (12.5, 0.0, "#2DBE6C")]):
        for j in range(3):
            bc = [c, "#FF8AD8", "#7EC8FF"][j]
            sphere("party_balloon_%d_%d" % (k, j), G(x + (j - 1) * 0.35, 2.6 + j * 0.25, z), 0.32, (1, 1, 1.2), mat("pb_" + bc, bc, 0.3), 14, 10)
            tube("party_string_%d_%d" % (k, j), [G(x + (j - 1) * 0.35, 2.25 + j * 0.25, z), G(x, 0.9, z)], 0.01, mat("cord", "#FFF6E5", 0.6))
        barrel("barrel_%d" % k, G(x, 0, z), 1.6, ["#B87A4B", "#2DBE6C", "#FF4A5A", "#2F7BFF"][k])
    # ---------------- arvores, arbustos e casinhas no entorno
    for k, (x, z, kind, s) in enumerate([(-16, -4, "round", 1.6), (-15, 6, "pine", 1.5), (16, -5, "round", 1.7), (15.5, 6, "pine", 1.6),
                                        (-4, -16, "round", 1.8), (4.5, -16, "round", 1.6), (-18, -12, "pine", 1.7), (19, -13, "round", 1.9),
                                        (-12, 11, "round", 1.4), (12, 11, "round", 1.4)]):
        tree("tree_%d" % k, G(x, 0, z), kind, 2.2, leaf=["#3FA535", "#5DCB4A", "#2E8B57"][k % 3], s=s)
    for k in range(16):
        a = k * math.tau / 16 + 0.1
        r = R_PLAY + 2.2 + (k % 2) * 0.5
        x, z = math.cos(a) * r, math.sin(a) * r
        if -0.5 < math.sin(a) < 0.9 and abs(math.cos(a)) < 0.5:
            continue
        bush("bush_%d" % k, G(x, 0, z), "#3FA535", 1.5, ["#FF8AD8", "#FFF6E5", "#FFC83D"])
    for k, (x, z, w, roof) in enumerate([(-8.0, -17.5, 2.6, "#2F7BFF"), (0.0, -19.0, 3.0, "#FF4A5A"), (8.5, -17.0, 2.6, "#2DBE6C"), (-19.5, -2, 2.4, "#FFC83D"), (19.5, 1, 2.4, "#8A4FFF")]):
        hs = house("house_%d" % k, G(x, 0, z), w, 2.2, 2.4, roof=roof)
    for k, (x, z, s) in enumerate([(-10, -22, 3.0), (11, -24, 3.5), (0, -26, 2.6)]):
        cloud("cloud_%d" % k, G(x, 9 + k, z), s)
    merge_static()
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m25.glb"))


def build_coin():
    reset()
    gold = mat("coin_gold", "#FFC83D", 0.25, 0.7)
    deep = mat("coin_deep", "#E5A21F", 0.3, 0.7)
    parts = [cyl("face", (0, 0, 0), 0.34, 0.09, gold, 32, rot=(math.pi / 2, 0, 0), bevel=0.02),
             torus("rim", (0, 0, 0), 0.33, 0.035, deep, rot=(math.pi / 2, 0, 0))]
    for sy in (-1, 1):
        st = extrude_shape("star_%d" % sy, star_points(5, 0.17, 0.075), 0.03, loc=(0, 0, 0), material=deep, rot=(math.pi / 2, 0, 0))
        st.location = (0, sy * 0.045 + (0.03 if sy > 0 else 0), 0)
        apply_all(st)
        parts.append(st)
    join(parts, "coin")
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m25_coin.glb"))


def build_gem():
    reset()
    m = mat("gem_body", "#5FE0FF", 0.1, 0.2, emit="#3FC8FF", emit_strength=0.8)
    m2 = mat("gem_top", "#B8F6FF", 0.1, 0.2, emit="#7DF9FF", emit_strength=0.6)
    top = cone("crown", (0, 0, 0.1), 0.42, 0.24, 0.2, m2, 8)
    bot = cone("pav", (0, 0, -0.22), 0.0, 0.42, 0.44, m, 8)
    tab = cyl("table", (0, 0, 0.21), 0.24, 0.02, mat("gem_shine", "#FFFFFF", 0.05, emit="#FFFFFF", emit_strength=1.0), 8)
    g = join([top, bot, tab], "gem")
    for p in g.data.polygons:
        p.use_smooth = False
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m25_gem.glb"))


def build_bomb():
    reset()
    body = mat("bomb_body", "#8A4FFF", 0.4)
    parts = [sphere("ball", (0, 0, 0.4), 0.4, (1, 1, 1), body, 24, 16)]
    for k, z in enumerate((0.25, 0.55)):
        parts.append(torus("band_%d" % k, (0, 0, z), math.sqrt(max(0.01, 0.4 ** 2 - (z - 0.4) ** 2)) + 0.01, 0.035, mat("bomb_band", "#FFC83D", 0.4)))
    dots = ["#FF4A5A", "#2DBE6C", "#FFF6E5", "#7EC8FF", "#FF8AD8", "#FFC83D"]
    for k in range(10):
        a = k * math.tau / 10
        el = 0.25 if k % 2 else -0.15
        x, y, z = math.cos(a) * math.cos(el) * 0.4, math.sin(a) * math.cos(el) * 0.4, 0.4 + math.sin(el) * 0.4
        parts.append(sphere("dot_%d" % k, (x, y, z), 0.06, (1, 1, 1), mat("dot_" + dots[k % 6], dots[k % 6], 0.4), 8, 6))
    parts.append(cyl("cap", (0, 0, 0.82), 0.13, 0.1, mat("bomb_cap", "#3A3550", 0.4, 0.5), 16))
    parts.append(tube("fuse", [(0, 0, 0.85), (0.05, 0, 0.98), (0.12, 0.02, 1.05)], 0.025, mat("fuse", "#E8CFA0", 0.8)))
    parts.append(sphere("spark", (0.13, 0.02, 1.08), 0.07, (1, 1, 1), mat("spark", "#FFE94A", 0.2, emit="#FFB23F", emit_strength=5.0), 10, 8))
    join(parts, "bomb")
    uv_unwrap_all()
    export_glb(os.path.join(OUT, "m25_bomb.glb"))


build_scene()
build_coin()
build_gem()
build_bomb()
