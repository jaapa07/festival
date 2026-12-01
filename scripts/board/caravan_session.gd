class_name CaravanSession
extends BoardSession
## Caravana do Festival: os 4 viajam juntos. O capitao muda a cada rodada e decide o dado e os caminhos.
## Minicristais aparecem pelo caminho e vao para o capitao que passar por eles.
## Casas azuis/vermelhas afetam todos; no fim, batalha contra o Barao Breu vale minicristais extras.

var pickups: Dictionary = {}    # node id -> Node3D (ou true em simulacao)


func _ready() -> void:
	Game.mode = "caravan"
	super._ready()


func _opening() -> void:
	cam_rig.look_at_point(graph.pos(graph.start), true)
	await hud.say("confete", Loc.t("Bem-vindos à [b]Caravana do Festival[/b]! Hoje todos viajam juntos!"))
	await hud.say("confete", Loc.t("A cada rodada um [b]capitão[/b] bate o dado e escolhe o caminho. Os [b]minicristais[/b] pelo caminho ficam com o capitão da vez."))
	await hud.say("confete", Loc.t("Casas azuis e vermelhas valem para todos. E no final... cuidado com o [b]Barão Breu[/b]!"))
	order = [0, 1, 2, 3]
	order = Rng.shuffle(order)
	crystal_spot = "__nenhum__"
	if crystal_node:
		crystal_node.visible = false
	_spawn_pickups(5)


func _place_crystal(_nid: String, _instant: bool = false) -> void:
	crystal_spot = "__nenhum__"


func play_round() -> void:
	hud.set_round(current_round, Game.rounds, final_stretch)
	var cap: PlayerState = Game.players[int(order[(current_round - 1) % order.size()])]
	await hud.banner(Loc.t("Capitão: %s") % cap.display_name(), cap.color().lightened(0.3), 0.8)
	await turn(cap)
	_gather_all(cap)
	if pickups.size() < 3:
		_spawn_pickups(3)
	await minigame_phase()
	hud.refresh()


func _gather_all(cap: PlayerState) -> void:
	for p in Game.players:
		if p.index != cap.index:
			p.space_id = cap.space_id
	refresh_pawn_slots()


func move(p: PlayerState, steps: int) -> void:
	await super.move(p, steps)
	_gather_all(p)


func pass_node(p: PlayerState, nid: String) -> bool:
	await _check_pickup(p, nid)
	return await super.pass_node(p, nid)


func land(p: PlayerState) -> void:
	await _check_pickup(p, p.space_id)
	var t := graph.type_of(p.space_id)
	if t == "blue" or t == "red":
		p.last_space_type = t
		for o in Game.players:
			o.last_space_type = t
			if t == "blue":
				give_coins(o, 3)
			else:
				await take_coins(o, 6 if final_stretch else 3)
		return
	await super.land(p)


func _check_pickup(p: PlayerState, nid: String) -> void:
	if not pickups.has(nid):
		return
	var n: Variant = pickups[nid]
	pickups.erase(nid)
	Economy.add_crystals(p, 1)
	if n is Node3D:
		Fx.spawn(world, "crystal_reveal", (n as Node3D).global_position)
		(n as Node3D).queue_free()
		Audio.sfx("collect")
	await hud.say("confete", Loc.t("Minicristal para o capitão [b]%s[/b]!") % p.display_name(), 0.5)


func _spawn_pickups(n: int) -> void:
	var cands: Array = []
	for k in graph.nodes:
		if graph.counts_step(k) and not pickups.has(k) and k != Game.players[0].space_id:
			cands.append(k)
	cands = Rng.shuffle(cands)
	for i in mini(n, cands.size()):
		var nid: String = cands[i]
		if Game.headless_sim:
			pickups[nid] = true
			continue
		var c: Node3D = (load("res://assets/props/crystal.glb") as PackedScene).instantiate()
		world.add_child(c)
		c.global_position = graph.pos(nid) + Vector3(0, 0.6, 0)
		c.scale = Vector3.ONE * 0.6
		Toon.apply(c, false, 0.5)
		pickups[nid] = c


func _process(delta: float) -> void:
	super._process(delta)
	for k in pickups:
		var n: Variant = pickups[k]
		if n is Node3D:
			(n as Node3D).rotation.y += delta * 2.0


func snapshot() -> Dictionary:
	var d := super.snapshot()
	d["pickups"] = pickups.keys()
	return d


func _restore(d: Dictionary) -> void:
	super._restore(d)
	for k in d.get("pickups", []):
		pickups[str(k)] = true
	var keys := pickups.keys()
	pickups.clear()
	for k in keys:
		if not Game.headless_sim:
			var c: Node3D = (load("res://assets/props/crystal.glb") as PackedScene).instantiate()
			world.add_child(c)
			c.global_position = graph.pos(k) + Vector3(0, 0.6, 0)
			c.scale = Vector3.ONE * 0.6
			pickups[k] = c
		else:
			pickups[k] = true


func _finale() -> void:
	set_state("BONUS")
	Audio.play_music("boss")
	var baron: CharacterModel = null
	if not Game.headless_sim:
		baron = CharacterModel.new()
		baron.character_id = "barao"
		world.add_child(baron)
		baron.global_position = pawns[0].global_position + Vector3(0, 0.5, -2.5)
		baron.scale = Vector3.ONE * 3.0
		baron.play("celebrate")
		Fx.spawn(world, "lightning", baron.global_position + Vector3(0, 3, 0))
		cam_rig.shake(0.3)
	await hud.say("barao", Loc.t("Hohoho! Ninguém passa pela minha estrada sem me enfrentar!"))
	await hud.say("confete", Loc.t("Batalha final contra o Barão! 1º lugar ganha 3 minicristais, 2º ganha 2 e 3º ganha 1!"))
	var res := await run_minigame_of_type("ffa", [0, 1, 2, 3])
	var pl: Array = res.get("placements", [4, 4, 4, 4])
	for p in Game.players:
		var bonus_c: int = {1: 3, 2: 2, 3: 1}.get(int(pl[p.index]), 0)
		if bonus_c > 0:
			Economy.add_crystals(p, bonus_c)
	if baron:
		Fx.spawn(world, "smoke", baron.global_position + Vector3(0, 1, 0), 2.0)
		baron.queue_free()
	await hud.say("barao", Loc.t("Grrr... vocês venceram desta vez!"), 1.0)
	set_state("PODIUM")
	var places := Economy.final_places(Game.players)
	var out := {"places": places, "players": [], "board": Game.board_id, "mode": Game.mode}
	for p in Game.players:
		out["players"].append(p.to_dict())
	Game.last_results = out
	Save.clear_match()
	match_finished.emit(out)
	if not Game.headless_sim:
		Game.goto("res://scenes/menus/results.tscn")
