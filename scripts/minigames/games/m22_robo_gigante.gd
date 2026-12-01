extends MinigameBase
## m22 Robo Gigante (1 contra 3).
## O solo pilota o robo. Direcionais escolhem o golpe (todos ANUNCIADOS antes de acertar):
##   ← / → Varredura: o rolo listrado aparece brilhando de um lado e atravessa o patio (pule!).
##   ↓ Pisao: o robo ergue o pe e a onda de choque se espalha pelo chao (pule!).
##   ↑ Laser: os olhos carregam e as faixas-alvo do piso piscam em vermelho (saia delas!). Alterna padrao A/B.
## O trio tem 2 vidas cada. Se alguem do trio estiver de pe ao fim de 30 s, o trio vence.

const ROBOT_POS := Vector3(0, 0, -9.5)
const ROBOT_SCALE := 0.85
const X_HALF := 7.6
const Z_MIN := -4.7
const Z_MAX := 5.7
const BAND_Z0 := -5.0
const BAND_D := 2.2
const ROLL_SPEED := 12.0
const ROLL_START := 9.8
const WAVE_SPEED := 10.0
const WAVE_ORIGIN := Vector3(0, 0, -5.4)
const COOLDOWN := 0.25
const HEARTS := 2

enum { IDLE, WINDUP, ACTIVE }
enum { NONE, SWEEP_L, SWEEP_R, STOMP, LASER }

const WINDUP_T := {SWEEP_L: 0.9, SWEEP_R: 0.9, STOMP: 0.9, LASER: 1.0}
const ACTIVE_T := {SWEEP_L: 1.75, SWEEP_R: 1.75, STOMP: 1.45, LASER: 0.7}

var pilot := 0
var trio: Array = []
var hearts: Array = [0, 0, 0, 0]
var invuln: Array = [0.0, 0.0, 0.0, 0.0]
var state := IDLE
var attack := NONE
var attack_id := 0
var st_t := 0.0
var cd := 0.0
var laser_pattern := 0
var used := 0
var robot: Node3D
var arm_l: Node3D
var arm_r: Node3D
var leg_r: Node3D
var head: Node3D
var gears: Array = []
var roller: Node3D
var roll_x := 0.0
var roll_dir := 1.0
var wave: MeshInstance3D
var wave_r := 0.0
var band_marks: Array = []      # MeshInstance3D por faixa
var band_mats: Array = []
var beams: Array = []
var eye_light: OmniLight3D
var warn_light: OmniLight3D
var _clock := 0.0
var ai_jump_at: Array = [-1.0, -1.0, -1.0, -1.0]
var ai_jump_id: Array = [-1, -1, -1, -1]
var ai_goal: Array = [Vector3.ZERO, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO]


func _init() -> void:
	time_limit = 30.0
	camera_pos = Vector3(0, 10.5, 15.0)
	camera_look = Vector3(0, 2.6, -3.0)


func _band_center(b: int) -> float:
	return BAND_Z0 + BAND_D * (b + 0.5)


func _band_of(z: float) -> int:
	return clampi(int(floor((z - BAND_Z0) / BAND_D)), 0, 4)


func _pattern_bands(p: int) -> Array:
	return [0, 2, 4] if p == 0 else [1, 3]


