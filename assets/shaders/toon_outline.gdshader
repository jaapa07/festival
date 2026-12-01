// Contorno toon (inverted hull) com espessura dependente da distancia da camera:
// mira uma largura em pixels, limitada entre 45% e 160% da espessura base (unidades locais),
// para nao engrossar de longe nem sumir de perto.
shader_type spatial;
render_mode unshaded, cull_front, depth_draw_opaque, shadows_disabled;

uniform vec4 outline_color : source_color = vec4(0.16, 0.10, 0.14, 1.0);
uniform float thickness = 0.012;
uniform float px_width = 1.9;

void vertex() {
	vec3 vpos = (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float dist = max(-vpos.z, 0.05);
	// mundo por pixel (perspectiva), normalizado para 1080p
	float px = px_width * mix(1.0, 0.55, smoothstep(12.0, 70.0, dist));
	float want = px / 1080.0 * 2.0 * dist / max(PROJECTION_MATRIX[1][1], 0.001);
	float s = max(length(MODEL_MATRIX[1].xyz), 0.0001);
	float w_px = want / s;
	// limites relativos a espessura base; perto da camera nunca passa de ~2x a largura alvo
	float w = min(clamp(w_px, thickness * 0.45, thickness * 1.6), w_px * 2.0);
	VERTEX += NORMAL * w;
}

void fragment() {
	ALBEDO = outline_color.rgb;
}
