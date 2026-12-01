class_name HubBackdrop
extends Node3D
## Fundo 3D do titulo e dos menus: o Castelo do Festival (diorama "castelo_festival") com a camera
## passeando devagar por pontos bem enquadrados, fogos de artificio ocasionais e personagens na praca.
## framing "title": castelo centralizado (logo em cima); "menu": castelo deslocado para a direita
## (o painel do menu fica a esquerda).

const BOARD := "castelo_festival"
## Pontos de camera (posicao, alvo) em coordenadas Godot. A camera vai de um ao outro com
## easing suave (pausa leve em cada enquadramento) e volta ao primeiro.
const POINTS_TITLE := [
	[Vector3(0.0, 6.0, 31.0), Vector3(0.0, 9.6, -4.0)],
	[Vector3(-15.0, 7.5, 26.0), Vector3(-1.0, 9.0, -3.0)],
	[Vector3(-4.0, 3.5, 22.0), Vector3(0.0, 9.8, -6.0)],
	[Vector3(16.0, 6.5, 25.0), Vector3(1.0, 9.0, -3.0)],
	[Vector3(5.0, 11.0, 30.0), Vector3(0.0, 8.6, -5.0)],
]
const POINTS_MENU := [
	[Vector3(-6.0, 7.0, 30.0), Vector3(-6.5, 5.6, -4.0)],
	[Vector3(-18.0, 9.0, 22.0), Vector3(-6.0, 5.0, -4.0)],
	[Vector3(-9.0, 4.5, 21.0), Vector3(-6.0, 6.0, -6.0)],
	[Vector3(8.0, 9.0, 27.0), Vector3(-5.0, 5.0, -4.0)],
]
const SLOTS := [Vector3(-2.4, 0.9, 2.2), Vector3(2.4, 0.9, 2.2), Vector3(-1.2, 0.9, 3.6), Vector3(1.2, 0.9, 3.6)]

@export var framing: String = "title"
@export var characters: Array[String] = ["pipa", "brasa", "lume", "nina"]
@export var segment_time: float = 11.0
@export var fireworks: bool = true

var env: BoardEnv
var cam: Camera3D
var models: Array[CharacterModel] = []
var _t := 0.0
var _fw := 2.5
var _points: Array = []


func _ready() -> void:
	env = BoardEnv.new()
	env.board_id = BOARD
	add_child(env)
	_points = POINTS_MENU if framing == "menu" else POINTS_TITLE
	cam = Camera3D.new()
	cam.fov = 46
	cam.far = 400
	add_child(cam)
	cam.current = true
	# personagens comemorando no palco do festival
	var anims := ["celebrate", "wave", "dance", "celebrate"]
	for i in characters.size():
		var m := CharacterModel.new()
		m.character_id = characters[i]
		add_child(m)
		m.scale = Vector3.ONE * 1.5
		m.position = SLOTS[i % SLOTS.size()]
		models.append(m)
		var a: String = anims[i % anims.size()]
		if m.anim and not m.anim.has_animation(a):
			a = "celebrate"
		m.play(a)
	_t = randf() * segment_time * 0.3
	_update_cam()


func _process(delta: float) -> void:
	_t += delta
	_update_cam()
	for m in models:
		var d := cam.global_position - m.global_position
		m.rotation.y = lerp_angle(m.rotation.y, atan2(d.x, d.z), minf(1.0, delta * 2.0))
	if fireworks and not Game.reduce_motion():
		_fw -= delta
		if _fw <= 0.0:
			_fw = randf_range(2.2, 4.0)
			var p := Vector3(randf_range(-16.0, 16.0), randf_range(15.0, 21.0), randf_range(-22.0, -8.0))
			Fx.spawn(self, "firework", p, randf_range(1.6, 2.4))


func _update_cam() -> void:
	var n := _points.size()
	var seg := fmod(_t / segment_time, float(n))
	var i := int(seg)
	var f := seg - float(i)
	f = f * f * (3.0 - 2.0 * f)
	var a: Array = _points[i]
	var b: Array = _points[(i + 1) % n]
	var pos: Vector3 = (a[0] as Vector3).lerp(b[0], f)
	var look: Vector3 = (a[1] as Vector3).lerp(b[1], f)
	# respiracao leve da camera
	pos += Vector3(sin(_t * 0.31) * 0.4, sin(_t * 0.23) * 0.25, 0.0)
	cam.position = pos
	cam.look_at(look)
