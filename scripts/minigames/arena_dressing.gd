class_name ArenaDressing
extends Node3D
## Cenario extra das arenas de minigame: arquibancadas com plateia (personagens do jogo que torcem),
## castelo do Festival no horizonte, baloes/dirigivel passando, torres de holofote e fogos.
## Configuracao por minigame em CFG; minigames sem entrada nao recebem nada.
##   center: centro da arena; ground: altura do chao; stands: [[angulo_graus, raio, escala], ...]
##   (angulo 0 = fundo da arena, oposto a camera; positivo = direita), towers: idem,
##   castle: [angulo, distancia, altura_desejada, y], sky: altura dos baloes, fireworks: bool.

const CFG := {
	"m10": {"center": Vector3(0, 0, 0.5), "ground": 0.0, "stands": [[-28, 12.5, 1.0], [0, 12.0, 1.0], [28, 12.5, 1.0]],
		"towers": [[-55, 13.0], [55, 13.0]], "castle": [0, 75.0, 24.0, -4.0], "sky": 14.0, "fireworks": true},
	"m16": {"center": Vector3(0, 0, -2.0), "ground": 0.1, "stands": [[-30, 12.0, 1.0], [30, 12.0, 1.0]],
		"towers": [[-55, 13.0], [55, 13.0]], "castle": [0, 70.0, 22.0, -3.0], "sky": 12.0, "fireworks": true},
	"m22": {"center": Vector3(0, 0, 2.5), "ground": 0.0, "stands": [[-82, 10.5, 1.0], [82, 10.5, 1.0], [-118, 10.5, 1.0], [118, 10.5, 1.0]],
		"towers": [[-60, 12.5], [60, 12.5]], "castle": [-28, 80.0, 26.0, -6.0], "sky": 16.0, "fireworks": true},
	"m23": {"center": Vector3(0, 0, -1.0), "ground": 0.0, "stands": [[-42, 10.0, 1.0], [42, 10.0, 1.0]],
		"towers": [[-62, 12.0], [62, 12.0]], "castle": [14, 70.0, 22.0, -4.0], "sky": 11.0, "fireworks": true},
	"m24": {"center": Vector3(0, 0, 0.0), "ground": 0.0, "stands": [[-38, 5.6, 0.55], [38, 5.6, 0.55]], "towers": [], "sky": 0.0, "fireworks": false},
	"m27": {"center": Vector3(0, 0, 0.0), "ground": 0.0, "stands": [[-48, 13.5, 1.0], [-20, 13.8, 1.0], [20, 13.8, 1.0], [48, 13.5, 1.0]],
		"towers": [[-68, 14.0], [68, 14.0]], "castle": [0, 80.0, 26.0, -5.0], "sky": 15.0, "fireworks": true},
	"m28": {"center": Vector3(0, 0, 0.0), "ground": 0.0, "stands": [[-24, 14.0, 1.0], [24, 14.0, 1.0], [-62, 14.5, 1.0], [62, 14.5, 1.0]],
		"towers": [[-43, 15.0], [43, 15.0]], "castle": [0, 85.0, 28.0, -6.0], "sky": 17.0, "fireworks": true},
}
const FANS := ["pipa", "brasa", "lume", "nina", "tubo", "quartzo", "bento", "salvia", "confete"]
const IDLE_ANIMS := ["idle", "wave", "dance", "idle", "celebrate"]
# posicoes (x local, degrau) da plateia em cada arquibancada; os primeiros sao usados no modo leve
const SEATS := [[-1.6, 0], [1.4, 1], [-0.2, 2], [0.4, 0], [-1.1, 1], [2.1, 2], [-2.3, 2], [2.2, 0]]

var mg: Node
var cfg: Dictionary
var crowd: Array = []          # CharacterModel
var _base_anim: Array = []
var _cheer_left := 0.0
var _cheer_cool := 0.0
var _movers: Array = []        # {node, vel, from, to}
var _fw_t := 0.0
var _rng := RandomNumberGenerator.new()


static func has_config(id: String) -> bool:
	return CFG.has(id)


