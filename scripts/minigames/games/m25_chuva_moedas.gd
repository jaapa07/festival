extends MinigameBase
## m25 Chuva de Moedas (4 livres): moedas (+1) e gemas (+5) caem do ceu sobre a praca do festival.
## A sombra com anel colorido anuncia onde cada coisa vai cair. O que cai fica no chao alguns segundos.
## Bombas de confete (anel vermelho) explodem pouco depois de tocar o chao: quem estiver no raio fica
## atordoado e derruba ate 3 moedas, que se espalham para quem quiser pegar. A: arrancada curta (empurra).
## Nos ultimos 12 s comeca a CHUVA DOURADA (mais moedas). Mais moedas no fim vence; empates dividem.

const R_PLAY := 8.0
const DROP_H := 10.0
const PICK_R := 0.95
const BLAST_R := 2.1
const FUSE := 0.8
const STUN_T := 1.5
const DASH_T := 0.28
const DASH_CD := 1.1
const GOLDEN_AT := 12.0
const VALUE := {"coin": 1, "gem": 5, "bomb": 0}
const GROUND_LIFE := {"coin": 3.2, "gem": 3.6, "bomb": FUSE}
const RING_COL := {"coin": Color("#FFD23F"), "gem": Color("#5FE0FF"), "bomb": Color("#FF3A3A")}

var scenes: Dictionary = {}
var items: Array = []      # {kind, pos, t, T, state(0 cai,1 chao), life, node, shadow, ring, spin}
var stun: Array = [0.0, 0.0, 0.0, 0.0]
var anim_t: Array = [0.0, 0.0, 0.0, 0.0]
var dash_t: Array = [0.0, 0.0, 0.0, 0.0]
var dash_cd: Array = [0.0, 0.0, 0.0, 0.0]
var lost: Array = [0, 0, 0, 0]
var spawn_t := 0.0
var elapsed := 0.0
var golden := false
var wheel: Node3D
var ai_target: Array = [Vector3.ZERO, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO]
var ai_dash: Array = [false, false, false, false]


func _init() -> void:
	time_limit = 40.0
	camera_pos = Vector3(0, 11.5, 12.0)
	camera_look = Vector3(0, 0, 0.6)


func _setup_scene() -> void:
	var we := make_environment(Color("#6FB8FF"), Color("#FFE2B8"), Color("#8FD06A"), 1.15, 0.5)
	we.environment.tonemap_exposure = 0.95
	var level := load_prop("res://assets/minigames/m25/m25.glb")
	wheel = level.find_child("dyn_wheel", true, false) as Node3D
	var warm := OmniLight3D.new()
	warm.light_color = Color("#FFC890")
	warm.light_energy = 0.6
	warm.omni_range = 18.0
	warm.position = Vector3(0, 6, 3)
	arena.add_child(warm)
	cam.position = camera_pos
	cam.look_at(camera_look)
	for k in ["coin", "gem", "bomb"]:
		scenes[k] = load("res://assets/minigames/m25/m25_%s.glb" % k)
	var floor := StaticBody3D.new()
	var cs := CollisionShape3D.new()
	var cyl := CylinderShape3D.new()
	cyl.radius = 9.0
	cyl.height = 0.4
	cs.shape = cyl
	cs.position.y = -0.2
	floor.add_child(cs)
	arena.add_child(floor)
	# reinicio total do estado
	items = []
	stun = [0.0, 0.0, 0.0, 0.0]
	anim_t = [0.0, 0.0, 0.0, 0.0]
	dash_t = [0.0, 0.0, 0.0, 0.0]
	dash_cd = [0.0, 0.0, 0.0, 0.0]
	lost = [0, 0, 0, 0]
	ai_dash = [false, false, false, false]
	spawn_t = 0.5
	elapsed = 0.0
	golden = false
	var starts := [Vector3(-2.6, 0.1, 2.6), Vector3(2.6, 0.1, 2.6), Vector3(-2.6, 0.1, -2.6), Vector3(2.6, 0.1, -2.6)]
	for i in participants:
		var av := spawn_avatar(int(i), starts[int(i)], Vector3(0, 0, 1))
		av.speed = 6.3
		av.scale = Vector3.ONE * 1.3
		ai_target[int(i)] = starts[int(i)]
		scores[int(i)] = 0.0


