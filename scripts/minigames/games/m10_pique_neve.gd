extends MinigameBase
## m10 Pique-Neve (4 livres): arena de gelo escorregadio. Analogico acelera (pouco atrito),
## A faz uma investida que empurra forte quem estiver no caminho. Quem sai da pista cai no lago.
## Aos 22 s o anel externo racha e a pista encolhe. Ultimo(s) em pe vence(m); quem caiu junto empata.

const R_BIG := 8.0
const R_SMALL := 5.8
const SHRINK_AT := 22.0
const ACCEL := 10.0
const MAX_RUN := 6.2
const DRAG := 0.8
const DASH_V := 7.5
const DASH_CD := 1.3
const BODY_R := 0.45

var R := R_BIG
var vel: Array = []
var dash_t: Array = [0.0, 0.0, 0.0, 0.0]
var dash_cd: Array = [0.0, 0.0, 0.0, 0.0]
var falling: Array = [false, false, false, false]
var fall_y: Array = [0.0, 0.0, 0.0, 0.0]
var last_touch: Array = [-1, -1, -1, -1]
var touch_t: Array = [0.0, 0.0, 0.0, 0.0]
var elim_order: Array = []
var elim_time: Array = [0.0, 0.0, 0.0, 0.0]
var ring: Array = []
var ring_base: Array = []
var elapsed := 0.0
var shrunk := false
var anim_t: Array = [0.0, 0.0, 0.0, 0.0]
var ai_target: Array = [-1, -1, -1, -1]


func _init() -> void:
	time_limit = 45.0
	camera_pos = Vector3(0, 13.5, 12.0)
	camera_look = Vector3(0, 0, 0.8)


func _setup_scene() -> void:
	var we := make_environment(Color("#5FA8F0"), Color("#CFE6FF"), Color("#9FB8D8"), 1.05, 0.32)
	we.environment.adjustment_saturation = 1.25
	var level := load_prop("res://assets/minigames/m10/m10.glb")
	Fx.ambient(arena, "snow", Vector3(0, 0, 0))
	cam.position = camera_pos
	cam.look_at(camera_look)
	ring.clear()
	ring_base.clear()
	for k in 8:
		var n := level.find_child("dyn_ring_%d" % k, true, false) as Node3D
		if n:
			ring.append(n)
			ring_base.append(n.position)
	R = R_BIG
	shrunk = false
	elapsed = 0.0
	vel = [Vector3.ZERO, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO]
	dash_t = [0.0, 0.0, 0.0, 0.0]
	dash_cd = [0.0, 0.0, 0.0, 0.0]
	falling = [false, false, false, false]
	fall_y = [0.0, 0.0, 0.0, 0.0]
	last_touch = [-1, -1, -1, -1]
	touch_t = [0.0, 0.0, 0.0, 0.0]
	anim_t = [0.0, 0.0, 0.0, 0.0]
	ai_target = [-1, -1, -1, -1]
	elim_order.clear()
	var starts := [Vector3(-3.6, 0, 3.6), Vector3(3.6, 0, 3.6), Vector3(-3.6, 0, -3.6), Vector3(3.6, 0, -3.6)]
	for i in participants:
		var idx := int(i)
		var av := spawn_avatar(idx, starts[idx], -starts[idx])
		av.frozen = true
		av.auto_anim = false
		av.collision_layer = 0
		av.collision_mask = 0
		av.scale = Vector3.ONE * 1.3
		scores[idx] = 0.0