func _setup_scene() -> void:
	var we := make_environment(Color("#4FA8FF"), Color("#D8F2FF"), Color("#8FD06A"), 1.25, 0.6)
	we.environment.fog_enabled = true
	we.environment.fog_light_color = Color("#D8F2FF")
	we.environment.fog_density = 0.003
	var level := load_prop("res://assets/minigames/m22/m22.glb")
	gears.clear()
	for n in level.find_children("dyn_gear_*", "Node3D", true, false):
		gears.append(n)
	var sb := StaticBody3D.new()
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = Vector3(17.6, 1.0, 12.4)
	cs.shape = bs
	cs.position = Vector3(0, -0.45, 0.5)
	sb.add_child(cs)
	arena.add_child(sb)
	# robo
	robot = load_prop("res://assets/minigames/m22/m22_robot.glb", null, ROBOT_POS)
	robot.scale = Vector3.ONE * ROBOT_SCALE
	arm_l = robot.find_child("dyn_arm_L", true, false)
	arm_r = robot.find_child("dyn_arm_R", true, false)
	leg_r = robot.find_child("dyn_leg_R", true, false)
	head = robot.find_child("dyn_head", true, false)
	var glass: Node3D = robot.find_child("dyn_head_glass", true, false)
	if glass and head:
		glass.reparent(head, true)
	eye_light = OmniLight3D.new()
	eye_light.light_color = Color("#7DF9FF")
	eye_light.light_energy = 0.8
	eye_light.omni_range = 4.0
	eye_light.position = Vector3(0, 1.1, 1.4)
	head.add_child(eye_light)
	warn_light = OmniLight3D.new()
	warn_light.light_color = Color("#FF3A2A")
	warn_light.light_energy = 0.0
	warn_light.omni_range = 9.0
	warn_light.position = Vector3(0, 3.0, 0.5)
	arena.add_child(warn_light)
	# rolo
	roller = load_prop("res://assets/minigames/m22/m22_roller.glb", null, Vector3(ROLL_START + 3.0, 0.42, 0.5))
	roller.visible = false
	# onda de choque
	wave = MeshInstance3D.new()
	var wm := StandardMaterial3D.new()
	wm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	wm.albedo_color = Color("#FFB23F")
	wm.emission_enabled = true
	wm.emission = Color("#FF8A2B")
	wave.material_override = wm
	wave.visible = false
	arena.add_child(wave)
	# marcas das faixas (laser)
	band_marks.clear()
	band_mats.clear()
	for b in 5:
		var mi := MeshInstance3D.new()
		var bm := BoxMesh.new()
		bm.size = Vector3(16.0, 0.04, BAND_D - 0.12)
		mi.mesh = bm
		var m := StandardMaterial3D.new()
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.albedo_color = Color(1, 0.1, 0.1, 0.0)
		mi.material_override = m
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.position = Vector3(0, 0.1, _band_center(b))
		arena.add_child(mi)
		band_marks.append(mi)
		band_mats.append(m)
	beams.clear()
	# jogadores
	pilot = solo_index()
	trio.clear()
	for i in participants:
		if int(i) != pilot:
			trio.append(int(i))
	var spots := [Vector3(-4, 0.2, 2.5), Vector3(0, 0.2, 3.5), Vector3(4, 0.2, 2.5)]
	hearts = [0, 0, 0, 0]
	invuln = [0.0, 0.0, 0.0, 0.0]
	for k in trio.size():
		var idx: int = trio[k]
		var av := spawn_avatar(idx, spots[k % 3], Vector3.FORWARD)
		av.speed = 6.2
		hearts[idx] = HEARTS
		scores[idx] = float(HEARTS)
	var p := spawn_avatar(pilot, Vector3(0, 20, 0))
	p.frozen = true
	p.set_marker_visible(false)
	p.reparent(head, false)
	p.position = Vector3(0, 2.0, -0.15)
	p.rotation = Vector3.ZERO
	p.scale = Vector3.ONE
	p.face(Vector3.BACK)
	state = IDLE
	attack = NONE
	attack_id = 0
	st_t = 0.0
	cd = 0.6
	laser_pattern = 0
	used = 0
	_clock = 0.0
	ai_jump_at = [-1.0, -1.0, -1.0, -1.0]
	ai_jump_id = [-1, -1, -1, -1]
	for k in 4:
		ai_goal[k] = Vector3(Rng.range_f(-5, 5), 0, Rng.range_f(-3, 4))


