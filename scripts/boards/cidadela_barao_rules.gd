extends BoardRules
## Cidadela do Barao (mapa final): castelo flutuante sob tempestade.
## * Cristais custam 30 (data/boards.json).
## * A cada 3 rodadas (3, 6, 9...) o Barao Breu aparece e gira a Roleta da Tempestade (punicoes
##   globais); ao mesmo tempo ele abre/fecha a grade levadica do torreao (flag "portao"), que libera
##   o atalho Salao Sul -> Cofre -> Salao Norte. Aviso no comeco da rodada anterior.
## * O Cofre (no do tipo gate com tag "vault"): ao passar, por 10 moedas (que vao para o banco)
##   o jogador rouba 1 Cristal de um rival — ou 15 moedas, se o alvo nao tiver Cristal.
## * Relampagos cosmeticos com clarao e trovao (so com janela).

const ROB_PRICE := 10
const ROB_COINS := 15
const BARON_EVERY := 3
const BARON_SPOT := Vector3(-3.9, 0.05, 1.2)     # patio a oeste do torreao (coordenadas Godot)
const PORTCULLIS_LIFT := 1.9

var _flash: DirectionalLight3D
var _next_strike := 3.0


func setup(session: BoardSession) -> void:
	super.setup(session)
	flags["portao"] = false
	if Game.headless_sim:
		set_process(false)
	else:
		_tune_rain()
	refresh_visuals(true)


## A chuva padrao (Fx.ambient "rain") sai em todas as direcoes com gotas redondas; aqui ela vira
## riscos finos caindo de cima (so neste mapa, sem mexer no Fx compartilhado).
func _tune_rain() -> void:
	if s.env_root == null:
		return
	for c in s.env_root.get_children():
		var gp := c as GPUParticles3D
		if gp == null or gp.amount != int(Fx.AMBIENT["rain"]["amount"]):
			continue
		var pm := gp.process_material as ParticleProcessMaterial
		if pm:
			pm.direction = Vector3(0.12, -1.0, 0.08)
			pm.spread = 5.0
			pm.initial_velocity_min = 9.0
			pm.initial_velocity_max = 12.0
		var q := QuadMesh.new()
		q.size = Vector2(0.32, 2.8)
		var old := gp.draw_pass_1 as QuadMesh
		if old and old.material:
			q.material = old.material.duplicate()
		gp.draw_pass_1 = q
		gp.lifetime = 1.5


func intro_text() -> String:
	return Loc.t("Chegamos à [b]Cidadela do Barão[/b]! Aqui os Cristais custam [b]%d moedas[/b] e o Barão Breu aparece a cada %d rodadas com a sua Roleta da Tempestade. No [b]Cofre[/b] do torreão, por %d moedas, dá para roubar um Cristal de um rival!") % [s.crystal_price(), BARON_EVERY, ROB_PRICE]


# ---------------------------------------------------------------- rodadas e o Barao
func on_round_start(r: int) -> void:
	if r % BARON_EVERY == BARON_EVERY - 1:
		var open: bool = flags.get("portao", false)
		await s.hud.say("barao", Loc.t("Hohoho! Na próxima rodada eu volto com a minha [b]Roleta da Tempestade[/b]... e a grade do torreão vai %s!") % (Loc.t("[b]fechar[/b]") if open else Loc.t("[b]abrir[/b]")), 1.0)
	if r > 1 and r % BARON_EVERY == 0:
		await _baron_acts()


