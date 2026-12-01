extends MinigameBase
## m09 Labirinto Inclinado (4 livres): cada jogador inclina a propria bandeja com o analogico
## para rolar a bolinha ate o buraco dourado. Buracos vermelhos devolvem a bolinha a curva anterior.
## Ordem de chegada define o resultado; quem nao chegar e classificado pelo progresso no caminho.

const MAZE := ["###########",
	"#S.......O#",
	"########.##",
	"#O.......##",
	"##.########",
	"##.......O#",
	"########.##",
	"#O.......##",
	"##.########",
	"##.......G#",
	"###########"]
const CELL := 0.45
const BALL_R := 0.17
const BOARDS_X := [-9.3, -3.1, 3.1, 9.3]
const BOARD_Y := 1.3
const MAX_TILT := deg_to_rad(11.0)
const ACC := 7.5
const MAX_SPEED := 3.6
const SUBSTEPS := 4

var dist: Dictionary = {}      # Vector2i(r,c) -> passos ate o objetivo
var start_cell := Vector2i.ZERO
var goal_cell := Vector2i.ZERO
var holes: Array = []
var max_dist := 1
var boards: Array = []         # {node, ball, p:Vector2, v:Vector2, tilt:Vector2, falling:float, check:Vector2i, done:bool, sink:float}
var anim_t: Array = [0.0, 0.0, 0.0, 0.0]
var ai_noise: Array = [Vector2.ZERO, Vector2.ZERO, Vector2.ZERO, Vector2.ZERO]


func _init() -> void:
	time_limit = 50.0
	camera_pos = Vector3(0, 15.0, 10.0)
	camera_look = Vector3(0, 0.6, -0.9)


func _setup_scene() -> void:
	make_environment(Color("#6FC0FF"), Color("#D8F2FF"), Color("#8FD06A"), 1.0, 0.42)
	load_prop("res://assets/minigames/m09/m09.glb")
	Fx.ambient(arena, "sparkles", Vector3(0, 0, -2))
	cam.position = camera_pos
	cam.look_at(camera_look)
	_build_grid()
	var maze_scene: PackedScene = load("res://assets/minigames/m09/maze.glb")
	var marble_scene: PackedScene = load("res://assets/minigames/m09/marble.glb")
	boards.clear()
	for k in 4:
		var node := Node3D.new()
		arena.add_child(node)
		node.position = Vector3(BOARDS_X[k], BOARD_Y, 0)
		var tray: Node3D = maze_scene.instantiate()
		node.add_child(tray)
		Toon.apply(tray, true, 0.25)
		var ball: Node3D = marble_scene.instantiate()
		node.add_child(ball)
		Toon.apply(ball, true, 0.5)
		var col: Color = Game.players[k].color()
		_tint(ball, "marble_paint", col)
		var p := _cell_center(start_cell)
		ball.position = Vector3(p.x, BALL_R, p.y)
		boards.append({"node": node, "ball": ball, "p": p, "v": Vector2.ZERO, "tilt": Vector2.ZERO, "falling": 0.0, "check": start_cell, "done": false, "sink": 0.0, "best": 0.0})
	anim_t = [0.0, 0.0, 0.0, 0.0]
	for i in participants:
		var idx := int(i)
		var av := spawn_avatar(idx, Vector3(BOARDS_X[idx], 1.1, -3.45), Vector3(0, 0, 1))
		av.frozen = true
		av.scale = Vector3.ONE * 1.7
		av.collision_layer = 0
		av.collision_mask = 0
		scores[idx] = 0.0


func _tint(root: Node, key: String, col: Color) -> void:
	for n in root.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		for s in mi.mesh.get_surface_count():
			var src := mi.mesh.surface_get_material(s)
			if src and key in src.resource_name:
				var m := mi.get_active_material(s)
				if m is StandardMaterial3D:
					var d := (m as StandardMaterial3D).duplicate() as StandardMaterial3D
					d.albedo_color = col
					mi.set_surface_override_material(s, d)


func _build_grid() -> void:
	holes.clear()
	dist.clear()
	for r in MAZE.size():
		var row: String = MAZE[r]
		for c in row.length():
			var ch := row[c]
			if ch == "S":
				start_cell = Vector2i(r, c)
			elif ch == "G":
				goal_cell = Vector2i(r, c)
			elif ch == "O":
				holes.append(Vector2i(r, c))
	var q: Array = [goal_cell]
	dist[goal_cell] = 0
	while not q.is_empty():
		var cur: Vector2i = q.pop_front()
		for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var nx: Vector2i = cur + d
			if _is_wall(nx) or _ch(nx) == "O" or dist.has(nx):
				continue
			dist[nx] = int(dist[cur]) + 1
			q.append(nx)
	max_dist = maxi(1, int(dist.get(start_cell, 1)))


