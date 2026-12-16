extends MinigameBase
## m16 Cabo de Guerra no Lago (2x2): cada dupla segura a corda no seu pier. Um tambor marca o ritmo e um
## anel encolhe sobre o alvo de cada equipe. Apertar A no tempo certo = puxao forte ("Perfeito!"),
## fora do tempo = puxao fraco, apertar duas vezes na mesma batida = tropeco. Se os dois parceiros
## acertarem a mesma batida ganham bonus de SINCRONIA. Quem arrastar a outra dupla ate a borda do pier
## a derruba no lago. Fim do tempo: vence quem tiver puxado a fita para o seu lado (quase no meio = empate).

const Kit := preload("res://scripts/minigames/games/duo_kit.gd")

const DECK_Y := 0.45
const LOSE_AT := 2.6
const PULL := 0.16
const PERFECT_W := 0.075
const GOOD_W := 0.16

var offset := 0.0           # >0: fita foi para o lado vermelho
var offset_v := 0.0
var beat_t := 0.0           # tempo musical
var period := 0.78
var last_beat := 0.0
var beat_count := 0
var pressed_beat: Array = [-1, -1, -1, -1]
var beat_grade: Array = [{}, {}]   # beat -> lista de notas boas por equipe
var rope: Node3D
var drum: Node3D
var approach: Array = []
var targets: Array = []
var slots: Dictionary = {}  # jogador -> 0 (frente) / 1 (tras)
var lean: Array = [0.0, 0.0, 0.0, 0.0]
var ai_plan: Array = [-1.0, -1.0, -1.0, -1.0]
var ai_plan_beat: Array = [-1, -1, -1, -1]
var fallen := -1
var _t := 0.0


func _init() -> void:
	time_limit = 40.0
	camera_pos = Vector3(0, 7.2, 10.8)
	camera_look = Vector3(0, 0.7, -0.2)


func _side(t: int) -> float:
	return -1.0 if t == 0 else 1.0


func _setup_scene() -> void:
	offset = 0.0
	offset_v = 0.0
	beat_t = 0.0
	period = 0.78
	last_beat = 0.0
	beat_count = 0
	pressed_beat = [-1, -1, -1, -1]
	beat_grade = [{}, {}]
	lean = [0.0, 0.0, 0.0, 0.0]
	ai_plan = [-1.0, -1.0, -1.0, -1.0]
	ai_plan_beat = [-1, -1, -1, -1]
	fallen = -1
	_t = 0.0
	make_environment(Color("#5FB8FF"), Color("#D8F2FF"), Color("#8FD06A"), 1.25, 0.65)
	var level := load_prop("res://assets/minigames/m16/m16.glb")
	Kit.apply_water(level, Color("#2E8FD0"), Color("#7FD8FF"), 0.88)
	rope = load_prop("res://assets/minigames/m16/m16_rope.glb")
	rope.position = Vector3(0, DECK_Y + 0.62, 0.0)
	drum = load_prop("res://assets/minigames/m16/m16_drum.glb")
	drum.position = Vector3(0, 0.8, -7.6)
	var floor := StaticBody3D.new()
	for sx in [-1.0, 1.0]:
		var cs := CollisionShape3D.new()
		var bs := BoxShape3D.new()
		bs.size = Vector3(10, 0.4, 4.2)
		cs.shape = bs
		cs.position = Vector3(sx * 8.0, DECK_Y - 0.2, 0)
		floor.add_child(cs)
	arena.add_child(floor)
	approach.clear()
	targets.clear()
	for t in 2:
		var base := Vector3(_side(t) * 6.2, DECK_Y + 0.03, 1.55)
		var tr := Kit.ring(0.5, 0.64, Color("#FFF6E5"), 1.0)
		arena.add_child(tr)
		tr.position = base
		targets.append(tr)
		var ap := Kit.ring(0.5, 0.62, team_color(t), 1.8)
		arena.add_child(ap)
		ap.position = base + Vector3(0, 0.02, 0)
		approach.append(ap)
	slots.clear()
	var cnt := {0: 0, 1: 0}
	for i in participants:
		var t := int(teams[int(i)])
		slots[int(i)] = int(cnt[t])
		cnt[t] = int(cnt[t]) + 1
		var av := spawn_avatar(int(i), _stand_pos(int(i)), Vector3(-_side(t), 0, 0))
		av.auto_anim = false
		av.model.play("idle")


