extends Node3D
## Arena de Minigames: jogo livre com filtros, treino e torneio de 5 minigames.

const FILTERS := [["", "Todos"], ["ffa", "4 Livres"], ["2v2", "2 contra 2"], ["1v3", "1 contra 3"], ["duel", "Duelo"]]

var ui: Control
var backdrop: MenuBackdrop
var list_box: VBoxContainer
var filter_idx := 0
var humans := 1
var level := 1
var tournament: Dictionary = {}
var playing := false


func _ready() -> void:
	backdrop = MenuBackdrop.new()
	backdrop.characters = ["pipa", "brasa", "lume", "nina"] as Array[String]
	add_child(backdrop)
	ui = MenuKit.root_control(self)
	_setup_players()
	_build()
	Audio.play_music("minigame_calmo")


func _setup_players() -> void:
	if Game.players.size() != 4:
		Game.default_players(humans)
	for p in Game.players:
		p.is_ai = p.index >= humans
		p.ai_level = level


func _build() -> void:
	for c in ui.get_children():
		c.queue_free()
	var vb := MenuKit.panel(ui, Vector2(60, 30), Vector2(820, 0), UITheme.PURPLE)
	MenuKit.title(vb, Loc.t("Arena de Minigames"), 46)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 10)
	vb.add_child(row)
	var fb := MenuKit.button(row, Loc.t("Filtro: ") + Loc.t(FILTERS[filter_idx][1]), func() -> void:
		filter_idx = (filter_idx + 1) % FILTERS.size()
		_build(), 260)
	MenuKit.button(row, Loc.t("Humanos: %d") % humans, func() -> void:
		humans = humans % 4 + 1
		_setup_players()
		_build(), 240)
	MenuKit.button(row, "CPU: " + [Loc.t("Fácil"), Loc.t("Normal"), Loc.t("Difícil")][level], func() -> void:
		level = (level + 1) % 3
		_setup_players()
		_build(), 260)
	MenuKit.button(vb, Loc.t("Torneio de 5 minigames"), _start_tournament, 780)
	var sc := ScrollContainer.new()
	sc.custom_minimum_size = Vector2(780, 440 if Game.is_touch_device() else (520 if Game.ui_scale() > 1.05 else 640))
	vb.add_child(sc)
	list_box = VBoxContainer.new()
	list_box.add_theme_constant_override("separation", 8)
	sc.add_child(list_box)
	var desc := UITheme.label("", 26)
	desc.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	desc.custom_minimum_size = Vector2(780, 70)
	var kind_names := {"ffa": Loc.t("4 livres"), "2v2": "2×2", "1v3": "1×3", "duel": "duelo"}
	for id in Data.minigame_order:
		var info: Dictionary = Data.minigames[id]
		if FILTERS[filter_idx][0] != "" and str(info["type"]) != FILTERS[filter_idx][0]:
			continue
		if not ResourceLoader.exists(str(info["scene"])):
			continue
		var mid: String = id
		var b := MenuKit.button(list_box, "%s  (%s)" % [info["name"], kind_names[str(info["type"])]], func() -> void: _play(mid), 760, 56)
		b.focus_entered.connect(func() -> void:
			desc.text = str(info["desc"])
			sc.ensure_control_visible(b))
	vb.add_child(desc)
	MenuKit.button(vb, Loc.t("Voltar"), func() -> void: Game.goto("res://scenes/menus/main_menu.tscn"), 780)
	fb.grab_focus.call_deferred()


func _teams_for(kind: String) -> Array:
	match kind:
		"duel":
			return [0, 1]
		"2v2":
			return [0, 0, 1, 1]
		"1v3":
			return [0, 1, 1, 1]
	return [0, 1, 2, 3]


func _play(id: String) -> Dictionary:
	if playing:
		return {}
	playing = true
	var info: Dictionary = Data.minigames[id]
	var kind := str(info["type"])
	var mg: MinigameBase = (load(str(info["scene"])) as PackedScene).instantiate()
	mg.configure(id, kind, _teams_for(kind), "arena")
	await Transition.cover()
	ui.get_parent().visible = false
	backdrop.visible = false
	backdrop.process_mode = Node.PROCESS_MODE_DISABLED
	add_child(mg)
	Transition.reveal()
	var res: Dictionary = await mg.finished
	await Transition.cover()
	mg.queue_free()
	await get_tree().process_frame
	backdrop.visible = true
	backdrop.process_mode = Node.PROCESS_MODE_INHERIT
	backdrop.cam.current = true
	ui.get_parent().visible = true
	Audio.play_music("minigame_calmo")
	Transition.reveal()
	playing = false
	if tournament.is_empty():
		_build()
	return res


func _start_tournament() -> void:
	var pool: Array = Data.minigames_of_type("ffa")
	if pool.is_empty():
		return
	tournament = {"games": Rng.shuffle(pool).slice(0, mini(5, pool.size())), "points": [0, 0, 0, 0], "round": 0}
	for g in tournament["games"]:
		_show_tournament_table(Loc.t("Próximo: ") + str(Data.minigames[g]["name"]))
		await get_tree().create_timer(2.0).timeout
		var res: Dictionary = await _play(str(g))
		var pl: Array = res.get("placements", [4, 4, 4, 4])
		for i in 4:
			tournament["points"][i] += {1: 4, 2: 3, 3: 2, 4: 1}.get(int(pl[i]), 0)
		tournament["round"] += 1
	_show_tournament_table(Loc.t("Fim do torneio!"))
	await get_tree().create_timer(3.5).timeout
	tournament = {}
	_build()


func _show_tournament_table(title: String) -> void:
	for c in ui.get_children():
		c.queue_free()
	var vb := MenuKit.panel(ui, Vector2(560, 160), Vector2(800, 0), UITheme.PINK)
	MenuKit.title(vb, Loc.t("Torneio — %s") % title, 40, UITheme.PINK)
	var ids := [0, 1, 2, 3]
	var pts: Array = tournament["points"]
	ids.sort_custom(func(a: int, b: int) -> bool: return pts[a] > pts[b])
	for i in ids:
		var p: PlayerState = Game.players[i]
		vb.add_child(UITheme.label(Loc.t("%s — %d pontos") % [p.display_name(), pts[i]], 34, p.color().darkened(0.35), true))
	vb.add_child(UITheme.label(Loc.t("Minigame %d de %d") % [mini(tournament["round"] + 1, 5), tournament["games"].size()], 27))


func _process(_d: float) -> void:
	if not playing and tournament.is_empty() and not Transition.covered and MenuKit.back_pressed():
		Game.goto("res://scenes/menus/main_menu.tscn")