# ------------------------------------------------------------ itens
func _make_marker(kind: String, pos: Vector3) -> Array:
	var sh := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = 0.7
	cm.bottom_radius = 0.7
	cm.height = 0.02
	cm.radial_segments = 24
	sh.mesh = cm
	var sm := StandardMaterial3D.new()
	sm.albedo_color = Color(0.1, 0.05, 0.15, 0.45)
	sm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	sm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	sh.material_override = sm
	sh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	sh.position = pos + Vector3(0, 0.06, 0)
	sh.scale = Vector3.ONE * 0.3
	arena.add_child(sh)
	var ring := MeshInstance3D.new()
	var tm := TorusMesh.new()
	var rr: float = BLAST_R if kind == "bomb" else 0.85
	tm.inner_radius = rr - 0.1
	tm.outer_radius = rr
	tm.rings = 48
	ring.mesh = tm
	var col: Color = RING_COL[kind]
	var rm := StandardMaterial3D.new()
	rm.albedo_color = col
	rm.emission_enabled = true
	rm.emission = col
	rm.emission_energy_multiplier = 1.3
	rm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	rm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	ring.material_override = rm
	ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ring.scale = Vector3(1, 0.12, 1)
	ring.position = pos + Vector3(0, 0.07, 0)
	arena.add_child(ring)
	return [sh, ring]


func _spawn(kind: String, pos: Vector3, fall_t: float, from_y: float = DROP_H) -> void:
	var node: Node3D = (scenes[kind] as PackedScene).instantiate()
	arena.add_child(node)
	Toon.apply(node, true, 0.3)
	node.scale = Vector3.ONE * (1.25 if kind == "gem" else 1.15)
	node.position = pos + Vector3(0, from_y, 0)
	var mk := _make_marker(kind, pos)
	items.append({"kind": kind, "pos": pos, "t": 0.0, "T": fall_t, "y0": from_y, "state": 0, "life": float(GROUND_LIFE[kind]),
		"node": node, "shadow": mk[0], "ring": mk[1], "spin": Rng.range_f(3.0, 6.0) * (1.0 if Rng.chance(0.5) else -1.0)})


func _random_spot(rmax: float = R_PLAY - 0.5) -> Vector3:
	var r := sqrt(Rng.range_f(0.0, 1.0)) * rmax
	var a := Rng.range_f(0.0, TAU)
	return Vector3(cos(a) * r, 0.0, sin(a) * r)


func _spawn_wave() -> void:
	var roll := Rng.range_f(0.0, 1.0)
	var T := Rng.range_f(1.5, 2.0) - minf(elapsed * 0.01, 0.35)
	if golden:
		if roll < 0.35:
			# aglomerado de moedas em anel
			var c := _random_spot(R_PLAY - 2.0)
			for k in 5:
				var a := k * TAU / 5.0
				_spawn("coin", c + Vector3(cos(a), 0, sin(a)) * 1.2, T + k * 0.06)
		elif roll < 0.5:
			_spawn("gem", _random_spot(), T + 0.3)
		elif roll < 0.72:
			_spawn("bomb", _random_spot(), T)
		else:
			_spawn("coin", _random_spot(), T)
			_spawn("coin", _random_spot(), T + 0.1)
		return
	if roll < 0.08:
		_spawn("gem", _random_spot(), T + 0.4)
	elif roll < 0.32:
		_spawn("bomb", _random_spot(), T)
	else:
		_spawn("coin", _random_spot(), T)


func _free_item(it: Dictionary) -> void:
	for key in ["node", "shadow", "ring"]:
		var n: Node = it.get(key)
		if is_instance_valid(n):
			n.queue_free()


