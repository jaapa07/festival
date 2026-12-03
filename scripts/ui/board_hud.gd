class_name BoardHUD
extends CanvasLayer
## HUD do tabuleiro: paineis dos jogadores, rodada, dialogos, menus, banners e roletas.

signal _menu_done(idx: int)

var _menu_pick := -2

var session: Node
var panels: Array[Control] = []
var _coin_labels: Array[Label] = []
var _crystal_labels: Array[Label] = []
var _place_labels: Array[Label] = []
var _item_boxes: Array[HBoxContainer] = []
var _animo_rows: Array = []          # Festa Agitada: [HBoxContainer de coracoes, Label] por jogador
var _round_label: Label
var _dialog: PanelContainer
var _dialog_text: RichTextLabel
var _dialog_name: Label
var _dialog_portrait: TextureRect
var _menu_root: Control
var _banner: Label
var _hint: Label
var _hint_box: PanelContainer
var _root: Control
var _shown_coins: Array[int] = [0, 0, 0, 0]


func _ready() -> void:
	layer = 10
	_root = Control.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.theme = UITheme.build()
	add_child(_root)
	_build_round()
	_build_dialog()
	_banner = UITheme.label("", 96, Color.WHITE, true, 18)
	_banner.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_banner.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_banner.size = Vector2(1600, 200)
	_banner.position = Vector2(160, 380)
	_banner.visible = false
	_root.add_child(_banner)
	_hint_box = PanelContainer.new()
	var hs := UITheme.panel(Color(1, 0.97, 0.9, 0.94), UITheme.BROWN, 26, 4, 4)
	hs.content_margin_top = 6
	hs.content_margin_bottom = 6
	hs.content_margin_left = 26
	hs.content_margin_right = 26
	_hint_box.add_theme_stylebox_override("panel", hs)
	_hint_box.visible = false
	_root.add_child(_hint_box)
	_hint = UITheme.label("", 32, UITheme.BROWN, true)
	_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_hint_box.add_child(_hint)
	_menu_root = Control.new()
	_menu_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_menu_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_menu_root)


func setup(s: Node) -> void:
	session = s
	for i in Game.players.size():
		_build_panel(i)
		_shown_coins[i] = Game.players[i].coins
	# metodos (e nao lambdas) para o Godot desconectar sozinho quando o HUD for liberado
	Game.coins_changed.connect(_on_value_changed)
	Game.crystals_changed.connect(_on_value_changed)
	Game.items_changed.connect(_on_items_changed)
	refresh()


func _on_value_changed(_p: int, _d: int) -> void:
	refresh()


func _on_items_changed(_p: int) -> void:
	refresh()


# ------------------------------------------------------------ paineis
func _build_panel(i: int) -> void:
	var p: PlayerState = Game.players[i]
	var pc := PanelContainer.new()
	var st := UITheme.panel(UITheme.CREAM, p.color().darkened(0.35), 26, 6, 6)
	st.set_content_margin_all(10)
	pc.add_theme_stylebox_override("panel", st)
	pc.custom_minimum_size = Vector2(430, 136)
	var corners := [Vector2(20, 16), Vector2(1470, 16), Vector2(20, 924), Vector2(1470, 924)]
	pc.position = corners[i]
	_root.add_child(pc)
	var anchors := [Vector2(0, 0), Vector2(1, 0), Vector2(0, 1), Vector2(1, 1)]
	pc.set_meta("fit_anchor", anchors[i])
	pc.set_meta("fit_cap", minf(Game.ui_scale(), 1.35))
	pc.resized.connect(_fit_later.bind(pc, anchors[i], minf(Game.ui_scale(), 1.35)))
	_fit_later.call_deferred(pc, anchors[i], minf(Game.ui_scale(), 1.35))
	var hb := HBoxContainer.new()
	hb.add_theme_constant_override("separation", 10)
	pc.add_child(hb)
	var por := _portrait_widget(p.character_id, 104)
	hb.add_child(por)
	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", -4)
	vb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hb.add_child(vb)
	var top := HBoxContainer.new()
	var nm := UITheme.label(p.display_name() + ("  (CPU)" if p.is_ai else Loc.t("  J%d") % (p.index + 1)), 28, p.color().darkened(0.45), true)
	top.add_child(nm)
	vb.add_child(top)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 8)
	vb.add_child(row)
	row.add_child(_icon("crystal", 48))
	var cl := UITheme.label("0", 46, UITheme.BROWN, true)
	row.add_child(cl)
	var sp := Control.new()
	sp.custom_minimum_size = Vector2(14, 0)
	row.add_child(sp)
	row.add_child(_icon("coin", 44))
	var co := UITheme.label("10", 46, UITheme.BROWN, true)
	row.add_child(co)
	var items := HBoxContainer.new()
	items.add_theme_constant_override("separation", 4)
	vb.add_child(items)
	if _agitada_on():
		# barrinha de Animo: 10 coracoes sorridentes
		var arow := HBoxContainer.new()
		arow.add_theme_constant_override("separation", 1)
		vb.add_child(arow)
		var hearts := HBoxContainer.new()
		hearts.add_theme_constant_override("separation", 0)
		arow.add_child(hearts)
		for k in Economy.MAX_ANIMO:
			hearts.add_child(_icon("animo", 23))
		var al := UITheme.label("10", 24, Color("#E2338C"), true)
		arow.add_child(al)
		_animo_rows.append([hearts, al])
	var place := UITheme.label("1º", 46, Color.WHITE, true, 12)
	place.position = Vector2(372 if i % 2 == 0 else -14, -22)
	pc.add_child(place)
	place.top_level = false
	panels.append(pc)
	_coin_labels.append(co)
	_crystal_labels.append(cl)
	_place_labels.append(place)
	_item_boxes.append(items)


