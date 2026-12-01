"""Icones SVG da regra "Festa Agitada" (mesmo estilo de tools/make_2d_assets.py: contorno marrom, cores da paleta).
Uso: python3 tools/make_agitada_icons.py
"""
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ICONS = os.path.join(ROOT, "assets", "ui", "icons")
STROKE = 'stroke="#5A3A22" stroke-width="3.5" stroke-linejoin="round"'


def svg(name, body, vb=64):
    with open(os.path.join(ICONS, name + ".svg"), "w") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vb} {vb}" width="128" height="128">{body}</svg>')
    print("SVG", name)


ICONS_DEF = {
    # Bexiga d'Agua: balao azul com gotinhas
    "item_bexiga": f'<ellipse cx="30" cy="28" rx="18" ry="20" fill="#5FD8FF" {STROKE}/><polygon points="26,48 34,48 30,54" fill="#2F7BFF" {STROKE}/>'
                   f'<ellipse cx="23" cy="20" rx="4" ry="7" fill="#fff" opacity="0.8" transform="rotate(-25 23 20)"/>'
                   f'<path d="M52 14 q4 6 0 8 q-4 -2 0 -8 z" fill="#8FD8FF" {STROKE.replace("3.5", "2")}/><path d="M50 38 q3 5 0 7 q-3 -2 0 -7 z" fill="#8FD8FF" {STROKE.replace("3.5", "2")}/>',
    # Torta Surpresa: torta com chantili e frutinha
    "item_torta": f'<path d="M6 36 h52 l-6 16 h-40 z" fill="#C9D3E6" {STROKE}/><ellipse cx="32" cy="36" rx="26" ry="8" fill="#E8B06A" {STROKE}/>'
                  f'<path d="M14 34 q4 -10 9 -4 q4 -12 10 -3 q5 -10 9 -1 q6 -6 8 6 z" fill="#FFF6E5" {STROKE}/><circle cx="33" cy="20" r="5" fill="#FF4A5A" {STROKE}/>',
    # Tambor Atordoante: tambor vermelho com baquetas e ondinhas
    "item_tambor": f'<path d="M14 26 v20 a18 6 0 0 0 36 0 v-20" fill="#FF4A5A" {STROKE}/><ellipse cx="32" cy="26" rx="18" ry="6" fill="#FFF2B3" {STROKE}/>'
                   f'<path d="M16 32 l8 12 l8 -12 l8 12 l8 -12" fill="none" stroke="#FFC83D" stroke-width="3"/>'
                   f'<line x1="22" y1="22" x2="10" y2="6" {STROKE}/><line x1="42" y1="22" x2="54" y2="6" {STROKE}/>'
                   f'<path d="M4 30 q-3 6 0 12 M60 30 q3 6 0 12" fill="none" stroke="#8A4FFF" stroke-width="3" stroke-linecap="round"/>',
    # Lanche Energetico: caixinha de suco verde com estrela
    "item_lanche": f'<rect x="16" y="16" width="30" height="42" rx="5" fill="#2DBE6C" {STROKE}/><rect x="20" y="28" width="22" height="20" rx="3" fill="#FFF6E5"/>'
                   f'<polygon points="31,30 33.5,35.5 39,36 35,40 36,45.5 31,43 26,45.5 27,40 23,36 28.5,35.5" fill="#FFC83D"/>'
                   f'<path d="M36 16 v-8 l8 -4" fill="none" stroke="#FF6BB5" stroke-width="4" stroke-linecap="round"/>',
    # Armadilha de Mola: base roxa, mola e tampa amarela
    "item_mola": f'<rect x="10" y="50" width="44" height="8" rx="3" fill="#8A4FFF" {STROKE}/>'
                 f'<path d="M20 50 l24 -5 l-24 -5 l24 -5 l-24 -5 l24 -5" fill="none" stroke="#5A3A22" stroke-width="5" stroke-linecap="round"/>'
                 f'<path d="M20 50 l24 -5 l-24 -5 l24 -5 l-24 -5 l24 -5" fill="none" stroke="#E8E8F0" stroke-width="2.5" stroke-linecap="round"/>'
                 f'<rect x="8" y="16" width="48" height="9" rx="4" fill="#FFC83D" {STROKE}/><polygon points="32,4 39,12 25,12" fill="#FF4A5A" {STROKE.replace("3.5", "2")}/>',
    # Animo: coracao rosa sorridente com brilho
    "animo": f'<path d="M32 56 L8 30 a12 12 0 0 1 24 -14 a12 12 0 0 1 24 14 z" fill="#FF6B8A" {STROKE}/>'
             f'<path d="M24 30 q8 8 16 0" fill="none" stroke="#5A3A22" stroke-width="3" stroke-linecap="round"/><circle cx="25" cy="25" r="2.5" fill="#5A3A22"/><circle cx="39" cy="25" r="2.5" fill="#5A3A22"/>'
             f'<ellipse cx="17" cy="21" rx="3" ry="5" fill="#fff" opacity="0.8" transform="rotate(-35 17 21)"/>',
    "animo_vazio": f'<path d="M32 56 L8 30 a12 12 0 0 1 24 -14 a12 12 0 0 1 24 14 z" fill="#E8DCD0" {STROKE}/>',
    # Perigo: raio amarelo dentro de circulo vermelho
    "perigo": f'<circle cx="32" cy="32" r="27" fill="#FF4A5A" {STROKE}/><polygon points="36,8 18,36 30,36 26,56 46,26 34,26" fill="#FFE94A" {STROKE.replace("3.5", "2.5")}/>',
    # Barraca: toldo listrado com bandeirinha
    "barraca": f'<rect x="12" y="34" width="40" height="22" rx="3" fill="#B87A4B" {STROKE}/><path d="M8 34 l6 -14 h36 l6 14 z" fill="#FFF6E5" {STROKE}/>'
               f'<path d="M20 20 l-3 14 M32 20 v14 M44 20 l3 14" stroke="#FF4A5A" stroke-width="6"/><line x1="50" y1="20" x2="50" y2="4" {STROKE}/><polygon points="50,4 62,8 50,12" fill="#FF4A5A"/>',
}


if __name__ == "__main__":
    for k, b in ICONS_DEF.items():
        svg(k, b)
