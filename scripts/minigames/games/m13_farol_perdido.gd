extends MinigameBase
## m13 Farol Perdido (2x2): cada dupla tem um barco num lago enevoado cheio de rochas escondidas.
## O GUIA (membro de menor indice da dupla) ve o mapa no seu painel: rochas e o farol-alvo da equipe.
## Ele sinaliza com os direcionais e uma seta 3D aparece sobre o barco. O NAVEGADOR conduz o barco
## com o analogico. Chegar ao farol-alvo vale 1 ponto e sorteia um novo alvo. Bater numa rocha
## atordoa o barco. Mais farois em 60 s vence; empate -> team_places(-1).

const Kit := preload("res://scripts/minigames/games/duo_kit.gd")

const LH := [Vector3(-11.5, 0, -8), Vector3(0, 0, -10.5), Vector3(11.5, 0, -8), Vector3(-13.5, 0, 0),
	Vector3(13.5, 0, 0), Vector3(-10.2, 0, 6.8), Vector3(10.2, 0, 6.8)]
const X_MIN := -12.6
const X_MAX := 12.6
const Z_MIN := -10.0
const Z_MAX := 9.6
const BOAT_R := 0.75
const ISLET_R := 2.2
const REACH_R := 3.15
const SPEED := 4.8
const REVEAL_R := 3.4
const GRID_X0 := -13
const GRID_Z0 := -11

var boats: Array = []        # por equipe: {node, pos, vel, yaw, stun, guide, nav, target, pts, arrow, sig, sig_t, wake_t}
var rocks: Array = []        # {node, pos, r, vis, seen_t}
var lamps: Array = []        # MeshInstance3D por farol
var lamp_lights: Array = []  # OmniLight3D por farol
var lamp_glow_t: Array = []
var fogs: Array = []
var astar: AStarGrid2D
var map_ctl: Control
var _t := 0.0


func _init() -> void:
	time_limit = 60.0
	camera_pos = Vector3(0, 24.5, 15.0)
	camera_look = Vector3(0, 0, 0.2)


# ------------------------------------------------------------ cenario
func _setup_scene() -> void:
	_t = 0.0
	var we := make_environment(Color("#3B4C8C"), Color("#F2B38A"), Color("#2A3A5A"), 0.95, 0.7)
	we.environment.fog_enabled = true
	we.environment.fog_light_color = Color("#C9D6EA")
	we.environment.fog_density = 0.006
	we.environment.fog_aerial_perspective = 0.3
	var level := load_prop("res://assets/minigames/m13/m13.glb")
	Kit.apply_water(level, Color("#1F4A6E"), Color("#4C8DB0"), 0.94)
	lamps.clear()
	lamp_lights.clear()
	lamp_glow_t.clear()
	for k in LH.size():
		var lamp := level.find_child("dyn_lamp_%d" % k, true, false) as Node3D
		var mi: MeshInstance3D = null
		if lamp:
			var found := lamp.find_children("*", "MeshInstance3D", true, false)
			if lamp is MeshInstance3D:
				mi = lamp as MeshInstance3D
			elif not found.is_empty():
				mi = found[0] as MeshInstance3D
		if mi:
			mi.material_override = Kit.emissive(Color("#FFE9A0"), 0.6)
		lamps.append(mi)
		var ol := OmniLight3D.new()
		ol.position = LH[k] + Vector3(0, 3.9, 0)
		ol.omni_range = 7.0
		ol.light_energy = 0.0
		arena.add_child(ol)
		lamp_lights.append(ol)
		lamp_glow_t.append(0.0)
	# neblina: nuvens macias que derivam sobre o lago
	fogs.clear()
	for k in 20:
		var f := Kit.soft_sprite(Color("#E4ECF7"), Rng.range_f(6.5, 10.0), 0.42)
		arena.add_child(f)
		f.position = Vector3(-15 + (k % 7) * 5.0 + Rng.range_f(-1, 1), 1.6 + (k % 3) * 0.4, -9 + int(k / 7.0) * 7.5 + Rng.range_f(-1.5, 1.5))
		fogs.append({"n": f, "v": Rng.range_f(0.25, 0.6) * (1 if k % 2 == 0 else -1)})
	_make_rocks()
	_make_boats()
	_build_grid()
	_make_map()


