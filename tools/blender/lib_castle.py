"""Construtores de castelos de brinquedo do Festival dos Mundos (estilo festival/circo/confeitaria).

Tudo autorado com formas explicitas (cilindros, cones, caixas arredondadas). Convencoes:
  * Coordenadas do Blender (Z para cima). A FRENTE de um castelo olha para -Y (para a camera
    padrao dos tabuleiros). `toy_castle(..., yaw=...)` gira o conjunto inteiro.
  * Prefixos animados (scripts/boards/board_env.gd):
      sway_*  bandeirolas/estandartes     spin_*  cata-ventos (eixo vertical)
      spin_*_blade*  catavento de pas (gira no eixo Y do Blender, frente -Y)
      glow_*  lanternas, tochas e cristais que pulsam
  * Funcoes de baixo nivel recebem posicoes no mundo. `castle_group(loc, yaw, s)` e um contexto
    que constroi em coordenadas locais (origem 0,0,0) e depois posiciona/gira/escala tudo que foi
    criado dentro dele (as partes estaticas viram um unico objeto `<nome>_body`).

Uso tipico:
    from lib_castle import *
    pts = toy_castle("castle_porto", (0, 17, 0.0), s=0.9, pal="porto", yaw=0.0)
"""
import math
from contextlib import contextmanager
from mathutils import Matrix, Vector
from lib import *
from lib import box as _lib_box


def box(name, loc, size, material=None, bevel=0.05, segs=1, rot=(0, 0, 0)):
    """Caixa arredondada mais leve (1 segmento de chanfro): castelos tem centenas de pecas."""
    return _lib_box(name, loc, size, material, bevel, segs, rot)

ANIMATED = ("spin_", "bob_", "sway_", "drift_", "glow_", "water_", "draw_", "dyn_")

# ---------------------------------------------------------------- paletas tematicas
PALETTES = {
    # castelo do festival: creme, telhados listrados de circo, glace branco escorrendo
    "festival": dict(wall="#FFF1DC", wall2="#FFE2C2", trim="#F7C873", base="#E9DCC6", base2="#D8C6A8",
                     roofs=["#FF4A5A", "#2F7BFF", "#8A4FFF", "#2DBE6C", "#FF8A2B", "#E2338C"], stripe="#FFF6E5",
                     icing="#FFFFFF", window="#FFE38A", door="#6A3A5A", metal="#E5B54A", wood="#B87A4B",
                     flags=["#FF4A5A", "#FFC83D", "#2DBE6C", "#2F7BFF", "#E2338C", "#8A4FFF"],
                     glass=["#FF6B8A", "#FFE94A", "#5FD8FF", "#B07CFF", "#7DF07A", "#FF8A3D"], flame="#FFB23F",
                     gloss=0.55),
    # Porto das Nuvens: castelo-farol branco e azul-ceu com nuvens
    "porto": dict(wall="#FFFFFF", wall2="#E8F4FF", trim="#7EC8FF", base="#E8DCC4", base2="#D2C6AE",
                  roofs=["#2F7BFF", "#5A6CFF", "#3EB5FF", "#FF6B5A"], stripe="#FFFFFF", icing="#FFFFFF",
                  window="#FFF59A", door="#2F4E8A", metal="#E5B54A", wood="#B87A4B",
                  flags=["#2F7BFF", "#FFFFFF", "#FFC83D", "#FF6B5A"], glass=["#5FD8FF", "#FFFFFF", "#2F7BFF", "#FFE94A"],
                  flame="#FFE94A", gloss=0.45),
    # Floresta dos Relogios: madeira e musgo, telhados verde/laranja, mostradores de relogio
    "floresta": dict(wall="#F2D8A8", wall2="#E3C08A", trim="#8A5A35", base="#9C7A55", base2="#7A5A3A",
                     roofs=["#3FA535", "#FF8A2B", "#2DBE6C", "#C9654A"], stripe="#FFE9A8", icing="#FFF1DC",
                     window="#FFD86A", door="#5C3A22", metal="#E5B54A", wood="#8A5A35",
                     flags=["#FF8A2B", "#FFE94A", "#2DBE6C", "#FF4A5A"], glass=["#FFE94A", "#7DF07A", "#FF8A3D", "#5FD8FF"],
                     flame="#FFB23F", gloss=0.7),
    # Mercado Flutuante: terracota com toldos listrados
    "mercado": dict(wall="#FFD9A8", wall2="#F2B27A", trim="#FFF1DC", base="#E9D9B8", base2="#C9A87A",
                    roofs=["#FF4A5A", "#FFC83D", "#2DBE6C", "#2F7BFF", "#E2338C"], stripe="#FFFFFF", icing="#FFFFFF",
                    window="#FFE38A", door="#8A3A2A", metal="#E5B54A", wood="#B87A4B",
                    flags=["#FF4A5A", "#FFC83D", "#2DBE6C", "#E2338C"], glass=["#FF6B8A", "#FFE94A", "#5FD8FF", "#7DF07A"],
                    flame="#FFB23F", gloss=0.6),
    # Vulcao de Vidro: fortaleza de vidro lilas com brilho de lava
    "vulcao": dict(wall="#C9B2FF", wall2="#A98AF0", trim="#FF8FD0", base="#5A4A7A", base2="#463A62",
                   roofs=["#FF6BB5", "#FFB23F", "#B07CFF", "#FF4A8A"], stripe="#FFE2F4", icing="#FFE2F4",
                   window="#FF9A3D", door="#3A2A5A", metal="#FFD86A", wood="#5A4A7A",
                   flags=["#FF6BB5", "#FFB23F", "#B07CFF"], glass=["#FF6BB5", "#FFB23F", "#B07CFF", "#5FD8FF"],
                   flame="#FF7A2B", gloss=0.12, glassy=True),
    # Estacao Aurora: palacio de gelo
    "aurora": dict(wall="#E4F6FF", wall2="#C8E8FF", trim="#9DF3FF", base="#B8D4F0", base2="#9AB8E0",
                   roofs=["#8FD8FF", "#B07CFF", "#5FA8FF", "#7DF0D0"], stripe="#FFFFFF", icing="#FFFFFF",
                   window="#9DF3FF", door="#4A5A9A", metal="#DDE8FF", wood="#8FA3D6",
                   flags=["#B07CFF", "#5FD8FF", "#7DF0D0", "#FFFFFF"], glass=["#9DF3FF", "#B07CFF", "#7DF0D0", "#FFFFFF"],
                   flame="#9DF3FF", gloss=0.15, glassy=True),
    # Arquipelago de Coral: castelo de areia com conchas
    "coral": dict(wall="#F4D9A0", wall2="#E8C27A", trim="#FF8FA3", base="#E8C27A", base2="#D4A85E",
                  roofs=["#FF8FA3", "#FFB38A", "#7FE0D0", "#FF6B8A"], stripe="#FFF6E5", icing="#FFF6E5",
                  window="#FFE38A", door="#8A5A35", metal="#FFD86A", wood="#B98A5A",
                  flags=["#FF6B8A", "#7FE0D0", "#FFC83D", "#2F7BFF"], glass=["#7FE0D0", "#FF8FA3", "#FFE94A", "#5FD8FF"],
                  flame="#FFB23F", gloss=0.8),
    # Cidadela do Barao: pedra roxa escura com dourado
    "cidadela": dict(wall="#6A6290", wall2="#56507A", trim="#FFC83D", base="#4E4A62", base2="#3E3454",
                     roofs=["#4A1F7A", "#7A3BFF", "#2A1E3A"], stripe="#8A4FFF", icing="#B07CFF",
                     window="#FFD86A", door="#2A1E3A", metal="#FFC83D", wood="#5A3A2A",
                     flags=["#8A4FFF", "#2A1E3A", "#FFC83D"], glass=["#B07CFF", "#FFD86A", "#FF4A8A", "#5FD8FF"],
                     flame="#B07CFF", gloss=0.6),
}


def palette(p):
    return PALETTES[p] if isinstance(p, str) else p


def _wm(pal, key="wall"):
    """Material de parede (vidro brilhante nos temas 'glassy')."""
    col = pal[key]
    if pal.get("glassy"):
        return mat("cw_glass_" + col, col, pal.get("gloss", 0.15), 0.05, emit=col, emit_strength=0.12)
    return mat("cw_" + col, col, pal.get("gloss", 0.6))


def _cm(col, rough=0.5, metal=0.0):
    return mat("cc_" + col, col, rough, metal)


def _glow(col, strength=2.2):
    return mat("cglow_" + col, col, 0.2, emit=col, emit_strength=strength)


