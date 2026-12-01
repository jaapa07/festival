// Ceu estilizado do Festival: gradiente suave, sol macio com halo, nuvens "de algodao"
// animadas (bordas nitidas e base sombreada) e estrelas quando o ceu escurece.
// Os uniforms sky_* / ground_* / sun_* tem os MESMOS nomes do ProceduralSkyMaterial:
// BoardEnv usa um ProceduralSkyMaterial e troca so o shader no RenderingServer, entao os
// scripts que animam o ceu (dia/noite, abertura) continuam funcionando.

uniform vec4 sky_top_color : source_color = vec4(0.37, 0.72, 1.0, 1.0);
uniform vec4 sky_horizon_color : source_color = vec4(0.91, 0.97, 1.0, 1.0);
uniform float sky_curve = 0.15;
uniform float sky_energy = 1.0;
uniform vec4 ground_bottom_color : source_color = vec4(1.0);
uniform vec4 ground_horizon_color : source_color = vec4(0.91, 0.97, 1.0, 1.0);
uniform float ground_curve = 0.02;
uniform float ground_energy = 1.0;
uniform float sun_angle_max = 0.26;
uniform float sun_curve = 0.15;
uniform float exposure = 1.0;

// SKY_STATIC: sem TIME (o radiance do ceu nao precisa ser refeito a cada quadro)
#ifdef SKY_STATIC
#define SK_TIME 0.0
#else
#define SK_TIME TIME
#endif

uniform vec4 cloud_color : source_color = vec4(1.0, 1.0, 1.0, 1.0);
uniform vec4 cloud_shade : source_color = vec4(0.72, 0.74, 0.95, 1.0);
uniform float cloud_amount : hint_range(0.0, 1.0) = 0.5;
uniform float cloud_scale = 0.7;
uniform vec2 cloud_wind = vec2(0.012, 0.004);
uniform float star_amount : hint_range(0.0, 1.0) = 1.0;

float sk_hash(vec2 p) {
	vec3 p3 = fract(vec3(p.xyx) * 0.1031);
	p3 += dot(p3, p3.yzx + 33.33);
	return fract((p3.x + p3.y) * p3.z);
}

float sk_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(sk_hash(i), sk_hash(i + vec2(1.0, 0.0)), f.x),
			mix(sk_hash(i + vec2(0.0, 1.0)), sk_hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

float sk_fbm(vec2 p) {
	float v = 0.0;
	float a = 0.55;
	for (int i = 0; i < 4; i++) {
		v += a * sk_noise(p);
		p = p * 2.03 + vec2(1.7, 9.2);
		a *= 0.5;
	}
	return v;
}

float sk_luma(vec3 c) {
	return dot(c, vec3(0.299, 0.587, 0.114));
}

void sky() {
	vec3 d = normalize(EYEDIR);
	float h = d.y;
	// gradiente: horizonte largo e claro, topo saturado
	float up = pow(clamp(h, 0.0, 1.0), 0.55 + sky_curve * 2.0);
	vec3 sky = mix(sky_horizon_color.rgb, sky_top_color.rgb, smoothstep(0.0, 0.85, up));
	float dn = pow(clamp(-h, 0.0, 1.0), 0.5);
	vec3 ground = mix(ground_horizon_color.rgb, ground_bottom_color.rgb, smoothstep(0.0, 0.6, dn)) * ground_energy;
	vec3 col = mix(ground, sky * sky_energy, smoothstep(-0.03, 0.02, h));
	// faixa de neblina luminosa no horizonte
	col = mix(col, mix(sky_horizon_color.rgb, vec3(1.0), 0.25), exp(-abs(h) * 14.0) * 0.28);
	float day = smoothstep(0.06, 0.32, sk_luma(sky_top_color.rgb));

	vec3 sun_dir = vec3(0.0, 1.0, 0.0);
	vec3 sun_col = vec3(1.0);
	float sun_on = 0.0;
	if (LIGHT0_ENABLED) {
		sun_dir = LIGHT0_DIRECTION;
		sun_col = LIGHT0_COLOR;
		sun_on = 1.0;
		float sd = clamp(dot(d, sun_dir), -1.0, 1.0);
		float ang = acos(sd);
		float r = max(LIGHT0_SIZE * 0.5, 0.035);
		float disc = 1.0 - smoothstep(r * 0.82, r, ang);
		float halo = pow(max(sd, 0.0), 18.0) * 0.32 + pow(max(sd, 0.0), 4.0) * 0.10;
		// sol: disco macio levemente acima de 1 (glow pega) + halo tingido do horizonte
		col += sun_col * halo * mix(0.5, 1.0, day);
		col = mix(col, sun_col * (1.6 + LIGHT0_ENERGY * 0.4), disc * smoothstep(-0.02, 0.03, h) * mix(0.35, 1.0, day));
	}

	if (!AT_CUBEMAP_PASS) {
		// estrelas (so quando o ceu e escuro)
		if (star_amount > 0.0 && day < 0.99) {
			vec2 sp = vec2(atan(d.x, d.z) * 70.0, d.y * 140.0);
			vec2 cell = floor(sp);
			float st = sk_hash(cell);
			vec2 off = vec2(sk_hash(cell + 3.1), sk_hash(cell + 7.7)) - 0.5;
			float dist = length(fract(sp) - 0.5 - off * 0.6);
			float tw = 0.65 + 0.35 * sin(SK_TIME * (1.5 + st * 3.0) + st * 40.0);
			float star = step(0.93, st) * (1.0 - smoothstep(0.04, 0.16, dist)) * tw;
			col += vec3(1.0, 0.95, 0.85) * star * (1.0 - day) * star_amount * smoothstep(0.05, 0.3, h) * 1.4;
		}
		// nuvens estilizadas projetadas numa cupula, derivando com o vento
		if (h > -0.02 && cloud_amount > 0.0) {
			vec2 uv = d.xz / (h + 0.22) * cloud_scale;
			vec2 wind = cloud_wind * SK_TIME;
			float n = sk_fbm(uv * 1.3 + wind * 10.0);
			float th = mix(0.78, 0.42, cloud_amount);
			float aa = max(fwidth(n), 0.004);
			float c = smoothstep(th - aa, th + aa, n);
			// sombreamento: densidade um pouco deslocada em direcao ao sol
			vec2 to_sun = normalize(sun_dir.xz + vec2(0.0001)) * 0.09;
			float n2 = sk_fbm((uv + to_sun) * 1.3 + wind * 10.0);
			float lit = clamp(0.55 + (n - n2) * 6.0, 0.0, 1.0);
			float core = smoothstep(th + 0.03, th + 0.22, n);
			vec3 cl = mix(sky_horizon_color.rgb, cloud_color.rgb, 0.8);
			vec3 cs = mix(cloud_shade.rgb, sky_top_color.rgb, 0.35);
			vec3 ccol = mix(cs, cl, mix(lit, 1.0, 0.25) * (1.0 - core * 0.35));
			ccol += sun_col * sun_on * pow(max(dot(d, sun_dir), 0.0), 6.0) * 0.25 * (1.0 - core);
			// noite: nuvens escuras e translucidas
			ccol = mix(mix(sky_top_color.rgb, sky_horizon_color.rgb, 0.6) * 1.25, ccol, day);
			float fade = smoothstep(-0.02, 0.16, h) * mix(0.55, 0.95, day);
			col = mix(col, ccol * sky_energy, c * fade);
		}
	}
	COLOR = col * exposure;
}
