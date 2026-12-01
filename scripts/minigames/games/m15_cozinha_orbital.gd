extends MinigameBase
## m15 Cozinha Orbital (2x2): cada dupla tem metade da cozinha da estacao. Um pedido de 3 (depois 4)
## ingredientes flutua sobre a bancada da equipe. Pegue ingredientes nos dispensers (A) e entregue na
## bancada (A). Ingrediente errado vai para o lixo. Pedido completo = 1 ponto e vem o proximo.
## As duas equipes recebem a mesma sequencia de pedidos. Mais pedidos em 50 s vence.

const Kit := preload("res://scripts/minigames/games/duo_kit.gd")

const ING_NAMES := ["Pão", "Tomate", "Queijo", "Alface", "Uva-cometa"]
const ING_COLS := [Color("#E8C27A"), Color("#FF4A5A"), Color("#FFC83D"), Color("#2DBE6C"), Color("#8A4FFF")]
const ING_PATH := "res://assets/minigames/m15/m15_ing.glb"
const DISP_Z := -4.6
const STATION_Z := 2.6
const FLOOR_Y := 0.1

var held: Array = [-1, -1, -1, -1]
var held_node: Array = [null, null, null, null]
var orders: Array = []           # sequencia compartilhada de pedidos
var team_order: Array = [0, 0]   # indice do pedido atual de cada equipe
var plate: Array = [[], []]      # ingredientes ja na bancada
var order_icons: Array = [[], []]
var team_pts: Array = [0, 0]
var reach_t: Array = [0.0, 0.0]    # instante em que a equipe chegou ao placar atual (desempate)
var board_labels: Array = []
var ai_claim: Array = [-1, -1, -1, -1]
var _t := 0.0


func _init() -> void:
	time_limit = 50.0
	camera_pos = Vector3(0, 15.0, 11.5)
	camera_look = Vector3(0, 0, -0.2)


func _side(t: int) -> float:
	return -1.0 if t == 0 else 1.0


func _disp_pos(t: int, k: int) -> Vector3:
	return Vector3(_side(t) * (1.9 + k * 1.7), 0, DISP_Z)


func _station(t: int) -> Vector3:
	return Vector3(_side(t) * 5.2, 0, STATION_Z)


func _setup_scene() -> void:
	_t = 0.0
	held = [-1, -1, -1, -1]
	held_node = [null, null, null, null]
	team_order = [0, 0]
	plate = [[], []]
	order_icons = [[], []]
	team_pts = [0, 0]
	reach_t = [0.0, 0.0]
	ai_claim = [-1, -1, -1, -1]
	var we := make_environment(Color("#120F33"), Color("#4B3A8A"), Color("#120F33"), 1.15, 0.85)
	we.environment.glow_intensity = 0.7
	var level := load_prop("res://assets/minigames/m15/m15.glb")
	level.name = "Level"
	var fill := OmniLight3D.new()
	fill.position = Vector3(0, 6, 2)
	fill.omni_range = 18
	fill.light_energy = 0.8
	fill.light_color = Color("#FFE9D0")
	arena.add_child(fill)
	var floor := StaticBody3D.new()
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = Vector3(24, 0.4, 16)
	cs.shape = bs
	cs.position = Vector3(0, FLOOR_Y - 0.2, 0)
	floor.add_child(cs)
	arena.add_child(floor)
	Fx.ambient(arena, "sparkles", Vector3(0, 0, -2))
	# sequencia de pedidos (mesma para as duas equipes)
	orders.clear()
	for n in 30:
		var size := 3 if n < 4 else 4
		var pool := [0, 1, 2, 3, 4]
		pool = Rng.shuffle(pool)
		var o: Array = pool.slice(0, size)
		orders.append(o)
	# placar no quadro do fundo
	board_labels.clear()
	for t in 2:
		var l := Kit.label3d("0", 120, team_color(t).lightened(0.25), Color("#1B1F4A"))
		l.billboard = BaseMaterial3D.BILLBOARD_DISABLED
		l.no_depth_test = false
		l.position = Vector3(_side(t) * 1.2, 3.2, -5.7)
		arena.add_child(l)
		board_labels.append(l)
	var vs := Kit.label3d("x", 80, Color("#FFF6E5"), Color("#1B1F4A"))
	vs.billboard = BaseMaterial3D.BILLBOARD_DISABLED
	vs.no_depth_test = false
	vs.position = Vector3(0, 3.2, -5.7)
	arena.add_child(vs)
	var slot := {0: 0, 1: 0}
	for i in participants:
		var t := int(teams[int(i)])
		var k: int = slot[t]
		slot[t] = k + 1
		var av := spawn_avatar(int(i), Vector3(_side(t) * (3.2 + k * 3.6), FLOOR_Y + 0.05, 0.0), Vector3(0, 0, -1))
		av.speed = 5.8
	for t in 2:
		_show_order(t)


