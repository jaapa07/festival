extends MinigameBase
## m04 Mosaico da Memoria (4 livres): o painel do templo acende uma sequencia de simbolos
## (Sol=cima, Folha=direita, Gota=baixo, Flor=esquerda) que cresce 1 simbolo por rodada.
## Todos repetem ao mesmo tempo com os direcionais. Cada acerto vale 1 ponto e completar a
## sequencia vale +2. Errar (ou estourar o tempo) tira o jogador da rodada atual.

const Kit = preload("res://scripts/minigames/games/mkit_festa.gd")
const SYM_NAMES := ["Sol", "Folha", "Gota", "Flor"]
const SYM_COLS := [Color("#FFC83D"), Color("#2DBE6C"), Color("#2F7BFF"), Color("#FF4A5A")]
const PITCH := [1.0, 1.122, 0.891, 1.26]
const ROUND_LENS := [3, 4, 5, 6, 7]

var sym_nodes: Array = [null, null, null, null]
var sym_mats: Array = [[], [], [], []]
var sym_lights: Array = []
var pad_nodes: Array = []        # [p][s]
var pad_mats: Array = []
var seq: Array = []
var round_i := 0
var state := "intro"             # intro | show | input | between | done
var st_t := 0.0
var show_k := 0
var progress: Array = [0, 0, 0, 0]
var out_round: Array = [false, false, false, false]
var finished_round: Array = [false, false, false, false]
var prev_dir: Array = [-1, -1, -1, -1]
var input_deadline := 0.0
var panel_label: Label3D
var player_labels: Array = [null, null, null, null]
var anims: Array = []
var game_t := 0.0
# IA
var ai_memory: Array = [[], [], [], []]
var ai_wait: Array = [0.0, 0.0, 0.0, 0.0]
var ai_hold: Array = [0.0, 0.0, 0.0, 0.0]
var ai_dir: Array = [-1, -1, -1, -1]


func _init() -> void:
	time_limit = 0.0
	camera_pos = Vector3(0, 8.0, 10.2)
	camera_look = Vector3(0, 2.0, -1.6)


func _setup_scene() -> void:
	var we := make_environment(Color("#4F9CFF"), Color("#FFE0B8"), Color("#C9A06A"), 1.0, 0.4)
	Kit.tint_env(we, Color("#FFE9C9"), 0.002)
	var level := load_prop("res://assets/minigames/m04/m04.glb")
	anims = Kit.collect_anims(level)
	sym_nodes = [null, null, null, null]
	sym_mats = [[], [], [], []]
	sym_lights.clear()
	pad_nodes = [[null, null, null, null], [null, null, null, null], [null, null, null, null], [null, null, null, null]]
	pad_mats = [[[], [], [], []], [[], [], [], []], [[], [], [], []], [[], [], [], []]]
	for n in level.find_children("dyn_sym_*", "Node3D", true, false):
		var s := int(String(n.name).get_slice("_", 2))
		sym_nodes[s] = n
		sym_mats[s] = _own_mats(n)
		var l := OmniLight3D.new()
		l.light_color = SYM_COLS[s]
		l.light_energy = 0.0
		l.omni_range = 4.5
		l.position = (n as Node3D).global_position + Vector3(0, 0, 1.2)
		arena.add_child(l)
		sym_lights.append(l)
	for n in level.find_children("dyn_pad_*", "Node3D", true, false):
		var p := int(String(n.name).get_slice("_", 2))
		var s2 := int(String(n.name).get_slice("_", 3))
		pad_nodes[p][s2] = n
		pad_mats[p][s2] = _own_mats(n)
	panel_label = Kit.label3d("", 96, Color("#FFF6E5"))
	panel_label.position = Vector3(0, 6.85, -4.3)
	arena.add_child(panel_label)
	player_labels = [null, null, null, null]
	for i in participants:
		var idx := int(i)
		var x := -4.5 + idx * 3.0
		var av := spawn_avatar(idx, Vector3(x, 0.12, 2.4), Vector3(0, 0, -1))
		av.model.play("idle")
		var pl := Kit.label3d("", 64, Game.players[idx].color().lightened(0.3))
		pl.position = Vector3(x, 2.35, 2.4)
		arena.add_child(pl)
		player_labels[idx] = pl
	seq.clear()
	for k in int(ROUND_LENS[0]) - 1:
		seq.append(_rand_sym())
	round_i = 0
	state = "intro"
	st_t = 0.0
	game_t = 0.0
	progress = [0, 0, 0, 0]
	out_round = [false, false, false, false]
	finished_round = [false, false, false, false]
	prev_dir = [-1, -1, -1, -1]
	ai_memory = [[], [], [], []]
	ai_wait = [0.0, 0.0, 0.0, 0.0]
	ai_hold = [0.0, 0.0, 0.0, 0.0]
	ai_dir = [-1, -1, -1, -1]
	scores = [0.0, 0.0, 0.0, 0.0]
	panel_label.text = Loc.t("Memorize!")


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
				sm.emission_enabled = true
				sm.emission = Color.BLACK
				mi.set_surface_override_material(s, sm)
				out.append(sm)
	return out