## Ajuste de escala adiado (metodo, para ser descartado se o HUD for liberado antes).
func _fit_later(c: Control, anchor: Vector2, sc: float) -> void:
	if is_instance_valid(c):
		UITheme.fit(c, anchor, sc)
		c.set_meta("base_scale", c.scale)


func _icon(name: String, size: int) -> Control:
	var tr := TextureRect.new()
	tr.texture = Data.icon(name)
	tr.custom_minimum_size = Vector2(size, size)
	tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	tr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	return tr


func _portrait_widget(cid: String, size: int) -> Control:
	var tex := Data.portrait(cid)
	var pc := Panel.new()
	pc.custom_minimum_size = Vector2(size, size)
	var st := UITheme.panel(Data.char_color(cid).lightened(0.35), Data.char_color(cid).darkened(0.3), size / 2, 4, 0)
	pc.add_theme_stylebox_override("panel", st)
	if tex:
		var tr := TextureRect.new()
		tr.texture = tex
		tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		tr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		tr.set_anchors_preset(Control.PRESET_FULL_RECT)
		tr.offset_left = 4
		tr.offset_top = 4
		tr.offset_right = -4
		tr.offset_bottom = -4
		pc.add_child(tr)
	else:
		var l := UITheme.label(Data.char_name(cid).substr(0, 1), size / 2, Color.WHITE, true, 8)
		l.set_anchors_preset(Control.PRESET_FULL_RECT)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		pc.add_child(l)
	return pc


func refresh() -> void:
	if panels.is_empty():
		return
	var places := Economy.final_places(Game.players)
	var place_cols := [Color("#FFC83D"), Color("#C9D3E6"), Color("#E09A5A"), Color("#8A7A9A")]
	for i in Game.players.size():
		var p: PlayerState = Game.players[i]
		_crystal_labels[i].text = str(p.crystals)
		_animate_coins(i, p.coins)
		_place_labels[i].text = Loc.ordinal(places[i])
		_place_labels[i].add_theme_color_override("font_color", place_cols[places[i] - 1])
		for c in _item_boxes[i].get_children():
			c.queue_free()
		for it in p.items:
			_item_boxes[i].add_child(_icon("item_" + it, 38))
		if p.shielded:
			_item_boxes[i].add_child(UITheme.label(Loc.t("Escudo"), 18, Color("#2F7BFF"), true))
		if i < _animo_rows.size():
			_refresh_animo(i, p)


func _agitada_on() -> bool:
	return session != null and session.get("agitada") != null


func _refresh_animo(i: int, p: PlayerState) -> void:
	var hearts: HBoxContainer = _animo_rows[i][0]
	var al: Label = _animo_rows[i][1]
	var full := Data.icon("animo")
	var empty := Data.icon("animo_vazio")
	for k in hearts.get_child_count():
		var tr := hearts.get_child(k) as TextureRect
		tr.texture = full if k < p.animo else empty
	var txt := "%d" % p.animo
	if p.dice_penalty > 0:
		txt += Loc.t("  zonzo -%d") % p.dice_penalty
	if al.text != txt and not Game.reduce_motion():
		al.pivot_offset = al.size / 2
		var tw := al.create_tween()
		tw.tween_property(al, "scale", Vector2(1.4, 1.4), 0.08)
		tw.tween_property(al, "scale", Vector2.ONE, 0.18)
	al.text = txt
	al.add_theme_color_override("font_color", Color("#E2338C") if p.animo > 3 else Color("#FF4A5A"))


