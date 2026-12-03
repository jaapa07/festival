class_name MinigameHUD
extends CanvasLayer
## Interface comum dos minigames: cartao de regras, cronometro, placar, contagem, resultados e pausa.

signal _picked(v: String)

var _pick := ""

var mg: Node
var _root: Control
var _timer_label: Label
var _timer_panel: PanelContainer
var _score_labels: Dictionary = {}
var _big: Label
var _practice_label: Label
var _layer: Control


func _ready() -> void:
	layer = 20
	process_mode = Node.PROCESS_MODE_ALWAYS
	_root = Control.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.theme = UITheme.build()
	add_child(_root)
	_big = UITheme.label("", 200, Color.WHITE, true, 28)
	_big.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_big.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_big.position = Vector2(460, 340)
	_big.size = Vector2(1000, 400)
	_big.visible = false
	_root.add_child(_big)
	_practice_label = UITheme.label(Loc.t("TREINO — Start/B para sair"), 36, Color.WHITE, true, 12)
	_practice_label.position = Vector2(700, 110)
	_practice_label.visible = false
	_root.add_child(_practice_label)
	_layer = Control.new()
	_layer.set_anchors_preset(Control.PRESET_FULL_RECT)
	_layer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_layer)


func setup(m: Node) -> void:
	mg = m
	_timer_panel = PanelContainer.new()
	_timer_panel.add_theme_stylebox_override("panel", UITheme.panel(UITheme.CREAM, UITheme.BROWN, 30, 5, 6))
	_timer_panel.position = Vector2(880, 18)
	_timer_panel.custom_minimum_size = Vector2(160, 80)
	_root.add_child(_timer_panel)
	_timer_label = UITheme.label(str(int(mg.time_limit)), 52, UITheme.BROWN, true)
	_timer_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_timer_panel.add_child(_timer_label)
	_timer_panel.visible = mg.time_limit > 0
	(func() -> void: UITheme.fit(_timer_panel, Vector2(0.5, 0.0), minf(Game.ui_scale(), 1.3))).call_deferred()
	var xs := [20, 1470, 20, 1470]
	var ys := [16, 16, 946, 946]
	var k := 0
	for i in mg.participants:
		var p: PlayerState = Game.players[int(i)]
		var pc := PanelContainer.new()
		var col: Color = p.color() if mg.kind == "ffa" or mg.kind == "duel" else mg.team_color(int(mg.teams[int(i)]))
		pc.add_theme_stylebox_override("panel", UITheme.panel(UITheme.CREAM, col.darkened(0.2), 24, 6, 4))
		pc.position = Vector2(xs[k], ys[k])
		pc.custom_minimum_size = Vector2(430, 118)
		_root.add_child(pc)
		var anc: Vector2 = [Vector2(0, 0), Vector2(1, 0), Vector2(0, 1), Vector2(1, 1)][k]
		(func() -> void: UITheme.fit(pc, anc, minf(Game.ui_scale(), 1.3))).call_deferred()
		var hb := HBoxContainer.new()
		hb.add_theme_constant_override("separation", 12)
		pc.add_child(hb)
		var por := TextureRect.new()
		por.texture = Data.portrait(p.character_id)
		por.custom_minimum_size = Vector2(72, 72)
		por.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		por.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		hb.add_child(por)
		var vb := VBoxContainer.new()
		vb.add_theme_constant_override("separation", -6)
		hb.add_child(vb)
		var tag := ""
		if mg.kind == "1v3":
			tag = "  (SOLO)" if mg.is_solo(int(i)) else "  (TRIO)"
		elif mg.kind == "2v2":
			tag = "  (" + (Loc.t("AZUL") if int(mg.teams[int(i)]) == 0 else Loc.t("VERMELHO")) + ")"
		vb.add_child(UITheme.label(p.display_name() + tag, 27, col.darkened(0.4), true))
		var sl := UITheme.label("0", 46, UITheme.BROWN, true)
		vb.add_child(sl)
		_score_labels[int(i)] = sl
		k += 1
	refresh_scores()


