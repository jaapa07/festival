class_name BoardEnv
extends Node3D
## Ambiente de um tabuleiro: carrega o diorama .glb, ceu, luz, neblina, agua animada,
## particulas de ambiente e anima objetos pelo prefixo do nome:
##   spin_*  gira    bob_*  flutua    sway_*  balanca    drift_*  deriva em circulo
##   water_* recebe shader de agua    glow_*  pulsa emissao

@export var board_id: String = ""

var env: Environment
var sun: DirectionalLight3D
var diorama: Node3D
var _anim: Array = []
var _t := 0.0
var water_mat: ShaderMaterial

const WATER_SHADER := """
shader_type spatial;
render_mode cull_disabled;
uniform vec4 deep : source_color = vec4(0.25, 0.65, 1.0, 1.0);
uniform vec4 shallow : source_color = vec4(0.55, 0.9, 1.0, 1.0);
uniform vec4 foam : source_color = vec4(1.0, 1.0, 1.0, 1.0);
uniform float alpha = 0.88;
void vertex() {
	VERTEX.y += sin(VERTEX.x * 1.6 + TIME * 1.4) * 0.03 + cos(VERTEX.z * 1.3 + TIME * 1.1) * 0.03;
}
void fragment() {
	vec2 w = (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xz;
	float n = sin(w.x * 2.3 + TIME * 1.2) * sin(w.y * 2.1 - TIME * 0.9);
	float caustic = smoothstep(0.55, 0.95, n);
	ALBEDO = mix(deep.rgb, shallow.rgb, 0.5 + 0.5 * sin(w.x * 0.4 + w.y * 0.3 + TIME * 0.3));
	ALBEDO = mix(ALBEDO, foam.rgb, caustic * 0.55);
	ROUGHNESS = 0.08;
	METALLIC = 0.0;
	SPECULAR = 0.7;
	ALPHA = alpha;
}
"""


func _ready() -> void:
	if board_id == "":
		board_id = Game.board_id
	var data := _board_json()
	var cfg: Dictionary = data.get("env", {})
	_make_env(cfg)
	var path := "res://assets/boards/%s/%s.glb" % [board_id, board_id]
	if ResourceLoader.exists(path):
		diorama = (load(path) as PackedScene).instantiate()
		diorama.name = "Diorama"
		add_child(diorama)
		Toon.apply(diorama, true, 0.12, true)
		_scan(diorama)
	for a in cfg.get("ambient", []):
		Fx.ambient(self, str(a))
	_load_extras(data)


## Decoracoes extras (assets de terceiros CC0) em data/boards/<id>_extras.json, posicionadas
## a mao em relacao a nos do grafo: {"glb", "near", "offset":[x,y,z], "rot_y", "scale", "z_up"}.
func _load_extras(data: Dictionary) -> void:
	var f := FileAccess.open("res://data/boards/%s_extras.json" % board_id, FileAccess.READ)
	if f == null:
		return
	var ex: Variant = JSON.parse_string(f.get_as_text())
	if not (ex is Dictionary):
		return
	var nodes: Dictionary = data.get("nodes", {})
	for e in ex.get("props", []):
		var path := str(e.get("glb", ""))
		if not ResourceLoader.exists(path):
			continue
		var holder := Node3D.new()
		holder.name = "Extra_" + path.get_file().get_basename()
		add_child(holder)
		var base := Vector3.ZERO
		if nodes.has(str(e.get("near", ""))):
			var pp: Array = nodes[str(e["near"])]["pos"]
			base = Vector3(float(pp[0]), float(pp[1]), float(pp[2]))
		var off: Array = e.get("offset", [0, 0, 0])
		holder.position = base + Vector3(float(off[0]), float(off[1]), float(off[2]))
		holder.rotation_degrees.y = float(e.get("rot_y", 0.0))
		holder.scale = Vector3.ONE * float(e.get("scale", 1.0))
		var m: Node3D = (load(path) as PackedScene).instantiate()
		holder.add_child(m)
		if bool(e.get("z_up", false)):
			m.rotation_degrees.x = 90.0
		Toon.apply(m, true, 0.15)


func _board_json() -> Dictionary:
	var f := FileAccess.open("res://data/boards/%s.json" % board_id, FileAccess.READ)
	if f == null:
		return {}
	var d: Variant = JSON.parse_string(f.get_as_text())
	return d if d is Dictionary else {}


