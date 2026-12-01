class_name BaronSession
extends BoardSession
## Fuja do Barao: um jogador controla o Barao Breu e persegue os outros tres no tabuleiro.
## O trio divide 6 coracoes. O Barao anda com dado 1-10 +3 depois do trio; se passar por um
## fugitivo ou parar na mesma casa, o trio perde um coracao. Minigames sao sempre 1 contra 3
## (Barao solo): se o Barao vence, o trio perde 1 coracao; se o trio vence, recupera 1 quando restam 2 ou menos.
## O trio vence se sobreviver a todas as rodadas; o Barao vence se os coracoes acabarem.

const MAX_HEARTS := 6

var baron_idx := 3
var hearts := MAX_HEARTS
var _heart_label: Label


func _ready() -> void:
	Game.mode = "baron"
	baron_idx = int(Game.get_meta("baron_slot", 3)) if Game.has_meta("baron_slot") else 3
	super._ready()
	if not Game.headless_sim:
		var pw: Pawn = pawns[baron_idx]
		pw.model.character_id = "barao"
		pw.model.scale = Vector3.ONE * 1.25
		_heart_label = UITheme.label("", 44, Color("#FF4A5A"), true, 12)
		_heart_label.position = Vector2(760, 100)
		_heart_label.size = Vector2(400, 60)
		_heart_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		hud.add_child(_heart_label)
		_update_hearts()


func _update_hearts() -> void:
	if _heart_label:
		_heart_label.text = Loc.t("Corações do trio: %d/%d") % [hearts, MAX_HEARTS]


func _opening() -> void:
	cam_rig.look_at_point(graph.pos(graph.start), true)
	var b: PlayerState = Game.players[baron_idx]
	await hud.say("barao", Loc.t("Hohoho! Hoje [b]%s[/b] me empresta o corpo... e eu vou pegar todos vocês!") % b.display_name())
	await hud.say("confete", Loc.t("O trio tem [b]%d corações[/b] em conjunto. Fujam do Barão por %d rodadas para vencer!") % [MAX_HEARTS, Game.rounds])
	order = []
	for p in Game.players:
		if p.index != baron_idx:
			order.append(p.index)
	# o Barao comeca do outro lado do tabuleiro
	var far := graph.start
	var best := -1
	var dist := graph.distances_to(graph.start)
	for k in graph.nodes:
		if graph.counts_step(k) and int(dist.get(k, 0)) > best:
			best = int(dist.get(k, 0))
			far = k
	Game.players[baron_idx].space_id = far
	pawns[baron_idx].global_position = graph.pos(far) + Vector3(0, 0.1, 0)
	crystal_spot = "__nenhum__"


func _place_crystal(_nid: String, _instant: bool = false) -> void:
	crystal_spot = "__nenhum__"


func play_round() -> void:
	hud.set_round(current_round, Game.rounds, false)
	for pi in order:
		await turn(Game.players[int(pi)])
		if hearts <= 0:
			return
	await _baron_turn()
	if hearts <= 0:
		return
	await minigame_phase()


func _baron_turn() -> void:
	var b: PlayerState = Game.players[baron_idx]
	hud.highlight_player(baron_idx)
	cam_rig.follow(pawns[baron_idx])
	await hud.banner(Loc.t("Vez do Barão!"), Color("#B07CFF"), 0.6)
	var steps := await roll(b, {"faces": range(1, 11), "count": 1})
	steps += 3
	var caught: Array = []
	var remaining := steps
	var guard := 0
	while remaining > 0 and guard < 300:
		guard += 1
		var ex := exits_for(b, b.space_id)
		var nxt: String = str(ex[0])
		if ex.size() > 1:
			nxt = await _baron_choose(b, ex, remaining)
		b.space_id = nxt
		await pawns[baron_idx].hop_to(graph.pos(nxt) + Vector3(0, 0.1, 0), 0.22)
		if graph.counts_step(nxt):
			remaining -= 1
		for p in Game.players:
			if p.index != baron_idx and p.space_id == nxt and not (p.index in caught):
				caught.append(p.index)
	pawns[baron_idx].land()
	for i in caught:
		await _catch(Game.players[i])
	refresh_pawn_slots()


