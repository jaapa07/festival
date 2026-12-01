extends BoardRules
## Arquipelago de Coral: a mare alterna a cada 2 rodadas (aviso no comeco da rodada anterior).
## Mare baixa (flag "low_tide"): bancos de areia abrem atalhos entre as ilhas (arestas "low_tide|key")
## e a agua do diorama (no "water_sea", origem no fundo do mar) desce visivelmente.
## O Cristal muda de ilha quando a mare vira, SE ninguem comprou Cristal na rodada que acabou de
## terminar. Deteccao: guardamos o total de Cristais da mesa no inicio de cada rodada; se o total
## nao subiu desde o inicio da rodada anterior, o Cristal "foi levado pela mare" para um ponto de
## outra ilha (tag isle_a/isle_b/isle_c/isle_d do ponto).
## Casas de Evento: garrafa com mensagem, perola (melhor na mare baixa), caranguejo ladrao,
## carona de cavalo-marinho.

const SEA_DEPTH := 1.68        # altura da caixa de agua (fundo -> superficie), em metros
const TIDE_DROP := 0.5         # quanto a agua desce na mare baixa
const ISLES := ["isle_a", "isle_b", "isle_c", "isle_d", "islet"]
const ISLE_NAMES := {"isle_a": "Praia do Sol", "isle_b": "Ilha das Palmeiras", "isle_c": "Ilha da Cachoeira", "isle_d": "Rochedo do Farol", "islet": "Ilhota do Coral"}

var _last_total := 0           # total de cristais no inicio da rodada anterior
var _fish: Array = []
var _t := 0.0


func setup(session: BoardSession) -> void:
	super.setup(session)
	flags["low_tide"] = false
	_last_total = _total_crystals()
	if Game.headless_sim:
		set_process(false)
	else:
		_collect_fish()
	refresh_visuals(true)


func intro_text() -> String:
	return Loc.t("No Arquipélago de Coral a [b]maré[/b] vira a cada 2 rodadas! Na maré baixa surgem [b]bancos de areia[/b] que ligam as ilhas. E cuidado: quando a maré vira, o Cristal que ninguém comprou é levado para [b]outra ilha[/b]!")


func _total_crystals() -> int:
	var t := 0
	for p in Game.players:
		t += p.crystals
	return t


func _tide_soon() -> bool:
	# a mare vira no comeco das rodadas impares (3, 5, 7...)
	return s != null and s.current_round >= 2 and s.current_round % 2 == 0


func on_round_start(r: int) -> void:
	var total := _total_crystals()
	if r > 1 and r % 2 == 0:
		var low: bool = flags.get("low_tide", false)
		await s.hud.say("confete", Loc.t("Atenção! No começo da próxima rodada a maré vai %s! %s Se ninguém comprar o Cristal nesta rodada, ele muda de ilha.") % [
			Loc.t("[b]subir[/b]") if low else Loc.t("[b]baixar[/b]"),
			Loc.t("Os bancos de areia vão sumir de novo.") if low else Loc.t("Bancos de areia vão abrir atalhos entre as ilhas.")], 1.0)
	if r > 1 and r % 2 == 1:
		flags["low_tide"] = not bool(flags.get("low_tide", false))
		await _announce_tide()
		if total <= _last_total:
			await _crystal_drifts()
	_last_total = total


func _announce_tide() -> void:
	var low: bool = flags["low_tide"]
	if Game.headless_sim:
		refresh_visuals(true)
		return
	Audio.sfx("splash")
	s.cam_rig.look_at_point(Vector3(0, 0, 0))
	await s.wait(0.5)
	refresh_visuals(false)
	for k in 4:
		Fx.spawn(s.world, "splash", Vector3(randf_range(-6, 6), 0.0, randf_range(-6, 6)), 1.4)
	await s.wait(1.8)
	if low:
		await s.hud.say("confete", Loc.t("A maré [b]baixou[/b]! Os bancos de areia apareceram: dá para cruzar da Praia até a Ilhota e da Ilhota até a escadaria da Cachoeira!"), 0.8)
	else:
		await s.hud.say("confete", Loc.t("A maré [b]subiu[/b]! Os bancos de areia afundaram. Só as pontes de corda ligam as ilhas agora."), 0.8)


func _isle_of(nid: String) -> String:
	for t in ISLES:
		if s.graph.has_tag(nid, t):
			return t
	return ""


func _crystal_drifts() -> void:
	var here := _isle_of(s.crystal_spot)
	var opts: Array = []
	for c in s.graph.crystal_spots:
		var cs := str(c)
		if s.graph.has_tag(cs, "temp_crystal"):
			continue
		if _isle_of(cs) != here and cs != s.crystal_spot:
			opts.append(cs)
	if opts.is_empty():
		return
	var nxt: String = Rng.pick(opts)
	await s.hud.say("confete", Loc.t("Ninguém comprou o Cristal... e a maré o levou para a [b]%s[/b]!") % Loc.t(ISLE_NAMES.get(_isle_of(nxt), Loc.t("outra ilha"))), 0.8)
	await s._place_crystal(nxt)
	if not Game.headless_sim and s.turn_player >= 0:
		s.cam_rig.follow(s.pawns[s.turn_player])