# ------------------------------------------------------------------ golpes
func _start(kind: int) -> void:
	attack = kind
	attack_id += 1
	used += 1
	state = WINDUP
	st_t = 0.0
	match kind:
		SWEEP_L, SWEEP_R:
			roll_dir = 1.0 if kind == SWEEP_L else -1.0
			roll_x = -ROLL_START * roll_dir
			roller.position = Vector3(roll_x, 0.42, 0.5)
			roller.visible = true
			Audio.sfx("gear", 0.8)
			Audio.sfx("robot", 1.0)
		STOMP:
			Audio.sfx("robot", 0.8)
		LASER:
			Audio.sfx("magic", 0.7)
			for b in _pattern_bands(laser_pattern):
				band_marks[b].visible = true


func _play_process(delta: float) -> void:
	_clock += delta
	for g in gears:
		(g as Node3D).rotation.z += delta * 0.8
	# --- piloto escolhe o golpe
	cd = maxf(0.0, cd - delta)
	if state == IDLE and cd <= 0.0:
		if just(pilot, "left"):
			_start(SWEEP_L)
		elif just(pilot, "right"):
			_start(SWEEP_R)
		elif just(pilot, "down"):
			_start(STOMP)
		elif just(pilot, "up"):
			_start(LASER)
	_update_attack(delta)
	_animate_robot(delta)
	# --- trio
	var alive := 0
	for idx in trio:
		var av: MinigameAvatar = avatars[idx]
		invuln[idx] = maxf(0.0, invuln[idx] - delta)
		if eliminated[idx]:
			av.drive(Vector3.ZERO, delta)
			continue
		alive += 1
		if just(idx, "a"):
			av.try_jump()
		av.drive(move_dir(idx), delta)
		var p := av.global_position
		p.x = clampf(p.x, -X_HALF, X_HALF)
		p.z = clampf(p.z, Z_MIN, Z_MAX)
		av.global_position = p
		av.model.visible = invuln[idx] <= 0.0 or fmod(_clock, 0.16) < 0.09
	if alive == 0 and trio.size() > 0:
		end_game()


func _update_attack(delta: float) -> void:
	if state == IDLE:
		warn_light.light_energy = 0.0
		return
	st_t += delta
	var blink := 0.5 + 0.5 * sin(st_t * 30.0)
	if state == WINDUP:
		warn_light.light_energy = 1.5 * blink
		match attack:
			SWEEP_L, SWEEP_R:
				roller.rotation.z -= delta * 14.0 * roll_dir
				roller.position.y = 0.42 + 0.08 * blink
			LASER:
				for b in _pattern_bands(laser_pattern):
					(band_mats[b] as StandardMaterial3D).albedo_color = Color(1, 0.12, 0.1, 0.2 + 0.4 * blink)
				eye_light.light_energy = 0.8 + 6.0 * (st_t / float(WINDUP_T[attack]))
			STOMP:
				wave.visible = true
				wave_r = 1.2
				_set_wave(wave_r, 0.2 + 0.5 * blink)
		if st_t >= float(WINDUP_T[attack]):
			state = ACTIVE
			st_t = 0.0
			_on_active()
		return
	# ACTIVE
	warn_light.light_energy = 0.0
	match attack:
		SWEEP_L, SWEEP_R:
			roll_x += ROLL_SPEED * roll_dir * delta
			roller.position = Vector3(roll_x, 0.42, 0.5)
			roller.rotation.z -= ROLL_SPEED / 0.42 * delta * roll_dir
			for idx in trio:
				var p: Vector3 = avatars[idx].global_position
				if absf(p.x - roll_x) < 0.75 and p.y < 0.8:
					_hit(idx, Vector3(roll_dir * 9.0, 0, 0))
		STOMP:
			wave_r += WAVE_SPEED * delta
			_set_wave(wave_r, 1.0)
			for idx in trio:
				var p2: Vector3 = avatars[idx].global_position
				var d := Vector2(p2.x - WAVE_ORIGIN.x, p2.z - WAVE_ORIGIN.z).length()
				if absf(d - wave_r) < 0.5 and p2.y < 0.6:
					var away := Vector3(p2.x - WAVE_ORIGIN.x, 0, p2.z - WAVE_ORIGIN.z).normalized()
					_hit(idx, away * 8.0)
		LASER:
			for idx in trio:
				var p3: Vector3 = avatars[idx].global_position
				if _band_of(p3.z) in _pattern_bands(laser_pattern) and p3.y < 1.6:
					_hit(idx, Vector3(0, 0, 4.0))
	if st_t >= float(ACTIVE_T[attack]):
		_end_attack()


