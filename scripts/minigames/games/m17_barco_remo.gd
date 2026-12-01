extends MinigameBase
## m17 Barco a Remo (2x2): cada dupla tem um barco; o membro de menor indice rema a ESQUERDA e o outro a DIREITA.
## Cada remada (A) empurra o barco e o gira para o lado oposto. Remadas juntas (diferenca < 0,2 s) se anulam
## no giro e ganham bonus de SINCRONIA; remar sem esperar o remo voltar da remada fraca. Descompasso faz o
## barco virar de lado e bater na raia. Primeira dupla a cruzar a chegada vence; fim do tempo: mais distancia.

const Kit := preload("res://scripts/minigames/games/duo_kit.gd")

const FINISH_Z := -42.0
const LANE_C := [-2.75, 2.75]
const LANE_HALF := 1.55
const SYNC_W := 0.2
const IMPULSE := 0.6
const SYNC_BONUS := 0.25
const DRAG := 0.7
const YAW_KICK := 0.55

var boats: Array = []   # por equipe
var _t := 0.0
var winner := -1
var _end_timer := -1.0


func _init() -> void:
	time_limit = 50.0
	camera_pos = Vector3(0, 8.5, 9.0)
	camera_look = Vector3(0, 0, -4.0)


func _setup_scene() -> void:
	_t = 0.0
	winner = -1
	_end_timer = -1.0
	make_environment(Color("#5FB8FF"), Color("#D8F2FF"), Color("#8FD06A"), 1.25, 0.65)
	var level := load_prop("res://assets/minigames/m17/m17.glb")
	Kit.apply_water(level, Color("#2E8FD0"), Color("#7FD8FF"), 0.86)
	boats.clear()
	for t in 2:
		var members: Array = []
		for i in participants:
			if int(teams[int(i)]) == t:
				members.append(int(i))
		members.sort()
		var node := load_prop("res://assets/minigames/m17/m17_boat_%d.glb" % t)
		var start := Vector3(float(LANE_C[t]), 0, 0.0)
		node.position = start
		var b := {"node": node, "pos": start, "yaw": 0.0, "yaw_v": 0.0, "v": 0.0, "team": t,
			"left": members[0] if members.size() > 0 else -1, "right": members[1] if members.size() > 1 else -1,
			"last": [-9.0, -9.0], "anim": [1.0, 1.0], "oars": [node.find_child("oar_l", true, false), node.find_child("oar_r", true, false)],
			"finished": false, "wake": 0.0, "bump": 0.0}
		boats.append(b)
		for side in 2:
			var who := int(b["left"] if side == 0 else b["right"])
			if who < 0:
				continue
			var av := spawn_avatar(who, start)
			av.auto_anim = false
			av.set_marker_visible(false)
			av.model.play("idle")
	cam.position = camera_pos
	cam.look_at(camera_look)


func _seat(b: Dictionary, side: int) -> Vector3:
	var yaw := float(b["yaw"])
	var local := Vector3(-0.28 if side == 0 else 0.28, 0.38, -0.66 if side == 0 else 0.66)
	return (b["pos"] as Vector3) + local.rotated(Vector3.UP, yaw)


func _play_process(delta: float) -> void:
	_t += delta
	var lead := 0.0
	for t in boats.size():
		var b: Dictionary = boats[t]
		for side in 2:
			var who := int(b["left"] if side == 0 else b["right"])
			if who >= 0 and not bool(b["finished"]) and just(who, "a"):
				_stroke(t, side)
		_update_boat(t, delta)
		lead = minf(lead, (b["pos"] as Vector3).z)
	# camera acompanha a frente da corrida
	var zc := 0.0
	for b in boats:
		zc += (b["pos"] as Vector3).z
	zc = lerpf(zc / maxf(1, boats.size()), lead, 0.5)
	var want := Vector3(0, 8.5, zc + 9.0)
	cam.global_position = cam.global_position.lerp(want, 1.0 - exp(-3.0 * delta))
	cam.look_at(cam.global_position + Vector3(0, -8.5, -13.0))
	if _end_timer > 0.0:
		_end_timer -= delta
		if _end_timer <= 0.0:
			end_game()


