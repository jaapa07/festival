class_name BoardSession
extends Node3D
## Controlador da partida no tabuleiro (maquina de estados executada como corrotina).
## Estados: SETUP, OPENING, TURN_START, ITEM_PHASE, ROLL, MOVE, SPACE_RESOLVE,
##          MINIGAME_SELECT, MINIGAME, ROUND_END, FINAL_FIVE, BONUS, PODIUM

signal state_changed(state: String)
signal match_finished(results: Dictionary)

const BONUSES := {
	"minigame_coins": "Mestre dos Minigames: mais moedas ganhas em minigames",
	"spaces_moved": "Andarilho: mais casas percorridas",
	"event_spaces": "Curioso: mais casas de evento visitadas",
	"items_used": "Inventor: mais itens usados",
	"max_turn_coins": "Sortudo: mais moedas recebidas em um único turno",
	"least_moved": "Preguiçoso: menos casas percorridas",
}

var graph: BoardGraph
var rules: BoardRules
var hud: BoardHUD
var cam_rig: CameraRig
var world: Node3D
var env_root: Node3D
var spaces_root: Node3D
var pawns: Dictionary = {}          # index -> Pawn
var tiles: Dictionary = {}          # node id -> Node3D
var crystal_spot: String = ""
var crystal_node: Node3D
var bank_pot: int = 0
var current_round: int = 1
var order: Array = []
var final_stretch := false
var state: String = "SETUP"
var minigame_layer: Node
var turn_player: int = -1
var sim_speed := false
var _resume: Dictionary = {}
var board_info: Dictionary = {}
var agitada: Agitada = null          # regra opcional "Festa Agitada" (null quando desligada)
var last_placements: Array = []      # colocacao do ultimo minigame da rodada


func _ready() -> void:
	sim_speed = Game.headless_sim
	if Game.players.is_empty():
		Game.default_players(1)
		Game.reset_for_match()
	_build()
	if not Game.headless_sim:
		run.call_deferred()


# ================================================================ construcao
func _build() -> void:
	board_info = Data.boards.get(Game.board_id, {})
	graph = BoardGraph.load_board(Game.board_id)
	world = Node3D.new()
	world.name = "World"
	add_child(world)
	var env_path := "res://scenes/boards/%s.tscn" % Game.board_id
	if ResourceLoader.exists(env_path) and not Game.headless_sim:
		env_root = (load(env_path) as PackedScene).instantiate()
	else:
		env_root = _fallback_env()
	world.add_child(env_root)
	var rules_path := "res://scripts/boards/%s_rules.gd" % Game.board_id
	if ResourceLoader.exists(rules_path):
		rules = (load(rules_path) as GDScript).new()
	else:
		rules = BoardRules.new()
	rules.name = "Rules"
	add_child(rules)
	rules.setup(self)
	spaces_root = Node3D.new()
	spaces_root.name = "Spaces"
	world.add_child(spaces_root)
	if not Game.headless_sim:
		_spawn_tiles()
	for p in Game.players:
		var pw := Pawn.new()
		world.add_child(pw)
		if not Game.headless_sim:
			pw.setup(p)
		else:
			pw.player = p
		pawns[p.index] = pw
		if p.space_id == "" or not graph.nodes.has(p.space_id):
			p.space_id = graph.start
		pw.global_position = _pawn_slot(p.space_id, p.index)
	rules.refresh_visuals(true)
	cam_rig = CameraRig.new()
	world.add_child(cam_rig)
	if Save.has_match() and str(Save.match_snapshot.get("board", "")) == Game.board_id and Game.mode == str(Save.match_snapshot.get("mode", "")) and bool(Save.match_snapshot.get("resume", false)):
		_resume = Save.match_snapshot
		Game.rules_agitada = bool(_resume.get("agitada_on", false))
	if Agitada.is_active():
		agitada = Agitada.new()
		world.add_child(agitada)
		agitada.setup(self)
	hud = BoardHUD.new()
	add_child(hud)
	hud.setup(self)
	if not Game.headless_sim:
		var pm := PauseMenu.new()
		pm.session = self
		add_child(pm)
	minigame_layer = Node.new()
	minigame_layer.name = "MinigameLayer"
	add_child(minigame_layer)
	if not Game.headless_sim:
		crystal_node = Node3D.new()
		world.add_child(crystal_node)
		var c: Node3D = (load("res://assets/props/crystal.glb") as PackedScene).instantiate()
		c.name = "Gem"
		crystal_node.add_child(c)
		c.position.y = 0.9
		c.scale = Vector3.ONE * 1.3
		Toon.apply(c, false, 0.6)
		var light := OmniLight3D.new()
		light.light_color = Color("#9DF3FF")
		light.light_energy = 1.6
		light.omni_range = 3.5
		light.position.y = 1.4
		crystal_node.add_child(light)
		crystal_node.visible = false


func _fallback_env() -> Node3D:
	var n := Node3D.new()
	n.name = "FallbackEnv"
	var we := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color("#9fd6ff")
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.8, 0.85, 1.0)
	e.ambient_light_energy = 0.7
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	we.environment = e
	n.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-55, -35, 0)
	sun.shadow_enabled = true
	n.add_child(sun)
	return n


func _spawn_tiles() -> void:
	var dot_scene: PackedScene = load("res://assets/props/path_dot.glb")
	var dot_points: Array[Vector3] = []
	for nid in graph.nodes:
		var t := graph.type_of(nid)
		var path := "res://assets/props/spaces/space_%s.glb" % t
		if not ResourceLoader.exists(path):
			path = "res://assets/props/spaces/space_blue.glb"
		var tile: Node3D = (load(path) as PackedScene).instantiate()
		tile.name = "S_" + nid
		spaces_root.add_child(tile)
		tile.global_position = graph.pos(nid)
		var nx: Array = graph.node(nid).get("next", [])
		if not nx.is_empty():
			var d := graph.pos(str(nx[0])) - graph.pos(nid)
			tile.rotation.y = atan2(d.x, d.z)
		if t in ["junction", "gate"]:
			tile.scale = Vector3.ONE * 0.55
		elif t in BoardGraph.PASS_TYPES:
			tile.scale = Vector3.ONE * 1.15
		Toon.apply(tile, true, 0.15)
		tiles[nid] = tile
		# pontinhos do caminho
		for n2 in nx:
			var a := graph.pos(nid)
			var b := graph.pos(str(n2))
			var dist := a.distance_to(b)
			var steps := int(dist / 0.42)
			for k in range(1, steps):
				var f := float(k) / steps
				if f < 0.32 or f > 0.68 and dist < 1.6:
					continue
				dot_points.append(a.lerp(b, f))
	# pontinhos do caminho em um unico MultiMesh
	var tmp := dot_scene.instantiate()
	var dot_mi: MeshInstance3D = tmp.find_children("*", "MeshInstance3D", true, false)[0]
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = dot_mi.mesh
	mm.instance_count = dot_points.size()
	for i in dot_points.size():
		mm.set_instance_transform(i, Transform3D(Basis.IDENTITY, dot_points[i]))
	tmp.free()
	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = mm
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	spaces_root.add_child(mmi)
	# predios de loja e banco
	for nid in graph.of_type("shop"):
		_deco("res://assets/props/shop_building.glb", nid)
	for nid in graph.of_type("bank"):
		_deco("res://assets/props/bank_building.glb", nid)


func _deco(path: String, nid: String) -> void:
	var b: Node3D = (load(path) as PackedScene).instantiate()
	spaces_root.add_child(b)
	var off: Array = graph.node(nid).get("deco", [0, 0, -1.6])
	b.global_position = graph.pos(nid) + Vector3(float(off[0]), float(off[1]), float(off[2]))
	b.look_at(graph.pos(nid) + Vector3(0, b.global_position.y - graph.pos(nid).y, 0), Vector3.UP)
	b.rotate_y(PI)
	Toon.apply(b, true, 0.2)


