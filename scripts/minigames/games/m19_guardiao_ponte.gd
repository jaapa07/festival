extends MinigameBase
## m19 Guardiao da Ponte (1 contra 3).
## O guardiao (solo) escolhe uma das 5 fileiras de alcapoes (direcionais) e abre com A.
## A fileira escolhida brilha amarela; ao abrir ela pisca VERMELHO por 0,6 s antes de as folhas cairem.
## Quem estiver sobre a fileira aberta cai no rio e volta para a largada.
## O trio vence se 2 dos 3 atravessarem antes do tempo; senao, o guardiao vence.

const ROW_Z := [-3.6, -8.0, -12.4, -16.8, -21.2]
const ROW_D := 3.2
const GOAL_Z := -24.3
const HALF_X := 2.75
const WARN := 0.6
const OPEN_T := 1.7
const CLOSE_T := 0.35
const GUARD_CD := 0.7
const TOWER := Vector3(7.2, 2.95, -12.0)
const START_Z := 2.0

enum { CLOSED, WARNING, OPEN, CLOSING }

var rows: Array = []          # {state, t, leaves:[Node3D], shape:CollisionShape3D, glow:MeshInstance3D, mat}
var sel := 1
var guard_cd := 0.0
var guard := 0
var trio: Array = []
var crossed: Array = []
var fall_t: Array = [0.0, 0.0, 0.0, 0.0]
var splashed: Array = [false, false, false, false]
var lane_x: Dictionary = {}
var falls := 0
var arrow: Node3D
var ai_jump_at: Array = [-1.0, -1.0, -1.0, -1.0]
var _clock := 0.0


func _init() -> void:
	time_limit = 30.0
	camera_pos = Vector3(-1.6, 13.0, 12.0)
	camera_look = Vector3(1.0, -1.0, -10.0)


func _setup_scene() -> void:
	var we := make_environment(Color("#4A7BEA"), Color("#FFB98A"), Color("#C65A3A"), 1.2, 0.5)
	we.environment.fog_enabled = true
	we.environment.fog_light_color = Color("#FFB98A")
	we.environment.fog_density = 0.0025
	load_prop("res://assets/minigames/m19/m19.glb")
	# colisao fixa: penhascos e segmentos solidos da ponte
	var sb := StaticBody3D.new()
	arena.add_child(sb)
	_add_box(sb, Vector3(25.6, 0.6, 13.0), Vector3(0, -0.3, 6.5))
	_add_box(sb, Vector3(25.6, 0.6, 13.0), Vector3(0, -0.3, -30.5))
	var solid := [[0.0, -2.0]]
	for k in ROW_Z.size():
		var a: float = float(ROW_Z[k]) - ROW_D / 2.0
		var b: float = (float(ROW_Z[k + 1]) + ROW_D / 2.0) if k + 1 < ROW_Z.size() else -24.0
		solid.append([a, b])
	for s in solid:
		var z0: float = s[0]
		var z1: float = s[1]
		_add_box(sb, Vector3(6.4, 0.6, absf(z1 - z0)), Vector3(0, -0.3, (z0 + z1) / 2.0))
	# fileiras de alcapoes
	rows.clear()
	for k in ROW_Z.size():
		var zc: float = ROW_Z[k]
		var rb := StaticBody3D.new()
		arena.add_child(rb)
		var cs := _add_box(rb, Vector3(6.4, 0.6, ROW_D), Vector3(0, -0.3, zc))
		var leaves: Array = []
		for side in [-1, 1]:
			var leaf := load_prop("res://assets/minigames/m19/m19_door.glb", null, Vector3(side * 3.0, 0.0, zc))
			leaf.rotation.y = 0.0 if side < 0 else PI
			leaves.append(leaf)
		var glow := MeshInstance3D.new()
		var bm := BoxMesh.new()
		bm.size = Vector3(6.0, 0.03, ROW_D - 0.05)
		glow.mesh = bm
		var gm := StandardMaterial3D.new()
		gm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		gm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		gm.albedo_color = Color(1, 0.85, 0.2, 0.0)
		glow.material_override = gm
		glow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		glow.position = Vector3(0, 0.04, zc)
		arena.add_child(glow)
		var light := OmniLight3D.new()
		light.light_color = Color("#FF3A3A")
		light.omni_range = 4.5
		light.light_energy = 0.0
		light.position = Vector3(0, 1.0, zc)
		arena.add_child(light)
		rows.append({"state": CLOSED, "t": 0.0, "leaves": leaves, "shape": cs, "glow": glow, "mat": gm, "light": light})
	# seta que mostra a fileira escolhida
	arrow = load_prop("res://assets/props/arrow.glb")
	arrow.scale = Vector3.ONE * 2.4
	# jogadores
	guard = solo_index()
	trio.clear()
	crossed.clear()
	lane_x.clear()
	for i in participants:
		if int(i) != guard:
			trio.append(int(i))
	var lanes := [-1.8, 0.0, 1.8]
	for k in trio.size():
		var idx: int = trio[k]
		lane_x[idx] = lanes[k % 3]
		var av := spawn_avatar(idx, Vector3(lanes[k % 3], 0.2, START_Z + 0.5), Vector3.FORWARD)
		av.speed = 4.5
	var g := spawn_avatar(guard, TOWER + Vector3(-0.3, 0, 0.4), Vector3(-1, 0, 0.3))
	g.frozen = true
	g.set_marker_visible(true)
	sel = 1
	guard_cd = 0.0
	falls = 0
	fall_t = [0.0, 0.0, 0.0, 0.0]
	splashed = [false, false, false, false]
	ai_jump_at = [-1.0, -1.0, -1.0, -1.0]
	_clock = 0.0
	_update_arrow(0.0)