func _stroke(t: int, side: int) -> void:
	var b: Dictionary = boats[t]
	var last: Array = b["last"]
	var since := _t - float(last[side])
	var power := clampf((since - 0.22) / 0.5, 0.0, 1.0)
	var who := int(b["left"] if side == 0 else b["right"])
	var av: MinigameAvatar = avatars.get(who)
	last[side] = _t
	(b["anim"] as Array)[side] = 0.0
	if power < 0.25:
		Audio.sfx("bubble", 1.4, -8.0)
		if av:
			Kit.popup(arena, Loc.t("Fraco"), av.global_position + Vector3(0, 1.6, 0), Color("#C9D6EA"), 40)
		power = maxf(power, 0.1)
	else:
		Audio.sfx("row", Rng.range_f(0.95, 1.08), -2.0)
	b["v"] = float(b["v"]) + IMPULSE * power
	b["yaw_v"] = float(b["yaw_v"]) + (-YAW_KICK if side == 0 else YAW_KICK) * power
	var other := 1 - side
	if absf(_t - float(last[other])) < SYNC_W and power >= 0.5:
		b["v"] = float(b["v"]) + SYNC_BONUS
		var bp: Vector3 = b["pos"]
		Kit.popup(arena, Loc.t("Sincronia!"), bp + Vector3(0, 2.4, 0), team_color(t).lightened(0.35), 56)
		Fx.spawn(arena, "sparkle", bp + Vector3(0, 0.8, 0), 0.6)
		Audio.sfx("magic", 1.3, -9.0)
	var yaw := float(b["yaw"])
	var oar_tip := (b["pos"] as Vector3) + Vector3(-2.0 if side == 0 else 2.0, 0.1, 0).rotated(Vector3.UP, yaw)
	Fx.spawn(arena, "splash", oar_tip, 0.5)
	if av:
		var tw := av.model.create_tween()
		tw.tween_property(av.model, "rotation:x", -0.35, 0.18)
		tw.tween_property(av.model, "rotation:x", 0.0, 0.3)


func _update_boat(t: int, delta: float) -> void:
	var b: Dictionary = boats[t]
	var pos: Vector3 = b["pos"]
	var v := float(b["v"])
	var yaw := float(b["yaw"])
	var yaw_v := float(b["yaw_v"])
	v = maxf(0.0, v - v * DRAG * delta)
	yaw_v = lerpf(yaw_v, 0.0, 1.0 - exp(-2.2 * delta))
	yaw += yaw_v * delta
	yaw = clampf(yaw, -1.1, 1.1)
	var fwd := Vector3(-sin(yaw), 0, -cos(yaw))
	pos += fwd * v * delta
	# paredes da raia
	var c := float(LANE_C[t])
	b["bump"] = maxf(0.0, float(b["bump"]) - delta)
	if absf(pos.x - c) > LANE_HALF:
		var sgn := signf(pos.x - c)
		pos.x = c + sgn * LANE_HALF
		if float(b["bump"]) <= 0.0 and v > 0.6:
			b["bump"] = 0.6
			v *= 0.55
			Audio.sfx("bonk", 0.8, -4.0)
			Fx.spawn(arena, "splash", pos + Vector3(sgn * 0.8, 0.3, 0))
			Kit.shake(cam, 0.12)
			for side in 2:
				var who := int(b["left"] if side == 0 else b["right"])
				if avatars.has(who):
					(avatars[who] as MinigameAvatar).model.play_once("hit", "idle")
		# a corda da raia empurra a proa de volta
		yaw_v += sgn * 0.9 * delta * 6.0 * (1.0 if yaw * sgn > 0 else 0.3)
	pos.z = minf(pos.z, 1.0)
	b["pos"] = pos
	b["v"] = v
	b["yaw"] = yaw
	b["yaw_v"] = yaw_v
	var node: Node3D = b["node"]
	node.position = pos + Vector3(0, sin(_t * 2.4 + t) * 0.04, 0)
	node.rotation = Vector3(sin(_t * 1.9 + t) * 0.02, yaw, -yaw_v * 0.12)
	# remos
	var oars: Array = b["oars"]
	var anim: Array = b["anim"]
	for side in 2:
		anim[side] = minf(1.0, float(anim[side]) + delta / 0.5)
		var o := oars[side] as Node3D
		if o == null:
			continue
		var p := float(anim[side])
		var s := -1.0 if side == 0 else 1.0
		var sweep := lerpf(0.55, -0.55, p) if p < 1.0 else 0.55
		var dip := sin(p * PI) * 0.18 if p < 1.0 else -0.12
		o.rotation = Vector3(0, sweep * -s, dip * s)
	# remadores
	for side in 2:
		var who := int(b["left"] if side == 0 else b["right"])
		if not avatars.has(who):
			continue
		var av: MinigameAvatar = avatars[who]
		av.global_position = _seat(b, side) + Vector3(0, sin(_t * 2.4 + t) * 0.04, 0)
		av.velocity = Vector3.ZERO
		av.model.rotation.y = yaw
	# rastro
	b["wake"] = float(b["wake"]) - delta
	if v > 1.0 and float(b["wake"]) <= 0.0:
		b["wake"] = 0.25
		Fx.spawn(arena, "dust_step", pos - fwd * 1.6 + Vector3(0, 0.05, 0), 1.0)
	scores[int(b["left"])] = maxf(0.0, -pos.z)
	if int(b["right"]) >= 0:
		scores[int(b["right"])] = maxf(0.0, -pos.z)
	if not bool(b["finished"]) and pos.z <= FINISH_Z:
		b["finished"] = true
		if winner < 0:
			winner = t
			_end_timer = 1.2
			Audio.sfx("fanfare_short")
			Fx.spawn(arena, "confetti", pos + Vector3(0, 2, 0), 0.8)
			Fx.spawn(arena, "firework", Vector3(float(LANE_C[t]), 5.0, FINISH_Z - 2.0))
			for side in 2:
				var who := int(b["left"] if side == 0 else b["right"])
				if avatars.has(who):
					(avatars[who] as MinigameAvatar).model.play("celebrate")
			if practice:
				_reset_boats_later()