func _pawn_slot(nid: String, index: int) -> Vector3:
	var base := graph.pos(nid) + Vector3(0, 0.1, 0)
	var others := 0
	var my_rank := 0
	for p in Game.players:
		if p.space_id == nid:
			if p.index < index:
				my_rank += 1
			others += 1
	if others <= 1:
		return base
	var ang := TAU * my_rank / others + 0.6
	return base + Vector3(cos(ang), 0, sin(ang)) * 0.42


func refresh_pawn_slots(except: int = -1) -> void:
	for p in Game.players:
		if p.index == except:
			continue
		var pw: Pawn = pawns[p.index]
		var want := _pawn_slot(p.space_id, p.index)
		if Game.headless_sim:
			pw.global_position = want
		elif pw.global_position.distance_to(want) > 0.05:
			var tw := pw.create_tween()
			tw.tween_property(pw, "global_position", want, 0.25)


# ================================================================ util
func wait(t: float) -> void:
	if sim_speed:
		return
	await get_tree().create_timer(t / maxf(float(Game.settings.get("ai_speed", 1.0)) if _all_ai() else 1.0, 0.25), false).timeout


func _all_ai() -> bool:
	for p in Game.players:
		if not p.is_ai:
			return false
	return true


func set_state(s: String) -> void:
	state = s
	state_changed.emit(s)


func crystal_price() -> int:
	return int(board_info.get("crystal_price", 20))


func flags_for(p: PlayerState) -> Dictionary:
	var f := rules.flags.duplicate()
	f["key"] = p != null and p.key_active
	return f


func exits_for(p: PlayerState, nid: String) -> Array:
	var ex := graph.exits(nid, flags_for(p))
	if ex.is_empty():
		# seguranca: nunca deixar sem saida (abre todas as arestas)
		ex = graph.node(nid).get("next", []).duplicate()
	return ex


func has_closed_gate_near(p: PlayerState) -> bool:
	var f := flags_for(p)
	var cur := p.space_id
	for _i in 10:
		var n: Dictionary = graph.node(cur)
		for nx in n.get("next", []):
			if n.get("cond", {}).has(nx) and "key" in str(n["cond"][nx]) and not BoardGraph.flag_ok(str(n["cond"][nx]), f):
				return true
		var ex := graph.exits(cur, f)
		if ex.is_empty():
			return false
		cur = str(ex[0])
	return false


func give_coins(p: PlayerState, amount: int, show: bool = true) -> int:
	var real := Economy.add_coins(p, amount)
	if show and not Game.headless_sim:
		var pw: Pawn = pawns[p.index]
		if real > 0:
			Fx.spawn(world, "coin_burst", pw.global_position + Vector3(0, 1.2, 0))
			Audio.sfx("coin_gain")
			hud.coin_fly(cam_rig.cam.unproject_position(pw.global_position + Vector3(0, 1.4, 0)), p.index, mini(real, 10))
			hud.float_text(pw.global_position + Vector3(0, 2.0, 0), "+%d" % real, Color("#FFC83D"), cam_rig.cam)
		elif real < 0:
			Fx.spawn(world, "coin_drain", pw.global_position + Vector3(0, 1.2, 0))
			Audio.sfx("coin_lose")
			hud.float_text(pw.global_position + Vector3(0, 2.0, 0), "%d" % real, Color("#FF4A5A"), cam_rig.cam)
	return real


func take_coins(p: PlayerState, amount: int, negative_effect: bool = true) -> int:
	if negative_effect and p.shielded:
		p.shielded = false
		Fx.spawn(world, "shield_bubble", pawns[p.index].global_position + Vector3(0, 0.8, 0))
		Audio.sfx("shield")
		hud.refresh()
		await hud.say("confete", Loc.t("O Escudo de Bolha de [b]%s[/b] estourou e bloqueou o efeito!") % p.display_name(), 1.0)
		return 0
	return -give_coins(p, -amount)


func snapshot() -> Dictionary:
	var ps: Array = []
	for p in Game.players:
		ps.append(p.to_dict())
	return {
		"resume": true, "mode": Game.mode, "board": Game.board_id, "round": current_round, "rounds": Game.rounds,
		"order": order, "players": ps, "crystal": crystal_spot, "bank": bank_pot, "rules": rules.snapshot(),
		"final": final_stretch, "rng": Rng.get_state(), "bonus": Game.bonus_enabled,
		"agitada_on": agitada != null, "agitada": agitada.snapshot() if agitada else {},
	}


func _restore(d: Dictionary) -> void:
	current_round = int(d.get("round", 1))
	Game.rounds = int(d.get("rounds", Game.rounds))
	Game.bonus_enabled = bool(d.get("bonus", true))
	order = d.get("order", [0, 1, 2, 3])
	var ps: Array = d.get("players", [])
	Game.players.clear()
	for pd in ps:
		Game.players.append(PlayerState.from_dict(pd))
	for p in Game.players:
		var pw: Pawn = pawns[p.index]
		pw.player = p
	bank_pot = int(d.get("bank", 0))
	final_stretch = bool(d.get("final", false))
	rules.restore(d.get("rules", {}))
	Rng.set_state(int(d.get("rng", 0)))
	_place_crystal(str(d.get("crystal", "")), true)
	if agitada:
		agitada.restore(d.get("agitada", {}))
	refresh_pawn_slots()
	hud.refresh()


# ================================================================ fluxo principal
func run() -> void:
	set_state("OPENING")
	Audio.play_music(str(board_info.get("music", "porto")))
	if not _resume.is_empty():
		_restore(_resume)
		await hud.say("confete", Loc.t("Bem-vindos de volta! Continuando da rodada %d.") % current_round, 1.5)
	else:
		await _opening()
	while current_round <= Game.rounds:
		await play_round()
		current_round += 1
		Save.store_match(snapshot())
	await _finale()


## Executa uma rodada inteira (usado tambem pela simulacao).
func play_round() -> void:
	hud.set_round(current_round, Game.rounds, final_stretch)
	if not final_stretch and Game.rounds >= 5 and current_round == Game.rounds - 4:
		await _final_stretch_event()
	await rules.on_round_start(current_round)
	if agitada:
		await agitada.on_round_start(current_round)
	for pi in order.duplicate():
		await turn(Game.players[int(pi)])
	await minigame_phase()
	if agitada and current_round < Game.rounds:
		await agitada.reorder_after_minigame(last_placements)
	elif current_round < Game.rounds:
		await _winner_first(last_placements)
	set_state("ROUND_END")
	hud.refresh()


## Quem venceu o minigame da rodada comeca a proxima batendo o dado; os demais mantem a ordem.
func _winner_first(placements: Array) -> void:
	if placements.size() < Game.players.size():
		return
	var prev: Array = order.duplicate()
	var winners: Array = prev.filter(func(i: Variant) -> bool: return int(placements[int(i)]) == 1)
	if winners.is_empty() or winners.size() == prev.size():
		return
	var nw: Array = winners.duplicate()
	for i in prev:
		if not (i in winners):
			nw.append(i)
	order = nw
	if Game.headless_sim or nw == prev:
		return
	var names: Array = []
	for i in winners:
		names.append(Game.players[int(i)].display_name())
	await hud.say("confete", Loc.t("Quem venceu o minigame começa a próxima rodada: [b]%s[/b]!") % ", ".join(names), 0.9)


func _opening() -> void:
	cam_rig.look_at_point(graph.pos(graph.start), true)
	var fly: Array = graph.meta.get("flyover", [])
	if not fly.is_empty() and not Game.headless_sim:
		var pts: Array = []
		for f in fly:
			pts.append([Vector3(float(f[0][0]), float(f[0][1]), float(f[0][2])), Vector3(float(f[1][0]), float(f[1][1]), float(f[1][2]))])
		hud.set_visible_panels(false)
		hud.banner(Data.board_name(Game.board_id), Color.WHITE, 2.0)
		await cam_rig.flyover(pts, 8.0)
		hud.set_visible_panels(true)
	cam_rig.release()
	cam_rig.look_at_point(graph.pos(graph.start))
	await hud.say("confete", Loc.t("Olá, olá! Eu sou a [b]Madame Confete[/b] e este é o [b]%s[/b]!") % Data.board_name(Game.board_id))
	await hud.say("confete", rules.intro_text())
	await hud.say("confete", Loc.t("Quem tiver mais [b]Cristais de Festival[/b] depois de %d rodadas vence! Cada Cristal custa %d moedas.") % [Game.rounds, crystal_price()])
	await _decide_order()
	await _place_crystal(Rng.pick(graph.crystal_spots))
	if agitada:
		await agitada.on_opening()


