#!/usr/bin/env python3
"""Extrai textos em portugues (strings literais dos .gd e campos de texto dos JSON)
para conferir a cobertura da traducao em locale/translations.csv.

Uso:
  python3 tools/i18n_extract.py            # relatorio: chaves sem traducao
  python3 tools/i18n_extract.py --list     # lista todas as chaves extraidas
  python3 tools/i18n_extract.py --keys F   # grava a lista de chaves (JSON) em F
                                           # (o teste usa tests/unit/i18n_keys.json)
Saida com codigo 1 se faltar alguma traducao.
"""
import csv, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(ROOT, "locale", "translations.csv")
SCAN_DIRS = ["scripts", "scenes"]
JSON_FIELDS = {"name", "desc", "concept", "controls", "title", "label", "text", "subtitle", "hint"}
# strings que parecem texto mas nao sao exibidas (ids, nomes de nos, etc.)
IGNORE_LINE = re.compile(r"#\s*i18n:\s*ignore")
DEBUG_LINE = re.compile(r"^\s*(print|printerr|push_error|push_warning|assert)\(")  # mensagens so de log
ACCENT = re.compile(r"[áàâãéêíóôõúçÁÀÂÃÉÊÍÓÔÕÚÇ]")


def gd_strings(src):
    """Gera (texto, linha, prefixo) para cada string literal do GDScript."""
    i, n, line = 0, len(src), 1
    while i < n:
        c = src[i]
        if c == "\n":
            line += 1; i += 1; continue
        if c == "#":
            while i < n and src[i] != "\n":
                i += 1
            continue
        if c in "\"'":
            prefix = src[i - 1] if i > 0 and src[i - 1] in "&^" else ""
            if src.startswith(c * 3, i):
                q = c * 3
                j = src.find(q, i + 3)
                raw = src[i + 3:j]
                start = line
                line += raw.count("\n")
                i = j + 3
            else:
                j = i + 1
                buf = []
                while j < n and src[j] != c:
                    if src[j] == "\\":
                        buf.append(src[j:j + 2]); j += 2; continue
                    if src[j] == "\n":
                        break
                    buf.append(src[j]); j += 1
                raw = "".join(buf)
                start = line
                i = j + 1
            yield unescape(raw), start, prefix, src[max(0, i - len(raw) - 40):i + 40]
            continue
        i += 1


def unescape(s):
    out, k = [], 0
    while k < len(s):
        if s[k] == "\\" and k + 1 < len(s):
            nx = s[k + 1]
            out.append({"n": "\n", "t": "\t", '"': '"', "'": "'", "\\": "\\"}.get(nx, "\\" + nx))
            k += 2
        else:
            out.append(s[k]); k += 1
    return "".join(out)


CODE_LIKE = re.compile(r"^(res|user)://|^[a-z0-9_./:%&-]*$|^#[0-9A-Fa-f]{3,8}$|^[A-Z][A-Za-z0-9]*(/[A-Za-z0-9_]+)+$")
PT_WORDS = re.compile(r"\b(de|da|do|das|dos|e|o|a|os|as|um|uma|para|com|sem|no|na|em|seu|sua|vez|que|não|mais|por|ao|à)\b", re.I)
EN_IDENT = {"Camera3D", "Node3D", "Label", "Button", "Panel", "Control", "Sprite3D", "MeshInstance3D",
            "AnimationPlayer", "Skeleton3D", "Area3D", "Timer", "Pivot", "Body", "Root", "Model", "Head"}


def is_pt_text(s):
    if s in EXACT_TEXT:
        return True
    t = s.strip()
    if len(t) < 2 or not re.search(r"[A-Za-zÀ-ÿ]", t):
        return False
    if re.search(r"\[/?(b|i|center|color)[^\]]*\]", t) and re.search(r"[a-zà-ÿ]{3,}", re.sub(r"\[[^\]]*\]", "", t)):
        return True  # texto com BBCode
    if t.rstrip("!?.") in PT_LOWER_WORDS or re.fullmatch(r"[a-zà-ÿ]{3,}(\.\.\.|…|!|\?)", t):
        return True
    if CODE_LIKE.match(t) or "shader_type" in t or re.fullmatch(r"[#.A-Z]+", t) and "." in t:
        return False
    if t in EN_IDENT:
        return False
    if re.fullmatch(r"[A-Z_][A-Z0-9_]*", t) and len(t) > 1 and not ACCENT.search(t):
        # SIGLAS/constantes; textos em caixa alta com espaco passam abaixo
        return t in UPPER_TEXT
    if re.fullmatch(r"%[-0-9.]*[dsf]", t) or re.fullmatch(r"[%0-9dsf .:/x+\-×·()\[\]]+", t):
        return False
    if ACCENT.search(t) or " " in t or PT_WORDS.search(t):
        return True
    # palavra unica comecando com maiuscula (rotulos: "Jogar", "Sim", "Pausa")
    if re.fullmatch(r"[A-ZÀ-Ý]{2,}[!?.…]+", t) or t in ("J%d",):
        return True
    if re.fullmatch(r"[A-ZÀ-Ý][a-zà-ÿ-]+[!?.…:]*", t):
        return True
    return False


