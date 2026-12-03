extends Node3D
## Configuracao da festa: jogadores -> personagens -> tabuleiro -> regras -> iniciar.

const LEVELS := ["Fácil", "Normal", "Difícil"]

var ui: Control
var panel_box: VBoxContainer
var panel_root: PanelContainer
var backdrop: MenuBackdrop
var step := 0
var slots: Array = [
	{"human": true, "level": 1, "char": ""},
	{"human": false, "level": 1, "char": ""},
	{"human": false, "level": 1, "char": ""},
	{"human": false, "level": 1, "char": ""},
]
var picking_slot := 0
var board_idx := 0
var rounds := 10
var bonus := true
var agitada := false
var baron_slot := 3
var preview_models: Array = []


func _ready() -> void:
	_make_backdrop("porto_nuvens")
	ui = MenuKit.root_control(self)
	_show_step()
	Audio.play_music("char_select")


func _make_backdrop(bid: String) -> void:
	if backdrop:
		backdrop.queue_free()
	backdrop = MenuBackdrop.new()
	backdrop.board_id = bid
	backdrop.characters = [] as Array[String]
	add_child(backdrop)
	_refresh_preview_models()


func _refresh_preview_models() -> void:
	for m in preview_models:
		if is_instance_valid(m):
			m.queue_free()
	preview_models.clear()
	if backdrop == null:
		return
	for i in 4:
		var cid: String = slots[i]["char"]
		if cid == "":
			continue
		var m := CharacterModel.new()
		m.character_id = cid
		backdrop.add_child(m)
		m.scale = Vector3.ONE * 2.2
		m.position = Vector3(-3.3 + i * 2.2, 0.05, 6.8)
		m.rotation.y = 0.0
		m.play("wave" if i == picking_slot and step == 1 else "idle")
		preview_models.append(m)
		var ped: Node3D = (load("res://assets/props/pedestal.glb") as PackedScene).instantiate()
		m.add_child(ped)
		ped.position.y = -0.1
		ped.scale = Vector3.ONE * 1.3
	backdrop.models.clear()
	for m in preview_models:
		backdrop.models.append(m)


func _clear_panel(title: String, width: float = 760.0) -> VBoxContainer:
	if panel_root:
		panel_root.queue_free()
	var vb := MenuKit.panel(ui, Vector2(60, 50), Vector2(width, 0), UITheme.PURPLE)
	panel_root = vb.get_parent()
	MenuKit.title(vb, Loc.t("%s — %s") % [Loc.t(Game.MODES.get(Game.mode, "")), title], 38)
	panel_box = vb
	return vb


func _show_step() -> void:
	match step:
		0: _step_players()
		1: _step_characters()
		2: _step_board()
		3: _step_rules()


func _process(_d: float) -> void:
	if Transition.covered:
		return
	if MenuKit.back_pressed():
		Audio.ui("ui_cancel")
		if step == 0:
			Game.goto("res://scenes/menus/main_menu.tscn")
		else:
			if step == 1 and picking_slot > 0:
				picking_slot -= 1
				slots[picking_slot]["char"] = ""
			else:
				step -= 1
				if step == 1:
					picking_slot = 0
					for s in slots:
						s["char"] = ""
			_refresh_preview_models()
			_show_step()


# ------------------------------------------------------------ passo 0
func _step_players() -> void:
	var vb := _clear_panel(Loc.t("Jogadores"))
	vb.add_child(UITheme.label(Loc.t("Escolha quem é humano e o nível de cada CPU."), 27))
	var first: Button
	for i in 4:
		var s: Dictionary = slots[i]
		var txt := Loc.t("J%d: %s") % [i + 1, Loc.t("Humano") if s["human"] else "CPU " + Loc.t(LEVELS[s["level"]])]
		var idx := i
		var b := MenuKit.button(vb, txt, func() -> void: _cycle_slot(idx), 680)
		if i == 0:
			first = b
	var keys := UITheme.label(Loc.t("Teclado: J1 WASD+Espaço · J2 setas+Enter · J3 IJKL+U · J4 Numpad 8456+0\nControles: o controle N é o jogador N."), 24, Color("#7A6A5A"))
	keys.visible = not Game.is_touch_device()
	vb.add_child(keys)
	MenuKit.button(vb, Loc.t("Próximo »"), func() -> void:
		step = 1
		picking_slot = 0
		_show_step(), 680)
	first.grab_focus.call_deferred()