func _decide_order() -> void:
	await hud.say("confete", Loc.t("Primeiro, vamos decidir a ordem! Todos batem o dado de 1 a 10 ao mesmo tempo!"), 1.0)
	var rolls := {}
	var used: Array = []
	var dice: Array = []
	for p in Game.players:
		var v := Rng.range_i(1, 10)
		while v in used:
			v = Rng.range_i(1, 10)
		used.append(v)
		rolls[p.index] = v
		if not Game.headless_sim:
			var d := DiceBlock.new()
			world.add_child(d)
			d.global_position = pawns[p.index].global_position + Vector3(0, 2.3, 0)
			d.setup(range(1, 11), p.color())
			dice.append(d)
	if not Game.headless_sim:
		await wait(1.2)
		for i in dice.size():
			pawns[i].model.play_once("roll_dice", "idle")
			await wait(0.25)
			dice[i].hit(rolls[i])
		await wait(1.2)
		for d in dice:
			d.vanish()
	order = [0, 1, 2, 3].slice(0, Game.players.size())
	order.sort_custom(func(a: int, b: int) -> bool: return rolls[a] > rolls[b])
	var names: Array = []
	for i in order:
		names.append(Game.players[i].display_name())
	await hud.say("confete", Loc.t("A ordem será: [b]%s[/b]!") % ", ".join(names), 1.5)


func _place_crystal(nid: String, instant: bool = false) -> void:
	if nid == "" or not graph.nodes.has(nid):
		nid = str(graph.crystal_spots[0])
	crystal_spot = nid
	if Game.headless_sim or crystal_node == null:
		return
	var target := graph.pos(nid)
	if instant or not crystal_node.visible:
		crystal_node.global_position = target
		crystal_node.visible = true
		if not instant:
			cam_rig.look_at_point(target)
			Fx.spawn(world, "crystal_reveal", target + Vector3(0, 1, 0))
			Audio.sfx("crystal_appear")
			await wait(0.6)
			await hud.say("confete", Loc.t("O Cristal de Festival apareceu! Corram até ele!"), 1.0)
		return
	cam_rig.look_at_point(crystal_node.global_position)
	await wait(0.4)
	Audio.sfx("whoosh")
	var start := crystal_node.global_position
	var tw := create_tween()
	tw.tween_method(func(t: float) -> void:
		var p := start.lerp(target, t)
		p.y += sin(t * PI) * 5.0
		crystal_node.global_position = p
		cam_rig.target_pos = p, 0.0, 1.0, 1.6).set_trans(Tween.TRANS_SINE)
	await tw.finished
	Fx.spawn(world, "crystal_reveal", target + Vector3(0, 1, 0))
	Audio.sfx("crystal_appear")
	await wait(0.6)


func _process(delta: float) -> void:
	if crystal_node and crystal_node.visible and state != "CRYSTAL":
		var gem := crystal_node.get_node_or_null("Gem")
		if gem:
			gem.rotation.y += delta * 1.2
			gem.position.y = 0.9 + sin(Time.get_ticks_msec() * 0.003) * 0.12


func _final_stretch_event() -> void:
	set_state("FINAL_FIVE")
	final_stretch = true
	Audio.sfx("fanfare_short")
	await hud.banner(Loc.t("RETA FINAL!"), Color("#FFE94A"), 1.2)
	var last: Array = []
	var min_c := 999
	for p in Game.players:
		min_c = mini(min_c, p.crystals * 100 + p.coins)
	for p in Game.players:
		if p.crystals * 100 + p.coins == min_c:
			last.append(p)
	await hud.say("confete", Loc.t("Faltam só [b]5 rodadas[/b]! A partir de agora as casas vermelhas tiram o [b]dobro[/b] de moedas!"))
	for p in last:
		await hud.say("confete", Loc.t("E para animar, [b]%s[/b] ganha 10 moedas de incentivo!") % p.display_name(), 1.0)
		give_coins(p, 10)
	hud.set_round(current_round, Game.rounds, true)
	var fm := str(board_info.get("music", "porto")) + "_final"
	if ResourceLoader.exists("res://assets/audio/music/%s.ogg" % fm):
		Audio.play_music(fm)
	else:
		Audio.set_music_pitch(1.08)


# ================================================================ turno
func turn(p: PlayerState) -> void:
	set_state("TURN_START")
	turn_player = p.index
	p.stats["turn_coins"] = 0
	p.key_active = false
	var pw: Pawn = pawns[p.index]
	hud.highlight_player(p.index)
	cam_rig.follow(pw)
	if not Game.headless_sim:
		await _turn_intro(p, pw)
	set_state("ITEM_PHASE")
	var dice_spec := {"faces": range(1, 11), "count": 1, "bonus_zero": 0}
	while true:
		var opts := [Loc.t("Bater o dado"), Loc.t("Usar item (%d)") % p.items.size(), Loc.t("Dado de %s") % p.display_name(), Loc.t("Ver o mapa")]
		var dis: Array = []
		if p.items.is_empty():
			dis.append(1)
		var ai_pick := 0
		var ai_item := ""
		if p.is_ai:
			ai_item = BoardAI.pick_item(self, p)
			if ai_item != "":
				ai_pick = 1
			elif p.ai_level >= 1 and _personal_dice_better(p):
				ai_pick = 2
		var choice := await hud.choose(p.index, Loc.t("%s — o que fazer?") % p.display_name(), opts, ai_pick, false, dis,
			[Loc.t("Dado comum de 1 a 10."), Loc.t("Use um item antes de andar."), Loc.t("Dado pessoal: ") + str(Data.char_dice(p.character_id)), Loc.t("Veja o tabuleiro inteiro.")])
		if choice == 0:
			break
		elif choice == 2:
			dice_spec = {"faces": Data.char_dice(p.character_id), "count": 1, "bonus_zero": int(Data.characters[p.character_id].get("dice_bonus_zero", 0))}
			break
		elif choice == 3:
			await _overview(p)
		elif choice == 1:
			var item := ai_item
			if not p.is_ai:
				var names: Array = []
				var descs: Array = []
				for it in p.items:
					names.append(Data.item_name(it))
					descs.append(Data.item_desc(it))
				var ic := await hud.choose(p.index, Loc.t("Qual item?"), names, 0, true, [], descs)
				if ic < 0:
					continue
				item = p.items[ic]
			var res := await use_item(p, item)
			if res.is_empty():
				if p.is_ai:
					break   # seguranca: a IA nao insiste num item que nao pode usar
				continue
			if res.has("dice"):
				dice_spec = res["dice"]
			break
	set_state("ROLL")
	var steps := await roll(p, dice_spec)
	if agitada and p.dice_penalty > 0:
		var before := steps
		steps = maxi(1, steps - p.dice_penalty) if steps > 0 else 0
		await hud.say("confete", Loc.t("[b]%s[/b] ainda está zonzo do tambor: %d - %d = [b]%d[/b] casas.") % [p.display_name(), before, p.dice_penalty, steps], 0.6)
		p.dice_penalty = 0
	if steps == 0 and int(dice_spec.get("bonus_zero", 0)) > 0:
		await hud.say("confete", Loc.t("Zero! Mas o Tubo rega a sorte: +%d moedas.") % int(dice_spec["bonus_zero"]), 0.8)
		give_coins(p, int(dice_spec["bonus_zero"]))
	set_state("MOVE")
	await move(p, steps)
	set_state("SPACE_RESOLVE")
	if steps > 0:
		await land(p)
	else:
		p.last_space_type = "blue" if p.last_space_type == "" else p.last_space_type
	refresh_pawn_slots()
	hud.refresh()
	await wait(0.4)


