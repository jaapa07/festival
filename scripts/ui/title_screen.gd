extends Node3D
## Tela titulo: diorama 3D girando, logotipo pulsante e "Pressione qualquer botao".

var _ui: Control
var _press: Label
var _logo: Control
var _t := 0.0
var _leaving := false


func _ready() -> void:
	var bd := HubBackdrop.new()
	bd.framing = "title"
	bd.characters = ["pipa", "salvia", "bento", "tubo"] as Array[String]
	add_child(bd)
	_ui = MenuKit.root_control(self)
	_logo = MenuKit.logo(_ui, Vector2(560, 80), 150)
	_logo.custom_minimum_size = Vector2(800, 0)
	_press = UITheme.label(Loc.t("Pressione qualquer botão"), 40, Color.WHITE, true, 14)
	_press.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_press.position = Vector2(0, 920)
	_press.size = Vector2(1920, 60)
	_ui.add_child(_press)
	var ver := UITheme.label(Loc.t("v%s · Estúdio Cata-Vento") % ProjectSettings.get_setting("application/config/version"), 20, Color.WHITE, false, 6)
	ver.position = Vector2(24, 1040)
	_ui.add_child(ver)
	Audio.play_music("title")


var _touched := false


func _input(event: InputEvent) -> void:
	if (event is InputEventScreenTouch and event.pressed) or (event is InputEventMouseButton and event.pressed):
		_touched = true


func _process(delta: float) -> void:
	_t += delta
	_press.modulate.a = 0.55 + sin(_t * 3.0) * 0.45
	_logo.pivot_offset = _logo.size / 2
	_logo.rotation = sin(_t * 1.2) * 0.025
	_logo.scale = Vector2.ONE * (1.0 + sin(_t * 2.4) * 0.02)
	if _leaving or _t < 0.6:
		return
	if Input.is_action_just_pressed("ui_accept") or InputRouter.any_just("a") or InputRouter.any_just("start") or Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) or _touched:
		_leaving = true
		Audio.sfx("fanfare_short")
		Game.goto("res://scenes/menus/main_menu.tscn")
