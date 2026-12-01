class_name Fx
extends RefCounted
## Biblioteca de efeitos visuais (GPUParticles3D com parametros autorados).
## Uso: Fx.spawn(parent, "coin_burst", posicao)

const TEX := "res://assets/vfx/textures/%s.png"

static var _cache: Dictionary = {}

# kind -> parametros
const DEFS := {
	"coin_burst": {"mesh": "coin", "amount": 14, "life": 1.0, "vel": [3.0, 5.5], "spread": 35.0, "gravity": -12.0, "scale": [0.6, 0.9], "dir": [0, 1, 0], "spin": true},
	"coin_drain": {"mesh": "coin", "amount": 8, "life": 0.9, "vel": [1.5, 3.0], "spread": 60.0, "gravity": -9.0, "scale": [0.5, 0.7], "dir": [0, 1, 0], "spin": true, "tint": "#B0A090"},
	"confetti": {"tex": "confetti3", "frames": 3, "amount": 90, "life": 2.6, "vel": [5.0, 9.0], "spread": 40.0, "gravity": -5.0, "scale": [0.12, 0.2], "dir": [0, 1, 0], "colors": ["#FF4A5A", "#FFC83D", "#2DBE6C", "#2F7BFF", "#B07CFF", "#FF8A2B"], "damp": 2.5, "spin": true},
	"dust_step": {"tex": "puff", "amount": 6, "life": 0.5, "vel": [0.5, 1.2], "spread": 80.0, "gravity": 0.5, "scale": [0.18, 0.3], "dir": [0, 0.3, 0], "colors": ["#FFFFFF"], "alpha": 0.7},
	"landing_puff": {"tex": "puff", "amount": 12, "life": 0.6, "vel": [1.5, 2.5], "spread": 90.0, "gravity": 0.0, "scale": [0.25, 0.4], "dir": [0, 0.1, 0], "colors": ["#FFFFFF"], "alpha": 0.8, "damp": 3.0},
	"sparkle": {"tex": "sparkle", "amount": 16, "life": 0.9, "vel": [1.0, 2.5], "spread": 180.0, "gravity": 0.0, "scale": [0.12, 0.25], "dir": [0, 1, 0], "colors": ["#FFFFFF", "#FFE94A"], "emit": 3.0},
	"crystal_reveal": {"tex": "star", "amount": 40, "life": 1.6, "vel": [2.0, 5.0], "spread": 180.0, "gravity": -1.0, "scale": [0.15, 0.32], "dir": [0, 1, 0], "colors": ["#9DF3FF", "#FFFFFF", "#FFE94A"], "emit": 4.0, "damp": 1.5},
	"shield_bubble": {"tex": "ring", "amount": 8, "life": 0.8, "vel": [0.2, 0.5], "spread": 180.0, "gravity": 0.0, "scale": [0.6, 1.2], "dir": [0, 1, 0], "colors": ["#7DF9FF"], "emit": 2.0, "grow": true},
	"portal_swap": {"tex": "sparkle", "amount": 50, "life": 1.0, "vel": [2.0, 4.0], "spread": 180.0, "gravity": 0.0, "scale": [0.12, 0.25], "dir": [0, 1, 0], "colors": ["#8A4FFF", "#C9A8FF", "#FFFFFF"], "emit": 3.0, "damp": 2.0},
	"lightning": {"tex": "bolt", "amount": 6, "life": 0.5, "vel": [0.0, 0.5], "spread": 20.0, "gravity": 0.0, "scale": [0.6, 1.0], "dir": [0, -1, 0], "colors": ["#FFE94A", "#FFFFFF"], "emit": 6.0},
	"splash": {"tex": "drop", "amount": 24, "life": 0.8, "vel": [2.5, 4.5], "spread": 40.0, "gravity": -12.0, "scale": [0.08, 0.16], "dir": [0, 1, 0], "colors": ["#8FD8FF", "#FFFFFF"], "alpha": 0.9},
	"lava_bubble": {"tex": "soft_circle", "amount": 10, "life": 1.2, "vel": [0.5, 1.5], "spread": 25.0, "gravity": 1.0, "scale": [0.15, 0.3], "dir": [0, 1, 0], "colors": ["#FF6BB5", "#FFB23F"], "emit": 2.5},
	"firework": {"tex": "star", "amount": 70, "life": 1.4, "vel": [5.0, 8.0], "spread": 180.0, "gravity": -3.0, "scale": [0.12, 0.22], "dir": [0, 1, 0], "colors": ["#FF4A5A", "#FFE94A", "#2DBE6C", "#5FD8FF", "#E2338C"], "emit": 4.0, "damp": 2.5, "extra": "sparks"},
	# faiscas com rastro (fita em cruz); sem rastro no modo leve/Compatibility
	"sparks": {"tex": "soft_circle", "trail": 0.22, "amount": 28, "life": 0.9, "vel": [5.0, 9.0], "spread": 180.0, "gravity": -6.0, "scale": [0.06, 0.1], "dir": [0, 1, 0], "colors": ["#FFF6C8", "#FFE94A", "#FFB23F"], "emit": 4.0, "damp": 2.0},
	"hearts": {"tex": "heart", "amount": 10, "life": 1.2, "vel": [1.0, 2.0], "spread": 45.0, "gravity": 1.0, "scale": [0.15, 0.25], "dir": [0, 1, 0], "colors": ["#FF6B8A"], "emit": 1.0},
	"notes": {"tex": "note", "amount": 8, "life": 1.4, "vel": [0.8, 1.6], "spread": 40.0, "gravity": 0.5, "scale": [0.18, 0.28], "dir": [0, 1, 0], "colors": ["#2F7BFF", "#E2338C", "#FFC83D"]},
	"smoke": {"tex": "puff", "amount": 18, "life": 1.4, "vel": [0.8, 1.6], "spread": 30.0, "gravity": 0.8, "scale": [0.4, 0.8], "dir": [0, 1, 0], "colors": ["#6A6680", "#8A86A0"], "alpha": 0.8, "grow": true},
}

