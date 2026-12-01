extends Node
## Autoload "InputRouter": separa a entrada de ate 4 jogadores.
## Cada jogador i tem acoes "p{i}_left/right/up/down/a/b/x/start".
## Teclado: J1 WASD+Espaco/Shift+E, J2 setas+Enter/Ctrl dir.+Shift dir., J3 IJKL+U/O+P, J4 Numpad 8456+0/.+Enter.
## Controles: o controle N pertence ao jogador N.

signal device_connection_changed(device: int, connected: bool)

const ACTIONS := ["left", "right", "up", "down", "a", "b", "x", "start"]
const KEYS := [
	{"left": KEY_A, "right": KEY_D, "up": KEY_W, "down": KEY_S, "a": KEY_SPACE, "b": KEY_SHIFT, "x": KEY_E, "start": KEY_ESCAPE},
	{"left": KEY_LEFT, "right": KEY_RIGHT, "up": KEY_UP, "down": KEY_DOWN, "a": KEY_ENTER, "b": KEY_CTRL, "x": KEY_BACKSPACE, "start": KEY_P},
	{"left": KEY_J, "right": KEY_L, "up": KEY_I, "down": KEY_K, "a": KEY_U, "b": KEY_O, "x": KEY_Y, "start": KEY_BRACKETLEFT},
	{"left": KEY_KP_4, "right": KEY_KP_6, "up": KEY_KP_8, "down": KEY_KP_5, "a": KEY_KP_0, "b": KEY_KP_PERIOD, "x": KEY_KP_ADD, "start": KEY_KP_ENTER},
]
const PADS := {"a": JOY_BUTTON_A, "b": JOY_BUTTON_B, "x": JOY_BUTTON_X, "start": JOY_BUTTON_START,
	"left": JOY_BUTTON_DPAD_LEFT, "right": JOY_BUTTON_DPAD_RIGHT, "up": JOY_BUTTON_DPAD_UP, "down": JOY_BUTTON_DPAD_DOWN}

var custom_keys: Array = [{}, {}, {}, {}]


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	rebuild()
	Input.joy_connection_changed.connect(func(d: int, c: bool) -> void: device_connection_changed.emit(d, c))


func act(p: int, a: String) -> StringName:
	return StringName("p%d_%s" % [p, a])


func rebuild() -> void:
	for p in 4:
		for a in ACTIONS:
			var name := act(p, a)
			if InputMap.has_action(name):
				InputMap.erase_action(name)
			InputMap.add_action(name, 0.25)
			var key: int = int(custom_keys[p].get(a, KEYS[p][a]))
			var ev := InputEventKey.new()
			ev.physical_keycode = key
			InputMap.action_add_event(name, ev)
			var jb := InputEventJoypadButton.new()
			jb.device = p
			jb.button_index = PADS[a]
			InputMap.action_add_event(name, jb)
			if a in ["left", "right", "up", "down"]:
				var jm := InputEventJoypadMotion.new()
				jm.device = p
				jm.axis = JOY_AXIS_LEFT_X if a in ["left", "right"] else JOY_AXIS_LEFT_Y
				jm.axis_value = -1.0 if a in ["left", "up"] else 1.0
				InputMap.action_add_event(name, jm)


func set_key(p: int, a: String, keycode: int) -> void:
	custom_keys[p][a] = keycode
	rebuild()


func key_label(p: int, a: String) -> String:
	var key: int = int(custom_keys[p].get(a, KEYS[p][a]))
	return OS.get_keycode_string(key)


func axis(p: int) -> Vector2:
	if p < 0 or p > 3:
		return Vector2.ZERO
	return Input.get_vector(act(p, "left"), act(p, "right"), act(p, "up"), act(p, "down"))


func pressed(p: int, a: String) -> bool:
	return p >= 0 and p < 4 and Input.is_action_pressed(act(p, a))


func just(p: int, a: String) -> bool:
	return p >= 0 and p < 4 and Input.is_action_just_pressed(act(p, a))


## Qualquer jogador humano apertou a acao (para menus compartilhados).
func any_just(a: String, humans: Array = [0, 1, 2, 3]) -> bool:
	for p in humans:
		if just(int(p), a):
			return true
	return false


func connected_pads() -> Array[int]:
	return Input.get_connected_joypads()
