"""Hub: Castelo do Festival (fundo do titulo, dos menus e da abertura). NAO e um tabuleiro jogavel.
Ilha flutuante sobre as nuvens com o grande castelo do festival, praca com palco, tendas de circo,
roda-gigante (spin_), carrossel (spin_), baloes (bob_), dirigivel (drift_), fonte, caminhos e arvores.
Tambem exporta os props da abertura (balao, dirigivel e portal-pedestal) na mesma pasta.
Uso: blender -b -P tools/blender/hub_castelo_festival.py
Pontos importantes (coordenadas Godot = (x, z, -y) do Blender) sao impressos como POINT ... e usados
em scripts/ui/hub_backdrop.gd e scripts/ui/opening_cutscene.gd.
"""
import sys, os, math, json
sys.path.insert(0, os.path.dirname(__file__))
from lib import *
from lib_props import *
from lib_castle import *
from lib_castle import _origin

BID = "castelo_festival"
OUT = os.path.join(ASSETS, "boards", BID)
P = PALETTES["festival"]
reset()


def G(p):
    return [round(p[0], 2), round(p[2], 2), round(-p[1], 2)]


POINTS = {}

# ---------------------------------------------------------------- ilha flutuante
ISLAND = [(-24.0, -14.0), (-20.0, -20.5), (-10.0, -23.0), (0.0, -23.6), (10.0, -23.0), (20.0, -20.5), (24.0, -14.0),
          (25.6, -4.0), (25.6, 6.0), (23.5, 15.0), (17.0, 21.0), (8.0, 23.4), (-8.0, 23.4), (-17.0, 21.0), (-23.5, 15.0),
          (-25.6, 6.0), (-25.6, -4.0)]
parts = [extrude_shape("isle_top", ISLAND, 0.25, loc=(0, 0, -0.25), material=mat("grass_#7FD35A", "#7FD35A", 0.75), bevel=0.1)]
layers = [("#F1E6D2", 0.7, 1.0), ("#E8C27A", 1.0, 0.95), ("#D9A863", 1.2, 0.84), ("#C98A4B", 1.4, 0.7), ("#B87A4B", 1.6, 0.52), ("#A86A3B", 1.8, 0.32)]
z = -0.25
for i, (col, h, f) in enumerate(layers):
    z -= h
    parts.append(extrude_shape("isle_layer%d" % i, [(x * f, y * f) for x, y in ISLAND], h + 0.05, loc=(0, 0, z), material=mat("soil_" + col, col, 0.85), bevel=0.1))
join(parts, "island")
for k, (x, y, r, h) in enumerate([(0, 0, 3.4, 5.0), (-7, 3, 2.0, 3.2), (7.5, -2.5, 2.2, 3.6), (-3, -7, 1.6, 2.6), (4, 7, 1.7, 2.8), (-12, -4, 1.3, 2.2), (12, 5, 1.4, 2.4)]):
    cone("isle_root_%d" % k, (x, y, z - h / 2 + 0.3), r, 0.12, h, mat("soil_#A86A3B", "#A86A3B", 0.85), 10, rot=(math.pi, 0, 0))
# cristais pendurados sob a ilha
for k, (x, y, s) in enumerate([(2.5, 2.0, 1.0), (-4.0, -2.0, 0.8), (6.0, 3.0, 0.7), (-6.0, 4.0, 0.7)]):
    join([cone("icrys_%d_a" % k, (x, y, z - 1.0 * s), 0.35 * s, 0.0, 1.8 * s, mat("crys_cyan", "#9DF3FF", 0.2, emit="#5FD8FF", emit_strength=2.0), 6, rot=(math.pi, 0, 0)),
          cone("icrys_%d_b" % k, (x + 0.35 * s, y, z - 0.6 * s), 0.22 * s, 0.0, 1.1 * s, mat("crys_pink", "#FF9AD5", 0.2, emit="#FF6BB5", emit_strength=2.0), 6, rot=(math.pi - 0.3, 0, 0))], "glow_isle_crys_%d" % k)

