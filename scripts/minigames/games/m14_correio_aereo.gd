extends MinigameBase
## m14 Correio Aereo (2x2): encomendas descem de balao na praca flutuante. Cada caixa tem duas alcas e e
## pesada demais para uma pessoa: os DOIS parceiros precisam segurar (chegar perto + A) para levanta-la.
## A caixa se move pela media dos analogicos dos dois (se puxarem para lados opostos, ela nao anda).
## Entregar na caixa postal da equipe: comum = 1 ponto, dourada = 2. Mais pontos em 45 s vence.

const Kit := preload("res://scripts/minigames/games/duo_kit.gd")

const X_LIM := 9.5
const Z_LIM := 6.3
const HANDLE := 0.95
const GRAB_R := 1.5
const CARRY_SPEED := 3.6
const MAX_ACTIVE := 3
const DROP := [Vector3(-7.7, 0, 0), Vector3(7.7, 0, 0)]
const MAILBOX := [Vector3(-10.3, 1.5, 0), Vector3(10.3, 1.5, 0)]
const FLOOR_Y := 0.1

var packages: Array = []     # {node, balloon, pos, gold, state, h:[-1,-1], tag, wait}
var grab: Array = [-1, -1, -1, -1]       # indice da encomenda segurada por jogador
var grab_side: Array = [0, 0, 0, 0]
var team_pts: Array = [0, 0]
var reach_t: Array = [0.0, 0.0]    # instante em que a equipe chegou ao placar atual (desempate)
var spawn_t := 0.0
var anims: Array = []
var _t := 0.0
var drop_rings: Array = []
var ai_wait: Array = [0.0, 0.0, 0.0, 0.0]


func _init() -> void:
	time_limit = 45.0
	camera_pos = Vector3(0, 15.5, 12.5)
	camera_look = Vector3(0, 0, 0.8)


func _setup_scene() -> void:
	_t = 0.0
	packages.clear()
	grab = [-1, -1, -1, -1]
	grab_side = [0, 0, 0, 0]
	team_pts = [0, 0]
	reach_t = [0.0, 0.0]
	spawn_t = 0.6
	ai_wait = [0.0, 0.0, 0.0, 0.0]
	make_environment(Color("#5FB8FF"), Color("#D8F2FF"), Color("#BFE6FF"), 1.25, 0.65)
	var level := load_prop("res://assets/minigames/m14/m14.glb")
	anims = Kit.scan_anim(level)
	var floor := StaticBody3D.new()
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = Vector3(26, 0.4, 16)
	cs.shape = bs
	cs.position = Vector3(0, FLOOR_Y - 0.2, 0)
	floor.add_child(cs)
	arena.add_child(floor)
	drop_rings.clear()
	for t in 2:
		var r := Kit.ring(1.45, 1.7, team_color(t), 1.4)
		arena.add_child(r)
		r.position = DROP[t] + Vector3(0, 0.16, 0)
		drop_rings.append(r)
	var slot := {0: 0, 1: 0}
	for i in participants:
		var t := int(teams[int(i)])
		var k: int = slot[t]
		slot[t] = k + 1
		var x := -5.5 if t == 0 else 5.5
		var av := spawn_avatar(int(i), Vector3(x, FLOOR_Y + 0.05, -1.6 + k * 3.2), Vector3(-x, 0, 0))
		av.speed = 5.6


