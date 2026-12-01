extends MinigameBase
## m11 Tiro ao Balao (4 livres): baloes numerados sobem atras do balcao. Cada jogador move a propria
## mira (analogico) e dispara (A). Baloes grandes valem 1, medios 2, pequenos 3 e dourados 5.
## Mais pontos ao fim do tempo vence.

const PLANE_Z := -12.0
const X_MIN := -10.5
const X_MAX := 10.5
const Y_MIN := 1.2
const Y_MAX := 12.5
const RET_SPEED := 10.0
const SHOT_CD := 0.3
const COLORS := ["red", "blue", "green", "purple"]

var balloon_scenes: Dictionary = {}
var balloons: Array = []     # {node, value, r, speed, sway, phase, alive}
var reticles: Array = []     # Node3D por jogador
var ret_pos: Array = []
var ret_vel: Array = []
var shot_cd: Array = [0.0, 0.0, 0.0, 0.0]
var spawn_t := 0.0
var elapsed := 0.0
var bobbers: Array = []
var anim_t: Array = [0.0, 0.0, 0.0, 0.0]
var ai_goal: Array = [null, null, null, null]
var ai_fire_r: Array = [0.5, 0.5, 0.5, 0.5]
var _font: Font


func _init() -> void:
	time_limit = 35.0
	camera_pos = Vector3(0, 4.0, 10.5)
	camera_look = Vector3(0, 5.4, -12)


func _setup_scene() -> void:
	make_environment(Color("#5FB0FF"), Color("#D8F2FF"), Color("#8FD06A"), 1.15, 0.5)
	var level := load_prop("res://assets/minigames/m11/m11.glb")
	_font = load("res://assets/ui/fonts/baloo-2-latin-800-normal.woff2")
	cam.position = camera_pos
	cam.look_at(camera_look)
	cam.fov = 52
	bobbers.clear()
	for n in level.find_children("bob_*", "Node3D", true, false):
		bobbers.append({"node": n, "y": (n as Node3D).position.y})
	for c in COLORS + ["gold"]:
		balloon_scenes[c] = load("res://assets/minigames/m11/balloon_%s.glb" % c)
	for b in balloons:
		if is_instance_valid(b["node"]):
			(b["node"] as Node).queue_free()
	balloons.clear()
	reticles.clear()
	ret_pos.clear()
	ret_vel.clear()
	shot_cd = [0.0, 0.0, 0.0, 0.0]
	anim_t = [0.0, 0.0, 0.0, 0.0]
	ai_goal = [null, null, null, null]
	elapsed = 0.0
	spawn_t = 0.0
	for k in 4:
		var col: Color = Game.players[k].color()
		var start := Vector2(-6.0 + k * 4.0, 5.0)
		ret_pos.append(start)
		ret_vel.append(Vector2.ZERO)
		var r := _make_reticle(col, k)
		r.visible = k in participants
		reticles.append(r)
		r.position = Vector3(start.x, start.y, PLANE_Z + 0.4)
	for i in participants:
		var idx := int(i)
		var av := spawn_avatar(idx, Vector3(-5.4 + idx * 3.6, 0.0, 2.0), Vector3(0, 0, -1))
		av.frozen = true
		av.collision_layer = 0
		av.collision_mask = 0
		av.scale = Vector3.ONE * 1.15
	# alguns baloes ja no ceu durante as regras
	for k in 6:
		_spawn_balloon(Rng.range_f(2.0, 10.0))


func _make_reticle(col: Color, k: int) -> Node3D:
	var root := Node3D.new()
	arena.add_child(root)
	var m := StandardMaterial3D.new()
	m.albedo_color = col
	m.emission_enabled = true
	m.emission = col
	m.emission_energy_multiplier = 1.4
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.no_depth_test = true
	m.render_priority = 10
	var ring := MeshInstance3D.new()
	var tm := TorusMesh.new()
	tm.inner_radius = 0.66
	tm.outer_radius = 0.84
	ring.mesh = tm
	ring.material_override = m
	ring.rotation.x = PI / 2
	root.add_child(ring)
	for a in 4:
		var tick := MeshInstance3D.new()
		var bm := BoxMesh.new()
		bm.size = Vector3(0.13, 0.4, 0.05)
		tick.mesh = bm
		tick.material_override = m
		var ang := a * PI / 2
		tick.position = Vector3(cos(ang), sin(ang), 0) * 0.98
		tick.rotation.z = ang + PI / 2
		root.add_child(tick)
	var dot := MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = 0.07
	sm.height = 0.14
	dot.mesh = sm
	dot.material_override = m
	root.add_child(dot)
	var l := Label3D.new()
	l.text = (Loc.t("J%d") % (k + 1)) if not Game.players[k].is_ai else "CPU"
	l.font = _font
	l.font_size = 48
	l.outline_size = 12
	l.modulate = col.lightened(0.3)
	l.outline_modulate = Color("#5A3A22")
	l.pixel_size = 0.008
	l.position = Vector3(0, -1.3, 0)
	l.no_depth_test = true
	l.render_priority = 11
	root.add_child(l)
	return root


