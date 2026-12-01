class_name Agitada
extends Node3D
## Regra opcional "Festa Agitada" (Game.rules_agitada). Travessuras cartunescas para a familia toda:
##  * Animo (0..10) por jogador. Perder Animo derruba moedas numa pilha na casa; com 0 o jogador
##    "desmaia de tanto rir", derruba metade das moedas e volta ao inicio com Animo cheio.
##  * Itens de travessura (bexiga, torta, tambor, lanche, mola) - so aparecem com a regra ligada.
##  * 4 barracas compraveis em casas azuis; quem para em barraca alheia paga aluguel ao dono.
##  * A cada 3 rodadas, 3 casas vermelhas ficam "em perigo" (aviso na rodada anterior).
##  * Bau Lendario numa casa aleatoria: escolha 1 de 2 itens raros de graca; depois ele muda de casa.
##  * A ordem dos turnos da rodada seguinte segue a colocacao no minigame.
## Criado e chamado pelo BoardSession; nao faz nada quando a regra esta desligada.

const STALL_PRICE := 8
const STALL_RENT := 3
const STALL_COUNT := 4
const DANGER_COUNT := 3
const DANGER_EVERY := 3
const DANGER_LOSS := 3
const TRAP_BACK := 5
const TRAP_LOSS := 2
const DRUM_DICE := 3
const SNACK_GAIN := 5
const CHEST_ITEMS := ["sino", "dado_triplo", "portal"]
const ITEM_RANGE := {"bexiga": 6, "torta": 1, "tambor": 2}
const ITEM_DAMAGE := {"bexiga": 3, "torta": 5, "tambor": 2}
const PINK := Color("#FF6B8A")
const GOLD := Color("#FFC83D")

var s: BoardSession
var piles: Dictionary = {}        # no -> moedas no chao
var stalls: Dictionary = {}       # no -> dono (-1 = a venda)
var danger: Array = []            # casas em perigo nesta rodada
var danger_next: Array = []       # casas avisadas (perigo na proxima rodada)
var traps: Dictionary = {}        # no -> indice de quem armou
var chest_spot: String = ""
var order_explained := false
var faints := 0                   # estatisticas (testes/simulacao)
var mischief_used := 0
var _adj: Dictionary = {}         # no -> vizinhos (ignora sentido)
var _prev: Dictionary = {}        # no -> antecessores
var _vis: Dictionary = {}         # chave -> Node3D
var _coin_scene: PackedScene
var _t := 0.0


## A regra vale para esta partida? (so festa classica/duplas, fora da campanha)
static func is_active() -> bool:
	return Game.rules_agitada and Game.mode in ["classic", "teams"] and Game.campaign_stage.is_empty()


static func is_mischief(item_id: String) -> bool:
	return bool(Data.items.get(item_id, {}).get("agitada", false))


## Itens que podem aparecer na loja/sorteio (os de travessura so com a regra ligada).
static func item_pool(active: bool) -> Array:
	var out: Array = []
	for k in Data.items.keys():
		if active or not is_mischief(str(k)):
			out.append(k)
	return out


## Nova ordem de turnos pela colocacao no minigame; empate mantem a ordem anterior.
static func order_from_placements(prev: Array, placements: Array) -> Array:
	var out: Array = prev.duplicate()
	out.sort_custom(func(a: Variant, b: Variant) -> bool:
		var pa := _place_of(placements, int(a))
		var pb := _place_of(placements, int(b))
		if pa != pb:
			return pa < pb
		return prev.find(a) < prev.find(b))
	return out


static func _place_of(placements: Array, i: int) -> int:
	if i < 0 or i >= placements.size():
		return 99
	var v := int(placements[i])
	return 99 if v <= 0 else v


# ================================================================ setup
func setup(session: BoardSession) -> void:
	s = session
	name = "Agitada"
	for k in s.graph.nodes:
		if not _adj.has(k):
			_adj[k] = []
		if not _prev.has(k):
			_prev[k] = []
		for nx in s.graph.node(k).get("next", []):
			var n := str(nx)
			if not _adj.has(n):
				_adj[n] = []
			if not _prev.has(n):
				_prev[n] = []
			if not (n in _adj[k]):
				_adj[k].append(n)
			if not (k in _adj[n]):
				_adj[n].append(k)
			_prev[n].append(k)
	if not Game.headless_sim:
		_coin_scene = load("res://assets/props/coin.glb")


## Distancia em casas (contando so casas que contam passo) entre um no e todos os outros, sem sentido.
func distances_from(a: String) -> Dictionary:
	var d := {a: 0}
	var dq: Array = [a]
	var guard := 0
	while not dq.is_empty() and guard < 20000:
		guard += 1
		var cur: String = dq.pop_front()
		for n in _adj.get(cur, []):
			var w := 1 if s.graph.counts_step(n) else 0
			var nd := int(d[cur]) + w
			if not d.has(n) or nd < int(d[n]):
				d[n] = nd
				if w == 0:
					dq.push_front(n)
				else:
					dq.push_back(n)
	return d


func rivals_in_range(p: PlayerState, r: int) -> Array:
	var d := distances_from(p.space_id)
	var out: Array = []
	for o in Game.players:
		if o.index != p.index and int(d.get(o.space_id, 999)) <= r:
			out.append(o.index)
	return out


## Anda para tras n casas (seguindo antecessores). Para numa casa que conta passo.
func walk_back(nid: String, n: int) -> String:
	var cur := nid
	var count := 0
	var guard := 0
	while guard < 200:
		guard += 1
		if count >= n and s.graph.counts_step(cur):
			break
		var pr: Array = _prev.get(cur, [])
		if pr.is_empty():
			break
		cur = str(pr[0])
		if s.graph.counts_step(cur):
			count += 1
	return cur


