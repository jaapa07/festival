extends MinigameBase
## m21 Esconde-Esconde no Bau (1 contra 3).
## 1) ESCONDER: o cacador fica de OLHOS FECHADOS (venda, de costas para os baus). Cada jogador do trio
##    escolhe em segredo um bau livre (direcionais) e confirma com A.
## 2) Tela escura: o trio entra nos baus e TODOS os baus chacoalham igual (nada vaza).
## 3) PROCURAR: o cacador escolhe um bau (direcionais) e abre (A). Tem 3 tentativas.
##    Durante a busca os baus as vezes balancam sozinhos; baus ocupados balancam um pouco mais (pista visivel a todos).
## O cacador vence se achar a maioria do trio (2 de 3); senao vence o trio.

const XS := [-6.25, -3.75, -1.25, 1.25, 3.75, 6.25]
const HIDE_T := 8.0
const PICK_T := 9.0
const TRIES := 3
const HUNTER_POS := Vector3(0, 0, 3.6)
const WOBBLE_BUSY := 0.26
const WOBBLE_EMPTY := 0.15

enum { HIDE, BLINK, SEEK, OPENING, REVEAL, OVER }

var stage := HIDE
var stage_t := 0.0
var chests: Array = []        # {root, lid, pos, occupant, opened, wob}
var hunter := 0
var trio: Array = []
var cursor: Dictionary = {}    # idx -> bau
var confirmed: Dictionary = {} # idx -> bool
var markers: Dictionary = {}   # idx -> Node3D
var hunter_sel := 0
var hunter_marker: Node3D
var tries_left := TRIES
var caught: Array = []
var wobble_seen: Array = [0, 0, 0, 0, 0, 0]
var blindfold: MeshInstance3D
var fade: ColorRect
var sign_label: Label3D
var _clock := 0.0
var _busy := false
var _ai_plan: Dictionary = {}  # idx -> {target, wait}
var _round := 0


func _init() -> void:
	time_limit = 0.0
	camera_pos = Vector3(0, 7.2, 11.8)
	camera_look = Vector3(0, 0.6, -1.2)


func _chest_pos(k: int) -> Vector3:
	var x: float = XS[k]
	return Vector3(x, 0.11, -(2.4 - 0.05 * x * x))


func _setup_scene() -> void:
	var we := make_environment(Color("#4A78E8"), Color("#FFB98A"), Color("#E8C88A"), 0.95, 0.4)
	we.environment.tonemap_exposure = 0.9
	load_prop("res://assets/minigames/m21/m21.glb")
	var sb := StaticBody3D.new()
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = Vector3(34, 1, 22)
	cs.shape = bs
	cs.position = Vector3(0, -0.5, -3)
	sb.add_child(cs)
	arena.add_child(sb)
	# luzes das tochas
	for x in [-7.8, -2.5, 2.5, 7.8]:
		var l := OmniLight3D.new()
		l.light_color = Color("#FFB25A")
		l.light_energy = 1.3
		l.omni_range = 5.0
		l.position = Vector3(x, 2.2, -(2.4 - 0.05 * x * x * 0.9) - 1.6)
		arena.add_child(l)
	chests.clear()
	for k in XS.size():
		var p := _chest_pos(k)
		var root := load_prop("res://assets/minigames/m21/m21_chest.glb", null, p)
		var d := HUNTER_POS - p
		root.rotation.y = atan2(d.x, d.z)
		var lid: Node3D = root.find_child("dyn_lid", true, false)
		var num := Label3D.new()
		num.text = str(k + 1)
		num.font = load("res://assets/ui/fonts/baloo-2-latin-800-normal.woff2")
		num.font_size = 96
		num.outline_size = 22
		num.modulate = Color("#FFF6E5")
		num.outline_modulate = Color("#5A3A22")
		num.pixel_size = 0.006
		num.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		num.position = Vector3(0, 1.65, 0)
		root.add_child(num)
		chests.append({"root": root, "lid": lid, "pos": p, "occupant": -1, "opened": false, "wob": 0.0, "yaw": root.rotation.y})
	# jogadores
	hunter = solo_index()
	trio.clear()
	for i in participants:
		if int(i) != hunter:
			trio.append(int(i))
	var h := spawn_avatar(hunter, HUNTER_POS, Vector3.BACK)
	h.frozen = true
	blindfold = MeshInstance3D.new()
	var tm := TorusMesh.new()
	tm.inner_radius = 0.27
	tm.outer_radius = 0.37
	blindfold.mesh = tm
	blindfold.scale = Vector3(1, 0.55, 1)
	blindfold.position = Vector3(0, 0.78, 0)
	blindfold.material_override = Toon.flat(Color("#8A4FFF"))
	h.model.add_child(blindfold)
	for k in trio.size():
		var av := spawn_avatar(trio[k], Vector3(-3.0 + k * 3.0, 0.1, 1.2), Vector3.BACK)
		av.frozen = true
	# placa de estado acima do cacador
	sign_label = Label3D.new()
	sign_label.font = load("res://assets/ui/fonts/baloo-2-latin-800-normal.woff2")
	sign_label.font_size = 72
	sign_label.outline_size = 18
	sign_label.outline_modulate = Color("#5A3A22")
	sign_label.pixel_size = 0.006
	sign_label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	sign_label.no_depth_test = true
	sign_label.position = HUNTER_POS + Vector3(0, 2.3, 0)
	arena.add_child(sign_label)
	# cortina escura (instante dos "olhos fechados" para todos)
	var cl := CanvasLayer.new()
	cl.layer = 15
	arena.add_child(cl)
	fade = ColorRect.new()
	fade.color = Color(0.05, 0.02, 0.08, 0.0)
	fade.set_anchors_preset(Control.PRESET_FULL_RECT)
	fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	cl.add_child(fade)
	hunter_marker = load_prop("res://assets/props/arrow.glb")
	hunter_marker.scale = Vector3.ONE * 1.6
	hunter_marker.visible = false
	_round = 0
	markers.clear()
	_start_round()


