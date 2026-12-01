extends RefCounted
## Idiomas: cobertura da traducao EN, troca de locale e textos formatados.
## A lista de chaves vem de tools/i18n_extract.py --keys tests/unit/i18n_keys.json.

var t: Node


func _en() -> Translation:
	return load("res://locale/translations.en.translation") as Translation


func _keys() -> Array:
	var f := FileAccess.open("res://tests/unit/i18n_keys.json", FileAccess.READ)
	if f == null:
		return []
	var parsed: Variant = JSON.parse_string(f.get_as_text())
	return parsed if parsed is Array else []


func _restore_pt() -> void:
	Game.set_language("pt_BR")


func test_toda_chave_tem_traducao_en() -> void:
	var keys := _keys()
	t.check(keys.size() > 500, "lista de chaves extraidas carregada (%d)" % keys.size())
	var tr := _en()
	t.check(tr != null, "traducao EN registrada")
	if tr == null:
		return
	var missing: Array = []
	for k in keys:
		if String(tr.get_message(StringName(k))).strip_edges() == "":
			missing.append(k)
	t.check(missing.is_empty(), "chaves sem traducao EN: %s" % str(missing.slice(0, 5)))


func test_placeholders_e_bbcode_iguais() -> void:
	var tr := _en()
	var re := RegEx.create_from_string("%[-+0-9.]*[dsf%]")
	var bad: Array = []
	var keys := _keys()
	t.check(keys.size() > 500, "lista de chaves")
	for k in keys:
		var pt := String(k)
		var en := String(tr.get_message(StringName(pt)))
		var a: Array = re.search_all(pt).map(func(m: RegExMatch) -> String: return m.get_string())
		var b: Array = re.search_all(en).map(func(m: RegExMatch) -> String: return m.get_string())
		if a != b or pt.count("[b]") != en.count("[b]") or pt.count("[/b]") != en.count("[/b]"):
			bad.append(pt)
	t.check(bad.is_empty(), "placeholders/BBCode diferentes: %s" % str(bad.slice(0, 3)))


func test_portugues_e_padrao() -> void:
	t.eq(str(ProjectSettings.get_setting("internationalization/locale/fallback")), "pt_BR", "fallback pt_BR (sem cair no ingles)")
	_restore_pt()
	t.eq(Loc.current(), "pt_BR")
	t.eq(Data.board_name("porto_nuvens"), "Porto das Nuvens")
	t.eq(Loc.t("Vez de %s!") % "Pipa", "Vez de Pipa!")
	t.eq(Loc.dec("%.1f m" % 2.5), "2,5 m")
	t.eq(Loc.ordinal(1), "1º")


func test_troca_para_ingles() -> void:
	Game.set_language("en")
	t.eq(Loc.current(), "en")
	t.eq(TranslationServer.get_locale(), "en")
	t.eq(Data.board_name("porto_nuvens"), "Cloud Harbor", "nome do tabuleiro")
	t.eq(Data.board_name("floresta_relogios"), "Clockwork Forest")
	t.eq(str(Data.minigame_info("m01").get("name", "")), "Lantern Dash", "nome do minigame")
	t.eq(Data.item_name("escudo"), "Bubble Shield", "nome do item")
	t.eq(Data.char_name("pipa"), "Pipa", "nomes proprios ficam iguais")
	t.eq(str(Data.characters["pipa"]["concept"]), "Aviator fox cub", "conceito localizado no Data")
	t.eq(Loc.t("Vez de %s!") % "Pipa", "Pipa's turn!", "texto formatado")
	t.eq(Loc.t("Comprar Cristal por %d moedas?") % 20, "Buy the Crystal for 20 coins?")
	t.eq(Loc.t("A ordem será: [b]%s[/b]!") % "Pipa", "The order will be: [b]Pipa[/b]!", "BBCode preservado")
	t.eq(Loc.dec("%.1f m" % 2.5), "2.5 m", "ponto decimal em ingles")
	t.eq([Loc.ordinal(1), Loc.ordinal(2), Loc.ordinal(3), Loc.ordinal(4), Loc.ordinal(11)], ["1st", "2nd", "3rd", "4th", "11th"])
	t.eq(Loc.t("%s lugar!") % Loc.ordinal(2), "2nd place!")
	t.eq(Loc.t(Game.MODES["classic"]), "Classic Party")
	# Label traduz sozinho quando o texto e uma chave
	var l := Label.new()
	l.text = "Voltar"
	t.eq(l.tr(l.text), "Back")
	l.free()
	t.eq(bool(Game.settings["language_chosen"]), true)
	_restore_pt()
	t.eq(Data.board_name("porto_nuvens"), "Porto das Nuvens", "volta ao portugues")
	t.eq(str(Data.minigame_info("m01").get("name", "")), "Corrida das Lanternas")
