extends BoardRules
## Floresta dos Relogios: dia e noite alternam a cada 3 rodadas (flag "night"), com aviso
## na rodada anterior a cada troca.
##  * A noite as trilhas noturnas abrem (arestas "night|key": Trilha do Luar e Tunel das Raizes).
##  * A noite as lojas fecham. Como BoardSession.pass_node trata o tipo "shop" antes das regras,
##    as lojas deste mapa sao nos de passagem do tipo "stall" com a tag "shop": on_pass abre a loja
##    normal (s.shop) de dia e avisa que esta fechada a noite. O ladrilho e trocado pelo de loja.
##  * Corujas (casas com tag "owl") acordam a noite: azul vale +6 e vermelha vira +3.
## Visual: ceu/luz do BoardEnv mudam suavemente, vagalumes, lanternas acesas, olhos das corujas,
## persianas das lojas, cipos que fecham as trilhas de dia e o disco sol/lua do Grande Relogio.

const CYCLE := 3
const OWL_BLUE := 6
const OWL_RED := 3

const NIGHT_SKY_TOP := Color("#16194A")
const NIGHT_SKY_HORIZON := Color("#5A4A9A")
const NIGHT_GROUND := Color("#2A2F5A")
const NIGHT_FOG := Color("#3C3F7A")
const NIGHT_SUN := Color("#9DB4FF")

var _built := false
var _day := {}
var _fireflies: Array = []
var _lights: Array = []
var _hours: Array = []
var _closed_labels: Array = []
var _boost := 0.0


func setup(session: BoardSession) -> void:
	super.setup(session)
	flags["night"] = false


func intro_text() -> String:
	return Loc.t("Na [b]Floresta dos Relógios[/b] o dia e a noite trocam a cada 3 rodadas! À noite as [b]trilhas do luar[/b] se abrem, as [b]lojas fecham[/b] e as [b]corujas[/b] acordam: casas azuis com coruja dão +%d e as vermelhas com coruja viram presente!") % OWL_BLUE


static func is_night_round(r: int) -> bool:
	return floori(float(r - 1) / CYCLE) % 2 == 1


func on_round_start(r: int) -> void:
	var want := is_night_round(r)
	if want != bool(flags.get("night", false)):
		flags["night"] = want
		await _announce_switch()
	elif r % CYCLE == 0:
		# aviso uma rodada antes da troca
		if bool(flags.get("night", false)):
			await s.hud.say("confete", Loc.t("Atenção! No fim desta rodada o [b]sol vai nascer[/b]: as trilhas do luar se fecham e as lojas reabrem!"), 1.0)
		else:
			await s.hud.say("confete", Loc.t("Atenção! No fim desta rodada [b]cai a noite[/b]: as lojas vão fechar e as trilhas do luar vão se abrir!"), 1.0)


func _announce_switch() -> void:
	if Game.headless_sim:
		return
	Audio.sfx("bell")
	s.cam_rig.look_at_point(Vector3(1.6, 0.5, -5.0))
	await s.wait(0.5)
	refresh_visuals(false)
	await s.wait(2.0)
	if bool(flags["night"]):
		await s.hud.banner(Loc.t("A NOITE CHEGOU!"), Color("#B9C4FF"), 1.0)
		await s.hud.say("confete", Loc.t("Shhh... é noite! As [b]trilhas do luar[/b] estão abertas, as lojas fecharam e as corujas estão de olhos bem abertos!"), 1.0)
	else:
		await s.hud.banner(Loc.t("BOM DIA!"), Color("#FFE94A"), 1.0)
		await s.hud.say("confete", Loc.t("O sol nasceu! As lojas reabriram e as trilhas do luar se fecharam com cipós."), 1.0)


# ------------------------------------------------------------ casas
func _is_shop(nid: String) -> bool:
	return s.graph.type_of(nid) == "stall" and s.graph.has_tag(nid, "shop")


func on_pass(p: PlayerState, nid: String) -> bool:
	if not _is_shop(nid):
		return false
	if bool(flags.get("night", false)):
		await s.hud.say("confete", Loc.t("A loja está [b]fechada[/b] durante a noite... volte quando o sol nascer!"), 0.6)
		return false
	await s.shop(p)
	return false


func on_land(p: PlayerState, nid: String) -> bool:
	if not bool(flags.get("night", false)) or not s.graph.has_tag(nid, "owl"):
		return false
	var t := s.graph.type_of(nid)
	if t == "blue":
		Audio.sfx("space_blue")
		await s.hud.say("confete", Loc.t("Uhuu! A coruja acordada dobra o presente: [b]+%d moedas[/b]!") % OWL_BLUE, 0.6)
		s.give_coins(p, OWL_BLUE)
		s.pawns[p.index].react("happy")
		return true
	if t == "red":
		Audio.sfx("space_lucky")
		p.last_space_type = "blue"
		await s.hud.say("confete", Loc.t("A coruja da noite espantou o azar! Em vez de perder, [b]%s[/b] ganha %d moedas.") % [p.display_name(), OWL_RED], 0.6)
		s.give_coins(p, OWL_RED)
		s.pawns[p.index].react("happy")
		return true
	return false


