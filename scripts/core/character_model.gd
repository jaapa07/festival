class_name CharacterModel
extends Node3D
## Instancia o modelo .glb de um personagem e controla suas animacoes.

const LOOPING := ["idle", "idle_bored", "walk", "run", "celebrate", "sad", "wave", "dance", "think", "sit_ride", "fall"]

@export var character_id: String = "pipa":
	set(v):
		character_id = v
		if is_inside_tree():
			_build()
@export var outline: bool = true

var anim: AnimationPlayer
var model: Node3D
var current: String = ""
var _idle_timer := 0.0


func _ready() -> void:
	_build()


func _build() -> void:
	if model:
		model.queue_free()
		model = null
	var path := "res://assets/characters/%s/%s.glb" % [character_id, character_id]
	if not ResourceLoader.exists(path):
		push_error("CharacterModel: sem modelo " + path)
		return
	model = (load(path) as PackedScene).instantiate()
	add_child(model)
	Toon.apply(model, outline, 0.35, false, true)
	for mi in model.find_children("*", "MeshInstance3D", true, false):
		(mi as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	anim = model.find_child("AnimationPlayer", true, false)
	if anim:
		for a in anim.get_animation_list():
			var res := anim.get_animation(a)
			res.loop_mode = Animation.LOOP_LINEAR if a in LOOPING else Animation.LOOP_NONE
		anim.animation_finished.connect(_on_finished)
		play("idle")


func play(a: String, blend: float = 0.15, speed: float = 1.0) -> void:
	if anim == null or not anim.has_animation(a):
		return
	if a == current and anim.is_playing() and a in LOOPING:
		anim.speed_scale = speed
		return
	current = a
	anim.speed_scale = speed
	anim.play(a, blend)


## Toca uma animacao unica e depois volta para "then".
func play_once(a: String, then: String = "idle") -> void:
	play(a)
	if anim and anim.has_animation(a):
		if a in LOOPING:
			if not is_inside_tree():
				return
			# animacoes em loop nao emitem animation_finished: espera um ciclo
			var dur := anim.get_animation(a).length / maxf(absf(anim.speed_scale), 0.01)
			await get_tree().create_timer(dur).timeout
			if not is_instance_valid(self) or not is_inside_tree():
				return
		else:
			await anim.animation_finished
		if current == a:
			play(then)


func _on_finished(_a: StringName) -> void:
	pass


func _process(delta: float) -> void:
	if current == "idle":
		_idle_timer += delta
		if _idle_timer > 9.0 and randf() < 0.01:
			_idle_timer = 0.0
			play_once("idle_bored", "idle")
	else:
		_idle_timer = 0.0