func _cycle_slot(i: int) -> void:
	var s: Dictionary = slots[i]
	# Humano -> CPU Facil -> CPU Normal -> CPU Dificil -> Humano
	if s["human"]:
		s["human"] = false
		s["level"] = 0
	elif s["level"] < 2:
		s["level"] += 1
	else:
		s["human"] = true
	_any_human()
	_step_players()
	(panel_box.get_child(2 + i) as Button).grab_focus.call_deferred()


func _any_human() -> void:
	pass


# ------------------------------------------------------------ passo 1
func _step_characters() -> void:
	var vb := _clear_panel(Loc.t("Personagens"), 900)
	# CPUs escolhem automaticamente quando chega a vez delas
	while picking_slot < 4 and not slots[picking_slot]["human"]:
		_auto_pick(picking_slot)
		picking_slot += 1
	if picking_slot >= 4:
		_refresh_preview_models()
		step = 2
		_show_step()
		return
	_refresh_preview_models()
	vb.add_child(UITheme.label(Loc.t("Jogador %d, escolha seu personagem!") % (picking_slot + 1), 30, Data.char_color(Data.playable[0]).darkened(0.4), true))
	var grid := GridContainer.new()
	grid.columns = 4
	grid.add_theme_constant_override("h_separation", 12)
	grid.add_theme_constant_override("v_separation", 12)
	vb.add_child(grid)
	var desc := UITheme.label("", 27)
	desc.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	desc.custom_minimum_size = Vector2(860, 70)
	var first: Button
	for cid in Data.playable:
		var taken := false
		for s in slots:
			if s["char"] == cid:
				taken = true
		var b := Button.new()
		b.custom_minimum_size = Vector2(206, 210)
		b.icon = Data.portrait(cid)
		b.expand_icon = true
		b.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
		b.vertical_icon_alignment = VERTICAL_ALIGNMENT_TOP
		b.text = Data.char_name(cid)
		b.add_theme_font_size_override("font_size", 24)
		var locked := not Game.is_char_unlocked(cid)
		b.disabled = taken or locked
		if locked:
			b.text = Loc.t("Liberar na Campanha")
		var c: String = cid
		b.pressed.connect(func() -> void: _pick(c))
		b.focus_entered.connect(func() -> void:
			Audio.ui("ui_move")
			var ch: Dictionary = Data.characters[c]
			desc.text = Loc.t("%s — %s. Dado pessoal: %s") % [ch["name"], ch["concept"], str(ch["dice"])])
		b.mouse_entered.connect(func() -> void: b.grab_focus())
		grid.add_child(b)
		if first == null and not taken:
			first = b
	vb.add_child(desc)
	if first:
		first.grab_focus.call_deferred()


func _pick(cid: String) -> void:
	slots[picking_slot]["char"] = cid
	Audio.ui("ui_confirm")
	Audio.voice(cid, "alegria")
	picking_slot += 1
	_step_characters()


func _auto_pick(i: int) -> void:
	var free: Array = []
	for cid in Data.playable:
		var taken := false
		for s in slots:
			if s["char"] == cid:
				taken = true
		if not taken and Game.is_char_unlocked(cid):
			free.append(cid)
	slots[i]["char"] = Rng.pick(free)


# ------------------------------------------------------------ passo 2
func _step_board() -> void:
	var vb := _clear_panel(Loc.t("Tabuleiro"), 760)
	var first: Button
	var desc := UITheme.label("", 27)
	desc.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	desc.custom_minimum_size = Vector2(700, 100)
	for i in Data.board_order.size():
		var bid: String = Data.board_order[i]
		var unlocked := Game.is_board_unlocked(bid)
		var b := MenuKit.button(vb, Data.board_name(bid) if unlocked else Loc.t("(bloqueado)") + " " + Data.board_name(bid) + Loc.t(" (vença a Campanha)"), func() -> void:
			board_idx = Data.board_order.find(bid)
			Game.board_id = bid
			step = 3
			_show_step(), 700)
		b.disabled = not unlocked
		var info: Dictionary = Data.boards[bid]
		b.focus_entered.connect(func() -> void:
			desc.text = str(info.get("desc", ""))
			if backdrop and backdrop.board_id != bid:
				_make_backdrop(bid))
		if first == null:
			first = b
	vb.add_child(desc)
	first.grab_focus.call_deferred()


