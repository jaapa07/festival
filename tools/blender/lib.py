"""Biblioteca de modelagem autorada do Festival dos Mundos.

Todos os assets 3D sao construidos aqui com formas explicitas (nada de ruido
aleatorio). Convencoes:
  * Blender: Z para cima, personagens olham para +Y  -> no Godot olham para -Z.
  * 1 unidade = 1 metro. Personagens jogaveis tem ~1.1 m.
  * Ossos sempre apontam para +Z (roll 0): rot X = balanco frente/tras,
    rot Z = inclinacao lateral, rot Y = torcao.
"""
import bpy
import bmesh
import math
import os
from mathutils import Vector, Euler

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ASSETS = os.path.join(ROOT, "assets")


# ---------------------------------------------------------------- cena
_MATS = {}


def reset():
    _MATS.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for c in (bpy.data.actions, bpy.data.materials, bpy.data.meshes):
        for item in list(c):
            c.remove(item)


def hexcol(h, a=1.0):
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    # sRGB -> linear (glTF base color e linear)
    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(r), lin(g), lin(b), a)


def mat(name, color, rough=0.55, metal=0.0, emit=None, emit_strength=1.0, alpha=1.0):
    key = (name, color, rough, metal, emit, alpha)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = hexcol(color, alpha)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emit:
        bsdf.inputs["Emission Color"].default_value = hexcol(emit)
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
        m.blend_method = "BLEND"
    _MATS[key] = m
    return m


def _finish(obj, name, material, smooth=True):
    obj.name = name
    if material is not None:
        obj.data.materials.clear()
        obj.data.materials.append(material)
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
        if hasattr(obj.data, "use_auto_smooth"):
            obj.data.use_auto_smooth = True
            obj.data.auto_smooth_angle = math.radians(50)
    return obj


def sphere(name, loc, radius=1.0, scale=(1, 1, 1), material=None, seg=24, rings=16, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, radius=radius, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.scale = scale
    apply_tf(o)
    return _finish(o, name, material)


def cyl(name, loc, radius, depth, material=None, verts=24, rot=(0, 0, 0), scale=(1, 1, 1), smooth=True, bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.scale = scale
    apply_tf(o)
    if bevel > 0:
        add_bevel(o, bevel, 2)
    _finish(o, name, material, smooth)
    if smooth and hasattr(o.data, "use_auto_smooth"):
        o.data.use_auto_smooth = True
        o.data.auto_smooth_angle = math.radians(40)
    return o


def cone(name, loc, r1, r2, depth, material=None, verts=24, rot=(0, 0, 0), scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.scale = scale
    apply_tf(o)
    return _finish(o, name, material)


def torus(name, loc, major, minor, material=None, rot=(0, 0, 0), scale=(1, 1, 1), seg=32, mseg=12):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=seg,
                                     minor_segments=mseg, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.scale = scale
    apply_tf(o)
    return _finish(o, name, material)


def box(name, loc, size, material=None, bevel=0.05, segs=3, rot=(0, 0, 0)):
    """Caixa com cantos arredondados (estetica de brinquedo)."""
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.scale = size
    apply_tf(o)
    if bevel > 0:
        add_bevel(o, bevel, segs)
    _finish(o, name, material, smooth=True)
    return o


def add_bevel(o, width, segs=3):
    mod = o.modifiers.new("bevel", "BEVEL")
    mod.width = width
    mod.segments = segs
    mod.limit_method = "ANGLE"
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier=mod.name)


def subdiv(o, levels=1):
    mod = o.modifiers.new("sub", "SUBSURF")
    mod.levels = levels
    mod.render_levels = levels
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier=mod.name)


def apply_tf(o):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)


def apply_all(o):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def join(objs, name):
    objs = [o for o in objs if o is not None]
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.active_object
    o.name = name
    return o


def tube(name, points, radius, material=None, verts=12, closed_ends=True):
    """Tubo suave passando por uma lista de pontos (curva bezier convertida)."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = 3
    cu.use_fill_caps = closed_ends
    sp = cu.splines.new("POLY")
    sp.points.add(len(points) - 1)
    for i, p in enumerate(points):
        sp.points[i].co = (p[0], p[1], p[2], 1)
    ob = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(ob)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.convert(target="MESH")
    o = bpy.context.active_object
    return _finish(o, name, material)


def extrude_shape(name, pts2d, depth, loc=(0, 0, 0), material=None, bevel=0.0, rot=(0, 0, 0)):
    """Extrusao de um poligono 2D (XY) na direcao Z."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, 0)) for x, y in pts2d]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]:
        v.co.z += depth
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    apply_all(o)
    if bevel > 0:
        add_bevel(o, bevel, 2)
    return _finish(o, name, material, smooth=False)