func refresh_scores() -> void:
	if mg == null:
		return
	for i in _score_labels:
		var l: Label = _score_labels[i]
		var t: String = mg.score_text(i)
		if mg.eliminated[i]:
			t = Loc.t("FORA!")
		if l.text != t:
			l.text = t
			l.pivot_offset = l.size / 2
			var tw := l.create_tween()
			tw.tween_property(l, "scale", Vector2(1.25, 1.25), 0.07)
			tw.tween_property(l, "scale", Vector2.ONE, 0.12)


func _process(_d: float) -> void:
	if mg and (mg.phase == MinigameBase.Phase.PLAY or mg.phase == MinigameBase.Phase.PRACTICE):
		refresh_scores()


func update_timer(t: float, total: float) -> void:
	if _timer_label == null:
		return
	var s := int(ceil(t))
	var txt := str(s)
	if _timer_label.text != txt:
		_timer_label.text = txt
		if s <= 5 and s > 0:
			Audio.sfx("tick", 1.3, -4.0)
			_timer_label.add_theme_color_override("font_color", Color("#FF4A5A"))
			_timer_panel.pivot_offset = _timer_panel.size / 2
			var tw := _timer_panel.create_tween()
			tw.tween_property(_timer_panel, "scale", Vector2(1.2, 1.2), 0.08)
			tw.tween_property(_timer_panel, "scale", Vector2.ONE, 0.15)


func big_text(t: String, col: Color, hold: float) -> void:
	_big.text = t
	_big.add_theme_color_override("font_color", col)
	_big.visible = true
	_big.pivot_offset = _big.size / 2
	_big.scale = Vector2(2.2, 2.2)
	_big.modulate.a = 0.0
	var tw := create_tween()
	tw.set_parallel(true)
	tw.tween_property(_big, "scale", Vector2.ONE, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(_big, "modulate:a", 1.0, 0.12)
	tw.chain().tween_interval(hold * 0.6)
	tw.chain().tween_property(_big, "modulate:a", 0.0, hold * 0.4)
	await tw.finished
	_big.visible = false


func show_practice(v: bool) -> void:
	_practice_label.visible = v
	if _timer_panel:
		_timer_panel.visible = not v and mg.time_limit > 0


## Cartao de introducao. Retorna "play" ou "practice".
func show_intro(allow_practice: bool) -> String:
	if _timer_panel:
		_timer_panel.visible = false
	TouchControls.push_modal()
	var info: Dictionary = Data.minigame_info(mg.minigame_id)
	var dim := ColorRect.new()
	dim.color = Color(0.1, 0.05, 0.15, 0.45)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	_layer.add_child(dim)
	var pc := PanelContainer.new()
	pc.add_theme_stylebox_override("panel", UITheme.panel(UITheme.CREAM, UITheme.PURPLE, 34, 8, 12))
	pc.custom_minimum_size = Vector2(1100, 0)
	_layer.add_child(pc)
	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 14)
	pc.add_child(vb)
	var kind_names := {"ffa": Loc.t("4 LIVRES"), "2v2": Loc.t("2 CONTRA 2"), "1v3": Loc.t("1 CONTRA 3"), "duel": Loc.t("DUELO")}
	var tag := UITheme.label(kind_names.get(mg.kind, ""), 28, UITheme.PINK, true)
	tag.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vb.add_child(tag)
	var title := UITheme.label(str(info.get("name", mg.minigame_id)), 72, UITheme.PURPLE, true)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vb.add_child(title)
	var desc := UITheme.label(str(info.get("desc", "")), 30)
	desc.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	desc.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	desc.custom_minimum_size = Vector2(1040, 0)
	vb.add_child(desc)
	var ctrl := PanelContainer.new()
	ctrl.add_theme_stylebox_override("panel", UITheme.panel(Color("#EDE4FF"), UITheme.PURPLE, 20, 3, 0))
	vb.add_child(ctrl)
	var cl := UITheme.label(Loc.t("Controles: ") + str(info.get("controls", "")), 26, UITheme.PURPLE)
	cl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	cl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	ctrl.add_child(cl)
	var hb := HBoxContainer.new()
	hb.alignment = BoxContainer.ALIGNMENT_CENTER
	hb.add_theme_constant_override("separation", 30)
	vb.add_child(hb)
	var b_play := Button.new()
	b_play.text = Loc.t("Jogar!") if Game.is_touch_device() else Loc.t("A: Jogar!")
	b_play.custom_minimum_size = Vector2(320, 72)
	hb.add_child(b_play)
	var b_pr := Button.new()
	b_pr.text = Loc.t("Treinar") if Game.is_touch_device() else Loc.t("X: Treinar")
	b_pr.custom_minimum_size = Vector2(320, 72)
	b_pr.visible = allow_practice
	hb.add_child(b_pr)
	b_play.pressed.connect(func() -> void: _picked.emit("play"))
	b_pr.pressed.connect(func() -> void: _picked.emit("practice"))
	await get_tree().process_frame
	pc.position = Vector2(960 - pc.size.x / 2, 540 - pc.size.y / 2)
	UITheme.fit(pc, Vector2(0.5, 0.5))
	UITheme.pop_in(pc)
	var result := ""
	_pick = ""
	# (lambdas do GDScript capturam variaveis locais por copia: grava num membro)
	var cb := func(v: String) -> void: _pick = v
	_picked.connect(cb)
	var t := 0.0
	var all_ai := true
	for i in mg.participants:
		if not Game.players[int(i)].is_ai:
			all_ai = false
	while result == "":
		if _pick != "":
			result = _pick
			break
		await get_tree().process_frame
		t += get_process_delta_time()
		if t < 0.4:
			continue
		if InputRouter.any_just("a", Game.humans()) or Input.is_action_just_pressed("ui_accept"):
			result = "play"
		elif allow_practice and InputRouter.any_just("x", Game.humans()):
			result = "practice"
		elif all_ai and t > 2.5:
			result = "play"
	_picked.disconnect(cb)
	TouchControls.pop_modal()
	Audio.ui("ui_confirm")
	dim.queue_free()
	pc.queue_free()
	return result


