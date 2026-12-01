class_name BoardAI
extends RefCounted
## Decisoes da IA no tabuleiro. Usa apenas estado publico (posicoes, moedas, itens, flags).
## Nunca consulta o RNG para prever dados.
## Nivel 0 (facil): aleatorio ponderado. 1 (normal): avaliacao de 1 turno. 2 (dificil): olha 2-3 turnos.

const EXPECTED_ROLL := 5.5


static func risk(p: PlayerState) -> float:
	return float(Data.characters.get(p.character_id, {}).get("bias", {}).get("risk", 0.5))


## Valor estatico de uma casa para o jogador.
static func space_value(s: BoardSession, p: PlayerState, nid: String) -> float:
	var t: String = s.graph.type_of(nid)
	var v := 0.0
	match t:
		"blue": v = 3.0
		"red": v = -3.0 * (2.0 if s.final_stretch else 1.0)
		"event": v = 1.5
		"lucky": v = 3.5
		"unlucky": v = -4.0 + risk(p) * 1.5
		"item": v = 3.0 if p.items.size() < 3 else 0.5
		"duel": v = 1.0 + risk(p) * 2.0
		"bank": v = float(s.bank_pot) * 0.8
	if p.shielded and v < 0:
		v = 0.0
	if s.agitada:
		v += s.agitada.ai_space_value(p, nid)
	return v + s.rules.ai_node_value(p, nid)


## Escolha de caminho numa bifurcacao.
static func choose_exit(s: BoardSession, p: PlayerState, from: String, exits: Array, remaining: int) -> int:
	if exits.size() <= 1:
		return 0
	var lvl := p.ai_level
	var scores: Array[float] = []
	var want_crystal: bool = p.coins >= s.crystal_price() - (3 if lvl >= 1 else 0)
	var flags: Dictionary = s.flags_for(p)
	var dist: Dictionary = s.graph.distances_to(s.crystal_spot, flags)
	for e in exits:
		var sc := 0.0
		var d := float(dist.get(e, 99))
		if want_crystal:
			sc -= d * (1.4 if lvl == 2 else 1.0)
		else:
			sc -= d * 0.25
		if lvl >= 1:
			# olha onde provavelmente vai parar
			var land: Array = s.graph.landing_options(e, maxi(remaining - (1 if s.graph.counts_step(e) else 0), 1), flags) if remaining > 1 else [e]
			var acc := 0.0
			for l in land:
				acc += space_value(s, p, str(l))
			if not land.is_empty():
				sc += acc / land.size()
			if (s.graph.type_of(e) == "shop" or s.graph.has_tag(e, "shop")) and p.coins >= 8 and p.items.size() < 3:
				sc += 1.5
			if s.agitada:
				# Festa Agitada: pilhas de moedas no caminho
				sc += s.agitada.ai_path_bonus(p, str(e), remaining)
		if lvl == 2:
			# 2-3 turnos: distancia ao cristal pesa mais e a proxima posicao do cristal e considerada
			sc -= absf(d - remaining) * 0.15
		scores.append(sc)
	if lvl == 0:
		var weights: Array = []
		var mn: float = scores.min()
		for sc in scores:
			weights.append(sc - mn + 1.5)
		return Rng.weighted(weights)
	var best := 0
	for i in scores.size():
		if scores[i] > scores[best]:
			best = i
	return best


## Decide o uso de item no inicio do turno. Retorna item_id ou "".
static func pick_item(s: BoardSession, p: PlayerState) -> String:
	if p.items.is_empty():
		return ""
	var lvl := p.ai_level
	if lvl == 0 and Rng.chance(0.5):
		return ""
	var dist: Dictionary = s.graph.distances_to(s.crystal_spot, s.flags_for(p))
	var d := float(dist.get(p.space_id, 30))
	var can_buy: bool = p.coins >= s.crystal_price()
	for it in p.items:
		match it:
			"sino":
				if can_buy and d > 12:
					return it
			"dado_triplo":
				if can_buy and d > 9:
					return it
			"dado_duplo":
				if (can_buy and d > 6) or (lvl == 0 and d > 10):
					return it
			"bussola":
				if can_buy and d >= 1 and d <= 6:
					return it
			"mini_dado":
				if can_buy and d >= 1 and d <= 5:
					return it
			"escudo":
				if not p.shielded:
					return it
			"portal":
				var tgt := best_portal_target(s, p)
				if tgt >= 0:
					return it
			"ima":
				if best_magnet_target(p) >= 0:
					return it
			"balao_chave":
				if s.has_closed_gate_near(p):
					return it
			"bexiga", "torta":
				if s.agitada and mischief_target(s, p, it) >= 0:
					return it
			"tambor":
				if s.agitada and _drum_worth(s, p):
					return it
			"lanche":
				if s.agitada and p.animo <= (3 if lvl == 0 else 5):
					return it
			"mola":
				if s.agitada and s.agitada.can_trap(p) and (lvl == 0 or _rival_behind(s, p, 10)):
					return it
	return ""