func _make_env(cfg: Dictionary) -> void:
	var we := WorldEnvironment.new()
	env = Environment.new()
	var sky := Sky.new()
	var sm := ProceduralSkyMaterial.new()
	sm.sky_top_color = Color(str(cfg.get("sky_top", "#5FB8FF")))
	sm.sky_horizon_color = Color(str(cfg.get("sky_horizon", "#E8F7FF")))
	sm.ground_horizon_color = sm.sky_horizon_color
	sm.ground_bottom_color = Color(str(cfg.get("ground", "#FFFFFF")))
	sm.sky_curve = 0.12
	sm.sun_angle_max = 15
	sky.sky_material = sm
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = float(cfg.get("ambient_energy", 0.45))
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = float(cfg.get("exposure", 0.92))
	env.tonemap_white = 1.4
	env.ssao_enabled = true
	env.ssao_radius = 1.5
	env.ssao_intensity = 1.6
	env.glow_enabled = true
	env.glow_intensity = 0.3
	env.glow_hdr_threshold = 1.1
	env.glow_bloom = 0.0
	env.adjustment_enabled = true
	env.adjustment_saturation = float(cfg.get("saturation", 1.12))
	if cfg.has("fog"):
		env.fog_enabled = true
		env.fog_light_color = Color(str(cfg["fog"]))
		env.fog_density = float(cfg.get("fog_density", 0.0015))
		env.fog_sky_affect = 0.0
		env.fog_aerial_perspective = 0.4
	if Game.low_end():
		env.ssao_enabled = false
		env.glow_enabled = false
		env.fog_enabled = false
	we.environment = env
	add_child(we)
	sun = DirectionalLight3D.new()
	var sr: Array = cfg.get("sun", [-50, -35])
	sun.rotation_degrees = Vector3(float(sr[0]), float(sr[1]), 0)
	sun.light_energy = float(cfg.get("sun_energy", 1.15))
	sun.light_color = Color(str(cfg.get("sun_color", "#FFF6E5")))
	sun.shadow_enabled = true
	sun.shadow_blur = 1.5
	sun.directional_shadow_max_distance = 70
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	if Game.low_end():
		sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
		sun.directional_shadow_max_distance = 40
	add_child(sun)


func _scan(root: Node) -> void:
	for n in root.find_children("*", "Node3D", true, false):
		var nm := String(n.name).to_lower()
		var node := n as Node3D
		if nm.begins_with("water_"):
			_apply_water(node)
		var kind := ""
		for k in ["spin_cw_", "spin_", "bob_", "sway_", "drift_", "glow_"]:
			if nm.begins_with(k):
				kind = k.trim_suffix("_")
				break
		if kind != "":
			_anim.append({"n": node, "kind": kind, "base_pos": node.position, "base_rot": node.rotation, "phase": randf() * TAU, "center": _center(node)})


func _center(n: Node3D) -> Vector3:
	if n is MeshInstance3D:
		return (n as MeshInstance3D).get_aabb().get_center()
	return Vector3.ZERO


func _apply_water(n: Node3D) -> void:
	if water_mat == null:
		var sh := Shader.new()
		sh.code = WATER_SHADER
		water_mat = ShaderMaterial.new()
		water_mat.shader = sh
		var cfg: Dictionary = _board_json().get("env", {})
		if cfg.has("water_deep"):
			water_mat.set_shader_parameter("deep", Color(str(cfg["water_deep"])))
			water_mat.set_shader_parameter("shallow", Color(str(cfg.get("water_shallow", cfg["water_deep"]))))
	for mi in [n] + n.find_children("*", "MeshInstance3D", true, false):
		if mi is MeshInstance3D:
			(mi as MeshInstance3D).material_override = water_mat


func set_water_color(deep: Color, shallow: Color) -> void:
	if water_mat:
		water_mat.set_shader_parameter("deep", deep)
		water_mat.set_shader_parameter("shallow", shallow)


func find(name_prefix: String) -> Array:
	var out: Array = []
	if diorama == null:
		return out
	for n in diorama.find_children("*", "Node3D", true, false):
		if String(n.name).to_lower().begins_with(name_prefix.to_lower()):
			out.append(n)
	return out


func _process(delta: float) -> void:
	_t += delta
	for a in _anim:
		var n: Node3D = a["n"]
		if not is_instance_valid(n):
			continue
		var ph: float = a["phase"]
		match a["kind"]:
			"spin_cw":
				n.rotate_object_local(Vector3(0, 0, 1) if String(n.name).contains("blade") else Vector3.UP, -delta * 1.2)
			"spin":
				n.rotate_object_local(Vector3(0, 0, 1) if String(n.name).contains("blade") else Vector3.UP, delta * 1.2)
			"bob":
				n.position = a["base_pos"] + Vector3(0, sin(_t * 1.1 + ph) * 0.18, 0)
			"sway":
				n.rotation = a["base_rot"] + Vector3(sin(_t * 1.3 + ph) * 0.03, 0, cos(_t * 1.1 + ph) * 0.03)
			"drift":
				var c: Vector3 = a["center"]
				var r := 0.6
				n.position = a["base_pos"] + Vector3(cos(_t * 0.25 + ph) * r * 3.0, sin(_t * 0.9 + ph) * 0.2, sin(_t * 0.25 + ph) * r * 3.0) - Vector3.ZERO * c.length() * 0.0
			"glow":
				n.scale = Vector3.ONE * (1.0 + sin(_t * 3.0 + ph) * 0.04)
