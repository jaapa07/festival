extends MinigameBase
## m07 Pinball do Cometa (4 livres): mesa octogonal com um gol por jogador.
## Cada jogador tem uma palheta (A) que fecha o seu gol por um instante e rebate o cometa.
## Planeta-bumper atingido: +5 para quem rebateu por ultimo. Rebatida com a palheta: +1.
## Cometa que entra no seu gol: -10 (e +10 para quem o mandou la). Novos cometas entram aos 12 s e 26 s.

const H := 8.0
const GOAL_HALF := 2.0
const BALL_R := 0.32
const FLIP_L := 3.7
const FLIP_R := 0.24
const PIVOT_U := -1.85
const PIVOT_N := 7.75
const REST_ANG := deg_to_rad(35.0)
const UP_ANG := deg_to_rad(-10.0)
const UP_TIME := 0.4
const FLIP_CD := 0.55
const SUBSTEPS := 5
const BUMPERS := [Vector2(-3.2, -3.2), Vector2(3.2, -3.2), Vector2(3.2, 3.2), Vector2(-3.2, 3.2)]
const BUMPER_R := 0.85
const OCT := [Vector2(5, 8), Vector2(8, 5), Vector2(8, -5), Vector2(5, -8), Vector2(-5, -8), Vector2(-8, -5), Vector2(-8, 5), Vector2(-5, 8)]

var walls: Array = []        # [Vector2 a, Vector2 b]
var posts: Array = []        # Vector2
var balls: Array = []        # {p, v, node, trail:[], hist:[], last:int, wait:float, alive:bool, id:int}
var flips: Array = []        # {ang, prev, up, cd, node, pivot:Vector2}
var bumper_nodes: Array = []
var elapsed := 0.0
var spawned := 0
var anim_t: Array = [0.0, 0.0, 0.0, 0.0]
var ai_plan: Array = [{}, {}, {}, {}]
var _ball_id := 0
var _comet_scene: PackedScene


func _init() -> void:
	time_limit = 45.0
	camera_pos = Vector3(0, 21.0, 19.0)
	camera_look = Vector3(0, 0, 1.2)


static func side_n(k: int) -> Vector2:
	var a := k * PI / 2.0
	return Vector2(sin(a), cos(a))


static func side_t(k: int) -> Vector2:
	var a := k * PI / 2.0
	return Vector2(cos(a), -sin(a))


func _to3(p: Vector2, y: float = 0.0) -> Vector3:
	return Vector3(p.x, y, p.y)


func _setup_scene() -> void:
	var we := make_environment(Color("#1B1F4A"), Color("#6A55A8"), Color("#2A2060"), 1.0, 0.75)
	we.environment.glow_intensity = 0.7
	var level := load_prop("res://assets/minigames/m07/m07.glb")
	Fx.ambient(arena, "sparkles", Vector3(0, 0, 0))
	_comet_scene = load("res://assets/minigames/m07/comet.glb")
	cam.position = camera_pos
	cam.look_at(camera_look)
	# geometria de colisao
	walls.clear()
	posts.clear()
	for k in OCT.size():
		var a: Vector2 = OCT[k]
		var b: Vector2 = OCT[(k + 1) % OCT.size()]
		if (absf(a.x) == 5.0 and absf(b.x) == 5.0) or (absf(a.y) == 5.0 and absf(b.y) == 5.0):
			# lado reto: divide no vao do gol
			var dir := (b - a).normalized()
			var mid := (a + b) * 0.5
			walls.append([a * 1.0225, (mid - dir * 2.25) * 1.0225])
			walls.append([(mid + dir * 2.25) * 1.0225, b * 1.0225])
		else:
			walls.append([a * 1.0225, b * 1.0225])
	for k in 4:
		for sg in [-1.0, 1.0]:
			posts.append(side_t(k) * 2.05 * sg + side_n(k) * H)
	bumper_nodes.clear()
	for k in 4:
		var bn := level.find_child("dyn_bumper_%d" % k, true, false) as Node3D
		bumper_nodes.append(bn)
	# palhetas e jogadores
	flips.clear()
	for k in 4:
		var n := side_n(k)
		var t := side_t(k)
		var pivot := t * PIVOT_U + n * PIVOT_N
		var node := Node3D.new()
		arena.add_child(node)
		node.position = _to3(pivot, 0.0)
		var model := load_prop("res://assets/minigames/m07/flipper.glb", node)
		_tint(model, "flip_paint", Game.players[k].color())
		flips.append({"ang": REST_ANG, "prev": REST_ANG, "up": 0.0, "cd": 0.0, "node": node, "pivot": pivot})
		_place_flipper(k)
		# faixa luminosa da cor do jogador no fundo do gol
		var strip := make_box(Vector3(4.2, 0.12, 0.25), _to3(n * (H + 2.35), 0.68), Game.players[k].color(), false)
		strip.rotation.y = -k * PI / 2.0
		(strip.get_child(0) as MeshInstance3D).material_override = Toon.flat(Game.players[k].color(), 0.3, 1.6)
	for i in participants:
		var idx := int(i)
		var n := side_n(idx)
		var av := spawn_avatar(idx, _to3(n * (H + 4.2), 0.0), Vector3(-n.x, 0, -n.y))
		av.frozen = true
		av.scale = Vector3.ONE * 1.7
		av.collision_layer = 0
		av.collision_mask = 0
	# cometas
	for b in balls:
		_free_ball(b)
	balls.clear()
	elapsed = 0.0
	spawned = 0
	anim_t = [0.0, 0.0, 0.0, 0.0]
	ai_plan = [{}, {}, {}, {}]
	_add_ball(0.0)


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


