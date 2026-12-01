extends MinigameBase
## m08 Panelaco (4 livres): ingredientes caem na frigideira gigante; a sombra anuncia onde vao cair.
## Pegar ingrediente bom: +1 (milho dourado: +3). Pegar pimenta: atordoado por 1,6 s.
## Mais pontos ao fim do tempo vence.

const PAN_R := 6.6
const CATCH_R := 1.05
const DROP_H := 7.5
const GOOD := ["tomato", "cheese", "egg", "carrot", "bread"]

var item_scenes: Dictionary = {}
var items: Array = []      # {kind, pos:Vector3(chao), t, T, node, shadow, ring, alive}
var stun: Array = [0.0, 0.0, 0.0, 0.0]
var spawn_t := 0.0
var elapsed := 0.0
var flames: Node3D
var ai_target: Array = [Vector3.ZERO, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO]
var anim_t: Array = [0.0, 0.0, 0.0, 0.0]


func _init() -> void:
	time_limit = 40.0
	camera_pos = Vector3(0, 12.0, 10.8)
	camera_look = Vector3(0, 0, 0.6)


func _setup_scene() -> void:
	make_environment(Color("#7EC8FF"), Color("#FFE9C9"), Color("#C98A4B"), 0.95, 0.38)
	var level := load_prop("res://assets/minigames/m08/m08.glb")
	flames = level.find_child("dyn_flames", true, false) as Node3D
	var warm := OmniLight3D.new()
	warm.light_color = Color("#FFB070")
	warm.light_energy = 0.5
	warm.omni_range = 16.0
	warm.position = Vector3(0, 6, 4)
	arena.add_child(warm)
	cam.position = camera_pos
	cam.look_at(camera_look)
	for k in GOOD + ["corn", "pepper"]:
		item_scenes[k] = load("res://assets/minigames/m08/%s.glb" % k)
	# chao da frigideira (colisao)
	var floor := StaticBody3D.new()
	var cs := CollisionShape3D.new()
	var cyl := CylinderShape3D.new()
	cyl.radius = 7.3
	cyl.height = 0.4
	cs.shape = cyl
	cs.position.y = -0.2
	floor.add_child(cs)
	arena.add_child(floor)
	for it in items:
		_free_item(it)
	items.clear()
	stun = [0.0, 0.0, 0.0, 0.0]
	anim_t = [0.0, 0.0, 0.0, 0.0]
	spawn_t = 0.6
	elapsed = 0.0
	var starts := [Vector3(-2.4, 0.1, 2.4), Vector3(2.4, 0.1, 2.4), Vector3(-2.4, 0.1, -2.4), Vector3(2.4, 0.1, -2.4)]
	for i in participants:
		var av := spawn_avatar(int(i), starts[int(i)], Vector3(0, 0, 1))
		av.speed = 6.4
		av.scale = Vector3.ONE * 1.45
		ai_target[int(i)] = starts[int(i)]


func _free_item(it: Dictionary) -> void:
	for key in ["node", "shadow", "ring"]:
		var n: Node = it.get(key)
		if is_instance_valid(n):
			n.queue_free()


