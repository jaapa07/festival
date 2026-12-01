class_name MenuKit
extends RefCounted
## Atalhos para montar telas de menu navegaveis por teclado, controle e mouse.


static func root_control(parent: Node) -> Control:
	var cl := CanvasLayer.new()
	cl.layer = 5
	parent.add_child(cl)
	var c := Control.new()
	c.set_anchors_preset(Control.PRESET_FULL_RECT)
	c.theme = UITheme.build()
	cl.add_child(c)
	return c


static func panel(parent: Control, pos: Vector2, min_size: Vector2 = Vector2.ZERO, border: Color = UITheme.BROWN) -> VBoxContainer:
	var pc := PanelContainer.new()
	pc.add_theme_stylebox_override("panel", UITheme.panel(UITheme.CREAM, border, 30, 6, 10))
	pc.position = pos
	pc.custom_minimum_size = min_size
	parent.add_child(pc)
	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 12)
	pc.add_child(vb)
	_animate_in.call_deferred(pc, vb)
	return vb


## Painel entra deslizando e os botoes aparecem em sequencia.
static func _animate_in(pc: Control, vb: Control) -> void:
	if not is_instance_valid(pc):
		return
	UITheme.fit(pc, Vector2.ZERO)
	if Game.reduce_motion():
		return
	var final_pos := pc.position
	pc.position = final_pos + Vector2(-120, 0)
	pc.modulate.a = 0.0
	var tw := pc.create_tween()
	tw.set_parallel(true)
	tw.tween_property(pc, "position", final_pos, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(pc, "modulate:a", 1.0, 0.2)
	var k := 0
	for c in vb.get_children():
		if c is Control:
			var cc := c as Control
			cc.modulate.a = 0.0
			var t2 := cc.create_tween()
			t2.tween_interval(0.08 + k * 0.04)
			t2.tween_property(cc, "modulate:a", 1.0, 0.15)
			k += 1


static func button(parent: Node, text: String, cb: Callable, width: float = 480.0, height: float = 66.0) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(width, height)
	b.focus_mode = Control.FOCUS_ALL
	b.pressed.connect(func() -> void:
		Audio.ui("ui_confirm")
		cb.call())
	b.focus_entered.connect(func() -> void:
		Audio.ui("ui_move")
		b.pivot_offset = b.size / 2
		var tw := b.create_tween()
		tw.tween_property(b, "scale", Vector2(1.04, 1.04), 0.08)
		tw.tween_property(b, "scale", Vector2.ONE, 0.08))
	b.mouse_entered.connect(func() -> void: b.grab_focus())
	parent.add_child(b)
	return b


static func title(parent: Node, text: String, size: int = 56, color: Color = UITheme.PURPLE) -> Label:
	var l := UITheme.label(text, size, color, true)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	parent.add_child(l)
	return l


static func logo(parent: Control, pos: Vector2, size: int = 120) -> Control:
	var box := VBoxContainer.new()
	box.position = pos
	box.add_theme_constant_override("separation", -40)
	parent.add_child(box)
	var l1 := UITheme.label("FESTIVAL", size, Color("#FFE94A"), true, 28)
	l1.add_theme_color_override("font_outline_color", Color("#7A3BFF"))
	l1.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(l1)
	var l2 := UITheme.label(Loc.t("dos Mundos"), int(size * 0.72), Color.WHITE, true, 24)
	l2.add_theme_color_override("font_outline_color", Color("#E2338C"))
	l2.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(l2)
	return box


## Liga "B"/Esc de qualquer jogador a uma acao de voltar.
static func back_pressed() -> bool:
	return Input.is_action_just_pressed("ui_cancel") or InputRouter.any_just("b")