func _add_ball(wait: float) -> void:
	var node: Node3D = _comet_scene.instantiate()
	arena.add_child(node)
	Toon.apply(node, true, 0.3)
	var light := OmniLight3D.new()
	light.light_color = Color("#FFC24A")
	light.light_energy = 1.6
	light.omni_range = 3.5
	node.add_child(light)
	var trail: Array = []
	for k in 6:
		var mi := MeshInstance3D.new()
		var sm := SphereMesh.new()
		sm.radius = BALL_R * (0.85 - k * 0.12)
		sm.height = sm.radius * 2.0
		mi.mesh = sm
		mi.material_override = Toon.flat(Color("#FFB23F").lerp(Color("#FF5A8A"), k / 6.0), 0.3, 2.2)
		arena.add_child(mi)
		trail.append(mi)
	_ball_id += 1
	var b := {"p": Vector2.ZERO, "v": Vector2.ZERO, "node": node, "trail": trail, "hist": [], "last": -1, "wait": wait, "alive": true, "id": _ball_id, "launched": false}
	node.position = Vector3(0, BALL_R, 0)
	balls.append(b)
	spawned += 1


func _free_ball(b: Dictionary) -> void:
	if is_instance_valid(b["node"]):
		(b["node"] as Node).queue_free()
	for t in b["trail"]:
		if is_instance_valid(t):
			(t as Node).queue_free()


func _launch(b: Dictionary) -> void:
	# direcao aleatoria evitando apontar direto para um gol
	var a := Rng.range_f(0.0, TAU)
	for _k in 8:
		var m := fmod(a, PI / 2.0)
		if absf(m - PI / 4.0) < PI / 4.0 - 0.25:
			break
		a = Rng.range_f(0.0, TAU)
	b["p"] = Vector2.ZERO
	b["v"] = Vector2(cos(a), sin(a)) * 7.5
	b["launched"] = true
	b["hist"] = []
	Audio.sfx("whoosh", Rng.range_f(0.9, 1.1))
	Fx.spawn(arena, "sparkle", Vector3(0, 0.5, 0))


func _on_play_start() -> void:
	for b in balls:
		if not b["launched"]:
			b["wait"] = 0.3


func _place_flipper(k: int) -> void:
	var f: Dictionary = flips[k]
	var d := side_t(k) * cos(float(f["ang"])) + side_n(k) * sin(float(f["ang"]))
	(f["node"] as Node3D).rotation.y = atan2(-d.y, d.x)


func _flip_dir(k: int, ang: float) -> Vector2:
	return side_t(k) * cos(ang) + side_n(k) * sin(ang)


func _play_process(delta: float) -> void:
	elapsed += delta
	if (spawned == 1 and elapsed > 12.0) or (spawned == 2 and elapsed > 26.0):
		_add_ball(0.6)
		Audio.sfx("magic")
	# entrada das palhetas
	for i in participants:
		var k := int(i)
		var f: Dictionary = flips[k]
		f["cd"] = maxf(0.0, float(f["cd"]) - delta)
		f["up"] = maxf(0.0, float(f["up"]) - delta)
		if just(k, "a") and float(f["cd"]) <= 0.0:
			f["up"] = UP_TIME
			f["cd"] = FLIP_CD
			Audio.sfx("flip", Rng.range_f(0.95, 1.1), -3.0)
			var av: MinigameAvatar = avatars.get(k)
			if av:
				av.model.play("hit", 0.05, 1.6)
				anim_t[k] = 0.35
		anim_t[k] = maxf(0.0, float(anim_t[k]) - delta)
		if float(anim_t[k]) <= 0.0 and avatars.has(k):
			var av2: MinigameAvatar = avatars[k]
			if av2.model.current != "idle":
				av2.model.play("idle")
	# fisica com sub-passos
	var dt := delta / SUBSTEPS
	for _s in SUBSTEPS:
		for k in 4:
			var f: Dictionary = flips[k]
			f["prev"] = f["ang"]
			var target := UP_ANG if float(f["up"]) > 0.0 else REST_ANG
			var spd := deg_to_rad(1100.0) if target < float(f["ang"]) else deg_to_rad(420.0)
			f["ang"] = move_toward(float(f["ang"]), target, spd * dt)
		for b in balls:
			_step_ball(b, dt)
		_ball_vs_ball()
	for k in 4:
		_place_flipper(k)
	# visual dos cometas
	for b in balls:
		_update_ball_visual(b, delta)
	var keep: Array = []
	for b in balls:
		if b["alive"]:
			keep.append(b)
	balls = keep


