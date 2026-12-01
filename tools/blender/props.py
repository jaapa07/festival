"""Props comuns do tabuleiro: casas, dado, cristal, moeda, pedestal, setas, loja, banco, itens.
Uso: blender -b -P tools/blender/props.py
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import bpy
from lib import *

OUT = os.path.join(ASSETS, "props")
GOLD = None


def gold():
    return mat("gold_rim", "#FFC83D", 0.25, 0.85)


def save(name, sub=""):
    uv_unwrap_all()
    export_glb(os.path.join(OUT, sub, name + ".glb"))


# ------------------------------------------------------------ casas
SPACE_COLORS = {
    "blue": "#2F7BFF", "red": "#FF4A5A", "event": "#2DBE6C", "lucky": "#FFC83D", "unlucky": "#8A4FFF",
    "item": "#FF8A2B", "duel": "#E8E8F0", "shop": "#2ED3C6", "bank": "#B88A2B", "crystal_spot": "#FFF2B3",
    "start": "#FFFFFF", "station": "#5A6CFF", "stall": "#FF6BB5", "dock": "#8FD8FF", "junction": "#DDDDDD", "gate": "#BBBBBB",
}


def icon(t, z, white):
    dark = mat("icon_dark", "#3B2A4A", 0.5)
    parts = []
    if t in ("blue", "red"):
        parts.append(cyl("coin", (0, 0, z + 0.02), 0.2, 0.04, gold(), 20))
        parts.append(torus("coin_ring", (0, 0, z + 0.045), 0.15, 0.02, mat("gold_dark", "#E09A1F", 0.3, 0.8), seg=20, mseg=6))
        if t == "red":
            parts.append(box("minus", (0, 0, z + 0.07), (0.16, 0.05, 0.03), white, 0.01))
        else:
            parts.append(box("bar", (0, 0, z + 0.06), (0.04, 0.16, 0.03), white, 0.01))
    elif t == "event":
        parts.append(box("ex1", (0, 0.04, z + 0.03), (0.07, 0.2, 0.05), white, 0.02))
        parts.append(cyl("ex2", (0, -0.14, z + 0.03), 0.045, 0.05, white, 16))
    elif t == "lucky":
        parts.append(text_mesh("q", "?", (0, 0, z + 0.01), 0.5, 0.03, white))
    elif t == "unlucky":
        parts.append(extrude_shape("bolt", [(0.02, 0.22), (0.12, 0.22), (0.04, 0.04), (0.12, 0.04), (-0.08, -0.24), (-0.02, -0.04), (-0.1, -0.04)], 0.04, loc=(0, 0, z), material=mat("bolt_y", "#FFE94A", 0.3, emit="#FFD000", emit_strength=0.6)))
    elif t == "item":
        parts.append(box("chest", (0, 0, z + 0.06), (0.3, 0.2, 0.12), mat("chest_wood", "#9A5B2E", 0.6), 0.03))
        parts.append(cyl("chest_lid", (0, 0, z + 0.12), 0.1, 0.3, mat("chest_wood", "#9A5B2E", 0.6), 16, rot=(0, math.pi / 2, 0), scale=(1, 1, 1)))
        parts.append(box("lock", (0, -0.105, z + 0.1), (0.06, 0.02, 0.07), gold(), 0.01))
    elif t == "duel":
        sw = mat("sword", "#C9D3E6", 0.2, 0.9)
        for s in (-1, 1):
            parts.append(box("blade", (0, 0, z + 0.04), (0.04, 0.38, 0.02), sw, 0.01, rot=(0, 0, s * math.pi / 4)))
            parts.append(box("guard", (s * 0.1, -0.1, z + 0.05), (0.12, 0.03, 0.03), gold(), 0.01, rot=(0, 0, s * math.pi / 4)))
    elif t == "shop":
        parts.append(sphere("bag", (0, -0.02, z + 0.1), 0.15, (1, 1, 0.8), white, 20, 12))
        parts.append(torus("bag_tie", (0, -0.02, z + 0.21), 0.05, 0.02, gold()))
    elif t == "bank":
        parts.append(box("vault", (0, 0, z + 0.07), (0.3, 0.24, 0.14), mat("vault", "#7A6A5A", 0.4, 0.5), 0.03))
        parts.append(cyl("dial", (0, 0, z + 0.15), 0.06, 0.03, gold(), 16))
    elif t == "crystal_spot":
        parts.append(extrude_shape("star", star_points(5, 0.22, 0.1), 0.03, loc=(0, 0, z), material=mat("star_plate", "#FFE27A", 0.3, 0.3)))
    elif t == "start":
        parts.append(text_mesh("go", "INÍCIO", (0, 0, z + 0.01), 0.16, 0.02, dark))
    elif t == "station":
        parts.append(box("rail1", (-0.08, 0, z + 0.02), (0.03, 0.34, 0.03), white, 0.01))
        parts.append(box("rail2", (0.08, 0, z + 0.02), (0.03, 0.34, 0.03), white, 0.01))
        for i in range(3):
            parts.append(box("sleeper", (0, -0.12 + i * 0.12, z + 0.01), (0.26, 0.04, 0.02), white, 0.005))
    elif t == "stall":
        parts.append(cone("tent", (0, 0, z + 0.1), 0.2, 0.0, 0.18, white, 8))
    elif t == "dock":
        parts.append(torus("anchor_ring", (0, 0.1, z + 0.03), 0.06, 0.02, white))
        parts.append(box("anchor", (0, -0.02, z + 0.03), (0.04, 0.2, 0.03), white, 0.01))
        parts.append(box("anchor_b", (0, -0.12, z + 0.03), (0.2, 0.04, 0.03), white, 0.01))
    return parts


def space(t):
    reset()
    col = SPACE_COLORS[t]
    white = mat("icon_white", "#FFFFFF", 0.4)
    base = cyl("base", (0, 0, 0.04), 0.5, 0.08, mat("space_side", "#F4E3C3", 0.5), 32, bevel=0.02)
    rim = torus("rim", (0, 0, 0.09), 0.44, 0.04, gold(), seg=32, mseg=6)
    top = cyl("top", (0, 0, 0.09), 0.43, 0.03, mat("space_" + t, col, 0.35), 32)
    parts = [base, rim, top] + icon(t, 0.105, white)
    join(parts, "space_" + t)
    save("space_" + t, "spaces")


# ------------------------------------------------------------ dado
def dice():
    reset()
    body = box("dice", (0, 0, 0), (0.6, 0.6, 0.6), mat("dice_body", "#FFF6E5", 0.35), 0.12, 4)
    face = mat("dice_face", "#FF8A2B", 0.3)
    parts = [body]
    # faixas laterais decorativas
    for ax in range(3):
        rot = [(0, 0, 0), (math.pi / 2, 0, 0), (0, math.pi / 2, 0)][ax]
        parts.append(torus("band", (0, 0, 0), 0.36, 0.015, mat("dice_band", "#FFC83D", 0.3, 0.6), rot=rot, seg=4, mseg=6, scale=(1, 1, 1)))
    join(parts, "dice")
    save("dice")


# ------------------------------------------------------------ cristal
def crystal():
    reset()
    m = mat("crystal", "#9DF3FF", 0.05, 0.1, emit="#5FD8FF", emit_strength=1.6)
    top = cone("c_top", (0, 0, 0.55), 0.3, 0.0, 0.5, m, 8)
    bot = cone("c_bot", (0, 0, 0.15), 0.0, 0.3, 0.3, m, 8)
    mid = cyl("c_mid", (0, 0, 0.3), 0.3, 0.0001, m, 8, smooth=False)
    for o in (top, bot):
        for p in o.data.polygons:
            p.use_smooth = False
    inner = cone("c_inner", (0, 0, 0.45), 0.15, 0.0, 0.4, mat("crystal_core", "#FFFFFF", 0.1, emit="#FFFFFF", emit_strength=2.5), 8)
    ring = torus("halo", (0, 0, 0.3), 0.45, 0.02, mat("halo", "#FFE94A", 0.2, 0.5, emit="#FFC83D", emit_strength=1.0), rot=(0.3, 0, 0))
    join([top, bot, inner, ring], "crystal")
    save("crystal")
    # pedestal do cristal
    reset()
    ped = cyl("ped", (0, 0, 0.1), 0.45, 0.2, mat("ped_stone", "#F4E3C3", 0.5), 8, bevel=0.03)
    for p in ped.data.polygons:
        p.use_smooth = False
    trim = torus("ped_trim", (0, 0, 0.2), 0.42, 0.03, gold(), seg=8)
    gems = [sphere("gem", (math.cos(a) * 0.45, math.sin(a) * 0.45, 0.1), 0.05, (1, 1, 1), mat("gem_" + str(i), ["#FF4A5A", "#2F7BFF", "#2DBE6C", "#FFC83D"][i % 4], 0.1, emit=["#FF4A5A", "#2F7BFF", "#2DBE6C", "#FFC83D"][i % 4], emit_strength=0.8), 10, 8)
            for i, a in enumerate([k * math.pi / 4 for k in range(8)])]
    join([ped, trim] + gems, "crystal_pedestal")
    save("crystal_pedestal")


def coin():
    reset()
    c = cyl("coin", (0, 0, 0), 0.25, 0.06, gold(), 32, rot=(math.pi / 2, 0, 0))
    r1 = torus("r1", (0, 0.032, 0), 0.19, 0.018, mat("gold_dark", "#E09A1F", 0.3, 0.8), rot=(math.pi / 2, 0, 0))
    r2 = torus("r2", (0, -0.032, 0), 0.19, 0.018, mat("gold_dark", "#E09A1F", 0.3, 0.8), rot=(math.pi / 2, 0, 0))
    st = extrude_shape("star", star_points(5, 0.1, 0.045), 0.08, loc=(0, 0.04, 0), material=mat("gold_dark", "#E09A1F", 0.3, 0.8), rot=(math.pi / 2, 0, 0))
    join([c, r1, r2, st], "coin")
    save("coin")


def pedestal():
    reset()
    base = cyl("pbase", (0, 0, 0.04), 0.3, 0.08, mat("pedestal_white", "#FFFFFF", 0.3), 40, bevel=0.025)
    ring = cyl("pring", (0, 0, 0.085), 0.27, 0.012, mat("pedestal_color", "#FF4A5A", 0.3), 40)
    join([base, ring], "pedestal")
    save("pedestal")


def arrow():
    reset()
    m = mat("arrow", "#FFB23F", 0.3, emit="#FF8A2B", emit_strength=0.5)
    a = extrude_shape("arrow", [(-0.12, -0.3), (0.12, -0.3), (0.12, 0.05), (0.26, 0.05), (0, 0.35), (-0.26, 0.05), (-0.12, 0.05)], 0.08, material=m, bevel=0.02)
    save("arrow")


def path_dot():
    reset()
    cyl("dot", (0, 0, 0.02), 0.07, 0.04, mat("dot", "#FFF6E5", 0.4), 12)
    save("path_dot")


def shop_building():
    reset()
    wood = mat("shop_wood", "#B87A4B", 0.6)
    roof_a = mat("awning_a", "#2ED3C6", 0.5)
    roof_b = mat("awning_b", "#FFFFFF", 0.5)
    parts = [box("counter", (0, 0, 0.35), (1.2, 0.6, 0.7), wood, 0.05)]
    parts.append(box("counter_top", (0, 0.05, 0.72), (1.3, 0.7, 0.06), mat("shop_top", "#E8C27A", 0.5), 0.02))
    for x in (-0.55, 0.55):
        parts.append(cyl("post", (x, -0.25, 1.0), 0.04, 1.3, wood, 12))
    for i in range(6):
        parts.append(box("stripe", (-0.55 + i * 0.22, 0.05, 1.62), (0.22, 0.9, 0.05), roof_a if i % 2 == 0 else roof_b, 0.01, rot=(math.radians(-18), 0, 0)))
    for i in range(6):
        parts.append(sphere("scallop", (-0.55 + i * 0.22, 0.48, 1.48), 0.11, (1, 0.4, 0.6), roof_a if i % 2 == 0 else roof_b, 12, 8))
    parts.append(box("sign", (0, 0.42, 1.95), (0.7, 0.06, 0.28), mat("sign", "#FFF6E5"), 0.04))
    parts.append(text_mesh("sign_t", "LOJA", (0, 0.46, 1.95), 0.2, 0.02, mat("icon_dark", "#3B2A4A"), rot=(math.pi / 2, 0, math.pi)))
    for i, col in enumerate(("#2F7BFF", "#FFC83D", "#8A4FFF")):
        parts.append(box("goods", (-0.35 + i * 0.35, 0.05, 0.85), (0.18, 0.18, 0.18), mat("goods" + str(i), col, 0.3), 0.04))
    join(parts, "shop")
    save("shop_building")


def bank_building():
    reset()
    stone = mat("bank_stone", "#F1E6D2", 0.5)
    parts = [box("base", (0, 0, 0.1), (1.4, 1.0, 0.2), stone, 0.04)]
    for x in (-0.5, -0.17, 0.17, 0.5):
        parts.append(cyl("col", (x, 0.3, 0.7), 0.08, 1.0, stone, 16))
    parts.append(box("body", (0, -0.1, 0.7), (1.1, 0.5, 1.0), mat("bank_wall", "#E8C27A", 0.5), 0.04))
    parts.append(extrude_shape("roof", [(-0.8, 0), (0.8, 0), (0, 0.45)], 0.9, loc=(0, -0.55, 1.2), material=mat("bank_roof", "#B88A2B", 0.4, 0.3), rot=(math.pi / 2, 0, 0)))
    parts.append(cyl("coin_sign", (0, 0.36, 1.4), 0.18, 0.05, gold(), 24, rot=(math.pi / 2, 0, 0)))
    join(parts, "bank")
    save("bank_building")


# ------------------------------------------------------------ itens
def items():
    defs = {
        "dado_duplo": lambda: [box("d1", (-0.16, 0, 0.15), (0.28, 0.28, 0.28), mat("idice_b", "#2F7BFF", 0.3), 0.06), box("d2", (0.16, 0, 0.2), (0.28, 0.28, 0.28), mat("idice_w", "#FFF6E5", 0.3), 0.06)],
        "dado_triplo": lambda: [box("d1", (-0.2, 0, 0.14), (0.26, 0.26, 0.26), mat("idice_g", "#FFC83D", 0.3, 0.4), 0.06), box("d2", (0.2, 0, 0.14), (0.26, 0.26, 0.26), mat("idice_g", "#FFC83D", 0.3, 0.4), 0.06), box("d3", (0, 0, 0.38), (0.26, 0.26, 0.26), mat("idice_w", "#FFF6E5", 0.3), 0.06)],
        "mini_dado": lambda: [box("d", (0, 0, 0.12), (0.2, 0.2, 0.2), mat("idice_c", "#8FD8FF", 0.3), 0.05)],
        "bussola": lambda: [cyl("case", (0, 0, 0.2), 0.22, 0.06, gold(), 32, rot=(math.pi / 2, 0, 0)), cyl("face", (0, -0.035, 0.2), 0.18, 0.01, mat("compass_face", "#FFF6E5"), 32, rot=(math.pi / 2, 0, 0)), cone("needle", (0, -0.045, 0.27), 0.03, 0.0, 0.14, mat("needle_r", "#FF4A5A"), 4, rot=(0, 0, 0))],
        "escudo": lambda: [sphere("bubble", (0, 0, 0.25), 0.25, (1, 1, 1), mat("bubble", "#7DF9FF", 0.05, emit="#4FF0FF", emit_strength=0.5, alpha=0.5), 24, 16), sphere("shine", (0.08, -0.15, 0.36), 0.05, (1, 0.5, 1), mat("shine_w", "#FFFFFF", 0.1, emit="#FFFFFF", emit_strength=1), 10, 8)],
        "portal": lambda: [torus("ring", (0, 0, 0.25), 0.2, 0.05, mat("portal_ring", "#8A4FFF", 0.3, 0.3), rot=(math.pi / 2, 0, 0)), cyl("void", (0, 0, 0.25), 0.17, 0.02, mat("portal_void", "#C9A8FF", 0.1, emit="#B07CFF", emit_strength=2.0), 24, rot=(math.pi / 2, 0, 0))],
        "ima": lambda: [torus("mag", (0, 0, 0.22), 0.16, 0.06, mat("magnet", "#FFB23F", 0.3, 0.6), rot=(math.pi / 2, 0, 0)), box("tip1", (-0.16, 0, 0.08), (0.12, 0.13, 0.1), mat("mag_tip", "#E8E8F0", 0.2, 0.8), 0.02), box("tip2", (0.16, 0, 0.08), (0.12, 0.13, 0.1), mat("mag_tip", "#E8E8F0", 0.2, 0.8), 0.02)],
        "balao_chave": lambda: [sphere("balloon", (0, 0, 0.38), 0.2, (1, 1, 1.15), mat("balloon_r", "#FF4A5A", 0.25), 20, 14), tube("string", [(0, 0, 0.15), (0.03, 0, 0.05), (0, 0, -0.05)], 0.008, mat("string", "#FFFFFF")), torus("key_ring", (0, 0, -0.08), 0.05, 0.015, gold()), box("key_shaft", (0, 0, -0.2), (0.03, 0.03, 0.16), gold(), 0.005)],
        "sino": lambda: [cone("bell", (0, 0, 0.22), 0.22, 0.08, 0.3, mat("bell_gold", "#FFE94A", 0.2, 0.9), 32), sphere("bell_top", (0, 0, 0.4), 0.08, (1, 1, 1), mat("bell_gold", "#FFE94A", 0.2, 0.9), 16, 10), sphere("clapper", (0, 0, 0.05), 0.05, (1, 1, 1), mat("bell_dark", "#B88A2B", 0.3, 0.8), 12, 8)],
    }
    for k, fn in defs.items():
        reset()
        join(fn(), "item_" + k)
        save("item_" + k, "items")


if __name__ == "__main__":
    for t in SPACE_COLORS:
        space(t)
    dice(); crystal(); coin(); pedestal(); arrow(); path_dot(); shop_building(); bank_building(); items()
