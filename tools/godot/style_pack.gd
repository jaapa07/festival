## Gera um pacote de imagens de referencia do estilo do jogo (1024x1024, sem interface),
## para treinar um modelo de estilo em ferramentas de IA (ex.: Scenario).
## Uso: xvfb-run godot --path . -s tools/godot/style_pack.gd -- <pasta_saida>
extends SceneTree

const SIZE := Vector2i(1024, 1024)
var out := ""


func _initialize() -> void:
	_run.call_deferred()


func _new_vp() -> SubViewport:
	var vp := SubViewport.new()
	vp.size = SIZE
	vp.own_world_3d = true
	vp.msaa_3d = Viewport.MSAA_4X
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	return vp


func _sky_env(vp: Node, top: Color, horizon: Color, ground: Color, sun_energy: float = 1.25) -> void:
	var we := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_SKY
	e.sky = Toon.make_sky(top, horizon, ground)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	e.ambient_light_energy = 0.65
	Toon.style_environment(e, {"exposure": 0.95, "saturation": 1.12})
	we.environment = e
	vp.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, -35, 0)
	sun.light_energy = sun_energy
	Toon.style_sun(sun, 60.0)
	vp.add_child(sun)


func _aabb(n: Node) -> AABB:
	var box := AABB()
	var first := true
	for mi in n.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		if m.mesh == null or not m.is_visible_in_tree():
			continue
		var b: AABB = m.global_transform * m.get_aabb()
		box = b if first else box.merge(b)
		first = false
	return box


func _save(vp: SubViewport, name: String, frames: int = 8) -> void:
	for i in frames:
		await process_frame
	await RenderingServer.frame_post_draw
	vp.get_texture().get_image().save_png("%s/%s.png" % [out, name])
	print("SAVED ", name)
	vp.queue_free()
	await process_frame


func _character(id: String, anim: String, t: float, top: Color, horizon: Color, yaw: float, name: String) -> void:
	var vp := _new_vp()
	_sky_env(vp, top, horizon, Color("#8FD06A"))
	# pequeno palco redondo de grama
	var disc := MeshInstance3D.new()
	var cyl := CylinderMesh.new()
	cyl.top_radius = 1.3
	cyl.bottom_radius = 1.4
	cyl.height = 0.25
	disc.mesh = cyl
	disc.position.y = -0.125
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color("#86CF62")
	disc.material_override = mat
	vp.add_child(disc)
	var m := CharacterModel.new()
	m.character_id = id
	vp.add_child(m)
	m.rotation.y = deg_to_rad(yaw)
	await process_frame
	if m.anim and m.anim.has_animation(anim):
		m.anim.play(anim)
		m.anim.seek(m.anim.get_animation(anim).length * t, true)
		m.anim.pause()
	var box := _aabb(m)
	var c := box.get_center()
	var h := maxf(box.size.y, 0.8)
	var cam := Camera3D.new()
	cam.fov = 35.0
	vp.add_child(cam)
	cam.position = c + Vector3(0.55, 0.25, -1.0).normalized() * h * 2.6
	cam.look_at(c + Vector3(0, -h * 0.05, 0))
	await _save(vp, name)


func _group(ids: Array, anims: Array, name: String) -> void:
	var vp := _new_vp()
	_sky_env(vp, Color("#6EC3FF"), Color("#FFE9F4"), Color("#8FD06A"))
	var floor := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(30, 30)
	floor.mesh = pm
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color("#86CF62")
	floor.material_override = mat
	vp.add_child(floor)
	var holder := Node3D.new()
	vp.add_child(holder)
	for i in ids.size():
		var m := CharacterModel.new()
		m.character_id = ids[i]
		holder.add_child(m)
		m.position = Vector3((i - (ids.size() - 1) * 0.5) * 1.15, 0, absf(i - (ids.size() - 1) * 0.5) * 0.35)
		m.rotation.y = deg_to_rad(-12.0 * (i - (ids.size() - 1) * 0.5))
	await process_frame
	for i in holder.get_child_count():
		var m: CharacterModel = holder.get_child(i)
		var a: String = anims[i % anims.size()]
		if m.anim and m.anim.has_animation(a):
			m.anim.play(a)
			m.anim.seek(m.anim.get_animation(a).length * 0.45, true)
			m.anim.pause()
	var box := _aabb(holder)
	var c := box.get_center()
	var cam := Camera3D.new()
	cam.fov = 40.0
	vp.add_child(cam)
	cam.position = c + Vector3(0, 0.3, -1.0).normalized() * box.size.x * 1.6
	cam.look_at(c)
	await _save(vp, name)