# nuvens ao redor e por baixo
cl = 0
for k in range(22):
    a = k * 2 * math.pi / 22
    rx, ry = 27.5 + (k % 3) * 1.5, 24.5 + (k % 2) * 1.5
    cloud("cloud_ring_%d" % k, (math.cos(a) * rx, math.sin(a) * ry, -2.2 - (k % 3) * 0.6), 2.2 + (k % 4) * 0.35)
for k, (x, y, zz, s) in enumerate([(-34, 18, 4, 3.0), (36, 12, 2, 2.6), (-30, -26, -1, 3.2), (32, -24, 1, 2.8), (0, 40, 6, 3.6), (-44, 2, 3, 3.0), (44, -4, 5, 3.0)]):
    cloud("drift_cloud_%d" % k, (x, y, zz), s)
# mar de nuvens bem abaixo
for k in range(14):
    a = k * 2 * math.pi / 14 + 0.2
    cloud("cloud_sea_%d" % k, (math.cos(a) * 18, math.sin(a) * 16, -11.0 - (k % 3)), 4.0)

# ---------------------------------------------------------------- caminhos e praca
stone = mat("path_#F4E3C3", "#F4E3C3", 0.85)
stone2 = mat("path_#E2CBA0", "#E2CBA0", 0.85)
pz = 0.02
plaza = [cyl("plaza_base", (0, -6, pz), 8.6, 0.08, stone, 64),
         torus("plaza_ring1", (0, -6, pz + 0.05), 8.3, 0.12, mat("tile_#FF8FA3", "#FF8FA3", 0.6), seg=64, mseg=6, scale=(1, 1, 0.4)),
         torus("plaza_ring2", (0, -6, pz + 0.05), 5.6, 0.1, mat("tile_#7EC8FF", "#7EC8FF", 0.6), seg=64, mseg=6, scale=(1, 1, 0.4))]
# mosaico de estrela de 8 pontas (cata-vento) no centro
for k in range(8):
    col = P["roofs"][k % len(P["roofs"])]
    a = k * math.pi / 4
    plaza.append(extrude_shape("plaza_petal%d" % k, [(0, 0), (math.cos(a) * 3.0, math.sin(a) * 3.0), (math.cos(a + 0.5) * 1.6, math.sin(a + 0.5) * 1.6)], 0.04, loc=(0, -6, pz + 0.04), material=mat("tile_" + col, col, 0.6)))
join(plaza, "plaza")
# caminho principal ate a borda sul + caminhos leste/oeste
path_parts = []
for i in range(9):
    y = -15.0 - i * 1.0
    path_parts.append(box("path_s%d" % i, (0, y, pz), (3.0, 0.92, 0.08), stone if i % 2 == 0 else stone2, 0.04))
for sd in (-1, 1):
    for i in range(7):
        x = sd * (9.2 + i * 1.0)
        path_parts.append(box("path_e%d" % i, (x, -4.5 + sd * 0.0, pz), (0.92, 2.4, 0.08), stone if i % 2 == 0 else stone2, 0.04))
join(path_parts, "paths")

# ---------------------------------------------------------------- o grande castelo
CASTLE_Y = 12.0
CS = 1.6
cpts = toy_castle("castle_festival", (0, CASTLE_Y, 0.0), s=CS, pal="festival", w=9.0, d=6.4, wall_h=2.2,
                  tower_h=(4.4, 5.4, 5.0, 4.2), keep_h=6.6, keep_w=3.2, crown=True, drawbridge=1.4, n_stairs=4,
                  corner_roofs=("tall", "tall", "cone", "dome"))
for k, v in cpts.items():
    POINTS["castle_" + k] = G(v)
