extends BoardRules
## Vulcao de Vidro: o CALOR sobe 1 ponto por rodada (medidor ao lado da largada).
##  - calor 3: a Trilha Norte da Cratera fecha (flag heat_1)
##  - calor 4: a Trilha Sul da Cratera fecha (flag heat_2)
##  - calor 5: ERUPCAO! Roleta com efeito para todos, o calor volta a 0 e as trilhas reabrem.
## Cada fechamento/erupcao e anunciado uma rodada antes. O anel ao redor do vulcao nunca fecha.
## Carrinho de mina: ao passar por uma estacao (mine_a/mine_b), por 3 moedas o carrinho cruza o
## tunel sob o vulcao ate a outra estacao.

const CART_PRICE := 3
const HEAT_MAX := 5
const CLOSE_AT := {"heat_1": 3, "heat_2": 4}
const TRAIL_NAME := {"heat_1": "Trilha Norte da Cratera", "heat_2": "Trilha Sul da Cratera"}
const TRAIL_TAG := {"heat_1": "heat_route_1", "heat_2": "heat_route_2"}

var heat := 0
var cart_at := "mine_a"
var _barrier_base := {}


func setup(session: BoardSession) -> void:
	super.setup(session)
	flags["heat_1"] = false
	flags["heat_2"] = false
	heat = 0
	cart_at = "mine_a"


func intro_text() -> String:
	return Loc.t("Cuidado com o [b]calor[/b]: ele sobe a cada rodada! Quando esquenta, as trilhas da cratera fecham — eu aviso uma rodada antes — e no máximo o vulcão [b]entra em erupção[/b]! Nas [b]estações de mina[/b], o carrinho atravessa o vulcão por %d moedas.") % CART_PRICE


# ================================================================ calor
func on_round_start(r: int) -> void:
	if r <= 1:
		refresh_visuals(true)
		return
	heat += 1
	if heat >= HEAT_MAX:
		await _erupt()
		heat = 0
		for f in CLOSE_AT:
			flags[f] = false
		await _show_heat(Loc.t("O vulcão esfriou! As duas trilhas da cratera [b]reabriram[/b]."))
	else:
		var closed: Array = []
		for f in CLOSE_AT:
			if int(CLOSE_AT[f]) == heat and not bool(flags.get(f, false)):
				flags[f] = true
				closed.append(f)
		if closed.is_empty():
			await _show_heat("")
		else:
			for f in closed:
				await _show_heat(Loc.t("Calor %d! A [b]%s[/b] ficou quente demais e [b]fechou[/b]. Use o anel ao redor do vulcão (ou uma Chave).") % [heat, Loc.t(TRAIL_NAME[f])], f)
	# aviso de uma rodada
	var nxt := heat + 1
	if nxt >= HEAT_MAX:
		await _say(Loc.t("Atenção! O calor está em %d de %d: na [b]próxima rodada[/b] o vulcão vai entrar em [b]ERUPÇÃO[/b]!") % [heat, HEAT_MAX])
	else:
		for f in CLOSE_AT:
			if int(CLOSE_AT[f]) == nxt and not bool(flags.get(f, false)):
				await _say(Loc.t("Aviso: o calor sobe para %d na próxima rodada e a [b]%s[/b] vai fechar!") % [nxt, Loc.t(TRAIL_NAME[f])])


func _say(text: String) -> void:
	if Game.headless_sim:
		return
	await s.hud.say("confete", text, 1.0)


func _show_heat(text: String, closing_flag: String = "") -> void:
	if Game.headless_sim:
		refresh_visuals(true)
		return
	var thermo := _first("dyn_heat_fill")
	if thermo:
		s.cam_rig.look_at_point(thermo.global_position)
		await s.wait(0.5)
	Audio.sfx("tick" if closing_flag == "" else "lava")
	refresh_visuals(false)
	await s.wait(0.8)
	if closing_flag != "":
		var bar := _first("dyn_barrier_" + closing_flag.trim_prefix("heat_"))
		if bar:
			s.cam_rig.look_at_point(bar.global_position)
			await s.wait(0.9)
			Fx.spawn(s.world, "lava_bubble", bar.global_position + Vector3(0, 0.6, 0), 1.6)
			s.cam_rig.shake(0.2)
			await s.wait(0.6)
	if text != "":
		await s.hud.say("confete", text, 1.0)
	else:
		await s.hud.say("confete", Loc.t("O calor do vulcão subiu para [b]%d de %d[/b].") % [heat, HEAT_MAX], 0.6)