func _animate_coins(i: int, target: int) -> void:
	var from := _shown_coins[i]
	_shown_coins[i] = target
	if from == target or Game.reduce_motion():
		_coin_labels[i].text = str(target)
		return
	var lbl := _coin_labels[i]
	var tw := lbl.create_tween()
	tw.tween_method(func(v: float) -> void: lbl.text = str(int(round(v))), float(from), float(target), clampf(absf(target - from) * 0.05, 0.2, 1.0))
	lbl.pivot_offset = lbl.size / 2
	var t2 := lbl.create_tween()
	t2.tween_property(lbl, "scale", Vector2(1.3, 1.3), 0.1)
	t2.tween_property(lbl, "scale", Vector2.ONE, 0.2)
	lbl.add_theme_color_override("font_color", Color("#2DBE6C") if target > from else Color("#FF4A5A"))
	t2.tween_callback(func() -> void: lbl.add_theme_color_override("font_color", UITheme.BROWN))


## Moedas voam do ponto da tela ate o painel do jogador.
func coin_fly(from: Vector2, player_idx: int, n: int) -> void:
	if Game.headless_sim or player_idx >= panels.size() or Game.reduce_motion():
		return
	var to := panels[player_idx].position + Vector2(200, 60)
	var tex := Data.icon("coin")
	for i in n:
		var c := TextureRect.new()
		c.texture = tex
		c.custom_minimum_size = Vector2(40, 40)
		c.size = Vector2(40, 40)
		c.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		c.position = from + Vector2(randf_range(-30, 30), randf_range(-30, 30))
		c.pivot_offset = Vector2(20, 20)
		_root.add_child(c)
		var mid := (c.position + to) * 0.5 + Vector2(randf_range(-120, 120), -160)
		var p0 := c.position
		var tw := c.create_tween()
		tw.tween_interval(i * 0.05)
		tw.tween_method(func(t: float) -> void:
			var a := p0.lerp(mid, t)
			var b := mid.lerp(to, t)
			c.position = a.lerp(b, t)
			c.rotation = t * 6.0
			c.scale = Vector2.ONE * (1.0 + sin(t * PI) * 0.5), 0.0, 1.0, 0.6).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN)
		tw.tween_callback(func() -> void:
			Audio.sfx("coin_gain", 1.2 + i * 0.03, -10.0)
			var pn := panels[player_idx]
			pn.pivot_offset = pn.size / 2
			var bump := pn.create_tween()
			bump.tween_property(pn, "scale", Vector2(1.08, 1.08), 0.05)
			bump.tween_property(pn, "scale", Vector2.ONE, 0.1)
			c.queue_free())


func highlight_player(idx: int) -> void:
	for i in panels.size():
		var tw := panels[i].create_tween()
		tw.tween_property(panels[i], "modulate", Color.WHITE if i == idx or idx < 0 else Color(0.8, 0.8, 0.8, 0.85), 0.2)
		# destaque relativo a escala ja ajustada a tela (nao desfaz o aumento no celular)
		if panels[i].has_meta("fit_anchor") and panels[i].size.x > 1.0:
			panels[i].scale = Vector2.ONE
			UITheme.fit(panels[i], panels[i].get_meta("fit_anchor"), panels[i].get_meta("fit_cap"))
			panels[i].set_meta("base_scale", panels[i].scale)
		var base: Vector2 = panels[i].get_meta("base_scale", Vector2.ONE)
		var t2 := panels[i].create_tween()
		t2.tween_property(panels[i], "scale", base * 1.06 if i == idx else base, 0.25).set_trans(Tween.TRANS_BACK)


func set_visible_panels(v: bool) -> void:
	for p in panels:
		p.visible = v
	_round_label.get_parent().visible = v


# ------------------------------------------------------------ rodada
func _build_round() -> void:
	var pc := PanelContainer.new()
	pc.add_theme_stylebox_override("panel", UITheme.panel(UITheme.PURPLE, Color.WHITE, 30, 5, 6))
	pc.position = Vector2(810, 18)
	pc.custom_minimum_size = Vector2(300, 70)
	_root.add_child(pc)
	_round_label = UITheme.label(Loc.t("Rodada 1/10"), 34, Color.WHITE, true)
	_round_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	pc.add_child(_round_label)
	pc.resized.connect(_fit_later.bind(pc, Vector2(0.5, 0.0), minf(Game.ui_scale(), 1.3)))
	_fit_later.call_deferred(pc, Vector2(0.5, 0.0), minf(Game.ui_scale(), 1.3))