func can_trap(p: PlayerState) -> bool:
	return s.graph.counts_step(p.space_id) and not traps.has(p.space_id) and p.space_id != chest_spot


# ================================================================ abertura e rodada
func on_opening() -> void:
	for p in Game.players:
		p.animo = Economy.MAX_ANIMO
		p.dice_penalty = 0
	_pick_stalls()
	_place_chest("")
	_rebuild_visuals()
	s.hud.refresh()
	Audio.sfx("fanfare_short")
	await s.hud.banner(Loc.t("FESTA AGITADA!"), PINK, 1.0)
	await s.hud.say("confete", Loc.t("E hoje a festa é [b]Agitada[/b]! Cada um tem [b]10 de Ânimo[/b] — os coraçõezinhos no seu painel."))
	await s.hud.say("confete", Loc.t("Bexigas d'Água, Tortas Surpresa e Tambores tiram Ânimo, e cada ponto perdido derruba [b]1 moeda no chão[/b]. Quem passar por uma pilha de moedas leva tudo!"))
	await s.hud.say("confete", Loc.t("Ânimo zerou? A pessoa [b]desmaia de tanto rir[/b], derruba metade das moedas e volta ao início, novinha em folha. O Lanche Energético recupera Ânimo!"))
	if not Game.headless_sim and chest_spot != "":
		s.cam_rig.look_at_point(s.graph.pos(chest_spot))
	await s.hud.say("confete", Loc.t("Tem mais: [b]4 barracas[/b] à venda por %d moedas (quem parar em barraca alheia paga %d ao dono), [b]casas de perigo[/b] a cada 3 rodadas e o [b]Baú Lendário[/b] com itens raros de graça!") % [STALL_PRICE, STALL_RENT])
	await s.hud.say("confete", Loc.t("E atenção: quem for melhor no minigame [b]joga primeiro[/b] na rodada seguinte!"))
	if not Game.headless_sim:
		s.cam_rig.look_at_point(s.graph.pos(s.graph.start))


func _pick_stalls() -> void:
	stalls.clear()
	var blues: Array = []
	for k in s.graph.of_type("blue"):
		if not (k in s.graph.crystal_spots):
			blues.append(k)
	for k in Rng.shuffle(blues).slice(0, mini(STALL_COUNT, blues.size())):
		stalls[str(k)] = -1


func _chest_candidates(exclude: String) -> Array:
	var out: Array = []
	for k in s.graph.nodes:
		var t := s.graph.type_of(k)
		if t in ["blue", "event", "item"] and k != exclude and not stalls.has(k) and not traps.has(k) and k != s.crystal_spot:
			out.append(k)
	return out


func _place_chest(exclude: String) -> void:
	var c := _chest_candidates(exclude)
	chest_spot = str(Rng.pick(c)) if not c.is_empty() else ""


func on_round_start(r: int) -> void:
	var phase := r % DANGER_EVERY
	if phase == 1 and not danger.is_empty():
		danger.clear()
		_rebuild_danger()
	if phase == 0 and not danger_next.is_empty():
		danger = danger_next.duplicate()
		danger_next.clear()
		_rebuild_danger()
		Audio.sfx("thunder")
		if not Game.headless_sim:
			Fx.spawn(self, "lightning", s.graph.pos(str(danger[0])) + Vector3(0, 2.5, 0))
			s.cam_rig.look_at_point(s.graph.pos(str(danger[0])))
		await s.hud.banner(Loc.t("CASAS DE PERIGO!"), Color("#FF4A5A"), 0.9)
		await s.hud.say("confete", Loc.t("As casas com [b]raio[/b] estão em perigo nesta rodada! Quem parar nelas perde %d de Ânimo.") % DANGER_LOSS, 1.2)
	if phase == DANGER_EVERY - 1 and r < Game.rounds:
		var reds: Array = s.graph.of_type("red")
		danger_next = Rng.shuffle(reds).slice(0, mini(DANGER_COUNT, reds.size()))
		_rebuild_danger()
		if not danger_next.is_empty():
			if not Game.headless_sim:
				s.cam_rig.look_at_point(s.graph.pos(str(danger_next[0])))
			Audio.sfx("wind")
			await s.hud.say("confete", Loc.t("Psiu! Estou sentindo uma ventania... Na [b]próxima rodada[/b] as casas vermelhas piscando vão ficar [b]em perigo[/b]!"), 1.2)


## Fim da rodada: reordena os turnos pela colocacao do minigame.
func reorder_after_minigame(placements: Array) -> void:
	if placements.size() < Game.players.size():
		return
	var prev: Array = s.order.duplicate()
	var nw := order_from_placements(prev, placements)
	s.order = nw
	if Game.headless_sim:
		return
	var names: Array = []
	for i in nw:
		names.append(Game.players[int(i)].display_name())
	if not order_explained:
		order_explained = true
		await s.hud.say("confete", Loc.t("Festa Agitada: quem foi melhor no minigame joga primeiro! Empates mantêm a ordem anterior."), 1.0)
	Audio.sfx("drumroll")
	await s.hud.banner(Loc.t("Nova ordem!"), Color("#FFE94A"), 0.6)
	await s.hud.say("confete", Loc.t("Ordem da próxima rodada: [b]%s[/b].") % ", ".join(names), 0.9)