# ------------------------------------------------------------ encomendas
func _spawn_package() -> void:
	var p := Vector3.ZERO
	for tries in 40:
		p = Vector3(Rng.range_f(-6.0, 6.0), 0, Rng.range_f(-4.8, 4.8))
		var ok := true
		for q in packages:
			if (q["pos"] as Vector3).distance_to(p) < 2.8:
				ok = false
		if ok:
			break
	var gold := Rng.chance(0.2)
	var node := load_prop("res://assets/minigames/m14/m14_package_gold.glb" if gold else "res://assets/minigames/m14/m14_package.glb")
	var bal := load_prop("res://assets/minigames/m14/m14_balloon.glb", node)
	bal.position = Vector3(0, 0.6, 0)
	node.position = p + Vector3(0, 9.0, 0)
	var shadow := Kit.ring(0.0, 0.7, Color(0.1, 0.1, 0.2), 0.0)
	(shadow.material_override as StandardMaterial3D).albedo_color = Color(0.15, 0.1, 0.2, 0.35)
	(shadow.material_override as StandardMaterial3D).transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	(shadow.material_override as StandardMaterial3D).emission_enabled = false
	arena.add_child(shadow)
	shadow.position = p + Vector3(0, FLOOR_Y + 0.08, 0)
	var tag := Kit.label3d("", 40, Color.WHITE)
	tag.position = Vector3(0, 1.7, 0)
	node.add_child(tag)
	packages.append({"node": node, "balloon": bal, "pos": p, "y": 9.0, "gold": gold, "state": "fall", "h": [-1, -1], "tag": tag, "shadow": shadow, "team": -1})
	Audio.sfx("whoosh", 1.2, -8.0)


func _remove_package(k: int) -> void:
	var pk: Dictionary = packages[k]
	(pk["shadow"] as Node3D).queue_free()
	packages.remove_at(k)
	for i in 4:
		if int(grab[i]) == k:
			grab[i] = -1
		elif int(grab[i]) > k:
			grab[i] = int(grab[i]) - 1


func _remove_package_ref(pk: Dictionary) -> void:
	var k := packages.find(pk)
	if k >= 0:
		_remove_package(k)


func _handle_pos(pk: Dictionary, side: int) -> Vector3:
	return (pk["pos"] as Vector3) + Vector3(HANDLE * (-1 if side == 0 else 1), 0, 0)


func _holders(pk: Dictionary) -> Array:
	var out: Array = []
	for h in pk["h"]:
		if int(h) >= 0:
			out.append(int(h))
	return out


func _release(i: int) -> void:
	var k := int(grab[i])
	if k < 0 or k >= packages.size():
		grab[i] = -1
		return
	var pk: Dictionary = packages[k]
	var h: Array = pk["h"]
	h[int(grab_side[i])] = -1
	grab[i] = -1
	if _holders(pk).is_empty():
		pk["team"] = -1
	if pk["state"] == "carry":
		pk["state"] = "ground"
		Audio.sfx("stomp", 1.0, -6.0)
		Fx.spawn(arena, "landing_puff", (pk["pos"] as Vector3) + Vector3(0, 0.2, 0))
		Fx.squash(pk["node"], 0.2, 0.3)


func _try_grab(i: int) -> void:
	var av: MinigameAvatar = avatars[i]
	var best := -1
	var best_side := 0
	var best_d := GRAB_R
	for k in packages.size():
		var pk: Dictionary = packages[k]
		if pk["state"] == "fall" or pk["state"] == "deliver":
			continue
		if int(pk["team"]) >= 0 and int(pk["team"]) != int(teams[i]):
			continue
		for side in 2:
			if int(pk["h"][side]) >= 0:
				continue
			var d := av.global_position.distance_to(_handle_pos(pk, side) + Vector3(0, av.global_position.y, 0))
			if d < best_d:
				best_d = d
				best = k
				best_side = side
	if best < 0:
		# perto de uma caixa da outra equipe? sem acesso
		for pk in packages:
			if av.global_position.distance_to(pk["pos"]) < GRAB_R + 0.4 and int(pk["team"]) >= 0 and int(pk["team"]) != int(teams[i]):
				Audio.sfx("buzzer", 1.3, -10.0)
				break
		return
	var pk2: Dictionary = packages[best]
	pk2["h"][best_side] = i
	pk2["team"] = int(teams[i])
	grab[i] = best
	grab_side[i] = best_side
	Audio.sfx("pop", 1.1)
	av.model.play_once("hit", "idle")
	if _holders(pk2).size() == 2:
		pk2["state"] = "carry"
		Audio.sfx("boing", 1.0, -4.0)
		Fx.spawn(arena, "sparkle", (pk2["pos"] as Vector3) + Vector3(0, 1.0, 0))
		Fx.squash(pk2["node"], 0.3, 0.3)


