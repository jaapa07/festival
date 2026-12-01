class_name Pawn
extends Node3D
## Peao do tabuleiro: personagem sobre um pedestal colorido (estilo boneco colecionavel).

var player: PlayerState
var model: CharacterModel
var pedestal: Node3D
var shield_fx: MeshInstance3D
var _bob := 0.0


func setup(p: PlayerState) -> void:
	player = p
	name = "Pawn%d" % p.index
	pedestal = (load("res://assets/props/pedestal.glb") as PackedScene).instantiate()
	add_child(pedestal)
	pedestal.scale = Vector3.ONE * 1.25
	for mi in pedestal.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		for s in m.mesh.get_surface_count():
			var mat := m.get_active_material(s)
			if mat is StandardMaterial3D and (mat as StandardMaterial3D).resource_name.begins_with("pedestal_color"):
				var nm := (mat as StandardMaterial3D).duplicate() as StandardMaterial3D
				nm.albedo_color = p.color()
				m.set_surface_override_material(s, nm)
	Toon.apply(pedestal, true, 0.2)
	model = CharacterModel.new()
	model.character_id = p.character_id
	model.position = Vector3(0, 0.11, 0)
	add_child(model)
	# bolha do escudo
	shield_fx = MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = 0.85
	sm.height = 1.7
	shield_fx.mesh = sm
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.5, 0.97, 1.0, 0.18)
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.rim_enabled = true
	mat.rim = 1.0
	mat.emission_enabled = true
	mat.emission = Color("#4FF0FF")
	mat.emission_energy_multiplier = 0.4
	shield_fx.material_override = mat
	shield_fx.position.y = 0.65
	shield_fx.visible = false
	add_child(shield_fx)


func _process(delta: float) -> void:
	if shield_fx:
		shield_fx.visible = player.shielded
		if shield_fx.visible:
			_bob += delta
			shield_fx.scale = Vector3.ONE * (1.0 + sin(_bob * 3.0) * 0.03)


func face(target: Vector3) -> void:
	var d := target - global_position
	d.y = 0
	if d.length() > 0.01:
		var ang := atan2(-d.x, -d.z)
		var tw := create_tween()
		tw.tween_property(self, "rotation:y", lerp_angle(rotation.y, ang, 1.0), 0.12)


func face_camera(cam: Camera3D) -> void:
	if cam:
		face(cam.global_position)


## Pula de casa em casa (arco).
func hop_to(target: Vector3, time: float = 0.28) -> void:
	face(target)
	if Game.headless_sim:
		global_position = target
		return
	model.play("run", 0.08, 1.4)
	var start := global_position
	# antecipacao (agacha), arco com estica, pouso com amassa
	var base := Vector3.ONE
	var tw := create_tween()
	tw.tween_property(model, "scale", base * Vector3(1.15, 0.82, 1.15), time * 0.18)
	tw.tween_method(func(t: float) -> void:
		var p := start.lerp(target, t)
		p.y += sin(t * PI) * 0.5
		global_position = p
		var st := sin(t * PI)
		model.scale = base * Vector3(1.0 - st * 0.08, 1.0 + st * 0.14, 1.0 - st * 0.08), 0.0, 1.0, time * 0.82)
	tw.tween_property(model, "scale", base * Vector3(1.18, 0.8, 1.18), 0.05)
	tw.tween_property(model, "scale", base, 0.12).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	await tw.finished
	Audio.sfx("step", randf_range(0.9, 1.15), -6.0)
	Fx.spawn(get_parent(), "dust_step", global_position + Vector3(0, 0.1, 0), 0.8)


func slide_to(target: Vector3, time: float = 0.5) -> void:
	face(target)
	if Game.headless_sim:
		global_position = target
		return
	model.play("run")
	var tw := create_tween()
	tw.tween_property(self, "global_position", target, time).set_trans(Tween.TRANS_SINE)
	await tw.finished
	model.play("idle")


func land() -> void:
	if Game.headless_sim:
		return
	model.play_once("land", "idle")
	Fx.spawn(get_parent(), "landing_puff", global_position + Vector3(0, 0.1, 0))
	Fx.squash(pedestal, 0.2)


func react(kind: String) -> void:
	if Game.headless_sim:
		return
	match kind:
		"happy":
			model.play_once("celebrate", "idle")
			Audio.voice(player.character_id, "alegria")
		"sad":
			model.play_once("hit", "idle")
			Audio.voice(player.character_id, "frustracao")
		"jump":
			model.play_once("jump", "idle")
