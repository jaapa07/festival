extends MinigameBase
## m12 Kart de Papelao (4 livres): uma volta num circuito de papelao.
## A acelera, analogico vira. Setas amarelas no chao dao turbo. Bater na mureta freia.
## Ordem de chegada define o resultado; quem nao terminar e classificado pela distancia percorrida.

const TRACK := [Vector2(0, 18), Vector2(-18, 18), Vector2(-28, 10), Vector2(-31, -3), Vector2(-23, -16), Vector2(-10, -18), Vector2(0, -12.5), Vector2(10, -18), Vector2(23, -18), Vector2(31, -8), Vector2(29, 5), Vector2(18, 13)]
const SEG_SAMPLES := 12
const WIDTH := 6.0
const PADS := [Vector2(0.13, 0.0), Vector2(0.33, 1.4), Vector2(0.55, -1.4), Vector2(0.74, 0.0), Vector2(0.9, 1.2)]
const ACCEL := 8.0
const MAX_SPEED := 10.0
const BOOST_SPEED := 15.0
const COAST := 3.5
const TURN := 2.3
const KART_R := 0.85

var pts: Array = []          # Vector2
var cum: Array = []          # float, size N+1
var track_len := 1.0
var pad_pos: Array = []      # Vector2
var karts: Array = []        # {node, pos, h, spd, idx, prog, boost, pad_cd:Array, bonk_cd, s_prev}
var elapsed := 0.0
var cam_center := Vector3.ZERO
var cam_h := 22.0
var ai_lat: Array = [0.0, 0.0, 0.0, 0.0]
var ai_lift: Array = [0.0, 0.0, 0.0, 0.0]


func _init() -> void:
	time_limit = 60.0
	camera_pos = Vector3(0, 30, 24)
	camera_look = Vector3(0, 0, 0)


static func _catmull(p0: Vector2, p1: Vector2, p2: Vector2, p3: Vector2, t: float) -> Vector2:
	var t2 := t * t
	var t3 := t2 * t
	return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


func _build_track() -> void:
	pts.clear()
	cum.clear()
	var n := TRACK.size()
	for i in n:
		var p0: Vector2 = TRACK[(i - 1 + n) % n]
		var p1: Vector2 = TRACK[i]
		var p2: Vector2 = TRACK[(i + 1) % n]
		var p3: Vector2 = TRACK[(i + 2) % n]
		for j in SEG_SAMPLES:
			pts.append(_catmull(p0, p1, p2, p3, float(j) / SEG_SAMPLES))
	cum.append(0.0)
	for i in pts.size():
		cum.append(float(cum[i]) + (pts[i] as Vector2).distance_to(pts[(i + 1) % pts.size()]))
	track_len = float(cum[pts.size()])
	pad_pos.clear()
	for pd in PADS:
		var res := _at_s(pd.x * track_len)
		var i: int = res[1]
		pad_pos.append((res[0] as Vector2) + _normal(i) * pd.y)


func _tangent(i: int) -> Vector2:
	var n := pts.size()
	return ((pts[(i + 1) % n] as Vector2) - (pts[(i - 1 + n) % n] as Vector2)).normalized()


func _normal(i: int) -> Vector2:
	var t := _tangent(i)
	return Vector2(-t.y, t.x)


func _at_s(s: float) -> Array:
	s = fposmod(s, track_len)
	for i in pts.size():
		if float(cum[i + 1]) >= s:
			var f := (s - float(cum[i])) / maxf(0.0001, float(cum[i + 1]) - float(cum[i]))
			return [(pts[i] as Vector2).lerp(pts[(i + 1) % pts.size()], f), i]
	return [pts[0], 0]


## Projeta p na linha central procurando perto do indice anterior. Retorna [s, indice, lateral].
func _project(p: Vector2, near_idx: int) -> Array:
	var n := pts.size()
	var best_d := 1e9
	var best_s := 0.0
	var best_i := near_idx
	var best_lat := 0.0
	for k in range(-10, 11):
		var i := (near_idx + k + n) % n
		var a: Vector2 = pts[i]
		var b: Vector2 = pts[(i + 1) % n]
		var ab := b - a
		var f := clampf((p - a).dot(ab) / maxf(0.0001, ab.length_squared()), 0.0, 1.0)
		var q := a + ab * f
		var d := p.distance_squared_to(q)
		if d < best_d:
			best_d = d
			best_i = i
			best_s = float(cum[i]) + ab.length() * f
			var nn := Vector2(-ab.y, ab.x).normalized()
			best_lat = (p - q).dot(nn)
	return [best_s, best_i, best_lat]