func _make_rocks() -> void:
	rocks.clear()
	var src := load("res://assets/minigames/m13/m13_rocks.glb") as PackedScene
	var kinds := ["rock_a", "rock_b", "rock_c"]
	var placed: Array = []
	var tries := 0
	while placed.size() < 15 and tries < 600:
		tries += 1
		var p := Vector3(Rng.range_f(-11.0, 11.0), 0, Rng.range_f(-8.5, 6.2))
		var ok := true
		for l in LH:
			if p.distance_to(l) < 4.4:
				ok = false
		for q in placed:
			if p.distance_to(q) < 3.8:
				ok = false
		if p.distance_to(Vector3(0, 0, 8.5)) < 4.0:
			ok = false
		if ok:
			placed.append(p)
	for k in placed.size():
		var inst := src.instantiate() as Node3D
		var keep := inst.find_child(kinds[k % 3], true, false) as Node3D
		var holder := Node3D.new()
		arena.add_child(holder)
		if keep:
			keep.get_parent().remove_child(keep)
			keep.owner = null
			for c in keep.find_children("*", "", true, false):
				c.owner = null
			keep.position = Vector3.ZERO
			holder.add_child(keep)
		inst.free()
		Toon.apply(holder, true, 0.25)
		holder.position = placed[k]
		holder.rotation.y = Rng.range_f(0, TAU)
		var sc := [1.0, 0.85, 1.15][k % 3] as float
		holder.scale = Vector3.ONE * 0.01
		holder.visible = false
		rocks.append({"node": holder, "pos": placed[k], "r": 0.82 * sc, "vis": false, "seen_t": 0.0, "full": 1.0})


func _make_boats() -> void:
	boats.clear()
	for t in 2:
		var members: Array = []
		for i in participants:
			if int(teams[int(i)]) == t:
				members.append(int(i))
		members.sort()
		var guide: int = members[0] if members.size() > 0 else -1
		var nav: int = members[1] if members.size() > 1 else guide
		var start := Vector3(-2.6 if t == 0 else 2.6, 0, 8.6)
		var node := load_prop("res://assets/minigames/m13/m13_boat_%d.glb" % t)
		node.position = start
		var arrow := load_prop("res://assets/minigames/m13/m13_arrow_%d.glb" % t)
		arrow.visible = false
		var halo := Kit.ring(0.9, 1.15, team_color(t), 1.0)
		node.add_child(halo)
		halo.position.y = 0.05
		var b := {"node": node, "pos": start, "vel": Vector3.ZERO, "yaw": 0.0, "stun": 0.0, "guide": guide, "nav": nav,
			"target": -1, "pts": 0, "arrow": arrow, "sig": Vector3.ZERO, "sig_t": 0.0, "wake_t": 0.0, "team": t, "hold": Vector3.ZERO}
		boats.append(b)
		if guide >= 0:
			var g := spawn_avatar(guide, start + Vector3(0, 0.35, -0.6))
			g.auto_anim = false
			g.set_marker_visible(false)
		if nav >= 0 and nav != guide:
			var n := spawn_avatar(nav, start + Vector3(0, 0.35, 0.65))
			n.auto_anim = false
			n.set_marker_visible(false)
	for t in 2:
		_pick_target(t)


func _pick_target(t: int) -> void:
	var b: Dictionary = boats[t]
	var other: int = int(boats[1 - t]["target"]) if boats.size() > 1 else -1
	var cand: Array = []
	for k in LH.size():
		if k == int(b["target"]) or k == other:
			continue
		var d: float = (LH[k] as Vector3).distance_to(b["pos"])
		if d > 9.0:
			cand.append(k)
	if cand.is_empty():
		for k in LH.size():
			if k != int(b["target"]) and k != other:
				cand.append(k)
	b["target"] = int(Rng.pick(cand))