# ================================================================ Animo
## Tira Animo (com moedas caindo no chao). Retorna o Animo perdido, ou -1 se o Escudo bloqueou.
func hurt(p: PlayerState, amount: int) -> int:
	if amount <= 0:
		return 0
	if p.shielded:
		await s.take_coins(p, 0)   # estoura o Escudo de Bolha
		return -1
	var lost := -Economy.change_animo(p, -amount)
	var drop := mini(lost, p.coins)
	if drop > 0:
		Economy.add_coins(p, -drop)
		add_pile(p.space_id, drop)
	if not Game.headless_sim:
		var pw: Pawn = s.pawns[p.index]
		pw.model.play_once("hit", "idle")
		Audio.sfx("bonk")
		Audio.voice(p.character_id, "frustracao")
		Fx.spawn(self, "hearts", pw.global_position + Vector3(0, 1.6, 0), 0.8)
		s.hud.float_text(pw.global_position + Vector3(0, 2.2, 0), Loc.t("-%d Ânimo") % lost, PINK, s.cam_rig.cam)
		if drop > 0:
			s.hud.float_text(pw.global_position + Vector3(0.6, 1.6, 0), "-%d" % drop, Color("#FF4A5A"), s.cam_rig.cam)
			Fx.spawn(self, "coin_drain", pw.global_position + Vector3(0, 1.0, 0))
			Audio.sfx("coin_lose", 1.0, -4.0)
	s.hud.refresh()
	if p.animo <= 0:
		await faint(p)
	return lost


func heal(p: PlayerState, amount: int) -> int:
	var real := Economy.change_animo(p, amount)
	if real > 0 and not Game.headless_sim:
		var pw: Pawn = s.pawns[p.index]
		Fx.spawn(self, "hearts", pw.global_position + Vector3(0, 1.2, 0), 1.3)
		Fx.spawn(self, "sparkle", pw.global_position + Vector3(0, 1.2, 0))
		Audio.sfx("collect")
		s.hud.float_text(pw.global_position + Vector3(0, 2.2, 0), Loc.t("+%d Ânimo") % real, Color("#2DBE6C"), s.cam_rig.cam)
		pw.react("happy")
	s.hud.refresh()
	return real


## Animo zerou: desmaio cartunesco (gira estrelinhas), metade das moedas no chao e volta ao inicio.
func faint(p: PlayerState) -> void:
	var nid := p.space_id
	faints += 1
	var half := p.coins / 2
	if half > 0:
		Economy.add_coins(p, -half)
		add_pile(nid, half)
	if not Game.headless_sim:
		var pw: Pawn = s.pawns[p.index]
		s.cam_rig.look_at_point(pw.global_position)
		pw.model.play("defeat")
		_dizzy_stars(pw)
		Audio.sfx("slide")
		Fx.spawn(self, "coin_burst", pw.global_position + Vector3(0, 0.8, 0))
	await s.hud.say("confete", Loc.t("Ih! [b]%s[/b] riu tanto que [b]desmaiou[/b]! Derrubou %d moedas e volta ao início para recuperar o fôlego.") % [p.display_name(), half], 1.2)
	await s.wait(0.6)
	p.prev_space_id = ""
	p.space_id = s.graph.start
	p.animo = Economy.MAX_ANIMO
	if not Game.headless_sim:
		var pw2: Pawn = s.pawns[p.index]
		Fx.spawn(self, "smoke", pw2.global_position + Vector3(0, 0.6, 0))
		Audio.sfx("whoosh")
		pw2.global_position = s.graph.pos(p.space_id) + Vector3(0, 0.1, 0)
		Fx.spawn(self, "sparkle", pw2.global_position + Vector3(0, 0.8, 0), 1.4)
		pw2.model.play_once("jump", "idle")
	s.refresh_pawn_slots()
	s.hud.refresh()


func _dizzy_stars(pw: Pawn) -> void:
	var ring := Node3D.new()
	ring.name = "Dizzy"
	pw.add_child(ring)
	ring.position = Vector3(0, 1.5, 0)
	var tex := Data.icon("star")
	for i in 4:
		var sp := Sprite3D.new()
		sp.texture = tex
		sp.pixel_size = 0.0028
		sp.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		sp.no_depth_test = true
		var a := TAU * i / 4.0
		sp.position = Vector3(cos(a) * 0.42, sin(a * 2.0) * 0.06, sin(a) * 0.42)
		ring.add_child(sp)
	var tw := ring.create_tween()
	tw.tween_property(ring, "rotation:y", TAU * 3.0, 2.4)
	tw.tween_callback(ring.queue_free)


# ================================================================ pilhas de moedas
func add_pile(nid: String, amount: int) -> void:
	if amount <= 0 or nid == "":
		return
	piles[nid] = int(piles.get(nid, 0)) + amount
	_rebuild_pile(nid)


## Passou (ou parou) num no: pega a pilha de moedas.
func on_step(p: PlayerState, nid: String) -> void:
	if not piles.has(nid):
		return
	var amount := int(piles[nid])
	piles.erase(nid)
	_rebuild_pile(nid)
	if amount <= 0:
		return
	s.give_coins(p, amount)
	if not Game.headless_sim:
		Fx.spawn(self, "sparkle", s.graph.pos(nid) + Vector3(0, 0.6, 0))
		await s.hud.say("confete", Loc.t("[b]%s[/b] catou uma pilha de %d moedas do chão!") % [p.display_name(), amount], 0.5)