func _spawn_balloon(y: float = -1.5) -> void:
	var roll := Rng.range_f(0.0, 1.0)
	var value := 1
	if roll < 0.1:
		value = 5
	elif roll < 0.35:
		value = 3
	elif roll < 0.65:
		value = 2
	var key := "gold" if value == 5 else str(Rng.pick(COLORS))
	var node: Node3D = (balloon_scenes[key] as PackedScene).instantiate()
	arena.add_child(node)
	Toon.apply(node, true, 0.3)
	var s := ({1: 1.3, 2: 1.0, 3: 0.78, 5: 0.85}[value] as float) * 1.45
	node.scale = Vector3.ONE * s
	var x := Rng.range_f(X_MIN + 0.5, X_MAX - 0.5)
	node.position = Vector3(x, y, PLANE_Z)
	var lbl := Label3D.new()
	lbl.text = str(value)
	lbl.font = _font
	lbl.font_size = 96
	lbl.outline_size = 22
	lbl.modulate = Color.WHITE if value != 5 else Color("#FFF6A0")
	lbl.outline_modulate = Color("#5A3A22")
	lbl.pixel_size = 0.006
	lbl.position = Vector3(0, 0.05, 0.62)
	node.add_child(lbl)
	var speed := Rng.range_f(1.5, 2.4) + (1.0 if value == 5 else 0.0) + (0.3 if value == 3 else 0.0)
	balloons.append({"node": node, "value": value, "r": 0.66 * s, "speed": speed, "sway": Rng.range_f(0.2, 0.6), "phase": Rng.range_f(0.0, TAU), "alive": true, "x0": x})


func _on_play_start() -> void:
	spawn_t = 0.0


func _process(delta: float) -> void:
	# baloes de ar quente do cenario flutuam sempre
	var t := Time.get_ticks_msec() / 1000.0
	for b in bobbers:
		var n: Node3D = b["node"]
		if is_instance_valid(n):
			n.position.y = float(b["y"]) + sin(t * 0.8) * 0.3


func _play_process(delta: float) -> void:
	elapsed += delta
	spawn_t -= delta
	if spawn_t <= 0.0 and balloons.size() < 16:
		_spawn_balloon()
		spawn_t = Rng.range_f(0.35, 0.6)
	# baloes sobem
	for b in balloons:
		var node: Node3D = b["node"]
		node.position.y += float(b["speed"]) * delta
		node.position.x = float(b["x0"]) + sin(elapsed * 1.3 + float(b["phase"])) * float(b["sway"])
		node.rotation.z = sin(elapsed * 1.3 + float(b["phase"])) * 0.12
		if node.position.y > Y_MAX + 3.0:
			b["alive"] = false
			node.queue_free()
	# miras e disparos
	for i in participants:
		var idx := int(i)
		var ax := axis(idx)
		var v: Vector2 = ret_vel[idx]
		v = v.lerp(Vector2(ax.x, -ax.y) * RET_SPEED, 1.0 - exp(-14.0 * delta))
		ret_vel[idx] = v
		var p: Vector2 = ret_pos[idx] + v * delta
		p.x = clampf(p.x, X_MIN, X_MAX)
		p.y = clampf(p.y, Y_MIN, Y_MAX)
		ret_pos[idx] = p
		var r: Node3D = reticles[idx]
		r.position = Vector3(p.x, p.y, PLANE_Z + 0.4)
		r.rotation.z += delta * 1.5
		shot_cd[idx] = maxf(0.0, shot_cd[idx] - delta)
		anim_t[idx] = maxf(0.0, anim_t[idx] - delta)
		if just(idx, "a") and shot_cd[idx] <= 0.0:
			shot_cd[idx] = SHOT_CD
			_fire(idx, p)
		if anim_t[idx] <= 0.0 and avatars.has(idx):
			var av: MinigameAvatar = avatars[idx]
			if av.model.current != "idle":
				av.model.play("idle")
			# personagem acompanha a mira com o corpo
			av.model.rotation.y = lerp_angle(av.model.rotation.y, atan2(-(p.x - av.global_position.x), 14.0), 6.0 * delta)
	var keep: Array = []
	for b in balloons:
		if b["alive"]:
			keep.append(b)
	balloons = keep


