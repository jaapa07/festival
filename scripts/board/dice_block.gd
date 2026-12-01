class_name DiceBlock
extends Node3D
## Bloco de dado flutuante: gira mostrando numeros; ao bater, crava o resultado com flash.

signal hit_done(value: int)

var faces: Array = []
var value: int = 1
var spinning := false
var mesh_root: Node3D
var labels: Array[Label3D] = []
var _t := 0.0
var _idx := 0
var _color := Color("#FF8A2B")


func setup(face_values: Array, color: Color = Color("#FF8A2B")) -> void:
	faces = face_values
	_color = color
	mesh_root = (load("res://assets/props/dice.glb") as PackedScene).instantiate()
	add_child(mesh_root)
	Toon.apply(mesh_root, true, 0.25)
	var dirs := [Vector3(0, 0, 0.31), Vector3(0, 0, -0.31), Vector3(0.31, 0, 0), Vector3(-0.31, 0, 0), Vector3(0, 0.31, 0), Vector3(0, -0.31, 0)]
	for d in dirs:
		var l := Label3D.new()
		l.text = "1"
		l.font = load("res://assets/ui/fonts/baloo-2-latin-800-normal.woff2")
		l.font_size = 140
		l.outline_size = 28
		l.modulate = color
		l.outline_modulate = Color("#5A3A22")
		l.pixel_size = 0.0022
		l.position = d
		add_child(l)
		if d.z != 0:
			l.rotation.y = 0.0 if d.z > 0 else PI
		elif d.x != 0:
			l.rotation.y = PI / 2 if d.x > 0 else -PI / 2
		else:
			l.rotation.x = -PI / 2 if d.y > 0 else PI / 2
		labels.append(l)
	scale = Vector3.ZERO
	var tw := create_tween()
	tw.tween_property(self, "scale", Vector3.ONE, 0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	spinning = true


func _process(delta: float) -> void:
	if not spinning:
		return
	_t += delta
	rotation.y += delta * 5.0
	rotation.x = sin(_t * 3.0) * 0.4
	if _t > 0.06:
		_t = 0.0
		_idx = (_idx + 1) % faces.size()
		var shown := str(faces[Rng.range_i(0, faces.size() - 1)]) if faces.size() > 1 else str(faces[0])
		for l in labels:
			l.text = shown


## Bate o dado: resultado ja sorteado pelo RNGService (deterministico).
func hit(result: int) -> void:
	value = result
	spinning = false
	for l in labels:
		l.text = str(result)
	if Game.headless_sim:
		hit_done.emit(result)
		return
	Audio.sfx("dice_hit")
	var tw := create_tween()
	tw.tween_property(self, "rotation", Vector3(0, round(rotation.y / (PI / 2)) * (PI / 2), 0), 0.15)
	tw.parallel().tween_property(self, "position:y", position.y + 0.35, 0.12).set_trans(Tween.TRANS_QUAD)
	tw.tween_property(self, "position:y", position.y, 0.2).set_trans(Tween.TRANS_BOUNCE)
	Fx.spawn(get_parent(), "sparkle", global_position, 1.2)
	await tw.finished
	hit_done.emit(result)


## Some com animacao e devolve o numero flutuante.
func vanish() -> void:
	if Game.headless_sim:
		queue_free()
		return
	var tw := create_tween()
	tw.tween_property(self, "scale", Vector3.ZERO, 0.2).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
	await tw.finished
	queue_free()
