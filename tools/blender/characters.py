"""Personagens do Festival dos Mundos (modelados por codigo, rig e animacoes).

Uso: blender -b -P tools/blender/characters.py -- [id ...]
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import bpy
from lib import *

BONES = [
    ("root", (0, 0, 0), 0.1, None),
    ("hips", (0, 0, 0.30), 0.1, "root"),
    ("spine", (0, 0, 0.40), 0.15, "hips"),
    ("head", (0, 0, 0.60), 0.25, "spine"),
    ("arm_L", (-0.19, 0, 0.55), 0.08, "spine"),
    ("arm_R", (0.19, 0, 0.55), 0.08, "spine"),
    ("leg_L", (-0.09, 0, 0.28), 0.08, "hips"),
    ("leg_R", (0.09, 0, 0.28), 0.08, "hips"),
    ("tail", (0, -0.17, 0.33), 0.1, "hips"),
    ("ear_L", (-0.14, 0, 1.00), 0.08, "head"),
    ("ear_R", (0.14, 0, 1.00), 0.08, "head"),
    ("acc", (0, -0.15, 0.50), 0.1, "spine"),
]


# ------------------------------------------------------------ partes base
def base_body(c, P):
    body = mat(c["id"] + "_body", c["body"], 0.5)
    belly = mat(c["id"] + "_belly", c["belly"], 0.6)
    limb = mat(c["id"] + "_limb", c.get("limb", c["body"]), 0.5)
    foot = mat(c["id"] + "_foot", c.get("foot", c.get("limb", c["body"])), 0.45)
    eye = mat("eye_black", "#1B1426", 0.15)
    shine = mat("eye_shine", "#FFFFFF", 0.1, emit="#FFFFFF", emit_strength=0.6)
    blush = mat("blush", "#FF8FA3", 0.7)
    mouth = mat("mouth", "#5A2233", 0.6)

    hs = c.get("head_scale", (1, 0.95, 0.92))
    hr = c.get("head_r", 0.30)
    hz = 0.84
    if not c.get("no_head"):
        P["head"] += [sphere("head", (0, 0, hz), hr, hs, body, 32, 20)]
    if c.get("face_patch"):
        P["head"] += [sphere("face", (0, 0.07, hz - 0.04), hr * 0.86, (0.92, 0.85, 0.8), mat(c["id"] + "_face", c["face_patch"], 0.6), 28, 16)]
    if not c.get("no_eyes"):
        ey = hr * hs[1] * 0.86
        for s in (-1, 1):
            P["head"] += [sphere("eye", (s * 0.105, ey, hz + 0.02), 0.052, (1, 0.55, 1.3), eye, 16, 12)]
            P["head"] += [sphere("shine", (s * 0.105 + 0.017, ey + 0.03, hz + 0.06), 0.017, (1, 1, 1), shine, 10, 8)]
            if not c.get("no_blush"):
                P["head"] += [sphere("blush", (s * 0.18, ey - 0.06, hz - 0.07), 0.04, (1, 0.35, 0.6), blush, 12, 8)]
        if not c.get("no_mouth"):
            P["head"] += [sphere("mouth", (0, ey + 0.015, hz - 0.085), 0.035, (1.0, 0.4, 0.45), mouth, 12, 8)]

    if not c.get("no_body"):
        P["spine"] += [sphere("torso", (0, 0, 0.44), 1, c.get("torso", (0.2, 0.18, 0.21)), body, 24, 16)]
        P["spine"] += [sphere("belly", (0, 0.1, 0.42), 1, (0.14, 0.1, 0.15), belly, 20, 12)]
    if not c.get("no_legs"):
        for s, b in ((-1, "leg_L"), (1, "leg_R")):
            P[b] += [cyl("leg", (s * 0.09, 0, 0.18), 0.055, 0.2, limb, 16)]
            P[b] += [sphere("foot", (s * 0.09, 0.035, 0.05), 1, (0.075, 0.11, 0.055), foot, 16, 10)]
    if not c.get("no_arms"):
        hand = mat(c["id"] + "_hand", c.get("hand", c.get("limb", c["body"])), 0.5)
        for s, b in ((-1, "arm_L"), (1, "arm_R")):
            P[b] += [tube("arm", [(s * 0.19, 0, 0.55), (s * 0.25, 0.01, 0.45), (s * 0.27, 0.02, 0.37)], 0.045, limb)]
            P[b] += [sphere("hand", (s * 0.275, 0.025, 0.34), 0.058, (1, 1, 1), hand, 16, 10)]


# ------------------------------------------------------------ personagens
def pipa(c, P):  # raposinha aviadora
    cream = mat("pipa_cream", "#FFF1DC", 0.6)
    dark = mat("pipa_dark", "#3A2418", 0.5)
    for s, b in ((-1, "ear_L"), (1, "ear_R")):
        P[b] += [cone("ear", (s * 0.15, -0.02, 1.08), 0.09, 0.0, 0.2, mat("pipa_body", c["body"]), 4, rot=(0, s * -0.35, math.pi / 4), scale=(1, 0.55, 1))]
        P[b] += [cone("ear_in", (s * 0.15, 0.015, 1.07), 0.05, 0.0, 0.13, cream, 4, rot=(0, s * -0.35, math.pi / 4), scale=(1, 0.4, 1))]
    P["head"] += [sphere("snout", (0, 0.25, 0.77), 1, (0.11, 0.1, 0.08), cream, 20, 12)]
    P["head"] += [sphere("nose", (0, 0.35, 0.79), 0.03, (1.2, 0.9, 0.9), dark, 12, 8)]
    # oculos de aviador na testa
    leather = mat("pipa_leather", "#7A4A2A", 0.6)
    brass = mat("brass", "#E5B54A", 0.3, 0.8)
    lens = mat("lens_blue", "#8FD8FF", 0.05, emit="#5FB8FF", emit_strength=0.4)
    P["head"] += [torus("strap", (0, 0, 0.99), 0.262, 0.022, leather, rot=(math.radians(-18), 0, 0), scale=(1, 0.95, 0.5))]
    for s in (-1, 1):
        P["head"] += [torus("goggle", (s * 0.085, 0.235, 1.03), 0.055, 0.016, brass, rot=(math.radians(70), 0, 0))]
        P["head"] += [sphere("glens", (s * 0.085, 0.24, 1.03), 0.05, (1, 0.4, 1), lens, 16, 8, rot=(math.radians(-20), 0, 0))]
    # cachecol
    scarf = mat("pipa_scarf", "#E8394A", 0.7)
    P["spine"] += [torus("scarf", (0, 0, 0.6), 0.15, 0.05, scarf, scale=(1, 0.95, 0.8))]
    P["spine"] += [tube("scarf_tail", [(0.08, -0.12, 0.6), (0.14, -0.22, 0.52), (0.2, -0.3, 0.5)], 0.035, scarf)]
    # cauda peluda com ponta branca
    P["tail"] += [sphere("tail", (0, -0.3, 0.42), 1, (0.09, 0.2, 0.09), mat("pipa_body", c["body"]), 20, 12, rot=(math.radians(-35), 0, 0))]
    P["tail"] += [sphere("tail_tip", (0, -0.45, 0.53), 1, (0.075, 0.09, 0.075), cream, 16, 10)]


def brasa(c, P):  # salamandra cozinheira
    white = mat("chef_white", "#FFFFFF", 0.7)
    for s, b in ((-1, "ear_L"), (1, "ear_R")):
        for i, a in enumerate((-0.3, 0.1, 0.5)):
            P[b] += [cone("frill", (s * 0.27, -0.02, 0.8 + a * 0.12), 0.05, 0.0, 0.16, mat("brasa_frill", "#FFB23F", 0.5), 12, rot=(0, s * math.radians(80 - i * 25), 0))]
    P["head"] += [cyl("hat_band", (0, 0, 1.05), 0.17, 0.1, white, 24)]
    P["head"] += [sphere("hat_puff", (0, 0, 1.17), 1, (0.22, 0.2, 0.13), white, 20, 12)]
    for s in (-1, 1):
        P["head"] += [sphere("hat_puff2", (s * 0.11, 0, 1.15), 0.11, (1, 1, 1), white, 16, 10)]
    P["spine"] += [box("apron", (0, 0.17, 0.38), (0.26, 0.04, 0.24), white, 0.02)]
    P["spine"] += [box("apron_pocket", (0, 0.195, 0.33), (0.12, 0.02, 0.06), mat("brasa_pocket", "#FF6B5A"), 0.01)]
    P["tail"] += [tube("tail", [(0, -0.15, 0.32), (0, -0.32, 0.25), (0.06, -0.46, 0.2), (0.14, -0.55, 0.22)], 0.055, mat("brasa_body", c["body"]))]
    for i in range(3):
        P["spine"] += [sphere("spot", (0.12 - i * 0.1, -0.15, 0.5 - i * 0.05), 0.035, (1, 0.5, 1), mat("brasa_spot", "#FFB23F"), 12, 8)]


def lume(c, P):  # vagalume inventor
    glow = mat("lume_glow", "#FFF59A", 0.3, emit="#FFE94A", emit_strength=3.0)
    dark = mat("lume_dark", "#2E2A3A", 0.5)
    for s, b in ((-1, "ear_L"), (1, "ear_R")):
        P[b] += [tube("antenna", [(s * 0.08, 0.05, 1.08), (s * 0.13, 0.08, 1.2), (s * 0.2, 0.12, 1.27)], 0.014, dark)]
        P[b] += [sphere("ant_tip", (s * 0.2, 0.12, 1.28), 0.04, (1, 1, 1), glow, 12, 8)]
    wing = mat("lume_wing", "#D9F4FF", 0.1, alpha=0.55)
    for s in (-1, 1):
        P["acc"] += [sphere("wing", (s * 0.2, -0.24, 0.62), 1, (0.2, 0.02, 0.1), wing, 20, 10, rot=(0, s * math.radians(-30), 0))]
    # mochila de engrenagens
    metal = mat("lume_metal", "#B9C2D0", 0.3, 0.7)
    brass = mat("brass", "#E5B54A", 0.3, 0.8)
    P["acc"] += [box("pack", (0, -0.2, 0.45), (0.24, 0.12, 0.22), mat("lume_pack", "#7A5BD6"), 0.04)]
    for (x, z, r) in ((-0.06, 0.5, 0.075), (0.07, 0.42, 0.06)):
        g = cyl("gear", (x, -0.27, z), r, 0.03, brass, 16, rot=(math.pi / 2, 0, 0))
        teeth = [box("tooth", (x + math.cos(a) * r * 1.15, -0.27, z + math.sin(a) * r * 1.15), (0.025, 0.03, 0.025), brass, 0.005)
                 for a in [i * math.pi / 4 for i in range(8)]]
        P["acc"] += [join([g] + teeth, "gearj")]
    # abdome luminoso
    P["tail"] += [sphere("abdomen", (0, -0.2, 0.3), 1, (0.12, 0.13, 0.11), glow, 20, 12)]
    P["head"] += [torus("goggles_band", (0, 0, 0.98), 0.28, 0.015, dark, rot=(math.radians(-10), 0, 0), scale=(1, 0.95, 0.5))]
    for s in (-1, 1):
        P["head"] += [torus("goggle", (s * 0.085, 0.24, 1.0), 0.05, 0.014, metal, rot=(math.radians(70), 0, 0))]


def nina(c, P):  # polvinha mergulhadora
    body = mat("nina_body", c["body"])
    for i in range(6):
        a = math.radians(-150 + i * 60)
        x, y = math.cos(a) * 0.14, math.sin(a) * 0.14
        bone = "leg_L" if x < -0.03 else ("leg_R" if x > 0.03 else "tail")
        P[bone] += [tube("tentacle", [(x, y, 0.32), (x * 1.6, y * 1.6, 0.16), (x * 2.2, y * 2.0, 0.06), (x * 2.6, y * 2.2, 0.08)], 0.04, body)]
    glass = mat("helmet_glass", "#CFF6FF", 0.05, alpha=0.25)
    brass = mat("brass", "#E5B54A", 0.3, 0.8)
    P["head"] += [sphere("helmet", (0, 0, 0.86), 0.39, (1, 1, 1), glass, 32, 20)]
    P["spine"] += [torus("helmet_ring", (0, 0, 0.55), 0.22, 0.045, brass)]
    for a in range(0, 360, 60):
        r = math.radians(a)
        P["spine"] += [sphere("bolt", (math.cos(r) * 0.22, math.sin(r) * 0.22, 0.58), 0.025, (1, 1, 1), brass, 8, 6)]
    P["acc"] += [cyl("tank", (0, -0.2, 0.42), 0.07, 0.24, mat("nina_tank", "#FF8A3D", 0.35, 0.3), 16, bevel=0.02)]
    for i in range(3):
        P["head"] += [sphere("spot", (0.12 - i * 0.12, -0.12, 1.02 - abs(i - 1) * 0.04), 0.035, (1, 1, 0.5), mat("nina_spot", "#2BB3A6"), 10, 6)]


def tubo(c, P):  # robo-regador
    metal = mat("tubo_metal", c["body"], 0.35, 0.55)
    dark = mat("tubo_dark", "#24433A", 0.4, 0.4)
    screen = mat("tubo_screen", "#163028", 0.2)
    eye = mat("tubo_eye", "#7DF9FF", 0.2, emit="#4FF0FF", emit_strength=2.5)
    P["head"] += [box("rhead", (0, 0, 0.84), (0.5, 0.42, 0.4), metal, 0.1, 4)]
    P["head"] += [box("screen", (0, 0.2, 0.84), (0.38, 0.04, 0.26), screen, 0.04)]
    for s in (-1, 1):
        P["head"] += [box("led_eye", (s * 0.08, 0.225, 0.86), (0.06, 0.02, 0.1), eye, 0.02)]
    P["head"] += [box("led_mouth", (0, 0.225, 0.77), (0.1, 0.02, 0.02), eye, 0.008)]
    # bico de regador
    P["head"] += [tube("spout", [(0.24, 0.0, 0.84), (0.36, 0.06, 0.92), (0.46, 0.12, 1.02)], 0.035, metal)]
    P["head"] += [cone("rose", (0.48, 0.13, 1.05), 0.03, 0.07, 0.06, dark, 16, rot=(math.radians(-30), math.radians(40), 0))]
    P["head"] += [torus("handle", (0, -0.05, 1.07), 0.12, 0.025, dark, rot=(math.pi / 2, 0, 0), scale=(1, 1, 1))]
    P["ear_L"] += [tube("antenna", [(-0.15, 0, 1.04), (-0.17, 0, 1.18)], 0.012, dark)]
    P["ear_L"] += [sphere("ant_ball", (-0.17, 0, 1.2), 0.035, (1, 1, 1), mat("tubo_red", "#FF4A5A", 0.3, emit="#FF4A5A", emit_strength=1.5), 10, 8)]
    P["spine"] += [box("chest_panel", (0, 0.17, 0.44), (0.18, 0.03, 0.12), dark, 0.02)]
    leaf = mat("tubo_leaf", "#6BE05A", 0.6)
    P["acc"] += [cyl("pot", (0, -0.2, 0.52), 0.07, 0.08, mat("tubo_pot", "#D9774A"), 16)]
    P["acc"] += [sphere("leaf1", (0.04, -0.2, 0.62), 1, (0.05, 0.02, 0.08), leaf, 12, 8, rot=(0, 0.6, 0))]
    P["acc"] += [sphere("leaf2", (-0.04, -0.2, 0.63), 1, (0.05, 0.02, 0.08), leaf, 12, 8, rot=(0, -0.6, 0))]


def quartzo(c, P):  # golem de cristal
    crystal = mat("quartzo_crystal", "#E4C9FF", 0.1, 0.1, emit="#B07CFF", emit_strength=0.8)
    stone = mat("quartzo_stone", c["body"], 0.7)
    spots = [((0.0, -0.05, 1.12), (0, 0, 0), 0.08, 0.26), ((0.12, -0.02, 1.07), (0, 0.5, 0), 0.06, 0.18),
             ((-0.13, 0.0, 1.06), (0, -0.55, 0), 0.06, 0.2), ((0.0, -0.18, 1.0), (-0.7, 0, 0), 0.05, 0.16)]
    for loc, rot, r, d in spots:
        P["head"] += [cone("crystal", loc, r, 0.0, d, crystal, 6, rot=rot)]
    for s, b in ((-1, "arm_L"), (1, "arm_R")):
        P[b] += [cone("shoulder_crystal", (s * 0.22, -0.02, 0.62), 0.05, 0.0, 0.16, crystal, 6, rot=(0, s * 0.6, 0))]
    P["spine"] += [cone("chest_gem", (0, 0.19, 0.46), 0.06, 0.0, 0.06, crystal, 6, rot=(-math.pi / 2, 0, 0))]
    P["spine"] += [sphere("rock_chunk", (0.12, -0.08, 0.36), 0.08, (1, 1, 0.8), stone, 8, 6)]


def bento(c, P):  # pinguim carteiro
    beak = mat("bento_beak", "#FFA62B", 0.4)
    P["head"] += [cone("beak", (0, 0.3, 0.8), 0.06, 0.0, 0.12, beak, 16, rot=(-math.pi / 2, 0, 0), scale=(1, 1, 0.7))]
    capm = mat("bento_cap", "#2B4C9B", 0.5)
    P["head"] += [cyl("cap", (0, 0, 1.06), 0.22, 0.12, capm, 24, bevel=0.02)]
    P["head"] += [cyl("visor", (0, 0.15, 1.01), 0.15, 0.02, mat("bento_visor", "#1A2440"), 24, scale=(1, 0.8, 1))]
    P["head"] += [sphere("badge", (0, 0.2, 1.08), 0.035, (1, 0.4, 1), mat("brass", "#E5B54A", 0.3, 0.8), 12, 8)]
    bag = mat("bento_bag", "#A4683C", 0.6)
    P["spine"] += [box("bag", (0.24, 0.02, 0.36), (0.1, 0.2, 0.17), bag, 0.03)]
    P["spine"] += [box("bag_flap", (0.29, 0.02, 0.42), (0.02, 0.2, 0.08), mat("bento_flap", "#7E4E2C"), 0.01)]
    P["spine"] += [box("letter", (0.24, 0.04, 0.47), (0.05, 0.12, 0.06), mat("paper", "#FFFFFF"), 0.005)]
    P["spine"] += [torus("strap", (0.04, 0, 0.5), 0.22, 0.015, bag, rot=(0, math.radians(50), 0), scale=(1, 0.8, 1))]
    P["tail"] += [cone("tail", (0, -0.2, 0.26), 0.06, 0.0, 0.1, mat("bento_body", c["body"]), 12, rot=(math.radians(120), 0, 0))]


def salvia(c, P):  # coruja bibliotecaria
    cream = mat("salvia_cream", "#F4ECD2", 0.6)
    P["head"] += [cone("beak", (0, 0.29, 0.79), 0.035, 0.0, 0.07, mat("salvia_beak", "#E9A23B"), 12, rot=(math.radians(-120), 0, 0))]
    for s in (-1, 1):
        P["head"] += [cyl("eye_disc", (s * 0.105, 0.25, 0.86), 0.09, 0.02, cream, 24, rot=(math.radians(80), 0, 0))]
        P["head"] += [torus("glasses", (s * 0.105, 0.29, 0.86), 0.075, 0.009, mat("brass", "#E5B54A", 0.3, 0.8), rot=(math.radians(80), 0, 0))]
    for s, b in ((-1, "ear_L"), (1, "ear_R")):
        P[b] += [cone("tuft", (s * 0.17, 0.0, 1.07), 0.06, 0.0, 0.16, mat("salvia_body", c["body"]), 8, rot=(0, s * -0.5, 0), scale=(1, 0.5, 1))]
    # cajado-lanterna
    wood = mat("wood", "#8A5A35", 0.7)
    P["arm_R"] += [tube("staff", [(0.3, 0.06, 0.12), (0.3, 0.06, 0.82)], 0.018, wood)]
    P["arm_R"] += [box("lantern", (0.3, 0.06, 0.9), (0.08, 0.08, 0.1), mat("lantern", "#FFE9A0", 0.2, emit="#FFC94A", emit_strength=3), 0.02)]
    P["arm_R"] += [cone("lantern_top", (0.3, 0.06, 0.97), 0.06, 0.0, 0.05, mat("brass", "#E5B54A", 0.3, 0.8), 4, rot=(0, 0, math.pi / 4))]
    P["acc"] += [box("book", (-0.16, -0.12, 0.42), (0.04, 0.14, 0.18), mat("book", "#B8324A"), 0.01)]
    # penas no peito
    for i in range(3):
        P["spine"] += [sphere("feather", (-0.06 + i * 0.06, 0.15, 0.45 - (i % 2) * 0.04), 0.03, (1, 0.4, 1.3), cream, 10, 6)]


def confete(c, P):  # lhama mestre-de-cerimonias (anfitria)
    wool = mat("confete_wool", "#FFF6E8", 0.85)
    for (x, y, z, r) in ((0, -0.05, 1.08, 0.13), (0.1, -0.02, 1.05, 0.1), (-0.1, -0.02, 1.05, 0.1), (0, 0.08, 1.04, 0.09)):
        P["head"] += [sphere("wool", (x, y, z), r, (1, 1, 1), wool, 16, 10)]
    for s, b in ((-1, "ear_L"), (1, "ear_R")):
        P[b] += [sphere("ear", (s * 0.2, -0.02, 1.08), 1, (0.05, 0.035, 0.13), mat("confete_body", c["body"]), 14, 8, rot=(0, s * -0.4, 0))]
    P["head"] += [sphere("snout", (0, 0.24, 0.76), 1, (0.13, 0.11, 0.09), wool, 18, 10)]
    hat = mat("confete_hat", "#E2338C", 0.4)
    P["head"] += [cyl("hat", (0.04, 0, 1.25), 0.11, 0.24, hat, 24, rot=(0, 0.2, 0), bevel=0.01)]
    P["head"] += [cyl("brim", (0.02, 0, 1.14), 0.17, 0.025, hat, 24, rot=(0, 0.2, 0))]
    P["head"] += [cyl("band", (0.03, 0, 1.17), 0.115, 0.05, mat("confete_band", "#FFD23F", 0.4), 24, rot=(0, 0.2, 0))]
    for i, col in enumerate(("#4FC3FF", "#5DE07A", "#FF6B5A", "#B07CFF")):
        a = i * math.pi / 2
        P["head"] += [box("confetti", (0.03 + math.cos(a) * 0.12, math.sin(a) * 0.12, 1.2), (0.03, 0.01, 0.02), mat("cf" + str(i), col), 0.003, rot=(a, a, 0))]
    bow = mat("confete_bow", "#7A3BFF", 0.4)
    for s in (-1, 1):
        P["spine"] += [cone("bow", (s * 0.06, 0.16, 0.6), 0.05, 0.0, 0.1, bow, 12, rot=(0, s * math.pi / 2, 0))]
    P["spine"] += [sphere("knot", (0, 0.17, 0.6), 0.03, (1, 1, 1), bow, 10, 8)]
    P["tail"] += [sphere("tail", (0, -0.22, 0.4), 0.08, (1, 1, 1), wool, 14, 10)]
    P["arm_R"] += [tube("mic", [(0.28, 0.06, 0.32), (0.28, 0.08, 0.46)], 0.016, mat("mic_black", "#222222", 0.3, 0.5))]
    P["arm_R"] += [sphere("mic_head", (0.28, 0.08, 0.49), 0.04, (1, 1, 1), mat("mic_grill", "#C9CED8", 0.3, 0.8), 12, 8)]


def barao(c, P):  # nuvem de tempestade de cartola
    cloud = mat("barao_cloud", c["body"], 0.8)
    for (x, y, z, r) in ((0, 0, 0.6, 0.32), (0.26, 0, 0.52, 0.22), (-0.26, 0, 0.52, 0.22), (0.15, -0.1, 0.38, 0.2),
                         (-0.15, -0.1, 0.38, 0.2), (0, 0.05, 0.36, 0.22), (0.33, -0.05, 0.7, 0.14), (-0.33, -0.05, 0.7, 0.14)):
        P["spine"] += [sphere("puff", (x, y, z), r, (1, 1, 1), cloud, 20, 12)]
    hat = mat("barao_hat", "#1C1726", 0.35)
    P["head"] += [cyl("brim", (0, 0, 1.08), 0.25, 0.03, hat, 32)]
    P["head"] += [cyl("hat", (0, 0, 1.25), 0.16, 0.34, hat, 32, bevel=0.01)]
    P["head"] += [cyl("band", (0, 0, 1.14), 0.165, 0.06, mat("barao_band", "#8A4FFF", 0.4), 32)]
    P["head"] += [torus("monocle", (0.105, 0.29, 0.87), 0.065, 0.012, mat("gold", "#FFC83D", 0.25, 0.9), rot=(math.radians(80), 0, 0))]
    P["head"] += [tube("chain", [(0.165, 0.27, 0.84), (0.22, 0.22, 0.7), (0.24, 0.18, 0.62)], 0.006, mat("gold", "#FFC83D", 0.25, 0.9))]
    brow = mat("barao_brow", "#1C1726")
    for s in (-1, 1):
        P["head"] += [box("brow", (s * 0.105, 0.27, 0.96), (0.12, 0.03, 0.025), brow, 0.01, rot=(0, s * 0.35, 0))]
    P["head"] += [box("mustache", (0, 0.29, 0.76), (0.2, 0.03, 0.04), brow, 0.015)]
    bolt = mat("bolt", "#FFE94A", 0.3, emit="#FFD000", emit_strength=2.5)
    P["acc"] += [extrude_shape("bolt", [(0, 0.2), (0.08, 0.2), (0.03, 0.05), (0.09, 0.05), (-0.04, -0.2), (0.0, -0.02), (-0.06, -0.02)], 0.04,
                               loc=(0.0, -0.3, 0.2), material=bolt, rot=(math.pi / 2, 0, 0))]
    for s in (-1, 1):
        P["leg_L" if s < 0 else "leg_R"] += [sphere("drop", (s * 0.12, 0.0, 0.16), 1, (0.04, 0.04, 0.06), mat("rain", "#8FD8FF", 0.1, alpha=0.8), 10, 8)]


CHARACTERS = {
    "pipa": dict(body="#FF8A2B", belly="#FFF1DC", limb="#3A2418", hand="#FFF1DC", fn=pipa),
    "brasa": dict(body="#FF5E57", belly="#FFD27A", limb="#FF5E57", foot="#E2443F", head_scale=(1.12, 0.95, 0.85), fn=brasa),
    "lume": dict(body="#D7F23A", belly="#FFF59A", limb="#2E2A3A", hand="#D7F23A", fn=lume),
    "nina": dict(body="#2ED3C6", belly="#B6FFF6", no_legs=True, head_r=0.33, head_scale=(1, 0.95, 1.0), fn=nina),
    "tubo": dict(body="#4CC36A", belly="#2F8F4C", limb="#2F8F4C", foot="#24433A", no_eyes=True, no_head=True, torso=(0.19, 0.17, 0.19), fn=tubo),
    "quartzo": dict(body="#A88BEB", belly="#D9CCFF", limb="#8C70D1", torso=(0.23, 0.2, 0.22), head_scale=(1.05, 0.95, 0.85), fn=quartzo),
    "bento": dict(body="#24346B", belly="#FFFFFF", limb="#24346B", foot="#FFA62B", face_patch="#FFFFFF", fn=bento),
    "salvia": dict(body="#7FAF83", belly="#E8E2C4", limb="#5E8C65", foot="#E9A23B", fn=salvia),
    "confete": dict(body="#FFE7CC", belly="#FFF6E8", limb="#E8CDB0", foot="#9C7A5C", fn=confete),
    "barao": dict(body="#5A5873", belly="#5A5873", no_legs=True, no_body=True, no_blush=True, no_mouth=True, hand="#3E3C55", limb="#5A5873", fn=barao),
}


# ------------------------------------------------------------ animacoes
def anims(rig, c):
    A = make_action
    legs = not c.get("no_legs")
    float_ = c["id"] in ("barao", "nina")
    base = 0.06 if c["id"] == "barao" else 0.0

    def R(y):  # deslocamento vertical do root (local Y do osso = Z do mundo)
        return (0, base + y, 0)

    A(rig, "idle", 60, {
        "root": [(0, None, R(0)), (30, None, R(0.03 if float_ else 0.012)), (60, None, R(0))],
        "spine": [(0, (0, 0, 0)), (30, (3, 0, 0)), (60, (0, 0, 0))],
        "head": [(0, (0, 0, -4)), (30, (2, 0, 4)), (60, (0, 0, -4))],
        "arm_L": [(0, (0, 0, -6)), (30, (4, 0, -10)), (60, (0, 0, -6))],
        "arm_R": [(0, (0, 0, 6)), (30, (4, 0, 10)), (60, (0, 0, 6))],
        "ear_L": [(0, (0, 0, 0)), (40, (0, 0, -10)), (46, (0, 0, 4)), (60, (0, 0, 0))],
        "ear_R": [(0, (0, 0, 0)), (40, (0, 0, 10)), (46, (0, 0, -4)), (60, (0, 0, 0))],
        "tail": [(0, (0, -12, 0)), (30, (0, 12, 0)), (60, (0, -12, 0))],
        "acc": [(0, (0, 0, 0)), (30, (-3, 0, 0)), (60, (0, 0, 0))],
    })
    A(rig, "idle_bored", 90, {
        "root": [(0, None, R(0)), (90, None, R(0))],
        "head": [(0, (0, 0, 0)), (20, (-5, 35, 0)), (40, (-5, 35, 0)), (60, (-5, -35, 0)), (80, (-5, -35, 0)), (90, (0, 0, 0))],
        "leg_R": [(0, (0, 0, 0)), (45, (0, 0, 0)), (50, (-15, 0, 0)), (55, (0, 0, 0)), (60, (-15, 0, 0)), (65, (0, 0, 0)), (90, (0, 0, 0))],
        "arm_L": [(0, (0, 0, -8)), (90, (0, 0, -8))],
        "arm_R": [(0, (0, 0, 8)), (90, (0, 0, 8))],
        "tail": [(0, (0, -15, 0)), (45, (0, 15, 0)), (90, (0, -15, 0))],
    })
    for name, n, amp, armamp, lean, bob in (("walk", 24, 28, 24, 4, 0.02), ("run", 16, 45, 55, 14, 0.05)):
        h = n // 2
        q = n // 4
        A(rig, name, n, {
            "root": [(0, None, R(0)), (q, None, R(bob)), (h, None, R(0)), (h + q, None, R(bob)), (n, None, R(0))],
            "spine": [(0, (lean, 0, -3)), (h, (lean, 0, 3)), (n, (lean, 0, -3))],
            "head": [(0, (-lean * 0.5, 0, 3)), (h, (-lean * 0.5, 0, -3)), (n, (-lean * 0.5, 0, 3))],
            "leg_L": [(0, (amp, 0, 0)), (h, (-amp, 0, 0)), (n, (amp, 0, 0))],
            "leg_R": [(0, (-amp, 0, 0)), (h, (amp, 0, 0)), (n, (-amp, 0, 0))],
            "arm_L": [(0, (-armamp, 0, -8)), (h, (armamp, 0, -8)), (n, (-armamp, 0, -8))],
            "arm_R": [(0, (armamp, 0, 8)), (h, (-armamp, 0, 8)), (n, (armamp, 0, 8))],
            "tail": [(0, (0, -20, 0)), (h, (0, 20, 0)), (n, (0, -20, 0))],
            "ear_L": [(0, (-10, 0, 0)), (n, (-10, 0, 0))], "ear_R": [(0, (-10, 0, 0)), (n, (-10, 0, 0))],
        })
    A(rig, "jump", 20, {
        "root": [(0, None, R(0)), (4, None, R(-0.06), (1.08, 0.9, 1.08)), (10, None, R(0.4), (0.95, 1.08, 0.95)), (16, None, R(0.1), (1, 1, 1)), (20, None, R(0), (1, 1, 1))],
        "leg_L": [(0, (0, 0, 0)), (4, (25, 0, 0)), (10, (-15, 0, 0)), (20, (0, 0, 0))],
        "leg_R": [(0, (0, 0, 0)), (4, (25, 0, 0)), (10, (25, 0, 0)), (20, (0, 0, 0))],
        "arm_L": [(0, (0, 0, -5)), (4, (-30, 0, -20)), (10, (0, 0, -150)), (20, (0, 0, -5))],
        "arm_R": [(0, (0, 0, 5)), (4, (-30, 0, 20)), (10, (0, 0, 150)), (20, (0, 0, 5))],
    })
    A(rig, "land", 10, {
        "root": [(0, None, R(0), (1, 1, 1)), (3, None, R(-0.05), (1.12, 0.85, 1.12)), (10, None, R(0), (1, 1, 1))],
        "arm_L": [(0, (0, 0, -30)), (10, (0, 0, -6))], "arm_R": [(0, (0, 0, 30)), (10, (0, 0, 6))],
    })
    A(rig, "roll_dice", 24, {
        "root": [(0, None, R(0)), (5, None, R(-0.07), (1.1, 0.88, 1.1)), (11, None, R(0.45), (0.92, 1.1, 0.92)), (18, None, R(0.15), (1, 1, 1)), (24, None, R(0), (1, 1, 1))],
        "arm_R": [(0, (0, 0, 5)), (5, (-20, 0, 30)), (11, (0, 0, 170)), (16, (0, 0, 150)), (24, (0, 0, 5))],
        "arm_L": [(0, (0, 0, -5)), (5, (-20, 0, -30)), (11, (30, 0, -40)), (24, (0, 0, -5))],
        "leg_L": [(0, (0, 0, 0)), (5, (25, 0, 0)), (11, (-10, 0, 0)), (24, (0, 0, 0))],
        "leg_R": [(0, (0, 0, 0)), (5, (25, 0, 0)), (11, (35, 0, 0)), (24, (0, 0, 0))],
        "head": [(0, (0, 0, 0)), (11, (-20, 0, 0)), (24, (0, 0, 0))],
    })
    A(rig, "celebrate", 40, {
        "root": [(0, None, R(0)), (10, None, R(0.2)), (20, None, R(0)), (30, None, R(0.2)), (40, None, R(0))],
        "arm_L": [(0, (0, 0, -150)), (10, (0, 0, -170)), (20, (0, 0, -140)), (30, (0, 0, -170)), (40, (0, 0, -150))],
        "arm_R": [(0, (0, 0, 150)), (10, (0, 0, 170)), (20, (0, 0, 140)), (30, (0, 0, 170)), (40, (0, 0, 150))],
        "head": [(0, (-10, 0, -8)), (20, (-10, 0, 8)), (40, (-10, 0, -8))],
        "leg_L": [(0, (0, 0, 0)), (10, (-20, 0, 0)), (20, (0, 0, 0)), (30, (-20, 0, 0)), (40, (0, 0, 0))],
        "leg_R": [(0, (0, 0, 0)), (10, (20, 0, 0)), (20, (0, 0, 0)), (30, (20, 0, 0)), (40, (0, 0, 0))],
        "tail": [(0, (0, -25, 0)), (10, (0, 25, 0)), (20, (0, -25, 0)), (30, (0, 25, 0)), (40, (0, -25, 0))],
        "ear_L": [(0, (0, 0, -15)), (20, (0, 0, 10)), (40, (0, 0, -15))], "ear_R": [(0, (0, 0, 15)), (20, (0, 0, -10)), (40, (0, 0, 15))],
    })
    A(rig, "sad", 60, {
        "root": [(0, None, R(-0.01)), (60, None, R(-0.01))],
        "spine": [(0, (12, 0, 0)), (30, (15, 0, 0)), (60, (12, 0, 0))],
        "head": [(0, (25, 0, -5)), (30, (28, 0, 5)), (60, (25, 0, -5))],
        "arm_L": [(0, (25, 0, 10)), (60, (25, 0, 10))], "arm_R": [(0, (25, 0, -10)), (60, (25, 0, -10))],
        "ear_L": [(0, (40, 0, -30)), (60, (40, 0, -30))], "ear_R": [(0, (40, 0, 30)), (60, (40, 0, 30))],
        "tail": [(0, (40, 0, 0)), (60, (40, 0, 0))],
    })
    A(rig, "hit", 16, {
        "root": [(0, None, R(0)), (3, None, R(0.08), (0.9, 1.1, 0.9)), (8, None, R(0), (1.1, 0.9, 1.1)), (16, None, R(0), (1, 1, 1))],
        "spine": [(0, (0, 0, 0)), (3, (-25, 0, 0)), (16, (0, 0, 0))],
        "head": [(0, (0, 0, 0)), (3, (-20, 0, 10)), (16, (0, 0, 0))],
        "arm_L": [(0, (0, 0, -5)), (3, (0, 0, -80)), (16, (0, 0, -5))], "arm_R": [(0, (0, 0, 5)), (3, (0, 0, 80)), (16, (0, 0, 5))],
    }, loop=False)
    A(rig, "victory_pose", 40, {
        "root": [(0, (0, 0, 0), R(0)), (8, (0, 180, 0), R(0.35)), (16, (0, 360, 0), R(0)), (40, (0, 360, 0), R(0))],
        "arm_R": [(0, (0, 0, 5)), (16, (0, 0, 120)), (22, (0, 0, 165)), (40, (0, 0, 160))],
        "arm_L": [(0, (0, 0, -5)), (16, (-30, 0, -60)), (40, (-35, 0, -55))],
        "head": [(0, (0, 0, 0)), (22, (-12, 0, 8)), (40, (-10, 0, 8))],
        "leg_L": [(0, (0, 0, 0)), (22, (0, 0, -12)), (40, (0, 0, -12))],
    })
    A(rig, "defeat", 40, {
        "root": [(0, None, R(0)), (10, None, R(0.05)), (20, None, R(-0.12 if legs else -0.04)), (40, None, R(-0.12 if legs else -0.04))],
        "leg_L": [(0, (0, 0, 0)), (20, (80, 0, -10)), (40, (80, 0, -10))],
        "leg_R": [(0, (0, 0, 0)), (20, (80, 0, 10)), (40, (80, 0, 10))],
        "spine": [(0, (0, 0, 0)), (20, (-10, 0, 0)), (40, (10, 0, 0))],
        "head": [(0, (0, 0, 0)), (20, (20, 0, 0)), (30, (25, 0, 8)), (40, (25, 0, -8))],
        "arm_L": [(0, (0, 0, -5)), (20, (20, 0, -30)), (40, (20, 0, -25))], "arm_R": [(0, (0, 0, 5)), (20, (20, 0, 30)), (40, (20, 0, 25))],
        "ear_L": [(0, (0, 0, 0)), (20, (40, 0, -30)), (40, (40, 0, -30))], "ear_R": [(0, (0, 0, 0)), (20, (40, 0, 30)), (40, (40, 0, 30))],
    })
    A(rig, "wave", 30, {
        "arm_R": [(0, (0, 0, 140)), (8, (0, 20, 160)), (15, (0, -20, 140)), (22, (0, 20, 160)), (30, (0, 0, 140))],
        "head": [(0, (-5, 0, 8)), (30, (-5, 0, 8))],
        "spine": [(0, (0, 0, -4)), (15, (0, 0, -6)), (30, (0, 0, -4))],
        "root": [(0, None, R(0)), (15, None, R(0.02)), (30, None, R(0))],
    })


def build(cid):
    reset()
    c = dict(CHARACTERS[cid])
    c["id"] = cid
    P = {b[0]: [] for b in BONES}
    base_body(c, P)
    c["fn"](c, P)
    rig = armature(cid, BONES)
    bind_rigid(P, rig, cid + "_mesh")
    uv_unwrap_all()
    bpy.context.scene.render.fps = 30
    anims(rig, c)
    export_glb(os.path.join(ASSETS, "characters", cid, cid + ".glb"), animations=True)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for cid in (argv or list(CHARACTERS.keys())):
        build(cid)