# ------------------------------------------------------------ grade A* (usada so pela IA guia, que ve o mapa)
func _build_grid() -> void:
	astar = AStarGrid2D.new()
	astar.region = Rect2i(0, 0, 27, 22)
	astar.cell_size = Vector2(1, 1)
	astar.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	astar.update()
	for cx in 27:
		for cz in 22:
			var w := Vector3(GRID_X0 + cx, 0, GRID_Z0 + cz)
			var solid := w.x < X_MIN or w.x > X_MAX or w.z < Z_MIN or w.z > Z_MAX
			for r in rocks:
				if w.distance_to(r["pos"]) < float(r["r"]) + 0.95:
					solid = true
			for l in LH:
				if w.distance_to(l) < ISLET_R + 0.7:
					solid = true
			astar.set_point_solid(Vector2i(cx, cz), solid)


func _cell(p: Vector3) -> Vector2i:
	return Vector2i(clampi(roundi(p.x - GRID_X0), 0, 26), clampi(roundi(p.z - GRID_Z0), 0, 21))


func _free_cell_near(p: Vector3) -> Vector2i:
	var c := _cell(p)
	if not astar.is_point_solid(c):
		return c
	var best := c
	var best_d := 1e9
	for dx in range(-3, 4):
		for dz in range(-3, 4):
			var q := c + Vector2i(dx, dz)
			if astar.is_in_boundsv(q) and not astar.is_point_solid(q):
				var d := Vector2(GRID_X0 + q.x - p.x, GRID_Z0 + q.y - p.z).length()
				if d < best_d:
					best_d = d
					best = q
	return best


## Direcao ideal (mundo) do barco ate o farol-alvo, desviando das rochas.
func _route_dir(t: int) -> Vector3:
	var b: Dictionary = boats[t]
	var pos: Vector3 = b["pos"]
	var lh: Vector3 = LH[int(b["target"])]
	var goal_p := lh + (Vector3(0, 0, 0) - lh).normalized() * 2.9
	var path := astar.get_id_path(_free_cell_near(pos), _free_cell_near(goal_p))
	if path.size() < 2:
		return (lh - pos).normalized()
	var idx := mini(2, path.size() - 1)
	var wp := Vector3(GRID_X0 + path[idx].x, 0, GRID_Z0 + path[idx].y)
	if path.size() <= 3:
		wp = lh
	var d := wp - pos
	d.y = 0
	return d.normalized() if d.length() > 0.01 else Vector3.ZERO


# ------------------------------------------------------------ mapa do guia (HUD 2D sobre o canto do guia)
func _make_map() -> void:
	var layer := CanvasLayer.new()
	layer.layer = 19
	arena.add_child(layer)
	map_ctl = Control.new()
	map_ctl.set_anchors_preset(Control.PRESET_FULL_RECT)
	map_ctl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(map_ctl)
	map_ctl.draw.connect(_draw_maps)


func _map_rect(slot: int) -> Rect2:
	var xs := [24.0, 1500.0, 24.0, 1500.0]
	var ys := [128.0, 128.0, 724.0, 724.0]
	return Rect2(xs[slot] + (0.0 if slot % 2 == 0 else 66.0), ys[slot] + (0.0 if slot < 2 else 22.0), 330, 200)


