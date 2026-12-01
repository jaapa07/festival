extends SceneTree
## Carrega todos os scripts e cenas do projeto para detectar erros de parse.
func _initialize() -> void:
	var bad := 0
	for f in _list("res://scripts", ".gd") + _list("res://scenes", ".tscn"):
		var r := load(f)
		if r == null:
			bad += 1
			print("CHECK FAIL ", f)
		elif r is GDScript and not (r as GDScript).can_instantiate():
			bad += 1
			print("CHECK FAIL (instantiate) ", f)
	print("CHECK DONE bad=", bad)
	quit()

func _list(dir: String, ext: String) -> Array:
	var out: Array = []
	var d := DirAccess.open(dir)
	if d == null:
		return out
	for f in d.get_files():
		if f.ends_with(ext):
			out.append(dir + "/" + f)
	for sub in d.get_directories():
		out += _list(dir + "/" + sub, ext)
	return out
