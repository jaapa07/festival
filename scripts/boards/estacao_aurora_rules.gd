extends BoardRules
## Estacao Aurora: uma ferrovia contorna o tabuleiro com 4 estacoes (st_1 sul, st_2 leste,
## st_3 norte, st_4 oeste). Ao PASSAR por uma estacao, um bilhete de 5 moedas leva o jogador ate a
## PROXIMA estacao da linha atual (o trem anda de verdade pelos trilhos).
## A cada 2 rodadas os vagoes mudam de ordem e a linha muda (anunciado 1 rodada antes):
##   Linha Verde  : sul -> leste -> norte -> oeste (sentido do tabuleiro)
##   Linha Roxa   : sul -> oeste -> norte -> leste (contramao: volta para tras!)
##   Expresso Dourado: sul -> norte -> leste -> oeste (cruza o mapa)
## Com a aurora roxa o gelo do lago amolece (flag "degelo") e a Travessia do Lago fecha.

const TICKET := 5
const LINES := [
	{"name": "Linha Verde", "order": [1, 2, 3, 4], "cars": ["g", "p", "y"], "aurora": "g", "color": "#3DFFB0", "dir": 1},
	{"name": "Linha Roxa", "order": [1, 4, 3, 2], "cars": ["p", "y", "g"], "aurora": "p", "color": "#C08CFF", "dir": -1},
	{"name": "Expresso Dourado", "order": [1, 3, 2, 4], "cars": ["y", "g", "p"], "aurora": "y", "color": "#FFD45A", "dir": 0},
]
const ST_NAMES := {1: "Estação Sul", 2: "Estação Leste", 3: "Estação Norte", 4: "Estação Oeste"}
const ST_SHORT := {1: "Sul", 2: "Leste", 3: "Norte", 4: "Oeste"}

var line := 0
var train_at := ""            # no da estacao onde o trem esta parado
var _st_of := {}              # node id -> numero da estacao (1..4)
var _node_of := {}            # numero -> node id
var _rail: Array[Vector3] = []
var _cum: Array[float] = []
var _rail_len := 0.0


func setup(session: BoardSession) -> void:
	super.setup(session)
	for nid in s.graph.of_type("station"):
		for i in range(1, 5):
			if s.graph.has_tag(nid, "st_%d" % i):
				_st_of[nid] = i
				_node_of[i] = nid
	for q in s.graph.meta.get("rail_path", []):
		_rail.append(Vector3(float(q[0]), float(q[1]), float(q[2])))
	_cum.clear()
	var acc := 0.0
	for i in _rail.size():
		_cum.append(acc)
		acc += _rail[i].distance_to(_rail[(i + 1) % _rail.size()])
	_rail_len = acc
	line = 0
	train_at = str(_node_of.get(1, ""))
	flags["degelo"] = false


func intro_text() -> String:
	return Loc.t("Todos a bordo! Ao passar por uma [b]estação[/b], um bilhete de %d moedas leva você até a [b]próxima estação da linha[/b]. A cada 2 rodadas os vagões trocam de ordem e a linha muda — e quando a aurora fica roxa, o gelo do lago amolece e a travessia fecha!") % TICKET


static func line_for_round(r: int) -> int:
	return ((maxi(r, 1) - 1) >> 1) % LINES.size()


func next_station(nid: String) -> String:
	var order: Array = LINES[line]["order"]
	var i := order.find(int(_st_of.get(nid, 0)))
	if i < 0:
		return ""
	return str(_node_of.get(int(order[(i + 1) % order.size()]), ""))


# ================================================================ rodadas
func on_round_start(r: int) -> void:
	var want := line_for_round(r)
	if want != line:
		line = want
		flags["degelo"] = LINES[line]["aurora"] == "p"
		await _announce_line()
	else:
		flags["degelo"] = LINES[line]["aurora"] == "p"
		refresh_visuals(r <= 1)
	# aviso 1 rodada antes da troca
	var nxt := line_for_round(r + 1)
	if nxt != line and r + 1 <= Game.rounds:
		var lake_msg := ""
		if LINES[nxt]["aurora"] == "p":
			lake_msg = Loc.t(" A aurora vai ficar roxa: a [b]Travessia do Lago vai fechar[/b]!")
		elif LINES[line]["aurora"] == "p":
			lake_msg = Loc.t(" O gelo do lago vai firmar de novo e a travessia reabre.")
		await _say(Loc.t("Atenção, passageiros! Na próxima rodada os vagões trocam de ordem e entra a [b]%s[/b] (%s).%s") % [Loc.t(LINES[nxt]["name"]), _route_text(nxt), lake_msg])


func _route_text(li: int) -> String:
	var names: Array = []
	for st in LINES[li]["order"]:
		names.append(Loc.t(ST_SHORT[int(st)]))
	names.append(names[0])
	return " > ".join(names)


func _say(text: String) -> void:
	if Game.headless_sim:
		return
	await s.hud.say("confete", text, 1.0)


