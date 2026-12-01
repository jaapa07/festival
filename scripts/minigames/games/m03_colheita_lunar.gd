extends MinigameBase
## m03 Colheita Lunar (4 livres): frutas lunares caem em pontos sorteados da horta.
## A perto de uma fruta = pegar (carrega 1 por vez, mais devagar); A perto do seu cesto = entregar.
## A perto de um rival carregando = derrubar a fruta dele. Fruta azul vale 1, dourada vale 3.

const Kit = preload("res://scripts/minigames/games/mkit_festa.gd")
const BOUND := Vector2(9.4, 6.6)
const PICK_R := 1.15
const DELIVER_R := 1.75
const STEAL_R := 1.0
const MAX_GROUND := 6

var fruits: Array = []        # {node, gold, carrier, t, landed}
var baskets: Array = [Vector3(-8, 0, -5.5), Vector3(8, 0, -5.5), Vector3(-8, 0, 5.5), Vector3(8, 0, 5.5)]
var basket_nodes: Array = [null, null, null, null]
var basket_labels: Array = [null, null, null, null]
var carrying: Array = [-1, -1, -1, -1]     # indice em fruits
var lock: Array = [0.0, 0.0, 0.0, 0.0]
var guard: Array = [0.0, 0.0, 0.0, 0.0]     # protecao apos ser derrubado
var spawn_t := 0.0
var game_t := 0.0
var anims: Array = []
var fruit_scene: PackedScene
var gold_scene: PackedScene
var ai_goal: Array = [{}, {}, {}, {}]


func _init() -> void:
	time_limit = 45.0
	camera_pos = Vector3(0, 14.0, 10.5)
	camera_look = Vector3(0, 0, 0.9)


func _setup_scene() -> void:
	var we := make_environment(Color("#0E1238"), Color("#4A3A8A"), Color("#0E1238"), 0.6, 0.45)
	Kit.tint_env(we, Color("#3A2E6A"), 0.008)
	var moon := DirectionalLight3D.new()
	moon.light_color = Color("#B9C8FF")
	moon.rotation_degrees = Vector3(-60, 150, 0)
	moon.light_energy = 0.45
	arena.add_child(moon)
	var level := load_prop("res://assets/minigames/m03/m03.glb")
	anims = Kit.collect_anims(level)
	fruit_scene = load("res://assets/minigames/m03/fruta.glb")
	gold_scene = load("res://assets/minigames/m03/fruta_dourada.glb")
	var floor := StaticBody3D.new()
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = Vector3(24, 0.4, 18)
	cs.shape = bs
	cs.position = Vector3(0, -0.2, 0)
	floor.add_child(cs)
	arena.add_child(floor)
	for n in level.find_children("dyn_basket_*", "Node3D", true, false):
		var k := int(String(n.name).get_slice("_", 2))
		if k >= 0 and k < 4:
			basket_nodes[k] = n
			baskets[k] = (n as Node3D).global_position
	fruits.clear()
	carrying = [-1, -1, -1, -1]
	lock = [0.0, 0.0, 0.0, 0.0]
	guard = [0.0, 0.0, 0.0, 0.0]
	ai_goal = [{}, {}, {}, {}]
	spawn_t = 0.0
	game_t = 0.0
	basket_labels = [null, null, null, null]
	for i in participants:
		var idx := int(i)
		var col: Color = Game.players[idx].color()
		var bp: Vector3 = baskets[idx]
		var ring := Kit.ring_mesh(col, 1.05, 1.3, 0.9)
		ring.scale = Vector3(1, 0.25, 1)
		ring.position = bp + Vector3(0, 0.08, 0)
		arena.add_child(ring)
		var lbl := Kit.label3d("0", 170, col.lightened(0.35))
		lbl.position = bp + Vector3(0, 2.3, 0)
		arena.add_child(lbl)
		basket_labels[idx] = lbl
		var light := OmniLight3D.new()
		light.light_color = col
		light.light_energy = 1.2
		light.omni_range = 3.0
		light.position = bp + Vector3(0, 1.2, 0)
		arena.add_child(light)
		var start := bp + Vector3(signf(-bp.x) * 1.8, 0.1, signf(-bp.z) * 0.6)
		var av := spawn_avatar(idx, start, Vector3(-bp.x, 0, -bp.z))
		av.speed = 6.0
		av.gravity = 16.0   # gravidade lunar
	# primeira leva de frutas
	for k in 4:
		_spawn_fruit(k == 3)


