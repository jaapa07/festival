extends CanvasLayer
## Autoload "TouchControls": analogico virtual + botoes A/B/X/Pausa para celular e tablet.
## Aparece so em telas de toque (ou se forcado nas opcoes), durante o tabuleiro e os minigames.
## Controla o Jogador 1 (acoes p0_*). Nos menus o toque funciona direto como clique.

const STICK_RADIUS := 165.0
const BTN := {"a": {"pos": Vector2(-180, -200), "r": 108.0, "label": "A", "color": Color("#2DBE6C")},
	"b": {"pos": Vector2(-380, -125), "r": 84.0, "label": "B", "color": Color("#FF4A5A")},
	"x": {"pos": Vector2(-150, -420), "r": 74.0, "label": "X", "color": Color("#2F7BFF")},
	"start": {"pos": Vector2(-100, 230), "r": 58.0, "label": "II", "color": Color("#7A3BFF")}}

var enabled := false
var _root: Control
var _stick_center := Vector2.ZERO
var _stick_touch := -1
var _stick_vec := Vector2.ZERO
var _btn_touch: Dictionary = {}     # index -> nome do botao
var _pressed: Dictionary = {}
var _rotate: Control
var _rot_t := 0.0


func _ready() -> void:
	layer = 90
	process_mode = Node.PROCESS_MODE_ALWAYS
	_root = Control.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.draw.connect(_draw_ui)
	add_child(_root)
	_rotate = Control.new()
	_rotate.set_anchors_preset(Control.PRESET_FULL_RECT)
	_rotate.mouse_filter = Control.MOUSE_FILTER_STOP
	_rotate.draw.connect(_draw_rotate)
	_rotate.visible = false
	add_child(_rotate)
	enabled = DisplayServer.is_touchscreen_available() or OS.has_feature("mobile") or OS.has_feature("web_android") or OS.has_feature("web_ios")


## Menus/dialogos abertos: os controles virtuais saem do caminho para o toque ir direto ao botao.
var _modal := 0
var _tap_pos := Vector2(-1, -1)
var _tap_frame := -10


func push_modal() -> void:
	_modal += 1


func pop_modal() -> void:
	_modal = maxi(0, _modal - 1)


## Houve um toque/clique na tela neste quadro (ou no anterior)? Consome o toque.
func tapped() -> bool:
	if Engine.get_process_frames() - _tap_frame <= 1:
		_tap_frame = -10
		return true
	return false


## Posicao (em coordenadas da tela base 1920x1080) do ultimo toque/clique.
func tap_pos() -> Vector2:
	return _tap_pos


func _record_tap(pos: Vector2) -> void:
	_tap_pos = pos
	_tap_frame = Engine.get_process_frames()


func _active() -> bool:
	if _modal > 0:
		return false
	if not (enabled or bool(Game.settings.get("touch_controls", false))):
		return false
	var mgs := get_tree().get_nodes_in_group("minigame")
	if not mgs.is_empty():
		# minigame: so durante a disputa/treino
		var mg: MinigameBase = mgs[0]
		return mg.phase == MinigameBase.Phase.PLAY or mg.phase == MinigameBase.Phase.PRACTICE
	var cs := get_tree().current_scene
	if cs is BoardSession:
		# tabuleiro: so na vez de um jogador humano, quando ele precisa agir
		var bs := cs as BoardSession
		if bs.turn_player < 0 or bs.turn_player >= Game.players.size() or Game.players[bs.turn_player].is_ai:
			return false
		return bs.state in ["ITEM_PHASE", "ROLL", "MOVE"]
	return false


func _portrait() -> bool:
	var ws := DisplayServer.window_get_size()
	return ws.y > ws.x * 1.05 and (enabled or OS.has_feature("web"))


var _last_scene: Node


func _process(d: float) -> void:
	# troca de cena: nenhum menu antigo continua "aberto"
	var cs := get_tree().current_scene
	if cs != _last_scene:
		_last_scene = cs
		_modal = 0
	var p := _portrait()
	_rotate.visible = p
	if p:
		_rot_t += d
		_rotate.queue_redraw()
	var a := _active() and not p
	_root.visible = a
	if not a and (_stick_vec != Vector2.ZERO or not _pressed.is_empty()):
		_release_all()
	_root.queue_redraw()


