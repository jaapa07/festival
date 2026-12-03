extends Node3D
## Pódio final: personagens em 3 alturas, confete, ranking e estatísticas.

var ui: Control
var res: Dictionary
var players: Array = []


func _ready() -> void:
	res = Game.last_results
	if res.is_empty():
		# aberto direto: dados de exemplo
		Game.default_players(1)
		res = {"places": [1, 2, 3, 4], "players": [], "board": "porto_nuvens", "mode": "classic"}
		for p in Game.players:
			res["players"].append(p.to_dict())
	for pd in res.get("players", []):
		players.append(PlayerState.from_dict(pd))
	var places: Array = res.get("places", [1, 2, 3, 4])
	_build_world(places)
	ui = MenuKit.root_control(self)
	_build_ui(places)
	Audio.play_music("victory")
	_unlocks(places)


func _build_world(places: Array) -> void:
	var env := BoardEnv.new()
	env.board_id = str(res.get("board", "porto_nuvens"))
	add_child(env)
	var cam := Camera3D.new()
	cam.fov = 40
	add_child(cam)
	cam.position = Vector3(0, 3.2, 9.0)
	cam.look_at(Vector3(0, 1.4, 0))
	cam.current = true
	var heights := {1: 1.4, 2: 0.95, 3: 0.6, 4: 0.3}
	var xs := {1: 0.0, 2: -2.4, 3: 2.4, 4: 4.6}
	var cols := {1: Color("#FFC83D"), 2: Color("#C9D3E6"), 3: Color("#E09A5A"), 4: Color("#B9A8C8")}
	var used := {}
	for p in players:
		var pl := int(places[p.index])
		var slot_x: float = xs[pl] + float(used.get(pl, 0)) * 1.3
		used[pl] = int(used.get(pl, 0)) + 1
		var block := MeshInstance3D.new()
		var bm := BoxMesh.new()
		bm.size = Vector3(2.0, heights[pl], 2.0)
		block.mesh = bm
		block.material_override = Toon.flat(cols[pl], 0.4)
		add_child(block)
		block.position = Vector3(slot_x, heights[pl] / 2.0 - 0.5, 0)
		var num := Label3D.new()
		num.text = Loc.ordinal(pl)
		num.font = load("res://assets/ui/fonts/baloo-2-latin-800-normal.woff2")
		num.font_size = 120
		num.outline_size = 24
		num.outline_modulate = Color("#5A3A22")
		num.pixel_size = 0.004
		num.position = Vector3(slot_x, heights[pl] / 2.0 - 0.5, 1.02)
		add_child(num)
		var m := CharacterModel.new()
		m.character_id = p.character_id
		add_child(m)
		m.position = Vector3(slot_x, heights[pl] - 0.5, 0)
		m.scale = Vector3.ONE * 1.4
		m.rotation.y = PI
		m.play("victory_pose" if pl == 1 else ("celebrate" if pl == 2 else ("idle" if pl == 3 else "sad")))
		if pl == 1:
			Fx.spawn(self, "confetti", m.global_position + Vector3(0, 3, 0), 1.5)
			var t := get_tree().create_timer(1.2)
			t.timeout.connect(func() -> void: Fx.spawn(self, "firework", Vector3(randf_range(-3, 3), 4, -2)))
			Audio.voice(p.character_id, "vitoria")


func _build_ui(places: Array) -> void:
	var vb := MenuKit.panel(ui, Vector2(780 if Game.ui_scale() > 1.05 else 1040, 24), Vector2(840, 0), UITheme.PINK)
	var winner := ""
	for p in players:
		if int(places[p.index]) == 1:
			winner = p.display_name() if winner == "" else winner + Loc.t(" e ") + p.display_name()
	MenuKit.title(vb, Loc.t("%s venceu!") % winner, 44, UITheme.PINK)
	var order: Array = players.duplicate()
	order.sort_custom(func(a: PlayerState, b: PlayerState) -> bool: return int(places[a.index]) < int(places[b.index]))
	for p in order:
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 10)
		vb.add_child(row)
		row.add_child(UITheme.label(Loc.ordinal(int(places[p.index])), 34, UITheme.PINK, true))
		var tr := TextureRect.new()
		tr.texture = Data.portrait(p.character_id)
		tr.custom_minimum_size = Vector2(56, 56)
		tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		tr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		row.add_child(tr)
		var nm := UITheme.label(p.display_name(), 28, UITheme.BROWN, true)
		nm.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(nm)
		row.add_child(UITheme.label(Loc.t("%d cristais · %d moedas") % [p.crystals, p.coins], 28))
	var st := UITheme.label("", 23, Color("#7A6A5A"))
	var lines: Array = []
	for p in players:
		lines.append(Loc.t("%s: %d casas, %d minigames vencidos, %d itens") % [p.display_name(), int(p.stats["spaces_moved"]), int(p.stats["minigame_wins"]), int(p.stats["items_used"])])
	st.text = "\n".join(lines)
	vb.add_child(st)
	var again: Button
	if not Game.campaign_stage.is_empty():
		again = MenuKit.button(vb, Loc.t("Voltar à Campanha"), func() -> void: Game.goto("res://scenes/menus/campaign.tscn"), 540)
	else:
		again = MenuKit.button(vb, Loc.t("Jogar de novo"), func() -> void:
			Game.reset_for_match()
			Game.goto("res://scenes/menus/party_setup.tscn"), 540)
	MenuKit.button(vb, Loc.t("Menu principal"), func() -> void: Game.goto("res://scenes/menus/main_menu.tscn"), 540)
	again.grab_focus.call_deferred()


func _unlocks(places: Array) -> void:
	# vitoria de um humano desbloqueia a musica do mapa na galeria
	for p in players:
		if not p.is_ai and int(places[p.index]) == 1:
			Game.unlock("music", str(res.get("board", "")))
	if not Game.campaign_stage.is_empty():
		var human_won := false
		for p in players:
			if not p.is_ai and int(places[p.index]) == 1:
				human_won = true
		Game.campaign_stage["result"] = "win" if human_won else "lose"
