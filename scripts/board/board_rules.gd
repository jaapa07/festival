class_name BoardRules
extends Node
## Regras especificas de um tabuleiro. Cada mapa estende esta classe em scripts/boards/<id>_rules.gd.
## Todos os metodos "async" podem usar await (dialogos, cinematicas).

var s: BoardSession
var flags: Dictionary = {}


func setup(session: BoardSession) -> void:
	s = session


## Texto da apresentacao da Madame Confete.
func intro_text() -> String:
	return Loc.t("Bem-vindos! Juntem moedas e comprem Cristais de Festival!")


## Chamado no comeco de cada rodada (antes do 1o jogador).
func on_round_start(_round: int) -> void:
	pass


## Casa de evento (!). Implementacao padrao: presente da festa.
func on_event_space(p: PlayerState) -> void:
	var amount := Rng.range_i(3, 6)
	await s.hud.say("confete", Loc.t("Evento surpresa! A festa presenteia [b]%s[/b] com %d moedas!") % [p.display_name(), amount], 1.0)
	s.give_coins(p, amount)


## Passou por um no de passagem do tipo especial deste mapa (dock, station, stall, gate...).
## Retorna true se o jogador deve PARAR o movimento (ex.: foi transportado).
func on_pass(_p: PlayerState, _nid: String) -> bool:
	return false


## A loja deste no esta aberta? (mapas podem fechar lojas, ex.: noite na Floresta)
func shop_open(_p: PlayerState, _nid: String) -> bool:
	return true


## Caiu numa casa; retorna true se o mapa tratou a casa (substitui o efeito padrao).
func on_land(_p: PlayerState, _nid: String) -> bool:
	return false


## Bonus/ajustes de fim de jogo especificos do mapa.
func end_bonus() -> void:
	pass


## Valor adicional que a IA atribui a parar/passar num no.
func ai_node_value(_p: PlayerState, _nid: String) -> float:
	return 0.0


## Atualiza visuais (pontes, mare, etc.) apos mudanca de flags.
func refresh_visuals(_instant: bool = false) -> void:
	pass


func snapshot() -> Dictionary:
	return {"flags": flags.duplicate()}


func restore(d: Dictionary) -> void:
	flags = d.get("flags", {}).duplicate()
	refresh_visuals(true)


## Todas as combinacoes de flags que o mapa pode assumir (para testes de conectividade).
func flag_states() -> Array:
	var names: Array = s.graph.all_flags() if s else []
	var out: Array = []
	var n := names.size()
	for mask in range(1 << mini(n, 8)):
		var d := {}
		for i in mini(n, 8):
			d[names[i]] = (mask >> i) & 1 == 1
		out.append(d)
	return out
