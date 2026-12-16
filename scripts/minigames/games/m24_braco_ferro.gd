extends MinigameBase
## m24 Duelo de Braco de Ferro (duelo 1x1).
## Martelar A empurra o braco para o seu lado, mas cada batida gasta estamina; com pouca estamina a forca cai.
## Segurar B "respira": recupera estamina rapido, mas voce para de empurrar.
## Quem encostar a mao do rival na almofada vence. No fim do tempo, vence quem estiver inclinando a mesa
## (empate se estiver no meio).

const TAP_FORCE := 0.55
const TAP_COST := 0.07
const REGEN := 0.07
const BREATH := 0.6
const DECAY := 3.0
const PUSH_K := 0.5
const MAX_ANGLE := 1.2
const SEAT_X := 1.35

var duel: Array = []
var stamina: Dictionary = {}
var power: Dictionary = {}
var taps: Dictionary = {}
var breathing: Dictionary = {}
var balance := 0.0          # +1 = duel[0] vence, -1 = duel[1] vence
var winner := -2
var grip: Node3D
var bars: Dictionary = {}   # idx -> {fill, mat, label}
var _clock := 0.0
var _creak_t := 0.0
var ai_next: Dictionary = {}
var ai_breath: Dictionary = {}
var ai_pace: Dictionary = {}


func _init() -> void:
	time_limit = 30.0
	camera_pos = Vector3(0, 2.35, 4.7)
	camera_look = Vector3(0, 1.05, 0)


func _setup_scene() -> void:
	var we := make_environment(Color("#FF9A6B"), Color("#FFE0B0"), Color("#C98A4B"), 0.8, 0.45)
	we.environment.tonemap_exposure = 0.95
	load_prop("res://assets/minigames/m24/m24.glb")
	var sb := StaticBody3D.new()
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = Vector3(16, 1, 16)
	cs.shape = bs
	cs.position = Vector3(0, -0.5, 0)
	sb.add_child(cs)
	arena.add_child(sb)
	for p in [Vector3(-2.5, 2.9, -1.5), Vector3(2.5, 2.9, -1.5), Vector3(0, 2.9, -3.5)]:
		var l := OmniLight3D.new()
		l.light_color = Color("#FFD27A")
		l.light_energy = 1.4
		l.omni_range = 6.0
		l.position = p
		arena.add_child(l)
	var spot := SpotLight3D.new()
	spot.light_color = Color("#FFF1DC")
	spot.light_energy = 3.0
	spot.spot_range = 8.0
	spot.spot_angle = 28.0
	spot.position = Vector3(0, 5.5, 0.5)
	spot.rotation_degrees = Vector3(-85, 0, 0)
	spot.shadow_enabled = true
	arena.add_child(spot)
	var arms := load_prop("res://assets/minigames/m24/m24_arms.glb")
	grip = arms.find_child("dyn_grip", true, false)
	duel = []
	for i in participants:
		duel.append(int(i))
	stamina.clear()
	power.clear()
	taps.clear()
	breathing.clear()
	bars.clear()
	ai_next.clear()
	ai_breath.clear()
	ai_pace.clear()
	for k in duel.size():
		var idx: int = duel[k]
		var side := -1.0 if k == 0 else 1.0
		var av := spawn_avatar(idx, Vector3(side * SEAT_X, 0.36, 0.0), Vector3(-side, 0, 0))
		av.frozen = true
		av.set_marker_visible(false)
		stamina[idx] = 1.0
		power[idx] = 0.0
		taps[idx] = 0
		breathing[idx] = false
		var sleeve: MeshInstance3D = arms.find_child("sleeve_a" if k == 0 else "sleeve_b", true, false) as MeshInstance3D
		if sleeve:
			sleeve.material_override = Toon.flat(Game.players[idx].color(), 0.55)
			sleeve.material_override.next_pass = Toon.outline_material()
		bars[idx] = _make_bar(Vector3(side * SEAT_X, 2.4, 0.2), Game.players[idx].color())
	balance = 0.0
	winner = -2
	_clock = 0.0
	if grip:
		grip.rotation = Vector3.ZERO