func _fire(idx: int, p: Vector2) -> void:
	var r: Node3D = reticles[idx]
	Fx.squash(r, 0.35, 0.2)
	var best: Dictionary = {}
	var bd := 1e9
	for b in balloons:
		if not b["alive"]:
			continue
		var node: Node3D = b["node"]
		var d := Vector2(node.position.x, node.position.y).distance_to(p)
		if d < float(b["r"]) * 1.12 and d < bd:
			bd = d
			best = b
	if best.is_empty():
		Audio.sfx("swoosh", 1.4, -8.0)
		return
	best["alive"] = false
	var node2: Node3D = best["node"]
	var v := int(best["value"])
	scores[idx] += v
	Audio.sfx("pop", Rng.range_f(0.9, 1.15))
	if v == 5:
		Audio.sfx("coin_gain")
		Fx.spawn(arena, "coin_burst", node2.position)
	Fx.spawn(arena, "confetti", node2.position, 0.22)
	Fx.spawn(arena, "sparkle", node2.position)
	node2.queue_free()
	if avatars.has(idx):
		var av: MinigameAvatar = avatars[idx]
		av.model.play("celebrate" if v >= 3 else "jump", 0.08)
		anim_t[idx] = 0.6


# ------------------------------------------------------------ IA
func _ai_think(i: int, delta: float) -> void:
	var p: Vector2 = ret_pos[i]
	var goal: Variant = ai_goal[i]
	var goal_ok := goal is Dictionary and bool((goal as Dictionary).get("alive", false)) and ((goal as Dictionary)["node"] as Node3D).position.y < Y_MAX - 0.3
	if ai_tick(i, delta) and not goal_ok:
		var best: Dictionary = {}
		var bv := -1.0
		for b in balloons:
			if not b["alive"]:
				continue
			var node: Node3D = b["node"]
			var bp := Vector2(node.position.x, node.position.y)
			var travel := bp.distance_to(p) / RET_SPEED + 0.25
			var future_y := bp.y + float(b["speed"]) * travel
			if future_y < Y_MIN + 0.3 or future_y > Y_MAX - 0.5:
				continue
			# outra mira ja esta bem mais perto?
			var contested := false
			for j in participants:
				if int(j) != i and (ret_pos[int(j)] as Vector2).distance_to(bp) < bp.distance_to(p) * 0.5:
					contested = true
			var val := float(b["value"]) / (travel + 0.6) * (0.35 if contested else 1.0)
			if not Rng.chance(ai_accuracy(i)):
				val *= Rng.range_f(0.3, 1.5)
			if val > bv:
				bv = val
				best = b
		ai_goal[i] = best if not best.is_empty() else null
		# raio em que a IA decide atirar: quanto pior a mira, mais cedo (e mais erros)
		var acc := ai_accuracy(i)
		ai_fire_r[i] = Rng.range_f(0.25, 0.25 + (1.0 - acc) * 3.0)
		goal = ai_goal[i]
		goal_ok = goal is Dictionary
	if not goal_ok:
		ai_input[i] = {"axis": Vector2.ZERO, "a": false}
		return
	var g: Dictionary = goal
	var node2: Node3D = g["node"]
	var target := Vector2(node2.position.x, node2.position.y + float(g["speed"]) * 0.12)
	var to := target - p
	var ax := Vector2(to.x, -to.y) * 0.9
	if ax.length() > 1.0:
		ax = ax.normalized()
	var fire: bool = to.length() < float(g["r"]) * float(ai_fire_r[i]) + 0.05 and shot_cd[i] <= 0.0 and not bool(_prev_ai[i].get("a", false))
	ai_input[i] = {"axis": ax, "a": fire}


func _compute_placements() -> Array:
	return places_from_scores()


func score_text(i: int) -> String:
	return Loc.t("%d pts") % int(scores[i])
