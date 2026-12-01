## Renderiza retratos (rosto) de todos os personagens com fundo transparente.
## Uso: xvfb-run godot --path . -s tools/godot/portraits.gd
extends SceneTree

func _initialize() -> void:
	_run.call_deferred()

func _run() -> void:
	await process_frame
	var ids := ["pipa", "brasa", "lume", "nina", "tubo", "quartzo", "bento", "salvia", "confete", "barao"]
	for id in ids:
		var vp := SubViewport.new()
		vp.size = Vector2i(512, 512)
		vp.transparent_bg = true
		vp.msaa_3d = Viewport.MSAA_8X
		vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		vp.own_world_3d = true
		root.add_child(vp)
		var we := WorldEnvironment.new()
		var e := Environment.new()
		e.background_mode = Environment.BG_CLEAR_COLOR
		e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
		e.ambient_light_color = Color(0.85, 0.85, 1.0)
		e.ambient_light_energy = 0.7
		e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
		we.environment = e
		vp.add_child(we)
		var key := DirectionalLight3D.new()
		key.rotation_degrees = Vector3(-30, 25, 0)
		key.light_energy = 1.2
		vp.add_child(key)
		var rim := DirectionalLight3D.new()
		rim.rotation_degrees = Vector3(-20, 160, 0)
		rim.light_energy = 0.8
		vp.add_child(rim)
		var m := CharacterModel.new()
		m.character_id = id
		vp.add_child(m)
		await process_frame
		if m.anim:
			m.anim.play("idle")
			m.anim.seek(0.2, true)
			m.anim.pause()
		var cam := Camera3D.new()
		vp.add_child(cam)
		var hz := 0.86
		var dist := 1.25
		if id == "barao":
			hz = 0.95
			dist = 1.6
		elif id == "confete":
			hz = 0.95
			dist = 1.4
		cam.fov = 32
		cam.position = Vector3(0.28, hz + 0.08, -dist)
		cam.look_at(Vector3(0, hz - 0.02, 0))
		for i in 8:
			await process_frame
		await RenderingServer.frame_post_draw
		var img := vp.get_texture().get_image()
		img.resize(256, 256, Image.INTERPOLATE_LANCZOS)
		img.save_png("res://assets/characters/%s/portrait.png" % id)
		print("PORTRAIT ", id)
		vp.queue_free()
	quit()