func show_results(placements: Array) -> void:
	if _timer_panel:
		_timer_panel.visible = false
	TouchControls.push_modal()
	var dim := ColorRect.new()
	dim.color = Color(0.1, 0.05, 0.15, 0.35)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	_layer.add_child(dim)
	var pc := PanelContainer.new()
	pc.add_theme_stylebox_override("panel", UITheme.panel(UITheme.CREAM, UITheme.PINK, 34, 8, 12))
	pc.custom_minimum_size = Vector2(900, 0)
	_layer.add_child(pc)
	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 10)
	pc.add_child(vb)
	var t := UITheme.label(Loc.t("Resultado"), 60, UITheme.PINK, true)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vb.add_child(t)
	var ids: Array = mg.participants.duplicate()
	ids.sort_custom(func(a: int, b: int) -> bool: return int(placements[a]) < int(placements[b]))
	var any_tie := false
	var rewards := Economy.minigame_rewards(mg.kind, placements, mg.teams)
	var rows: Array[Control] = []
	for i in ids:
		var p: PlayerState = Game.players[int(i)]
		var row := PanelContainer.new()
		var first := int(placements[int(i)]) == 1
		row.add_theme_stylebox_override("panel", UITheme.panel(Color("#FFF2B3") if first else Color.WHITE, p.color().darkened(0.3), 20, 4, 2))
		var hb := HBoxContainer.new()
		hb.add_theme_constant_override("separation", 16)
		row.add_child(hb)
		var place_txt := Loc.ordinal(int(placements[int(i)]))
		if mg.kind != "ffa":
			place_txt = Loc.t("VENCEU") if first else Loc.t("PERDEU")
		hb.add_child(UITheme.label(place_txt, 40, UITheme.PINK if first else UITheme.BROWN, true))
		var por := TextureRect.new()
		por.texture = Data.portrait(p.character_id)
		por.custom_minimum_size = Vector2(64, 64)
		por.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		por.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		hb.add_child(por)
		var nm := UITheme.label(p.display_name(), 34, UITheme.BROWN, true)
		nm.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		hb.add_child(nm)
		hb.add_child(UITheme.label(mg.score_text(int(i)), 30))
		if mg.context == "board" and rewards[int(i)] > 0:
			hb.add_child(UITheme.label(Loc.t("+%d moedas") % rewards[int(i)], 32, Color("#C98A00"), true))
		vb.add_child(row)
		rows.append(row)
	var places_only: Array = []
	for i in ids:
		places_only.append(int(placements[int(i)]))
	for k in range(1, places_only.size()):
		if places_only[k] == places_only[k - 1] and mg.kind == "ffa":
			any_tie = true
	if any_tie:
		var tl := UITheme.label(Loc.t("Empate! Jogadores empatados dividem a colocação."), 27, UITheme.PURPLE)
		tl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		vb.add_child(tl)
	var hint := UITheme.label(Loc.t("Toque para continuar") if Game.is_touch_device() else Loc.t("A: continuar"), 26, Color("#9A8A7A"))
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vb.add_child(hint)
	await get_tree().process_frame
	pc.position = Vector2(960 - pc.size.x / 2, 520 - pc.size.y / 2)
	UITheme.fit(pc, Vector2(0.5, 0.5))
	UITheme.pop_in(pc)
	for k in rows.size():
		UITheme.pop_in(rows[k], 0.15 + k * 0.12)
	Audio.sfx("results")
	var t2 := 0.0
	while true:
		await get_tree().process_frame
		t2 += get_process_delta_time()
		if t2 > 0.8 and (InputRouter.any_just("a", Game.humans()) or Input.is_action_just_pressed("ui_accept") or TouchControls.tapped()):
			break
		if t2 > 6.0:
			break
	TouchControls.pop_modal()
	Audio.ui("ui_confirm")
	dim.queue_free()
	pc.queue_free()