# torres externas gigantes ladeando o castelo
with castle_group("castle_outer", (0, CASTLE_Y, 0.0), 0.0, CS):
    for sd, h, k in ((-1, 6.6, 0), (1, 7.2, 1)):
        round_tower("castle_bigtower%d" % (sd + 1), (sd * 6.4, 1.2, 0.0), 1.05, h, P, roof="tall", k=k + 4, balcony=True)
        curtain_wall("castle_link%d" % (sd + 1), (sd * 5.2, 0.4, 0.0), (sd * 4.6, -0.6, 0.0), 2.0, P)
    for sd in (-1, 1):
        round_tower("castle_backtower%d" % (sd + 1), (sd * 2.6, 4.2, 0.0), 0.7, 6.0, P, roof="tall", k=sd + 2, front=math.pi / 2)
    hall("castle_backhall", (0, 4.0, 0.0), 3.6, 1.6, 3.4, P, k=1)
    bunting("castle_bunt_big1", (-6.4, 0.2, 5.6), (-4.5, -2.8, 4.2), P, 0.3)
    bunting("castle_bunt_big2", (6.4, 0.2, 6.0), (4.5, -2.8, 4.6), P, 0.3, k=2)

# ---------------------------------------------------------------- palco do festival
SY = -2.2
stage = [cyl("stage_base", (0, SY, 0.4), 3.0, 0.8, mat("stage_#8A4FFF", "#8A4FFF", 0.5), 40, bevel=0.06),
         cyl("stage_top", (0, SY, 0.84), 3.1, 0.1, mat("stage_wood", "#C98A4B", 0.7), 40, bevel=0.03),
         torus("stage_rim", (0, SY, 0.82), 3.05, 0.07, mat("gold_rim", "#FFC83D", 0.3, 0.8), seg=48, mseg=8)]
for k in range(12):
    a = math.pi + k * math.pi / 11
    if math.sin(a) > -0.05:
        continue
    stage.append(sphere("stage_bulb%d" % k, (math.cos(a) * 3.02, SY + math.sin(a) * 3.02, 0.5), 0.1, (1, 1, 1), mat("bulb_glow", "#FFE38A", 0.2, emit="#FFE38A", emit_strength=3.0), 8, 6))
# degraus da frente
for i in range(3):
    stage.append(box("stage_step%d" % i, (0, SY - 3.0 - i * 0.34, 0.66 - i * 0.24), (2.2 - i * 0.0, 0.42, 0.24), mat("stage_wood", "#C98A4B", 0.7), 0.03))
# arco do palco com cortinas listradas
for sd in (-1, 1):
    stage.append(cyl("stage_col%d" % sd, (sd * 2.5, SY + 1.4, 2.4), 0.2, 3.2, mat("col_#FFF6E5", "#FFF6E5", 0.5), 16, bevel=0.03))
    stage.append(striped_cone("stage_curtain%d" % sd, (sd * 2.2, SY + 1.4, 2.3), 0.6, 2.9, "#FF4A5A", "#FFF6E5", 12, r_top=0.25))
arch = [(math.cos(a) * 2.5, SY + 1.4, 4.0 + math.sin(a) * 1.0) for a in [i * math.pi / 14 for i in range(15)]]
stage.append(tube("stage_arch", arch, 0.2, mat("roof_#FF4A5A", "#FF4A5A", 0.45), 12))
stage.append(rose_window("stage_emblem", (0, SY + 1.35, 4.6), 0.75, P))
join(stage, "stage")
POINTS["stage_top"] = G((0, SY + 0.3, 0.9))
pinwheel("stage_pin_l", (-2.5, SY + 1.2, 4.3), P, 0.9, k=0, stick=False)
pinwheel("stage_pin_r", (2.5, SY + 1.2, 4.3), P, 0.9, k=2, stick=False)
bunting("stage_bunt", (-2.5, SY + 1.2, 3.9), (2.5, SY + 1.2, 3.9), P, 0.6)
for sd in (-1, 1):
    brazier("stage_torch%d" % (sd + 1), (sd * 3.5, SY - 2.6, 0.0), P, 1.0)

