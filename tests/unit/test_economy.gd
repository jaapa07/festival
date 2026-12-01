extends RefCounted
## Economia: saldo nunca negativo, inventario limitado, premios e desempate.

var t: Node


func _p(coins: int = 10) -> PlayerState:
	var p := PlayerState.new()
	p.coins = coins
	return p


func test_saldo_nunca_negativo() -> void:
	var p := _p(5)
	Economy.add_coins(p, -20)
	t.eq(p.coins, 0, "moedas apos perder mais do que tinha")
	t.check(not Economy.spend(p, 1), "gastar sem saldo deve falhar")
	t.eq(p.coins, 0)


func test_gastar_e_comprar_cristal() -> void:
	var p := _p(25)
	t.check(Economy.buy_crystal(p, 20), "compra com saldo")
	t.eq(p.coins, 5)
	t.eq(p.crystals, 1)
	t.check(not Economy.buy_crystal(p, 20), "compra sem saldo")
	t.eq(p.crystals, 1)


func test_inventario_maximo_3() -> void:
	var p := _p(100)
	for i in 5:
		Economy.add_item(p, "escudo")
	t.eq(p.items.size(), 3, "inventario")
	t.check(not Economy.buy_item(p, "portal", 12), "comprar com mochila cheia")
	t.eq(p.coins, 100, "nao cobra quando a compra falha")


func test_transferencia_limitada_ao_saldo() -> void:
	var a := _p(4)
	var b := _p(0)
	var real := Economy.transfer(a, b, 10)
	t.eq(real, 4)
	t.eq(a.coins, 0)
	t.eq(b.coins, 4)


func test_premios_minigame() -> void:
	t.eq(Economy.minigame_rewards("ffa", [1, 2, 3, 4]), [10, 6, 3, 1] as Array[int])
	t.eq(Economy.minigame_rewards("ffa", [1, 1, 3, 4]), [10, 10, 3, 1] as Array[int], "empate divide colocacao")
	t.eq(Economy.minigame_rewards("2v2", [1, 2, 1, 2]), [8, 2, 8, 2] as Array[int])
	t.eq(Economy.minigame_rewards("1v3", [1, 2, 2, 2], [0, 1, 1, 1]), [12, 0, 0, 0] as Array[int], "solo vence")
	t.eq(Economy.minigame_rewards("1v3", [2, 1, 1, 1], [0, 1, 1, 1]), [0, 5, 5, 5] as Array[int], "trio vence")


func test_desempate_final() -> void:
	var ps: Array = []
	for i in 4:
		var p := _p(10)
		p.index = i
		ps.append(p)
	ps[0].crystals = 2
	ps[1].crystals = 2
	ps[1].coins = 30
	ps[2].crystals = 1
	ps[3].crystals = 1
	var pl := Economy.final_places(ps)
	t.eq(pl[1], 1, "mais moedas desempata")
	t.eq(pl[0], 2)
	t.eq(pl[2], 3, "empate total e compartilhado")
	t.eq(pl[3], 3, "empate total e compartilhado")
	ps[2].stats["minigame_wins"] = 2
	pl = Economy.final_places(ps)
	t.eq(pl[2], 3)
	t.eq(pl[3], 4, "vitorias em minigames desempatam")