func _baron_acts() -> void:
	var baron: CharacterModel = null
	if not Game.headless_sim:
		s.cam_rig.look_at_point(BARON_SPOT)
		await s.wait(0.5)
		_strike(BARON_SPOT + Vector3(0, 3.0, 0), true)
		baron = CharacterModel.new()
		baron.character_id = "barao"
		s.world.add_child(baron)
		baron.global_position = BARON_SPOT
		baron.scale = Vector3.ONE * 1.8
		baron.look_at(s.cam_rig.cam.global_position * Vector3(1, 0, 1) + Vector3(0, baron.global_position.y, 0))
		baron.rotate_y(PI)
		Fx.spawn(s.world, "smoke", BARON_SPOT + Vector3(0, 0.8, 0), 1.5)
		s.cam_rig.shake(0.3)
		baron.play("celebrate")
	await s.hud.say("barao", Loc.t("HOHOHO! A tempestade obedece ao Barão Breu! Hora da [b]Roleta da Tempestade[/b]!"), 1.0)
	# a grade do torreao muda junto com a acao do Barao
	flags["portao"] = not bool(flags.get("portao", false))
	if not Game.headless_sim:
		Audio.sfx("gear")
		s.cam_rig.look_at_point(Vector3(0.25, 0.0, 2.6))
		refresh_visuals(false)
		await s.wait(1.3)
		s.cam_rig.look_at_point(BARON_SPOT)
	await s.hud.say("barao", Loc.t("E a grade do torreão... %s") % (Loc.t("[b]ABRIU[/b]! Atalho pelo Salão Sul, se tiverem coragem!") if flags["portao"] else Loc.t("[b]FECHOU[/b]! Ninguém passa pelo Salão Sul!")), 0.8)
	var opts := [Loc.t("Tirar 10 moedas do líder"), Loc.t("Embaralhar 2 jogadores"), Loc.t("Mover o Cristal"), Loc.t("10 moedas para o último")]
	var pick := Rng.range_i(0, opts.size() - 1)
	await s.hud.roulette(Loc.t("Roleta da Tempestade"), opts, pick, [Color("#8A4FFF"), Color("#5A5873"), Color("#B07CFF"), Color("#FFC83D")])
	match pick:
		0:
			var lead := _leader()
			await s.hud.say("barao", Loc.t("O líder [b]%s[/b] está rico demais! Me dê 10 moedas!") % lead.display_name(), 0.8)
			await s.take_coins(lead, 10)
		1:
			var idx: Array = Rng.shuffle(range(Game.players.size()))
			var a: PlayerState = Game.players[int(idx[0])]
			var b: PlayerState = Game.players[int(idx[1])]
			await s.hud.say("barao", Loc.t("Um redemoinho! [b]%s[/b] e [b]%s[/b], troquem de lugar!") % [a.display_name(), b.display_name()], 0.8)
			await s.swap_positions(a, b)
		2:
			var spots: Array = []
			for c in s.graph.crystal_spots:
				if str(c) != s.crystal_spot and not s.graph.has_tag(str(c), "temp_crystal"):
					spots.append(str(c))
			if not spots.is_empty():
				await s.hud.say("barao", Loc.t("Esse Cristal estava fácil demais... vou escondê-lo em outro lugar!"), 0.8)
				await s._place_crystal(str(Rng.pick(spots)))
		3:
			var last := _lasts()
			var names := PackedStringArray()
			for o in last:
				names.append((o as PlayerState).display_name())
			await s.hud.say("barao", Loc.t("Hmpf... até um Barão tem pena de quem está em último. 10 moedas para [b]%s[/b]!") % ", ".join(names), 0.8)
			for o in last:
				s.give_coins(o, 10)
	if baron:
		Fx.spawn(s.world, "smoke", baron.global_position + Vector3(0, 0.8, 0), 1.5)
		Audio.sfx("thunder")
		baron.queue_free()
		await s.wait(0.4)
	s.hud.refresh()


func _score(p: PlayerState) -> int:
	return p.crystals * 1000 + p.coins


func _leader() -> PlayerState:
	var best: PlayerState = Game.players[0]
	for p in Game.players:
		if _score(p) > _score(best):
			best = p
	return best


func _lasts() -> Array:
	var mn := 1 << 30
	for p in Game.players:
		mn = mini(mn, _score(p))
	var out: Array = []
	for p in Game.players:
		if _score(p) == mn:
			out.append(p)
	return out


