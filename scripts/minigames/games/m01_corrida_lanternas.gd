extends MinigameBase
## m01 Corrida das Lanternas (4 livres): corra ate a chegada desviando dos pendulos.
## Ser atingido empurra o jogador para tras e o atordoa por 0,6 s. Ordem de chegada define o resultado;
## quem nao chegar e classificado pela distancia percorrida.

const FINISH_Z := -38.0
const TRACK_HALF := 3.7

var pendulums: Array = []   # {node, amp, speed, phase, x, z, area_ball}
var stun: Array = [0.0, 0.0, 0.0, 0.0]


func _init() -> void:
	time_limit = 40.0
	camera_pos = Vector3(0, 7.5, 6.5)
	camera_look = Vector3(0, 0, -4)


func _setup_scene() -> void:
	var we := make_environment(Color("#1B1F4A"), Color("#5B4A8A"), Color("#1B1F4A"), 0.55, 0.45)
	we.environment.fog_enabled = true
	we.environment.fog_light_color = Color("#3A2E6A")
	we.environment.fog_density = 0.012
	var moon := DirectionalLight3D.new()
	moon.light_color = Color("#B9C8FF")
	moon.rotation_degrees = Vector3(-35, 160, 0)
	moon.light_energy = 0.4
	arena.add_child(moon)
	var level := load_prop("res://assets/minigames/m01/m01.glb")
	# chao da pista (colisao)
	var floor := StaticBody3D.new()
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = Vector3(8.2, 0.4, 42)
	cs.shape = bs
	cs.position = Vector3(0, -0.32, -19)
	floor.add_child(cs)
	for sx in [-1, 1]:
		var wall := CollisionShape3D.new()
		var ws := BoxShape3D.new()
		ws.size = Vector3(0.3, 2.0, 42)
		wall.shape = ws
		wall.position = Vector3(sx * 4.25, 0.8, -19)
		floor.add_child(wall)
	arena.add_child(floor)
	pendulums.clear()
	var k := 0
	for n in level.find_children("dyn_pendulum_*", "Node3D", true, false):
		var p := n as Node3D
		var lantern := OmniLight3D.new()
		lantern.light_color = Color.from_hsv(fmod(k * 0.21, 1.0), 0.5, 1.0)
		lantern.light_energy = 1.4
		lantern.omni_range = 4.0
		lantern.position = Vector3(0, -3.4, 0)
		p.add_child(lantern)
		pendulums.append({"node": p, "amp": deg_to_rad(52.0), "speed": 1.6 + (k % 3) * 0.35, "phase": k * 1.3})
		k += 1
	for i in participants:
		var x := -2.7 + int(i) * 1.8
		var av := spawn_avatar(int(i), Vector3(x, 0.1, 0.8), Vector3.FORWARD)
		av.speed = 6.2
	Fx.ambient(arena, "fireflies", Vector3(0, 0, -20))
	stun = [0.0, 0.0, 0.0, 0.0]


func _ball_pos(pd: Dictionary) -> Vector3:
	var n: Node3D = pd["node"]
	return n.global_transform * Vector3(0, -3.4, 0)


func _play_process(delta: float) -> void:
	var t := Time.get_ticks_msec() / 1000.0
	for pd in pendulums:
		var n: Node3D = pd["node"]
		n.rotation.z = sin(t * float(pd["speed"]) + float(pd["phase"])) * float(pd["amp"])
	var lead_z := 0.0
	for i in participants:
		var idx := int(i)
		var av: MinigameAvatar = avatars[idx]
		stun[idx] = maxf(0.0, stun[idx] - delta)
		var dir := move_dir(idx) if stun[idx] <= 0.0 and not (idx in finish_order) else Vector3.ZERO
		if just(idx, "a"):
			av.try_jump()
		av.drive(dir, delta)
		av.global_position.x = clampf(av.global_position.x, -TRACK_HALF, TRACK_HALF)
		# nao deixa sair por tras da largada; quem cair da pista volta para a largada
		if av.global_position.z > 1.6:
			av.global_position.z = 1.6
		if av.global_position.y < -4.0:
			av.global_position = Vector3(clampf(av.global_position.x, -TRACK_HALF, TRACK_HALF), 0.3, minf(0.8, -scores[idx] + 0.8))
			av.velocity = Vector3.ZERO
			stun[idx] = 0.6
		# colisao com lanternas
		for pd in pendulums:
			var bp := _ball_pos(pd)
			var d := av.global_position + Vector3(0, 0.6, 0) - bp
			if d.length() < 0.95 and stun[idx] <= 0.0:
				stun[idx] = 0.6
				var push := Vector3(signf(d.x) if absf(d.x) > 0.1 else (1.0 if randf() < 0.5 else -1.0), 0, 1.0).normalized() * 9.0
				av.push(push)
				av.model.play_once("hit", "run")
				Audio.sfx("bonk", randf_range(0.9, 1.1))
				Fx.spawn(arena, "sparkle", bp)
		scores[idx] = maxf(scores[idx], -av.global_position.z)
		if av.global_position.z <= FINISH_Z and not (idx in finish_order):
			finish_order.append(idx)
			av.model.play("celebrate")
			Audio.sfx("ding")
			Fx.spawn(arena, "confetti", av.global_position + Vector3(0, 1, 0), 0.6)
		lead_z = minf(lead_z, av.global_position.z)
	# camera acompanha o lider com suavidade
	var want := Vector3(0, 7.5, lead_z + 6.5)
	cam.global_position = cam.global_position.lerp(want, 1.0 - exp(-3.0 * delta))
	cam.look_at(cam.global_position + Vector3(0, -7.5, -10.5))
	if finish_order.size() >= participants.size():
		end_game()


func _ai_think(i: int, delta: float) -> void:
	if not ai_tick(i, delta):
		return
	var av: MinigameAvatar = avatars[i]
	var target_x := av.global_position.x
	# procura a lanterna mais proxima a frente e desvia
	var danger := false
	for pd in pendulums:
		var bp := _ball_pos(pd)
		var dz := av.global_position.z - bp.z
		if dz > 0.0 and dz < 3.2:
			var swing_x := bp.x
			if absf(swing_x - av.global_position.x) < 1.3:
				danger = true
				target_x = av.global_position.x + (2.2 if swing_x < av.global_position.x else -2.2)
	var accuracy := ai_accuracy(i)
	var go := Vector3(clampf(target_x - av.global_position.x, -1, 1) * 0.8, 0, -1.0)
	if danger and randf() < accuracy * 0.5:
		go.z = -0.15   # espera o pendulo passar
	if randf() > accuracy:
		go.x += randf_range(-0.8, 0.8)
	ai_input[i] = {"axis": dir_to_axis(go.normalized()), "a": false}


func _compute_placements() -> Array:
	return places_from_finish()


func score_text(i: int) -> String:
	if i in finish_order:
		return Loc.t("%s lugar!") % Loc.ordinal(finish_order.find(i) + 1)
	return Loc.t("%d m") % int(scores[i])