# ---------------------------------------------------------------- fonte
FY = -13.0
fparts = [cyl("fount_basin", (0, FY, 0.3), 2.2, 0.6, mat("fount_#FFF1DC", "#FFF1DC", 0.5), 40, bevel=0.06),
          torus("fount_rim", (0, FY, 0.6), 2.15, 0.12, mat("fount_#F7C873", "#F7C873", 0.5), seg=48, mseg=8),
          cyl("fount_col", (0, FY, 1.1), 0.3, 1.4, mat("fount_#FFF1DC", "#FFF1DC", 0.5), 16),
          cyl("fount_bowl", (0, FY, 1.6), 1.0, 0.25, mat("fount_#FFF1DC", "#FFF1DC", 0.5), 32, bevel=0.05),
          cyl("fount_col2", (0, FY, 2.1), 0.16, 0.8, mat("fount_#FFF1DC", "#FFF1DC", 0.5), 12),
          sphere("fount_top", (0, FY, 2.55), 0.3, (1, 1, 1), mat("gold_rim", "#FFC83D", 0.3, 0.8), 16, 10)]
join(fparts, "fountain")
water_plane("fountain", [(math.cos(a) * 2.0, FY + math.sin(a) * 2.0) for a in [i * math.pi / 16 for i in range(32)]], 0.5, "#5ECBFF")
water_plane("fountain_bowl", [(math.cos(a) * 0.9, FY + math.sin(a) * 0.9) for a in [i * math.pi / 12 for i in range(24)]], 1.68, "#5ECBFF")
POINTS["fountain"] = G((0, FY, 0.0))

# ---------------------------------------------------------------- roda-gigante (oeste)
WX, WY, WH, WR = -16.0, -2.0, 6.6, 4.6
fw = []
for sd in (-1, 1):
    for lx in (-1, 1):
        fw.append(tube("fw_leg", [(WX + lx * 2.4, WY + sd * 0.9, 0.0), (WX, WY + sd * 0.55, WH)], 0.13, mat("fw_#FFF6E5", "#FFF6E5", 0.5), 8))
fw.append(cyl("fw_axle", (WX, WY, WH), 0.22, 1.4, mat("gold_rim", "#FFC83D", 0.3, 0.8), 16, rot=(math.pi / 2, 0, 0)))
fw.append(box("fw_booth", (WX + 2.6, WY - 1.6, 0.6), (1.2, 1.0, 1.2), mat("wall_#FFF1DC", "#FFF1DC", 0.6), 0.06))
fw.append(striped_cone("fw_booth_roof", (WX + 2.6, WY - 1.6, 1.55), 0.9, 0.7, "#2F7BFF", "#FFF6E5", 8))
join(fw, "ferris_frame")
wheel = []
for yy in (-0.45, 0.45):
    wheel.append(torus("fw_rim%d" % (yy > 0), (WX, WY + yy, WH), WR, 0.09, mat("fw_#E2338C", "#E2338C", 0.45), rot=(math.pi / 2, 0, 0), seg=48, mseg=8))
    wheel.append(torus("fw_rim_in%d" % (yy > 0), (WX, WY + yy, WH), WR * 0.55, 0.06, mat("fw_#FFC83D", "#FFC83D", 0.45), rot=(math.pi / 2, 0, 0), seg=40, mseg=6))
NG = 10
for k in range(NG):
    a = k * 2 * math.pi / NG
    cx, cz = WX + math.cos(a) * WR, WH + math.sin(a) * WR
    for yy in (-0.45, 0.45):
        wheel.append(box("fw_spoke", (WX + math.cos(a) * WR / 2, WY + yy, WH + math.sin(a) * WR / 2), (WR, 0.07, 0.07), mat("fw_#FFF6E5", "#FFF6E5", 0.5), 0.0, rot=(0, -a, 0)))
    col = P["roofs"][k % len(P["roofs"])]
    wheel.append(sphere("fw_pod%d" % k, (cx, WY, cz - 0.35), 0.55, (1, 1, 0.9), mat("pod_" + col, col, 0.4), 16, 10))
    wheel.append(cyl("fw_podbar%d" % k, (cx, WY, cz), 0.05, 1.0, mat("gold_rim", "#FFC83D", 0.3, 0.8), 8, rot=(math.pi / 2, 0, 0)))
    wheel.append(sphere("fw_bulb%d" % k, (WX + math.cos(a + 0.31) * WR, WY - 0.5, WH + math.sin(a + 0.31) * WR), 0.12, (1, 1, 1), mat("bulb_glow", "#FFE38A", 0.2, emit="#FFE38A", emit_strength=3.0), 8, 6))