# efeitos de ambiente continuos
const AMBIENT := {
	"snow": {"tex": "snowflake", "amount": 220, "life": 8.0, "vel": [0.3, 0.8], "gravity": -0.6, "scale": [0.08, 0.16], "box": [30, 1, 30], "colors": ["#FFFFFF"], "height": 14.0},
	"fireflies": {"tex": "soft_circle", "amount": 60, "life": 6.0, "vel": [0.1, 0.4], "gravity": 0.05, "scale": [0.03, 0.06], "box": [26, 3, 26], "colors": ["#FFE94A", "#D7F23A"], "emit": 5.0, "height": 1.5},
	"embers": {"tex": "soft_circle", "amount": 140, "life": 5.0, "vel": [0.4, 1.0], "gravity": 0.4, "scale": [0.05, 0.1], "box": [30, 1, 30], "colors": ["#FF6BB5", "#FFB23F"], "emit": 4.0, "height": 0.0},
	"bubbles": {"tex": "ring", "amount": 40, "life": 4.0, "vel": [0.2, 0.4], "gravity": 0.3, "spread": 15.0, "scale": [0.03, 0.07], "box": [30, 1, 30], "colors": ["#CFF6FF"], "emit": 1.0, "height": -0.5},
	"sparkles": {"tex": "sparkle", "amount": 40, "life": 3.0, "vel": [0.1, 0.3], "gravity": 0.0, "scale": [0.04, 0.09], "box": [28, 4, 28], "colors": ["#FFFFFF", "#9DF3FF"], "emit": 3.0, "height": 2.0},
	"rain": {"tex": "drop", "amount": 400, "life": 1.2, "vel": [10.0, 12.0], "dir": [0, -1, 0], "spread": 4.0, "gravity": -8.0, "scale": [0.04, 0.06], "box": [30, 1, 30], "colors": ["#B0C8FF"], "alpha": 0.6, "height": 12.0},
}


static func _use_trail(d: Dictionary) -> bool:
	return d.has("trail") and not Game.low_end() and RenderingServer.get_rendering_device() != null


