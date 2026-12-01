// Agua estilizada dos tabuleiros: ondulacao em camadas, reflexo falso do ceu (fresnel),
// brilho do sol, caustica e espuma nas bordas.
// WATER_DEPTH: espuma pela diferenca de profundidade (Forward+/Mobile).
// Sem WATER_DEPTH (Compatibility): espuma por ruido + franja nas bordas da malha (UV).

uniform vec4 deep : source_color = vec4(0.25, 0.65, 1.0, 1.0);
uniform vec4 shallow : source_color = vec4(0.55, 0.9, 1.0, 1.0);
uniform vec4 foam : source_color = vec4(1.0, 1.0, 1.0, 1.0);
uniform vec4 sky_top : source_color = vec4(0.37, 0.72, 1.0, 1.0);
uniform vec4 sky_horizon : source_color = vec4(0.91, 0.97, 1.0, 1.0);
uniform float alpha = 0.88;
uniform float foam_width = 0.45;
uniform float wave_amp = 0.035;
#ifdef WATER_DEPTH
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest;
#endif

varying vec3 w_pos;

float wt_hash(vec2 p) {
	vec3 p3 = fract(vec3(p.xyx) * 0.1031);
	p3 += dot(p3, p3.yzx + 33.33);
	return fract((p3.x + p3.y) * p3.z);
}

float wt_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(wt_hash(i), wt_hash(i + vec2(1.0, 0.0)), f.x),
			mix(wt_hash(i + vec2(0.0, 1.0)), wt_hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

// altura das ondas (4 direcoes) e sua derivada analitica
vec3 waves(vec2 p, float t) {
	vec4 dx = vec4(0.82, -0.45, 0.31, -0.93);
	vec4 dz = vec4(0.57, 0.89, -0.95, -0.36);
	vec4 fr = vec4(1.35, 1.9, 2.7, 3.6);
	vec4 sp = vec4(1.2, 1.5, 1.9, 2.3);
	vec4 am = vec4(1.0, 0.6, 0.38, 0.22);
	vec4 ph = (dx * p.x + dz * p.y) * fr + sp * t;
	float hgt = dot(am, sin(ph));
	vec4 c = am * fr * cos(ph);
	return vec3(hgt, dot(c, dx), dot(c, dz));
}

void vertex() {
	w_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	VERTEX.y += waves(w_pos.xz, TIME).x * wave_amp;
}

void fragment() {
	vec2 p = w_pos.xz;
	float t = TIME;
	// normal ondulada (ondas largas + detalhe de ruido que desliza)
	vec3 wv = waves(p, t);
	vec2 e = vec2(0.15, 0.0);
	vec2 q = p * 1.7 + vec2(t * 0.25, t * 0.18);
	float n0 = wt_noise(q);
	float nx = wt_noise(q + e.xy) - n0;
	float nz = wt_noise(q + e.yx) - n0;
	float dfade = 1.0 - smoothstep(0.1, 0.6, length(fwidth(p)));
	vec3 nw = normalize(vec3(-wv.y * 0.07 - nx * 0.9 * dfade, 1.0, -wv.z * 0.07 - nz * 0.9 * dfade));
	NORMAL = normalize((VIEW_MATRIX * vec4(nw, 0.0)).xyz);
	// cor: raso/fundo + variacao larga
	float band = 0.5 + 0.5 * sin(p.x * 0.35 + p.y * 0.27 + t * 0.3);
	vec3 col = mix(deep.rgb, shallow.rgb, band * 0.6);
	// caustica estilizada (linhas finas que se cruzam)
	float c1 = abs(sin(p.x * 2.1 + wt_noise(p * 0.9 + t * 0.2) * 3.0 + t * 0.8));
	float c2 = abs(sin(p.y * 2.3 + wt_noise(p * 0.8 - t * 0.17) * 3.0 - t * 0.7));
	float caustic = (1.0 - smoothstep(0.0, 0.12, c1)) * (1.0 - smoothstep(0.0, 0.12, c2)) + (1.0 - smoothstep(0.0, 0.05, c1 * c2)) * 0.35;
	// detalhes finos somem com a distancia (evita cintilar/serrilhado)
	float detail = 1.0 - smoothstep(0.08, 0.5, length(fwidth(p)));
	col = mix(col, mix(shallow.rgb, foam.rgb, 0.6), clamp(caustic, 0.0, 1.0) * 0.35 * detail);
	// reflexo falso do ceu (fresnel)
	vec3 vdir = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	vec3 rdir = reflect(-vdir, nw);
	vec3 refl = mix(sky_horizon.rgb, sky_top.rgb, smoothstep(0.0, 0.7, rdir.y));
	float fres = pow(1.0 - clamp(dot(nw, vdir), 0.0, 1.0), 3.0);
	col = mix(col, refl, clamp(0.12 + fres * 0.75, 0.0, 0.85));
	// espuma
	float fn = wt_noise(p * 3.2 + vec2(t * 0.3, -t * 0.22)) * 0.6 + wt_noise(p * 7.0 - t * 0.4) * 0.4;
	float edge = 0.0;
#ifdef WATER_DEPTH
	float zs = texture(depth_tex, SCREEN_UV).r;
	vec4 sv = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, zs, 1.0);
	float scene_d = -sv.z / sv.w;
	float diff = max(scene_d - (-VERTEX.z), 0.0);
	edge = 1.0 - smoothstep(0.0, foam_width, diff);
	// faixa extra que "respira" um pouco depois da borda
	float ring = (1.0 - smoothstep(0.0, 0.08, abs(diff - foam_width * (1.25 + 0.25 * sin(t * 1.6))))) * 0.6;
	edge = max(edge, ring * (1.0 - smoothstep(foam_width, foam_width * 2.2, diff)));
	// agua mais clara perto da borda (raso)
	col = mix(col, shallow.rgb, (1.0 - smoothstep(0.0, foam_width * 4.0, diff)) * 0.45);
#else
	vec2 uv = UV;
	float bd = min(min(uv.x, 1.0 - uv.x), min(uv.y, 1.0 - uv.y));
	edge = 1.0 - smoothstep(0.0, 0.05, bd);
#endif
	float foam_mask = step(0.5 - edge * 0.45, fn) * edge;
	foam_mask = max(foam_mask, smoothstep(0.84, 0.88, fn) * 0.45 * smoothstep(0.4, 0.9, wv.x * 0.5 + 0.5) * detail);
	col = mix(col, foam.rgb, clamp(foam_mask, 0.0, 1.0));
	ALBEDO = col;
	ROUGHNESS = 0.06;
	METALLIC = 0.0;
	SPECULAR = 0.6;
	ALPHA = mix(alpha, 1.0, clamp(foam_mask + fres * 0.3, 0.0, 1.0));
}
