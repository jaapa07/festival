class_name UITheme
extends RefCounted
## Tema visual "adesivo": molduras creme arredondadas com contorno marrom e sombra.

const CREAM := Color("#FFF6E5")
const BROWN := Color("#5A3A22")
const ACCENT := Color("#FF8A2B")
const PINK := Color("#E2338C")
const BLUE := Color("#2F7BFF")
const GREEN := Color("#2DBE6C")
const PURPLE := Color("#7A3BFF")
const GOLD := Color("#FFC83D")

static var _theme: Theme
static var title_font: FontFile
static var body_font: FontFile


static func fonts() -> void:
	if title_font == null:
		title_font = load("res://assets/ui/fonts/baloo-2-latin-800-normal.woff2")
		body_font = load("res://assets/ui/fonts/nunito-latin-800-normal.woff2")


static func panel(bg: Color = CREAM, border: Color = BROWN, radius: int = 22, bw: int = 5, shadow: int = 6) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.border_color = border
	s.set_border_width_all(bw)
	s.set_corner_radius_all(radius)
	s.shadow_color = Color(0.2, 0.1, 0.15, 0.35)
	s.shadow_size = shadow
	s.shadow_offset = Vector2(0, shadow * 0.6)
	s.set_content_margin_all(14)
	s.anti_aliasing = true
	return s


static func build() -> Theme:
	if _theme:
		return _theme
	fonts()
	var t := Theme.new()
	var hc: bool = Engine.get_main_loop() != null and (Engine.get_main_loop() as SceneTree).root.has_node("Game") and bool((Engine.get_main_loop() as SceneTree).root.get_node("Game").settings.get("high_contrast", false))
	t.default_font = body_font
	t.default_font_size = 26
	t.set_stylebox("panel", "PanelContainer", panel(Color.WHITE if hc else CREAM, Color.BLACK if hc else BROWN, 22, 7 if hc else 5))
	t.set_stylebox("panel", "Panel", panel(Color.WHITE if hc else CREAM, Color.BLACK if hc else BROWN, 22, 7 if hc else 5))
	var normal := panel(Color("#FFFFFF"), Color.BLACK if hc else BROWN, 18, 6 if hc else 4, 4)
	normal.set_content_margin_all(12)
	normal.content_margin_left = 22
	normal.content_margin_right = 22
	var hover := normal.duplicate() as StyleBoxFlat
	hover.bg_color = Color("#FFE7A8")
	hover.border_color = ACCENT
	var pressed := normal.duplicate() as StyleBoxFlat
	pressed.bg_color = Color("#FFC83D")
	pressed.shadow_size = 1
	var focus := normal.duplicate() as StyleBoxFlat
	focus.bg_color = Color("#FFE94A") if hc else Color("#FFE7A8")
	focus.border_color = Color.BLACK if hc else PINK
	focus.set_border_width_all(6)
	var disabled := normal.duplicate() as StyleBoxFlat
	disabled.bg_color = Color("#E2DCD2")
	disabled.border_color = Color("#9A8A7A")
	for cls in ["Button", "OptionButton", "CheckButton"]:
		t.set_stylebox("normal", cls, normal)
		t.set_stylebox("hover", cls, hover)
		t.set_stylebox("pressed", cls, pressed)
		t.set_stylebox("focus", cls, focus)
		t.set_stylebox("disabled", cls, disabled)
		t.set_color("font_color", cls, BROWN)
		t.set_color("font_hover_color", cls, BROWN)
		t.set_color("font_focus_color", cls, BROWN)
		t.set_color("font_pressed_color", cls, BROWN)
		t.set_color("font_disabled_color", cls, Color("#9A8A7A"))
		t.set_font("font", cls, title_font)
		t.set_font_size("font_size", cls, 30)
	t.set_color("font_color", "Label", Color.BLACK if hc else BROWN)
	t.set_font("font", "Label", body_font)
	t.set_color("font_outline_color", "Label", Color.WHITE)
	var sl := StyleBoxFlat.new()
	sl.bg_color = Color("#E8D9C0")
	sl.set_corner_radius_all(10)
	sl.content_margin_top = 6
	sl.content_margin_bottom = 6
	var sl_fill := sl.duplicate() as StyleBoxFlat
	sl_fill.bg_color = ACCENT
	t.set_stylebox("slider", "HSlider", sl)
	t.set_stylebox("grabber_area", "HSlider", sl_fill)
	t.set_stylebox("grabber_area_highlight", "HSlider", sl_fill)
	t.set_stylebox("background", "ProgressBar", sl)
	t.set_stylebox("fill", "ProgressBar", sl_fill)
	_theme = t
	return t


## Aumenta um controle pela escala de interface (Game.ui_scale) sem sair da tela.
## anchor: fracao do proprio tamanho que fica parada (0,0 = canto sup. esq.; 0.5,0.5 = centro).
## Chame depois que o controle ja tiver tamanho (ex.: apos um process_frame).
static func fit(c: Control, anchor: Vector2 = Vector2.ZERO, max_scale: float = -1.0, screen: Vector2 = Vector2(1920, 1080), margin: float = 16.0) -> void:
	if not is_instance_valid(c):
		return
	var want := max_scale if max_scale > 0.0 else _ui_scale()
	var sz := c.size
	if sz.x < 1.0 or sz.y < 1.0:
		return
	var piv := sz * anchor
	var origin := c.position + piv
	# espaco disponivel em cada direcao a partir do pivo
	var left := origin.x - margin
	var right := screen.x - margin - origin.x
	var top := origin.y - margin
	var bottom := screen.y - margin - origin.y
	var s := want
	if piv.x > 0.0: s = minf(s, left / piv.x)
	if sz.x - piv.x > 0.0: s = minf(s, right / (sz.x - piv.x))
	if piv.y > 0.0: s = minf(s, top / piv.y)
	if sz.y - piv.y > 0.0: s = minf(s, bottom / (sz.y - piv.y))
	s = maxf(s, 0.4)
	c.pivot_offset = piv
	c.scale = Vector2(s, s)


static func _ui_scale() -> float:
	var ml := Engine.get_main_loop() as SceneTree
	if ml and ml.root.has_node("Game"):
		return float(ml.root.get_node("Game").ui_scale())
	return 1.0


static func rebuild() -> Theme:
	_theme = null
	return build()


static func label(text: String, size: int = 28, color: Color = BROWN, title: bool = false, outline: int = 0) -> Label:
	fonts()
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.add_theme_font_override("font", title_font if title else body_font)
	if outline > 0:
		l.add_theme_constant_override("outline_size", outline)
		l.add_theme_color_override("font_outline_color", BROWN if color != BROWN else Color.WHITE)
	return l


static func pop_in(c: Control, delay: float = 0.0) -> void:
	var target := c.scale if c.scale.x > 0.01 else Vector2.ONE
	if c.pivot_offset == Vector2.ZERO:
		c.pivot_offset = c.size * 0.5
	c.scale = target * 0.4
	c.modulate.a = 0.0
	var tw := c.create_tween()
	tw.tween_interval(delay)
	tw.set_parallel(true)
	tw.tween_property(c, "scale", target, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(c, "modulate:a", 1.0, 0.2)