func _ing_node(k: int) -> Node3D:
	return Kit.extract(ING_PATH, "ing_%d" % k)


func _cur_order(t: int) -> Array:
	return orders[int(team_order[t]) % orders.size()]


func _needed(t: int) -> Array:
	var need: Array = _cur_order(t).duplicate()
	for k in plate[t]:
		need.erase(k)
	return need


func _show_order(t: int) -> void:
	for n in order_icons[t]:
		if is_instance_valid(n):
			(n as Node3D).queue_free()
	order_icons[t] = []
	plate[t] = []
	var o := _cur_order(t)
	var st := _station(t)
	for j in o.size():
		var n := _ing_node(int(o[j]))
		arena.add_child(n)
		var x := (j - (o.size() - 1) * 0.5) * 0.9
		n.position = st + Vector3(x * 1.3, 2.6, 0)
		n.scale = Vector3.ONE * 0.01
		n.set_meta("k", int(o[j]))
		n.set_meta("placed", false)
		n.set_meta("home", n.position)
		var tw := n.create_tween()
		tw.tween_property(n, "scale", Vector3.ONE * 1.6, 0.35).set_delay(j * 0.08).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		order_icons[t].append(n)


# ------------------------------------------------------------ jogo
func _play_process(delta: float) -> void:
	_t += delta
	for t in 2:
		(board_labels[t] as Label3D).text = str(int(team_pts[t]))
		for n in order_icons[t]:
			var nd := n as Node3D
			if not is_instance_valid(nd) or bool(nd.get_meta("placed")):
				continue
			var home: Vector3 = nd.get_meta("home")
			nd.position = home + Vector3(0, sin(_t * 3.0 + home.x) * 0.1, 0)
			nd.rotation.y = _t * 1.5
	for i in participants:
		var idx := int(i)
		var av: MinigameAvatar = avatars[idx]
		var t := int(teams[idx])
		if just(idx, "a"):
			_action(idx)
		av.drive(move_dir(idx), delta)
		_confine(av, t)
		var hn: Node3D = held_node[idx]
		if hn and is_instance_valid(hn):
			hn.global_position = hn.global_position.lerp(av.global_position + Vector3(0, 1.55 + sin(_t * 6.0) * 0.05, 0), 1.0 - exp(-18.0 * delta))
			hn.rotation.y += delta * 2.0


func _confine(av: MinigameAvatar, t: int) -> void:
	var p := av.global_position
	var s := _side(t)
	if s < 0:
		p.x = clampf(p.x, -10.2, -0.95)
	else:
		p.x = clampf(p.x, 0.95, 10.2)
	p.z = clampf(p.z, -3.75, 6.2)
	# bancada de montagem e forno sao solidos
	var st := _station(t)
	var d := Vector3(p.x - st.x, 0, p.z - st.z)
	if d.length() < 1.45:
		var nrm := d.normalized() if d.length() > 0.01 else Vector3.BACK
		p.x = st.x + nrm.x * 1.45
		p.z = st.z + nrm.z * 1.45
	av.global_position = p


func _near_dispenser(i: int) -> int:
	var av: MinigameAvatar = avatars[i]
	var t := int(teams[i])
	var best := -1
	var best_d := 1.35
	for k in 5:
		var dp := _disp_pos(t, k) + Vector3(0, 0, 0.85)
		var d := Vector2(av.global_position.x - dp.x, av.global_position.z - dp.z).length()
		if d < best_d:
			best_d = d
			best = k
	return best


