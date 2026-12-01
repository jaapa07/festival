extends MinigameBase
## m02 Ponte de Espuma (4 livres): plataformas hexagonais de espuma afundam 1,2 s depois de pisadas.
## Cair na agua elimina. Ultimo em pe vence; quem cair no mesmo instante empata.
## Estados da plataforma: 0 firme, 1 pisada (tremendo), 2 afundada, 3 subindo de volta.
## Na primeira metade a espuma volta a subir (6 s); depois disso nao volta mais e, a partir de 30 s,
## a lagoa engole plataformas livres sozinha para garantir o fim.

const Kit = preload("res://scripts/minigames/games/mkit_festa.gd")
const SINK_DELAY := 1.2
const REGROW := 6.0
const TILE_R := 0.86
const SUNK_Y := -2.6
const FALL_Y := -1.0

var tiles: Array = []          # {node, base, state(0 firme,1 pisada,2 afundada), t, body, shape, mat, col}
var floats: Array = []         # posicoes das boias de espectador
var anims: Array = []
var elim_time: Array = [-1.0, -1.0, -1.0, -1.0]
var elim_order: Array = []
var game_t := 0.0
var auto_t := 0.0
var ai_target: Array = [-1, -1, -1, -1]
var ai_jump_plan: Array = [0, 0, 0, 0]     # 0 sem decisao, 1 pular certo, 2 pular atrasado, 3 desistir
var ai_late: Array = [0.0, 0.0, 0.0, 0.0]


func _init() -> void:
	time_limit = 60.0
	camera_pos = Vector3(0, 12.5, 10.5)
	camera_look = Vector3(0, 0, 0.7)


func _setup_scene() -> void:
	var we := make_environment(Color("#5F98FF"), Color("#FFD6E8"), Color("#4FC8E8"), 1.0, 0.45)
	Kit.tint_env(we, Color("#FFE0EE"), 0.003)
	var level := load_prop("res://assets/minigames/m02/m02.glb")
	Kit.apply_water(level, Color("#1E96D0"), Color("#5FD0F0"))
	anims = Kit.collect_anims(level)
	tiles.clear()
	floats.clear()
	for n in level.find_children("dyn_hex_*", "Node3D", true, false):
		var nd := n as Node3D
		var body := StaticBody3D.new()
		var cs := CollisionShape3D.new()
		var sh := CylinderShape3D.new()
		sh.radius = TILE_R
		sh.height = 0.8
		cs.shape = sh
		cs.position.y = -0.4
		body.add_child(cs)
		nd.add_child(body)
		var mats := _own_mats(nd)
		var cols: Array = []
		for m in mats:
			cols.append((m as StandardMaterial3D).albedo_color)
		tiles.append({"node": nd, "base": nd.position, "state": 0, "t": 0.0, "shape": cs, "mats": mats, "cols": cols})
	for n in level.find_children("dyn_float_*", "Node3D", true, false):
		floats.append((n as Node3D).global_position)
	floats.sort_custom(func(a: Vector3, b: Vector3) -> bool: return a.z < b.z or (a.z == b.z and a.x < b.x))
	var starts := [Vector3(-2.0, 0, -1.6), Vector3(2.0, 0, -1.6), Vector3(-2.0, 0, 1.8), Vector3(2.0, 0, 1.8)]
	for i in participants:
		var idx := int(i)
		var tp: Vector3 = tiles[_nearest_tile(starts[idx % 4], false)]["base"]
		var av := spawn_avatar(idx, tp + Vector3(0, 0.15, 0), Vector3(-tp.x, 0, -tp.z))
		av.speed = 5.6
	elim_time = [-1.0, -1.0, -1.0, -1.0]
	elim_order = []
	game_t = 0.0
	auto_t = 0.0
	ai_target = [-1, -1, -1, -1]
	ai_jump_plan = [0, 0, 0, 0]
	ai_late = [0.0, 0.0, 0.0, 0.0]
	scores = [0.0, 0.0, 0.0, 0.0]


# ------------------------------------------------------------ plataformas
func _own_mats(n: Node) -> Array:
	var out: Array = []
	for mi_n in Kit.meshes(n):
		var mi := mi_n as MeshInstance3D
		if mi.mesh == null:
			continue
		for s in mi.mesh.get_surface_count():
			var m := mi.get_active_material(s)
			if m is StandardMaterial3D:
				var sm := (m as StandardMaterial3D).duplicate() as StandardMaterial3D
				mi.set_surface_override_material(s, sm)
				out.append(sm)
	return out


