extends Control
## Abertura: logotipo animado do estudio ficticio "Estudio Cata-Vento" e aviso de controles.

var _t := 0.0
var _done := false
var _wheel_angle := 0.0

const OPENING := "res://scenes/cutscenes/opening.tscn"
const LANGUAGE := "res://scenes/menus/language.tscn"


func _ready() -> void:
	# primeira execucao (nenhum idioma escolhido ainda): tela "Escolha o idioma / Choose your language"
	if not bool(Game.settings.get("language_chosen", false)) and not Game.headless_sim and ResourceLoader.exists(LANGUAGE):
		_done = true
		visible = false
		get_tree().change_scene_to_file.call_deferred(LANGUAGE)
		return
	theme = UITheme.build()
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var bg := ColorRect.new()
	bg.color = Color("#FFF6E5")
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(bg)
	var l := UITheme.label(Loc.t("Estúdio Cata-Vento"), 64, UITheme.BROWN, true)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.position = Vector2(0, 700)
	l.size = Vector2(1920, 90)
	l.modulate.a = 0.0
	add_child(l)
	var sub := UITheme.label(Loc.t("apresenta"), 30, Color("#9A8A7A"))
	sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	sub.position = Vector2(0, 790)
	sub.size = Vector2(1920, 40)
	sub.modulate.a = 0.0
	add_child(sub)
	var tw := create_tween()
	tw.tween_interval(0.4)
	tw.tween_property(l, "modulate:a", 1.0, 0.5)
	tw.tween_property(sub, "modulate:a", 1.0, 0.4)
	Audio.sfx("magic", 1.0, -4.0)


func _draw() -> void:
	# cata-vento de 4 pas coloridas
	var c := Vector2(960, 450)
	var cols := [Color("#FF4A5A"), Color("#FFC83D"), Color("#2DBE6C"), Color("#2F7BFF")]
	draw_line(c, c + Vector2(0, 230), Color("#8A5A35"), 14.0)
	for k in 4:
		var a := _wheel_angle + k * PI / 2
		var p1 := c + Vector2(cos(a), sin(a)) * 150
		var p2 := c + Vector2(cos(a + 0.9), sin(a + 0.9)) * 95
		draw_colored_polygon(PackedVector2Array([c, p1, p2]), cols[k])
		draw_polyline(PackedVector2Array([c, p1, p2, c]), UITheme.BROWN, 5.0, true)
	draw_circle(c, 18, Color("#FFF6E5"))
	draw_arc(c, 18, 0, TAU, 24, UITheme.BROWN, 4.0)


func _process(delta: float) -> void:
	_t += delta
	_wheel_angle += delta * (6.0 if _t < 1.2 else 2.0)
	queue_redraw()
	if _done:
		return
	if _t > 3.0 or (_t > 0.5 and (Input.is_action_just_pressed("ui_accept") or InputRouter.any_just("a") or InputRouter.any_just("start"))):
		_done = true
		# primeira vez: abertura cinematografica; depois de vista, direto ao titulo
		if bool(Game.settings.get("seen_opening", false)) or not ResourceLoader.exists(OPENING):
			Game.goto("res://scenes/menus/title.tscn")
		else:
			Game.goto(OPENING)