func _play_process(delta: float) -> void:
	elapsed += delta
	_update_ring(delta)
	var alive: Array = []
	for i in participants:
		var idx := int(i)
		if not eliminated[idx] and not falling[idx]:
			alive.append(idx)
	# movimento
	for idx in alive:
		var av: MinigameAvatar = avatars[idx]
		var v: Vector3 = vel[idx]
		var dir := move_dir(idx)
		dash_cd[idx] = maxf(0.0, dash_cd[idx] - delta)
		dash_t[idx] = maxf(0.0, dash_t[idx] - delta)
		touch_t[idx] = maxf(0.0, touch_t[idx] - delta)
		anim_t[idx] = maxf(0.0, anim_t[idx] - delta)
		if dir.length() > 0.05:
			var along := v.dot(dir.normalized())
			if along < MAX_RUN:
				v += dir * ACCEL * delta
		v *= maxf(0.0, 1.0 - DRAG * delta)
		if just(idx, "a") and dash_cd[idx] <= 0.0:
			var dd := dir.normalized() if dir.length() > 0.1 else Vector3(-sin(av.model.rotation.y), 0, -cos(av.model.rotation.y))
			v += dd * DASH_V
			if v.length() > 13.0:
				v = v.normalized() * 13.0
			dash_t[idx] = 0.4
			dash_cd[idx] = DASH_CD
			Audio.sfx("swoosh", Rng.range_f(0.9, 1.1))
			Fx.spawn(arena, "dust_step", av.global_position + Vector3(0, 0.2, 0))
			av.model.play("jump", 0.05, 1.4)
			anim_t[idx] = 0.4
		vel[idx] = v
		av.global_position += v * delta
		av.global_position.y = 0.0
		var face := v if v.length() > 0.6 else dir
		if face.length() > 0.05:
			av.model.rotation.y = lerp_angle(av.model.rotation.y, atan2(-face.x, -face.z), 10.0 * delta)
		if anim_t[idx] <= 0.0:
			var hs := Vector2(v.x, v.z).length()
			var want := "run" if dir.length() > 0.1 and hs > 2.0 else ("walk" if dir.length() > 0.1 else "idle")
			av.model.play(want, 0.15, clampf(hs / 4.5, 0.8, 1.5) if want != "idle" else 1.0)
	# colisoes entre jogadores
	for a in alive.size():
		for b in range(a + 1, alive.size()):
			_bump(int(alive[a]), int(alive[b]))
	# quedas
	for idx in alive:
		var av: MinigameAvatar = avatars[idx]
		var r := Vector2(av.global_position.x, av.global_position.z).length()
		if r > R + 0.1:
			falling[idx] = true
			fall_y[idx] = 0.0
			av.model.play("jump", 0.05)
			Audio.sfx("slide", 1.0, -3.0)
			if last_touch[idx] >= 0 and touch_t[idx] > 0.0 and last_touch[idx] in participants:
				scores[last_touch[idx]] += 1
	for i in participants:
		var idx := int(i)
		if falling[idx] and not eliminated[idx]:
			var av: MinigameAvatar = avatars[idx]
			var v: Vector3 = vel[idx]
			v.y -= 22.0 * delta
			vel[idx] = v
			av.global_position += v * delta
			if av.global_position.y < -1.3:
				eliminated[idx] = true
				elim_order.append(idx)
				elim_time[idx] = elapsed
				Audio.sfx("splash")
				Fx.spawn(arena, "splash", Vector3(av.global_position.x, -1.2, av.global_position.z), 1.3)
				av.visible = false
	if phase == Phase.PLAY:
		var still := 0
		var mid_air := 0
		for j in participants:
			if not eliminated[int(j)]:
				if falling[int(j)]:
					mid_air += 1
				else:
					still += 1
		if still <= 1 and mid_air == 0:
			end_game()
	# quem caiu no treino volta para a pista
	if phase == Phase.PRACTICE:
		for i in participants:
			var idx := int(i)
			if eliminated[idx]:
				eliminated[idx] = false
				falling[idx] = false
				vel[idx] = Vector3.ZERO
				var av: MinigameAvatar = avatars[idx]
				av.global_position = Vector3(0, 0, 0)
				av.visible = true


func _bump(a: int, b: int) -> void:
	var pa: MinigameAvatar = avatars[a]
	var pb: MinigameAvatar = avatars[b]
	var d := pb.global_position - pa.global_position
	d.y = 0
	var dist := d.length()
	if dist >= BODY_R * 2.0 or dist < 0.0001:
		return
	var n := d / dist
	var ov := BODY_R * 2.0 - dist
	pa.global_position -= n * ov * 0.5
	pb.global_position += n * ov * 0.5
	var va: Vector3 = vel[a]
	var vb: Vector3 = vel[b]
	var rel := (va - vb).dot(n)
	if rel <= 0.0:
		return
	var ma := 2.6 if dash_t[a] > 0.0 else 1.0
	var mb := 2.6 if dash_t[b] > 0.0 else 1.0
	var j := (1.0 + 0.6) * rel / (1.0 / ma + 1.0 / mb)
	va -= n * (j / ma)
	vb += n * (j / mb)
	# empurrao extra para dar emocao
	va -= n * 0.5 * (mb / ma)
	vb += n * 0.5 * (ma / mb)
	vel[a] = va
	vel[b] = vb
	last_touch[a] = b
	last_touch[b] = a
	touch_t[a] = 2.5
	touch_t[b] = 2.5
	var strong: bool = rel > 5.0 or float(dash_t[a]) > 0.0 or float(dash_t[b]) > 0.0
	Audio.sfx("bonk" if strong else "snow_hit", Rng.range_f(0.9, 1.1), 0.0 if strong else -4.0)
	Fx.spawn(arena, "sparkle", (pa.global_position + pb.global_position) * 0.5 + Vector3(0, 0.8, 0))
	if strong:
		impact((pa.global_position + pb.global_position) * 0.5 + Vector3(0, 0.8, 0), 1.0)
		var lighter := pb if ma >= mb else pa
		var li := b if ma >= mb else a
		lighter.model.play("hit", 0.05)
		anim_t[li] = 0.5


