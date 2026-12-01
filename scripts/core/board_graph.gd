class_name BoardGraph
extends RefCounted
## Grafo autorado de um tabuleiro (data/boards/<id>.json).
## Cada no: {type, pos:[x,y,z], next:[ids], tags:[], cond:{next_id: flag}}
## Tipos que contam passo: blue, red, event, lucky, unlucky, item, duel, bank
## Tipos de passagem (nao contam passo): start, shop, crystal_spot, junction, station, stall, dock, gate
## Condicoes de aresta: "flag", "!flag" ou alternativas "a|b" (qualquer uma abre).

const PASS_TYPES := ["start", "shop", "crystal_spot", "junction", "station", "stall", "dock", "gate"]

var id: String = ""
var nodes: Dictionary = {}
var start: String = ""
var crystal_spots: Array = []
var meta: Dictionary = {}


static func load_board(board_id: String) -> BoardGraph:
	var g := BoardGraph.new()
	g.id = board_id
	var f := FileAccess.open("res://data/boards/%s.json" % board_id, FileAccess.READ)
	if f == null:
		push_error("BoardGraph: sem dados para " + board_id)
		return g
	var d: Variant = JSON.parse_string(f.get_as_text())
	if d is Dictionary:
		g.from_dict(d)
	return g


func from_dict(d: Dictionary) -> void:
	nodes = d.get("nodes", {})
	start = str(d.get("start", ""))
	crystal_spots = d.get("crystal_spots", [])
	meta = d
	for k in nodes:
		var n: Dictionary = nodes[k]
		if not n.has("next"):
			n["next"] = []
		if not n.has("tags"):
			n["tags"] = []
		if not n.has("cond"):
			n["cond"] = {}


func node(nid: String) -> Dictionary:
	return nodes.get(nid, {})


func pos(nid: String) -> Vector3:
	var p: Array = nodes.get(nid, {}).get("pos", [0, 0, 0])
	return Vector3(float(p[0]), float(p[1]), float(p[2]))


func type_of(nid: String) -> String:
	return str(nodes.get(nid, {}).get("type", "blue"))


func counts_step(nid: String) -> bool:
	return not (type_of(nid) in PASS_TYPES)


func has_tag(nid: String, tag: String) -> bool:
	return tag in nodes.get(nid, {}).get("tags", [])


## Saidas abertas de um no. flags: estado do tabuleiro (ex.: {"bridge_a": true}).
## Uma aresta condicionada a "flag" so abre se flags[flag] == true; "!flag" abre se false.
func exits(nid: String, flags: Dictionary = {}) -> Array:
	var n: Dictionary = node(nid)
	var out: Array = []
	var cond: Dictionary = n.get("cond", {})
	for nx in n.get("next", []):
		if cond.has(nx):
			if not flag_ok(str(cond[nx]), flags):
				continue
		out.append(str(nx))
	return out


static func flag_ok(expr: String, flags: Dictionary) -> bool:
	if "|" in expr:
		for part in expr.split("|"):
			if flag_ok(part, flags):
				return true
		return false
	if expr.begins_with("!"):
		return not bool(flags.get(expr.substr(1), false))
	return bool(flags.get(expr, false))


func all_flags() -> Array:
	var out: Array = []
	for k in nodes:
		for nx in nodes[k].get("cond", {}):
			for part in str(nodes[k]["cond"][nx]).split("|"):
				var e := part.trim_prefix("!")
				if e != "key" and not (e in out):
					out.append(e)
	return out


func of_type(t: String) -> Array:
	var out: Array = []
	for k in nodes:
		if type_of(k) == t:
			out.append(k)
	return out


## Distancia (em passos que contam) de cada no ate o alvo, considerando flags.
func distances_to(target: String, flags: Dictionary = {}) -> Dictionary:
	# BFS reverso com pesos 0/1 (0-1 BFS)
	var rev: Dictionary = {}
	for k in nodes:
		for nx in exits(k, flags):
			if not rev.has(nx):
				rev[nx] = []
			rev[nx].append(k)
	var dist: Dictionary = {target: 0}
	var dq: Array = [target]
	while not dq.is_empty():
		var cur: String = dq.pop_front()
		for prev in rev.get(cur, []):
			var w := 1 if counts_step(cur) else 0
			var nd := int(dist[cur]) + w
			if not dist.has(prev) or nd < int(dist[prev]):
				dist[prev] = nd
				if w == 0:
					dq.push_front(prev)
				else:
					dq.push_back(prev)
	return dist


## Casas alcancaveis a partir de "from" andando exatamente "steps" passos (para IA/Bussola).
func landing_options(from: String, steps: int, flags: Dictionary = {}) -> Array:
	var out: Array = []
	_walk(from, steps, flags, out, 0)
	return out


func _walk(cur: String, steps: int, flags: Dictionary, out: Array, depth: int) -> void:
	if depth > 200:
		return
	for nx in exits(cur, flags):
		var left := steps - (1 if counts_step(nx) else 0)
		if left <= 0 and counts_step(nx):
			if not (nx in out):
				out.append(nx)
		elif left > 0 or not counts_step(nx):
			_walk(nx, left, flags, out, depth + 1)


## Validacao: alcancabilidade e ausencia de becos sem saida para um conjunto de flags.
func validate(flags: Dictionary = {}, check_unreachable: bool = false) -> Array[String]:
	var errors: Array[String] = []
	if not nodes.has(start):
		errors.append("start invalido")  # i18n: ignore (validacao interna)
		return errors
	var seen := {start: true}
	var stack: Array = [start]
	while not stack.is_empty():
		var c: String = stack.pop_back()
		var ex := exits(c, flags)
		for nx in ex:
			if not nodes.has(nx):
				errors.append("aresta %s -> %s inexistente" % [c, nx])  # i18n: ignore (validacao interna)
				continue
			if not seen.has(nx):
				seen[nx] = true
				stack.append(nx)
	for k in nodes:
		if check_unreachable and not seen.has(k) and not has_tag(k, "offloop"):
			errors.append("no %s inalcancavel (flags %s)" % [k, flags])  # i18n: ignore (validacao interna)
	for cs in crystal_spots:
		var d := distances_to(str(cs), flags)
		for k in nodes:
			# qualquer no (mesmo de atalho fechado, onde um jogador pode ter ficado) precisa chegar ao cristal
			if not d.has(k) and not exits(k, flags).is_empty():
				errors.append("de %s nao chega ao cristal %s (flags %s)" % [k, cs, flags])  # i18n: ignore (validacao interna)
				break
	# becos sem saida em qualquer no
	for k in nodes:
		if exits(k, flags).is_empty():
			errors.append("beco sem saida em %s" % k)  # i18n: ignore (validacao interna)
	return errors


## Nos alcancaveis a partir do inicio considerando a uniao de todos os estados de flags.
func reachable_union(states: Array) -> Dictionary:
	var seen := {}
	for f in states:
		var stack: Array = [start]
		var local := {start: true}
		while not stack.is_empty():
			var c: String = stack.pop_back()
			for nx in exits(c, f):
				if not local.has(nx):
					local[nx] = true
					stack.append(nx)
		for k in local:
			seen[k] = true
	return seen


func count_steps_nodes() -> int:
	var c := 0
	for k in nodes:
		if counts_step(k):
			c += 1
	return c