func _screen() -> Vector2:
	return _root.get_viewport_rect().size


func _btn_pos(name: String) -> Vector2:
	var s := _screen()
	var p: Vector2 = BTN[name]["pos"]
	return Vector2(s.x + p.x, (s.y + p.y) if p.y < 0 else p.y)


var _last_touch_ms := -100000


func _input(event: InputEvent) -> void:
	var s := _screen()
	if event is InputEventScreenTouch or event is InputEventScreenDrag:
		_last_touch_ms = Time.get_ticks_msec()
	# alguns navegadores (iOS/Safari) podem entregar o toque so como clique de mouse:
	# nesse caso converte o clique num toque para os botoes virtuais
	elif _root.visible and event is InputEventMouseButton and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT and Time.get_ticks_msec() - _last_touch_ms > 600:
		var mb := event as InputEventMouseButton
		if mb.pressed and _on_virtual_control(mb.position):
			for name in BTN:
				if mb.position.distance_to(_btn_pos(name)) <= float(BTN[name]["r"]) * 1.5:
					_btn_touch[99] = name
					_press(name, true)
					get_viewport().set_input_as_handled()
					return
		elif not mb.pressed and _btn_touch.has(99):
			_press(_btn_touch[99], false)
			_btn_touch.erase(99)
			get_viewport().set_input_as_handled()
			return
	# registra toques/cliques "livres" (fora dos controles virtuais) para selecoes por toque
	if event is InputEventMouseButton and event.pressed and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
		if not _root.visible or not _on_virtual_control((event as InputEventMouseButton).position):
			_record_tap((event as InputEventMouseButton).position)
	elif event is InputEventScreenTouch and event.pressed:
		var tp := (event as InputEventScreenTouch).position
		if not _root.visible or not _on_virtual_control(tp):
			_record_tap(tp)
	if not _root.visible:
		return
	if event is InputEventScreenTouch:
		var t := event as InputEventScreenTouch
		var pos := t.position * (s / Vector2(get_viewport().get_visible_rect().size))
		if t.pressed:
			for name in BTN:
				if pos.distance_to(_btn_pos(name)) <= float(BTN[name]["r"]) * 1.5:
					_btn_touch[t.index] = name
					_press(name, true)
					get_viewport().set_input_as_handled()
					return
			if pos.x < s.x * 0.45 and pos.y > s.y * 0.35 and _stick_touch == -1:
				_stick_touch = t.index
				_stick_center = pos
				_set_stick(Vector2.ZERO)
				get_viewport().set_input_as_handled()
		else:
			if _btn_touch.has(t.index):
				_press(_btn_touch[t.index], false)
				_btn_touch.erase(t.index)
			if t.index == _stick_touch:
				_stick_touch = -1
				_set_stick(Vector2.ZERO)
	elif event is InputEventScreenDrag:
		var d := event as InputEventScreenDrag
		if d.index == _stick_touch:
			var pos := d.position * (s / Vector2(get_viewport().get_visible_rect().size))
			_set_stick(((pos - _stick_center) / STICK_RADIUS).limit_length(1.0))
			get_viewport().set_input_as_handled()


func _on_virtual_control(pos: Vector2) -> bool:
	var s := _screen()
	for name in BTN:
		if pos.distance_to(_btn_pos(name)) <= float(BTN[name]["r"]) * 1.5:
			return true
	return pos.x < s.x * 0.45 and pos.y > s.y * 0.35


func _press(name: String, on: bool) -> void:
	var act := InputRouter.act(0, name)
	if on:
		Input.action_press(act)
		_pressed[name] = true
		if name == "a":
			Input.action_press("ui_accept")
	else:
		Input.action_release(act)
		_pressed.erase(name)
		if name == "a":
			Input.action_release("ui_accept")


