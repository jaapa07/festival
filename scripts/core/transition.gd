extends CanvasLayer
## Autoload "Transition": cortina iris com confete entre cenas.

var _rect: ColorRect
var _mat: ShaderMaterial
var covered := false

const SHADER := """
shader_type canvas_item;
uniform float progress : hint_range(0.0, 1.0) = 0.0;
uniform vec4 color_a : source_color = vec4(0.36, 0.22, 0.6, 1.0);
uniform vec4 color_b : source_color = vec4(0.98, 0.42, 0.55, 1.0);
uniform float aspect = 1.777;
void fragment() {
	vec2 uv = UV - 0.5;
	uv.x *= aspect;
	float r = length(uv);
	float radius = (1.0 - progress) * 1.15;
	float edge = smoothstep(radius, radius + 0.01, r);
	// listras diagonais festivas
	float stripes = step(0.5, fract((UV.x * aspect + UV.y) * 9.0 + TIME * 0.6));
	vec4 c = mix(color_a, color_b, stripes * 0.18);
	// pontinhos de confete
	vec2 g = fract(UV * vec2(aspect, 1.0) * 14.0) - 0.5;
	float dots = 1.0 - smoothstep(0.08, 0.1, length(g));
	c.rgb = mix(c.rgb, vec3(1.0, 0.86, 0.3), dots * 0.25);
	COLOR = vec4(c.rgb, edge);
}
"""


func _ready() -> void:
	layer = 100
	process_mode = Node.PROCESS_MODE_ALWAYS
	_rect = ColorRect.new()
	_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var sh := Shader.new()
	sh.code = SHADER
	_mat = ShaderMaterial.new()
	_mat.shader = sh
	_rect.material = _mat
	add_child(_rect)
	_mat.set_shader_parameter("progress", 0.0)
	get_viewport().size_changed.connect(_resize)
	_resize()


func _resize() -> void:
	var s := get_viewport().get_visible_rect().size
	_mat.set_shader_parameter("aspect", s.x / maxf(s.y, 1.0))


func cover(time: float = 0.45) -> void:
	covered = true
	_rect.mouse_filter = Control.MOUSE_FILTER_STOP
	var t := create_tween()
	t.tween_method(func(v: float) -> void: _mat.set_shader_parameter("progress", v), 0.0, 1.0, time).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN)
	Audio.sfx("whoosh", 1.0, -6.0)
	await t.finished


func reveal(time: float = 0.5) -> void:
	# libera toques/cliques ja no inicio da revelacao (em aparelhos lentos a animacao demora)
	_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	covered = false
	var t := create_tween()
	t.tween_method(func(v: float) -> void: _mat.set_shader_parameter("progress", v), 1.0, 0.0, time).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	await t.finished
	_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	covered = false