func _make_bar(pos: Vector3, col: Color) -> Dictionary:
	var root := Node3D.new()
	arena.add_child(root)
	root.position = pos
	var bg := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = Vector3(0.95, 0.15, 0.04)
	bg.mesh = bm
	bg.material_override = Toon.flat(Color("#2A2440"))
	root.add_child(bg)
	var fill := MeshInstance3D.new()
	var fm := BoxMesh.new()
	fm.size = Vector3(0.88, 0.1, 0.05)
	fill.mesh = fm
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = Color("#2DBE6C")
	fill.material_override = mat
	fill.position.z = 0.01
	root.add_child(fill)
	var l := Label3D.new()
	l.font = load("res://assets/ui/fonts/baloo-2-latin-800-normal.woff2")
	l.font_size = 44
	l.outline_size = 12
	l.outline_modulate = Color("#5A3A22")
	l.modulate = col.lightened(0.35)
	l.pixel_size = 0.004
	l.position = Vector3(0, 0.17, 0.03)
	l.text = Loc.t("ESTAMINA")
	root.add_child(l)
	return {"root": root, "fill": fill, "mat": mat, "label": l}


func _play_process(delta: float) -> void:
	_clock += delta
	if winner != -2:
		return
	for k in duel.size():
		var idx: int = duel[k]
		var av: MinigameAvatar = avatars[idx]
		var br := pressed(idx, "b")
		if br != bool(breathing[idx]):
			breathing[idx] = br
			av.model.play("idle_bored" if br else "idle", 0.2)
		if br:
			stamina[idx] = minf(1.0, float(stamina[idx]) + BREATH * delta)
			if fmod(_clock + k * 0.3, 0.9) < delta:
				Fx.spawn(arena, "dust_step", av.global_position + Vector3(-signf(av.global_position.x) * 0.35, 1.05, 0.25), 0.22)
		else:
			stamina[idx] = minf(1.0, float(stamina[idx]) + REGEN * delta)
			if just(idx, "a"):
				var s: float = stamina[idx]
				power[idx] = float(power[idx]) + TAP_FORCE * (0.22 + 0.78 * s)
				stamina[idx] = maxf(0.0, s - TAP_COST)
				taps[idx] = int(taps[idx]) + 1
				Fx.squash(av.model, 0.12, 0.12)
				if int(taps[idx]) % 3 == 0:
					Audio.sfx("rope", randf_range(0.9, 1.15), -10.0)
				if s < 0.15 and int(taps[idx]) % 4 == 0:
					Audio.sfx("boing", 0.7, -10.0)
		power[idx] = float(power[idx]) * exp(-DECAY * delta)
		_update_bar(idx)
	if duel.size() >= 2:
		var diff := float(power[duel[0]]) - float(power[duel[1]])
		balance = clampf(balance + diff * PUSH_K * delta, -1.0, 1.0)
		_creak_t -= delta
		if absf(diff) > 0.6 and _creak_t <= 0.0:
			_creak_t = 0.5
			Audio.sfx("gear", 0.6 + absf(balance) * 0.4, -12.0)
	if grip:
		var want := -balance * MAX_ANGLE + sin(_clock * 30.0) * 0.012 * minf(1.0, float(power.get(duel[0], 0.0)) + float(power.get(duel[-1], 0.0)))
		grip.rotation.x = lerpf(grip.rotation.x, want, 1.0 - exp(-14.0 * delta))
	for k in duel.size():
		scores[duel[k]] = snappedf(balance * (1.0 if k == 0 else -1.0) * 100.0, 1.0)
	if absf(balance) >= 1.0 and duel.size() >= 2:
		var w: int = duel[0] if balance > 0.0 else duel[1]
		_declare(w)