func _set_stick(v: Vector2) -> void:
	_stick_vec = v
	var map := {"left": maxf(0.0, -v.x), "right": maxf(0.0, v.x), "up": maxf(0.0, -v.y), "down": maxf(0.0, v.y)}
	for k in map:
		var act := InputRouter.act(0, k)
		if map[k] > 0.2:
			Input.action_press(act, map[k])
		else:
			Input.action_release(act)


func _release_all() -> void:
	_set_stick(Vector2.ZERO)
	for name in _pressed.keys():
		_press(name, false)
	_btn_touch.clear()
	_stick_touch = -1


## Tela "gire o celular": aparece com o aparelho na vertical (o jogo e em paisagem).
func _draw_rotate() -> void:
	var s := _screen()
	_rotate.draw_rect(Rect2(Vector2.ZERO, s), Color("#2A1B4A"))
	UITheme.fonts()
	var c := s * 0.5 + Vector2(0, -90)
	var ang := clampf(fmod(_rot_t, 2.4) / 1.2, 0.0, 1.0) * -PI / 2
	var xf := Transform2D(ang, c)
	_rotate.draw_set_transform_matrix(xf)
	var body := Rect2(Vector2(-110, -190), Vector2(220, 380))
	_rotate.draw_rect(body, Color("#FFF6E5"))
	_rotate.draw_rect(body, Color("#FFC83D"), false, 12.0)
	_rotate.draw_rect(Rect2(Vector2(-90, -160), Vector2(180, 300)), Color("#5FB8FF"))
	_rotate.draw_circle(Vector2(0, 165), 12, Color("#FFC83D"))
	_rotate.draw_set_transform_matrix(Transform2D())
	var msg := Loc.t("Gire o celular para jogar")
	var fs := 96
	var sz := UITheme.title_font.get_string_size(msg, HORIZONTAL_ALIGNMENT_CENTER, -1, fs)
	_rotate.draw_string(UITheme.title_font, Vector2(s.x / 2 - sz.x / 2, s.y * 0.5 + 250), msg, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color("#FFE94A"))
	var sub := Loc.t("O Festival dos Mundos é jogado com a tela deitada")
	var fs2 := 48
	var sz2 := UITheme.body_font.get_string_size(sub, HORIZONTAL_ALIGNMENT_CENTER, -1, fs2)
	_rotate.draw_string(UITheme.body_font, Vector2(s.x / 2 - sz2.x / 2, s.y * 0.5 + 340), sub, HORIZONTAL_ALIGNMENT_LEFT, -1, fs2, Color.WHITE)


func _draw_ui() -> void:
	var s := _screen()
	var c := _stick_center if _stick_touch != -1 else Vector2(230, s.y - 230)
	_root.draw_circle(c, STICK_RADIUS, Color(1, 1, 1, 0.18))
	_root.draw_arc(c, STICK_RADIUS, 0, TAU, 48, Color(1, 1, 1, 0.55), 6.0, true)
	_root.draw_circle(c + _stick_vec * STICK_RADIUS * 0.75, 58, Color(1, 0.96, 0.9, 0.75))
	_root.draw_arc(c + _stick_vec * STICK_RADIUS * 0.75, 58, 0, TAU, 32, Color("#5A3A22"), 5.0, true)
	var font := UITheme.build().default_font
	UITheme.fonts()
	for name in BTN:
		var p := _btn_pos(name)
		var r: float = BTN[name]["r"]
		var col: Color = BTN[name]["color"]
		var down := _pressed.has(name)
		_root.draw_circle(p, r, Color(col, 0.85 if down else 0.6))
		_root.draw_arc(p, r, 0, TAU, 40, Color("#5A3A22"), 5.0, true)
		var lbl: String = BTN[name]["label"]
		var fs := int(r * 0.9)
		var sz := UITheme.title_font.get_string_size(lbl, HORIZONTAL_ALIGNMENT_CENTER, -1, fs)
		_root.draw_string(UITheme.title_font, p - Vector2(sz.x / 2, -fs * 0.35), lbl, HORIZONTAL_ALIGNMENT_CENTER, -1, fs, Color.WHITE)
