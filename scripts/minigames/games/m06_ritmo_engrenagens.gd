extends MinigameBase
## m06 Ritmo das Engrenagens (4 livres): cada jogador tem uma engrenagem gigante com marcadores
## no aro. Aperte A quando o marcador passar pela seta do topo.
## PERFEITO (<= 0,07 s) = 3 pts, BOM (<= 0,15 s) = 1 pt, ERRO/perdeu = 0 e zera o combo.
## Combo de 8+ acertos dobra os pontos. Todos recebem a mesma partitura (justo).

const Kit = preload("res://scripts/minigames/games/mkit_festa.gd")
const BEAT := 0.6
const OMEGA := TAU / 5.0
const R_NOTE := 1.22
const LOOKAHEAD := 3.2
const WIN_PERFECT := 0.07
const WIN_GOOD := 0.15
const WIN_ANY := 0.3
const PATTERNS := [
	[[1, 0, 1, 0, 1, 0, 1, 0], [1, 0, 1, 0, 1, 0, 0, 0], [1, 0, 0, 0, 1, 0, 1, 0]],
	[[1, 0, 1, 0, 1, 1, 1, 0], [1, 0, 1, 1, 1, 0, 1, 0], [1, 1, 1, 0, 1, 0, 1, 0]],
	[[1, 0, 1, 1, 0, 1, 1, 0], [1, 1, 0, 1, 1, 0, 1, 1], [1, 0, 1, 0, 1, 1, 1, 1]],
]

var chart: Array = []            # {t, sec}
var gears: Array = [null, null, null, null]
var bells: Array = [null, null, null, null]
var targets: Array = [Vector3.ZERO, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO]
var rings: Array = [null, null, null, null]
var markers: Array = [{}, {}, {}, {}]      # por jogador: nota_idx -> Node3D
var judged: Array = [{}, {}, {}, {}]       # por jogador: nota_idx -> true
var next_spawn: Array = [0, 0, 0, 0]
var combo: Array = [0, 0, 0, 0]
var stats: Array = []
var note_scenes: Array = []
var anims: Array = []
var song_t := 0.0
var beat_k := 0
var ai_plan: Array = [[], [], [], []]       # tempos planejados de aperto
var ai_seen: Array = [0, 0, 0, 0]


func _init() -> void:
	time_limit = 40.0
	camera_pos = Vector3(0, 4.0, 11.0)
	camera_look = Vector3(0, 2.7, -1.5)


func _setup_scene() -> void:
	var we := make_environment(Color("#5A4A8A"), Color("#FFD9A0"), Color("#C98A4B"), 1.0, 0.75)
	Kit.tint_env(we, Color("#FFD9A0"), 0.004)
	var warm := OmniLight3D.new()
	warm.light_color = Color("#FFD9A0")
	warm.light_energy = 1.4
	warm.omni_range = 16.0
	warm.position = Vector3(0, 6, 3)
	arena.add_child(warm)
	var level := load_prop("res://assets/minigames/m06/m06.glb")
	anims = Kit.collect_anims(level)
	note_scenes = [load("res://assets/minigames/m06/nota_a.glb"), load("res://assets/minigames/m06/nota_b.glb"), load("res://assets/minigames/m06/nota_c.glb")]
	gears = [null, null, null, null]
	bells = [null, null, null, null]
	for n in level.find_children("dyn_gear_*", "Node3D", true, false):
		gears[int(String(n.name).get_slice("_", 2))] = n
	for n in level.find_children("dyn_bell_*", "Node3D", true, false):
		bells[int(String(n.name).get_slice("_", 2))] = n
	_build_chart()
	markers = [{}, {}, {}, {}]
	judged = [{}, {}, {}, {}]
	next_spawn = [0, 0, 0, 0]
	combo = [0, 0, 0, 0]
	stats = [[0, 0, 0], [0, 0, 0], [0, 0, 0], [0, 0, 0]]
	ai_plan = [[], [], [], []]
	ai_seen = [0, 0, 0, 0]
	song_t = -1.0
	beat_k = 0
	rings = [null, null, null, null]
	for i in participants:
		var idx := int(i)
		var g: Node3D = gears[idx]
		var gp := g.global_position if g else Vector3(-6 + idx * 4, 3.4, -2)
		targets[idx] = gp + Vector3(0, R_NOTE, 0.3)
		var ring := Kit.ring_mesh(Game.players[idx].color(), 0.3, 0.4, 1.2)
		ring.rotation.x = PI / 2
		ring.position = targets[idx] + Vector3(0, 0, 0.05)
		arena.add_child(ring)
		rings[idx] = ring
		var av := spawn_avatar(idx, Vector3(gp.x, 0.05, 0.6), Vector3(0, 0, -1))
		av.model.play("idle")