# ------------------------------------------------------------ jogo
func _play_process(delta: float) -> void:
	elapsed += delta
	if wheel:
		wheel.rotation.z += delta * 0.3
	if phase == Phase.PLAY and not golden and time_left <= GOLDEN_AT:
		golden = true
		hud.big_text(Loc.t("CHUVA DOURADA!"), Color("#FFC83D"), 1.0)
		Audio.sfx("fanfare_short")
		Fx.spawn(arena, "coin_burst", Vector3(0, 3, 0), 2.0)
	spawn_t -= delta
	if spawn_t <= 0.0:
		_spawn_wave()
		spawn_t = (Rng.range_f(0.28, 0.42) if golden else Rng.range_f(0.5, 0.72)) - minf(elapsed * 0.004, 0.1)
	# jogadores
	for i in participants:
		var idx := int(i)
		var av: MinigameAvatar = avatars[idx]
		stun[idx] = maxf(0.0, stun[idx] - delta)
		anim_t[idx] = maxf(0.0, anim_t[idx] - delta)
		dash_t[idx] = maxf(0.0, dash_t[idx] - delta)
		dash_cd[idx] = maxf(0.0, dash_cd[idx] - delta)
		var dir := move_dir(idx) if stun[idx] <= 0.0 else Vector3.ZERO
		if stun[idx] <= 0.0 and just(idx, "a") and dash_cd[idx] <= 0.0:
			dash_t[idx] = DASH_T
			dash_cd[idx] = DASH_CD
			Audio.sfx("swoosh", Rng.range_f(0.95, 1.15), -3.0)
			Fx.spawn(arena, "dust_step", av.global_position + Vector3(0, 0.2, 0))
			if dir.length() < 0.1:
				dir = Vector3(-sin(av.model.rotation.y), 0, -cos(av.model.rotation.y))
		if dash_t[idx] > 0.0 and dir.length() < 0.1:
			dir = Vector3(-sin(av.model.rotation.y), 0, -cos(av.model.rotation.y))
		av.auto_anim = anim_t[idx] <= 0.0 and stun[idx] <= 0.0
		av.drive(dir, delta, av.speed * (2.1 if dash_t[idx] > 0.0 else 1.0))
		var flat := Vector2(av.global_position.x, av.global_position.z)
		if flat.length() > R_PLAY:
			flat = flat.normalized() * R_PLAY
			av.global_position.x = flat.x
			av.global_position.z = flat.y
		if av.global_position.y < -1.0:
			av.global_position = Vector3(0, 0.3, 0)
	# arrancada empurra rivais
	for i in participants:
		var a := int(i)
		if dash_t[a] <= 0.0:
			continue
		for j in participants:
			var b := int(j)
			if a == b or stun[b] > 0.0:
				continue
			var d: Vector3 = avatars[b].global_position - avatars[a].global_position
			d.y = 0
			if d.length() < 1.0 and d.length() > 0.01:
				avatars[b].push(d.normalized() * 7.0)
				dash_t[a] = 0.0
				Audio.sfx("boing", Rng.range_f(0.9, 1.1), -2.0)
				Fx.spawn(arena, "sparkle", avatars[b].global_position + Vector3(0, 0.9, 0), 0.6)
				if anim_t[b] <= 0.0:
					_act(b, "surprised", 0.45)
	# itens
	for it in items.duplicate():
		_update_item(it, delta)
	var keep: Array = []
	for it in items:
		if int(it["state"]) >= 0:
			keep.append(it)
	items = keep


func _act(idx: int, anim: String, dur: float) -> void:
	var av: MinigameAvatar = avatars[idx]
	av.auto_anim = false
	av.model.play(anim, 0.08)
	anim_t[idx] = maxf(anim_t[idx], dur)


