extends Node3D
## Abertura cinematografica (~52 s) no Castelo do Festival. Pulavel com A/Start/Esc/Enter/clique.
## Tudo o que e continuo (camera, ceu, posicoes dos personagens, legendas, letterbox) e funcao do
## tempo `_t`; eventos pontuais (sons, efeitos) disparam uma vez quando o tempo passa por eles.
## Para depurar/capturar um trecho: variavel de ambiente FESTIVAL_OPENING_SEEK=<segundos>.

const TITLE_SCENE := "res://scenes/menus/title.tscn"
const BOARDS := ["porto_nuvens", "floresta_relogios", "mercado_flutuante", "vulcao_vidro", "estacao_aurora", "arquipelago_coral", "cidadela_barao"]
const HEROES := ["lume", "nina", "tubo", "quartzo", "bento", "salvia", "pipa", "brasa"]
const CHAR_SCALE := 1.3
const LINE_Z := 7.4
const CROWN := Vector3(0.0, 12.64, -13.23)
const KEEP_TOP := Vector3(0.0, 11.76, -13.23)
const STAGE := Vector3(0.0, 0.9, 1.7)
const END_T := 53.0
const FACE_MOVE := 999.0

# ceu: [t, topo, horizonte, energia do sol, cor do sol]
const SKY := [
	[0.0, "#20285E", "#FF8A5A", 0.35, "#FF9A6A"],
	[4.0, "#3A5AB8", "#FFB27A", 0.7, "#FFC08A"],
	[9.0, "#3E9BFF", "#FFE2F0", 1.2, "#FFF1DC"],
	[33.0, "#3E9BFF", "#FFE2F0", 1.2, "#FFF1DC"],
	[34.6, "#1A1030", "#4A2A6A", 0.25, "#B07CFF"],
	[41.5, "#1A1030", "#4A2A6A", 0.25, "#B07CFF"],
	[45.5, "#3E9BFF", "#FFE2F0", 1.2, "#FFF1DC"],
]

# legendas: [inicio, fim, quem (id), nome, texto]
const SUBS := [
	[19.6, 23.2, "confete", "Madame Confete", "Bem-vindos, bem-vindos ao FESTIVAL DOS MUNDOS!"],
	[23.4, 27.0, "confete", "Madame Confete", "Sete mundos, cem surpresas... e um Cristal Gigante para o grande campeão!"],
	[27.4, 32.4, "confete", "Madame Confete", "Portos nas nuvens, florestas de relógios, vulcões de vidro... escolham seu mundo!"],
	[35.4, 38.4, "barao", "Barão Breu", "Ha-ha-ha! Festival? Que festival? O Cristal Gigante agora é MEU!"],
	[38.6, 41.0, "barao", "Barão Breu", "Venham buscá-lo na minha Cidadela... se tiverem coragem!"],
	[42.4, 45.4, "confete", "Madame Confete", "Ele levou o Cristal! Heróis, é com vocês!"],
	[45.6, 48.0, "pipa", "Todos", "Que comece o Festival!"],
]

var env: BoardEnv
var cam: Camera3D
var ui: Control
var bar_top: ColorRect
var bar_bot: ColorRect
var flash: ColorRect
var sub_box: PanelContainer
var sub_name: Label
var sub_text: Label
var skip_hint: Label
var logo: Control
var crystal: Node3D
var crystal_light: OmniLight3D
var actors: Dictionary = {}      # id -> {node, keys, anims}
var portals: Array[Node3D] = []
var events: Array = []           # [t, Callable, feito]
var shots: Array = []            # {t, d, a, al, b, bl, fov, follow}
var _t := 0.0
var _leaving := false
var _cur_sub := -1
var _shake := 0.0
var _portal_loaded := false
var _last_us := 0


func _ready() -> void:
	env = BoardEnv.new()
	env.board_id = "castelo_festival"
	add_child(env)
	cam = Camera3D.new()
	cam.fov = 50
	cam.far = 500
	add_child(cam)
	cam.current = true
	for b in BOARDS:
		var p := "res://assets/boards/%s/%s.glb" % [b, b]
		if ResourceLoader.exists(p):
			ResourceLoader.load_threaded_request(p)
	_build_ui()
	_build_crystal()
	_build_actors()
	_build_shots()
	_build_events()
	var seek := OS.get_environment("FESTIVAL_OPENING_SEEK")
	if seek != "":
		_t = float(seek)
		for e in events:
			if float(e[0]) < _t:
				e[2] = true
		if _t >= 27.0:
			_spawn_portals()
	Audio.play_music("title", 1.5)
	_apply(0.0)