func _baron_choose(b: PlayerState, ex: Array, remaining: int) -> String:
	# humano escolhe com setas; IA vai na direcao do fugitivo mais proximo
	if not b.is_ai:
		return await choose_path(b, b.space_id, ex, remaining)
	var best: String = str(ex[0])
	var best_d := 9999
	for e in ex:
		for p in Game.players:
			if p.index == baron_idx:
				continue
			var d: Dictionary = graph.distances_to(p.space_id, flags_for(b))
			var v := int(d.get(str(e), 999))
			if v < best_d:
				best_d = v
				best = str(e)
	if b.ai_level == 0 and Rng.chance(0.35):
		best = str(Rng.pick(ex))
	return best


func _catch(p: PlayerState) -> void:
	if p.shielded:
		await take_coins(p, 0)
		return
	hearts -= 1
	_update_hearts()
	Audio.sfx("thunder")
	if not Game.headless_sim:
		Fx.spawn(world, "lightning", pawns[p.index].global_position + Vector3(0, 2.5, 0))
		cam_rig.shake(0.3)
		pawns[p.index].react("sad")
	await hud.say("barao", Loc.t("Peguei você, [b]%s[/b]! Hohoho! (corações: %d)") % [p.display_name(), hearts], 0.8)
	# o fugitivo pego volta para o inicio
	p.space_id = graph.start
	pawns[p.index].global_position = graph.pos(graph.start) + Vector3(0, 0.1, 0)


func move(p: PlayerState, steps: int) -> void:
	await super.move(p, steps)
	if p.index != baron_idx and p.space_id == Game.players[baron_idx].space_id:
		await _catch(p)


func minigame_phase() -> void:
	set_state("MINIGAME_SELECT")
	var teams := [1, 1, 1, 1]
	teams[baron_idx] = 0
	var res := await run_minigame_of_type("1v3", teams)
	if res.is_empty():
		return
	var pl: Array = res.get("placements", [])
	if pl.size() == 4 and int(pl[baron_idx]) == 1:
		hearts -= 1
		await hud.say("barao", Loc.t("Vitória do Barão no minigame! O trio perde um coração."), 0.8)
	else:
		if hearts <= 2:
			hearts += 1
			await hud.say("confete", Loc.t("O trio venceu o minigame e recuperou um coração!"), 0.8)
		else:
			await hud.say("confete", Loc.t("O trio venceu o minigame! O Barão fica atordoado e perde o próximo bônus de passos."), 0.8)
	_update_hearts()
	await apply_minigame_result("1v3", res, teams)


func snapshot() -> Dictionary:
	var d := super.snapshot()
	d["hearts"] = hearts
	d["baron"] = baron_idx
	return d


func _restore(d: Dictionary) -> void:
	super._restore(d)
	hearts = int(d.get("hearts", MAX_HEARTS))
	baron_idx = int(d.get("baron", 3))
	_update_hearts()


func run() -> void:
	set_state("OPENING")
	Audio.play_music("boss")
	if not _resume.is_empty():
		_restore(_resume)
	else:
		await _opening()
	while current_round <= Game.rounds and hearts > 0:
		await play_round()
		current_round += 1
		Save.store_match(snapshot())
	await _finale()


func _finale() -> void:
	set_state("PODIUM")
	var baron_won := hearts <= 0
	if baron_won:
		await hud.say("barao", Loc.t("Os corações acabaram! O Barão Breu vence! Hohoho!"))
	else:
		await hud.say("confete", Loc.t("O trio sobreviveu ao Barão! Vitória dos fugitivos!"))
	var places: Array = []
	for p in Game.players:
		var on_baron_side := p.index == baron_idx
		places.append(1 if on_baron_side == baron_won else 2)
	var out := {"places": places, "players": [], "board": Game.board_id, "mode": Game.mode}
	for p in Game.players:
		out["players"].append(p.to_dict())
	Game.last_results = out
	Save.clear_match()
	match_finished.emit(out)
	if not Game.headless_sim:
		Game.goto("res://scenes/menus/results.tscn")
