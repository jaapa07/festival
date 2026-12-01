## Executor de testes unitarios (substitui o GUT, que nao pode ser baixado neste ambiente).
## Roda todos os metodos test_* dos scripts em tests/unit/test_*.gd.
## Uso: godot --headless --path . res://tests/unit/test_runner.tscn
extends Node

var _fails := 0
var _passes := 0
var _current := ""


func _ready() -> void:
	_run.call_deferred()


func _run() -> void:
	await get_tree().process_frame
	Save.path_override = "user://test_save.json"
	var d := DirAccess.open("res://tests/unit")
	var files: Array = []
	for f in d.get_files():
		if f.begins_with("test_") and f.ends_with(".gd") and f != "test_runner.gd":
			files.append(f)
	files.sort()
	for f in files:
		var script: GDScript = load("res://tests/unit/" + f)
		if script == null or not script.can_instantiate():
			_fails += 1
			print("FAIL ", f, " — script de teste nao carrega")
			continue
		var obj: Object = script.new()
		if obj is Node:
			add_child(obj)
		obj.set("t", self)
		for m in script.get_script_method_list():
			var name: String = m["name"]
			if not name.begins_with("test_"):
				continue
			_current = "%s::%s" % [f, name]
			var before := _fails
			var r: Variant = obj.call(name)
			if r is Signal:
				await r
			if _fails == before:
				_passes += 1
				print("PASS ", _current)
		if obj is Node:
			obj.queue_free()
	print("TESTES: %d passaram, %d falharam" % [_passes, _fails])
	get_tree().quit(1 if _fails > 0 else 0)


func check(cond: bool, msg: String = "") -> void:
	if not cond:
		_fails += 1
		print("FAIL ", _current, " — ", msg)


func eq(a: Variant, b: Variant, msg: String = "") -> void:
	check(a == b, "%s (esperado %s, obtido %s)" % [msg, str(b), str(a)])