func _setup_scene() -> void:
	make_environment(Color("#7EC8FF"), Color("#FFF1DC"), Color("#C98A4B"), 1.1, 0.4)
	load_prop("res://assets/minigames/m12/m12.glb")
	_build_track()
	var kart_scene: PackedScene = load("res://assets/minigames/m12/kart.glb")
	karts.clear()
	elapsed = 0.0
	ai_lat = [0.0, 0.0, 0.0, 0.0]
	ai_lift = [0.0, 0.0, 0.0, 0.0]
	for i in participants:
		var idx := int(i)
		var row := idx / 2
		var col := idx % 2
		var s0 := track_len - 3.0 - row * 3.5
		var res := _at_s(s0)
		var si: int = res[1]
		var p: Vector2 = (res[0] as Vector2) + _normal(si) * (1.4 if col == 0 else -1.4)
		var t := _tangent(si)
		var h := atan2(-t.x, -t.y)
		var av := spawn_avatar(idx, Vector3(p.x, 0, p.y), Vector3.FORWARD)
		av.frozen = true
		av.auto_anim = false
		av.collision_layer = 0
		av.collision_mask = 0
		av.set_marker_visible(false)
		av.model.position.y = 0.32
		av.model.scale = Vector3.ONE * 0.95
		av.model.rotation.y = 0.0
		av.model.play("idle")
		var kart: Node3D = kart_scene.instantiate()
		av.add_child(kart)
		Toon.apply(kart, true, 0.3)
		_tint(kart, "kart_paint", Game.players[idx].color())
		av.rotation.y = h
		karts.append({"node": av, "kart": kart, "pos": p, "h": h, "spd": 0.0, "idx": si, "prog": s0 - track_len, "boost": 0.0,
			"pad_cd": [0.0, 0.0, 0.0, 0.0, 0.0], "bonk_cd": 0.0, "player": idx, "done": false, "steer": 0.0})
		scores[idx] = 0.0
	_update_camera(1.0, true)


func _tint(root: Node, key: String, col: Color) -> void:
	for n in root.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		for s in mi.mesh.get_surface_count():
			var src := mi.mesh.surface_get_material(s)
			if src and key in src.resource_name:
				var m := mi.get_active_material(s)
				if m is StandardMaterial3D:
					var d := (m as StandardMaterial3D).duplicate() as StandardMaterial3D
					d.albedo_color = col
					mi.set_surface_override_material(s, d)


func _play_process(delta: float) -> void:
	elapsed += delta
	for k in karts:
		_drive(k, delta)
	# colisoes entre karts
	for a in karts.size():
		for b in range(a + 1, karts.size()):
			var ka: Dictionary = karts[a]
			var kb: Dictionary = karts[b]
			var d: Vector2 = (kb["pos"] as Vector2) - (ka["pos"] as Vector2)
			if d.length() < KART_R * 2.0 and d.length() > 0.001:
				var nrm := d.normalized()
				var ov := KART_R * 2.0 - d.length()
				ka["pos"] = (ka["pos"] as Vector2) - nrm * ov * 0.5
				kb["pos"] = (kb["pos"] as Vector2) + nrm * ov * 0.5
				ka["spd"] = float(ka["spd"]) * 0.92
				kb["spd"] = float(kb["spd"]) * 0.92
				if float(ka["bonk_cd"]) <= 0.0:
					Audio.sfx("bonk", Rng.range_f(1.1, 1.3), -6.0)
					ka["bonk_cd"] = 0.5
	for k in karts:
		var node: MinigameAvatar = k["node"]
		var p: Vector2 = k["pos"]
		node.global_position = Vector3(p.x, 0.0, p.y)
		node.rotation.y = float(k["h"])
		node.rotation.z = lerpf(node.rotation.z, -float(k["steer"]) * 0.08 * clampf(float(k["spd"]) / MAX_SPEED, 0.0, 1.0), 8.0 * delta)
	_update_camera(delta, false)
	var all_done := true
	for i in participants:
		if not (int(i) in finish_order):
			all_done = false
	if all_done and phase == Phase.PLAY:
		end_game()