def _metal(pal):
    return mat("cmetal_" + pal["metal"], pal["metal"], 0.3, 0.8)


def _origin(o, p):
    bpy.context.scene.cursor.location = p
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    bpy.context.scene.cursor.location = (0, 0, 0)
    return o


# ---------------------------------------------------------------- grupo transformado
@contextmanager
def castle_group(name, loc=(0, 0, 0), yaw=0.0, s=1.0, merge=True):
    """Constroi em coordenadas locais; ao sair, posiciona tudo o que foi criado.
    Partes estaticas sao unidas em `<name>_body`; partes animadas mantem origem e rotacao."""
    before = {o.name for o in bpy.data.objects}
    yield
    M = Matrix.Translation(Vector(loc)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Scale(s, 4)
    new = [o for o in bpy.data.objects if o.name not in before and o.parent is None]
    statics = []
    for o in new:
        o.matrix_world = M @ o.matrix_world
        if o.type != "MESH":
            continue
        if o.name.lower().startswith(ANIMATED):
            # aplica so a escala: a rotacao fica no objeto (cata-ventos giram no eixo local)
            bpy.ops.object.select_all(action="DESELECT")
            o.select_set(True)
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        else:
            apply_all(o)
            statics.append(o)
    if merge and len(statics) > 1:
        join(statics, name + "_body")
    elif merge and len(statics) == 1:
        statics[0].name = name + "_body"


def _xf(pt, loc, yaw, s):
    c, si = math.cos(yaw), math.sin(yaw)
    x, y, z = pt
    return (loc[0] + (x * c - y * si) * s, loc[1] + (x * si + y * c) * s, loc[2] + z * s)


# ---------------------------------------------------------------- pecas basicas
def striped_cone(name, loc, r, h, c1, c2, n=16, r_top=0.0, rough=0.45, rot=(0, 0, 0)):
    """Cone com gomos verticais alternando duas cores (telhado de tenda de circo)."""
    o = cone(name, loc, r, r_top, h, None, n, rot=rot)
    m1 = mat("roof_" + c1, c1, rough)
    m2 = mat("roof_" + c2, c2, rough)
    o.data.materials.clear()
    o.data.materials.append(m1)
    o.data.materials.append(m2)
    step = 2 * math.pi / n
    cx, cy = 0.0, 0.0  # centro local (a origem do objeto fica em loc)
    for p in o.data.polygons:
        c = p.center
        if len(p.vertices) > 4:
            p.material_index = 0
            continue
        a = math.atan2(c.y - cy, c.x - cx) % (2 * math.pi)
        p.material_index = int(a / step) % 2
    return o


def icing_ring(name, loc, r, col, drips=10, s=1.0):
    """Borda de glace com gotas escorrendo (estilo confeitaria)."""
    x, y, z = loc
    m = mat("icing_" + col, col, 0.35)
    parts = [torus(name + "_ring", (x, y, z), r, 0.09 * s, m, seg=max(16, drips * 2), mseg=6)]
    for k in range(drips):
        a = k * 2 * math.pi / drips + 0.2
        ln = (0.16 + 0.1 * (k % 3)) * s
        parts.append(sphere(name + "_drip%d" % k, (x + math.cos(a) * r, y + math.sin(a) * r, z - ln * 0.5), 0.075 * s, (1, 1, 1 + ln * 6), m, 8, 5))
    return join(parts, name)


def finial(name, loc, pal, h=0.5, gem=None):
    x, y, z = loc
    g = _metal(pal)
    parts = [cyl(name + "_rod", (x, y, z + h / 2), 0.035, h, g, 8),
             sphere(name + "_ball", (x, y, z + h * 0.35), 0.09, (1, 1, 1), g, 12, 8)]
    if gem:
        parts.append(sphere(name + "_gem", (x, y, z + h + 0.05), 0.11, (1, 1, 1.4), _glow(gem, 1.5), 8, 6))
    return join(parts, name)


def flag(name, loc, pal, h=1.0, col=None, k=0, pennant=True):
    """Bandeirola em mastro (objeto sway_ com origem na base do mastro)."""
    x, y, z = loc
    col = col or pal["flags"][k % len(pal["flags"])]
    pole = cyl(name + "_pole", (x, y, z + h / 2), 0.03, h, mat("cpole", "#FFFFFF", 0.4), 8)
    top = sphere(name + "_top", (x, y, z + h + 0.04), 0.055, (1, 1, 1), _metal(pal), 8, 6)
    if pennant:
        pts = [(0, 0), (0.62, -0.14), (0, -0.3)]
    else:
        pts = [(0, 0), (0.5, 0), (0.42, -0.17), (0.5, -0.34), (0, -0.34)]
    cloth = extrude_shape(name + "_cloth", pts, 0.025, loc=(x + 0.02, y + 0.012, z + h - 0.02), material=mat("flag_" + col, col, 0.6), rot=(math.pi / 2, 0, 0))
    o = join([pole, top, cloth], name if name.startswith("sway_") else "sway_" + name)
    return _origin(o, (x, y, z))


def window(name, loc, ang, w, h, pal, arch=True, shutters=False, emit=1.6, frame=True):
    """Janela emissiva voltada para a direcao radial `ang` (0 = +X, -pi/2 = frente)."""
    x, y, z = loc
    rz = ang - math.pi / 2
    dx, dy = math.cos(ang), math.sin(ang)
    glow = _glow(pal["window"], emit)
    tm = _cm(pal["trim"], 0.5)
    parts = []
    if frame:
        parts.append(box(name + "_frame", (x - dx * 0.005, y - dy * 0.005, z), (w + 0.12, 0.08, h + 0.12), tm, 0.025, rot=(0, 0, rz)))
    parts.append(box(name + "_glass", (x + dx * 0.03, y + dy * 0.03, z), (w, 0.06, h), glow, 0.015, rot=(0, 0, rz)))
    if arch:
        if frame:
            parts.append(cyl(name + "_archf", (x - dx * 0.005, y - dy * 0.005, z + h / 2), w / 2 + 0.06, 0.08, tm, 10, rot=(math.pi / 2, 0, rz)))
        parts.append(cyl(name + "_arch", (x + dx * 0.03, y + dy * 0.03, z + h / 2), w / 2, 0.06, glow, 10, rot=(math.pi / 2, 0, rz)))
    # cruz da janela
    parts.append(box(name + "_mull", (x + dx * 0.065, y + dy * 0.065, z + 0.02), (0.03, 0.02, h + (w / 2 if arch else 0)), tm, 0.0, rot=(0, 0, rz)))
    parts.append(box(name + "_tran", (x + dx * 0.065, y + dy * 0.065, z + h * 0.1), (w, 0.02, 0.03), tm, 0.0, rot=(0, 0, rz)))
    parts.append(box(name + "_sill", (x + dx * 0.06, y + dy * 0.06, z - h / 2 - 0.05), (w + 0.18, 0.12, 0.05), tm, 0.015, rot=(0, 0, rz)))
    if shutters:
        sc = pal["roofs"][0]
        px, py = -dy, dx  # direcao tangente
        for sd in (-1, 1):
            parts.append(box(name + "_shut", (x + dx * 0.05 + px * sd * (w / 2 + 0.1), y + dy * 0.05 + py * sd * (w / 2 + 0.1), z), (0.14, 0.04, h), _cm(sc, 0.5), 0.015, rot=(0, 0, rz)))
    return join(parts, name)


def rose_window(name, loc, radius, pal, yaw=0.0, petals=8, emit=2.4):
    """Vitral redondo colorido (rosacea) voltado para -Y (girado por yaw)."""
    x, y, z = loc
    parts = []
    glass = pal["glass"]
    for k in range(petals):
        a0 = k * 2 * math.pi / petals
        a1 = (k + 1) * 2 * math.pi / petals
        r0 = radius * 0.32
        pts = [(math.cos(a0) * r0, math.sin(a0) * r0)]
        for j in range(5):
            a = a0 + (a1 - a0) * j / 4
            pts.append((math.cos(a) * radius * 0.92, math.sin(a) * radius * 0.92))
        pts.append((math.cos(a1) * r0, math.sin(a1) * r0))
        col = glass[k % len(glass)]
        parts.append(extrude_shape(name + "_p%d" % k, pts, 0.05, loc=(0, 0, 0), material=_glow(col, emit), rot=(math.pi / 2, 0, 0)))
    parts.append(cyl(name + "_center", (0, -0.03, 0), radius * 0.3, 0.07, _glow(pal["window"], emit + 0.5), 16, rot=(math.pi / 2, 0, 0)))
    tm = _metal(pal)
    parts.append(torus(name + "_rim", (0, -0.04, 0), radius, 0.06, tm, rot=(math.pi / 2, 0, 0), seg=32, mseg=8))
    parts.append(torus(name + "_rim2", (0, -0.04, 0), radius * 0.32, 0.03, tm, rot=(math.pi / 2, 0, 0), seg=20, mseg=6))
    for k in range(petals):
        a = k * 2 * math.pi / petals
        parts.append(box(name + "_spoke%d" % k, (math.cos(a) * radius * 0.62, -0.05, math.sin(a) * radius * 0.62), (radius * 0.62, 0.03, 0.035), tm, 0.0, rot=(0, -a, 0)))
    o = join(parts, name)
    o.rotation_euler = (0, 0, yaw)
    o.location = (x, y, z)
    apply_all(o)
    return o


def merlon_ring(name, loc, r, pal, mh=0.32, key="wall"):
    x, y, z = loc
    n = max(6, int(2 * math.pi * r / 0.42))
    if n % 2:
        n += 1
    m = _wm(pal, key)
    parts = [cyl(name + "_parapet", (x, y, z + 0.12), r, 0.24, m, max(16, n), bevel=0.03)]
    for k in range(0, n, 2):
        a = k * 2 * math.pi / n
        parts.append(box(name + "_m%d" % k, (x + math.cos(a) * (r - 0.08), y + math.sin(a) * (r - 0.08), z + 0.24 + mh / 2), (0.24, 0.2, mh), m, 0.04, rot=(0, 0, a + math.pi / 2)))
    return join(parts, name)


def merlon_rect(name, loc, w, d, pal, mh=0.32, key="wall"):
    x, y, z = loc
    m = _wm(pal, key)
    parts = []
    for sx, sy, L, rot in ((0, -1, w, 0), (0, 1, w, 0), (-1, 0, d, math.pi / 2), (1, 0, d, math.pi / 2)):
        n = max(2, int(L / 0.42))
        for k in range(n + 1):
            if k % 2:
                continue
            t = -L / 2 + L * k / n
            px = x + (t if sx == 0 else sx * (w / 2 - 0.1))
            py = y + (t if sy == 0 else sy * (d / 2 - 0.1))
            parts.append(box(name + "_m", (px, py, z + mh / 2), (0.24, 0.2, mh), m, 0.04, rot=(0, 0, rot)))
    return join(parts, name)


# ---------------------------------------------------------------- torres
def round_tower(name, loc, r, h, pal, roof="cone", roof_col=None, stripe=True, k=0, windows=True,
                flag_on=True, icing=True, balcony=False, roof_h=None, gem=None, front=-math.pi / 2):
    """Torre redonda com ameias, telhado conico listrado com glace, janelas emissivas e bandeirola."""
    x, y, z = loc
    roof_col = roof_col or pal["roofs"][k % len(pal["roofs"])]
    wm = _wm(pal, "wall" if k % 2 == 0 else "wall2")
    tm = _cm(pal["trim"], 0.5)
    parts = [cyl(name + "_base", (x, y, z + 0.18), r * 1.12, 0.36, _cm(pal["base"], 0.8), 24, bevel=0.04),
             cyl(name + "_body", (x, y, z + h / 2), r, h, wm, 24, bevel=0.04),
             torus(name + "_band", (x, y, z + h * 0.5), r * 1.01, 0.05, tm, seg=32, mseg=6),
             cyl(name + "_corbel", (x, y, z + h + 0.1), r * 1.16, 0.22, tm, 24, bevel=0.03)]
    top = z + h + 0.21
    if roof in ("cone", "tall"):
        rh = roof_h or (r * (3.2 if roof == "tall" else 2.3))
        rr = r * 1.32
        parts.append(cyl(name + "_eave", (x, y, top + 0.06), rr * 0.86, 0.12, wm, 24))
        if stripe:
            parts.append(striped_cone(name + "_roof", (x, y, top + rh / 2 + 0.1), rr, rh, roof_col, pal["stripe"], 16))
        else:
            parts.append(cone(name + "_roof", (x, y, top + rh / 2 + 0.1), rr, 0.0, rh, mat("roof_" + roof_col, roof_col, 0.45), 16))
        if icing:
            parts.append(icing_ring(name + "_icing", (x, y, top + 0.12), rr * 0.96, pal["icing"], 10 + int(r * 4)))
        parts.append(finial(name + "_fin", (x, y, top + rh + 0.02), pal, 0.45, gem))
        pole_top = top + rh + 0.4
    elif roof == "dome":
        rh = r * 1.1
        parts.append(merlon_ring(name + "_mer", (x, y, top - 0.05), r * 1.12, pal))
        parts.append(sphere(name + "_dome", (x, y, top + 0.15), r * 0.92, (1, 1, rh / r), mat("roof_" + roof_col, roof_col, 0.4), 24, 12))
        if icing:
            parts.append(icing_ring(name + "_icing", (x, y, top + 0.2), r * 0.92, pal["icing"], 10))
        parts.append(finial(name + "_fin", (x, y, top + 0.1 + rh * 0.92), pal, 0.45, gem))
        pole_top = top + rh + 0.45
    else:  # flat com ameias
        parts.append(merlon_ring(name + "_mer", (x, y, top - 0.05), r * 1.12, pal))
        pole_top = top + 0.25
    if windows:
        rows = max(1, int(h / 1.6))
        for i in range(rows):
            zz = z + h * (0.32 + 0.45 * i / max(1, rows - 1 if rows > 1 else 1)) if rows > 1 else z + h * 0.62
            angs = [front, front + 1.9, front - 1.9] if i % 2 == 0 else [front + 0.95, front - 0.95, front + math.pi]
            for j, a in enumerate(angs):
                parts.append(window(name + "_w%d%d" % (i, j), (x + math.cos(a) * r, y + math.sin(a) * r, zz), a, 0.24 * min(1.4, r / 0.7), 0.34 * min(1.4, r / 0.7), pal, shutters=(j == 0 and r > 0.6)))
    if balcony:
        parts.append(balcony_round(name + "_balc", (x, y, z + h * 0.62), r, pal, front))
    body = join(parts, name)
    out = [body]
    if flag_on:
        out.append(flag("sway_" + name + "_flag", (x, y, pole_top - 0.3), pal, 0.95, k=k))
    return out


def square_tower(name, loc, w, h, pal, roof="pyramid", roof_col=None, k=0, windows=True, flag_on=True,
                 icing=True, d=None, roof_h=None, gem=None):
    """Torre quadrada (cantos arredondados) com telhado piramidal listrado ou topo com ameias."""
    x, y, z = loc
    d = d or w
    roof_col = roof_col or pal["roofs"][k % len(pal["roofs"])]
    wm = _wm(pal, "wall" if k % 2 == 0 else "wall2")
    tm = _cm(pal["trim"], 0.5)
    parts = [box(name + "_base", (x, y, z + 0.2), (w + 0.25, d + 0.25, 0.4), _cm(pal["base"], 0.8), 0.06),
             box(name + "_body", (x, y, z + h / 2), (w, d, h), wm, 0.08),
             box(name + "_band", (x, y, z + h * 0.5), (w + 0.06, d + 0.06, 0.1), tm, 0.03),
             box(name + "_corbel", (x, y, z + h + 0.1), (w + 0.3, d + 0.3, 0.22), tm, 0.05)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(box(name + "_quoin", (x + sx * w / 2, y + sy * d / 2, z + h / 2), (0.16, 0.16, h), _cm(pal["base"], 0.7), 0.04))
    top = z + h + 0.21
    if roof == "pyramid":
        rh = roof_h or max(w, d) * 1.25
        rr = max(w, d) * 0.92
        parts.append(striped_cone(name + "_roof", (x, y, top + rh / 2), rr, rh, roof_col, pal["stripe"], 8, rot=(0, 0, math.pi / 8)))
        if icing:
            parts.append(icing_ring(name + "_icing", (x, y, top + 0.02), rr * 0.86, pal["icing"], 12))
        parts.append(finial(name + "_fin", (x, y, top + rh - 0.05), pal, 0.45, gem))
        pole_top = top + rh + 0.35
    else:
        parts.append(merlon_rect(name + "_mer", (x, y, top), w + 0.3, d + 0.3, pal))
        pole_top = top + 0.2
    if windows:
        rows = max(1, int(h / 1.5))
        for i in range(rows):
            zz = z + h * (0.3 + 0.5 * i / max(1, rows - 1)) if rows > 1 else z + h * 0.6
            cols_x = [-w * 0.24, w * 0.24] if w > 1.4 else [0.0]
            for j, ox in enumerate(cols_x):
                parts.append(window(name + "_wf%d%d" % (i, j), (x + ox, y - d / 2, zz), -math.pi / 2, 0.26, 0.38, pal, shutters=(w > 1.4)))
            parts.append(window(name + "_wl%d" % i, (x - w / 2, y, zz), math.pi, 0.24, 0.34, pal))
            parts.append(window(name + "_wr%d" % i, (x + w / 2, y, zz), 0.0, 0.24, 0.34, pal))
    body = join(parts, name)
    out = [body]
    if flag_on:
        out.append(flag("sway_" + name + "_flag", (x, y, pole_top - 0.25), pal, 0.95, k=k + 1, pennant=False))
    return out


# ---------------------------------------------------------------- muralhas, portao, ponte
def curtain_wall(name, a, b, h, pal, t=0.5, slits=True):
    ax, ay, az = a
    bx, by, bz = b
    L = math.hypot(bx - ax, by - ay)
    ang = math.atan2(by - ay, bx - ax)
    cx, cy = (ax + bx) / 2, (ay + by) / 2
    wm = _wm(pal, "wall2")
    parts = [box(name + "_wall", (cx, cy, az + h / 2), (L, t, h), wm, 0.06, rot=(0, 0, ang)),
             box(name + "_plinth", (cx, cy, az + 0.2), (L, t + 0.18, 0.4), _cm(pal["base"], 0.8), 0.05, rot=(0, 0, ang)),
             box(name + "_walk", (cx, cy, az + h + 0.06), (L, t + 0.16, 0.12), _cm(pal["trim"], 0.5), 0.03, rot=(0, 0, ang))]
    n = max(2, int(L / 0.42))
    ca, sa = math.cos(ang), math.sin(ang)
    nx, ny = -sa, ca
    for k in range(0, n + 1, 2):
        tt = -L / 2 + L * k / n
        for side in (-1, 1):
            parts.append(box(name + "_m", (cx + ca * tt + nx * side * (t / 2 - 0.06), cy + sa * tt + ny * side * (t / 2 - 0.06), az + h + 0.28), (0.24, 0.14, 0.34), wm, 0.04, rot=(0, 0, ang)))
    if slits:
        for k in range(1, int(L / 1.4) + 1):
            tt = -L / 2 + L * k / (int(L / 1.4) + 1)
            for side in (-1, 1):
                parts.append(box(name + "_slit", (cx + ca * tt + nx * side * (t / 2 + 0.01), cy + sa * tt + ny * side * (t / 2 + 0.01), az + h * 0.6), (0.08, 0.04, 0.4), _cm(pal["door"], 0.7), 0.01, rot=(0, 0, ang)))
    return join(parts, name)


def gatehouse(name, loc, w, h, pal, d=1.3, drawbridge=1.8, stairs=0, k=0):
    """Portao com arco, grade levadica dourada (meio erguida), ponte levadica com correntes,
    torrinhas com telhado listrado e lanternas glow_. Frente para -Y."""
    x, y, z = loc
    wm = _wm(pal, "wall")
    tm = _cm(pal["trim"], 0.5)
    stone = _cm(pal["base"], 0.75)
    stone2 = _cm(pal["base2"], 0.75)
    g = _metal(pal)
    parts = [box(name + "_body", (x, y, z + h / 2), (w, d, h), wm, 0.08),
             box(name + "_corbel", (x, y, z + h + 0.1), (w + 0.25, d + 0.25, 0.2), tm, 0.04)]
    parts.append(merlon_rect(name + "_mer", (x, y, z + h + 0.2), w + 0.2, d + 0.2, pal))
    ow = w * 0.48
    spring = h * 0.42
    fy = y - d / 2
    # vao escuro em arco
    arch_pts = [(-ow / 2, 0), (ow / 2, 0)] + [(math.cos(a) * ow / 2, spring + math.sin(a) * ow / 2) for a in [i * math.pi / 12 for i in range(13)]]
    parts.append(extrude_shape(name + "_hole", arch_pts, 0.05, loc=(x, fy - 0.0, z + 0.02), material=_cm(pal["door"], 0.9), rot=(math.pi / 2, 0, 0)))
    # aduelas do arco (pedras alternadas)
    nv = 9
    for i in range(nv):
        a = math.pi * (i + 0.5) / nv
        R = ow / 2 + 0.13
        parts.append(box(name + "_vous%d" % i, (x + math.cos(a) * R, fy - 0.06, z + spring + math.sin(a) * R), (0.22, 0.16, 0.3), stone if i % 2 == 0 else stone2, 0.03, rot=(0, -(a - math.pi / 2), 0)))
    for sd in (-1, 1):
        for j in range(3):
            parts.append(box(name + "_jamb", (x + sd * (ow / 2 + 0.12), fy - 0.06, z + 0.2 + j * spring / 3), (0.24, 0.16, spring / 3 - 0.02), stone if (j + (sd > 0)) % 2 == 0 else stone2, 0.03))
    # grade levadica (meio erguida)
    bottom = z + spring * 0.55
    for i in range(5):
        px = x - ow / 2 + ow * (i + 0.5) / 5
        top = z + spring + math.sqrt(max(0.0, (ow / 2) ** 2 - (px - x) ** 2)) - 0.04
        parts.append(cyl(name + "_bar%d" % i, (px, fy - 0.1, (bottom + top) / 2), 0.035, top - bottom, g, 8))
        parts.append(cone(name + "_spike%d" % i, (px, fy - 0.1, bottom - 0.08), 0.05, 0.0, 0.16, g, 8, rot=(math.pi, 0, 0)))
    for j in range(3):
        zz = bottom + 0.15 + j * 0.32
        half = math.sqrt(max(0.0, (ow / 2) ** 2 - max(0.0, zz - z - spring) ** 2)) if zz > z + spring else ow / 2
        parts.append(box(name + "_hbar%d" % j, (x, fy - 0.1, zz), (half * 2 - 0.06, 0.05, 0.05), g, 0.01))
    # placa com brasao (losango com cristal)
    parts.append(box(name + "_crest", (x, fy - 0.05, z + spring + ow / 2 + 0.45), (0.5, 0.08, 0.5), _cm(pal["roofs"][k % len(pal["roofs"])], 0.5), 0.05, rot=(0, math.pi / 4, 0)))
    parts.append(sphere(name + "_crest_gem", (x, fy - 0.1, z + spring + ow / 2 + 0.45), 0.13, (1, 0.6, 1.3), _glow(pal["glass"][2 % len(pal["glass"])], 1.6), 8, 6))
    # ponte levadica abaixada com correntes
    if drawbridge > 0:
        dz = z + 0.08
        parts.append(box(name + "_bridge", (x, fy - drawbridge / 2 - 0.05, dz), (ow + 0.1, drawbridge, 0.12), _cm(pal["wood"], 0.75), 0.03))
        for i in range(int(drawbridge / 0.3)):
            parts.append(box(name + "_plank%d" % i, (x, fy - 0.2 - i * 0.3, dz + 0.065), (ow + 0.12, 0.04, 0.02), _cm(pal["base2"] if pal.get("glassy") else "#8A5A35", 0.8), 0.0))
        for sd in (-1, 1):
            p0 = (x + sd * (ow / 2 - 0.02), fy - drawbridge + 0.05, dz + 0.08)
            p1 = (x + sd * (ow / 2 + 0.05), fy - 0.05, z + spring + ow / 2 + 0.1)
            pts = [(p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t, p0[2] + (p1[2] - p0[2]) * t - math.sin(t * math.pi) * 0.12) for t in [i / 8 for i in range(9)]]
            parts.append(tube(name + "_chain%d" % sd, pts, 0.03, g, 6))
    if stairs > 0:
        y0 = fy - drawbridge - 0.05
        for i in range(stairs):
            sh = 0.16
            parts.append(box(name + "_step%d" % i, (x, y0 - (i + 0.5) * 0.32, z + (stairs - i) * sh * 0.5 - 0.08 - (stairs - i) * 0.0), (ow + 0.6 + i * 0.12, 0.34, max(0.06, (stairs - i) * sh)), stone if i % 2 == 0 else stone2, 0.03))
    body = join(parts, name)
    out = [body]
    # torrinhas laterais
    for sd in (-1, 1):
        out += round_tower(name + "_turret%d" % (sd + 1), (x + sd * (w / 2 + 0.05), fy + 0.15, z + 0.0), 0.42, h + 0.9, pal, roof="cone", k=k + 2 + sd, windows=False, flag_on=True)
    # lanternas
    for sd in (-1, 1):
        out.append(lantern("glow_" + name + "_lant%d" % (sd + 1), (x + sd * (ow / 2 + 0.42), fy - 0.18, z + spring + 0.1), pal))
    return out


def lantern(name, loc, pal, s=1.0, col=None):
    """Lanterna de parede (glow_): suporte + caixa emissiva. Origem no centro."""
    x, y, z = loc
    col = col or pal["window"]
    g = _metal(pal)
    parts = [box(name + "_arm", (x, y + 0.08 * s, z + 0.22 * s), (0.04 * s, 0.22 * s, 0.04 * s), g, 0.0),
             box(name + "_body", (x, y, z), (0.16 * s, 0.16 * s, 0.24 * s), _glow(col, 3.0), 0.03),
             cone(name + "_cap", (x, y, z + 0.17 * s), 0.14 * s, 0.0, 0.1 * s, g, 4, rot=(0, 0, math.pi / 4)),
             cyl(name + "_foot", (x, y, z - 0.14 * s), 0.07 * s, 0.04 * s, g, 8)]
    o = join(parts, name if name.startswith("glow_") else "glow_" + name)
    return _origin(o, (x, y, z))


def paper_lantern(name, loc, col, s=1.0):
    """Lanterna de papel redonda (glow_)."""
    x, y, z = loc
    parts = [sphere(name + "_b", (x, y, z), 0.2 * s, (1, 1, 0.85), _glow(col, 2.4), 12, 8),
             cyl(name + "_t", (x, y, z + 0.17 * s), 0.08 * s, 0.05 * s, _cm("#3A3550", 0.5), 8),
             cyl(name + "_bt", (x, y, z - 0.17 * s), 0.08 * s, 0.05 * s, _cm("#3A3550", 0.5), 8)]
    o = join(parts, name if name.startswith("glow_") else "glow_" + name)
    return _origin(o, (x, y, z))


def brazier(name, loc, pal, s=1.0):
    """Tocha de festival: pe dourado + chama glow_ (retorna [base, chama])."""
    x, y, z = loc
    g = _metal(pal)
    base = join([cyl(name + "_foot", (x, y, z + 0.05 * s), 0.16 * s, 0.1 * s, g, 12),
                 cyl(name + "_post", (x, y, z + 0.45 * s), 0.05 * s, 0.8 * s, g, 8),
                 cone(name + "_bowl", (x, y, z + 0.9 * s), 0.1 * s, 0.22 * s, 0.18 * s, g, 12)], name + "_stand")
    fl = join([cone(name + "_f1", (x, y, z + 1.12 * s), 0.17 * s, 0.0, 0.42 * s, _glow(pal["flame"], 4.0), 8),
               cone(name + "_f2", (x, y, z + 1.08 * s), 0.1 * s, 0.0, 0.26 * s, _glow("#FFF59A", 5.0), 8)], "glow_" + name + "_flame")
    _origin(fl, (x, y, z + 1.0 * s))
    return [base, fl]


def weathervane(name, loc, pal, s=1.0):
    """Cata-vento de seta (spin_, gira no eixo vertical) sobre uma rosa-dos-ventos fixa."""
    x, y, z = loc
    g = _metal(pal)
    fixed = join([cyl(name + "_rod", (x, y, z + 0.35 * s), 0.03 * s, 0.7 * s, g, 8),
                  box(name + "_ns", (x, y, z + 0.32 * s), (0.03 * s, 0.5 * s, 0.03 * s), g, 0.0),
                  box(name + "_ew", (x, y, z + 0.32 * s), (0.5 * s, 0.03 * s, 0.03 * s), g, 0.0)], name + "_fixed")
    zz = z + 0.62 * s
    col = pal["roofs"][0]
    arrow = join([box(name + "_shaft", (x, y, zz), (0.9 * s, 0.03 * s, 0.05 * s), g, 0.0),
                  cone(name + "_tip", (x + 0.5 * s, y, zz), 0.1 * s, 0.0, 0.22 * s, g, 4, rot=(0, math.pi / 2, 0)),
                  extrude_shape(name + "_tail", [(-0.45, 0.0), (-0.2, 0.0), (-0.3, 0.2), (-0.5, 0.22)], 0.03, loc=(x, y + 0.015, zz - 0.06), material=_cm(col, 0.5), rot=(math.pi / 2, 0, 0)),
                  sphere(name + "_hub", (x, y, zz), 0.06 * s, (1, 1, 1), g, 10, 6)], "spin_" + name + "_arrow")
    _origin(arrow, (x, y, zz))
    return [fixed, arrow]


def pinwheel(name, loc, pal, s=1.0, k=0, stick=True):
    """Catavento de papel de 4 pas (o simbolo do estudio). Gira no eixo Y do Blender (frente -Y)."""
    x, y, z = loc
    cols = [pal["roofs"][(k + i) % len(pal["roofs"])] for i in range(4)]
    blades = []
    for i in range(4):
        a = i * math.pi / 2
        pts = [(0, 0), (math.cos(a) * 0.5, math.sin(a) * 0.5), (math.cos(a + 0.85) * 0.32, math.sin(a + 0.85) * 0.32)]
        pts = [(px * s, py * s) for px, py in pts]
        blades.append(extrude_shape(name + "_b%d" % i, pts, 0.025 * s, loc=(x, y, z), material=_cm(cols[i], 0.5), rot=(math.pi / 2, 0, 0)))
    blades.append(sphere(name + "_hub", (x, y - 0.03 * s, z), 0.06 * s, (1, 1, 1), _metal(pal), 10, 6))
    o = join(blades, "spin_" + name + "_blade")
    _origin(o, (x, y, z))
    out = [o]
    if stick:
        out.append(cyl(name + "_stick", (x, y + 0.04 * s, z - 0.5 * s), 0.03 * s, 1.0 * s, _cm(pal["wood"], 0.7), 8))
    return out


def balcony_round(name, loc, r, pal, ang=-math.pi / 2, w=1.0):
    """Varanda semicircular presa a uma torre redonda de raio r, voltada para `ang`."""
    x, y, z = loc
    cx, cy = x + math.cos(ang) * r, y + math.sin(ang) * r
    return balcony(name, (cx, cy, z), w, ang, pal)


def balcony(name, loc, w, ang, pal, depth=None):
    """Varanda semicircular com balaustrada. loc = ponto na face da parede."""
    x, y, z = loc
    depth = depth or w * 0.55
    tm = _cm(pal["trim"], 0.5)
    wm = _wm(pal, "wall")
    rz = ang + math.pi / 2
    parts = [cyl(name + "_slab", (x, y, z), w / 2, 0.14, wm, 24, scale=(1, depth / (w / 2), 1)),
             cone(name + "_corb", (x, y, z - 0.25), 0.08, w / 2 * 0.8, 0.36, tm, 24, scale=(1, depth / (w / 2), 1))]
    # balaustres em meia-elipse
    rail = []
    n = 9
    for i in range(n + 1):
        a = math.pi * i / n
        lx, ly = math.cos(a) * w / 2 * 0.94, -math.sin(a) * depth * 0.94
        parts.append(cyl(name + "_post%d" % i, (x + lx, y + ly, z + 0.24), 0.03, 0.36, tm, 8))
        rail.append((x + lx, y + ly, z + 0.44))
    parts.append(tube(name + "_rail", rail, 0.04, tm, 8))
    o = join(parts, name)
    # gira em torno do ponto de fixacao
    _origin(o, (x, y, z))
    o.rotation_euler = (0, 0, rz)
    apply_tf(o)
    return o


def stairs(name, loc, w, n, pal, yaw=0.0, step=0.3, rise=0.15):
    """Escadaria que desce em -Y a partir de loc (topo)."""
    x, y, z = loc
    parts = []
    for i in range(n):
        hh = (n - i) * rise
        parts.append(box(name + "_s%d" % i, (0, -(i + 0.5) * step, -n * rise + hh / 2), (w + i * 0.06, step + 0.02, hh), _cm(pal["base"] if i % 2 == 0 else pal["base2"], 0.75), 0.03))
    o = join(parts, name)
    o.rotation_euler = (0, 0, yaw)
    o.location = (x, y, z)
    apply_all(o)
    return o


def bunting(name, a, b, pal, sag=0.4, n=None, k=0):
    """Cordao de bandeirinhas triangulares entre dois pontos (estatico)."""
    L = math.dist(a, b)
    n = n or max(4, int(L / 0.36))
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    pts = []
    for i in range(13):
        t = i / 12
        pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t - math.sin(t * math.pi) * sag))
    parts = [tube(name + "_rope", pts, 0.018, _cm("#FFF6E5", 0.6), 6)]
    for i in range(n):
        t = (i + 0.5) / n
        px = a[0] + (b[0] - a[0]) * t
        py = a[1] + (b[1] - a[1]) * t
        pz = a[2] + (b[2] - a[2]) * t - math.sin(t * math.pi) * sag
        col = pal["flags"][(i + k) % len(pal["flags"])]
        parts.append(extrude_shape(name + "_f%d" % i, [(-0.13, 0), (0.13, 0), (0, -0.3)], 0.02, loc=(px, py, pz), material=mat("flag_" + col, col, 0.6), rot=(math.pi / 2, 0, ang)))
    return join(parts, name)


