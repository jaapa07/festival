extends Control
## Primeira execucao: "Escolha o idioma / Choose your language".
## Dois botoes grandes com bandeirinhas desenhadas por codigo; teclado, controle, mouse e toque.
## Salva em Game.settings["language"] e segue para a abertura (boot).

const NEXT := "res://scenes/boot/boot.tscn"

var _buttons: Array[Button] = []
var _done := false


func _ready() -> void:
	theme = UITheme.build()
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var bg := ColorRect.new()
	bg.color = Color("#FFF6E5")
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(bg)
	var stripes := Stripes.new()
	stripes.set_anchors_preset(Control.PRESET_FULL_RECT)
	stripes.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(stripes)

	var root := Control.new()
	root.position = Vector2.ZERO
	root.size = Vector2(1920, 1080)
	add_child(root)
	var t1 := UITheme.label("Escolha o idioma", 76, UITheme.PURPLE, true)  # i18n: ignore
	t1.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	t1.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	t1.position = Vector2(0, 150)
	t1.size = Vector2(1920, 110)
	root.add_child(t1)
	var t2 := UITheme.label("Choose your language", 52, UITheme.PINK, true)  # i18n: ignore
	t2.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	t2.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	t2.position = Vector2(0, 260)
	t2.size = Vector2(1920, 80)
	root.add_child(t2)

	var langs := [["pt_BR", "Português", "br"], ["en", "English", "uk"]]  # i18n: ignore
	for i in langs.size():
		var b := _lang_button(str(langs[i][0]), str(langs[i][1]), str(langs[i][2]))
		b.position = Vector2(960 - 600 + i * 640, 420)
		root.add_child(b)
		_buttons.append(b)
	_buttons[0].focus_neighbor_right = _buttons[1].get_path()
	_buttons[1].focus_neighbor_left = _buttons[0].get_path()
	for b in _buttons:
		b.focus_neighbor_top = b.get_path()
		b.focus_neighbor_bottom = b.get_path()
	var hint := UITheme.label("«  »  ·  A / Enter", 28, Color("#9A8A7A"))  # i18n: ignore
	hint.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hint.position = Vector2(0, 900)
	hint.size = Vector2(1920, 40)
	root.add_child(hint)
	var cur := 1 if Loc.current() == "en" else 0
	_buttons[cur].grab_focus.call_deferred()
	for k in _buttons.size():
		UITheme.pop_in(_buttons[k], 0.15 + k * 0.1)


func _lang_button(lang: String, text: String, flag: String) -> Button:
	var b := Button.new()
	b.custom_minimum_size = Vector2(560, 380)
	b.size = b.custom_minimum_size
	b.focus_mode = Control.FOCUS_ALL
	b.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	var f := Flag.new()
	f.kind = flag
	f.position = Vector2(100, 46)
	f.size = Vector2(360, 216)
	f.mouse_filter = Control.MOUSE_FILTER_IGNORE
	b.add_child(f)
	var l := UITheme.label(text, 58, UITheme.BROWN, true)
	l.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.position = Vector2(0, 278)
	l.size = Vector2(560, 80)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	b.add_child(l)
	b.pressed.connect(func() -> void: _choose(lang))
	b.focus_entered.connect(func() -> void:
		Audio.ui("ui_move")
		b.pivot_offset = b.size / 2
		var tw := b.create_tween()
		tw.tween_property(b, "scale", Vector2(1.06, 1.06), 0.1)
		tw.tween_property(b, "scale", Vector2(1.03, 1.03), 0.1))
	b.focus_exited.connect(func() -> void: b.scale = Vector2.ONE)
	b.mouse_entered.connect(func() -> void: b.grab_focus())
	return b


func _choose(lang: String) -> void:
	if _done:
		return
	_done = true
	Audio.ui("ui_confirm")
	Game.set_language(lang)
	Game.goto(NEXT)


func _process(_d: float) -> void:
	if _done:
		return
	# controles de qualquer jogador (InputRouter) alem das acoes ui_* padrao
	for p in 4:
		if InputRouter.just(p, "left"):
			_buttons[0].grab_focus()
		elif InputRouter.just(p, "right"):
			_buttons[1].grab_focus()
		elif InputRouter.just(p, "a"):
			for k in _buttons.size():
				if _buttons[k].has_focus():
					_choose("pt_BR" if k == 0 else "en")