static func apply(minigame: Node, id: String) -> ArenaDressing:
	if not CFG.has(id) or DisplayServer.get_name() == "headless" or not bool(Game.settings.get("arena_crowd", true)):
		return null
	var d := ArenaDressing.new()
	d.name = "ArenaDressing"
	d.mg = minigame
	d.cfg = CFG[id]
	(minigame.get("arena") as Node3D).add_child(d)
	d._build()
	return d


func _light() -> bool:
	return Game.low_end()


func _polar(ang: float, r: float) -> Vector3:
	var c: Vector3 = cfg["center"]
	var a := deg_to_rad(ang)
	return Vector3(c.x + sin(a) * r, float(cfg["ground"]), c.z - cos(a) * r)


func _face_center(n: Node3D) -> void:
	var c: Vector3 = cfg["center"]
	var t := Vector3(c.x, n.global_position.y, c.z)
	if n.global_position.distance_to(t) > 0.1:
		# a frente dos modelos exportados aponta para +Z local
		n.look_at(t, Vector3.UP, true)


func _build() -> void:
	_rng.seed = hash(str(cfg))
	var light := _light()
	var bleacher: PackedScene = load("res://assets/props/arena/bleacher.glb")
	var fans := FANS.duplicate()
	var fi := _rng.randi_range(0, fans.size() - 1)
	# plateia e cenario de fundo: sem contorno nem sombra (custo de draw calls)
	var per_stand := 3 if light else (4 if OS.has_feature("mobile") else 6)
	for st in cfg["stands"]:
		var b: Node3D = bleacher.instantiate()
		add_child(b)
		var s := float(st[2])
		b.scale = Vector3.ONE * s
		b.global_position = _polar(float(st[0]), float(st[1]))
		_face_center(b)
		Toon.apply(b, false, 0.3)
		_no_shadow(b)
		for k in per_stand:
			var seat: Array = SEATS[k]
			var tier := int(seat[1])
			var m := CharacterModel.new()
			m.character_id = fans[fi % fans.size()]
			m.outline = false
			fi += 1
			b.add_child(m)
			# degrau: frente em z_local = tier*0.8 (gltf: -Y do Blender vira +Z), altura (tier+1)*0.5
			m.position = Vector3(float(seat[0]) + _rng.randf_range(-0.15, 0.15), (tier + 1) * 0.5 + 0.1, -(tier * 0.8 + 0.42))
			m.scale = Vector3.ONE * 1.05
			m.rotation.y = PI   # personagens olham para -Z; a arquibancada aponta para +Z
			crowd.append(m)
			_no_shadow(m)
	for c in crowd:
		var cm: CharacterModel = c
		var a: String = IDLE_ANIMS[_rng.randi_range(0, IDLE_ANIMS.size() - 1)]
		_base_anim.append(a)
		cm.play(a, 0.0, _rng.randf_range(0.85, 1.15))
		if cm.anim and cm.anim.current_animation != "":
			cm.anim.seek(_rng.randf_range(0.0, cm.anim.current_animation_length), true)
	# torres de holofote
	var tower: PackedScene = load("res://assets/props/arena/light_tower.glb")
	for tw in cfg.get("towers", []):
		var t: Node3D = tower.instantiate()
		add_child(t)
		t.global_position = _polar(float(tw[0]), float(tw[1]))
		_face_center(t)
		Toon.apply(t, false, 0.3)
		_no_shadow(t)
		if not light:
			var sp := SpotLight3D.new()
			sp.light_color = Color("#FFF2C8")
			sp.light_energy = 2.2
			sp.spot_range = 30.0
			sp.spot_angle = 26.0
			sp.shadow_enabled = false
			t.add_child(sp)
			sp.position = Vector3(0, 6.0, 0.4)
			var c: Vector3 = cfg["center"]
			sp.look_at(Vector3(c.x, 0.0, c.z))
	# castelo do Festival no horizonte
	if cfg.has("castle"):
		var cc: Array = cfg["castle"]
		var castle: Node3D = (load("res://assets/props/arena/castle_far.glb") as PackedScene).instantiate()
		add_child(castle)
		Toon.apply(castle, false, 0.3)
		var box := _aabb(castle)
		var k := float(cc[2]) / maxf(box.size.y, 0.1)
		castle.scale = Vector3.ONE * k
		var p := _polar(float(cc[0]), float(cc[1]))
		castle.global_position = Vector3(p.x, float(cc[3]), p.z)
		_face_center(castle)
	# baloes e dirigivel passeando no ceu
	var sky := float(cfg.get("sky", 0.0))
	if sky > 0.0:
		var items := [["cf_balloon", -30.0, 0.9], ["cf_balloon", 26.0, 0.75], ["cf_blimp", 5.0, 1.0]]
		for i in items.size():
			var it: Array = items[i]
			var path := "res://assets/boards/castelo_festival/%s.glb" % it[0]
			if not ResourceLoader.exists(path):
				continue
			var n: Node3D = (load(path) as PackedScene).instantiate()
			add_child(n)
			Toon.apply(n, false, 0.3)
			var p := _polar(float(it[1]), 34.0 + i * 8.0)
			n.global_position = Vector3(p.x, sky + i * 2.5, p.z)
			n.scale = Vector3.ONE * float(it[2]) * 2.2
			_movers.append({"node": n, "vel": Vector3(_rng.randf_range(0.5, 1.1) * (1 if i % 2 == 0 else -1), 0, 0), "base_y": n.position.y, "ph": i * 1.7})