o = join(wheel, "spin_ferris_wheel_blade")
bpy.context.scene.cursor.location = (WX, WY, WH)
bpy.ops.object.select_all(action="DESELECT")
o.select_set(True)
bpy.context.view_layer.objects.active = o
bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
bpy.context.scene.cursor.location = (0, 0, 0)

# ---------------------------------------------------------------- carrossel (leste)
CX, CY = 15.5, -4.5
car = [cyl("car_base", (CX, CY, 0.2), 3.2, 0.4, mat("car_#FFF1DC", "#FFF1DC", 0.5), 40, bevel=0.05),
       cyl("car_col", (CX, CY, 2.0), 0.35, 3.6, mat("gold_rim", "#FFC83D", 0.3, 0.8), 16),
       striped_cone("car_roof", (CX, CY, 4.5), 3.6, 1.6, "#E2338C", "#FFF6E5", 16),
       icing_ring("car_icing", (CX, CY, 3.72), 3.45, "#FFFFFF", 18),
       finial("car_fin", (CX, CY, 5.3), P, 0.6, "#FFE94A")]
join(car, "carousel_frame")
spin = [cyl("car_floor", (CX, CY, 0.48), 2.9, 0.14, mat("car_#2F7BFF", "#2F7BFF", 0.5), 40, bevel=0.03)]
for k in range(6):
    a = k * math.pi / 3
    hx, hy = CX + math.cos(a) * 2.2, CY + math.sin(a) * 2.2
    col = P["roofs"][k % len(P["roofs"])]
    spin.append(cyl("car_pole%d" % k, (hx, hy, 2.1), 0.05, 3.2, mat("gold_rim", "#FFC83D", 0.3, 0.8), 8))
    # cavalinho de brinquedo: corpo, pescoco, cabeca, crina e pernas
    yaw = a + math.pi / 2
    dx, dy = math.cos(yaw), math.sin(yaw)
    hz = 1.35 + (k % 2) * 0.3
    hm = mat("horse_" + col, col, 0.4)
    spin.append(sphere("car_horse_body%d" % k, (hx, hy, hz), 0.42, (1.5, 0.75, 0.8), hm, 14, 10, rot=(0, 0, yaw)))
    spin.append(sphere("car_horse_head%d" % k, (hx + dx * 0.62, hy + dy * 0.62, hz + 0.42), 0.22, (1.3, 0.8, 0.9), hm, 12, 8, rot=(0, -0.5, yaw)))
    spin.append(sphere("car_horse_mane%d" % k, (hx + dx * 0.45, hy + dy * 0.45, hz + 0.45), 0.15, (1.4, 0.6, 0.9), mat("mane", "#FFF6E5", 0.5), 10, 6, rot=(0, -0.8, yaw)))
    for lx in (-0.35, 0.35):
        spin.append(cyl("car_leg%d" % k, (hx + dx * lx, hy + dy * lx, hz - 0.4), 0.06, 0.5, hm, 8))
    spin.append(box("car_saddle%d" % k, (hx, hy, hz + 0.32), (0.3, 0.3, 0.06), mat("gold_rim", "#FFC83D", 0.3, 0.8), 0.02, rot=(0, 0, yaw)))
o = join(spin, "spin_carousel")
bpy.context.scene.cursor.location = (CX, CY, 0.5)
bpy.ops.object.select_all(action="DESELECT")
o.select_set(True)
bpy.context.view_layer.objects.active = o
bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
bpy.context.scene.cursor.location = (0, 0, 0)