# ---------------------------------------------------------------- montagem
func _build_ui() -> void:
	ui = MenuKit.root_control(self)
	bar_top = ColorRect.new()
	bar_top.color = Color.BLACK
	bar_top.position = Vector2.ZERO
	bar_top.size = Vector2(1920, 0)
	ui.add_child(bar_top)
	bar_bot = ColorRect.new()
	bar_bot.color = Color.BLACK
	bar_bot.position = Vector2(0, 1080)
	bar_bot.size = Vector2(1920, 0)
	ui.add_child(bar_bot)
	flash = ColorRect.new()
	flash.color = Color(1, 1, 1, 0)
	flash.set_anchors_preset(Control.PRESET_FULL_RECT)
	flash.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.add_child(flash)
	sub_box = PanelContainer.new()
	sub_box.add_theme_stylebox_override("panel", UITheme.panel(Color(0.12, 0.08, 0.2, 0.78), Color("#FFC83D"), 24, 4, 0))
	sub_box.position = Vector2(260, 900)
	sub_box.custom_minimum_size = Vector2(1400, 0)
	sub_box.modulate.a = 0.0
	ui.add_child(sub_box)
	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 2)
	sub_box.add_child(vb)
	sub_name = UITheme.label("", 30, Color("#FFE94A"), true, 8)
	vb.add_child(sub_name)
	sub_text = UITheme.label("", 38, Color.WHITE, false, 8)
	sub_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	sub_text.custom_minimum_size = Vector2(1360, 0)
	vb.add_child(sub_text)
	skip_hint = UITheme.label(Loc.t("A: pular"), 26, Color.WHITE, true, 8)
	skip_hint.position = Vector2(1700, 24)
	skip_hint.modulate.a = 0.85
	ui.add_child(skip_hint)
	logo = MenuKit.logo(ui, Vector2(560, 110), 170)
	logo.custom_minimum_size = Vector2(800, 0)
	logo.modulate.a = 0.0


func _build_crystal() -> void:
	crystal = Node3D.new()
	add_child(crystal)
	crystal.position = CROWN
	var path := "res://assets/props/crystal.glb"
	if ResourceLoader.exists(path):
		var m: Node3D = (load(path) as PackedScene).instantiate()
		m.scale = Vector3.ONE * 3.2
		crystal.add_child(m)
		Toon.apply(m, true, 0.4)
	crystal_light = OmniLight3D.new()
	crystal_light.light_color = Color("#9DF3FF")
	crystal_light.light_energy = 2.5
	crystal_light.omni_range = 9.0
	crystal_light.position = Vector3(0, 1.4, 0)
	crystal.add_child(crystal_light)


func _model(id: String, scale_mul: float = 1.0) -> CharacterModel:
	var m := CharacterModel.new()
	m.character_id = id
	add_child(m)
	m.scale = Vector3.ONE * CHAR_SCALE * scale_mul
	return m


func _prop(file: String, s: float = 1.0) -> Node3D:
	var root := Node3D.new()
	add_child(root)
	var path := "res://assets/boards/castelo_festival/%s.glb" % file
	if ResourceLoader.exists(path):
		var m: Node3D = (load(path) as PackedScene).instantiate()
		m.scale = Vector3.ONE * s
		root.add_child(m)
		Toon.apply(m, true, 0.2)
	return root


## keys: [t, pos, yaw, modo] modo 0 = linear, 1 = suave, 2 = pulo (arco)
func _actor(id: String, node: Node3D, keys: Array, anims: Array = []) -> void:
	actors[id] = {"node": node, "keys": keys, "anims": anims, "cur": ""}


func _slot(i: int) -> Vector3:
	return Vector3(-5.25 + i * 1.5, 0.02, LINE_Z)


