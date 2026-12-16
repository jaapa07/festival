class_name MinigameBase
extends Node3D
## Base de todos os minigames.
## Fluxo: INTRO (regras + treino) -> COUNTDOWN 3-2-1 -> PLAY -> FINISH -> RESULTS -> finished.emit({"placements": [...]})
##
## Como criar um minigame (ver scripts/minigames/m01_corrida_lanternas.gd como exemplo):
##   extends MinigameBase
##   func _setup_scene(): monte o cenario e os avatares (spawn_avatar).
##   func _on_play_start(): opcional.
##   func _play_process(delta): logica a cada quadro durante PLAY (use axis(i), pressed(i,"a"), just(i,"a")).
##   func _ai_think(i, delta): preencha ai_input[i] para jogadores CPU (axis, a, b).
##   func _compute_placements() -> Array: lugar (1..4) por indice de jogador. Use os helpers places_from_scores/team_places.
##   Chame end_game() quando a disputa acabar (ou deixe o tempo acabar se time_limit > 0).

signal finished(result: Dictionary)

enum Phase { INTRO, PRACTICE, COUNTDOWN, PLAY, FINISH, RESULTS, DONE }

const _Kit := preload("res://scripts/minigames/games/duo_kit.gd")

var minigame_id: String = ""
var kind: String = "ffa"            # ffa | 2v2 | 1v3 | duel
var context: String = "arena"       # board | arena | campaign
var teams: Array = [0, 1, 2, 3]     # por indice de jogador (1v3: 0 = solo, 1 = trio)
var participants: Array = [0, 1, 2, 3]
var phase: int = Phase.INTRO
var practice := false

@export var time_limit: float = 30.0
@export var higher_is_better := true
@export var camera_pos := Vector3(0, 12, 12)
@export var camera_look := Vector3(0, 0, 0)

var time_left := 0.0
var scores: Array = [0.0, 0.0, 0.0, 0.0]
var eliminated: Array = [false, false, false, false]
var finish_order: Array = []        # indices na ordem em que terminaram
var ai_input: Array = [{}, {}, {}, {}]
var avatars: Dictionary = {}        # indice -> MinigameAvatar
var cam: Camera3D
var hud: MinigameHUD
var _ending := false
var _paused := false
var _ai_timers: Array = [0.0, 0.0, 0.0, 0.0]
var _prev_ai: Array = [{}, {}, {}, {}]
var arena: Node3D                   # raiz do cenario
var dressing: ArenaDressing         # plateia/horizonte (so em arenas configuradas)
var _last_scores: Array = [0.0, 0.0, 0.0, 0.0]
var _last_elim: Array = [false, false, false, false]
var _hitstop := false
var _hitstop_prev := 1.0


func configure(id: String, k: String, teams_or_pair: Array, ctx: String = "arena") -> void:
	minigame_id = id
	kind = k
	context = ctx
	if k == "duel":
		participants = teams_or_pair.duplicate()
		teams = [0, 0, 0, 0]
		for i in participants.size():
			teams[int(participants[i])] = i
	else:
		participants = range(Game.players.size())
		teams = teams_or_pair.duplicate() if teams_or_pair.size() >= 4 else [0, 1, 2, 3]
		if k == "ffa":
			teams = [0, 1, 2, 3]


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_PAUSABLE
	add_to_group("minigame")
	if minigame_id == "":
		# executado direto (F6 / testes): configura com jogadores padrao
		if Game.players.is_empty():
			Game.default_players(1)
		var guess := str(scene_file_path.get_file().get_basename())
		minigame_id = guess
		var info := Data.minigame_info(guess)
		var k := str(info.get("type", "ffa"))
		configure(guess, k, [0, 1] if k == "duel" else ([0, 0, 1, 1] if k == "2v2" else ([0, 1, 1, 1] if k == "1v3" else [0, 1, 2, 3])), "arena")
	arena = Node3D.new()
	arena.name = "Arena"
	add_child(arena)
	if get_node_or_null("Camera") == null:
		cam = Camera3D.new()
		cam.name = "Camera"
		cam.fov = 50
		add_child(cam)
		cam.position = camera_pos
		cam.look_at_from_position(camera_pos, camera_look)
	else:
		cam = get_node("Camera")
	cam.current = true
	hud = MinigameHUD.new()
	add_child(hud)
	_setup_scene()
	dressing = ArenaDressing.apply(self, minigame_id)
	hud.setup(self)
	Audio.play_music(str(Data.minigame_info(minigame_id).get("music", "minigame_calmo")))
	if Game.headless_sim:
		return
	_run_flow.call_deferred()


