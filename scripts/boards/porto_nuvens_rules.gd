extends BoardRules
## Porto das Nuvens: pontes levadicas alternam a cada 2 rodadas (aviso 1 rodada antes);
## o dirigivel leva de uma doca a outra por 5 moedas.

const RIDE_PRICE := 5


func setup(session: BoardSession) -> void:
	super.setup(session)
	flags["bridge_n"] = true
	refresh_visuals(true)


func intro_text() -> String:
	return Loc.t("Aqui as [b]pontes levadiças[/b] sobem e descem a cada 2 rodadas: quando a do norte abre, a do sul fecha! E nas [b]docas[/b], o dirigível leva você para o outro lado por %d moedas.") % RIDE_PRICE


func on_round_start(r: int) -> void:
	if r > 1 and r % 2 == 0:
		# aviso uma rodada antes da troca
		await s.hud.say("confete", Loc.t("Atenção! No fim da próxima rodada as pontes levadiças vão trocar de posição!"), 1.0)
	if r > 1 and r % 2 == 1:
		flags["bridge_n"] = not bool(flags["bridge_n"])
		await _announce_switch()


func _announce_switch() -> void:
	if Game.headless_sim:
		return
	Audio.sfx("bridge")
	var target := Vector3(0, 0, -2.3 if flags["bridge_n"] else 2.3)
	s.cam_rig.look_at_point(target)
	await s.wait(0.4)
	refresh_visuals(false)
	await s.wait(1.2)
	await s.hud.say("confete", Loc.t("A ponte do [b]%s[/b] abriu passagem e a do [b]%s[/b] subiu!") % [Loc.t("norte") if flags["bridge_n"] else Loc.t("sul"), Loc.t("sul") if flags["bridge_n"] else Loc.t("norte")], 0.8)


func refresh_visuals(instant: bool = false) -> void:
	if s == null or s.env_root == null or not s.env_root.has_method("find"):
		return
	var open_n: bool = flags.get("bridge_n", true)
	for tag in ["n", "s"]:
		var open: bool = open_n if tag == "n" else not open_n
		for side in ["l", "r"]:
			for node in s.env_root.find("draw_%s_%s" % [tag, side]):
				var n := node as Node3D
				var ang := 0.0 if open else deg_to_rad(68.0) * (1.0 if side == "l" else -1.0)
				if instant or Game.headless_sim:
					n.rotation.z = ang
				else:
					var tw := n.create_tween()
					tw.tween_property(n, "rotation:z", ang, 1.1).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	# casas do atalho fechado ficam esmaecidas
	for nid in s.tiles:
		var tile: Node3D = s.tiles[nid]
		var closed := (s.graph.has_tag(nid, "bridge_n") and not open_n) or (s.graph.has_tag(nid, "bridge_s") and open_n)
		var target_y := s.graph.pos(nid).y - (0.04 if closed else 0.0)
		tile.position.y = target_y


func on_pass(p: PlayerState, nid: String) -> bool:
	if s.graph.type_of(nid) != "dock":
		return false
	var other := ""
	for k in s.graph.of_type("dock"):
		if k != nid:
			other = k
	if other == "":
		return false
	if p.coins < RIDE_PRICE:
		return false
	var want_ai := false
	if p.is_ai:
		var d_here: Dictionary = s.graph.distances_to(s.crystal_spot, s.flags_for(p))
		want_ai = float(d_here.get(other, 99)) + 2 < float(d_here.get(nid, 99)) and p.coins >= RIDE_PRICE + (s.crystal_price() if p.ai_level >= 1 else 0)
	var c: int = await s.hud.choose(p.index, Loc.t("Embarcar no dirigível por %d moedas?") % RIDE_PRICE, [Loc.t("Sim, voar!"), Loc.t("Não, seguir a pé")], 0 if want_ai else 1)
	if c != 0:
		return false
	Economy.spend(p, RIDE_PRICE)
	Audio.sfx("whoosh")
	var pw: Pawn = s.pawns[p.index]
	if not Game.headless_sim:
		var start := pw.global_position
		var target: Vector3 = s.graph.pos(other) + Vector3(0, 0.1, 0)
		pw.model.play("jump")
		var tw := pw.create_tween()
		tw.tween_method(func(t: float) -> void:
			var q := start.lerp(target, t)
			q.y += sin(t * PI) * 6.0
			pw.global_position = q
			s.cam_rig.target_pos = q, 0.0, 1.0, 1.8).set_trans(Tween.TRANS_SINE)
		await tw.finished
		pw.land()
	p.space_id = other
	return false


func ai_node_value(p: PlayerState, nid: String) -> float:
	return 0.0