func _rand_sym() -> int:
	var s := Rng.range_i(0, 3)
	if not seq.is_empty() and s == int(seq[seq.size() - 1]) and Rng.chance(0.6):
		s = (s + Rng.range_i(1, 3)) % 4
	return s


# ------------------------------------------------------------ efeitos
func _flash(mats: Array, node: Node3D, col: Color, energy: float, dur: float, light: OmniLight3D = null) -> void:
	if node == null:
		return
	for m in mats:
		var sm := m as StandardMaterial3D
		sm.emission = col
		sm.emission_energy_multiplier = energy
	var fade := func(v: float) -> void:
		for m2 in mats:
			(m2 as StandardMaterial3D).emission_energy_multiplier = v
	var tw := node.create_tween()
	tw.tween_property(node, "scale", Vector3.ONE * 1.14, 0.08).set_trans(Tween.TRANS_BACK)
	tw.tween_interval(dur)
	tw.tween_property(node, "scale", Vector3.ONE, 0.15)
	tw.parallel().tween_method(fade, energy, 0.0, 0.2)
	if light:
		light.light_energy = 3.0
		var tl := light.create_tween()
		tl.tween_interval(dur)
		tl.tween_property(light, "light_energy", 0.0, 0.2)


func _light_symbol(s: int) -> void:
	_flash(sym_mats[s], sym_nodes[s], SYM_COLS[s], 0.7, 0.4, sym_lights[s] if s < sym_lights.size() else null)
	Audio.sfx("bell", PITCH[s], -2.0)
	if sym_nodes[s]:
		Fx.spawn(arena, "sparkle", (sym_nodes[s] as Node3D).global_position + Vector3(0, 0, 0.5), 0.5)


# ------------------------------------------------------------ fluxo
func _play_process(delta: float) -> void:
	game_t += delta
	Kit.tick_anims(anims, game_t, delta)
	st_t += delta
	match state:
		"intro":
			if st_t > 0.6:
				_start_round()
		"show":
			var step := maxf(0.5, 0.78 - round_i * 0.05)
			if st_t >= step:
				st_t = 0.0
				if show_k < seq.size():
					var s := int(seq[show_k])
					_light_symbol(s)
					_ai_watch(show_k, s)
					show_k += 1
				else:
					_start_input()
		"input":
			for i in participants:
				_read_input(int(i))
			var left := input_deadline - st_t
			panel_label.text = Loc.t("Sua vez!  %d") % int(ceil(maxf(0.0, left)))
			var all_done := true
			for i in participants:
				if not out_round[int(i)] and not finished_round[int(i)]:
					all_done = false
			if left <= 0.0:
				for i in participants:
					var idx := int(i)
					if not out_round[idx] and not finished_round[idx]:
						_miss(idx, Loc.t("Tempo!"))
				all_done = true
			if all_done:
				_end_round()
		"between":
			if st_t > 1.8:
				round_i += 1
				if round_i >= ROUND_LENS.size():
					state = "done"
					panel_label.text = Loc.t("Fim!")
					end_game()
					if practice:
						round_i = 0
						_start_round()
				else:
					_start_round()


func _start_round() -> void:
	while seq.size() < int(ROUND_LENS[mini(round_i, ROUND_LENS.size() - 1)]):
		seq.append(_rand_sym())
	state = "show"
	st_t = -0.4
	show_k = 0
	panel_label.text = Loc.t("Rodada %d/%d  Observe!") % [round_i + 1, ROUND_LENS.size()]
	for i in participants:
		var idx := int(i)
		progress[idx] = 0
		out_round[idx] = false
		finished_round[idx] = false
		ai_memory[idx] = []
		(player_labels[idx] as Label3D).text = ""
		var av: MinigameAvatar = avatars[idx]
		av.model.play("idle")
	Audio.sfx("whoosh", 1.0, -4.0)


func _start_input() -> void:
	state = "input"
	st_t = 0.0
	input_deadline = 2.0 + seq.size() * 0.95
	Audio.sfx("turn_start", 1.0, -3.0)
	for i in participants:
		var idx := int(i)
		ai_wait[idx] = ai_reaction(idx) * 1.6 + Rng.range_f(0.1, 0.4)
		ai_hold[idx] = 0.0
		ai_dir[idx] = -1
		# direcional ja segurado precisa ser solto antes de contar
		prev_dir[idx] = _dir_from_axis(axis(idx)) if axis(idx).length() >= 0.35 else -1
		(player_labels[idx] as Label3D).text = "0/%d" % seq.size()


