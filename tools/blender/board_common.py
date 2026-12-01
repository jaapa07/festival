"""Utilitarios para autorar tabuleiros: layout de casas, JSON do grafo e estrada sob as casas.
Coordenadas de autoria: Blender (X direita, Y para "o fundo", Z cima).
No JSON salvamos em coordenadas Godot: (x, z, -y).
"""
import json, math, os
from lib import *

ROOT_DATA = os.path.join(ROOT, "data", "boards")


def to_godot(p):
    return [round(p[0], 3), round(p[2], 3), round(-p[1], 3)]


def sample_polyline(pts, spacing, closed=False, include_end=True):
    """Pontos igualmente espacados ao longo de uma polilinha 2D/3D."""
    pts = [tuple(p) + ((0.0,) if len(p) == 2 else ()) for p in pts]
    if closed:
        pts = pts + [pts[0]]
    segs = []
    total = 0.0
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        L = math.dist(a, b)
        segs.append((a, b, L))
        total += L
    n = max(1, round(total / spacing))
    step = total / n
    out = []
    count = n if closed else (n + 1 if include_end else n)
    for k in range(count):
        d = k * step
        acc = 0.0
        for a, b, L in segs:
            if acc + L >= d - 1e-6:
                t = (d - acc) / L if L > 0 else 0
                out.append(tuple(a[j] + (b[j] - a[j]) * t for j in range(3)))
                break
            acc += L
    return out


def rounded_rect_path(cx, cy, w, h, r, seg=5, start_bottom_mid=True):
    """Contorno anti-horario comecando no meio da borda inferior."""
    pts = [(cx, cy - h / 2)]
    pts.append((cx + w / 2 - r, cy - h / 2))
    for k in range(1, seg + 1):
        a = -math.pi / 2 + k * (math.pi / 2) / seg
        pts.append((cx + w / 2 - r + math.cos(a) * r, cy - h / 2 + r + math.sin(a) * r))
    pts.append((cx + w / 2, cy + h / 2 - r))
    for k in range(1, seg + 1):
        a = k * (math.pi / 2) / seg
        pts.append((cx + w / 2 - r + math.cos(a) * r, cy + h / 2 - r + math.sin(a) * r))
    pts.append((cx - w / 2 + r, cy + h / 2))
    for k in range(1, seg + 1):
        a = math.pi / 2 + k * (math.pi / 2) / seg
        pts.append((cx - w / 2 + r + math.cos(a) * r, cy + h / 2 - r + math.sin(a) * r))
    pts.append((cx - w / 2, cy - h / 2 + r))
    for k in range(1, seg + 1):
        a = math.pi + k * (math.pi / 2) / seg
        pts.append((cx - w / 2 + r + math.cos(a) * r, cy - h / 2 + r + math.sin(a) * r))
    return pts


class Layout:
    def __init__(self, board_id):
        self.id = board_id
        self.nodes = {}
        self.order = []
        self.start = None
        self.crystal_spots = []
        self.meta = {}

    def add(self, nid, typ, pos, nxt=None, tags=None, cond=None, deco=None):
        self.nodes[nid] = {"type": typ, "pos": pos, "next": list(nxt or []), "tags": list(tags or []), "cond": dict(cond or {})}
        if deco is not None:
            self.nodes[nid]["deco"] = deco
        self.order.append(nid)
        if typ == "start":
            self.start = nid
        if typ == "crystal_spot":
            self.crystal_spots.append(nid)
        return nid

    def chain(self, prefix, positions, types, close_to=None, first_next=None):
        """Cria uma sequencia de nos ligados. types: lista de tipos (mesmo tamanho)."""
        ids = []
        for i, (p, t) in enumerate(zip(positions, types)):
            ids.append(self.add("%s%d" % (prefix, i), t, p))
        for i in range(len(ids) - 1):
            self.nodes[ids[i]]["next"].append(ids[i + 1])
        if close_to:
            self.nodes[ids[-1]]["next"].append(close_to)
        return ids

    def link(self, a, b, cond=None):
        if b not in self.nodes[a]["next"]:
            self.nodes[a]["next"].append(b)
        if cond:
            self.nodes[a]["cond"][b] = cond

    def nearest(self, ids, pt):
        return min(ids, key=lambda k: math.dist(self.nodes[k]["pos"][:2], pt[:2]))

    def write(self, extra=None):
        os.makedirs(ROOT_DATA, exist_ok=True)
        # recalcula a partir dos tipos finais (tipos podem mudar depois do add)
        starts = [k for k in self.order if self.nodes[k]["type"] == "start"]
        self.start = starts[0] if starts else self.start
        self.crystal_spots = [k for k in self.order if self.nodes[k]["type"] == "crystal_spot"]
        out = {"id": self.id, "start": self.start, "crystal_spots": self.crystal_spots, "nodes": {}}
        for k in self.order:
            n = dict(self.nodes[k])
            n["pos"] = to_godot(n["pos"])
            if "deco" in n:
                n["deco"] = to_godot(n["deco"])
            out["nodes"][k] = n
        for k, v in (extra or {}).items():
            out[k] = v
        path = os.path.join(ROOT_DATA, self.id + ".json")
        with open(path, "w") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
        print("WROTE", path, len(self.nodes), "nos")

    def road(self, name, width=1.05, col="#EFE4CF", edge="#D9C9A8", z_off=-0.02, skip_cond=False):
        """Estrada de pedra sob as casas (segue as arestas do grafo)."""
        parts = []
        m = mat("road_" + col, col, 0.85)
        me = mat("road_edge_" + edge, edge, 0.85)
        done = set()
        for k in self.order:
            a = self.nodes[k]["pos"]
            for nx in self.nodes[k]["next"]:
                if (k, nx) in done:
                    continue
                done.add((k, nx))
                b = self.nodes[nx]["pos"]
                L = math.dist(a[:2], b[:2])
                if L < 0.05 or L > 4.0:
                    continue
                ang = math.atan2(b[1] - a[1], b[0] - a[0])
                mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2 + z_off)
                parts.append(box(name + "_seg", mid, (L + width * 0.6, width, 0.06), m, 0.025, rot=(0, math.atan2(-(b[2] - a[2]), L), ang)))
                parts.append(box(name + "_edge", (mid[0], mid[1], mid[2] - 0.03), (L + width * 0.7, width + 0.16, 0.05), me, 0.02, rot=(0, math.atan2(-(b[2] - a[2]), L), ang)))
            parts.append(cyl(name + "_pad", (a[0], a[1], a[2] + z_off), width * 0.62, 0.06, m, 24))
        return join(parts, name)


def set_origin(o, point):
    bpy.context.scene.cursor.location = point
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    bpy.context.scene.cursor.location = (0, 0, 0)