EXACT_TEXT = {" e "}  # conjuncao usada em listas de nomes
UPPER_TEXT = {"BOM", "DUELO", "ERRO", "ESTAMINA", "PERDEU", "VENCEU"}
PT_LOWER_WORDS = {"apresenta", "norte", "sul"}


def load_ignore():
    p = os.path.join(ROOT, "locale", "i18n_ignore.txt")
    s = set()
    if os.path.exists(p):
        for ln in open(p, encoding="utf-8"):
            ln = ln.rstrip("\n")
            if ln and not ln.startswith("##"):
                s.add(ln)
    return s


def extract():
    keys = {}  # texto -> [origens]
    ignore = load_ignore()
    for d in SCAN_DIRS:
        for base, _, files in os.walk(os.path.join(ROOT, d)):
            for f in sorted(files):
                if not f.endswith(".gd"):
                    continue
                path = os.path.join(base, f)
                rel = os.path.relpath(path, ROOT)
                src = open(path, encoding="utf-8").read()
                lines = src.split("\n")
                for text, ln, prefix, ctx in gd_strings(src):
                    if prefix:  # &"StringName" / ^"NodePath"
                        continue
                    if IGNORE_LINE.search(lines[ln - 1]) or DEBUG_LINE.match(lines[ln - 1]):
                        continue
                    if text in ignore or not is_pt_text(text):
                        continue
                    keys.setdefault(text, []).append("%s:%d" % (rel, ln))
    # cenas: text = "..." em .tscn (Label/Label3D/Button)
    for base, _, files in os.walk(os.path.join(ROOT, "scenes")):
        for f in files:
            if f.endswith(".tscn"):
                rel = os.path.relpath(os.path.join(base, f), ROOT)
                for ln, l in enumerate(open(os.path.join(base, f), encoding="utf-8"), 1):
                    m = re.match(r'^(text|tooltip_text|placeholder_text) = "(.*)"$', l)
                    if m and is_pt_text(unescape(m.group(2))) and unescape(m.group(2)) not in ignore:
                        keys.setdefault(unescape(m.group(2)), []).append("%s:%d" % (rel, ln))
    # JSON de conteudo
    def walk(o, rel, path):
        if isinstance(o, dict):
            for k, v in o.items():
                if isinstance(v, str) and k in JSON_FIELDS and is_pt_text(v) and v not in ignore:
                    keys.setdefault(v, []).append("%s:%s.%s" % (rel, path, k))
                else:
                    walk(v, rel, path + "." + str(k))
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, rel, "%s[%d]" % (path, i))
    for f in ["characters.json", "items.json", "boards.json", "minigames.json"]:
        walk(json.load(open(os.path.join(ROOT, "data", f), encoding="utf-8")), "data/" + f, "")
    return keys


def load_csv():
    tr = {}
    if os.path.exists(CSV_PATH):
        with open(CSV_PATH, encoding="utf-8", newline="") as fh:
            r = csv.reader(fh)
            next(r, None)
            for row in r:
                if row:
                    tr[row[0]] = row[1] if len(row) > 1 else ""
    return tr


def main():
    keys = extract()
    if "--list" in sys.argv:
        for k in sorted(keys):
            print(json.dumps(k, ensure_ascii=False), "\t", keys[k][0])
        return 0
    if "--keys" in sys.argv:
        out = sys.argv[sys.argv.index("--keys") + 1]
        with open(out, "w", encoding="utf-8") as fh:
            json.dump(sorted(keys), fh, ensure_ascii=False, indent=0)
            fh.write("\n")
        print("chaves gravadas:", len(keys))
        return 0
    tr = load_csv()
    missing = [k for k in sorted(keys) if not tr.get(k, "").strip()]
    unused = [k for k in tr if k not in keys]
    for k in missing:
        print("SEM TRADUCAO:", json.dumps(k, ensure_ascii=False), "<-", keys[k][0])
    print("I18N: %d chaves extraidas, %d traduzidas, %d sem traducao, %d no CSV sem uso no codigo"
          % (len(keys), len(keys) - len(missing), len(missing), len(unused)))
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
