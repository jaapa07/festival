"""Props da regra opcional "Festa Agitada": itens de travessura, barraca e Bau Lendario.
Uso: blender -b -P tools/blender/agitada_props.py
Saidas: assets/props/items/item_<id>.glb e assets/props/agitada/<nome>.glb
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import bpy
from lib import *

OUT = os.path.join(ASSETS, "props")


def save(name, sub):
    uv_unwrap_all()
    export_glb(os.path.join(OUT, sub, name + ".glb"))


def gold():
    return mat("gold_rim", "#FFC83D", 0.25, 0.85)


def outline_brown():
    return mat("ag_brown", "#5A3A22", 0.6)


# ------------------------------------------------------------ itens de travessura
def bexiga():
    water = mat("ag_water", "#5FD8FF", 0.08, emit="#8FD8FF", emit_strength=0.25)
    parts = [sphere("balloon", (0, 0, 0.28), 0.22, (1, 1, 0.92), water, 24, 16)]
    parts.append(cone("knot", (0, 0, 0.06), 0.05, 0.015, 0.06, water, 12))
    parts.append(torus("knot_ring", (0, 0, 0.03), 0.03, 0.012, mat("ag_water_dark", "#2F7BFF", 0.2), seg=16, mseg=8))
    parts.append(sphere("shine", (-0.08, -0.15, 0.38), 0.05, (1, 0.5, 1.3), mat("ag_shine", "#FFFFFF", 0.1, emit="#FFFFFF", emit_strength=1.0), 10, 8))
    # gotinhas em volta
    for i, (x, z) in enumerate(((0.26, 0.42), (-0.25, 0.2), (0.2, 0.08))):
        parts.append(sphere("drop%d" % i, (x, 0, z), 0.035, (1, 1, 1.4), water, 10, 8))
    return parts


def torta():
    crust = mat("ag_crust", "#E8B06A", 0.6)
    cream = mat("ag_cream", "#FFF6E5", 0.4)
    parts = [cyl("tin", (0, 0, 0.06), 0.24, 0.1, mat("ag_tin", "#C9D3E6", 0.3, 0.6), 32, bevel=0.02)]
    parts.append(torus("crust_rim", (0, 0, 0.11), 0.21, 0.04, crust, seg=32, mseg=10))
    parts.append(cyl("filling", (0, 0, 0.11), 0.2, 0.04, mat("ag_berry", "#E2338C", 0.5), 32))
    # chantili em gotas (anel de 8 + topo)
    for i in range(8):
        a = i * math.pi / 4
        parts.append(sphere("puff%d" % i, (math.cos(a) * 0.13, math.sin(a) * 0.13, 0.16), 0.06, (1, 1, 0.8), cream, 12, 8))
    parts.append(sphere("puff_top", (0, 0, 0.2), 0.08, (1, 1, 0.9), cream, 14, 10))
    parts.append(sphere("berry", (0, 0, 0.29), 0.04, (1, 1, 1), mat("ag_berry_top", "#FF4A5A", 0.3), 12, 8))
    parts.append(sphere("leaf", (0.03, 0, 0.32), 0.022, (1.6, 0.6, 0.4), mat("ag_leaf", "#2DBE6C", 0.5), 8, 6))
    return parts


def tambor():
    body = mat("ag_drum", "#FF4A5A", 0.4)
    rim = mat("ag_drum_rim", "#FFF6E5", 0.4)
    parts = [cyl("body", (0, 0, 0.18), 0.2, 0.26, body, 32, bevel=0.01)]
    parts.append(torus("rim_top", (0, 0, 0.31), 0.2, 0.025, rim, seg=32, mseg=8))
    parts.append(torus("rim_bot", (0, 0, 0.05), 0.2, 0.025, rim, seg=32, mseg=8))
    parts.append(cyl("skin", (0, 0, 0.315), 0.19, 0.01, mat("ag_skin", "#FFF2B3", 0.5), 32))
    # cordinhas em zigue-zague douradas
    for i in range(8):
        a0 = i * math.pi / 4
        a1 = a0 + math.pi / 8
        parts.append(tube("lace%d" % i, [(math.cos(a0) * 0.205, math.sin(a0) * 0.205, 0.29), (math.cos(a1) * 0.205, math.sin(a1) * 0.205, 0.07)], 0.01, gold(), 6))
    # baquetas cruzadas
    stick = mat("ag_stick", "#B87A4B", 0.6)
    tip = mat("ag_stick_tip", "#FFC83D", 0.4)
    for s in (-1, 1):
        parts.append(cyl("stick%d" % s, (s * 0.06, 0, 0.42), 0.015, 0.34, stick, 10, rot=(0, s * math.radians(55), 0)))
        parts.append(sphere("tip%d" % s, (s * 0.2, 0, 0.52), 0.035, (1, 1, 1), tip, 10, 8))
    return parts


def lanche():
    box_m = mat("ag_juice", "#2DBE6C", 0.45)
    parts = [box("carton", (0, 0, 0.2), (0.22, 0.14, 0.36), box_m, 0.03)]
    parts.append(box("label", (0, -0.072, 0.2), (0.17, 0.01, 0.2), mat("ag_label", "#FFF6E5", 0.5), 0.01))
    parts.append(extrude_shape("star", star_points(5, 0.06, 0.028), 0.012, loc=(0, -0.075, 0.2), material=mat("ag_star", "#FFC83D", 0.3, emit="#FFC83D", emit_strength=0.4), rot=(math.pi / 2, 0, 0)))
    parts.append(tube("straw", [(0.05, 0, 0.36), (0.05, 0, 0.47), (0.1, 0, 0.53)], 0.014, mat("ag_straw", "#FF6BB5", 0.3), 8))
    # fatia de laranja encostada
    parts.append(cyl("orange", (0.16, 0.02, 0.09), 0.08, 0.03, mat("ag_orange", "#FF8A2B", 0.4), 20, rot=(math.pi / 2, 0, math.radians(30))))
    parts.append(cyl("orange_in", (0.16, 0.0, 0.09), 0.065, 0.032, mat("ag_orange_in", "#FFC83D", 0.5), 20, rot=(math.pi / 2, 0, math.radians(30))))
    return parts


def mola():
    plate = mat("ag_plate", "#FFC83D", 0.35, 0.3)
    parts = [cyl("base", (0, 0, 0.03), 0.24, 0.06, mat("ag_base", "#8A4FFF", 0.4), 28, bevel=0.015)]
    pts = []
    turns = 4
    for i in range(turns * 16 + 1):
        a = i * math.tau / 16
        pts.append((math.cos(a) * 0.13, math.sin(a) * 0.13, 0.07 + i * 0.22 / (turns * 16)))
    parts.append(tube("coil", pts, 0.022, mat("ag_coil", "#E8E8F0", 0.2, 0.8), 8))
    parts.append(cyl("top", (0, 0, 0.31), 0.2, 0.05, plate, 28, bevel=0.015))
    # setinhas pintadas no topo (indicam "pra tras!")
    parts.append(extrude_shape("arrow", [(-0.04, -0.1), (0.04, -0.1), (0.04, 0.02), (0.09, 0.02), (0, 0.11), (-0.09, 0.02), (-0.04, 0.02)], 0.012, loc=(0, 0, 0.335), material=mat("ag_arrow", "#FF4A5A", 0.4)))
    return parts


# ------------------------------------------------------------ props do tabuleiro
def barraca():
    wood = mat("ag_wood", "#B87A4B", 0.6)
    col = mat("stall_color", "#FFF6E5", 0.45)      # trocado pela cor do dono no jogo
    white = mat("ag_white", "#FFFFFF", 0.5)
    parts = [box("counter", (0, 0, 0.22), (0.7, 0.36, 0.44), wood, 0.04)]
    parts.append(box("counter_top", (0, 0.02, 0.46), (0.78, 0.44, 0.05), mat("ag_top", "#E8C27A", 0.5), 0.02))
    parts.append(box("front", (0, -0.185, 0.22), (0.6, 0.02, 0.3), col, 0.01))
    for x in (-0.33, 0.33):
        parts.append(cyl("post", (x, 0.14, 0.62), 0.025, 0.76, wood, 10))
    for i in range(5):
        parts.append(box("awn%d" % i, (-0.32 + i * 0.16, -0.02, 1.0), (0.16, 0.55, 0.035), col if i % 2 == 0 else white, 0.01, rot=(math.radians(-16), 0, 0)))
    for i in range(5):
        parts.append(sphere("scal%d" % i, (-0.32 + i * 0.16, -0.29, 0.9), 0.08, (1, 0.4, 0.6), col if i % 2 == 0 else white, 12, 8))
    # mastro com bandeirinha
    parts.append(cyl("pole", (0.33, 0.14, 1.25), 0.018, 0.55, wood, 8))
    parts.append(sphere("pole_top", (0.33, 0.14, 1.53), 0.035, (1, 1, 1), gold(), 10, 8))
    parts.append(extrude_shape("flag", [(0, 0), (0.3, -0.08), (0, -0.17)], 0.015, loc=(0.34, 0.135, 1.5), material=col, rot=(math.pi / 2, 0, 0)))
    # mercadorias: potes de doce coloridos
    for i, c in enumerate(("#FF6BB5", "#2F7BFF", "#2DBE6C")):
        parts.append(cyl("jar%d" % i, (-0.2 + i * 0.2, 0.05, 0.54), 0.05, 0.11, mat("ag_jar%d" % i, c, 0.25), 14))
    return parts


def bau_lendario():
    wood = mat("ag_chest", "#8A4FFF", 0.45)
    lid = mat("ag_chest_lid", "#B07CFF", 0.4)
    parts = [box("body", (0, 0, 0.2), (0.62, 0.42, 0.36), wood, 0.04)]
    parts.append(cyl("lid", (0, 0, 0.38), 0.21, 0.62, lid, 24, rot=(0, math.pi / 2, 0), scale=(1, 1, 1)))
    for x in (-0.22, 0.22):
        parts.append(box("band%d" % (x > 0), (x, 0, 0.22), (0.06, 0.44, 0.38), gold(), 0.015))
        parts.append(torus("lid_band%d" % (x > 0), (x, 0, 0.38), 0.215, 0.025, gold(), rot=(0, math.pi / 2, 0), seg=24, mseg=8))
    parts.append(box("lock", (0, -0.22, 0.32), (0.12, 0.04, 0.14), gold(), 0.02))
    parts.append(sphere("gem", (0, -0.25, 0.33), 0.045, (1, 0.6, 1), mat("ag_gem", "#9DF3FF", 0.05, emit="#5FD8FF", emit_strength=1.6), 12, 8))
    parts.append(box("base", (0, 0, 0.02), (0.7, 0.5, 0.04), mat("ag_base_gold", "#E09A1F", 0.3, 0.7), 0.015))
    # estrelinhas de enfeite nas laterais
    for s in (-1, 1):
        parts.append(extrude_shape("star%d" % s, star_points(5, 0.07, 0.032), 0.012, loc=(s * 0.316, 0, 0.2), material=mat("ag_star_chest", "#FFE94A", 0.3, emit="#FFE94A", emit_strength=0.6), rot=(0, s * math.pi / 2, 0)))
    return parts


if __name__ == "__main__":
    for k, fn in {"bexiga": bexiga, "torta": torta, "tambor": tambor, "lanche": lanche, "mola": mola}.items():
        reset()
        join(fn(), "item_" + k)
        save("item_" + k, "items")
    for k, fn in {"barraca": barraca, "bau_lendario": bau_lendario}.items():
        reset()
        join(fn(), k)
        save(k, "agitada")
