extends MinigameBase
## m27 Rei do Morro Giratorio (2 contra 2): a plataforma central gira (e troca de sentido, com aviso)
## e balanca, fazendo todo mundo escorregar. Ficar no plato dourado do topo marca tempo para a dupla,
## desde que nenhum rival esteja la junto (coroa disputada nao conta). A: empurrao (investida curta).
## Quem cai no fosso volta pela plataforma da sua equipe depois de 1,5 s. Mais tempo de coroa vence.

const R_TOP := 1.4
const R_FOOT := 3.6
const R_EDGE := 6.6
const Y_TOP := 2.3
const Y_RING := 0.27
const SPEED := 5.4
const ACC := 26.0
const DASH_T := 0.3
const DASH_CD := 1.2
const DASH_SPEED := 11.5
const BODY_R := 0.42
const TILT_MAX := 0.1
const RESPAWN_T := 1.5

var turntable: Node3D
var crown_ring: MeshInstance3D
var crown_mat: StandardMaterial3D
var crown_light: OmniLight3D
var spin := 0.0
var omega := 0.5
var omega_goal := 0.5
var next_flip := 9.0
var tilt := 0.0
var tilt_dir := 0.0
var elapsed := 0.0
var team_time: Array = [0.0, 0.0]
var holder := -2                  # -2 ninguem, -1 disputa, 0/1 equipe
var vel: Array = []
var dash_t: Array = [0.0, 0.0, 0.0, 0.0]
var dash_cd: Array = [0.0, 0.0, 0.0, 0.0]
var stun: Array = [0.0, 0.0, 0.0, 0.0]
var falling: Array = [false, false, false, false]
var respawn: Array = [0.0, 0.0, 0.0, 0.0]
var anim_t: Array = [0.0, 0.0, 0.0, 0.0]
var falls: Array = [0, 0, 0, 0]
var _tick_t := 0.0
var _fx_cd := 0.0
var ai_goal: Array = [Vector3.ZERO, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO]


func _init() -> void:
	time_limit = 45.0
	camera_pos = Vector3(0, 8.6, 11.8)
	camera_look = Vector3(0, 1.1, 0.0)


func _setup_scene() -> void:
	var we := make_environment(Color("#5FB8FF"), Color("#D8F2FF"), Color("#8FD06A"), 1.15, 0.5)
	we.environment.tonemap_exposure = 0.95
	var level := load_prop("res://assets/minigames/m27/m27.glb")
	turntable = level.find_child("dyn_turntable", true, false) as Node3D
	cam.position = camera_pos
	cam.look_at(camera_look)
	# anel luminoso da coroa (mostra quem esta dominando)
	crown_ring = MeshInstance3D.new()
	var tm := TorusMesh.new()
	tm.inner_radius = R_TOP - 0.12
	tm.outer_radius = R_TOP + 0.05
	tm.rings = 48
	crown_ring.mesh = tm
	crown_mat = StandardMaterial3D.new()
	crown_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	crown_mat.albedo_color = Color("#FFF6E5")
	crown_mat.emission_enabled = true
	crown_mat.emission = Color("#FFF6E5")
	crown_mat.emission_energy_multiplier = 1.0
	crown_ring.material_override = crown_mat
	crown_ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	crown_ring.scale = Vector3(1, 0.25, 1)
	crown_ring.position = Vector3(0, Y_TOP + 0.08, 0)
	if turntable:
		turntable.add_child(crown_ring)
	crown_light = OmniLight3D.new()
	crown_light.light_energy = 0.0
	crown_light.omni_range = 5.0
	crown_light.position = Vector3(0, Y_TOP + 1.5, 0)
	arena.add_child(crown_light)
	# estado
	spin = 0.0
	omega = 0.5
	omega_goal = 0.5
	next_flip = 9.0
	tilt = 0.0
	tilt_dir = PI / 2.0      # comeca inclinando para frente/tras: simetrico para as duas equipes
	elapsed = 0.0
	team_time = [0.0, 0.0]
	holder = -2
	vel = [Vector3.ZERO, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO]
	dash_t = [0.0, 0.0, 0.0, 0.0]
	dash_cd = [0.0, 0.0, 0.0, 0.0]
	stun = [0.0, 0.0, 0.0, 0.0]
	falling = [false, false, false, false]
	respawn = [0.0, 0.0, 0.0, 0.0]
	anim_t = [0.0, 0.0, 0.0, 0.0]
	falls = [0, 0, 0, 0]
	_tick_t = 0.0
	_fx_cd = 0.0
	_apply_turntable()
	for i in participants:
		var idx := int(i)
		var p := _spawn_point(idx)
		var av := spawn_avatar(idx, p, -p)
		av.frozen = true
		av.auto_anim = false
		av.collision_layer = 0
		av.collision_mask = 0
		av.scale = Vector3.ONE * 1.2
		av.global_position = Vector3(p.x, _surface_y(p), p.z)
		scores[idx] = 0.0
		ai_goal[idx] = Vector3.ZERO


