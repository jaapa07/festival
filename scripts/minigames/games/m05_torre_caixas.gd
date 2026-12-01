extends MinigameBase
## m05 Torre de Caixas (4 livres): a garra do guindaste balanca sobre o pilar de cada jogador.
## A solta a caixa (fisica RigidBody3D). Conta a altura da caixa parada mais alta sobre o pilar;
## caixas que caem no mar somem. A torre mais alta e estavel no fim do tempo vence (empate em 0,1 m).

const Kit = preload("res://scripts/minigames/games/mkit_festa.gd")
const LANES := [-6.6, -2.2, 2.2, 6.6]
const BEAM_Y := 11.35
const AMP := 1.45
const CARRY := 0.3          # fracao da velocidade da garra herdada pela caixa
const HOLD_GAP := 1.3
const BOX_TYPES := [
	{"path": "res://assets/minigames/m05/caixa_a.glb", "size": Vector3(1.2, 0.6, 1.2)},
	{"path": "res://assets/minigames/m05/caixa_b.glb", "size": Vector3(1.0, 0.7, 1.0)},
	{"path": "res://assets/minigames/m05/caixa_c.glb", "size": Vector3(1.4, 0.5, 1.0)},
]

var box_scenes: Array = []
var box_seq: Array = []           # tipos sorteados (mesma ordem para todos)
var trolleys: Array = [null, null, null, null]
var hooks: Array = [null, null, null, null]
var ropes: Array = [null, null, null, null]
var held: Array = [null, null, null, null]       # Node3D da caixa pendurada
var held_type: Array = [0, 0, 0, 0]
var drops: Array = [0, 0, 0, 0]
var cooldown: Array = [0.0, 0.0, 0.0, 0.0]
var phase_s: Array = [0.0, 0.0, 0.0, 0.0]
var hook_x: Array = [0.0, 0.0, 0.0, 0.0]
var hook_vx: Array = [0.0, 0.0, 0.0, 0.0]
var hold_y: Array = [2.4, 2.4, 2.4, 2.4]
var bodies: Array = [[], [], [], []]   # {body, size, still, age}
var heights: Array = [0.0, 0.0, 0.0, 0.0]
var top_x: Array = [0.0, 0.0, 0.0, 0.0]
var best_h: Array = [0.0, 0.0, 0.0, 0.0]
var height_labels: Array = [null, null, null, null]
var phys_mat: PhysicsMaterial
var anims: Array = []
var game_t := 0.0
var cam_h := 0.0
var ai_plan: Array = [-1.0, -1.0, -1.0, -1.0]


func _init() -> void:
	time_limit = 40.0
	camera_pos = Vector3(0, 4.4, 14.5)
	camera_look = Vector3(0, 2.4, 0)