func _build_actors() -> void:
	# --- dirigivel com Pipa e Brasa (vem do leste e para sobre a praca)
	var blimp := _prop("cf_blimp", 1.0)
	var bk := [[0.0, Vector3(70, 16, -14), PI, 0], [10.5, Vector3(70, 16, -14), PI, 0], [15.8, Vector3(8.5, 4.2, 5.4), PI, 1],
		[19.5, Vector3(8.5, 4.4, 5.4), PI, 1], [24.0, Vector3(-10, 14, -30), PI + 0.5, 1], [60.0, Vector3(-10, 14, -30), PI + 0.5, 0]]
	_actor("blimp", blimp, bk)
	var deck := -1.95
	for j in 2:
		var id: String = ["pipa", "brasa"][j]
		var off := Vector3(-0.6 + j * 1.2, deck, 0.0)
		var keys: Array = []
		for k in bk.slice(0, 3):
			keys.append([k[0], (k[1] as Vector3) + off, 0.6, k[3]])
		var slot := _slot(6 + j)
		keys.append([16.6, Vector3(8.5, 4.2, 5.4) + off, 0.6, 1])
		keys.append([17.6, slot, 0.0, 2])
		keys.append([60.0, slot, 0.0, 0])
		_actor(id, _model(id), keys, [[0.0, "sit_ride|idle"], [16.6, "jump"], [17.6, "land|idle"], [18.2, "wave"]])
	# --- balao com Lume e Nina (desce do oeste e pousa na praca)
	var bal := _prop("cf_balloon", 1.0)
	var lk := [[0.0, Vector3(-46, 24, -6), 0.0, 0], [10.8, Vector3(-46, 24, -6), 0.0, 0], [16.6, Vector3(-8.0, 0.0, 6.0), 0.4, 1],
		[20.0, Vector3(-8.0, 0.0, 6.0), 0.4, 1], [26.0, Vector3(-30, 22, -20), 0.4, 1], [60.0, Vector3(-30, 22, -20), 0.4, 0]]
	_actor("balloon", bal, lk)
	for j in 2:
		var id2: String = ["lume", "nina"][j]
		var off2 := Vector3(-0.32 + j * 0.64, 0.12, 0.0)
		var keys2: Array = []
		for k in lk.slice(0, 3):
			keys2.append([k[0], (k[1] as Vector3) + off2, -0.3, k[3]])
		keys2.append([17.1, Vector3(-8.0, 0.0, 6.0) + off2, -0.3, 0])
		keys2.append([17.9, _slot(j), 0.0, 2])
		keys2.append([60.0, _slot(j), 0.0, 0])
		_actor(id2, _model(id2), keys2, [[0.0, "sit_ride|idle"], [12.0, "wave"], [17.1, "jump"], [17.9, "land|idle"], [18.4, "celebrate"]])
	# --- a pe pelo caminho do sul: Tubo, Quartzo, Bento e Salvia
	for j in 4:
		var id3: String = ["tubo", "quartzo", "bento", "salvia"][j]
		var lane := -1.0 if j < 2 else 1.0
		var start := Vector3(lane * (0.7 + (j % 2) * 0.0), 0.02, 30.0 + (j % 2) * 1.8)
		var keys3 := [[0.0, start, PI, 0], [10.6 + j * 0.25, start, FACE_MOVE, 0],
			[14.2 + j * 0.25, Vector3(lane * 0.9, 0.02, 17.0 + (j % 2) * 1.2), FACE_MOVE, 0],
			[16.0 + j * 0.25, Vector3(lane * 3.4, 0.02, 12.5), FACE_MOVE, 0],
			[17.6 + j * 0.25, _slot(2 + j), FACE_MOVE, 0], [18.4 + j * 0.25, _slot(2 + j), 0.0, 1], [60.0, _slot(2 + j), 0.0, 0]]
		_actor(id3, _model(id3), keys3, [[0.0, "idle"], [10.6 + j * 0.25, "run"], [17.6 + j * 0.25, "idle"], [18.6, ["celebrate", "wave", "dance|celebrate", "wave"][j]]])
	# reacoes de todos os herois
	for i in HEROES.size():
		var a: Array = actors[HEROES[i]]["anims"]
		a.append([20.0, "idle"])
		a.append([24.5 + (i % 3) * 0.2, "cheer_jump|celebrate"])
		a.append([26.5, "idle"])
		a.append([28.5 + i * 0.1, "surprised|wave"])
		a.append([30.5, "idle"])
		a.append([33.4 + (i % 4) * 0.12, "surprised|hit"])
		a.append([35.0, "idle"])
		a.append([38.5, "taunt|sad"])
		a.append([41.0, "think|idle"])
		a.append([43.6, "surprised|idle"])
		a.append([45.6 + (i % 4) * 0.1, "cheer_jump|celebrate"])
		a.append([48.5, "dance|victory_pose"])
		# olham uns para os outros (vira para o vizinho) e depois de volta para o castelo
		var keys4: Array = actors[HEROES[i]]["keys"]
		var last: Vector3 = keys4[keys4.size() - 2][1]
		keys4.pop_back()
		var side := 1.0 if i % 2 == 0 else -1.0
		keys4.append([41.6, last, 0.0, 1])
		keys4.append([42.2, last, PI, 1])
		keys4.append([43.0, last, PI + side * 0.9, 1])
		keys4.append([44.6, last, PI + side * 0.9, 1])
		keys4.append([45.2, last, PI, 1])
		keys4.append([60.0, last, PI, 0])
	# --- Madame Confete surge no palco
	var conf := _model("confete", 1.15)
	_actor("confete", conf, [[0.0, STAGE + Vector3(0, -40, 0), PI, 0], [18.9, STAGE + Vector3(0, -40, 0), PI, 0], [19.0, STAGE, PI, 0], [60.0, STAGE, PI, 0]],
		[[0.0, "idle"], [19.0, "wave"], [21.2, "celebrate"], [23.4, "think|wave"], [27.4, "dance|celebrate"], [33.3, "surprised|hit"], [35.0, "sad"], [42.4, "cheer_jump|wave"], [45.6, "celebrate"]])
	# --- Barao Breu no topo do castelo e a fuga para a Cidadela
	var bar := _model("barao", 1.3)
	var b0 := KEEP_TOP + Vector3(1.7, 0.0, 0.4)
	_actor("barao", bar, [[0.0, b0 + Vector3(0, -60, 0), -0.6, 0], [34.9, b0 + Vector3(0, -60, 0), -0.6, 0], [35.0, b0, -0.6, 0],
		[37.4, b0, -0.6, 0], [37.8, CROWN + Vector3(0.6, 0.3, 0.3), -0.3, 1], [39.0, CROWN + Vector3(0.6, 1.5, 0.3), 0.2, 1],
		[41.6, Vector3(-70, 48, -140), 2.6, 1], [60.0, Vector3(-70, 48, -140), 2.6, 0]],
		[[0.0, "idle"], [35.0, "victory_pose|celebrate"], [36.6, "taunt|celebrate"], [37.4, "jump"], [38.0, "celebrate"], [39.2, "run"]])


