extends MinigameBase
## m23 Duelo de Reflexo (duelo 1x1).
## Os duelistas esperam de frente um para o outro. A lanterna acende depois de um tempo aleatorio:
## quem apertar A primeiro depois do sinal "saca" a varinha-flor e vence a rodada.
## Apertar ANTES do sinal e falsa largada: perde a rodada. Melhor de 3 (maximo 5 rodadas; empates repetem).

const WIN_ROUNDS := 2
const MAX_ROUNDS := 5
const LANTERN_POS := Vector3(0, 0, -2.6)
const BULB_OFFSET := Vector3(0, 2.95, 1.0)
const DUEL_X := 4.0

enum { READY, WAIT, LIT, RESULT, OVER }

var duel: Array = []
var wins: Dictionary = {}
var best_rt: Dictionary = {}
var stage := READY
var stage_t := 0.0
var wait_time := 2.0
var round_n := 0
var bulb_mat: StandardMaterial3D
var lamp_light: OmniLight3D
var wands: Dictionary = {}
var ai_press_at: Dictionary = {}
var ai_rt: Dictionary = {}
var info: Label3D
var _tick_t := 0.0


func _init() -> void:
	time_limit = 0.0
	camera_pos = Vector3(0, 3.3, 9.6)
	camera_look = Vector3(0, 1.3, -1.0)


func _setup_scene() -> void:
	var we := make_environment(Color("#6A7BEA"), Color("#FFB98A"), Color("#7FD45E"), 1.1, 0.55)
	we.environment.fog_enabled = true
	we.environment.fog_light_color = Color("#FFC9A0")
	we.environment.fog_density = 0.004
	load_prop("res://assets/minigames/m23/m23.glb")
	var sb := StaticBody3D.new()
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = Vector3(30, 1, 30)
	cs.shape = bs
	cs.position = Vector3(0, -0.5, 0)
	sb.add_child(cs)
	arena.add_child(sb)
	var lantern := load_prop("res://assets/minigames/m23/m23_lantern.glb", null, LANTERN_POS)
	var bulb: MeshInstance3D = lantern.find_child("dyn_bulb", true, false) as MeshInstance3D
	bulb_mat = StandardMaterial3D.new()
	bulb_mat.albedo_color = Color("#8A6A3A")
	bulb_mat.emission_enabled = true
	bulb_mat.emission = Color("#FFC83D")
	bulb_mat.emission_energy_multiplier = 0.0
	if bulb:
		bulb.material_override = bulb_mat
	lamp_light = OmniLight3D.new()
	lamp_light.light_color = Color("#FFD27A")
	lamp_light.omni_range = 9.0
	lamp_light.light_energy = 0.0
	lamp_light.position = LANTERN_POS + BULB_OFFSET
	arena.add_child(lamp_light)
	info = Label3D.new()
	info.font = load("res://assets/ui/fonts/baloo-2-latin-800-normal.woff2")
	info.font_size = 80
	info.outline_size = 20
	info.outline_modulate = Color("#5A3A22")
	info.pixel_size = 0.006
	info.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	info.position = Vector3(0, 4.6, -2.2)
	arena.add_child(info)
	duel = []
	for i in participants:
		duel.append(int(i))
	wins.clear()
	best_rt.clear()
	wands.clear()
	for k in duel.size():
		var idx: int = duel[k]
		var side := -1.0 if k == 0 else 1.0
		var av := spawn_avatar(idx, Vector3(side * DUEL_X, 0.12, 0), Vector3(-side, 0, 0))
		av.frozen = true
		wins[idx] = 0
		best_rt[idx] = -1.0
		var w := load_prop("res://assets/minigames/m23/m23_wand.glb")
		wands[idx] = w
	round_n = 0
	_start_round()


func _face_dir(idx: int) -> Vector3:
	return Vector3(1, 0, 0) if duel.find(idx) == 0 else Vector3(-1, 0, 0)


func _holster(idx: int) -> void:
	var av: MinigameAvatar = avatars[idx]
	var w: Node3D = wands[idx]
	w.position = av.global_position + Vector3(-_face_dir(idx).x * 0.1, 0.35, 0.38)
	w.rotation = Vector3(0, 0, PI * 0.85 * -_face_dir(idx).x)
	w.scale = Vector3.ONE