# ------------------------------------------------------------ Festa Agitada
## Melhor alvo de travessura ao alcance: mais moedas/cristais; nivel 2 mira quem vai desmaiar.
static func mischief_target(s: BoardSession, p: PlayerState, item: String) -> int:
	if s.agitada == null:
		return -1
	var dmg := int(Agitada.ITEM_DAMAGE.get(item, 0))
	var cands: Array = s.agitada.rivals_in_range(p, int(Agitada.ITEM_RANGE.get(item, 0)))
	var best := -1
	var best_v := -1.0
	for i in cands:
		var o: PlayerState = Game.players[int(i)]
		if o.shielded and p.ai_level >= 1:
			continue
		if Game.mode == "teams" and o.team == p.team:
			continue
		var v := float(o.coins) + float(o.crystals) * 12.0
		if p.ai_level >= 2 and dmg >= o.animo:
			v += float(o.coins) * 0.5 + 8.0
		if p.ai_level == 0:
			v = Rng.range_f(0.0, 10.0)
		if v > best_v:
			best_v = v
			best = int(i)
	return best


static func _drum_worth(s: BoardSession, p: PlayerState) -> bool:
	for i in s.agitada.rivals_in_range(p, int(Agitada.ITEM_RANGE["tambor"])):
		var o: PlayerState = Game.players[int(i)]
		if Game.mode == "teams" and o.team == p.team:
			continue
		if not o.shielded or p.ai_level == 0:
			return true
	return false


## Algum rival vem logo atras (vai passar pela casa da armadilha)?
static func _rival_behind(s: BoardSession, p: PlayerState, max_d: int) -> bool:
	var dist: Dictionary = s.graph.distances_to(p.space_id, s.flags_for(p))
	for o in Game.players:
		if o.index == p.index or (Game.mode == "teams" and o.team == p.team):
			continue
		var d := int(dist.get(o.space_id, 99))
		if d >= 1 and d <= max_d:
			return true
	return false


## Compra a barraca?
static func want_stall(s: BoardSession, p: PlayerState) -> bool:
	if p.coins < Agitada.STALL_PRICE:
		return false
	var left := Game.rounds - s.current_round
	match p.ai_level:
		0:
			return Rng.chance(0.6)
		1:
			return p.coins >= Agitada.STALL_PRICE + 4 and left >= 1
		_:
			# nao gasta a reserva do Cristal e so compra se ainda faltam rodadas para render
			var keep := s.crystal_price() if p.coins >= s.crystal_price() else 0
			return left >= 3 and p.coins - Agitada.STALL_PRICE >= keep
	return false


## Escolha no Bau Lendario.
static func chest_pick(s: BoardSession, p: PlayerState, offer: Array) -> int:
	var dist: Dictionary = s.graph.distances_to(s.crystal_spot, s.flags_for(p))
	var d := float(dist.get(p.space_id, 30))
	var prefs := ["sino", "dado_triplo", "portal"] if p.coins >= s.crystal_price() and d > 10 else ["dado_triplo", "portal", "sino"]
	if p.ai_level == 0:
		return Rng.range_i(0, offer.size() - 1)
	for it in prefs:
		if it in offer:
			return offer.find(it)
	return 0


static func best_portal_target(s: BoardSession, p: PlayerState) -> int:
	var dist: Dictionary = s.graph.distances_to(s.crystal_spot, s.flags_for(p))
	var mine := float(dist.get(p.space_id, 30))
	var best := -1
	var best_d := mine - 4
	for o in Game.players:
		if o.index == p.index:
			continue
		var od := float(dist.get(o.space_id, 30))
		if od < best_d and p.coins >= s.crystal_price():
			best = o.index
			best_d = od
	return best


static func best_magnet_target(p: PlayerState) -> int:
	if p.items.size() >= 3:
		return -1
	var best := -1
	var most := 0
	for o in Game.players:
		if o.index != p.index and o.items.size() > most:
			most = o.items.size()
			best = o.index
	return best


## Compras na loja: retorna item_id ou "".
static func shop_pick(_s: BoardSession, p: PlayerState, offers: Array) -> String:
	if p.items.size() >= 3:
		return ""
	var reserve := 20 if p.ai_level >= 1 else 5
	var prefs := ["dado_triplo", "sino", "dado_duplo", "escudo", "bussola", "portal", "ima", "balao_chave", "mini_dado"]
	if s_has_agitada(_s):
		prefs.append_array(["torta", "bexiga", "tambor", "mola"])
		if p.animo <= 6:
			prefs.insert(0, "lanche")
	if p.ai_level == 0:
		prefs = Rng.shuffle(prefs)
	if s_has_agitada(_s):
		# travessuras sao baratas e divertidas: reserva menor
		for it in prefs:
			if it in offers and Agitada.is_mischief(it) and p.coins - Data.item_price(it) >= (6 if p.ai_level >= 1 else 2):
				return it
	for it in prefs:
		if it in offers and p.coins - Data.item_price(it) >= (reserve if it != "sino" else 20):
			return it
	if p.coins >= 35:
		for it in prefs:
			if it in offers and p.coins >= Data.item_price(it):
				return it
	return ""


static func s_has_agitada(s: BoardSession) -> bool:
	return s != null and s.agitada != null


static func duel_target(p: PlayerState) -> int:
	var best := -1
	var most := -1
	for o in Game.players:
		if o.index != p.index and o.coins > most:
			most = o.coins
			best = o.index
	return best


static func compass_value(s: BoardSession, p: PlayerState) -> int:
	var dist: Dictionary = s.graph.distances_to(s.crystal_spot, s.flags_for(p))
	var d := int(dist.get(p.space_id, 6))
	return clampi(d, 1, 6)


## Tempo de "pensar" antes de bater o dado.
static func think_time() -> float:
	return 0.6 / maxf(float(Game.settings.get("ai_speed", 1.0)), 0.2)