func _setup_scene() -> void:
	var we := make_environment(Color("#5A70D8"), Color("#FFC090"), Color("#2E9CC8"), 1.0, 0.45)
	Kit.tint_env(we, Color("#FFD9C0"), 0.005)
	var level := load_prop("res://assets/minigames/m05/m05.glb")
	Kit.apply_water(level, Color("#2E9CC8"), Color("#7FE0F0"))
	anims = Kit.collect_anims(level)
	box_scenes.clear()
	for bt in BOX_TYPES:
		box_scenes.append(load(str(bt["path"])))
	phys_mat = PhysicsMaterial.new()
	phys_mat.friction = 1.0
	phys_mat.bounce = 0.0
	box_seq.clear()
	for k in 80:
		box_seq.append(Rng.range_i(0, 2))
	# pilares (colisao)
	for k in 4:
		var sb := StaticBody3D.new()
		sb.physics_material_override = phys_mat
		var cs := CollisionShape3D.new()
		var bs := BoxShape3D.new()
		bs.size = Vector3(2.7, 0.4, 2.7)
		cs.shape = bs
		cs.position = Vector3(float(LANES[k]), -0.2, 0)
		sb.add_child(cs)
		var cs2 := CollisionShape3D.new()
		var cy := CylinderShape3D.new()
		cy.radius = 1.0
		cy.height = 6.0
		cs2.shape = cy
		cs2.position = Vector3(float(LANES[k]), -3.4, 0)
		sb.add_child(cs2)
		arena.add_child(sb)
	trolleys = [null, null, null, null]
	hooks = [null, null, null, null]
	for n in level.find_children("dyn_trolley_*", "Node3D", true, false):
		trolleys[int(String(n.name).get_slice("_", 2))] = n
	for n in level.find_children("dyn_hook_*", "Node3D", true, false):
		hooks[int(String(n.name).get_slice("_", 2))] = n
	ropes = [null, null, null, null]
	held = [null, null, null, null]
	held_type = [0, 0, 0, 0]
	drops = [0, 0, 0, 0]
	cooldown = [0.0, 0.0, 0.0, 0.0]
	bodies = [[], [], [], []]
	heights = [0.0, 0.0, 0.0, 0.0]
	best_h = [0.0, 0.0, 0.0, 0.0]
	top_x = [0.0, 0.0, 0.0, 0.0]
	hold_y = [2.4, 2.4, 2.4, 2.4]
	ai_plan = [-1.0, -1.0, -1.0, -1.0]
	height_labels = [null, null, null, null]
	game_t = 0.0
	cam_h = 0.0
	for i in participants:
		var idx := int(i)
		var lx: float = LANES[idx]
		top_x[idx] = lx
		phase_s[idx] = idx * 1.3
		var rope := MeshInstance3D.new()
		var cm := CylinderMesh.new()
		cm.top_radius = 0.035
		cm.bottom_radius = 0.035
		cm.height = 1.0
		cm.radial_segments = 8
		rope.mesh = cm
		rope.material_override = Toon.flat(Color("#3A3550"), 0.5)
		arena.add_child(rope)
		ropes[idx] = rope
		var lbl := Kit.label3d("0,0 m", 64, Game.players[idx].color().lightened(0.35))
		lbl.position = Vector3(lx, 1.25, 0.2)
		arena.add_child(lbl)
		height_labels[idx] = lbl
		var av := spawn_avatar(idx, Vector3(lx - 0.25, 0.05, 2.3), Vector3(0, 0, -1))
		av.model.play("idle")
		_new_box(idx)
	_update_hooks(0.0)