func _build_shots() -> void:
	# t, duracao, de (pos, alvo), para (pos, alvo), fov, seguir (id do ator para mirar)
	_shot(0.0, 5.0, Vector3(-34, 22, 62), Vector3(-6, 26, -20), Vector3(-20, 16, 48), Vector3(0, 10, -10), 55)
	_shot(5.0, 5.8, Vector3(-12, 26, 54), Vector3(0, 9, -6), Vector3(6, 11, 33), Vector3(0, 6, -6), 50)
	_shot(10.8, 2.8, Vector3(34, 7, 16), Vector3(40, 12, -10), Vector3(20, 6, 14), Vector3(14, 6, 2), 42, "blimp")
	_shot(13.6, 2.5, Vector3(-2, 4, 17), Vector3(-12, 8, 4), Vector3(-3, 3, 15), Vector3(-8, 3, 6), 45, "balloon")
	_shot(16.1, 2.6, Vector3(0, 7.5, 23), Vector3(0, 1, 8), Vector3(0, 6.6, 20.5), Vector3(0, 1.2, 7.4), 50)
	_shot(18.7, 4.7, Vector3(0, 2.3, 6.4), Vector3(0, 2.1, 1.7), Vector3(0, 2.1, 5.2), Vector3(0, 2.0, 1.7), 46)
	_shot(23.4, 4.0, Vector3(-6, 3.4, 10.6), Vector3(0, 2.0, 2.0), Vector3(6, 3.4, 10.6), Vector3(0, 2.0, 2.0), 50)
	_shot(27.4, 5.6, Vector3(-8, 6.2, 15), Vector3(-2, 4.2, 6.4), Vector3(8, 6.4, 15), Vector3(2, 4.2, 6.4), 52)
	_shot(33.0, 2.4, Vector3(0, 4, 24), Vector3(0, 9, -10), Vector3(0, 3, 22), Vector3(0, 10, -11), 55)
	_shot(35.4, 2.0, Vector3(6, 14.5, -4), Vector3(1.4, 12.8, -13), Vector3(5, 14, -5.4), Vector3(1.2, 13, -13), 42)
	_shot(37.4, 2.0, Vector3(-4, 14.2, -5), Vector3(0.4, 13.4, -13), Vector3(-5, 15, -4), Vector3(0.4, 14, -13), 45, "barao")
	_shot(39.4, 2.6, Vector3(0, 9, 14), Vector3(0, 13, -13), Vector3(0, 7, 18), Vector3(-20, 22, -60), 55, "barao")
	_shot(42.0, 3.4, Vector3(-6.5, 1.6, 10.2), Vector3(-3, 1.2, 7.4), Vector3(6.5, 1.6, 10.2), Vector3(3, 1.2, 7.4), 46)
	_shot(45.4, 2.6, Vector3(-8, 3.0, 13), Vector3(0, 1.2, 7.4), Vector3(-6.5, 2.4, 11.5), Vector3(0, 1.4, 7.4), 50)
	_shot(48.0, 6.0, Vector3(0, 5.5, 36), Vector3(0, 10.0, -6), Vector3(0, 7.0, 44), Vector3(0, 10.5, -6), 50)