def hall(name, loc, w, d, h, pal, k=0, yaw=0.0):
    """Salao interno com telhado de duas aguas listrado e janelas."""
    x, y, z = loc
    wm = _wm(pal, "wall2" if k % 2 else "wall")
    rc = pal["roofs"][k % len(pal["roofs"])]
    parts = [box(name + "_body", (0, 0, h / 2), (w, d, h), wm, 0.07)]
    rh = d * 0.55
    ridge = []
    nseg = max(3, int(w / 0.5))
    for i in range(nseg):
        c = rc if i % 2 == 0 else pal["stripe"]
        seg_w = (w + 0.3) / nseg
        parts.append(extrude_shape(name + "_roof%d" % i, [(-d / 2 - 0.15, 0), (d / 2 + 0.15, 0), (0, rh)], seg_w, loc=(-(w + 0.3) / 2 + (i + 1) * seg_w, 0, h - 0.02), material=mat("roof_" + c, c, 0.45), rot=(math.pi / 2, 0, -math.pi / 2)))
    for i in range(int(w / 0.8)):
        ox = -w / 2 + (i + 0.5) * w / int(w / 0.8)
        parts.append(window(name + "_w%d" % i, (ox, -d / 2, h * 0.55), -math.pi / 2, 0.24, 0.34, pal))
    o = join(parts, name)
    o.rotation_euler = (0, 0, yaw)
    o.location = (x, y, z)
    apply_all(o)
    return o