## Bandeirinha desenhada por codigo (sem imagem): "br" (Brasil) ou "uk" (Reino Unido).
class Flag extends Control:
	var kind := "br"

	func _ready() -> void:
		clip_contents = true

	func _draw() -> void:
		var w := size.x
		var h := size.y
		if kind == "br":
			draw_rect(Rect2(0, 0, w, h), Color("#009C3B"))
			var mx := w * 0.085
			var my := h * 0.14
			draw_colored_polygon(PackedVector2Array([Vector2(w / 2, my), Vector2(w - mx, h / 2), Vector2(w / 2, h - my), Vector2(mx, h / 2)]), Color("#FFDF00"))
			var c := Vector2(w / 2, h / 2)
			var r := h * 0.25
			draw_circle(c, r, Color("#002776"))
			# faixa branca curva dentro do circulo
			var big_c := c + Vector2(-r * 0.35, r * 2.2)
			var big_r := r * 2.45
			var pts := PackedVector2Array()
			for k in 61:
				var a := -PI / 2 - 0.55 + 1.1 * k / 60.0
				var p := big_c + Vector2(cos(a), sin(a)) * big_r
				if p.distance_to(c) <= r - 2.0:
					pts.append(p)
			if pts.size() > 1:
				draw_polyline(pts, Color.WHITE, h * 0.045, true)
			# estrelinhas
			for s in [Vector2(-0.35, 0.35), Vector2(0.1, 0.5), Vector2(0.45, 0.3), Vector2(-0.05, 0.25), Vector2(0.3, 0.6), Vector2(-0.4, 0.6)]:
				draw_circle(c + s * r, h * 0.012, Color.WHITE)
		else:
			draw_rect(Rect2(0, 0, w, h), Color("#012169"))
			var diag := h * 0.2
			draw_line(Vector2(0, 0), Vector2(w, h), Color.WHITE, diag)
			draw_line(Vector2(0, h), Vector2(w, 0), Color.WHITE, diag)
			var red := Color("#C8102E")
			var rd := h * 0.07
			# diagonais vermelhas deslocadas (contra-troca simplificada)
			var off := Vector2(0, rd * 0.6)
			draw_line(Vector2(0, 0) + off, Vector2(w / 2, h / 2) + off, red, rd)
			draw_line(Vector2(w / 2, h / 2) - off, Vector2(w, h) - off, red, rd)
			draw_line(Vector2(0, h) - off, Vector2(w / 2, h / 2) - off, red, rd)
			draw_line(Vector2(w / 2, h / 2) + off, Vector2(w, 0) + off, red, rd)
			draw_rect(Rect2(w / 2 - h / 6, 0, h / 3, h), Color.WHITE)
			draw_rect(Rect2(0, h / 2 - h / 6, w, h / 3), Color.WHITE)
			draw_rect(Rect2(w / 2 - h / 10, 0, h / 5, h), red)
			draw_rect(Rect2(0, h / 2 - h / 10, w, h / 5), red)
		draw_rect(Rect2(1.5, 1.5, w - 3, h - 3), UITheme.BROWN, false, 5.0)


## Fundo com faixas diagonais suaves (bandeirolas de festa).
class Stripes extends Control:
	func _draw() -> void:
		var cols := [Color("#FF4A5A"), Color("#FFC83D"), Color("#2DBE6C"), Color("#2F7BFF"), Color("#E2338C")]
		for k in 26:
			var x := -400.0 + k * 100.0
			var col: Color = cols[k % cols.size()]
			col.a = 0.10
			draw_colored_polygon(PackedVector2Array([Vector2(x, 0), Vector2(x + 50, 0), Vector2(x + 450, 1080), Vector2(x + 400, 1080)]), col)
		# bandeirolas no topo
		for k in 25:
			var x0 := k * 80.0
			var col: Color = cols[k % cols.size()]
			draw_colored_polygon(PackedVector2Array([Vector2(x0, 20), Vector2(x0 + 70, 20), Vector2(x0 + 35, 80)]), col)
		draw_line(Vector2(0, 20), Vector2(1920, 20), UITheme.BROWN, 4.0)