func _step_ball(b: Dictionary, dt: float) -> void:
	if not b["alive"]:
		return
	if not b["launched"]:
		b["wait"] = float(b["wait"]) - dt
		if float(b["wait"]) <= 0.0 and (phase == Phase.PLAY or phase == Phase.PRACTICE):
			_launch(b)
		return
	var p: Vector2 = b["p"]
	var v: Vector2 = b["v"]
	var sp := v.length()
	if sp > 8.0:
		v = v.normalized() * maxf(8.0, sp - 2.5 * dt)
	elif sp < 5.0:
		v = v.normalized() * 5.0 if sp > 0.01 else Vector2(1, 0) * 5.0
	p += v * dt
	# paredes
	for w in walls:
		var a: Vector2 = w[0]
		var c: Vector2 = w[1]
		var q := Geometry2D.get_closest_point_to_segment(p, a, c)
		var d := p - q
		var rr := BALL_R + 0.18
		if d.length() < rr and d.length() > 0.0001:
			var nrm := d.normalized()
			p = q + nrm * rr
			if v.dot(nrm) < 0.0:
				v = v - 2.0 * v.dot(nrm) * nrm
				_wall_ping(p)
	for q in posts:
		var d: Vector2 = p - q
		var rr := BALL_R + 0.25
		if d.length() < rr and d.length() > 0.0001:
			var nrm := d.normalized()
			p = q + nrm * rr
			if v.dot(nrm) < 0.0:
				v = v - 2.0 * v.dot(nrm) * nrm
				_wall_ping(p)
	for k in BUMPERS.size():
		var q: Vector2 = BUMPERS[k]
		var d: Vector2 = p - q
		var rr := BALL_R + BUMPER_R
		if d.length() < rr and d.length() > 0.0001:
			var nrm := d.normalized()
			p = q + nrm * rr
			if v.dot(nrm) < 0.0:
				v = v - 2.0 * v.dot(nrm) * nrm
				v = v.normalized() * maxf(v.length() * 1.1, 11.0)
				_bumper_hit(k, int(b["last"]))
	# palhetas
	for k in 4:
		var f: Dictionary = flips[k]
		var piv: Vector2 = f["pivot"]
		var ang := float(f["ang"])
		var dir := _flip_dir(k, ang)
		var tip := piv + dir * FLIP_L
		var q := Geometry2D.get_closest_point_to_segment(p, piv, tip)
		var d := p - q
		var rr := BALL_R + FLIP_R
		if d.length() < rr and d.length() > 0.0001:
			var nrm := d.normalized()
			var s := (q - piv).length()
			var w := (ang - float(f["prev"])) / dt
			var dprime := side_t(k) * -sin(ang) + side_n(k) * cos(ang)
			var vc := dprime * w * s
			var rel := v - vc
			p = q + nrm * rr
			if rel.dot(nrm) < 0.0:
				v = rel - 1.8 * rel.dot(nrm) * nrm + vc
				if v.length() > 16.0:
					v = v.normalized() * 16.0
				var active := float(f["up"]) > 0.0
				if int(b["last"]) != k or active:
					if active and k in participants:
						scores[k] += 1
					b["last"] = k
					Audio.sfx("boing", 1.3, -6.0)
	# gols
	for k in 4:
		var n := side_n(k)
		var t := side_t(k)
		if p.dot(n) > H + 0.15 and absf(p.dot(t)) < GOAL_HALF + 0.1:
			_goal(b, k, p)
			return
	# seguranca: se escapou da mesa, recoloca
	if absf(p.x) > H + 1.0 or absf(p.y) > H + 1.0:
		p = Vector2.ZERO
	b["p"] = p
	b["v"] = v


func _wall_ping(p: Vector2) -> void:
	Audio.sfx("tick", Rng.range_f(0.9, 1.2), -10.0)


func _bumper_hit(k: int, last: int) -> void:
	Audio.sfx("boing", Rng.range_f(0.9, 1.1))
	var bn: Node3D = bumper_nodes[k] if k < bumper_nodes.size() else null
	if bn:
		Fx.squash(bn, 0.3, 0.3)
		Fx.spawn(arena, "sparkle", bn.global_position + Vector3(0, 1.0, 0))
	if last >= 0 and last in participants:
		scores[last] += 5