func _make_marker(idx: int) -> Node3D:
	var n := Node3D.new()
	arena.add_child(n)
	var cone := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = 0.28
	cm.bottom_radius = 0.0
	cm.height = 0.5
	cone.mesh = cm
	var col: Color = Game.players[idx].color()
	cone.material_override = Toon.flat(col, 0.4)
	n.add_child(cone)
	var l := Label3D.new()
	l.text = (Loc.t("J%d") % (idx + 1)) if not is_ai(idx) else "CPU"
	l.font = load("res://assets/ui/fonts/baloo-2-latin-800-normal.woff2")
	l.font_size = 56
	l.outline_size = 14
	l.modulate = col.lightened(0.3)
	l.outline_modulate = Color("#5A3A22")
	l.pixel_size = 0.005
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.position = Vector3(0, 0.5, 0)
	n.add_child(l)
	return n


## Prepara uma rodada (tambem usado para repetir no treino).
func _start_round() -> void:
	_round += 1
	stage = HIDE
	stage_t = 0.0
	_busy = false
	tries_left = TRIES
	caught.clear()
	wobble_seen = [0, 0, 0, 0, 0, 0]
	_ai_plan.clear()
	for c in chests:
		c["occupant"] = -1
		c["opened"] = false
		c["wob"] = 0.0
		(c["lid"] as Node3D).rotation.x = 0.0
	for m in markers.values():
		if is_instance_valid(m):
			(m as Node3D).queue_free()
	markers.clear()
	cursor.clear()
	confirmed.clear()
	var starts := [1, 2, 4, 3]
	for k in trio.size():
		var idx: int = trio[k]
		var av: MinigameAvatar = avatars[idx]
		av.visible = true
		av.global_position = Vector3(-3.0 + k * 3.0, 0.1, 1.2)
		av.velocity = Vector3.ZERO
		av.face(Vector3.FORWARD)
		av.model.play("idle")
		cursor[idx] = starts[k % 4]
		confirmed[idx] = false
		markers[idx] = _make_marker(idx)
		scores[idx] = 0.0
	scores[hunter] = 0.0
	var h: MinigameAvatar = avatars[hunter]
	h.global_position = HUNTER_POS
	h.face(Vector3.BACK)
	h.model.play("idle_bored")
	blindfold.visible = true
	hunter_marker.visible = false
	hunter_sel = 2
	sign_label.text = Loc.t("OLHOS FECHADOS!")
	sign_label.modulate = Color("#C9A8FF")


func _on_play_start() -> void:
	if stage == HIDE and stage_t < 0.1:
		hud.big_text(Loc.t("Escondam-se!"), Color("#FFE94A"), 0.9)