func _erupt() -> void:
	var outcomes := [Loc.t("Chuva de Vidro: todos ganham 6 moedas!"), Loc.t("Onda de Calor: todos perdem 5 moedas para o cofre do banco!"), Loc.t("Brasas nas Trilhas: quem está na cratera perde 8, os outros ganham 3!")]
	var res := Rng.range_i(0, outcomes.size() - 1)
	if not Game.headless_sim:
		var center := Vector3(0, 2.0, -0.6)
		s.cam_rig.look_at_point(center)
		Audio.sfx("thunder")
		await s.wait(0.6)
		Audio.sfx("explosion")
		s.cam_rig.shake(0.6)
		for i in 4:
			Fx.spawn(s.world, "lava_bubble", center + Vector3(randf_range(-1, 1), 1.0 + i * 0.5, randf_range(-1, 1)), 2.5)
			Fx.spawn(s.world, "smoke", center + Vector3(0, 1.5 + i * 0.6, 0), 1.8)
			await s.wait(0.25)
		Fx.spawn(s.world, "firework", center + Vector3(0, 3.5, 0), 1.6)
		await s.hud.banner(Loc.t("ERUPÇÃO!"), Color("#FF4FA3"), 1.2)
		await s.hud.say("confete", Loc.t("O Vulcão de Vidro entrou em erupção! Vamos ver o que cai do céu..."), 1.0)
	res = await s.hud.roulette(Loc.t("Erupção!"), outcomes, res, [Color("#5FD8FF"), Color("#FF4A5A"), Color("#FFB23F")])
	match res:
		0:
			for p in Game.players:
				s.give_coins(p, 6)
		1:
			for p in Game.players:
				var lost: int = await s.take_coins(p, 5)
				s.bank_pot += maxi(lost, 0)
		2:
			for p in Game.players:
				if _on_trail(p.space_id):
					await s.take_coins(p, 8)
				else:
					s.give_coins(p, 3)
	if not Game.headless_sim:
		s.hud.refresh()
		await s.wait(0.8)


func _on_trail(nid: String) -> bool:
	return s.graph.has_tag(nid, "heat_route_1") or s.graph.has_tag(nid, "heat_route_2")


# ================================================================ carrinho de mina
func on_pass(p: PlayerState, nid: String) -> bool:
	if s.graph.type_of(nid) != "station":
		return false
	var here := "mine_a" if s.graph.has_tag(nid, "mine_a") else "mine_b"
	var other := ""
	for k in s.graph.of_type("station"):
		if k != nid:
			other = k
	if other == "" or p.coins < CART_PRICE:
		return false
	var want_ai := false
	if p.is_ai:
		var d: Dictionary = s.graph.distances_to(s.crystal_spot, s.flags_for(p))
		var gain := float(d.get(nid, 99)) - float(d.get(other, 99))
		var reserve := s.crystal_price() if p.ai_level >= 1 else 0
		want_ai = gain >= 3.0 and (p.coins - CART_PRICE >= reserve or p.ai_level == 0)
	var c: int = await s.hud.choose(p.index, Loc.t("Carrinho de mina: atravessar o vulcão por %d moedas?") % CART_PRICE, [Loc.t("Sim, segura firme!"), Loc.t("Não, sigo a pé")], 0 if want_ai else 1)
	if c != 0:
		return false
	Economy.spend(p, CART_PRICE)
	if not Game.headless_sim:
		s.hud.refresh()
		await _ride(p, here, other)
	cart_at = "mine_b" if here == "mine_a" else "mine_a"
	p.space_id = other
	return false


func _path_from(here: String) -> Array[Vector3]:
	var out: Array[Vector3] = []
	for q in s.graph.meta.get("mine_path", []):
		out.append(Vector3(float(q[0]), float(q[1]), float(q[2])))
	if here == "mine_b":
		out.reverse()
	return out


func _ride(p: PlayerState, here: String, _other: String) -> void:
	var pts := _path_from(here)
	if pts.size() < 2:
		return
	var cart := _first("dyn_minecart")
	var pw: Pawn = s.pawns[p.index]
	Audio.sfx("gear")
	# o carrinho vem buscar o jogador se estiver do outro lado
	if cart and cart_at != here:
		cart.global_position = pts[1]
	if cart:
		var tw0 := cart.create_tween()
		tw0.tween_property(cart, "global_position", pts[0] + Vector3(0, 0.02, 0), 0.4)
		await tw0.finished
	pw.model.play("jump")
	await s.wait(0.2)
	Audio.sfx("engine")
	var total := 0.0
	for i in range(1, pts.size()):
		total += pts[i - 1].distance_to(pts[i])
	var tw := pw.create_tween()
	tw.tween_method(func(t: float) -> void:
		var d := t * total
		var i := 1
		while i < pts.size() - 1 and d > pts[i - 1].distance_to(pts[i]):
			d -= pts[i - 1].distance_to(pts[i])
			i += 1
		var seg := pts[i - 1].distance_to(pts[i])
		var q := pts[i - 1].lerp(pts[i], clampf(d / maxf(seg, 0.001), 0.0, 1.0))
		var dir := pts[i] - pts[i - 1]
		if cart:
			cart.global_position = q
			if dir.length() > 0.01:
				cart.rotation.y = atan2(-dir.z, dir.x)
		pw.global_position = q + Vector3(0, 0.35, 0)
		s.cam_rig.target_pos = q, 0.0, 1.0, 2.6).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	await tw.finished
	Audio.sfx("bonk")
	if cart:
		var tw2 := cart.create_tween()
		tw2.tween_property(cart, "global_position", pts[pts.size() - 2], 0.4)
	pw.land()


