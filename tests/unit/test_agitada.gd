extends RefCounted
## Festa Agitada: dano de Animo, desmaio, pilhas de moedas, barracas, armadilha e ordem pelo minigame.

var t: Node


func _session(on: bool = true) -> BoardSession:
	Game.headless_sim = true
	Game.mode = "classic"
	Game.campaign_stage = {}
	Game.rules_agitada = on
	Game.board_id = "porto_nuvens"
	Game.default_players(0)
	Game.reset_for_match()
	Save.match_snapshot = {}
	Rng.reseed(7)
	var s: BoardSession = load("res://scenes/board/board.tscn").instantiate()
	Engine.get_main_loop().root.add_child(s)
	s.order = [0, 1, 2, 3]
	s.crystal_spot = str(s.graph.crystal_spots[0])
	if s.agitada:
		s.agitada.on_opening()   # headless: roda sincrono (sem dialogos)
	return s


func _done(s: BoardSession) -> void:
	s.free()
	Game.rules_agitada = false
	Game.headless_sim = false


func _step_node(s: BoardSession, skip: Array = []) -> String:
	for k in s.graph.of_type("blue"):
		if not (k in skip) and not s.agitada.stalls.has(k):
			return str(k)
	return ""


func test_flag_desligada_nao_cria_regra() -> void:
	var s := _session(false)
	t.check(s.agitada == null, "sem a flag nao ha Festa Agitada")
	t.check(not ("bexiga" in s.item_pool()), "itens de travessura fora da loja no classico")
	_done(s)


func test_itens_de_travessura_so_com_a_regra() -> void:
	var s := _session(true)
	t.check(s.agitada != null, "regra criada")
	for it in ["bexiga", "torta", "tambor", "lanche", "mola"]:
		t.check(it in s.item_pool(), "item %s na loja" % it)
		t.check(ResourceLoader.exists("res://assets/ui/icons/item_%s.svg" % it), "icone " + it)
		t.check(ResourceLoader.exists("res://assets/props/items/item_%s.glb" % it), "modelo " + it)
	_done(s)


func test_dano_derruba_moedas() -> void:
	var s := _session()
	var p: PlayerState = Game.players[1]
	p.space_id = _step_node(s)
	p.coins = 10
	var lost: int = await s.agitada.hurt(p, 3)
	t.eq(lost, 3, "perdeu 3 de Animo")
	t.eq(p.animo, 7)
	t.eq(p.coins, 7, "1 moeda por ponto")
	t.eq(int(s.agitada.piles.get(p.space_id, 0)), 3, "pilha na casa")
	# sem moedas suficientes: nao fica negativo
	p.coins = 1
	await s.agitada.hurt(p, 2)
	t.eq(p.coins, 0)
	t.eq(int(s.agitada.piles.get(p.space_id, 0)), 4)
	t.eq(p.animo, 5)
	_done(s)


func test_escudo_bloqueia_travessura() -> void:
	var s := _session()
	var p: PlayerState = Game.players[2]
	p.space_id = _step_node(s)
	p.shielded = true
	var r: int = await s.agitada.hurt(p, 5)
	t.eq(r, -1, "bloqueado")
	t.eq(p.animo, 10)
	t.check(not p.shielded, "escudo estourou")
	_done(s)


func test_desmaio() -> void:
	var s := _session()
	var p: PlayerState = Game.players[0]
	var nid := _step_node(s)
	p.space_id = nid
	p.coins = 20
	p.animo = 2
	await s.agitada.hurt(p, 5)
	# perde 2 (vai a 0): derruba 2 moedas, depois metade das 18 restantes (9)
	t.eq(p.coins, 9, "moedas apos desmaio")
	t.eq(int(s.agitada.piles.get(nid, 0)), 11, "pilha com 2 + 9")
	t.eq(p.space_id, s.graph.start, "volta ao inicio")
	t.eq(p.animo, 10, "Animo recuperado")
	t.eq(s.agitada.faints, 1)
	_done(s)


func test_pilha_de_moedas_ao_passar() -> void:
	var s := _session()
	var nid := _step_node(s)
	s.agitada.add_pile(nid, 5)
	var p: PlayerState = Game.players[3]
	p.coins = 2
	await s.agitada.on_step(p, nid)
	t.eq(p.coins, 7, "pegou a pilha")
	t.check(not s.agitada.piles.has(nid), "pilha sumiu")
	_done(s)


func test_barraca_compra_e_aluguel() -> void:
	var s := _session()
	var nid := str(s.agitada.stalls.keys()[0])
	t.eq(s.agitada.stalls.size(), 4, "4 barracas")
	for k in s.agitada.stalls:
		t.eq(s.graph.type_of(k), "blue", "barraca em casa azul")
	var a: PlayerState = Game.players[0]
	a.ai_level = 1
	a.coins = 20
	a.space_id = nid
	await s.agitada.after_land(a)
	t.eq(int(s.agitada.stalls[nid]), 0, "comprou a barraca")
	t.eq(a.coins, 12, "pagou 8")
	var b: PlayerState = Game.players[1]
	b.coins = 10
	b.space_id = nid
	await s.agitada.after_land(b)
	t.eq(b.coins, 7, "pagou aluguel")
	t.eq(a.coins, 15, "dono recebeu 3")
	_done(s)


