"""Personagens do Festival dos Mundos (modelados por codigo, rig e animacoes).

Uso: blender -b -P tools/blender/characters.py -- [id ...]
     DEBUG_POSE=think:20,taunt:15 NO_EXPORT=1 blender -b -P ... -- pipa   (depuracao)

Rig rigido (cada peca segue 100% um osso, estilo brinquedo), com articulacoes
extras para animacao secundaria: chest, forearm/hand, shin/foot, tail_2, eyes
(piscar = escala), brow, mouth, hat, mais ossos proprios de alguns personagens
(asas da Lume, tentaculos da Nina, nuvens e gotas do Barao, cachecol da Pipa,
bolsa do Bento).

Convencao dos ossos (todos apontam +Z, roll 0; local X = mundo X, local Y =
mundo Z, local Z = mundo -Y; personagem olha para +Y):
  rot X +  : cabeca/tronco inclinam para TRAS; membros pendurados (braco,
             antebraco, perna) vao para FRENTE; pe: ponta para cima.
             cotovelo dobra com X+, joelho dobra com X-.
  rot Z +  : cabeca inclina para a esquerda do personagem (-X); braco_R/perna_R
             abrem para fora (+X); braco_L abre com Z-.
  rot Y +  : torce para a esquerda (olhar para a esquerda).
  loc root : (lado, cima, -frente).  scale Y local = altura.

As animacoes sao autoradas como poses-chave (interpolacao Hermite com tangentes
"clamped", ou linear/ease explicitos) + camadas procedurais periodicas, depois
passam por: pe-no-chao (trava a altura do quadril pela cinematica das pernas),
molas de sobreposicao (orelhas, cauda, chapeu, antebracos, maos, acessorios
atrasam e balancam) e sao "assadas" quadro a quadro (loops fecham sem emenda).
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import bpy
from mathutils import Vector
from lib import *

ROT, LOC, SCL = 0, 1, 2

# ------------------------------------------------------------ rig
BASE_BONES = [  # nome, cabeca, pai
    ("root", (0, 0, 0), None),
    ("hips", (0, 0, 0.30), "root"),
    ("spine", (0, 0, 0.40), "hips"),
    ("chest", (0, 0, 0.52), "spine"),
    ("head", (0, 0, 0.60), "chest"),
    ("eyes", (0, 0.20, 0.86), "head"),
    ("brow", (0, 0.25, 0.96), "head"),
    ("mouth", (0, 0.27, 0.76), "head"),
    ("hat", (0, 0, 1.0), "head"),
    ("ear_L", (-0.14, 0, 1.00), "head"),
    ("ear_R", (0.14, 0, 1.00), "head"),
    ("arm_L", (-0.19, 0, 0.55), "chest"),
    ("forearm_L", (-0.235, 0.005, 0.46), "arm_L"),
    ("hand_L", (-0.27, 0.02, 0.37), "forearm_L"),
    ("arm_R", (0.19, 0, 0.55), "chest"),
    ("forearm_R", (0.235, 0.005, 0.46), "arm_R"),
    ("hand_R", (0.27, 0.02, 0.37), "forearm_R"),
    ("leg_L", (-0.09, 0, 0.28), "hips"),
    ("shin_L", (-0.09, 0, 0.18), "leg_L"),
    ("foot_L", (-0.09, 0, 0.09), "shin_L"),
    ("leg_R", (0.09, 0, 0.28), "hips"),
    ("shin_R", (0.09, 0, 0.18), "leg_R"),
    ("foot_R", (0.09, 0, 0.09), "shin_R"),
    ("tail", (0, -0.17, 0.33), "hips"),
    ("tail_2", (0, -0.40, 0.49), "tail"),
    ("acc", (0, -0.15, 0.50), "chest"),
]

NINA_TENT = [math.radians(-150 + i * 60) for i in range(6)]


def rig_bones(c):
    pos = dict(c.get("bone_pos", {}))
    out = []
    ox, oy, oz = c.get("arm_off", (0, 0, 0))
    for name, head, parent in BASE_BONES:
        if name.split("_")[0] in ("arm", "forearm", "hand"):
            sg = -1 if name.endswith("_L") else 1
            head = (head[0] + sg * ox, head[1] + oy, head[2] + oz)
        out.append((name, pos.get(name, head), parent, None))
    for e in c.get("extra", []):
        out.append(e if len(e) == 4 else (e[0], e[1], e[2], None))
    return out


def build_rig(name, bones):
    """bones: (nome, cabeca, pai, cauda|None). Sem cauda: aponta +Z, roll 0."""
    arm = bpy.data.armatures.new(name + "_rig")
    ob = bpy.data.objects.new(name + "_rig", arm)
    bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    for bname, head, parent, tail in bones:
        b = arm.edit_bones.new(bname)
        b.head = head
        if tail is None:
            b.tail = (head[0], head[1], head[2] + 0.08)
            b.roll = 0
        else:
            b.tail = tail
            b.align_roll(Vector((0, 0, 1)))
        if parent:
            b.parent = arm.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in ob.pose.bones:
        pb.rotation_mode = "XYZ"
    return ob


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
            P["eyes"] += [sphere("eye", (s * 0.105, ey, hz + 0.02), 0.052, (1, 0.55, 1.3), eye, 16, 12)]
            P["eyes"] += [sphere("shine", (s * 0.105 + 0.017, ey + 0.03, hz + 0.06), 0.017, (1, 1, 1), shine, 10, 8)]
            if not c.get("no_blush"):
                P["head"] += [sphere("blush", (s * 0.18, ey - 0.06, hz - 0.07), 0.04, (1, 0.35, 0.6), blush, 12, 8)]
        if not c.get("no_mouth"):
            P["mouth"] += [sphere("mouth", (0, ey + 0.015, hz - 0.085), 0.035, (1.0, 0.4, 0.45), mouth, 12, 8)]

    if not c.get("no_body"):
        P["spine"] += [sphere("torso", (0, 0, 0.44), 1, c.get("torso", (0.2, 0.18, 0.21)), body, 24, 16)]
        P["spine"] += [sphere("belly", (0, 0.1, 0.42), 1, (0.14, 0.1, 0.15), belly, 20, 12)]
    if not c.get("no_legs"):
        for s, sd in ((-1, "L"), (1, "R")):
            x = s * 0.09
            P["leg_" + sd] += [cyl("thigh", (x, 0, 0.235), 0.055, 0.11, limb, 16)]
            P["shin_" + sd] += [sphere("knee", (x, 0, 0.18), 0.055, (1, 1, 1), limb, 16, 10)]
            P["shin_" + sd] += [cyl("shin", (x, 0, 0.135), 0.052, 0.1, limb, 16)]
            P["foot_" + sd] += [sphere("foot", (x, 0.035, 0.05), 1, (0.075, 0.11, 0.055), foot, 16, 10)]
    if not c.get("no_arms"):
        hand = mat(c["id"] + "_hand", c.get("hand", c.get("limb", c["body"])), 0.5)
        for s, sd in ((-1, "L"), (1, "R")):
            ox, oy, oz = c.get("arm_off", (0, 0, 0))
            o = lambda p: (p[0] + s * ox, p[1] + oy, p[2] + oz)
            sh, el, wr = o((s * 0.19, 0, 0.55)), o((s * 0.235, 0.005, 0.46)), o((s * 0.27, 0.02, 0.37))
            P["arm_" + sd] += [sphere("shoulder", sh, 0.047, (1, 1, 1), limb, 12, 8)]
            P["arm_" + sd] += [tube("arm", [sh, el], 0.045, limb)]
            P["forearm_" + sd] += [sphere("elbow", el, 0.045, (1, 1, 1), limb, 12, 8)]
            P["forearm_" + sd] += [tube("forearm", [el, wr], 0.043, limb)]
            P["hand_" + sd] += [sphere("hand", o((s * 0.275, 0.025, 0.34)), 0.058, (1, 1, 1), hand, 16, 10)]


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
    # cachecol (a ponta solta tem osso proprio e tremula)
    scarf = mat("pipa_scarf", "#E8394A", 0.7)
    P["chest"] += [torus("scarf", (0, 0, 0.6), 0.15, 0.05, scarf, scale=(1, 0.95, 0.8))]
    P["scarf"] += [tube("scarf_tail", [(0.08, -0.12, 0.6), (0.14, -0.22, 0.52), (0.2, -0.3, 0.5)], 0.035, scarf)]
    # cauda peluda com ponta branca
    P["tail"] += [sphere("tail", (0, -0.3, 0.42), 1, (0.09, 0.2, 0.09), mat("pipa_body", c["body"]), 20, 12, rot=(math.radians(-35), 0, 0))]
    P["tail_2"] += [sphere("tail_tip", (0, -0.45, 0.53), 1, (0.075, 0.09, 0.075), cream, 16, 10)]


def brasa(c, P):  # salamandra cozinheira
    white = mat("chef_white", "#FFFFFF", 0.7)
    for s, b in ((-1, "ear_L"), (1, "ear_R")):
        for i, a in enumerate((-0.3, 0.1, 0.5)):
            P[b] += [cone("frill", (s * 0.27, -0.02, 0.8 + a * 0.12), 0.05, 0.0, 0.16, mat("brasa_frill", "#FFB23F", 0.5), 12, rot=(0, s * math.radians(80 - i * 25), 0))]
    P["hat"] += [cyl("hat_band", (0, 0, 1.05), 0.17, 0.1, white, 24)]
    P["hat"] += [sphere("hat_puff", (0, 0, 1.17), 1, (0.22, 0.2, 0.13), white, 20, 12)]
    for s in (-1, 1):
        P["hat"] += [sphere("hat_puff2", (s * 0.11, 0, 1.15), 0.11, (1, 1, 1), white, 16, 10)]
    P["spine"] += [box("apron", (0, 0.17, 0.38), (0.26, 0.04, 0.24), white, 0.02)]
    P["spine"] += [box("apron_pocket", (0, 0.195, 0.33), (0.12, 0.02, 0.06), mat("brasa_pocket", "#FF6B5A"), 0.01)]
    tb = mat("brasa_body", c["body"])
    P["tail"] += [tube("tail", [(0, -0.15, 0.32), (0, -0.32, 0.25)], 0.055, tb)]
    P["tail_2"] += [sphere("tail_joint", (0, -0.32, 0.25), 0.055, (1, 1, 1), tb, 12, 8)]
    P["tail_2"] += [tube("tail2", [(0, -0.32, 0.25), (0.06, -0.46, 0.2), (0.14, -0.55, 0.22)], 0.05, tb)]
    for i in range(3):
        P["spine"] += [sphere("spot", (0.12 - i * 0.1, -0.15, 0.5 - i * 0.05), 0.035, (1, 0.5, 1), mat("brasa_spot", "#FFB23F"), 12, 8)]


def lume(c, P):  # vagalume inventor
    glow = mat("lume_glow", "#FFF59A", 0.3, emit="#FFE94A", emit_strength=3.0)
    dark = mat("lume_dark", "#2E2A3A", 0.5)
    for s, b in ((-1, "ear_L"), (1, "ear_R")):
        P[b] += [tube("antenna", [(s * 0.08, 0.05, 1.08), (s * 0.13, 0.08, 1.2), (s * 0.2, 0.12, 1.27)], 0.014, dark)]
        P[b] += [sphere("ant_tip", (s * 0.2, 0.12, 1.28), 0.04, (1, 1, 1), glow, 12, 8)]
    wing = mat("lume_wing", "#D9F4FF", 0.1, alpha=0.55)
    for s, b in ((-1, "wing_L"), (1, "wing_R")):
        P[b] += [sphere("wing", (s * 0.2, -0.24, 0.62), 1, (0.2, 0.02, 0.1), wing, 20, 10, rot=(0, s * math.radians(-30), 0))]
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
    for i, a in enumerate(NINA_TENT):
        x, y = math.cos(a) * 0.14, math.sin(a) * 0.14
        p0, p1, p2, p3 = (x, y, 0.32), (x * 1.6, y * 1.6, 0.16), (x * 2.2, y * 2.0, 0.06), (x * 2.6, y * 2.2, 0.08)
        P["tent%d" % i] += [tube("tentacle", [p0, p1], 0.042, body)]
        P["tent%db" % i] += [sphere("tjoint", p1, 0.041, (1, 1, 1), body, 12, 8)]
        P["tent%db" % i] += [tube("tentacle2", [p1, p2, p3], 0.038, body)]
    glass = mat("helmet_glass", "#CFF6FF", 0.05, alpha=0.25)
    brass = mat("brass", "#E5B54A", 0.3, 0.8)
    P["head"] += [sphere("helmet", (0, 0, 0.86), 0.39, (1, 1, 1), glass, 32, 20)]
    P["chest"] += [torus("helmet_ring", (0, 0, 0.55), 0.22, 0.045, brass)]
    for a in range(0, 360, 60):
        r = math.radians(a)
        P["chest"] += [sphere("bolt", (math.cos(r) * 0.22, math.sin(r) * 0.22, 0.58), 0.025, (1, 1, 1), brass, 8, 6)]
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
        P["eyes"] += [box("led_eye", (s * 0.08, 0.225, 0.86), (0.06, 0.02, 0.1), eye, 0.02)]
    P["mouth"] += [box("led_mouth", (0, 0.225, 0.77), (0.1, 0.02, 0.02), eye, 0.008)]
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
    P["hat"] += [cyl("cap", (0, 0, 1.06), 0.22, 0.12, capm, 24, bevel=0.02)]
    P["hat"] += [cyl("visor", (0, 0.15, 1.01), 0.15, 0.02, mat("bento_visor", "#1A2440"), 24, scale=(1, 0.8, 1))]
    P["hat"] += [sphere("badge", (0, 0.2, 1.08), 0.035, (1, 0.4, 1), mat("brass", "#E5B54A", 0.3, 0.8), 12, 8)]
    bag = mat("bento_bag", "#A4683C", 0.6)
    P["bag"] += [box("bag", (0.24, 0.02, 0.36), (0.1, 0.2, 0.17), bag, 0.03)]
    P["bag"] += [box("bag_flap", (0.29, 0.02, 0.42), (0.02, 0.2, 0.08), mat("bento_flap", "#7E4E2C"), 0.01)]
    P["bag"] += [box("letter", (0.24, 0.04, 0.47), (0.05, 0.12, 0.06), mat("paper", "#FFFFFF"), 0.005)]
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
    # cajado-lanterna (na mao direita; a animacao o mantem em pe)
    wood = mat("wood", "#8A5A35", 0.7)
    P["hand_R"] += [tube("staff", [(0.3, 0.06, 0.12), (0.3, 0.06, 0.82)], 0.018, wood)]
    P["hand_R"] += [box("lantern", (0.3, 0.06, 0.9), (0.08, 0.08, 0.1), mat("lantern", "#FFE9A0", 0.2, emit="#FFC94A", emit_strength=3), 0.02)]
    P["hand_R"] += [cone("lantern_top", (0.3, 0.06, 0.97), 0.06, 0.0, 0.05, mat("brass", "#E5B54A", 0.3, 0.8), 4, rot=(0, 0, math.pi / 4))]
    P["acc"] += [box("book", (-0.16, -0.12, 0.42), (0.04, 0.14, 0.18), mat("book", "#B8324A"), 0.01)]
    # penas no peito
    for i in range(3):
        P["spine"] += [sphere("feather", (-0.06 + i * 0.06, 0.15, 0.45 - (i % 2) * 0.04), 0.03, (1, 0.4, 1.3), cream, 10, 6)]


def confete(c, P):  # lhama mestre-de-cerimonias (anfitria)
    wool = mat("confete_wool", "#FFF6E8", 0.85)
    for (x, y, z, r) in ((0, -0.05, 1.08, 0.13), (0.1, -0.02, 1.05, 0.1), (-0.1, -0.02, 1.05, 0.1), (0, 0.08, 1.04, 0.09)):
        P["hat"] += [sphere("wool", (x, y, z), r, (1, 1, 1), wool, 16, 10)]
    for s, b in ((-1, "ear_L"), (1, "ear_R")):
        P[b] += [sphere("ear", (s * 0.2, -0.02, 1.08), 1, (0.05, 0.035, 0.13), mat("confete_body", c["body"]), 14, 8, rot=(0, s * -0.4, 0))]
    P["head"] += [sphere("snout", (0, 0.24, 0.76), 1, (0.13, 0.11, 0.09), wool, 18, 10)]
    hat = mat("confete_hat", "#E2338C", 0.4)
    P["hat"] += [cyl("hat", (0.04, 0, 1.25), 0.11, 0.24, hat, 24, rot=(0, 0.2, 0), bevel=0.01)]
    P["hat"] += [cyl("brim", (0.02, 0, 1.14), 0.17, 0.025, hat, 24, rot=(0, 0.2, 0))]
    P["hat"] += [cyl("band", (0.03, 0, 1.17), 0.115, 0.05, mat("confete_band", "#FFD23F", 0.4), 24, rot=(0, 0.2, 0))]
    for i, col in enumerate(("#4FC3FF", "#5DE07A", "#FF6B5A", "#B07CFF")):
        a = i * math.pi / 2
        P["hat"] += [box("confetti", (0.03 + math.cos(a) * 0.12, math.sin(a) * 0.12, 1.2), (0.03, 0.01, 0.02), mat("cf" + str(i), col), 0.003, rot=(a, a, 0))]
    bow = mat("confete_bow", "#7A3BFF", 0.4)
    for s in (-1, 1):
        P["chest"] += [cone("bow", (s * 0.06, 0.16, 0.6), 0.05, 0.0, 0.1, bow, 12, rot=(0, s * math.pi / 2, 0))]
    P["chest"] += [sphere("knot", (0, 0.17, 0.6), 0.03, (1, 1, 1), bow, 10, 8)]
    P["tail"] += [sphere("tail", (0, -0.22, 0.4), 0.08, (1, 1, 1), wool, 14, 10)]
    P["hand_R"] += [tube("mic", [(0.28, 0.06, 0.32), (0.28, 0.08, 0.46)], 0.016, mat("mic_black", "#222222", 0.3, 0.5))]
    P["hand_R"] += [sphere("mic_head", (0.28, 0.08, 0.49), 0.04, (1, 1, 1), mat("mic_grill", "#C9CED8", 0.3, 0.8), 12, 8)]


BARAO_PUFFS = ((0, 0, 0.6, 0.32), (0.26, 0, 0.52, 0.22), (-0.26, 0, 0.52, 0.22), (0.15, -0.1, 0.38, 0.2),
               (-0.15, -0.1, 0.38, 0.2), (0, 0.05, 0.36, 0.22), (0.33, -0.05, 0.7, 0.14), (-0.33, -0.05, 0.7, 0.14))


def barao(c, P):  # nuvem de tempestade de cartola
    cloud = mat("barao_cloud", c["body"], 0.8)
    for i, (x, y, z, r) in enumerate(BARAO_PUFFS):
        P["puff%d" % i] += [sphere("puff", (x, y, z), r, (1, 1, 1), cloud, 20, 12)]
    hat = mat("barao_hat", "#1C1726", 0.35)
    P["hat"] += [cyl("brim", (0, 0, 1.08), 0.25, 0.03, hat, 32)]
    P["hat"] += [cyl("hat", (0, 0, 1.25), 0.16, 0.34, hat, 32, bevel=0.01)]
    P["hat"] += [cyl("band", (0, 0, 1.14), 0.165, 0.06, mat("barao_band", "#8A4FFF", 0.4), 32)]
    P["head"] += [torus("monocle", (0.105, 0.29, 0.87), 0.065, 0.012, mat("gold", "#FFC83D", 0.25, 0.9), rot=(math.radians(80), 0, 0))]
    P["head"] += [tube("chain", [(0.165, 0.27, 0.84), (0.22, 0.22, 0.7), (0.24, 0.18, 0.62)], 0.006, mat("gold", "#FFC83D", 0.25, 0.9))]
    brow = mat("barao_brow", "#1C1726")
    for s in (-1, 1):
        P["brow"] += [box("brow", (s * 0.105, 0.27, 0.96), (0.12, 0.03, 0.025), brow, 0.01, rot=(0, s * 0.35, 0))]
    P["mouth"] += [box("mustache", (0, 0.29, 0.76), (0.2, 0.03, 0.04), brow, 0.015)]
    bolt = mat("bolt", "#FFE94A", 0.3, emit="#FFD000", emit_strength=2.5)
    P["acc"] += [extrude_shape("bolt", [(0, 0.2), (0.08, 0.2), (0.03, 0.05), (0.09, 0.05), (-0.04, -0.2), (0.0, -0.02), (-0.06, -0.02)], 0.04,
                               loc=(0.0, -0.3, 0.2), material=bolt, rot=(math.pi / 2, 0, 0))]
    for s, b in ((-1, "drop_L"), (1, "drop_R")):
        P[b] += [sphere("drop", (s * 0.12, 0.0, 0.16), 1, (0.04, 0.04, 0.06), mat("rain", "#8FD8FF", 0.1, alpha=0.8), 10, 8)]


def _nina_extra():
    out = []
    for i, a in enumerate(NINA_TENT):
        x, y = math.cos(a) * 0.14, math.sin(a) * 0.14
        p0, p1, p2 = (x, y, 0.32), (x * 1.6, y * 1.6, 0.16), (x * 2.2, y * 2.0, 0.06)
        out.append(("tent%d" % i, p0, "hips", p1))
        out.append(("tent%db" % i, p1, "tent%d" % i, p2))
    return out


CHARACTERS = {
    "pipa": dict(body="#FF8A2B", belly="#FFF1DC", limb="#3A2418", hand="#FFF1DC", fn=pipa, energy=1.15,
                 bone_pos={"ear_L": (-0.13, 0, 0.98), "ear_R": (0.13, 0, 0.98), "tail_2": (0, -0.40, 0.49)},
                 extra=[("scarf", (0.08, -0.12, 0.6), "chest")]),
    "brasa": dict(body="#FF5E57", belly="#FFD27A", limb="#FF5E57", foot="#E2443F", head_scale=(1.12, 0.95, 0.85), fn=brasa, energy=1.0,
                  bone_pos={"ear_L": (-0.25, 0, 0.82), "ear_R": (0.25, 0, 0.82), "tail_2": (0, -0.32, 0.25)}),
    "lume": dict(body="#D7F23A", belly="#FFF59A", limb="#2E2A3A", hand="#D7F23A", fn=lume, energy=1.1,
                 bone_pos={"ear_L": (-0.08, 0.05, 1.06), "ear_R": (0.08, 0.05, 1.06)},
                 extra=[("wing_L", (-0.06, -0.22, 0.62), "acc"), ("wing_R", (0.06, -0.22, 0.62), "acc")]),
    "nina": dict(body="#2ED3C6", belly="#B6FFF6", no_legs=True, head_r=0.33, head_scale=(1, 0.95, 1.0), fn=nina, hover=0.02, energy=1.0,
                 extra=_nina_extra()),
    "tubo": dict(body="#4CC36A", belly="#2F8F4C", limb="#2F8F4C", foot="#24433A", no_eyes=True, no_head=True, torso=(0.19, 0.17, 0.19), fn=tubo, energy=0.9,
                 bone_pos={"ear_L": (-0.15, 0, 1.04), "ear_R": (0.15, 0, 1.04)}),
    "quartzo": dict(body="#A88BEB", belly="#D9CCFF", limb="#8C70D1", torso=(0.23, 0.2, 0.22), head_scale=(1.05, 0.95, 0.85), fn=quartzo, energy=0.8),
    "bento": dict(body="#24346B", belly="#FFFFFF", limb="#24346B", foot="#FFA62B", face_patch="#FFFFFF", fn=bento, energy=0.95,
                  extra=[("bag", (0.24, 0.02, 0.50), "chest")]),
    "salvia": dict(body="#7FAF83", belly="#E8E2C4", limb="#5E8C65", foot="#E9A23B", fn=salvia, energy=0.9, prop_upright=0.9,
                   bone_pos={"ear_L": (-0.16, 0, 1.0), "ear_R": (0.16, 0, 1.0)}),
    "confete": dict(body="#FFE7CC", belly="#FFF6E8", limb="#E8CDB0", foot="#9C7A5C", fn=confete, energy=1.1, prop_upright=0.75,
                    bone_pos={"ear_L": (-0.18, -0.02, 1.0), "ear_R": (0.18, -0.02, 1.0), "hat": (0.02, 0, 1.04)}),
    "barao": dict(body="#5A5873", belly="#5A5873", no_legs=True, no_body=True, no_blush=True, no_mouth=True, hand="#3E3C55", limb="#5A5873", fn=barao,
                  hover=0.06, energy=1.0, arm_off=(0.22, 0.04, 0.0),
                  bone_pos={"hat": (0, 0, 1.07), "mouth": (0, 0.29, 0.76), "brow": (0, 0.27, 0.96)},
                  extra=[("puff%d" % i, (p[0], p[1], p[2]), "spine") for i, p in enumerate(BARAO_PUFFS)]
                  + [("drop_L", (-0.12, 0, 0.2), "spine"), ("drop_R", (0.12, 0, 0.2), "spine")]),
}


# ============================================================ motor de animacao
def _hermite(p0, p1, m0, m1, u, h):
    u2 = u * u
    u3 = u2 * u
    return (2 * u3 - 3 * u2 + 1) * p0 + (u3 - 2 * u2 + u) * h * m0 + (-2 * u3 + 3 * u2) * p1 + (u3 - u2) * h * m1


def sample_curve(keys, n, loop, N):
    """keys: [(frame, valor, interp)]. interp do segmento que SAI da chave:
    'a' auto (Hermite clamped), 'l' linear, 's' degrau, 'i' ease-in, 'o' ease-out, 'e' ease-in-out."""
    d = {}
    has0 = any(k[0] == 0 for k in keys)
    for f, v, it in keys:
        if loop and f >= n:
            if has0:
                continue
            f = f - n
        d[f] = (v, it)
    F = sorted(d)
    V = [d[f][0] for f in F]
    I = [d[f][1] for f in F]
    m = len(F)
    if m == 1:
        return [V[0]] * N

    def nb(i):
        if loop:
            fp, vp = (F[i - 1] - n, V[i - 1]) if i == 0 else (F[i - 1], V[i - 1])
            fn, vn = (F[0] + n, V[0]) if i == m - 1 else (F[i + 1], V[i + 1])
            return fp, vp, fn, vn
        if i == 0 or i == m - 1:
            return None
        return F[i - 1], V[i - 1], F[i + 1], V[i + 1]

    T = []
    for i in range(m):
        r = nb(i)
        if r is None:
            T.append(0.0)
            continue
        fp, vp, fn, vn = r
        d0 = (V[i] - vp) / (F[i] - fp)
        d1 = (vn - V[i]) / (fn - F[i])
        if d0 * d1 <= 0:
            T.append(0.0)
            continue
        t = (d0 * (fn - F[i]) + d1 * (F[i] - fp)) / (fn - fp)
        lim = 3 * min(abs(d0), abs(d1))
        T.append(max(-lim, min(lim, t)))

    out = []
    for f in range(N):
        if loop:
            t = f % n
            if t < F[0]:
                t += n
            i = m - 1
            for j in range(m - 1):
                if F[j] <= t < F[j + 1]:
                    i = j
                    break
            j = (i + 1) % m
            fa, fb = F[i], (F[j] if j > i else F[j] + n)
        else:
            if f <= F[0]:
                out.append(V[0])
                continue
            if f >= F[-1]:
                out.append(V[-1])
                continue
            t = f
            i = max(j for j in range(m) if F[j] <= t)
            j = i + 1
            fa, fb = F[i], F[j]
        h = fb - fa
        u = (t - fa) / h
        va, vb, it = V[i], V[j], I[i]
        sec = (vb - va) / h
        if it == "l":
            v = va + (vb - va) * u
        elif it == "s":
            v = va
        elif it == "i":
            v = _hermite(va, vb, 0.0, 2 * sec, u, h)
        elif it == "o":
            v = _hermite(va, vb, 2 * sec, 0.0, u, h)
        elif it == "e":
            v = _hermite(va, vb, 0.0, 0.0, u, h)
        else:
            v = _hermite(va, vb, T[i], T[j], u, h)
        out.append(v)
    return out


class Act:
    def __init__(self, name, n, loop=True, ground=True):
        self.name, self.n, self.loop, self.ground = name, n, loop, ground
        self.k = {}
        self.adds = []
        self.gw = []
        self.p = {}

    # chaves ---------------------------------------------------------
    def key(self, bone, kind, f, vec, it="a"):
        for ax, v in enumerate(vec):
            if v is None:
                continue
            self.k.setdefault((bone, kind, ax), []).append((f, float(v), it))

    def r(self, bone, *keys):
        for k in keys:
            self.key(bone, ROT, k[0], k[1], k[2] if len(k) > 2 else "a")

    def l(self, bone, *keys):
        for k in keys:
            self.key(bone, LOC, k[0], k[1], k[2] if len(k) > 2 else "a")

    def sc(self, bone, *keys):
        for k in keys:
            v = k[1]
            if not isinstance(v, (tuple, list)):
                v = (v, v, v)
            self.key(bone, SCL, k[0], v, k[2] if len(k) > 2 else "a")

    def sym(self, base, *keys, kind=ROT):
        """chaves do lado R; o lado L recebe o espelho."""
        for k in keys:
            v = k[1]
            it = k[2] if len(k) > 2 else "a"
            self.key(base + "_R", kind, k[0], v, it)
            if kind == ROT:
                mv = (v[0], None if v[1] is None else -v[1], None if v[2] is None else -v[2])
            elif kind == LOC:
                mv = (None if v[0] is None else -v[0], v[1], v[2])
            else:
                mv = v
            self.key(base + "_L", kind, k[0], mv, it)

    def side(self, base, sd, *keys):
        """chaves em coordenadas do lado R aplicadas a um lado ('L' espelha)."""
        for k in keys:
            v = k[1]
            if sd == "L":
                v = (v[0], None if v[1] is None else -v[1], None if v[2] is None else -v[2])
            self.key(base + "_" + sd, ROT, k[0], v, k[2] if len(k) > 2 else "a")

    # atalhos ----------------------------------------------------------
    def up(self, f, y, it="a"):
        self.key("root", LOC, f, (None, y, None), it)

    def fwd(self, f, z, it="a"):
        self.key("root", LOC, f, (None, None, -z), it)

    def squash(self, f, amt, it="a"):
        """amt>0 achata, amt<0 estica (volume ~constante)."""
        sy = 1.0 - amt
        sx = 1.0 / math.sqrt(sy)
        self.key("root", SCL, f, (sx, sy, sx), it)

    def crouch(self, f, a, it="a", sides="LR", foot=0.0):
        for sd in sides:
            self.key("leg_" + sd, ROT, f, (a, None, None), it)
            self.key("shin_" + sd, ROT, f, (-2.0 * a, None, None), it)
            self.key("foot_" + sd, ROT, f, (foot, None, None), it)

    def eyes(self, f, v, it="a"):
        self.key("eyes", SCL, f, (1.0 if v <= 1 else v, v, 1.0 if v <= 1 else v), it)

    def blink(self, f, base=1.0):
        self.eyes(f - 2, base, "l")
        self.eyes(f, 0.08, "s")
        self.eyes(f + 1, 0.08, "l")
        self.eyes(f + 3, base)

    def mouth(self, f, w, h, it="a"):
        self.key("mouth", SCL, f, (w, h, w), it)

    def ground_w(self, *keys):
        for k in keys:
            self.gw.append((k[0], float(k[1]), k[2] if len(k) > 2 else "l"))

    def add(self, bone, kind, fn):
        self.adds.append((bone, kind, fn))

    def omega(self, period):
        """frequencia angular (rad/quadro) que fecha o loop sem emenda."""
        if self.loop:
            cyc = max(1, round(self.n / period))
            return 2 * math.pi * cyc / self.n
        return 2 * math.pi / period


# ---------------------------------------------------------------- pe no chao
FOOT_PTS = [(0.035 + 0.11 * math.cos(t), 0.05 + 0.055 * math.sin(t)) for t in [math.pi * (1 + i / 10.0) for i in range(11)]]


def _rot2(p, piv, deg):
    a = math.radians(deg)
    y, z = p[0] - piv[0], p[1] - piv[1]
    ca, sa = math.cos(a), math.sin(a)
    return (piv[0] + y * ca - z * sa, piv[1] + y * sa + z * ca)


def foot_min(rroot, rhips, leg, shin, foot, sy=1.0):
    m = 1e9
    for p in FOOT_PTS:
        q = _rot2(p, (0, 0.09), foot)
        q = _rot2(q, (0, 0.18), shin)
        q = _rot2(q, (0, 0.28), leg)
        q = _rot2(q, (0, 0.30), rhips)
        q = (q[0], q[1] * sy)
        q = _rot2(q, (0, 0), rroot)
        m = min(m, q[1])
    return m


REST_FOOT = foot_min(0, 0, 0, 0, 0)


# ---------------------------------------------------------------- molas
def spring_sim(base, drv, n, loop, period, zeta):
    """Segue base+drv com inercia; devolve angulo local (phi - drv)."""
    N = len(base)
    w = 2 * math.pi / period
    k, cdamp = w * w, 2 * zeta * w
    sub = 4
    dt = 1.0 / sub

    def at(arr, t):
        if loop:
            t = t % n
            i = int(math.floor(t))
            u = t - i
            return arr[i % n] * (1 - u) + arr[(i + 1) % n] * u
        t = min(max(t, 0.0), N - 1)
        i = int(math.floor(t))
        u = t - i
        j = min(i + 1, N - 1)
        return arr[i] * (1 - u) + arr[j] * u

    total = (n * 4) if loop else (N - 1)
    phi = drv[0] + base[0]
    vel = (at(drv, dt) - at(drv, 0)) / dt
    out = [0.0] * N
    start_rec = total - n if loop else 0
    steps = int(total * sub)
    for s in range(steps + 1):
        t = s * dt
        if s % sub == 0:
            fi = s // sub - start_rec
            if 0 <= fi < N:
                out[fi] = phi - at(drv, t)
        p = at(drv, t)
        pd = (at(drv, t + dt) - p) / dt
        b = at(base, t)
        bd = (at(base, t + dt) - b) / dt
        acc = k * (p + b - phi) - cdamp * (vel - pd - bd)
        vel += acc * dt
        phi += vel * dt
    return out


# ---------------------------------------------------------------- avaliacao
def evaluate(act, c, bone_names):
    n, loop = act.n, act.loop
    N = n if loop else n + 1
    vals = {}
    for b in bone_names:
        for kind in (ROT, LOC, SCL):
            d = 1.0 if kind == SCL else 0.0
            vals[(b, kind)] = [[d] * N for _ in range(3)]
    for (b, kind, ax), keys in act.k.items():
        if (b, kind) not in vals:
            continue
        vals[(b, kind)][ax] = sample_curve(keys, n, loop, N)
    for b, kind, fn in act.adds:
        if (b, kind) not in vals:
            continue
        arr = vals[(b, kind)]
        for f in range(N):
            dv = fn(f)
            for ax in range(3):
                if dv[ax]:
                    arr[ax][f] += dv[ax]

    def ch(b, kind, ax):
        return vals[(b, kind)][ax]

    legs = not c.get("no_legs")
    # pe: chave em angulo de MUNDO (0 = plano no chao) -> local
    for sd in "LR":
        fx = ch("foot_" + sd, ROT, 0)
        for f in range(N):
            chain = ch("root", ROT, 0)[f] + ch("hips", ROT, 0)[f] + ch("leg_" + sd, ROT, 0)[f] + ch("shin_" + sd, ROT, 0)[f]
            fx[f] = fx[f] - chain
    # trava do pe no chao (pernas "virtuais" nos flutuantes: so meio efeito)
    if act.ground:
        gw = sample_curve(act.gw, n, loop, N) if act.gw else [1.0] * N
        ly = ch("root", LOC, 1)
        fac = 1.0 if legs else 0.5
        for f in range(N):
            if gw[f] <= 0:
                continue
            sy = ch("root", SCL, 1)[f]
            mins = []
            for sd in "LR":
                mins.append(foot_min(ch("root", ROT, 0)[f], ch("hips", ROT, 0)[f], ch("leg_" + sd, ROT, 0)[f],
                                     ch("shin_" + sd, ROT, 0)[f], ch("foot_" + sd, ROT, 0)[f], sy))
            ly[f] += gw[f] * fac * (REST_FOOT * sy - min(mins))
    # molas de sobreposicao
    for sp in springs_for(c, act):
        b, kind, ax, drivers, period, zeta = sp[:6]
        lo, hi, gain = sp[6] if len(sp) > 6 else (-60, 60, 1.0)
        if (b, kind) not in vals:
            continue
        base = list(ch(b, kind, ax))
        drv = [0.0] * N
        for (db, dk, dax, w) in drivers:
            src = ch(db, dk, dax)
            for f in range(N):
                drv[f] += w * src[f]
        sim = spring_sim(base, drv, n, loop, period, zeta)
        arr = vals[(b, kind)][ax]
        for f in range(N):
            dv = (sim[f] - base[f]) * gain
            arr[f] = base[f] + max(lo, min(hi, dv))
    # adereco em pe na mao (cajado/microfone): a mao desfaz a rotacao da cadeia
    upr = c.get("prop_upright")
    if upr:
        from mathutils import Euler, Quaternion
        chain = ("root", "hips", "spine", "chest", "arm_R", "forearm_R")
        hx = vals[("hand_R", ROT)]
        for f in range(N):
            m = Euler((0, 0, 0)).to_matrix()
            for b in chain:
                r = vals[(b, ROT)]
                m = m @ Euler(tuple(math.radians(r[ax][f]) for ax in range(3)), "XYZ").to_matrix()
            own = Euler(tuple(math.radians(hx[ax][f]) for ax in range(3)), "XYZ").to_quaternion()
            full = m.inverted().to_quaternion() @ own
            q = own.slerp(full, upr)
            e = q.to_euler("XYZ")
            for ax in range(3):
                hx[ax][f] = math.degrees(e[ax])
    return vals, N


def springs_for(c, act):
    """(osso, tipo, eixo, [(driver, tipo, eixo, peso)], periodo, amortecimento, (min, max, ganho))"""
    S = []
    up_chain = [("root", ROT, 0, 1), ("hips", ROT, 0, 1), ("spine", ROT, 0, 1), ("chest", ROT, 0, 1)]
    up_chain_z = [("root", ROT, 2, 1), ("hips", ROT, 2, 1), ("spine", ROT, 2, 1), ("chest", ROT, 2, 1)]
    E = c.get("energy", 1.0)
    # orelhas / antenas / babados
    for sd, sg in (("L", -1), ("R", 1)):
        S.append(("ear_" + sd, ROT, 0, [(b, k, a, w * 0.8) for b, k, a, w in up_chain] + [("head", ROT, 0, 0.8), ("root", LOC, 2, 120)], 11, 0.28, (-35, 35, 1.0)))
        S.append(("ear_" + sd, ROT, 2, [(b, k, a, w * 0.8) for b, k, a, w in up_chain_z] + [("head", ROT, 2, 0.8), ("root", LOC, 1, sg * 260 * E)], 11, 0.28, (-40, 40, 1.0)))
    # cauda
    S.append(("tail", ROT, 0, [("root", ROT, 0, 0.8), ("hips", ROT, 0, 0.8), ("root", LOC, 1, -220 * E)], 15, 0.3, (-40, 40, 1.0)))
    S.append(("tail", ROT, 1, [("root", ROT, 1, 0.9), ("hips", ROT, 1, 0.9), ("root", LOC, 0, 300)], 15, 0.3, (-45, 45, 1.0)))
    S.append(("tail_2", ROT, 0, [("tail", ROT, 0, 0.8), ("root", LOC, 1, -150)], 10, 0.3, (-40, 40, 1.0)))
    S.append(("tail_2", ROT, 1, [("tail", ROT, 1, 0.9)], 10, 0.3, (-45, 45, 1.0)))
    # mochila / acessorio das costas
    S.append(("acc", ROT, 0, [("chest", ROT, 0, 0.4), ("spine", ROT, 0, 0.4), ("root", LOC, 1, -90)], 10, 0.35, (-12, 12, 1.0)))
    S.append(("acc", ROT, 2, [("chest", ROT, 2, 0.4), ("spine", ROT, 2, 0.4)], 10, 0.35, (-10, 10, 1.0)))
    # chapeu (atrasa e "pula")
    S.append(("hat", ROT, 0, [("head", ROT, 0, 0.5), ("chest", ROT, 0, 0.4), ("root", LOC, 2, 60)], 10, 0.35, (-12, 12, 1.0)))
    S.append(("hat", ROT, 2, [("head", ROT, 2, 0.5), ("chest", ROT, 2, 0.4)], 10, 0.35, (-12, 12, 1.0)))
    S.append(("hat", LOC, 1, [("root", LOC, 1, 0.35)], 9, 0.35, (-0.006, 0.035, 1.0)))
    # antebracos e maos
    for sd in "LR":
        S.append(("forearm_" + sd, ROT, 0, [("arm_" + sd, ROT, 0, 0.45), ("chest", ROT, 0, 0.2)], 9, 0.42, (-25, 25, 1.0)))
        S.append(("forearm_" + sd, ROT, 2, [("arm_" + sd, ROT, 2, 0.3)], 9, 0.45, (-20, 20, 1.0)))
        S.append(("hand_" + sd, ROT, 0, [("forearm_" + sd, ROT, 0, 0.35)], 7, 0.5, (-20, 20, 1.0)))
        S.append(("hand_" + sd, ROT, 2, [("forearm_" + sd, ROT, 2, 0.35)], 7, 0.5, (-20, 20, 1.0)))
    # extras
    S.append(("scarf", ROT, 0, [("chest", ROT, 0, 0.9), ("spine", ROT, 0, 0.9), ("root", LOC, 1, -260)], 13, 0.25, (-35, 35, 1.0)))
    S.append(("scarf", ROT, 2, [("chest", ROT, 2, 0.9), ("root", ROT, 1, 0.5)], 13, 0.25, (-35, 35, 1.0)))
    S.append(("bag", ROT, 0, [("chest", ROT, 0, 0.7), ("spine", ROT, 0, 0.7), ("root", LOC, 2, 200)], 14, 0.3, (-25, 25, 1.0)))
    S.append(("bag", ROT, 2, [("chest", ROT, 2, 0.7), ("spine", ROT, 2, 0.7), ("root", LOC, 1, 120)], 14, 0.3, (-20, 20, 1.0)))
    for i in range(6):
        S.append(("tent%d" % i, ROT, 0, [("root", LOC, 1, 80)], 14, 0.3, (-10, 10, 1.0)))
        S.append(("tent%db" % i, ROT, 0, [("tent%d" % i, ROT, 0, 0.6)], 10, 0.3, (-14, 14, 1.0)))
    for i in range(8):
        S.append(("puff%d" % i, LOC, 1, [("root", LOC, 1, 0.25 + 0.05 * (i % 3))], 12, 0.3, (-0.03, 0.03, 1.0)))
    return S


def char_layers(act, c):
    """Camadas procedurais proprias de cada personagem (periodicas: loops sem emenda)."""
    cid = c["id"]
    p = act.p
    if c.get("no_legs"):
        hb = c.get("hover", 0.0) + p.get("hover", 0.0)
        amp = p.get("bob", 0.03)
        w = act.omega(p.get("bob_period", act.n if act.loop else 60))
        sway = p.get("sway", 2.5)
        act.add("root", LOC, lambda f: (0, hb + amp * math.sin(w * f), 0))
        act.add("root", ROT, lambda f: (0, 0, sway * math.sin(w * f + 1.2)))
    if cid == "nina":
        A, per = p.get("tent", (14, 30))
        A = min(A, 30) * 0.6
        w = act.omega(per)
        for i in range(6):
            ph = i * (2 * math.pi / 6)
            act.add("tent%d" % i, ROT, (lambda ph: lambda f: (A * 0.6 * math.sin(w * f + ph), 0, 0))(ph))
            act.add("tent%db" % i, ROT, (lambda ph: lambda f: (A * math.sin(w * f + ph - 1.3), 0, 0))(ph))
    if cid == "barao":
        w = act.omega(p.get("puff_period", 40))
        pa = p.get("puff", 0.035)
        for i in range(8):
            act.add("puff%d" % i, SCL, (lambda i: lambda f: (pa * math.sin(w * f + i * 0.9),) * 3)(i))
        wd = act.omega(24 if act.n >= 24 else act.n)
        for j, sd in enumerate("LR"):
            def phase(f, j=j):
                return ((wd * f) / (2 * math.pi) + j * 0.5) % 1.0

            def drip(f, phase=phase):
                u = phase(f)
                return (0, -0.12 * u * u, 0)

            def dscale(f, phase=phase):
                u = phase(f)
                s = min(1.0, 4 * u) * (1 - u ** 3) - 1
                return (s, s, s)
            act.add("drop_" + sd, LOC, drip)
            act.add("drop_" + sd, SCL, dscale)
    if cid == "lume":
        w = act.omega(p.get("flap_period", 6))
        A = p.get("flap", 22)
        act.add("wing_L", ROT, lambda f: (0, 0, A * math.sin(w * f)))
        act.add("wing_R", ROT, lambda f: (0, 0, -A * math.sin(w * f)))
    if cid == "pipa" and p.get("wind"):
        A = p["wind"]
        w = act.omega(6)
        act.add("scarf", ROT, lambda f: (A * 0.5 * math.sin(w * f + 1.0), 0, A * math.sin(w * f)))


def bake(rig, act, c):
    char_layers(act, c)
    names = [pb.name for pb in rig.pose.bones]
    vals, N = evaluate(act, c, names)
    n = act.n
    a = bpy.data.actions.new(act.name)
    a.use_fake_user = True
    paths = {ROT: "rotation_euler", LOC: "location", SCL: "scale"}
    frames = list(range(n + 1))
    for b in names:
        for kind in (ROT, LOC, SCL):
            arr = vals[(b, kind)]
            for ax in range(3):
                fc = a.fcurves.new('pose.bones["%s"].%s' % (b, paths[kind]), index=ax, action_group=b)
                fc.keyframe_points.add(len(frames))
                co = []
                for f in frames:
                    v = arr[ax][f % N] if act.loop else arr[ax][min(f, N - 1)]
                    if kind == ROT:
                        v = math.radians(v)
                    co += [float(f), v]
                fc.keyframe_points.foreach_set("co", co)
                fc.keyframe_points.foreach_set("interpolation", [1] * len(frames))  # LINEAR
                fc.update()
    a.frame_range = (0, n)
    rig.animation_data_create()
    tr = rig.animation_data.nla_tracks.new()
    tr.name = act.name
    tr.strips.new(act.name, 0, a)
    rig.animation_data.action = None
    return a


# ============================================================ acoes
NEUTRAL_ARM = (0, 0, 7)
NEUTRAL_FORE = (10, 0, 0)
ANIM_NAMES = ["idle", "idle_bored", "walk", "run", "jump", "land", "roll_dice", "celebrate", "sad", "hit", "victory_pose",
              "defeat", "wave", "dance", "surprised", "think", "cheer_jump", "taunt", "sit_ride", "fall", "pick_up", "throw"]


def anims(rig, c):
    legs = not c.get("no_legs")
    fl = not legs
    E = c.get("energy", 1.0)
    acts = []

    def new(name, n, loop=True, ground=True):
        a = Act(name, n, loop, ground)
        acts.append(a)
        return a

    def arms_neutral(a, f, it="a"):
        a.sym("arm", (f, NEUTRAL_ARM, it))
        a.sym("forearm", (f, NEUTRAL_FORE, it))

    # ---------------------------------------------------------- idle (respira, pisca, mexe a orelha)
    a = new("idle", 60)
    br = lambda f: 0.022 * math.sin(2 * math.pi * f / 60)
    a.add("spine", SCL, lambda f: (br(f), 0, br(f)))
    a.add("chest", SCL, lambda f: (1 / (1 + br(f)) - 1, 0, 1 / (1 + br(f)) - 1))
    a.r("chest", (0, (0, 0, 0)), (15, (2, 0, 0)), (45, (-0.5, 0, 0)))
    a.sym("arm", (0, (0, 0, 7)), (15, (2, 0, 9.5)), (45, (-1, 0, 6)))
    a.sym("arm", (0, (0, 0, 0)), (15, (0, 0.007, 0)), (45, (0, -0.002, 0)), kind=LOC)
    a.sym("forearm", (0, (12, 0, 0)), (18, (16, 0, -3)), (48, (10, 0, 0)))
    a.r("head", (0, (0, -3, -2)), (20, (2, 6, 2)), (40, (0.5, -5, 1)), (52, (-1, -2, -2.5)))
    a.r("hips", (0, (0, 0, -1.5)), (30, (0, 0, 1.5)))
    a.r("spine", (0, (0, 0, 1.5)), (30, (0, 0, -1.5)))
    a.r("leg_L", (0, (0, 0, 1.5)), (30, (0, 0, -1.5)))
    a.r("leg_R", (0, (0, 0, 1.5)), (30, (0, 0, -1.5)))
    a.eyes(0, 1.0)
    a.blink(40)
    a.r("ear_R", (0, (0, 0, 0)), (47, (0, 0, 0)), (49, (-6, 0, -16), "o"), (52, (0, 0, 4)), (56, (0, 0, 0)))
    a.r("tail", (0, (0, -12, 0)), (30, (0, 12, 0)))
    a.p.update(bob=0.035, tent=(12, 60), puff=0.03, puff_period=60)

    # ---------------------------------------------------------- idle_bored (espreguica/boceja, olha em volta, bate o pe)
    a = new("idle_bored", 90)
    arms_neutral(a, 0)
    arms_neutral(a, 6)
    a.sym("arm", (14, (25, 0, 35)), (22, (4, 0, 118)), (31, (0, 0, 124)), (40, (5, 0, 25)), (48, (0, 0, 7)))
    a.sym("arm", (0, (0, 0, 0)), (14, (0, 0, 0)), (22, (0.01, 0.03, 0)), (31, (0.01, 0.035, 0)), (40, (0, 0, 0)), kind=LOC)
    a.sym("forearm", (14, (70, 0, 0)), (22, (12, 0, 10)), (31, (4, 0, 14)), (40, (45, 0, 0)), (48, (10, 0, 0)))
    a.r("spine", (0, (0, 0, 0)), (8, (0, 0, 0)), (14, (-5, 0, 0)), (22, (9, 0, 0)), (31, (11, 0, 0)), (40, (-2, 0, 0)), (48, (0, 0, 0)))
    a.r("chest", (0, (0, 0, 0)), (14, (-3, 0, 0)), (22, (6, 0, 0)), (31, (8, 0, 0)), (40, (0, 0, 0)), (50, (0, 6, 0)), (58, (0, 10, 0)),
        (66, (0, -10, 0)), (76, (0, -8, 0)), (86, (0, 0, 0)))
    a.r("head", (0, (0, 0, 0)), (8, (0, 0, 0)), (14, (-8, 0, 0)), (22, (18, 0, 5)), (31, (20, 0, -4)), (40, (-4, 0, 0)), (46, (0, 0, 0)),
        (52, (-4, 36, 3)), (60, (-6, 38, 4)), (64, (-6, 0, 0)), (68, (-4, -38, -3)), (77, (-6, -36, -4)), (84, (2, -2, 0)), (90, (0, 0, 0)))
    a.mouth(0, 1, 1)
    a.mouth(16, 1, 1)
    a.mouth(22, 1.5, 2.6)
    a.mouth(30, 1.4, 2.3)
    a.mouth(36, 1, 1)
    a.eyes(0, 1)
    a.eyes(18, 1)
    a.eyes(22, 0.1)
    a.eyes(32, 0.1)
    a.eyes(37, 1)
    a.blink(64)
    a.key("foot_R", ROT, 0, (0, None, None))
    for f0 in (50, 56, 62, 68):
        a.key("foot_R", ROT, f0, (0, None, None), "o")
        a.key("foot_R", ROT, f0 + 3, (24, None, None), "i")
    a.key("foot_R", ROT, 74, (0, None, None))
    for sd in "LR":
        a.key("foot_" + sd, ROT, 0, (0, None, None))
        a.key("foot_" + sd, ROT, 18, (0, None, None))
        a.key("foot_" + sd, ROT, 22, (-14, None, None))
        a.key("foot_" + sd, ROT, 31, (-14, None, None))
        a.key("foot_" + sd, ROT, 40, (0, None, None))
    a.squash(0, 0)
    a.squash(14, 0.03)
    a.squash(24, -0.05)
    a.squash(31, -0.05)
    a.squash(40, 0.02)
    a.squash(48, 0)
    a.r("tail", (0, (0, -15, 0)), (45, (0, 15, 0)))
    a.p.update(bob=0.03, tent=(12, 45), puff_period=45)

    # ---------------------------------------------------------- walk / run
    if legs:
        a = new("walk", 24)
        A = 26
        for sd, o in (("L", 0), ("R", 12)):
            def kk(bone, lst, sd=sd, o=o, a=a):
                for f, v, *it in lst:
                    a.key(bone + "_" + sd, ROT, (f + o) % 24, (v, None, None), it[0] if it else "a")
            # contato (0) -> apoio linear (pe parado no chao) -> passagem com joelho alto
            kk("leg", [(0, A, "l"), (12, -A), (15, -A * 0.55), (18, A * 0.35), (21, A * 1.06)])
            kk("shin", [(0, -3), (3, -14), (8, -4), (12, -12), (15, -48), (18, -55), (21, -14)])
            kk("foot", [(0, 22), (3, 0), (8, 0), (12, -32), (15, -22), (19, 4), (22, 22)])
            kk("arm", [(0, -24 if sd == "L" else 24), (12, 24 if sd == "L" else -24)])
        a.sym("arm", (0, (None, 0, 9)))
        a.sym("forearm", (0, (18, 0, 0)))
        a.r("hips", (0, (0, -6, 2)), (6, (0, 0, 3)), (12, (0, 6, -2)), (18, (0, 0, -3)))
        a.r("spine", (0, (-4, 4, -2)), (6, (-3, 0, -3)), (12, (-4, -4, 2)), (18, (-3, 0, 3)))
        a.r("chest", (0, (-1, 7, 0)), (12, (-1, -7, 0)))
        a.r("head", (0, (3, -6, 2)), (3, (5, -5, 2)), (12, (3, 6, -2)), (15, (5, 5, -2)))
        a.squash(0, 0.0)
        a.squash(3, 0.035)
        a.squash(7, -0.02)
        a.squash(12, 0.0)
        a.squash(15, 0.035)
        a.squash(19, -0.02)
        a.r("tail", (0, (0, -14, 0)), (12, (0, 14, 0)))
        a.r("ear_L", (0, (6, 0, 0)))
        a.r("ear_R", (0, (6, 0, 0)))

        a = new("run", 16)
        for sd, o in (("L", 0), ("R", 8)):
            def kk(bone, lst, sd=sd, o=o, a=a):
                for f, v, *it in lst:
                    a.key(bone + "_" + sd, ROT, (f + o) % 16, (v, None, None), it[0] if it else "a")
            kk("leg", [(0, 38, "l"), (5, -38), (8, -34), (11, 12), (14, 48)])
            kk("shin", [(0, -12), (2, -26), (5, -14), (8, -100), (11, -105), (13, -50)])
            kk("foot", [(0, 15), (2, 0), (5, -45), (8, -50), (12, -5), (15, 18)])
            kk("arm", [(0, -48 if sd == "L" else 58), (8, 58 if sd == "L" else -48)])
            kk("forearm", [(0, 70 if sd == "L" else 88), (8, 88 if sd == "L" else 70)])
        a.sym("arm", (0, (None, 0, 12)))
        a.r("hips", (0, (-6, -9, 3)), (4, (-8, 0, 0)), (8, (-6, 9, -3)), (12, (-8, 0, 0)))
        a.r("spine", (0, (-12, 5, -2)), (4, (-15, 0, 0)), (8, (-12, -5, 2)), (12, (-15, 0, 0)))
        a.r("chest", (0, (-3, 12, 0)), (8, (-3, -12, 0)))
        a.r("head", (0, (8, -9, 0)), (3, (10, -8, 0)), (8, (8, 9, 0)), (11, (10, 8, 0)))
        for o in (0, 8):
            a.squash(o, 0.07)
            a.squash(o + 3, -0.02)
            a.squash(o + 5, -0.05)
            a.squash(o + 7, 0.0)
        # fase de voo (os dois pes fora do chao)
        a.add("root", LOC, lambda f: (0, 0.05 * math.sin(math.pi * ((f % 8) - 4) / 4) if (f % 8) >= 4 else 0.0, 0))
        a.r("ear_L", (0, (24, 0, 0)))
        a.r("ear_R", (0, (24, 0, 0)))
        a.r("tail", (0, (-20, -10, 0)), (8, (-20, 10, 0)))
        a.p.update(wind=16)
    else:
        a = new("walk", 24)
        a.r("root", (0, (-7, 0, 0)))
        a.r("hips", (0, (0, 6, 3)), (12, (0, -6, -3)))
        a.r("chest", (0, (-2, -5, 0)), (12, (-2, 5, 0)))
        a.r("head", (0, (5, 3, -2)), (12, (5, -3, 2)))
        a.side("arm", "R", (0, (22, 0, 14)), (12, (-18, 0, 10)))
        a.side("arm", "L", (0, (-18, 0, 10)), (12, (22, 0, 14)))
        a.sym("forearm", (0, (25, 0, 0)), (6, (15, 0, 0)), (12, (25, 0, 0)), (18, (15, 0, 0)))
        a.p.update(bob=0.03, bob_period=12, tent=(22, 12), sway=4, puff=0.04, puff_period=24)

        a = new("run", 16)
        a.r("root", (0, (-16, 0, 0)))
        a.r("chest", (0, (-4, 6, 0)), (8, (-4, -6, 0)))
        a.r("head", (0, (14, 0, 0)))
        a.sym("arm", (0, (-40, 0, 28)), (8, (-50, 0, 20)))
        a.sym("forearm", (0, (20, 0, 0)), (8, (35, 0, 0)))
        a.r("ear_L", (0, (24, 0, 0)))
        a.r("ear_R", (0, (24, 0, 0)))
        a.p.update(bob=0.04, bob_period=8, tent=(30, 8), sway=3, puff=0.05, puff_period=16)

    # ---------------------------------------------------------- jump
    a = new("jump", 20, loop=False)
    a.ground_w((0, 1), (5, 1), (6, 0), (16, 0), (17, 1))
    arms_neutral(a, 0)
    a.crouch(0, 0)
    a.crouch(4, 26 * E)
    a.squash(0, 0)
    a.squash(4, 0.12)
    a.r("spine", (0, (0, 0, 0)), (4, (-10, 0, 0)), (7, (5, 0, 0)), (11, (3, 0, 0)), (15, (-3, 0, 0)), (18, (-6, 0, 0)), (20, (0, 0, 0)))
    a.r("head", (0, (0, 0, 0)), (4, (8, 0, 0)), (7, (-4, 0, 0)), (11, (8, 0, 0)), (15, (-4, 0, 0)), (18, (6, 0, 0)), (20, (0, 0, 0)))
    a.sym("arm", (4, (-38, 0, 14)), (7, (60, 0, 70)), (11, (25, 0, 116)), (15, (25, 0, 80)), (18, (10, 0, 40)), (20, NEUTRAL_ARM))
    a.sym("forearm", (4, (22, 0, 0)), (7, (30, 0, 0)), (11, (8, 0, 8)), (15, (15, 0, 0)), (20, NEUTRAL_FORE))
    a.up(0, 0)
    a.up(5, 0.0)
    a.up(7, 0.14, "o")
    a.up(11, 0.36 * E)
    a.up(12, 0.36 * E)
    a.up(16, 0.04, "i")
    a.up(17, 0.0)
    a.squash(7, -0.14)
    a.squash(10, -0.03)
    a.squash(13, 0.0)
    a.squash(15, -0.05)
    a.squash(18, 0.1)
    a.squash(20, 0)
    a.r("leg_L", (6, (-6, 0, 0)), (11, (34, 0, 0)), (15, (12, 0, 0)))
    a.r("shin_L", (6, (-3, 0, 0)), (11, (-66, 0, 0)), (15, (-14, 0, 0)))
    a.r("leg_R", (6, (-4, 0, 0)), (11, (14, 0, 0)), (15, (6, 0, 0)))
    a.r("shin_R", (6, (-2, 0, 0)), (11, (-40, 0, 0)), (15, (-8, 0, 0)))
    for sd in "LR":
        a.key("foot_" + sd, ROT, 6, (-45, None, None))
        a.key("foot_" + sd, ROT, 11, (-10, None, None))
        a.key("foot_" + sd, ROT, 15, (12, None, None))
    a.crouch(18, 16)
    a.crouch(20, 0)
    a.eyes(0, 1)
    a.eyes(4, 0.7)
    a.eyes(8, 1.12)
    a.eyes(18, 0.8)
    a.eyes(20, 1)
    a.mouth(0, 1, 1)
    a.mouth(9, 1.3, 1.8)
    a.mouth(16, 1, 1)
    a.p.update(tent=(26, 10), bob=0.0)

    # ---------------------------------------------------------- land
    a = new("land", 10, loop=False)
    a.ground_w((0, 0.4), (1, 1))
    a.up(0, 0.05)
    a.up(1, 0.0)
    a.r("leg_L", (0, (12, 0, 0)))
    a.r("leg_R", (0, (8, 0, 0)))
    a.r("shin_L", (0, (-12, 0, 0)))
    a.r("shin_R", (0, (-8, 0, 0)))
    a.key("foot_L", ROT, 0, (14, None, None))
    a.key("foot_R", ROT, 0, (14, None, None))
    a.crouch(2, 30 * E, "o")
    a.crouch(5, 8)
    a.crouch(7, 3)
    a.crouch(10, 0)
    a.squash(0, -0.06)
    a.squash(2, 0.17, "o")
    a.squash(5, -0.05)
    a.squash(7, 0.015)
    a.squash(10, 0)
    a.sym("arm", (0, (25, 0, 55)), (2, (-12, 0, 40)), (5, (5, 0, 18)), (10, NEUTRAL_ARM))
    a.sym("forearm", (0, (20, 0, 0)), (2, (35, 0, 0)), (10, NEUTRAL_FORE))
    a.r("spine", (0, (2, 0, 0)), (2, (-12, 0, 0)), (5, (3, 0, 0)), (10, (0, 0, 0)))
    a.r("head", (0, (-4, 0, 0)), (2, (10, 0, 0)), (5, (-3, 0, 0)), (10, (0, 0, 0)))
    a.eyes(0, 1.1)
    a.eyes(2, 0.45)
    a.eyes(6, 1)
    a.p.update(tent=(30, 10), bob=0.0)

    # ---------------------------------------------------------- roll_dice (salta e soca o dado acima da cabeca)
    a = new("roll_dice", 24, loop=False)
    a.ground_w((0, 1), (6, 1), (7, 0), (18, 0), (19, 1))
    arms_neutral(a, 0)
    a.crouch(0, 0)
    a.crouch(5, 27 * E)
    a.squash(0, 0)
    a.squash(5, 0.13)
    a.up(0, 0)
    a.up(6, 0)
    a.up(8, 0.18, "o")
    a.up(11, 0.46 * E)
    a.up(13, 0.45 * E, "i")
    a.up(18, 0.0)
    a.squash(8, -0.15)
    a.squash(11, -0.06)
    a.squash(12, 0.05)
    a.squash(14, 0.0)
    a.squash(16, -0.04)
    a.squash(19, 0.12)
    a.squash(22, -0.02)
    a.squash(24, 0)
    a.r("arm_R", (5, (-40, 0, 14)), (8, (80, 0, 70)), (11, (35, 0, 124), "s"), (12, (32, 0, 120)), (14, (30, 0, 118)), (17, (40, 0, 60)),
        (20, (5, 0, 20)), (24, NEUTRAL_ARM))
    a.r("forearm_R", (5, (30, 0, 0)), (8, (60, 0, 0)), (11, (0, 0, 12)), (14, (6, 0, 10)), (17, (30, 0, 0)), (24, NEUTRAL_FORE))
    a.r("arm_L", (5, (-35, 0, -14)), (8, (40, 0, -30)), (11, (20, 0, -48)), (15, (25, 0, -50)), (19, (5, 0, -30)), (24, (0, 0, -7)))
    a.r("forearm_L", (5, (30, 0, 0)), (11, (65, 0, 0)), (16, (45, 0, 0)), (24, NEUTRAL_FORE))
    a.r("spine", (0, (0, 0, 0)), (5, (-12, 0, 0)), (8, (4, 0, -3)), (11, (8, 0, -5)), (15, (4, 0, -3)), (19, (-10, 0, 0)), (24, (0, 0, 0)))
    a.r("head", (0, (0, 0, 0)), (5, (6, 0, 0)), (8, (16, 0, 0)), (11, (24, 0, 4)), (15, (14, 0, 0)), (19, (-6, 0, 0)), (24, (0, 0, 0)))
    a.r("leg_L", (7, (-6, 0, 0)), (11, (36, 0, 0)), (15, (20, 0, 0)), (18, (6, 0, 0)))
    a.r("shin_L", (7, (-3, 0, 0)), (11, (-80, 0, 0)), (15, (-40, 0, 0)), (18, (-8, 0, 0)))
    a.r("leg_R", (7, (-4, 0, 0)), (11, (-8, 0, 0)), (15, (5, 0, 0)), (18, (8, 0, 0)))
    a.r("shin_R", (7, (-2, 0, 0)), (11, (-20, 0, 0)), (15, (-10, 0, 0)), (18, (-6, 0, 0)))
    for sd in "LR":
        a.key("foot_" + sd, ROT, 7, (-45, None, None))
        a.key("foot_" + sd, ROT, 12, (-25, None, None))
        a.key("foot_" + sd, ROT, 17, (10, None, None))
    a.crouch(19, 20)
    a.crouch(22, 2)
    a.crouch(24, 0)
    a.eyes(0, 1)
    a.eyes(5, 0.6)
    a.eyes(9, 1.1)
    a.eyes(11, 0.25, "s")
    a.eyes(13, 0.25)
    a.eyes(16, 1.1)
    a.eyes(24, 1)
    a.mouth(0, 1, 1)
    a.mouth(11, 1.4, 2.0)
    a.mouth(18, 1.2, 1.4)
    a.mouth(24, 1, 1)
    a.p.update(tent=(26, 12), bob=0.0)

    # ---------------------------------------------------------- celebrate (dois pulinhos com os bracos em V)
    a = new("celebrate", 40)
    gw = []
    for o, sgn in ((0, 1), (20, -1)):
        a.crouch(o, 16 * E)
        a.crouch(o + 4, 4)
        a.squash(o, 0.1)
        a.squash(o + 4, -0.1)
        a.squash(o + 9, -0.02)
        a.squash(o + 15, -0.04)
        a.squash(o + 17, 0.06)
        a.up(o, 0)
        a.up(o + 4, 0.0)
        a.up(o + 9, 0.21 * E)
        a.up(o + 16, 0.0, "l")
        gw += [(o, 1), (o + 4, 1), (o + 5, 0), (o + 15, 0), (o + 16, 1)]
        a.r("leg_L", (o + 9, (30 if sgn > 0 else 12, 0, 0)), (o + 14, (6, 0, 0)))
        a.r("shin_L", (o + 9, (-62 if sgn > 0 else -30, 0, 0)), (o + 14, (-8, 0, 0)))
        a.r("leg_R", (o + 9, (12 if sgn > 0 else 30, 0, 0)), (o + 14, (6, 0, 0)))
        a.r("shin_R", (o + 9, (-30 if sgn > 0 else -62, 0, 0)), (o + 14, (-8, 0, 0)))
        for sd in "LR":
            a.key("foot_" + sd, ROT, o + 6, (-35, None, None))
            a.key("foot_" + sd, ROT, o + 14, (8, None, None))
        a.sym("arm", (o, (22, 0, 92)), (o + 5, (8, 0, 116)), (o + 9, (4, 0, 124)), (o + 15, (10, 0, 110)))
        a.sym("arm", (o, (0, 0.0, 0)), (o + 9, (0.012, 0.03, 0)), kind=LOC)
        a.sym("forearm", (o, (55, 0, 0)), (o + 5, (12, 0, 8)), (o + 9, (4, 0, 14)), (o + 15, (26, 0, 0)))
        a.r("head", (o, (6, 0, 0)), (o + 9, (14, sgn * 6, sgn * 9)), (o + 16, (4, 0, 0)))
        a.r("chest", (o, (-4, 0, 0)), (o + 9, (5, sgn * 8, sgn * 3)), (o + 16, (-2, 0, 0)))
    a.ground_w(*gw)
    a.eyes(0, 0.6)
    a.mouth(0, 1.35, 1.9)
    a.mouth(9, 1.45, 2.3)
    a.mouth(20, 1.35, 1.9)
    a.mouth(29, 1.45, 2.3)
    a.r("tail", (0, (0, -25, 0)), (10, (0, 25, 0)), (20, (0, -25, 0)), (30, (0, 25, 0)))
    a.p.update(bob=0.1, bob_period=20, tent=(28, 20), puff=0.06, puff_period=20, sway=6)

    # ---------------------------------------------------------- sad (curvado, suspiro)
    a = new("sad", 60)
    a.r("spine", (0, (-12, 0, 0)), (18, (-8, 0, 0)), (32, (-14, 0, 0)))
    a.r("chest", (0, (-6, 0, 0)), (18, (-1, 0, 0)), (32, (-8, 0, 0)))
    a.r("head", (0, (-22, -6, 3)), (18, (-15, 0, 0)), (32, (-26, 6, -3)), (46, (-24, -2, 2)))
    a.sym("arm", (0, (8, 0, 3)), (18, (4, 0, 6)), (32, (10, 0, 2)))
    a.sym("arm", (0, (0, -0.015, 0)), (18, (0, 0.004, 0)), (32, (0, -0.02, 0)), kind=LOC)
    a.sym("forearm", (0, (8, 0, 0)), (18, (14, 0, 0)), (34, (6, 0, 0)))
    a.r("ear_L", (0, (-8, 0, 48)))
    a.r("ear_R", (0, (-8, 0, -48)))
    a.r("tail", (0, (38, -6, 0)), (30, (40, 6, 0)))
    a.sym("leg", (0, (0, 0, -3)))
    a.eyes(0, 0.55)
    a.eyes(14, 0.55)
    a.eyes(20, 0.75)
    a.eyes(32, 0.5)
    a.blink(48, 0.5)
    a.mouth(0, 0.75, 0.55)
    a.mouth(18, 0.9, 1.1)
    a.mouth(30, 0.75, 0.55)
    a.squash(0, 0.02)
    a.squash(18, -0.01)
    a.squash(32, 0.03)
    a.p.update(bob=0.012, hover=-0.03, tent=(6, 60), puff=0.02, puff_period=60, sway=1.5)

    # ---------------------------------------------------------- hit
    a = new("hit", 16, loop=False)
    arms_neutral(a, 0)
    a.r("root", (0, (0, 0, 0)), (2, (12, 0, -4), "o"), (5, (5, 0, 2)), (8, (-4, 0, -1)), (11, (1.5, 0, 0)), (16, (0, 0, 0)))
    a.r("spine", (0, (0, 0, 0)), (2, (16, 0, 3)), (5, (6, 0, -2)), (8, (-6, 0, 1)), (12, (2, 0, 0)), (16, (0, 0, 0)))
    a.r("chest", (0, (0, 0, 0)), (2, (8, 0, 0)), (6, (3, 0, 0)), (9, (-4, 0, 0)), (16, (0, 0, 0)))
    a.r("head", (0, (0, 0, 0)), (2, (22, 0, -10)), (5, (8, 0, 6)), (8, (-8, 0, -2)), (12, (2, 0, 0)), (16, (0, 0, 0)))
    a.sym("arm", (2, (45, 0, 55)), (6, (25, 0, 30)), (10, (2, 0, 10)), (16, NEUTRAL_ARM))
    a.sym("forearm", (2, (40, 0, 0)), (6, (30, 0, 0)), (16, NEUTRAL_FORE))
    a.squash(0, 0)
    a.squash(2, -0.1)
    a.squash(5, 0.08)
    a.squash(8, -0.03)
    a.squash(11, 0.01)
    a.squash(16, 0)
    a.fwd(0, 0)
    a.fwd(2, -0.05, "o")
    a.fwd(8, -0.03)
    a.fwd(16, 0)
    a.crouch(0, 0)
    a.crouch(5, 10)
    a.crouch(10, 0)
    a.eyes(0, 1)
    a.eyes(1, 0.12, "s")
    a.eyes(8, 0.12)
    a.eyes(11, 1.1)
    a.eyes(16, 1)
    a.mouth(0, 1, 1)
    a.mouth(2, 1.4, 1.8)
    a.mouth(10, 1.1, 1.2)
    a.mouth(16, 1, 1)
    a.p.update(tent=(30, 8), bob=0.0)

    # ---------------------------------------------------------- victory_pose (giro no ar + pose de punho erguido)
    a = new("victory_pose", 40, loop=False)
    a.ground_w((0, 1), (6, 1), (7, 0), (14, 0), (15, 1))
    arms_neutral(a, 0)
    a.crouch(0, 0)
    a.crouch(5, 24 * E)
    a.squash(0, 0)
    a.squash(5, 0.12)
    a.up(0, 0)
    a.up(6, 0)
    a.up(8, 0.16, "o")
    a.up(10, 0.34 * E)
    a.up(14, 0.0, "i")
    a.r("root", (0, (0, 0, 0)), (6, (0, 0, 0)), (14, (0, 360, 0), "o"), (40, (0, 360, 0)))
    a.squash(8, -0.14)
    a.squash(11, 0)
    a.squash(15, 0.12)
    a.squash(19, -0.05)
    a.squash(23, 0.0)
    a.r("leg_L", (8, (-4, 0, 0)), (11, (40, 0, 0)), (14, (8, 0, 0)))
    a.r("shin_L", (8, (-2, 0, 0)), (11, (-80, 0, 0)), (14, (-8, 0, 0)))
    a.r("leg_R", (8, (-4, 0, 0)), (11, (30, 0, 0)), (14, (6, 0, 0)))
    a.r("shin_R", (8, (-2, 0, 0)), (11, (-70, 0, 0)), (14, (-6, 0, 0)))
    a.crouch(16, 18)
    a.crouch(20, 2)
    a.key("leg_L", ROT, 16, (None, None, 0))
    a.key("leg_L", ROT, 20, (None, None, -12))
    a.key("leg_L", ROT, 40, (None, None, -12))
    a.key("leg_R", ROT, 16, (None, None, 0))
    a.key("leg_R", ROT, 20, (None, None, 4))
    a.key("leg_R", ROT, 40, (None, None, 4))
    a.crouch(24, 0)
    a.crouch(40, 0)
    a.sym("arm", (5, (-35, 0, 14)), (9, (20, 0, 22)), (12, (10, 0, 16)))
    a.sym("forearm", (5, (25, 0, 0)), (9, (100, 0, 0)), (12, (100, 0, 0)))
    a.r("arm_R", (16, (30, 0, 80)), (20, (10, 0, 128)), (24, (8, 0, 120)), (40, (8, 0, 121)))
    a.l("arm_R", (14, (0, 0, 0)), (20, (0.012, 0.035, 0)), (40, (0.01, 0.03, 0)))
    a.r("forearm_R", (16, (60, 0, 0)), (20, (0, 0, 14)), (24, (4, 0, 10)), (40, (4, 0, 10)))
    a.r("arm_L", (16, (0, 0, -40)), (20, (-12, 0, -62)), (24, (-8, 0, -55)), (40, (-8, 0, -55)))
    a.r("forearm_L", (16, (40, 0, 0)), (20, (40, 0, 95)), (24, (35, 0, 88)), (40, (35, 0, 88)))
    a.r("spine", (0, (0, 0, 0)), (5, (-12, 0, 0)), (9, (2, 0, 0)), (15, (-8, 0, 0)), (20, (4, 0, 4)), (24, (3, 0, 3)), (40, (3, 0, 3)))
    a.r("chest", (0, (0, 0, 0)), (15, (0, 0, 0)), (20, (6, -8, 0)), (24, (5, -6, 0)), (40, (5, -6, 0)))
    a.r("head", (0, (0, 0, 0)), (5, (6, 0, 0)), (12, (-5, 0, 0)), (16, (6, 0, 0)), (20, (8, 14, -10)), (24, (6, 10, -8)), (40, (6, 10, -8)))
    a.eyes(0, 1)
    a.eyes(5, 0.7)
    a.eyes(10, 1)
    a.eyes(16, 0.6)
    a.eyes(21, 1.05)
    a.eyes(26, 0.85)
    a.blink(34, 0.85)
    a.mouth(0, 1, 1)
    a.mouth(20, 1.3, 1.6)
    a.mouth(40, 1.25, 1.4)
    a.p.update(tent=(24, 14), bob=0.0)

    # ---------------------------------------------------------- defeat (cambaleia e cai sentado)
    a = new("defeat", 40, loop=False)
    a.ground_w((0, 1), (12, 1), (14, 0))
    arms_neutral(a, 0)
    a.crouch(0, 0)
    a.r("spine", (0, (0, 0, 0)), (5, (10, 0, -4)), (10, (-6, 0, 3)), (17, (12, 0, 0)), (22, (-4, 0, 0)), (30, (-12, 0, 2)), (40, (-13, 0, -2)))
    a.r("chest", (0, (0, 0, 0)), (5, (4, 0, 0)), (17, (6, 0, 0)), (30, (-5, 0, 0)), (40, (-6, 0, 0)))
    a.r("head", (0, (0, 0, 0)), (5, (12, 0, 6)), (10, (-8, 0, -4)), (17, (12, 0, 0)), (22, (-10, 0, 0)), (30, (-16, -6, 4)), (36, (-18, 5, -4)), (40, (-17, 3, -3)))
    a.sym("arm", (5, (-20, 0, 40)), (10, (10, 0, 30)), (17, (50, 0, 70)), (22, (20, 0, 30)), (30, (22, 0, 12)), (40, (24, 0, 10)))
    a.sym("forearm", (5, (30, 0, 0)), (17, (40, 0, 0)), (22, (25, 0, 0)), (30, (15, 0, 0)), (40, (14, 0, 0)))
    a.fwd(0, 0)
    a.fwd(5, -0.03)
    a.fwd(40, -0.03)
    a.crouch(5, 4)
    a.crouch(10, 30)
    a.up(0, 0)
    a.up(13, 0)
    a.up(17, -0.20 if legs else -0.08, "i")
    a.up(21, -0.165 if legs else -0.05)
    a.up(25, -0.20 if legs else -0.08)
    a.up(40, -0.20 if legs else -0.08)
    a.sym("leg", (17, (82, 0, 8)), (21, (75, 0, 10)), (25, (82, 0, 12)), (40, (82, 0, 12)))
    a.sym("shin", (17, (-6, 0, 0)), (21, (-14, 0, 0)), (25, (-5, 0, 0)), (40, (-5, 0, 0)))
    a.key("foot_L", ROT, 17, (100, None, None))
    a.key("foot_R", ROT, 17, (100, None, None))
    a.key("foot_L", ROT, 40, (95, None, None))
    a.key("foot_R", ROT, 40, (95, None, None))
    a.squash(0, 0)
    a.squash(5, -0.04)
    a.squash(10, 0.05)
    a.squash(15, -0.05)
    a.squash(18, 0.14, "o")
    a.squash(22, -0.04)
    a.squash(26, 0.02)
    a.squash(30, 0.03)
    a.squash(40, 0.12 if fl else 0.04)
    a.r("ear_L", (0, (0, 0, 0)), (24, (0, 0, 0)), (32, (-10, 0, 50)), (40, (-10, 0, 52)))
    a.r("ear_R", (0, (0, 0, 0)), (24, (0, 0, 0)), (32, (-10, 0, -50)), (40, (-10, 0, -52)))
    a.r("tail", (0, (0, 0, 0)), (24, (0, 0, 0)), (32, (40, 0, 0)), (40, (42, 0, 0)))
    a.eyes(0, 1)
    a.eyes(5, 1.3)
    a.eyes(12, 1.2)
    a.eyes(18, 0.1, "s")
    a.eyes(21, 0.1)
    a.eyes(25, 0.7)
    a.eyes(30, 0.25)
    a.eyes(40, 0.15)
    a.mouth(0, 1, 1)
    a.mouth(5, 1.3, 2.0)
    a.mouth(18, 1.2, 1.6)
    a.mouth(30, 0.8, 0.5)
    a.mouth(40, 0.8, 0.5)
    a.p.update(tent=(10, 30), bob=0.0, puff=0.015)

    # ---------------------------------------------------------- wave (tchau com o antebraco)
    a = new("wave", 30)
    a.r("arm_R", (0, (12, 0, 112)), (7, (10, 0, 116)), (15, (12, 0, 112)), (22, (10, 0, 116)))
    a.l("arm_R", (0, (0.01, 0.03, 0)))
    a.r("forearm_R", (0, (16, 0, -28)), (7, (12, 0, 18)), (15, (16, 0, -28)), (22, (12, 0, 18)))
    a.r("hand_R", (0, (0, 0, -10)), (7, (0, 0, 10)), (15, (0, 0, -10)), (22, (0, 0, 10)))
    a.r("arm_L", (0, (2, 0, -9)), (15, (4, 0, -11)))
    a.r("forearm_L", (0, (14, 0, 0)), (15, (18, 0, 0)))
    a.r("chest", (0, (2, 4, -4)), (15, (2, 6, -5)))
    a.r("spine", (0, (0, 0, -2)), (15, (0, 0, -3)))
    a.r("head", (0, (6, 4, 7)), (8, (8, 6, 9)), (15, (6, 4, 7)), (23, (8, 6, 9)))
    a.crouch(0, 3)
    a.crouch(7, 7)
    a.crouch(15, 3)
    a.crouch(22, 7)
    a.eyes(0, 0.7)
    a.mouth(0, 1.3, 1.5)
    a.r("tail", (0, (0, -20, 0)), (15, (0, 20, 0)))
    a.p.update(bob=0.025, bob_period=15, tent=(14, 15), puff_period=30)

    # ========================================================== NOVAS
    # ---------------------------------------------------------- dance (loop festivo, 150 bpm)
    a = new("dance", 48)
    for i, b in enumerate((0, 12, 24, 36)):
        sg = 1 if i % 2 == 0 else -1
        a.crouch(b, 14)
        a.crouch(b + 6, 3)
        a.squash(b, 0.06)
        a.squash(b + 4, -0.03)
        a.squash(b + 8, 0.0)
        a.r("hips", (b, (0, -sg * 6, sg * 8)), (b + 6, (0, 0, sg * 2)))
        a.r("spine", (b, (-2, sg * 4, -sg * 9)), (b + 6, (2, 0, -sg * 2)))
        a.r("head", (b, (-10, -sg * 6, sg * 9)), (b + 6, (6, -sg * 3, sg * 3)))
        # joelho levanta no contratempo
        sd = "L" if sg > 0 else "R"
        a.key("leg_" + sd, ROT, b + 6, (34, None, None))
        a.key("shin_" + sd, ROT, b + 6, (-64, None, None))
        a.key("foot_" + sd, ROT, b + 6, (-10, None, None))
    # 1a metade: aponta "disco" alternando; 2a: maos para cima marcando o tempo
    a.r("arm_R", (0, (10, 0, 122)), (10, (10, 0, 122)), (12, (40, 0, -12)), (22, (40, 0, -12)),
        (24, (0, 0, 98)), (30, (0, 0, 124)), (36, (0, 0, 98)), (42, (0, 0, 124)))
    a.r("forearm_R", (0, (4, 0, 12)), (10, (4, 0, 12)), (12, (30, 0, 0)), (22, (30, 0, 0)),
        (24, (60, 0, 0)), (30, (6, 0, 14)), (36, (60, 0, 0)), (42, (6, 0, 14)))
    a.r("arm_L", (0, (40, 0, 12)), (10, (40, 0, 12)), (12, (10, 0, -122)), (22, (10, 0, -122)),
        (24, (0, 0, -98)), (30, (0, 0, -124)), (36, (0, 0, -98)), (42, (0, 0, -124)))
    a.r("forearm_L", (0, (30, 0, 0)), (10, (30, 0, 0)), (12, (4, 0, -12)), (22, (4, 0, -12)),
        (24, (60, 0, 0)), (30, (6, 0, -14)), (36, (60, 0, 0)), (42, (6, 0, -14)))
    a.r("chest", (0, (2, 14, 0)), (10, (2, 14, 0)), (12, (2, -14, 0)), (22, (2, -14, 0)), (24, (4, 0, 0)), (30, (6, 0, 0)), (36, (4, 0, 0)), (42, (6, 0, 0)))
    a.eyes(0, 0.7)
    a.mouth(0, 1.25, 1.6)
    a.r("tail", (0, (-10, -25, 0)), (12, (-10, 25, 0)), (24, (-10, -25, 0)), (36, (-10, 25, 0)))
    a.p.update(bob=0.05, bob_period=12, tent=(26, 12), puff=0.06, puff_period=12, sway=7)
    if fl:
        a.r("root", (0, (0, -20, 0)), (12, (0, 20, 0)), (24, (0, -20, 0)), (36, (0, 20, 0)))

    # ---------------------------------------------------------- surprised (susto curto)
    a = new("surprised", 22, loop=False)
    a.ground_w((0, 1), (3, 1), (4, 0), (10, 0), (11, 1))
    arms_neutral(a, 0)
    a.crouch(0, 0)
    a.crouch(2, 10)
    a.squash(0, 0)
    a.squash(2, 0.07)
    a.up(3, 0)
    a.up(6, 0.13, "o")
    a.up(8, 0.13)
    a.up(10, 0.0, "i")
    a.fwd(0, 0)
    a.fwd(3, 0)
    a.fwd(7, -0.05)
    a.fwd(22, -0.05)
    a.squash(5, -0.16)
    a.squash(8, -0.05)
    a.squash(11, 0.1)
    a.squash(15, -0.03)
    a.squash(22, 0)
    a.r("leg_L", (6, (-12, 0, -8)), (8, (-8, 0, -6)))
    a.r("leg_R", (6, (10, 0, 6)), (8, (14, 0, 4)))
    a.r("shin_R", (6, (-40, 0, 0)), (8, (-30, 0, 0)))
    a.crouch(11, 16)
    a.crouch(15, 4)
    a.crouch(22, 0)
    a.key("leg_L", ROT, 11, (None, None, 0))
    a.key("leg_R", ROT, 11, (None, None, 0))
    a.sym("arm", (2, (-10, 0, 20)), (5, (25, 0, 112)), (8, (28, 0, 104)), (11, (55, 0, 48)), (15, (40, 0, 30)), (22, (14, 0, 12)))
    a.sym("forearm", (2, (20, 0, 0)), (5, (50, 0, 0)), (8, (40, 0, 0)), (11, (100, 0, 0)), (15, (85, 0, 0)), (22, (30, 0, 0)))
    a.r("spine", (0, (0, 0, 0)), (2, (-5, 0, 0)), (5, (12, 0, 0)), (11, (-4, 0, 0)), (15, (3, 0, 0)), (22, (2, 0, 0)))
    a.r("head", (0, (0, 0, 0)), (2, (-6, 0, 0)), (5, (14, 0, 0)), (11, (-6, 0, 0)), (15, (4, 0, 2)), (22, (2, 0, 2)))
    a.eyes(0, 1)
    a.eyes(2, 0.5)
    a.eyes(4, 1.38, "o")
    a.eyes(12, 1.3)
    a.eyes(22, 1.1)
    a.mouth(0, 1, 1)
    a.mouth(4, 1.6, 2.5, "o")
    a.mouth(12, 1.4, 1.9)
    a.mouth(22, 1.15, 1.2)
    a.r("ear_L", (0, (0, 0, 0)), (4, (-8, 0, -14)), (14, (-4, 0, -6)), (22, (0, 0, 0)))
    a.r("ear_R", (0, (0, 0, 0)), (4, (-8, 0, 14)), (14, (-4, 0, 6)), (22, (0, 0, 0)))
    a.r("tail", (0, (0, 0, 0)), (4, (-40, 0, 0)), (14, (-25, 0, 0)), (22, (-8, 0, 0)))
    a.sc("tail", (0, 1.0), (4, 1.25), (22, 1.05))
    a.l("brow", (0, (0, 0, 0)), (4, (0, 0.03, 0)), (22, (0, 0.012, 0)))
    a.p.update(tent=(30, 8), bob=0.0)

    # ---------------------------------------------------------- think (mao no queixo)
    a = new("think", 60)
    # bracos curtinhos: a mao esquerda coca a lateral da cabeca, a direita descansa a frente
    a.side("arm", "L", (0, (2, 0, 122)), (30, (4, 0, 125)))
    a.side("forearm", "L", (0, (6, 0, -10)), (30, (8, 0, -8)))
    a.side("hand", "L", (0, (0, 0, 0)), (36, (0, 0, 0)), (38, (-22, 0, 0), "o"), (40, (6, 0, 0)), (42, (-22, 0, 0), "o"), (44, (6, 0, 0)),
           (46, (-22, 0, 0), "o"), (49, (0, 0, 0)))
    a.side("forearm", "L", (36, (6, 0, -8)), (38, (16, 0, -8)), (40, (4, 0, -8)), (42, (16, 0, -8)), (44, (4, 0, -8)), (46, (16, 0, -8)), (50, (7, 0, -9)))
    a.r("arm_R", (0, (30, 0, 10)), (30, (33, 0, 11)))
    a.r("forearm_R", (0, (62, 0, -25)), (30, (66, 0, -25)))
    a.r("spine", (0, (-2, 0, 0)), (30, (-1, 0, 0)))
    a.r("chest", (0, (0, 6, 0)), (30, (1, 4, 0)))
    a.r("head", (0, (8, 10, 9)), (14, (10, 12, 10)), (28, (6, -6, 7)), (44, (7, -8, 8)), (54, (8, 8, 9)))
    a.r("hips", (0, (0, 0, 2)), (30, (0, 0, 2.5)))
    a.key("foot_L", ROT, 0, (0, None, None))
    for f0 in (6, 12, 18):
        a.key("foot_L", ROT, f0, (0, None, None), "o")
        a.key("foot_L", ROT, f0 + 3, (22, None, None), "i")
    a.key("foot_L", ROT, 24, (0, None, None))
    a.eyes(0, 0.85)
    a.blink(32, 0.85)
    a.mouth(0, 0.8, 0.6)
    a.mouth(30, 0.95, 0.5)
    a.r("ear_L", (0, (0, 0, 6)), (26, (0, 0, -4)))
    a.r("ear_R", (0, (0, 0, -4)), (26, (0, 0, 6)))
    a.r("tail", (0, (0, -10, 0)), (30, (0, 10, 0)))
    a.p.update(bob=0.02, tent=(8, 60), puff=0.025, puff_period=60)

    # ---------------------------------------------------------- cheer_jump (pulo de comemoracao)
    a = new("cheer_jump", 30, loop=False)
    a.ground_w((0, 1), (6, 1), (7, 0), (19, 0), (20, 1))
    arms_neutral(a, 0)
    a.crouch(0, 0)
    a.crouch(5, 32 * E)
    a.squash(0, 0)
    a.squash(5, 0.16)
    a.up(0, 0)
    a.up(6, 0)
    a.up(8, 0.2, "o")
    a.up(12, 0.5 * E)
    a.up(14, 0.48 * E, "i")
    a.up(19, 0.0)
    a.squash(8, -0.16)
    a.squash(12, -0.02)
    a.squash(16, -0.04)
    a.squash(20, 0.15, "o")
    a.squash(25, -0.04)
    a.squash(30, 0)
    a.r("root", (0, (0, 0, 0)), (7, (0, 0, 0)), (12, (9, 0, 0)), (16, (6, 0, 0)), (20, (0, 0, 0)))
    a.sym("leg", (8, (-8, 0, 0)), (12, (-12, 0, -8)), (16, (-4, 0, -6)), (19, (8, 0, 0)))
    a.sym("shin", (8, (-4, 0, 0)), (12, (-95, 0, 0)), (16, (-60, 0, 0)), (19, (-12, 0, 0)))
    for sd in "LR":
        a.key("foot_" + sd, ROT, 8, (-50, None, None))
        a.key("foot_" + sd, ROT, 12, (-60, None, None))
        a.key("foot_" + sd, ROT, 18, (12, None, None))
    a.crouch(21, 22)
    a.crouch(25, 4)
    a.crouch(30, 0)
    a.sym("leg", (21, (None, 0, 0)))
    a.sym("arm", (5, (-48, 0, 12)), (8, (60, 0, 80)), (12, (6, 0, 124)), (16, (6, 0, 118)), (21, (14, 0, 100)), (25, (8, 0, 116)), (30, (10, 0, 40)))
    a.sym("arm", (5, (0, 0, 0)), (12, (0.012, 0.035, 0)), (25, (0.01, 0.03, 0)), (30, (0, 0, 0)), kind=LOC)
    a.sym("forearm", (5, (22, 0, 0)), (8, (40, 0, 0)), (12, (4, 0, 14)), (16, (8, 0, 10)), (21, (45, 0, 0)), (25, (12, 0, 10)), (30, (30, 0, 0)))
    a.r("spine", (0, (0, 0, 0)), (5, (-16, 0, 0)), (8, (4, 0, 0)), (12, (10, 0, 0)), (16, (6, 0, 0)), (21, (-10, 0, 0)), (25, (2, 0, 0)), (30, (0, 0, 0)))
    a.r("head", (0, (0, 0, 0)), (5, (8, 0, 0)), (12, (16, 0, 0)), (21, (-6, 0, 0)), (25, (6, 0, 3)), (30, (3, 0, 0)))
    a.eyes(0, 1)
    a.eyes(5, 0.5)
    a.eyes(9, 1.1)
    a.eyes(12, 0.6)
    a.eyes(30, 0.75)
    a.mouth(0, 1, 1)
    a.mouth(9, 1.4, 2.2)
    a.mouth(30, 1.3, 1.6)
    a.p.update(tent=(30, 10), bob=0.0)

    # ---------------------------------------------------------- taunt (provocacao: "nananana" + risada)
    a = new("taunt", 46, loop=False)
    arms_neutral(a, 0)
    a.r("spine", (0, (0, 0, 0)), (6, (6, 0, 0)), (10, (-6, 0, 0)), (28, (-6, 0, 0)), (32, (10, 0, 0)), (42, (8, 0, 0)), (46, (0, 0, 0)))
    a.r("chest", (0, (0, 0, 0)), (6, (3, 0, 0)), (10, (-4, 0, 0)), (28, (-4, 0, 0)), (46, (0, 0, 0)))
    a.sym("arm", (6, (20, 0, 60)), (10, (0, 0, 126)), (27, (2, 0, 124)), (31, (35, 0, 20)), (42, (35, 0, 20)), (46, NEUTRAL_ARM))
    a.sym("forearm", (6, (40, 0, 0)), (10, (5, 0, -10)), (27, (5, 0, -10)), (31, (70, 0, -20)), (42, (70, 0, -20)), (46, NEUTRAL_FORE))
    # maos balancando ao lado da cabeca
    a.r("head", (0, (0, 0, 0)), (6, (6, 0, 0)))
    a.r("hips", (0, (0, 0, 0)), (6, (0, 0, 0)))
    for i, f0 in enumerate(range(10, 28, 3)):
        sg = 1 if i % 2 == 0 else -1
        a.sym("hand", (f0, (sg * 28, 0, 0)))
        a.sym("forearm", (f0, (8 + sg * 8, 0, -10)))
        a.r("head", (f0, (-4, sg * 4, sg * 11)))
        a.r("hips", (f0, (0, sg * 6, -sg * 6)))
    a.sym("hand", (0, (0, 0, 0)), (6, (0, 0, 0)), (29, (0, 0, 0)))
    a.r("hips", (29, (0, 0, 0)), (46, (0, 0, 0)))
    # risada
    a.r("head", (29, (2, 0, 0)))
    a.r("chest", (29, (-2, 0, 0)))
    for f0 in range(31, 43, 3):
        a.r("head", (f0, (14, 0, 0)), (f0 + 1.5, (20, 0, 2)))
        a.r("chest", (f0, (6, 0, 0)), (f0 + 1.5, (10, 0, 0)))
        a.squash(f0, 0.035)
        a.squash(f0 + 1.5, -0.02)
    a.r("head", (46, (0, 0, 0)))
    a.squash(0, 0)
    a.squash(28, 0)
    a.squash(46, 0)
    a.r("hat", (0, (0, 0, 0)), (28, (0, 0, 0)), (31, (-8, 0, -16)), (42, (-8, 0, -14)), (46, (0, 0, 0)))
    a.l("brow", (0, (0, 0, 0)), (10, (0, 0.03, 0)), (14, (0, 0.0, 0)), (18, (0, 0.03, 0)), (22, (0, 0.0, 0)), (26, (0, 0.03, 0)), (30, (0, 0, 0)))
    a.r("brow", (0, (0, 0, 0)), (10, (0, 0, 10)), (18, (0, 0, -10)), (26, (0, 0, 10)), (30, (0, 0, 0)))
    a.eyes(0, 1)
    a.eyes(8, 0.62)
    a.eyes(28, 0.62)
    a.eyes(31, 0.2)
    a.eyes(42, 0.2)
    a.eyes(46, 1)
    a.mouth(0, 1, 1)
    a.mouth(10, 1.3, 0.7)
    a.mouth(28, 1.3, 0.7)
    a.mouth(31, 1.5, 2.2)
    a.mouth(42, 1.5, 2.2)
    a.mouth(46, 1, 1)
    a.r("tail", (0, (0, 0, 0)), (10, (-15, -30, 0)), (14, (-15, 30, 0)), (18, (-15, -30, 0)), (22, (-15, 30, 0)), (26, (-15, -30, 0)), (30, (0, 0, 0)))
    a.p.update(tent=(22, 6), puff=0.05, puff_period=6, bob=0.0)

    # ---------------------------------------------------------- sit_ride (sentado em veiculo; origem = assento)
    a = new("sit_ride", 40, ground=False)
    seat = -0.20 if legs else -0.12
    a.up(0, seat)
    a.up(18, seat)
    a.up(21, seat + 0.03, "o")
    a.up(24, seat - 0.005)
    a.up(28, seat)
    a.add("root", LOC, lambda f: (0, 0.004 * math.sin(2 * math.pi * f * 10 / 40), 0))
    a.squash(0, 0)
    a.squash(18, 0)
    a.squash(21, -0.04)
    a.squash(24, 0.06)
    a.squash(29, 0)
    a.sym("leg", (0, (80, 0, 8)))
    a.sym("shin", (0, (-78, 0, 0)))
    a.key("foot_L", ROT, 0, (8, None, None))
    a.key("foot_R", ROT, 0, (8, None, None))
    a.r("spine", (0, (-8, 0, 0)), (20, (-8, 0, 0)), (23, (-2, 0, 0)), (28, (-9, 0, 0)))
    a.r("chest", (0, (-3, 0, 0)))
    a.r("head", (0, (10, 0, 0)), (6, (10, 0, 0)), (11, (8, 18, 3)), (17, (8, 18, 3)), (21, (14, 0, 0)), (26, (6, 0, 0)), (32, (10, -10, -2)), (37, (10, -2, 0)))
    a.sym("arm", (0, (58, 0, 8)), (20, (58, 0, 8)), (23, (64, 0, 9)), (28, (57, 0, 8)))
    a.sym("forearm", (0, (24, 0, 0)), (20, (24, 0, 0)), (23, (16, 0, 0)), (28, (25, 0, 0)))
    a.eyes(0, 1)
    a.blink(9)
    a.eyes(20, 1)
    a.eyes(22, 1.15)
    a.eyes(27, 1)
    a.mouth(0, 1.1, 1.1)
    a.p.update(bob=0.006, bob_period=10, tent=(10, 20), puff=0.025, puff_period=20, wind=10)

    # ---------------------------------------------------------- fall (loop: caindo, bracos em moinho)
    a = new("fall", 24, ground=False)
    w = 2 * math.pi / 24
    a.up(0, 0.04)
    a.add("root", ROT, lambda f: (8 * math.sin(w * f), 4 * math.sin(w * f + 1), 10 * math.sin(w * f + 0.5)))
    a.add("spine", ROT, lambda f: (-6 * math.sin(w * f + 0.8), 0, -6 * math.sin(w * f + 1.2)))
    a.add("head", ROT, lambda f: (12 + 6 * math.sin(2 * w * f), 0, -8 * math.sin(w * f + 1.8)))
    a.add("arm_R", ROT, lambda f: (35 * math.sin(2 * w * f), 0, 98 + 24 * math.cos(2 * w * f)))
    a.add("arm_L", ROT, lambda f: (35 * math.sin(2 * w * f + math.pi), 0, -(98 + 24 * math.cos(2 * w * f + math.pi))))
    a.add("forearm_R", ROT, lambda f: (40 + 25 * math.sin(2 * w * f - 1), 0, 0))
    a.add("forearm_L", ROT, lambda f: (40 + 25 * math.sin(2 * w * f + math.pi - 1), 0, 0))
    a.add("leg_L", ROT, lambda f: (20 + 30 * math.sin(2 * w * f), 0, -8))
    a.add("leg_R", ROT, lambda f: (20 + 30 * math.sin(2 * w * f + math.pi), 0, 8))
    a.add("shin_L", ROT, lambda f: (-45 - 30 * math.sin(2 * w * f + 1.2), 0, 0))
    a.add("shin_R", ROT, lambda f: (-45 - 30 * math.sin(2 * w * f + math.pi + 1.2), 0, 0))
    a.add("ear_L", ROT, lambda f: (-10, 0, -20 + 10 * math.sin(4 * w * f)))
    a.add("ear_R", ROT, lambda f: (-10, 0, 20 - 10 * math.sin(4 * w * f)))
    a.add("tail", ROT, lambda f: (-35, 25 * math.sin(2 * w * f), 0))
    a.add("hat", LOC, lambda f: (0, 0.02 + 0.01 * math.sin(4 * w * f), 0))
    a.add("hat", ROT, lambda f: (6 * math.sin(2 * w * f), 0, 8 * math.sin(2 * w * f + 1)))
    a.squash(0, -0.06)
    a.eyes(0, 1.35)
    a.mouth(0, 1.6, 2.4)
    a.mouth(6, 1.5, 2.0)
    a.mouth(12, 1.6, 2.4)
    a.mouth(18, 1.5, 2.0)
    a.l("brow", (0, (0, 0.03, 0)))
    a.p.update(bob=0.02, bob_period=12, tent=(35, 8), puff=0.06, puff_period=8, wind=20, sway=0)

    # ---------------------------------------------------------- pick_up (termina segurando no peito)
    a = new("pick_up", 26, loop=False)
    arms_neutral(a, 0)
    a.crouch(0, 0)
    a.crouch(4, -2)
    a.crouch(11, 34, "o")
    a.crouch(14, 32)
    a.crouch(17, 22)
    a.crouch(22, 3)
    a.crouch(26, 0)
    a.r("spine", (0, (0, 0, 0)), (4, (4, 0, 0)), (11, (-34, 0, 0), "o"), (14, (-30, 0, 0)), (17, (-20, 0, 0)), (22, (5, 0, 0)), (26, (2, 0, 0)))
    a.r("chest", (0, (0, 0, 0)), (4, (2, 0, 0)), (11, (-14, 0, 0)), (14, (-10, 0, 0)), (22, (3, 0, 0)), (26, (1, 0, 0)))
    a.r("head", (0, (0, 0, 0)), (4, (-14, 0, 0)), (11, (-2, 0, 0)), (14, (-6, 0, 0)), (22, (2, 0, 0)), (26, (0, 0, 0)))
    a.sym("arm", (4, (-12, 0, 12)), (11, (62, 0, 6)), (14, (58, 0, 4)), (17, (55, 0, 4)), (22, (44, 0, 2)), (26, (42, 0, 3)))
    a.sym("forearm", (4, (20, 0, 0)), (11, (8, 0, -6)), (14, (12, 0, -8)), (17, (40, 0, -8)), (22, (82, 0, -10)), (26, (78, 0, -10)))
    a.squash(0, 0)
    a.squash(4, -0.03)
    a.squash(11, 0.06)
    a.squash(14, 0.05)
    a.squash(20, -0.04)
    a.squash(26, 0)
    if fl:
        a.up(0, 0)
        a.up(11, -0.06)
        a.up(17, -0.04)
        a.up(26, 0)
    a.eyes(0, 1)
    a.eyes(11, 0.9)
    a.eyes(15, 0.45)
    a.eyes(19, 0.45)
    a.eyes(24, 1)
    a.mouth(0, 1, 1)
    a.mouth(15, 1.2, 0.5)
    a.mouth(22, 1, 1)
    a.p.update(tent=(14, 13), bob=0.0)

    # ---------------------------------------------------------- throw (comeca da pose de segurar)
    a = new("throw", 24, loop=False)
    a.sym("arm", (0, (42, 0, 3)), (3, (90, 0, 10)), (7, (150, 0, 32), "i"), (10, (88, 0, 10), "o"), (13, (28, 0, 14)), (18, (8, 0, 9)), (24, NEUTRAL_ARM))
    a.sym("forearm", (0, (78, 0, -10)), (3, (90, 0, -6)), (7, (60, 0, 0), "i"), (10, (6, 0, 0)), (13, (14, 0, 0)), (18, (20, 0, 0)), (24, NEUTRAL_FORE))
    a.r("spine", (0, (2, 0, 0)), (3, (6, 0, 0)), (7, (14, 0, 0), "i"), (10, (-20, 0, 0), "o"), (13, (-24, 0, 0)), (18, (-4, 0, 0)), (24, (0, 0, 0)))
    a.r("chest", (0, (1, 0, 0)), (7, (8, 0, 0), "i"), (10, (-10, 0, 0)), (14, (-8, 0, 0)), (24, (0, 0, 0)))
    a.r("head", (0, (0, 0, 0)), (7, (2, 0, 0)), (10, (-4, 0, 0)), (14, (8, 0, 0)), (24, (0, 0, 0)))
    a.r("leg_L", (0, (0, 0, 0)), (5, (16, 0, 0)), (10, (22, 0, 0)), (18, (6, 0, 0)), (24, (0, 0, 0)))
    a.r("shin_L", (0, (0, 0, 0)), (5, (-30, 0, 0)), (10, (-10, 0, 0)), (24, (0, 0, 0)))
    a.r("leg_R", (0, (0, 0, 0)), (5, (-6, 0, 0)), (10, (-18, 0, 0)), (18, (-4, 0, 0)), (24, (0, 0, 0)))
    a.r("shin_R", (0, (0, 0, 0)), (5, (-6, 0, 0)), (10, (-18, 0, 0)), (24, (0, 0, 0)))
    a.squash(0, 0)
    a.squash(6, 0.07)
    a.squash(10, -0.08)
    a.squash(14, 0.03)
    a.squash(24, 0)
    a.eyes(0, 1)
    a.eyes(6, 0.5)
    a.eyes(10, 1.15)
    a.eyes(24, 1)
    a.mouth(0, 1, 1)
    a.mouth(6, 1.2, 0.5)
    a.mouth(10, 1.4, 2.0)
    a.mouth(24, 1, 1)
    a.p.update(tent=(20, 10), bob=0.0)

    assert [x.name for x in acts] == ANIM_NAMES, [x.name for x in acts]
    for a in acts:
        bake(rig, a, c)
    return acts


def debug_pose(rig, items):
    """DEBUG_POSE=acao:quadro,... imprime posicoes de mundo de alguns ossos."""
    for item in items:
        an, fr = item.split(":")
        act = bpy.data.actions.get(an)
        for t in rig.animation_data.nla_tracks:
            t.mute = True
        rig.animation_data.action = act
        bpy.context.scene.frame_set(int(fr))
        out = []
        for b in os.environ.get("DEBUG_BONES", "hand_R,hand_L,head,mouth,foot_L,foot_R,root").split(","):
            if b in rig.pose.bones:
                pb = rig.pose.bones[b]
                out.append("%s=(%.3f,%.3f,%.3f)>(%.3f,%.3f,%.3f)" % ((b,) + tuple(rig.matrix_world @ pb.head) + tuple(rig.matrix_world @ pb.tail)))
        print("POSE", an, fr, " ".join(out))
        rig.animation_data.action = None
        for t in rig.animation_data.nla_tracks:
            t.mute = False


def build(cid):
    reset()
    c = dict(CHARACTERS[cid])
    c["id"] = cid
    bones = rig_bones(c)
    P = {b[0]: [] for b in bones}
    base_body(c, P)
    c["fn"](c, P)
    rig = build_rig(cid, bones)
    bind_rigid({k: v for k, v in P.items() if v}, rig, cid + "_mesh")
    uv_unwrap_all()
    bpy.context.scene.render.fps = 30
    anims(rig, c)
    dbg = os.environ.get("DEBUG_POSE")
    if dbg:
        debug_pose(rig, dbg.split(","))
    if os.environ.get("NO_EXPORT"):
        return
    export_glb(os.path.join(ASSETS, "characters", cid, cid + ".glb"), animations=True)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for cid in (argv or list(CHARACTERS.keys())):
        build(cid)