# ------------------------------------------------------------ frutas
func _ground_count() -> int:
	var c := 0
	for f in fruits:
		if int(f["carrier"]) < 0:
			c += 1
	return c


func _spawn_fruit(gold: bool) -> void:
	var pos := Vector3.ZERO
	for attempt in 30:
		pos = Vector3(Rng.range_f(-6.8, 6.8), 0, Rng.range_f(-4.8, 4.8))
		var ok := true
		for b in baskets:
			if Vector2((b as Vector3).x - pos.x, (b as Vector3).z - pos.z).length() < 2.6:
				ok = false
		for f in fruits:
			if ((f["node"] as Node3D).position - pos).length() < 1.6:
				ok = false
		for i in avatars:
			if (avatars[i] as MinigameAvatar).global_position.distance_to(pos) < 1.2:
				ok = false
		if ok:
			break
	var n: Node3D = (gold_scene if gold else fruit_scene).instantiate()
	arena.add_child(n)
	Toon.apply(n, true, 0.4)
	n.position = pos + Vector3(0, 7.0, 0)
	n.scale = Vector3.ONE * (1.9 if gold else 1.55)
	var fd := {"node": n, "gold": gold, "carrier": -1, "t": Rng.range_f(0, 6), "landed": false, "base": pos}
	fruits.append(fd)
	var tw := n.create_tween()
	tw.tween_property(n, "position:y", 0.0, 0.55).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.tween_callback(func() -> void:
		fd["landed"] = true
		Fx.spawn(arena, "sparkle", pos + Vector3(0, 0.4, 0), 0.35)
		Fx.squash(n, 0.3, 0.3))
	Audio.sfx("crystal_appear" if gold else "pop", randf_range(0.95, 1.15), -6.0)


func _nearest_fruit(p: Vector3, max_d: float) -> int:
	var best := -1
	var bd := max_d
	for k in fruits.size():
		var f: Dictionary = fruits[k]
		if int(f["carrier"]) >= 0 or not bool(f["landed"]):
			continue
		var d := Vector2((f["node"] as Node3D).position.x - p.x, (f["node"] as Node3D).position.z - p.z).length()
		if d < bd:
			bd = d
			best = k
	return best


func _drop_fruit(i: int, toward: Vector3) -> void:
	var k := int(carrying[i])
	if k < 0:
		return
	carrying[i] = -1
	var f: Dictionary = fruits[k]
	f["carrier"] = -1
	f["landed"] = false
	var n: Node3D = f["node"]
	var av: MinigameAvatar = avatars[i]
	var land := av.global_position + toward.normalized() * 1.6
	land.x = clampf(land.x, -BOUND.x + 0.5, BOUND.x - 0.5)
	land.z = clampf(land.z, -BOUND.y + 0.5, BOUND.y - 0.5)
	land.y = 0
	f["base"] = land
	var tw := n.create_tween()
	tw.tween_property(n, "position", Vector3((n.position.x + land.x) * 0.5, 2.6, (n.position.z + land.z) * 0.5), 0.22).set_ease(Tween.EASE_OUT)
	tw.tween_property(n, "position", land, 0.25).set_ease(Tween.EASE_IN)
	tw.tween_callback(func() -> void: f["landed"] = true)


