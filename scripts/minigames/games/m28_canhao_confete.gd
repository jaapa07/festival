extends MinigameBase
## m28 Canhao de Confete (1 contra 3).
## O solo opera o canhao no centro do carrossel: o analogico aponta a torre (giro com velocidade limitada).
##   A: RAJADA — a faixa de mira pisca vermelha por 0,5 s e o canhao varre a faixa.
##   B: LEQUE — um leque de 70 graus pisca por 1 s e depois explode em confete (recarga longa).
## O trio atravessa o piso giratorio do carrossel (que os carrega e tem postes no caminho), pega uma bandeira
## no suporte do norte e a entrega na tenda do sul. Atingido: fica tonto 1,5 s e a bandeira volta ao suporte.
## O trio vence ao entregar 3 bandeiras antes do fim do tempo; senao, o solo vence.

const R_HUB := 2.2
const R_IN := 2.4
const R_CAR := 7.2
const R_OUT := 9.5
const POLE_R := 4.8
const POLE_BODY := 0.5
const CAR_W := 0.42
const HOME := Vector3(0, 0, 8.45)
const STAND := Vector3(0, 0, -8.45)
const PAD_R := 1.25
const NEED := 3
const TURN := 2.8
const STRIP_HALF := 1.0
const STRIP_LEN := 9.9
const FAN_HALF := 0.61            # ~35 graus
const CHARGE := {"a": 0.5, "b": 1.0}
const COOLDOWN := {"a": 0.7, "b": 2.4}
const STUN_T := 1.5
const INVULN_T := 1.0

var gunner := 0
var trio: Array = []
var aim := 0.0
var shot := ""                    # "", "a", "b" carregando
var charge_t := 0.0
var cd_a := 0.0
var cd_b := 0.0
var car_ang := 0.0
var delivered := 0
var carrying: Array = [false, false, false, false]
var stun: Array = [0.0, 0.0, 0.0, 0.0]
var invuln: Array = [0.0, 0.0, 0.0, 0.0]
var anim_t: Array = [0.0, 0.0, 0.0, 0.0]
var hits := 0
var shots := 0
var turret: Node3D
var carousel: Node3D
var canopy: Node3D
var aim_pivot: Node3D
var strip_mat: StandardMaterial3D
var fan: MeshInstance3D
var fan_mat: StandardMaterial3D
var flag_scene: PackedScene
var stand_flags: Array = []       # Node3D no suporte
var carried_flags: Dictionary = {}  # idx -> Node3D
var rack_flags: Array = []
var _clock := 0.0
var ai_side: Array = [1.0, 1.0, 1.0, 1.0]
var ai_dodge: Array = [Vector3.ZERO, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO]
var ai_seen_shot: Array = [-1, -1, -1, -1]
var ai_aim_noise := 0.0


func _init() -> void:
	time_limit = 45.0
	camera_pos = Vector3(0, 17.0, 13.5)
	camera_look = Vector3(0, 0, 0.9)