func _update_ring(delta: float) -> void:
	if ring.is_empty():
		return
	if not shrunk and elapsed > SHRINK_AT - 3.0:
		# aviso: os pedacos tremem antes de rachar
		var w := (elapsed - (SHRINK_AT - 3.0)) / 3.0
		for k in ring.size():
			var n: Node3D = ring[k]
			n.position = ring_base[k] + Vector3(sin(elapsed * 40.0 + k) * 0.05 * w, 0, 0)
		if elapsed >= SHRINK_AT:
			shrunk = true
			R = R_SMALL
			Audio.sfx("crash")
			Audio.sfx("splash", 0.8)
			for k in ring.size():
				var n: Node3D = ring[k]
				var tw := n.create_tween()
				tw.set_parallel(true)
				tw.tween_property(n, "position", ring_base[k] + Vector3(ring_base[k].x * 0.25, -2.2, ring_base[k].z * 0.25), 1.6).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
				tw.tween_property(n, "rotation", Vector3(Rng.range_f(-0.5, 0.5), 0, Rng.range_f(-0.5, 0.5)), 1.6)
				Fx.spawn(arena, "splash", ring_base[k] + Vector3(0, -1.0, 0), 1.2)


# ------------------------------------------------------------ IA
func _ai_think(i: int, delta: float) -> void:
	if falling[i]:
		ai_input[i] = {}
		return
	var av: MinigameAvatar = avatars[i]
	var p := av.global_position
	var v: Vector3 = vel[i]
	var lvl := ai_level(i)
	var margin: float = [1.4, 1.9, 2.3][clampi(lvl, 0, 2)]
	var r_lim := (R_SMALL if elapsed > SHRINK_AT - 2.0 else R)
	var think := ai_tick(i, delta)
	if think or ai_target[i] < 0 or eliminated[int(ai_target[i])] or falling[int(ai_target[i])]:
		var best := -1
		var bs := 1e9
		for j in participants:
			var jj := int(j)
			if jj == i or eliminated[jj] or falling[jj]:
				continue
			var pj := (avatars[jj] as MinigameAvatar).global_position
			var s := (r_lim - Vector2(pj.x, pj.z).length()) * 1.5 + p.distance_to(pj) * 0.5
			if not Rng.chance(ai_accuracy(i)):
				s += Rng.range_f(0.0, 4.0)
			if s < bs:
				bs = s
				best = jj
		ai_target[i] = best
	var want := Vector3.ZERO
	var dash := false
	var rp := Vector2(p.x, p.z).length()
	# velocidade radial prevista
	var future := p + v * 0.45
	if rp > r_lim - margin or Vector2(future.x, future.z).length() > r_lim - margin * 0.5:
		want = -Vector3(p.x, 0, p.z).normalized() * 5.0
	elif ai_target[i] >= 0:
		var pj := (avatars[int(ai_target[i])] as MinigameAvatar).global_position
		var out := Vector3(pj.x, 0, pj.z)
		out = out.normalized() if out.length() > 0.1 else Vector3(1, 0, 0)
		var behind := pj - out * 1.6
		var to_t := pj - p
		to_t.y = 0
		var to_b := behind - p
		to_b.y = 0
		var aligned := to_t.normalized().dot(out) > 0.6
		if aligned and to_t.length() < 3.2:
			want = to_t.normalized() * 6.0
			if think and dash_cd[i] <= 0.0 and to_t.length() < 2.4 and Rng.chance(ai_accuracy(i) * 0.6):
				dash = true
		else:
			want = to_b.normalized() * clampf(to_b.length() * 2.0, 1.5, 5.0)
	var ctrl := want - v * 0.8
	ctrl.y = 0
	var ax := dir_to_axis(ctrl) if ctrl.length() > 0.3 else Vector2.ZERO
	if dash:
		ax = dir_to_axis(want)
	ai_input[i] = {"axis": ax, "a": dash}


# ------------------------------------------------------------ resultado
func _compute_placements() -> Array:
	var out := [0, 0, 0, 0]
	var alive: Array = []
	for i in participants:
		if not eliminated[int(i)]:
			alive.append(int(i))
	for i in alive:
		out[i] = 1
	var place := alive.size() + 1
	var k := elim_order.size() - 1
	while k >= 0:
		# eliminados no mesmo instante empatam
		var group: Array = [elim_order[k]]
		while k - 1 >= 0 and absf(float(elim_time[int(elim_order[k - 1])]) - float(elim_time[int(elim_order[k])])) < 0.05:
			k -= 1
			group.append(elim_order[k])
		for g in group:
			out[int(g)] = place
		place += group.size()
		k -= 1
	return out


func score_text(i: int) -> String:
	var ko := int(scores[i])
	if falling[i]:
		return Loc.t("Caindo!")
	return Loc.t("Em pé · %d KO") % ko if ko > 0 else Loc.t("Em pé")