func _draw_maps() -> void:
	if phase != Phase.PLAY and phase != Phase.PRACTICE and phase != Phase.COUNTDOWN:
		return
	var font: Font = load(Kit.FONT)
	for t in boats.size():
		var b: Dictionary = boats[t]
		var g := int(b["guide"])
		if g < 0:
			continue
		var slot := participants.find(g)
		if slot < 0:
			continue
		var r := _map_rect(slot)
		var col := team_color(t)
		map_ctl.draw_rect(r.grow(6), col.darkened(0.25))
		map_ctl.draw_rect(r, Color("#F4E7C8"))
		map_ctl.draw_string(font, r.position + Vector2(10, 28), Loc.t("MAPA DO GUIA"), HORIZONTAL_ALIGNMENT_LEFT, -1, 22, Color("#5A3A22"))
		var inner := Rect2(r.position + Vector2(10, 36), r.size - Vector2(20, 46))
		map_ctl.draw_rect(inner, Color("#7FB4D8"))
		var to_map := func(p: Vector3) -> Vector2:
			return inner.position + Vector2((p.x + 14.5) / 29.0 * inner.size.x, (p.z + 11.5) / 22.0 * inner.size.y)
		for rk in rocks:
			map_ctl.draw_circle(to_map.call(rk["pos"]), 4.5 + float(rk["r"]) * 2.0, Color("#5B5670"))
		var pulse := 0.5 + 0.5 * sin(_t * 8.0)
		for k in LH.size():
			var mp: Vector2 = to_map.call(LH[k])
			if k == int(b["target"]):
				map_ctl.draw_circle(mp, 13.0 + pulse * 5.0, Color(col, 0.35))
				map_ctl.draw_circle(mp, 9.0, Color("#FFE94A"))
				map_ctl.draw_arc(mp, 9.0, 0, TAU, 20, col.darkened(0.3), 3.0)
			else:
				map_ctl.draw_circle(mp, 5.0, Color("#FFF6E5"))
		for t2 in boats.size():
			var bb: Dictionary = boats[t2]
			var bp: Vector2 = to_map.call(bb["pos"])
			var yaw := float(bb["yaw"])
			var fwd := Vector2(-sin(yaw), -cos(yaw))
			var side := Vector2(fwd.y, -fwd.x)
			var c := team_color(t2) if t2 == t else Color(team_color(t2), 0.45)
			map_ctl.draw_colored_polygon(PackedVector2Array([bp + fwd * 11, bp - fwd * 7 + side * 7, bp - fwd * 7 - side * 7]), c)
		# sinal atual do guia
		var sig: Vector3 = b["sig"]
		if sig.length() > 0.1:
			var bp2: Vector2 = to_map.call(b["pos"])
			map_ctl.draw_line(bp2, bp2 + Vector2(sig.x, sig.z) * 26, Color("#FFFFFF"), 3.0)


# ------------------------------------------------------------ jogo
func _on_play_start() -> void:
	for t in boats.size():
		Kit.popup(arena, Loc.t("Guia"), (boats[t]["node"] as Node3D).position + Vector3(0, 2.4, -0.6), team_color(t), 56)


func _play_process(delta: float) -> void:
	_t += delta
	for f in fogs:
		var n: Node3D = f["n"]
		n.position.x += float(f["v"]) * delta
		if n.position.x > 17.0:
			n.position.x = -17.0
		elif n.position.x < -17.0:
			n.position.x = 17.0
	for t in boats.size():
		_update_signal(t, delta)
		_update_boat(t, delta)
	_boat_vs_boat()
	_update_rocks(delta)
	for k in LH.size():
		lamp_glow_t[k] = maxf(0.0, float(lamp_glow_t[k]) - delta)
		var ol: OmniLight3D = lamp_lights[k]
		ol.light_energy = lerpf(ol.light_energy, 3.0 if float(lamp_glow_t[k]) > 0.0 else 0.0, 1.0 - exp(-6.0 * delta))
	if map_ctl:
		map_ctl.queue_redraw()


func _update_signal(t: int, delta: float) -> void:
	var b: Dictionary = boats[t]
	var g := int(b["guide"])
	var arrow: Node3D = b["arrow"]
	var ax := axis(g) if g >= 0 else Vector2.ZERO
	var want := Vector3.ZERO
	if ax.length() > 0.5:
		var a := snappedf(atan2(ax.y, ax.x), PI / 4)
		ax = Vector2(cos(a), sin(a))
		want = move_dir_from_axis(ax)
	if want.length() > 0.1:
		if (b["sig"] as Vector3).distance_to(want) > 0.2:
			Audio.sfx("tick", 1.4, -10.0)
			Fx.squash(arrow, 0.25, 0.25)
			if avatars.has(g):
				(avatars[g] as MinigameAvatar).model.play_once("wave", "idle")
		b["sig"] = want
		b["sig_t"] = 0.9
	else:
		b["sig_t"] = maxf(0.0, float(b["sig_t"]) - delta)
		if float(b["sig_t"]) <= 0.0:
			b["sig"] = Vector3.ZERO
	var sig: Vector3 = b["sig"]
	arrow.visible = sig.length() > 0.1
	if arrow.visible:
		var bp: Vector3 = b["pos"]
		arrow.position = bp + Vector3(0, 2.7 + sin(_t * 5.0) * 0.12, 0) + sig * 0.6
		arrow.rotation = Vector3(0, atan2(-sig.x, -sig.z), 0)