func _play_process(delta: float) -> void:
	_clock += delta
	stage_t += delta
	match stage:
		HIDE:
			_process_hide(delta)
		SEEK:
			_process_seek(delta)
	# balancos (visual)
	for k in chests.size():
		var c: Dictionary = chests[k]
		var root: Node3D = c["root"]
		var w: float = c["wob"]
		if w > 0.0:
			c["wob"] = maxf(0.0, w - delta)
			root.rotation.z = sin(w * 40.0) * 0.07 * (w / 0.45)
		else:
			root.rotation.z = 0.0
	# marcadores
	for idx in markers:
		var m: Node3D = markers[idx]
		var cp: Vector3 = _chest_pos(int(cursor.get(idx, 0)))
		var off := Vector3((trio.find(idx) - 1) * 0.35, 2.2 + sin(_clock * 4.0 + idx) * 0.1, 0)
		m.position = m.position.lerp(cp + off, 1.0 - exp(-16.0 * delta)) if m.position.length() > 0.01 else cp + off
		m.scale = Vector3.ONE * (1.25 if bool(confirmed.get(idx, false)) else 1.0)
	if hunter_marker.visible:
		var hp := _chest_pos(hunter_sel) + Vector3(0, 2.4 + sin(_clock * 5.0) * 0.15, 0)
		hunter_marker.position = hunter_marker.position.lerp(hp, 1.0 - exp(-14.0 * delta))
		hunter_marker.rotation.y += delta * 2.5


# ------------------------------------------------------------------ fase esconder
func _process_hide(_delta: float) -> void:
	var left := maxf(0.0, HIDE_T - stage_t)
	sign_label.text = Loc.t("OLHOS FECHADOS!  %d") % int(ceil(left))
	for idx in trio:
		if bool(confirmed[idx]):
			continue
		var step := 0
		if just(idx, "left") or just(idx, "up"):
			step = -1
		elif just(idx, "right") or just(idx, "down"):
			step = 1
		if step != 0:
			cursor[idx] = posmod(int(cursor[idx]) + step, XS.size())
			if not is_ai(idx):
				Audio.sfx("ui_move", 1.0, -8.0)
		if just(idx, "a"):
			if _taken_by_other(idx, int(cursor[idx])):
				Audio.sfx("buzzer", 1.2, -6.0)
			else:
				confirmed[idx] = true
				Audio.sfx("ui_confirm", 1.0, -4.0)
				(avatars[idx] as MinigameAvatar).model.play_once("wave", "idle")
	var all := true
	for idx in trio:
		if not bool(confirmed[idx]):
			all = false
	if (all and stage_t > 1.0) or stage_t >= HIDE_T:
		_finish_hide()


func _taken_by_other(idx: int, k: int) -> bool:
	for j in trio:
		if j != idx and bool(confirmed[j]) and int(cursor[j]) == k:
			return true
	return false


func _finish_hide() -> void:
	stage = BLINK
	stage_t = 0.0
	# quem nao confirmou fica no bau do cursor (ou no livre mais perto)
	for idx in trio:
		if not bool(confirmed[idx]):
			var k: int = cursor[idx]
			var tries := 0
			while _taken_by_other(idx, k) and tries < 6:
				k = posmod(k + 1, XS.size())
				tries += 1
			cursor[idx] = k
			confirmed[idx] = true
	_blink.call_deferred()


func _blink() -> void:
	Audio.sfx("swoosh")
	var tw := create_tween()
	tw.tween_property(fade, "color:a", 1.0, 0.35)
	await tw.finished
	for idx in trio:
		var k: int = cursor[idx]
		chests[k]["occupant"] = idx
		(avatars[idx] as MinigameAvatar).visible = false
	for m in markers.values():
		(m as Node3D).visible = false
	# todos os baus chacoalham igual: sem pistas
	for c in chests:
		c["wob"] = 0.45
	Audio.sfx("chest_close", 1.0)
	await get_tree().create_timer(0.25).timeout
	Audio.sfx("chest_close", 0.9)
	await get_tree().create_timer(0.3).timeout
	if not is_instance_valid(fade):
		return
	var tw2 := create_tween()
	tw2.tween_property(fade, "color:a", 0.0, 0.35)
	blindfold.visible = false
	var h: MinigameAvatar = avatars[hunter]
	h.face(Vector3.FORWARD)
	h.model.play("idle")
	Fx.spawn(arena, "sparkle", HUNTER_POS + Vector3(0, 1.0, 0))
	await tw2.finished
	stage = SEEK
	stage_t = 0.0
	hunter_marker.visible = true
	hunter_marker.position = _chest_pos(hunter_sel) + Vector3(0, 2.4, 0)
	_update_sign()
	hud.big_text(Loc.t("Procure!"), Color("#FF6BB5"), 0.7)


func _update_sign() -> void:
	sign_label.text = Loc.t("Tentativas: %d") % tries_left
	sign_label.modulate = Color("#FFE94A")


