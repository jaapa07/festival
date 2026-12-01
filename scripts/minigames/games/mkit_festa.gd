extends RefCounted
## Utilitarios proprios dos minigames m02-m06 (agua estilizada, animacao de decoracao
## por prefixo de nome, rotulos 3D e textos flutuantes). Uso: const Kit = preload("res://scripts/minigames/games/mkit_festa.gd")

const FONT := "res://assets/ui/fonts/baloo-2-latin-800-normal.woff2"

const WATER_SHADER := """
shader_type spatial;
render_mode cull_disabled;
uniform vec4 deep : source_color = vec4(0.25, 0.65, 1.0, 1.0);
uniform vec4 shallow : source_color = vec4(0.55, 0.9, 1.0, 1.0);
uniform vec4 foam : source_color = vec4(1.0, 1.0, 1.0, 1.0);
uniform float alpha = 0.9;
void vertex() {
	VERTEX.y += sin(VERTEX.x * 1.6 + TIME * 1.4) * 0.03 + cos(VERTEX.z * 1.3 + TIME * 1.1) * 0.03;
}
void fragment() {
	vec2 w = (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xz;
	float n = sin(w.x * 2.3 + TIME * 1.2) * sin(w.y * 2.1 - TIME * 0.9);
	float caustic = smoothstep(0.75, 0.98, n);
	ALBEDO = mix(deep.rgb, shallow.rgb, 0.5 + 0.5 * sin(w.x * 0.4 + w.y * 0.3 + TIME * 0.3));
	ALBEDO = mix(ALBEDO, foam.rgb, caustic * 0.3);
	ROUGHNESS = 0.08;
	SPECULAR = 0.7;
	ALPHA = alpha;
}
"""


## Aplica shader de agua em todos os nos "water_*" e devolve o material.
static func apply_water(root: Node, deep: Color, shallow: Color) -> ShaderMaterial:
	var sh := Shader.new()
	sh.code = WATER_SHADER
	var m := ShaderMaterial.new()
	m.shader = sh
	m.set_shader_parameter("deep", deep)
	m.set_shader_parameter("shallow", shallow)
	for n in root.find_children("*", "MeshInstance3D", true, false):
		if String(n.name).to_lower().begins_with("water_"):
			(n as MeshInstance3D).material_override = m
	return m


## Coleta nos decorativos animados (bob_, spin_, sway_, drift_, glow_).
static func collect_anims(root: Node) -> Array:
	var out: Array = []
	var k := 0
	for n in root.find_children("*", "Node3D", true, false):
		var nm := String(n.name).to_lower()
		for pre in ["bob_", "spin_", "sway_", "drift_", "glow_"]:
			if nm.begins_with(pre):
				var nd := n as Node3D
				out.append({"n": nd, "kind": pre.trim_suffix("_"), "pos": nd.position, "rot": nd.rotation, "ph": k * 1.37})
				k += 1
				break
	return out


static func tick_anims(list: Array, t: float, delta: float) -> void:
	for a in list:
		var n: Node3D = a["n"]
		if not is_instance_valid(n):
			continue
		var ph: float = a["ph"]
		match str(a["kind"]):
			"bob":
				n.position = a["pos"] + Vector3(0, sin(t * 1.1 + ph) * 0.22, 0)
			"spin":
				if String(n.name).to_lower().contains("gear"):
					n.rotate_z(delta * (1.6 if int(ph * 10.0) % 2 == 0 else -1.6))
				else:
					n.rotate_y(delta * 0.8)
			"sway":
				n.rotation = a["rot"] + Vector3(sin(t * 1.3 + ph) * 0.05, 0, cos(t * 1.1 + ph) * 0.05)
			"drift":
				n.position = a["pos"] + Vector3(cos(t * 0.2 + ph) * 1.5, sin(t * 0.9 + ph) * 0.15, sin(t * 0.2 + ph) * 1.5)
			"glow":
				n.scale = Vector3.ONE * (1.0 + sin(t * 3.0 + ph) * 0.06)


static func label3d(text: String, size: int, col: Color, billboard: bool = true) -> Label3D:
	var l := Label3D.new()
	l.text = text
	l.font = load(FONT)
	l.font_size = size
	l.outline_size = maxi(8, size / 5)
	l.modulate = col
	l.outline_modulate = Color("#5A3A22")
	l.pixel_size = 0.006
	if billboard:
		l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.no_depth_test = true
	return l


## Texto que sobe e some (feedback de acerto/erro).
static func popup(parent: Node, text: String, pos: Vector3, col: Color, size: int = 72) -> void:
	if parent == null or not parent.is_inside_tree():
		return
	var l := label3d(text, size, col)
	parent.add_child(l)
	l.global_position = pos
	l.scale = Vector3.ONE * 0.4
	var tw := l.create_tween()
	tw.tween_property(l, "scale", Vector3.ONE, 0.18).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.parallel().tween_property(l, "position:y", l.position.y + 1.0, 0.9)
	tw.tween_property(l, "modulate:a", 0.0, 0.3)
	tw.parallel().tween_property(l, "outline_modulate:a", 0.0, 0.3)
	tw.tween_callback(l.queue_free)


## Material proprio (duplicado) da primeira superficie de um no importado, para tingir/brilhar.
static func own_material(root: Node) -> StandardMaterial3D:
	var mis: Array = [root] if root is MeshInstance3D else []
	mis += root.find_children("*", "MeshInstance3D", true, false)
	for n in mis:
		var mi := n as MeshInstance3D
		if mi.mesh == null:
			continue
		var m := mi.get_active_material(0)
		if m is StandardMaterial3D:
			var sm := (m as StandardMaterial3D).duplicate() as StandardMaterial3D
			mi.set_surface_override_material(0, sm)
			return sm
	return null


## Todas as malhas de um no (para trocar materiais em bloco).
static func meshes(root: Node) -> Array:
	var mis: Array = [root] if root is MeshInstance3D else []
	mis += root.find_children("*", "MeshInstance3D", true, false)
	return mis


## Ceu noturno/entardecer com sol e ambiente, sem depender do make_environment.
static func tint_env(we: WorldEnvironment, fog_col: Color, fog_density: float) -> void:
	we.environment.fog_enabled = true
	we.environment.fog_light_color = fog_col
	we.environment.fog_density = fog_density


static func ring_mesh(col: Color, r_in: float, r_out: float, emit: float = 0.6) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var tm := TorusMesh.new()
	tm.inner_radius = r_in
	tm.outer_radius = r_out
	mi.mesh = tm
	var m := StandardMaterial3D.new()
	m.albedo_color = col
	m.emission_enabled = true
	m.emission = col
	m.emission_energy_multiplier = emit
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mi.material_override = m
	return mi
