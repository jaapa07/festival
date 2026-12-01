extends BoardRules
## Mercado Flutuante: 4 bancas disputaveis (nos "stall" com tags stall_0..3).
## Ao passar por uma banca o jogador pode investir 5 ou 10 moedas (ou nada). No fim da partida,
## quem mais investiu em cada banca ganha 1 Cristal (empate: todos os empatados ganham).
## Bandeira e placa de cada banca mudam para a cor do lider.
## Atalho: o Canal do Leilao (aresta "!barge|key") fecha quando a Barcaca Grande atravessa o canal
## (rodadas multiplas de 4), com aviso na rodada anterior.

const STALL_NAMES := ["Banca das Frutas", "Banca dos Peixes", "Banca das Lanternas", "Banca dos Doces"]
const STALL_COLORS := ["#FF4A5A", "#2F7BFF", "#E2338C", "#FFC83D"]
const BARGE_EVERY := 4
const BARGE_OUT := Vector3(14.0, 0.0, 0.0)

## investimentos: "0".."3" -> [moedas do jogador 0, 1, 2, 3]
var invest: Dictionary = {}
var _labels: Dictionary = {}
var _barge_base := Vector3.ZERO
var _barge_found := false


func setup(session: BoardSession) -> void:
	super.setup(session)
	flags["barge"] = false
	for i in 4:
		invest[str(i)] = [0, 0, 0, 0]


func intro_text() -> String:
	return Loc.t("Bem-vindos ao [b]Mercado Flutuante[/b]! Ao passar por uma das [b]4 bancas[/b] você pode investir moedas. No fim, quem mais investiu em cada banca ganha [b]1 Cristal[/b]! E fiquem de olho: de tempos em tempos a [b]Barcaça Grande[/b] fecha o Canal do Leilão.")


# ------------------------------------------------------------ rodadas e barcaca
func on_round_start(r: int) -> void:
	var want := r % BARGE_EVERY == 0
	if want != bool(flags.get("barge", false)):
		flags["barge"] = want
		await _announce_barge()
	elif r % BARGE_EVERY == BARGE_EVERY - 1:
		await s.hud.say("confete", Loc.t("Atenção! Na [b]próxima rodada[/b] a Barcaça Grande atravessa o canal e o [b]pontão do Canal do Leilão[/b] vai abrir para ela passar!"), 1.0)
	if r == Game.rounds - 1:
		await s.hud.say("confete", Loc.t("Últimas rodadas! É a hora de garantir a liderança nas bancas!"), 0.8)


func _announce_barge() -> void:
	if Game.headless_sim:
		return
	Audio.sfx("engine" if bool(flags["barge"]) else "splash")
	s.cam_rig.look_at_point(Vector3(3.0, 0.0, 4.4))
	await s.wait(0.4)
	refresh_visuals(false)
	await s.wait(2.4)
	if bool(flags["barge"]):
		await s.hud.say("confete", Loc.t("Lá vem a [b]Barcaça Grande[/b]! O pontão abriu e o Canal do Leilão fica fechado nesta rodada."), 0.8)
	else:
		await s.hud.say("confete", Loc.t("A barcaça seguiu viagem e o [b]Canal do Leilão[/b] está aberto de novo!"), 0.8)


# ------------------------------------------------------------ bancas
func stall_index(nid: String) -> int:
	if s.graph.type_of(nid) != "stall":
		return -1
	for i in 4:
		if s.graph.has_tag(nid, "stall_%d" % i):
			return i
	return -1


func leaders(i: int) -> Array:
	var arr: Array = invest.get(str(i), [0, 0, 0, 0])
	var best := 0
	for v in arr:
		best = maxi(best, int(v))
	var out: Array = []
	if best <= 0:
		return out
	for pi in arr.size():
		if int(arr[pi]) == best:
			out.append(pi)
	return out


