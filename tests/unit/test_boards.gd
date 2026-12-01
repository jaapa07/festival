extends RefCounted
## Tabuleiros: tamanho, bifurcacoes, cristais alcancaveis e ausencia de becos sem saida em todos os estados.

var t: Node


func test_todos_os_tabuleiros() -> void:
	for bid in Data.board_order:
		if not FileAccess.file_exists("res://data/boards/%s.json" % bid):
			t.check(false, "sem dados para " + bid)
			continue
		var g := BoardGraph.load_board(bid)
		var n := g.count_steps_nodes()
		t.check(n >= 46 and n <= 60, "%s: %d casas (esperado 46-60)" % [bid, n])
		var forks := 0
		for k in g.nodes:
			if g.node(k).get("next", []).size() > 1:
				forks += 1
		t.check(forks >= 2, "%s: bifurcacoes %d" % [bid, forks])
		t.check(g.crystal_spots.size() >= 3, "%s: pontos de cristal %d" % [bid, g.crystal_spots.size()])
		var shops := g.of_type("shop").size()
		for k in g.nodes:
			if g.has_tag(k, "shop"):
				shops += 1
		t.check(shops >= 1, "%s: sem loja" % bid)
		var flags := g.all_flags()
		var states: Array = []
		for mask in (1 << mini(flags.size(), 6)):
			var f := {}
			for i in mini(flags.size(), 6):
				f[flags[i]] = (mask >> i) & 1 == 1
			for key in [false, true]:
				f["key"] = key
				states.append(f.duplicate())
				var errs := g.validate(f)
				t.check(errs.is_empty(), "%s %s: %s" % [bid, f, str(errs.slice(0, 2))])
		var reach := g.reachable_union(states)
		for k in g.nodes:
			t.check(reach.has(k), "%s: no %s inalcancavel" % [bid, k])
		for cs in g.crystal_spots:
			for f in states:
				var ex := g.exits(g.start, f)
				t.check(not ex.is_empty(), "%s: inicio sem saida" % bid)
				var d := g.distances_to(str(cs), f)
				t.check(d.has(g.start), "%s: cristal %s inalcancavel do inicio em %s" % [bid, cs, f])


func test_condicoes_de_aresta() -> void:
	t.check(BoardGraph.flag_ok("a", {"a": true}))
	t.check(not BoardGraph.flag_ok("a", {}))
	t.check(BoardGraph.flag_ok("!a", {}))
	t.check(BoardGraph.flag_ok("a|key", {"key": true}))
	t.check(not BoardGraph.flag_ok("!a|key", {"a": true, "key": false}))