func _update_bar(idx: int) -> void:
	var b: Dictionary = bars[idx]
	var s: float = stamina[idx]
	var fill: MeshInstance3D = b["fill"]
	fill.scale.x = maxf(0.02, s)
	fill.position.x = -0.44 * (1.0 - s)
	(b["mat"] as StandardMaterial3D).albedo_color = Color("#FF4A5A").lerp(Color("#2DBE6C"), clampf(s * 1.4, 0.0, 1.0))
	var l: Label3D = b["label"]
	l.text = "RESPIRANDO..." if bool(breathing[idx]) else (Loc.t("CANSADO!") if s < 0.15 else Loc.t("ESTAMINA"))


func _declare(w: int) -> void:
	if practice:
		balance = 0.0
		for idx in duel:
			stamina[idx] = 1.0
			power[idx] = 0.0
		Audio.sfx("stomp", 1.0)
		hud.big_text(Loc.t("De novo!"), Color("#FFE94A"), 0.6)
		return
	winner = w
	Audio.sfx("stomp", 0.8)
	Audio.sfx("crash", 1.0, -4.0)
	Audio.sfx("cheer")
	Fx.spawn(arena, "landing_puff", Vector3(0, 0.85, 0.58 * signf(-grip.rotation.x if grip else 0.0)), 1.2)
	Fx.spawn(arena, "confetti", avatars[w].global_position + Vector3(0, 1.2, 0), 0.6)
	impact(Vector3(0, 0.9, 0), 1.0)
	end_game()


func _shake(amount: float) -> void:
	if Game.reduce_motion():
		return
	var tw := create_tween()
	for s in 4:
		tw.tween_property(cam, "global_position", camera_pos + Vector3(randf_range(-1, 1), randf_range(-1, 1), 0) * amount, 0.04)
	tw.tween_property(cam, "global_position", camera_pos, 0.05)


# ------------------------------------------------------------------ IA
func _ai_think(i: int, delta: float) -> void:
	var lvl := clampi(ai_level(i), 0, 2)
	var rate: float = [5.5, 7.0, 8.5][lvl] * float(ai_pace.get(i, 1.0))
	var low: float = [0.06, 0.18, 0.28][lvl]
	var high: float = [0.45, 0.6, 0.8][lvl]
	if not ai_next.has(i):
		ai_next[i] = 0.0
		ai_breath[i] = false
		ai_pace[i] = Rng.range_f(0.88, 1.12)
	var s: float = stamina.get(i, 1.0)
	var br: bool = ai_breath[i]
	if br and s >= high:
		br = false
	elif not br and s <= low:
		br = Rng.chance(ai_accuracy(i)) or s <= 0.01
	ai_breath[i] = br
	if br:
		ai_input[i] = {"b": true, "a": false}
		return
	ai_next[i] = float(ai_next[i]) - delta
	var tap := false
	if float(ai_next[i]) <= 0.0 and not bool(ai_input[i].get("a", false)):
		tap = true
		ai_next[i] = (1.0 / rate) * Rng.range_f(0.8, 1.25)
	ai_input[i] = {"a": tap, "b": false}


# ------------------------------------------------------------------ resultado
func _compute_placements() -> Array:
	var out := [0, 0, 0, 0]
	if duel.size() < 2:
		for idx in duel:
			out[idx] = 1
		return out
	var a: int = duel[0]
	var b: int = duel[1]
	if winner == a or (winner == -2 and balance > 0.05):
		out[a] = 1
		out[b] = 2
	elif winner == b or (winner == -2 and balance < -0.05):
		out[a] = 2
		out[b] = 1
	else:
		out[a] = 1
		out[b] = 1
	return out


func score_text(i: int) -> String:
	var k := duel.find(i)
	var lean := balance * (1.0 if k == 0 else -1.0)
	var tag := Loc.t("Vantagem!") if lean > 0.05 else (Loc.t("Aperto!") if lean < -0.05 else Loc.t("Empatado"))
	return "%s · %d%%" % [tag, int(round(float(stamina.get(i, 1.0)) * 100.0))]