# ------------------------------------------------------------ jogo
func _play_process(delta: float) -> void:
	_t += delta
	Kit.tick_anim(anims, _t)
	for r in drop_rings:
		(r as Node3D).scale = Vector3(1.0 + sin(_t * 4.0) * 0.05, 0.15, 1.0 + sin(_t * 4.0) * 0.05)
	# novas encomendas
	var active := 0
	for pk in packages:
		if pk["state"] != "deliver":
			active += 1
	spawn_t -= delta
	if active < MAX_ACTIVE and spawn_t <= 0.0:
		spawn_t = 1.6
		_spawn_package()
	# entradas (ordem sorteada a cada quadro: nenhuma equipe tem prioridade fixa na disputa por uma caixa)
	var order: Array = participants.duplicate()
	order.shuffle()
	for i in order:
		var idx := int(i)
		if just(idx, "a"):
			if int(grab[idx]) >= 0:
				_release(idx)
			else:
				_try_grab(idx)
	# encomendas
	for k in range(packages.size() - 1, -1, -1):
		_update_package(k, delta)
	# jogadores livres andam normalmente
	for i in participants:
		var idx := int(i)
		var av: MinigameAvatar = avatars[idx]
		if int(grab[idx]) >= 0:
			continue
		av.drive(move_dir(idx), delta)
		av.global_position.x = clampf(av.global_position.x, -X_LIM, X_LIM)
		av.global_position.z = clampf(av.global_position.z, -Z_LIM, Z_LIM)


func _update_package(k: int, delta: float) -> void:
	var pk: Dictionary = packages[k]
	var node: Node3D = pk["node"]
	var tag: Label3D = pk["tag"]
	var pos: Vector3 = pk["pos"]
	match str(pk["state"]):
		"fall":
			pk["y"] = float(pk["y"]) - 3.2 * delta
			node.position = pos + Vector3(sin(_t * 2.0 + k) * 0.15, maxf(FLOOR_Y, float(pk["y"])), 0)
			node.rotation.y = sin(_t * 1.5 + k) * 0.2
			var sh: Node3D = pk["shadow"]
			sh.scale = Vector3.ONE * clampf(1.4 - float(pk["y"]) / 9.0, 0.3, 1.2) * Vector3(1, 0.15, 1)
			if float(pk["y"]) <= FLOOR_Y:
				pk["state"] = "ground"
				node.rotation.y = 0.0
				node.position = pos + Vector3(0, FLOOR_Y, 0)
				var bal: Node3D = pk["balloon"]
				Fx.spawn(arena, "sparkle", bal.global_position + Vector3(0, 2.5, 0))
				bal.queue_free()
				Audio.sfx("pop", 0.9)
				Audio.sfx("stomp", 1.2, -6.0)
				Fx.spawn(arena, "landing_puff", pos + Vector3(0, 0.2, 0))
				Fx.squash(node, 0.3, 0.35)
				sh.visible = false
			tag.text = ""
		"ground":
			node.position = node.position.lerp(pos + Vector3(0, FLOOR_Y, 0), 1.0 - exp(-10.0 * delta))
			var hs := _holders(pk)
			tag.text = Loc.t("PRECISA DE 2!") if hs.size() == 1 else ("x2" if bool(pk["gold"]) else "")
			tag.modulate = team_color(int(pk["team"])).lightened(0.3) if int(pk["team"]) >= 0 else Color("#FFE94A")
			for i in hs:
				_pin_holder(i, pk, Vector3.ZERO, delta)
		"carry":
			var hs2 := _holders(pk)
			var v := Vector3.ZERO
			for i in hs2:
				v += move_dir(i)
			v = v / maxf(1.0, hs2.size()) * CARRY_SPEED
			pos += v * delta
			pos.x = clampf(pos.x, -X_LIM + HANDLE, X_LIM - HANDLE)
			pos.z = clampf(pos.z, -Z_LIM, Z_LIM)
			pk["pos"] = pos
			node.position = node.position.lerp(pos + Vector3(0, 0.75 + sin(_t * 9.0) * 0.04 * minf(1.0, v.length()), 0), 1.0 - exp(-12.0 * delta))
			node.rotation.z = lerpf(node.rotation.z, -v.x * 0.03, 0.2)
			tag.text = "x2" if bool(pk["gold"]) else ""
			for i in hs2:
				_pin_holder(i, pk, v, delta)
			var t := int(pk["team"])
			if t >= 0 and t < 2 and pos.distance_to(DROP[t]) < 1.6:
				_deliver(k, t)
		"deliver":
			pass