func _spawn_item() -> void:
	var r := sqrt(Rng.range_f(0.0, 1.0)) * (PAN_R - 0.4)
	var a := Rng.range_f(0.0, TAU)
	var pos := Vector3(cos(a) * r, 0.0, sin(a) * r)
	var roll := Rng.range_f(0.0, 1.0)
	var kind: String
	if roll < 0.24:
		kind = "pepper"
	elif roll < 0.33:
		kind = "corn"
	else:
		kind = str(Rng.pick(GOOD))
	var node: Node3D = (item_scenes[kind] as PackedScene).instantiate()
	arena.add_child(node)
	Toon.apply(node, true, 0.3)
	node.scale = Vector3.ONE * (1.6 if kind == "corn" else 1.4)
	node.position = pos + Vector3(0, DROP_H, 0)
	# sombra anunciando o ponto de queda
	var sh := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = 0.75
	cm.bottom_radius = 0.75
	cm.height = 0.02
	cm.radial_segments = 24
	sh.mesh = cm
	var sm := StandardMaterial3D.new()
	sm.albedo_color = Color(0.08, 0.04, 0.12, 0.45)
	sm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	sm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	sh.material_override = sm
	sh.position = pos + Vector3(0, 0.03, 0)
	sh.scale = Vector3.ONE * 0.3
	arena.add_child(sh)
	var ring := MeshInstance3D.new()
	var tm := TorusMesh.new()
	tm.inner_radius = 0.82
	tm.outer_radius = 0.95
	ring.mesh = tm
	var col := Color("#FF3030") if kind == "pepper" else (Color("#FFD23F") if kind == "corn" else Color("#FFFFFF"))
	var rm := StandardMaterial3D.new()
	rm.albedo_color = col
	rm.emission_enabled = true
	rm.emission = col
	rm.emission_energy_multiplier = 1.2
	rm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	ring.material_override = rm
	ring.scale = Vector3(1, 0.15, 1)
	ring.position = pos + Vector3(0, 0.05, 0)
	arena.add_child(ring)
	var T := Rng.range_f(1.5, 2.1) - minf(elapsed * 0.008, 0.3)
	items.append({"kind": kind, "pos": pos, "t": 0.0, "T": T, "node": node, "shadow": sh, "ring": ring, "alive": true, "spin": Rng.range_f(-4.0, 4.0)})


func _on_play_start() -> void:
	spawn_t = 0.3


func _play_process(delta: float) -> void:
	elapsed += delta
	if flames:
		flames.scale = Vector3(1, 1.0 + sin(elapsed * 17.0) * 0.12, 1)
	spawn_t -= delta
	if spawn_t <= 0.0:
		_spawn_item()
		if elapsed > 8.0 and Rng.chance(0.35):
			_spawn_item()
		spawn_t = Rng.range_f(0.55, 0.85) - minf(elapsed * 0.006, 0.2)
	# jogadores
	for i in participants:
		var idx := int(i)
		var av: MinigameAvatar = avatars[idx]
		stun[idx] = maxf(0.0, stun[idx] - delta)
		anim_t[idx] = maxf(0.0, anim_t[idx] - delta)
		var dir := move_dir(idx) if stun[idx] <= 0.0 else Vector3.ZERO
		av.auto_anim = anim_t[idx] <= 0.0 and stun[idx] <= 0.0
		av.drive(dir, delta)
		var flat := Vector2(av.global_position.x, av.global_position.z)
		if flat.length() > PAN_R:
			flat = flat.normalized() * PAN_R
			av.global_position.x = flat.x
			av.global_position.z = flat.y
		if av.global_position.y < -1.0:
			av.global_position = Vector3(0, 0.3, 0)
	# ingredientes
	for it in items:
		if not it["alive"]:
			continue
		it["t"] = float(it["t"]) + delta
		var f := clampf(float(it["t"]) / float(it["T"]), 0.0, 1.0)
		var pos: Vector3 = it["pos"]
		var y := DROP_H * (1.0 - f * f) + 0.45
		var node: Node3D = it["node"]
		node.position = pos + Vector3(0, y, 0)
		node.rotation.y += float(it["spin"]) * delta
		node.rotation.z = sin(float(it["t"]) * 5.0) * 0.4
		(it["shadow"] as Node3D).scale = Vector3.ONE * (0.3 + 0.7 * f)
		(it["ring"] as Node3D).rotation.y += delta * 2.0
		if y < 1.5:
			var best := -1
			var bd := CATCH_R
			for i in participants:
				var idx := int(i)
				var ap := (avatars[idx] as MinigameAvatar).global_position
				var d := Vector2(ap.x - pos.x, ap.z - pos.z).length()
				if d < bd:
					bd = d
					best = idx
			if best >= 0:
				_catch(it, best)
				continue
		if f >= 1.0:
			_land(it)
	var keep: Array = []
	for it in items:
		if it["alive"]:
			keep.append(it)
	items = keep