func _ch(cell: Vector2i) -> String:
	if cell.x < 0 or cell.x >= MAZE.size():
		return "#"
	var row: String = MAZE[cell.x]
	if cell.y < 0 or cell.y >= row.length():
		return "#"
	return row[cell.y]


func _is_wall(cell: Vector2i) -> bool:
	return _ch(cell) == "#"


func _cell_center(cell: Vector2i) -> Vector2:
	return Vector2((cell.y - 5) * CELL, (cell.x - 5) * CELL)


func _cell_of(p: Vector2) -> Vector2i:
	return Vector2i(int(round(p.y / CELL + 5.0)), int(round(p.x / CELL + 5.0)))


func _play_process(delta: float) -> void:
	for k in 4:
		var b: Dictionary = boards[k]
		var inside := k in participants
		var ax := axis(k) if inside and not b["done"] and float(b["falling"]) <= 0.0 else Vector2.ZERO
		var tilt: Vector2 = b["tilt"]
		tilt = tilt.move_toward(ax.limit_length(1.0), 5.0 * delta)
		b["tilt"] = tilt
		var node: Node3D = b["node"]
		node.rotation.x = tilt.y * MAX_TILT
		node.rotation.z = -tilt.x * MAX_TILT
		var ball: Node3D = b["ball"]
		if b["done"]:
			b["sink"] = minf(1.0, float(b["sink"]) + delta * 2.0)
			ball.position.y = BALL_R - float(b["sink"]) * 0.4
			continue
		if float(b["falling"]) > 0.0:
			b["falling"] = float(b["falling"]) - delta
			ball.position.y = maxf(-0.6, ball.position.y - delta * 1.5)
			if float(b["falling"]) <= 0.0:
				var cp := _cell_center(b["check"])
				b["p"] = cp
				b["v"] = Vector2.ZERO
				ball.position = Vector3(cp.x, BALL_R, cp.y)
				Fx.spawn(arena, "landing_puff", ball.global_position, 0.5)
				Audio.sfx("pop", 1.2, -6.0)
			continue
		_step_ball(k, b, tilt, delta)
		# animacoes dos jogadores
		if inside and avatars.has(k):
			anim_t[k] = maxf(0.0, anim_t[k] - delta)
			var av: MinigameAvatar = avatars[k]
			if anim_t[k] <= 0.0:
				var want := "walk" if tilt.length() > 0.3 else "idle"
				if av.model.current != want:
					av.model.play(want, 0.2, 0.6)
				av.model.rotation.y = lerp_angle(av.model.rotation.y, PI - tilt.x * 0.5, 4.0 * delta)
	var all_done := true
	for i in participants:
		if not (int(i) in finish_order):
			all_done = false
	if all_done and phase == Phase.PLAY:
		end_game()