# ================================================================ casas
## Antes do efeito normal da casa. Retorna true se a resolucao deve parar.
func before_land(p: PlayerState) -> bool:
	var nid := p.space_id
	if traps.has(nid) and int(traps[nid]) != p.index:
		p.last_space_type = "red"
		await _trigger_trap(p, nid)
		return true
	if nid in danger:
		Audio.sfx("thunder")
		if not Game.headless_sim:
			Fx.spawn(self, "lightning", s.graph.pos(nid) + Vector3(0, 2.5, 0))
			s.cam_rig.shake(0.2)
		await s.hud.say("confete", Loc.t("Casa em [b]perigo[/b]! Um raio de confete chamuscado assusta [b]%s[/b]!") % p.display_name(), 0.6)
		await hurt(p, DANGER_LOSS)
		if p.space_id != nid:
			p.last_space_type = "red"
			return true
	return false


## Depois do efeito normal da casa (barraca, Bau Lendario).
func after_land(p: PlayerState) -> void:
	var nid := p.space_id
	if stalls.has(nid):
		await _stall(p, nid)
	if nid == chest_spot and p.space_id == nid:
		await _open_chest(p)


func _stall(p: PlayerState, nid: String) -> void:
	var owner := int(stalls[nid])
	if owner < 0:
		if p.coins < STALL_PRICE:
			await s.hud.say("confete", Loc.t("Uma barraca à venda por %d moedas... [b]%s[/b] ainda não tem o suficiente.") % [STALL_PRICE, p.display_name()], 0.5)
			return
		var ai := 0 if (p.is_ai and BoardAI.want_stall(s, p)) else 1
		Audio.sfx("shop_bell")
		var c := await s.hud.choose(p.index, Loc.t("Comprar esta barraca por %d moedas?") % STALL_PRICE, [Loc.t("Sim, quero!"), Loc.t("Não, obrigado")], ai, false, [],
			[Loc.t("Quem parar aqui depois paga %d moedas para você.") % STALL_RENT, Loc.t("Guarde as moedas para outra coisa.")])
		if c == 0 and Economy.spend(p, STALL_PRICE):
			stalls[nid] = p.index
			_rebuild_stall(nid)
			Audio.sfx("purchase")
			if not Game.headless_sim:
				Fx.spawn(self, "confetti", s.graph.pos(nid) + Vector3(0, 1.0, 0), 0.6)
				s.pawns[p.index].react("happy")
			s.hud.refresh()
			await s.hud.say("confete", Loc.t("A barraca agora é de [b]%s[/b]! A bandeirinha já está tremulando.") % p.display_name(), 0.6)
	elif owner != p.index and owner < Game.players.size():
		var o: PlayerState = Game.players[owner]
		var real := Economy.transfer(p, o, STALL_RENT)
		if real > 0:
			Audio.sfx("coin_lose")
			if not Game.headless_sim:
				s.hud.float_text(s.pawns[p.index].global_position + Vector3(0, 2.0, 0), "-%d" % real, Color("#FF4A5A"), s.cam_rig.cam)
				s.hud.float_text(s.pawns[o.index].global_position + Vector3(0, 2.0, 0), "+%d" % real, GOLD, s.cam_rig.cam)
			s.hud.refresh()
			await s.hud.say("confete", Loc.t("Barraca de [b]%s[/b]! [b]%s[/b] compra um docinho por %d moedas.") % [o.display_name(), p.display_name(), real], 0.6)


func _open_chest(p: PlayerState) -> void:
	var nid := chest_spot
	Audio.sfx("chest_open")
	if not Game.headless_sim:
		Fx.spawn(self, "crystal_reveal", s.graph.pos(nid) + Vector3(0, 1.0, 0))
		s.pawns[p.index].model.play_once("surprised", "idle")
	await s.hud.say("confete", Loc.t("O [b]Baú Lendário[/b]! Um item raro de presente para [b]%s[/b]!") % p.display_name(), 0.6)
	if p.items.size() >= Economy.MAX_ITEMS:
		await s.hud.say("confete", Loc.t("Mochila cheia! O baú solta 5 moedas no lugar."), 0.5)
		s.give_coins(p, 5)
	else:
		var offer: Array = Rng.shuffle(CHEST_ITEMS.duplicate()).slice(0, 2)
		var names: Array = []
		var descs: Array = []
		for it in offer:
			names.append(Data.item_name(it))
			descs.append(Data.item_desc(it))
		var ai := BoardAI.chest_pick(s, p, offer) if p.is_ai else 0
		var c := await s.hud.choose(p.index, Loc.t("Baú Lendário: escolha um item!"), names, ai, false, [], descs)
		var it: String = offer[clampi(c, 0, offer.size() - 1)]
		Economy.add_item(p, it)
		Audio.sfx("item_get")
		if not Game.headless_sim:
			s.pawns[p.index].react("happy")
		await s.hud.say("confete", Loc.t("[b]%s[/b] pegou: %s!") % [p.display_name(), Data.item_name(it)], 0.6)
	_place_chest(nid)
	_rebuild_chest()
	if not Game.headless_sim and chest_spot != "":
		Audio.sfx("magic")
		Fx.spawn(self, "crystal_reveal", s.graph.pos(chest_spot) + Vector3(0, 1.0, 0))
		await s.hud.say("confete", Loc.t("O baú sumiu num estalo... e reapareceu em outro canto do tabuleiro!"), 0.6)