func set_round(r: int, total: int, final_stretch: bool = false) -> void:
	_round_label.text = (Loc.t("RETA FINAL  ") if final_stretch else Loc.t("Rodada ")) + "%d/%d" % [r, total]
	var pc := _round_label.get_parent() as PanelContainer
	pc.add_theme_stylebox_override("panel", UITheme.panel(UITheme.PINK if final_stretch else UITheme.PURPLE, Color.WHITE, 30, 5, 6))


# ------------------------------------------------------------ dialogo
func _build_dialog() -> void:
	_dialog = PanelContainer.new()
	_dialog.position = Vector2(330, 690)
	_dialog.custom_minimum_size = Vector2(1260, 190)
	_dialog.visible = false
	_root.add_child(_dialog)
	_dialog.resized.connect(func() -> void: UITheme.fit(_dialog, Vector2(0.5, 1.0), minf(Game.ui_scale(), 1.35)))
	var hb := HBoxContainer.new()
	hb.add_theme_constant_override("separation", 18)
	_dialog.add_child(hb)
	_dialog_portrait = TextureRect.new()
	_dialog_portrait.custom_minimum_size = Vector2(150, 150)
	_dialog_portrait.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_dialog_portrait.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	hb.add_child(_dialog_portrait)
	var vb := VBoxContainer.new()
	vb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hb.add_child(vb)
	_dialog_name = UITheme.label("", 34, UITheme.PINK, true)
	vb.add_child(_dialog_name)
	_dialog_text = RichTextLabel.new()
	_dialog_text.bbcode_enabled = true
	_dialog_text.fit_content = true
	_dialog_text.scroll_active = false
	_dialog_text.add_theme_font_override("normal_font", UITheme.body_font)
	_dialog_text.add_theme_font_override("bold_font", UITheme.title_font)
	_dialog_text.add_theme_font_size_override("normal_font_size", 36)
	_dialog_text.add_theme_font_size_override("bold_font_size", 36)
	_dialog_text.add_theme_color_override("default_color", UITheme.BROWN)
	_dialog_text.size_flags_vertical = Control.SIZE_EXPAND_FILL
	vb.add_child(_dialog_text)


## Fala de um personagem (ex.: Madame Confete). Espera confirmacao de qualquer humano, ou tempo.
func say(char_id: String, text: String, auto_time: float = -1.0) -> void:
	if Game.headless_sim:
		return
	TouchControls.push_modal()
	_dialog.visible = true
	_dialog_portrait.texture = Data.portrait(char_id)
	_dialog_name.text = Data.char_name(char_id)
	_dialog_text.text = text
	_dialog_text.visible_ratio = 0.0
	_dialog.reset_size()
	UITheme.fit(_dialog, Vector2(0.5, 1.0), minf(Game.ui_scale(), 1.35))
	UITheme.pop_in(_dialog)
	Audio.voice(char_id, "fala")
	var speed := float(Game.settings.get("text_speed", 1.0))
	var dur := clampf(text.length() * 0.025 / maxf(speed, 0.2), 0.3, 3.0)
	var tw := create_tween()
	tw.tween_property(_dialog_text, "visible_ratio", 1.0, dur)
	var t := 0.0
	var wait_for := auto_time if auto_time > 0 else 6.0
	var all_ai := Game.humans().size() == 1 and Game.players[int(Game.humans()[0])].is_ai
	while true:
		await get_tree().process_frame
		if get_tree().paused:
			continue
		t += get_process_delta_time()
		if t > 0.25 and (InputRouter.any_just("a", Game.humans()) or Input.is_action_just_pressed("ui_accept") or Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT)):
			if _dialog_text.visible_ratio < 1.0:
				tw.kill()
				_dialog_text.visible_ratio = 1.0
				t = 0.2
				continue
			Audio.ui("ui_confirm")
			break
		if t > dur + wait_for or (all_ai and t > dur + 1.2) or (auto_time > 0 and t > dur + auto_time):
			break
	_dialog.visible = false
	TouchControls.pop_modal()


