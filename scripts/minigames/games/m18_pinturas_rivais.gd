extends MinigameBase
## m18 Pinturas Rivais (2x2): andar pinta o ladrilho com a cor da equipe. Parceiros proximos (1,2 a 4 m)
## esticam um CORDAO DE TINTA entre si que pinta tudo por onde passa (varrer o piso lado a lado rende muito).
## Pisar na propria cor acelera; na cor rival, atrasa. Baldes magicos pintam uma area em volta.
## No fim, a equipe com mais ladrilhos vence (empate se igual).

const Kit := preload("res://scripts/minigames/games/duo_kit.gd")

const COLS := 14
const ROWS := 10
const TS := 1.2
const X0 := -7.8
const Z0 := -5.4
const TILE_Y := 0.41
const ROPE_MIN := 1.2
const ROPE_MAX := 4.0

var tiles: Array = []      # MeshInstance3D por indice
var tile_nodes: Array = []
var owner_of: Array = []
var counts: Array = [0, 0]
var mats: Array = []
var ropes: Array = []      # MeshInstance3D por equipe
var bucket: Node3D
var bucket_cell := Vector2i(-1, -1)
var bucket_t := 0.0
var paint_sfx_t := 0.0
var ai_target: Array = [Vector3.ZERO, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO]
var _t := 0.0


func _init() -> void:
	time_limit = 40.0
	camera_pos = Vector3(0, 15.5, 11.0)
	camera_look = Vector3(0, 0, 0.4)


func _setup_scene() -> void:
	_t = 0.0
	counts = [0, 0]
	bucket = null
	bucket_cell = Vector2i(-1, -1)
	bucket_t = 4.0
	paint_sfx_t = 0.0
	make_environment(Color("#5FB8FF"), Color("#D8F2FF"), Color("#8FD06A"), 1.2, 0.7)
	var level := load_prop("res://assets/minigames/m18/m18.glb")
	mats = [Toon.flat(team_color(0), 0.5, 0.04), Toon.flat(team_color(1), 0.5, 0.04)]
	for m in mats:
		(m as StandardMaterial3D).next_pass = Toon.outline_material()
	tiles.clear()
	tile_nodes.clear()
	owner_of.clear()
	for r in ROWS:
		for c in COLS:
			var n := level.find_child("dyn_tile_%d_%d" % [r, c], true, false) as Node3D
			var mi: MeshInstance3D = null
			if n is MeshInstance3D:
				mi = n as MeshInstance3D
			elif n:
				var f := n.find_children("*", "MeshInstance3D", true, false)
				if not f.is_empty():
					mi = f[0] as MeshInstance3D
			tiles.append(mi)
			tile_nodes.append(n)
			owner_of.append(-1)
	var floor := StaticBody3D.new()
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = Vector3(COLS * TS + 1, 0.4, ROWS * TS + 1)
	cs.shape = bs
	cs.position = Vector3(0, TILE_Y - 0.2, 0)
	floor.add_child(cs)
	arena.add_child(floor)
	ropes.clear()
	for t in 2:
		var mi := MeshInstance3D.new()
		var cm := CylinderMesh.new()
		cm.top_radius = 0.07
		cm.bottom_radius = 0.07
		cm.height = 1.0
		mi.mesh = cm
		mi.material_override = Kit.emissive(team_color(t).lightened(0.2), 1.6)
		mi.visible = false
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		arena.add_child(mi)
		ropes.append(mi)
	var slot := {0: 0, 1: 0}
	for i in participants:
		var t := int(teams[int(i)])
		var k: int = slot[t]
		slot[t] = k + 1
		var x := -7.2 if t == 0 else 7.2
		var av := spawn_avatar(int(i), Vector3(x, TILE_Y + 0.05, -2.4 + k * 4.8), Vector3(-x, 0, 0))
		av.speed = 5.0
		ai_target[int(i)] = av.global_position


func _cell_of(p: Vector3) -> Vector2i:
	return Vector2i(roundi((p.x - X0) / TS), roundi((p.z - Z0) / TS))