func on_pass(p: PlayerState, nid: String) -> bool:
	var i := stall_index(nid)
	if i < 0:
		return false
	var arr: Array = invest[str(i)]
	var mine := int(arr[p.index])
	var top_other := 0
	for pi in arr.size():
		if pi != p.index:
			top_other = maxi(top_other, int(arr[pi]))
	if p.coins < 5:
		await s.hud.say("confete", Loc.t("A [b]%s[/b] aceita investimentos a partir de 5 moedas... quem sabe na próxima!") % Loc.t(STALL_NAMES[i]), 0.6)
		return false
	if not Game.headless_sim:
		s.cam_rig.look_at_point(s.graph.pos(nid))
	var opts := [Loc.t("Investir 5 moedas"), Loc.t("Investir 10 moedas"), Loc.t("Não investir")]
	var dis: Array = []
	if p.coins < 10:
		dis.append(1)
	var ai := _ai_choice(p, mine, top_other) if p.is_ai else 2
	var lead_txt := Loc.t("ninguém")
	var ld := leaders(i)
	if not ld.is_empty():
		var names: Array = []
		for pi in ld:
			names.append(Game.players[pi].display_name())
		lead_txt = "%s (%d)" % [Loc.t(" e ").join(names), int(arr[ld[0]])]
	var c := await s.hud.choose(p.index, Loc.t("%s — líder: %s. Você investiu %d.") % [Loc.t(STALL_NAMES[i]), lead_txt, mine], opts, ai, false, dis,
		[Loc.t("Some 5 ao seu investimento nesta banca."), Loc.t("Some 10 ao seu investimento nesta banca."), Loc.t("Seguir viagem sem investir.")])
	var amt := 0
	if c == 0:
		amt = 5
	elif c == 1:
		amt = 10
	amt = mini(amt, p.coins)
	if amt <= 0:
		if not Game.headless_sim:
			s.cam_rig.follow(s.pawns[p.index])
		return false
	Economy.spend(p, amt)
	arr[p.index] = mine + amt
	var was_leader := (p.index in ld)
	if not Game.headless_sim:
		Audio.sfx("purchase")
		s.hud.float_text(s.pawns[p.index].global_position + Vector3(0, 2.0, 0), Loc.t("-%d banca") % amt, Color(STALL_COLORS[i]), s.cam_rig.cam)
		s.hud.refresh()
		refresh_visuals(false)
		var now := leaders(i)
		if p.index in now and not was_leader:
			Fx.spawn(s.world, "confetti", s.graph.pos(nid) + Vector3(0, 1.5, 0))
			await s.hud.say("confete", Loc.t("[b]%s[/b] assume a liderança da %s com %d moedas!") % [p.display_name(), Loc.t(STALL_NAMES[i]), int(arr[p.index])], 0.6)
		s.cam_rig.follow(s.pawns[p.index])
	return false


## Decisao da IA: 0 = investir 5, 1 = investir 10, 2 = nao investir.
func _ai_choice(p: PlayerState, mine: int, top_other: int) -> int:
	var rounds_left := Game.rounds - s.current_round
	var price := s.crystal_price()
	if p.ai_level == 0:
		if p.coins >= 8 and Rng.chance(0.4):
			return 0
		return 2
	# reserva para comprar Cristal: maior quando o cristal esta perto
	var dist: Dictionary = s.graph.distances_to(s.crystal_spot, s.flags_for(p))
	var d := int(dist.get(p.space_id, 30))
	var reserve := 6
	if p.coins >= price - 6 and d <= 14:
		reserve = price
	if rounds_left <= 1:
		reserve = 0
	var spare := p.coins - reserve
	var lead := mine - top_other
	if lead > 10 and rounds_left > 2:
		return 2  # lideranca folgada
	var need := top_other - mine + 1  # quanto falta para liderar sozinho
	if lead >= 0 and lead <= 5 and spare >= 5:
		return 0 if spare < 10 or p.ai_level == 1 else 1
	if need <= 5 and spare >= 5:
		return 0
	if need <= 10 and spare >= 10:
		return 1
	if need <= 0 and spare >= 5:
		return 0
	if top_other == 0 and spare >= 5:
		return 0
	return 2