# ------------------------------------------------------------ banner
func banner(text: String, color: Color = Color.WHITE, hold: float = 1.0) -> void:
	if Game.headless_sim:
		return
	_banner.text = text
	_banner.add_theme_color_override("font_color", color)
	_banner.visible = true
	_banner.pivot_offset = _banner.size / 2
	_banner.scale = Vector2(0.2, 0.2)
	_banner.modulate.a = 1.0
	_banner.rotation = -0.08
	var tw := create_tween()
	tw.tween_property(_banner, "scale", Vector2.ONE, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.parallel().tween_property(_banner, "rotation", 0.0, 0.35)
	tw.tween_interval(hold)
	tw.tween_property(_banner, "modulate:a", 0.0, 0.25)
	await tw.finished
	_banner.visible = false


func hint(text: String) -> void:
	_hint.text = text
	_hint_box.visible = text != ""
	if text == "":
		return
	_hint_box.reset_size()
	await get_tree().process_frame
	if not is_instance_valid(_hint_box):
		return
	_hint_box.position = Vector2(960 - _hint_box.size.x / 2, 1060 - _hint_box.size.y)
	UITheme.fit(_hint_box, Vector2(0.5, 1.0), minf(Game.ui_scale(), 1.3))


# ------------------------------------------------------------ menus
## Menu de escolha. Jogador humano navega com cima/baixo + A (B cancela se permitido).
## IA escolhe ai_pick apos um pequeno atraso. Retorna indice ou -1 (cancelado).
func choose(player_idx: int, title: String, options: Array, ai_pick: int = 0, allow_cancel: bool = false, disabled: Array = [], descs: Array = []) -> int:
	var p: PlayerState = Game.players[player_idx] if player_idx >= 0 else null
	if Game.headless_sim:
		return ai_pick
	TouchControls.push_modal()
	var panel := PanelContainer.new()
	panel.add_theme_stylebox_override("panel", UITheme.panel(UITheme.CREAM, p.color().darkened(0.35) if p else UITheme.BROWN, 26, 6, 8))
	_menu_root.add_child(panel)
	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 10)
	panel.add_child(vb)
	var tl := UITheme.label(title, 34, UITheme.BROWN, true)
	tl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vb.add_child(tl)
	var desc_label: Label = null
	var buttons: Array[Button] = []
	for i in options.size():
		var b := Button.new()
		b.text = str(options[i])
		b.custom_minimum_size = Vector2(460, 64)
		b.disabled = i in disabled
		b.focus_mode = Control.FOCUS_NONE
		var idx := i
		b.pressed.connect(func() -> void:
			if p == null or not p.is_ai:
				_menu_done.emit(idx))
		vb.add_child(b)
		buttons.append(b)
	if not descs.is_empty():
		desc_label = UITheme.label("", 27, UITheme.BROWN)
		desc_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		desc_label.custom_minimum_size = Vector2(460, 60)
		vb.add_child(desc_label)
	if allow_cancel:
		vb.add_child(UITheme.label(Loc.t("B: voltar"), 24, Color("#9A8A7A")))
	await get_tree().process_frame
	panel.position = Vector2(960 - panel.size.x / 2, 540 - panel.size.y / 2 + 60)
	UITheme.fit(panel, Vector2(0.5, 0.5))
	UITheme.pop_in(panel)
	var sel := 0
	while sel < buttons.size() and buttons[sel].disabled:
		sel += 1
	sel = mini(sel, buttons.size() - 1)
	var result := -2
	_menu_pick = -2
	# (lambdas do GDScript capturam variaveis locais por copia: grava num membro)
	var cb := func(i: int) -> void: _menu_pick = i
	_menu_done.connect(cb)
	var t := 0.0
	var ai_delay := 0.7 / maxf(float(Game.settings.get("ai_speed", 1.0)), 0.2)
	var ai_moves: int = 0
	while result == -2:
		if _menu_pick != -2:
			result = _menu_pick
			break
		for i in buttons.size():
			var b := buttons[i]
			if i == sel:
				b.add_theme_stylebox_override("normal", UITheme.build().get_stylebox("focus", "Button"))
			else:
				b.remove_theme_stylebox_override("normal")
		if desc_label and sel < descs.size():
			desc_label.text = str(descs[sel])
		await get_tree().process_frame
		if get_tree().paused:
			continue
		t += get_process_delta_time()
		if p and p.is_ai:
			# a IA "move o cursor" ate a opcao para o jogador acompanhar
			if t > ai_delay * 0.5 and sel != ai_pick and t > ai_moves * 0.18 + ai_delay * 0.5:
				sel += 1 if ai_pick > sel else -1
				ai_moves += 1
				Audio.ui("ui_move")
			elif sel == ai_pick and t > ai_delay + ai_moves * 0.18:
				result = ai_pick
			continue
		var pidx := player_idx if player_idx >= 0 else 0
		var humans: Array = [pidx] if player_idx >= 0 else Game.humans()
		if InputRouter.any_just("down", humans) or Input.is_action_just_pressed("ui_down"):
			sel = _next_enabled(buttons, sel, 1)
			Audio.ui("ui_move")
		elif InputRouter.any_just("up", humans) or Input.is_action_just_pressed("ui_up"):
			sel = _next_enabled(buttons, sel, -1)
			Audio.ui("ui_move")
		elif InputRouter.any_just("a", humans) or Input.is_action_just_pressed("ui_accept"):
			if not buttons[sel].disabled:
				result = sel
		elif allow_cancel and (InputRouter.any_just("b", humans) or Input.is_action_just_pressed("ui_cancel")):
			result = -1
	_menu_done.disconnect(cb)
	TouchControls.pop_modal()
	Audio.ui("ui_confirm" if result >= 0 else "ui_cancel")
	if result >= 0 and result < buttons.size():
		var b := buttons[result]
		b.pivot_offset = b.size / 2
		var tw := b.create_tween()
		tw.tween_property(b, "scale", Vector2(1.08, 1.08), 0.08)
		tw.tween_property(b, "scale", Vector2.ONE, 0.08)
		await tw.finished
	panel.queue_free()
	return result


