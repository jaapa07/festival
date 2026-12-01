extends MinigameBase
## m20 Cacador de Cometas (1 contra 3).
## O cacador (solo) move uma retícula pela ilha e lanca cometas com A. Cada cometa projeta uma
## SOMBRA com anel vermelho no ponto de queda ~1,1 s antes do impacto (ameaca anunciada).
## O trio coleta estrelinhas; ser atingido atordoa e derruba 1 estrelinha da equipe.
## O trio vence se juntar a meta antes do fim do tempo; senao o cacador vence.

const ARENA_R := 8.0
const GOAL := 25
const FALL_T := 1.05
const HIT_R := 2.0
const COMET_CD := 0.8
const AIM_SPEED := 10.0
const MAX_STARS := 3
const HUNTER_POS := Vector3(0, 1.75, -10.6)

var hunter := 0
var trio: Array = []
var aim := Vector3.ZERO
var reticle: Node3D
var reticle_mat: StandardMaterial3D
var comets: Array = []      # {node, shadow, smat, ring, target, t, start}
var stars: Array = []       # {node, pos, t}
var star_cd := 0.0
var team_stars := 0
var hits := 0
var cd := 0.0
var stun: Array = [0.0, 0.0, 0.0, 0.0]
var _clock := 0.0
var _ai_star: Array = [-1, -1, -1, -1]


func _init() -> void:
	time_limit = 35.0
	camera_pos = Vector3(0, 15.5, 11.5)
	camera_look = Vector3(0, 0, -2.2)


func _setup_scene() -> void:
	var we := make_environment(Color("#141A4A"), Color("#5A4A9A"), Color("#2A1F5A"), 0.7, 0.75)
	we.environment.glow_intensity = 0.8
	var moon := DirectionalLight3D.new()
	moon.light_color = Color("#B9C8FF")
	moon.rotation_degrees = Vector3(-50, 150, 0)
	moon.light_energy = 0.35
	arena.add_child(moon)
	load_prop("res://assets/minigames/m20/m20.glb")
	var sb := StaticBody3D.new()
	var cs := CollisionShape3D.new()
	var cyl := CylinderShape3D.new()
	cyl.radius = 9.2
	cyl.height = 1.0
	cs.shape = cyl
	cs.position.y = -0.5
	sb.add_child(cs)
	arena.add_child(sb)
	# luz quente do canhao
	var glow := OmniLight3D.new()
	glow.light_color = Color("#FFB23F")
	glow.light_energy = 1.2
	glow.omni_range = 5.0
	glow.position = Vector3(1.3, 3.2, -10.2)
	arena.add_child(glow)
	_make_reticle()
	hunter = solo_index()
	trio.clear()
	for i in participants:
		if int(i) != hunter:
			trio.append(int(i))
	var spots := [Vector3(-3.5, 0.2, 3.0), Vector3(0, 0.2, 4.2), Vector3(3.5, 0.2, 3.0)]
	for k in trio.size():
		var av := spawn_avatar(trio[k], spots[k % 3], Vector3.FORWARD)
		av.speed = 6.0
	var h := spawn_avatar(hunter, HUNTER_POS, Vector3.BACK)
	h.frozen = true
	comets.clear()
	stars.clear()
	team_stars = 0
	hits = 0
	cd = 0.0
	star_cd = 0.0
	aim = Vector3(0, 0, 0)
	stun = [0.0, 0.0, 0.0, 0.0]
	_ai_star = [-1, -1, -1, -1]
	_clock = 0.0
	for k in MAX_STARS:
		_spawn_star(false)


func _make_reticle() -> void:
	reticle = Node3D.new()
	arena.add_child(reticle)
	reticle_mat = StandardMaterial3D.new()
	reticle_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	reticle_mat.albedo_color = Color("#FF4A5A")
	var ring := MeshInstance3D.new()
	var tm := TorusMesh.new()
	tm.inner_radius = HIT_R - 0.12
	tm.outer_radius = HIT_R
	ring.mesh = tm
	ring.scale = Vector3(1, 0.3, 1)
	ring.material_override = reticle_mat
	reticle.add_child(ring)
	for k in 4:
		var bar := MeshInstance3D.new()
		var bm := BoxMesh.new()
		bm.size = Vector3(0.12, 0.04, 0.7)
		bar.mesh = bm
		bar.material_override = reticle_mat
		var a := k * PI / 2.0
		bar.position = Vector3(sin(a), 0, cos(a)) * (HIT_R - 0.15) * 0.62
		bar.rotation.y = a
		reticle.add_child(bar)
	var dot := MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = 0.12
	sm.height = 0.12
	dot.mesh = sm
	dot.material_override = reticle_mat
	reticle.add_child(dot)