func _start_round() -> void:
	round_n += 1
	stage = READY
	stage_t = 0.0
	wait_time = Rng.range_f(1.6, 4.4)
	ai_press_at.clear()
	ai_rt.clear()
	bulb_mat.emission_energy_multiplier = 0.0
	bulb_mat.albedo_color = Color("#8A6A3A")
	lamp_light.light_energy = 0.0
	info.text = Loc.t("Rodada %d") % round_n
	info.modulate = Color("#FFF6E5")
	for idx in duel:
		var av: MinigameAvatar = avatars[idx]
		av.global_position = Vector3((-1.0 if duel.find(idx) == 0 else 1.0) * DUEL_X, 0.12, 0)
		av.face(_face_dir(idx))
		av.model.play("idle")
		_holster(idx)


func _play_process(delta: float) -> void:
	stage_t += delta
	match stage:
		READY:
			if stage_t >= 1.2:
				stage = WAIT
				stage_t = 0.0
				info.text = Loc.t("Esperem...")
				info.modulate = Color("#C9A8FF")
				_tick_t = 0.0
				for idx in duel:
					(avatars[idx] as MinigameAvatar).model.play("idle", 0.2, 0.6)
		WAIT:
			_tick_t += delta
			if _tick_t >= 0.7:
				_tick_t = 0.0
				Audio.sfx("tick", 0.8, -10.0)
			var early: Array = []
			for idx in duel:
				if just(idx, "a"):
					early.append(idx)
			if early.size() >= duel.size() and duel.size() > 1:
				_round_result(-1, -1.0, Loc.t("Os dois queimaram!"))
			elif early.size() == 1:
				var loser: int = early[0]
				var other := _opponent(loser)
				_round_result(other, -1.0, Loc.t("Falsa largada!"), loser)
			elif stage_t >= wait_time:
				stage = LIT
				stage_t = 0.0
				bulb_mat.emission_energy_multiplier = 6.0
				bulb_mat.albedo_color = Color("#FFE94A")
				lamp_light.light_energy = 4.0
				info.text = Loc.t("JÁ!")
				info.modulate = Color("#FFE94A")
				Audio.sfx("bell", 1.0)
				Audio.sfx("ding", 1.2, -4.0)
				Fx.spawn(arena, "sparkle", LANTERN_POS + BULB_OFFSET, 1.5)
		LIT:
			var first: Array = []
			for idx in duel:
				if just(idx, "a"):
					first.append(idx)
			if first.size() >= 2:
				_round_result(-1, stage_t, Loc.t("Empate exato!"))
			elif first.size() == 1:
				_round_result(int(first[0]), stage_t, "")
			elif stage_t > 2.5:
				_round_result(-1, -1.0, Loc.t("Ninguém sacou!"))
		RESULT:
			if stage_t >= 2.0:
				_after_result()


func _opponent(idx: int) -> int:
	for j in duel:
		if j != idx:
			return j
	return idx


func _round_result(winner: int, rt: float, msg: String, false_starter: int = -1) -> void:
	stage = RESULT
	stage_t = 0.0
	if false_starter >= 0:
		var fa: MinigameAvatar = avatars[false_starter]
		fa.model.play_once("hit", "sad")
		bulb_mat.albedo_color = Color("#FF4A5A")
		bulb_mat.emission = Color("#FF4A5A")
		bulb_mat.emission_energy_multiplier = 3.0
		Audio.sfx("buzzer")
	if winner < 0:
		info.text = msg
		info.modulate = Color("#9DF3FF")
		if false_starter < 0:
			Audio.sfx("boing")
		for idx in duel:
			(avatars[idx] as MinigameAvatar).model.play_once("wave", "idle")
		return
	wins[winner] = int(wins[winner]) + 1
	scores[winner] = float(wins[winner])
	if rt >= 0.0 and (float(best_rt[winner]) < 0.0 or rt < float(best_rt[winner])):
		best_rt[winner] = rt
	var loser := _opponent(winner)
	info.text = msg if msg != "" else Loc.dec("%.2f s" % rt)
	info.modulate = Game.players[winner].color().lightened(0.2)
	_draw_wand(winner, loser, false_starter < 0)