func _drive(k: Dictionary, delta: float) -> void:
	var i: int = k["player"]
	var spd := float(k["spd"])
	var done: bool = k["done"]
	var gas := pressed(i, "a") or done
	var steer := axis(i).x if not done else _auto_steer(k, 0.0)
	k["steer"] = steer
	k["bonk_cd"] = maxf(0.0, float(k["bonk_cd"]) - delta)
	k["boost"] = maxf(0.0, float(k["boost"]) - delta)
	var top := BOOST_SPEED if float(k["boost"]) > 0.0 else MAX_SPEED
	if done:
		top = 5.0
	if gas:
		spd = minf(top, spd + ACCEL * delta) if spd < top else maxf(top, spd - COAST * delta)
	else:
		spd = maxf(0.0, spd - COAST * delta)
	var h := float(k["h"]) - steer * TURN * clampf(spd / 4.0, 0.45, 1.0) * delta
	var fwd := Vector2(-sin(h), -cos(h))
	var p: Vector2 = k["pos"] + fwd * spd * delta
	# muretas
	var pr := _project(p, int(k["idx"]))
	var lat := float(pr[2])
	var lim := WIDTH / 2.0 + 0.9 - 0.75
	if absf(lat) > lim:
		var si: int = pr[1]
		var nrm := _normal(si)
		p -= nrm * (absf(lat) - lim) * signf(lat)
		spd *= 0.55
		# endireita o kart na direcao da pista
		var t := _tangent(si)
		var dir_sign := 1.0 if fwd.dot(t) >= 0.0 else -1.0
		var want := atan2(-t.x * dir_sign, -t.y * dir_sign)
		h = lerp_angle(h, want, 0.25)
		if float(k["bonk_cd"]) <= 0.0:
			k["bonk_cd"] = 0.4
			Audio.sfx("crash", Rng.range_f(1.2, 1.4), -10.0)
			Fx.spawn(arena, "dust_step", Vector3(p.x, 0.4, p.y))
	pr = _project(p, int(k["idx"]))
	var s_now := float(pr[0])
	var s_prev := float(_project(k["pos"], int(k["idx"]))[0])
	var ds := s_now - s_prev
	if ds > track_len * 0.5:
		ds -= track_len
	elif ds < -track_len * 0.5:
		ds += track_len
	k["prog"] = float(k["prog"]) + ds
	k["idx"] = pr[1]
	k["pos"] = p
	k["h"] = h
	k["spd"] = spd
	# preso na mureta: o "guindaste de papel" recoloca o kart no centro da pista
	if gas and spd < 1.2:
		k["stuck"] = float(k.get("stuck", 0.0)) + delta
	else:
		k["stuck"] = 0.0
	if float(k["stuck"]) > 1.6:
		k["stuck"] = 0.0
		var res := _at_s(s_now + 1.0)
		var ri: int = res[1]
		var tt := _tangent(ri)
		k["pos"] = res[0]
		k["h"] = atan2(-tt.x, -tt.y)
		k["spd"] = 2.0
		k["idx"] = ri
		p = res[0]
		Audio.sfx("magic", 1.2, -6.0)
		Fx.spawn(arena, "sparkle", Vector3(p.x, 0.8, p.y))
	# turbos
	var cds: Array = k["pad_cd"]
	for j in pad_pos.size():
		cds[j] = maxf(0.0, float(cds[j]) - delta)
		if float(cds[j]) <= 0.0 and p.distance_to(pad_pos[j]) < 1.5:
			cds[j] = 2.0
			k["boost"] = 1.4
			k["spd"] = minf(BOOST_SPEED, spd + 4.0)
			Audio.sfx("boost")
			Fx.spawn(arena, "sparkle", Vector3(p.x, 0.6, p.y))
	# animacao do piloto
	var node: MinigameAvatar = k["node"]
	if not done:
		var want_anim := "run" if float(k["boost"]) > 0.0 else "idle"
		if node.model.current != want_anim:
			node.model.play(want_anim, 0.2, 1.5)
		if gas and Engine.get_physics_frames() % 20 == i * 5:
			Fx.spawn(arena, "dust_step", Vector3(p.x, 0.25, p.y) - Vector3(fwd.x, 0, fwd.y) * 1.0, 0.6)
	# progresso e chegada
	if i in participants:
		scores[i] = maxf(float(scores[i]), clampf(float(k["prog"]), 0.0, track_len))
		if not done and float(k["prog"]) >= track_len:
			k["done"] = true
			if phase != Phase.FINISH and not (i in finish_order):
				finish_order.append(i)
				Audio.sfx("fanfare_short" if finish_order.size() == 1 else "ding")
				Fx.spawn(arena, "confetti", Vector3(p.x, 1.5, p.y), 0.7)
				node.model.play("celebrate", 0.1)