func _stand_pos(i: int) -> Vector3:
	var t := int(teams[i])
	var s := _side(t)
	var k := int(slots.get(i, 0))
	return Vector3(s * (5.3 + k * 1.6) + offset, DECK_Y + 0.02, 0.32 if k == 0 else -0.32)


# ------------------------------------------------------------ jogo
func _play_process(delta: float) -> void:
	_t += delta
	if fallen >= 0:
		return
	# ritmo (acelera aos poucos)
	beat_t += delta
	var played := time_limit - time_left if phase == Phase.PLAY else _t
	period = lerpf(0.78, 0.52, clampf(played / time_limit, 0.0, 1.0))
	if beat_t - last_beat >= period:
		last_beat += period
		beat_count += 1
		Audio.sfx("tick", 0.65, -2.0)
		Fx.squash(drum, 0.18, 0.2)
	var to_next := (last_beat + period) - beat_t
	var f := clampf(to_next / period, 0.0, 1.0)
	for t in 2:
		var ap: Node3D = approach[t]
		var s := 1.0 + f * 1.8
		ap.scale = Vector3(s, 0.15, s)
		var tr: Node3D = targets[t]
		var flash := clampf(1.0 - (beat_t - last_beat) / 0.12, 0.0, 1.0)
		tr.scale = Vector3.ONE * (1.0 + flash * 0.15) * Vector3(1, 0.15, 1)
	# puxoes
	for i in participants:
		var idx := int(i)
		if just(idx, "a"):
			_pull(idx)
	offset += offset_v * delta
	offset_v = lerpf(offset_v, 0.0, 1.0 - exp(-5.0 * delta))
	rope.position.x = offset
	rope.position.y = DECK_Y + 0.62 + sin(_t * 9.0) * 0.015
	for i in participants:
		var idx := int(i)
		var av: MinigameAvatar = avatars[idx]
		var t := int(teams[idx])
		lean[idx] = lerpf(float(lean[idx]), 0.0, 1.0 - exp(-6.0 * delta))
		av.global_position = av.global_position.lerp(_stand_pos(idx), 1.0 - exp(-12.0 * delta))
		av.velocity = Vector3.ZERO
		av.rotation.z = -_side(t) * (0.18 + float(lean[idx]))
		av.face(Vector3(-_side(t), 0, 0))
	if absf(offset) >= LOSE_AT:
		_fall(0 if offset > 0 else 1)


func _pull(i: int) -> void:
	var t := int(teams[i])
	var av: MinigameAvatar = avatars[i]
	var to_last := beat_t - last_beat
	var to_next := (last_beat + period) - beat_t
	var near_beat := beat_count if to_last <= to_next else beat_count + 1
	var dt := minf(to_last, to_next)
	var power := 0.0
	var txt := ""
	var col := Color.WHITE
	if int(pressed_beat[i]) == near_beat:
		power = -0.25
		txt = Loc.t("Tropeço!")
		col = Color("#FF8A5B")
		av.model.play_once("hit", "idle")
		Audio.sfx("bonk", 1.2, -6.0)
	elif dt <= PERFECT_W:
		power = 1.0
		txt = Loc.t("Perfeito!")
		col = Color("#FFE94A")
		Audio.sfx("rope", 1.05)
	elif dt <= GOOD_W:
		power = 0.6
		txt = Loc.t("Bom")
		col = Color("#B6F28A")
		Audio.sfx("rope", 0.95, -3.0)
	else:
		power = 0.15
		txt = Loc.t("Fora")
		col = Color("#C9D6EA")
		Audio.sfx("swoosh", 0.8, -8.0)
	pressed_beat[i] = near_beat
	if power >= 0.6:
		var lst: Array = beat_grade[t].get(near_beat, [])
		if not (i in lst):
			lst.append(i)
		beat_grade[t][near_beat] = lst
		if lst.size() >= 2:
			power += 0.5
			Kit.popup(arena, Loc.t("SINCRONIA!"), Vector3(_side(t) * 6.2, 2.9, 0), team_color(t).lightened(0.3), 72)
			Audio.sfx("magic", 1.2, -4.0)
			Fx.spawn(arena, "sparkle", rope.global_position + Vector3(_side(t) * 5.5, 0, 0))
	scores[i] = float(scores[i]) + maxf(0.0, power)
	offset_v += _side(t) * power * PULL * 6.0
	lean[i] = 0.25 * maxf(0.2, power)
	Kit.popup(arena, txt, av.global_position + Vector3(0, 1.9, 0), col, 48)
	Fx.spawn(arena, "dust_step", av.global_position + Vector3(0, 0.1, 0))
	if power >= 1.0:
		Kit.shake(cam, 0.06, 0.15)