func _catch(it: Dictionary, idx: int) -> void:
	it["alive"] = false
	var av: MinigameAvatar = avatars[idx]
	var p := av.global_position + Vector3(0, 1.2, 0)
	var kind := str(it["kind"])
	if kind == "pepper":
		stun[idx] = 1.6
		av.model.play("hit", 0.05)
		anim_t[idx] = 1.6
		av.push(Vector3(Rng.range_f(-1, 1), 0, Rng.range_f(-1, 1)).normalized() * 4.0)
		Audio.sfx("explosion", 1.3, -4.0)
		Audio.sfx("wrong", 1.0, -6.0)
		Fx.spawn(arena, "smoke", p)
		Fx.spawn(arena, "lava_bubble", p)
	else:
		var pts := 3 if kind == "corn" else 1
		scores[idx] += pts
		Audio.sfx("collect" if pts == 1 else "coin_gain", Rng.range_f(0.95, 1.15))
		Fx.spawn(arena, "sparkle" if pts == 1 else "coin_burst", p)
		if anim_t[idx] <= 0.0 and pts > 1:
			av.model.play("celebrate", 0.1)
			anim_t[idx] = 0.6
	_free_item(it)


func _land(it: Dictionary) -> void:
	it["alive"] = false
	var p: Vector3 = it["pos"] + Vector3(0, 0.4, 0)
	if str(it["kind"]) == "pepper":
		Fx.spawn(arena, "smoke", p, 0.7)
		Audio.sfx("cook", 1.2, -8.0)
	else:
		Fx.spawn(arena, "landing_puff", p, 0.8)
		Audio.sfx("cook", Rng.range_f(0.9, 1.1), -10.0)
	_free_item(it)


# ------------------------------------------------------------ IA
func _ai_think(i: int, delta: float) -> void:
	var av: MinigameAvatar = avatars[i]
	var me := av.global_position
	if ai_tick(i, delta):
		var best_v := -1.0
		var target := me
		var careless := not Rng.chance(ai_accuracy(i))
		for it in items:
			if not it["alive"] or str(it["kind"]) == "pepper":
				continue
			var pos: Vector3 = it["pos"]
			var rem := float(it["T"]) - float(it["t"])
			var d := Vector2(pos.x - me.x, pos.z - me.z).length()
			var need := maxf(0.0, d - CATCH_R * 0.7) / av.speed
			if need > rem + 0.1:
				continue
			# rival mais perto reduz o interesse
			var rival := false
			for j in participants:
				if int(j) == i:
					continue
				var rp := (avatars[int(j)] as MinigameAvatar).global_position
				if Vector2(pos.x - rp.x, pos.z - rp.z).length() < d - 0.6:
					rival = true
			var v := (3.0 if str(it["kind"]) == "corn" else 1.0) / (d + 1.5) * (0.4 if rival else 1.0)
			if careless:
				v *= Rng.range_f(0.2, 1.8)
			if v > best_v:
				best_v = v
				target = pos
		if best_v < 0.0:
			target = Vector3(me.x * 0.6, 0, me.z * 0.6)
		ai_target[i] = target
	var want: Vector3 = ai_target[i] - me
	want.y = 0
	# desvia de pimentas prestes a cair
	var avoid := Vector3.ZERO
	for it in items:
		if not it["alive"] or str(it["kind"]) != "pepper":
			continue
		var pos: Vector3 = it["pos"]
		var rem := float(it["T"]) - float(it["t"])
		var d := Vector3(me.x - pos.x, 0, me.z - pos.z)
		if rem < 0.9 and d.length() < CATCH_R + 0.8:
			avoid += d.normalized() * (CATCH_R + 1.0 - d.length()) * 3.0
	if ai_level(i) == 0 and Rng.chance(0.4):
		avoid *= 0.3
	var go := want + avoid
	if go.length() < 0.25:
		ai_input[i] = {"axis": Vector2.ZERO}
		return
	var ax := dir_to_axis(go.normalized()) * clampf(go.length() * 1.5, 0.3, 1.0)
	ai_input[i] = {"axis": ax}


func _compute_placements() -> Array:
	return places_from_scores()


func score_text(i: int) -> String:
	if stun[i] > 0.0:
		return Loc.t("%d  (ardeu!)") % int(scores[i])
	return "%d" % int(scores[i])