func _next_enabled(buttons: Array[Button], sel: int, dir: int) -> int:
	var n := buttons.size()
	for k in n:
		sel = (sel + dir + n) % n
		if not buttons[sel].disabled:
			return sel
	return sel


## Roleta animada que para em "result". Retorna result.
func roulette(title: String, options: Array, result: int, colors: Array = []) -> int:
	if Game.headless_sim:
		return result
	var panel := PanelContainer.new()
	panel.add_theme_stylebox_override("panel", UITheme.panel(UITheme.CREAM, UITheme.PURPLE, 30, 7, 10))
	_menu_root.add_child(panel)
	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 8)
	panel.add_child(vb)
	var tl := UITheme.label(title, 36, UITheme.PURPLE, true)
	tl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vb.add_child(tl)
	var labels: Array[PanelContainer] = []
	for i in options.size():
		var pc := PanelContainer.new()
		var col: Color = colors[i] if i < colors.size() else Color.WHITE
		pc.add_theme_stylebox_override("panel", UITheme.panel(col.lightened(0.5), UITheme.BROWN, 16, 3, 0))
		pc.custom_minimum_size = Vector2(560, 58)
		var l := UITheme.label(str(options[i]), 30, UITheme.BROWN, true)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		pc.add_child(l)
		vb.add_child(pc)
		labels.append(pc)
	await get_tree().process_frame
	panel.position = Vector2(960 - panel.size.x / 2, 520 - panel.size.y / 2)
	UITheme.fit(panel, Vector2(0.5, 0.5))
	UITheme.pop_in(panel)
	var n := options.size()
	var total := n * 3 + result + 1
	for k in total:
		var cur := k % n
		for i in n:
			labels[i].modulate = Color(1.25, 1.25, 1.25) if i == cur else Color(0.75, 0.75, 0.75)
			labels[i].scale = Vector2(1.05, 1.05) if i == cur else Vector2.ONE
		Audio.sfx("tick", 1.0 + float(k) / total * 0.5, -4.0)
		var frac := float(k) / total
		await get_tree().create_timer(0.04 + frac * frac * 0.22, false).timeout
	Audio.sfx("ding")
	for f in 4:
		labels[result].modulate = Color(1.6, 1.6, 1.3) if f % 2 == 0 else Color.WHITE
		await get_tree().create_timer(0.12, false).timeout
	await get_tree().create_timer(0.6, false).timeout
	panel.queue_free()
	return result


## Popup numerico flutuante sobre um ponto 3D.
func float_text(world_pos: Vector3, text: String, color: Color, cam: Camera3D) -> void:
	if Game.headless_sim or cam == null:
		return
	var l := UITheme.label(text, 54, color, true, 12)
	_root.add_child(l)
	var sp := cam.unproject_position(world_pos)
	l.position = sp - Vector2(60, 40)
	var tw := l.create_tween()
	tw.tween_property(l, "position:y", l.position.y - 90, 1.0).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tw.parallel().tween_property(l, "modulate:a", 0.0, 1.0).set_delay(0.5)
	tw.tween_callback(l.queue_free)
