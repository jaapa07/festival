class_name Economy
extends RefCounted
## Unica porta de entrada para moedas, cristais e itens. Nunca deixa saldo negativo.

const START_COINS := 10
const MAX_ITEMS := 3
const MAX_ANIMO := 10


## Soma (ou subtrai) moedas. Retorna a variacao real aplicada.
static func add_coins(p: PlayerState, amount: int, from_minigame: bool = false) -> int:
	var before := p.coins
	p.coins = maxi(0, p.coins + amount)
	var delta := p.coins - before
	if delta > 0:
		p.stats["turn_coins"] = int(p.stats["turn_coins"]) + delta
		p.stats["max_turn_coins"] = maxi(int(p.stats["max_turn_coins"]), int(p.stats["turn_coins"]))
		if from_minigame:
			p.stats["minigame_coins"] = int(p.stats["minigame_coins"]) + delta
	var g := _game()
	if g:
		g.coins_changed.emit(p.index, delta)
	return delta


## Tenta gastar; retorna false se nao houver saldo (nada e alterado).
static func spend(p: PlayerState, amount: int) -> bool:
	if amount < 0 or p.coins < amount:
		return false
	p.coins -= amount
	var g := _game()
	if g:
		g.coins_changed.emit(p.index, -amount)
	return true


static func transfer(from: PlayerState, to: PlayerState, amount: int) -> int:
	var real := mini(amount, from.coins)
	from.coins -= real
	to.coins += real
	var g := _game()
	if g:
		g.coins_changed.emit(from.index, -real)
		g.coins_changed.emit(to.index, real)
	return real


static func add_crystals(p: PlayerState, amount: int) -> int:
	var before := p.crystals
	p.crystals = maxi(0, p.crystals + amount)
	var g := _game()
	if g:
		g.crystals_changed.emit(p.index, p.crystals - before)
	return p.crystals - before


static func can_buy_crystal(p: PlayerState, price: int) -> bool:
	return p.coins >= price


static func buy_crystal(p: PlayerState, price: int) -> bool:
	if not spend(p, price):
		return false
	add_crystals(p, 1)
	return true


static func add_item(p: PlayerState, item_id: String) -> bool:
	if p.items.size() >= MAX_ITEMS:
		return false
	p.items.append(item_id)
	var g := _game()
	if g:
		g.items_changed.emit(p.index)
	return true


static func remove_item(p: PlayerState, item_id: String) -> bool:
	var i := p.items.find(item_id)
	if i < 0:
		return false
	p.items.remove_at(i)
	var g := _game()
	if g:
		g.items_changed.emit(p.index)
	return true


static func buy_item(p: PlayerState, item_id: String, price: int) -> bool:
	if p.items.size() >= MAX_ITEMS or p.coins < price:
		return false
	spend(p, price)
	return add_item(p, item_id)


## Festa Agitada: altera o Animo (0..MAX_ANIMO). Retorna a variacao real aplicada.
static func change_animo(p: PlayerState, amount: int) -> int:
	var before := p.animo
	p.animo = clampi(p.animo + amount, 0, MAX_ANIMO)
	return p.animo - before


## Premiacao de minigame. placements: lugar (1..4) por indice de jogador.
static func minigame_rewards(kind: String, placements: Array, teams: Array = []) -> Array[int]:
	var out: Array[int] = []
	out.resize(placements.size())
	match kind:
		"ffa":
			var table := {1: 10, 2: 6, 3: 3, 4: 1}
			for i in placements.size():
				out[i] = int(table.get(int(placements[i]), 0))
		"2v2", "duel":
			for i in placements.size():
				if int(placements[i]) == 0:
					out[i] = 0
				else:
					out[i] = 8 if int(placements[i]) == 1 else 2
		"1v3":
			# teams[i] == 0 -> solo
			var solo_won := false
			for i in placements.size():
				if teams.size() > i and int(teams[i]) == 0 and int(placements[i]) == 1:
					solo_won = true
			for i in placements.size():
				var is_solo := teams.size() > i and int(teams[i]) == 0
				if is_solo:
					out[i] = 12 if solo_won else 0
				else:
					out[i] = 0 if solo_won else 5
		_:
			for i in placements.size():
				out[i] = 0
	return out


## Ranking final: cristais -> moedas -> vitorias em minigames. Retorna lugar por jogador (empates compartilham).
static func final_places(players: Array) -> Array[int]:
	var keyed: Array = []
	for p in players:
		var ps := p as PlayerState
		keyed.append([ps.crystals, ps.coins, int(ps.stats["minigame_wins"]), ps.index])
	keyed.sort_custom(func(a: Array, b: Array) -> bool:
		if a[0] != b[0]: return a[0] > b[0]
		if a[1] != b[1]: return a[1] > b[1]
		if a[2] != b[2]: return a[2] > b[2]
		return a[3] < b[3])
	var places: Array[int] = []
	places.resize(players.size())
	var place := 1
	for i in keyed.size():
		if i > 0:
			var prev: Array = keyed[i - 1]
			var cur: Array = keyed[i]
			if not (prev[0] == cur[0] and prev[1] == cur[1] and prev[2] == cur[2]):
				place = i + 1
		places[int(keyed[i][3])] = place
	return places


static func _game() -> Node:
	var ml := Engine.get_main_loop() as SceneTree
	if ml and ml.root.has_node("Game"):
		return ml.root.get_node("Game")
	return null