func test_barracas_deterministicas_pela_semente() -> void:
	var s1 := _session()
	var k1: Array = s1.agitada.stalls.keys()
	var c1 := s1.agitada.chest_spot
	_done(s1)
	var s2 := _session()
	t.eq(s2.agitada.stalls.keys(), k1, "mesmas barracas com a mesma semente")
	t.eq(s2.agitada.chest_spot, c1, "mesmo bau")
	_done(s2)


func test_armadilha_de_mola() -> void:
	var s := _session()
	var a: PlayerState = Game.players[0]
	var b: PlayerState = Game.players[1]
	var nid := _step_node(s)
	a.space_id = nid
	Economy.add_item(a, "mola")
	var r: Dictionary = await s.agitada.use_item(a, "mola")
	t.check(not r.is_empty(), "armou")
	t.check(s.agitada.traps.has(nid), "armadilha registrada")
	a.space_id = s.graph.start
	b.space_id = nid
	var stop: bool = await s.agitada.before_land(b)
	t.check(stop, "armadilha encerra a casa")
	t.check(b.space_id != nid, "foi arremessado")
	var d: Dictionary = s.graph.distances_to(nid)
	t.check(int(d.get(b.space_id, 0)) >= Agitada.TRAP_BACK, "voltou ao menos 5 casas (%d)" % int(d.get(b.space_id, 0)))
	t.eq(b.animo, 8, "perdeu 2 de Animo")
	t.check(not s.agitada.traps.has(nid), "armadilha usada")
	_done(s)


func test_lanche_e_tambor() -> void:
	var s := _session()
	var a: PlayerState = Game.players[0]
	var b: PlayerState = Game.players[1]
	var nid := _step_node(s)
	a.space_id = nid
	b.space_id = nid
	b.coins = 10
	Economy.add_item(a, "tambor")
	await s.agitada.use_item(a, "tambor")
	t.eq(b.animo, 8, "tambor tira 2")
	t.eq(b.dice_penalty, 3, "dado −3")
	a.animo = 3
	Economy.add_item(a, "lanche")
	await s.agitada.use_item(a, "lanche")
	t.eq(a.animo, 8, "lanche +5")
	t.check(a.items.is_empty(), "itens consumidos")
	_done(s)


func test_animo_limites() -> void:
	var p := PlayerState.new()
	p.animo = 9
	t.eq(Economy.change_animo(p, 5), 1)
	t.eq(p.animo, 10)
	t.eq(Economy.change_animo(p, -15), -10)
	t.eq(p.animo, 0)
	var q := PlayerState.from_dict(p.to_dict())
	t.eq(q.animo, 0, "Animo salvo no snapshot")


func test_ordem_pelo_minigame() -> void:
	# placements por indice de jogador
	t.eq(Agitada.order_from_placements([2, 0, 1, 3], [3, 1, 1, 4]), [2, 1, 0, 3], "empatados em 1o mantem a ordem anterior (2 antes de 1)")
	t.eq(Agitada.order_from_placements([0, 1, 2, 3], [2, 1, 2, 1]), [1, 3, 0, 2], "2 contra 2: vencedores primeiro")
	t.eq(Agitada.order_from_placements([3, 2, 1, 0], [1, 2, 3, 4]), [0, 1, 2, 3], "colocacao direta")
	t.eq(Agitada.order_from_placements([3, 2, 1, 0], []), [3, 2, 1, 0], "sem minigame mantem")


func test_ordem_aplicada_na_sessao() -> void:
	var s := _session()
	s.order = [3, 2, 1, 0]
	await s.agitada.reorder_after_minigame([4, 3, 2, 1])
	t.eq(s.order, [3, 2, 1, 0])
	await s.agitada.reorder_after_minigame([1, 2, 3, 4])
	t.eq(s.order, [0, 1, 2, 3], "ordem da proxima rodada segue o minigame")
	_done(s)


func test_snapshot_da_regra() -> void:
	var s := _session()
	var nid := _step_node(s)
	s.agitada.add_pile(nid, 4)
	s.agitada.traps[nid] = 2
	var snap := s.snapshot()
	t.check(bool(snap.get("agitada_on", false)), "flag no save")
	var d: Dictionary = JSON.parse_string(JSON.stringify(snap["agitada"]))
	s.agitada.piles.clear()
	s.agitada.traps.clear()
	s.agitada.restore(d)
	t.eq(int(s.agitada.piles.get(nid, 0)), 4, "pilha restaurada")
	t.eq(int(s.agitada.traps.get(nid, -1)), 2, "armadilha restaurada")
	t.eq(s.agitada.stalls.size(), 4, "barracas restauradas")
	_done(s)