static func _mesh_for(d: Dictionary) -> Mesh:
	var key: String = str(d.get("mesh", d.get("tex", "")))
	if _use_trail(d):
		key += "_trail"
		if not _cache.has(key):
			var rm := RibbonTrailMesh.new()
			rm.shape = RibbonTrailMesh.SHAPE_CROSS
			rm.size = 1.2
			rm.sections = 4
			rm.section_length = 0.25
			var c := Curve.new()
			c.add_point(Vector2(0, 0.0))
			c.add_point(Vector2(0.75, 1.0))
			c.add_point(Vector2(1, 0.6))
			rm.curve = c
			var tm := StandardMaterial3D.new()
			tm.use_particle_trails = true
			tm.albedo_texture = load(TEX % "spark_trail")
			tm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			tm.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
			tm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			tm.vertex_color_use_as_albedo = true
			tm.cull_mode = BaseMaterial3D.CULL_DISABLED
			tm.emission_enabled = true
			tm.emission = Color.WHITE
			tm.emission_energy_multiplier = float(d.get("emit", 2.0))
			tm.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
			rm.material = tm
			_cache[key] = rm
		return _cache[key]
	if _cache.has(key):
		return _cache[key]
	var mesh: Mesh
	if d.has("mesh"):
		var sc: PackedScene = load("res://assets/props/%s.glb" % d["mesh"])
		var inst := sc.instantiate()
		var mi: MeshInstance3D = inst.find_children("*", "MeshInstance3D", true, false)[0]
		mesh = mi.mesh
		inst.free()
	else:
		var q := QuadMesh.new()
		q.size = Vector2(1, 1)
		var m := StandardMaterial3D.new()
		m.albedo_texture = load(TEX % d["tex"])
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
		m.vertex_color_use_as_albedo = true
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
		if d.has("frames"):
			m.particles_anim_h_frames = int(d["frames"])
			m.particles_anim_v_frames = 1
			m.particles_anim_loop = false
		if d.has("emit"):
			m.emission_enabled = true
			m.emission_energy_multiplier = float(d["emit"])
			m.emission = Color.WHITE
			m.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
		q.material = m
		mesh = q
	_cache[key] = mesh
	return mesh


static func _gradient(cols: Array, alpha: float) -> GradientTexture1D:
	var g := Gradient.new()
	g.offsets = PackedFloat32Array([0.0, 0.7, 1.0])
	var c0 := Color(str(cols[0]))
	g.colors = PackedColorArray([Color(c0, alpha), Color(c0, alpha), Color(c0, 0.0)])
	var t := GradientTexture1D.new()
	t.gradient = g
	return t