# ---------------------------------------------------------------- o Cofre (roubo)
func on_pass(p: PlayerState, nid: String) -> bool:
	if not s.graph.has_tag(nid, "vault"):
		return false
	if p.coins < ROB_PRICE:
		await s.hud.say("barao", Loc.t("O Cofre do Barão só abre por %d moedas... e você não tem! Hohoho!") % ROB_PRICE, 0.6)
		return false
	var target := _rob_target(p)
	var want := p.is_ai and target >= 0 and _ai_wants_rob(p, target)
	if not Game.headless_sim:
		s.cam_rig.look_at_point(s.graph.pos(nid))
	var c: int = await s.hud.choose(p.index, Loc.t("Cofre do Barão: pagar %d moedas para roubar um rival?") % ROB_PRICE, [Loc.t("Sim, roubar!"), Loc.t("Não, seguir em frente")], 0 if want else 1, false, [],
		[Loc.t("Rouba 1 Cristal do rival escolhido (ou %d moedas se ele não tiver Cristal).") % ROB_COINS, ""])
	if not Game.headless_sim:
		s.cam_rig.follow(s.pawns[p.index])
	if c != 0:
		return false
	var idx: int = await s._pick_rival(p, Loc.t("Roubar de quem?"), target)
	if idx < 0:
		return false
	var o: PlayerState = Game.players[idx]
	Economy.spend(p, ROB_PRICE)
	s.bank_pot += ROB_PRICE
	if not Game.headless_sim:
		Audio.sfx("chest_open")
		Fx.spawn(s.world, "portal_swap", s.pawns[o.index].global_position + Vector3(0, 1, 0))
		Fx.spawn(s.world, "portal_swap", s.pawns[p.index].global_position + Vector3(0, 1, 0))
	if o.shielded:
		await s.take_coins(o, 0)
	elif o.crystals > 0:
		Economy.add_crystals(o, -1)
		Economy.add_crystals(p, 1)
		if not Game.headless_sim:
			Audio.sfx("fanfare_crystal")
			Fx.spawn(s.world, "crystal_reveal", s.pawns[p.index].global_position + Vector3(0, 1.5, 0))
			s.pawns[o.index].react("sad")
		await s.hud.say("barao", Loc.t("Hohoho! [b]%s[/b] surrupiou um Cristal de [b]%s[/b]! Assim é que se faz!") % [p.display_name(), o.display_name()], 1.0)
	else:
		var got := Economy.transfer(o, p, ROB_COINS)
		if not Game.headless_sim:
			Audio.sfx("coin_gain")
			Fx.spawn(s.world, "coin_burst", s.pawns[p.index].global_position + Vector3(0, 1.2, 0))
		await s.hud.say("barao", Loc.t("[b]%s[/b] não tinha Cristal... então [b]%s[/b] levou %d moedas dele!") % [o.display_name(), p.display_name(), got], 1.0)
	s.hud.refresh()
	return false


func _rob_target(p: PlayerState) -> int:
	var best := -1
	var best_v := -1
	for o in Game.players:
		if o.index == p.index:
			continue
		var v := o.crystals * 1000 + mini(o.coins, ROB_COINS) * 10 + o.coins
		if o.shielded:
			v -= 5000
		if v > best_v:
			best_v = v
			best = o.index
	return best


func _ai_wants_rob(p: PlayerState, target: int) -> bool:
	var o: PlayerState = Game.players[target]
	if o.shielded:
		return false
	if p.ai_level == 0:
		return Rng.chance(0.6 if o.crystals > 0 else 0.3)
	if o.crystals > 0:
		return true   # 10 moedas por um Cristal que custaria 30
	# sem Cristal para roubar: so vale a pena se o lucro for bom e nao atrapalhar a compra do Cristal
	var after := p.coins - ROB_PRICE + mini(o.coins, ROB_COINS)
	return o.coins >= 12 and (after >= s.crystal_price() or p.coins < s.crystal_price())


func ai_node_value(p: PlayerState, nid: String) -> float:
	var v := 0.0
	# parar perto do Cofre vale mais se houver Cristal para roubar
	if s.graph.has_tag(nid, "keep") and p.coins >= ROB_PRICE:
		for o in Game.players:
			if o.index != p.index and o.crystals > 0:
				v += 1.5
				break
	# parar na entrada do Salao Sul so vale se a grade estiver aberta e nao for mudar antes do proximo turno
	if s.graph.has_tag(nid, "portao_fork"):
		var changes_soon := s.current_round % BARON_EVERY == BARON_EVERY - 1
		var open_next: bool = bool(flags.get("portao", false)) != changes_soon
		v += 2.0 if open_next else 0.0
	return v


