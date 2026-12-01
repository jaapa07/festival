## Captura um ambiente de tabuleiro de um ponto de camera fixo.
## Uso: xvfb-run godot --path . -s tools/godot/env_shot.gd -- <board_id> <saida.png> px,py,pz lx,ly,lz
extends SceneTree

func _initialize() -> void:
	_run.call_deferred()

func _run() -> void:
	await process_frame
	var a := OS.get_cmdline_user_args()
	var env: Node3D = load("res://scripts/boards/board_env.gd").new()
	env.board_id = a[0]
	root.add_child(env)
	var cam := Camera3D.new()
	root.add_child(cam)
	var p := a[2].split(",")
	var l := a[3].split(",")
	cam.position = Vector3(float(p[0]), float(p[1]), float(p[2]))
	cam.look_at(Vector3(float(l[0]), float(l[1]), float(l[2])))
	cam.current = true
	for i in 6:
		await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(a[1])
	print("SAVED ", a[1])
	quit()