## Animacao do "saque": a varinha-flor sobe e dispara flores/estrelas no rival.
func _draw_wand(winner: int, loser: int, hit_loser: bool) -> void:
	var av: MinigameAvatar = avatars[winner]
	var w: Node3D = wands[winner]
	var fd := _face_dir(winner)
	var tw := create_tween()
	tw.set_parallel(true)
	tw.tween_property(w, "position", av.global_position + fd * 0.55 + Vector3(0, 0.75, 0.1), 0.12).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(w, "rotation", Vector3(0, 0, -PI / 2 * fd.x), 0.12)
	tw.tween_property(w, "scale", Vector3.ONE * 1.6, 0.12)
	av.model.play_once("victory_pose", "celebrate")
	Audio.sfx("magic", 1.2)
	Audio.sfx("swoosh", 1.1)
	Fx.spawn(arena, "sparkle", av.global_position + fd * 1.0 + Vector3(0, 0.9, 0), 1.2)
	var lav: MinigameAvatar = avatars[loser]
	if hit_loser:
		impact(lav.global_position + Vector3(0, 0.9, 0), 1.0)
		Fx.spawn(arena, "hearts", lav.global_position + Vector3(0, 0.9, 0), 1.6)
		Fx.spawn(arena, "confetti", lav.global_position + Vector3(0, 0.6, 0), 0.5)
		lav.model.play_once("hit", "sad")
		Audio.sfx("pop", 0.9)
		var tl := create_tween()
		tl.tween_property(lav, "global_position", lav.global_position - fd * 0.6, 0.25).set_ease(Tween.EASE_OUT)


func _after_result() -> void:
	var top := -1
	for idx in duel:
		if int(wins[idx]) >= WIN_ROUNDS:
			top = idx
	if top >= 0 or round_n >= MAX_ROUNDS:
		if practice:
			for idx in duel:
				wins[idx] = 0
				scores[idx] = 0.0
			round_n = 0
			_start_round()
			return
		stage = OVER
		info.text = Loc.t("%s venceu!") % Game.players[top].display_name() if top >= 0 else Loc.t("Empate!")
		if top >= 0:
			Audio.sfx("fanfare_short")
			Fx.spawn(arena, "firework", avatars[top].global_position + Vector3(0, 2.0, 0))
		end_game()
		return
	_start_round()


# ------------------------------------------------------------------ IA
func _ai_think(i: int, _delta: float) -> void:
	if bool(ai_input[i].get("a", false)):
		ai_input[i] = {"a": false}
		return
	match stage:
		WAIT:
			if not ai_press_at.has(i):
				# a IA nao sabe quando a lanterna vai acender; as vezes se precipita (mais no facil)
				if Rng.chance((1.0 - ai_accuracy(i)) * 0.3):
					ai_press_at[i] = Rng.range_f(0.5, 4.0)
				else:
					ai_press_at[i] = INF
			if stage_t >= float(ai_press_at[i]):
				ai_input[i] = {"a": true}
				ai_press_at[i] = INF
		LIT:
			if not ai_rt.has(i):
				ai_rt[i] = ai_reaction(i) * Rng.range_f(0.9, 1.3) + 0.04
			if stage_t >= float(ai_rt[i]) and float(ai_rt[i]) > 0.0:
				ai_input[i] = {"a": true}
				ai_rt[i] = -1.0


# ------------------------------------------------------------------ resultado
func _compute_placements() -> Array:
	var out := [0, 0, 0, 0]
	if duel.size() < 2:
		for idx in duel:
			out[idx] = 1
		return out
	var a: int = duel[0]
	var b: int = duel[1]
	if int(wins[a]) == int(wins[b]):
		out[a] = 1
		out[b] = 1
	else:
		out[a] = 1 if int(wins[a]) > int(wins[b]) else 2
		out[b] = 1 if int(wins[b]) > int(wins[a]) else 2
	return out


func score_text(i: int) -> String:
	var w := int(wins.get(i, 0))
	var rt := float(best_rt.get(i, -1.0))
	if rt > 0.0:
		return Loc.dec(Loc.t("Vitórias %d · %.2f s") % [w, rt])
	return Loc.t("Vitórias %d") % w
