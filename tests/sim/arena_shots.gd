## Captura cada arena de minigame pela camera do jogo, sem HUD (para revisar cenario/plateia).
## Uso: xvfb-run godot --path . --resolution 1280x720 res://tests/sim/arena_shots.tscn -- <pasta> [ids,separados] [segundos]
extends Node


func _ready() -> void:
	_run.call_deferred()


func _run() -> void:
	await get_tree().process_frame
	var a := OS.get_cmdline_user_args()
	var out: String = a[0]
	DirAccess.make_dir_recursive_absolute(out)
	var ids: Array = Array(a[1].split(",")) if a.size() > 1 and a[1] != "" else Data.minigame_order.duplicate()
	var wait := float(a[2]) if a.size() > 2 else 1.5
	Game.default_players(0)
	Game.headless_sim = true
	if a.size() > 3:
		Game.settings["graphics"] = a[3]   # "baixo" simula o modo leve (navegador)
	if a.size() > 4:
		Game.settings["arena_crowd"] = a[4] != "off"
	for id in ids:
		var info: Dictionary = Data.minigames[id]
		var k := str(info["type"])
		var mg: MinigameBase = (load(str(info["scene"])) as PackedScene).instantiate()
		mg.configure(id, k, [0, 1] if k == "duel" else ([0, 0, 1, 1] if k == "2v2" else ([0, 1, 1, 1] if k == "1v3" else [0, 1, 2, 3])), "arena")
		get_tree().root.add_child(mg)
		get_tree().current_scene = mg
		await get_tree().process_frame
		if mg.hud:
			mg.hud.visible = false
			for c in mg.hud.get_children():
				if c is CanvasItem:
					(c as CanvasItem).visible = false
		await get_tree().create_timer(wait).timeout
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s/%s.png" % [out, id])
		print("ARENA ", id, " fps=", Engine.get_frames_per_second(), " draws=", Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))
		mg.queue_free()
		await get_tree().process_frame
	print("ARENA FIM")
	get_tree().quit()
