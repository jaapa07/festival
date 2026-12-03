extends Node3D
## Campanha: 6 regioes (uma por tabuleiro). Cada regiao: partida introdutoria, 3 desafios de dominio
## (minigames) e final contra o campeao da regiao. Desbloqueia personagens, cosmeticos e a Cidadela.

const REGIONS := [
	{"board": "porto_nuvens", "champion": "bento", "games": ["m01", "m11", "m17"], "title": "Porto das Nuvens"},
	{"board": "floresta_relogios", "champion": "salvia", "games": ["m04", "m03", "m21"], "title": "Floresta dos Relógios"},
	{"board": "mercado_flutuante", "champion": "brasa", "games": ["m08", "m15", "m14"], "title": "Mercado Flutuante"},
	{"board": "vulcao_vidro", "champion": "quartzo", "games": ["m02", "m10", "m22"], "title": "Vulcão de Vidro"},
	{"board": "estacao_aurora", "champion": "lume", "games": ["m12", "m06", "m24"], "title": "Estação Aurora"},
	{"board": "arquipelago_coral", "champion": "nina", "games": ["m09", "m18", "m23"], "title": "Arquipélago de Coral"},
]
const STAGE_NAMES := ["Partida de boas-vindas", "Desafio 1", "Desafio 2", "Desafio 3", "Final contra o campeão"]
const REWARDS := {0: "Cosmético: Pedestal Estrelado", 1: "Personagem liberado: Quartzo na Festa", 3: "Personagem liberado: Sálvia na Festa", 5: "Tabuleiro liberado: Cidadela do Barão"}

var ui: Control
var backdrop: MenuBackdrop
var region := 0
var hero := "pipa"
var busy := false


func _ready() -> void:
	if not Game.unlocks.has("campaign") or not (Game.unlocks["campaign"] is Dictionary):
		Game.unlocks["campaign"] = {}
	hero = str(Game.unlocks["campaign"].get("hero", "pipa"))
	_consume_result()
	region = _first_open_region()
	ui = MenuKit.root_control(self)
	_set_backdrop()
	_build()
	Audio.play_music("campaign")


func progress(r: int) -> int:
	return int(Game.unlocks["campaign"].get(str(r), 0))


func _first_open_region() -> int:
	for r in REGIONS.size():
		if progress(r) < STAGE_NAMES.size():
			return r
	return 0


func _consume_result() -> void:
	var st: Dictionary = Game.campaign_stage
	if st.is_empty() or not st.has("result"):
		return
	if st["result"] == "win":
		_complete(int(st["region"]), int(st["stage"]))
	Game.campaign_stage = {}


func _complete(r: int, stage: int) -> void:
	var c: Dictionary = Game.unlocks["campaign"]
	if stage >= progress(r):
		c[str(r)] = stage + 1
	if stage == STAGE_NAMES.size() - 1:
		if r == 1:
			Game.unlock("characters", "quartzo")
		if r == 3:
			Game.unlock("characters", "salvia")
		if r == 0:
			Game.unlock("cosmetics", "pedestal_estrelado")
		if r == REGIONS.size() - 1:
			Game.unlock("boards", "cidadela_barao")
	Save.save_all()


func _set_backdrop() -> void:
	if backdrop:
		backdrop.queue_free()
	backdrop = MenuBackdrop.new()
	backdrop.board_id = REGIONS[region]["board"]
	backdrop.characters = [hero, REGIONS[region]["champion"]] as Array[String]
	add_child(backdrop)


