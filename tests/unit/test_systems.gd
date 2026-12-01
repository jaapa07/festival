extends RefCounted
## Sistemas: salvamento, RNG reproduzivel, entrada, helpers de colocacao dos minigames, dados de conteudo.

var t: Node


func test_save_ida_e_volta() -> void:
	Game.settings["music_vol"] = 0.35
	Game.unlocks["boards"] = ["cidadela_barao"]
	Save.match_snapshot = {"resume": true, "board": "porto_nuvens", "round": 4}
	t.check(Save.save_all(), "gravou")
	Game.settings["music_vol"] = 1.0
	Game.unlocks["boards"] = []
	Save.match_snapshot = {}
	t.check(Save.load_all(), "leu")
	t.check(is_equal_approx(float(Game.settings["music_vol"]), 0.35), "volume restaurado")
	t.check("cidadela_barao" in Game.unlocks["boards"], "desbloqueio restaurado")
	t.eq(int(Save.match_snapshot.get("round", 0)), 4)
	Save.clear_match()
	Game.unlocks["boards"] = []
	Game.settings["music_vol"] = 0.8
	Save.save_all()


func test_migracao_schema_v1() -> void:
	var d := Save.migrate({"schema_version": 1, "unlocks": {"boards": []}})
	t.eq(int(d["schema_version"]), 2)
	t.check(d["unlocks"].has("music"))


func test_player_state_serializa() -> void:
	var p := PlayerState.new()
	p.index = 2
	p.coins = 33
	p.items.append("sino")
	p.stats["spaces_moved"] = 12
	var q := PlayerState.from_dict(p.to_dict())
	t.eq(q.index, 2)
	t.eq(q.coins, 33)
	t.eq(Array(q.items), ["sino"])
	t.eq(int(q.stats["spaces_moved"]), 12)


func test_rng_reproduzivel() -> void:
	Rng.reseed(42)
	var a: Array = []
	for i in 10:
		a.append(Rng.range_i(1, 10))
	Rng.reseed(42)
	var b: Array = []
	for i in 10:
		b.append(Rng.range_i(1, 10))
	t.eq(a, b)


func test_acoes_de_entrada() -> void:
	for p in 4:
		for act in InputRouter.ACTIONS:
			t.check(InputMap.has_action(InputRouter.act(p, act)), "acao p%d_%s" % [p, act])


func test_colocacoes_minigame() -> void:
	var mg := MinigameBase.new()
	mg.participants = [0, 1, 2, 3]
	mg.scores = [5.0, 9.0, 9.0, 1.0]
	t.eq(mg.places_from_scores(true), [3, 1, 1, 4])
	mg.finish_order = [2, 0]
	mg.scores = [0.0, 3.0, 0.0, 7.0]
	t.eq(mg.places_from_finish(), [2, 4, 1, 3])
	t.eq(mg.places_from_elimination([1, 3]), [1, 4, 1, 3])
	mg.teams = [0, 1, 0, 1]
	t.eq(mg.team_places(1), [2, 1, 2, 1])
	mg.free()


func test_conteudo_completo() -> void:
	t.eq(Data.playable.size(), 8, "personagens jogaveis")
	for c in Data.characters:
		t.check(ResourceLoader.exists("res://assets/characters/%s/%s.glb" % [c, c]), "modelo de " + c)
		t.check(ResourceLoader.exists("res://assets/characters/%s/portrait.png" % c), "retrato de " + c)
	t.eq(Agitada.item_pool(false).size(), 9, "itens (classico)")
	t.eq(Data.items.size(), 14, "itens (com os 5 da Festa Agitada)")
	t.eq(Data.minigame_order.size(), 28, "minigames no catalogo")
	for id in Data.minigame_order:
		t.check(ResourceLoader.exists(str(Data.minigames[id]["scene"])), "cena do minigame " + id)
	t.eq(Data.board_order.size(), 7, "tabuleiros")
	for b in Data.board_order:
		t.check(ResourceLoader.exists("res://assets/boards/%s/%s.glb" % [b, b]), "diorama de " + b)


func test_ia_escolhe_caminho_valido() -> void:
	Game.headless_sim = true
	Game.board_id = "porto_nuvens"
	Game.default_players(0)
	Game.reset_for_match()
	var s: BoardSession = load("res://scenes/board/board.tscn").instantiate()
	Engine.get_main_loop().root.add_child(s)
	s.crystal_spot = str(s.graph.crystal_spots[0])
	for k in s.graph.nodes:
		var ex: Array = s.graph.node(k).get("next", [])
		if ex.size() > 1:
			for lvl in 3:
				Game.players[0].ai_level = lvl
				var i := BoardAI.choose_exit(s, Game.players[0], k, ex, 5)
				t.check(i >= 0 and i < ex.size(), "indice de caminho valido")
	s.free()
	Game.headless_sim = false