func on_event_space(p: PlayerState) -> void:
	var night := bool(flags.get("night", false))
	var opts := [Loc.t("Presente das Corujas"), Loc.t("Esquilo Ladrão"), Loc.t("Cogumelo Saltitante"), Loc.t("Badalada do Grande Relógio")]
	var r := Rng.range_i(0, opts.size() - 1)
	await s.hud.roulette(Loc.t("Evento da Floresta!"), opts, r, [Color("#6B5A8A"), Color("#D9822B"), Color("#3A7BFF"), Color("#E5B54A")])
	match r:
		0:
			var amt := 8 if night else 5
			await s.hud.say("confete", Loc.t("As corujas deixaram um presente para [b]%s[/b]: %d moedas!") % [p.display_name(), amt], 0.8)
			s.give_coins(p, amt)
		1:
			var rich: PlayerState = null
			for o in Game.players:
				if o.index != p.index and (rich == null or o.coins > rich.coins):
					rich = o
			if rich == null or rich.coins <= 0:
				await s.hud.say("confete", Loc.t("O esquilo procurou, procurou... e ninguém tinha moedas! Ele te dá 2 por consolo."), 0.8)
				s.give_coins(p, 2)
				return
			await s.hud.say("confete", Loc.t("Um esquilo ladrão pega 4 moedas de [b]%s[/b] e entrega para [b]%s[/b]!") % [rich.display_name(), p.display_name()], 0.8)
			var got: int = await s.take_coins(rich, 4)
			if got > 0:
				s.give_coins(p, got)
		2:
			Audio.sfx("boing")
			await s.hud.say("confete", Loc.t("Boing! Um cogumelo saltitante lança [b]%s[/b] 2 casas para frente!") % p.display_name(), 0.6)
			await s.move(p, 2)
			await s.land(p)
		3:
			Audio.sfx("bell")
			await s.hud.say("confete", Loc.t("DONG! O Grande Relógio badala e todos ganham 3 moedas!"), 0.8)
			for o in Game.players:
				s.give_coins(o, 3)


func ai_node_value(p: PlayerState, nid: String) -> float:
	if s == null or not bool(flags.get("night", false)) or not s.graph.has_tag(nid, "owl"):
		return 0.0
	match s.graph.type_of(nid):
		"blue":
			return float(OWL_BLUE - 3)
		"red":
			if p.shielded:
				return float(OWL_RED)
			return float(OWL_RED) + 3.0 * (2.0 if s.final_stretch else 1.0)
	return 0.0


# ------------------------------------------------------------ visual
func _env() -> Node:
	if s == null or s.env_root == null or not s.env_root.has_method("find"):
		return null
	return s.env_root


func _build_once(be: Node) -> void:
	if _built:
		return
	_built = true
	var env: Environment = be.get("env")
	var sun: DirectionalLight3D = be.get("sun")
	if env and env.sky and env.sky.sky_material is ProceduralSkyMaterial:
		var sm: ProceduralSkyMaterial = env.sky.sky_material
		_day = {"top": sm.sky_top_color, "hor": sm.sky_horizon_color, "ground": sm.ground_bottom_color,
			"fog": env.fog_light_color, "amb": env.ambient_light_energy, "exp": env.tonemap_exposure,
			"sun_e": sun.light_energy if sun else 1.0, "sun_c": sun.light_color if sun else Color.WHITE}
	for n in be.find("dyn_lantern"):
		var l := OmniLight3D.new()
		l.light_color = Color("#FFD27A")
		l.omni_range = 4.5
		l.light_energy = 0.0
		l.shadow_enabled = false
		(n as Node3D).add_child(l)
		_lights.append(l)
	for n in be.find("dyn_hour"):
		_hours.append(n)
	# lojas: troca o ladrilho "stall" pelo de loja e prepara a placa de fechada
	var shop_tile: PackedScene = load("res://assets/props/spaces/space_shop.glb")
	for nid in s.tiles.keys():
		if not _is_shop(str(nid)):
			continue
		var old: Node3D = s.tiles[nid]
		var t: Node3D = shop_tile.instantiate()
		t.name = old.name
		old.name = old.name + "_old"
		s.spaces_root.add_child(t)
		t.global_transform = old.global_transform
		Toon.apply(t, true, 0.15)
		old.queue_free()
		s.tiles[nid] = t
		var lb := Label3D.new()
		lb.text = Loc.t("FECHADA\nà noite")
		lb.font_size = 72
		lb.outline_size = 18
		lb.modulate = Color("#DDE6FF")
		lb.outline_modulate = Color("#2A2E7A")
		lb.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		lb.pixel_size = 0.006
		lb.position = Vector3(0, 1.3, 0)
		lb.visible = false
		t.add_child(lb)
		_closed_labels.append(lb)