func _shot(t: float, d: float, a: Vector3, al: Vector3, b: Vector3, bl: Vector3, fov: float, follow: String = "") -> void:
	shots.append({"t": t, "d": d, "a": a, "al": al, "b": b, "bl": bl, "fov": fov, "follow": follow})


func _at(t: float, c: Callable) -> void:
	events.append([t, c, false])


func _build_events() -> void:
	_at(0.4, func() -> void: _letterbox(true))
	_at(2.5, func() -> void: Audio.sfx("wind", 1.0, -8.0))
	_at(5.2, func() -> void: Audio.sfx("whoosh", 0.8, -4.0))
	for k in 6:
		var fx := Vector3(-14.0 + k * 5.6, 17.0 + (k % 2) * 3.0, -18.0 + (k % 3) * 4.0)
		_at(6.4 + k * 0.6, func() -> void:
			Fx.spawn(self, "firework", fx, 2.4)
			Audio.sfx("pop", 0.8 + randf() * 0.4, -6.0))
	_at(9.2, func() -> void: Audio.sfx("fanfare_short", 1.0, -2.0))
	_at(11.0, func() -> void: Audio.sfx("engine", 0.8, -10.0))
	_at(16.6, func() -> void: Audio.sfx("jump"))
	_at(17.6, func() -> void:
		Audio.sfx("stomp", 1.2, -6.0)
		Fx.spawn(self, "landing_puff", _slot(6), 1.0)
		Fx.spawn(self, "landing_puff", _slot(7), 1.0))
	_at(17.9, func() -> void: Fx.spawn(self, "landing_puff", _slot(0), 1.0))
	_at(18.4, func() -> void: Audio.sfx("cheer", 1.0, -4.0))
	_at(19.0, func() -> void:
		Audio.sfx("magic")
		Fx.spawn(self, "sparkle", STAGE + Vector3(0, 1, 0), 2.0))
	_at(19.6, func() -> void: Audio.voice("confete", "fala"))
	_at(21.2, func() -> void:
		Fx.spawn(self, "confetti", STAGE + Vector3(0, 3.6, 0), 1.0)
		Audio.sfx("cheer", 1.1, -3.0))
	_at(23.4, func() -> void: Audio.voice("confete", "alegria"))
	_at(27.4, func() -> void:
		Audio.voice("confete", "fala")
		Audio.sfx("portal")
		_spawn_portals())
	for k in BOARDS.size():
		_at(27.6 + k * 0.45, func() -> void:
			if k < portals.size():
				Fx.spawn(self, "sparkle", portals[k].global_position + Vector3(0, 1.2, 0), 1.4)
				Audio.sfx("ding", 0.9 + k * 0.08, -6.0))
	_at(33.0, func() -> void:
		Audio.stop_music(0.3)
		Audio.sfx("thunder")
		_flash(0.9)
		_shake = 0.6
		Fx.spawn(self, "lightning", CROWN + Vector3(0, 6, 0), 3.0))
	_at(33.6, func() -> void: Audio.play_music("boss", 0.4))
	_at(34.2, func() -> void:
		Fx.spawn(self, "lightning", Vector3(-12, 22, -20), 3.0)
		_flash(0.5)
		Audio.sfx("thunder", 0.8, -4.0))
	_at(34.9, func() -> void:
		Fx.spawn(self, "smoke", KEEP_TOP + Vector3(1.7, 0.5, 0.4), 2.5)
		Fx.spawn(self, "portal_swap", KEEP_TOP + Vector3(1.7, 1.0, 0.4), 2.0)
		Audio.sfx("explosion", 1.2, -6.0))
	_at(35.4, func() -> void: Audio.voice("barao", "alegria"))
	_at(37.6, func() -> void:
		Audio.sfx("magnet")
		Fx.spawn(self, "crystal_reveal", CROWN + Vector3(0, 1.4, 0), 2.0))
	_at(38.6, func() -> void: Audio.voice("barao", "fala"))
	_at(39.2, func() -> void:
		Audio.sfx("whoosh", 0.7)
		Fx.spawn(self, "smoke", CROWN + Vector3(0, 1.5, 0), 2.0))
	_at(40.0, func() -> void:
		Audio.sfx("thunder", 0.9, -6.0)
		_flash(0.35))
	_at(41.8, func() -> void: Audio.play_music("tension", 1.0))
	_at(42.4, func() -> void: Audio.voice("confete", "frustracao"))
	_at(43.4, func() -> void: Audio.sfx("drumroll", 1.0, -6.0))
	_at(45.6, func() -> void:
		for i in 4:
			Audio.voice(HEROES[i * 2], "alegria")
		Audio.sfx("cheer"))
	_at(48.0, func() -> void:
		Audio.play_music("title", 0.6)
		_letterbox(false))
	_at(49.0, func() -> void: _show_logo())
	for k in 5:
		var p := Vector3(-12.0 + k * 6.0, 14.0 + (k % 2) * 4.0, -12.0)
		_at(49.2 + k * 0.35, func() -> void: Fx.spawn(self, "firework", p, 2.6))


