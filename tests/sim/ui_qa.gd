## QA visual: abre cada tela e salva uma captura (para revisar quadros e tamanho das letras).
## Uso: xvfb-run godot --path . --resolution 844x390 --rendering-method gl_compatibility res://tests/sim/ui_qa.tscn -- <pasta_saida> <touch:0|1> [telas]
extends Node

var out := ""
var shots: Array = []


func _ready() -> void:
	_run.call_deferred()


func _snap(name: String, wait: float = 1.5) -> void:
	await get_tree().create_timer(wait, true, false, true).timeout
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	var path := "%s/%s.png" % [out, name]
	img.save_png(path)
	shots.append(name)
	print("QA shot ", name)


func _clear() -> void:
	for c in get_tree().root.get_children():
		if c != self and not (c.name in ["Data", "Rng", "InputRouter", "Audio", "Save", "Game", "Transition", "TouchControls"]):
			c.queue_free()
	await get_tree().process_frame
	await get_tree().process_frame


func _open(path: String) -> Node:
	await _clear()
	var n: Node = (load(path) as PackedScene).instantiate()
	get_tree().root.add_child(n)
	get_tree().current_scene = n
	return n


func _run() -> void:
	await get_tree().process_frame
	var a := OS.get_cmdline_user_args()
	out = a[0]
	DirAccess.make_dir_recursive_absolute(out)
	Game.settings["touch_controls"] = a.size() > 1 and a[1] == "1"
	Game.settings["ui_size"] = "auto"
	Game.settings["seen_opening"] = true
	Game.settings["language_chosen"] = true
	Game.apply_settings()
	Save.path_override = "user://qa_save.json"
	Game.default_players(1)
	Game.reset_for_match()
	Engine.time_scale = 4.0
	# ---- telas de menu
	await _open("res://scenes/menus/language.tscn")
	await _snap("01_idioma")
	await _open("res://scenes/menus/title.tscn")
	await _snap("02_titulo")
	await _open("res://scenes/menus/main_menu.tscn")
	await _snap("03_menu")
	var ps: Node = await _open("res://scenes/menus/party_setup.tscn")
	await _snap("04_setup_jogadores")
	ps.set("step", 1)
	ps.set("picking_slot", 0)
	ps.call("_show_step")
	await _snap("05_setup_personagens")
	ps.set("step", 2)
	ps.call("_show_step")
	await _snap("06_setup_tabuleiro")
	ps.set("step", 3)
	ps.call("_show_step")
	await _snap("07_setup_regras")
	await _open("res://scenes/menus/options.tscn")
	await _snap("08_opcoes")
	await _open("res://scenes/menus/gallery.tscn")
	await _snap("09_galeria")
	await _open("res://scenes/menus/arena.tscn")
	await _snap("10_arena")
	await _open("res://scenes/menus/campaign.tscn")
	await _snap("11_campanha")
	await _open("res://scenes/menus/credits.tscn")
	await _snap("12_creditos", 1.0)
	Game.last_results = {"places": [1, 2, 3, 4], "players": [], "board": "porto_nuvens", "mode": "classic"}
	for p in Game.players:
		p.crystals = 3 - p.index
		p.coins = 20 + p.index * 7
		Game.last_results["players"].append(p.to_dict())
	await _open("res://scenes/menus/results.tscn")
	await _snap("13_resultados", 2.5)
	# ---- HUD do tabuleiro (sem a partida rodar)
	await _clear()
	Game.headless_sim = false
	var hud := BoardHUD.new()
	get_tree().root.add_child(hud)
	var bg := ColorRect.new()
	bg.color = Color("#8FD06A")
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	hud.add_child(bg)
	hud.move_child(bg, 0)
	Game.players[0].items.append("escudo")
	Game.players[0].items.append("dado_duplo")
	hud.setup(null)
	hud.set_round(3, 10)
	hud.highlight_player(0)
	hud.hint(Loc.t("Toque na tela para bater o dado!"))
	await _snap("14_hud_tabuleiro")
	hud.say("confete", Loc.t("Olá, olá! Eu sou a [b]Madame Confete[/b] e este é o [b]%s[/b]!") % Data.board_name("porto_nuvens"), 30.0)
	await _snap("15_hud_dialogo")
	print("QA escalas: ui=", Game.ui_scale(), " painel0=", hud.panels[0].scale, " dialogo=", hud._dialog.scale, " tam_dialogo=", hud._dialog.size)
	hud._dialog.visible = false
	hud.choose(0, Loc.t("%s — o que fazer?") % Game.players[0].display_name(), [Loc.t("Bater o dado"), Loc.t("Usar item (%d)") % 2, Loc.t("Dado de %s") % Game.players[0].display_name(), Loc.t("Ver o mapa")], 0, false, [], [Loc.t("Dado comum de 1 a 10."), "", "", ""])
	await _snap("16_hud_menu_acao")
	hud.queue_free()
	# ---- HUD de minigame (cartao de regras e resultado)
	await _clear()
	var mg: MinigameBase = (load("res://scenes/minigames/m13/m13.tscn") as PackedScene).instantiate()
	mg.configure("m13", "2v2", [0, 0, 1, 1], "board")
	get_tree().root.add_child(mg)
	get_tree().current_scene = mg
	await _snap("17_minigame_regras", 3.0)
	mg.hud.show_results([1, 1, 2, 2])
	await _snap("18_minigame_resultado", 2.0)
	print("QA FIM ", shots.size(), " capturas")
	get_tree().quit()
