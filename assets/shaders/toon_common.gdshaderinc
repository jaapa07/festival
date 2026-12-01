// Festival dos Mundos - iluminacao toon de "brinquedo de vinil".
// Incluido por toon*.gdshader. Os uniforms "albedo", "roughness", "metallic", "specular",
// "emission", "emission_energy", "texture_albedo", "uv1_*" tem os MESMOS nomes do shader
// interno do StandardMaterial3D: Toon.apply troca so o shader no RenderingServer e o
// material continua sendo um StandardMaterial3D (o codigo do jogo pode mudar a cor dele).
// Funciona nos 3 renderizadores (Forward+, Mobile e Compatibility).

uniform vec4 albedo : source_color = vec4(1.0);
#ifdef TOON_TEXTURE
uniform sampler2D texture_albedo : source_color, filter_linear_mipmap, repeat_enable;
uniform vec3 uv1_scale = vec3(1.0);
uniform vec3 uv1_offset = vec3(0.0);
#endif
uniform float roughness : hint_range(0.0, 1.0) = 0.5;
uniform float metallic : hint_range(0.0, 1.0) = 0.0;
uniform float specular : hint_range(0.0, 1.0) = 0.5;
uniform vec4 emission : source_color = vec4(0.0, 0.0, 0.0, 1.0);
uniform float emission_energy = 1.0;

// --- parametros do estilo (definidos por Toon.apply) ---
uniform float toon_rim = 0.3;            // intensidade do brilho de borda
uniform float toon_char = 0.0;           // 1 = personagem (borda mais forte, faixas mais suaves)
uniform float toon_unlit = 0.0;          // 1 = nao escurece (brilho dos olhos)
uniform vec4 toon_shadow : source_color = vec4(0.46, 0.38, 0.78, 1.0); // tinta da sombra
uniform float toon_grad = 0.12;          // escurecimento da base do objeto
uniform vec2 toon_ybounds = vec2(0.0, 1.0); // (y minimo, altura) local da malha
uniform float toon_noise = 1.0;          // ruido "vinil"
uniform float toon_spec = 1.0;           // brilho especular estilizado

varying vec3 v_obj;
varying float v_h;

float toon_hash(vec3 p) {
	p = fract(p * 0.3183099 + vec3(0.1, 0.2, 0.3));
	p *= 17.0;
	return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
}

float toon_vnoise(vec3 x) {
	vec3 i = floor(x);
	vec3 f = fract(x);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(toon_hash(i + vec3(0, 0, 0)), toon_hash(i + vec3(1, 0, 0)), f.x),
			mix(toon_hash(i + vec3(0, 1, 0)), toon_hash(i + vec3(1, 1, 0)), f.x), f.y),
			mix(mix(toon_hash(i + vec3(0, 0, 1)), toon_hash(i + vec3(1, 0, 1)), f.x),
			mix(toon_hash(i + vec3(0, 1, 1)), toon_hash(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

void vertex() {
	v_obj = VERTEX;
	v_h = clamp((VERTEX.y - toon_ybounds.x) / max(toon_ybounds.y, 0.0001), 0.0, 1.0);
}

void fragment() {
	vec4 base = albedo;
#ifdef TOON_TEXTURE
	base *= texture(texture_albedo, UV * uv1_scale.xy + uv1_offset.xy);
#endif
	vec3 col = base.rgb;
	// gradiente vertical: a base do objeto fica um pouco mais escura e fria
	float g = smoothstep(0.0, 0.65, v_h);
	col *= mix(vec3(1.0 - toon_grad) * mix(vec3(1.0), toon_shadow.rgb * 1.6, 0.18), vec3(1.0), g);
	// ruido de plastico/vinil: variacao larga + granulado fino (some de longe p/ nao cintilar)
	if (toon_noise > 0.0) {
		float big = toon_vnoise(v_obj * 1.7) - 0.5;
		vec3 fp = v_obj * 26.0;
		float fade = 1.0 - smoothstep(0.35, 1.1, length(fwidth(fp)));
		float fine = (toon_vnoise(fp) - 0.5) * fade;
		col *= 1.0 + toon_noise * (big * 0.05 + fine * 0.022);
	}
	col = clamp(col, vec3(0.0), vec3(1.0));
	ALBEDO = col * (1.0 - toon_unlit);
	ROUGHNESS = roughness;
	METALLIC = metallic * 0.45;
	SPECULAR = specular * 0.5;
	EMISSION = emission.rgb * emission_energy + col * toon_unlit;
#ifdef TOON_ALPHA
	ALPHA = base.a;
#endif
}

void light() {
	float ndl = dot(NORMAL, LIGHT);
	float soft = mix(0.05, 0.11, toon_char);
	// sombra projetada suavizada (so na luz direcional; omni usa a atenuacao normal)
	float att = LIGHT_IS_DIRECTIONAL ? smoothstep(0.08, 0.9, ATTENUATION) : ATTENUATION;
	// 3 tons: sombra / meio-tom / luz, com transicoes suaves
	float lit = smoothstep(-soft * 0.4, soft, ndl);
	float hi = smoothstep(0.38, 0.38 + soft * 1.6, ndl);
	float direct = lit * mix(0.70, 1.0, hi) * att;
	vec3 lc = LIGHT_COLOR / PI;
	DIFFUSE_LIGHT += lc * direct;
	// sombra colorida: preenchimento tingido (tinta do objeto + tinta fria), nunca cinza
	float mx = max(max(ALBEDO.r, ALBEDO.g), max(ALBEDO.b, 0.02));
	vec3 chroma = ALBEDO / mx;
	vec3 fill = mix(toon_shadow.rgb, chroma, 0.55);
	DIFFUSE_LIGHT += lc * (1.0 - direct) * fill * (LIGHT_IS_DIRECTIONAL ? 0.15 : 0.05);
	// brilho especular estilizado pequeno (mancha de plastico)
	vec3 h = normalize(LIGHT + VIEW);
	float ndh = max(dot(NORMAL, h), 0.0);
	float gloss = 1.0 - roughness;
	float shin = mix(30.0, 220.0, gloss * gloss);
	float sp = smoothstep(0.55, 0.62, pow(ndh, shin)) * direct;
	float spi = toon_spec * (0.06 + 0.42 * gloss * gloss) * (1.0 - toon_unlit);
	SPECULAR_LIGHT += LIGHT_COLOR * mix(vec3(1.0), ALBEDO * 1.4, metallic) * sp * spi;
	// rim light colorado (cor do objeto + luz), mais forte no lado iluminado
	float ndv = clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	float rw = mix(0.60, 0.50, toon_char);
	float rim = smoothstep(rw, rw + 0.16, 1.0 - ndv);
	rim *= toon_rim * (0.3 + 0.7 * clamp(ndl * 0.6 + 0.5, 0.0, 1.0)) * (0.45 + 0.55 * att);
	DIFFUSE_LIGHT += lc * rim * (1.1 + toon_char * 0.6);
	SPECULAR_LIGHT += LIGHT_COLOR * rim * 0.035 * toon_char;
}