func _cell_pos(c: Vector2i) -> Vector3:
	return Vector3(X0 + c.x * TS, TILE_Y, Z0 + c.y * TS)


func _valid(c: Vector2i) -> bool:
	return c.x >= 0 and c.x < COLS and c.y >= 0 and c.y < ROWS


func _paint(c: Vector2i, t: int, quiet: bool = false) -> bool:
	if not _valid(c):
		return false
	var idx := c.y * COLS + c.x
	var prev := int(owner_of[idx])
	if prev == t:
		return false
	if prev >= 0:
		counts[prev] = int(counts[prev]) - 1
	owner_of[idx] = t
	counts[t] = int(counts[t]) + 1
	var mi: MeshInstance3D = tiles[idx]
	if mi:
		mi.material_override = mats[t]
	var n: Node3D = tile_nodes[idx]
	if n and not Game.reduce_motion():
		var base_y := TILE_Y
		var tw := n.create_tween()
		tw.tween_property(n, "position:y", base_y + 0.12, 0.06)
		tw.tween_property(n, "position:y", base_y, 0.18).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)
	if not quiet and paint_sfx_t <= 0.0:
		paint_sfx_t = 0.09
		Audio.sfx("paint", Rng.range_f(0.9, 1.2), -9.0)
	return true


func _play_process(delta: float) -> void:
	_t += delta
	paint_sfx_t -= delta
	for i in participants:
		var idx := int(i)
		var av: MinigameAvatar = avatars[idx]
		var t := int(teams[idx])
		var c := _cell_of(av.global_position)
		var spd := 5.0
		if _valid(c):
			var o := int(owner_of[c.y * COLS + c.x])
			spd = 5.6 if o == t else (4.2 if o >= 0 else 5.0)
		av.drive(move_dir(idx), delta, spd)
		var p := av.global_position
		p.x = clampf(p.x, X0 - 0.5, -X0 + 0.5)
		p.z = clampf(p.z, Z0 - 0.5, -Z0 + 0.5)
		av.global_position = p
		_paint(_cell_of(p), t)
	# cordao de tinta entre os parceiros
	for t in 2:
		var mem: Array = []
		for i in participants:
			if int(teams[int(i)]) == t:
				mem.append(int(i))
		var rope: MeshInstance3D = ropes[t]
		rope.visible = false
		if mem.size() < 2:
			continue
		var a: Vector3 = (avatars[mem[0]] as MinigameAvatar).global_position
		var b: Vector3 = (avatars[mem[1]] as MinigameAvatar).global_position
		var d := a.distance_to(b)
		if d < ROPE_MIN or d > ROPE_MAX:
			continue
		rope.visible = true
		var mid := (a + b) * 0.5 + Vector3(0, 0.55, 0)
		rope.global_position = mid
		var dir := (b - a).normalized()
		rope.global_transform.basis = Basis(Quaternion(Vector3.UP, dir)) * Basis.from_scale(Vector3(1, d, 1))
		var steps := int(d / 0.4) + 1
		for k in steps + 1:
			_paint(_cell_of(a.lerp(b, float(k) / steps)), t, true)
	# balde magico
	bucket_t -= delta
	if bucket == null and bucket_t <= 0.0:
		_spawn_bucket()
	if bucket:
		bucket.position.y = TILE_Y + 0.35 + sin(_t * 3.0) * 0.12
		bucket.rotation.y += delta * 2.0
		for i in participants:
			var av2: MinigameAvatar = avatars[int(i)]
			var bp := bucket.global_position
			if Vector2(av2.global_position.x - bp.x, av2.global_position.z - bp.z).length() < 0.85:
				_bucket_splash(int(i))
				break
	for t in 2:
		for i in participants:
			if int(teams[int(i)]) == t:
				scores[int(i)] = float(counts[t])