func _build() -> void:
	for c in ui.get_children():
		c.queue_free()
	var vb := MenuKit.panel(ui, Vector2(60, 30), Vector2(820, 0), UITheme.PURPLE)
	MenuKit.title(vb, Loc.t("Campanha"), 46)
	var hb := MenuKit.button(vb, Loc.t("Seu herói: %s (trocar)") % Data.char_name(hero), func() -> void:
		var i := Data.playable.find(hero)
		hero = Data.playable[(i + 1) % Data.playable.size()]
		Game.unlocks["campaign"]["hero"] = hero
		Save.save_all()
		_set_backdrop()
		_build(), 780)
	var row := HBoxContainer.new()
	vb.add_child(row)
	MenuKit.button(row, "«", func() -> void:
		region = (region - 1 + REGIONS.size()) % REGIONS.size()
		_set_backdrop()
		_build(), 90)
	var rl := UITheme.label(Loc.t("Região %d: %s") % [region + 1, Loc.t(REGIONS[region]["title"])], 32, UITheme.PINK, true)
	rl.custom_minimum_size = Vector2(580, 0)
	rl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	row.add_child(rl)
	MenuKit.button(row, "»", func() -> void:
		region = (region + 1) % REGIONS.size()
		_set_backdrop()
		_build(), 90)
	var unlocked_region := region == 0 or progress(region - 1) >= STAGE_NAMES.size()
	var p := progress(region)
	for s in STAGE_NAMES.size():
		var label: String = Loc.t(STAGE_NAMES[s])
		if s >= 1 and s <= 3:
			label += ": " + str(Data.minigames.get(REGIONS[region]["games"][s - 1], {}).get("name", "?"))
		if s == 4:
			label += " (%s)" % Data.char_name(REGIONS[region]["champion"])
		var mark := Loc.t("[feito]") + " " if s < p else ("» " if s == p else Loc.t("(bloqueado)") + " ")
		var stage := s
		var b := MenuKit.button(vb, mark + label, func() -> void: _play_stage(stage), 780, 60)
		b.disabled = not unlocked_region or s > p
	if not unlocked_region:
		vb.add_child(UITheme.label(Loc.t("Complete a região anterior para liberar esta."), 26, UITheme.PINK))
	if REWARDS.has(region):
		vb.add_child(UITheme.label(Loc.t("Recompensa da região: ") + Loc.t(REWARDS[region]), 26, UITheme.PURPLE, true))
	MenuKit.button(vb, Loc.t("Voltar"), func() -> void: Game.goto("res://scenes/menus/main_menu.tscn"), 780)
	hb.grab_focus.call_deferred()


func _make_players(champion_level: int) -> void:
	Game.default_players(1)
	var others: Array = Data.playable.filter(func(c: String) -> bool: return c != hero and c != REGIONS[region]["champion"])
	others = Rng.shuffle(others)
	Game.players[0].character_id = hero
	Game.players[1].character_id = REGIONS[region]["champion"]
	Game.players[1].ai_level = champion_level
	Game.players[2].character_id = others[0]
	Game.players[3].character_id = others[1]
	for i in range(2, 4):
		Game.players[i].ai_level = mini(region / 2, 2)
	Game.reset_for_match()


func _play_stage(stage: int) -> void:
	if busy:
		return
	busy = true
	Game.campaign_stage = {"region": region, "stage": stage}
	if stage == 0 or stage == 4:
		_make_players(1 if stage == 0 else 2)
		Game.mode = "classic"
		Game.board_id = REGIONS[region]["board"]
		Game.rounds = 5 if stage == 0 else 8
		Game.bonus_enabled = true
		Save.clear_match()
		Game.goto("res://scenes/board/board.tscn")
		return
	# desafio de minigame: precisa vencer (1o lugar / equipe vencedora)
	_make_players(mini(region / 2 + 1, 2))
	var id: String = REGIONS[region]["games"][stage - 1]
	var info: Dictionary = Data.minigames[id]
	var kind := str(info["type"])
	var teams := [0, 1] if kind == "duel" else ([0, 0, 1, 1] if kind == "2v2" else ([0, 1, 1, 1] if kind == "1v3" else [0, 1, 2, 3]))
	if not ResourceLoader.exists(str(info["scene"])):
		busy = false
		return
	var mg: MinigameBase = (load(str(info["scene"])) as PackedScene).instantiate()
	mg.configure(id, kind, teams, "campaign")
	await Transition.cover()
	ui.get_parent().visible = false
	backdrop.visible = false
	add_child(mg)
	Transition.reveal()
	var res: Dictionary = await mg.finished
	await Transition.cover()
	mg.queue_free()
	await get_tree().process_frame
	backdrop.visible = true
	backdrop.cam.current = true
	ui.get_parent().visible = true
	Transition.reveal()
	var pl: Array = res.get("placements", [4, 4, 4, 4])
	var won: bool = int(pl[0]) == 1 and not bool(res.get("quit", false))
	if won:
		_complete(region, stage)
		Audio.sfx("fanfare_short")
	else:
		Audio.sfx("buzzer")
	Game.campaign_stage = {}
	busy = false
	_build()
	var msg := UITheme.label(Loc.t("Desafio vencido!") if won else Loc.t("Não foi dessa vez... tente de novo!"), 48, UITheme.GREEN if won else UITheme.PINK, true, 14)
	msg.position = Vector2(960, 900)
	ui.add_child(msg)
	Audio.play_music("campaign")


func _process(_d: float) -> void:
	if not busy and not Transition.covered and MenuKit.back_pressed():
		Game.goto("res://scenes/menus/main_menu.tscn")
