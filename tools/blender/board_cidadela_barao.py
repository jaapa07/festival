"""Tabuleiro final: Cidadela do Barao.
Castelo flutuante do Barao Breu sobre uma rocha suspensa no meio da tempestade.
  * Anel principal no patio, por dentro das muralhas (casas de azar mais frequentes).
  * Salao Sul -> Cofre -> Salao Norte: atalho pelo torreao central, so com o portao (grade levadica,
    flag "portao") aberto. O Barao abre/fecha o portao quando age (a cada 3 rodadas, com aviso).
  * Ala Leste -> Cofre: sempre aberta. O Cofre (tipo gate, tag vault) permite roubar um rival.
  * Torre da Tempestade: ilhota satelite ligada por pontes de corrente (desvio com casas boas).
Uso: blender -b -P tools/blender/board_cidadela_barao.py
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
from lib import *
from lib_props import *
from board_common import *

BID = "cidadela_barao"
reset()
L = Layout(BID)

# ---------------------------------------------------------------- grafo
RW, RH, RR = 20.0, 14.0, 3.0
loop_pts = sample_polyline(rounded_rect_path(0, 0, RW, RH, RR), 1.57, closed=True)
N = len(loop_pts)
pattern = ["start", "blue", "red", "unlucky", "blue", "event", "blue", "red", "item", "blue",
           "unlucky", "blue", "red", "blue", "event", "blue", "unlucky", "blue", "duel", "red",
           "blue", "event", "unlucky", "blue", "red", "blue", "lucky", "blue", "unlucky", "red",
           "blue", "event", "blue", "unlucky", "blue", "red", "item", "blue", "blue", "red", "blue", "event"]
while len(pattern) < N:
    pattern.insert(-3, "blue")
pattern = pattern[:N]
loop = L.chain("L", [(p[0], p[1], 0.0) for p in loop_pts], pattern)
L.link(loop[-1], loop[0])


def set_type(nid, t):
    L.nodes[nid]["type"] = t
    if t == "crystal_spot" and nid not in L.crystal_spots:
        L.crystal_spots.append(nid)


fork_s = L.nearest(loop, (1.6, -7.0))
fork_e = L.nearest(loop, (10.0, 0.0))
fork_t = L.nearest(loop, (8.0, -7.0))
join_t = L.nearest(loop, (10.0, -2.4))
join_n = L.nearest(loop, (-1.2, 7.0))
for k in (fork_s, fork_e, fork_t, join_t, join_n):
    L.nodes[k]["type"] = "blue"
for pt in [(5.0, -7.0), (10.0, 3.6), (-3.4, 7.0), (-10.0, -2.6)]:
    set_type(L.nearest(loop, pt), "crystal_spot")
shops = [L.nearest(loop, (-6.4, -7.0)), L.nearest(loop, (5.0, 7.0))]
for k in shops:
    set_type(k, "shop")
bank = L.nearest(loop, (-10.0, 3.0))
set_type(bank, "bank")
# casas do Barao (azar) bem mais frequentes que nos outros mapas
for pt in [(3.4, -7.0), (10.0, -4.0), (10.0, 5.4), (7.0, 7.0), (0.6, 7.0), (-6.4, 7.0), (-10.0, 0.6), (-10.0, -5.0), (-3.6, -7.0)]:
    k = L.nearest(loop, pt)
    if L.nodes[k]["type"] in ("blue", "red", "event") and k not in (fork_s, fork_e, fork_t, join_t, join_n):
        L.nodes[k]["type"] = "unlucky"

# torreao central: cofre (gate/vault) no centro
vault = L.add("V", "gate", (0.0, 0.0, 0.0), tags=["vault", "keep"])
south = L.chain("S", [(1.0, -5.4, 0.0), (0.5, -3.7, 0.0), (0.1, -2.0, 0.0)], ["blue", "unlucky", "red"], close_to=vault)
L.link(fork_s, south[0], cond="portao|key")
north = L.chain("H", [(-0.1, 1.6, 0.0), (-0.45, 3.3, 0.0), (-0.9, 5.0, 0.0)], ["event", "blue", "lucky"], close_to=join_n)
L.link(vault, north[0])
east = L.chain("E", [(8.4, 0.1, 0.0), (6.8, 0.1, 0.0), (5.2, 0.1, 0.0), (3.6, 0.1, 0.0), (2.0, 0.05, 0.0)], ["blue", "red", "event", "unlucky", "blue"], close_to=vault)
L.link(fork_e, east[0])
# torre da tempestade (satelite)
ZT = 0.0
sat = L.chain("T", [(10.8, -9.3, 0.0), (13.6, -8.9, 0.0), (16.2, -7.8, ZT), (17.9, -5.7, ZT), (16.5, -3.6, ZT), (12.7, -2.5, 0.0)],
              ["blue", "item", "lucky", "event", "blue", "item"], close_to=join_t)
L.link(fork_t, sat[0])
for k in south:
    L.nodes[k]["tags"].append("portao")
for k in south + north + east:
    L.nodes[k]["tags"].append("keep")
for k in sat:
    L.nodes[k]["tags"].append("storm_tower")
L.nodes[fork_s]["tags"].append("portao_fork")
for k in shops + [bank]:
    p = L.nodes[k]["pos"]
    d = math.hypot(p[0], p[1] * 1.3) or 1
    L.nodes[k]["deco"] = (p[0] / d * 1.6, p[1] * 1.3 / d * 1.6, 0.0)

PASS = ("start", "shop", "crystal_spot", "junction", "station", "stall", "dock", "gate")
cnt = sum(1 for k in L.order if L.nodes[k]["type"] not in PASS)
print("CIDADELA nos=%d contam=%d anel=%d azar=%d cristais=%s" % (len(L.order), cnt, N, sum(1 for k in L.order if L.nodes[k]["type"] == "unlucky"), L.crystal_spots))

L.write({
    "flyover": [[[-20, 14, 20], [0, 0, 0]], [[18, 9, 16], [2, 0, 0]], [[14, 12, -16], [0, 0, 0]], [[0, 24, 18], [0, 0, 0]]],
    "overview": [[0, 26, 18], [0, 0, -0.5]],
    "env": {"sky_top": "#140A2E", "sky_horizon": "#4A2F70", "ground": "#1A1030", "sun": [-58, 30], "sun_energy": 1.05,
            "sun_color": "#FFE6D2", "ambient": ["rain"], "fog": "#3A2A5E", "fog_density": 0.003, "saturation": 1.12,
            "ambient_energy": 0.5, "exposure": 1.05},
})

# ================================================================ diorama
STONE = "#8F8C9E"
STONE_D = "#4E4A62"
STONE_L = "#A9A6B8"
ROOF = "#4A1F7A"
GOLD = "#FFC83D"
WIN = "#FFD86A"
NODE_XY = [(L.nodes[k]["pos"][0], L.nodes[k]["pos"][1]) for k in L.order]


def free(x, y, r=1.0):
    return all(math.hypot(x - a, y - b) >= r for a, b in NODE_XY)


def m_(col, rough=0.8, metal=0.0):
    return mat("c_" + col, col, rough, metal)


# --- rocha flutuante: plato + camadas que afunilam para baixo + estalactites
ROCK_PTS = rounded_rect_pts(0, 1.3, 27.0, 23.6, 5.0)
parts = [extrude_shape("plaza_top", ROCK_PTS, 0.2, loc=(0, 0, -0.2), material=m_("#4B4760", 0.9), bevel=0.06)]
layers = [("#4E4466", 0.8, 1.0), ("#5C4E74", 0.9, 0.95), ("#463C5E", 1.1, 0.86), ("#56496E", 1.2, 0.74), ("#3E3454", 1.4, 0.6), ("#4A3E62", 1.6, 0.44)]
z = -0.2
for i, (col, h, f) in enumerate(layers):
    z -= h
    parts.append(extrude_shape("rock_layer%d" % i, [(x * f, y * f) for x, y in ROCK_PTS], h + 0.03, loc=(0, 0, z), material=m_(col, 0.9), bevel=0.08))
rock_mesh = join(parts, "floating_rock")
# estalactites sob a rocha
for k, (x, y, r, h) in enumerate([(0, 0, 2.6, 5.0), (-4.5, 2.0, 1.4, 3.2), (4.8, -1.8, 1.5, 3.6), (-2.0, -4.0, 1.0, 2.4), (3.0, 4.0, 1.1, 2.6), (-7.0, -2.5, 0.9, 2.0), (7.6, 2.4, 0.9, 2.1)]):
    cone("stalac_%d" % k, (x, y, z - h / 2 + 0.2), r, 0.08, h, m_(["#3E3454", "#4A3E62"][k % 2], 0.9), 9, rot=(math.pi, 0, 0))
# cristais roxos pendurados (brilham)
for k, (x, y, s) in enumerate([(2.0, 1.5, 1.0), (-3.2, -1.0, 0.8), (5.4, 1.4, 0.7), (-5.6, 3.0, 0.7), (0.6, -3.2, 0.8)]):
    join([cone("crys_%d_a" % k, (x, y, z - 1.0 * s), 0.35 * s, 0.0, 1.8 * s, mat("crys_purple", "#B07CFF", 0.2, emit="#8A4FFF", emit_strength=2.5), 6, rot=(math.pi, 0, 0)),
          cone("crys_%d_b" % k, (x + 0.35 * s, y, z - 0.6 * s), 0.22 * s, 0.0, 1.1 * s, mat("crys_purple", "#B07CFF", 0.2, emit="#8A4FFF", emit_strength=2.5), 6, rot=(math.pi - 0.3, 0, 0))], "glow_crys_under_%d" % k)

# --- estrada de pedra sob as casas
L.road("road", width=1.1, col="#D8D2E6", edge="#2E2840")

# --- muralhas com ameias (com aberturas nos portoes)
WALL_PATH = sample_polyline(rounded_rect_path(0, 0, RW + 3.2, RH + 3.2, RR + 1.4), 0.9, closed=True)
GAPS = [((0.0, -8.6), 1.9), ((10.0, -8.6), 1.6), ((11.6, -2.45), 1.6)]


def in_gap(p):
    return any(math.hypot(p[0] - g[0], p[1] - g[1]) < r for g, r in GAPS)


wall_parts = []
wm = m_(STONE, 0.85)
wd = m_(STONE_D, 0.85)
for i in range(len(WALL_PATH)):
    a = WALL_PATH[i]
    b = WALL_PATH[(i + 1) % len(WALL_PATH)]
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    if in_gap(mid):
        continue
    ln = math.dist(a[:2], b[:2])
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    wh = 0.8 if mid[1] < -7.5 else 1.4   # muralha sul mais baixa: nao tapa a camera
    wall_parts.append(box("wall_seg", (mid[0], mid[1], wh / 2), (ln + 0.06, 0.6, wh), wm, 0.04, rot=(0, 0, ang)))
    wall_parts.append(box("wall_cap", (mid[0], mid[1], wh + 0.05), (ln + 0.08, 0.72, 0.12), wd, 0.03, rot=(0, 0, ang)))
    if i % 2 == 0:
        nx, ny = -math.sin(ang), math.cos(ang)
        for sd in (-1,):
            wall_parts.append(box("merlon", (mid[0] - nx * 0.22 * sd * -1, mid[1] - ny * 0.22 * sd * -1, wh + 0.32), (0.42, 0.24, 0.42), wm, 0.04, rot=(0, 0, ang)))
join(wall_parts, "walls")


def round_tower(name, x, y, r=1.2, h=4.0, roof=ROOF, z0=0.0, windows=3):
    parts = [cyl(name + "_body", (x, y, z0 + h / 2), r, h, m_(STONE, 0.85), 18, bevel=0.04),
             cyl(name + "_ring", (x, y, z0 + h), r + 0.18, 0.3, m_(STONE_D, 0.85), 18, bevel=0.04),
             cyl(name + "_base", (x, y, z0 + 0.25), r + 0.15, 0.5, m_(STONE_D, 0.85), 18, bevel=0.04)]
    if roof:
        parts.append(cone(name + "_roof", (x, y, z0 + h + 1.1), r + 0.3, 0.0, 2.0, m_(roof, 0.55), 18))
        parts.append(sphere(name + "_tip", (x, y, z0 + h + 2.2), 0.12, (1, 1, 1), mat("gold_knob", GOLD, 0.3, 0.8), 8, 6))
    for k in range(8):
        a = k * math.pi / 4
        parts.append(box(name + "_mer", (x + math.cos(a) * (r + 0.1), y + math.sin(a) * (r + 0.1), z0 + h + 0.25), (0.3, 0.3, 0.3), m_(STONE, 0.85), 0.03, rot=(0, 0, a)))
    body = join(parts, name)
    wins = []
    for k in range(windows):
        a = -math.pi / 2 + (k - (windows - 1) / 2) * 0.9
        wins.append(box(name + "_win%d" % k, (x + math.cos(a) * r, y + math.sin(a) * r, z0 + h * (0.45 + 0.2 * (k % 2))), (0.26, 0.12, 0.42), mat("win_glow", WIN, 0.2, emit="#FFC24A", emit_strength=3.0), 0.04, rot=(0, 0, a + math.pi / 2)))
    if wins:
        join(wins, "glow_" + name + "_windows")
    return body


for k, (x, y) in enumerate([(-11.6, -8.6), (11.6, -8.6), (11.6, 8.6), (-11.6, 8.6)]):
    if y < 0:
        round_tower("tower_c%d" % k, x, y, 1.3, 1.3, roof=None, windows=0)   # baluartes baixos do lado da camera
    else:
        round_tower("tower_c%d" % k, x, y, 1.3, 4.6)
# torres pequenas ao lado dos portoes
for k, (x, y) in enumerate([(-1.9, -8.6), (1.9, -8.6), (8.4, -8.6), (11.6, -4.1), (11.6, -0.8)]):
    if y < -8:
        round_tower("tower_g%d" % k, x, y, 0.65, 1.0, roof=None, windows=0)
        sphere("glow_brazier_%d" % k, (x, y, 1.3), 0.28, (1, 1, 0.7), mat("flame", "#FF9A3D", 0.2, emit="#FF7A1F", emit_strength=4.0), 12, 8)
    else:
        round_tower("tower_g%d" % k, x, y, 0.65, 2.6, windows=1)
# portao principal (sul): arco + portas abertas + ponte levadica sobre o vazio
arch = [box("gate_step", (0, -9.0, 0.03), (2.6, 1.0, 0.08), m_(STONE_D), 0.02)]
for sd in (-1, 1):
    arch.append(box("gate_door", (sd * 1.15, -9.35, 1.0), (0.12, 1.1, 1.9), m_("#5A3A2A", 0.7), 0.03, rot=(0, 0, sd * 0.35)))
join(arch, "main_gate")
bridge("drawbridge", (0, -9.0, 0.0), (0, -12.4, -0.4), width=1.8, col="#6A4A3A", rails=False)
for sd in (-1, 1):
    tube("drawchain_%d" % sd, [(sd * 0.85, -12.2, -0.3), (sd * 1.4, -10.6, 0.6), (sd * 1.9, -8.9, 1.0)], 0.04, mat("iron", "#3A3550", 0.4, 0.6))

# --- torreao central (paredes baixas para ver o cofre), torrinhas e grade levadica
KX, KY = 3.2, 2.6
keep = []
km = m_(STONE_L, 0.85)
segs = [((-KX, -KY), (-0.9, -KY)), ((1.4, -KY), (KX, -KY)),       # sul (abertura no portao)
        ((KX, -KY), (KX, -0.7)), ((KX, 0.9), (KX, KY)),             # leste (abertura da ala leste)
        ((KX, KY), (0.4, KY)), ((-1.4, KY), (-KX, KY)),             # norte (saida)
        ((-KX, KY), (-KX, -KY))]                                   # oeste
for a, b in segs:
    ln = math.dist(a, b)
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    keep.append(box("keep_wall", (mid[0], mid[1], 0.55), (ln + 0.4, 0.4, 1.1), km, 0.05, rot=(0, 0, ang)))
    keep.append(box("keep_cap", (mid[0], mid[1], 1.15), (ln + 0.5, 0.5, 0.12), m_(STONE_D), 0.03, rot=(0, 0, ang)))
for x, y in ((-KX, -KY), (KX, -KY), (KX, KY), (-KX, KY)):
    keep.append(cyl("keep_turret", (x, y, 0.9), 0.45, 1.8, km, 14, bevel=0.03))
    keep.append(cone("keep_turret_roof", (x, y, 2.15), 0.6, 0.0, 0.8, m_(ROOF, 0.55), 14))
# piso do torreao: tapete roxo com borda dourada
keep.append(box("keep_floor", (0, 0, 0.0), (2 * KX - 0.3, 2 * KY - 0.3, 0.05), m_("#3E2A5E", 0.9), 0.02))
keep.append(box("keep_carpet", (0.2, -0.6, 0.03), (1.3, 4.2, 0.03), m_("#8A2A4A", 0.8), 0.01))
keep.append(box("keep_carpet_g", (0.2, -0.6, 0.025), (1.5, 4.4, 0.03), mat("gold_rim", GOLD, 0.25, 0.85), 0.01))
join(keep, "keep")
# arcos dos portoes do torreao
for name, (x, y, rot) in {"gate_s": (0.25, -KY, 0.0), "gate_e": (KX, 0.1, math.pi / 2), "gate_n": (-0.5, KY, 0.0)}.items():
    join([box(name + "_l", (x - 0.8, y, 1.1), (0.3, 0.55, 2.2), km, 0.04),
          box(name + "_r", (x + 0.8, y, 1.1), (0.3, 0.55, 2.2), km, 0.04),
          box(name + "_top", (x, y, 2.3), (1.95, 0.6, 0.35), m_(STONE_D), 0.05)], "arch_" + name).rotation_euler = (0, 0, 0)
# a ala leste: arco gira 90 graus
for o in bpy.data.objects:
    if o.name.startswith("arch_gate_e"):
        set_origin(o, (KX, 0.1, 0))
        o.rotation_euler = (0, 0, math.pi / 2)
# grade levadica (o Godot sobe/desce: dyn_portcullis, origem na base)
pc = []
iron = mat("iron", "#3A3550", 0.4, 0.6)
for k in range(6):
    pc.append(cyl("pc_bar", (0.25 - 0.65 + k * 0.26, -KY, 1.0), 0.04, 2.0, iron, 8))
    pc.append(cone("pc_spike", (0.25 - 0.65 + k * 0.26, -KY, -0.08), 0.06, 0.0, 0.16, iron, 6, rot=(math.pi, 0, 0)))
for z in (0.5, 1.2, 1.8):
    pc.append(box("pc_rail", (0.25, -KY, z), (1.5, 0.06, 0.07), iron, 0.01))
port = join(pc, "dyn_portcullis")
set_origin(port, (0.25, -KY, 0.0))

# --- o cofre (vault) e o tesouro do Barao
vx, vy = -1.9, 0.3
vault_parts = [cyl("vault_door", (vx, vy, 1.0), 0.95, 0.25, mat("vault_steel", "#8A8AA8", 0.35, 0.8), 28, rot=(0, math.pi / 2, 0), bevel=0.03),
               torus("vault_rim", (vx + 0.1, vy, 1.0), 0.95, 0.08, mat("gold_rim", GOLD, 0.25, 0.85), rot=(0, math.pi / 2, 0)),
               box("vault_frame", (vx - 0.2, vy, 1.0), (0.3, 2.3, 2.1), m_(STONE_D), 0.06)]
for k in range(4):
    a = k * math.pi / 2 + 0.4
    vault_parts.append(cyl("vault_spoke", (vx + 0.2, vy + math.cos(a) * 0.28, 1.0 + math.sin(a) * 0.28), 0.04, 0.56, mat("gold_rim", GOLD, 0.25, 0.85), 8, rot=(a, 0, 0)))
vault_parts.append(cyl("vault_hub", (vx + 0.2, vy, 1.0), 0.13, 0.12, mat("gold_rim", GOLD, 0.25, 0.85), 14, rot=(0, math.pi / 2, 0)))
join(vault_parts, "vault")
spin_wheel = join([torus("vwheel", (vx + 0.3, vy, 1.0), 0.32, 0.04, mat("gold_rim", GOLD, 0.25, 0.85), rot=(0, math.pi / 2, 0))], "spin_vault_wheel")
# pilhas de moedas e cristais
gm = mat("gold_rim", GOLD, 0.25, 0.85)
for k, (x, y, s) in enumerate([(-2.0, -1.7, 1.0), (1.8, 1.6, 0.8), (-2.4, 1.9, 0.7), (2.2, -1.6, 0.8)]):
    coins = [cone("coins_%d" % k, (x, y, 0.2 * s), 0.55 * s, 0.1 * s, 0.4 * s, gm, 16)]
    for j in range(5):
        a = j * 1.25
        coins.append(cyl("coin_%d_%d" % (k, j), (x + math.cos(a) * 0.5 * s, y + math.sin(a) * 0.5 * s, 0.03), 0.1, 0.03, gm, 12, rot=(0.3, 0.2, a)))
    join(coins, "coins_%d" % k)
for k, (x, y) in enumerate([(-2.6, -1.0), (2.5, 1.0)]):
    join([cone("gem_%d_%d" % (k, j), (x + 0.2 * j - 0.2, y, 0.35 + 0.08 * (j % 2)), 0.14, 0.0, 0.7 - 0.15 * (j % 2), mat("crys_purple", "#B07CFF", 0.2, emit="#8A4FFF", emit_strength=2.5), 6) for j in range(3)], "glow_gems_%d" % k)

# --- a grande torre do Barao (com cartola no topo!)
tx, ty = -5.6, 11.0
tw = [cyl("btower_base", (tx, ty, 0.6), 2.0, 1.2, m_(STONE_D), 20, bevel=0.05),
      cyl("btower_body", (tx, ty, 3.8), 1.55, 5.6, m_(STONE), 20, bevel=0.05),
      cyl("btower_balc", (tx, ty, 6.7), 2.0, 0.3, m_(STONE_D), 20, bevel=0.05),
      cyl("btower_top", (tx, ty, 7.8), 1.2, 2.0, m_(STONE_L), 18, bevel=0.04),
      cyl("hat_brim", (tx, ty, 8.9), 1.9, 0.18, m_("#2A1E3A", 0.5), 24, bevel=0.04),
      cyl("hat_crown", (tx, ty, 9.9), 1.25, 1.9, m_("#2A1E3A", 0.5), 24, bevel=0.05),
      cyl("hat_band", (tx, ty, 9.3), 1.27, 0.35, m_("#8A4FFF", 0.5), 24),
      box("hat_buckle", (tx, ty - 1.28, 9.3), (0.4, 0.06, 0.35), mat("gold_rim", GOLD, 0.25, 0.85), 0.02)]
for k in range(10):
    a = k * math.pi / 5
    tw.append(box("btower_mer", (tx + math.cos(a) * 1.95, ty + math.sin(a) * 1.95, 7.0), (0.32, 0.32, 0.36), m_(STONE), 0.03, rot=(0, 0, a)))
tw.append(box("btower_door", (tx, ty - 1.55, 0.9), (0.9, 0.2, 1.5), m_("#5A3A2A", 0.7), 0.04))
join(tw, "baron_tower")
join([box("btw_%d" % k, (tx + math.cos(a) * 1.55, ty + math.sin(a) * 1.55, 2.6 + (k % 3) * 1.4), (0.14, 0.32, 0.55), mat("win_glow", WIN, 0.2, emit="#FFC24A", emit_strength=3.0), 0.03, rot=(0, 0, a))
      for k, a in enumerate([0.0, 0.9, -0.9, 2.2, -2.2, 3.14, 1.6, -1.6])], "glow_baron_tower_windows")
# cata-vento giratorio e estandarte
vane = [cyl("vane_pole", (tx, ty, 11.4), 0.04, 1.2, iron, 8),
        box("vane_arrow", (tx, ty, 11.8), (1.1, 0.04, 0.1), gm, 0.01),
        cone("vane_tip", (tx + 0.6, ty, 11.8), 0.12, 0.0, 0.25, gm, 4, rot=(0, math.pi / 2, 0)),
        extrude_shape("vane_moon", [(math.cos(a) * 0.25, math.sin(a) * 0.25) for a in [i * math.pi / 8 for i in range(-6, 7)]] + [(math.cos(a) * 0.12 + 0.1, math.sin(a) * 0.18) for a in [i * math.pi / 8 for i in range(6, -7, -1)]], 0.04, loc=(tx - 0.5, ty + 0.02, 11.8), material=gm, rot=(math.pi / 2, 0, 0))]
o = join(vane, "spin_baron_vane")
set_origin(o, (tx, ty, 11.8))
flag_pole("sway_baron_banner", (tx + 1.3, ty - 1.3, 7.0), 2.4, "#8A4FFF")

# --- torre da tempestade (satelite) e pontes de corrente
SX, SY = 16.6, -6.0
sat_pts = [(14.4, -9.4), (16.6, -10.0), (18.8, -8.6), (19.7, -5.6), (19.8, -2.0), (18.4, -0.4), (16.0, -1.4), (14.2, -3.4), (14.6, -6.6)]
join([extrude_shape("sat_top", sat_pts, 0.2, loc=(0, 0, -0.2), material=m_("#6C6788", 0.9), bevel=0.05),
      extrude_shape("sat_l1", [((x - SX) * 0.9 + SX, (y - SY) * 0.9 + SY) for x, y in sat_pts], 1.0, loc=(0, 0, -1.2), material=m_("#4E4466", 0.9), bevel=0.06),
      extrude_shape("sat_l2", [((x - SX) * 0.65 + SX, (y - SY) * 0.65 + SY) for x, y in sat_pts], 1.2, loc=(0, 0, -2.4), material=m_("#3E3454", 0.9), bevel=0.06),
      cone("sat_cone", (SX, SY, -3.8), 1.8, 0.1, 2.8, m_("#4A3E62", 0.9), 9, rot=(math.pi, 0, 0))], "storm_isle")
round_tower("tower_storm", 18.6, -1.6, 0.9, 4.6, roof="#2F2A4A", windows=2)
join([cyl("rod", (18.6, -1.6, 7.4), 0.05, 2.2, iron, 8), torus("rod_ring1", (18.6, -1.6, 7.0), 0.25, 0.04, mat("copper", "#E08A4A", 0.3, 0.8)),
      torus("rod_ring2", (18.6, -1.6, 7.5), 0.18, 0.04, mat("copper", "#E08A4A", 0.3, 0.8))], "lightning_rod")
sphere("glow_storm_orb", (18.6, -1.6, 8.6), 0.3, (1, 1, 1), mat("orb", "#9DF3FF", 0.1, emit="#7DF9FF", emit_strength=4.0), 16, 10)
# bobina eletrica no centro da ilhota
join([cyl("coil_base", (15.3, -5.6, 0.3), 0.5, 0.6, m_(STONE_D), 16), cyl("coil_core", (15.3, -5.6, 1.2), 0.14, 1.4, mat("copper", "#E08A4A", 0.3, 0.8), 10)]
     + [torus("coil_t%d" % k, (15.3, -5.6, 0.8 + k * 0.18), 0.3 - k * 0.03, 0.05, mat("copper", "#E08A4A", 0.3, 0.8)) for k in range(5)], "coil")
sphere("glow_coil_orb", (15.3, -5.6, 2.1), 0.28, (1, 1, 1), mat("orb", "#9DF3FF", 0.1, emit="#7DF9FF", emit_strength=4.0), 16, 10)


def chain_bridge(name, a, b, width=1.3):
    ax, ay, az = a
    bx, by, bz = b
    ln = math.hypot(bx - ax, by - ay)
    ang = math.atan2(by - ay, bx - ax)
    n = max(4, int(ln / 0.34))
    parts = []
    for i in range(n):
        t = (i + 0.5) / n
        parts.append(box(name + "_pl", (ax + (bx - ax) * t, ay + (by - ay) * t, az + (bz - az) * t - 0.08), (ln / n * 0.8, width, 0.08), m_(["#6A4A3A", "#5A3A2A"][i % 2], 0.8), 0.015, rot=(0, 0, ang)))
    nx, ny = -math.sin(ang), math.cos(ang)
    for sd in (-1, 1):
        pts = []
        for i in range(n + 1):
            t = i / n
            pts.append((ax + (bx - ax) * t + nx * width / 2 * sd, ay + (by - ay) * t + ny * width / 2 * sd, az + 0.75 - math.sin(t * math.pi) * 0.3))
        parts.append(tube(name + "_chain%d" % sd, pts, 0.035, iron))
        for i in range(0, n + 1, 2):
            p = pts[i]
            parts.append(torus(name + "_link", (p[0], p[1], p[2] - 0.05), 0.07, 0.02, iron, rot=(0, math.pi / 2, ang), seg=8, mseg=4))
        for i in (0, n):
            p = pts[i]
            parts.append(cyl(name + "_post", (p[0], p[1], 0.4), 0.09, 0.9, m_(STONE_D), 8))
    return join(parts, name)


chain_bridge("chainbridge_s", (11.6, -9.4, 0.0), (15.0, -8.6, 0.0))
chain_bridge("chainbridge_n", (15.2, -3.0, 0.0), (12.0, -2.45, 0.0))

# ================================================================ decoracao
# tochas com chama (glow_)
for k, (x, y) in enumerate([(-1.2, -7.9), (1.2, -7.9), (-3.4, -3.3), (3.6, -3.3), (3.9, 1.6), (-3.8, 3.2), (9.0, -1.6), (-1.6, 5.9), (10.9, -6.6), (-8.4, -5.6), (8.5, 5.8), (-8.6, 5.6)]):
    if not free(x, y, 0.7):
        print("SKIP tocha", x, y)
        continue
    join([cyl("torch_pole_%d" % k, (x, y, 0.6), 0.05, 1.2, iron, 8), cone("torch_cup_%d" % k, (x, y, 1.25), 0.07, 0.14, 0.18, iron, 10)], "torch_%d" % k)
    sphere("glow_flame_%d" % k, (x, y, 1.45), 0.12, (1, 1, 1.6), mat("flame", "#FF9A3D", 0.2, emit="#FF7A1F", emit_strength=4.0), 10, 8)
# estandartes roxos nas muralhas
for k, (x, y) in enumerate([(-6.0, -8.95), (6.0, -8.95), (-6.0, 8.95), (6.0, 8.95), (-11.95, 3.0), (-11.95, -3.0), (11.95, 4.2)]):
    sd = 1 if abs(y) > 8 else 0
    rotz = 0.0 if abs(y) > 8 else math.pi / 2
    join([box("banner_%d" % k, (x, y - 0.05 * (1 if y < 0 else -1) * sd, 0.9), (0.8, 0.04, 1.2), m_("#6A2AAA", 0.7), 0.02, rot=(0, 0, rotz)),
          box("banner_g_%d" % k, (x, y - 0.06 * (1 if y < 0 else -1) * sd, 0.9), (0.18, 0.04, 1.2), mat("gold_rim", GOLD, 0.25, 0.85), 0.01, rot=(0, 0, rotz))], "sway_banner_%d" % k)


def dead_tree(name, loc, s=1.0, leaf="#7A3BFF"):
    x, y, zz = loc
    tm = m_("#4A3A4A", 0.85)
    parts = [tube(name + "_t", [(x, y, zz), (x + 0.1 * s, y, zz + 0.8 * s), (x - 0.05 * s, y, zz + 1.5 * s)], 0.1 * s, tm)]
    for k in range(4):
        a = k * math.pi / 2 + 0.5
        tip = (x + math.cos(a) * 0.6 * s, y + math.sin(a) * 0.6 * s, zz + (1.7 + 0.15 * (k % 2)) * s)
        parts.append(tube(name + "_b%d" % k, [(x, y, zz + 1.1 * s), (x + math.cos(a) * 0.3 * s, y + math.sin(a) * 0.3 * s, zz + 1.45 * s), tip], 0.05 * s, tm))
        parts.append(sphere(name + "_l%d" % k, tip, 0.22 * s, (1, 1, 0.8), m_(leaf, 0.6), 10, 8))
    return join(parts, name)


for k, (x, y) in enumerate([(-8.6, -3.8), (-4.6, 4.8), (5.4, 4.6), (7.6, -4.8), (-8.0, 2.0), (4.8, -4.6), (-4.4, -4.8)]):
    if free(x, y, 1.0):
        dead_tree("sway_deadtree_%d" % k, (x, y, 0.0), 1.0 + (k % 3) * 0.12, ["#7A3BFF", "#B07CFF", "#5A2A8A"][k % 3])
    else:
        print("SKIP arvore", x, y)


def gargoyle(name, loc, yaw=0.0):
    x, y, zz = loc
    gmat = m_("#8C86A6", 0.85)
    parts = [box(name + "_ped", (0, 0, 0.3), (0.6, 0.6, 0.6), m_(STONE_D), 0.05),
             sphere(name + "_body", (0, 0, 0.85), 0.28, (1, 0.9, 1.1), gmat, 12, 8),
             sphere(name + "_head", (0, -0.15, 1.2), 0.2, (1, 1, 0.9), gmat, 12, 8),
             cone(name + "_horn1", (-0.12, -0.12, 1.4), 0.05, 0.0, 0.18, gmat, 6),
             cone(name + "_horn2", (0.12, -0.12, 1.4), 0.05, 0.0, 0.18, gmat, 6),
             sphere(name + "_eye1", (-0.08, -0.33, 1.24), 0.04, (1, 1, 1), mat("eye_glow", "#B6FF6A", 0.2, emit="#B6FF6A", emit_strength=3.0), 8, 6),
             sphere(name + "_eye2", (0.08, -0.33, 1.24), 0.04, (1, 1, 1), mat("eye_glow", "#B6FF6A", 0.2, emit="#B6FF6A", emit_strength=3.0), 8, 6)]
    for sd in (-1, 1):
        parts.append(extrude_shape(name + "_wing", [(0, 0), (0.55, 0.25), (0.5, -0.1), (0.3, -0.2)], 0.04, loc=(sd * 0.2, 0.05, 0.85), material=gmat, rot=(math.pi / 2, 0, 0 if sd > 0 else math.pi)))
    o = join(parts, name)
    set_origin(o, (0, 0, 0))
    o.rotation_euler = (0, 0, yaw)
    o.location = (x, y, zz)
    return o


for k, (x, y, yaw) in enumerate([(-2.4, -6.0, 0.3), (2.6, -6.0, -0.3), (-9.0, 0.6, -1.4), (9.0, 6.0, 2.6)]):
    if free(x, y, 0.8):
        gargoyle("gargoyle_%d" % k, (x, y, 0.0), yaw)
    else:
        print("SKIP gargula", x, y)


def cannon(name, loc, yaw=0.0):
    x, y, zz = loc
    parts = [box(name + "_cart", (0, 0, 0.25), (0.7, 0.5, 0.3), m_("#6A4A3A", 0.8), 0.04),
             cyl(name + "_barrel", (0.15, 0, 0.55), 0.18, 1.0, iron, 14, rot=(0, math.pi / 2 - 0.3, 0)),
             torus(name + "_mouth", (0.62, 0, 0.7), 0.17, 0.05, iron, rot=(0, math.pi / 2 - 0.3, 0))]
    for sd in (-1, 1):
        parts.append(cyl(name + "_wheel", (0, sd * 0.3, 0.2), 0.2, 0.08, m_("#5A3A2A", 0.8), 12, rot=(math.pi / 2, 0, 0)))
    for j in range(3):
        parts.append(sphere(name + "_ball", (-0.6 + 0.15 * j, 0.5, 0.1), 0.1, (1, 1, 1), iron, 10, 8))
    o = join(parts, name)
    set_origin(o, (0, 0, 0))
    o.rotation_euler = (0, 0, yaw)
    o.location = (x, y, zz)
    return o


for k, (x, y, yaw) in enumerate([(-5.6, -8.0, -math.pi / 2), (5.0, 8.0, math.pi / 2), (-11.0, 5.4, math.pi), (10.8, 6.6, 0.0)]):
    if free(x, y, 0.8):
        cannon("cannon_%d" % k, (x, y, 0.0), yaw)
    else:
        print("SKIP canhao", x, y)
for k, (x, y) in enumerate([(-8.6, -6.0), (-8.0, -6.3), (8.2, 6.2), (-3.9, 5.5), (6.4, -5.6)]):
    if free(x, y, 0.6):
        crate("crate_%d" % k, (x, y, 0.0), 0.9, rot=k * 0.5)
for k, (x, y) in enumerate([(-8.9, -5.4), (8.8, 6.4), (6.9, -5.4), (-4.4, 5.9)]):
    if free(x, y, 0.6):
        barrel("barrel_%d" % k, (x, y, 0.0), 0.9, col=["#5A3A2A", "#6A2AAA", "#3A3550", "#5A3A2A"][k])
# cristais roxos brotando do patio
for k, (x, y, s) in enumerate([(-9.0, -1.4, 1.0), (4.4, 2.0, 0.8), (-4.6, -2.0, 0.8), (7.6, 4.0, 0.9), (-6.6, 4.8, 0.8), (6.5, -2.4, 0.7)]):
    if not free(x, y, 0.8):
        print("SKIP cristal", x, y)
        continue
    join([cone("pc_%d_%d" % (k, j), (x + math.cos(j * 2.1) * 0.25 * s, y + math.sin(j * 2.1) * 0.25 * s, 0.4 * s), 0.16 * s, 0.0, (0.9 - 0.2 * j) * s, mat("crys_purple", "#B07CFF", 0.2, emit="#8A4FFF", emit_strength=2.5), 6, rot=(math.cos(j * 2.1) * 0.35, math.sin(j * 2.1) * 0.35, 0)) for j in range(3)], "glow_crystal_%d" % k)

# ---- bichinhos do Barao: morcegos, corvos, fantasminhas e gatos
def bat(name, loc, s=1.0):
    x, y, zz = loc
    bm = m_("#3A2A4A", 0.6)
    parts = [sphere(name + "_b", (x, y, zz), 0.14 * s, (1, 0.9, 1.1), bm, 10, 8),
             cone(name + "_e1", (x - 0.06 * s, y, zz + 0.15 * s), 0.04 * s, 0.0, 0.1 * s, bm, 6),
             cone(name + "_e2", (x + 0.06 * s, y, zz + 0.15 * s), 0.04 * s, 0.0, 0.1 * s, bm, 6),
             sphere(name + "_eye1", (x - 0.05 * s, y - 0.12 * s, zz + 0.04 * s), 0.025 * s, (1, 1, 1), mat("eye_glow_y", "#FFE94A", 0.2, emit="#FFE94A", emit_strength=2.0), 6, 6),
             sphere(name + "_eye2", (x + 0.05 * s, y - 0.12 * s, zz + 0.04 * s), 0.025 * s, (1, 1, 1), mat("eye_glow_y", "#FFE94A", 0.2, emit="#FFE94A", emit_strength=2.0), 6, 6)]
    for sd in (-1, 1):
        parts.append(extrude_shape(name + "_w", [(0, 0), (0.45 * s, 0.12 * s), (0.36 * s, -0.04 * s), (0.25 * s, -0.12 * s), (0.12 * s, -0.04 * s)], 0.02, loc=(x, y, zz), material=bm, rot=(0, 0, 0 if sd > 0 else math.pi)))
    return join(parts, name)


for k, (x, y, zz) in enumerate([(-4.0, 3.0, 5.0), (6.0, -3.0, 6.0), (-10.0, -6.0, 4.5), (9.0, 7.0, 5.5), (-6.3, 0.6, 12.4), (2.0, 9.0, 4.0)]):
    bat("drift_bat_%d" % k, (x, y, zz), 1.6)


def raven(name, loc, yaw=0.0):
    x, y, zz = loc
    rm = m_("#2A2238", 0.5)
    parts = [sphere(name + "_b", (0, 0, 0.18), 1, (0.2, 0.13, 0.15), rm, 12, 8),
             sphere(name + "_h", (0.15, 0, 0.32), 0.09, (1, 1, 1), rm, 10, 8),
             cone(name + "_beak", (0.27, 0, 0.31), 0.035, 0.0, 0.12, mat("beak_y", "#FFB23F"), 6, rot=(0, math.pi / 2, 0)),
             extrude_shape(name + "_tail", [(-0.15, 0), (-0.35, 0.06), (-0.35, -0.06)], 0.02, loc=(0, 0.01, 0.15), material=rm, rot=(math.pi / 2, 0, 0)),
             sphere(name + "_eye", (0.21, -0.05, 0.35), 0.02, (1, 1, 1), mat("eye_white", "#FFFFFF", 0.3), 6, 6)]
    for sd in (-1, 1):
        parts.append(cyl(name + "_leg", (0, sd * 0.05, 0.03), 0.012, 0.08, mat("beak_y", "#FFB23F"), 6))
    o = join(parts, name)
    set_origin(o, (0, 0, 0))
    o.rotation_euler = (0, 0, yaw)
    o.location = (x, y, zz)
    return o


for k, (x, y, zz, yaw) in enumerate([(-11.6, -8.6, 6.45, -1.0), (11.6, 8.6, 6.45, 2.0), (-3.2, -2.6, 2.55, 0.5), (3.2, 2.6, 2.55, -2.4), (-6.0, -9.0, 1.78, 1.6)]):
    raven("sway_raven_%d" % k, (x, y, zz), yaw)


def ghost(name, loc, s=1.0):
    x, y, zz = loc
    gmat = mat("ghost", "#E8E6FF", 0.3, emit="#C9C2FF", emit_strength=0.6, alpha=0.85)
    parts = [sphere(name + "_h", (x, y, zz + 0.35 * s), 0.3 * s, (1, 1, 1.05), gmat, 16, 10),
             cone(name + "_skirt", (x, y, zz + 0.05 * s), 0.34 * s, 0.29 * s, 0.6 * s, gmat, 16)]
    for k in range(5):
        a = k * 2 * math.pi / 5
        parts.append(sphere(name + "_t%d" % k, (x + math.cos(a) * 0.26 * s, y + math.sin(a) * 0.26 * s, zz - 0.25 * s), 0.09 * s, (1, 1, 1), gmat, 8, 6))
    for sd in (-1, 1):
        parts.append(sphere(name + "_eye", (x + sd * 0.1 * s, y - 0.27 * s, zz + 0.42 * s), 0.05 * s, (0.8, 0.5, 1.2), mat("eye_dark", "#2A1E3A", 0.3), 8, 6))
    parts.append(sphere(name + "_mouth", (x, y - 0.29 * s, zz + 0.28 * s), 0.04 * s, (1.2, 0.5, 0.8), mat("eye_dark", "#2A1E3A", 0.3), 8, 6))
    return join(parts, name)


for k, (x, y, zz) in enumerate([(-7.8, 6.2, 1.6), (7.4, -6.4, 1.8), (-2.2, -4.6, 2.2), (14.8, -6.0, 1.6), (4.6, 5.8, 2.0)]):
    ghost("bob_ghost_%d" % k, (x, y, zz), 1.0)


def cat(name, loc, yaw=0.0):
    x, y, zz = loc
    cm = m_("#2A2238", 0.5)
    parts = [sphere(name + "_b", (0, 0, 0.18), 1, (0.14, 0.22, 0.16), cm, 12, 8),
             sphere(name + "_h", (0, -0.2, 0.36), 0.12, (1, 1, 0.95), cm, 12, 8),
             cone(name + "_e1", (-0.07, -0.2, 0.48), 0.045, 0.0, 0.1, cm, 6),
             cone(name + "_e2", (0.07, -0.2, 0.48), 0.045, 0.0, 0.1, cm, 6),
             tube(name + "_tail", [(0, 0.2, 0.15), (0.05, 0.32, 0.3), (0.0, 0.3, 0.48)], 0.03, cm)]
    for sd in (-1, 1):
        parts.append(sphere(name + "_eye", (sd * 0.05, -0.31, 0.38), 0.03, (1, 0.6, 1.3), mat("eye_glow", "#B6FF6A", 0.2, emit="#B6FF6A", emit_strength=3.0), 8, 6))
    o = join(parts, name)
    set_origin(o, (0, 0, 0))
    o.rotation_euler = (0, 0, yaw)
    o.location = (x, y, zz)
    return o


cat("sway_cat_0", (-3.0, -8.95, 1.5), 0.0)
cat("sway_cat_1", (8.0, 8.95, 1.5), math.pi)
# lanternas fantasmas flutuando
for k, (x, y, zz) in enumerate([(-5.0, -6.2, 2.4), (5.6, 3.0, 2.6), (-9.0, 4.0, 2.5), (9.4, -4.2, 2.7), (0.0, -10.4, 2.2)]):
    join([box("lant_%d" % k, (x, y, zz), (0.28, 0.28, 0.36), mat("lant_glow", "#B6FF6A", 0.2, emit="#9DFF4A", emit_strength=2.5), 0.05),
          cone("lant_cap_%d" % k, (x, y, zz + 0.25), 0.22, 0.0, 0.16, iron, 4, rot=(0, 0, math.pi / 4)),
          torus("lant_ring_%d" % k, (x, y, zz + 0.36), 0.06, 0.015, iron)], "bob_lantern_%d" % k)

# rochas flutuantes ao redor (com correntes) e nuvens de tempestade
for k, (x, y, zz, s) in enumerate([(-17.0, 6.0, 2.0, 1.4), (-16.0, -8.0, -1.0, 1.1), (6.0, 14.0, 1.0, 1.2), (-6.0, -14.5, 0.5, 1.0), (20.0, 4.0, 2.5, 1.0), (-20.0, -1.0, 4.0, 0.8)]):
    rp = [sphere("frock_%d_t" % k, (x, y, zz), 1.0 * s, (1.2, 1.0, 0.4), m_("#6C6788", 0.9), 10, 6),
          cone("frock_%d_c" % k, (x, y, zz - 0.9 * s), 1.0 * s, 0.1, 1.6 * s, m_("#4A3E62", 0.9), 8, rot=(math.pi, 0, 0))]
    if k % 2 == 0:
        rp.append(cone("frock_%d_cr" % k, (x + 0.3 * s, y, zz + 0.5 * s), 0.2 * s, 0.0, 0.9 * s, mat("crys_purple", "#B07CFF", 0.2, emit="#8A4FFF", emit_strength=2.5), 6))
    else:
        rp.append(dead_tree("frock_%d_tree" % k, (x, y, zz + 0.3 * s), 0.7 * s))
    join(rp, "bob_floatrock_%d" % k)
for k, (x, y, zz, s) in enumerate([(-16, 12, 7, 3.0), (14, 14, 8, 3.4), (22, -20, -2, 2.8), (-22, -19, -3, 3.0), (0, 18, 9, 3.6), (-24, 2, 8, 2.6), (24, 2, 7, 2.6)]):
    cloud("drift_stormcloud_%d" % k, (x, y, zz), s, col=["#4A3A6A", "#3A2E58", "#5A4A7A"][k % 3])
# dirigivel do Barao (escuro)
dirigible("bob_baron_airship", (-15.0, 12.0, 8.0), 1.5, body="#3A2E58", fin="#8A4FFF")


# ---------------------------------------------------------------- reforco da grande torre do Barao (torrinhas, contrafortes, aneis)
from lib_castle import reinforce_tower
reinforce_tower("btower_plus", (tx, ty), 1.55, 1.0, 6.6, "cidadela", n=4, start=math.pi / 4)

merge_static()
uv_unwrap_all()
export_glb(os.path.join(ASSETS, "boards", BID, BID + ".glb"))