def crystal_crown(name, loc, pal, r=1.0):
    """Pedestal-coroa no topo do torreao para o Cristal Gigante (o cristal em si e um prop separado)."""
    x, y, z = loc
    g = _metal(pal)
    parts = [cyl(name + "_plinth", (x, y, z + 0.15), r, 0.3, _cm(pal["trim"], 0.5), 24, bevel=0.04),
             cyl(name + "_dais", (x, y, z + 0.4), r * 0.62, 0.22, g, 24, bevel=0.03),
             torus(name + "_ring", (x, y, z + 0.52), r * 0.55, 0.05, g)]
    for k in range(6):
        a = k * math.pi / 3
        parts.append(cone(name + "_claw%d" % k, (x + math.cos(a) * r * 0.5, y + math.sin(a) * r * 0.5, z + 0.75), 0.07, 0.02, 0.5, g, 8, rot=(-0.45 * math.sin(a), 0.45 * math.cos(a), 0)))
    return join(parts, name)


# ---------------------------------------------------------------- castelo completo
def toy_castle(name, loc=(0, 0, 0), s=1.0, pal="festival", yaw=0.0, w=7.0, d=5.0, wall_h=2.0,
               tower_h=(3.4, 4.2, 3.8, 3.2), keep_h=5.0, keep_w=2.6, keep_roof="pyramid", gate=True,
               drawbridge=1.6, n_stairs=3, plinth=True, halls=True, side_towers=True, crown=False,
               bunting_on=True, braziers=True, pinwheels=True, rose=True, balcony_on=True, round_keep=False,
               corner_roofs=("cone", "tall", "cone", "dome")):
    """Castelo de brinquedo completo e parametrizavel. Frente para -Y antes de `yaw`.
    Retorna um dicionario de pontos uteis (em coordenadas do mundo): keep_top, balcony, gate, crown."""
    P = palette(pal)
    pts = {}
    with castle_group(name, loc, yaw, s):
        if plinth:
            join([box(name + "_plinth", (0, 0, 0.18), (w + 1.6, d + 1.6, 0.36), _cm(P["base"], 0.8), 0.1),
                  box(name + "_plinth2", (0, 0, 0.42), (w + 0.9, d + 0.9, 0.16), _cm(P["base2"], 0.8), 0.06)], name + "_plinth")
            z0 = 0.5
        else:
            z0 = 0.0
        corners = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
        for i, (cx, cy) in enumerate(corners):
            th = tower_h[i % len(tower_h)]
            front = -math.pi / 2 if cy < 0 else (math.pi if cx < 0 else 0.0)
            round_tower(name + "_ct%d" % i, (cx, cy, z0), 0.78, th, P, roof=corner_roofs[i % len(corner_roofs)], k=i, front=front,
                        balcony=(i < 2 and th > 3.6))
        gw = 2.4
        # muralhas
        if gate:
            curtain_wall(name + "_wf1", (-w / 2 + 0.6, -d / 2, z0), (-gw / 2, -d / 2, z0), wall_h, P)
            curtain_wall(name + "_wf2", (gw / 2, -d / 2, z0), (w / 2 - 0.6, -d / 2, z0), wall_h, P)
            gatehouse(name + "_gate", (0, -d / 2 + 0.1, z0), gw, wall_h + 0.9, P, drawbridge=drawbridge, stairs=0, k=1)
            if n_stairs:
                stairs(name + "_stairs", (0, -d / 2 - 0.55 - drawbridge, z0), gw * 0.55, n_stairs, P)
            pts["gate"] = _xf((0, -d / 2 - drawbridge - 0.6 - n_stairs * 0.3, 0), loc, yaw, s)
        else:
            curtain_wall(name + "_wf", (-w / 2 + 0.6, -d / 2, z0), (w / 2 - 0.6, -d / 2, z0), wall_h, P)
        curtain_wall(name + "_wb", (-w / 2 + 0.6, d / 2, z0), (w / 2 - 0.6, d / 2, z0), wall_h, P)
        curtain_wall(name + "_wl", (-w / 2, -d / 2 + 0.6, z0), (-w / 2, d / 2 - 0.6, z0), wall_h, P)
        curtain_wall(name + "_wr", (w / 2, -d / 2 + 0.6, z0), (w / 2, d / 2 - 0.6, z0), wall_h, P)
        # torreao
        ky = d * 0.12
        if round_keep:
            round_tower(name + "_keep", (0, ky, z0), keep_w / 2, keep_h, P, roof=("flat" if crown else "tall"), k=2, balcony=False)
            kfront = ky - keep_w / 2
        else:
            square_tower(name + "_keep", (0, ky, z0), keep_w, keep_h, P, roof=("flat" if crown else keep_roof), k=2, d=keep_w * 0.9)
            kfront = ky - keep_w * 0.45
        top = z0 + keep_h + 0.25
        pts["keep_top"] = _xf((0, ky, top), loc, yaw, s)
        if crown:
            crystal_crown(name + "_crown", (0, ky, top - 0.05), P, keep_w * 0.36)
            pts["crown"] = _xf((0, ky, top + 0.55), loc, yaw, s)
        else:
            weathervane(name + "_vane", (0, ky, top + (keep_w * 1.25 if not round_keep else keep_w * 1.6) + 0.3), P)
        if rose:
            rose_window(name + "_rose", (0, kfront - 0.06, z0 + keep_h * 0.72), keep_w * 0.26, P)
        if balcony_on:
            balcony(name + "_balc", (0, kfront, z0 + keep_h * 0.42), keep_w * 0.62, -math.pi / 2, P)
            pts["balcony"] = _xf((0, kfront - keep_w * 0.2, z0 + keep_h * 0.42 + 0.08), loc, yaw, s)
            window(name + "_balc_door", (0, kfront - 0.02, z0 + keep_h * 0.42 + 0.4), -math.pi / 2, 0.42, 0.5, P, emit=1.2)
        if side_towers:
            for sd in (-1, 1):
                round_tower(name + "_kt%d" % (sd + 1), (sd * (keep_w / 2 + 0.35), ky + 0.3, z0), 0.5, keep_h + 1.1, P, roof="tall", k=3 + sd, windows=True)
        if halls:
            for sd in (-1, 1):
                hall(name + "_hall%d" % (sd + 1), (sd * (w * 0.3), d * 0.22, z0), w * 0.2, d * 0.36, wall_h + 0.6, P, k=sd + 1)
        if bunting_on:
            fz = z0 + wall_h + 0.9
            bunting(name + "_bunt1", (-w / 2 + 0.6, -d / 2 - 0.3, fz), (-gw / 2 - 0.2, -d / 2 - 0.3, fz + 0.4), P, 0.3)
            bunting(name + "_bunt2", (gw / 2 + 0.2, -d / 2 - 0.3, fz + 0.4), (w / 2 - 0.6, -d / 2 - 0.3, fz), P, 0.3, k=2)
            bunting(name + "_bunt3", (-w / 2, -d / 2 + 0.2, z0 + tower_h[0]), (0, ky - keep_w * 0.5, z0 + keep_h * 0.9), P, 0.5, k=1)
            bunting(name + "_bunt4", (w / 2, -d / 2 + 0.2, z0 + tower_h[1]), (0, ky - keep_w * 0.5, z0 + keep_h * 0.9), P, 0.5, k=3)
        if braziers and gate:
            for sd in (-1, 1):
                brazier(name + "_braz%d" % (sd + 1), (sd * (gw * 0.45 + 0.35), -d / 2 - drawbridge - 0.35, z0 - 0.0), P, 0.8)
        if pinwheels:
            for sd in (-1, 1):
                pinwheel(name + "_pin%d" % (sd + 1), (sd * (w / 2 - 1.2), -d / 2 - 0.32, z0 + wall_h + 0.9), P, 0.7, k=sd + 1, stick=True)
    return pts


