class_name PauseMenu
extends CanvasLayer
## Pausa do tabuleiro (Start/Esc de qualquer humano): continuar, regras, opções rápidas, salvar e sair.

var session: BoardSession
var _panel: Control
var _open := false


func _ready() -> void:
	layer = 50
	process_mode = Node.PROCESS_MODE_ALWAYS


func _process(_d: float) -> void:
	if Transition.covered or session == null:
		return
	if session.state == "MINIGAME":
		return
	if InputRouter.any_just("start", Game.humans()):
		if _open:
			close()
		else:
			open()


func open() -> void:
	_open = true
	TouchControls.push_modal()
	get_tree().paused = true
	Audio.ui("ui_confirm")
	var root := Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.theme = UITheme.build()
	add_child(root)
	_panel = root
	var dim := ColorRect.new()
	dim.color = Color(0.1, 0.05, 0.15, 0.55)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.add_child(dim)
	var vb := MenuKit.panel(root, Vector2(660, 140), Vector2(600, 0), UITheme.PURPLE)
	MenuKit.title(vb, Loc.t("Pausa"), 56)
	vb.add_child(UITheme.label(Loc.t("%s · Rodada %d/%d") % [Data.board_name(Game.board_id), session.current_round, Game.rounds], 24))
	var first := MenuKit.button(vb, Loc.t("Continuar"), close, 560)
	MenuKit.button(vb, Loc.t("Regras do tabuleiro"), func() -> void: _rules(vb), 560)
	var spd := MenuKit.button(vb, "", func() -> void: pass, 560)
	var upd := func() -> void: spd.text = Loc.t("Velocidade da CPU: %s") % {0.7: Loc.t("Lenta"), 1.0: Loc.t("Normal"), 1.6: Loc.t("Rápida"), 2.5: Loc.t("Turbo")}.get(float(Game.settings["ai_speed"]), Loc.t("Normal"))
	upd.call()
	spd.pressed.connect(func() -> void:
		var vals := [0.7, 1.0, 1.6, 2.5]
		var i := vals.find(float(Game.settings["ai_speed"]))
		Game.set_setting("ai_speed", vals[(i + 1) % vals.size()])
		upd.call())
	var mus := MenuKit.button(vb, "", func() -> void: pass, 560)
	var upd2 := func() -> void: mus.text = Loc.t("Volume da música: %d%%") % int(float(Game.settings["music_vol"]) * 100)
	upd2.call()
	mus.pressed.connect(func() -> void:
		var v := float(Game.settings["music_vol"]) - 0.2
		if v < -0.01:
			v = 1.0
		Game.set_setting("music_vol", snappedf(v, 0.2))
		upd2.call())
	MenuKit.button(vb, Loc.t("Salvar e sair (continua do início da rodada)"), func() -> void:
		get_tree().paused = false
		Game.goto("res://scenes/menus/main_menu.tscn"), 560)
	first.grab_focus.call_deferred()


func _rules(vb: VBoxContainer) -> void:
	var l := UITheme.label(session.rules.intro_text().replace("[b]", "").replace("[/b]", "") + Loc.t("\n\nCristal: %d moedas. Azul +3, vermelha -3 (dobro na Reta Final).") % session.crystal_price(), 22)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size = Vector2(560, 0)
	vb.add_child(l)


func close() -> void:
	_open = false
	TouchControls.pop_modal()
	if _panel:
		_panel.queue_free()
	get_tree().paused = false
	Audio.ui("ui_cancel")
