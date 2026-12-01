"""Gera texturas de VFX (PNG) e icones de interface (SVG autorais).
Uso: python3 tools/make_2d_assets.py
"""
import os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
VFX = os.path.join(ROOT, "assets", "vfx", "textures")
ICONS = os.path.join(ROOT, "assets", "ui", "icons")
os.makedirs(VFX, exist_ok=True)
os.makedirs(ICONS, exist_ok=True)

S = 128


def save(img, name):
    img.save(os.path.join(VFX, name + ".png"))


def _grid(size=S):
    y, x = np.mgrid[0:size, 0:size]
    return (x - size / 2 + 0.5) / (size / 2), (y - size / 2 + 0.5) / (size / 2)


def _rgba(alpha, rgb=None):
    """alpha: matriz 0..1; rgb: matriz HxWx3 0..1 (padrao branco)."""
    h, w = alpha.shape
    img = np.zeros((h, w, 4), np.uint8)
    img[..., :3] = 255 if rgb is None else (np.clip(rgb, 0, 1) * 255).astype(np.uint8)
    img[..., 3] = (np.clip(alpha, 0, 1) * 255).astype(np.uint8)
    return Image.fromarray(img)


def _ss(draw_fn, size=S, ss=4, blur=0.0):
    """Desenha em resolucao 4x e reduz (bordas suaves/antisserrilhadas)."""
    big = Image.new("RGBA", (size * ss, size * ss), (255, 255, 255, 0))
    draw_fn(ImageDraw.Draw(big), ss)
    im = big.resize((size, size), Image.LANCZOS)
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    return im


def _glow_core(img, core=0.18, glow=0.55, glow_alpha=0.55):
    """Soma um halo radial suave e um nucleo brilhante a um sprite branco."""
    x, y = _grid(img.size[0])
    d = np.sqrt(x * x + y * y)
    halo = np.exp(-(d / glow) ** 2 * 2.2) * glow_alpha
    a = np.asarray(img, np.float32)[..., 3] / 255.0
    c = np.exp(-(d / core) ** 2 * 2.0)
    out = np.maximum(a, halo)
    out = np.maximum(out, c)
    return _rgba(out)


def soft_circle():
    x, y = _grid()
    d = np.sqrt(x * x + y * y)
    # gaussiana com borda que chega a zero (sem "quadrado" visivel)
    a = np.exp(-(d ** 2) * 3.2) * np.clip((1 - d) * 4, 0, 1)
    save(_rgba(a), "soft_circle")


def poly_img(points, blur=0, fill=(255, 255, 255, 255), size=S):
    def fn(d, k):
        d.polygon([(px * k, py * k) for (px, py) in points], fill=fill)
    return _ss(fn, size, blur=blur)


def star_pts(n, ro, ri, cx=S / 2, cy=S / 2, rot=-math.pi / 2):
    pts = []
    for i in range(n * 2):
        r = ro if i % 2 == 0 else ri
        a = rot + i * math.pi / n
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts


def sparkle():
    # estrela de 4 pontas com raios finos curvados + halo e nucleo
    x, y = _grid()
    ax, ay = np.abs(x), np.abs(y)
    arm = np.clip(1 - (ax ** 0.5 + ay ** 0.5) / 1.0, 0, 1) ** 0.6
    # raios diagonais menores
    u, v = (x + y) / math.sqrt(2), (x - y) / math.sqrt(2)
    arm2 = np.clip(1 - (np.abs(u) ** 0.5 + np.abs(v) ** 0.5) / 0.62, 0, 1) ** 1.2 * 0.6
    d = np.sqrt(x * x + y * y)
    halo = np.exp(-(d / 0.42) ** 2 * 2.5) * 0.45
    core = np.exp(-(d / 0.13) ** 2 * 2.0)
    a = np.clip(np.maximum.reduce([arm * 2.4, arm2 * 1.4, halo, core]), 0, 1)
    save(_rgba(a), "sparkle")


def star():
    im = poly_img(star_pts(5, 54, 24), blur=0.6)
    save(_glow_core(im, core=0.16, glow=0.75, glow_alpha=0.35), "star")