# ---------------------------------------------------------------- detalhes tematicos
def clock_face(name, loc, r, yaw=0.0, face="#FFF6E5", rim="#8A5A35", hand="#3A2A1A", hour=2.0):
    """Mostrador de relogio voltado para -Y (girado por yaw)."""
    x, y, z = loc
    parts = [cyl(name + "_face", (0, 0, 0), r, 0.08, mat("clockf_" + face, face, 0.5, emit=face, emit_strength=0.25), 32, rot=(math.pi / 2, 0, 0)),
             torus(name + "_rim", (0, -0.04, 0), r, 0.07, mat("clockr_" + rim, rim, 0.5), rot=(math.pi / 2, 0, 0), seg=32, mseg=8)]
    hm = mat("clockh_" + hand, hand, 0.5)
    for k in range(12):
        a = k * math.pi / 6
        parts.append(box(name + "_tick%d" % k, (math.cos(a) * r * 0.82, -0.06, math.sin(a) * r * 0.82), (0.05, 0.02, 0.05 if k % 3 else 0.12), hm, 0.0))
    for ang, ln, wd in ((math.pi / 2 - hour * math.pi / 6, 0.5, 0.06), (math.pi / 2 - 0.0, 0.75, 0.04)):
        parts.append(box(name + "_hand", (math.cos(ang) * r * ln / 2, -0.08, math.sin(ang) * r * ln / 2), (r * ln, 0.02, wd), hm, 0.0, rot=(0, -ang, 0)))
    parts.append(sphere(name + "_pin", (0, -0.09, 0), 0.05, (1, 1, 1), hm, 8, 6))
    o = join(parts, name)
    o.rotation_euler = (0, 0, yaw)
    o.location = (x, y, z)
    apply_all(o)
    return o