# ------------------------------------------------------------------ fase procurar
func _process_seek(delta: float) -> void:
	# pistas: baus fechados balancam de vez em quando (ocupados um pouco mais)
	for k in chests.size():
		var c: Dictionary = chests[k]
		if bool(c["opened"]) or float(c["wob"]) > 0.0:
			continue
		var rate := WOBBLE_BUSY if int(c["occupant"]) >= 0 else WOBBLE_EMPTY
		if Rng.chance(rate * delta):
			c["wob"] = 0.45
			wobble_seen[k] += 1
			Audio.sfx("step", 0.7, -6.0)
			Fx.spawn(arena, "dust_step", (c["pos"] as Vector3) + Vector3(0, 0.2, 0.5))
	if _busy:
		return
	if just(hunter, "left") or just(hunter, "up"):
		_move_hunter_sel(-1)
	elif just(hunter, "right") or just(hunter, "down"):
		_move_hunter_sel(1)
	if bool(chests[hunter_sel]["opened"]):
		_move_hunter_sel(1)
	if just(hunter, "a") or stage_t >= PICK_T:
		_open(hunter_sel)


func _move_hunter_sel(step: int) -> void:
	for n in XS.size():
		hunter_sel = posmod(hunter_sel + step, XS.size())
		if not bool(chests[hunter_sel]["opened"]):
			break
	Audio.sfx("ui_move", 1.0, -8.0)


func _open(k: int) -> void:
	_busy = true
	stage = OPENING
	tries_left -= 1
	_update_sign()
	_do_open(k)