func _aabb(n: Node) -> AABB:
	var box := AABB()
	var first := true
	for mi in n.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		if m.mesh == null:
			continue
		var b: AABB = m.transform * m.get_aabb()
		var p := m.get_parent()
		while p != n and p is Node3D:
			b = (p as Node3D).transform * b
			p = p.get_parent()
		box = b if first else box.merge(b)
		first = false
	return box


## Plateia vibra (ex.: ponto, golpe, eliminacao).
func cheer(strength: float = 1.0) -> void:
	if _cheer_cool > 0.0:
		return
	_cheer_cool = 0.8
	_cheer_left = 1.4
	for i in crowd.size():
		var cm: CharacterModel = crowd[i]
		if _rng.randf() < 0.45 + 0.4 * strength:
			cm.play("celebrate" if _rng.randf() < 0.6 else "wave", 0.1, _rng.randf_range(1.0, 1.3))
	if strength >= 0.9:
		Audio.sfx("cheer", _rng.randf_range(0.95, 1.08), -10.0)


## Fim da disputa: todos comemoram e solta fogos.
func celebrate_all() -> void:
	for c in crowd:
		(c as CharacterModel).play("celebrate", 0.15, _rng.randf_range(0.95, 1.2))
	_cheer_left = 999.0
	Audio.sfx("cheer", 1.0, -6.0)
	if cfg.get("fireworks", false):
		for i in 3:
			_firework()


func _firework() -> void:
	var p := _polar(_rng.randf_range(-50, 50), _rng.randf_range(20, 30))
	p.y = float(cfg.get("sky", 12.0)) + _rng.randf_range(-2, 4)
	Fx.spawn(self, "firework", p, 1.4)


func _process(delta: float) -> void:
	_cheer_cool = maxf(0.0, _cheer_cool - delta)
	if _cheer_left > 0.0:
		_cheer_left -= delta
		if _cheer_left <= 0.0:
			for i in crowd.size():
				(crowd[i] as CharacterModel).play(_base_anim[i], 0.25, _rng.randf_range(0.85, 1.15))
	var t := Time.get_ticks_msec() / 1000.0
	for mv in _movers:
		var n: Node3D = mv["node"]
		n.position += (mv["vel"] as Vector3) * delta
		n.position.y = float(mv["base_y"]) + sin(t * 0.6 + float(mv["ph"])) * 0.6
		if absf(n.position.x) > 60.0:
			n.position.x = -signf(n.position.x) * 59.0
	# fogos de vez em quando durante a disputa
	if cfg.get("fireworks", false) and not _light():
		_fw_t -= delta
		if _fw_t <= 0.0:
			_fw_t = _rng.randf_range(7.0, 12.0)
			_firework()


func _no_shadow(n: Node) -> void:
	for mi in n.find_children("*", "GeometryInstance3D", true, false):
		(mi as GeometryInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