func end_bonus() -> void:
	var any := false
	for i in 4:
		var ld := leaders(i)
		if ld.is_empty():
			continue
		if not any:
			any = true
			Audio.sfx("drumroll")
			await s.hud.say("confete", Loc.t("Antes dos bônus: os [b]prêmios das bancas[/b] do Mercado Flutuante!"), 1.0)
		var names: Array = []
		for pi in ld:
			var o: PlayerState = Game.players[pi]
			names.append(o.display_name())
			Economy.add_crystals(o, 1)
			if not Game.headless_sim:
				Fx.spawn(s.world, "confetti", s.pawns[pi].global_position + Vector3(0, 1, 0))
				s.pawns[pi].react("happy")
		if not Game.headless_sim:
			s.cam_rig.look_at_point(s.graph.pos(_stall_node(i)))
			Audio.sfx("fanfare_short")
			s.hud.refresh()
		var arr: Array = invest[str(i)]
		await s.hud.say("confete", Loc.t("%s: [b]%s[/b] investiu mais (%d moedas) e ganha +1 Cristal!") % [Loc.t(STALL_NAMES[i]), Loc.t(" e ").join(names), int(arr[ld[0]])], 1.0)


func _stall_node(i: int) -> String:
	for nid in s.graph.of_type("stall"):
		if s.graph.has_tag(nid, "stall_%d" % i):
			return nid
	return s.graph.start


func on_event_space(p: PlayerState) -> void:
	var opts := [Loc.t("Promoção Relâmpago"), Loc.t("Leilão de Item"), Loc.t("Gorjeta dos Barqueiros"), Loc.t("Respingo no Caixa")]
	var r := Rng.range_i(0, opts.size() - 1)
	await s.hud.roulette(Loc.t("Evento do Mercado!"), opts, r, [Color("#FFC83D"), Color("#E2338C"), Color("#2DBE6C"), Color("#2F7BFF")])
	match r:
		0:
			await s.hud.say("confete", Loc.t("Promoção relâmpago! [b]%s[/b] vende tudo e ganha 6 moedas!") % p.display_name(), 0.8)
			s.give_coins(p, 6)
		1:
			if p.coins >= 5 and p.items.size() < Economy.MAX_ITEMS:
				var c := await s.hud.choose(p.index, Loc.t("Leilão: pagar 5 moedas por um item surpresa?"), [Loc.t("Dar o lance!"), Loc.t("Passo")], 0 if p.coins >= 12 else 1)
				if c == 0:
					Economy.spend(p, 5)
					s.hud.refresh()
					await s._give_random_item(p)
					return
			await s.hud.say("confete", Loc.t("Ninguém deu lance... o leiloeiro dá 2 moedas de consolação!"), 0.6)
			s.give_coins(p, 2)
		2:
			await s.hud.say("confete", Loc.t("Os barqueiros distribuem gorjetas: todos ganham 2 e [b]%s[/b] ganha 5!") % p.display_name(), 0.8)
			for o in Game.players:
				s.give_coins(o, 5 if o.index == p.index else 2)
		3:
			Audio.sfx("splash")
			await s.hud.say("confete", Loc.t("Splash! Uma onda molhou o caixa de [b]%s[/b]: perde 4 moedas!") % p.display_name(), 0.8)
			await s.take_coins(p, 4)


func ai_node_value(_p: PlayerState, _nid: String) -> float:
	return 0.0


# ------------------------------------------------------------ visual
func _env() -> Node:
	if s == null or s.env_root == null or not s.env_root.has_method("find"):
		return null
	return s.env_root