# ------------------------------------------------------------ passo 3
func _step_rules() -> void:
	var vb := _clear_panel(Loc.t("Regras"), 760)
	var rb := MenuKit.button(vb, "", func() -> void: pass, 700)
	var opts := [5, 10, 15, 20]
	var upd := func() -> void:
		rb.text = Loc.t("Rodadas: %d %s") % [rounds, Loc.t("(Rápido)") if rounds == 5 else ""]
	upd.call()
	rb.pressed.connect(func() -> void:
		rounds = opts[(opts.find(rounds) + 1) % opts.size()]
		upd.call())
	var bb := MenuKit.button(vb, "", func() -> void: pass, 700)
	var upd2 := func() -> void: bb.text = Loc.t("Prêmios bônus: %s") % (Loc.t("Ligados") if bonus else Loc.t("Desligados"))
	upd2.call()
	bb.pressed.connect(func() -> void:
		bonus = not bonus
		upd2.call())
	if Game.mode in ["classic", "teams"]:
		var ab := MenuKit.button(vb, "", func() -> void: pass, 700)
		var ag_desc := UITheme.label("", 24)
		ag_desc.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		ag_desc.custom_minimum_size = Vector2(700, 0)
		var upd4 := func() -> void:
			ab.text = Loc.t("Festa Agitada: %s") % (Loc.t("Sim") if agitada else Loc.t("Não"))
			ag_desc.text = Loc.t("Ânimo, travessuras (bexigas, tortas, tambor, mola), barracas, casas de perigo, Baú Lendário e ordem pelo minigame.") if agitada else Loc.t("Regras clássicas, sem travessuras.")
		upd4.call()
		ab.pressed.connect(func() -> void:
			agitada = not agitada
			upd4.call())
		vb.add_child(ag_desc)
	if Game.mode == "teams":
		vb.add_child(UITheme.label(Loc.t("Duplas: %s + %s  ×  %s + %s") % [Data.char_name(slots[0]["char"]), Data.char_name(slots[1]["char"]), Data.char_name(slots[2]["char"]), Data.char_name(slots[3]["char"])], 27, UITheme.BLUE, true))
		vb.add_child(UITheme.label(Loc.t("Moedas individuais, Cristais somados por dupla. Minigames sempre 2 contra 2."), 24))
	if Game.mode == "baron":
		var brb := MenuKit.button(vb, "", func() -> void: pass, 700)
		var upd3 := func() -> void: brb.text = Loc.t("Quem é o Barão: J%d (%s)") % [baron_slot + 1, Data.char_name(slots[baron_slot]["char"])]
		upd3.call()
		brb.pressed.connect(func() -> void:
			baron_slot = (baron_slot + 1) % 4
			upd3.call())
		vb.add_child(UITheme.label(Loc.t("O Barão persegue os outros 3. Eles têm 6 corações em conjunto e vencem se sobreviverem."), 24))
	if Game.mode == "caravan":
		vb.add_child(UITheme.label(Loc.t("Todos viajam juntos num balão. O capitão muda a cada rodada. Junte minicristais e vença o chefe no fim!"), 24))
	var go := MenuKit.button(vb, Loc.t("Começar a festa! »"), _start, 700)
	rb.grab_focus.call_deferred()
	go.add_theme_color_override("font_color", UITheme.PINK)


func _start() -> void:
	Game.players.clear()
	for i in 4:
		var p := PlayerState.new()
		p.index = i
		p.character_id = slots[i]["char"]
		p.is_ai = not slots[i]["human"]
		p.ai_level = int(slots[i]["level"])
		p.device = i
		p.team = 0 if i < 2 else 1
		Game.players.append(p)
	Game.rounds = rounds
	Game.bonus_enabled = bonus
	Game.rules_agitada = agitada and Game.mode in ["classic", "teams"]
	Game.reset_for_match()
	Save.clear_match()
	Rng.reseed(int(Time.get_unix_time_from_system()))
	match Game.mode:
		"caravan":
			Game.goto("res://scenes/board/caravan.tscn")
		"baron":
			Game.campaign_stage = Game.campaign_stage if not Game.campaign_stage.is_empty() else {}
			Game.set_meta("baron_slot", baron_slot)
			Game.goto("res://scenes/board/baron.tscn")
		_:
			Game.goto("res://scenes/board/board.tscn")