# ---------------------------------------------------------------- tendas de circo
def tent(name, loc, r, h, c1, c2="#FFF6E5", rot=0.0):
    x, y, zz = loc
    parts = [striped_cone(name + "_wall", (x, y, zz + h * 0.25), r, h * 0.5, c1, c2, 16, r_top=r),
             striped_cone(name + "_roof", (x, y, zz + h * 0.5 + h * 0.3), r * 1.12, h * 0.6, c1, c2, 16),
             icing_ring(name + "_trim", (x, y, zz + h * 0.5 + 0.02), r * 1.06, "#FFC83D", 14),
             finial(name + "_fin", (x, y, zz + h * 1.1 - 0.05), P, 0.4),
             extrude_shape(name + "_door", [(-0.45, 0), (0.45, 0), (0, h * 0.42)], 0.04, loc=(x + math.cos(rot) * 0 , y - r - 0.01, zz), material=mat("tent_door", "#5A2A4A", 0.8), rot=(math.pi / 2, 0, 0))]
    o = join(parts, name)
    _origin(o, (x, y, zz))
    o.rotation_euler = (0, 0, rot)
    apply_tf(o)
    flag("sway_" + name + "_flag", (x, y, zz + h * 1.1 + 0.2), P, 0.8, col=c1)
    return o


tent("tent_sw", (-10.5, -13.0, 0.0), 2.2, 3.8, "#FF4A5A", rot=-0.5)
tent("tent_se", (10.5, -13.0, 0.0), 2.2, 3.8, "#2F7BFF", rot=0.5)
tent("tent_w", (-19.0, 9.0, 0.0), 2.6, 4.4, "#8A4FFF", rot=-0.9)
tent("tent_e", (19.0, 9.0, 0.0), 2.6, 4.4, "#2DBE6C", rot=0.9)
tent("tent_small", (-7.0, -19.0, 0.0), 1.4, 2.6, "#FF8A2B", rot=-0.2)

# barracas de doces ao longo do caminho
for k, (x, y, c, rot) in enumerate([(-3.6, -16.0, "#FF6BB5", -math.pi / 2), (3.6, -16.0, "#FFC83D", math.pi / 2), (-3.6, -19.4, "#2DBE6C", -math.pi / 2), (3.6, -19.4, "#2F7BFF", math.pi / 2),
                                     (-12.6, -7.6, "#E2338C", 0.3), (12.4, -8.6, "#FF8A2B", -0.3)]):
    stall("stall_%d" % k, (x, y, 0.0), c, rot=rot)

# ---------------------------------------------------------------- lampioes, bandeirolas, lanternas
for k, (x, y) in enumerate([(-2.2, -14.6), (2.2, -14.6), (-2.2, -21.0), (2.2, -21.0), (-8.6, -3.0), (8.6, -3.0), (-8.6, -6.0), (8.6, -6.0),
                            (-6.2, 0.6), (6.2, 0.6), (-6.2, -12.2), (6.2, -12.2)]):
    lamp("lamp_%d" % k, (x, y, 0.0), 2.0)
POLES = [(-7.6, -0.4), (7.6, -0.4), (7.6, -11.6), (-7.6, -11.6)]
for k, (x, y) in enumerate(POLES):
    join([cyl("bpole_%d" % k, (x, y, 1.9), 0.08, 3.8, mat("cpole", "#FFFFFF", 0.4), 10),
          sphere("bpole_top%d" % k, (x, y, 3.9), 0.14, (1, 1, 1), mat("gold_rim", "#FFC83D", 0.3, 0.8), 10, 6)], "bunting_pole_%d" % k)
for k in range(4):
    a, b = POLES[k], POLES[(k + 1) % 4]
    bunting("plaza_bunt_%d" % k, (a[0], a[1], 3.7), (b[0], b[1], 3.7), P, 0.7, k=k)