func _spawn_point(idx: int) -> Vector3:
	var t := int(teams[idx])
	var mates := teammates(idx)
	var second := mates.size() > 0 and int(mates[0]) < idx
	return Vector3((-5.4 if t == 0 else 5.4), 0, (1.2 if second else -1.2))


# ------------------------------------------------------------ geometria
func _height_local(r: float) -> float:
	if r <= R_TOP:
		return Y_TOP
	if r < R_FOOT:
		return Y_TOP - (r - R_TOP) / (R_FOOT - R_TOP) * (Y_TOP - Y_RING)
	return Y_RING


## Deslize involuntario: a encosta puxa para fora e a inclinacao puxa para o lado baixo.
func _drift(p: Vector3) -> Vector3:
	var r := Vector2(p.x, p.z).length()
	var d := -_tilt_vec() * tilt * 24.0
	if r > R_TOP and r < R_FOOT:
		d += Vector3(p.x, 0, p.z) / maxf(r, 0.01) * 1.3
	return d


func _tilt_vec() -> Vector3:
	return Vector3(cos(tilt_dir), 0, sin(tilt_dir))


func _surface_y(p: Vector3) -> float:
	var r := Vector2(p.x, p.z).length()
	# inclinacao: lado do tilt_vec sobe
	return _height_local(r) + tan(tilt) * p.dot(_tilt_vec())


func _apply_turntable() -> void:
	if turntable == null:
		return
	var axis := Vector3(-sin(tilt_dir), 0, cos(tilt_dir))   # perpendicular ao tilt_vec (lado do tilt_vec sobe)
	turntable.basis = Basis(axis, tilt) * Basis(Vector3.UP, spin)
	turntable.position = Vector3.ZERO