func _on_active() -> void:
	match attack:
		SWEEP_L, SWEEP_R:
			Audio.sfx("slide", 0.8)
			Audio.sfx("swoosh", 0.7)
			_shake(0.12)
		STOMP:
			Audio.sfx("stomp", 0.8)
			Audio.sfx("explosion", 0.7, -6.0)
			Fx.spawn(arena, "smoke", WAVE_ORIGIN + Vector3(0, 0.3, -1.5), 1.4)
			_shake(0.35)
			wave_r = 0.5
		LASER:
			Audio.sfx("laser", 0.9)
			for b in _pattern_bands(laser_pattern):
				(band_mats[b] as StandardMaterial3D).albedo_color = Color(1, 0.25, 0.2, 0.75)
				_make_beam(b)
				Fx.spawn(arena, "sparkle", Vector3(Rng.range_f(-5, 5), 0.3, _band_center(b)), 1.0)
			_shake(0.12)


func _end_attack() -> void:
	match attack:
		SWEEP_L, SWEEP_R:
			roller.visible = false
		STOMP:
			wave.visible = false
		LASER:
			for m in band_mats:
				(m as StandardMaterial3D).albedo_color = Color(1, 0.1, 0.1, 0.0)
			for bn in beams:
				(bn as Node3D).queue_free()
			beams.clear()
			eye_light.light_energy = 0.8
			laser_pattern = 1 - laser_pattern
	state = IDLE
	attack = NONE
	cd = COOLDOWN


func _set_wave(r: float, alpha: float) -> void:
	var tm := TorusMesh.new()
	tm.inner_radius = maxf(0.05, r - 0.28)
	tm.outer_radius = r + 0.28
	tm.rings = 48
	wave.mesh = tm
	wave.scale = Vector3(1, 0.9, 1)
	wave.position = WAVE_ORIGIN + Vector3(0, 0.25, 0)
	(wave.material_override as StandardMaterial3D).albedo_color = Color(1, 0.7, 0.25).lerp(Color(1, 0.3, 0.1), alpha)


func _make_beam(b: int) -> void:
	var from := head.global_transform * Vector3(0, 1.1, 1.0)
	var to := Vector3(0, 0.2, _band_center(b))
	var pivot := Node3D.new()
	arena.add_child(pivot)
	pivot.global_position = (from + to) / 2.0
	pivot.look_at(to, Vector3.UP)
	var mi := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = 0.18
	cm.bottom_radius = 0.18
	cm.height = from.distance_to(to)
	mi.mesh = cm
	mi.rotation.x = PI / 2
	mi.material_override = Toon.flat(Color("#FF3A3A"), 0.2)
	(mi.material_override as StandardMaterial3D).emission_enabled = true
	(mi.material_override as StandardMaterial3D).emission = Color("#FF3A3A")
	(mi.material_override as StandardMaterial3D).emission_energy_multiplier = 3.0
	pivot.add_child(mi)
	var wall := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = Vector3(16.0, 1.4, BAND_D - 0.3)
	wall.mesh = bm
	var wm := StandardMaterial3D.new()
	wm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	wm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	wm.albedo_color = Color(1, 0.2, 0.15, 0.45)
	wall.material_override = wm
	wall.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	wall.position = Vector3(0, 0.7, _band_center(b))
	arena.add_child(wall)
	beams.append(pivot)
	beams.append(wall)