func _build_chart() -> void:
	chart.clear()
	var bar_len := BEAT * 4.0
	var t0 := 2.0
	var bar := 0
	while t0 + bar * bar_len < time_limit - 3.5:
		var start := t0 + bar * bar_len
		var sec := 0 if start < 12.0 else (1 if start < 24.0 else 2)
		var pat: Array = PATTERNS[sec][Rng.range_i(0, 2)]
		for k in 8:
			if int(pat[k]) == 1:
				chart.append({"t": start + k * BEAT * 0.5, "sec": sec})
		bar += 1


# ------------------------------------------------------------ jogo
func _play_process(delta: float) -> void:
	song_t += delta
	Kit.tick_anims(anims, song_t, delta)
	# metronomo discreto
	while song_t >= beat_k * BEAT and song_t > 0.0:
		Audio.sfx("tick", 1.0 if beat_k % 4 == 0 else 1.25, -14.0 if beat_k % 4 == 0 else -18.0)
		beat_k += 1
	for i in participants:
		var idx := int(i)
		var g: Node3D = gears[idx]
		if g:
			g.rotation.z = -OMEGA * song_t
		_spawn_markers(idx)
		if just(idx, "a"):
			_press(idx)
		_expire(idx)
		var ring: MeshInstance3D = rings[idx]
		if ring:
			ring.scale = ring.scale.lerp(Vector3.ONE, 1.0 - exp(-10.0 * delta))
	if not practice and song_t > float(chart[chart.size() - 1]["t"]) + 1.0 and time_left > 1.0:
		end_game()