func refresh_visuals(instant: bool = false) -> void:
	var be := _env()
	if be == null:
		return
	_build_once(be)
	var night := bool(flags.get("night", false))
	var dur := 0.0 if (instant or Game.headless_sim) else 2.2
	_boost = 0.0 if instant else 2.5
	_sky(be, night, dur)
	# vagalumes
	if night and _fireflies.is_empty():
		for c in [Vector3(0, 0, 0)]:
			var f := Fx.ambient(be, "fireflies", c)
			if f:
				_fireflies.append(f)
	elif not night:
		for f in _fireflies:
			if is_instance_valid(f):
				f.queue_free()
		_fireflies.clear()
	for l in _lights:
		_tw(l, "light_energy", 1.4 if night else 0.0, dur)
	for n in be.find("dyn_owleye_open"):
		(n as Node3D).visible = night
	for n in be.find("dyn_owleye_shut"):
		(n as Node3D).visible = not night
	for n in be.find("dyn_shutter"):
		_pop(n, night, dur)
	for n in be.find("dyn_moonshroom"):
		_pop(n, night, dur)
	for n in be.find("dyn_vines"):
		_pop(n, not night, dur)
	for n in be.find("dyn_daynight_dial"):
		_tw(n, "rotation:z", PI if night else 0.0, dur * 1.2)
	for lb in _closed_labels:
		if is_instance_valid(lb):
			lb.visible = night
	# casas das trilhas noturnas afundam de dia
	for nid in s.tiles:
		if not s.graph.has_tag(nid, "moonpath"):
			continue
		var tile: Node3D = s.tiles[nid]
		var y := s.graph.pos(nid).y - (0.0 if night else 0.05)
		_tw(tile, "position:y", y, dur * 0.6)
		_tw(tile, "scale", Vector3.ONE * (1.0 if night else 0.82), dur * 0.6)


func _sky(be: Node, night: bool, dur: float) -> void:
	if _day.is_empty():
		return
	var env: Environment = be.get("env")
	var sun: DirectionalLight3D = be.get("sun")
	var sm: ProceduralSkyMaterial = env.sky.sky_material
	_tw(sm, "sky_top_color", NIGHT_SKY_TOP if night else _day["top"], dur)
	_tw(sm, "sky_horizon_color", NIGHT_SKY_HORIZON if night else _day["hor"], dur)
	_tw(sm, "ground_horizon_color", NIGHT_SKY_HORIZON if night else _day["hor"], dur)
	_tw(sm, "ground_bottom_color", NIGHT_GROUND if night else _day["ground"], dur)
	_tw(env, "fog_light_color", NIGHT_FOG if night else _day["fog"], dur)
	_tw(env, "ambient_light_energy", 0.75 if night else float(_day["amb"]), dur)
	_tw(env, "tonemap_exposure", 0.95 if night else float(_day["exp"]), dur)
	if sun:
		_tw(sun, "light_energy", 0.45 if night else float(_day["sun_e"]), dur)
		_tw(sun, "light_color", NIGHT_SUN if night else _day["sun_c"], dur)


func _tw(obj: Object, prop: String, value: Variant, dur: float) -> void:
	if obj == null:
		return
	if dur <= 0.0:
		obj.set_indexed(prop, value)
		return
	var tw := s.create_tween()
	tw.tween_property(obj, prop, value, dur).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)


## Faz um objeto do diorama surgir (escala 1) ou sumir (escala ~0).
func _pop(n: Node, show: bool, dur: float) -> void:
	var nd := n as Node3D
	if nd == null:
		return
	if dur <= 0.0:
		nd.scale = Vector3.ONE if show else Vector3.ONE * 0.01
		nd.visible = show
		return
	nd.visible = true
	var tw := nd.create_tween()
	if show:
		tw.tween_property(nd, "scale", Vector3.ONE, dur * 0.6).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	else:
		tw.tween_property(nd, "scale", Vector3.ONE * 0.01, dur * 0.5).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
		tw.tween_callback(func() -> void: nd.visible = false)


func _process(delta: float) -> void:
	if _hours.is_empty():
		return
	var speed := 0.12
	if _boost > 0.0:
		_boost -= delta
		speed = 5.0
	for h in _hours:
		if is_instance_valid(h):
			(h as Node3D).rotate_object_local(Vector3(0, 0, 1), -delta * speed)