func _update_item(it: Dictionary, delta: float) -> void:
	var kind := str(it["kind"])
	var pos: Vector3 = it["pos"]
	var node: Node3D = it["node"]
	var ring: MeshInstance3D = it["ring"]
	it["t"] = float(it["t"]) + delta
	if int(it["state"]) == 0:
		var f := clampf(float(it["t"]) / float(it["T"]), 0.0, 1.0)
		var y := float(it["y0"]) * (1.0 - f * f)
		node.position = pos + Vector3(0, y + 0.35, 0)
		node.rotation.y += float(it["spin"]) * delta
		(it["shadow"] as Node3D).scale = Vector3.ONE * (0.3 + 0.7 * f)
		ring.rotation.y += delta * 2.0
		if kind != "bomb" and y < 1.6 and _try_pick(it):
			return
		if f >= 1.0:
			it["state"] = 1
			it["t"] = 0.0
			Fx.spawn(arena, "landing_puff", pos + Vector3(0, 0.2, 0), 0.5)
			if kind == "bomb":
				Audio.sfx("tick", 0.8, -4.0)
				Audio.sfx("bonk", 0.7, -8.0)
			else:
				Audio.sfx("ding" if kind == "coin" else "crystal_appear", Rng.range_f(1.2, 1.4), -12.0)
		return
	# no chao
	var t := float(it["t"])
	var life := float(it["life"])
	if kind == "bomb":
		var k := t / life
		node.scale = Vector3.ONE * 1.15 * (1.0 + 0.18 * k + 0.08 * sin(t * 40.0))
		(ring.material_override as StandardMaterial3D).albedo_color = Color(1, 0.2, 0.2, 0.4 + 0.6 * absf(sin(t * 18.0)))
		if t >= life:
			_explode(it)
		return
	node.position = pos + Vector3(0, 0.35 + absf(sin(t * 7.0)) * 0.25 * maxf(0.0, 1.0 - t * 2.0), 0)
	node.rotation.y += float(it["spin"]) * 0.4 * delta
	if life - t < 0.9:
		node.visible = fmod(t, 0.16) < 0.1
	if _try_pick(it):
		return
	if t >= life:
		it["state"] = -1
		Fx.spawn(arena, "sparkle", pos + Vector3(0, 0.4, 0), 0.4)
		_free_item(it)


func _try_pick(it: Dictionary) -> bool:
	var pos: Vector3 = it["pos"]
	var best := -1
	var bd := PICK_R
	for i in participants:
		var idx := int(i)
		if stun[idx] > 0.0:
			continue
		var ap := (avatars[idx] as MinigameAvatar).global_position
		var d := Vector2(ap.x - pos.x, ap.z - pos.z).length()
		if d < bd:
			bd = d
			best = idx
	if best < 0:
		return false
	var kind := str(it["kind"])
	var av: MinigameAvatar = avatars[best]
	scores[best] += float(VALUE[kind])
	if kind == "gem":
		Audio.sfx("item_get", 1.1)
		Fx.spawn(arena, "crystal_reveal", av.global_position + Vector3(0, 1.2, 0), 0.7)
		_act(best, "cheer_jump", 0.55)
	else:
		Audio.sfx("coin_gain", Rng.range_f(0.95, 1.2), -2.0)
		Fx.spawn(arena, "sparkle", av.global_position + Vector3(0, 1.3, 0), 0.6)
	it["state"] = -1
	_free_item(it)
	return true


func _explode(it: Dictionary) -> void:
	var pos: Vector3 = it["pos"]
	it["state"] = -1
	_free_item(it)
	Audio.sfx("explosion", 1.2, -3.0)
	Audio.sfx("pop", 0.9)
	Fx.spawn(arena, "confetti", pos + Vector3(0, 0.4, 0), 0.6)
	Fx.spawn(arena, "smoke", pos + Vector3(0, 0.3, 0), 0.6)
	_shake(0.12)
	for i in participants:
		var idx := int(i)
		var av: MinigameAvatar = avatars[idx]
		var d := av.global_position - pos
		d.y = 0
		if d.length() > BLAST_R or stun[idx] > 0.0:
			continue
		stun[idx] = STUN_T
		av.push((d.normalized() if d.length() > 0.05 else Vector3(1, 0, 0)) * 6.0)
		_act(idx, "hit", STUN_T)
		var drop := mini(3, int(scores[idx]))
		if drop > 0:
			scores[idx] -= drop
			lost[idx] += drop
			Audio.sfx("coin_lose", 1.0, -2.0)
			Fx.spawn(arena, "coin_drain", av.global_position + Vector3(0, 1.0, 0))
			for k in drop:
				var a := Rng.range_f(0.0, TAU)
				var p := av.global_position + Vector3(cos(a), 0, sin(a)) * Rng.range_f(1.6, 2.8)
				var fl := Vector2(p.x, p.z)
				if fl.length() > R_PLAY - 0.3:
					fl = fl.normalized() * (R_PLAY - 0.3)
				_spawn("coin", Vector3(fl.x, 0, fl.y), 0.55, 2.2)