## Eixo do controle -> direcao no mundo (mesma regra de move_dir).
func move_dir_from_axis(ax: Vector2) -> Vector3:
	var bs := cam.global_transform.basis
	var right := bs.x
	right.y = 0
	var fwd := -bs.z
	fwd.y = 0
	return (right.normalized() * ax.x + fwd.normalized() * -ax.y).normalized()


func _update_boat(t: int, delta: float) -> void:
	var b: Dictionary = boats[t]
	var nav := int(b["nav"])
	var pos: Vector3 = b["pos"]
	var vel: Vector3 = b["vel"]
	b["stun"] = maxf(0.0, float(b["stun"]) - delta)
	var dir := move_dir(nav) if nav >= 0 else Vector3.ZERO
	var spd := SPEED * (0.35 if float(b["stun"]) > 0.0 else 1.0)
	vel = vel.move_toward(dir * spd, (5.5 if dir.length() > 0.1 else 2.5) * delta)
	pos += vel * delta
	# rochas
	for r in rocks:
		var rp: Vector3 = r["pos"]
		var d := pos - rp
		d.y = 0
		var minr := float(r["r"]) + BOAT_R
		if d.length() < minr:
			var nrm := d.normalized() if d.length() > 0.01 else Vector3.BACK
			pos = rp + nrm * minr
			var vn := vel.dot(nrm)
			if vn >= 0.0:
				continue
			if float(b["stun"]) > 0.0 or -vn < 2.0:
				vel -= nrm * vn   # desliza pela rocha
				continue
			if true:
				b["stun"] = 0.9
				Audio.sfx("crash", Rng.range_f(0.9, 1.1), -3.0)
				Fx.spawn(arena, "splash", (pos + rp) * 0.5 + Vector3(0, 0.3, 0))
				Kit.shake(cam, 0.2)
				r["seen_t"] = 3.0
				for i in [int(b["guide"]), nav]:
					if avatars.has(i):
						(avatars[i] as MinigameAvatar).model.play_once("hit", "idle")
			vel = vel.bounce(nrm) * 0.4
	# ilhotas dos farois (+ chegada ao alvo)
	for k in LH.size():
		var lp: Vector3 = LH[k]
		var d2 := pos - lp
		d2.y = 0
		if k == int(b["target"]) and d2.length() < REACH_R:
			_reach(t, k)
		if d2.length() < ISLET_R + BOAT_R * 0.6:
			pos = lp + d2.normalized() * (ISLET_R + BOAT_R * 0.6)
			vel *= 0.5
	pos.x = clampf(pos.x, X_MIN, X_MAX)
	pos.z = clampf(pos.z, Z_MIN, Z_MAX)
	b["pos"] = pos
	b["vel"] = vel
	if vel.length() > 0.4:
		b["yaw"] = lerp_angle(float(b["yaw"]), atan2(-vel.x, -vel.z), 1.0 - exp(-5.0 * delta))
	var yaw := float(b["yaw"])
	var node: Node3D = b["node"]
	var bob := sin(_t * 2.2 + t * 1.7) * 0.05
	var roll := sin(_t * 1.7 + t) * 0.05 + (0.25 if float(b["stun"]) > 0.6 else 0.0) * sin(_t * 30.0)
	node.position = pos + Vector3(0, bob, 0)
	node.rotation = Vector3(0, yaw, roll)
	var fwd := Vector3(-sin(yaw), 0, -cos(yaw))
	var g := int(b["guide"])
	if avatars.has(g):
		var ga: MinigameAvatar = avatars[g]
		ga.global_position = pos + fwd * 0.6 + Vector3(0, 0.36 + bob, 0)
		ga.model.rotation.y = yaw
		ga.velocity = Vector3.ZERO
	if nav != g and avatars.has(nav):
		var na: MinigameAvatar = avatars[nav]
		na.global_position = pos - fwd * 0.65 + Vector3(0, 0.36 + bob, 0)
		na.model.rotation.y = yaw
		if na.model.current != "hit" and na.model.current != "celebrate":
			na.model.play("walk" if vel.length() > 1.0 else "idle", 0.2, 0.6)
	# rastro de espuma
	b["wake_t"] = float(b["wake_t"]) - delta
	if vel.length() > 1.5 and float(b["wake_t"]) <= 0.0:
		b["wake_t"] = 0.22
		Fx.spawn(arena, "dust_step", pos - fwd * 1.4 + Vector3(0, 0.05, 0), 1.2)
		if Rng.chance(0.15):
			Audio.sfx("row", Rng.range_f(0.9, 1.1), -14.0)