func _add_box(body: StaticBody3D, size: Vector3, pos: Vector3) -> CollisionShape3D:
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = size
	cs.shape = bs
	cs.position = pos
	body.add_child(cs)
	return cs


func _update_arrow(delta: float) -> void:
	if arrow == null:
		return
	var zc: float = ROW_Z[sel]
	var want := Vector3(-4.3, 1.4 + sin(_clock * 5.0) * 0.15, zc)
	arrow.position = want if delta == 0.0 else arrow.position.lerp(want, 1.0 - exp(-14.0 * delta))
	arrow.rotation.y += delta * 2.0


func _trigger(k: int) -> void:
	var r: Dictionary = rows[k]
	r["state"] = WARNING
	r["t"] = 0.0
	guard_cd = GUARD_CD
	Audio.sfx("bell", 1.3)
	var g: MinigameAvatar = avatars.get(guard)
	if g:
		g.model.play_once("roll_dice", "idle")


func _play_process(delta: float) -> void:
	_clock += delta
	guard_cd = maxf(0.0, guard_cd - delta)
	# --- guardiao
	if just(guard, "up") or just(guard, "right"):
		sel = mini(sel + 1, ROW_Z.size() - 1)
		Audio.sfx("ui_move", 1.1, -6.0)
	elif just(guard, "down") or just(guard, "left"):
		sel = maxi(sel - 1, 0)
		Audio.sfx("ui_move", 0.9, -6.0)
	if just(guard, "a") and guard_cd <= 0.0 and int(rows[sel]["state"]) == CLOSED:
		_trigger(sel)
	_update_arrow(delta)
	# --- alcapoes
	for k in rows.size():
		_update_row(k, delta)
	# --- trio
	for idx in trio:
		var av: MinigameAvatar = avatars[idx]
		if idx in crossed:
			av.drive(Vector3.ZERO, delta)
			continue
		if fall_t[idx] > 0.0:
			fall_t[idx] -= delta
			if av.global_position.y > -12.5:
				av.drive(Vector3.ZERO, delta)
			elif not splashed[idx]:
				splashed[idx] = true
				av.visible = false
				Fx.spawn(arena, "splash", Vector3(av.global_position.x, -12.9, av.global_position.z), 1.5)
			if fall_t[idx] <= 0.0:
				_respawn(idx)
			continue
		if just(idx, "a"):
			av.try_jump()
		av.drive(move_dir(idx), delta)
		var p := av.global_position
		p.x = clampf(p.x, -HALF_X, HALF_X)
		p.z = clampf(p.z, -27.0, START_Z + 1.5)
		av.global_position = p
		scores[idx] = maxf(scores[idx], -p.z)
		if p.y < -1.6:
			fall_t[idx] = 1.6
			splashed[idx] = false
			falls += 1
			scores[guard] = float(falls)
			av.model.play("jump")
			Audio.sfx("whoosh", 0.8)
			Audio.sfx("cheer", 1.2, -10.0)
			var g: MinigameAvatar = avatars.get(guard)
			if g:
				g.model.play_once("celebrate", "idle")
		elif p.z <= GOAL_Z:
			crossed.append(idx)
			scores[idx] = 100.0
			av.model.play("celebrate")
			Audio.sfx("ding")
			Fx.spawn(arena, "confetti", p + Vector3(0, 1, 0), 0.7)
			if crossed.size() >= _needed():
				end_game()
	# camera acompanha levemente o trio
	var avg := 0.0
	var n := 0
	for idx in trio:
		if fall_t[idx] <= 0.0:
			avg += avatars[idx].global_position.z
			n += 1
	var cz := (avg / n) if n > 0 else 0.0
	var want := camera_pos + Vector3(0, 0, clampf(cz * 0.35, -6.0, 0.0))
	cam.global_position = cam.global_position.lerp(want, 1.0 - exp(-2.0 * delta))