# ------------------------------------------------------------ virtuais
func _setup_scene() -> void:
	pass


func _on_play_start() -> void:
	pass


func _play_process(_delta: float) -> void:
	pass


func _ai_think(_i: int, _delta: float) -> void:
	pass


func _compute_placements() -> Array:
	return places_from_scores()


## Texto curto exibido no HUD de cada jogador (ex.: pontos). Padrao: score inteiro.
func score_text(i: int) -> String:
	return str(int(scores[i]))


# ------------------------------------------------------------ fluxo
func _run_flow() -> void:
	while true:
		phase = Phase.INTRO
		var choice: String = await hud.show_intro(true)
		if choice == "practice":
			await _run_practice()
			_reset_for_real()
			continue
		break
	await _countdown()
	phase = Phase.PLAY
	time_left = time_limit
	_on_play_start()


func _run_practice() -> void:
	practice = true
	phase = Phase.PRACTICE
	time_left = 20.0
	hud.show_practice(true)
	_on_play_start()
	var t := 0.0
	while t < 20.0:
		await get_tree().process_frame
		t += get_process_delta_time()
		if t > 0.5 and (InputRouter.any_just("start", Game.humans()) or InputRouter.any_just("b", Game.humans())):
			break
	hud.show_practice(false)
	practice = false


## Reinicia o estado para a disputa valendo (chamado apos o treino). Subclasses podem estender.
func _reset_for_real() -> void:
	scores = [0.0, 0.0, 0.0, 0.0]
	eliminated = [false, false, false, false]
	finish_order.clear()
	_ending = false
	ai_input = [{}, {}, {}, {}]
	_prev_ai = [{}, {}, {}, {}]
	_ai_timers = [0.0, 0.0, 0.0, 0.0]
	for c in arena.get_children():
		c.queue_free()
	avatars.clear()
	await get_tree().process_frame
	_setup_scene()
	hud.refresh_scores()


func _countdown() -> void:
	if hud and hud._timer_panel:
		hud._timer_panel.visible = time_limit > 0
	phase = Phase.COUNTDOWN
	for n in ["3", "2", "1"]:
		Audio.sfx("countdown")
		await hud.big_text(n, Color.WHITE, 0.7)
	Audio.sfx("countdown_go")
	hud.big_text(Loc.t("JÁ!"), Color("#FFE94A"), 0.6)


func _physics_process(delta: float) -> void:
	if phase != Phase.PLAY and phase != Phase.PRACTICE:
		return
	if phase == Phase.PLAY and InputRouter.any_just("start", Game.humans()) and not _paused:
		_open_pause()
		return
	for i in participants:
		var idx := int(i)
		if Game.players[idx].is_ai and not eliminated[idx]:
			_prev_ai[idx] = ai_input[idx].duplicate()
			_ai_think(idx, delta)
	_play_process(delta)
	if dressing and phase == Phase.PLAY:
		_crowd_watch()
	if phase == Phase.PLAY:
		if time_limit > 0.0:
			time_left -= delta
			if time_left <= 0.0:
				time_left = 0.0
				end_game()
		hud.update_timer(time_left, time_limit)


