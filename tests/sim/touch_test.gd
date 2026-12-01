## Teste de toque: simula InputEventScreenTouch nos botoes virtuais e confere as acoes do Jogador 1.
extends Node

func _ready() -> void:
	_run.call_deferred()

func _touch(pos: Vector2, pressed: bool, idx: int = 0) -> void:
	var e := InputEventScreenTouch.new()
	e.index = idx
	e.position = pos
	e.pressed = pressed
	Input.parse_input_event(e)

func _run() -> void:
	await get_tree().process_frame
	Game.settings["touch_controls"] = true
	Game.default_players(1)
	var mg: MinigameBase = load("res://scenes/minigames/m01/m01.tscn").instantiate()
	mg.configure("m01", "ffa", [0, 1, 2, 3], "arena")
	get_tree().root.add_child(mg)
	get_tree().current_scene = mg
	for i in 10:
		await get_tree().process_frame
	var tc := get_tree().root.get_node("TouchControls")
	print("TOUCH ativo=", tc._root.visible, " modal=", tc._modal, " tela=", tc._screen(), " vp=", get_viewport().get_visible_rect().size, " win=", DisplayServer.window_get_size())
	var base_a: Vector2 = tc._btn_pos("a")
	# converte da tela base (1920x1080) para pixels da janela (letterbox 16:9)
	var ws := Vector2(DisplayServer.window_get_size())
	var k := minf(ws.x / 1920.0, ws.y / 1080.0)
	var off := (ws - Vector2(1920, 1080) * k) * 0.5
	var apos := off + base_a * k
	print("TOUCH pos_A base=", base_a, " janela=", apos)
	_touch(apos, true)
	await get_tree().process_frame
	print("TOUCH p0_a pressionado=", Input.is_action_pressed("p0_a"), " pressed_dict=", tc._pressed)
	_touch(apos, false)
	await get_tree().process_frame
	print("TOUCH p0_a apos soltar=", Input.is_action_pressed("p0_a"))
	var stick := off + Vector2(230, 1080 - 230) * k
	_touch(stick, true, 1)
	var d := InputEventScreenDrag.new()
	d.index = 1
	d.position = stick + Vector2(120, 0) * k
	Input.parse_input_event(d)
	await get_tree().process_frame
	print("TOUCH analogico=", tc._stick_vec, " p0_right=", Input.get_action_strength("p0_right"))
	get_tree().quit()