## Escurece a espuma encharcada (f 0..1) como aviso de que vai afundar.
func _tint(td: Dictionary, f: float) -> void:
	var mats: Array = td["mats"]
	var cols: Array = td["cols"]
	for k in mats.size():
		(mats[k] as StandardMaterial3D).albedo_color = (cols[k] as Color).lerp(Color("#6A5A8A"), f)


func _nearest_tile(p: Vector3, only_solid: bool) -> int:
	var best := -1
	var bd := 1e9
	for k in tiles.size():
		var td: Dictionary = tiles[k]
		if only_solid and int(td["state"]) >= 2:
			continue
		var b: Vector3 = td["base"]
		var d := Vector2(b.x - p.x, b.z - p.z).length_squared()
		if d < bd:
			bd = d
			best = k
	return best


func _solid_at(p: Vector3) -> bool:
	# celula de Voronoi da grade hexagonal: o ponto esta sobre a plataforma mais proxima
	var k := _nearest_tile(p, false)
	if k < 0 or int(tiles[k]["state"]) >= 2:
		return false
	var b: Vector3 = tiles[k]["base"]
	return Vector2(b.x - p.x, b.z - p.z).length() < 0.86


func _step(k: int) -> void:
	var td: Dictionary = tiles[k]
	if int(td["state"]) != 0:
		return
	td["state"] = 1
	td["t"] = 0.0
	var nd: Node3D = td["node"]
	Fx.spawn(arena, "landing_puff", nd.global_position + Vector3(0, 0.1, 0), 0.7)
	Audio.sfx("boing", randf_range(1.2, 1.5), -10.0)


func _sink(k: int) -> void:
	var td: Dictionary = tiles[k]
	td["state"] = 2
	td["t"] = 0.0
	var cs: CollisionShape3D = td["shape"]
	cs.set_deferred("disabled", true)
	var nd: Node3D = td["node"]
	var base: Vector3 = td["base"]
	var tw := nd.create_tween()
	tw.tween_property(nd, "position:y", base.y + SUNK_Y, 0.55).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	nd.rotation = Vector3.ZERO
	Fx.spawn(arena, "splash", Vector3(base.x, -0.6, base.z), 0.8)
	Audio.sfx("bubble", randf_range(0.85, 1.15), -6.0)


func _regrow(k: int) -> void:
	var td: Dictionary = tiles[k]
	td["state"] = 3   # subindo: ainda sem colisao
	td["t"] = 0.0
	var nd: Node3D = td["node"]
	var base: Vector3 = td["base"]
	_tint(td, 0.0)
	var tw := nd.create_tween()
	tw.tween_property(nd, "position:y", base.y, 0.5).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_callback(func() -> void:
		(td["shape"] as CollisionShape3D).disabled = false
		td["state"] = 0)
	Audio.sfx("pop", randf_range(0.9, 1.2), -8.0)


func _regrow_allowed() -> bool:
	return practice or time_left > time_limit * 0.5


func _update_tiles(delta: float) -> void:
	for k in tiles.size():
		var td: Dictionary = tiles[k]
		var st := int(td["state"])
		var nd: Node3D = td["node"]
		if st == 1:
			td["t"] = float(td["t"]) + delta
			var f := clampf(float(td["t"]) / SINK_DELAY, 0.0, 1.0)
			var base: Vector3 = td["base"]
			# tremor crescente e afunda um pouco
			nd.position.y = base.y - f * 0.03
			nd.rotation = Vector3(sin(game_t * 40.0 + k) * 0.025 * f, 0, cos(game_t * 37.0 + k) * 0.025 * f)
			_tint(td, f * 0.75)
			if float(td["t"]) >= SINK_DELAY:
				_sink(k)
		elif st == 2:
			td["t"] = float(td["t"]) + delta
			if float(td["t"]) >= REGROW and _regrow_allowed():
				var occupied := false
				for i in participants:
					var av: MinigameAvatar = avatars.get(int(i))
					if av and not eliminated[int(i)] and Vector2(av.global_position.x - nd.position.x, av.global_position.z - nd.position.z).length() < TILE_R + 0.4:
						occupied = true
				if not occupied:
					_regrow(k)