func refresh_visuals(instant: bool = false) -> void:
	var be := _env()
	if be == null:
		return
	var dur := 0.0 if (instant or Game.headless_sim) else 1.0
	for i in 4:
		var ld := leaders(i)
		var col := Color("#FFF6E5")
		if ld.size() == 1:
			col = Game.players[ld[0]].color()
		elif ld.size() > 1:
			col = Color("#FFFFFF")
		for n in be.find("dyn_stallflag_%d" % i) + be.find("dyn_stallsign_%d" % i):
			_paint(n, col)
		_update_label(i, ld)
	# barcaca e pontao
	var barges: Array = be.find("dyn_barge")
	if not barges.is_empty():
		var b := barges[0] as Node3D
		if not _barge_found:
			_barge_found = true
			_barge_base = b.position
		var on := bool(flags.get("barge", false))
		var target := _barge_base if on else _barge_base + BARGE_OUT
		if dur <= 0.0:
			b.position = target
			b.visible = on
		else:
			b.visible = true
			if on:
				b.position = _barge_base + BARGE_OUT
			var tw := b.create_tween()
			tw.tween_property(b, "position", target, dur * 2.4).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT if on else Tween.EASE_IN)
			if not on:
				tw.tween_callback(func() -> void: b.visible = false)
	var open := bool(flags.get("barge", false))
	for n in be.find("dyn_pontoon"):
		var nd := n as Node3D
		var sgn := 1.0 if String(nd.name).to_lower().contains("_s") else -1.0
		var ang := deg_to_rad(80.0) * sgn if open else 0.0
		if dur <= 0.0:
			nd.rotation.y = ang
		else:
			nd.create_tween().tween_property(nd, "rotation:y", ang, dur * 1.2).set_trans(Tween.TRANS_BACK)
	for nid in s.tiles:
		if s.graph.has_tag(nid, "canal"):
			var tile: Node3D = s.tiles[nid]
			tile.position.y = s.graph.pos(nid).y - (0.04 if open else 0.0)


func _paint(n: Node, col: Color) -> void:
	for mi in [n] + n.find_children("*", "MeshInstance3D", true, false):
		if mi is MeshInstance3D:
			var m := StandardMaterial3D.new()
			m.albedo_color = col
			m.roughness = 0.5
			(mi as MeshInstance3D).material_override = m


func _update_label(i: int, ld: Array) -> void:
	if Game.headless_sim or s.tiles.is_empty():
		return
	var nid := _stall_node(i)
	if not s.tiles.has(nid):
		return
	var lb: Label3D = _labels.get(i)
	if lb == null or not is_instance_valid(lb):
		lb = Label3D.new()
		lb.font_size = 48
		lb.outline_size = 14
		lb.outline_modulate = Color("#5A3A22")
		lb.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		lb.pixel_size = 0.0045
		lb.position = Vector3(0, 1.25, 0)
		(s.tiles[nid] as Node3D).add_child(lb)
		_labels[i] = lb
	var arr: Array = invest[str(i)]
	if ld.is_empty():
		lb.text = Loc.t(STALL_NAMES[i])
		lb.modulate = Color("#FFF6E5")
	elif ld.size() == 1:
		lb.text = Loc.t("%s\n%s: %d") % [Loc.t(STALL_NAMES[i]), Game.players[ld[0]].display_name(), int(arr[ld[0]])]
		lb.modulate = Game.players[ld[0]].color().lightened(0.35)
	else:
		lb.text = Loc.t("%s\nempate: %d") % [Loc.t(STALL_NAMES[i]), int(arr[ld[0]])]
		lb.modulate = Color("#FFFFFF")


func snapshot() -> Dictionary:
	return {"flags": flags.duplicate(), "invest": invest.duplicate(true)}


func restore(d: Dictionary) -> void:
	flags = d.get("flags", {}).duplicate()
	var inv: Dictionary = d.get("invest", {})
	for i in 4:
		var a: Array = inv.get(str(i), [0, 0, 0, 0])
		invest[str(i)] = a.duplicate()
	refresh_visuals(true)