func _near_station(i: int) -> bool:
	var av: MinigameAvatar = avatars[i]
	var st := _station(int(teams[i]))
	return Vector2(av.global_position.x - st.x, av.global_position.z - st.z).length() < 2.0


func _action(i: int) -> void:
	var av: MinigameAvatar = avatars[i]
	var t := int(teams[i])
	if int(held[i]) >= 0 and _near_station(i):
		_deliver(i, t)
		return
	var k := _near_dispenser(i)
	if k >= 0:
		if int(held[i]) >= 0:
			_drop_held(i, false)
		held[i] = k
		var n := _ing_node(k)
		arena.add_child(n)
		n.global_position = _disp_pos(t, k) + Vector3(0, 1.0, 0)
		held_node[i] = n
		Fx.squash(n, 0.4, 0.3)
		Audio.sfx("pop", 1.0 + k * 0.08)
		av.model.play_once("jump", "idle")
		return
	if int(held[i]) >= 0:
		Audio.sfx("ui_cancel", 1.0, -8.0)


func _drop_held(i: int, poof: bool) -> void:
	var n: Node3D = held_node[i]
	if n and is_instance_valid(n):
		if poof:
			Fx.spawn(arena, "smoke", n.global_position)
		n.queue_free()
	held_node[i] = null
	held[i] = -1


func _deliver(i: int, t: int) -> void:
	var k := int(held[i])
	var av: MinigameAvatar = avatars[i]
	var need := _needed(t)
	if not (k in need):
		Audio.sfx("wrong")
		Kit.popup(arena, Loc.t("Errado!"), av.global_position + Vector3(0, 2.2, 0), Color("#FF8A5B"), 60)
		av.model.play_once("hit", "idle")
		_drop_held(i, true)
		return
	plate[t].append(k)
	var n: Node3D = held_node[i]
	held_node[i] = null
	held[i] = -1
	if n and is_instance_valid(n):
		n.queue_free()
	# o icone do pedido desce para o prato
	var st := _station(t)
	for ic in order_icons[t]:
		var nd := ic as Node3D
		if is_instance_valid(nd) and not bool(nd.get_meta("placed")) and int(nd.get_meta("k")) == k:
			nd.set_meta("placed", true)
			var slot: int = plate[t].size() - 1
			var a: float = slot * TAU / maxf(1, _cur_order(t).size())
			var tw := nd.create_tween()
			tw.tween_property(nd, "position", st + Vector3(cos(a) * 0.4, 1.02, sin(a) * 0.4), 0.25).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
			tw.tween_callback(func() -> void: Fx.squash(nd, 0.3, 0.25))
			break
	Audio.sfx("correct", 1.0 + plate[t].size() * 0.06)
	Fx.spawn(arena, "sparkle", st + Vector3(0, 1.3, 0), 0.7)
	if _needed(t).is_empty():
		_complete(t)


func _complete(t: int) -> void:
	team_pts[t] = int(team_pts[t]) + 1
	reach_t[t] = _t
	for i in participants:
		if int(teams[int(i)]) == t:
			scores[int(i)] = float(team_pts[t])
			(avatars[int(i)] as MinigameAvatar).model.play_once("celebrate", "idle")
	var st := _station(t)
	Audio.sfx("cook")
	Audio.sfx("coin_gain", 1.1, -4.0)
	Fx.spawn(arena, "confetti", st + Vector3(0, 1.5, 0), 0.5)
	Kit.popup(arena, Loc.t("Pedido pronto!"), st + Vector3(0, 3.2, 0), team_color(t).lightened(0.25), 64)
	Fx.squash(board_labels[t], 0.4, 0.4)
	var old: Array = order_icons[t]
	for ic in old:
		var nd := ic as Node3D
		if is_instance_valid(nd):
			var tw := nd.create_tween()
			tw.tween_property(nd, "position", nd.position + Vector3(0, 3.0, -2.0), 0.4).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
			tw.parallel().tween_property(nd, "scale", Vector3.ONE * 0.05, 0.4)
			tw.tween_callback(nd.queue_free)
	order_icons[t] = []
	team_order[t] = int(team_order[t]) + 1
	_show_order(t)