func _setup_scene() -> void:
	var we := make_environment(Color("#5FB8FF"), Color("#E2F4FF"), Color("#8FD06A"), 1.15, 0.5)
	we.environment.tonemap_exposure = 0.95
	var level := load_prop("res://assets/minigames/m28/m28.glb")
	turret = level.find_child("dyn_turret", true, false) as Node3D
	carousel = level.find_child("dyn_carousel", true, false) as Node3D
	canopy = level.find_child("dyn_canopy", true, false) as Node3D
	flag_scene = load("res://assets/minigames/m28/m28_flag.glb")
	cam.position = camera_pos
	cam.look_at(camera_look)
	var floor := StaticBody3D.new()
	var cs := CollisionShape3D.new()
	var cyl := CylinderShape3D.new()
	cyl.radius = 10.5
	cyl.height = 0.4
	cs.shape = cyl
	cs.position.y = -0.2
	floor.add_child(cs)
	arena.add_child(floor)
	# mira: faixa (rajada) e leque
	aim_pivot = Node3D.new()
	aim_pivot.position = Vector3(0, 0.08, 0)
	arena.add_child(aim_pivot)
	var strip := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = Vector3(STRIP_HALF * 2.0, 0.03, STRIP_LEN - R_HUB)
	strip.mesh = bm
	strip_mat = _glow_mat(Color(1.0, 0.85, 0.2, 0.22))
	strip.material_override = strip_mat
	strip.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	strip.position = Vector3(0, 0, R_HUB + (STRIP_LEN - R_HUB) / 2.0)
	aim_pivot.add_child(strip)
	for k in 4:
		var chev := MeshInstance3D.new()
		var pm := PrismMesh.new()
		pm.size = Vector3(0.9, 0.5, 0.04)
		chev.mesh = pm
		chev.material_override = strip_mat
		chev.rotation = Vector3(-PI / 2, 0, 0)
		chev.position = Vector3(0, 0.03, R_HUB + 1.4 + k * 1.8)
		aim_pivot.add_child(chev)
	fan = MeshInstance3D.new()
	fan.mesh = _fan_mesh()
	fan_mat = _glow_mat(Color(1, 0.2, 0.2, 0.0))
	fan.material_override = fan_mat
	fan.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	fan.visible = false
	aim_pivot.add_child(fan)
	# bandeiras no suporte
	stand_flags.clear()
	for k in NEED:
		var f: Node3D = load_prop("res://assets/minigames/m28/m28_flag.glb", null, STAND + Vector3(-0.8 + k * 0.8, 0.3, -0.55))
		f.scale = Vector3.ONE * 1.2
		stand_flags.append(f)
	carried_flags.clear()
	rack_flags.clear()
	# jogadores
	gunner = solo_index()
	trio.clear()
	for i in participants:
		if int(i) != gunner:
			trio.append(int(i))
	var spots := [Vector3(-1.6, 0.2, 8.3), Vector3(0.0, 0.2, 9.0), Vector3(1.6, 0.2, 8.3)]
	for k in trio.size():
		var idx: int = trio[k]
		var av := spawn_avatar(idx, spots[k % 3], Vector3.FORWARD)
		av.speed = 6.0
		av.scale = Vector3.ONE * 1.2
		scores[idx] = 0.0
		ai_side[idx] = -1.0 if k == 0 else (1.0 if k == 2 else (1.0 if Rng.chance(0.5) else -1.0))
	var g := spawn_avatar(gunner, Vector3(0, 20, 0))
	g.frozen = true
	g.auto_anim = false
	g.set_marker_visible(false)
	if turret:
		g.reparent(turret, false)
		g.position = Vector3(0, 0.6, -0.8)
		g.rotation = Vector3.ZERO
		g.face(Vector3.BACK)
	g.model.play("sit_ride")
	scores[gunner] = 0.0
	# estado
	aim = 0.0
	shot = ""
	charge_t = 0.0
	cd_a = 0.8
	cd_b = 2.0
	car_ang = 0.0
	delivered = 0
	carrying = [false, false, false, false]
	stun = [0.0, 0.0, 0.0, 0.0]
	invuln = [0.0, 0.0, 0.0, 0.0]
	anim_t = [0.0, 0.0, 0.0, 0.0]
	hits = 0
	shots = 0
	_clock = 0.0
	ai_dodge = [Vector3.ZERO, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO]
	ai_seen_shot = [-1, -1, -1, -1]
	ai_aim_noise = 0.0
	_apply_aim()