func _pin_holder(i: int, pk: Dictionary, v: Vector3, delta: float) -> void:
	var av: MinigameAvatar = avatars[i]
	var side := int(grab_side[i])
	var hp := _handle_pos(pk, side)
	var out := Vector3(-0.42 if side == 0 else 0.42, 0, 0)
	var want := hp + out
	want.y = FLOOR_Y + 0.02
	av.global_position = av.global_position.lerp(want, 1.0 - exp(-14.0 * delta))
	av.velocity = Vector3.ZERO
	av.face(-out)
	if av.model.current != "hit" and av.model.current != "celebrate":
		av.model.play("walk" if v.length() > 0.5 else "idle", 0.15, 1.2)


func _deliver(k: int, t: int) -> void:
	var pk: Dictionary = packages[k]
	pk["state"] = "deliver"
	var pts := 2 if bool(pk["gold"]) else 1
	team_pts[t] = int(team_pts[t]) + pts
	reach_t[t] = _t
	for i in participants:
		if int(teams[int(i)]) == t:
			scores[int(i)] = float(team_pts[t])
	for i in _holders(pk):
		grab[i] = -1
		(avatars[i] as MinigameAvatar).model.play_once("celebrate", "idle")
	pk["h"] = [-1, -1]
	var node: Node3D = pk["node"]
	var mb: Vector3 = MAILBOX[t]
	var tw := node.create_tween()
	tw.tween_property(node, "position", mb + Vector3(0, 1.6, 0), 0.35).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	tw.tween_property(node, "position", mb + Vector3(0, 0.2, 0), 0.2)
	tw.parallel().tween_property(node, "scale", Vector3.ONE * 0.1, 0.2)
	tw.tween_callback(node.queue_free)
	Audio.sfx("item_get" if pts == 2 else "coin_gain")
	Fx.spawn(arena, "confetti", mb + Vector3(0, 1.5, 0), 0.6)
	Kit.popup(arena, "+%d" % pts, mb + Vector3(0, 2.6, 0), team_color(t).lightened(0.2), 96)
	Kit.shake(cam, 0.12)
	Fx.squash(drop_rings[t], 0.4, 0.3)
	# remove da lista no proximo quadro (o tween cuida do no)
	_remove_package_ref.call_deferred(pk)


# ------------------------------------------------------------ IA
func _team_target(t: int) -> int:
	# encomenda que a equipe ja segura
	for k in packages.size():
		var pk: Dictionary = packages[k]
		if int(pk["team"]) == t and pk["state"] != "deliver":
			return k
	# senao, a mais proxima do centro da dupla (dourada conta como mais perto)
	var c := Vector3.ZERO
	var n := 0
	for i in participants:
		if int(teams[int(i)]) == t:
			c += (avatars[int(i)] as MinigameAvatar).global_position
			n += 1
	c /= maxf(1, n)
	var best := -1
	var best_d := 1e9
	for k in packages.size():
		var pk: Dictionary = packages[k]
		if pk["state"] == "deliver" or (int(pk["team"]) >= 0 and int(pk["team"]) != t):
			continue
		var d := c.distance_to(pk["pos"]) - (2.5 if bool(pk["gold"]) else 0.0) + float(pk.get("y", 0.0)) * 0.3
		if d < best_d:
			best_d = d
			best = k
	return best