## Plateia reage a pontos e eliminacoes.
func _crowd_watch() -> void:
	var big := false
	var any := false
	for i in participants:
		var idx := int(i)
		var d := float(scores[idx]) - float(_last_scores[idx])
		if absf(d) >= 1.0:
			any = true
			_last_scores[idx] = scores[idx]
		if eliminated[idx] and not _last_elim[idx]:
			big = true
			_last_elim[idx] = true
	if big or any:
		dressing.cheer(1.0 if big else 0.5)


## Golpe/impacto forte: tranco de camera, faiscas, pausa curtissima e plateia vibrando.
func impact(pos: Vector3, strength: float = 1.0) -> void:
	if Game.headless_sim or not is_inside_tree():
		return
	_Kit.shake(cam, 0.16 * strength, 0.26)
	Fx.spawn(arena, "sparks", pos, 0.6 + 0.3 * strength)
	if dressing:
		dressing.cheer(minf(strength, 1.0))
	if strength >= 1.0 and not _hitstop and not _ending and not Game.reduce_motion():
		_hitstop = true
		_hitstop_prev = Engine.time_scale
		Engine.time_scale = _hitstop_prev * 0.1
		await get_tree().create_timer(0.07, true, false, true).timeout
		if not _ending:
			Engine.time_scale = _hitstop_prev
		_hitstop = false


## No fim, a camera se aproxima de quem venceu.
func _focus_winners(placements: Array) -> void:
	if Game.headless_sim or Game.reduce_motion() or cam == null:
		return
	var pts: Array = []
	for i in participants:
		if int(placements[int(i)]) == 1 and avatars.has(int(i)):
			pts.append((avatars[int(i)] as Node3D).global_position)
	if pts.is_empty():
		return
	var target := Vector3.ZERO
	for p in pts:
		target += p
	target = target / pts.size() + Vector3(0, 0.8, 0)
	var from := cam.global_transform
	var dist := from.origin.distance_to(target)
	var pos := from.origin.lerp(target, clampf(1.0 - 5.5 / maxf(dist, 0.1), 0.0, 0.55))
	var to := Transform3D(Basis.looking_at(target - pos, Vector3.UP), pos)
	var tw := cam.create_tween().set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	tw.tween_method(func(k: float) -> void:
		cam.global_transform = from.interpolate_with(to, k), 0.0, 1.0, 1.4)


## Encerra a disputa (pode ser chamado pela subclasse).
func end_game() -> void:
	if _ending or phase == Phase.PRACTICE:
		return
	_ending = true
	phase = Phase.FINISH
	_finish.call_deferred()


func _finish() -> void:
	Audio.sfx("whistle")
	var prev_scale := _hitstop_prev if _hitstop else Engine.time_scale
	if not Game.reduce_motion():
		Engine.time_scale = prev_scale * 0.35
	await hud.big_text(Loc.t("FIM!"), Color("#FF4A5A"), 0.5)
	Engine.time_scale = prev_scale
	var placements := _compute_placements()
	for i in 4:
		if not (i in participants):
			placements[i] = 0
	phase = Phase.RESULTS
	if dressing:
		dressing.celebrate_all()
	_focus_winners(placements)
	for i in participants:
		var av: MinigameAvatar = avatars.get(int(i))
		if av:
			av.model.play("victory_pose" if int(placements[int(i)]) == 1 else ("sad" if int(placements[int(i)]) >= 3 or (kind != "ffa" and int(placements[int(i)]) == 2) else "idle"))
	await hud.show_results(placements)
	phase = Phase.DONE
	finished.emit({"placements": placements, "scores": scores.duplicate(), "id": minigame_id})


func _open_pause() -> void:
	_paused = true
	get_tree().paused = true
	var c := await hud.pause_menu()
	get_tree().paused = false
	_paused = false
	match c:
		"restart":
			_ending = false
			await _reset_for_real()
			await _countdown()
			phase = Phase.PLAY
			time_left = time_limit
			_on_play_start()
		"quit":
			phase = Phase.DONE
			var pl := [0, 0, 0, 0]
			for i in participants:
				pl[int(i)] = 2 if kind != "ffa" else 4
			finished.emit({"placements": pl, "scores": scores.duplicate(), "id": minigame_id, "quit": true})


