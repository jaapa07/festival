extends Node
## Autoload "Data": carrega os JSON de conteudo.

var characters: Dictionary = {}
var playable: Array = []
var items: Dictionary = {}
var max_inventory: int = 3
var minigames: Dictionary = {}
var minigame_order: Array = []
var boards: Dictionary = {}
var board_order: Array = []


func _ready() -> void:
	reload()


func reload() -> void:
	var c := _load("res://data/characters.json")
	characters = c.get("characters", {})
	playable = c.get("playable", [])
	var it := _load("res://data/items.json")
	items = it.get("items", {})
	max_inventory = int(it.get("max_inventory", 3))
	var mg := _load("res://data/minigames.json")
	minigames = mg.get("minigames", {})
	minigame_order = mg.get("order", [])
	var b := _load("res://data/boards.json")
	boards = b.get("boards", {})
	board_order = b.get("order", [])
	# textos dos JSON (em portugues) sao chaves de traducao: localiza no idioma atual.
	# Game.set_language chama reload() ao trocar de idioma.
	for dict in [characters, items, minigames, boards]:
		for id in dict:
			_localize(dict[id])


const TEXT_FIELDS := ["name", "desc", "concept", "controls"]


func _localize(entry: Variant) -> void:
	if not (entry is Dictionary):
		return
	for k in TEXT_FIELDS:
		if entry.has(k) and entry[k] is String:
			entry[k] = Loc.t(entry[k])


func _load(path: String) -> Dictionary:
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		push_error("Data: nao abriu " + path)
		return {}
	var parsed: Variant = JSON.parse_string(f.get_as_text())
	return parsed if parsed is Dictionary else {}


func char_name(id: String) -> String:
	return Loc.t(str(characters.get(id, {}).get("name", id)))


func char_color(id: String) -> Color:
	return Color(str(characters.get(id, {}).get("color", "#FFFFFF")))


func char_dice(id: String) -> Array:
	return characters.get(id, {}).get("dice", [1, 2, 3, 4, 5, 6])


func item_name(id: String) -> String:
	return Loc.t(str(items.get(id, {}).get("name", id)))


func item_price(id: String) -> int:
	return int(items.get(id, {}).get("price", 0))


func board_name(id: String) -> String:
	return Loc.t(str(boards.get(id, {}).get("name", id)))


func item_desc(id: String) -> String:
	return Loc.t(str(items.get(id, {}).get("desc", "")))


func board_desc(id: String) -> String:
	return Loc.t(str(boards.get(id, {}).get("desc", "")))


## Dados do minigame com nome/descricao/controles no idioma atual.
func minigame_info(id: String) -> Dictionary:
	var info: Dictionary = minigames.get(id, {}).duplicate()
	_localize(info)
	return info


func minigames_of_type(t: String) -> Array:
	var out: Array = []
	for id in minigame_order:
		if str(minigames[id].get("type", "")) == t and ResourceLoader.exists(str(minigames[id].get("scene", ""))):
			out.append(id)
	return out


func portrait(id: String) -> Texture2D:
	var p := "res://assets/characters/%s/portrait.png" % id
	if ResourceLoader.exists(p):
		return load(p)
	return null


func icon(name: String) -> Texture2D:
	var p := "res://assets/ui/icons/%s.svg" % name
	if ResourceLoader.exists(p):
		return load(p)
	p = "res://assets/ui/icons/%s.png" % name
	if ResourceLoader.exists(p):
		return load(p)
	return null
