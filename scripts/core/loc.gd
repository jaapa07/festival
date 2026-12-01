class_name Loc
extends RefCounted
## Idiomas (i18n). O texto em portugues e a propria chave de traducao (msgid);
## as traducoes ficam em res://locale/translations.csv (importado como Translation).
## Controls (Label/Button/RichTextLabel/Label3D) ja traduzem sozinhos quando o texto e
## identico a uma chave; textos montados com % ou + passam por Loc.t ANTES de formatar.

const LANGUAGES := ["pt_BR", "en"]
const LANGUAGE_NAMES := {"pt_BR": "Português", "en": "English"}  # i18n: ignore


## Traduz um texto (modelo) para o idioma atual. Em pt_BR devolve o proprio texto.
static func t(s: String) -> String:
	return String(TranslationServer.translate(s))


## Traduz cada texto de uma lista (ex.: opcoes de menu vindas de constantes).
static func ta(arr: Array) -> Array:
	var out: Array = []
	for s in arr:
		out.append(t(str(s)) if s is String else s)
	return out


## Separador decimal: virgula em portugues ("2,5 m"), ponto em ingles ("2.5 m").
static func dec(s: String) -> String:
	return s if is_english() else s.replace(".", ",")


## Colocacao: "1º" em portugues, "1st" em ingles.
static func ordinal(n: int) -> String:
	if not is_english():
		return "%dº" % n
	var suf := "th"
	if n % 100 < 11 or n % 100 > 13:
		suf = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
	return "%d%s" % [n, suf]


static func apply(lang: String) -> void:
	if not (lang in LANGUAGES):
		lang = "pt_BR"
	TranslationServer.set_locale(lang)


static func current() -> String:
	return "en" if TranslationServer.get_locale().begins_with("en") else "pt_BR"


static func is_english() -> bool:
	return current() == "en"
