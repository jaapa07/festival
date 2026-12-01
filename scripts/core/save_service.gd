extends Node
## Autoload "Save": grava preferencias, desbloqueios e partida em andamento.

const PATH := "user://save.json"
const SCHEMA_VERSION := 2

var match_snapshot: Dictionary = {}
var path_override: String = ""


func _path() -> String:
	return path_override if path_override != "" else PATH


func save_all() -> bool:
	var data := {
		"schema_version": SCHEMA_VERSION,
		"settings": Game.settings,
		"unlocks": Game.unlocks,
		"keys": InputRouter.custom_keys,
		"match": match_snapshot,
	}
	var f := FileAccess.open(_path(), FileAccess.WRITE)
	if f == null:
		push_warning("Save: nao foi possivel gravar " + _path())
		return false
	f.store_string(JSON.stringify(data, "  "))
	return true


func load_all() -> bool:
	if not FileAccess.file_exists(_path()):
		return false
	var f := FileAccess.open(_path(), FileAccess.READ)
	if f == null:
		return false
	var d: Variant = JSON.parse_string(f.get_as_text())
	if not (d is Dictionary):
		return false
	var data := migrate(d)
	for k in data.get("settings", {}):
		Game.settings[k] = data["settings"][k]
	for k in data.get("unlocks", {}):
		Game.unlocks[k] = data["unlocks"][k]
	var keys: Array = data.get("keys", [])
	for i in mini(keys.size(), 4):
		var dict: Dictionary = {}
		for a in keys[i]:
			dict[a] = int(keys[i][a])
		InputRouter.custom_keys[i] = dict
	InputRouter.rebuild()
	match_snapshot = data.get("match", {})
	return true


func migrate(d: Dictionary) -> Dictionary:
	var v := int(d.get("schema_version", 1))
	if v < 2:
		# v1 nao tinha "unlocks.music"
		var u: Dictionary = d.get("unlocks", {})
		if not u.has("music"):
			u["music"] = []
		d["unlocks"] = u
		d["schema_version"] = 2
	return d


func store_match(snapshot: Dictionary) -> void:
	match_snapshot = snapshot
	save_all()


func clear_match() -> void:
	match_snapshot = {}
	save_all()


func has_match() -> bool:
	return not match_snapshot.is_empty()
