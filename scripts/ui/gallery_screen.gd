extends Node3D
## Galeria: visualizador 3D dos personagens (com todas as animacoes) e tocador de musicas desbloqueadas.

var ui: Control
var model: CharacterModel
var idx := 0
var anim_idx := 0
var all_chars: Array = []
var info: Label
var anims := ["idle", "walk", "run", "jump", "celebrate", "wave", "victory_pose", "sad", "hit", "defeat", "roll_dice", "idle_bored"]


func _ready() -> void:
	all_chars = Data.playable.duplicate() + ["confete", "barao"]
	var env := BoardEnv.new()
	env.board_id = "porto_nuvens"
	add_child(env)
	var cam := Camera3D.new()
	add_child(cam)
	cam.position = Vector3(0, 2.0, 4.4)
	cam.look_at(Vector3(0, 0.9, 0))
	cam.current = true
	var ped: Node3D = (load("res://assets/props/pedestal.glb") as PackedScene).instantiate()
	add_child(ped)
	ped.scale = Vector3.ONE * 4.0
	ped.position = Vector3(0, -0.3, 0)
	Toon.apply(ped)
	ui = MenuKit.root_control(self)
	var vb := MenuKit.panel(ui, Vector2(60, 60), Vector2(620, 0), UITheme.PURPLE)
	MenuKit.title(vb, Loc.t("Galeria"), 46)
	info = UITheme.label("", 26)
	info.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	info.custom_minimum_size = Vector2(580, 120)
	vb.add_child(info)
	var first := MenuKit.button(vb, Loc.t("« Personagem anterior"), func() -> void: _change(-1), 580)
	MenuKit.button(vb, Loc.t("Próximo personagem »"), func() -> void: _change(1), 580)
	MenuKit.button(vb, Loc.t("Próxima animação"), _next_anim, 580)
	vb.add_child(UITheme.label(Loc.t("Músicas"), 30, UITheme.PURPLE, true))
	var tracks := [["menu", Loc.t("Menu")], ["title", Loc.t("Título")], ["minigame_calmo", Loc.t("Minigame calmo")], ["minigame_tenso", Loc.t("Minigame tenso")], ["victory", Loc.t("Vitória")]]
	for bid in Data.board_order:
		var music: String = str(Data.boards[bid].get("music", ""))
		if bid in Game.unlocks.get("music", []) or Game.is_board_unlocked(bid):
			tracks.append([music, Data.board_name(bid)])
	var mb := MenuKit.button(vb, "", func() -> void: pass, 580)
	var ti := [0]
	var upd := func() -> void: mb.text = Loc.t("Música: ") + str(tracks[ti[0]][1])
	upd.call()
	mb.pressed.connect(func() -> void:
		ti[0] = (ti[0] + 1) % tracks.size()
		upd.call()
		Audio.play_music(str(tracks[ti[0]][0])))
	MenuKit.button(vb, Loc.t("Voltar"), func() -> void: Game.goto("res://scenes/menus/main_menu.tscn"), 580)
	first.grab_focus.call_deferred()
	_change(0)
	Audio.play_music("menu")


func _change(d: int) -> void:
	idx = (idx + d + all_chars.size()) % all_chars.size()
	if model:
		model.queue_free()
	model = CharacterModel.new()
	model.character_id = all_chars[idx]
	add_child(model)
	model.scale = Vector3.ONE * 1.6
	model.rotation.y = PI
	anim_idx = 0
	model.play("wave")
	var c: Dictionary = Data.characters[all_chars[idx]]
	var dice := ""
	if c.has("dice"):
		dice = Loc.t("\nDado pessoal: ") + str(c["dice"])
	info.text = "%s\n%s%s" % [c["name"], c["concept"], dice]
	Audio.voice(all_chars[idx], "alegria")


func _next_anim() -> void:
	anim_idx = (anim_idx + 1) % anims.size()
	model.play(anims[anim_idx])
	info.text = info.text.split(Loc.t("\nAnimação"))[0] + Loc.t("\nAnimação: ") + anims[anim_idx]


func _process(delta: float) -> void:
	if model:
		model.rotation.y += delta * 0.4
	if not Transition.covered and MenuKit.back_pressed():
		Game.goto("res://scenes/menus/main_menu.tscn")
