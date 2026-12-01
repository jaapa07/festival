extends MinigameBase
## m26 Pula-Corda Gigante (4 livres): dois robos-tambor giram uma corda enorme sobre o tapete.
## A corda acelera com o tempo e, de vez em quando, os robos dao um "tranco" (olhos vermelhos e apito
## avisam 1 s antes) que acelera uma volta inteira. Quem for atingido cai do tapete e esta fora.
## Ultimo em pe vence; quem cai na mesma passada empata. Se o tempo acabar, os sobreviventes empatam em 1o.

const H := 3.15               # altura do eixo da corda
const ROPE_R := 3.05          # raio no meio
const ROPE_K := 0.02686         # r(x) = ROPE_R - ROPE_K * x^2
const X_HALF := 3.4
const Z_HALF := 0.45
const W0 := 3.0               # rad/s inicial
const W_MAX := 8.6
const W_RAMP := 0.125
const BOOST_W := 1.6
const BODY_R := 0.34
const BENCH_Z := 3.4
const ROBOT_X := 10.35

var theta := 0.0
var omega := W0
var elapsed := 0.0
var passes := 0
var boost_state := 0          # 0 nada, 1 aviso, 2 tranco
var boost_t := 0.0
var next_boost := 9.0
var rope: Node3D
var robots: Array = []        # {node, crank, head, sign}
var eye_lights: Array = []
var elim_time: Array = [INF, INF, INF, INF]
var revive_t: Array = [0.0, 0.0, 0.0, 0.0]
var jumps: Array = [0, 0, 0, 0]
var was_air: Array = [false, false, false, false]
var ai_plan: Array = [0.3, 0.3, 0.3, 0.3]
var ai_pass: Array = [-1, -1, -1, -1]
var ai_slot: Array = [0.0, 0.0, 0.0, 0.0]


func _init() -> void:
	time_limit = 50.0
	camera_pos = Vector3(0, 7.4, 17.0)
	camera_look = Vector3(0, 1.9, 0)


func _setup_scene() -> void:
	var we := make_environment(Color("#4F8FE8"), Color("#FFE0C8"), Color("#B87A4B"), 1.05, 0.5)
	we.environment.tonemap_exposure = 0.95
	load_prop("res://assets/minigames/m26/m26.glb")
	cam.position = camera_pos
	cam.look_at(camera_look)
	for k in 2:
		var spot := SpotLight3D.new()
		spot.light_color = Color("#FFF2B3")
		spot.light_energy = 2.0
		spot.spot_range = 22.0
		spot.spot_angle = 24.0
		spot.position = Vector3(-13.5 if k == 0 else 13.5, 8.2, -8.0)
		arena.add_child(spot)
		spot.look_at(Vector3(0, 0, 0))
	var floor := StaticBody3D.new()
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = Vector3(24, 0.4, 24)
	cs.shape = bs
	cs.position.y = -0.2
	floor.add_child(cs)
	arena.add_child(floor)
	# robos e corda
	robots.clear()
	eye_lights.clear()
	for k in 2:
		var sgn := -1.0 if k == 0 else 1.0
		var r := load_prop("res://assets/minigames/m26/m26_robot_%s.glb" % ("a" if k == 0 else "b"), null, Vector3(sgn * ROBOT_X, 0.3, 0))
		r.rotation.y = -sgn * PI / 2.0
		var head := r.find_child("dyn_head", true, false) as Node3D
		var eye := OmniLight3D.new()
		eye.light_color = Color("#7DF9FF")
		eye.light_energy = 0.6
		eye.omni_range = 3.5
		eye.position = Vector3(0, 0.6, 1.3)
		if head:
			head.add_child(eye)
		eye_lights.append(eye)
		robots.append({"node": r, "crank": r.find_child("dyn_crank", true, false), "head": head, "sign": sgn})
	rope = load_prop("res://assets/minigames/m26/m26_rope.glb", null, Vector3(0, H, 0))
	# estado
	theta = 0.0
	omega = W0
	elapsed = 0.0
	passes = 0
	boost_state = 0
	boost_t = 0.0
	next_boost = 9.0
	elim_time = [INF, INF, INF, INF]
	revive_t = [0.0, 0.0, 0.0, 0.0]
	jumps = [0, 0, 0, 0]
	was_air = [false, false, false, false]
	ai_pass = [-1, -1, -1, -1]
	_apply_rope()
	var xs := [-2.7, -0.9, 0.9, 2.7]
	for i in participants:
		var idx := int(i)
		var av := spawn_avatar(idx, Vector3(xs[idx], 0.2, 0.0), Vector3(0, 0, 1))
		av.speed = 3.2
		av.scale = Vector3.ONE * 1.25
		av.jump_velocity = 8.5
		scores[idx] = 0.0
		ai_slot[idx] = xs[idx]