def confetti():
    # 3 formas lado a lado (atlas 3x1): tira, triangulo e estrela/circulo ondulado
    W = S
    out = Image.new("RGBA", (W * 3, W), (255, 255, 255, 0))
    def strip(d, k):
        d.rounded_rectangle((40 * k, 12 * k, 88 * k, 116 * k), 12 * k, fill=(255, 255, 255, 255))
    def tri(d, k):
        d.polygon([(64 * k, 14 * k), (116 * k, 108 * k), (12 * k, 108 * k)], fill=(255, 255, 255, 255))
    def circ(d, k):
        d.ellipse((18 * k, 18 * k, 110 * k, 110 * k), fill=(255, 255, 255, 255))
        d.ellipse((46 * k, 46 * k, 82 * k, 82 * k), fill=(255, 255, 255, 0))
    for i, fn in enumerate((strip, tri, circ)):
        im = _ss(fn)
        # leve sombreado (dobra do papel) para nao ficar chapado
        arr = np.asarray(im, np.float32) / 255.0
        x, _y = _grid()
        shade = 0.82 + 0.18 * np.clip(0.5 + x * 0.8, 0, 1)
        arr[..., :3] = arr[..., :3] * shade[..., None]
        out.paste(_rgba(arr[..., 3], arr[..., :3]), (i * W, 0))
    out.save(os.path.join(VFX, "confetti3.png"))
    # textura antiga (uma forma) mantida para compatibilidade
    save(_ss(strip), "confetti")


def puff():
    # nuvenzinha de fumaca: bolhas suaves com miolo mais denso e borda macia
    x, y = _grid()
    a = np.zeros_like(x)
    for (cx, cy, r) in ((0.0, 0.12, 0.52), (-0.36, -0.02, 0.36), (0.38, -0.04, 0.38), (0.02, -0.3, 0.38), (-0.18, 0.32, 0.3), (0.26, 0.3, 0.3)):
        d = np.sqrt((x - cx) ** 2 + (y - cy) ** 2) / r
        a = np.maximum(a, np.clip(1 - d, 0, 1) ** 0.7)
    a = np.clip(a * 1.25, 0, 1)
    # sombreado: parte de baixo um pouco mais escura
    shade = 0.86 + 0.14 * np.clip(0.6 - y * 0.6, 0, 1)
    rgb = np.repeat(shade[..., None], 3, axis=2)
    im = _rgba(a, rgb).filter(ImageFilter.GaussianBlur(3.5))
    save(im, "puff")


def ring():
    x, y = _grid()
    d = np.sqrt(x * x + y * y)
    a = np.exp(-((d - 0.82) / 0.07) ** 2) + np.exp(-((d - 0.82) / 0.22) ** 2) * 0.35
    # brilho de bolha no canto
    hl = np.exp(-(((x + 0.38) / 0.16) ** 2 + ((y + 0.38) / 0.1) ** 2))
    save(_rgba(np.clip(a + hl * 0.9, 0, 1)), "ring")


def spark_trail():
    # textura do rastro das faiscas: nucleo branco no centro da largura, some ao longo do comprimento
    h, w = 64, 16
    yy, xx = np.mgrid[0:h, 0:w]
    across = np.exp(-(((xx - w / 2 + 0.5) / (w / 2)) ** 2) * 3.0)
    along = np.clip(1 - yy / (h - 1), 0, 1) ** 0.8
    save(_rgba(across * along), "spark_trail")


def textures():
    soft_circle()
    star()
    sparkle()
    confetti()
    puff()
    ring()
    spark_trail()
    def flake(d, k):
        for a in range(6):
            ang = a * math.pi / 3
            d.line((64 * k, 64 * k, (64 + math.cos(ang) * 56) * k, (64 + math.sin(ang) * 56) * k), fill=(255, 255, 255, 255), width=8 * k)
            for t in (0.55, 0.8):
                bx, by = 64 + math.cos(ang) * 56 * t, 64 + math.sin(ang) * 56 * t
                for sg in (-1, 1):
                    d.line((bx * k, by * k, (bx + math.cos(ang + sg * 0.8) * 14) * k, (by + math.sin(ang + sg * 0.8) * 14) * k), fill=(255, 255, 255, 255), width=6 * k)
        d.ellipse((52 * k, 52 * k, 76 * k, 76 * k), fill=(255, 255, 255, 255))
    save(_glow_core(_ss(flake), core=0.1, glow=0.5, glow_alpha=0.25), "snowflake")
    save(_glow_core(poly_img([(70, 4), (30, 70), (60, 70), (44, 124), (98, 50), (66, 50), (86, 4)]), core=0.12, glow=0.8, glow_alpha=0.3), "bolt")
    # gota: lagrima suave com brilho
    def drop(d, k):
        d.ellipse((38 * k, 50 * k, 90 * k, 112 * k), fill=(255, 255, 255, 255))
        d.polygon([(64 * k, 8 * k), (40 * k, 70 * k), (88 * k, 70 * k)], fill=(255, 255, 255, 255))
    im = _ss(drop, blur=0.6)
    arr = np.asarray(im, np.float32) / 255.0
    x, y = _grid()
    hl = np.exp(-(((x + 0.14) / 0.07) ** 2 + ((y - 0.2) / 0.14) ** 2))
    rgb = np.ones(x.shape + (3,)) * (0.84 + 0.16 * hl[..., None])
    save(_rgba(arr[..., 3], rgb), "drop")
    # nota musical
    def note(d, k):
        d.ellipse((24 * k, 76 * k, 64 * k, 108 * k), fill=(255, 255, 255, 255))
        d.rectangle((56 * k, 18 * k, 66 * k, 92 * k), fill=(255, 255, 255, 255))
        d.polygon([(56 * k, 18 * k), (100 * k, 34 * k), (100 * k, 50 * k), (66 * k, 36 * k)], fill=(255, 255, 255, 255))
    save(_ss(note), "note")
    # coracao
    def heart(d, k):
        d.ellipse((14 * k, 20 * k, 68 * k, 74 * k), fill=(255, 255, 255, 255))
        d.ellipse((60 * k, 20 * k, 114 * k, 74 * k), fill=(255, 255, 255, 255))
        d.polygon([(18 * k, 58 * k), (110 * k, 58 * k), (64 * k, 114 * k)], fill=(255, 255, 255, 255))
    save(_glow_core(_ss(heart), core=0.0001, glow=0.75, glow_alpha=0.25), "heart")
    # gradiente para ceu
    h = 256
    grad = np.zeros((h, 4, 4), np.uint8)
    for yy in range(h):
        t = yy / (h - 1)
        top, bot = np.array([126, 200, 255]), np.array([224, 246, 255])
        grad[yy, :, :3] = (top * (1 - t) + bot * t).astype(np.uint8)
        grad[yy, :, 3] = 255
    save(Image.fromarray(grad), "sky_gradient")