func _announce_line() -> void:
	if Game.headless_sim:
		refresh_visuals(true)
		return
	Audio.sfx("train")
	s.cam_rig.look_at_point(_rail_point(_cum_of(train_at)))
	await s.wait(0.5)
	refresh_visuals(false)
	await s.hud.banner(Loc.t(LINES[line]["name"]), Color(str(LINES[line]["color"])), 1.0)
	var lake_msg := Loc.t(" O gelo do lago amoleceu: a travessia está [b]fechada[/b].") if flags["degelo"] else ""
	await s.hud.say("confete", Loc.t("Os vagões trocaram de ordem! Agora vale a [b]%s[/b]: %s.%s") % [Loc.t(LINES[line]["name"]), _route_text(line), lake_msg], 1.0)


# ================================================================ trem
func on_pass(p: PlayerState, nid: String) -> bool:
	if s.graph.type_of(nid) != "station" or not _st_of.has(nid):
		return false
	var dest := next_station(nid)
	if dest == "" or dest == nid or p.coins < TICKET:
		return false
	var want_ai := false
	if p.is_ai:
		var d: Dictionary = s.graph.distances_to(s.crystal_spot, s.flags_for(p))
		var gain := float(d.get(nid, 99)) - float(d.get(dest, 99))
		var reserve := s.crystal_price() if p.ai_level >= 1 else 0
		want_ai = gain >= 4.0 and (p.coins - TICKET >= reserve or p.ai_level == 0 or gain >= 10.0)
	var title := Loc.t("Bilhete de trem (%s) até a %s por %d moedas?") % [Loc.t(LINES[line]["name"]), Loc.t(ST_NAMES[int(_st_of[dest])]), TICKET]
	var c: int = await s.hud.choose(p.index, title, [Loc.t("Sim, embarcar!"), Loc.t("Não, sigo a pé")], 0 if want_ai else 1)
	if c != 0:
		return false
	Economy.spend(p, TICKET)
	if not Game.headless_sim:
		s.hud.refresh()
		await _ride(p, nid, dest)
	train_at = dest
	p.space_id = dest
	return false


func _cum_of(nid: String) -> float:
	var stops: Dictionary = s.graph.meta.get("rail_stops", {})
	var i := int(stops.get(nid, 0))
	return _cum[i] if i < _cum.size() else 0.0


func _rail_point(d: float) -> Vector3:
	if _rail.is_empty():
		return Vector3.ZERO
	d = fposmod(d, _rail_len)
	var lo := 0
	var hi := _cum.size() - 1
	while lo < hi:
		var mid := (lo + hi + 1) >> 1
		if _cum[mid] <= d:
			lo = mid
		else:
			hi = mid - 1
	var a := _rail[lo]
	var b := _rail[(lo + 1) % _rail.size()]
	var seg := a.distance_to(b)
	return a.lerp(b, clampf((d - _cum[lo]) / maxf(seg, 0.001), 0.0, 1.0))


func _travel_dir(from_d: float, to_d: float) -> int:
	var dir := int(LINES[line]["dir"])
	if dir != 0:
		return dir
	var fwd := fposmod(to_d - from_d, _rail_len)
	return 1 if fwd <= _rail_len - fwd else -1


## Posiciona locomotiva e vagoes (na ordem da linha) com a frente em "d" andando no sentido dir.
func _place_train(d: float, dir: int) -> void:
	var loco := _first("dyn_train")
	if loco == null:
		return
	_orient(loco, d, dir)
	var cars: Array = LINES[line]["cars"]
	for k in cars.size():
		var car := _first("dyn_car_" + str(cars[k]))
		if car:
			_orient(car, d - dir * (1.45 + k * 1.25), dir)


func _orient(n: Node3D, d: float, dir: int) -> void:
	var p := _rail_point(d)
	var ahead := _rail_point(d + dir * 0.4)
	n.global_position = p
	var v := ahead - p
	if v.length() > 0.001:
		n.rotation = Vector3(0, atan2(-v.z, v.x), 0)


func _ride(p: PlayerState, from_nid: String, to_nid: String) -> void:
	var pw: Pawn = s.pawns[p.index]
	var d_from := _cum_of(from_nid)
	var d_to := _cum_of(to_nid)
	var dir := _travel_dir(d_from, d_to)
	# o trem chega a estacao (se estiver em outra)
	if train_at != from_nid:
		var d_was := _cum_of(train_at)
		var dir0 := _travel_dir(d_was, d_from)
		var dist0 := fposmod((d_from - d_was) * dir0, _rail_len)
		s.cam_rig.look_at_point(_rail_point(d_from))
		Audio.sfx("train")
		var tw0 := s.create_tween()
		tw0.tween_method(func(t: float) -> void: _place_train(d_was + dir0 * dist0 * t, dir0), 0.0, 1.0, clampf(dist0 / 14.0, 0.8, 2.2)).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
		await tw0.finished
	_place_train(d_from, dir)
	Audio.sfx("whistle")
	var cars: Array = LINES[line]["cars"]
	var seat := _first("dyn_car_" + str(cars[0]))
	if seat:
		await pw.hop_to(seat.global_position + Vector3(0, 1.15, 0), 0.35)
	var dist := fposmod((d_to - d_from) * dir, _rail_len)
	var dur := clampf(dist / 9.0, 1.6, 4.5)
	Audio.sfx("train")
	var tw := s.create_tween()
	tw.tween_method(func(t: float) -> void:
		var d := d_from + dir * dist * t
		_place_train(d, dir)
		if seat:
			pw.global_position = seat.global_position + Vector3(0, 1.15, 0)
		s.cam_rig.target_pos = pw.global_position, 0.0, 1.0, dur).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	await tw.finished
	Audio.sfx("whistle")
	if not Game.headless_sim:
		Fx.spawn(s.world, "smoke", _rail_point(d_to) + Vector3(0, 1.6, 0), 0.8)
	await pw.hop_to(s.graph.pos(to_nid) + Vector3(0, 0.1, 0), 0.35)
	pw.land()