bunting("plaza_bunt_x1", (POLES[0][0], POLES[0][1], 3.7), (POLES[2][0], POLES[2][1], 3.7), P, 1.0, k=1)
bunting("plaza_bunt_x2", (POLES[1][0], POLES[1][1], 3.7), (POLES[3][0], POLES[3][1], 3.7), P, 1.0, k=3)
for k, (x, y) in enumerate([(-3.8, -3.4), (3.8, -3.4), (-4.8, -8.6), (4.8, -8.6), (0.0, -10.6)]):
    paper_lantern("glow_plaza_lantern_%d" % k, (x, y, 3.0), P["roofs"][k % len(P["roofs"])], 1.4)
for k, (x, y) in enumerate([(-22.0, -9.0), (22.0, -9.0), (-20.0, 16.0), (20.0, 16.0), (-12.0, 20.0), (12.0, 20.0)]):
    flag("sway_isle_flag_%d" % k, (x, y, 0.0), P, 3.0, k=k, pennant=False)

# ---------------------------------------------------------------- arvores, arbustos e flores
TREES = [(-22.0, -3.0), (-21.0, 3.0), (-12.0, 4.0), (-11.0, -1.0), (22.0, 0.0), (21.5, -14.0), (-21.5, -14.0), (13.0, -16.0), (-14.0, -18.0),
         (16.0, -18.0), (-17.0, -9.0), (9.0, 3.5), (-9.0, 3.5), (-14.0, 15.5), (14.0, 15.5), (-22.0, 10.0), (22.5, 7.0), (5.0, 20.5), (-5.0, 20.5),
         (-17.0, 20.0), (17.0, 20.0), (7.5, -20.5), (-11.0, -21.0)]
for k, (x, y) in enumerate(TREES):
    tree("sway_tree_%d" % k, (x, y, 0.0), ["round", "pine", "round"][k % 3], 2.0, leaf=["#5DCB4A", "#3FA535", "#7FD35A", "#FF9AC8"][k % 4], s=1.2 + (k % 3) * 0.2)
for k, (x, y) in enumerate([(-4.5, -11.0), (4.5, -11.0), (-9.6, -10.0), (9.6, -10.0), (-1.8, -16.0), (1.8, -16.0), (-7.0, 2.2), (7.0, 2.2),
                            (-18.0, -5.5), (18.0, -9.0), (-13.5, 9.0), (13.5, 9.0), (-6.0, -22.0), (6.0, -22.0)]):
    bush("bush_%d" % k, (x, y, 0.0), "#3FA535", 1.4, flowers=["#FF6B8A", "#FFE94A", "#FFFFFF", "#B07CFF"][k % 4])
# canteiros de flores (pirulitos gigantes, tema confeitaria)
for k, (x, y) in enumerate([(-10.0, -1.4), (10.0, -1.4), (-23.0, -7.0), (23.0, -5.0), (-1.5, 21.5), (1.5, 21.5)]):
    col = P["roofs"][k % len(P["roofs"])]
    join([cyl("lolly_stick%d" % k, (x, y, 0.9), 0.06, 1.8, mat("lolly_stick", "#FFFFFF", 0.4), 8),
          cyl("lolly_%d" % k, (x, y, 2.0), 0.55, 0.16, mat("roof_" + col, col, 0.35), 24, rot=(math.pi / 2, 0, 0.3 * k)),
          torus("lolly_swirl%d" % k, (x, y, 2.0), 0.32, 0.06, mat("lolly_white", "#FFFFFF", 0.35), rot=(math.pi / 2, 0, 0.3 * k))], "lollipop_%d" % k)

# ---------------------------------------------------------------- ceu: baloes, dirigivel e passaros
for k, (x, y, zz, a, b, s) in enumerate([(-20, -18, 8, "#FF4A5A", "#FFF6E5", 1.8), (22, -15, 10, "#2F7BFF", "#FFE94A", 1.6), (-26, 14, 12, "#2DBE6C", "#FFFFFF", 2.0),
                                         (25, 18, 9, "#E2338C", "#FFFFFF", 1.8), (-8, 26, 15, "#FF8A2B", "#FFF6E5", 1.6), (10, 28, 13, "#8A4FFF", "#FFE94A", 1.7),
                                         (-30, -2, 6, "#FFC83D", "#FF4A5A", 1.5), (31, 2, 7, "#5FD8FF", "#FFFFFF", 1.5)]):
    balloon("bob_balloon_%d" % k, (x, y, zz), s, a, b)
