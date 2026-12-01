## Testa a vez do Jogador 1 (humano) no tabuleiro usando so toques: menu de acao, dado, caminho e dialogos.
## Uso: xvfb-run godot --path . --resolution 640x360 res://tests/sim/touch_board.tscn
extends Node

func _ready() -> void:
	_run.call_deferred()


func _win(p: Vector2) -> Vector2:
	var ws := Vector2(DisplayServer.window_get_size())
	if ws.x < 2.0:
		return p
	var k := minf(ws.x / 1920.0, ws.y / 1080.0)
	return (ws - Vector2(1920, 1080) * k) * 0.5 + p * k


func _tap(pos: Vector2) -> void:
	for pressed in [true, false]:
		var e := InputEventScreenTouch.new()
		e.index = 0
		e.position = _win(pos)
		e.pressed = pressed
		Input.parse_input_event(e)
		await get_tree().process_frame
		await get_tree().process_frame


func _find_button(root: Node, prefix: String) -> Button:
	for b in root.find_children("*", "Button", true, false):
		var bt := b as Button
		if bt.is_visible_in_tree() and bt.text.begins_with(prefix):
			return bt
	return null


func _run() -> void:
	await get_tree().process_frame
	Game.settings["touch_controls"] = true
	Game.settings["reduce_motion"] = true
	Game.settings["ai_speed"] = 2.5
	Game.board_id = "porto_nuvens"
	Game.mode = "classic"
	Game.rounds = 2
	Game.default_players(1)
	Game.reset_for_match()
	Save.path_override = "user://touch_board_save.json"
	Save.match_snapshot = {}
	var b: BoardSession = load("res://scenes/board/board.tscn").instantiate()
	get_tree().root.add_child(b)
	get_tree().current_scene = b
	Engine.time_scale = 3.0
	var seen := {}
	var pressed_roll := false
	var start_space := ""
	var t0 := Time.get_ticks_msec()
	while Time.get_ticks_msec() - t0 < 400000:
		await get_tree().create_timer(0.4, true, false, true).timeout
		if b.turn_player == 0:
			seen[b.state] = true
			if start_space == "" and b.state == "ITEM_PHASE":
				start_space = Game.players[0].space_id
		var roll_btn := _find_button(b.hud, "Bater o dado")
		if roll_btn and b.turn_player == 0:
			var c := roll_btn.get_global_transform_with_canvas() * (roll_btn.size * 0.5)
			await _tap(c)
			pressed_roll = true
			print("TOQUE-TAB tocou em 'Bater o dado'")
			continue
		var sim := _find_button(b.hud, "Sim")
		if sim and b.turn_player == 0:
			await _tap(sim.get_global_transform_with_canvas() * (sim.size * 0.5))
			continue
		# dado, setas, dialogos: toque na tela
		await _tap(Vector2(960, 420))
		if b.turn_player == 0 and seen.has("SPACE_RESOLVE"):
			break
		if b.turn_player != 0 and seen.has("MOVE"):
			break
	var moved := Game.players[0].space_id != start_space and start_space != ""
	print("TOQUE-TAB estados na vez do J1: ", seen.keys())
	print("TOQUE-TAB menu por toque=%s  dado/movimento=%s  andou de %s para %s" % [pressed_roll, seen.has("MOVE"), start_space, Game.players[0].space_id])
	var ok := pressed_roll and seen.has("MOVE") and moved
	print("TOQUE-TAB RESULTADO ", "OK" if ok else "FALHOU")
	get_tree().quit(0 if ok else 1)