func _hit(idx: int, push: Vector3) -> void:
	if invuln[idx] > 0.0 or eliminated[idx]:
		return
	var av: MinigameAvatar = avatars[idx]
	hearts[idx] -= 1
	scores[idx] = float(hearts[idx])
	scores[pilot] += 1.0
	invuln[idx] = 1.2
	av.push(push)
	Audio.sfx("bonk")
	Fx.spawn(arena, "sparkle", av.global_position + Vector3(0, 0.8, 0))
	if hearts[idx] <= 0:
		eliminated[idx] = true
		av.frozen = true
		av.auto_anim = false
		av.model.play("defeat")
		av.model.visible = true
		Audio.sfx("crash", 1.1)
		Fx.spawn(arena, "smoke", av.global_position + Vector3(0, 0.4, 0), 0.7)
		var p: MinigameAvatar = avatars.get(pilot)
		if p:
			p.model.play_once("celebrate", "idle")
	else:
		av.model.play_once("hit", "idle")


func _animate_robot(delta: float) -> void:
	var k := 1.0 - exp(-10.0 * delta)
	var al := Vector3.ZERO
	var ar := Vector3.ZERO
	var lr := Vector3.ZERO
	var hd := Vector3.ZERO
	var bob := sin(_clock * 2.0) * 0.06
	match attack:
		SWEEP_L, SWEEP_R:
			var arm_rot := Vector3(0, 0, -1.3) if attack == SWEEP_L else Vector3(0, 0, 1.3)
			if state == ACTIVE:
				arm_rot = Vector3(-1.1, 0, -0.5 if attack == SWEEP_L else 0.5)
			if attack == SWEEP_L:
				al = arm_rot
			else:
				ar = arm_rot
		STOMP:
			if state == WINDUP:
				lr = Vector3(-0.7, 0, 0)
				bob += 0.25
				al = Vector3(0, 0, -0.5)
				ar = Vector3(0, 0, 0.5)
		LASER:
			hd = Vector3(0.28, 0, 0)
			if state == WINDUP:
				hd.z = sin(_clock * 40.0) * 0.03
	if attack == NONE and trio.size() > 0:
		# olha para o jogador do trio mais proximo (ou do meio)
		var sx := 0.0
		var n := 0
		for idx in trio:
			if not eliminated[idx]:
				sx += avatars[idx].global_position.x
				n += 1
		if n > 0:
			hd.y = clampf(-(sx / n) * 0.04, -0.4, 0.4) * -1.0
		al = Vector3(sin(_clock * 1.6) * 0.08, 0, -0.08)
		ar = Vector3(-sin(_clock * 1.6) * 0.08, 0, 0.08)
	if arm_l:
		arm_l.rotation = arm_l.rotation.lerp(al, k)
	if arm_r:
		arm_r.rotation = arm_r.rotation.lerp(ar, k)
	if leg_r:
		leg_r.rotation = leg_r.rotation.lerp(lr, k if state != ACTIVE else 1.0 - exp(-30.0 * delta))
	if head:
		head.rotation = head.rotation.lerp(hd, k)
	robot.position.y = lerpf(robot.position.y, ROBOT_POS.y + bob, k)
	# fumaca dos escapamentos de vez em quando
	if fmod(_clock, 1.6) < delta:
		Fx.spawn(arena, "smoke", ROBOT_POS + Vector3(randf_range(-0.7, 0.7), 7.0, -1.6), 0.4)


func _shake(amount: float) -> void:
	if Game.reduce_motion():
		return
	var base := camera_pos
	var tw := create_tween()
	for s in 4:
		tw.tween_property(cam, "global_position", base + Vector3(randf_range(-1, 1), randf_range(-1, 1), 0) * amount, 0.04)
	tw.tween_property(cam, "global_position", base, 0.05)


