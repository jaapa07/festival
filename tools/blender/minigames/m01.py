"""m01 Corrida das Lanternas: pista de tabuas sobre um lago noturno com pendulos de lanterna.
Saida: assets/minigames/m01/m01.glb
Objetos dyn_pendulum_<k> tem o pivo no topo (o Godot faz o balanco).
Dimensoes (Blender): pista de x -4..4, y 0..40 (Godot z 0..-40). Linha de chegada em y=38.
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import *
from lib_props import *
from board_common import set_origin

reset()
wood = mat("plank_light", "#D9A066", 0.7)
wood_d = mat("plank_dark", "#A86B3C", 0.7)
# pista: tabuas transversais alternando tons
for i in range(80):
    y = i * 0.5 + 0.25
    box("plank_%d" % i, (0, y, -0.06), (8.2, 0.46, 0.12), wood if i % 2 == 0 else wood_d, 0.03)
# vigas laterais
for sx in (-1, 1):
    box("beam_%d" % sx, (sx * 4.25, 20, -0.2), (0.3, 40.5, 0.35), mat("beam", "#7A4A2A", 0.7), 0.05)
# postes de corrimao com cordas
rope = mat("rope", "#E8CFA0", 0.8)
for sx in (-1, 1):
    pts = []
    for k in range(21):
        y = k * 2.0
        cyl("rail_post_%d_%d" % (sx, k), (sx * 4.3, y, 0.4), 0.07, 0.9, mat("beam", "#7A4A2A", 0.7), 8)
        pts.append((sx * 4.3, y, 0.75 - (0.12 if k % 2 else 0)))
    tube("rail_rope_%d" % sx, pts, 0.03, rope)
# lago sob a pista
water_plane("lake", rounded_rect_pts(0, 20, 60, 70, 6), -1.2, "#2B4C9B")
# margens com arvores e vagalumes estaticos
for k in range(14):
    for sx in (-1, 1):
        x = sx * (8 + (k % 3) * 2.2)
        y = -4 + k * 3.4
        ground_disc("shore_%d_%d" % (sx, k), (x, y, -0.6), 2.2 + (k % 2) * 0.6, 0.8, top="#2E7D5B", side="#3A2E4A")
        tree("tree_%d_%d" % (sx, k), (x + sx * 0.5, y, -0.5), "pine" if k % 2 else "round", 2.2, leaf=["#2E8B57", "#3FA56B", "#1F6E4A"][k % 3], s=1.1)
# arco de largada e chegada
def arch(name, y, col, label):
    parts = []
    for sx in (-1, 1):
        parts.append(cyl(name + "_col", (sx * 4.6, y, 1.4), 0.22, 2.9, mat("arch_col_" + col, col, 0.4), 16, bevel=0.03))
    parts.append(box(name + "_top", (0, y, 3.0), (9.8, 0.4, 0.6), mat("arch_top_" + col, col, 0.4), 0.1))
    parts.append(text_mesh(name + "_txt", label, (0, y - 0.22, 3.0), 0.5, 0.05, mat("arch_txt", "#FFFFFF", 0.4), rot=(math.pi / 2, 0, 0)))
    return join(parts, name)
arch("arch_start", -0.3, "#2F7BFF", "LARGADA")
arch("arch_finish", 38.0, "#FF4A5A", "CHEGADA")
# faixa xadrez da chegada
for i in range(16):
    for j in range(2):
        box("check_%d_%d" % (i, j), (-3.75 + i * 0.5, 37.75 + j * 0.5, 0.005), (0.5, 0.5, 0.02), mat("chk_w" if (i + j) % 2 == 0 else "chk_b", "#FFFFFF" if (i + j) % 2 == 0 else "#2A2440", 0.5), 0.0)
# portais de pendulo: travessas altas com lanternas penduradas
lantern_cols = ["#FFB23F", "#FF6B8A", "#7DF9FF", "#D7F23A"]
PEND = [(8.0, [-2.0, 2.0]), (14.0, [0.0]), (20.0, [-2.6, 2.6]), (26.0, [-1.0, 3.0]), (32.0, [-3.0, 0.0, 3.0])]
k = 0
for y, xs in PEND:
    for sx in (-1, 1):
        cyl("gantry_col_%d_%d" % (k, sx), (sx * 4.6, y, 2.3), 0.16, 4.6, mat("gantry", "#5A3A6A", 0.5), 12)
    box("gantry_bar_%d" % k, (0, y, 4.6), (9.6, 0.3, 0.3), mat("gantry", "#5A3A6A", 0.5), 0.05)
    for x in xs:
        col = lantern_cols[k % 4]
        chain = tube("chain", [(x, y, 4.5), (x, y, 1.6)], 0.035, mat("chain", "#3A3550", 0.4, 0.6))
        body = sphere("lantern", (x, y, 1.1), 0.5, (1, 1, 1.2), mat("lantern_" + col, col, 0.3, emit=col, emit_strength=2.2), 20, 14)
        cap = cone("cap", (x, y, 1.75), 0.35, 0.1, 0.25, mat("chain", "#3A3550", 0.4, 0.6), 16)
        bot = cone("bot", (x, y, 0.45), 0.1, 0.3, 0.2, mat("chain", "#3A3550", 0.4, 0.6), 16)
        ribs = [torus("rib", (x, y, 1.1), 0.5, 0.02, mat("chain", "#3A3550", 0.4, 0.6), rot=(math.pi / 2, 0, a)) for a in (0, math.pi / 2)]
        pend = join([chain, body, cap, bot] + ribs, "dyn_pendulum_%d" % k)
        set_origin(pend, (x, y, 4.5))
        k += 1
# lua e estrelas ao fundo
sphere("moon", (14, 70, 22), 4.0, (1, 1, 1), mat("moon", "#FFF6C9", 0.5, emit="#FFF6C9", emit_strength=1.5), 24, 16)
merge_static()
uv_unwrap_all()
export_glb(os.path.join(ASSETS, "minigames", "m01", "m01.glb"))