# ------------------------------------------------------------ jogo
func _play_process(delta: float) -> void:
	elapsed += delta
	# giro com trocas anunciadas
	if elapsed >= next_flip - 1.0 and elapsed - delta < next_flip - 1.0:
		Audio.sfx("gear", 0.8)
		Audio.sfx("whistle", 1.3, -6.0)
	if elapsed >= next_flip:
		next_flip = elapsed + Rng.range_f(7.0, 10.0)
		var mag := Rng.range_f(0.55, 0.95) + minf(elapsed * 0.01, 0.35)
		omega_goal = -signf(omega_goal) * mag
	omega = move_toward(omega, omega_goal, 0.9 * delta)
	spin += omega * delta
	tilt_dir += delta * 0.45
	tilt = TILT_MAX * (0.55 + 0.45 * sin(elapsed * 0.7))
	_apply_turntable()
	# jogadores
	var alive: Array = []
	for i in participants:
		var idx := int(i)
		var av: MinigameAvatar = avatars[idx]
		dash_t[idx] = maxf(0.0, dash_t[idx] - delta)
		dash_cd[idx] = maxf(0.0, dash_cd[idx] - delta)
		stun[idx] = maxf(0.0, stun[idx] - delta)
		anim_t[idx] = maxf(0.0, anim_t[idx] - delta)
		if falling[idx]:
			_update_fall(idx, delta)
			continue
		alive.append(idx)
		var p := av.global_position
		var v: Vector3 = vel[idx]
		var dir := move_dir(idx) if stun[idx] <= 0.0 else Vector3.ZERO
		if stun[idx] <= 0.0 and just(idx, "a") and dash_cd[idx] <= 0.0:
			var dd := dir.normalized() if dir.length() > 0.1 else Vector3(-sin(av.model.rotation.y), 0, -cos(av.model.rotation.y))
			v = dd * DASH_SPEED
			dash_t[idx] = DASH_T
			dash_cd[idx] = DASH_CD
			Audio.sfx("swoosh", Rng.range_f(0.9, 1.1), -2.0)
			Fx.spawn(arena, "dust_step", p + Vector3(0, 0.15, 0))
			av.model.play("throw", 0.05, 1.6)
			anim_t[idx] = 0.35
		if dash_t[idx] <= 0.0:
			var r := Vector2(p.x, p.z).length()
			var target := dir * SPEED
			# subir a encosta e mais lento
			if r > R_TOP and r < R_FOOT and dir.length() > 0.1:
				var outward := Vector3(p.x, 0, p.z) / maxf(r, 0.01)
				if dir.dot(outward) < 0.0:
					target *= 0.72
			v = v.move_toward(target, ACC * delta)
		vel[idx] = v
		p += (v + _drift(p)) * delta
		# a plataforma carrega quem esta em cima
		p = p.rotated(Vector3.UP, omega * delta)
		av.global_position = p
		var face := v if v.length() > 0.5 else dir
		if face.length() > 0.05:
			av.model.rotation.y = lerp_angle(av.model.rotation.y, atan2(-face.x, -face.z), 12.0 * delta)
		if anim_t[idx] <= 0.0 and stun[idx] <= 0.0:
			var hs := Vector2(v.x, v.z).length()
			var want := "run" if dir.length() > 0.1 and hs > 2.5 else ("walk" if dir.length() > 0.1 else "idle")
			av.model.play(want, 0.15, clampf(hs / 4.5, 0.8, 1.5) if want != "idle" else 1.0)
	# colisoes e empurroes
	for a in alive.size():
		for b in range(a + 1, alive.size()):
			_bump(int(alive[a]), int(alive[b]))
	# altura e quedas
	for idx in alive:
		var av: MinigameAvatar = avatars[idx]
		var p := av.global_position
		if Vector2(p.x, p.z).length() > R_EDGE + 0.05:
			falling[idx] = true
			falls[idx] += 1
			respawn[idx] = RESPAWN_T
			av.model.play("fall", 0.05)
			Audio.sfx("slide", 1.0, -3.0)
			continue
		p.y = _surface_y(p)
		av.global_position = p
	_update_crown(delta)


func _update_fall(idx: int, delta: float) -> void:
	var av: MinigameAvatar = avatars[idx]
	var v: Vector3 = vel[idx]
	respawn[idx] -= delta
	if av.visible:
		v.y -= 22.0 * delta
		vel[idx] = v
		av.global_position += v * delta
		if av.global_position.y < -0.9:
			av.visible = false
			Audio.sfx("splash")
			Fx.spawn(arena, "splash", Vector3(av.global_position.x, -0.8, av.global_position.z), 1.2)
	if respawn[idx] <= 0.0:
		falling[idx] = false
		var p := _spawn_point(idx)
		p.y = _surface_y(p)
		av.global_position = p
		av.visible = true
		vel[idx] = Vector3.ZERO
		stun[idx] = 0.0
		av.model.play("land", 0.05)
		anim_t[idx] = 0.4
		Fx.spawn(arena, "portal_swap", p + Vector3(0, 0.6, 0), 0.6)
		Audio.sfx("boing", 1.1, -4.0)