# ------------------------------------------------------------ jogo
func _play_process(delta: float) -> void:
	game_t += delta
	Kit.tick_anims(anims, game_t, delta)
	_update_tiles(delta)
	# depois de 30 s a lagoa engole plataformas livres sozinha
	if not practice and time_limit - time_left > 30.0:
		auto_t -= delta
		if auto_t <= 0.0:
			auto_t = maxf(0.45, 1.4 - (time_limit - time_left - 30.0) * 0.05)
			var free: Array = []
			for k in tiles.size():
				if int(tiles[k]["state"]) == 0:
					free.append(k)
			if not free.is_empty():
				_step(int(Rng.pick(free)))
	var alive := 0
	for i in participants:
		var idx := int(i)
		var av: MinigameAvatar = avatars[idx]
		if eliminated[idx]:
			continue
		alive += 1
		if just(idx, "a"):
			av.try_jump()
		av.drive(move_dir(idx), delta)
		if av.is_on_floor():
			var k := _nearest_tile(av.global_position, true)
			if k >= 0:
				var b: Vector3 = tiles[k]["base"]
				if Vector2(b.x - av.global_position.x, b.z - av.global_position.z).length() < TILE_R + 0.1:
					_step(k)
		if not practice:
			scores[idx] = time_limit - time_left
		if av.global_position.y < FALL_Y:
			_fall(idx)
	if phase == Phase.PLAY and alive <= 1 and participants.size() > 1:
		end_game()


func _fall(i: int) -> void:
	var av: MinigameAvatar = avatars[i]
	Fx.spawn(arena, "splash", Vector3(av.global_position.x, -0.6, av.global_position.z), 1.3)
	Audio.sfx("splash", randf_range(0.9, 1.1))
	if practice:
		# no treino volta para uma plataforma firme
		var k := _nearest_tile(Vector3.ZERO, true)
		for kk in tiles.size():
			if int(tiles[kk]["state"]) == 0:
				k = kk
				break
		av.velocity = Vector3.ZERO
		av.global_position = (tiles[k]["base"] as Vector3) + Vector3(0, 0.6, 0)
		return
	eliminated[i] = true
	elim_time[i] = game_t
	elim_order.append(i)
	av.frozen = true
	av.auto_anim = false
	av.velocity = Vector3.ZERO
	av.collision_layer = 0
	av.collision_mask = 0
	av.set_marker_visible(false)
	av.model.play("hit")
	var spot: Vector3 = floats[mini(elim_order.size() - 1, floats.size() - 1)] if not floats.is_empty() else Vector3(0, -0.5, 9)
	var tw := av.create_tween()
	tw.tween_interval(0.5)
	tw.tween_property(av, "global_position", spot + Vector3(0, -0.15, 0), 0.6).set_trans(Tween.TRANS_SINE)
	tw.tween_callback(func() -> void:
		av.model.play("sad")
		av.face(Vector3(0, 0, 1)))
	for j in participants:
		var o := int(j)
		if o != i and not eliminated[o]:
			(avatars[o] as MinigameAvatar).model.play_once("wave", "idle")


func _compute_placements() -> Array:
	var out := [0, 0, 0, 0]
	for i in participants:
		var idx := int(i)
		if not eliminated[idx]:
			out[idx] = 1
			continue
		var later := 0
		for j in participants:
			var o := int(j)
			if o != idx and (not eliminated[o] or float(elim_time[o]) > float(elim_time[idx]) + 0.001):
				later += 1
		out[idx] = later + 1
	return out


func score_text(i: int) -> String:
	if eliminated[i]:
		return Loc.t("Caiu!")
	return Loc.t("De pé  %ds") % int(scores[i])


# ------------------------------------------------------------ IA
func _choose_target(i: int) -> int:
	var av: MinigameAvatar = avatars[i]
	var p := av.global_position
	var acc := ai_accuracy(i)
	var best := -1
	var bs := -1e9
	for k in tiles.size():
		var td: Dictionary = tiles[k]
		var st := int(td["state"])
		if st >= 2 or (st == 1 and float(td["t"]) > 0.5):
			continue
		var b: Vector3 = td["base"]
		var d := Vector2(b.x - p.x, b.z - p.z).length()
		if d < 0.9 or d > 6.5:
			continue
		var s := -absf(d - 1.8) * 0.6 - Vector2(b.x, b.z).length() * 0.32 - (3.0 if st == 1 else 0.0)
		# vizinhos firmes = area segura
		var nb := 0
		for k2 in tiles.size():
			var t2: Dictionary = tiles[k2]
			if int(t2["state"]) == 0 and k2 != k and (t2["base"] as Vector3).distance_to(b) < 1.8:
				nb += 1
		s += nb * 0.25
		for j in participants:
			var o := int(j)
			if o != i and not eliminated[o]:
				var od := (avatars[o] as MinigameAvatar).global_position.distance_to(b)
				s -= 1.2 / maxf(0.5, od)
				if int(ai_target[o]) == k:
					s -= 1.0
		if _path_has_hole(p, b):
			s -= 1.2
		s += randf_range(-1.0, 1.0) * (1.0 - acc) * 3.0
		if s > bs:
			bs = s
			best = k
	if best < 0:
		# sem opcao boa: a plataforma firme mais proxima
		best = _nearest_tile(p + Vector3(randf_range(-0.5, 0.5), 0, randf_range(-0.5, 0.5)) * (1.0 - acc), true)
	return best


