"""m06 Ritmo das Engrenagens: oficina de relojoeiro com 4 engrenagens gigantes na parede.
Saidas: assets/minigames/m06/m06.glb, nota_a.glb, nota_b.glb, nota_c.glb (marcadores que giram com a engrenagem).
Engrenagens dyn_gear_<k> (pivo no eixo, eixo = Godot Z) em Godot x = -6,-2,2,6, y = 3.4, z = -2.
O alvo fica no topo de cada engrenagem (raio 1.22). dyn_bell_<k>: sino de cada jogador (pivo na base).
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import *
from lib_props import *
from board_common import set_origin

OUT = os.path.join(ASSETS, "minigames", "m06")
GX = [-6.0, -2.0, 2.0, 6.0]
GZ = 3.4
GY = 2.0
R_GEAR = 1.55
R_NOTE = 1.22

reset()
wood = mat("floor_wood", "#C98A4B", 0.7)
wood_d = mat("floor_dark", "#A86B3C", 0.7)
brick = mat("brick_wall", "#D9775A", 0.85)
brick_d = mat("brick_dark", "#B85E48", 0.85)
brass = mat("brass", "#E5B54A", 0.3, 0.7)
copper = mat("copper", "#D9824A", 0.3, 0.7)
iron = mat("iron", "#3A3550", 0.4, 0.6)

# piso de tabuas
for i in range(16):
    box("floor_plank_%d" % i, (0, -6.5 + i * 0.8, -0.1), (22, 0.76, 0.2), wood if i % 2 == 0 else wood_d, 0.03)
# parede de tijolos com faixas
box("wall", (0, 3.2, 3.6), (22, 0.6, 7.6), brick, 0.1)
for row in range(14):
    for col in range(12):
        off = 0.9 if row % 2 else 0.0
        x = -10.4 + col * 1.8 + off
        if x > 10.5:
            continue
        box("brick_%d_%d" % (row, col), (x, 2.87, 0.25 + row * 0.52), (1.7, 0.08, 0.44), brick_d if (row + col) % 3 == 0 else mat("brick_light", "#E88A6A", 0.85), 0.03)
box("wall_beam_low", (0, 2.75, 0.6), (22, 0.3, 0.5), mat("beam", "#7A4A2A", 0.7), 0.06)
box("wall_beam_top", (0, 2.75, 6.6), (22, 0.4, 0.6), mat("beam", "#7A4A2A", 0.7), 0.06)
for x in (-8.5, -4.0, 0.0, 4.0, 8.5):
    box("wall_post_%d" % x, (x, 2.7, 3.6), (0.4, 0.3, 7.0), mat("beam", "#7A4A2A", 0.7), 0.06)


def gear(name, cx, cy, cz, r, teeth, body, accent, depth=0.3):
    parts = [cyl(name + "_disc", (cx, cy, cz), r * 0.86, depth, body, 48, rot=(math.pi / 2, 0, 0), bevel=0.03)]
    for k in range(teeth):
        a = k * 2 * math.pi / teeth
        parts.append(box(name + "_tooth", (cx + math.cos(a) * r * 0.92, cy, cz + math.sin(a) * r * 0.92), (r * 0.2, depth, r * 0.16), body, 0.03, rot=(0, -a, 0)))
    # canal escuro onde passam os marcadores
    parts.append(torus(name + "_channel", (cx, cy - depth / 2 - 0.01, cz), r * 0.79, 0.07, mat("channel", "#5A3A22", 0.6), rot=(math.pi / 2, 0, 0), seg=48, mseg=8))
    # raios vazados
    parts.append(torus(name + "_inner", (cx, cy - depth / 2, cz), r * 0.55, 0.06, accent, rot=(math.pi / 2, 0, 0), seg=40, mseg=8))
    for k in range(6):
        a = k * math.pi / 3
        parts.append(box(name + "_spoke", (cx + math.cos(a) * r * 0.3, cy - depth / 2 - 0.02, cz + math.sin(a) * r * 0.3), (r * 0.5, 0.06, 0.1), accent, 0.02, rot=(0, -a, 0)))
    parts.append(cyl(name + "_hub", (cx, cy - depth / 2 - 0.05, cz), r * 0.16, 0.2, iron, 20, rot=(math.pi / 2, 0, 0), bevel=0.02))
    parts.append(sphere(name + "_cap", (cx, cy - depth / 2 - 0.15, cz), r * 0.09, (1, 0.6, 1), accent, 12, 8))
    return join(parts, name)


for k, x in enumerate(GX):
    g = gear("dyn_gear_%d" % k, x, GY, GZ, R_GEAR, 18, brass if k % 2 == 0 else copper, copper if k % 2 == 0 else brass)
    set_origin(g, (x, GY, GZ))
    # suporte atras (eixo na parede)
    cyl("gear_axle_%d" % k, (x, GY + 0.4, GZ), 0.18, 0.6, iron, 16, rot=(math.pi / 2, 0, 0))
    # alvo no topo: moldura + seta
    tz = GZ + R_NOTE
    torus("target_ring_%d" % k, (x, GY - 0.32, tz), 0.3, 0.05, mat("target_ring", "#FFF6E5", 0.3, emit="#FFF6E5", emit_strength=0.6), rot=(math.pi / 2, 0, 0), seg=32, mseg=8)
    extrude_shape("target_arrow_%d" % k, [(-0.28, 0.0), (0.28, 0.0), (0.0, -0.36)], 0.12, loc=(x, GY - 0.25, tz + 0.75), material=mat("arrow_red", "#FF4A5A", 0.4, emit="#FF4A5A", emit_strength=0.5), rot=(math.pi / 2, 0, 0), bevel=0.02)
    box("arrow_stem_%d" % k, (x, GY - 0.19, tz + 0.98), (0.12, 0.12, 0.4), mat("arrow_red", "#FF4A5A", 0.4, emit="#FF4A5A", emit_strength=0.5), 0.02)
    # pequenas engrenagens vizinhas (decoracao girando)
    sg = gear("spin_small_gear_%d" % k, x + (1.75 if k % 2 == 0 else -1.75), GY + 0.05, GZ - 1.55, 0.55, 10, copper if k % 2 == 0 else brass, iron, 0.2)
    set_origin(sg, (x + (1.75 if k % 2 == 0 else -1.75), GY + 0.05, GZ - 1.55))

# relogio grande no alto da parede
cyl("clock_face", (0, 2.4, 6.3), 1.15, 0.2, mat("clock_face", "#FFF6E5", 0.4), 48, rot=(math.pi / 2, 0, 0), bevel=0.03)
torus("clock_rim", (0, 2.3, 6.3), 1.15, 0.12, brass, rot=(math.pi / 2, 0, 0), seg=48, mseg=10)
for k in range(12):
    a = k * math.pi / 6
    box("clock_mark_%d" % k, (math.cos(a) * 0.95, 2.28, 6.3 + math.sin(a) * 0.95), (0.08, 0.05, 0.2 if k % 3 == 0 else 0.12), iron, 0.01, rot=(0, -a + math.pi / 2, 0))
join([box("hand_h", (0.0, 2.24, 6.55), (0.09, 0.04, 0.55), iron, 0.01), box("hand_m", (0.28, 2.22, 6.3), (0.62, 0.04, 0.07), iron, 0.01),
      sphere("hand_pin", (0, 2.2, 6.3), 0.07, (1, 1, 1), brass, 10, 8)], "clock_hands")
# canos de vapor
pipe_m = mat("pipe", "#B8763A", 0.35, 0.7)
tube("pipe_a", [(-11, 2.6, 5.4), (-7.8, 2.6, 5.4), (-7.8, 2.6, 6.0), (7.8, 2.6, 6.0), (7.8, 2.6, 5.4), (11, 2.6, 5.4)], 0.12, pipe_m)
tube("pipe_b", [(-11, 2.5, 1.0), (-9.3, 2.5, 1.0), (-9.3, 2.5, 4.8), (-11, 2.5, 4.8)], 0.1, pipe_m)
for (x, z) in [(-7.8, 5.7), (7.8, 5.7), (-9.3, 2.8)]:
    cyl("valve_%d_%d" % (x, z), (x, 2.4, z), 0.2, 0.08, mat("valve_red", "#FF4A5A", 0.4), 16, rot=(math.pi / 2, 0, 0))
    gauge = cyl("gauge_%d" % x, (x + 0.4, 2.42, z - 0.3), 0.18, 0.06, mat("gauge", "#FFF6E5", 0.4), 16, rot=(math.pi / 2, 0, 0))

# sinos de cada jogador (sobre um poste)
for k, x in enumerate(GX):
    cyl("bell_post_%d" % k, (x + 1.0, -0.4, 0.5), 0.07, 1.0, iron, 10)
    cyl("bell_base_%d" % k, (x + 1.0, -0.4, 0.04), 0.25, 0.08, iron, 16)
    b = join([cone("bell_body", (x + 1.0, -0.4, 1.25), 0.3, 0.14, 0.42, brass, 20),
              sphere("bell_top", (x + 1.0, -0.4, 1.47), 0.15, (1, 1, 0.7), brass, 14, 8),
              sphere("bell_clapper", (x + 1.0, -0.4, 1.02), 0.07, (1, 1, 1), iron, 10, 6),
              torus("bell_lip", (x + 1.0, -0.4, 1.05), 0.3, 0.035, copper, seg=24, mseg=6)], "dyn_bell_%d" % k)
    set_origin(b, (x + 1.0, -0.4, 1.0))
    # tapete redondo onde o jogador fica
    cyl("rug_%d" % k, (x, -0.6, 0.01), 0.75, 0.04, mat("rug", "#8A4FFF" if k % 2 else "#2F7BFF", 0.8), 32, bevel=0.01)
    torus("rug_trim_%d" % k, (x, -0.6, 0.03), 0.73, 0.04, mat("rug_trim", "#FFC83D", 0.6), seg=32, mseg=6)

# bancada com ferramentas e luminarias penduradas
box("bench_top", (-8.8, -3.2, 0.9), (2.4, 1.0, 0.12), mat("bench", "#A86B3C", 0.6), 0.04)
for sx in (-1, 1):
    for sy in (-1, 1):
        box("bench_leg", (-8.8 + sx * 1.05, -3.2 + sy * 0.4, 0.42), (0.12, 0.12, 0.85), mat("beam", "#7A4A2A", 0.7), 0.02)
for i, (x, c) in enumerate([(-9.5, "#FF4A5A"), (-8.9, "#2DBE6C"), (-8.3, "#2F7BFF")]):
    gear("bench_gear_%d" % i, x, -3.2, 1.06, 0.22, 8, mat("toy_" + c, c, 0.4), brass, 0.08).rotation_euler = (math.pi / 2, 0, 0)
box("toolbox", (8.8, -3.0, 0.3), (1.4, 0.8, 0.6), mat("toolbox", "#FF4A5A", 0.45), 0.08)
box("toolbox_lid", (8.8, -3.0, 0.65), (1.45, 0.85, 0.12), mat("toolbox_d", "#C93A4A", 0.45), 0.04)
for (x, y) in [(-4.0, 1.0), (4.0, 1.0)]:
    tube("lamp_cord_%d" % x, [(x, y, 8.0), (x, y, 5.6)], 0.02, iron)
    cone("lamp_shade_%d" % x, (x, y, 5.45), 0.45, 0.12, 0.35, mat("shade", "#2DBE6C", 0.5), 20)
    sphere("lamp_bulb_%d" % x, (x, y, 5.25), 0.14, (1, 1, 1), mat("bulb", "#FFE9A0", 0.2, emit="#FFE9A0", emit_strength=4.0), 12, 8)
# relogios de pendulo nas laterais
for sx in (-1, 1):
    x = sx * 10.0
    box("gclock_body_%d" % sx, (x, 0.5, 1.6), (1.0, 0.7, 3.2), mat("gclock", "#8A5A35", 0.6), 0.1)
    cyl("gclock_face_%d" % sx, (x, 0.12, 2.7), 0.38, 0.06, mat("clock_face", "#FFF6E5", 0.4), 24, rot=(math.pi / 2, 0, 0))
    cone("gclock_roof_%d" % sx, (x, 0.5, 3.45), 0.75, 0.0, 0.5, mat("gclock", "#8A5A35", 0.6), 4, rot=(0, 0, math.pi / 4))
    p = join([cyl("pend_rod", (x, 0.1, 1.5), 0.025, 1.2, brass, 8), cyl("pend_bob", (x, 0.1, 0.9), 0.17, 0.06, brass, 20, rot=(math.pi / 2, 0, 0))], "sway_pendulum_%d" % sx)
    set_origin(p, (x, 0.1, 2.1))

merge_static()
uv_unwrap_all()
export_glb(os.path.join(OUT, "m06.glb"))


# ------------------------------------------------------------------ marcadores (notas)
def note_glb(path, col):
    reset()
    m = mat("note_" + col, col, 0.25, emit=col, emit_strength=1.6)
    parts = [cyl("note_hex", (0, 0, 0), 0.2, 0.1, m, 6, rot=(math.pi / 2, 0, 0), bevel=0.02),
             sphere("note_gem", (0, -0.07, 0), 0.1, (1, 0.6, 1), mat("note_gem", "#FFFFFF", 0.1, emit="#FFFFFF", emit_strength=2.0), 12, 8)]
    join(parts, "note")
    uv_unwrap_all()
    export_glb(os.path.join(OUT, path))


note_glb("nota_a.glb", "#7DF9FF")
note_glb("nota_b.glb", "#FF6BB5")
note_glb("nota_c.glb", "#FFE94A")