# ---------------------------------------------------------------- efeitos de tela
func _letterbox(on: bool) -> void:
	var h := 120.0 if on else 0.0
	var tw := create_tween().set_parallel(true).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	tw.tween_property(bar_top, "size:y", h, 0.9)
	tw.tween_property(bar_bot, "size:y", h, 0.9)
	tw.tween_property(bar_bot, "position:y", 1080.0 - h, 0.9)


func _flash(a: float) -> void:
	flash.color.a = a
	var tw := create_tween()
	tw.tween_property(flash, "color:a", 0.0, 0.45)


func _show_logo() -> void:
	logo.pivot_offset = Vector2(400, 150)
	logo.scale = Vector2(0.2, 0.2)
	logo.modulate.a = 1.0
	var tw := create_tween()
	tw.tween_property(logo, "scale", Vector2.ONE, 0.8).set_trans(Tween.TRANS_ELASTIC).set_ease(Tween.EASE_OUT)
	Audio.sfx("fanfare_crystal")
	for k in 4:
		Fx.spawn(self, "confetti", cam.global_position + (-cam.global_transform.basis.z) * 22.0 + Vector3(-9.0 + k * 6.0, -4.0, 0), 1.2)


func _spawn_portals() -> void:
	if _portal_loaded:
		return
	_portal_loaded = true
	for k in BOARDS.size():
		var root := _prop("cf_portal", 1.0)
		var th := -1.25 + 2.5 * float(k) / float(BOARDS.size() - 1)
		var target := Vector3(sin(th) * 7.5, 4.0 + cos(th * 2.0) * 0.4, 6.4 - cos(th) * 1.2)
		root.set_meta("target", target)
		root.set_meta("t0", 27.4 + k * 0.45)
		root.position = target + Vector3(0, -6, 0)
		root.scale = Vector3.ONE * 0.01
		var path := "res://assets/boards/%s/%s.glb" % [BOARDS[k], BOARDS[k]]
		var sc: PackedScene = null
		if ResourceLoader.exists(path):
			if ResourceLoader.load_threaded_get_status(path) != ResourceLoader.THREAD_LOAD_INVALID_RESOURCE:
				sc = ResourceLoader.load_threaded_get(path) as PackedScene
			if sc == null:
				sc = load(path) as PackedScene
		if sc:
			var spin := Node3D.new()
			spin.name = "Spin"
			spin.position = Vector3(0, 1.05, 0)
			root.add_child(spin)
			var mini: Node3D = sc.instantiate()
			mini.scale = Vector3.ONE * 0.065
			spin.add_child(mini)
			Toon.apply(mini, false, 0.1)
		var halo := OmniLight3D.new()
		halo.light_color = Color(["#FFE38A", "#7DF07A", "#FF8A3D", "#FF6BB5", "#9DF3FF", "#7FE0D0", "#B07CFF"][k])
		halo.light_energy = 1.6
		halo.omni_range = 3.5
		halo.position = Vector3(0, 1.6, 0)
		root.add_child(halo)
		portals.append(root)