static func _make(d: Dictionary, one_shot: bool) -> GPUParticles3D:
	var p := GPUParticles3D.new()
	p.amount = int(d["amount"])
	p.lifetime = float(d["life"])
	p.one_shot = one_shot
	p.explosiveness = 0.95 if one_shot else 0.0
	p.draw_pass_1 = _mesh_for(d)
	if _use_trail(d):
		p.trail_enabled = true
		p.trail_lifetime = float(d["trail"])
	var m := ParticleProcessMaterial.new()
	var dir: Array = d.get("dir", [0, 1, 0])
	m.direction = Vector3(float(dir[0]), float(dir[1]), float(dir[2]))
	m.spread = float(d.get("spread", 180.0))
	var v: Array = d["vel"]
	m.initial_velocity_min = float(v[0])
	m.initial_velocity_max = float(v[1])
	m.gravity = Vector3(0, float(d.get("gravity", -9.8)), 0)
	var s: Array = d["scale"]
	m.scale_min = float(s[0])
	m.scale_max = float(s[1])
	m.damping_min = float(d.get("damp", 0.0))
	m.damping_max = float(d.get("damp", 0.0))
	if d.get("spin", false):
		m.angle_min = -180
		m.angle_max = 180
		m.angular_velocity_min = -360
		m.angular_velocity_max = 360
		m.particle_flag_rotate_y = d.has("mesh")
	if d.get("grow", false):
		var c := Curve.new()
		c.add_point(Vector2(0, 0.3))
		c.add_point(Vector2(1, 1.0))
		var ct := CurveTexture.new()
		ct.curve = c
		m.scale_curve = ct
	else:
		var c2 := Curve.new()
		c2.add_point(Vector2(0, 1.0))
		c2.add_point(Vector2(0.75, 1.0))
		c2.add_point(Vector2(1, 0.0))
		var ct2 := CurveTexture.new()
		ct2.curve = c2
		m.scale_curve = ct2
	if d.has("colors"):
		var cols: Array = d["colors"]
		if cols.size() > 1:
			var g := Gradient.new()
			var offs := PackedFloat32Array()
			var cc := PackedColorArray()
			for i in cols.size():
				offs.append(float(i) / (cols.size() - 1))
				cc.append(Color(str(cols[i])))
			g.offsets = offs
			g.colors = cc
			g.interpolation_mode = Gradient.GRADIENT_INTERPOLATE_CONSTANT
			var gt := GradientTexture1D.new()
			gt.gradient = g
			m.color_initial_ramp = gt
		else:
			m.color = Color(str(cols[0]), float(d.get("alpha", 1.0)))
		var fade := Gradient.new()
		fade.offsets = PackedFloat32Array([0.0, 0.8, 1.0])
		fade.colors = PackedColorArray([Color(1, 1, 1, float(d.get("alpha", 1.0))), Color(1, 1, 1, float(d.get("alpha", 1.0))), Color(1, 1, 1, 0)])
		var ft := GradientTexture1D.new()
		ft.gradient = fade
		m.color_ramp = ft
	if d.has("box"):
		var b: Array = d["box"]
		m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
		m.emission_box_extents = Vector3(float(b[0]) * 0.5, float(b[1]) * 0.5, float(b[2]) * 0.5)
	if d.has("frames"):
		# uma forma de confete por particula (atlas), sem animar
		m.anim_offset_min = 0.0
		m.anim_offset_max = 1.0
		m.anim_speed_min = 0.0
		m.anim_speed_max = 0.0
	if d.has("tint"):
		m.color = Color(str(d["tint"]))
	p.process_material = m
	p.visibility_aabb = AABB(Vector3(-20, -10, -20), Vector3(40, 30, 40))
	return p


## Efeito pontual (auto-destroi).
static func spawn(parent: Node, kind: String, pos: Vector3, scale: float = 1.0) -> GPUParticles3D:
	if Game.headless_sim or parent == null or not DEFS.has(kind):
		return null
	var d: Dictionary = DEFS[kind]
	if Game.low_end():
		d = d.duplicate()
		d["amount"] = maxi(4, int(d["amount"]) / 2)
	var p := _make(d, true)
	parent.add_child(p)
	p.global_position = pos
	p.scale = Vector3.ONE * scale
	p.emitting = true
	var t := parent.get_tree().create_timer(p.lifetime + 0.5)
	t.timeout.connect(p.queue_free)
	if d.has("extra"):
		spawn(parent, str(d["extra"]), pos, scale)
	return p


## Efeito de ambiente continuo.
static func ambient(parent: Node, kind: String, center: Vector3 = Vector3.ZERO) -> GPUParticles3D:
	if not AMBIENT.has(kind):
		return null
	var d: Dictionary = AMBIENT[kind]
	if Game.low_end():
		d = d.duplicate()
		d["amount"] = maxi(10, int(d["amount"]) / 3)
	var p := _make(d, false)
	parent.add_child(p)
	p.position = center + Vector3(0, float(d.get("height", 0.0)), 0)
	p.emitting = true
	p.preprocess = float(d["life"])
	return p


## Pequeno "pulo" de escala num no 3D (juice).
static func squash(n: Node3D, amount: float = 0.25, time: float = 0.3) -> void:
	if n == null or Game.reduce_motion():
		return
	var base := n.scale
	var tw := n.create_tween()
	tw.tween_property(n, "scale", base * Vector3(1 + amount, 1 - amount, 1 + amount), time * 0.3)
	tw.tween_property(n, "scale", base * Vector3(1 - amount * 0.5, 1 + amount * 0.5, 1 - amount * 0.5), time * 0.3)
	tw.tween_property(n, "scale", base, time * 0.4).set_trans(Tween.TRANS_ELASTIC)
