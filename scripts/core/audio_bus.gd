extends Node
## Autoload "Audio": musica com crossfade, efeitos, vozes e ducking.

const BUSES := ["Music", "SFX", "Voice", "UI"]
const SFX_DIR := "res://assets/audio/sfx/"
const MUSIC_DIR := "res://assets/audio/music/"
const VOICE_DIR := "res://assets/audio/voice/"

var _music_a: AudioStreamPlayer
var _music_b: AudioStreamPlayer
var _active: AudioStreamPlayer
var current_music: String = ""
var _sfx_pool: Array[AudioStreamPlayer] = []
var _voice: AudioStreamPlayer
var _cache: Dictionary = {}
var _duck_tween: Tween


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for b in BUSES:
		if AudioServer.get_bus_index(b) == -1:
			AudioServer.add_bus()
			var i := AudioServer.bus_count - 1
			AudioServer.set_bus_name(i, b)
			AudioServer.set_bus_send(i, "Master")
	_music_a = _mk("Music")
	_music_b = _mk("Music")
	_active = _music_a
	for i in 16:
		_sfx_pool.append(_mk("SFX"))
	_voice = _mk("Voice")
	_voice.finished.connect(_unduck)


func _mk(bus: String) -> AudioStreamPlayer:
	var p := AudioStreamPlayer.new()
	p.bus = bus
	add_child(p)
	return p


func _stream(path: String) -> AudioStream:
	if _cache.has(path):
		return _cache[path]
	if not ResourceLoader.exists(path):
		_cache[path] = null
		return null
	var s: AudioStream = load(path)
	_cache[path] = s
	return s


func apply_volumes() -> void:
	var s: Dictionary = Game.settings
	_set_vol("Music", float(s.get("music_vol", 0.8)))
	_set_vol("SFX", float(s.get("sfx_vol", 0.9)))
	_set_vol("Voice", float(s.get("voice_vol", 0.9)))
	_set_vol("UI", float(s.get("ui_vol", 0.8)))


func _set_vol(bus: String, v: float) -> void:
	var i := AudioServer.get_bus_index(bus)
	if i >= 0:
		AudioServer.set_bus_volume_db(i, linear_to_db(maxf(v, 0.0001)))
		AudioServer.set_bus_mute(i, v <= 0.001)


func play_music(id: String, fade: float = 0.8) -> void:
	if id == current_music and _active.playing:
		return
	var st := _stream(MUSIC_DIR + id + ".ogg")
	current_music = id
	var old := _active
	var nw := _music_b if _active == _music_a else _music_a
	_active = nw
	if st:
		if st is AudioStreamOggVorbis:
			(st as AudioStreamOggVorbis).loop = not (id in ["victory", "defeat"])
		nw.stream = st
		nw.volume_db = -40.0
		nw.play()
		create_tween().tween_property(nw, "volume_db", 0.0, fade)
	if old.playing:
		var t := create_tween()
		t.tween_property(old, "volume_db", -40.0, fade)
		t.tween_callback(old.stop)


func stop_music(fade: float = 0.6) -> void:
	current_music = ""
	var t := create_tween()
	t.tween_property(_active, "volume_db", -40.0, fade)
	t.tween_callback(_active.stop)


func set_music_pitch(p: float) -> void:
	_active.pitch_scale = p


func sfx(id: String, pitch: float = 1.0, vol_db: float = 0.0, bus: String = "SFX") -> void:
	var st := _stream(SFX_DIR + id + ".wav")
	if st == null:
		st = _stream(SFX_DIR + id + ".ogg")
	if st == null:
		return
	for p in _sfx_pool:
		if not p.playing:
			p.stream = st
			p.pitch_scale = pitch
			p.volume_db = vol_db
			p.bus = bus
			p.play()
			return
	_sfx_pool[0].stop()
	_sfx_pool[0].stream = st
	_sfx_pool[0].play()


func ui(id: String = "ui_move") -> void:
	sfx(id, 1.0, -2.0, "UI")


## Voz estilizada (silabas sintetizadas) de um personagem: kind = alegria|frustracao|vitoria|fala
func voice(char_id: String, kind: String = "fala") -> void:
	var st := _stream(VOICE_DIR + "%s_%s.wav" % [char_id, kind])
	if st == null:
		st = _stream(VOICE_DIR + "generic_%s.wav" % kind)
	if st == null:
		return
	_voice.stream = st
	_voice.pitch_scale = float(Data.characters.get(char_id, {}).get("voice_pitch", 1.0)) if not FileAccess.file_exists(VOICE_DIR + "%s_%s.wav" % [char_id, kind]) else 1.0
	_voice.play()
	_duck()


func _duck() -> void:
	if _duck_tween:
		_duck_tween.kill()
	_duck_tween = create_tween()
	var i := AudioServer.get_bus_index("Music")
	_duck_tween.tween_method(func(v: float) -> void: AudioServer.set_bus_volume_db(i, v), AudioServer.get_bus_volume_db(i), linear_to_db(maxf(float(Game.settings["music_vol"]) * 0.45, 0.0001)), 0.15)


func _unduck() -> void:
	if _duck_tween:
		_duck_tween.kill()
	_duck_tween = create_tween()
	var i := AudioServer.get_bus_index("Music")
	_duck_tween.tween_method(func(v: float) -> void: AudioServer.set_bus_volume_db(i, v), AudioServer.get_bus_volume_db(i), linear_to_db(maxf(float(Game.settings["music_vol"]), 0.0001)), 0.4)