func _fall(loser: int) -> void:
	fallen = loser
	Audio.sfx("whoosh")
	var s := _side(loser)
	for i in participants:
		var idx := int(i)
		var av: MinigameAvatar = avatars[idx]
		if int(teams[idx]) == loser:
			av.model.play("jump")
			var k := int(slots.get(idx, 0))
			var land := Vector3(s * (1.6 - k * 0.5), -0.75, av.global_position.z + (0.6 if k == 0 else -0.6))
			var tw := av.create_tween()
			tw.tween_property(av, "global_position", Vector3(s * 2.6, 1.8, av.global_position.z), 0.3 + k * 0.08).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
			tw.tween_property(av, "global_position", land, 0.3).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
			tw.tween_callback(func() -> void:
				Fx.spawn(arena, "splash", land + Vector3(0, 0.5, 0), 1.6)
				Audio.sfx("splash")
				impact(land + Vector3(0, 0.6, 0), 0.8)
				av.model.play("sad"))
		else:
			av.model.play("celebrate")
	var rtw := rope.create_tween()
	rtw.tween_property(rope, "position", rope.position + Vector3(-s * 1.5, -0.3, 0), 0.4)
	Fx.spawn(arena, "confetti", Vector3(-s * 7.0, 2.0, 0), 0.6)
	if practice:
		get_tree().create_timer(1.6).timeout.connect(_practice_restart)
	else:
		get_tree().create_timer(1.1).timeout.connect(end_game)


func _practice_restart() -> void:
	if not practice or not is_inside_tree():
		return
	offset = 0.0
	offset_v = 0.0
	fallen = -1
	rope.position = Vector3(0, DECK_Y + 0.62, 0)
	for i in participants:
		var av: MinigameAvatar = avatars[int(i)]
		av.global_position = _stand_pos(int(i))
		av.model.play("idle")


# ------------------------------------------------------------ IA
func _ai_think(i: int, _delta: float) -> void:
	ai_input[i] = {"a": false}
	if fallen >= 0:
		return
	var next_beat := beat_count + 1
	if int(ai_plan_beat[i]) != next_beat:
		# planeja a proxima batida: erro de tempo e chance de errar dependem do nivel
		ai_plan_beat[i] = next_beat
		var lvl := clampi(ai_level(i), 0, 2)
		var sigma: float = [0.11, 0.065, 0.035][lvl]
		var skip: float = [0.22, 0.1, 0.03][lvl]
		if randf() < skip:
			ai_plan[i] = -1.0
		else:
			ai_plan[i] = last_beat + period + randfn(0.0, sigma)
	if float(ai_plan[i]) > 0.0 and beat_t >= float(ai_plan[i]):
		ai_plan[i] = -1.0
		ai_input[i] = {"a": true}


# ------------------------------------------------------------ resultado
func _compute_placements() -> Array:
	if fallen >= 0:
		return team_places(1 - fallen)
	if absf(offset) < 0.25:
		return team_places(-1)
	return team_places(1 if offset > 0 else 0)


func score_text(i: int) -> String:
	var t := clampi(int(teams[i]), 0, 1)
	var share := clampf(0.5 + offset / LOSE_AT * 0.5 * _side(t), 0.0, 1.0)
	return Loc.t("Equipe %d%%") % int(round(share * 100.0))
