extends Node3D
## Opcoes: audio, video, acessibilidade, velocidades e remapeamento de teclas.

var ui: Control
var vb: VBoxContainer
var _outer: VBoxContainer
var _waiting_key: Array = []   # [jogador, acao, botao]


func _ready() -> void:
	var bd := MenuBackdrop.new()
	bd.characters = [] as Array[String]
	add_child(bd)
	ui = MenuKit.root_control(self)
	_build()


func _build() -> void:
	if _outer:
		_outer.get_parent().queue_free()
	# lista com rolagem: as letras nao encolhem mesmo com muitas opcoes (celular)
	_outer = MenuKit.panel(ui, Vector2(80, 24), Vector2(900, 0), UITheme.PURPLE)
	MenuKit.title(_outer, Loc.t("Opções"), 46)
	var sc := ScrollContainer.new()
	sc.custom_minimum_size = Vector2(880, 520 if Game.is_touch_device() else 780)
	sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	sc.follow_focus = true
	_outer.add_child(sc)
	vb = VBoxContainer.new()
	vb.add_theme_constant_override("separation", 12)
	vb.custom_minimum_size = Vector2(860, 0)
	sc.add_child(vb)
	var first := _slider(Loc.t("Música"), "music_vol")
	_slider(Loc.t("Efeitos"), "sfx_vol")
	_slider(Loc.t("Vozes"), "voice_vol")
	_slider(Loc.t("Interface"), "ui_vol")
	_toggle(Loc.t("Tela cheia"), "fullscreen")
	_toggle(Loc.t("Reduzir movimento (sem tremidas/câmera lenta)"), "reduce_motion")
	_toggle(Loc.t("Tremer a tela em impactos"), "screen_shake")
	_toggle(Loc.t("Alto contraste na interface"), "high_contrast")
	_toggle(Loc.t("Controles de toque na tela (celular/tablet)"), "touch_controls")
	_cycle(Loc.t("Tamanho da interface"), "ui_size", ["auto", "normal", "grande", "enorme"], [Loc.t("Automático"), Loc.t("Normal"), Loc.t("Grande"), Loc.t("Enorme")])
	_cycle(Loc.t("Qualidade gráfica"), "graphics", ["auto", "baixo", "alto"], [Loc.t("Automática"), Loc.t("Leve (celular)"), Loc.t("Alta (PC)")])
	_cycle(Loc.t("Velocidade do texto"), "text_speed", [0.6, 1.0, 1.6, 2.5], [Loc.t("Lenta"), Loc.t("Normal"), Loc.t("Rápida"), Loc.t("Muito rápida")])
	_cycle(Loc.t("Velocidade da CPU"), "ai_speed", [0.7, 1.0, 1.6, 2.5], [Loc.t("Lenta"), Loc.t("Normal"), Loc.t("Rápida"), Loc.t("Turbo")])
	var lang_btn := _language_button()
	MenuKit.button(vb, Loc.t("Remapear teclado »"), _remap_screen, 840)
	MenuKit.button(_outer, Loc.t("Voltar"), func() -> void: Game.goto("res://scenes/menus/main_menu.tscn"), 860)
	if _focus_language:
		_focus_language = false
		lang_btn.grab_focus.call_deferred()
	else:
		first.grab_focus.call_deferred()


var _focus_language := false


## "Idioma / Language": alterna Portugues/English na hora e recarrega a tela.
func _language_button() -> Button:
	var b := MenuKit.button(vb, "", func() -> void: pass, 840)
	b.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	b.text = "Idioma / Language: %s" % Loc.LANGUAGE_NAMES.get(Loc.current(), "Português")  # i18n: ignore
	b.pressed.connect(func() -> void:
		var i := (Loc.LANGUAGES.find(Loc.current()) + 1) % Loc.LANGUAGES.size()
		Game.set_language(Loc.LANGUAGES[i])
		_focus_language = true
		_build())
	return b


func _slider(label: String, key: String) -> Control:
	var hb := HBoxContainer.new()
	hb.add_theme_constant_override("separation", 20)
	vb.add_child(hb)
	var l := UITheme.label(label, 28, UITheme.BROWN, true)
	l.custom_minimum_size = Vector2(240, 0)
	hb.add_child(l)
	var s := HSlider.new()
	s.min_value = 0
	s.max_value = 1
	s.step = 0.05
	s.value = float(Game.settings[key])
	s.custom_minimum_size = Vector2(520, 40)
	s.focus_mode = Control.FOCUS_ALL
	s.value_changed.connect(func(v: float) -> void:
		Game.set_setting(key, v)
		Audio.ui("ui_move"))
	hb.add_child(s)
	var pct := UITheme.label("%d%%" % int(s.value * 100), 24)
	s.value_changed.connect(func(v: float) -> void: pct.text = "%d%%" % int(v * 100))
	hb.add_child(pct)
	return s