func _deliver(i: int) -> void:
	var k := int(carrying[i])
	carrying[i] = -1
	var f: Dictionary = fruits[k]
	var n: Node3D = f["node"]
	fruits.remove_at(k)
	for j in 4:
		if int(carrying[j]) > k:
			carrying[j] = int(carrying[j]) - 1
	var pts := 3 if bool(f["gold"]) else 1
	if not practice:
		scores[i] += pts
	var bp: Vector3 = baskets[i]
	var tw := n.create_tween()
	tw.tween_property(n, "position", bp + Vector3(0, 1.6, 0), 0.18)
	tw.tween_property(n, "position", bp + Vector3(0, 0.5, 0), 0.15)
	tw.parallel().tween_property(n, "scale", Vector3.ONE * 0.3, 0.15)
	tw.tween_callback(n.queue_free)
	Fx.spawn(arena, "coin_burst" if pts > 1 else "sparkle", bp + Vector3(0, 1.0, 0), 0.5)
	Audio.sfx("coin_gain" if pts > 1 else "collect", randf_range(0.95, 1.1))
	if basket_nodes[i]:
		Fx.squash(basket_nodes[i], 0.2, 0.35)
	var lbl: Label3D = basket_labels[i]
	if lbl:
		lbl.text = str(int(scores[i]))
		Fx.squash(lbl, 0.35, 0.3)
	var av: MinigameAvatar = avatars[i]
	lock[i] = 0.5
	av.auto_anim = false
	av.model.play("celebrate")
	if not practice:
		Kit.popup(arena, "+%d" % pts, bp + Vector3(0, 2.8, 0), Color("#FFE94A") if pts > 1 else Color("#9DF3FF"), 90)


# ------------------------------------------------------------ jogo
func _play_process(delta: float) -> void:
	game_t += delta
	Kit.tick_anims(anims, game_t, delta)
	spawn_t -= delta
	if spawn_t <= 0.0 and _ground_count() < MAX_GROUND:
		spawn_t = Rng.range_f(0.7, 1.3)
		_spawn_fruit(Rng.chance(0.16))
	# frutas no chao balancam; carregadas seguem a cabeca
	for f in fruits:
		var n: Node3D = f["node"]
		f["t"] = float(f["t"]) + delta
		var c := int(f["carrier"])
		if c >= 0:
			var av: MinigameAvatar = avatars[c]
			n.position = n.position.lerp(av.global_position + Vector3(0, 1.45 + sin(game_t * 6.0) * 0.05, 0), 1.0 - exp(-20.0 * delta))
			n.rotation.y += delta * 2.0
		elif bool(f["landed"]):
			var b: Vector3 = f["base"]
			n.position = b + Vector3(0, 0.08 + absf(sin(float(f["t"]) * 2.2)) * 0.15, 0)
			n.rotation.y += delta * 1.2
	for i in participants:
		var idx := int(i)
		var av: MinigameAvatar = avatars[idx]
		guard[idx] = maxf(0.0, guard[idx] - delta)
		if lock[idx] > 0.0:
			lock[idx] -= delta
			av.drive(Vector3.ZERO, delta)
			if lock[idx] <= 0.0:
				av.auto_anim = true
			continue
		var spd := 4.7 if int(carrying[idx]) >= 0 else 6.0
		av.drive(move_dir(idx), delta, spd)
		var p := av.global_position
		if absf(p.x) > BOUND.x or absf(p.z) > BOUND.y:
			av.global_position = Vector3(clampf(p.x, -BOUND.x, BOUND.x), p.y, clampf(p.z, -BOUND.y, BOUND.y))
		if just(idx, "a"):
			_action(idx)


func _action(i: int) -> void:
	var av: MinigameAvatar = avatars[i]
	var p := av.global_position
	if int(carrying[i]) >= 0:
		var bp: Vector3 = baskets[i]
		if Vector2(bp.x - p.x, bp.z - p.z).length() < DELIVER_R:
			_deliver(i)
		else:
			Audio.sfx("ui_cancel", 1.2, -12.0)
		return
	# derrubar a fruta de um rival
	for j in participants:
		var o := int(j)
		if o != i and int(carrying[o]) >= 0 and guard[o] <= 0.0:
			var oa: MinigameAvatar = avatars[o]
			if oa.global_position.distance_to(p) < STEAL_R:
				_drop_fruit(o, oa.global_position - p)
				guard[o] = 1.5
				lock[o] = 0.45
				oa.auto_anim = false
				oa.model.play("hit")
				oa.push((oa.global_position - p).normalized() * 6.0)
				Audio.sfx("bonk", randf_range(0.9, 1.1))
				Fx.spawn(arena, "sparkle", oa.global_position + Vector3(0, 1.2, 0), 0.4)
				return
	var k := _nearest_fruit(p, PICK_R)
	if k >= 0:
		carrying[i] = k
		fruits[k]["carrier"] = i
		Audio.sfx("item_get", randf_range(1.0, 1.15), -4.0)
		Fx.spawn(arena, "sparkle", (fruits[k]["node"] as Node3D).position + Vector3(0, 0.4, 0), 0.3)
	else:
		Audio.sfx("swoosh", 1.3, -12.0)