func _rope_r(x: float) -> float:
	return ROPE_R - ROPE_K * x * x


func _apply_rope() -> void:
	rope.rotation.x = theta
	for rb in robots:
		var cr: Node3D = rb["crank"]
		if cr:
			cr.rotation.z = theta if float(rb["sign"]) < 0.0 else -theta


## Distancia (no plano YZ) entre o ponto da corda no angulo th e o corpo do jogador.
func _rope_dist(av: MinigameAvatar, th: float) -> float:
	var p := av.global_position
	var r := _rope_r(p.x)
	var ry := H + r * cos(th)
	var rz := r * sin(th)
	var y0 := p.y + 0.12
	var y1 := p.y + 1.25
	var cy := clampf(ry, y0, y1)
	return Vector2(rz - p.z, ry - cy).length()


func _on_play_start() -> void:
	theta = 0.0
	omega = W0


func _play_process(delta: float) -> void:
	elapsed += delta
	# velocidade e trancos anunciados
	var base_w := minf(W_MAX, W0 + elapsed * W_RAMP)
	match boost_state:
		0:
			if elapsed >= next_boost:
				boost_state = 1
				boost_t = 1.0
				Audio.sfx("robot", 1.2)
				Audio.sfx("whistle", 1.4, -6.0)
		1:
			boost_t -= delta
			if boost_t <= 0.0:
				boost_state = 2
				boost_t = TAU / (base_w + BOOST_W)
				Audio.sfx("engine", 1.3, -3.0)
		2:
			boost_t -= delta
			if boost_t <= 0.0:
				boost_state = 0
				next_boost = elapsed + Rng.range_f(6.5, 9.5)
	var want_w := base_w + (BOOST_W if boost_state == 2 else 0.0)
	omega = move_toward(omega, want_w, 3.0 * delta)
	var prev := theta
	theta += omega * delta
	_apply_rope()
	_animate_robots(delta)
	# passou pelo chao?
	var crossed: bool = floor((prev - PI) / TAU) != floor((theta - PI) / TAU)
	if crossed:
		passes += 1
		Audio.sfx("swoosh", clampf(0.7 + omega * 0.06, 0.7, 1.3), -4.0)
		Fx.spawn(arena, "dust_step", Vector3(Rng.range_f(-3, 3), 0.1, 0.0), 1.2)
	# jogadores
	var hit_now: Array = []
	for i in participants:
		var idx := int(i)
		var av: MinigameAvatar = avatars[idx]
		if eliminated[idx]:
			if phase == Phase.PRACTICE:
				revive_t[idx] -= delta
				if revive_t[idx] <= 0.0:
					_revive(idx)
			continue
		if just(idx, "a"):
			if av.try_jump():
				jumps[idx] += 1
		av.drive(move_dir(idx), delta)
		var p := av.global_position
		p.x = clampf(p.x, -X_HALF, X_HALF)
		p.z = clampf(p.z, -Z_HALF, Z_HALF)
		av.global_position = p
		var air := not av.is_on_floor()
		if was_air[idx] and not air:
			Fx.spawn(arena, "landing_puff", p + Vector3(0, 0.1, 0), 0.4)
		was_air[idx] = air
		# varredura continua entre prev e theta
		var steps := maxi(1, int(ceil((theta - prev) / 0.06)))
		for s in steps + 1:
			var th := prev + (theta - prev) * float(s) / float(steps)
			if _rope_dist(av, th) < BODY_R:
				hit_now.append(idx)
				break
		if crossed and not (idx in hit_now):
			scores[idx] += 1.0
	for idx in hit_now:
		_knock_out(int(idx))
	if phase == Phase.PLAY:
		var alive := 0
		for i in participants:
			if not eliminated[int(i)]:
				alive += 1
		if alive <= 1:
			end_game()


func _knock_out(idx: int) -> void:
	var av: MinigameAvatar = avatars[idx]
	eliminated[idx] = true
	elim_time[idx] = elapsed
	revive_t[idx] = 1.6
	av.frozen = true
	av.auto_anim = false
	av.collision_layer = 0
	av.collision_mask = 0
	av.velocity = Vector3.ZERO
	av.model.play("hit", 0.05)
	Audio.sfx("bonk", 0.9)
	Audio.sfx("rope", 1.0, -2.0)
	Fx.spawn(arena, "sparkle", av.global_position + Vector3(0, 0.8, 0), 0.8)
	var from := av.global_position
	var to := Vector3(clampf(from.x * 1.4, -4.6, 4.6), 0.66, BENCH_Z)
	var tw := av.create_tween()
	tw.tween_method(_fly.bind(idx, from, to), 0.0, 1.0, 0.7)
	tw.tween_callback(_landed.bind(idx))
	av.model.play("fall", 0.1)