func _bump(a: int, b: int) -> void:
	var pa: MinigameAvatar = avatars[a]
	var pb: MinigameAvatar = avatars[b]
	var d := pb.global_position - pa.global_position
	d.y = 0
	var dist := d.length()
	if dist >= BODY_R * 2.0 or dist < 0.0001:
		return
	var n := d / dist
	var ov := BODY_R * 2.0 - dist
	pa.global_position -= n * ov * 0.5
	pb.global_position += n * ov * 0.5
	var va: Vector3 = vel[a]
	var vb: Vector3 = vel[b]
	# investida acerta em cheio
	if dash_t[a] > 0.0 and dash_t[b] <= 0.0:
		_shove(a, b, n)
		return
	if dash_t[b] > 0.0 and dash_t[a] <= 0.0:
		_shove(b, a, -n)
		return
	if dash_t[a] > 0.0 and dash_t[b] > 0.0:
		vel[a] = -n * 6.0
		vel[b] = n * 6.0
		dash_t[a] = 0.0
		dash_t[b] = 0.0
		Audio.sfx("bonk", 1.0)
		Fx.spawn(arena, "sparkle", (pa.global_position + pb.global_position) / 2.0 + Vector3(0, 1.0, 0), 0.5)
		return
	var rel := (va - vb).dot(n)
	if rel > 0.0:
		vel[a] = va - n * rel * 0.8
		vel[b] = vb + n * rel * 0.8


func _shove(att: int, vic: int, n: Vector3) -> void:
	dash_t[att] = 0.0
	vel[att] = (vel[att] as Vector3) * 0.2
	vel[vic] = n * 10.0
	stun[vic] = 0.5
	var av: MinigameAvatar = avatars[vic]
	av.model.play("hit", 0.05)
	anim_t[vic] = 0.5
	Audio.sfx("bonk", Rng.range_f(0.9, 1.1))
	Audio.sfx("boing", 0.9, -6.0)
	Fx.spawn(arena, "sparkle", av.global_position + Vector3(0, 1.0, 0), 0.5)
	impact(av.global_position + Vector3(0, 1.0, 0), 0.7)


func _on_crown(idx: int) -> bool:
	if falling[idx]:
		return false
	var p: Vector3 = avatars[idx].global_position
	return Vector2(p.x, p.z).length() <= R_TOP


func _update_crown(delta: float) -> void:
	_fx_cd = maxf(0.0, _fx_cd - delta)
	var present := [[], []]
	for i in participants:
		var idx := int(i)
		if _on_crown(idx):
			(present[int(teams[idx])] as Array).append(idx)
	var n0: int = (present[0] as Array).size()
	var n1: int = (present[1] as Array).size()
	var now := -2
	if n0 > 0 and n1 > 0:
		now = -1
	elif n0 > 0:
		now = 0
	elif n1 > 0:
		now = 1
	if now != holder:
		if now >= 0 and _fx_cd <= 0.0:
			_fx_cd = 1.5
			Audio.sfx("bell", 1.2 if now == 0 else 1.0, -4.0)
			Fx.spawn(arena, "sparkle", Vector3(0, Y_TOP + 1.2, 0), 0.7)
			for idx in present[now]:
				if anim_t[int(idx)] <= 0.0 and Rng.chance(0.6):
					avatars[int(idx)].model.play("cheer_jump", 0.08)
					anim_t[int(idx)] = 0.5
		elif now == -1:
			Audio.sfx("duel", 1.2, -8.0)
		holder = now
	var col := Color("#FFF6E5")
	if holder >= 0:
		team_time[holder] += delta
		var share := delta / float((present[holder] as Array).size())
		for idx in present[holder]:
			scores[int(idx)] += share
		col = team_color(holder)
		_tick_t -= delta
		if _tick_t <= 0.0:
			_tick_t = 1.0
			Audio.sfx("tick", 1.4, -10.0)
	elif holder == -1:
		col = Color("#FFFFFF") if fmod(elapsed, 0.3) < 0.15 else Color("#8A4FFF")
	crown_mat.albedo_color = col
	crown_mat.emission = col
	crown_mat.emission_energy_multiplier = 2.2 if holder >= 0 else 0.8
	crown_light.light_color = col
	crown_light.light_energy = 1.6 if holder >= 0 else 0.0