def shell(name, loc, s, col, yaw=0.0):
    """Concha de vieira (leque com gomos)."""
    x, y, z = loc
    m = mat("shell_" + col, col, 0.4)
    parts = []
    for k in range(7):
        a = math.radians(-60 + k * 20)
        parts.append(sphere(name + "_r%d" % k, (math.sin(a) * 0.32 * s, 0, math.cos(a) * 0.32 * s), 0.12 * s, (0.7, 0.5, 2.6), m, 10, 8, rot=(0, a, 0)))
    parts.append(sphere(name + "_hinge", (0, 0, 0), 0.1 * s, (1.4, 0.6, 0.7), m, 8, 6))
    o = join(parts, name)
    o.rotation_euler = (0, 0, yaw)
    o.location = (x, y, z)
    apply_all(o)
    return o


def ice_spikes(name, loc, n, r, h, col="#BFEFFF"):
    x, y, z = loc
    m = mat("ice_" + col, col, 0.1, emit="#9DF3FF", emit_strength=0.4)
    parts = []
    for k in range(n):
        a = k * 2 * math.pi / n + 0.3
        hh = h * (0.6 + 0.4 * ((k * 7) % 5) / 4)
        parts.append(cone(name + "_s%d" % k, (x + math.cos(a) * r, y + math.sin(a) * r, z + hh / 2), 0.22, 0.0, hh, m, 6, rot=(math.sin(a) * 0.2, -math.cos(a) * 0.2, 0)))
    return join(parts, name)