func _step_ball(k: int, b: Dictionary, tilt: Vector2, delta: float) -> void:
	var p: Vector2 = b["p"]
	var v: Vector2 = b["v"]
	var dt := delta / SUBSTEPS
	var bumped := false
	for _s in SUBSTEPS:
		v += tilt * ACC * dt
		v *= maxf(0.0, 1.0 - 0.9 * dt)
		if v.length() > MAX_SPEED:
			v = v.normalized() * MAX_SPEED
		p += v * dt
		var cell := _cell_of(p)
		for dr in [-1, 0, 1]:
			for dc in [-1, 0, 1]:
				var nc := cell + Vector2i(dr, dc)
				if not _is_wall(nc):
					continue
				var cc := _cell_center(nc)
				var q := Vector2(clampf(p.x, cc.x - CELL * 0.5, cc.x + CELL * 0.5), clampf(p.y, cc.y - CELL * 0.5, cc.y + CELL * 0.5))
				var d := p - q
				if d.length() < BALL_R and d.length() > 0.00001:
					var nrm := d.normalized()
					p = q + nrm * BALL_R
					var vn := v.dot(nrm)
					if vn < 0.0:
						v -= nrm * vn * 1.4
						if vn < -1.2:
							bumped = true
	b["p"] = p
	b["v"] = v
	var ball: Node3D = b["ball"]
	ball.position = Vector3(p.x, BALL_R, p.y)
	if v.length() > 0.01:
		ball.rotate(Vector3(v.y, 0, -v.x).normalized(), v.length() * delta / BALL_R)
	if bumped:
		Audio.sfx("tick", Rng.range_f(0.8, 1.2), -8.0)
	var cell := _cell_of(p)
	# checkpoint: ultima celula de caminho visitada mais perto do objetivo
	if dist.has(cell) and int(dist[cell]) < int(dist.get(b["check"], 999)):
		b["check"] = cell
	if dist.has(cell):
		var prog := 100.0 * (1.0 - float(dist[cell]) / float(max_dist))
		if k in participants and prog > float(scores[k]):
			scores[k] = floorf(prog)
	var ch := _ch(cell)
	var center := _cell_center(cell)
	if ch == "O" and p.distance_to(center) < 0.15:
		b["falling"] = 0.9
		b["v"] = Vector2.ZERO
		b["p"] = center
		ball.position = Vector3(center.x, BALL_R, center.y)
		Audio.sfx("slide", 0.8, -4.0)
		if k in participants and avatars.has(k):
			var av: MinigameAvatar = avatars[k]
			av.model.play("sad", 0.1)
			anim_t[k] = 1.0
	elif ch == "G" and p.distance_to(center) < 0.17:
		b["done"] = true
		b["p"] = center
		ball.position = Vector3(center.x, BALL_R, center.y)
		if k in participants and not (k in finish_order) and phase != Phase.FINISH:
			finish_order.append(k)
			scores[k] = 100.0
			Audio.sfx("fanfare_short" if finish_order.size() == 1 else "ding")
			Fx.spawn(arena, "confetti", ball.global_position + Vector3(0, 0.5, 0), 0.6)
			if avatars.has(k):
				var av2: MinigameAvatar = avatars[k]
				av2.model.play("celebrate", 0.1)
				anim_t[k] = 999.0


# ------------------------------------------------------------ IA
func _ai_think(i: int, delta: float) -> void:
	var b: Dictionary = boards[i]
	if b["done"] or float(b["falling"]) > 0.0:
		ai_input[i] = {"axis": Vector2.ZERO}
		return
	var lvl := ai_level(i)
	if ai_tick(i, delta):
		var mag := (1.0 - ai_accuracy(i)) * 1.1
		ai_noise[i] = Vector2(Rng.range_f(-mag, mag), Rng.range_f(-mag, mag))
	var p: Vector2 = b["p"]
	var v: Vector2 = b["v"]
	var cell := _cell_of(p)
	if not dist.has(cell):
		cell = b["check"]
	var d0 := int(dist.get(cell, 0))
	# proxima celula do caminho
	var nxt := cell
	for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
		var nc: Vector2i = cell + d
		if dist.has(nc) and int(dist[nc]) == d0 - 1:
			nxt = nc
	var dir_cell := nxt - cell
	# quantas celulas retas ate a proxima curva
	var straight := 0
	var probe := nxt
	while straight < 6:
		var nn := probe + dir_cell
		if dist.has(nn) and int(dist[nn]) == int(dist.get(probe, 0)) - 1:
			straight += 1
			probe = nn
		else:
			break
	var target := _cell_center(nxt)
	var to := target - p
	var top_speed: float = [1.15, 1.6, 2.1][clampi(lvl, 0, 2)]
	var spd := clampf(0.55 + straight * 0.45, 0.55, top_speed)
	var want_v := Vector2(dir_cell.y, dir_cell.x) * spd
	# corrige o desvio lateral em relacao ao centro do corredor
	var lateral := to - Vector2(dir_cell.y, dir_cell.x) * to.dot(Vector2(dir_cell.y, dir_cell.x))
	want_v += lateral * 3.0
	if nxt == cell:
		want_v = to * 2.0
	var gain: float = [1.4, 2.0, 2.6][clampi(lvl, 0, 2)]
	var nz: Vector2 = ai_noise[i]
	var ax := ((want_v - v) * gain + nz).limit_length(1.0)
	ai_input[i] = {"axis": ax}


func _compute_placements() -> Array:
	return places_from_finish()


func score_text(i: int) -> String:
	if i in finish_order:
		return Loc.t("%s lugar!") % Loc.ordinal(finish_order.find(i) + 1)
	return "%d%%" % int(scores[i])