func _update_camera(delta: float, snap: bool) -> void:
	var c := Vector3.ZERO
	var w := 0.0
	var lo := Vector2(1e9, 1e9)
	var hi := Vector2(-1e9, -1e9)
	var lead := -1e9
	var racing := 0
	for k in karts:
		if not k["done"]:
			lead = maxf(lead, float(k["prog"]))
			racing += 1
	if racing == 0:
		for k in karts:
			lead = maxf(lead, float(k["prog"]))
	for k in karts:
		if racing > 0 and k["done"]:
			continue
		var p: Vector2 = k["pos"]
		# karts muito para tras pesam menos (a camera favorece o pelotao da frente)
		var wt := 1.0 if lead - float(k["prog"]) < 22.0 else 0.0
		c += Vector3(p.x, 0, p.y) * wt
		w += wt
		if wt >= 1.0:
			lo = Vector2(minf(lo.x, p.x), minf(lo.y, p.y))
			hi = Vector2(maxf(hi.x, p.x), maxf(hi.y, p.y))
	if w <= 0.0:
		return
	c /= w
	var spread := maxf((hi - lo).x * 0.55, (hi - lo).y)
	var want_h := clampf(10.0 + spread * 0.85, 12.5, 30.0)
	var f := 1.0 if snap else 1.0 - exp(-2.5 * delta)
	cam_center = cam_center.lerp(c, f)
	cam_h = lerpf(cam_h, want_h, f)
	cam.global_position = cam_center + Vector3(0, cam_h, cam_h * 0.62)
	cam.look_at(cam_center + Vector3(0, 0, 0.5))


## Direcao para seguir a pista (usada pela IA e pelo piloto automatico depois da chegada).
func _auto_steer(k: Dictionary, lat: float) -> float:
	var p: Vector2 = k["pos"]
	var spd := float(k["spd"])
	var pr := _project(p, int(k["idx"]))
	var res := _at_s(float(pr[0]) + 5.0 + spd * 0.45)
	var ti: int = res[1]
	var target: Vector2 = (res[0] as Vector2) + _normal(ti) * lat
	var h := float(k["h"])
	var fwd := Vector2(-sin(h), -cos(h))
	return clampf(fwd.angle_to((target - p).normalized()) * 2.4, -1.0, 1.0)


# ------------------------------------------------------------ IA
func _ai_think(i: int, delta: float) -> void:
	var k: Dictionary = {}
	for kk in karts:
		if int(kk["player"]) == i:
			k = kk
	if k.is_empty() or k["done"]:
		ai_input[i] = {}
		return
	var lvl := ai_level(i)
	var acc := ai_accuracy(i)
	if ai_tick(i, delta):
		ai_lat[i] = Rng.range_f(-1.0, 1.0) * (1.0 - acc) * 3.0
		ai_lift[i] = Rng.range_f(0.0, 0.5) if Rng.chance((1.0 - acc) * 0.5) else 0.0
	var p: Vector2 = k["pos"]
	var spd := float(k["spd"])
	var pr := _project(p, int(k["idx"]))
	var s := float(pr[0])
	var look := 5.0 + spd * 0.45
	var res := _at_s(s + look)
	var ti: int = res[1]
	var target: Vector2 = (res[0] as Vector2) + _normal(ti) * float(ai_lat[i])
	# mira em turbos proximos a frente
	for j in pad_pos.size():
		var pd: Vector2 = pad_pos[j]
		var ps := float(_project(pd, ti)[0])
		var ahead := fposmod(ps - s, track_len)
		if ahead > 2.0 and ahead < 14.0 and Rng.chance(acc):
			target = pd
	var h := float(k["h"])
	var fwd := Vector2(-sin(h), -cos(h))
	var to := (target - p).normalized()
	var ang := fwd.angle_to(to)
	# angle_to positivo = alvo a direita (plano XZ visto de cima, z para a camera)
	var steer := clampf(ang * 2.4, -1.0, 1.0)
	# curva fechada a frente: alivia o acelerador
	var res2 := _at_s(s + look + 6.0)
	var t1 := _tangent(int(pr[1]))
	var t2 := _tangent(int(res2[1]))
	var sharp := absf(t1.angle_to(t2))
	var gas := true
	if sharp > [0.9, 1.1, 1.3][clampi(lvl, 0, 2)] and spd > 7.0:
		gas = false
	if float(ai_lift[i]) > 0.0:
		ai_lift[i] = float(ai_lift[i]) - delta
		gas = false
	ai_input[i] = {"axis": Vector2(steer, 0.0), "a": gas}


func _compute_placements() -> Array:
	return places_from_finish()


func score_text(i: int) -> String:
	if i in finish_order:
		return Loc.t("%s lugar!") % Loc.ordinal(finish_order.find(i) + 1)
	return Loc.t("Volta %d%%") % int(100.0 * float(scores[i]) / maxf(1.0, track_len))
