class_name MenuBackdrop
extends Node3D
## Fundo 3D dos menus: diorama de um tabuleiro girando lentamente + personagens animados.

@export var board_id: String = "porto_nuvens"
@export var characters: Array[String] = ["pipa", "brasa", "lume", "nina"]
@export var orbit_speed: float = 0.05
@export var cam_height: float = 15.0
@export var cam_dist: float = 24.0

var cam: Camera3D
var pivot: Node3D
var models: Array[CharacterModel] = []
var _t := 0.0


func _ready() -> void:
	var env := BoardEnv.new()
	env.board_id = board_id
	add_child(env)
	pivot = Node3D.new()
	add_child(pivot)
	cam = Camera3D.new()
	cam.fov = 42
	pivot.add_child(cam)
	cam.position = Vector3(0, cam_height, cam_dist)
	cam.look_at(Vector3(0, 0, 0))
	cam.current = true
	var anims := ["celebrate", "wave", "idle", "celebrate"]
	for i in characters.size():
		var m := CharacterModel.new()
		m.character_id = characters[i]
		add_child(m)
		m.scale = Vector3.ONE * 2.2
		m.position = Vector3(-3.3 + i * 2.2, 0.05, 6.8)
		m.rotation.y = 0.0
		models.append(m)
		m.play(anims[i % anims.size()])
	Fx.ambient(self, "sparkles")


func _process(delta: float) -> void:
	_t += delta
	pivot.rotation.y = sin(_t * orbit_speed * 2.0) * 0.35
	for i in models.size():
		var m := models[i]
		m.rotation.y = atan2(-(cam.global_position.x - m.global_position.x), -(cam.global_position.z - m.global_position.z))