def themed_castle(name, theme, loc, s=1.0, yaw=0.0):
    """Castelos tematicos dos tabuleiros. loc = centro no chao (z = topo da plataforma)."""
    P = PALETTES[theme]
    x0, y0, z0 = loc
    if theme == "porto":
        # castelo-farol sobre uma ilha de nuvens
        with castle_group(name + "_isle", loc, yaw, s):
            cyl(name + "_isle_top", (0, 0, -0.1), 6.2, 0.3, mat("grass_#9BE07A", "#9BE07A", 0.75), 40, bevel=0.06)
            cyl(name + "_isle_side", (0, 0, -0.7), 6.0, 1.0, mat("soil_#F1E6D2", "#F1E6D2", 0.8), 40, bevel=0.06)
            for k in range(10):
                a = k * 2 * math.pi / 10
                sphere(name + "_puff%d" % k, (math.cos(a) * 5.6, math.sin(a) * 5.6, -1.4), 1.5, (1.3, 1.0, 0.7), mat("cloud_#FFFFFF", "#FFFFFF", 0.9), 14, 8)
        pts = toy_castle(name, loc, s, P, yaw, w=6.4, d=4.6, wall_h=1.8, tower_h=(3.0, 3.6, 3.2, 2.8), keep_h=6.4, keep_w=2.2,
                         round_keep=True, crown=True, halls=False, drawbridge=1.2, n_stairs=2, bunting_on=True, plinth=True)
        top = pts["crown"]
        with castle_group(name + "_lamp", (0, 0, 0), 0.0, 1.0):
            join([cyl(name + "_lamp_glass", (top[0], top[1], top[2] + 0.3 * s), 0.55 * s, 0.9 * s, _glow("#FFF59A", 4.0), 16),
                  cone(name + "_lamp_roof", (top[0], top[1], top[2] + 1.15 * s), 0.75 * s, 0.0, 0.8 * s, mat("roof_#FF6B5A", "#FF6B5A", 0.45), 16)], "glow_" + name + "_beacon")
        return pts
    if theme == "floresta":
        # castelo-relogio na copa de uma arvore gigante
        with castle_group(name + "_tree", loc, yaw, s):
            bark = mat("bark_#7A4E2E", "#7A4E2E", 0.85)
            cyl(name + "_trunk", (0, 0, 1.6), 2.0, 3.6, bark, 20, bevel=0.1)
            for k in range(6):
                a = k * math.pi / 3 + 0.2
                tube(name + "_root%d" % k, [(math.cos(a) * 1.6, math.sin(a) * 1.6, 1.6), (math.cos(a) * 2.6, math.sin(a) * 2.6, 0.5), (math.cos(a) * 3.3, math.sin(a) * 3.3, -0.1)], 0.42, bark, 10)
            cyl(name + "_deck", (0, 0, 3.45), 5.6, 0.3, mat("plank_#B87A4B", "#B87A4B", 0.7), 32, bevel=0.06)
            for k in range(14):
                a = k * 2 * math.pi / 14
                sphere(name + "_leaf%d" % k, (math.cos(a) * 5.4, math.sin(a) * 5.0, 3.2 + (k % 2) * 0.3), 1.2, (1.2, 1.0, 0.7), mat("leaf_" + ["#3FA535", "#5DCB4A"][k % 2], ["#3FA535", "#5DCB4A"][k % 2], 0.6), 12, 8)
            for k in range(3):
                window(name + "_trunkwin%d" % k, (math.cos(-1.2 + k * 0.6) * 2.0, math.sin(-1.2 + k * 0.6) * 2.0, 1.2 + (k % 2) * 1.0), -1.2 + k * 0.6, 0.3, 0.42, P)
            box(name + "_door", (0, -2.0, 0.55), (0.8, 0.2, 1.1), mat("door_#5C3A22", "#5C3A22", 0.7), 0.06)
        top = (loc[0], loc[1], loc[2] + 3.6 * s)
        pts = toy_castle(name, top, s * 0.85, P, yaw, w=6.0, d=4.4, wall_h=1.6, tower_h=(2.8, 3.4, 3.0, 2.6), keep_h=5.4, keep_w=2.6,
                         rose=False, drawbridge=0.0, n_stairs=0, gate=True, plinth=False, braziers=False)
        ky = 4.4 * 0.12
        with castle_group(name + "_clock", top, yaw, s * 0.85):
            clock_face(name + "_clockface", (0, ky - 2.6 * 0.45 - 0.06, 5.4 * 0.72), 0.75)
            for sd in (-1, 1):
                clock_face(name + "_clocksmall%d" % (sd + 1), (sd * 3.0, -2.2 - 0.8, 2.0), 0.45, hour=5.0 + sd * 3)
        return pts
    if theme == "mercado":
        # palacio de toldos montado sobre barcos
        with castle_group(name + "_boats", loc, yaw, s):
            for k, (bx, by, col) in enumerate([(-2.6, 0.0, "#FF8A2B"), (2.6, 0.0, "#2F7BFF"), (0.0, 2.2, "#2DBE6C")]):
                sphere(name + "_hull%d" % k, (bx, by, -0.25), 1.0, (3.2, 1.7, 0.8), mat("hull_" + col, col, 0.5), 24, 12)
                torus(name + "_hullrim%d" % k, (bx, by, 0.2), 1.0, 0.1, mat("plank_#B87A4B", "#B87A4B", 0.7), scale=(3.1, 1.65, 1))
            box(name + "_raft", (0, 0.6, 0.25), (9.6, 7.0, 0.3), mat("plank_#C98A4B", "#C98A4B", 0.7), 0.08)
            for k in range(12):
                box(name + "_plank%d" % k, (-4.4 + k * 0.8, 0.6, 0.41), (0.04, 7.0, 0.02), mat("plank_dark", "#8A5A35", 0.8), 0.0)
        pts = toy_castle(name, (loc[0], loc[1], loc[2] + 0.4 * s), s * 0.85, P, yaw, w=7.0, d=5.0, wall_h=1.6, tower_h=(3.0, 3.6, 3.2, 2.8), keep_h=4.8,
                         keep_w=2.8, plinth=False, drawbridge=0.0, n_stairs=0, corner_roofs=("cone", "dome", "cone", "dome"))
        with castle_group(name + "_awn", (loc[0], loc[1], loc[2] + 0.4 * s), yaw, s * 0.85):
            for sd in (-1, 1):
                for i in range(5):
                    c = P["roofs"][(i + (sd > 0)) % len(P["roofs"])] if i % 2 == 0 else "#FFFFFF"
                    box(name + "_awning%d" % i, (sd * 2.2 - 0.8 + i * 0.4, -3.2, 2.0), (0.4, 1.2, 0.05), mat("awn_" + c, c, 0.5), 0.01, rot=(math.radians(-18), 0, 0))
            for k in range(6):
                paper_lantern("glow_" + name + "_lant%d" % k, (-3.0 + k * 1.2, -3.5, 2.6 + (k % 2) * 0.2), P["roofs"][k % len(P["roofs"])], 0.9)
        return pts
    if theme == "vulcao":
        pts = toy_castle(name, loc, s, P, yaw, w=6.6, d=4.8, wall_h=2.0, tower_h=(3.4, 4.2, 3.8, 3.0), keep_h=5.6, keep_w=2.6,
                         corner_roofs=("tall", "tall", "tall", "tall"))
        with castle_group(name + "_crys", loc, yaw, s):
            cm = _glow("#FF6BB5", 2.2)
            cm2 = _glow("#FFB23F", 2.2)
            for k, (cx, cy, h) in enumerate([(-4.3, -1.5, 1.8), (4.4, -1.2, 2.2), (-4.0, 2.6, 1.6), (4.2, 2.8, 1.9), (-2.2, -3.6, 1.1), (2.4, -3.7, 1.2)]):
                join([cone(name + "_cr%d_a" % k, (cx, cy, h / 2), 0.4, 0.0, h, cm if k % 2 else cm2, 6),
                      cone(name + "_cr%d_b" % k, (cx + 0.35, cy + 0.1, h * 0.3), 0.25, 0.0, h * 0.6, cm2 if k % 2 else cm, 6, rot=(0, 0.35, 0))], "glow_" + name + "_crystal%d" % k)
        return pts
    if theme == "aurora":
        pts = toy_castle(name, loc, s, P, yaw, w=6.8, d=5.0, wall_h=2.0, tower_h=(3.6, 4.4, 4.0, 3.2), keep_h=6.0, keep_w=2.6,
                         corner_roofs=("tall", "tall", "dome", "tall"))
        with castle_group(name + "_ice", loc, yaw, s):
            for k, (cx, cy) in enumerate([(-4.6, -3.2), (4.6, -3.2), (-4.6, 3.0), (4.6, 3.0)]):
                ice_spikes(name + "_spikes%d" % k, (cx, cy, 0.0), 5, 0.6, 1.6)
            # pingentes de gelo sob as passarelas da frente
            im = mat("ice_#BFEFFF", "#BFEFFF", 0.1, emit="#9DF3FF", emit_strength=0.4)
            for k in range(14):
                cone(name + "_icicle%d" % k, (-3.0 + k * 0.46, -2.85, 2.25 - (k % 3) * 0.05), 0.07, 0.0, 0.3 + (k % 3) * 0.12, im, 6, rot=(math.pi, 0, 0))
        return pts
    if theme == "coral":
        pts = toy_castle(name, loc, s, P, yaw, w=6.4, d=4.6, wall_h=1.8, tower_h=(3.0, 3.6, 3.2, 2.8), keep_h=5.0, keep_w=2.4,
                         corner_roofs=("cone", "dome", "cone", "dome"))
        with castle_group(name + "_shells", loc, yaw, s):
            for k, (cx, cy, cz, sc) in enumerate([(0.0, -3.05, 2.9, 1.6), (-2.2, -2.95, 1.5, 0.8), (2.2, -2.95, 1.5, 0.8), (-4.2, -1.0, 0.3, 1.0), (4.3, 0.6, 0.3, 1.1)]):
                shell(name + "_shell%d" % k, (cx, cy, cz), sc, ["#FF8FA3", "#FFB38A", "#FFF6E5", "#7FE0D0", "#FF8FA3"][k])
            for k, (cx, cy) in enumerate([(-3.6, -3.6), (3.4, -3.8), (-4.6, 2.4)]):
                pts5 = []
                for i in range(10):
                    rr = 0.42 if i % 2 == 0 else 0.18
                    a = i * math.pi / 5 + math.pi / 2
                    pts5.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
                extrude_shape(name + "_starfish%d" % k, pts5, 0.08, loc=(0, 0, 0.02), material=mat("starfish", "#FF8A3D", 0.5), bevel=0.02)
        return pts
    return toy_castle(name, loc, s, P, yaw)