# ---------------------------------------------------------------- tempo
func _process(delta: float) -> void:
	if _leaving:
		return
	# relogio de parede: a abertura fica sincronizada com a musica mesmo se um quadro demorar
	# (o delta de _process e limitado pelo motor em quedas de fps)
	var now := Time.get_ticks_usec()
	var real_dt := delta if _last_us == 0 else clampf(float(now - _last_us) / 1000000.0, 0.0, 1.0)
	_last_us = now
	delta = real_dt
	_t += delta
	for e in events:
		if not e[2] and _t >= float(e[0]):
			e[2] = true
			(e[1] as Callable).call()
	_apply(delta)
	if _t > 0.5 and (InputRouter.any_just("a") or InputRouter.any_just("start")):
		Audio.ui("ui_confirm")
		_leave()
		return
	if _t >= END_T:
		_leave()


func _input(ev: InputEvent) -> void:
	if _leaving or _t < 0.5 and OS.get_environment("FESTIVAL_OPENING_SEEK") == "":
		return
	var skip := false
	if ev is InputEventMouseButton and (ev as InputEventMouseButton).pressed:
		skip = true
	elif ev.is_action_pressed("ui_accept") or ev.is_action_pressed("ui_cancel"):
		skip = true
	elif ev is InputEventJoypadButton and (ev as InputEventJoypadButton).pressed and (ev as InputEventJoypadButton).button_index in [JOY_BUTTON_A, JOY_BUTTON_START]:
		skip = true
	if skip:
		Audio.ui("ui_confirm")
		_leave()


func _leave() -> void:
	if _leaving:
		return
	_leaving = true
	Game.set_setting("seen_opening", true)
	Game.goto(TITLE_SCENE)


func _apply(delta: float) -> void:
	# atores
	for id in actors:
		var a: Dictionary = actors[id]
		var n: Node3D = a["node"]
		var r := _sample(a["keys"], _t)
		n.position = r[0]
		n.rotation.y = r[1]
		if n is CharacterModel:
			var want := _pick(a["anims"], _t)
			if want != "" and want != a["cur"]:
				a["cur"] = want
				_play(n as CharacterModel, want)
	# cristal: gira e flutua; depois e carregado pelo Barao
	if crystal.visible:
		crystal.rotation.y += delta * 0.8
		if _t < 37.6:
			crystal.position = CROWN + Vector3(0, sin(_t * 1.6) * 0.15, 0)
		else:
			var bn: Node3D = actors["barao"]["node"]
			crystal.position = bn.position + Vector3(0, 2.6, 0)
			crystal.scale = Vector3.ONE * 0.55
	crystal_light.light_energy = 2.5 + sin(_t * 3.0) * 0.6
	for i in portals.size():
		var pr := portals[i]
		var sp := pr.get_node_or_null("Spin")
		if sp:
			(sp as Node3D).rotation.y += delta * 0.6
		# sobem do chao com "back" e somem no fim da tempestade
		var q := clampf((_t - float(pr.get_meta("t0"))) / 0.9, 0.0, 1.0)
		var c1 := 1.70158
		var eb := 1.0 + (c1 + 1.0) * pow(q - 1.0, 3.0) + c1 * pow(q - 1.0, 2.0)
		var out := clampf((_t - 34.0) / 0.8, 0.0, 1.0)
		pr.position = (pr.get_meta("target") as Vector3) + Vector3(0, -6.0 * (1.0 - eb) + sin(_t * 1.5 + i) * 0.12, 0)
		pr.scale = Vector3.ONE * maxf(0.01, eb * (1.0 - out))
		pr.visible = out < 1.0
	_apply_sky()
	_apply_camera(delta)
	_apply_subs()