# ------------------------------------------------------------ icones SVG
def svg(name, body, vb=64):
    with open(os.path.join(ICONS, name + ".svg"), "w") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vb} {vb}" width="128" height="128">{body}</svg>')


STROKE = 'stroke="#5A3A22" stroke-width="3.5" stroke-linejoin="round"'


def icons():
    svg("coin", f'<circle cx="32" cy="32" r="26" fill="#FFC83D" {STROKE}/><circle cx="32" cy="32" r="18" fill="none" stroke="#E09A1F" stroke-width="3"/>'
        f'<polygon points="32,20 35.5,28 44,28 37,33 40,42 32,36.5 24,42 27,33 20,28 28.5,28" fill="#E09A1F"/>'
        f'<ellipse cx="22" cy="20" rx="6" ry="3" fill="#FFFFFF" opacity="0.7" transform="rotate(-35 22 20)"/>')
    svg("crystal", f'<polygon points="32,4 50,24 32,60 14,24" fill="#9DF3FF" {STROKE}/><polygon points="32,4 40,24 32,60 24,24" fill="#5FD8FF"/>'
        f'<polyline points="14,24 50,24" fill="none" {STROKE}/><polygon points="32,8 36,22 28,22" fill="#FFFFFF" opacity="0.8"/>')
    svg("star", f'<polygon points="32,4 40,24 61,24 44,37 50,58 32,46 14,58 20,37 3,24 24,24" fill="#FFE94A" {STROKE}/>')
    items = {
        "dado_duplo": f'<rect x="4" y="18" width="30" height="30" rx="7" fill="#2F7BFF" {STROKE}/><rect x="28" y="10" width="30" height="30" rx="7" fill="#FFF6E5" {STROKE}/><circle cx="19" cy="33" r="3.5" fill="#fff"/><circle cx="37" cy="19" r="3" fill="#5A3A22"/><circle cx="49" cy="31" r="3" fill="#5A3A22"/>',
        "dado_triplo": f'<rect x="2" y="30" width="26" height="26" rx="6" fill="#FFC83D" {STROKE}/><rect x="36" y="30" width="26" height="26" rx="6" fill="#FFC83D" {STROKE}/><rect x="19" y="4" width="26" height="26" rx="6" fill="#FFF6E5" {STROKE}/><circle cx="32" cy="17" r="3" fill="#5A3A22"/>',
        "mini_dado": f'<rect x="18" y="18" width="28" height="28" rx="7" fill="#8FD8FF" {STROKE}/><circle cx="32" cy="32" r="3.5" fill="#5A3A22"/>',
        "bussola": f'<circle cx="32" cy="32" r="26" fill="#FFC83D" {STROKE}/><circle cx="32" cy="32" r="19" fill="#FFF6E5"/><polygon points="32,14 37,32 32,50 27,32" fill="#FF4A5A"/><polygon points="32,32 37,32 32,50 27,32" fill="#5A3A22"/>',
        "escudo": f'<circle cx="32" cy="32" r="26" fill="#7DF9FF" fill-opacity="0.75" {STROKE}/><ellipse cx="22" cy="20" rx="8" ry="5" fill="#fff" transform="rotate(-35 22 20)"/>',
        "portal": f'<ellipse cx="32" cy="32" rx="22" ry="27" fill="#C9A8FF" {STROKE}/><ellipse cx="32" cy="32" rx="12" ry="17" fill="#8A4FFF"/><path d="M26 30 q6 -10 12 0 q-6 10 -12 0" fill="#fff" opacity="0.8"/>',
        "ima": f'<path d="M12 8 h14 v24 a6 6 0 0 0 12 0 v-24 h14 v24 a20 20 0 0 1 -40 0 z" fill="#FFB23F" {STROKE}/><rect x="12" y="8" width="14" height="9" fill="#E8E8F0" {STROKE}/><rect x="38" y="8" width="14" height="9" fill="#E8E8F0" {STROKE}/>',
        "balao_chave": f'<ellipse cx="32" cy="22" rx="16" ry="19" fill="#FF4A5A" {STROKE}/><path d="M32 41 q-4 6 0 10" fill="none" stroke="#5A3A22" stroke-width="2.5"/><circle cx="32" cy="54" r="5" fill="none" stroke="#FFC83D" stroke-width="3.5"/><ellipse cx="25" cy="15" rx="4" ry="6" fill="#fff" opacity="0.7"/>',
        "sino": f'<path d="M32 6 c-12 0 -16 12 -16 24 v8 l-6 8 h44 l-6 -8 v-8 c0 -12 -4 -24 -16 -24 z" fill="#FFE94A" {STROKE}/><circle cx="32" cy="52" r="6" fill="#B88A2B" {STROKE}/>',
    }
    for k, b in items.items():
        svg("item_" + k, b)
    spaces = {"blue": "#2F7BFF", "red": "#FF4A5A", "event": "#2DBE6C", "lucky": "#FFC83D", "unlucky": "#8A4FFF", "item": "#FF8A2B", "duel": "#E8E8F0"}
    for k, c in spaces.items():
        svg("space_" + k, f'<circle cx="32" cy="32" r="27" fill="{c}" stroke="#FFC83D" stroke-width="6"/><circle cx="32" cy="32" r="29" fill="none" stroke="#5A3A22" stroke-width="2.5"/>')
    svg("arrow", f'<polygon points="32,4 58,30 42,30 42,60 22,60 22,30 6,30" fill="#FFB23F" {STROKE}/>')
    svg("trophy", f'<path d="M18 8 h28 v14 a14 14 0 0 1 -28 0 z" fill="#FFC83D" {STROKE}/><path d="M18 12 h-8 a8 8 0 0 0 10 14 M46 12 h8 a8 8 0 0 1 -10 14" fill="none" {STROKE}/><rect x="28" y="36" width="8" height="10" fill="#FFC83D" {STROKE}/><rect x="18" y="46" width="28" height="10" rx="3" fill="#B88A2B" {STROKE}/>')
    svg("heart", f'<path d="M32 56 L8 30 a12 12 0 0 1 24 -14 a12 12 0 0 1 24 14 z" fill="#FF4A5A" {STROKE}/>')
    svg("lock", f'<rect x="12" y="28" width="40" height="30" rx="6" fill="#FFC83D" {STROKE}/><path d="M20 28 v-8 a12 12 0 0 1 24 0 v8" fill="none" {STROKE}/><circle cx="32" cy="42" r="4" fill="#5A3A22"/>')
    svg("clock", f'<circle cx="32" cy="32" r="26" fill="#FFF6E5" {STROKE}/><path d="M32 16 v16 l10 8" fill="none" {STROKE}/>')
    svg("controller", f'<rect x="6" y="18" width="52" height="30" rx="15" fill="#7A3BFF" {STROKE}/><rect x="16" y="30" width="12" height="4" fill="#fff"/><rect x="20" y="26" width="4" height="12" fill="#fff"/><circle cx="44" cy="29" r="3.5" fill="#FFC83D"/><circle cx="50" cy="36" r="3.5" fill="#2DBE6C"/>')
    # icone do aplicativo
    with open(os.path.join(ROOT, "assets", "ui", "icon.svg"), "w") as f:
        f.write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">'
                '<rect x="4" y="4" width="120" height="120" rx="28" fill="#7A3BFF"/>'
                '<circle cx="64" cy="64" r="46" fill="#FFC83D"/>'
                '<polygon points="64,22 88,58 64,108 40,58" fill="#9DF3FF" stroke="#5A3A22" stroke-width="5" stroke-linejoin="round"/>'
                '<polygon points="64,22 74,58 64,108 54,58" fill="#5FD8FF"/>'
                '<circle cx="28" cy="30" r="6" fill="#FF4A5A"/><circle cx="102" cy="96" r="7" fill="#2DBE6C"/><circle cx="100" cy="28" r="5" fill="#2F7BFF"/></svg>')


if __name__ == "__main__":
    import sys
    textures()
    if "--vfx" not in sys.argv:
        icons()
    print("ok")
