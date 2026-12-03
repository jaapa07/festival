## Testa TODOS os minigames com o Jogador 1 humano usando apenas toques (botoes virtuais + analogico).
## Para cada minigame: toca em "A: Jogar!", joga apertando analogico/A/B/X por toque e confere se o
## jogo reagiu (avatar andou, pontuacao mudou, acoes recebidas); no fim toca para fechar o resultado.
## Uso: godot --headless --path . res://tests/sim/touch_all.tscn -- [ids separados por virgula]
extends Node

var tc: Node
var log_lines: Array = []


func _ready() -> void:
	_run.call_deferred()


## Converte da tela base 1920x1080 para pixels da janela (com as faixas do 16:9).
func _win(p: Vector2) -> Vector2:
	var ws := Vector2(DisplayServer.window_get_size())
	if ws.x < 2.0:
		return p
	var k := minf(ws.x / 1920.0, ws.y / 1080.0)
	return (ws - Vector2(1920, 1080) * k) * 0.5 + p * k


func _touch(pos: Vector2, pressed: bool, idx: int = 0) -> void:
	var e := InputEventScreenTouch.new()
	e.index = idx
	e.position = _win(pos)
	e.pressed = pressed
	Input.parse_input_event(e)


func _drag(pos: Vector2, idx: int) -> void:
	var d := InputEventScreenDrag.new()
	d.index = idx
	d.position = _win(pos)
	Input.parse_input_event(d)


func _tap(pos: Vector2, idx: int = 0) -> void:
	_touch(pos, true, idx)
	await get_tree().process_frame
	await get_tree().process_frame
	_touch(pos, false, idx)
	await get_tree().process_frame


func _button_center(root: Node, text_prefix: String) -> Vector2:
	for b in root.find_children("*", "Button", true, false):
		var bt := b as Button
		if bt.is_visible_in_tree() and (bt.text.begins_with(text_prefix) or (text_prefix == "A:" and bt.text == Loc.t("Jogar!"))):
			# centro real na tela (considera escala/pivo dos paineis)
			return bt.get_global_transform_with_canvas() * (bt.size * 0.5)
	return Vector2(-1, -1)


func _run() -> void:
	await get_tree().process_frame
	tc = get_tree().root.get_node("TouchControls")
	Game.settings["touch_controls"] = true
	Game.settings["reduce_motion"] = true
	var args := OS.get_cmdline_user_args()
	var ids: Array = Data.minigame_order.duplicate() if args.is_empty() else Array(args[0].split(","))
	var fails := 0
	Engine.time_scale = 2.0
	for id in ids:
		var r: Dictionary = await _test_one(str(id))
		var ok: bool = r["intro"] and r["actions"] and r["reacted"] and r["finished"]
		if not ok:
			fails += 1
		print("TOQUE %s %-28s %s  intro=%s acoes=%s reagiu=%s (%s) terminou=%s" % [id, str(Data.minigames[id]["name"]), "OK" if ok else "FALHOU", r["intro"], r["actions"], r["reacted"], r["how"], r["finished"]])
	print("TOQUE RESUMO falhas=%d de %d" % [fails, ids.size()])
	get_tree().quit(1 if fails > 0 else 0)