# ------------------------------------------------------------ IA
func _ai_think(i: int, delta: float) -> void:
	if not ai_tick(i, delta):
		return
	var av: MinigameAvatar = avatars[i]
	var t := int(teams[i])
	var need := _needed(t)
	# o que os parceiros ja estao trazendo
	var claimed: Array = []
	for j in teammates(i):
		if int(held[j]) >= 0:
			claimed.append(int(held[j]))
		elif is_ai(j) and int(ai_claim[j]) >= 0:
			claimed.append(int(ai_claim[j]))
	var free_need: Array = need.duplicate()
	for c in claimed:
		free_need.erase(c)
	var target := Vector3.ZERO
	var press := false
	if int(held[i]) >= 0:
		var hk := int(held[i])
		if hk in need and (hk in free_need or claimed.count(hk) < need.count(hk) + 0):
			ai_claim[i] = hk
			target = _station(t) + Vector3(_side(t) * -1.6, 0, 0)
			press = _near_station(i)
		else:
			# nao serve mais: troca no dispenser de algo que falta (ou descarta na bancada)
			var want := int(free_need[0]) if not free_need.is_empty() else -1
			if want < 0:
				target = _station(t) + Vector3(_side(t) * -1.6, 0, 0)
				press = _near_station(i)
			else:
				ai_claim[i] = want
				target = _disp_pos(t, want) + Vector3(0, 0, 0.9)
				press = _near_dispenser(i) == want
	else:
		var want2 := int(ai_claim[i])
		if not (want2 in free_need):
			want2 = -1
			# escolhe o ingrediente livre mais perto
			var best_d := 1e9
			for k in free_need:
				var d := av.global_position.distance_to(_disp_pos(t, int(k)))
				if d < best_d:
					best_d = d
					want2 = int(k)
		ai_claim[i] = want2
		if want2 < 0:
			target = _station(t) + Vector3(_side(t) * -2.0, 0, 1.0)
		else:
			target = _disp_pos(t, want2) + Vector3(0, 0, 0.9)
			var nd := _near_dispenser(i)
			press = nd >= 0 and (nd == want2 or (randf() > ai_accuracy(i) and absi(nd - want2) == 1))
	var to := target - av.global_position
	to.y = 0
	var ax := Vector2.ZERO
	if to.length() > 0.3:
		ax = dir_to_axis(to) * clampf(to.length() * 1.2, 0.35, 1.0)
		if randf() > ai_accuracy(i):
			ax = ax.rotated(randf_range(-0.8, 0.8))
	ai_input[i] = {"axis": ax, "a": press and randf() < 0.5 + ai_accuracy(i) * 0.5}


# ------------------------------------------------------------ resultado
func _compute_placements() -> Array:
	if int(team_pts[0]) == int(team_pts[1]):
		# desempate: mais ingredientes no pedido atual; depois, quem chegou primeiro ao placar
		var p0: int = plate[0].size()
		var p1: int = plate[1].size()
		if p0 != p1:
			Kit.popup(arena, Loc.t("Desempate: pedido mais adiantado!"), cam.global_position + cam.global_transform.basis.z * -8.0, Color("#FFE94A"), 80)
			return team_places(0 if p0 > p1 else 1)
		if int(team_pts[0]) == 0 or is_equal_approx(float(reach_t[0]), float(reach_t[1])):
			return team_places(-1)
		Kit.popup(arena, Loc.t("Desempate: chegou primeiro!"), cam.global_position + cam.global_transform.basis.z * -8.0, Color("#FFE94A"), 80)
		return team_places(0 if float(reach_t[0]) < float(reach_t[1]) else 1)
	return team_places(0 if int(team_pts[0]) > int(team_pts[1]) else 1)


func score_text(i: int) -> String:
	var t := clampi(int(teams[i]), 0, 1)
	return Kit.versus(int(team_pts[t]), int(team_pts[1 - t]), Loc.t("Pedidos"))