func _sample(keys: Array, t: float) -> Array:
	if keys.is_empty():
		return [Vector3.ZERO, 0.0]
	if t <= float(keys[0][0]):
		return [keys[0][1], float(keys[0][2])]
	for i in range(1, keys.size()):
		var k1: Array = keys[i]
		if t <= float(k1[0]):
			var k0: Array = keys[i - 1]
			var d := maxf(0.0001, float(k1[0]) - float(k0[0]))
			var p := clampf((t - float(k0[0])) / d, 0.0, 1.0)
			var mode := int(k1[3])
			var e := p * p * (3.0 - 2.0 * p) if mode == 1 else p
			var a: Vector3 = k0[1]
			var b: Vector3 = k1[1]
			var pos := a.lerp(b, e)
			if mode == 2:
				pos.y += sin(p * PI) * 1.4
			var y0 := float(k0[2])
			var y1 := float(k1[2])
			var yaw: float
			if y1 == FACE_MOVE:
				var dir := b - a
				yaw = atan2(-dir.x, -dir.z) if dir.length() > 0.01 else 0.0
			elif y0 == FACE_MOVE:
				yaw = y1
			else:
				yaw = lerp_angle(y0, y1, e)
			return [pos, yaw]
	var last: Array = keys[keys.size() - 1]
	return [last[1], float(last[2]) if float(last[2]) != FACE_MOVE else 0.0]


func _pick(anims: Array, t: float) -> String:
	var out := ""
	var best := -1.0
	for a in anims:
		if float(a[0]) <= t and float(a[0]) >= best:
			best = float(a[0])
			out = str(a[1])
	return out


## "acao_nova|reserva": usa a primeira animacao que o modelo tiver.
func _play(m: CharacterModel, spec: String) -> void:
	for a in spec.split("|"):
		if m.anim and m.anim.has_animation(a):
			m.play(a)
			return


func _apply_sky() -> void:
	if env.env == null or not (env.env.sky.sky_material is ProceduralSkyMaterial):
		return
	var i := 0
	while i < SKY.size() - 1 and _t > float(SKY[i + 1][0]):
		i += 1
	var k0: Array = SKY[i]
	var k1: Array = SKY[mini(i + 1, SKY.size() - 1)]
	var d := maxf(0.001, float(k1[0]) - float(k0[0]))
	var p := clampf((_t - float(k0[0])) / d, 0.0, 1.0)
	var sm := env.env.sky.sky_material as ProceduralSkyMaterial
	sm.sky_top_color = Color(str(k0[1])).lerp(Color(str(k1[1])), p)
	sm.sky_horizon_color = Color(str(k0[2])).lerp(Color(str(k1[2])), p)
	sm.ground_horizon_color = sm.sky_horizon_color
	sm.ground_bottom_color = sm.sky_horizon_color.lerp(Color("#B8A8E0"), 0.45)
	env.sun.light_energy = lerpf(float(k0[3]), float(k1[3]), p)
	env.sun.light_color = Color(str(k0[4])).lerp(Color(str(k1[4])), p)
	if env.env.fog_enabled:
		env.env.fog_light_color = sm.sky_horizon_color


func _apply_camera(delta: float) -> void:
	var s: Dictionary = shots[0]
	for sh in shots:
		if float(sh["t"]) <= _t:
			s = sh
	var p := clampf((_t - float(s["t"])) / float(s["d"]), 0.0, 1.0)
	var e := p * p * (3.0 - 2.0 * p)
	var pos: Vector3 = (s["a"] as Vector3).lerp(s["b"], e)
	var look: Vector3 = (s["al"] as Vector3).lerp(s["bl"], e)
	var f: String = s["follow"]
	if f != "" and actors.has(f):
		var tgt: Vector3 = (actors[f]["node"] as Node3D).position + Vector3(0, 1.0, 0)
		look = look.lerp(tgt, 0.75)
	if _shake > 0.0:
		_shake = maxf(0.0, _shake - delta)
		pos += Vector3(randf_range(-1, 1), randf_range(-1, 1), 0) * _shake * 0.35
	cam.position = pos
	if pos.distance_to(look) > 0.01:
		cam.look_at(look)
	cam.fov = float(s["fov"])


func _apply_subs() -> void:
	var idx := -1
	for i in SUBS.size():
		if _t >= float(SUBS[i][0]) and _t < float(SUBS[i][1]):
			idx = i
	if idx == _cur_sub:
		return
	_cur_sub = idx
	var tw := create_tween()
	if idx < 0:
		tw.tween_property(sub_box, "modulate:a", 0.0, 0.2)
		return
	var s: Array = SUBS[idx]
	sub_name.text = Loc.t(str(s[3]))
	sub_name.add_theme_color_override("font_color", Color("#B07CFF") if str(s[2]) == "barao" else Color("#FFE94A"))
	sub_text.text = Loc.t(str(s[4]))
	sub_text.visible_ratio = 0.0
	sub_box.modulate.a = 1.0
	tw.tween_property(sub_text, "visible_ratio", 1.0, 0.8)
