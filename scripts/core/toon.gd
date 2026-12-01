class_name Toon
extends RefCounted
## Estilo visual: contorno (inverted hull) + brilho de borda nos materiais importados.

static var _outline: ShaderMaterial
static var _outline_thin: ShaderMaterial

const OUTLINE_SHADER := """
shader_type spatial;
render_mode unshaded, cull_front, depth_draw_opaque, shadows_disabled;
uniform vec4 outline_color : source_color = vec4(0.16, 0.10, 0.14, 1.0);
uniform float thickness = 0.012;
void vertex() {
	VERTEX += NORMAL * thickness;
}
void fragment() {
	ALBEDO = outline_color.rgb;
}
"""


static func outline_material(thin: bool = false) -> ShaderMaterial:
	if _outline == null:
		var sh := Shader.new()
		sh.code = OUTLINE_SHADER
		_outline = ShaderMaterial.new()
		_outline.shader = sh
		_outline.set_shader_parameter("thickness", 0.012)
		_outline_thin = ShaderMaterial.new()
		_outline_thin.shader = sh
		_outline_thin.set_shader_parameter("thickness", 0.035)
	return _outline_thin if thin else _outline


## Aplica rim light e contorno. scale_hint: multiplicador do contorno para objetos grandes.
static func apply(root: Node, outline: bool = true, rim: float = 0.3, big: bool = false) -> void:
	for n in root.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		if mi.mesh == null:
			continue
		for s in mi.mesh.get_surface_count():
			var m := mi.get_active_material(s)
			if m is StandardMaterial3D:
				var sm := (m as StandardMaterial3D).duplicate() as StandardMaterial3D
				if sm.transparency == BaseMaterial3D.TRANSPARENCY_DISABLED and outline:
					sm.next_pass = outline_material(big)
				if rim > 0.0:
					sm.rim_enabled = true
					sm.rim = rim
					sm.rim_tint = 0.6
				mi.set_surface_override_material(s, sm)


## Cria um material padrao estilizado de cor solida.
static func flat(color: Color, rough: float = 0.6, emit: float = 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.roughness = rough
	if emit > 0.0:
		m.emission_enabled = true
		m.emission = color
		m.emission_energy_multiplier = emit
	m.rim_enabled = true
	m.rim = 0.2
	return m