# ------------------------------------------------------------ IA
func _ai_think(i: int, delta: float) -> void:
	var av: MinigameAvatar = avatars[i]
	if falling[i] or stun[i] > 0.0:
		ai_input[i] = {}
		return
	var me := av.global_position
	var lvl := ai_level(i)
	var acc := ai_accuracy(i)
	var decide := ai_tick(i, delta)
	var my_team := int(teams[i])
	var press := false
	if decide:
		var goal := Vector3.ZERO
		var mate_on := false
		for m in teammates(i):
			if _on_crown(int(m)):
				mate_on = true
		# rival mais perto da coroa
		var foe := -1
		var foe_r := INF
		for j in participants:
			var o := int(j)
			if int(teams[o]) == my_team or falling[o]:
				continue
			var op: Vector3 = avatars[o].global_position
			var rr := Vector2(op.x, op.z).length()
			if rr < foe_r:
				foe_r = rr
				foe = o
		if mate_on and not _on_crown(i) and foe >= 0 and lvl > 0:
			# guarda: fica entre o rival e a coroa
			var fp: Vector3 = avatars[foe].global_position
			goal = Vector3(fp.x, 0, fp.z) * 0.55
		else:
			goal = Vector3(Rng.range_f(-0.3, 0.3), 0, Rng.range_f(-0.3, 0.3)) * (1.0 - acc) * 3.0
		ai_goal[i] = goal
		# empurrao: rival perto e na frente
		if foe >= 0 and dash_cd[i] <= 0.0:
			var fp2: Vector3 = avatars[foe].global_position
			var to := fp2 - me
			to.y = 0
			if to.length() < 1.9 and Rng.chance(0.25 + 0.6 * acc):
				press = true
				ai_goal[i] = fp2
	var go: Vector3 = ai_goal[i] - me
	go.y = 0
	# compensa o deslize da inclinacao e do giro (niveis mais altos)
	var r := Vector2(me.x, me.z).length()
	if lvl > 0:
		go -= _drift(me) * (0.25 if lvl == 1 else 0.45)
		if r > 0.3:
			go += Vector3(-me.z, 0, me.x) * omega * 0.25 * float(lvl)
	if r > R_EDGE - 0.9:
		go += -Vector3(me.x, 0, me.z).normalized() * 2.5
	if press:
		var fdir := go.normalized()
		ai_input[i] = {"axis": dir_to_axis(fdir), "a": true}
		return
	if go.length() < 0.2:
		ai_input[i] = {"axis": Vector2.ZERO, "a": false}
		return
	ai_input[i] = {"axis": dir_to_axis(go.normalized()) * clampf(go.length(), 0.35, 1.0), "a": false}


# ------------------------------------------------------------ resultado
func _compute_placements() -> Array:
	var a := snappedf(float(team_time[0]), 0.1)
	var b := snappedf(float(team_time[1]), 0.1)
	if is_equal_approx(a, b):
		return team_places(-1)
	return team_places(0 if a > b else 1)


func score_text(i: int) -> String:
	var t := int(teams[i])
	var mark := "  (REI!)" if holder == t else ""
	return Loc.t("Coroa %.1f s%s") % [float(team_time[t]), mark]