func _board(id: String, dir: Vector3, dist: float, name: String) -> void:
	var vp := _new_vp()
	var env: Node3D = load("res://scripts/boards/board_env.gd").new()
	env.board_id = id
	vp.add_child(env)
	for i in 4:
		await process_frame
	var box := _aabb(env)
	var c := box.get_center()
	var r := clampf(maxf(box.size.x, box.size.z) * 0.5, 6.0, 30.0)
	var cam := Camera3D.new()
	cam.fov = 45.0
	vp.add_child(cam)
	cam.position = c + dir.normalized() * r * dist
	cam.look_at(c + Vector3(0, -r * 0.08, 0))
	await _save(vp, name, 12)


func _arena(mid: String, top: Color, horizon: Color, dir: Vector3, dist: float, name: String) -> void:
	var vp := _new_vp()
	_sky_env(vp, top, horizon, Color("#8FD06A"))
	var lvl: Node3D = (load("res://assets/minigames/%s/%s.glb" % [mid, mid]) as PackedScene).instantiate()
	vp.add_child(lvl)
	Toon.apply(lvl, true, 0.3)
	await process_frame
	var box := _aabb(lvl)
	var c := box.get_center()
	var r := clampf(maxf(box.size.x, box.size.z) * 0.5, 4.0, 40.0)
	var cam := Camera3D.new()
	cam.fov = 45.0
	vp.add_child(cam)
	cam.position = c + dir.normalized() * r * dist
	cam.look_at(c)
	await _save(vp, name)


func _run() -> void:
	await process_frame
	out = OS.get_cmdline_user_args()[0]
	DirAccess.make_dir_recursive_absolute(out)
	var blue := Color("#5FB8FF")
	var pink := Color("#FFE3F1")
	# --- personagens (11)
	await _character("pipa", "celebrate", 0.45, blue, pink, -20, "01_personagem_pipa")
	await _character("brasa", "wave", 0.4, Color("#FF9E6B"), Color("#FFE7C9"), 20, "02_personagem_brasa")
	await _character("lume", "dance", 0.3, Color("#7A7BFF"), Color("#FFF3B8"), -25, "03_personagem_lume")
	await _character("nina", "idle", 0.5, Color("#4FD3E0"), Color("#E6FFFB"), 15, "04_personagem_nina")
	await _character("tubo", "think", 0.5, Color("#58C98B"), Color("#EFFFE6"), -15, "05_personagem_tubo")
	await _character("quartzo", "celebrate", 0.6, Color("#B48CFF"), Color("#FBE9FF"), 25, "06_personagem_quartzo")
	await _character("bento", "wave", 0.55, Color("#3B6FD8"), Color("#E3EEFF"), -10, "07_personagem_bento")
	await _character("salvia", "dance", 0.6, Color("#79C26A"), Color("#FFF8D9"), 20, "08_personagem_salvia")
	await _character("confete", "wave", 0.35, Color("#FF7FC8"), Color("#FFF0FA"), -20, "09_personagem_confete")
	await _character("barao", "idle", 0.5, Color("#5A3E8C"), Color("#F2C8FF"), 15, "10_personagem_barao")
	await _group(["pipa", "brasa", "lume", "nina", "tubo"], ["celebrate", "wave", "dance", "celebrate", "wave"], "11_grupo_personagens")
	# --- tabuleiros (8)
	var boards := ["porto_nuvens", "floresta_relogios", "mercado_flutuante", "vulcao_vidro", "estacao_aurora", "arquipelago_coral", "cidadela_barao", "castelo_festival"]
	for i in boards.size():
		var dir := Vector3(0.55 if i % 2 == 0 else -0.55, 0.85, 1.0)
		if boards[i] == "estacao_aurora":
			dir = Vector3(0.3, 1.3, -1.0)
		await _board(boards[i], dir, 1.25, "%02d_cenario_%s" % [12 + i, boards[i]])
	# --- arenas de minigame (7)
	await _arena("m27", Color("#FF9A6B"), Color("#FFE0B5"), Vector3(0.5, 0.8, 1), 1.4, "20_arena_rei_do_morro")
	await _arena("m22", Color("#5A6BD8"), Color("#FFD9C2"), Vector3(-0.4, 0.6, 1), 1.3, "21_arena_robo_gigante")
	await _arena("m10", Color("#8FD3FF"), Color("#F2FBFF"), Vector3(0.3, 0.9, 1), 1.3, "22_arena_pique_neve")
	await _arena("m01", Color("#2B2F6A"), Color("#8E78C8"), Vector3(0.6, 0.5, 1), 0.9, "23_arena_corrida_lanternas")
	await _arena("m16", blue, pink, Vector3(0.6, 0.7, 1), 1.3, "24_arena_cabo_de_guerra")
	await _arena("m05", Color("#FFB86B"), Color("#FFF2D6"), Vector3(-0.5, 0.7, 1), 1.4, "25_arena_torre_caixas")
	await _arena("m08", Color("#FF8FB8"), Color("#FFF0E0"), Vector3(0.5, 0.8, 1), 1.3, "26_arena_panelaco")
	print("STYLE PACK FIM")
	quit()
