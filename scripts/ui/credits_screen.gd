extends Node3D
## Creditos com rolagem e licencas dos assets.

var ui: Control
var scroll: ScrollContainer
var _t := 0.0


func _ready() -> void:
	var bd := MenuBackdrop.new()
	bd.characters = ["salvia", "bento", "confete", "barao"] as Array[String]
	add_child(bd)
	ui = MenuKit.root_control(self)
	var pc := PanelContainer.new()
	pc.add_theme_stylebox_override("panel", UITheme.panel(Color(1, 0.97, 0.9, 0.95), UITheme.PURPLE, 30, 6, 10))
	pc.position = Vector2(460, 40)
	pc.custom_minimum_size = Vector2(1000, 1000)
	ui.add_child(pc)
	scroll = ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(980, 980)
	pc.add_child(scroll)
	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 14)
	scroll.add_child(vb)
	MenuKit.logo(vb, Vector2.ZERO, 90)
	var text := Loc.t("""[center][b]Festival dos Mundos[/b]
Um party game de tabuleiro original.

[b]Direção, design, programação, arte 3D, animação, áudio[/b]
Estúdio Cata-Vento (projeto gerado com assistência de IA)

[b]Personagens[/b]
Pipa · Brasa · Lume · Nina Coral · Tubo · Quartzo · Bento · Sálvia
Madame Confete (anfitriã) · Barão Breu (antagonista)

[b]Ferramentas[/b]
Godot Engine 4.3 (MIT) · Blender 4.0 (GPL, usado só como ferramenta)
FluidSynth (LGPL, ferramenta) · Python, NumPy, Pillow

[b]Fontes[/b]
Baloo 2 — SIL Open Font License 1.1
Nunito — SIL Open Font License 1.1

[b]Áudio[/b]
Músicas e efeitos compostos e sintetizados por código para este jogo.
Instrumentos renderizados com o soundfont FluidR3 GM (licença MIT).

[b]Modelos, texturas e ícones[/b]
Todos criados por scripts autorais deste projeto (tools/blender, tools/make_2d_assets.py).
Lista completa em assets/LICENSES.md e assets/manifest.json.

Obrigado por jogar![/center]""")
	var rt := RichTextLabel.new()
	rt.bbcode_enabled = true
	rt.fit_content = true
	rt.custom_minimum_size = Vector2(960, 0)
	rt.add_theme_font_override("normal_font", UITheme.body_font)
	rt.add_theme_font_override("bold_font", UITheme.title_font)
	rt.add_theme_font_size_override("normal_font_size", 28)
	rt.add_theme_font_size_override("bold_font_size", 34)
	rt.add_theme_color_override("default_color", UITheme.BROWN)
	rt.text = text
	vb.add_child(rt)
	var b := MenuKit.button(vb, Loc.t("Voltar"), func() -> void: Game.goto("res://scenes/menus/main_menu.tscn"), 960)
	b.grab_focus.call_deferred()
	Audio.play_music("results")


func _process(delta: float) -> void:
	_t += delta
	if _t > 2.0 and scroll:
		scroll.scroll_vertical += int(delta * 40)
	if not Transition.covered and MenuKit.back_pressed():
		Game.goto("res://scenes/menus/main_menu.tscn")