func _do_open(k: int) -> void:
	var c: Dictionary = chests[k]
	var h: MinigameAvatar = avatars[hunter]
	var cp: Vector3 = c["pos"]
	var front := cp + (HUNTER_POS - cp).normalized() * 1.25
	front.y = 0.0
	h.face(front - h.global_position)
	h.model.play("walk")
	var tw := create_tween()
	tw.tween_property(h, "global_position", front, 0.45)
	await tw.finished
	if not is_instance_valid(h):
		return
	h.face(cp - front)
	h.model.play("idle")
	Audio.sfx("drumroll", 1.0, -2.0)
	c["wob"] = 0.45
	await get_tree().create_timer(0.75).timeout
	if not is_instance_valid(h):
		return
	c["opened"] = true
	Audio.sfx("chest_open")
	var lid: Node3D = c["lid"]
	var tl := create_tween()
	tl.tween_property(lid, "rotation:x", -1.9, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	var occ: int = c["occupant"]
	if occ >= 0:
		caught.append(occ)
		scores[hunter] = float(caught.size())
		scores[occ] = 0.0
		_pop_out(occ, k, false)
		h.model.play_once("celebrate", "idle")
		Audio.sfx("boing")
		Audio.sfx("cheer", 1.0, -6.0)
		Fx.spawn(arena, "confetti", cp + Vector3(0, 1.2, 0), 0.6)
		hud.big_text(Loc.t("ACHOU!"), Color("#FF4A5A"), 0.7)
	else:
		Fx.spawn(arena, "smoke", cp + Vector3(0, 0.9, 0), 0.6)
		Audio.sfx("wrong")
		h.model.play_once("sad", "idle")
		hud.big_text(Loc.t("Vazio!"), Color("#9DF3FF"), 0.6)
	await get_tree().create_timer(1.2).timeout
	if not is_instance_valid(h):
		return
	var tb := create_tween()
	h.face(HUNTER_POS - h.global_position)
	h.model.play("walk")
	tb.tween_property(h, "global_position", HUNTER_POS, 0.4)
	await tb.finished
	if not is_instance_valid(h):
		return
	h.face(Vector3.FORWARD)
	h.model.play("idle")
	if tries_left <= 0 or caught.size() >= trio.size():
		_reveal()
	else:
		stage = SEEK
		stage_t = 0.0
		_busy = false
		if bool(chests[hunter_sel]["opened"]):
			_move_hunter_sel(1)


func _pop_out(idx: int, k: int, happy: bool) -> void:
	var av: MinigameAvatar = avatars[idx]
	var cp: Vector3 = _chest_pos(k)
	var out := cp + (HUNTER_POS - cp).normalized() * 1.1 + Vector3((trio.find(idx) - 1) * 0.2, 0, 0)
	out.y = 0.1
	av.visible = true
	av.global_position = cp + Vector3(0, 0.5, 0)
	av.face(HUNTER_POS - cp)
	av.model.play("jump")
	var tw := create_tween()
	tw.tween_property(av, "global_position", cp + Vector3(0, 1.6, 0) + (out - cp) * 0.5, 0.22).set_ease(Tween.EASE_OUT)
	tw.tween_property(av, "global_position", out, 0.22).set_ease(Tween.EASE_IN)
	tw.tween_callback(func() -> void:
		if is_instance_valid(av):
			av.model.play("celebrate" if happy else "sad")
			Fx.spawn(arena, "landing_puff", out))


func _reveal() -> void:
	stage = REVEAL
	stage_t = 0.0
	hunter_marker.visible = false
	var any := false
	for k in chests.size():
		var c: Dictionary = chests[k]
		var occ: int = c["occupant"]
		if occ >= 0 and not (occ in caught):
			any = true
			scores[occ] = 1.0
			c["opened"] = true
			var tl := create_tween()
			tl.tween_property(c["lid"] as Node3D, "rotation:x", -1.9, 0.25)
			_pop_out(occ, k, true)
			Fx.spawn(arena, "firework", _chest_pos(k) + Vector3(0, 1.5, 0), 0.6)
	var hunter_won := _hunter_won()
	sign_label.text = Loc.t("Caçador venceu!") if hunter_won else Loc.t("O trio escapou!")
	if any:
		Audio.sfx("fanfare_short")
	await get_tree().create_timer(2.2).timeout
	if not is_instance_valid(sign_label):
		return
	if practice:
		_start_round()
		return
	stage = OVER
	end_game()


func _hunter_won() -> bool:
	return caught.size() * 2 > trio.size()


# ------------------------------------------------------------------ IA
func _release(i: int) -> bool:
	if not ai_input[i].is_empty():
		ai_input[i] = {}
		return true
	return false


func _ai_think(i: int, delta: float) -> void:
	if _release(i):
		return
	if i == hunter:
		_ai_hunter(i, delta)
		return
	if stage != HIDE or bool(confirmed.get(i, true)):
		return
	if not _ai_plan.has(i):
		# escolhe um bau livre ao acaso (sem saber o que o cacador fara)
		var free: Array = []
		for k in XS.size():
			if not _taken_by_other(i, k):
				free.append(k)
		_ai_plan[i] = {"target": Rng.pick(free), "wait": Rng.range_f(0.8, 3.0)}
	var plan: Dictionary = _ai_plan[i]
	plan["wait"] = float(plan["wait"]) - delta
	if float(plan["wait"]) > 0.0 or not ai_tick(i, delta):
		return
	var tgt: int = plan["target"]
	if _taken_by_other(i, tgt):
		_ai_plan.erase(i)
		return
	var cur: int = cursor[i]
	if cur < tgt:
		ai_input[i] = {"right": true}
	elif cur > tgt:
		ai_input[i] = {"left": true}
	else:
		ai_input[i] = {"a": true}


func _ai_hunter(i: int, delta: float) -> void:
	if stage != SEEK or _busy:
		_ai_plan.erase(i)
		return
	if not _ai_plan.has(i):
		_ai_plan[i] = {"target": -1, "wait": Rng.range_f(1.5, 3.5)}
	var plan: Dictionary = _ai_plan[i]
	plan["wait"] = float(plan["wait"]) - delta
	if float(plan["wait"]) > 0.0 or not ai_tick(i, delta):
		return
	if int(plan["target"]) < 0 or bool(chests[int(plan["target"])]["opened"]):
		# decide pelo que viu: balancos observados (informacao publica) + palpite
		var w_level: float = [0.1, 0.35, 0.6][clampi(ai_level(i), 0, 2)]
		var best := -1
		var best_v := -INF
		for k in chests.size():
			if bool(chests[k]["opened"]):
				continue
			var v: float = 1.0 + w_level * float(wobble_seen[k]) + Rng.range_f(0.0, 1.2)
			if v > best_v:
				best_v = v
				best = k
		plan["target"] = best
	var tgt: int = plan["target"]
	if tgt < 0:
		return
	if hunter_sel < tgt:
		ai_input[i] = {"right": true}
	elif hunter_sel > tgt:
		ai_input[i] = {"left": true}
	else:
		ai_input[i] = {"a": true}
		_ai_plan.erase(i)


# ------------------------------------------------------------------ resultado
func _compute_placements() -> Array:
	return team_places(0 if _hunter_won() else 1)


func score_text(i: int) -> String:
	if is_solo(i):
		return Loc.t("Achou %d · %d tent.") % [caught.size(), tries_left]
	match stage:
		HIDE:
			return Loc.t("Pronto!") if bool(confirmed.get(i, false)) else Loc.t("Escolhendo...")
		BLINK, SEEK, OPENING:
			return Loc.t("Achado!") if i in caught else Loc.t("Escondido")
	return Loc.t("Achado!") if i in caught else Loc.t("Salvo!")