dirigible("drift_blimp", (6.0, 18.0, 16.0), 2.2, body="#FFC83D", fin="#E2338C")
for k, (x, y, zz) in enumerate([(-6, 6, 13), (8, -6, 12), (14, 10, 15), (-14, -8, 11)]):
    gull("drift_bird_%d" % k, (x, y, zz), 2.0)

merge_static()
uv_unwrap_all()
export_glb(os.path.join(OUT, BID + ".glb"))

# ---------------------------------------------------------------- JSON (so ambiente; nao e tabuleiro)
data = {"id": BID, "nodes": {},
        "env": {"sky_top": "#3E9BFF", "sky_horizon": "#FFE2F0", "ground": "#FFF1E0", "sun": [-38, -30], "sun_energy": 1.2,
                "sun_color": "#FFF1DC", "ambient": ["sparkles"], "ambient_energy": 0.5, "fog": "#FFE6F2", "fog_density": 0.0006,
                "saturation": 1.15}}
with open(os.path.join(ROOT, "data", "boards", BID + ".json"), "w") as f:
    json.dump(data, f, ensure_ascii=False, indent=1)
for k, v in POINTS.items():
    print("POINT", k, v)

# ---------------------------------------------------------------- props da abertura
reset()
balloon("ride_balloon", (0, 0, 0), 2.4, "#FF4A5A", "#FFF6E5")
flag("sway_ride_balloon_flag", (0.45, 0.45, 0.55), P, 0.6, col="#FFC83D")
uv_unwrap_all()
export_glb(os.path.join(OUT, "cf_balloon.glb"))

reset()
dirigible("ride_blimp", (0, 0, 0), 2.4, body="#2F7BFF", fin="#FFC83D")
# plataforma de passageiros sob a gondola
box("ride_blimp_deck", (0, 0, -2.05), (3.0, 1.3, 0.12), mat("plank_#B87A4B", "#B87A4B", 0.7), 0.04)
for sx in (-1.4, 1.4):
    cyl("ride_blimp_rope", (sx, 0, -1.6), 0.03, 0.9, mat("rope", "#C9A87A"), 6)
uv_unwrap_all()
export_glb(os.path.join(OUT, "cf_blimp.glb"))

reset()
g = mat("gold_rim", "#FFC83D", 0.3, 0.8)
portal = [cyl("portal_foot", (0, 0, 0.15), 1.2, 0.3, mat("wall_#FFF1DC", "#FFF1DC", 0.5), 32, bevel=0.05),
          cyl("portal_col", (0, 0, 0.55), 0.8, 0.5, mat("stage_#8A4FFF", "#8A4FFF", 0.5), 32, bevel=0.05),
          cyl("portal_top", (0, 0, 0.85), 1.1, 0.12, g, 32, bevel=0.03),
          torus("portal_ring", (0, 0, 0.92), 1.1, 0.06, mat("bulb_glow", "#FFE38A", 0.2, emit="#FFE38A", emit_strength=3.0), seg=40, mseg=6)]
for k in range(8):
    a = k * math.pi / 4
    portal.append(sphere("portal_gem%d" % k, (math.cos(a) * 0.82, math.sin(a) * 0.82, 0.55), 0.09, (1, 1, 1.3), mat("cglow_" + P["glass"][k % 6], P["glass"][k % 6], 0.2, emit=P["glass"][k % 6], emit_strength=2.0), 8, 6))
join(portal, "portal_pedestal")
uv_unwrap_all()
export_glb(os.path.join(OUT, "cf_portal.glb"))