func _spawn_bucket() -> void:
	var c := Vector2i(Rng.range_i(2, COLS - 3), Rng.range_i(1, ROWS - 2))
	bucket_cell = c
	bucket = load_prop("res://assets/minigames/m18/m18_bucket.glb")
	bucket.position = _cell_pos(c) + Vector3(0, 0.35, 0)
	bucket.scale = Vector3.ONE * 0.1
	var tw := bucket.create_tween()
	tw.tween_property(bucket, "scale", Vector3.ONE * 1.3, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	Fx.spawn(arena, "sparkle", bucket.position + Vector3(0, 0.5, 0))
	Audio.sfx("crystal_appear", 1.2, -6.0)


func _bucket_splash(i: int) -> void:
	var t := int(teams[i])
	var c := bucket_cell
	var n := 0
	for dr in range(-2, 3):
		for dc in range(-2, 3):
			if absi(dr) + absi(dc) <= 2 and _paint(c + Vector2i(dc, dr), t, true):
				n += 1
	var p := bucket.global_position
	bucket.queue_free()
	bucket = null
	bucket_t = 5.5
	Audio.sfx("paint", 0.8)
	Audio.sfx("magic", 1.0, -4.0)
	Fx.spawn(arena, "confetti", p + Vector3(0, 0.6, 0), 0.5)
	Fx.spawn(arena, "splash", p, 1.4)
	Kit.popup(arena, Loc.t("SPLASH! +%d") % n, p + Vector3(0, 1.8, 0), team_color(t).lightened(0.3), 64)
	Kit.shake(cam, 0.15)
	(avatars[i] as MinigameAvatar).model.play_once("celebrate", "run")


# ------------------------------------------------------------ IA
func _ai_think(i: int, delta: float) -> void:
	var av: MinigameAvatar = avatars[i]
	if ai_tick(i, delta):
		var t := int(teams[i])
		var mate := -1
		for j in teammates(i):
			mate = j
		var mate_pos: Vector3 = (avatars[mate] as MinigameAvatar).global_position if mate >= 0 else Vector3.ZERO
		var mate_tgt: Vector3 = ai_target[mate] if mate >= 0 and is_ai(mate) else mate_pos
		var best := av.global_position
		var best_s := -1e9
		# balde perto vale a corrida
		if bucket and av.global_position.distance_to(bucket.global_position) < 6.0:
			best = bucket.global_position
			best_s = 1e9
		else:
			for k in 22:
				var c := Vector2i(randi_range(0, COLS - 1), randi_range(0, ROWS - 1))
				var o := int(owner_of[c.y * COLS + c.x])
				if o == t:
					continue
				var p := _cell_pos(c)
				var s := (3.0 if o >= 0 else 2.0) - av.global_position.distance_to(p) * 0.45
				# area: vizinhos nao pintados pela equipe
				for dc in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
					var q: Vector2i = c + dc
					if _valid(q) and int(owner_of[q.y * COLS + q.x]) != t:
						s += 0.4
				# cooperacao: nao disputar o mesmo canto do parceiro, mas ficar a distancia do cordao
				if mate >= 0:
					var dm := p.distance_to(mate_tgt)
					if dm < 2.0:
						s -= 3.0
					elif dm < ROPE_MAX:
						s += 0.8
				if s > best_s:
					best_s = s
					best = p
		ai_target[i] = best
	var to: Vector3 = ai_target[i] - av.global_position
	to.y = 0
	var ax := Vector2.ZERO
	if to.length() > 0.3:
		ax = dir_to_axis(to)
		if randf() > ai_accuracy(i) + 0.05:
			ax = ax.rotated(randf_range(-0.9, 0.9))
	ai_input[i] = {"axis": ax}


# ------------------------------------------------------------ resultado
func _compute_placements() -> Array:
	if int(counts[0]) == int(counts[1]):
		return team_places(-1)
	return team_places(0 if int(counts[0]) > int(counts[1]) else 1)


func score_text(i: int) -> String:
	var t := clampi(int(teams[i]), 0, 1)
	var total := float(COLS * ROWS)
	return Loc.t("Área %d%% x %d%%") % [int(round(int(counts[t]) / total * 100.0)), int(round(int(counts[1 - t]) / total * 100.0))]
