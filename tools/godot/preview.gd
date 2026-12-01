## Renderiza uma previa de um .glb (ou .tscn) em PNG para revisao visual.
## Uso: xvfb-run godot --path . -s tools/godot/preview.gd -- <res://arquivo> <saida.png> [anim] [dist]
extends SceneTree

func _initialize() -> void:
	_run.call_deferred()

func _run() -> void:
	await process_frame
	var args := OS.get_cmdline_user_args()
	var src: String = args[0]
	var out: String = args[1]
	var anim: String = args[2] if args.size() > 2 else ""
	var dist: float = float(args[3]) if args.size() > 3 else 1.7
	var vp := SubViewport.new()
	vp.size = Vector2i(900, 700)
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	vp.msaa_3d = Viewport.MSAA_4X
	root.add_child(vp)
	var env := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color("#9fd6ff")
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.75, 0.8, 0.95)
	e.ambient_light_energy = 0.6
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	e.glow_enabled = true
	env.environment = e
	vp.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, -30, 0)
	sun.shadow_enabled = true
	sun.light_energy = 1.3
	vp.add_child(sun)
	var inst := Node3D.new()
	vp.add_child(inst)
	var srcs := src.split(",")
	var cols := ceili(sqrt(srcs.size()))
	for i in srcs.size():
		var child: Node3D = (load(srcs[i]) as PackedScene).instantiate()
		inst.add_child(child)
		child.position = Vector3((i % cols) * 1.4, 0, (i / cols) * 1.4)
		if srcs.size() > 1:
			Toon.apply(child, true, 0.3)
	var cam := Camera3D.new()
	vp.add_child(cam)
	var aabb := _aabb(inst)
	var c := aabb.get_center()
	var r := maxf(aabb.size.length() * 0.5, 0.3)
	cam.position = c + Vector3(r * 0.5, r * 0.35, -r * 1.0).normalized() * r * dist
	cam.look_at(c)
	if anim != "":
		var ap: AnimationPlayer = inst.find_child("AnimationPlayer", true, false)
		pass
		if ap:
			print("ANIMS: ", ap.get_animation_list())
			if ap.has_animation(anim):
				ap.play(anim)
				ap.seek(ap.get_animation(anim).length * 0.4, true)
	for i in 6:
		await process_frame
	await RenderingServer.frame_post_draw
	var img := vp.get_texture().get_image()
	img.save_png(out)
	print("SAVED ", out, " aabb=", aabb)
	quit()

func _aabb(n: Node) -> AABB:
	var out := AABB()
	var first := true
	for m in n.find_children("*", "VisualInstance3D", true, false):
		var vi := m as VisualInstance3D
		var a := vi.global_transform * vi.get_aabb()
		if first:
			out = a
			first = false
		else:
			out = out.merge(a)
	return out
