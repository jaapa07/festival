extends Node
## Autoload "Rng": aleatoriedade reproduzivel por semente.

var _rng := RandomNumberGenerator.new()
var seed_value: int = 0


func _ready() -> void:
	reseed(int(Time.get_unix_time_from_system()))


func reseed(s: int) -> void:
	seed_value = s
	_rng.seed = s


func range_i(a: int, b: int) -> int:
	return _rng.randi_range(a, b)


func range_f(a: float, b: float) -> float:
	return _rng.randf_range(a, b)


func chance(p: float) -> bool:
	return _rng.randf() < p


func pick(arr: Array) -> Variant:
	if arr.is_empty():
		return null
	return arr[_rng.randi_range(0, arr.size() - 1)]


func shuffle(arr: Array) -> Array:
	var a := arr.duplicate()
	for i in range(a.size() - 1, 0, -1):
		var j := _rng.randi_range(0, i)
		var t: Variant = a[i]
		a[i] = a[j]
		a[j] = t
	return a


func weighted(weights: Array) -> int:
	var total := 0.0
	for w in weights:
		total += float(w)
	if total <= 0.0:
		return 0
	var r := _rng.randf() * total
	for i in weights.size():
		r -= float(weights[i])
		if r <= 0.0:
			return i
	return weights.size() - 1


func get_state() -> int:
	return _rng.state


func set_state(s: int) -> void:
	_rng.state = s