func _spawn_markers(i: int) -> void:
	var g: Node3D = gears[i]
	while int(next_spawn[i]) < chart.size() and float(chart[int(next_spawn[i])]["t"]) - song_t < LOOKAHEAD:
		var k := int(next_spawn[i])
		var nd: Dictionary = chart[k]
		var m: Node3D = (note_scenes[int(nd["sec"])] as PackedScene).instantiate()
		var a := PI / 2.0 + OMEGA * float(nd["t"])
		if g:
			g.add_child(m)
		else:
			arena.add_child(m)
		m.position = Vector3(cos(a) * R_NOTE, sin(a) * R_NOTE, 0.25)
		m.rotation.z = a
		m.scale = Vector3.ONE * 0.01
		var tw := m.create_tween()
		tw.tween_property(m, "scale", Vector3.ONE, 0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		(markers[i] as Dictionary)[k] = m
		next_spawn[i] = k + 1


func _expire(i: int) -> void:
	var mk: Dictionary = markers[i]
	for k in mk.keys():
		var t := float(chart[int(k)]["t"])
		if song_t - t > WIN_GOOD and not (judged[i] as Dictionary).has(k):
			(judged[i] as Dictionary)[k] = true
			_feedback(i, Loc.t("PERDEU"), Color("#B0A0C8"))
			combo[i] = 0
			stats[i][2] += 1
		if song_t - t > 0.6:
			var m: Node3D = mk[k]
			mk.erase(k)
			if is_instance_valid(m):
				var tw := m.create_tween()
				tw.tween_property(m, "scale", Vector3.ONE * 0.01, 0.2)
				tw.tween_callback(m.queue_free)


func _press(i: int) -> void:
	var best := -1
	var bd := 9.0
	for k in range(maxi(0, int(next_spawn[i]) - 8), int(next_spawn[i])):
		if (judged[i] as Dictionary).has(k):
			continue
		var d := absf(song_t - float(chart[k]["t"]))
		if d < bd:
			bd = d
			best = k
	var bell: Node3D = bells[i]
	if bell:
		Fx.squash(bell, 0.25, 0.25)
	var av: MinigameAvatar = avatars[i]
	if best < 0 or bd > WIN_ANY:
		combo[i] = 0
		_feedback(i, Loc.t("ERRO"), Color("#FF4A5A"))
		Audio.sfx("buzzer", 1.2, -10.0)
		av.model.play_once("hit", "idle")
		return
	(judged[i] as Dictionary)[best] = true
	var pts := 0
	if bd <= WIN_PERFECT:
		pts = 3
		stats[i][0] += 1
		_feedback(i, Loc.t("PERFEITO!"), Color("#FFE94A"))
		Audio.sfx("bell", 1.0 + int(chart[best]["sec"]) * 0.12, -4.0)
		Fx.spawn(arena, "sparkle", targets[i], 0.25)
	elif bd <= WIN_GOOD:
		pts = 1
		stats[i][1] += 1
		_feedback(i, Loc.t("BOM"), Color("#7DFF9A"))
		Audio.sfx("gear", 1.1, -6.0)
	else:
		combo[i] = 0
		stats[i][2] += 1
		_feedback(i, Loc.t("ERRO"), Color("#FF4A5A"))
		Audio.sfx("buzzer", 1.2, -10.0)
		av.model.play_once("hit", "idle")
	if pts > 0:
		combo[i] = int(combo[i]) + 1
		if not practice:
			scores[i] += pts * (2 if int(combo[i]) >= 8 else 1)
		var ring: MeshInstance3D = rings[i]
		if ring:
			ring.scale = Vector3.ONE * (1.6 if pts == 3 else 1.3)
		if int(combo[i]) % 8 == 0:
			av.model.play_once("celebrate", "idle")
			Kit.popup(arena, Loc.t("COMBO x2!"), targets[i] + Vector3(0, 1.4, 0.4), Color("#FF6BB5"), 64)
			Audio.sfx("cheer", 1.0, -8.0)
		else:
			av.model.play_once("roll_dice", "idle")
		var m: Node3D = (markers[i] as Dictionary).get(best)
		if m and is_instance_valid(m):
			(markers[i] as Dictionary).erase(best)
			var tw := m.create_tween()
			tw.tween_property(m, "scale", Vector3.ONE * 1.8, 0.1)
			tw.tween_property(m, "scale", Vector3.ONE * 0.01, 0.15)
			tw.tween_callback(m.queue_free)


func _feedback(i: int, txt: String, col: Color) -> void:
	Kit.popup(arena, txt, targets[i] + Vector3(0, 0.7, 0.4), col, 56)


func score_text(i: int) -> String:
	var s := Loc.t("%d pts") % int(scores[i])
	if int(combo[i]) >= 3:
		s += Loc.t("  combo %d") % int(combo[i])
	return s


func _compute_placements() -> Array:
	return places_from_scores()


# ------------------------------------------------------------ IA
## A IA ve os marcadores chegando (mesma informacao do jogador) e agenda o aperto
## com erro de tempo proporcional ao nivel.
func _ai_think(i: int, _delta: float) -> void:
	var sigma: float = [0.085, 0.05, 0.028][clampi(ai_level(i), 0, 2)]
	var acc := ai_accuracy(i)
	while int(ai_seen[i]) < int(next_spawn[i]):
		var k := int(ai_seen[i])
		ai_seen[i] = k + 1
		if randf() < (1.0 - acc) * 0.35:
			continue   # distraiu e nao vai apertar
		(ai_plan[i] as Array).append(float(chart[k]["t"]) + randfn(0.0, sigma))
	var press := false
	var plan: Array = ai_plan[i]
	if not plan.is_empty() and song_t >= float(plan[0]):
		plan.pop_front()
		press = true
	var was := bool(ai_input[i].get("a", false))
	ai_input[i] = {"axis": Vector2.ZERO, "a": press and not was}