def star_points(n, r_out, r_in, rot=math.pi / 2):
    pts = []
    for i in range(n * 2):
        r = r_out if i % 2 == 0 else r_in
        a = rot + i * math.pi / n
        pts.append((math.cos(a) * r, math.sin(a) * r))
    return pts


def text_mesh(name, txt, loc, size, depth, material=None, rot=(0, 0, 0)):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    t = bpy.context.active_object
    t.data.body = txt
    t.data.size = size
    t.data.extrude = depth
    t.data.align_x = "CENTER"
    t.data.align_y = "CENTER"
    t.data.bevel_depth = depth * 0.25
    bpy.ops.object.convert(target="MESH")
    o = bpy.context.active_object
    return _finish(o, name, material, smooth=False)


# ---------------------------------------------------------------- rig
def armature(name, bones):
    """bones: lista de (nome, head(x,y,z), comprimento, pai)."""
    arm = bpy.data.armatures.new(name + "_rig")
    ob = bpy.data.objects.new(name + "_rig", arm)
    bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    for bname, head, length, parent in bones:
        b = arm.edit_bones.new(bname)
        b.head = head
        b.tail = (head[0], head[1], head[2] + length)
        b.roll = 0
        if parent:
            b.parent = arm.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in ob.pose.bones:
        pb.rotation_mode = "XYZ"
    return ob


def bind_rigid(parts_by_bone, rig, name):
    """parts_by_bone: dict bone -> [objetos]. Cada parte segue 100% seu osso."""
    objs = []
    for bone, parts in parts_by_bone.items():
        for p in parts:
            if p is None:
                continue
            vg = p.vertex_groups.new(name=bone)
            vg.add(list(range(len(p.data.vertices))), 1.0, "REPLACE")
            objs.append(p)
    mesh = join(objs, name)
    mod = mesh.modifiers.new("rig", "ARMATURE")
    mod.object = rig
    mesh.parent = rig
    return mesh


def make_action(rig, name, length, keys, loop=True):
    """keys: {bone: [(frame, (rx,ry,rz) graus, (lx,ly,lz) ou None, (sx,sy,sz) ou None)]}"""
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    rig.animation_data_create()
    rig.animation_data.action = act
    for pb in rig.pose.bones:
        pb.rotation_euler = (0, 0, 0)
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)
    for bone, frames in keys.items():
        pb = rig.pose.bones[bone]
        for fr in frames:
            f = fr[0]
            rot = fr[1] if len(fr) > 1 else None
            loc = fr[2] if len(fr) > 2 else None
            scl = fr[3] if len(fr) > 3 else None
            if rot is not None:
                pb.rotation_euler = tuple(math.radians(a) for a in rot)
                pb.keyframe_insert("rotation_euler", frame=f)
            if loc is not None:
                pb.location = loc
                pb.keyframe_insert("location", frame=f)
            if scl is not None:
                pb.scale = scl
                pb.keyframe_insert("scale", frame=f)
    for fc in act.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.easing = "AUTO"
    act.frame_range = (0, length)
    # empilha em uma trilha NLA para o exportador glTF pegar todas
    tr = rig.animation_data.nla_tracks.new()
    tr.name = name
    st = tr.strips.new(name, 0, act)
    st.mute = False
    rig.animation_data.action = None
    return act


# ---------------------------------------------------------------- export
def export_glb(path, animations=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    kw = dict(filepath=path, export_format="GLB", export_yup=True, export_apply=True,
              export_texcoords=True, export_normals=True, export_materials="EXPORT")
    if animations:
        kw.update(export_animations=True, export_animation_mode="NLA_TRACKS",
                  export_nla_strips=True, export_force_sampling=True, export_def_bones=False,
                  export_anim_single_armature=True)
    else:
        kw.update(export_animations=False, export_skins=False)
    bpy.ops.export_scene.gltf(**kw)
    print("EXPORTED", path)


ANIM_PREFIXES = ("spin_", "bob_", "sway_", "drift_", "glow_", "water_", "draw_", "dyn_")


def merge_static(name="static"):
    """Une todos os objetos estaticos (sem prefixo de animacao) num unico objeto (menos draw calls)."""
    statics = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.lower().startswith(ANIM_PREFIXES) and o.parent is None]
    if len(statics) < 2:
        return
    for o in statics:
        apply_all(o)
    join(statics, name)


def uv_unwrap_all():
    for o in bpy.data.objects:
        if o.type == "MESH" and not o.data.uv_layers:
            bpy.ops.object.select_all(action="DESELECT")
            o.select_set(True)
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.uv.smart_project(angle_limit=1.15)
            bpy.ops.object.mode_set(mode="OBJECT")