func pause_menu() -> String:
	TouchControls.push_modal()
	var dim := ColorRect.new()
	dim.color = Color(0.1, 0.05, 0.15, 0.55)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	_layer.add_child(dim)
	var pc := PanelContainer.new()
	_layer.add_child(pc)
	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 12)
	pc.add_child(vb)
	var t := UITheme.label(Loc.t("Pausa"), 56, UITheme.PURPLE, true)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vb.add_child(t)
	var info: Dictionary = Data.minigame_info(mg.minigame_id)
	var rl := UITheme.label(str(info.get("controls", "")), 22)
	rl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	rl.custom_minimum_size = Vector2(520, 0)
	vb.add_child(rl)
	var opts := [[Loc.t("Continuar"), "resume"], [Loc.t("Reiniciar minigame"), "restart"], [Loc.t("Desistir (perde a disputa)"), "quit"]]
	var btns: Array[Button] = []
	for o in opts:
		var b := Button.new()
		b.text = o[0]
		b.custom_minimum_size = Vector2(520, 64)
		var v: String = o[1]
		b.pressed.connect(func() -> void: _picked.emit(v))
		vb.add_child(b)
		btns.append(b)
	await get_tree().process_frame
	pc.position = Vector2(960 - pc.size.x / 2, 540 - pc.size.y / 2)
	UITheme.fit(pc, Vector2(0.5, 0.5))
	btns[0].grab_focus()
	var result := ""
	_pick = ""
	# (lambdas do GDScript capturam variaveis locais por copia: grava num membro)
	var cb := func(v: String) -> void: _pick = v
	_picked.connect(cb)
	var sel := 0
	while result == "":
		if _pick != "":
			result = _pick
			break
		await get_tree().process_frame
		if InputRouter.any_just("down", Game.humans()):
			sel = (sel + 1) % btns.size()
			btns[sel].grab_focus()
			Audio.ui("ui_move")
		elif InputRouter.any_just("up", Game.humans()):
			sel = (sel - 1 + btns.size()) % btns.size()
			btns[sel].grab_focus()
			Audio.ui("ui_move")
		elif InputRouter.any_just("a", Game.humans()):
			result = opts[sel][1]
		elif InputRouter.any_just("start", Game.humans()) or InputRouter.any_just("b", Game.humans()):
			result = "resume"
	_picked.disconnect(cb)
	dim.queue_free()
	pc.queue_free()
	TouchControls.pop_modal()
	return result
