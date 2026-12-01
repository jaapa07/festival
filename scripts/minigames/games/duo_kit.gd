extends RefCounted
## Utilitarios compartilhados pelos minigames em dupla m13..m18 (agua, rotulos 3D, tremor, materiais).
## Uso: const Kit := preload("res://scripts/minigames/games/duo_kit.gd")

const BLUE := Color("#2F7BFF")
const RED := Color("#FF4A5A")
const CREAM := Color("#FFF6E5")
const BROWN := Color("#5A3A22")
const FONT := "res://assets/ui/fonts/baloo-2-latin-800-normal.woff2"

const WATER_SHADER := """
shader_type spatial;
render_mode cull_disabled;
uniform vec4 deep : source_color = vec4(0.18, 0.45, 0.75, 1.0);
uniform vec4 shallow : source_color = vec4(0.45, 0.82, 1.0, 1.0);
uniform vec4 foam : source_color = vec4(1.0, 1.0, 1.0, 1.0);
uniform float alpha = 0.9;
uniform float scale = 1.0;
void vertex() {
	VERTEX.y += sin(VERTEX.x * 1.6 + TIME * 1.4) * 0.03 + cos(VERTEX.z * 1.3 + TIME * 1.1) * 0.03;
}
void fragment() {
	vec2 w = (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xz * scale;
	float n = sin(w.x * 1.7 + sin(w.y * 0.9 + TIME * 0.5) * 1.6 + TIME * 1.0) * sin(w.y * 1.9 + sin(w.x * 0.7 - TIME * 0.4) * 1.6 - TIME * 0.8);
	float caustic = smoothstep(0.72, 0.98, n);
	float big = 0.5 + 0.5 * sin(w.x * 0.21 + sin(w.y * 0.17) * 2.0 + TIME * 0.25);
	ALBEDO = mix(deep.rgb, shallow.rgb, big);
	ALBEDO = mix(ALBEDO, foam.rgb, caustic * 0.28);
	ROUGHNESS = 0.08;
	SPECULAR = 0.7;
	ALPHA = alpha;
}
"""


static func water_material(deep: Color, shallow: Color, alpha: float = 0.9) -> ShaderMaterial:
	var sh := Shader.new()
	sh.code = WATER_SHADER
	var m := ShaderMaterial.new()
	m.shader = sh
	m.set_shader_parameter("deep", deep)
	m.set_shader_parameter("shallow", shallow)
	m.set_shader_parameter("alpha", alpha)
	return m


## Aplica o shader de agua em todos os MeshInstance3D cujo nome comeca com "water_".
static func apply_water(root: Node, deep: Color, shallow: Color, alpha: float = 0.9) -> void:
	var m := water_material(deep, shallow, alpha)
	for n in root.find_children("*", "MeshInstance3D", true, false):
		if String(n.name).to_lower().begins_with("water_"):
			(n as MeshInstance3D).material_override = m


static func label3d(text: String, size: int, col: Color, outline: Color = BROWN) -> Label3D:
	var l := Label3D.new()
	l.text = text
	l.font = load(FONT)
	l.font_size = size
	l.outline_size = maxi(8, size / 4)
	l.modulate = col
	l.outline_modulate = outline
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.pixel_size = 0.006
	l.no_depth_test = true
	return l


## Texto flutuante que sobe e some (feedback de pontos).
static func popup(parent: Node, text: String, pos: Vector3, col: Color, size: int = 72) -> void:
	if parent == null or not parent.is_inside_tree():
		return
	var l := label3d(text, size, col)
	parent.add_child(l)
	l.global_position = pos
	l.scale = Vector3.ONE * 0.4
	var tw := l.create_tween()
	tw.set_parallel(true)
	tw.tween_property(l, "scale", Vector3.ONE, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(l, "global_position", pos + Vector3(0, 1.6, 0), 1.1)
	tw.tween_property(l, "modulate:a", 0.0, 0.4).set_delay(0.7)
	tw.chain().tween_callback(l.queue_free)


## Tremor leve de camera (respeita "reduzir movimento").
static func shake(cam: Camera3D, amount: float = 0.25, time: float = 0.3) -> void:
	if cam == null or Game.reduce_motion() or not Game.settings.get("screen_shake", true):
		return
	var tw := cam.create_tween()
	var steps := 6
	for k in steps:
		var f := amount * (1.0 - float(k) / steps)
		tw.tween_property(cam, "h_offset", randf_range(-f, f), time / steps)
		tw.parallel().tween_property(cam, "v_offset", randf_range(-f, f), time / steps)
	tw.tween_property(cam, "h_offset", 0.0, 0.05)
	tw.parallel().tween_property(cam, "v_offset", 0.0, 0.05)


static func emissive(col: Color, energy: float = 1.5, unshaded: bool = false) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = col
	m.emission_enabled = true
	m.emission = col
	m.emission_energy_multiplier = energy
	if unshaded:
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	return m


## Nuvem de neblina/sprite macio (billboard) para atmosfera.
static func soft_sprite(col: Color, size: float, alpha: float) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(size, size)
	var m := StandardMaterial3D.new()
	m.albedo_texture = load("res://assets/vfx/textures/puff.png")
	m.albedo_color = Color(col, alpha)
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.no_depth_test = false
	q.material = m
	mi.mesh = q
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi


## Disco/anel achatado no chao (indicadores).
static func ring(inner: float, outer: float, col: Color, energy: float = 1.2) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var tm := TorusMesh.new()
	tm.inner_radius = inner
	tm.outer_radius = outer
	tm.rings = 32
	mi.mesh = tm
	mi.material_override = emissive(col, energy, true)
	mi.scale = Vector3(1, 0.15, 1)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi


## Placar de equipe padrao para score_text: "Equipe 3 x 2" (propria equipe primeiro).
static func versus(own: int, rival: int, prefix: String = Loc.t("Equipe")) -> String:
	return "%s %d x %d" % [prefix, own, rival]


## Coleta nos animados pelo prefixo do nome (spin_* gira no eixo Z local do Godot, bob_* flutua, sway_* balanca).
static func scan_anim(root: Node) -> Array:
	var out: Array = []
	for n in root.find_children("*", "Node3D", true, false):
		var nm := String(n.name).to_lower()
		for k in ["spin_", "bob_", "sway_"]:
			if nm.begins_with(k):
				var nd := n as Node3D
				out.append({"n": nd, "k": k, "p": nd.position, "r": nd.rotation, "ph": randf() * TAU})
	return out


static func tick_anim(list: Array, t: float) -> void:
	for a in list:
		var n: Node3D = a["n"]
		if not is_instance_valid(n):
			continue
		var ph := float(a["ph"])
		match str(a["k"]):
			"spin_":
				n.rotation.z = (a["r"] as Vector3).z + t * 1.4
			"bob_":
				n.position = (a["p"] as Vector3) + Vector3(0, sin(t * 1.3 + ph) * 0.18, 0)
			"sway_":
				n.rotation.z = (a["r"] as Vector3).z + sin(t * 1.1 + ph) * 0.08


## Instancia um .glb e devolve so o filho chamado `child` (sem dono), com contorno toon.
static func extract(path: String, child: String) -> Node3D:
	var inst := (load(path) as PackedScene).instantiate() as Node3D
	var keep := inst.find_child(child, true, false) as Node3D
	var holder := Node3D.new()
	if keep:
		keep.get_parent().remove_child(keep)
		keep.owner = null
		for c in keep.find_children("*", "", true, false):
			c.owner = null
		keep.position = Vector3.ZERO
		holder.add_child(keep)
	inst.free()
	Toon.apply(holder, true, 0.25)
	return holder
