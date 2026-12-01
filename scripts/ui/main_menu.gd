extends Node3D
## Menu principal.

var ui: Control
var first: Button


func _ready() -> void:
	var bd := HubBackdrop.new()
	bd.framing = "menu"
	bd.characters = ["brasa", "lume", "nina", "quartzo"] as Array[String]
	add_child(bd)
	ui = MenuKit.root_control(self)
	MenuKit.logo(ui, Vector2(1180, 40), 96).custom_minimum_size = Vector2(640, 0)
	var vb := MenuKit.panel(ui, Vector2(80, 70), Vector2(540, 0), UITheme.PURPLE)
	MenuKit.title(vb, Loc.t("Menu Principal"), 44)
	if Save.has_match():
		var snap := Save.match_snapshot
		first = MenuKit.button(vb, Loc.t("Continuar partida (%s, rodada %d)") % [Data.board_name(str(snap.get("board", ""))), int(snap.get("round", 1))], _continue)
	var b := MenuKit.button(vb, Loc.t("Festa Clássica"), func() -> void: _setup("classic"))
	if first == null:
		first = b
	MenuKit.button(vb, Loc.t("Arena de Minigames"), func() -> void: Game.goto("res://scenes/menus/arena.tscn"))
	MenuKit.button(vb, Loc.t("Festa em Duplas"), func() -> void: _setup("teams"))
	MenuKit.button(vb, Loc.t("Caravana do Festival"), func() -> void: _setup("caravan"))
	MenuKit.button(vb, Loc.t("Fuja do Barão"), func() -> void: _setup("baron"))
	MenuKit.button(vb, Loc.t("Campanha"), func() -> void: Game.goto("res://scenes/menus/campaign.tscn"))
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 10)
	vb.add_child(row)
	MenuKit.button(row, Loc.t("Galeria"), func() -> void: Game.goto("res://scenes/menus/gallery.tscn"), 160)
	MenuKit.button(row, Loc.t("Opções"), func() -> void: Game.goto("res://scenes/menus/options.tscn"), 160)
	MenuKit.button(row, Loc.t("Créditos"), func() -> void: Game.goto("res://scenes/menus/credits.tscn"), 160)
	if not OS.has_feature("web") and not OS.has_feature("mobile"):
		MenuKit.button(vb, Loc.t("Sair do jogo"), func() -> void: get_tree().quit())
	first.grab_focus.call_deferred()
	Audio.play_music("menu")
	var tip := UITheme.label(Loc.t("Teclado: setas/WASD + Enter/Espaço · Controle: direcional + A · B/Esc volta"), 22, Color.WHITE, false, 8)
	tip.position = Vector2(80, 1030)
	tip.visible = not Game.is_touch_device()
	ui.add_child(tip)


func _setup(mode: String) -> void:
	Game.mode = mode
	Game.campaign_stage = {}
	Game.goto("res://scenes/menus/party_setup.tscn")


func _continue() -> void:
	var snap := Save.match_snapshot
	Game.mode = str(snap.get("mode", "classic"))
	Game.board_id = str(snap.get("board", "porto_nuvens"))
	Game.players.clear()
	for pd in snap.get("players", []):
		Game.players.append(PlayerState.from_dict(pd))
	var path := "res://scenes/board/board.tscn"
	if Game.mode == "caravan":
		path = "res://scenes/board/caravan.tscn"
	elif Game.mode == "baron":
		path = "res://scenes/board/baron.tscn"
	Game.goto(path)