func _toggle(label: String, key: String) -> Button:
	var b := MenuKit.button(vb, "", func() -> void: pass, 840)
	var upd := func() -> void: b.text = "%s: %s" % [label, Loc.t("Sim") if Game.settings[key] else Loc.t("Não")]
	upd.call()
	b.pressed.connect(func() -> void:
		Game.set_setting(key, not bool(Game.settings[key]))
		upd.call())
	return b


func _cycle(label: String, key: String, values: Array, names: Array) -> Button:
	var b := MenuKit.button(vb, "", func() -> void: pass, 840)
	var upd := func() -> void:
		var i := _closest(values, Game.settings[key])
		b.text = "%s: %s" % [label, names[i]]
	upd.call()
	b.pressed.connect(func() -> void:
		var i := (_closest(values, Game.settings[key]) + 1) % values.size()
		Game.set_setting(key, values[i])
		upd.call())
	return b


func _closest(values: Array, v: Variant) -> int:
	if v is String:
		return maxi(0, values.find(v))
	var best := 0
	for i in values.size():
		if absf(float(values[i]) - float(v)) < absf(float(values[best]) - float(v)):
			best = i
	return best


func _remap_screen() -> void:
	if _outer:
		_outer.get_parent().queue_free()
	vb = MenuKit.panel(ui, Vector2(80, 30), Vector2(1200, 0), UITheme.PURPLE)
	_outer = vb
	MenuKit.title(vb, Loc.t("Remapear teclado"), 44)
	vb.add_child(UITheme.label(Loc.t("Escolha uma ação e aperte a nova tecla. Controles de videogame já funcionam automaticamente."), 22))
	var grid := GridContainer.new()
	grid.columns = 5
	grid.add_theme_constant_override("h_separation", 8)
	grid.add_theme_constant_override("v_separation", 6)
	vb.add_child(grid)
	var names := {"left": Loc.t("Esquerda"), "right": Loc.t("Direita"), "up": Loc.t("Cima"), "down": Loc.t("Baixo"), "a": Loc.t("A (confirmar)"), "b": Loc.t("B (voltar)"), "x": Loc.t("X (treinar/item)"), "start": Loc.t("Start (pausa)")}
	grid.add_child(UITheme.label("", 20))
	for p in 4:
		grid.add_child(UITheme.label(Loc.t("Jogador %d") % (p + 1), 24, UITheme.PURPLE, true))
	var first: Button
	for a in InputRouter.ACTIONS:
		grid.add_child(UITheme.label(names[a], 22, UITheme.BROWN, true))
		for p in 4:
			var b := Button.new()
			b.text = InputRouter.key_label(p, a)
			b.custom_minimum_size = Vector2(220, 46)
			b.add_theme_font_size_override("font_size", 20)
			var pp := p
			var aa: String = a
			b.pressed.connect(func() -> void:
				_waiting_key = [pp, aa, b]
				b.text = Loc.t("aperte...")
				Audio.ui("ui_confirm"))
			grid.add_child(b)
			if first == null:
				first = b
	MenuKit.button(vb, Loc.t("Restaurar padrão"), func() -> void:
		InputRouter.custom_keys = [{}, {}, {}, {}]
		InputRouter.rebuild()
		Save.save_all()
		_remap_screen(), 600)
	MenuKit.button(vb, Loc.t("Voltar"), func() -> void: _build(), 600)
	first.grab_focus.call_deferred()


func _unhandled_input(event: InputEvent) -> void:
	if _waiting_key.is_empty():
		return
	if event is InputEventKey and event.pressed:
		var k := (event as InputEventKey).physical_keycode
		InputRouter.set_key(int(_waiting_key[0]), str(_waiting_key[1]), k)
		(_waiting_key[2] as Button).text = OS.get_keycode_string(k)
		_waiting_key = []
		Save.save_all()
		get_viewport().set_input_as_handled()


func _process(_d: float) -> void:
	if _waiting_key.is_empty() and not Transition.covered and MenuKit.back_pressed():
		Game.goto("res://scenes/menus/main_menu.tscn")