def reinforce_tower(name, center, radius, base_z, height, pal="cidadela", n=4, start=0.6):
    """Reforca uma torre existente: torrinhas de apoio, aneis com ameias, contrafortes e estandartes."""
    P = palette(pal)
    x, y, z = center[0], center[1], base_z
    out = []
    for k in range(n):
        a = start + k * 2 * math.pi / n
        tx, ty = x + math.cos(a) * (radius + 0.55), y + math.sin(a) * (radius + 0.55)
        out += round_tower(name + "_turret%d" % k, (tx, ty, z), 0.5, height * (0.55 + 0.12 * (k % 2)), P, roof="tall", k=k, windows=True,
                           icing=False, front=a, gem="#B07CFF")
        # contraforte ligando a torrinha a torre
        out.append(box(name + "_buttress%d" % k, ((x + tx) / 2, (y + ty) / 2, z + height * 0.22), (radius * 0.9, 0.35, height * 0.44), _wm(P, "wall2"), 0.05, rot=(0, 0, a)))
    for i, hz in enumerate((height * 0.35, height * 0.62)):
        out.append(merlon_ring(name + "_ring%d" % i, (x, y, z + hz), radius + 0.22, P))
    for k in range(6):
        a = k * math.pi / 3 + 0.3
        out.append(lantern("glow_" + name + "_lant%d" % k, (x + math.cos(a) * (radius + 0.12), y + math.sin(a) * (radius + 0.12), z + height * 0.5), P, 1.2, col="#B07CFF"))
    return out
