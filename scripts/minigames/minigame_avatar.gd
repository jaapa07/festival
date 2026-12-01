class_name MinigameAvatar
extends CharacterBody3D
## Personagem controlavel dentro de minigames (fisica simples + animacao automatica).

var player_index: int = 0
var player: PlayerState
var model: CharacterModel
var gravity := 24.0
var speed := 6.0
var jump_velocity := 8.5
var auto_anim := true
var frozen := false
var knock := Vector3.ZERO
var _marker: MeshInstance3D


func setup(p: PlayerState) -> void:
	player = p
	collision_layer = 2
	collision_mask = 1 | 2
	var cs := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.32
	cap.height = 1.1
	cs.shape = cap
	cs.position.y = 0.55
	add_child(cs)
	model = CharacterModel.new()
	model.character_id = p.character_id
	add_child(model)
	# anel de cor do jogador no chao
	_marker = MeshInstance3D.new()
	var tm := TorusMesh.new()
	tm.inner_radius = 0.36
	tm.outer_radius = 0.46
	_marker.mesh = tm
	var m := StandardMaterial3D.new()
	m.albedo_color = p.color()
	m.emission_enabled = true
	m.emission = p.color()
	m.emission_energy_multiplier = 0.6
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_marker.material_override = m
	_marker.scale = Vector3(1, 0.2, 1)
	_marker.position.y = 0.04
	add_child(_marker)
	# etiqueta J1..J4 / CPU
	var l := Label3D.new()
	l.text = ("J%d" % (p.index + 1)) if not p.is_ai else "CPU"
	l.font = load("res://assets/ui/fonts/baloo-2-latin-800-normal.woff2")
	l.font_size = 64
	l.outline_size = 16
	l.modulate = p.color().lightened(0.3)
	l.outline_modulate = Color("#5A3A22")
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.pixel_size = 0.004
	l.position.y = 1.55
	l.no_depth_test = true
	add_child(l)


func face(dir: Vector3) -> void:
	dir.y = 0
	if dir.length() > 0.01:
		model.rotation.y = atan2(-dir.x, -dir.z)


## Move no plano XZ com aceleracao suave. Chame em _physics_process / _play_process.
func drive(dir: Vector3, delta: float, spd: float = -1.0) -> void:
	if frozen:
		dir = Vector3.ZERO
	var s := speed if spd < 0 else spd
	var target := dir * s
	var accel := 45.0 if is_on_floor() else 18.0
	velocity.x = move_toward(velocity.x, target.x, accel * delta)
	velocity.z = move_toward(velocity.z, target.z, accel * delta)
	if knock.length() > 0.05:
		velocity.x += knock.x
		velocity.z += knock.z
		knock = knock.lerp(Vector3.ZERO, 6.0 * delta)
	if not is_on_floor():
		velocity.y -= gravity * delta
	move_and_slide()
	if dir.length() > 0.1:
		var want := atan2(-dir.x, -dir.z)
		model.rotation.y = lerp_angle(model.rotation.y, want, 12.0 * delta)
	var acting := model.anim != null and model.anim.is_playing() and model.current in ["hit", "land", "roll_dice", "celebrate", "wave"] and not (model.current in CharacterModel.LOOPING and model.current != "celebrate" and model.current != "wave")
	if auto_anim and not acting:
		if not is_on_floor():
			if model.current != "jump":
				model.play("jump", 0.1)
		else:
			var hs := Vector2(velocity.x, velocity.z).length()
			model.play("run" if hs > 3.5 else ("walk" if hs > 0.6 else "idle"), 0.12, clampf(hs / 5.0, 0.8, 1.6) if hs > 0.6 else 1.0)


func try_jump() -> bool:
	if is_on_floor() and not frozen:
		velocity.y = jump_velocity
		Audio.sfx("jump", randf_range(0.95, 1.1), -4.0)
		return true
	return false


func push(v: Vector3) -> void:
	knock += v


func set_marker_visible(v: bool) -> void:
	_marker.visible = v