func _shake(amount: float) -> void:
	if Game.reduce_motion():
		return
	var base := camera_pos
	var tw := create_tween()
	for s in 3:
		tw.tween_property(cam, "global_position", base + Vector3(randf_range(-1, 1), randf_range(-1, 1), 0) * amount, 0.04)
	tw.tween_property(cam, "global_position", base, 0.05)


# ------------------------------------------------------------ IA
func _ai_think(i: int, delta: float) -> void:
	var av: MinigameAvatar = avatars[i]
	var me := av.global_position
	if stun[i] > 0.0:
		ai_input[i] = {}
		return
	var acc := ai_accuracy(i)
	if ai_tick(i, delta):
		var best_v := 0.0
		var target := Vector3(me.x * 0.7, 0, me.z * 0.7)
		var sloppy := not Rng.chance(acc)
		for it in items:
			var kind := str(it["kind"])
			if kind == "bomb" or int(it["state"]) < 0:
				continue
			var pos: Vector3 = it["pos"]
			var rem := float(it["life"]) - float(it["t"]) if int(it["state"]) == 1 else float(it["T"]) - float(it["t"]) + float(it["life"])
			var d := Vector2(pos.x - me.x, pos.z - me.z).length()
			var need := maxf(0.0, d - PICK_R * 0.6) / av.speed
			if need > rem:
				continue
			var rival := 1.0
			for j in participants:
				if int(j) == i:
					continue
				var rp := (avatars[int(j)] as MinigameAvatar).global_position
				if Vector2(pos.x - rp.x, pos.z - rp.z).length() < d - 0.8:
					rival = 0.35 if ai_level(i) > 0 else 0.8
			var danger := 1.0
			if ai_level(i) > 0:
				for b in items:
					if str(b["kind"]) == "bomb" and Vector2(pos.x - (b["pos"] as Vector3).x, pos.z - (b["pos"] as Vector3).z).length() < BLAST_R + 0.3:
						danger = 0.25
			var v := float(VALUE[kind]) / (d + 1.2) * rival * danger
			if sloppy:
				v *= Rng.range_f(0.3, 1.7)
			if v > best_v:
				best_v = v
				target = pos
		ai_target[i] = target
		ai_dash[i] = Vector2(target.x - me.x, target.z - me.z).length() > 3.0 and Rng.chance(0.15 + 0.35 * acc)
	var want: Vector3 = ai_target[i] - me
	want.y = 0
	# foge das bombas visiveis (anel vermelho) prestes a explodir
	var avoid := Vector3.ZERO
	var notice := 0.4 + 0.6 * acc
	for it in items:
		if str(it["kind"]) != "bomb" or int(it["state"]) < 0:
			continue
		var pos: Vector3 = it["pos"]
		var until := float(it["T"]) - float(it["t"]) + FUSE if int(it["state"]) == 0 else FUSE - float(it["t"])
		var d := Vector3(me.x - pos.x, 0, me.z - pos.z)
		if until < 1.4 and d.length() < BLAST_R + 0.7 and fmod(float(it["spin"]) * 13.0, 1.0) < notice:
			var away := d.normalized() if d.length() > 0.05 else Vector3(1, 0, 0)
			avoid += away * (BLAST_R + 1.0 - d.length()) * 3.0
	var go := want + avoid
	var press: bool = bool(ai_dash[i]) and dash_cd[i] <= 0.0 and avoid.length() < 0.1
	if press:
		ai_dash[i] = false
	if go.length() < 0.25:
		ai_input[i] = {"axis": Vector2.ZERO, "a": false}
		return
	ai_input[i] = {"axis": dir_to_axis(go.normalized()) * clampf(go.length() * 1.5, 0.3, 1.0), "a": press}


# ------------------------------------------------------------ resultado
func _compute_placements() -> Array:
	return places_from_scores()


func score_text(i: int) -> String:
	if stun[i] > 0.0:
		return Loc.t("%d moedas  (tonto!)") % int(scores[i])
	return Loc.t("%d moedas") % int(scores[i])