func _goal(b: Dictionary, k: int, p: Vector2) -> void:
	b["alive"] = false
	var last := int(b["last"])
	var pos := _to3(p, 0.5)
	_free_ball(b)
	Fx.spawn(arena, "firework", pos, 0.8)
	Audio.sfx("explosion", 1.0, -4.0)
	if k in participants:
		scores[k] -= 10
		Audio.sfx("buzzer", 1.0, -4.0)
		var av: MinigameAvatar = avatars.get(k)
		if av:
			av.model.play("sad", 0.1)
			anim_t[k] = 1.2
	if last >= 0 and last != k and last in participants:
		scores[last] += 10
		var av2: MinigameAvatar = avatars.get(last)
		if av2:
			av2.model.play("celebrate", 0.1)
			anim_t[last] = 1.2
		Audio.sfx("cheer", 1.0, -6.0)
	# novo cometa no ninho
	_add_ball(1.1)
	spawned -= 1


func _ball_vs_ball() -> void:
	for x in balls.size():
		for y in range(x + 1, balls.size()):
			var a: Dictionary = balls[x]
			var c: Dictionary = balls[y]
			if not (a["alive"] and c["alive"] and a["launched"] and c["launched"]):
				continue
			var d: Vector2 = c["p"] - a["p"]
			if d.length() < BALL_R * 2.0 and d.length() > 0.0001:
				var nrm := d.normalized()
				var ov := BALL_R * 2.0 - d.length()
				a["p"] = (a["p"] as Vector2) - nrm * ov * 0.5
				c["p"] = (c["p"] as Vector2) + nrm * ov * 0.5
				var va: Vector2 = a["v"]
				var vb: Vector2 = c["v"]
				var rel := (va - vb).dot(nrm)
				if rel > 0.0:
					a["v"] = va - nrm * rel
					c["v"] = vb + nrm * rel
					Audio.sfx("tick", 0.7, -6.0)


func _update_ball_visual(b: Dictionary, delta: float) -> void:
	if not b["alive"]:
		return
	var node: Node3D = b["node"]
	var p: Vector2 = b["p"]
	var y := BALL_R
	if not b["launched"]:
		y = BALL_R + 0.25 + sin(float(b["wait"]) * 12.0) * 0.08
	node.position = _to3(p, y)
	var v: Vector2 = b["v"]
	node.rotate_y(delta * 6.0)
	if v.length() > 0.1:
		node.rotate(Vector3(v.y, 0, -v.x).normalized(), v.length() * delta / BALL_R)
	var hist: Array = b["hist"]
	hist.push_front(node.position)
	if hist.size() > 14:
		hist.resize(14)
	var trail: Array = b["trail"]
	for k in trail.size():
		var mi: MeshInstance3D = trail[k]
		var hi := mini(hist.size() - 1, (k + 1) * 2)
		mi.position = hist[hi] if b["launched"] else node.position
		mi.visible = b["launched"]


# ------------------------------------------------------------ IA
func _ai_think(i: int, delta: float) -> void:
	ai_input[i] = {"a": false}
	var n := side_n(i)
	var t := side_t(i)
	var plan: Dictionary = ai_plan[i]
	# ameaca mais urgente
	var best_t := 99.0
	var best_id := -1
	for b in balls:
		if not (b["alive"] and b["launched"]):
			continue
		var p: Vector2 = b["p"]
		var v: Vector2 = b["v"]
		var vn := v.dot(n)
		if vn < 0.8:
			continue
		var th := (H - 0.3 - p.dot(n)) / vn
		if th < -0.1 or th > 1.4:
			continue
		var u := (p + v * maxf(th, 0.0)).dot(t)
		if absf(u) > GOAL_HALF + 1.0:
			continue
		if th < best_t:
			best_t = th
			best_id = int(b["id"])
	if best_id < 0:
		if not plan.is_empty() and float(plan.get("age", 0.0)) > 1.0:
			ai_plan[i] = {}
		elif not plan.is_empty():
			plan["age"] = float(plan.get("age", 0.0)) + delta
		return
	if plan.is_empty() or int(plan["id"]) != best_id:
		var ok := Rng.chance(ai_accuracy(i))
		var press_at := Rng.range_f(0.06, 0.24) if ok else (Rng.range_f(0.55, 0.95) if Rng.chance(0.6) else -1.0)
		plan = {"id": best_id, "at": press_at, "done": false, "age": 0.0}
		ai_plan[i] = plan
	plan["age"] = 0.0
	if not plan["done"] and float(plan["at"]) > 0.0 and best_t <= float(plan["at"]):
		plan["done"] = true
		ai_input[i] = {"a": true}


func _compute_placements() -> Array:
	return places_from_scores()


func score_text(i: int) -> String:
	return Loc.t("%d pts") % int(scores[i])