# ------------------------------------------------------------ entrada
func is_ai(i: int) -> bool:
	return Game.players[i].is_ai


func axis(i: int) -> Vector2:
	if eliminated[i]:
		return Vector2.ZERO
	if is_ai(i):
		return ai_input[i].get("axis", Vector2.ZERO)
	return InputRouter.axis(i)


func pressed(i: int, a: String) -> bool:
	if eliminated[i]:
		return false
	if is_ai(i):
		return bool(ai_input[i].get(a, false))
	return InputRouter.pressed(i, a)


func just(i: int, a: String) -> bool:
	if eliminated[i]:
		return false
	if is_ai(i):
		return bool(ai_input[i].get(a, false)) and not bool(_prev_ai[i].get(a, false))
	return InputRouter.just(i, a)


## Direcao no plano XZ relativa a camera (para controle de personagens).
func move_dir(i: int) -> Vector3:
	var ax := axis(i)
	if ax.length() < 0.15:
		return Vector3.ZERO
	var b := cam.global_transform.basis
	var right := b.x
	right.y = 0
	var fwd := -b.z
	fwd.y = 0
	return (right.normalized() * ax.x + fwd.normalized() * -ax.y).limit_length(1.0)


## Converte direcao do mundo (XZ) para o eixo do controle (para a IA "apertar" o analogico).
func dir_to_axis(dir: Vector3) -> Vector2:
	var b := cam.global_transform.basis
	var right := b.x
	right.y = 0
	var fwd := -b.z
	fwd.y = 0
	dir.y = 0
	if dir.length() < 0.001:
		return Vector2.ZERO
	dir = dir.normalized()
	return Vector2(dir.dot(right.normalized()), -dir.dot(fwd.normalized()))


# ------------------------------------------------------------ IA
func ai_level(i: int) -> int:
	return Game.players[i].ai_level


func ai_reaction(i: int) -> float:
	return [0.45, 0.28, 0.16][clampi(ai_level(i), 0, 2)]


func ai_accuracy(i: int) -> float:
	return [0.6, 0.8, 0.93][clampi(ai_level(i), 0, 2)]


## Retorna true no maximo uma vez a cada "ai_reaction" segundos (cadencia de decisao).
func ai_tick(i: int, delta: float) -> bool:
	_ai_timers[i] -= delta
	if _ai_timers[i] <= 0.0:
		_ai_timers[i] = ai_reaction(i) * Rng.range_f(0.8, 1.2)
		return true
	return false


# ------------------------------------------------------------ resultados
func places_from_scores(higher: bool = higher_is_better) -> Array:
	var out := [0, 0, 0, 0]
	var ids: Array = participants.duplicate()
	ids.sort_custom(func(a: int, b: int) -> bool:
		return scores[a] > scores[b] if higher else scores[a] < scores[b])
	var place := 1
	for r in ids.size():
		if r > 0 and not is_equal_approx(float(scores[ids[r]]), float(scores[ids[r - 1]])):
			place = r + 1
		out[int(ids[r])] = place
	return out


## Ordem de chegada (finish_order) + restantes por score.
func places_from_finish() -> Array:
	var out := [0, 0, 0, 0]
	var place := 1
	for i in finish_order:
		out[int(i)] = place
		place += 1
	var rest: Array = []
	for i in participants:
		if not (int(i) in finish_order):
			rest.append(int(i))
	rest.sort_custom(func(a: int, b: int) -> bool: return scores[a] > scores[b])
	for r in rest.size():
		if r > 0 and is_equal_approx(float(scores[rest[r]]), float(scores[rest[r - 1]])):
			out[rest[r]] = out[rest[r - 1]]
		else:
			out[rest[r]] = place
		place += 1
	return out