func _spawn_star(pop: bool) -> void:
	var pos := Vector3.ZERO
	for tries in 20:
		var a := Rng.range_f(0.0, TAU)
		var r := sqrt(Rng.range_f(0.04, 1.0)) * (ARENA_R - 1.0)
		pos = Vector3(cos(a) * r, 0.75, sin(a) * r)
		var ok := true
		for s in stars:
			if (s["pos"] as Vector3).distance_to(pos) < 2.5:
				ok = false
		for idx in trio:
			if avatars.has(idx) and avatars[idx].global_position.distance_to(pos) < 2.0:
				ok = false
		if ok:
			break
	var n := load_prop("res://assets/minigames/m20/m20_star.glb", null, pos)
	n.scale = Vector3.ONE * (0.01 if pop else 1.0)
	if pop:
		var tw := n.create_tween()
		tw.tween_property(n, "scale", Vector3.ONE, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		Fx.spawn(arena, "sparkle", pos)
	stars.append({"node": n, "pos": pos, "t": Rng.range_f(0.0, 6.0)})


func _launch() -> void:
	cd = COMET_CD
	var target := aim
	var start := Vector3(1.3 + target.x * 0.2, 16.0, -14.0)
	var node := load_prop("res://assets/minigames/m20/m20_comet.glb", null, start)
	var shadow := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = HIT_R
	cm.bottom_radius = HIT_R
	cm.height = 0.02
	shadow.mesh = cm
	var smat := StandardMaterial3D.new()
	smat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	smat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	smat.albedo_color = Color(0.08, 0.02, 0.12, 0.2)
	shadow.material_override = smat
	shadow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	shadow.position = Vector3(target.x, 0.08, target.z)
	shadow.scale = Vector3(0.3, 1, 0.3)
	arena.add_child(shadow)
	var ring := MeshInstance3D.new()
	var tm := TorusMesh.new()
	tm.inner_radius = HIT_R - 0.1
	tm.outer_radius = HIT_R
	ring.mesh = tm
	var rmat := StandardMaterial3D.new()
	rmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	rmat.albedo_color = Color("#FF4A5A")
	ring.material_override = rmat
	ring.scale = Vector3(1, 0.25, 1)
	ring.position = Vector3(target.x, 0.1, target.z)
	arena.add_child(ring)
	comets.append({"node": node, "shadow": shadow, "smat": smat, "ring": ring, "target": target, "t": 0.0, "start": start})
	Audio.sfx("boost", 0.8)
	Audio.sfx("whoosh", 0.7, -4.0)
	var h: MinigameAvatar = avatars.get(hunter)
	if h:
		h.model.play_once("roll_dice", "idle")
	Fx.spawn(arena, "smoke", Vector3(1.3, 3.4, -10.0), 0.5)


func _play_process(delta: float) -> void:
	_clock += delta
	cd = maxf(0.0, cd - delta)
	# --- cacador: retícula
	var md := move_dir(hunter)
	aim += md * AIM_SPEED * delta
	var flat := Vector2(aim.x, aim.z)
	if flat.length() > ARENA_R + 0.5:
		flat = flat.normalized() * (ARENA_R + 0.5)
	aim = Vector3(flat.x, 0, flat.y)
	reticle.position = aim + Vector3(0, 0.12, 0)
	reticle.rotation.y += delta * (1.0 if cd > 0.0 else 3.0)
	reticle_mat.albedo_color = Color("#FF4A5A") if cd <= 0.0 else Color("#FF4A5A").darkened(0.5)
	if just(hunter, "a") and cd <= 0.0:
		_launch()
	# --- cometas
	for c in comets.duplicate():
		c["t"] = float(c["t"]) + delta
		var u: float = clampf(float(c["t"]) / FALL_T, 0.0, 1.0)
		var tg: Vector3 = c["target"]
		var node: Node3D = c["node"]
		node.position = (c["start"] as Vector3).lerp(tg + Vector3(0, 0.5, 0), u * u)
		var up := ((c["start"] as Vector3) - tg).normalized()
		var bx := up.cross(Vector3.FORWARD).normalized()
		node.basis = Basis(bx, up, bx.cross(up).normalized()).rotated(up, float(c["t"]) * 5.0)
		var sh: MeshInstance3D = c["shadow"]
		var s := lerpf(0.3, 1.0, u)
		sh.scale = Vector3(s, 1, s)
		(c["smat"] as StandardMaterial3D).albedo_color = Color(0.08, 0.02, 0.12, lerpf(0.2, 0.6, u))
		var ring: MeshInstance3D = c["ring"]
		ring.scale = Vector3(1, 0.25, 1) * (1.0 + 0.06 * sin(_clock * 25.0))
		if u >= 1.0:
			_impact(tg)
			node.queue_free()
			sh.queue_free()
			ring.queue_free()
			comets.erase(c)
	# --- estrelas
	for s2 in stars:
		var n: Node3D = s2["node"]
		s2["t"] = float(s2["t"]) + delta
		n.rotation.y += delta * 2.5
		n.position.y = 0.75 + sin(float(s2["t"]) * 3.0) * 0.12
	if stars.size() < MAX_STARS:
		star_cd -= delta
		if star_cd <= 0.0:
			_spawn_star(true)
			star_cd = 0.8
	# --- trio
	for idx in trio:
		var av: MinigameAvatar = avatars[idx]
		stun[idx] = maxf(0.0, stun[idx] - delta)
		var dir := move_dir(idx) if stun[idx] <= 0.0 else Vector3.ZERO
		av.drive(dir, delta)
		var p := av.global_position
		var f2 := Vector2(p.x, p.z)
		if f2.length() > ARENA_R:
			f2 = f2.normalized() * ARENA_R
			av.global_position = Vector3(f2.x, p.y, f2.y)
		if stun[idx] > 0.0:
			av.model.rotation.y += delta * 9.0
			continue
		for s3 in stars.duplicate():
			var sp: Vector3 = s3["pos"]
			if Vector2(sp.x - p.x, sp.z - p.z).length() < 0.95:
				_collect(idx, s3)
	if team_stars >= GOAL:
		end_game()


func _collect(idx: int, s: Dictionary) -> void:
	stars.erase(s)
	var n: Node3D = s["node"]
	Fx.spawn(arena, "sparkle", n.global_position)
	n.queue_free()
	scores[idx] += 1.0
	team_stars += 1
	Audio.sfx("collect", 1.0 + 0.05 * team_stars)
	star_cd = 0.8


func _impact(at: Vector3) -> void:
	Audio.sfx("explosion", randf_range(0.9, 1.1))
	Fx.spawn(arena, "smoke", at + Vector3(0, 0.2, 0), 1.2)
	Fx.spawn(arena, "firework", at + Vector3(0, 0.3, 0), 0.5)
	_shake(0.25)
	for idx in trio:
		var av: MinigameAvatar = avatars[idx]
		var d := av.global_position - at
		d.y = 0
		if d.length() < HIT_R and stun[idx] <= 0.0:
			stun[idx] = 1.4
			hits += 1
			scores[hunter] = float(hits)
			av.push((d.normalized() if d.length() > 0.05 else Vector3.BACK) * 10.0)
			av.model.play_once("hit", "idle")
			Audio.sfx("bonk")
			if team_stars > 0:
				team_stars -= 1
				if scores[idx] > 0.0:
					scores[idx] -= 1.0
				Fx.spawn(arena, "coin_drain", av.global_position + Vector3(0, 1.0, 0), 0.7)
				Audio.sfx("coin_lose", 1.3, -4.0)
			var h: MinigameAvatar = avatars.get(hunter)
			if h:
				h.model.play_once("celebrate", "idle")


func _shake(amount: float) -> void:
	if Game.reduce_motion():
		return
	var base := camera_pos
	var tw := create_tween()
	for s in 4:
		tw.tween_property(cam, "global_position", base + Vector3(randf_range(-1, 1), randf_range(-1, 1), 0) * amount, 0.04)
	tw.tween_property(cam, "global_position", base, 0.05)


# ------------------------------------------------------------------ IA
func _ai_think(i: int, delta: float) -> void:
	if i == hunter:
		_ai_hunter(i, delta)
		return
	if not ai_tick(i, delta):
		return
	var av: MinigameAvatar = avatars[i]
	var p := av.global_position
	var acc := ai_accuracy(i)
	# 1) fugir das sombras visiveis
	var flee := Vector3.ZERO
	for c in comets:
		var tg: Vector3 = c["target"]
		var d := p - tg
		d.y = 0
		if d.length() < HIT_R + 0.7 and randf() < acc:
			flee += (d.normalized() if d.length() > 0.05 else Vector3.RIGHT) * (HIT_R + 0.8 - d.length())
	if flee.length() > 0.05:
		ai_input[i] = {"axis": dir_to_axis(flee)}
		return
	# 2) ir ate a estrela mais proxima (o nivel facil as vezes escolhe mal)
	var best: Vector3 = Vector3.ZERO
	var best_d := INF
	for s in stars:
		var sp: Vector3 = s["pos"]
		var dd := Vector2(sp.x - p.x, sp.z - p.z).length() + (randf_range(0.0, 3.0) if randf() > acc else 0.0)
		# evita estrelas embaixo de sombras
		for c in comets:
			if (c["target"] as Vector3).distance_to(sp) < HIT_R + 0.3:
				dd += 6.0
		if dd < best_d:
			best_d = dd
			best = sp
	if best_d < INF:
		var go := best - p
		go.y = 0
		ai_input[i] = {"axis": dir_to_axis(go)}
	else:
		ai_input[i] = {}


func _ai_hunter(i: int, delta: float) -> void:
	if bool(ai_input[i].get("a", false)):
		var d0: Dictionary = ai_input[i].duplicate()
		d0["a"] = false
		ai_input[i] = d0
	if not ai_tick(i, delta):
		return
	var acc := ai_accuracy(i)
	var lead: float = [0.35, 0.7, 0.95][clampi(ai_level(i), 0, 2)]
	var want := Vector3.ZERO
	var have := false
	var eta_ok := false
	# 1) vigiar a estrela que alguem do trio vai pegar (posicoes visiveis a todos)
	var best := INF
	for s in stars:
		var sp: Vector3 = s["pos"]
		for idx in trio:
			if stun[idx] > 0.0:
				continue
			var eta: float = Vector2(sp.x - avatars[idx].global_position.x, sp.z - avatars[idx].global_position.z).length() / 6.0
			var travel: float = aim.distance_to(Vector3(sp.x, 0, sp.z)) / AIM_SPEED
			var score: float = absf(eta - FALL_T * lead) + travel * 0.5
			if score < best:
				best = score
				want = Vector3(sp.x, 0, sp.z)
				have = true
				eta_ok = eta < FALL_T + 0.9 * lead
	# 2) sem estrela boa: mira onde o jogador mais proximo estara
	if not have or randf() > acc:
		var tgt := -1
		var dbest := INF
		for idx in trio:
			var d: float = avatars[idx].global_position.distance_to(aim)
			if stun[idx] <= 0.0 and d < dbest:
				dbest = d
				tgt = idx
		if tgt >= 0:
			var av: MinigameAvatar = avatars[tgt]
			want = av.global_position + Vector3(av.velocity.x, 0, av.velocity.z) * FALL_T * lead
			want.y = 0
			eta_ok = true
	if randf() > acc:
		want += Vector3(randf_range(-1.5, 1.5), 0, randf_range(-1.5, 1.5))
	var diff: Vector3 = want - aim
	diff.y = 0
	var ax := Vector2.ZERO
	if diff.length() > 0.2:
		ax = dir_to_axis(diff) * clampf(diff.length() / 1.2, 0.25, 1.0)
	var fire: bool = cd <= 0.0 and eta_ok and diff.length() < 0.7 + (1.0 - acc)
	ai_input[i] = {"axis": ax, "a": fire}


# ------------------------------------------------------------------ resultado
func _compute_placements() -> Array:
	return team_places(1 if team_stars >= GOAL else 0)


func score_text(i: int) -> String:
	if is_solo(i):
		return Loc.t("Acertos: %d") % hits
	return Loc.t("%d estrelas · %d/%d") % [int(scores[i]), team_stars, GOAL]