## Cinematica curta de inicio de turno: camera mergulha do alto ate o jogador, que acena.
func _turn_intro(p: PlayerState, pw: Pawn) -> void:
	var target := pw.global_position
	if not Game.reduce_motion():
		var high := target + Vector3(0, 13, 6)
		cam_rig.cam.global_position = cam_rig.cam.global_position.lerp(high, 0.6)
		var close := target + Vector3(0, 2.6, 4.2)
		await cam_rig.fly_to(close, target + Vector3(0, 1.0, 0), 0.7)
	pw.face_camera(cam_rig.cam)
	pw.model.play_once("wave", "idle")
	Fx.spawn(world, "sparkle", target + Vector3(0, 0.3, 0), 1.3)
	hud.banner(Loc.t("Vez de %s!") % p.display_name(), p.color().lightened(0.3), 0.6)
	Audio.sfx("turn_start")
	Audio.voice(p.character_id, "fala")
	await wait(0.8)
	cam_rig.release()
	cam_rig.follow(pw)
	await wait(0.25)


## Cinematica da compra do Cristal: o cristal voa em espiral ate o jogador e e absorvido.
func _crystal_cinematic(p: PlayerState) -> void:
	var pw: Pawn = pawns[p.index]
	var gem: Node3D = crystal_node.get_node_or_null("Gem")
	var target := pw.global_position + Vector3(0, 1.6, 0)
	Audio.sfx("magic")
	if not Game.reduce_motion():
		await cam_rig.fly_to(pw.global_position + Vector3(1.2, 2.0, 3.6), pw.global_position + Vector3(0, 1.2, 0), 0.6)
	pw.face_camera(cam_rig.cam)
	pw.model.play("surprised")
	if gem:
		var start := gem.global_position
		var tw := create_tween()
		tw.tween_method(func(t: float) -> void:
			var ang := t * TAU * 2.0
			var r := (1.0 - t) * 1.4
			var q := start.lerp(target, t) + Vector3(cos(ang) * r, sin(t * PI) * 1.5, sin(ang) * r)
			gem.global_position = q
			gem.rotation.y += 0.3, 0.0, 1.0, 1.4).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
		await tw.finished
		var t2 := create_tween()
		t2.tween_property(gem, "scale", gem.scale * 1.8, 0.15).set_trans(Tween.TRANS_BACK)
		t2.tween_property(gem, "scale", Vector3.ZERO, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
		await t2.finished
	crystal_node.visible = false
	if gem:
		gem.scale = Vector3.ONE * 1.3
		gem.position = Vector3(0, 0.9, 0)
	Fx.spawn(world, "crystal_reveal", target, 1.6)
	Fx.spawn(world, "confetti", pw.global_position + Vector3(0, 1.0, 0))
	Fx.spawn(world, "firework", pw.global_position + Vector3(0, 4.0, -1.0))
	cam_rig.shake(0.2)
	Audio.sfx("fanfare_crystal")
	Audio.voice(p.character_id, "vitoria")
	pw.model.play_once("cheer_jump", "victory_pose")
	await hud.banner(Loc.t("CRISTAL!"), Color("#9DF3FF"), 1.0)
	await wait(0.6)
	pw.model.play("idle")
	cam_rig.release()


func _personal_dice_better(p: PlayerState) -> bool:
	var faces: Array = Data.char_dice(p.character_id)
	var dist: Dictionary = graph.distances_to(crystal_spot, flags_for(p))
	var d := int(dist.get(p.space_id, 30))
	if p.coins >= crystal_price() and d in faces:
		return true
	var avg := 0.0
	for f in faces:
		avg += float(f)
	avg /= faces.size()
	return avg >= 4.6 and BoardAI.risk(p) > 0.5


func _overview(p: PlayerState) -> void:
	if Game.headless_sim:
		return
	var ov: Array = graph.meta.get("overview", [])
	if ov.size() >= 2:
		await cam_rig.fly_to(Vector3(float(ov[0][0]), float(ov[0][1]), float(ov[0][2])), Vector3(float(ov[1][0]), float(ov[1][1]), float(ov[1][2])), 1.0)
	hud.hint(Loc.t("Visão geral do tabuleiro — toque ou aperte A para voltar") if Game.is_touch_device() else Loc.t("Visão geral do tabuleiro — aperte A para voltar"))
	if p.is_ai:
		await wait(1.5)
	else:
		while true:
			await get_tree().process_frame
			if get_tree().paused:
				continue
			if InputRouter.just(p.index, "a") or InputRouter.just(p.index, "b") or Input.is_action_just_pressed("ui_accept") or TouchControls.tapped():
				break
	hud.hint("")
	cam_rig.release()
	cam_rig.follow(pawns[p.index])


## Bate um ou mais dados. Retorna a soma.
func roll(p: PlayerState, spec: Dictionary) -> int:
	var faces: Array = spec.get("faces", range(1, 11))
	var count := int(spec.get("count", 1))
	if spec.has("fixed"):
		return int(spec["fixed"])
	var total := 0
	var blocks: Array = []
	var pw: Pawn = pawns[p.index]
	for i in count:
		var v := int(faces[Rng.range_i(0, faces.size() - 1)])
		total += v
		if Game.headless_sim:
			continue
		var d := DiceBlock.new()
		world.add_child(d)
		d.global_position = pw.global_position + Vector3((i - (count - 1) * 0.5) * 0.9, 2.4, 0)
		d.setup(faces, p.color() if i == 0 else Color("#2F7BFF"))
		blocks.append(d)
		hud.hint("" if p.is_ai else (Loc.t("Toque na tela para bater o dado!") if Game.is_touch_device() else Loc.t("Aperte A para bater o dado!")))
		if p.is_ai:
			await wait(BoardAI.think_time() + Rng.range_f(0.0, 0.4))
		else:
			await wait(0.25)
			TouchControls.tapped()
			while not (InputRouter.just(p.index, "a") or Input.is_action_just_pressed("ui_accept") or TouchControls.tapped()):
				await get_tree().process_frame
				if get_tree().paused:
					continue
		hud.hint("")
		pw.model.play_once("roll_dice", "idle")
		await wait(0.18)
		await d.hit(v)
	if not Game.headless_sim:
		await wait(0.5)
		for d in blocks:
			d.vanish()
		if count > 1:
			hud.banner("%d!" % total, Color("#FFE94A"), 0.4)
	return total


func _make_counter(p: PlayerState) -> Label3D:
	if Game.headless_sim:
		return null
	var l := Label3D.new()
	l.font = load("res://assets/ui/fonts/baloo-2-latin-800-normal.woff2")
	l.font_size = 160
	l.outline_size = 36
	l.modulate = p.color().lightened(0.2)
	l.outline_modulate = Color("#5A3A22")
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.pixel_size = 0.004
	l.no_depth_test = true
	l.position = Vector3(0, 2.3, 0)
	pawns[p.index].add_child(l)
	return l


func move(p: PlayerState, steps: int) -> void:
	var remaining := steps
	var counter := _make_counter(p)
	var pw: Pawn = pawns[p.index]
	var guard := 0
	while remaining > 0 and guard < 400:
		guard += 1
		if counter:
			counter.text = str(remaining)
		var cur := p.space_id
		var ex := exits_for(p, cur)
		var nxt: String = str(ex[0])
		if ex.size() > 1:
			nxt = await choose_path(p, cur, ex, remaining)
		p.prev_space_id = cur
		p.space_id = nxt
		await pw.hop_to(graph.pos(nxt) + Vector3(0, 0.1, 0), 0.26 if not final_stretch else 0.22)
		if agitada:
			await agitada.on_step(p, nxt)
		if graph.counts_step(nxt):
			remaining -= 1
			p.stats["spaces_moved"] = int(p.stats["spaces_moved"]) + 1
			if remaining > 0 and graph.type_of(nxt) == "bank":
				await _bank_deposit(p)
		else:
			var stop := await pass_node(p, nxt)
			if stop:
				break
		if p.space_id != nxt:
			# foi transportado por um evento do mapa
			pw.global_position = graph.pos(p.space_id) + Vector3(0, 0.1, 0)
	if counter:
		counter.queue_free()
	pw.land()
	refresh_pawn_slots()


func choose_path(p: PlayerState, cur: String, ex: Array, remaining: int) -> String:
	var ai_pick := BoardAI.choose_exit(self, p, cur, ex, remaining) if p.is_ai else 0
	if Game.headless_sim:
		return str(ex[ai_pick])
	var arrows: Array[Node3D] = []
	var arrow_scene: PackedScene = load("res://assets/props/arrow.glb")
	for e in ex:
		var a: Node3D = arrow_scene.instantiate()
		world.add_child(a)
		var from := graph.pos(cur)
		var to := graph.pos(str(e))
		var dir := (to - from).normalized()
		a.global_position = from + dir * 0.95 + Vector3(0, 0.35, 0)
		a.rotation = Vector3(0, atan2(-dir.x, -dir.z), 0)
		Toon.apply(a, true, 0.4)
		arrows.append(a)
	var sel := 0
	var t := 0.0
	hud.hint("" if p.is_ai else (Loc.t("Toque na seta do caminho") if Game.is_touch_device() else Loc.t("Escolha o caminho: direcionais + A")))
	while true:
		for i in arrows.size():
			var s := 1.0 + (0.25 + sin(t * 8.0) * 0.1 if i == sel else 0.0)
			arrows[i].scale = Vector3.ONE * s
		await get_tree().process_frame
		if get_tree().paused:
			continue
		t += get_process_delta_time()
		if p.is_ai:
			if t > 0.5 and sel != ai_pick and fmod(t, 0.35) < get_process_delta_time():
				sel = (sel + 1) % arrows.size()
				Audio.ui("ui_move")
			if t > 1.0 and sel == ai_pick:
				break
			continue
		var ax := InputRouter.axis(p.index)
		if InputRouter.just(p.index, "a") or Input.is_action_just_pressed("ui_accept"):
			break
		# toque: escolhe a seta mais proxima do dedo (ou confirma se tocar longe de todas)
		if TouchControls.tapped():
			var tp := TouchControls.tap_pos()
			var best_i := -1
			var best_d := 260.0
			for i in arrows.size():
				var sp := cam_rig.cam.unproject_position(arrows[i].global_position)
				var dd := sp.distance_to(tp)
				if dd < best_d:
					best_d = dd
					best_i = i
			if best_i >= 0:
				sel = best_i
				break
		if ax.length() > 0.6 and fmod(t, 0.2) < get_process_delta_time() * 1.5:
			# escolhe a seta mais alinhada com o direcional, relativo a camera
			var cb := cam_rig.cam.global_transform.basis
			var want := (cb.x * ax.x + -cb.z * -ax.y)
			want.y = 0
			var best := sel
			var best_dot := -2.0
			for i in ex.size():
				var d := (graph.pos(str(ex[i])) - graph.pos(cur))
				d.y = 0
				var dd := d.normalized().dot(want.normalized())
				if dd > best_dot:
					best_dot = dd
					best = i
			if best != sel:
				sel = best
				Audio.ui("ui_move")
	Audio.ui("ui_confirm")
	hud.hint("")
	for a in arrows:
		a.queue_free()
	return str(ex[sel])


## Passou por um no de passagem. Retorna true se o movimento deve parar.
func pass_node(p: PlayerState, nid: String) -> bool:
	var t := graph.type_of(nid)
	if nid == crystal_spot:
		await _crystal_offer(p)
	match t:
		"shop":
			if rules.shop_open(p, nid):
				await shop(p)
			else:
				await hud.say("confete", Loc.t("A loja está fechada agora!"), 0.5)
		"crystal_spot", "start", "junction":
			pass
		_:
			return await rules.on_pass(p, nid)
	return false


func _crystal_offer(p: PlayerState) -> void:
	var price := crystal_price()
	cam_rig.look_at_point(graph.pos(crystal_spot))
	if p.coins < price:
		await hud.say("confete", Loc.t("Ah, [b]%s[/b], o Cristal custa %d moedas e você tem só %d. Na próxima!") % [p.display_name(), price, p.coins], 0.8)
		cam_rig.follow(pawns[p.index])
		return
	var max_buy := p.coins / price
	var c := await hud.choose(p.index, Loc.t("Comprar Cristal por %d moedas?") % price, [Loc.t("Sim, quero!"), Loc.t("Não, obrigado")], 0)
	if c == 0:
		set_state("CRYSTAL")
		Economy.spend(p, price)
		Economy.add_crystals(p, 1)
		if not Game.headless_sim:
			var pw: Pawn = pawns[p.index]
			pw.model.play("victory_pose")
			Audio.sfx("fanfare_crystal")
			Audio.voice(p.character_id, "vitoria")
			Fx.spawn(world, "crystal_reveal", pw.global_position + Vector3(0, 1.5, 0), 1.4)
			Fx.spawn(world, "confetti", pw.global_position + Vector3(0, 1.0, 0))
			cam_rig.shake(0.15)
			await hud.banner(Loc.t("CRISTAL!"), Color("#9DF3FF"), 1.0)
			pw.model.play("idle")
		hud.refresh()
		var spots := graph.crystal_spots.duplicate()
		spots.erase(crystal_spot)
		await _place_crystal(str(Rng.pick(spots)))
		max_buy -= 1
	cam_rig.follow(pawns[p.index])


func shop(p: PlayerState) -> void:
	if p.items.size() >= Economy.MAX_ITEMS:
		await hud.say("confete", Loc.t("A loja! Mas sua mochila está cheia."), 0.6)
		return
	var all_items: Array = item_pool()
	var offers: Array = Rng.shuffle(all_items).slice(0, 3)
	var names: Array = []
	var dis: Array = []
	var descs: Array = []
	for i in offers.size():
		var it: String = offers[i]
		names.append(Loc.t("%s — %d moedas") % [Data.item_name(it), Data.item_price(it)])
		descs.append(Data.item_desc(it))
		if p.coins < Data.item_price(it):
			dis.append(i)
	names.append(Loc.t("Sair da loja"))
	descs.append("")
	var ai_item := BoardAI.shop_pick(self, p, offers) if p.is_ai else ""
	var ai_pick := offers.find(ai_item) if ai_item != "" else offers.size()
	if p.is_ai and ai_pick < 0:
		ai_pick = offers.size()
	Audio.sfx("shop_bell")
	var c := await hud.choose(p.index, Loc.t("Loja do Festival  (você tem %d moedas)") % p.coins, names, ai_pick, true, dis, descs)
	if c >= 0 and c < offers.size():
		var it: String = offers[c]
		if Economy.buy_item(p, it, Data.item_price(it)):
			Audio.sfx("purchase")
			if not Game.headless_sim:
				Fx.spawn(world, "sparkle", pawns[p.index].global_position + Vector3(0, 1.2, 0))
			await hud.say("confete", Loc.t("[b]%s[/b] comprou %s!") % [p.display_name(), Data.item_name(it)], 0.6)


func _bank_deposit(p: PlayerState) -> void:
	var amt := mini(3, p.coins)
	if amt <= 0:
		return
	Economy.spend(p, amt)
	bank_pot += amt
	if not Game.headless_sim:
		Audio.sfx("coin_lose")
		hud.float_text(pawns[p.index].global_position + Vector3(0, 2.0, 0), Loc.t("-%d banco") % amt, Color("#B88A2B"), cam_rig.cam)
		await wait(0.3)


## Itens que podem sair na loja/sorteio (os de travessura so com a Festa Agitada).
func item_pool() -> Array:
	return Agitada.item_pool(agitada != null)


# ================================================================ casas
func land(p: PlayerState) -> void:
	var nid := p.space_id
	if agitada:
		var stop: bool = await agitada.before_land(p)
		if stop:
			return
	await _land_space(p)
	if agitada and p.space_id == nid:
		await agitada.after_land(p)


func _land_space(p: PlayerState) -> void:
	var nid := p.space_id
	var t := graph.type_of(nid)
	var pw: Pawn = pawns[p.index]
	if tiles.has(nid) and not Game.headless_sim:
		Fx.squash(tiles[nid], 0.3)
	p.last_space_type = {"blue": "blue", "red": "red", "unlucky": "red", "bank": "blue"}.get(t, "green")
	if await rules.on_land(p, nid):
		return
	match t:
		"blue":
			Audio.sfx("space_blue")
			give_coins(p, 3)
			pw.react("happy")
		"red":
			Audio.sfx("space_red")
			var amt := 6 if final_stretch else 3
			var lost := await take_coins(p, amt)
			if lost > 0:
				pw.react("sad")
		"event":
			p.stats["event_spaces"] = int(p.stats["event_spaces"]) + 1
			Audio.sfx("space_event")
			await rules.on_event_space(p)
		"lucky":
			p.stats["event_spaces"] = int(p.stats["event_spaces"]) + 1
			await _lucky(p)
		"unlucky":
			p.stats["event_spaces"] = int(p.stats["event_spaces"]) + 1
			await _unlucky(p)
		"item":
			await _item_space(p)
		"duel":
			p.stats["event_spaces"] = int(p.stats["event_spaces"]) + 1
			await duel(p)
		"bank":
			if bank_pot > 0:
				await hud.say("confete", Loc.t("Na mosca! [b]%s[/b] leva o cofre do banco: %d moedas!") % [p.display_name(), bank_pot], 0.8)
				give_coins(p, bank_pot)
				bank_pot = 0
				pw.react("happy")
			else:
				await hud.say("confete", Loc.t("O cofre do banco está vazio... por enquanto!"), 0.5)


func _lucky(p: PlayerState) -> void:
	Audio.sfx("space_lucky")
	var opts := [Loc.t("Ganhar um item"), Loc.t("Ganhar 5 moedas"), Loc.t("Ganhar 10 moedas"), Loc.t("Trocar moedas com um rival"), Loc.t("Avançar 3 casas")]
	var r := Rng.range_i(0, opts.size() - 1)
	await hud.roulette(Loc.t("Roleta da Sorte!"), opts, r, [Color("#FF8A2B"), Color("#FFC83D"), Color("#FFE94A"), Color("#2DBE6C"), Color("#2F7BFF")])
	match r:
		0:
			await _give_random_item(p)
		1:
			give_coins(p, 5)
			pawns[p.index].react("happy")
		2:
			give_coins(p, 10)
			pawns[p.index].react("happy")
		3:
			var richest := BoardAI.duel_target(p)
			var o: PlayerState = Game.players[richest]
			await hud.say("confete", Loc.t("[b]%s[/b] troca de moedas com [b]%s[/b]! (%d e %d)") % [p.display_name(), o.display_name(), p.coins, o.coins], 1.0)
			var a := p.coins
			var b := o.coins
			Economy.add_coins(p, b - a)
			Economy.add_coins(o, a - b)
			Fx.spawn(world, "portal_swap", pawns[p.index].global_position + Vector3(0, 1, 0))
		4:
			await move(p, 3)
			await land(p)


func _unlucky(p: PlayerState) -> void:
	Audio.sfx("thunder")
	var baron: CharacterModel = null
	if not Game.headless_sim:
		baron = CharacterModel.new()
		baron.character_id = "barao"
		world.add_child(baron)
		baron.global_position = pawns[p.index].global_position + Vector3(1.4, 0.4, 0)
		baron.scale = Vector3.ONE * 1.6
		baron.look_at(cam_rig.cam.global_position * Vector3(1, 0, 1) + Vector3(0, baron.global_position.y, 0))
		baron.rotate_y(PI)
		Fx.spawn(world, "smoke", baron.global_position + Vector3(0, 0.8, 0))
		Fx.spawn(world, "lightning", pawns[p.index].global_position + Vector3(0, 2.5, 0))
		cam_rig.shake(0.25)
		baron.play("taunt")
		pawns[p.index].model.play_once("surprised", "idle")
		await hud.say("barao", Loc.t("Hohoho! Bem-vindo à minha [b]Roleta do Azar[/b]!"), 1.0)
	var opts := [Loc.t("Perder 5 moedas"), Loc.t("Perder 10 moedas"), Loc.t("Trocar de lugar com um rival"), Loc.t("Imposto: todos perdem 3 moedas"), Loc.t("Perder um item")]
	var r := Rng.range_i(0, opts.size() - 1)
	await hud.roulette(Loc.t("Roleta do Barão Breu"), opts, r, [Color("#8A4FFF"), Color("#7A3BFF"), Color("#5A5873"), Color("#B07CFF"), Color("#6A6680")])
	match r:
		0:
			await take_coins(p, 5)
		1:
			await take_coins(p, 10)
		2:
			if p.shielded:
				await take_coins(p, 0)
			else:
				var o: PlayerState = Game.players[Rng.pick(_others(p))]
				await swap_positions(p, o)
		3:
			for o in Game.players:
				await take_coins(o, 3)
		4:
			if p.items.is_empty():
				await hud.say("barao", Loc.t("Hmpf! Você não tem itens... sorte sua!"), 0.8)
			elif p.shielded:
				await take_coins(p, 0)
			else:
				var it: String = Rng.pick(p.items)
				Economy.remove_item(p, it)
				await hud.say("barao", Loc.t("Esse %s agora é MEU! Hohoho!") % Data.item_name(it), 0.8)
	pawns[p.index].react("sad")
	if baron:
		Fx.spawn(world, "smoke", baron.global_position + Vector3(0, 0.8, 0))
		baron.queue_free()


func _others(p: PlayerState) -> Array:
	var out: Array = []
	for o in Game.players:
		if o.index != p.index:
			out.append(o.index)
	return out


func _item_space(p: PlayerState) -> void:
	Audio.sfx("chest_open")
	await _give_random_item(p)


func _give_random_item(p: PlayerState) -> void:
	if p.items.size() >= Economy.MAX_ITEMS:
		await hud.say("confete", Loc.t("Mochila cheia! Em vez do item, [b]%s[/b] ganha 4 moedas.") % p.display_name(), 0.6)
		give_coins(p, 4)
		return
	var keys: Array = item_pool()
	var weights: Array = []
	for k in keys:
		weights.append(maxf(1.0, 24.0 - Data.item_price(k)))
	var it: String = keys[Rng.weighted(weights)]
	Economy.add_item(p, it)
	if not Game.headless_sim:
		Fx.spawn(world, "sparkle", pawns[p.index].global_position + Vector3(0, 1.4, 0))
		Audio.sfx("item_get")
		pawns[p.index].react("happy")
	await hud.say("confete", Loc.t("[b]%s[/b] ganhou: %s!") % [p.display_name(), Data.item_name(it)], 0.6)


func swap_positions(a: PlayerState, b: PlayerState) -> void:
	var pa: Pawn = pawns[a.index]
	var pb: Pawn = pawns[b.index]
	if not Game.headless_sim:
		Fx.spawn(world, "portal_swap", pa.global_position + Vector3(0, 1, 0))
		Fx.spawn(world, "portal_swap", pb.global_position + Vector3(0, 1, 0))
		Audio.sfx("portal")
		await wait(0.5)
	var sa := a.space_id
	a.space_id = b.space_id
	b.space_id = sa
	pa.global_position = graph.pos(a.space_id) + Vector3(0, 0.1, 0)
	pb.global_position = graph.pos(b.space_id) + Vector3(0, 0.1, 0)
	refresh_pawn_slots()
	await hud.say("confete", Loc.t("[b]%s[/b] e [b]%s[/b] trocaram de lugar!") % [a.display_name(), b.display_name()], 0.6)
	cam_rig.follow(pa)


# ================================================================ itens
## Usa um item. Retorna {} se cancelado; {"dice": spec} para itens de dado; {"ok":true} caso contrario.
func use_item(p: PlayerState, item: String) -> Dictionary:
	var pw: Pawn = pawns[p.index]
	var out := {"ok": true}
	match item:
		"dado_duplo":
			out = {"dice": {"faces": range(1, 11), "count": 2}}
		"dado_triplo":
			out = {"dice": {"faces": range(1, 11), "count": 3}}
		"mini_dado":
			out = {"dice": {"faces": [1, 2, 3, 4, 5], "count": 1}}
		"bussola":
			var v := BoardAI.compass_value(self, p) if p.is_ai else 0
			var c := await hud.choose(p.index, Loc.t("Bússola: quantas casas?"), ["1", "2", "3", "4", "5", "6"], v - 1 if p.is_ai else 0, true)
			if c < 0:
				return {}
			out = {"dice": {"fixed": c + 1}}
		"escudo":
			p.shielded = true
			if not Game.headless_sim:
				Fx.spawn(world, "shield_bubble", pw.global_position + Vector3(0, 0.8, 0))
		"portal":
			var tgt := BoardAI.best_portal_target(self, p) if p.is_ai else -1
			var idx := await _pick_rival(p, Loc.t("Trocar de lugar com quem?"), tgt)
			if idx < 0:
				return {}
			Economy.remove_item(p, item)
			p.stats["items_used"] = int(p.stats["items_used"]) + 1
			await swap_positions(p, Game.players[idx])
			return out
		"ima":
			var tgt2 := BoardAI.best_magnet_target(p) if p.is_ai else -1
			var idx2 := await _pick_rival(p, Loc.t("Roubar item de quem?"), tgt2)
			if idx2 < 0:
				return {}
			var o: PlayerState = Game.players[idx2]
			Economy.remove_item(p, item)
			p.stats["items_used"] = int(p.stats["items_used"]) + 1
			if o.items.is_empty():
				await hud.say("confete", Loc.t("%s não tinha nenhum item! O ímã volta vazio.") % o.display_name(), 0.6)
			elif o.shielded:
				await take_coins(o, 0)
			else:
				var it: String = Rng.pick(o.items)
				Economy.remove_item(o, it)
				Economy.add_item(p, it)
				Audio.sfx("magnet")
				await hud.say("confete", Loc.t("[b]%s[/b] puxou %s de %s!") % [p.display_name(), Data.item_name(it), o.display_name()], 0.6)
			return out
		"balao_chave":
			p.key_active = true
			if not Game.headless_sim:
				Fx.spawn(world, "sparkle", pw.global_position + Vector3(0, 1.4, 0))
		"bexiga", "torta", "tambor", "lanche", "mola":
			if agitada == null:
				return {}
			return await agitada.use_item(p, item)
		"sino":
			Economy.remove_item(p, item)
			p.stats["items_used"] = int(p.stats["items_used"]) + 1
			Audio.sfx("bell")
			await hud.say("confete", Loc.t("Dlim-dlom! O Sino chama o Cristal para perto de [b]%s[/b]!") % p.display_name(), 0.6)
			var cur := p.space_id
			var n := 0
			var guard := 0
			while n < 10 and guard < 100:
				guard += 1
				var ex := exits_for(p, cur)
				cur = str(ex[0])
				if graph.counts_step(cur):
					n += 1
			# o cristal vai para o no de passagem mais proximo apos 10 casas, ou para a casa em si
			graph.nodes[cur]["tags"] = graph.nodes[cur].get("tags", [])
			await _place_crystal_at_space(cur)
			return out
	Economy.remove_item(p, item)
	p.stats["items_used"] = int(p.stats["items_used"]) + 1
	Audio.sfx("item_use")
	if not Game.headless_sim:
		_show_item_model(pw, item)
		await hud.banner(Data.item_name(item) + "!", Color(str(Data.items[item].get("color", "#FFFFFF"))), 0.5)
	return out


func _show_item_model(pw: Pawn, item: String) -> void:
	var path := "res://assets/props/items/item_%s.glb" % item
	if not ResourceLoader.exists(path):
		return
	var m: Node3D = (load(path) as PackedScene).instantiate()
	world.add_child(m)
	Toon.apply(m, true, 0.4)
	m.global_position = pw.global_position + Vector3(0, 1.6, 0)
	m.scale = Vector3.ZERO
	pw.model.play_once("throw" if item in ["portal", "ima"] else "cheer_jump", "idle")
	var tw := m.create_tween()
	tw.tween_property(m, "scale", Vector3.ONE * 1.6, 0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.parallel().tween_property(m, "global_position:y", m.global_position.y + 0.9, 0.5).set_trans(Tween.TRANS_SINE)
	tw.parallel().tween_property(m, "rotation:y", TAU * 1.5, 1.1)
	tw.tween_interval(0.3)
	tw.tween_property(m, "scale", Vector3.ZERO, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
	tw.tween_callback(m.queue_free)
	Fx.spawn(world, "sparkle", m.global_position + Vector3(0, 0.9, 0), 1.2)


func _place_crystal_at_space(nid: String) -> void:
	# cria um ponto de cristal temporario sobre a casa (passar por ela permite comprar)
	if not (nid in graph.crystal_spots):
		graph.crystal_spots.append(nid)
		graph.nodes[nid]["tags"].append("temp_crystal")
	await _place_crystal(nid)


func _pick_rival(p: PlayerState, title: String, ai_pick: int) -> int:
	var others := _others(p)
	var names: Array = []
	for i in others:
		var o: PlayerState = Game.players[i]
		names.append(Loc.t("%s  (%d moedas, %d itens)") % [o.display_name(), o.coins, o.items.size()])
	var pick := maxi(0, others.find(ai_pick))
	var c := await hud.choose(p.index, title, names, pick, true)
	if c < 0:
		return -1
	return int(others[c])


# ================================================================ duelo
func duel(p: PlayerState) -> void:
	Audio.sfx("duel")
	await hud.say("confete", Loc.t("Casa de [b]Duelo[/b]! Escolha um rival para um desafio 1 contra 1!"), 0.6)
	var tgt := BoardAI.duel_target(p) if p.is_ai else -1
	var idx := await _pick_rival(p, Loc.t("Desafiar quem?"), tgt)
	if idx < 0:
		idx = BoardAI.duel_target(p)
	var o: PlayerState = Game.players[idx]
	var wagers := [5, 10, mini(p.coins, o.coins)]
	var c := await hud.choose(p.index, Loc.t("Aposta de quantas moedas?"), [Loc.t("5 moedas"), Loc.t("10 moedas"), Loc.t("Tudo que der (%d)") % wagers[2]], 0 if BoardAI.risk(p) < 0.6 else 1)
	var wager: int = wagers[maxi(c, 0)]
	var res := await run_minigame_of_type("duel", [p.index, idx])
	var pl: Array = res.get("placements", [])
	var winner := -1
	if pl.size() >= 4:
		if int(pl[p.index]) == 1 and int(pl[idx]) != 1:
			winner = p.index
		elif int(pl[idx]) == 1 and int(pl[p.index]) != 1:
			winner = idx
	if winner == -1:
		await hud.say("confete", Loc.t("Empate no duelo! Ninguém perde moedas."), 0.8)
		return
	var loser := idx if winner == p.index else p.index
	var real := Economy.transfer(Game.players[loser], Game.players[winner], wager)
	await hud.say("confete", Loc.t("[b]%s[/b] venceu o duelo e levou %d moedas!") % [Game.players[winner].display_name(), real], 0.8)
	pawns[winner].react("happy")


# ================================================================ minigames
func minigame_phase() -> void:
	set_state("MINIGAME_SELECT")
	last_placements = []
	var colors: Array = []
	for p in Game.players:
		var c := p.last_space_type
		if c != "blue" and c != "red":
			c = "blue" if Rng.chance(0.5) else "red"
		colors.append(c)
	var blues: Array = []
	var reds: Array = []
	for i in colors.size():
		if colors[i] == "blue":
			blues.append(i)
		else:
			reds.append(i)
	var kind := "ffa"
	var teams: Array = [0, 0, 0, 0]
	if Game.mode == "teams":
		kind = "2v2"
		for p in Game.players:
			teams[p.index] = p.team
	elif blues.size() == 2:
		kind = "2v2"
		for i in 4:
			teams[i] = 0 if i in blues else 1
	elif blues.size() == 1 or blues.size() == 3:
		kind = "1v3"
		var solo: Array = blues if blues.size() == 1 else reds
		for i in 4:
			teams[i] = 0 if i in solo else 1
	var res := await run_minigame_of_type(kind, teams)
	if res.is_empty():
		return
	await apply_minigame_result(kind, res, teams)


func apply_minigame_result(kind: String, res: Dictionary, teams: Array) -> void:
	var placements: Array = res.get("placements", [])
	last_placements = placements.duplicate()
	var rewards := Economy.minigame_rewards(kind, placements, teams)
	for i in Game.players.size():
		var p: PlayerState = Game.players[i]
		if rewards[i] > 0:
			Economy.add_coins(p, rewards[i], true)
		if int(placements[i]) == 1:
			p.stats["minigame_wins"] = int(p.stats["minigame_wins"]) + 1
	hud.refresh()


## Sorteia e executa um minigame de um tipo. participants: para "duel" a lista de 2 indices; senao, teams.
func run_minigame_of_type(kind: String, teams_or_pair: Array) -> Dictionary:
	var pool := Data.minigames_of_type(kind)
	if pool.is_empty() and kind != "ffa":
		pool = Data.minigames_of_type("ffa")
		kind = "ffa"
	if pool.is_empty():
		if Game.headless_sim:
			return _simulate_minigame(kind, teams_or_pair)
		await hud.say("confete", Loc.t("Os minigames ainda estão sendo montados... ninguém ganha moedas nesta rodada!"), 1.0)
		return {}
	var shown: Array = Rng.shuffle(pool).slice(0, mini(4, pool.size()))
	var pick := Rng.range_i(0, shown.size() - 1)
	var names: Array = []
	for id in shown:
		names.append(str(Data.minigames[id]["name"]))
	if not Game.headless_sim:
		var label: String = {"ffa": Loc.t("4 Livres"), "2v2": Loc.t("2 contra 2"), "1v3": Loc.t("1 contra 3"), "duel": Loc.t("Duelo")}[kind]
		await hud.banner(Loc.t("Hora do Minigame!"), Color("#FFE94A"), 0.6)
		await hud.roulette(Loc.t("Minigame — %s") % label, names, pick, [Color("#2F7BFF"), Color("#FF4A5A"), Color("#2DBE6C"), Color("#FFC83D")])
	return await run_minigame(str(shown[pick]), kind, teams_or_pair)


func run_minigame(id: String, kind: String, teams_or_pair: Array) -> Dictionary:
	set_state("MINIGAME")
	if Game.headless_sim:
		return _simulate_minigame(kind, teams_or_pair)
	var info: Dictionary = Data.minigames[id]
	var scene: PackedScene = load(str(info["scene"]))
	var mg: MinigameBase = scene.instantiate()
	mg.configure(id, kind, teams_or_pair, "board")
	world.visible = false
	hud.visible = false
	var music := Audio.current_music
	await Transition.cover()
	minigame_layer.add_child(mg)
	Transition.reveal()
	var res: Dictionary = await mg.finished
	await Transition.cover()
	mg.queue_free()
	await get_tree().process_frame
	world.visible = true
	hud.visible = true
	cam_rig.cam.current = true
	Audio.play_music(music)
	Transition.reveal()
	return res


## Simulacao rapida de minigame para testes de tabuleiro (habilidade ~ nivel da IA).
func _simulate_minigame(kind: String, teams_or_pair: Array) -> Dictionary:
	var scores: Array = []
	for p in Game.players:
		scores.append(Rng.range_f(0, 1) + p.ai_level * 0.15)
	var placements: Array = [4, 4, 4, 4]
	match kind:
		"ffa":
			var idx := [0, 1, 2, 3]
			idx.sort_custom(func(a: int, b: int) -> bool: return scores[a] > scores[b])
			for r in 4:
				placements[idx[r]] = r + 1
		"duel":
			var a := int(teams_or_pair[0])
			var b := int(teams_or_pair[1])
			placements = [0, 0, 0, 0]
			placements[a] = 1 if scores[a] >= scores[b] else 2
			placements[b] = 2 if scores[a] >= scores[b] else 1
		_:
			var t0 := 0.0
			var t1 := 0.0
			for i in 4:
				if int(teams_or_pair[i]) == 0:
					t0 += scores[i]
				else:
					t1 += scores[i]
			if kind == "1v3":
				t0 *= 2.2
			var win := 0 if t0 >= t1 * (1.0 if kind == "2v2" else 0.9) else 1
			for i in 4:
				placements[i] = 1 if int(teams_or_pair[i]) == win else 2
	return {"placements": placements}


# ================================================================ final
func _finale() -> void:
	set_state("BONUS")
	hud.highlight_player(-1)
	Audio.play_music("tension")
	await hud.say("confete", Loc.t("E acabou! Que festa! Mas antes do resultado..."))
	await rules.end_bonus()
	if Game.bonus_enabled:
		await hud.say("confete", Loc.t("Hora dos [b]Prêmios Bônus[/b]! Três prêmios valem um Cristal cada!"))
		var keys: Array = Rng.shuffle(BONUSES.keys()).slice(0, 3)
		for k in keys:
			var winners := _bonus_winners(str(k))
			var names: Array = []
			for w in winners:
				names.append(Game.players[w].display_name())
			Audio.sfx("drumroll")
			await hud.say("confete", Loc.t("O prêmio [b]%s[/b] vai para...!") % Loc.t(BONUSES[k]), 1.0)
			await wait(0.8)
			for w in winners:
				Economy.add_crystals(Game.players[w], 1)
				if not Game.headless_sim:
					Fx.spawn(world, "confetti", pawns[w].global_position + Vector3(0, 1, 0))
					pawns[w].react("happy")
			Audio.sfx("fanfare_short")
			hud.refresh()
			await hud.say("confete", Loc.t("[b]%s[/b]! +1 Cristal!") % Loc.t(" e ").join(names), 1.0)
	set_state("PODIUM")
	var places := Economy.final_places(Game.players)
	if Game.mode == "teams":
		places = _team_places()
	var res := {"places": places, "players": [], "board": Game.board_id, "mode": Game.mode}
	for p in Game.players:
		res["players"].append(p.to_dict())
	Game.last_results = res
	Save.clear_match()
	match_finished.emit(res)
	if not Game.headless_sim:
		Game.goto("res://scenes/menus/results.tscn")


## Duplas: cristais somados por dupla, desempate por moedas somadas.
func _team_places() -> Array[int]:
	var tc := [0, 0]
	var tm := [0, 0]
	for p in Game.players:
		tc[p.team] += p.crystals
		tm[p.team] += p.coins
	var win := -1
	if tc[0] != tc[1]:
		win = 0 if tc[0] > tc[1] else 1
	elif tm[0] != tm[1]:
		win = 0 if tm[0] > tm[1] else 1
	var out: Array[int] = []
	for p in Game.players:
		out.append(1 if win == -1 or p.team == win else 2)
	return out


func _bonus_winners(k: String) -> Array:
	var best := -1
	var winners: Array = []
	for p in Game.players:
		var v := -int(p.stats["spaces_moved"]) if k == "least_moved" else int(p.stats.get(k, 0))
		if v > best:
			best = v
			winners = [p.index]
		elif v == best:
			winners.append(p.index)
	return winners