func _test_one(id: String) -> Dictionary:
	var res := {"intro": false, "actions": false, "reacted": false, "how": "", "finished": false}
	var info: Dictionary = Data.minigames[id]
	var kind := str(info["type"])
	Game.default_players(1)   # J1 humano, demais CPU
	var teams: Array = [0, 1] if kind == "duel" else ([0, 0, 1, 1] if kind == "2v2" else ([0, 1, 1, 1] if kind == "1v3" else [0, 1, 2, 3]))
	var mg: MinigameBase = (load(str(info["scene"])) as PackedScene).instantiate()
	mg.configure(id, kind, teams, "arena")
	get_tree().root.add_child(mg)
	get_tree().current_scene = mg
	# 1) cartao de regras: toca no botao "A: Jogar!"
	var t0 := Time.get_ticks_msec()
	var play := Vector2(-1, -1)
	while play.x < 0 and Time.get_ticks_msec() - t0 < 15000:
		await get_tree().process_frame
		play = _button_center(mg.hud, "A:")
	if play.x >= 0:
		for i in 30:
			await get_tree().process_frame
		play = _button_center(mg.hud, "A:")
		await _tap(play)
		for i in 10:
			await get_tree().process_frame
		if mg.phase == MinigameBase.Phase.INTRO:
			print("TOQUE debug %s: botao em %s (janela %s), fase ainda INTRO" % [id, play, _win(play)])
	# espera a disputa comecar
	t0 = Time.get_ticks_msec()
	while mg.phase != MinigameBase.Phase.PLAY and Time.get_ticks_msec() - t0 < 20000:
		await get_tree().process_frame
	res["intro"] = mg.phase == MinigameBase.Phase.PLAY
	if not res["intro"]:
		mg.queue_free()
		await get_tree().process_frame
		return res
	# 2) joga por toque
	var av: Node3D = mg.avatars.get(0)
	var start_pos: Vector3 = av.global_position if av else Vector3.ZERO
	var start_score := float(mg.scores[0])
	var got := {"a": false, "b": false, "x": false, "stick": false}
	var max_disp := 0.0
	var score_changed := false
	var stick_c := Vector2(230, 1080 - 230)
	var dirs := [Vector2(0, -1), Vector2(1, 0), Vector2(0, 1), Vector2(-1, 0), Vector2(0.7, -0.7), Vector2(-0.7, -0.7)]
	var visible_seen := false
	# estado de mira/entrada do J1 (m11 ret_pos, m04 prev_dir): reage se mudar durante a disputa
	var watch := ["ret_pos", "prev_dir"]
	var snap0 := {}
	for wp in watch:
		var wv: Variant = mg.get(wp)
		if wv is Array and wv.size() > 0:
			snap0[wp] = str(wv[0])
	var input_changed := false
	t0 = Time.get_ticks_msec()
	var step := 0
	while mg.phase == MinigameBase.Phase.PLAY and Time.get_ticks_msec() - t0 < 14000:
		if tc._root.visible:
			visible_seen = true
		var d: Vector2 = dirs[step % dirs.size()]
		# analogico: segura numa direcao por ~0,4 s
		_touch(stick_c, true, 1)
		_drag(stick_c + d * 140.0, 1)
		for k in 8:
			await get_tree().process_frame
			if Input.get_vector("p0_left", "p0_right", "p0_up", "p0_down").length() > 0.3:
				got["stick"] = true
			if av:
				max_disp = maxf(max_disp, av.global_position.distance_to(start_pos))
			if not is_equal_approx(float(mg.scores[0]), start_score):
				score_changed = true
			for wp in snap0:
				var cur := str((mg.get(wp) as Array)[0])
				if cur != snap0[wp] and cur != "-1":
					input_changed = true
		_touch(stick_c, false, 1)
		# botoes A / B / X (um toque cada, em rodizio; A mais vezes)
		var bname: String = ["a", "a", "b", "a", "x"][step % 5]
		var bpos: Vector2 = tc._btn_pos(bname)
		_touch(bpos, true, 2)
		await get_tree().process_frame
		if Input.is_action_pressed("p0_" + bname):
			got[bname] = true
		await get_tree().process_frame
		_touch(bpos, false, 2)
		await get_tree().process_frame
		step += 1
	res["actions"] = visible_seen and got["a"] and got["stick"]
	var how: Array = []
	if not visible_seen:
		how.append("controles invisiveis")
	if max_disp > 0.8:
		how.append("andou %.1fm" % max_disp)
	if score_changed:
		how.append("pontuacao mudou")
	if mg.eliminated[0]:
		how.append("eliminado")
	if input_changed:
		how.append("mira/entrada mudou")
	# jogos sem avatar (paineis, mira, ritmo): aceita se acoes chegaram e algo mudou/foi consumido
	res["reacted"] = max_disp > 0.8 or score_changed or input_changed or mg.eliminated[0] or _custom_reaction(mg)
	if res["reacted"] and how.is_empty():
		how.append("estado do jogo mudou")
	res["how"] = ", ".join(how) if not how.is_empty() else "sem reacao visivel"
	# 3) termina e fecha o resultado tocando
	if mg.phase == MinigameBase.Phase.PLAY:
		mg.end_game()
	var done := [mg.phase == MinigameBase.Phase.DONE]
	mg.finished.connect(func(_r: Dictionary) -> void: done[0] = true)
	t0 = Time.get_ticks_msec()
	while not done[0] and Time.get_ticks_msec() - t0 < 20000:
		await get_tree().process_frame
		if mg.phase == MinigameBase.Phase.DONE:
			done[0] = true
		if mg.phase == MinigameBase.Phase.RESULTS:
			await _tap(Vector2(960, 540))
	res["finished"] = done[0]
	if not done[0]:
		print("TOQUE debug %s: fase final=%d ending=%s" % [id, mg.phase, mg._ending])
	mg.queue_free()
	Engine.time_scale = 2.0
	await get_tree().process_frame
	await get_tree().process_frame
	return res


## Sinais de reacao para minigames sem avatar que anda (mira, ritmo, braço de ferro...).
func _custom_reaction(mg: MinigameBase) -> bool:
	# m20: o cacador (J1) move a mira e lanca cometas
	if mg.get("aim") is Vector3 and (mg.get("aim") as Vector3).length() > 0.5:
		return true
	if mg.get("hits") is int and int(mg.get("hits")) > 0:
		return true
	# duelos: toques registrados (taps/forca) ou vitorias/queimadas
	for prop in ["taps", "power", "wins", "best_rt"]:
		var d: Variant = mg.get(prop)
		if d is Dictionary and d.has(0) and float(d[0]) != 0.0:
			return true
	for prop in ["cursor", "aim", "reticle", "crosshair", "tilt", "sel", "selection", "force", "power", "grip", "paddle_t", "flip_t", "rows_sel"]:
		var v: Variant = mg.get(prop)
		if v is Array and v.size() > 0 and v[0] != null and str(v[0]) != "0" and str(v[0]) != "(0, 0)" and str(v[0]) != "(0, 0, 0)":
			return true
	return false
