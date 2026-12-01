## Abre uma cena com configuracao de partida (todos CPU) e salva capturas de tela.
## Uso: xvfb-run godot --path . -s tools/godot/shot.gd -- <cena> <prefixo_saida> <tempos,separados> [board_id] [humanos]
extends SceneTree

func _initialize() -> void:
	_run.call_deferred()

func _run() -> void:
	await process_frame
	var a := OS.get_cmdline_user_args()
	var scene: String = a[0]
	var out: String = a[1]
	var times := a[2].split(",")
	var game := root.get_node("Game")
	if a.size() > 3:
		game.board_id = a[3]
	game.default_players(int(a[4]) if a.size() > 4 else 0)
	game.reset_for_match()
	game.settings["ai_speed"] = 2.0
	root.get_node("Save").path_override = "user://shot_save.json"
	root.get_node("Save").match_snapshot = {}
	change_scene_to_file(scene)
	var t0 := Time.get_ticks_msec()
	for ts in times:
		var target := float(ts) * 1000.0
		while Time.get_ticks_msec() - t0 < target:
			await process_frame
		await RenderingServer.frame_post_draw
		var img := root.get_texture().get_image()
		img.save_png("%s_%s.png" % [out, ts])
		var b := current_scene
		print("SHOT ", ts, " fps=", Engine.get_frames_per_second(), " state=", b.get("state") if b else "?", " draws=", Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), " objs=", Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME), " prims=", Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME))
	quit()