# ------------------------------------------------------------------ IA
func _ai_think(i: int, delta: float) -> void:
	if i == pilot:
		_ai_pilot(i, delta)
		return
	if eliminated[i]:
		return
	var av: MinigameAvatar = avatars[i]
	# pulo agendado com base no que ja estava visivel
	if bool(ai_input[i].get("a", false)):
		var d0: Dictionary = ai_input[i].duplicate()
		d0["a"] = false
		ai_input[i] = d0
	if ai_jump_at[i] > 0.0 and _clock >= ai_jump_at[i]:
		ai_jump_at[i] = -1.0
		var d1: Dictionary = ai_input[i].duplicate()
		d1["a"] = true
		ai_input[i] = d1
		return
	if not ai_tick(i, delta):
		return
	var acc := ai_accuracy(i)
	var p := av.global_position
	var go: Vector3 = ai_goal[i] - p
	go.y = 0
	if go.length() < 0.6 or Rng.chance(0.04):
		ai_goal[i] = Vector3(Rng.range_f(-6, 6), 0, Rng.range_f(-4, 5))
	var err := (1.0 - acc) * 0.35
	if state != IDLE and ai_jump_id[i] != attack_id:
		var eta := -1.0
		var rem := float(WINDUP_T[attack]) - st_t if state == WINDUP else 0.0
		match attack:
			SWEEP_L, SWEEP_R:
				var rx := roll_x
				var dist := (p.x - rx) * roll_dir
				if dist > 0.0:
					eta = rem + dist / ROLL_SPEED
			STOMP:
				var r0 := 0.5 if state == WINDUP else wave_r
				var dd := Vector2(p.x - WAVE_ORIGIN.x, p.z - WAVE_ORIGIN.z).length() - r0
				if dd > 0.0:
					eta = rem + dd / WAVE_SPEED
		if eta > 0.0 and eta < 1.6 and Rng.chance(0.55 + acc * 0.45):
			ai_jump_id[i] = attack_id
			ai_jump_at[i] = _clock + maxf(0.0, eta - 0.24 + randf_range(-err, err))
	if attack == LASER and state != IDLE:
		var bands := _pattern_bands(laser_pattern)
		if not (_band_of(p.z) in bands):
			# ja esta numa faixa segura: fica parado perto do centro dela
			go = Vector3(0, 0, _band_center(_band_of(p.z)) - p.z) * 0.5
			ai_goal[i] = Vector3(p.x, 0, _band_center(_band_of(p.z)))
		elif Rng.chance(acc):
			# vai para a faixa segura mais proxima
			var best := p.z
			var bd := INF
			for b in 5:
				if not (b in bands):
					var c := _band_center(b)
					if absf(c - p.z) < bd:
						bd = absf(c - p.z)
						best = c
			go = Vector3(0, 0, best - p.z)
			ai_goal[i] = Vector3(p.x, 0, best)
	if go.length() < 0.2:
		ai_input[i] = {"axis": Vector2.ZERO}
	else:
		ai_input[i] = {"axis": dir_to_axis(go) * clampf(go.length() / 1.4, 0.3, 1.0)}


func _ai_pilot(i: int, delta: float) -> void:
	if not ai_input[i].is_empty():
		ai_input[i] = {}
		return
	if state != IDLE or cd > 0.0 or not ai_tick(i, delta):
		return
	if Rng.chance(0.25 * (1.0 - ai_accuracy(i))):
		return
	var bands := _pattern_bands(laser_pattern)
	var in_laser := 0
	var alive := 0
	for idx in trio:
		if eliminated[idx]:
			continue
		alive += 1
		if _band_of(avatars[idx].global_position.z) in bands:
			in_laser += 1
	var need := 2 if ai_level(i) == 0 else 1
	if alive > 0 and in_laser >= mini(need, alive) and Rng.chance(0.4 + 0.5 * ai_accuracy(i)):
		ai_input[i] = {"up": true}
		return
	var pick: String = Rng.pick(["left", "right", "down"])
	ai_input[i] = {pick: true}


# ------------------------------------------------------------------ resultado
func _compute_placements() -> Array:
	for idx in trio:
		if not eliminated[idx]:
			return team_places(1)
	return team_places(0)


func score_text(i: int) -> String:
	if is_solo(i):
		return "Golpes %d · Acertos %d" % [used, int(scores[i])]
	if eliminated[i]:
		return "Nocauteado"
	return "Vidas: %d" % hearts[i]