func score_text(i: int) -> String:
	var s := Loc.t("%d pts") % int(scores[i])
	if int(carrying[i]) >= 0:
		s += "  +fruta"
	return s


func _compute_placements() -> Array:
	return places_from_scores()


# ------------------------------------------------------------ IA
func _ai_think(i: int, delta: float) -> void:
	var av: MinigameAvatar = avatars[i]
	var p := av.global_position
	var acc := ai_accuracy(i)
	var g: Dictionary = ai_goal[i]
	if ai_tick(i, delta):
		g = {}
		if int(carrying[i]) >= 0:
			g = {"kind": "basket", "pos": baskets[i]}
		else:
			# derrubar rival proximo (so os mais espertos arriscam)
			for j in participants:
				var o := int(j)
				if o != i and int(carrying[o]) >= 0 and guard[o] <= 0.0:
					var oa: MinigameAvatar = avatars[o]
					if oa.global_position.distance_to(p) < 2.6 and randf() < acc * 0.55:
						g = {"kind": "rival", "who": o}
			if g.is_empty():
				var best := -1
				var bs := -1e9
				for k in fruits.size():
					var f: Dictionary = fruits[k]
					if int(f["carrier"]) >= 0:
						continue
					var fp: Vector3 = f["base"]
					var d := Vector2(fp.x - p.x, fp.z - p.z).length()
					var val := 3.0 if bool(f["gold"]) else 1.0
					var home := Vector2(fp.x - (baskets[i] as Vector3).x, fp.z - (baskets[i] as Vector3).z).length()
					var s := val / (d + home * 0.45 + 1.0)
					for j in participants:
						var o2 := int(j)
						if o2 != i and int(carrying[o2]) < 0:
							var od := (avatars[o2] as MinigameAvatar).global_position.distance_to(fp)
							if od < d * 0.75:
								s *= 0.45
					s *= 1.0 + randf_range(-1.0, 1.0) * (1.0 - acc) * 1.4
					if s > bs:
						bs = s
						best = k
				if best >= 0:
					g = {"kind": "fruit", "k": best, "node": fruits[best]["node"]}
		g["wobble"] = Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)) * (1.0 - acc) * 0.9
		ai_goal[i] = g
	var target := p
	var reach := 0.0
	match str(g.get("kind", "")):
		"basket":
			target = baskets[i]
			reach = DELIVER_R * 0.7
		"rival":
			var o3 := int(g["who"])
			target = (avatars[o3] as MinigameAvatar).global_position
			reach = STEAL_R * 0.8
			if int(carrying[o3]) < 0 or int(carrying[i]) >= 0:
				g["kind"] = ""
		"fruit":
			var fn: Node3D = g["node"]
			if not is_instance_valid(fn):
				g["kind"] = ""
			else:
				var kk := -1
				for k in fruits.size():
					if fruits[k]["node"] == fn:
						kk = k
				if kk < 0 or int(fruits[kk]["carrier"]) >= 0:
					g["kind"] = ""
				else:
					target = fruits[kk]["base"]
					reach = PICK_R * 0.75
	var to := Vector3(target.x - p.x, 0, target.z - p.z)
	var dir := Vector3.ZERO
	if str(g.get("kind", "")) != "" and to.length() > reach * 0.6:
		dir = (to.normalized() + (g.get("wobble", Vector3.ZERO) as Vector3)).normalized()
	var want_a := str(g.get("kind", "")) != "" and to.length() < reach
	var was_a := bool(ai_input[i].get("a", false))
	ai_input[i] = {"axis": dir_to_axis(dir) * dir.length(), "a": want_a and not was_a}
