## Simulacao automatica de partidas completas so com IA (sem renderizacao).
## Uso: godot --headless --path . res://tests/sim/sim_board.tscn -- <board_id> <partidas> [rodadas] [modo]
## modo: classic (padrao), teams, caravan, baron ou agitada (festa classica com a regra "Festa Agitada").
extends Node

func _ready() -> void:
	_run.call_deferred()


func quit(code: int = 0) -> void:
	get_tree().quit(code)


var root: Window:
	get:
		return get_tree().root

func _run() -> void:
	await get_tree().process_frame
	var a := OS.get_cmdline_user_args()
	var board: String = a[0]
	var n := int(a[1]) if a.size() > 1 else 10
	var rounds := int(a[2]) if a.size() > 2 else 10
	var mode: String = a[3] if a.size() > 3 else "classic"
	var agitada := mode == "agitada"
	if agitada:
		mode = "classic"
	var scene: String = {"caravan": "res://scenes/board/caravan.tscn", "baron": "res://scenes/board/baron.tscn"}.get(mode, "res://scenes/board/board.tscn")
	var game := root.get_node("Game")
	var save := root.get_node("Save")
	save.path_override = "user://sim_save_%s.json" % board
	game.headless_sim = true
	game.rules_agitada = agitada
	var ag_stats := {"desmaios": 0, "barracas": 0, "travessuras": 0, "pilhas_restantes": 0, "violacoes": 0}
	var wins_char := {}
	var wins_seat := [0, 0, 0, 0]
	var errors := 0
	var total_crystals := 0
	var t0 := Time.get_ticks_msec()
	# conectividade em todos os estados de flags
	var g: BoardGraph = BoardGraph.load_board(board)
	var flag_names := g.all_flags()
	var states: Array = []
	var combos := 1 << mini(flag_names.size(), 6)
	for mask in combos:
		var f := {}
		for i in mini(flag_names.size(), 6):
			f[flag_names[i]] = (mask >> i) & 1 == 1
		for kv in [false, true]:
			f["key"] = kv
			states.append(f.duplicate())
			var errs := g.validate(f)
			if not errs.is_empty():
				errors += 1
				print("GRAPH ERROR ", errs.slice(0, 3))
	var reach := g.reachable_union(states)
	for k in g.nodes:
		if not reach.has(k):
			errors += 1
			print("GRAPH ERROR no inalcancavel em qualquer estado: ", k)
	print("GRAPH nodes=%d contam=%d flags=%s" % [g.nodes.size(), g.count_steps_nodes(), flag_names])
	for m in n:
		root.get_node("Rng").reseed(1000 + m)
		game.board_id = board
		game.mode = mode
		game.rounds = rounds
		game.default_players(0)
		var chars: Array = root.get_node("Data").playable.duplicate()
		chars = root.get_node("Rng").shuffle(chars)
		for i in 4:
			game.players[i].character_id = chars[i]
			game.players[i].ai_level = i % 3
		game.reset_for_match()
		save.match_snapshot = {}
		for i in 4:
			game.players[i].team = 0 if i < 2 else 1
		var b: BoardSession = load(scene).instantiate()
		root.add_child(b)
		if agitada and b.agitada == null:
			errors += 1
			print("AGITADA FAIL regra nao foi criada")
		if not agitada and b.agitada != null:
			errors += 1
			print("AGITADA FAIL regra criada no modo classico")
		# invariantes checadas a cada mudanca de estado
		var bad := [0]
		b.state_changed.connect(func(_st: String) -> void:
			for q in game.players:
				if q.animo < 0 or q.animo > 10 or q.coins < 0 or q.items.size() > 3:
					bad[0] += 1
					if bad[0] <= 3:
						print("INVARIANT FAIL estado=", _st, " ", q.to_dict()))
		await b.run()
		errors += int(bad[0])
		ag_stats["violacoes"] += int(bad[0])
		if b.agitada:
			for k in b.agitada.stalls:
				if int(b.agitada.stalls[k]) >= 0:
					ag_stats["barracas"] += 1
			ag_stats["pilhas_restantes"] += b.agitada.piles.size()
			ag_stats["travessuras"] += b.agitada.mischief_used
			ag_stats["desmaios"] += b.agitada.faints
		var res: Dictionary = game.last_results
		var places: Array = res.get("places", [])
		for p in game.players:
			total_crystals += p.crystals
			if p.coins < 0 or p.items.size() > 3 or p.animo < 0 or p.animo > 10:
				errors += 1
				print("INVARIANT FAIL ", p.to_dict())
		for i in places.size():
			if int(places[i]) == 1:
				var c: String = game.players[i].character_id
				wins_char[c] = int(wins_char.get(c, 0)) + 1
				var seat: int = b.order.find(i)
				wins_seat[seat] += 1
		b.free()
	print("SIM modo=", "agitada" if agitada else mode)
	if agitada:
		print("SIM agitada=", ag_stats)
	print("SIM board=%s partidas=%d tempo=%dms erros=%d cristais_medios=%.2f" % [board, n, Time.get_ticks_msec() - t0, errors, float(total_crystals) / maxf(n * 4, 1)])
	print("SIM vitorias_por_personagem=", wins_char)
	print("SIM vitorias_por_ordem_de_turno=", wins_seat)
	quit(1 if errors > 0 else 0)