func _reset_boats_later() -> void:
	await get_tree().create_timer(1.5).timeout
	if not practice or not is_inside_tree():
		return
	winner = -1
	_end_timer = -1.0
	for t in boats.size():
		var b: Dictionary = boats[t]
		b["pos"] = Vector3(float(LANE_C[t]), 0, 0)
		b["v"] = 0.0
		b["yaw"] = 0.0
		b["yaw_v"] = 0.0
		b["finished"] = false


# ------------------------------------------------------------ IA
func _ai_think(i: int, _delta: float) -> void:
	ai_input[i] = {"a": false}
	var t := int(teams[i])
	if t > 1 or t >= boats.size():
		return
	var b: Dictionary = boats[t]
	if bool(b["finished"]):
		return
	var side := 0 if int(b["left"]) == i else 1
	var partner := int(b["right"] if side == 0 else b["left"])
	var last: Array = b["last"]
	var since_own := _t - float(last[side])
	var since_partner := _t - float(last[1 - side])
	var lvl := clampi(ai_level(i), 0, 2)
	var period: float = [0.98, 0.82, 0.74][lvl]
	if not b.has("ai_next"):
		b["ai_next"] = [-1.0, -1.0]
	var nxt: Array = b["ai_next"]
	# correcao de rumo: quer voltar ao centro da raia e apontar para a frente
	var pos: Vector3 = b["pos"]
	var want_yaw := clampf((pos.x - float(LANE_C[t])) * 0.35, -0.35, 0.35)
	var err := float(b["yaw"]) - want_yaw + float(b["yaw_v"]) * 0.3
	# remada esquerda diminui o yaw; direita aumenta. Pula a remada que pioraria o erro.
	var hurts := (side == 0 and err < -0.16) or (side == 1 and err > 0.16)
	var leader := partner < 0 or (is_ai(partner) and i < partner)
	if float(nxt[side]) < 0.0:
		if since_partner < 0.3 and since_own > since_partner + 0.05:
			# parceiro acabou de remar: acompanha com o tempo de reacao do nivel
			nxt[side] = _t + absf(randfn([0.14, 0.08, 0.04][lvl], [0.07, 0.04, 0.02][lvl]))
		elif (leader or since_partner > 1.3) and since_own >= period:
			nxt[side] = _t + randf_range(0.0, 0.1)
	if float(nxt[side]) >= 0.0 and _t >= float(nxt[side]):
		nxt[side] = -1.0
		if since_own < 0.25 or (hurts and randf() < ai_accuracy(i)):
			return
		ai_input[i] = {"a": true}


# ------------------------------------------------------------ resultado
func _compute_placements() -> Array:
	if winner >= 0:
		return team_places(winner)
	if boats.size() < 2:
		return team_places(-1)
	var d0 := -(boats[0]["pos"] as Vector3).z
	var d1 := -(boats[1]["pos"] as Vector3).z
	if absf(d0 - d1) < 0.3:
		return team_places(-1)
	return team_places(0 if d0 > d1 else 1)


func score_text(i: int) -> String:
	var t := clampi(int(teams[i]), 0, 1)
	if boats.size() < 2:
		return Loc.t("0 m")
	var own := maxf(0.0, -(boats[t]["pos"] as Vector3).z)
	var riv := maxf(0.0, -(boats[1 - t]["pos"] as Vector3).z)
	var side := Loc.t("Esq.") if int(boats[t]["left"]) == i else Loc.t("Dir.")
	return Loc.t("%s %d x %d m") % [side, int(own), int(riv)]