# ================================================================ visuais
func _first(prefix: String) -> Node3D:
	if s == null or s.env_root == null or not s.env_root.has_method("find"):
		return null
	var arr: Array = s.env_root.find(prefix)
	return arr[0] as Node3D if not arr.is_empty() else null


func refresh_visuals(instant: bool = false) -> void:
	if s == null:
		return
	var thaw: bool = flags.get("degelo", false)
	if s.env_root != null and s.env_root.has_method("find"):
		# aurora da cor da linha
		for tag in ["g", "p", "y"]:
			for n in s.env_root.find("drift_aurora_" + tag):
				var node := n as Node3D
				var on: bool = LINES[line]["aurora"] == tag
				if instant or Game.headless_sim:
					node.visible = on
				elif on and not node.visible:
					node.visible = true
					node.scale = Vector3(1, 0.05, 1)
					node.create_tween().tween_property(node, "scale", Vector3.ONE, 1.4).set_trans(Tween.TRANS_SINE)
				elif not on and node.visible:
					var tw := node.create_tween()
					tw.tween_property(node, "scale", Vector3(1, 0.05, 1), 0.8)
					tw.tween_callback(func() -> void: node.visible = false)
		# gelo do lago
		for n in s.env_root.find("dyn_icesheet_"):
			var ice := n as Node3D
			var target := Vector3.ONE * (0.25 if thaw else 1.0)
			if instant:
				ice.scale = target
				ice.visible = not thaw
			else:
				ice.visible = true
				var tw2 := ice.create_tween()
				tw2.tween_property(ice, "scale", target, 1.0).set_trans(Tween.TRANS_SINE)
				if thaw:
					tw2.tween_callback(func() -> void: ice.visible = false)
		for n in s.env_root.find("dyn_floe_"):
			var fl := n as Node3D
			if not fl.has_meta("base_y"):
				fl.set_meta("base_y", fl.position.y)
			var y: float = float(fl.get_meta("base_y")) - (0.16 if thaw else 0.0)
			if instant:
				fl.position.y = y
			else:
				fl.create_tween().tween_property(fl, "position:y", y, 0.9)
		# trem parado na estacao atual com os vagoes na ordem da linha
		if (instant or Game.headless_sim) and train_at != "":
			var dir0 := int(LINES[line]["dir"])
			_place_train(_cum_of(train_at), dir0 if dir0 != 0 else 1)
		elif train_at != "":
			_reorder_cars()
	for nid in s.tiles:
		var tile: Node3D = s.tiles[nid]
		tile.position.y = s.graph.pos(nid).y - (0.12 if thaw and s.graph.has_tag(nid, "on_ice") else 0.0)


func _reorder_cars() -> void:
	# vagoes saltam para a nova ordem
	var dir := int(LINES[line]["dir"])
	if dir == 0:
		dir = 1
	var d := _cum_of(train_at)
	var cars: Array = LINES[line]["cars"]
	for k in cars.size():
		var car := _first("dyn_car_" + str(cars[k]))
		if car == null:
			continue
		var p := _rail_point(d - dir * (1.45 + k * 1.25))
		var tw := car.create_tween()
		tw.tween_property(car, "global_position", p + Vector3(0, 1.2, 0), 0.35).set_trans(Tween.TRANS_SINE)
		tw.tween_property(car, "global_position", p, 0.35).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)
	var loco := _first("dyn_train")
	if loco:
		_orient(loco, d, dir)


# ================================================================ IA / estado
func ai_node_value(p: PlayerState, nid: String) -> float:
	var v := 0.0
	if s.graph.type_of(nid) == "station" and p.coins >= TICKET:
		v += 0.6
	# travessia do lago prestes a fechar
	if s.graph.has_tag(nid, "lake") and LINES[line_for_round(s.current_round + 1)]["aurora"] == "p":
		v -= 1.0
	return v


func snapshot() -> Dictionary:
	return {"flags": flags.duplicate(), "line": line, "train_at": train_at}


func restore(d: Dictionary) -> void:
	flags = d.get("flags", {"degelo": false}).duplicate()
	line = int(d.get("line", 0))
	train_at = str(d.get("train_at", _node_of.get(1, "")))
	refresh_visuals(true)