func _reach(t: int, k: int) -> void:
	var b: Dictionary = boats[t]
	b["pts"] = int(b["pts"]) + 1
	b["reach_t"] = _t
	for i in participants:
		if int(teams[int(i)]) == t:
			scores[int(i)] = float(b["pts"])
			if avatars.has(int(i)):
				(avatars[int(i)] as MinigameAvatar).model.play_once("celebrate", "idle")
	var lamp: MeshInstance3D = lamps[k]
	if lamp:
		lamp.material_override = Kit.emissive(team_color(t).lightened(0.3), 3.0)
	(lamp_lights[k] as OmniLight3D).light_color = team_color(t).lightened(0.4)
	lamp_glow_t[k] = 2.5
	Audio.sfx("fanfare_short" if int(b["pts"]) % 3 == 0 else "ding")
	Fx.spawn(arena, "firework", LH[k] + Vector3(0, 4.5, 0))
	Fx.spawn(arena, "sparkle", (b["pos"] as Vector3) + Vector3(0, 1.4, 0))
	Kit.popup(arena, "+1", LH[k] + Vector3(0, 5.0, 0), team_color(t).lightened(0.2), 96)
	_pick_target(t)


func _boat_vs_boat() -> void:
	if boats.size() < 2:
		return
	var a: Dictionary = boats[0]
	var c: Dictionary = boats[1]
	var d: Vector3 = (a["pos"] as Vector3) - (c["pos"] as Vector3)
	d.y = 0
	var minr := BOAT_R * 2.0
	if d.length() < minr and d.length() > 0.001:
		var push := d.normalized() * (minr - d.length()) * 0.5
		a["pos"] = (a["pos"] as Vector3) + push
		c["pos"] = (c["pos"] as Vector3) - push
		var rel := ((a["vel"] as Vector3) - (c["vel"] as Vector3)).length()
		if rel > 2.0:
			Audio.sfx("bonk", 0.8, -4.0)
			Fx.spawn(arena, "splash", ((a["pos"] as Vector3) + (c["pos"] as Vector3)) * 0.5)
		a["vel"] = (a["vel"] as Vector3) + d.normalized() * 1.2
		c["vel"] = (c["vel"] as Vector3) - d.normalized() * 1.2


func _update_rocks(delta: float) -> void:
	for r in rocks:
		var rp: Vector3 = r["pos"]
		var near := false
		for b in boats:
			var bp: Vector3 = b["pos"]
			if bp.distance_to(rp) < REVEAL_R + float(r["r"]):
				near = true
			# farol de proa ilumina um cone a frente
			var yaw := float(b["yaw"])
			var fwd := Vector3(-sin(yaw), 0, -cos(yaw))
			var to := rp - bp
			to.y = 0
			if to.length() < 6.5 and to.normalized().dot(fwd) > 0.85:
				near = true
		if near:
			r["seen_t"] = 1.4
		else:
			r["seen_t"] = maxf(0.0, float(r["seen_t"]) - delta)
		var want_vis := float(r["seen_t"]) > 0.0
		var n: Node3D = r["node"]
		var target_s := 1.0 if want_vis else 0.01
		var s := lerpf(n.scale.x, target_s, 1.0 - exp(-8.0 * delta))
		n.scale = Vector3.ONE * s
		n.visible = s > 0.03
		if want_vis and not bool(r["vis"]):
			Audio.sfx("bubble", Rng.range_f(0.8, 1.0), -14.0)
		r["vis"] = want_vis


# ------------------------------------------------------------ IA
func _team_of_role(i: int) -> int:
	for t in boats.size():
		if int(boats[t]["guide"]) == i or int(boats[t]["nav"]) == i:
			return t
	return -1