func _ai_think(i: int, delta: float) -> void:
	var t := int(teams[i])
	var av: MinigameAvatar = avatars[i]
	var k := int(grab[i])
	if k >= 0 and k < packages.size():
		var pk: Dictionary = packages[k]
		if pk["state"] == "carry":
			if ai_tick(i, delta):
				var go: Vector3 = DROP[t] - (pk["pos"] as Vector3)
				go.y = 0
				var ax := dir_to_axis(go)
				if randf() > ai_accuracy(i):
					ax = ax.rotated(randf_range(-0.9, 0.9))
				ai_input[i] = {"axis": ax, "a": false}
		else:
			# segurando sozinho: espera o parceiro (solta se demorar demais)
			ai_wait[i] = float(ai_wait[i]) + delta
			ai_input[i] = {"axis": Vector2.ZERO, "a": float(ai_wait[i]) > 9.0}
			if float(ai_wait[i]) > 9.0:
				ai_wait[i] = 0.0
		return
	ai_wait[i] = 0.0
	if not ai_tick(i, delta):
		return
	var tk := _team_target(t)
	if tk < 0:
		# sem encomenda: volta para o centro do proprio lado
		var home := Vector3(-3.0 if t == 0 else 3.0, 0, 0) - av.global_position
		home.y = 0
		ai_input[i] = {"axis": dir_to_axis(home) * (0.6 if home.length() > 1.0 else 0.0), "a": false}
		return
	var pk2: Dictionary = packages[tk]
	# escolhe a alca livre mais perto (se o parceiro ja pegou uma, vai para a outra)
	var side := 0
	var d0 := av.global_position.distance_to(_handle_pos(pk2, 0))
	var d1 := av.global_position.distance_to(_handle_pos(pk2, 1))
	side = 0 if d0 <= d1 else 1
	if int(pk2["h"][side]) >= 0:
		side = 1 - side
	for j in teammates(i):
		if int(grab[j]) < 0 and not is_ai(j):
			continue
		if int(grab[j]) < 0:
			# parceiro CPU livre: divisao fixa (menor indice fica com a alca esquerda)
			side = 0 if i < j else 1
	var target := _handle_pos(pk2, side) + Vector3(-0.4 if side == 0 else 0.4, 0, 0)
	var to := target - av.global_position
	to.y = 0
	var press: bool = to.length() < 1.0 and pk2["state"] == "ground" and randf() < ai_accuracy(i) + 0.1
	var ax2 := dir_to_axis(to) * clampf(to.length(), 0.0, 1.0) if to.length() > 0.25 else Vector2.ZERO
	if randf() > ai_accuracy(i):
		ax2 = ax2.rotated(randf_range(-0.7, 0.7))
	ai_input[i] = {"axis": ax2, "a": press}


# ------------------------------------------------------------ resultado
func _compute_placements() -> Array:
	if int(team_pts[0]) == int(team_pts[1]):
		# desempate: quem chegou primeiro a esse placar (0 x 0 ou mesmo instante = empate)
		if int(team_pts[0]) == 0 or is_equal_approx(float(reach_t[0]), float(reach_t[1])):
			return team_places(-1)
		Kit.popup(arena, Loc.t("Desempate: chegou primeiro!"), cam.global_position + cam.global_transform.basis.z * -8.0, Color("#FFE94A"), 80)
		return team_places(0 if float(reach_t[0]) < float(reach_t[1]) else 1)
	return team_places(0 if int(team_pts[0]) > int(team_pts[1]) else 1)


func score_text(i: int) -> String:
	var t := clampi(int(teams[i]), 0, 1)
	return Kit.versus(int(team_pts[t]), int(team_pts[1 - t]))