func _glow_mat(c: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.albedo_color = c
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m


func _fan_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n := 16
	for k in n:
		var a0 := -FAN_HALF + 2.0 * FAN_HALF * k / n
		var a1 := -FAN_HALF + 2.0 * FAN_HALF * (k + 1) / n
		var i0 := Vector3(sin(a0), 0, cos(a0)) * R_HUB
		var i1 := Vector3(sin(a1), 0, cos(a1)) * R_HUB
		var o0 := Vector3(sin(a0), 0, cos(a0)) * STRIP_LEN
		var o1 := Vector3(sin(a1), 0, cos(a1)) * STRIP_LEN
		for v in [i0, o0, o1, i0, o1, i1]:
			st.add_vertex(v)
	return st.commit()


func _apply_aim() -> void:
	if turret:
		turret.rotation.y = aim
	aim_pivot.rotation.y = aim


func _aim_dir(a: float = aim) -> Vector3:
	return Vector3(sin(a), 0, cos(a))


func _pole_positions() -> Array:
	var out: Array = []
	for k in 6:
		var a := k * TAU / 6.0 + PI / 6.0
		out.append(Vector3(cos(a) * POLE_R, 0, sin(a) * POLE_R).rotated(Vector3.UP, car_ang))
	return out


# ------------------------------------------------------------ jogo
func _play_process(delta: float) -> void:
	_clock += delta
	car_ang += CAR_W * delta
	if carousel:
		carousel.rotation.y = car_ang
	if canopy:
		canopy.rotation.y = car_ang
	_update_cannon(delta)
	# trio
	var poles := _pole_positions()
	for idx in trio:
		var av: MinigameAvatar = avatars[idx]
		stun[idx] = maxf(0.0, stun[idx] - delta)
		invuln[idx] = maxf(0.0, invuln[idx] - delta)
		anim_t[idx] = maxf(0.0, anim_t[idx] - delta)
		var dir := move_dir(idx) if stun[idx] <= 0.0 else Vector3.ZERO
		av.auto_anim = anim_t[idx] <= 0.0 and stun[idx] <= 0.0
		av.drive(dir, delta, av.speed * (0.78 if carrying[idx] else 1.0))
		var p := av.global_position
		var flat := Vector2(p.x, p.z)
		var r := flat.length()
		# piso do carrossel carrega
		if r >= R_IN and r <= R_CAR:
			p = p.rotated(Vector3.UP, CAR_W * delta)
		# tambor central e postes bloqueiam
		flat = Vector2(p.x, p.z)
		if flat.length() < R_HUB + 0.4:
			flat = flat.normalized() * (R_HUB + 0.4) if flat.length() > 0.01 else Vector2(0, R_HUB + 0.4)
		if flat.length() > R_OUT:
			flat = flat.normalized() * R_OUT
		for pp in poles:
			var d := flat - Vector2(pp.x, pp.z)
			if d.length() < POLE_BODY + 0.3:
				flat = Vector2(pp.x, pp.z) + (d.normalized() if d.length() > 0.01 else Vector2(1, 0)) * (POLE_BODY + 0.3)
		p.x = flat.x
		p.z = flat.y
		av.global_position = p
		av.model.visible = invuln[idx] <= 0.0 or fmod(_clock, 0.16) < 0.1
		if carried_flags.has(idx):
			var fl: Node3D = carried_flags[idx]
			fl.global_position = p + Vector3(0, 0.9, 0) - Vector3(-sin(av.model.rotation.y), 0, -cos(av.model.rotation.y)) * 0.3
			fl.rotation.y = av.model.rotation.y + PI / 2.0
		_check_pads(idx)
	if delivered >= NEED and phase == Phase.PLAY:
		end_game()


func _check_pads(idx: int) -> void:
	if stun[idx] > 0.0:
		return
	var p: Vector3 = avatars[idx].global_position
	var av: MinigameAvatar = avatars[idx]
	if not carrying[idx] and Vector2(p.x - STAND.x, p.z - STAND.z).length() < PAD_R and stand_flags.size() > 0:
		carrying[idx] = true
		var f: Node3D = stand_flags.pop_back()
		carried_flags[idx] = f
		Audio.sfx("item_get", 1.1)
		Fx.spawn(arena, "sparkle", p + Vector3(0, 1.2, 0), 0.8)
		av.model.play("pick_up", 0.05)
		anim_t[idx] = 0.45
	elif carrying[idx] and Vector2(p.x - HOME.x, p.z - HOME.z).length() < PAD_R:
		carrying[idx] = false
		var f2: Node3D = carried_flags[idx]
		carried_flags.erase(idx)
		delivered += 1
		scores[idx] += 1.0
		var slot := HOME + Vector3(-1.0 + (delivered - 1) * 1.0, 1.75, 1.15)
		var tw := f2.create_tween()
		tw.tween_property(f2, "global_position", slot, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		f2.rotation.y = 0.0
		rack_flags.append(f2)
		Audio.sfx("fanfare_short" if delivered >= NEED else "correct")
		Fx.spawn(arena, "confetti", slot + Vector3(0, 0.6, 0), 0.7)
		av.model.play("cheer_jump", 0.05)
		anim_t[idx] = 0.6
		if delivered < NEED:
			hud.big_text("%d / %d" % [delivered, NEED], Color("#2DBE6C"), 0.6)


# ------------------------------------------------------------ canhao
func _update_cannon(delta: float) -> void:
	cd_a = maxf(0.0, cd_a - delta)
	cd_b = maxf(0.0, cd_b - delta)
	var g: MinigameAvatar = avatars.get(gunner)
	if shot == "":
		var want := move_dir(gunner)
		if want.length() > 0.2:
			var target := atan2(want.x, want.z)
			var diff := wrapf(target - aim, -PI, PI)
			aim += clampf(diff, -TURN * delta, TURN * delta)
			if absf(diff) > 0.05 and fmod(_clock, 0.25) < delta:
				Audio.sfx("gear", 1.4, -14.0)
		_apply_aim()
		if just(gunner, "a") and cd_a <= 0.0:
			_begin("a")
		elif just(gunner, "b") and cd_b <= 0.0:
			_begin("b")
		strip_mat.albedo_color = Color(1.0, 0.85, 0.2, 0.32 if cd_a <= 0.0 else 0.14)
		return
	charge_t -= delta
	var blink := 0.5 + 0.5 * sin(_clock * 32.0)
	if shot == "a":
		strip_mat.albedo_color = Color(1.0, 0.2, 0.15, 0.3 + 0.45 * blink)
	else:
		fan_mat.albedo_color = Color(1.0, 0.25, 0.2, 0.2 + 0.4 * blink)
		strip_mat.albedo_color = Color(1.0, 0.85, 0.2, 0.0)
	if turret:
		turret.position.y = 1.25 + 0.04 * blink
	if charge_t <= 0.0:
		_fire()
		if g:
			g.model.play_once("throw", "sit_ride")


func _begin(kind: String) -> void:
	shot = kind
	shots += 1
	charge_t = float(CHARGE[kind])
	Audio.sfx("drumroll" if kind == "b" else "tick", 1.2, -2.0)
	Audio.sfx("magic", 0.8 if kind == "b" else 1.2, -6.0)
	if kind == "b":
		fan.visible = true


func _in_zone(kind: String, p: Vector3) -> bool:
	var flat := Vector3(p.x, 0, p.z)
	var r := flat.length()
	if r < R_HUB - 0.2 or r > STRIP_LEN + 0.3:
		return false
	var d := _aim_dir()
	if kind == "a":
		var along := flat.dot(d)
		var lateral := absf(flat.dot(Vector3(d.z, 0, -d.x)))
		return along > 0.0 and lateral < STRIP_HALF + 0.3
	var ang := absf(wrapf(atan2(p.x, p.z) - aim, -PI, PI))
	return ang < FAN_HALF + 0.05


func _fire() -> void:
	var kind := shot
	shot = ""
	fan.visible = false
	if turret:
		turret.position.y = 1.25
	var d := _aim_dir()
	Audio.sfx("explosion", 1.3 if kind == "a" else 0.9, -2.0)
	Audio.sfx("pop", 1.0)
	_shake(0.1 if kind == "a" else 0.2)
	if kind == "a":
		cd_a = COOLDOWN["a"]
		for k in 3:
			Fx.spawn(arena, "confetti", d * (R_HUB + 1.5 + k * 2.6) + Vector3(0, 0.4, 0), 0.32)
		_ball(d)
	else:
		cd_b = COOLDOWN["b"]
		cd_a = maxf(cd_a, 0.5)
		for k in 5:
			var a := aim - FAN_HALF + 2.0 * FAN_HALF * k / 4.0
			Fx.spawn(arena, "confetti", _aim_dir(a) * Rng.range_f(4.0, 7.5) + Vector3(0, 0.4, 0), 0.38)
	var any := false
	for idx in trio:
		if invuln[idx] > 0.0 or stun[idx] > 0.0:
			continue
		if _in_zone(kind, avatars[idx].global_position):
			_hit(idx)
			any = true
	var g: MinigameAvatar = avatars.get(gunner)
	if not any and g and Rng.chance(0.3):
		Audio.sfx("buzzer", 1.3, -12.0)


func _ball(d: Vector3) -> void:
	var b := MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = 0.32
	sm.height = 0.64
	b.mesh = sm
	b.material_override = Toon.flat(Color("#FF8AD8"), 0.4, 0.6)
	arena.add_child(b)
	var from := Vector3(0, 2.05, 0) + d * 1.9
	b.global_position = from
	var tw := b.create_tween()
	tw.tween_property(b, "global_position", d * STRIP_LEN + Vector3(0, 0.5, 0), 0.22)
	tw.tween_callback(b.queue_free)


func _hit(idx: int) -> void:
	var av: MinigameAvatar = avatars[idx]
	stun[idx] = STUN_T
	invuln[idx] = STUN_T + INVULN_T
	hits += 1
	scores[gunner] += 1.0
	var out := Vector3(av.global_position.x, 0, av.global_position.z).normalized()
	av.push(out * 7.0)
	av.auto_anim = false
	av.model.play("hit", 0.05)
	anim_t[idx] = STUN_T
	Audio.sfx("bonk", Rng.range_f(0.9, 1.1))
	Fx.spawn(arena, "sparkle", av.global_position + Vector3(0, 1.0, 0), 0.8)
	impact(av.global_position + Vector3(0, 1.0, 0), 0.7)
	if carrying[idx]:
		carrying[idx] = false
		var f: Node3D = carried_flags[idx]
		carried_flags.erase(idx)
		Audio.sfx("whoosh", 1.0, -3.0)
		var k := stand_flags.size()
		var tw := f.create_tween()
		tw.tween_property(f, "global_position", STAND + Vector3(-0.8 + k * 0.8, 0.3, -0.55), 0.6).set_trans(Tween.TRANS_SINE)
		f.rotation.y = 0.0
		stand_flags.append(f)
	var g: MinigameAvatar = avatars.get(gunner)
	if g and Rng.chance(0.35):
		g.model.play_once("taunt", "sit_ride")


func _shake(amount: float) -> void:
	if Game.reduce_motion():
		return
	var base := camera_pos
	var tw := create_tween()
	for s in 3:
		tw.tween_property(cam, "global_position", base + Vector3(randf_range(-1, 1), randf_range(-1, 1), 0) * amount, 0.04)
	tw.tween_property(cam, "global_position", base, 0.05)


# ------------------------------------------------------------ IA
func _ai_think(i: int, delta: float) -> void:
	if i == gunner:
		_ai_gunner(i, delta)
	else:
		_ai_runner(i, delta)


func _ai_gunner(i: int, delta: float) -> void:
	var lvl := ai_level(i)
	var acc := ai_accuracy(i)
	if shot != "":
		ai_input[i] = {}
		return
	var prev_axis: Vector2 = ai_input[i].get("axis", Vector2.ZERO)
	if not ai_tick(i, delta):
		ai_input[i] = {"axis": prev_axis}
		return
	# alvo: quem leva bandeira; senao quem esta mais perto do suporte
	var best := -1
	var best_v := -INF
	for idx in trio:
		if stun[idx] > 0.0 or invuln[idx] > 0.0:
			continue
		var p: Vector3 = avatars[idx].global_position
		var v := (3.0 if carrying[idx] else 0.0) - Vector2(p.x - STAND.x, p.z - STAND.z).length() * 0.15
		v -= absf(wrapf(atan2(p.x, p.z) - aim, -PI, PI)) * 0.8
		if v > best_v:
			best_v = v
			best = idx
	if best < 0:
		ai_input[i] = {"axis": Vector2.ZERO}
		return
	var av: MinigameAvatar = avatars[best]
	var lead: float = [0.3, 0.65, 0.8][lvl]
	var pred := av.global_position + Vector3(av.velocity.x, 0, av.velocity.z) * (float(CHARGE["a"]) + 0.05) * lead
	var r := Vector2(pred.x, pred.z).length()
	if r >= R_IN and r <= R_CAR:
		pred = pred.rotated(Vector3.UP, CAR_W * float(CHARGE["a"]) * lead)
	if Rng.chance(0.3):
		ai_aim_noise = Rng.range_f(-1.0, 1.0) * (1.0 - acc) * 0.6
	var want := atan2(pred.x, pred.z) + ai_aim_noise
	var diff := wrapf(want - aim, -PI, PI)
	var ax := dir_to_axis(_aim_dir(want))
	# leque se 2+ estao dentro da area
	var in_fan := 0
	for idx in trio:
		if stun[idx] <= 0.0 and invuln[idx] <= 0.0 and _in_zone("b", avatars[idx].global_position):
			in_fan += 1
	if lvl > 0 and cd_b <= 0.0 and in_fan >= 2 and Rng.chance(0.5 + 0.4 * acc):
		ai_input[i] = {"axis": Vector2.ZERO, "b": true}
		return
	var lateral := absf(sin(diff)) * r
	if cd_a <= 0.0 and lateral < STRIP_HALF * (0.6 + 0.4 * acc) and absf(diff) < PI / 2.0 and Rng.chance(0.55 + 0.4 * acc):
		ai_input[i] = {"axis": Vector2.ZERO, "a": true}
		return
	ai_input[i] = {"axis": ax}


func _ai_runner(i: int, delta: float) -> void:
	if stun[i] > 0.0:
		ai_input[i] = {}
		return
	var av: MinigameAvatar = avatars[i]
	var me := av.global_position
	var lvl := ai_level(i)
	var acc := ai_accuracy(i)
	var goal := HOME if carrying[i] else STAND
	if not carrying[i] and stand_flags.is_empty():
		goal = Vector3(ai_side[i] * 5.0, 0, -5.0)
	var go := goal - me
	go.y = 0
	# contorna o tambor central pelo seu lado
	var flat := Vector3(me.x, 0, me.z)
	if absf(me.z) < 6.5 and signf(me.z) != signf(goal.z):
		var wp := Vector3(ai_side[i] * 5.8, 0, clampf(me.z + signf(goal.z) * 3.0, -3.5, 3.5))
		go = wp - me
		go.y = 0
	# desvia de postes proximos
	for pp in _pole_positions():
		var d: Vector3 = flat - pp
		if d.length() < 1.4:
			go += d.normalized() * (1.4 - d.length()) * 3.0
	# ve a mira carregando e sai da zona (reacao conforme nivel)
	if shot != "" and _in_zone(shot, me):
		if ai_seen_shot[i] != shots:
			ai_seen_shot[i] = shots
			var notice := Rng.chance(0.4 + 0.6 * acc)
			var dd := _aim_dir()
			var side := Vector3(dd.z, 0, -dd.x)
			var s := signf(flat.dot(side))
			if s == 0.0:
				s = 1.0
			if shot == "a":
				ai_dodge[i] = side * s * 3.0 if notice else Vector3.ZERO
			else:
				var ang := wrapf(atan2(me.x, me.z) - aim, -PI, PI)
				var tang := Vector3(cos(atan2(me.x, me.z)), 0, -sin(atan2(me.x, me.z)))
				ai_dodge[i] = (tang * signf(ang) * 3.0 if notice else Vector3.ZERO)
		go = go.normalized() * 0.3 + (ai_dodge[i] as Vector3)
	elif shot == "" and lvl > 0 and cd_a <= 0.3 and _in_zone("a", me) and Rng.chance(0.2 * acc):
		# fica fora da linha de tiro quando o canhao esta pronto
		var dd2 := _aim_dir()
		var side2 := Vector3(dd2.z, 0, -dd2.x)
		go += side2 * signf(flat.dot(side2) + 0.01) * 1.5
	if not ai_tick(i, delta) and ai_input[i].has("axis") and shot == "":
		return
	if go.length() < 0.15:
		ai_input[i] = {"axis": Vector2.ZERO}
		return
	if Rng.chance((1.0 - acc) * 0.3):
		go = go.rotated(Vector3.UP, Rng.range_f(-0.6, 0.6))
	ai_input[i] = {"axis": dir_to_axis(go.normalized())}


# ------------------------------------------------------------ resultado
func _compute_placements() -> Array:
	return team_places(1 if delivered >= NEED else 0)


func score_text(i: int) -> String:
	if is_solo(i):
		return Loc.t("Acertos %d · Tiros %d") % [hits, shots]
	if carrying[i]:
		return Loc.t("%d/%d · levando!") % [delivered, NEED]
	if stun[i] > 0.0:
		return Loc.t("%d/%d · tonto!") % [delivered, NEED]
	return Loc.t("Entregas %d/%d") % [delivered, NEED]