func _new_box(i: int) -> void:
	var t := int(box_seq[drops[i] % box_seq.size()])
	held_type[i] = t
	var n: Node3D = (box_scenes[t] as PackedScene).instantiate()
	arena.add_child(n)
	Toon.apply(n, true, 0.3)
	held[i] = n
	n.scale = Vector3.ONE * 0.2
	var tw := n.create_tween()
	tw.tween_property(n, "scale", Vector3.ONE, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func _box_size(t: int) -> Vector3:
	return BOX_TYPES[t]["size"]


func _update_hooks(delta: float) -> void:
	for i in participants:
		var idx := int(i)
		var lx: float = LANES[idx]
		var omega := 1.55 + minf(drops[idx], 14) * 0.07
		phase_s[idx] = float(phase_s[idx]) + omega * delta
		hook_x[idx] = lx + sin(phase_s[idx]) * AMP
		hook_vx[idx] = cos(phase_s[idx]) * AMP * omega
		var want_y := maxf(0.0, heights[idx]) + HOLD_GAP + _box_size(held_type[idx]).y + 0.75
		hold_y[idx] = lerpf(hold_y[idx], want_y, 1.0 - exp(-3.0 * delta)) if delta > 0.0 else want_y
		var hx: float = hook_x[idx]
		var hy: float = hold_y[idx]
		if trolleys[idx]:
			(trolleys[idx] as Node3D).position.x = hx
		if hooks[idx]:
			(hooks[idx] as Node3D).position = Vector3(hx, hy, 0)
			(hooks[idx] as Node3D).rotation.z = -hook_vx[idx] * 0.04
		var rope: MeshInstance3D = ropes[idx]
		if rope:
			var top := BEAM_Y
			rope.position = Vector3(hx, (top + hy) * 0.5, 0)
			rope.scale = Vector3(1, maxf(0.1, top - hy), 1)
		if held[idx]:
			var sz := _box_size(held_type[idx])
			(held[idx] as Node3D).position = Vector3(hx, hy - 0.72 - sz.y * 0.5, 0)


func _drop(i: int) -> void:
	var vis: Node3D = held[i]
	if vis == null or cooldown[i] > 0.0:
		return
	var sz := _box_size(held_type[i])
	var rb := RigidBody3D.new()
	rb.physics_material_override = phys_mat
	rb.mass = 1.0
	rb.continuous_cd = true
	rb.angular_damp = 2.5
	rb.linear_damp = 0.15
	# torre "de vitrine": as caixas tombam para os lados (eixo Z), mas nao giram nem escorregam para a camera
	rb.axis_lock_angular_x = true
	rb.axis_lock_angular_y = true
	rb.axis_lock_linear_z = true
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = sz
	cs.shape = bs
	rb.add_child(cs)
	arena.add_child(rb)
	rb.global_position = vis.global_position
	vis.reparent(rb, false)
	vis.position = Vector3.ZERO
	vis.rotation = Vector3.ZERO
	rb.linear_velocity = Vector3(float(hook_vx[i]) * CARRY, -0.3, 0)
	(bodies[i] as Array).append({"body": rb, "size": sz, "still": 0.0, "age": 0.0, "landed": false})
	held[i] = null
	drops[i] = int(drops[i]) + 1
	cooldown[i] = 0.85
	Audio.sfx("swoosh", randf_range(0.95, 1.1), -4.0)
	var av: MinigameAvatar = avatars[i]
	av.model.play_once("roll_dice", "idle")


# ------------------------------------------------------------ jogo
func _play_process(delta: float) -> void:
	game_t += delta
	Kit.tick_anims(anims, game_t, delta)
	_update_hooks(delta)
	for i in participants:
		var idx := int(i)
		cooldown[idx] = maxf(0.0, cooldown[idx] - delta)
		if held[idx] == null and cooldown[idx] <= 0.25:
			_new_box(idx)
		if just(idx, "a"):
			_drop(idx)
		_measure(idx, delta)
	# camera sobe com a torre mais alta
	var top := 0.0
	for i in participants:
		top = maxf(top, heights[int(i)])
	cam_h = lerpf(cam_h, top, 1.0 - exp(-1.5 * delta))
	var want := Vector3(0, 4.4 + cam_h * 0.8, 14.5 + cam_h * 0.45)
	cam.global_position = cam.global_position.lerp(want, 1.0 - exp(-3.0 * delta))
	cam.look_at(Vector3(0, 2.4 + cam_h * 0.8, 0))


func _measure(i: int, delta: float) -> void:
	var lx: float = LANES[i]
	var h := 0.0
	var tx := lx
	var list: Array = bodies[i]
	for k in range(list.size() - 1, -1, -1):
		var bd: Dictionary = list[k]
		var rb: RigidBody3D = bd["body"]
		bd["age"] = float(bd["age"]) + delta
		var off_lane := absf(rb.global_position.x - lx) > 2.0
		if rb.global_position.y < -4.2 or off_lane:
			# caiu no mar (ou saiu do pilar): some sem atrapalhar a torre vizinha
			if off_lane and rb.global_position.y >= -4.2:
				Fx.spawn(arena, "smoke", rb.global_position, 0.5)
				Audio.sfx("pop", 0.8, -6.0)
			else:
				Fx.spawn(arena, "splash", Vector3(rb.global_position.x, -4.4, rb.global_position.z), 1.0)
				Audio.sfx("splash", randf_range(0.9, 1.1), -6.0)
			rb.queue_free()
			list.remove_at(k)
			var av: MinigameAvatar = avatars[i]
			av.model.play_once("sad", "idle")
			continue
		if not bool(bd["landed"]) and (rb.get_contact_count() > 0 or rb.linear_velocity.y > -0.05) and float(bd["age"]) > 0.15:
			bd["landed"] = true
			Audio.sfx("crash" if rb.linear_velocity.length() > 4.0 else "stomp", randf_range(0.9, 1.15), -8.0)
			Fx.spawn(arena, "landing_puff", rb.global_position, 0.6)
		var calm := rb.linear_velocity.length() < 0.25 and rb.angular_velocity.length() < 0.4
		bd["still"] = float(bd["still"]) + delta if calm else 0.0
		if float(bd["still"]) > 0.35 and absf(rb.global_position.x - lx) < 2.2 and absf(rb.global_position.z) < 2.0 and rb.global_position.y > -0.3:
			var b := rb.global_transform.basis
			var sz: Vector3 = bd["size"]
			var half := 0.5 * (absf(b.x.y) * sz.x + absf(b.y.y) * sz.y + absf(b.z.y) * sz.z)
			var top := rb.global_position.y + half
			if top > h:
				h = top
				tx = rb.global_position.x
	heights[i] = h
	top_x[i] = tx
	if not practice:
		scores[i] = snappedf(h, 0.1)
	var lbl: Label3D = height_labels[i]
	if lbl:
		lbl.text = ("%.1f m" % h).replace(".", ",")
		lbl.position = lbl.position.lerp(Vector3(lx, h + 1.25, 0.2), 1.0 - exp(-6.0 * delta))
	if h > float(best_h[i]) + 0.45:
		best_h[i] = h
		if h > 1.0:
			var av: MinigameAvatar = avatars[i]
			av.model.play_once("celebrate", "idle")
			Audio.sfx("ding", 1.0 + minf(h, 8.0) * 0.05, -6.0)
			Fx.spawn(arena, "sparkle", Vector3(tx, h + 0.3, 0), 0.35)
	elif h < float(best_h[i]) - 1.0:
		best_h[i] = h
		var av2: MinigameAvatar = avatars[i]
		av2.model.play_once("hit", "idle")
		Audio.sfx("crash", 0.8, -4.0)


func score_text(i: int) -> String:
	return ("%.1f m" % float(scores[i])).replace(".", ",")


func _compute_placements() -> Array:
	return places_from_scores()


# ------------------------------------------------------------ IA
func _ai_think(i: int, delta: float) -> void:
	var press := false
	if held[i] != null and cooldown[i] <= 0.0:
		if float(ai_plan[i]) >= 0.0:
			if game_t >= float(ai_plan[i]):
				press = true
				ai_plan[i] = -1.0
		elif ai_tick(i, delta):
			# preve onde a caixa cairia se soltasse daqui a "reacao" segundos
			var acc := ai_accuracy(i)
			var r := ai_reaction(i)
			var omega := 1.55 + minf(drops[i], 14) * 0.07
			var lx: float = LANES[i]
			var fall := sqrt(2.0 * HOLD_GAP / 9.8)
			var target := lerpf(float(top_x[i]), lx, 0.35)
			# procura o proximo instante (depois do tempo de reacao) em que a caixa cairia no alvo
			var dt := r
			while dt < r + 3.0:
				var ph := float(phase_s[i]) + omega * dt
				var land := lx + sin(ph) * AMP + cos(ph) * AMP * omega * CARRY * fall * acc
				if absf(land - target) < 0.06:
					ai_plan[i] = game_t + dt + randf_range(-1.0, 1.0) * (1.0 - acc) * 0.16
					break
				dt += 0.01
	var was := bool(ai_input[i].get("a", false))
	ai_input[i] = {"axis": Vector2.ZERO, "a": press and not was}