func _path_has_hole(a: Vector3, b: Vector3) -> bool:
	var d := Vector3(b.x - a.x, 0, b.z - a.z)
	var n := int(d.length() / 0.45)
	for s in range(1, n):
		if not _solid_at(a + d * (float(s) / n)):
			return true
	return false


func _ai_think(i: int, delta: float) -> void:
	var av: MinigameAvatar = avatars[i]
	var p := av.global_position
	var acc := ai_accuracy(i)
	var tgt := int(ai_target[i])
	var need_new := tgt < 0 or int(tiles[tgt]["state"]) >= 2 or (int(tiles[tgt]["state"]) == 1 and float(tiles[tgt]["t"]) > 0.7)
	if tgt >= 0 and Vector2((tiles[tgt]["base"] as Vector3).x - p.x, (tiles[tgt]["base"] as Vector3).z - p.z).length() < 0.45:
		need_new = true
	# economiza espuma: fica na plataforma atual ate ela comecar a ceder
	if need_new and av.is_on_floor():
		var cur := _nearest_tile(p, true)
		if cur >= 0 and int(tiles[cur]["state"]) == 1 and float(tiles[cur]["t"]) < 0.25 + 0.35 * acc:
			ai_input[i] = {"axis": Vector2.ZERO, "a": false}
			ai_tick(i, delta)
			return
	if ai_tick(i, delta) and need_new:
		ai_target[i] = _choose_target(i)
		ai_jump_plan[i] = 0
		tgt = int(ai_target[i])
	if tgt < 0:
		ai_input[i] = {"axis": Vector2.ZERO, "a": false}
		return
	var b: Vector3 = tiles[tgt]["base"]
	var to := Vector3(b.x - p.x, 0, b.z - p.z)
	var dir := to.normalized() * clampf(to.length() / 0.8, 0.35, 1.0)
	if not av.is_on_floor():
		# no ar: dosa a velocidade para pousar no centro do alvo
		var h := maxf(0.0, p.y - b.y)
		var vy := av.velocity.y
		var t_land := (vy + sqrt(maxf(0.0, vy * vy + 2.0 * av.gravity * h))) / av.gravity
		var want := to.length() / maxf(0.12, t_land)
		dir = to.normalized() * clampf(want / av.speed, 0.0, 1.0)
	if int(tiles[tgt]["state"]) >= 2:
		dir = Vector3.ZERO   # o alvo afundou: freia ate decidir de novo
	var jump := false
	var hole_at := -1.0
	if to.length() > 0.5:
		for dd in [0.35, 0.6, 0.85, 1.1]:
			if dd < to.length() and not _solid_at(p + to.normalized() * dd):
				hole_at = dd
				break
	if av.is_on_floor() and hole_at > 0.0 and hole_at <= 0.6:
		if int(ai_jump_plan[i]) == 0:
			var r := randf()
			var err := (1.0 - acc) * 0.5
			ai_jump_plan[i] = 1 if r > err else (2 if r > err * 0.5 else 3)
			ai_late[i] = 0.0
		match int(ai_jump_plan[i]):
			1:
				jump = true
			2:
				ai_late[i] = float(ai_late[i]) + delta
				jump = float(ai_late[i]) > 0.25
			3:
				dir = Vector3.ZERO
				ai_target[i] = -1
	elif av.is_on_floor() and hole_at < 0.0:
		ai_jump_plan[i] = 0
	var was_a := bool(ai_input[i].get("a", false))
	ai_input[i] = {"axis": dir_to_axis(dir) * dir.length(), "a": jump and not was_a}