# ---------------------------------------------------------------- casas de evento
func on_event_space(p: PlayerState) -> void:
	match Rng.range_i(0, 3):
		0:
			await s.hud.say("confete", Loc.t("Um [b]fantasminha camarada[/b] aparece e entrega 5 moedas a %s. Nem todo mundo aqui é do mal!") % p.display_name(), 1.0)
			s.give_coins(p, 5)
		1:
			if not Game.headless_sim:
				_strike(s.pawns[p.index].global_position + Vector3(0, 2.5, 0), true)
			await s.hud.say("confete", Loc.t("[b]CRÁS![/b] Um relâmpago caiu pertinho de %s, que derrubou 5 moedas!") % p.display_name(), 1.0)
			await s.take_coins(p, 5)
		2:
			await s.hud.say("confete", Loc.t("Um [b]corvo mensageiro[/b] traz um pacote para %s!") % p.display_name(), 1.0)
			await s._give_random_item(p)
		3:
			var amt := mini(4, p.coins)
			await s.hud.say("barao", Loc.t("Imposto da Cidadela! %s paga %d moedas ao cofre do banco. Hohoho!") % [p.display_name(), amt], 1.0)
			if amt > 0 and not p.shielded:
				s.bank_pot += amt
			await s.take_coins(p, amt)


# ---------------------------------------------------------------- visuais
func refresh_visuals(instant: bool = false) -> void:
	if s == null or s.env_root == null or not s.env_root.has_method("find"):
		return
	var open: bool = flags.get("portao", false)
	for node in s.env_root.find("dyn_portcullis"):
		var n := node as Node3D
		if not n.has_meta("base_y"):
			n.set_meta("base_y", n.position.y)
		var y: float = float(n.get_meta("base_y")) + (PORTCULLIS_LIFT if open else 0.0)
		if instant:
			n.position.y = y
		else:
			var tw := n.create_tween()
			tw.tween_property(n, "position:y", y, 1.2).set_trans(Tween.TRANS_BOUNCE if not open else Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	for nid in s.tiles:
		if not s.graph.has_tag(nid, "portao"):
			continue
		var tile: Node3D = s.tiles[nid]
		tile.position.y = s.graph.pos(nid).y - (0.0 if open else 0.05)


func _process(delta: float) -> void:
	if s == null or s.world == null:
		return
	_next_strike -= delta
	if _next_strike <= 0.0:
		_next_strike = randf_range(5.0, 11.0)
		var p := Vector3(randf_range(-24, 24), randf_range(7, 11), randf_range(-18, 18))
		if randf() < 0.3:
			p = Vector3(18.6, 8.8, 1.6)   # o para-raios da Torre da Tempestade
		_strike(p, randf() < 0.45)


func _strike(pos: Vector3, sound: bool) -> void:
	if Game.headless_sim or s.world == null:
		return
	if _flash == null:
		_flash = DirectionalLight3D.new()
		_flash.light_color = Color("#DCD2FF")
		_flash.light_energy = 0.0
		_flash.rotation_degrees = Vector3(-75, 15, 0)
		_flash.shadow_enabled = false
		s.world.add_child(_flash)
	Fx.spawn(s.world, "lightning", pos, 2.6)
	var tw := _flash.create_tween()
	tw.tween_property(_flash, "light_energy", 2.4, 0.05)
	tw.tween_property(_flash, "light_energy", 0.2, 0.08)
	tw.tween_property(_flash, "light_energy", 1.6, 0.05)
	tw.tween_property(_flash, "light_energy", 0.0, 0.35)
	if sound:
		Audio.sfx("thunder", randf_range(0.85, 1.1), -6.0)


func snapshot() -> Dictionary:
	return {"flags": flags.duplicate()}


func restore(d: Dictionary) -> void:
	flags = d.get("flags", {}).duplicate()
	if not flags.has("portao"):
		flags["portao"] = false
	refresh_visuals(true)
