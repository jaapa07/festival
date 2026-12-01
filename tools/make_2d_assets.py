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


def soft_circle():
    y, x = np.mgrid[0:S, 0:S]
    d = np.sqrt((x - S / 2 + 0.5) ** 2 + (y - S / 2 + 0.5) ** 2) / (S / 2)
    a = np.clip(1 - d, 0, 1) ** 1.6
    img = np.zeros((S, S, 4), np.uint8)
    img[..., :3] = 255
    img[..., 3] = (a * 255).astype(np.uint8)
    save(Image.fromarray(img), "soft_circle")


def poly_img(points, blur=0, fill=(255, 255, 255, 255), size=S):
    im = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    d = ImageDraw.Draw(im)
    d.polygon(points, fill=fill)
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    return im


def star_pts(n, ro, ri, cx=S / 2, cy=S / 2, rot=-math.pi / 2):
    pts = []
    for i in range(n * 2):
        r = ro if i % 2 == 0 else ri
        a = rot + i * math.pi / n
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts


def textures():
    soft_circle()
    save(poly_img(star_pts(5, 60, 26)), "star")
    sp = poly_img(star_pts(4, 62, 10), blur=1)
    save(sp, "sparkle")
    im = Image.new("RGBA", (S, S), (255, 255, 255, 0))
    ImageDraw.Draw(im).rounded_rectangle((34, 14, 94, 114), 10, fill=(255, 255, 255, 255))
    save(im, "confetti")
    # fumaca/poeira
    im = Image.new("RGBA", (S, S), (255, 255, 255, 0))
    d = ImageDraw.Draw(im)
    for (cx, cy, r) in ((64, 70, 34), (40, 60, 24), (88, 60, 26), (64, 44, 26)):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 255, 255, 255))
    save(im.filter(ImageFilter.GaussianBlur(3)), "puff")
    im = Image.new("RGBA", (S, S), (255, 255, 255, 0))
    ImageDraw.Draw(im).ellipse((8, 8, 120, 120), outline=(255, 255, 255, 255), width=10)
    save(im.filter(ImageFilter.GaussianBlur(1)), "ring")
    im = Image.new("RGBA", (S, S), (255, 255, 255, 0))
    d = ImageDraw.Draw(im)
    for a in range(6):
        ang = a * math.pi / 3
        d.line((64, 64, 64 + math.cos(ang) * 56, 64 + math.sin(ang) * 56), fill=(255, 255, 255, 255), width=8)
        for t in (0.55, 0.8):
            bx, by = 64 + math.cos(ang) * 56 * t, 64 + math.sin(ang) * 56 * t
            for s in (-1, 1):
                d.line((bx, by, bx + math.cos(ang + s * 0.8) * 14, by + math.sin(ang + s * 0.8) * 14), fill=(255, 255, 255, 255), width=6)
    save(im, "snowflake")
    save(poly_img([(70, 4), (30, 70), (60, 70), (44, 124), (98, 50), (66, 50), (86, 4)]), "bolt")
    im = Image.new("RGBA", (S, S), (255, 255, 255, 0))
    ImageDraw.Draw(im).ellipse((44, 20, 84, 108), fill=(255, 255, 255, 255))
    save(im.filter(ImageFilter.GaussianBlur(2)), "drop")
    # nota musical
    im = Image.new("RGBA", (S, S), (255, 255, 255, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((24, 76, 64, 108), fill=(255, 255, 255, 255))
    d.rectangle((56, 18, 66, 92), fill=(255, 255, 255, 255))
    d.polygon([(56, 18), (100, 34), (100, 50), (66, 36)], fill=(255, 255, 255, 255))
    save(im, "note")
    # coracao
    im = Image.new("RGBA", (S, S), (255, 255, 255, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((14, 20, 68, 74), fill=(255, 255, 255, 255))
    d.ellipse((60, 20, 114, 74), fill=(255, 255, 255, 255))
    d.polygon([(18, 58), (110, 58), (64, 114)], fill=(255, 255, 255, 255))
    save(im, "heart")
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
    textures()
    icons()
    print("ok")