func _trigger_trap(p: PlayerState, nid: String) -> void:
	var owner := int(traps[nid])
	traps.erase(nid)
	_rebuild_trap(nid)
	var owner_name: String = Game.players[owner].display_name() if owner >= 0 and owner < Game.players.size() else Loc.t("alguém")
	if p.shielded:
		await s.take_coins(p, 0)
		return
	Audio.sfx("boing")
	await s.hud.say("confete", Loc.t("BOING! A [b]Armadilha de Mola[/b] de %s arremessa [b]%s[/b] %d casas para trás!") % [owner_name, p.display_name(), TRAP_BACK], 0.6)
	var dest := walk_back(nid, TRAP_BACK)
	if not Game.headless_sim:
		var pw: Pawn = s.pawns[p.index]
		var start := pw.global_position
		var target := s.graph.pos(dest) + Vector3(0, 0.1, 0)
		pw.model.play("fall")
		Audio.sfx("whoosh")
		var tw := pw.create_tween()
		tw.tween_method(func(t: float) -> void:
			var q := start.lerp(target, t)
			q.y += sin(t * PI) * 4.0
			pw.global_position = q
			pw.model.rotation.x = t * TAU * 2.0
			s.cam_rig.target_pos = q, 0.0, 1.0, 1.2).set_trans(Tween.TRANS_SINE)
		await tw.finished
		pw.model.rotation.x = 0.0
		pw.land()
		Fx.spawn(self, "landing_puff", target)
		Audio.sfx("crash")
		s.cam_rig.shake(0.2)
	p.prev_space_id = ""
	p.space_id = dest
	s.refresh_pawn_slots()
	await hurt(p, TRAP_LOSS)


# ================================================================ itens
## Usa um item de travessura. Retorna {} se nao foi usado (sem alvo/cancelado), {"ok": true} caso contrario.
func use_item(p: PlayerState, item: String) -> Dictionary:
	match item:
		"bexiga", "torta":
			var r := int(ITEM_RANGE[item])
			var cands := rivals_in_range(p, r)
			if cands.is_empty():
				await s.hud.say("confete", Loc.t("Nenhum rival ao alcance (até %d casa%s)!") % [r, "" if r == 1 else "s"], 0.6)
				return {}
			var ai := BoardAI.mischief_target(s, p, item) if p.is_ai else -1
			var idx := await _pick_from(p, Loc.t("%s em quem?") % Data.item_name(item), cands, ai)
			if idx < 0:
				return {}
			_consume(p, item)
			var o: PlayerState = Game.players[idx]
			await _throw(p, o, item)
			await hurt(o, int(ITEM_DAMAGE[item]))
		"tambor":
			var cands2 := rivals_in_range(p, int(ITEM_RANGE["tambor"]))
			if cands2.is_empty():
				await s.hud.say("confete", Loc.t("Ninguém perto o bastante para ouvir o tambor!"), 0.6)
				return {}
			_consume(p, item)
			await _drum(p)
			for i in cands2:
				var o2: PlayerState = Game.players[int(i)]
				var res := await hurt(o2, int(ITEM_DAMAGE["tambor"]))
				if res >= 0:
					o2.dice_penalty = DRUM_DICE
			await s.hud.say("confete", Loc.t("TUM-TUM-TUM! Os vizinhos ficaram zonzos: -%d no próximo dado!") % DRUM_DICE, 0.6)
		"lanche":
			if p.animo >= Economy.MAX_ANIMO:
				await s.hud.say("confete", Loc.t("O Ânimo de [b]%s[/b] já está cheio! Guarde o lanche.") % p.display_name(), 0.6)
				return {}
			_consume(p, item)
			_show_model(p, item)
			heal(p, SNACK_GAIN)
			await s.hud.say("confete", Loc.t("Nham! [b]%s[/b] recupera o Ânimo com um Lanche Energético.") % p.display_name(), 0.5)
		"mola":
			if not can_trap(p):
				await s.hud.say("confete", Loc.t("Não dá para armar a mola aqui!"), 0.6)
				return {}
			_consume(p, item)
			traps[p.space_id] = p.index
			_rebuild_trap(p.space_id)
			Audio.sfx("gear")
			if not Game.headless_sim:
				Fx.spawn(self, "sparkle", s.graph.pos(p.space_id) + Vector3(0, 0.4, 0))
			await s.hud.say("confete", Loc.t("[b]%s[/b] armou uma Armadilha de Mola nesta casa. Cuidado onde pisam!") % p.display_name(), 0.5)
		_:
			return {}
	s.hud.refresh()
	return {"ok": true}


func _consume(p: PlayerState, item: String) -> void:
	mischief_used += 1
	Economy.remove_item(p, item)
	p.stats["items_used"] = int(p.stats["items_used"]) + 1
	Audio.sfx("item_use")
	if not Game.headless_sim:
		s.hud.banner(Data.item_name(item) + "!", Color(str(Data.items[item].get("color", "#FFFFFF"))), 0.4)


func _pick_from(p: PlayerState, title: String, cands: Array, ai_pick: int) -> int:
	var names: Array = []
	var d := distances_from(p.space_id)
	for i in cands:
		var o: PlayerState = Game.players[int(i)]
		names.append(Loc.t("%s  (%d moedas, Ânimo %d, %d casa%s)") % [o.display_name(), o.coins, o.animo, int(d.get(o.space_id, 0)), "" if int(d.get(o.space_id, 0)) == 1 else "s"])
	var pick := maxi(0, cands.find(ai_pick))
	var c := await s.hud.choose(p.index, title, names, pick, true)
	if c < 0:
		return -1
	return int(cands[c])


func _item_node(item: String) -> Node3D:
	var path := "res://assets/props/items/item_%s.glb" % item
	if not ResourceLoader.exists(path):
		return null
	var m: Node3D = (load(path) as PackedScene).instantiate()
	add_child(m)
	Toon.apply(m, true, 0.4)
	return m