# ================================================================ visuais
func _first(prefix: String) -> Node3D:
	if s == null or s.env_root == null or not s.env_root.has_method("find"):
		return null
	var arr: Array = s.env_root.find(prefix)
	return arr[0] as Node3D if not arr.is_empty() else null


func refresh_visuals(instant: bool = false) -> void:
	if s == null:
		return
	var has_env: bool = s.env_root != null and s.env_root.has_method("find")
	var frac := clampf(float(heat) / float(HEAT_MAX), 0.0, 1.0)
	if has_env:
		var fill := _first("dyn_heat_fill")
		if fill:
			var target := Vector3(1, maxf(0.06, frac), 1)
			if instant or Game.headless_sim:
				fill.scale = target
			else:
				fill.create_tween().tween_property(fill, "scale", target, 0.8).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		for i in range(1, HEAT_MAX + 1):
			for n in s.env_root.find("dyn_heat_lamp_%d" % i):
				(n as Node3D).visible = heat >= i
		for f in CLOSE_AT:
			var closed: bool = flags.get(f, false)
			for n in s.env_root.find("dyn_barrier_" + str(f).trim_prefix("heat_")):
				var b := n as Node3D
				if not _barrier_base.has(b.name):
					_barrier_base[b.name] = b.position.y
				var y: float = float(_barrier_base[b.name]) + (0.0 if closed else -1.5)
				if instant or Game.headless_sim:
					b.position.y = y
					b.visible = closed
				else:
					b.visible = true
					var tw := b.create_tween()
					tw.tween_property(b, "position:y", y, 0.9).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
					if not closed:
						tw.tween_callback(func() -> void: b.visible = false)
		# lava mais quente = mais clara e alaranjada
		if s.env_root.has_method("set_water_color"):
			var deep := Color("#FF2F8E").lerp(Color("#FF1F5A"), frac)
			var shallow := Color("#FF9CCD").lerp(Color("#FFC27A"), frac)
			s.env_root.set_water_color(deep, shallow)
			var wm: Variant = s.env_root.get("water_mat")
			if wm is ShaderMaterial:
				(wm as ShaderMaterial).set_shader_parameter("foam", Color("#FFE08A").lerp(Color("#FFF6C8"), frac))
		var cart := _first("dyn_minecart")
		if cart and instant:
			var pts := _path_from(cart_at)
			if pts.size() > 1:
				cart.global_position = pts[1]
	# casas das trilhas fechadas afundam um pouco
	for nid in s.tiles:
		var tile: Node3D = s.tiles[nid]
		var closed_tile := false
		for f in CLOSE_AT:
			if bool(flags.get(f, false)) and s.graph.has_tag(nid, TRAIL_TAG[f]):
				closed_tile = true
		tile.position.y = s.graph.pos(nid).y - (0.05 if closed_tile else 0.0)


# ================================================================ IA / estado
func ai_node_value(p: PlayerState, nid: String) -> float:
	var v := 0.0
	# parar nas trilhas da cratera perto da erupcao e arriscado
	if _on_trail(nid) and heat >= HEAT_MAX - 1:
		v -= 3.0
	# trilha prestes a fechar: menos atrativa (pode obrigar a voltar pelo anel)
	for f in CLOSE_AT:
		if s.graph.has_tag(nid, TRAIL_TAG[f]) and heat + 1 >= int(CLOSE_AT[f]):
			v -= 1.0
	# estacao com moedas sobrando: o carrinho e uma opcao a mais
	if s.graph.type_of(nid) == "station" and p.coins >= CART_PRICE:
		v += 0.5
	return v


func end_bonus() -> void:
	pass


func snapshot() -> Dictionary:
	return {"flags": flags.duplicate(), "heat": heat, "cart_at": cart_at}


func restore(d: Dictionary) -> void:
	flags = d.get("flags", {"heat_1": false, "heat_2": false}).duplicate()
	heat = int(d.get("heat", 0))
	cart_at = str(d.get("cart_at", "mine_a"))
	refresh_visuals(true)