func on_event_space(p: PlayerState) -> void:
	var low: bool = flags.get("low_tide", false)
	match Rng.range_i(0, 3):
		0:
			await s.hud.say("confete", Loc.t("Uma [b]garrafa com mensagem[/b] encalhou aos pés de %s: \"Bom proveito!\" — e 6 moedas dentro!") % p.display_name(), 1.0)
			s.give_coins(p, 6)
		1:
			var amt := 8 if low else 4
			await s.hud.say("confete", Loc.t("%s achou uma [b]ostra com pérola[/b]! %s") % [p.display_name(), Loc.t("Com a maré baixa ela estava à vista: +8 moedas!") if low else Loc.t("+4 moedas (na maré baixa valem mais!)")], 1.0)
			s.give_coins(p, amt)
		2:
			await s.hud.say("confete", Loc.t("Um [b]caranguejo espertinho[/b] beliscou a bolsa de %s e fugiu com 4 moedas!") % p.display_name(), 1.0)
			await s.take_coins(p, 4)
		3:
			await s.hud.say("confete", Loc.t("Um [b]cavalo-marinho[/b] oferece carona! %s avança 2 casas.") % p.display_name(), 1.0)
			if not Game.headless_sim:
				Audio.sfx("bubble")
				Fx.spawn(s.world, "splash", s.pawns[p.index].global_position)
			await s.move(p, 2)
			await s.land(p)


func ai_node_value(_p: PlayerState, nid: String) -> float:
	if not s.graph.has_tag(nid, "tide_fork"):
		return 0.0
	var low: bool = flags.get("low_tide", false)
	# parar antes de um banco de areia vale a pena se ele estara aberto no proximo turno
	var open_next := low != _tide_soon()
	return 2.0 if open_next else 0.0


func refresh_visuals(instant: bool = false) -> void:
	if s == null or s.env_root == null or not s.env_root.has_method("find"):
		return
	var low: bool = flags.get("low_tide", false)
	var sy := (SEA_DEPTH - TIDE_DROP) / SEA_DEPTH if low else 1.0
	for n in s.env_root.find("water_sea"):
		var w := n as Node3D
		if instant:
			w.scale.y = sy
		else:
			var tw := w.create_tween()
			tw.tween_property(w, "scale:y", sy, 1.8).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	if s.env_root.get("water_mat") != null:
		var wm: ShaderMaterial = s.env_root.get("water_mat")
		wm.set_shader_parameter("alpha", 0.78)
		if low:
			wm.set_shader_parameter("deep", Color("#27B9D2"))
			wm.set_shader_parameter("shallow", Color("#7CF6E8"))
		else:
			wm.set_shader_parameter("deep", Color("#0E9FC6"))
			wm.set_shader_parameter("shallow", Color("#47F0E2"))
	# casas dos bancos de areia: afundam um pouco quando a mare esta alta
	for nid in s.tiles:
		if not s.graph.has_tag(nid, "sand"):
			continue
		var tile: Node3D = s.tiles[nid]
		var y := s.graph.pos(nid).y - (0.0 if low else 0.08)
		if instant:
			tile.position.y = y
		else:
			tile.create_tween().tween_property(tile, "position:y", y, 1.6)


# ---------------------------------------------------------------- peixes saltando
func _collect_fish() -> void:
	if s.env_root == null or not s.env_root.has_method("find"):
		return
	var i := 0
	for n in s.env_root.find("dyn_fish"):
		var f := n as Node3D
		_fish.append({"n": f, "base": f.position, "rot": f.rotation, "fwd": f.transform.basis.x.normalized(), "period": 4.2 + i * 0.9, "off": i * 1.7, "jumping": false})
		i += 1


func _process(delta: float) -> void:
	_t += delta
	for d in _fish:
		var f: Node3D = d["n"]
		if not is_instance_valid(f):
			continue
		var per: float = d["period"]
		var tm := fmod(_t + float(d["off"]), per)
		var base: Vector3 = d["base"]
		var water_y := -TIDE_DROP if flags.get("low_tide", false) else 0.0
		if tm < 1.2:
			var u := tm / 1.2
			if not d["jumping"]:
				d["jumping"] = true
				Fx.spawn(s.world, "splash", base + Vector3(0, water_y, 0), 0.6)
			var fwd: Vector3 = d["fwd"]
			f.position = base + fwd * (u - 0.5) * 2.4 + Vector3(0, water_y - 0.5 + sin(u * PI) * 1.9, 0)
			var r: Vector3 = d["rot"]
			f.rotation = Vector3(r.x, r.y, r.z + cos(u * PI) * 1.0)
		else:
			d["jumping"] = false
			f.position = base + Vector3(0, water_y - 0.9, 0)


func snapshot() -> Dictionary:
	return {"flags": flags.duplicate(), "last_total": _last_total}


func restore(d: Dictionary) -> void:
	flags = d.get("flags", {"low_tide": false}).duplicate()
	if not flags.has("low_tide"):
		flags["low_tide"] = false
	_last_total = int(d.get("last_total", _total_crystals()))
	refresh_visuals(true)