func _fly(t: float, idx: int, from: Vector3, to: Vector3) -> void:
	var av: MinigameAvatar = avatars.get(idx)
	if av and is_instance_valid(av) and eliminated[idx]:
		av.global_position = from.lerp(to, t) + Vector3(0, sin(t * PI) * 1.8, 0)


func _landed(idx: int) -> void:
	var av: MinigameAvatar = avatars.get(idx)
	if av and is_instance_valid(av) and eliminated[idx]:
		av.model.play("sad")
		Fx.spawn(arena, "landing_puff", av.global_position, 0.6)
		Audio.sfx("crash", 1.2, -6.0)


func _revive(idx: int) -> void:
	var av: MinigameAvatar = avatars[idx]
	eliminated[idx] = false
	elim_time[idx] = INF
	av.frozen = false
	av.auto_anim = true
	av.collision_layer = 2
	av.collision_mask = 1 | 2
	av.global_position = Vector3(ai_slot[idx], 0.3, 0.0)
	Fx.spawn(arena, "portal_swap", av.global_position + Vector3(0, 0.6, 0), 0.5)


func _animate_robots(delta: float) -> void:
	var warn := boost_state == 1
	for k in robots.size():
		var rb: Dictionary = robots[k]
		var n: Node3D = rb["node"]
		n.position.y = 0.3 + absf(sin(theta)) * 0.03
		var hd: Node3D = rb["head"]
		if hd:
			hd.rotation.z = sin(theta) * 0.08
			hd.rotation.x = lerpf(hd.rotation.x, -0.25 if warn else 0.0, 1.0 - exp(-8.0 * delta))
		var eye: OmniLight3D = eye_lights[k]
		if warn:
			eye.light_color = Color("#FF3A2A")
			eye.light_energy = 2.0 + 2.0 * absf(sin(elapsed * 25.0))
		elif boost_state == 2:
			eye.light_color = Color("#FF8A2B")
			eye.light_energy = 2.5
		else:
			eye.light_color = Color("#7DF9FF")
			eye.light_energy = 0.6


# ------------------------------------------------------------ IA
## Tempo ate a corda passar pelo chao (theta = PI mod TAU), a partir do que se ve agora.
func _time_to_bottom(w: float) -> float:
	var d := fposmod(PI - theta, TAU)
	return d / maxf(w, 0.1)


func _ai_think(i: int, delta: float) -> void:
	var av: MinigameAvatar = avatars[i]
	var lvl := ai_level(i)
	# movimento: fica no seu lugar no tapete (afasta de vizinhos)
	var go := Vector3(ai_slot[i] - av.global_position.x, 0, -av.global_position.z)
	var ax := dir_to_axis(go) * clampf(go.length(), 0.0, 1.0) if go.length() > 0.2 else Vector2.ZERO
	# pulo: um plano por passada, com erro conforme o nivel
	var w := omega
	var t := _time_to_bottom(w)
	if ai_pass[i] != passes:
		ai_pass[i] = passes
		var err: float = [0.15, 0.085, 0.045][lvl]
		var plan := 0.3 + Rng.range_f(-err, err)
		# distracoes ocasionais (mais comuns quando a corda esta rapida e no nivel facil)
		var slip: float = [0.045, 0.02, 0.008][lvl] * (1.0 + (w - W0) * 0.6)
		if boost_state != 0:
			slip *= [2.5, 1.6, 1.1][lvl]
		if Rng.chance(slip):
			plan = Rng.range_f(-0.06, 0.03) if Rng.chance(0.5) else Rng.range_f(0.66, 0.8)
		ai_plan[i] = plan
	var press := t <= float(ai_plan[i]) and t > 0.0 and av.is_on_floor()
	ai_input[i] = {"axis": ax, "a": press}


# ------------------------------------------------------------ resultado
func _compute_placements() -> Array:
	var out := [0, 0, 0, 0]
	for i in participants:
		var idx := int(i)
		var place := 1
		for j in participants:
			if float(elim_time[int(j)]) > float(elim_time[idx]) + 0.0001:
				place += 1
		out[idx] = place
	return out


func score_text(i: int) -> String:
	if eliminated[i]:
		return Loc.t("Caiu! (%d pulos)") % int(scores[i])
	return Loc.t("%d pulos") % int(scores[i])
