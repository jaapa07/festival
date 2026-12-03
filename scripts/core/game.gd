extends Node
## Autoload "Game": configuracao da partida, jogadores, preferencias e navegacao.

signal coins_changed(player: int, delta: int)
signal crystals_changed(player: int, delta: int)
signal items_changed(player: int)
signal settings_changed

const MODES := {
	"classic": "Festa Clássica",
	"arena": "Arena de Minigames",
	"teams": "Festa em Duplas",
	"caravan": "Caravana do Festival",
	"baron": "Fuja do Barão",
	"campaign": "Campanha",
}

var mode: String = "classic"
var board_id: String = "porto_nuvens"
var rounds: int = 10
var bonus_enabled: bool = true
var rules_agitada: bool = false   # regra opcional "Festa Agitada" (passo Regras da festa)
var ai_level: int = 1
var players: Array[PlayerState] = []
var campaign_stage: Dictionary = {}     # contexto quando a partida vem da campanha
var last_results: Dictionary = {}
var arena_queue: Array = []

var settings := {
	"music_vol": 0.8, "sfx_vol": 0.9, "voice_vol": 0.9, "ui_vol": 0.8,
	"fullscreen": false, "reduce_motion": false, "colorblind": false, "screen_shake": true,
	"text_speed": 1.0, "touch_controls": false, "graphics": "auto", "ui_size": "auto", "ai_speed": 1.0, "language": "pt_BR", "language_chosen": false, "high_contrast": false,
}
var unlocks := {"boards": [], "cosmetics": [], "campaign": {}, "music": [], "characters": []}
var headless_sim: bool = false   # simulacao automatica (testes)


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Save.load_all()
	apply_language()
	apply_settings()
	get_tree().root.theme = UITheme.build()


func default_players(humans: int = 1) -> void:
	players.clear()
	var chars: Array = Data.playable.duplicate()
	for i in 4:
		var p := PlayerState.new()
		p.index = i
		p.character_id = str(chars[i])
		p.is_ai = i >= humans
		p.ai_level = ai_level
		p.device = i
		players.append(p)


func reset_for_match() -> void:
	for p in players:
		p.coins = Economy.START_COINS
		p.crystals = 0
		p.items.clear()
		p.space_id = ""
		p.prev_space_id = ""
		p.shielded = false
		p.key_active = false
		p.animo = Economy.MAX_ANIMO
		p.dice_penalty = 0
		for k in p.stats:
			p.stats[k] = 0


func humans() -> Array:
	var out: Array = []
	for p in players:
		if not p.is_ai:
			out.append(p.index)
	if out.is_empty():
		out.append(0)
	return out


func is_board_unlocked(id: String) -> bool:
	return bool(Data.boards.get(id, {}).get("unlocked", false)) or id in unlocks["boards"]


const LOCKED_CHARS := ["quartzo", "salvia"]


func is_char_unlocked(cid: String) -> bool:
	return not (cid in LOCKED_CHARS) or cid in unlocks.get("characters", [])


func unlock(kind: String, id: String) -> bool:
	if not unlocks.has(kind):
		unlocks[kind] = []
	if id in unlocks[kind]:
		return false
	unlocks[kind].append(id)
	Save.save_all()
	return true


func set_setting(key: String, value: Variant) -> void:
	settings[key] = value
	apply_settings()
	Save.save_all()
	settings_changed.emit()


## Idioma: aplica o salvo em settings["language"] ("pt_BR" padrao ou "en").
## A variavel de ambiente FESTIVAL_LANG (ex.: "en") força o idioma sem salvar (testes/capturas).
func apply_language() -> void:
	var forced := OS.get_environment("FESTIVAL_LANG")
	if forced != "":
		settings["language"] = forced
		settings["language_chosen"] = true
	Loc.apply(str(settings.get("language", "pt_BR")))
	Data.reload()


func set_language(lang: String) -> void:
	settings["language"] = lang if lang in Loc.LANGUAGES else "pt_BR"
	settings["language_chosen"] = true
	apply_language()
	Save.save_all()
	settings_changed.emit()


func apply_settings() -> void:
	Audio.apply_volumes()
	if is_inside_tree():
		get_tree().root.theme = UITheme.rebuild()
	if not headless_sim and DisplayServer.get_name() != "headless":
		var want := DisplayServer.WINDOW_MODE_FULLSCREEN if settings["fullscreen"] else DisplayServer.WINDOW_MODE_WINDOWED
		if DisplayServer.window_get_mode() != want:
			DisplayServer.window_set_mode(want)


func goto(path: String) -> void:
	get_tree().paused = false
	await Transition.cover()
	get_tree().change_scene_to_file(path)
	await get_tree().process_frame
	await get_tree().process_frame
	Transition.reveal()


## Escala da interface: maior em telas de toque (celular/tablet) para leitura e toque confortaveis.
func ui_scale() -> float:
	match str(settings.get("ui_size", "auto")):
		"normal": return 1.0
		"grande": return 1.3
		"enorme": return 1.6
	if is_touch_device():
		return 1.5
	# PC: telas menores que 1080p ganham letras/quadros maiores
	var h := float(DisplayServer.window_get_size().y) if DisplayServer.get_name() != "headless" else 1080.0
	return 1.25 if h < 900.0 else 1.12


func is_touch_device() -> bool:
	return DisplayServer.is_touchscreen_available() or OS.has_feature("mobile") or OS.has_feature("web_android") or OS.has_feature("web_ios") or bool(settings.get("touch_controls", false))


## Celular/web usa o renderizador de compatibilidade e efeitos mais leves.
func low_end() -> bool:
	var g := str(settings.get("graphics", "auto"))
	if g == "baixo":
		return true
	if g == "alto":
		return false
	# automatico: so o renderizador de compatibilidade (navegador) usa o modo leve;
	# celular nativo (Vulkan "mobile") e PC usam qualidade alta
	return OS.has_feature("web") or str(ProjectSettings.get_setting_with_override("rendering/renderer/rendering_method")) == "gl_compatibility"


func reduce_motion() -> bool:
	return bool(settings.get("reduce_motion", false))