func _needed() -> int:
	return maxi(1, trio.size())


func _respawn(idx: int) -> void:
	var av: MinigameAvatar = avatars[idx]
	av.visible = true
	av.velocity = Vector3.ZERO
	av.global_position = Vector3(float(lane_x.get(idx, 0.0)), 0.3, START_Z + 0.5)
	av.model.play("idle")
	Fx.spawn(arena, "landing_puff", av.global_position)
	Audio.sfx("pop")


func _update_row(k: int, delta: float) -> void:
	var r: Dictionary = rows[k]
	var st: int = r["state"]
	var gm: StandardMaterial3D = r["mat"]
	var light: OmniLight3D = r["light"]
	r["t"] = float(r["t"]) + delta
	var t: float = r["t"]
	var leaves: Array = r["leaves"]
	var ang := 0.0
	match st:
		CLOSED:
			if k == sel:
				gm.albedo_color = Color(1, 0.85, 0.2, 0.22 + 0.12 * sin(_clock * 6.0))
			else:
				gm.albedo_color = Color(1, 0.85, 0.2, 0.0)
			light.light_energy = 0.0
		WARNING:
			var blink := 0.5 + 0.5 * sin(t * 40.0)
			gm.albedo_color = Color(1, 0.15, 0.1, 0.25 + 0.4 * blink)
			light.light_energy = 2.5 * blink
			ang = sin(t * 60.0) * 0.04
			if t >= WARN:
				r["state"] = OPEN
				r["t"] = 0.0
				(r["shape"] as CollisionShape3D).disabled = true
				Audio.sfx("bridge", 0.8)
				Audio.sfx("swoosh")
				Fx.spawn(arena, "smoke", Vector3(0, -0.4, ROW_Z[k]), 0.6)
				_shake(0.15)
		OPEN:
			gm.albedo_color = Color(1, 0.15, 0.1, 0.0)
			light.light_energy = 0.6
			ang = minf(t / 0.18, 1.0) * 1.45
			if t >= OPEN_T:
				r["state"] = CLOSING
				r["t"] = 0.0
		CLOSING:
			ang = (1.0 - minf(t / CLOSE_T, 1.0)) * 1.45
			light.light_energy = 0.0
			if t >= CLOSE_T and not _someone_in_gap(k):
				r["state"] = CLOSED
				r["t"] = 0.0
				(r["shape"] as CollisionShape3D).disabled = false
				Audio.sfx("chest_close", 1.1, -4.0)
	(leaves[0] as Node3D).rotation.z = -ang
	(leaves[1] as Node3D).rotation.z = -ang


func _someone_in_gap(k: int) -> bool:
	for idx in trio:
		var p: Vector3 = avatars[idx].global_position
		if absf(p.z - float(ROW_Z[k])) < ROW_D / 2.0 + 0.3 and p.y < 0.05 and p.y > -1.8:
			return true
	return false


func _shake(amount: float) -> void:
	if Game.reduce_motion():
		return
	var base := cam.global_position
	var tw := create_tween()
	for s in 4:
		tw.tween_property(cam, "global_position", base + Vector3(randf_range(-1, 1), randf_range(-1, 1), 0) * amount, 0.04)
	tw.tween_property(cam, "global_position", base, 0.05)


# ------------------------------------------------------------------ IA
func _row_ahead(z: float) -> int:
	for k in ROW_Z.size():
		if z > float(ROW_Z[k]) - ROW_D / 2.0:
			return k
	return -1


