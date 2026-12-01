class_name CameraRig
extends Node3D
## Camera do tabuleiro: segue um alvo com suavidade, faz sobrevoos e tremidas.

var cam: Camera3D
var target: Node3D
var target_pos := Vector3.ZERO
var offset := Vector3(0, 7.5, 8.5)
var look_offset := Vector3(0, 0.6, 0)
var follow_speed := 4.0
var free_mode := false
var _shake := 0.0
var _override := false


func _ready() -> void:
	cam = Camera3D.new()
	cam.fov = 48
	cam.far = 400
	add_child(cam)
	cam.current = true


func follow(n: Node3D, snap: bool = false) -> void:
	target = n
	_override = false
	if snap and n:
		target_pos = n.global_position
		cam.global_position = target_pos + offset
		cam.look_at(target_pos + look_offset)


func look_at_point(p: Vector3, snap: bool = false) -> void:
	target = null
	_override = false
	target_pos = p
	if snap:
		cam.global_position = p + offset
		cam.look_at(p + look_offset)


func shake(amount: float = 0.3) -> void:
	if Game.settings.get("screen_shake", true) and not Game.reduce_motion():
		_shake = maxf(_shake, amount)


## Move a camera para uma posicao/alvo especificos (cinematica).
func fly_to(pos: Vector3, look: Vector3, time: float = 1.2) -> void:
	_override = true
	if Game.headless_sim:
		return
	var start_pos := cam.global_position
	var start_look := cam.global_position - cam.global_transform.basis.z * 10.0
	var tw := create_tween()
	tw.tween_method(func(t: float) -> void:
		cam.global_position = start_pos.lerp(pos, t)
		cam.look_at(start_look.lerp(look, t)), 0.0, 1.0, time).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	await tw.finished


## Sobrevoo passando por varios pontos [(pos, look), ...].
func flyover(points: Array, total: float = 8.0) -> void:
	if Game.headless_sim or points.size() < 2:
		return
	_override = true
	var seg := total / float(points.size() - 1)
	cam.global_position = points[0][0]
	cam.look_at(points[0][1])
	for i in range(1, points.size()):
		await fly_to(points[i][0], points[i][1], seg)


func release() -> void:
	_override = false


func _process(delta: float) -> void:
	if _override:
		return
	if target and is_instance_valid(target):
		target_pos = target.global_position
	var want := target_pos + offset
	var k := 1.0 - exp(-follow_speed * delta)
	cam.global_position = cam.global_position.lerp(want, k)
	var look := target_pos + look_offset
	cam.look_at(look)
	if _shake > 0.0:
		cam.global_position += Vector3(randf_range(-1, 1), randf_range(-1, 1), 0) * _shake * 0.3
		_shake = maxf(0.0, _shake - delta * 1.5)