## Ultimo de pe vence: eliminados na ordem inversa.
func places_from_elimination(elim_order: Array) -> Array:
	var out := [0, 0, 0, 0]
	var alive: Array = []
	for i in participants:
		if not (int(i) in elim_order):
			alive.append(int(i))
	for i in alive:
		out[i] = 1
	var place := alive.size() + 1
	for k in range(elim_order.size() - 1, -1, -1):
		out[int(elim_order[k])] = place
		place += 1
	return out


## Placements por equipe vencedora (2v2 / 1v3). winner = -1 -> empate (todos 2o).
func team_places(winner: int) -> Array:
	var out := [0, 0, 0, 0]
	for i in participants:
		out[int(i)] = 1 if int(teams[int(i)]) == winner else 2
		if winner == -1:
			out[int(i)] = 2
	return out


func team_score(t: int) -> float:
	var s := 0.0
	for i in participants:
		if int(teams[int(i)]) == t:
			s += float(scores[int(i)])
	return s


func teammates(i: int) -> Array:
	var out: Array = []
	for j in participants:
		if int(j) != i and int(teams[int(j)]) == int(teams[i]):
			out.append(int(j))
	return out


func is_solo(i: int) -> bool:
	return kind == "1v3" and int(teams[i]) == 0


func solo_index() -> int:
	for i in participants:
		if int(teams[int(i)]) == 0:
			return int(i)
	return 0


func team_color(t: int) -> Color:
	return [Color("#2F7BFF"), Color("#FF4A5A"), Color("#2DBE6C"), Color("#FFC83D")][t % 4]


# ------------------------------------------------------------ cenario
func spawn_avatar(i: int, pos: Vector3, face_dir: Vector3 = Vector3.FORWARD) -> MinigameAvatar:
	var av := MinigameAvatar.new()
	av.player_index = i
	arena.add_child(av)
	av.setup(Game.players[i])
	av.global_position = pos
	av.face(face_dir)
	avatars[i] = av
	return av


func load_prop(path: String, parent: Node = null, pos: Vector3 = Vector3.ZERO, outline: bool = true) -> Node3D:
	var n: Node3D = (load(path) as PackedScene).instantiate()
	(parent if parent else arena).add_child(n)
	n.position = pos
	Toon.apply(n, outline, 0.25)
	return n


## Ambiente padrao: ceu procedural colorido + sol com sombras.
func make_environment(top: Color = Color("#5FB8FF"), horizon: Color = Color("#D8F2FF"), ground: Color = Color("#8FD06A"), sun_energy: float = 1.2, ambient: float = 0.6) -> WorldEnvironment:
	var we := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_SKY
	e.sky = Toon.make_sky(top, horizon, ground)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	e.ambient_light_energy = ambient
	e.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	Toon.style_environment(e, {"exposure": 0.92, "saturation": 1.12})
	# neblina leve de profundidade na cor do horizonte (minigames podem sobrescrever)
	e.fog_enabled = true
	e.fog_light_color = horizon
	e.fog_density = 0.0016
	e.fog_sky_affect = 0.0
	e.fog_aerial_perspective = 0.15
	we.environment = e
	arena.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-55, -40, 0)
	sun.light_energy = sun_energy
	Toon.style_sun(sun, 60.0)
	arena.add_child(sun)
	return we


## Chao/plataforma simples estilizado (caixa com material). Para cenarios autorados prefira .glb.
func make_box(size: Vector3, pos: Vector3, color: Color, collide: bool = true, parent: Node = null) -> Node3D:
	var root: Node3D
	if collide:
		var sb := StaticBody3D.new()
		var cs := CollisionShape3D.new()
		var bs := BoxShape3D.new()
		bs.size = size
		cs.shape = bs
		sb.add_child(cs)
		root = sb
	else:
		root = Node3D.new()
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = Toon.flat(color)
	root.add_child(mi)
	(parent if parent else arena).add_child(root)
	root.position = pos
	return root