func _show_model(p: PlayerState, item: String) -> void:
	if Game.headless_sim:
		return
	var pw: Pawn = s.pawns[p.index]
	var m := _item_node(item)
	if m == null:
		return
	m.global_position = pw.global_position + Vector3(0, 1.6, 0)
	m.scale = Vector3.ZERO
	pw.model.play_once("cheer_jump", "idle")
	var tw := m.create_tween()
	tw.tween_property(m, "scale", Vector3.ONE * 1.6, 0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.parallel().tween_property(m, "rotation:y", TAU, 0.9)
	tw.tween_property(m, "scale", Vector3.ZERO, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
	tw.tween_callback(m.queue_free)


## Projetil em arco (bexiga ou torta) do jogador ate o alvo.
func _throw(p: PlayerState, o: PlayerState, item: String) -> void:
	if Game.headless_sim:
		return
	var pa: Pawn = s.pawns[p.index]
	var pb: Pawn = s.pawns[o.index]
	pa.face(pb.global_position)
	pa.model.play_once("throw", "idle")
	var a := pa.global_position + Vector3(0, 1.3, 0)
	var b := pb.global_position + Vector3(0, 1.0, 0)
	s.cam_rig.look_at_point((a + b) * 0.5)
	await s.wait(0.3)
	var m := _item_node(item)
	Audio.sfx("whoosh")
	var dur := clampf(a.distance_to(b) * 0.09, 0.6, 1.3)
	var h := clampf(a.distance_to(b) * 0.35, 1.2, 4.0)
	if m:
		m.scale = Vector3.ONE * 1.3
		var tw := m.create_tween()
		tw.tween_method(func(t: float) -> void:
			var q := a.lerp(b, t)
			q.y += sin(t * PI) * h
			m.global_position = q
			m.rotation = Vector3(t * TAU * (1.5 if item == "bexiga" else 0.5), t * TAU, 0.0)
			# bexiga balanca (amassa e estica no ar)
			if item == "bexiga":
				var w := sin(t * TAU * 3.0) * 0.12
				m.scale = Vector3.ONE * 1.3 * Vector3(1.0 + w, 1.0 - w, 1.0 + w), 0.0, 1.0, dur)
		await tw.finished
		m.queue_free()
	if item == "bexiga":
		Audio.sfx("splash")
		Fx.spawn(self, "splash", b, 1.8)
		Fx.spawn(self, "splash", b + Vector3(0, 0.3, 0), 1.2)
	else:
		Audio.sfx("pop")
		Fx.spawn(self, "landing_puff", b, 1.4)
		Fx.spawn(self, "confetti", b, 0.35)
		_splat_face(pb)
	pb.model.play_once("surprised", "idle")
	s.cam_rig.shake(0.12)
	s.cam_rig.follow(pa)


## Chantili na cara: uma "mascara" de creme que some depois de um tempo.
func _splat_face(pw: Pawn) -> void:
	var mi := MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = 0.32
	sm.height = 0.3
	mi.mesh = sm
	mi.material_override = Toon.flat(Color("#FFF6E5"), 0.4)
	pw.add_child(mi)
	mi.position = Vector3(0, 1.0, 0)
	mi.scale = Vector3(1.0, 0.8, 0.6)
	var tw := mi.create_tween()
	tw.tween_interval(1.4)
	tw.tween_property(mi, "scale", Vector3.ZERO, 0.4).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
	tw.tween_callback(mi.queue_free)


## Ondas sonoras do tambor (aneis que se expandem).
func _drum(p: PlayerState) -> void:
	if Game.headless_sim:
		return
	var pw: Pawn = s.pawns[p.index]
	_show_model(p, "tambor")
	s.cam_rig.look_at_point(pw.global_position)
	for k in 3:
		Audio.sfx("stomp", 0.9 + k * 0.1)
		var mi := MeshInstance3D.new()
		var tm := TorusMesh.new()
		tm.inner_radius = 0.5
		tm.outer_radius = 0.62
		mi.mesh = tm
		var mat := StandardMaterial3D.new()
		mat.albedo_color = Color(0.7, 0.45, 1.0, 0.8)
		mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		mat.emission_enabled = true
		mat.emission = Color("#B07CFF")
		mat.emission_energy_multiplier = 1.5
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		mi.material_override = mat
		add_child(mi)
		mi.global_position = pw.global_position + Vector3(0, 0.4, 0)
		var tw := mi.create_tween()
		tw.tween_property(mi, "scale", Vector3(9, 1.5, 9), 0.9).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
		tw.parallel().tween_property(mat, "albedo_color:a", 0.0, 0.9)
		tw.tween_callback(mi.queue_free)
		s.cam_rig.shake(0.1)
		Fx.spawn(self, "notes", pw.global_position + Vector3(0, 1.4, 0))
		await s.wait(0.3)


# ================================================================ IA (valor de casa)
func ai_space_value(p: PlayerState, nid: String) -> float:
	var v := 0.0
	v += float(piles.get(nid, 0)) * 0.8
	if nid == chest_spot:
		v += 6.0 if p.items.size() < Economy.MAX_ITEMS else 2.0
	if not p.shielded:
		if nid in danger:
			v -= 4.0 + (6.0 if p.animo <= DANGER_LOSS else 0.0)
		if traps.has(nid) and int(traps[nid]) != p.index:
			v -= 6.0
	if stalls.has(nid):
		var ow := int(stalls[nid])
		if ow < 0 and p.coins >= STALL_PRICE:
			v += 2.0
		elif ow >= 0 and ow != p.index:
			v -= 2.5
		elif ow == p.index:
			v += 0.5
	return v


## Bonus de caminho: pilhas de moedas recolhidas ao passar (segue a 1a saida).
func ai_path_bonus(p: PlayerState, first: String, steps: int) -> float:
	var cur := first
	var n := 0
	var acc := 0.0
	var guard := 0
	while guard < 60:
		guard += 1
		acc += float(piles.get(cur, 0)) * 0.6
		if s.graph.counts_step(cur):
			n += 1
			if n >= steps:
				break
		var ex := s.exits_for(p, cur)
		if ex.is_empty():
			break
		cur = str(ex[0])
	return acc


# ================================================================ save
func snapshot() -> Dictionary:
	return {"piles": piles.duplicate(), "stalls": stalls.duplicate(), "danger": danger.duplicate(),
		"danger_next": danger_next.duplicate(), "traps": traps.duplicate(), "chest": chest_spot, "explained": order_explained}


func restore(d: Dictionary) -> void:
	piles.clear()
	for k in d.get("piles", {}):
		piles[str(k)] = int(d["piles"][k])
	stalls.clear()
	for k in d.get("stalls", {}):
		stalls[str(k)] = int(d["stalls"][k])
	traps.clear()
	for k in d.get("traps", {}):
		traps[str(k)] = int(d["traps"][k])
	danger.clear()
	for k in d.get("danger", []):
		danger.append(str(k))
	danger_next.clear()
	for k in d.get("danger_next", []):
		danger_next.append(str(k))
	chest_spot = str(d.get("chest", ""))
	order_explained = bool(d.get("explained", false))
	_rebuild_visuals()


# ================================================================ visuais
func _rebuild_visuals() -> void:
	if Game.headless_sim:
		return
	for k in _vis.keys():
		if is_instance_valid(_vis[k]):
			(_vis[k] as Node).queue_free()
	_vis.clear()
	for k in piles:
		_rebuild_pile(k)
	for k in stalls:
		_rebuild_stall(k)
	for k in traps:
		_rebuild_trap(k)
	_rebuild_danger()
	_rebuild_chest()


func _drop_vis(key: String) -> void:
	if _vis.has(key):
		if is_instance_valid(_vis[key]):
			(_vis[key] as Node).queue_free()
		_vis.erase(key)


## Lado da casa (perpendicular ao caminho) para colocar props sem cobrir os peoes.
func _side(nid: String, dist: float) -> Vector3:
	var nx: Array = s.graph.node(nid).get("next", [])
	var d := Vector3(0, 0, 1)
	if not nx.is_empty():
		d = s.graph.pos(str(nx[0])) - s.graph.pos(nid)
		d.y = 0
		if d.length() < 0.01:
			d = Vector3(0, 0, 1)
	d = d.normalized()
	return Vector3(-d.z, 0, d.x) * dist


func _rebuild_pile(nid: String) -> void:
	if Game.headless_sim:
		return
	_drop_vis("pile_" + nid)
	var amount := int(piles.get(nid, 0))
	if amount <= 0 or _coin_scene == null:
		return
	var root := Node3D.new()
	root.name = "Pile_" + nid
	add_child(root)
	root.global_position = s.graph.pos(nid) + _side(nid, -0.62) + Vector3(0, 0.12, 0)
	var spin := Node3D.new()
	spin.name = "Spin"
	root.add_child(spin)
	var n := clampi(amount, 1, 15)
	for i in n:
		var c: Node3D = _coin_scene.instantiate()
		spin.add_child(c)
		var col := i % 3
		var row := i / 3
		var a := TAU * col / 3.0 + row * 0.5
		var r := 0.0 if n <= 2 else 0.15
		c.position = Vector3(cos(a) * r, row * 0.06 + (0.0 if col == 0 else 0.0), sin(a) * r)
		c.rotation = Vector3(PI / 2 + sin(i * 1.7) * 0.18, i * 0.9, cos(i * 1.3) * 0.15)
		c.scale = Vector3.ONE * 0.75
		Toon.apply(c, true, 0.6)
	var light := OmniLight3D.new()
	light.light_color = Color("#FFD86B")
	light.light_energy = 0.9
	light.omni_range = 1.6
	light.position.y = 0.6
	root.add_child(light)
	var l := Label3D.new()
	l.text = "%d" % amount
	l.font = load("res://assets/ui/fonts/baloo-2-latin-800-normal.woff2")
	l.font_size = 72
	l.outline_size = 18
	l.modulate = Color("#FFE94A")
	l.outline_modulate = Color("#5A3A22")
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.pixel_size = 0.004
	l.position = Vector3(0, 0.25 + (n / 3) * 0.06 + 0.25, 0)
	root.add_child(l)
	_vis["pile_" + nid] = root
	Fx.spawn(self, "sparkle", root.global_position + Vector3(0, 0.3, 0), 0.7)


func _rebuild_stall(nid: String) -> void:
	if Game.headless_sim:
		return
	_drop_vis("stall_" + nid)
	if not stalls.has(nid):
		return
	var owner := int(stalls[nid])
	var root := Node3D.new()
	root.name = "Stall_" + nid
	add_child(root)
	var sc: PackedScene = load("res://assets/props/agitada/barraca.glb")
	var m: Node3D = sc.instantiate()
	root.add_child(m)
	root.global_position = s.graph.pos(nid) + _side(nid, 1.05)
	var to := s.graph.pos(nid)
	to.y = root.global_position.y
	if root.global_position.distance_to(to) > 0.01:
		root.look_at(to, Vector3.UP)
		root.rotate_y(PI)
	root.scale = Vector3.ONE * 0.9
	var col := Color("#FFF6E5") if owner < 0 else Game.players[owner].color()
	for mi in m.find_children("*", "MeshInstance3D", true, false):
		var mm := mi as MeshInstance3D
		for si in mm.mesh.get_surface_count():
			var mat := mm.get_active_material(si)
			if mat is StandardMaterial3D and (mat as StandardMaterial3D).resource_name.begins_with("stall_color"):
				var nm := (mat as StandardMaterial3D).duplicate() as StandardMaterial3D
				nm.albedo_color = col
				mm.set_surface_override_material(si, nm)
	Toon.apply(m, true, 0.25)
	var l := Label3D.new()
	l.font = load("res://assets/ui/fonts/baloo-2-latin-800-normal.woff2")
	l.font_size = 64
	l.outline_size = 16
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.pixel_size = 0.004
	l.position = Vector3(0, 1.95, 0)
	l.outline_modulate = Color("#5A3A22")
	if owner < 0:
		l.text = Loc.t("À venda · %d") % STALL_PRICE
		l.modulate = Color("#FFE94A")
	else:
		l.text = Game.players[owner].display_name()
		l.modulate = col.lightened(0.25)
	root.add_child(l)
	_vis["stall_" + nid] = root


func _rebuild_trap(nid: String) -> void:
	if Game.headless_sim:
		return
	_drop_vis("trap_" + nid)
	if not traps.has(nid):
		return
	var m := _item_node("mola")
	if m == null:
		return
	m.global_position = s.graph.pos(nid) + _side(nid, 0.5) + Vector3(0, 0.12, 0)
	m.scale = Vector3.ONE * 1.5
	m.name = "Trap_" + nid
	_vis["trap_" + nid] = m


func _rebuild_danger() -> void:
	if Game.headless_sim:
		return
	for k in _vis.keys():
		if str(k).begins_with("danger_"):
			_drop_vis(str(k))
	for nid in danger:
		_danger_marker(str(nid), true)
	for nid in danger_next:
		if not (nid in danger):
			_danger_marker(str(nid), false)


func _danger_marker(nid: String, active: bool) -> void:
	var root := Node3D.new()
	root.name = "Danger_" + nid
	add_child(root)
	root.global_position = s.graph.pos(nid)
	var disc := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = 0.82
	cm.bottom_radius = 0.82
	cm.height = 0.03
	cm.radial_segments = 32
	disc.mesh = cm
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(1.0, 0.2, 0.25, 0.45 if active else 0.25)
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.emission_enabled = true
	mat.emission = Color("#FF2A3A")
	mat.emission_energy_multiplier = 1.6 if active else 0.6
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	disc.material_override = mat
	disc.position.y = 0.2
	disc.name = "Disc"
	root.add_child(disc)
	var sp := Sprite3D.new()
	sp.name = "Bolt"
	sp.texture = Data.icon("perigo")
	sp.pixel_size = 0.005 if active else 0.0035
	sp.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	sp.position.y = 2.0 if active else 1.5
	sp.modulate = Color.WHITE if active else Color(1, 1, 1, 0.75)
	root.add_child(sp)
	if active:
		var light := OmniLight3D.new()
		light.name = "Light"
		light.light_color = Color("#FF3A4A")
		light.light_energy = 1.4
		light.omni_range = 2.4
		light.position.y = 0.8
		root.add_child(light)
	root.set_meta("active", active)
	_vis["danger_" + nid] = root


func _rebuild_chest() -> void:
	if Game.headless_sim:
		return
	_drop_vis("chest")
	if chest_spot == "":
		return
	var root := Node3D.new()
	root.name = "LegendChest"
	add_child(root)
	root.global_position = s.graph.pos(chest_spot) + _side(chest_spot, 0.95)
	var m: Node3D = (load("res://assets/props/agitada/bau_lendario.glb") as PackedScene).instantiate()
	m.name = "Model"
	root.add_child(m)
	var to := s.graph.pos(chest_spot)
	to.y = root.global_position.y
	if root.global_position.distance_to(to) > 0.01:
		root.look_at(to, Vector3.UP)
	m.scale = Vector3.ONE * 1.25
	Toon.apply(m, true, 0.5)
	var light := OmniLight3D.new()
	light.light_color = Color("#C9A8FF")
	light.light_energy = 1.5
	light.omni_range = 2.6
	light.position.y = 1.0
	root.add_child(light)
	_vis["chest"] = root


func _process(delta: float) -> void:
	if Game.headless_sim:
		return
	_t += delta
	for k in _vis:
		var n: Node3D = _vis[k]
		if not is_instance_valid(n):
			continue
		var key := str(k)
		if key.begins_with("pile_"):
			var sp := n.get_node_or_null("Spin") as Node3D
			if sp:
				sp.rotation.y += delta * 0.8
				sp.position.y = sin(_t * 2.5 + n.global_position.x) * 0.03
		elif key.begins_with("danger_"):
			var act := bool(n.get_meta("active", false))
			var pulse := 0.5 + 0.5 * sin(_t * (6.0 if act else 2.5))
			var disc := n.get_node_or_null("Disc") as MeshInstance3D
			if disc and disc.material_override:
				(disc.material_override as StandardMaterial3D).emission_energy_multiplier = (0.8 + pulse * 2.2) if act else (0.3 + pulse * 0.6)
			var bolt := n.get_node_or_null("Bolt") as Node3D
			if bolt:
				bolt.position.y = (2.0 if act else 1.5) + sin(_t * 3.0) * 0.08
			var li := n.get_node_or_null("Light") as OmniLight3D
			if li:
				li.light_energy = 0.6 + pulse * 1.6
		elif key == "chest":
			var m := n.get_node_or_null("Model") as Node3D
			if m:
				m.position.y = 0.08 + sin(_t * 2.0) * 0.06
				m.rotation.y = sin(_t * 0.8) * 0.15
			if fmod(_t, 1.6) < delta:
				Fx.spawn(self, "sparkle", n.global_position + Vector3(0, 0.8, 0), 0.6)