func _end_round() -> void:
	state = "between"
	st_t = 0.0
	var perfect := 0
	for i in participants:
		if finished_round[int(i)]:
			perfect += 1
	panel_label.text = Loc.t("%d acertaram tudo!") % perfect if perfect != 1 else Loc.t("1 acertou tudo!")
	Audio.sfx("fanfare_short" if perfect > 0 else "coin_lose", 1.0, -4.0)


func _dir_from_axis(ax: Vector2) -> int:
	if ax.length() < 0.6:
		return -1
	if absf(ax.x) > absf(ax.y):
		return 1 if ax.x > 0.0 else 3
	return 0 if ax.y < 0.0 else 2


func _read_input(i: int) -> void:
	var d := _dir_from_axis(axis(i))
	var neutral := axis(i).length() < 0.35
	if neutral:
		prev_dir[i] = -1
		return
	if d < 0 or int(prev_dir[i]) != -1:
		return
	prev_dir[i] = d
	if out_round[i] or finished_round[i]:
		return
	_choose(i, d)


func _choose(i: int, s: int) -> void:
	var av: MinigameAvatar = avatars[i]
	var pad: Node3D = pad_nodes[i][s] if i < pad_nodes.size() else null
	if s == int(seq[int(progress[i])]):
		progress[i] = int(progress[i]) + 1
		if not practice:
			scores[i] += 1.0
		_flash(pad_mats[i][s], pad, SYM_COLS[s], 0.9, 0.18)
		Audio.sfx("bell", PITCH[s], -6.0)
		Fx.squash(av.model, 0.15, 0.2)
		(player_labels[i] as Label3D).text = "%d/%d" % [int(progress[i]), seq.size()]
		if int(progress[i]) >= seq.size():
			finished_round[i] = true
			if not practice:
				scores[i] += 2.0
			(player_labels[i] as Label3D).text = Loc.t("Perfeito!")
			av.model.play("celebrate")
			Audio.sfx("correct", 1.0, -2.0)
			Fx.spawn(arena, "sparkle", av.global_position + Vector3(0, 1.3, 0), 0.35)
	else:
		_flash(pad_mats[i][s], pad, Color("#FF2030"), 1.2, 0.3)
		_miss(i, Loc.t("Errou!"))


func _miss(i: int, txt: String) -> void:
	out_round[i] = true
	var av: MinigameAvatar = avatars[i]
	(player_labels[i] as Label3D).text = txt
	Audio.sfx("wrong", 1.0, -2.0)
	av.model.play_once("hit", "sad")
	Fx.spawn(arena, "smoke", av.global_position + Vector3(0, 1.2, 0), 0.4)


func score_text(i: int) -> String:
	var s := Loc.t("%d pts") % int(scores[i])
	if state == "input" or state == "between":
		if finished_round[i]:
			s += "  ok!"
		elif out_round[i]:
			s += "  fora"
	return s


func _compute_placements() -> Array:
	return places_from_scores()


# ------------------------------------------------------------ IA
## A IA "assiste" o painel acender: guarda cada simbolo, com chance de lembrar errado.
func _ai_watch(k: int, s: int) -> void:
	for i in participants:
		var idx := int(i)
		if not is_ai(idx):
			continue
		var err := (1.0 - ai_accuracy(idx)) * (0.08 + 0.06 * seq.size())
		var m: Array = ai_memory[idx]
		while m.size() < k:
			m.append(Rng.range_i(0, 3))
		m.append(s if randf() >= err else (s + randi_range(1, 3)) % 4)


func _ai_think(i: int, delta: float) -> void:
	var ax := Vector2.ZERO
	if state == "input" and not out_round[i] and not finished_round[i]:
		if ai_hold[i] > 0.0:
			ai_hold[i] = float(ai_hold[i]) - delta
			ax = [Vector2(0, -1), Vector2(1, 0), Vector2(0, 1), Vector2(-1, 0)][int(ai_dir[i])]
		else:
			ai_wait[i] = float(ai_wait[i]) - delta
			if ai_wait[i] <= 0.0:
				var m: Array = ai_memory[i]
				var k := int(progress[i])
				ai_dir[i] = int(m[k]) if k < m.size() else Rng.range_i(0, 3)
				ai_hold[i] = 0.1
				ai_wait[i] = 0.12 + ai_reaction(i) * Rng.range_f(0.9, 1.6)
				ax = [Vector2(0, -1), Vector2(1, 0), Vector2(0, 1), Vector2(-1, 0)][int(ai_dir[i])]
	ai_input[i] = {"axis": ax, "a": false}