func _ai_think(i: int, delta: float) -> void:
	var t := _team_of_role(i)
	if t < 0:
		return
	var b: Dictionary = boats[t]
	var is_guide := int(b["guide"]) == i
	if is_guide:
		# o guia ve o mapa: calcula a rota e sinaliza uma das 8 direcoes
		if not ai_tick(i, delta):
			return
		var route := _route_dir(t)
		if route.length() < 0.1:
			ai_input[i] = {"axis": Vector2.ZERO}
			return
		var ax := dir_to_axis(route)
		var a := snappedf(atan2(ax.y, ax.x), PI / 4)
		if randf() > ai_accuracy(i):
			a += PI / 4 * (1 if randf() < 0.5 else -1)   # erra para uma direcao vizinha
		ai_input[i] = {"axis": Vector2(cos(a), sin(a))}
	else:
		# o navegador NAO ve o alvo: segue a seta do guia e desvia das rochas que estao visiveis
		if not ai_tick(i, delta * 1.6):
			return
		var sig: Vector3 = b["sig"]
		var pos: Vector3 = b["pos"]
		var go := sig
		if go.length() < 0.1:
			go = (b["hold"] as Vector3) * 0.4
		else:
			b["hold"] = sig
		if go.length() > 0.1:
			for r in rocks:
				if not bool(r["vis"]):
					continue
				var to: Vector3 = (r["pos"] as Vector3) - pos
				to.y = 0
				var dist := to.length()
				if dist < 3.0 and to.normalized().dot(go.normalized()) > 0.5:
					var side := Vector3(-go.z, 0, go.x)
					var sd := side.dot(to.normalized())
					if absf(sd) < 0.2:
						side *= float(b.get("pref", 1.0))
					elif sd > 0:
						side = -side
					b["pref"] = 1.0 if side.dot(Vector3(-go.z, 0, go.x)) > 0 else -1.0
					go = (go.normalized() + side * (3.2 - dist) * 0.7 * ai_accuracy(i)).normalized() * go.length()
		# encalhado? tenta contornar de lado por um instante
		if go.length() > 0.5 and (b["vel"] as Vector3).length() < 0.8:
			b["stuck"] = float(b.get("stuck", 0.0)) + ai_reaction(i)
		else:
			b["stuck"] = maxf(0.0, float(b.get("stuck", 0.0)) - ai_reaction(i))
		if float(b.get("stuck", 0.0)) > 1.0:
			go = go.rotated(Vector3.UP, PI / 2 * float(b.get("pref", 1.0)))
			if float(b["stuck"]) > 2.5:
				b["stuck"] = 0.0
				b["pref"] = -float(b.get("pref", 1.0))
		if randf() > ai_accuracy(i):
			go = go.rotated(Vector3.UP, randf_range(-0.6, 0.6))
		ai_input[i] = {"axis": dir_to_axis(go) * minf(1.0, go.length() + 0.0001)}


# ------------------------------------------------------------ resultado
func _compute_placements() -> Array:
	var a := int(boats[0]["pts"]) if boats.size() > 0 else 0
	var c := int(boats[1]["pts"]) if boats.size() > 1 else 0
	if a == c:
		# desempate: quem chegou primeiro a esse placar (0 x 0 = empate)
		var ra := float(boats[0].get("reach_t", 0.0))
		var rc := float(boats[1].get("reach_t", 0.0))
		if a == 0 or is_equal_approx(ra, rc):
			return team_places(-1)
		Kit.popup(arena, Loc.t("Desempate: chegou primeiro!"), cam.global_position + cam.global_transform.basis.z * -8.0, Color("#FFE94A"), 80)
		return team_places(0 if ra < rc else 1)
	return team_places(0 if a > c else 1)


func score_text(i: int) -> String:
	var t := int(teams[i])
	if boats.size() < 2 or t > 1:
		return "0"
	var role := Loc.t("Guia") if int(boats[t]["guide"]) == i else Loc.t("Naveg.")
	return "%s  %d x %d" % [role, int(boats[t]["pts"]), int(boats[1 - t]["pts"])]