func _ai_think(i: int, delta: float) -> void:
	if i == guard:
		_ai_guard(i, delta)
		return
	var av: MinigameAvatar = avatars[i]
	if i in crossed or fall_t[i] > 0.0:
		ai_input[i] = {}
		return
	# pulo agendado (planejado num tick anterior com base no que esta visivel)
	if ai_jump_at[i] > 0.0 and _clock >= ai_jump_at[i]:
		ai_jump_at[i] = -1.0
		var d: Dictionary = ai_input[i].duplicate()
		d["a"] = true
		ai_input[i] = d
		return
	if not ai_tick(i, delta):
		if bool(ai_input[i].get("a", false)):
			var d2: Dictionary = ai_input[i].duplicate()
			d2["a"] = false
			ai_input[i] = d2
		return
	var acc := ai_accuracy(i)
	var p := av.global_position
	var go := Vector3(clampf((float(lane_x.get(i, 0.0)) - p.x) * 0.8, -0.6, 0.6), 0, -1.0)
	var k := _row_ahead(p.z)
	if k >= 0:
		var zc: float = ROW_Z[k]
		var near_edge := zc + ROW_D / 2.0
		var r: Dictionary = rows[k]
		var st: int = r["state"]
		var on_row := p.z <= near_edge + 0.1
		if on_row:
			if st == WARNING and randf() < acc:
				# foge para a borda mais proxima
				go.z = -1.0 if p.z < zc + 0.2 else 1.0
		else:
			var dist := p.z - near_edge
			var threat := st != CLOSED
			# cautela: o guardiao esta mirando esta fileira e pode abrir
			if st == CLOSED and sel == k and guard_cd < 0.25 and ai_level(i) >= 2 and randf() < 0.3:
				threat = true
			if threat and dist < 1.6:
				go.z = 0.0 if dist > 0.5 else 0.6
	if randf() > acc:
		go.x += randf_range(-0.6, 0.6)
	ai_input[i] = {"axis": dir_to_axis(go) * minf(go.length(), 1.0) if go.length() > 0.05 else Vector2.ZERO, "a": false}


func _ai_guard(i: int, delta: float) -> void:
	# solta os botoes no quadro seguinte (just exige borda)
	if not ai_input[i].is_empty():
		ai_input[i] = {}
		return
	if not ai_tick(i, delta):
		return
	var acc := ai_accuracy(i)
	var best := -1
	var best_v := 0.0
	for k in ROW_Z.size():
		if int(rows[k]["state"]) != CLOSED:
			continue
		var v := 0.0
		var zc: float = ROW_Z[k]
		for idx in trio:
			if idx in crossed or fall_t[idx] > 0.0:
				continue
			var av: MinigameAvatar = avatars[idx]
			# onde ele estara quando as folhas cairem (posicao e velocidade sao visiveis a todos)
			var lag := WARN + ai_reaction(i) * 0.5
			var pred := av.global_position + av.velocity * lag
			var depth := absf(pred.z - zc)
			if depth < ROW_D / 2.0 - 0.2:
				v += 1.0 - depth / ROW_D
			var dist := av.global_position.z - (zc + ROW_D / 2.0)
			if dist > -0.2 and dist < 0.6 and av.velocity.length() < 0.5:
				# esperando na beirada: abrir para fazer recuar
				v += 0.25
		if v > best_v:
			best_v = v
			best = k
	if best < 0 or randf() > acc:
		if randf() < 0.3:
			best = Rng.range_i(0, ROW_Z.size() - 1)
		else:
			ai_input[i] = {}
			return
	if best > sel:
		ai_input[i] = {"up": true}
	elif best < sel:
		ai_input[i] = {"down": true}
	elif guard_cd <= 0.0 and best_v >= 0.55 - 0.1 * ai_level(i):
		ai_input[i] = {"a": true}


# ------------------------------------------------------------------ resultado
func _compute_placements() -> Array:
	return team_places(1 if crossed.size() >= _needed() else 0)


func score_text(i: int) -> String:
	if is_solo(i):
		return Loc.t("Derrubadas: %d") % falls
	if i in crossed:
		return Loc.t("Atravessou!")
	if fall_t[i] > 0.0:
		return Loc.t("Caiu!")
	return Loc.t("%d / 24 m") % int(clampf(scores[i], 0.0, 24.0))
