class_name Toon
extends RefCounted
## Estilo visual: shader toon proprio (assets/shaders/toon*.gdshader) + contorno (inverted hull)
## com espessura dependente da distancia.
##
## Compatibilidade: os materiais continuam sendo StandardMaterial3D (o codigo dos minigames
## duplica/tinge/acende esses materiais). Toon.apply so troca o *shader* do material no
## RenderingServer: os uniforms do shader toon usam os mesmos nomes do shader interno
## ("albedo", "roughness", "emission"...), entao mudar albedo_color/emission continua
## funcionando. Se o jogo mudar um *recurso* do material (ex.: liga emission_enabled ou
## transparencia), o Godot recompila o shader padrao e aquele material volta ao visual
## padrao (com toon difuso embutido) - degradacao segura, nunca quebra.

static var _outline: ShaderMaterial
static var _outline_thin: ShaderMaterial
static var _shaders: Dictionary = {}
static var _pending: Array = []

const SHADER_DIR := "res://assets/shaders/"
## Tinta das sombras (lavanda fria, combina com a paleta do festival).
const SHADOW_TINT := Color(0.46, 0.38, 0.78)


static func outline_material(thin: bool = false) -> ShaderMaterial:
	if _outline == null:
		var sh: Shader = load(SHADER_DIR + "toon_outline.gdshader")
		_outline = ShaderMaterial.new()
		_outline.shader = sh
		_outline.set_shader_parameter("thickness", 0.012)
		_outline_thin = ShaderMaterial.new()
		_outline_thin.shader = sh
		_outline_thin.set_shader_parameter("thickness", 0.035)
		_outline_thin.set_shader_parameter("px_width", 1.6)
	return _outline_thin if thin else _outline


static func _shader(alpha: bool, tex: bool) -> Shader:
	var key := "toon%s%s" % ["_tex" if tex else "", "_alpha" if alpha else ""]
	if not _shaders.has(key):
		_shaders[key] = load(SHADER_DIR + key + ".gdshader")
	return _shaders[key]


## Pode receber o shader toon? (recursos que o shader nao reproduz ficam no padrao)
static func _supported(sm: BaseMaterial3D) -> bool:
	if sm.shading_mode != BaseMaterial3D.SHADING_MODE_PER_PIXEL:
		return false
	if sm.billboard_mode != BaseMaterial3D.BILLBOARD_DISABLED or sm.vertex_color_use_as_albedo:
		return false
	if sm.transparency in [BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR, BaseMaterial3D.TRANSPARENCY_ALPHA_HASH]:
		return false
	if sm.normal_enabled or sm.emission_texture != null or sm.detail_enabled or sm.refraction_enabled:
		return false
	if sm.grow or sm.use_point_size or sm.proximity_fade_enabled or sm.distance_fade_mode != BaseMaterial3D.DISTANCE_FADE_DISABLED:
		return false
	return true


## Troca o shader de um StandardMaterial3D pelo shader toon (mantendo o objeto e seus params).
static func toonify(sm: BaseMaterial3D, ybounds: Vector2 = Vector2(0, 1), rim: float = 0.3, character: bool = false, grad: float = 0.12) -> void:
	if sm == null or not _supported(sm):
		return
	# fallback caso o Godot recompile o shader padrao: toon difuso embutido + borda
	sm.diffuse_mode = BaseMaterial3D.DIFFUSE_TOON
	sm.specular_mode = BaseMaterial3D.SPECULAR_TOON
	# a troca do shader acontece no inicio do proximo desenho, depois que o Godot aplicou as
	# mudancas pendentes do material (senao ele sobrescreveria o shader toon)
	_defer_shader(sm, null)
	var rid := sm.get_rid()
	var alpha := sm.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED
	var nm := sm.resource_name.to_lower()
	var unlit := 1.0 if nm.contains("eye_shine") else 0.0
	RenderingServer.material_set_param(rid, "toon_rim", rim)
	RenderingServer.material_set_param(rid, "toon_char", 1.0 if character else 0.0)
	RenderingServer.material_set_param(rid, "toon_unlit", unlit)
	RenderingServer.material_set_param(rid, "toon_shadow", SHADOW_TINT)
	RenderingServer.material_set_param(rid, "toon_grad", grad)
	RenderingServer.material_set_param(rid, "toon_ybounds", ybounds)
	# metal/vidro/olhos: sem ruido de vinil
	var noise := 0.0 if (sm.metallic > 0.5 or alpha or unlit > 0.0 or nm.begins_with("eye")) else 1.0
	RenderingServer.material_set_param(rid, "toon_noise", noise)
	if unlit > 0.0:
		RenderingServer.material_set_param(rid, "emission_energy", 0.25)


## Agenda a troca do shader de um material (null = variante toon adequada).
static func _defer_shader(m: Material, sh: Shader) -> void:
	_pending.append([m, sh])
	if _pending.size() == 1:
		RenderingServer.frame_pre_draw.connect(_flush, CONNECT_ONE_SHOT)


static func _flush() -> void:
	var list := _pending
	_pending = []
	for e in list:
		var mat: Material = e[0]
		if mat == null:
			continue
		var sh: Shader = e[1]
		if sh == null:
			var m := mat as BaseMaterial3D
			if m == null or not _supported(m):
				continue
			sh = _shader(m.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED, m.albedo_texture != null)
		RenderingServer.material_set_shader(mat.get_rid(), sh.get_rid())


## Aplica o shader toon, brilho de borda e contorno.
## big: contorno mais grosso (dioramas); character: variante de personagem (borda mais forte).
static func apply(root: Node, outline: bool = true, rim: float = 0.3, big: bool = false, character: bool = false) -> void:
	var meshes: Array = root.find_children("*", "MeshInstance3D", true, false)
	if root is MeshInstance3D:
		meshes.append(root)
	for n in meshes:
		var mi := n as MeshInstance3D
		if mi.mesh == null:
			continue
		var ab := mi.mesh.get_aabb()
		var yb := Vector2(ab.position.y, maxf(ab.size.y, 0.001))
		# objetos muito baixos/largos (chao, agua) quase nao recebem gradiente
		var grad := 0.12 if ab.size.y > 0.15 * maxf(ab.size.x, ab.size.z) else 0.04
		if character:
			grad = 0.08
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
				toonify(sm, yb, rim * (1.6 if character else 1.0), character, grad)


## Cria um material padrao estilizado de cor solida (StandardMaterial3D com shader toon).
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
	toonify(m, Vector2(0, 1), 0.2, false, 0.0)
	return m


# ------------------------------------------------------------------ ambiente / pos-processamento

## Nivel grafico: "pc" (Forward+), "mobile" (Vulkan Mobile) ou "web" (Compatibility/WebGL2,
## ou qualidade "baixo" nas opcoes).
static func tier() -> String:
	if RenderingServer.get_rendering_device() == null or Game.low_end():
		return "web"
	if str(ProjectSettings.get_setting_with_override("rendering/renderer/rendering_method")) == "mobile" or OS.has_feature("mobile"):
		return "mobile"
	return "pc"


## Renderizador sem RenderingDevice (Compatibility): sem textura de profundidade/SSAO/SSIL.
static func is_compat() -> bool:
	return RenderingServer.get_rendering_device() == null


## Ceu estilizado (assets/shaders/sky_toon.gdshader). Para compatibilidade com os scripts que
## animam o ceu (dia/noite, abertura), sky.sky_material continua sendo um ProceduralSkyMaterial
## ("proxy"); o RenderingServer desenha um ShaderMaterial (meta "toon_sky") e sync_sky() copia
## as cores do proxy para ele. cfg: chaves opcionais "clouds" (0..1), "cloud_color",
## "cloud_shade", "cloud_speed".
static func make_sky(top: Color, horizon: Color, ground: Color, cfg: Dictionary = {}) -> Sky:
	var sky := Sky.new()
	var sm := ProceduralSkyMaterial.new()
	sm.sky_top_color = top
	sm.sky_horizon_color = horizon
	sm.ground_horizon_color = horizon
	sm.ground_bottom_color = ground
	sm.sky_curve = 0.12
	sm.sun_angle_max = 15
	sky.sky_material = sm
	var low := tier() == "web"
	var mat := ShaderMaterial.new()
	mat.shader = load(SHADER_DIR + ("sky_toon_static.gdshader" if low else "sky_toon.gdshader"))
	var night := top.get_luminance() < 0.2
	mat.set_shader_parameter("cloud_amount", float(cfg.get("clouds", 0.25 if night else 0.45)))
	mat.set_shader_parameter("cloud_color", Color(str(cfg.get("cloud_color", "#FFFFFF"))))
	mat.set_shader_parameter("cloud_shade", Color(str(cfg.get("cloud_shade", "#B8B4F0"))))
	mat.set_shader_parameter("cloud_wind", Vector2(0.012, 0.004) * float(cfg.get("cloud_speed", 1.0)))
	sky.set_meta("toon_sky", mat)
	sync_sky(sky)
	RenderingServer.sky_set_material(sky.get_rid(), mat.get_rid())
	sky.radiance_size = Sky.RADIANCE_SIZE_64 if low else Sky.RADIANCE_SIZE_128
	# TIME no shader => o radiance seria refeito por inteiro a cada quadro; incremental divide
	sky.process_mode = Sky.PROCESS_MODE_QUALITY if low else Sky.PROCESS_MODE_INCREMENTAL
	return sky


## Copia as cores do ProceduralSkyMaterial "proxy" para o shader do ceu (so quando mudam).
static func sync_sky(sky: Sky) -> void:
	if sky == null or not sky.has_meta("toon_sky") or not (sky.sky_material is ProceduralSkyMaterial):
		return
	var sm := sky.sky_material as ProceduralSkyMaterial
	var mat: ShaderMaterial = sky.get_meta("toon_sky")
	var cols := [sm.sky_top_color, sm.sky_horizon_color, sm.ground_bottom_color, sm.ground_horizon_color, sm.sky_energy_multiplier]
	if sky.get_meta("toon_sky_last", []) == cols:
		return
	sky.set_meta("toon_sky_last", cols)
	mat.set_shader_parameter("sky_top_color", cols[0])
	mat.set_shader_parameter("sky_horizon_color", cols[1])
	mat.set_shader_parameter("ground_bottom_color", cols[2])
	mat.set_shader_parameter("ground_horizon_color", cols[3])
	mat.set_shader_parameter("sky_energy", cols[4])


## Pos-processamento comum (tabuleiros e minigames), calibrado por nivel grafico.
## cfg (secao "env" do JSON): exposure, saturation, contrast, glow, fog, fog_density...
static func style_environment(e: Environment, cfg: Dictionary = {}) -> void:
	var t := tier()
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	e.tonemap_exposure = float(cfg.get("exposure", 0.95))
	e.tonemap_white = float(cfg.get("white", 1.6))
	e.adjustment_enabled = true
	e.adjustment_brightness = float(cfg.get("brightness", 1.0))
	e.adjustment_contrast = float(cfg.get("contrast", 1.08))
	e.adjustment_saturation = float(cfg.get("saturation", 1.12)) * 1.08
	# glow so nos emissivos (limiar HDR acima do branco da cena)
	e.glow_enabled = t != "web"
	e.glow_normalized = false
	e.glow_intensity = float(cfg.get("glow", 0.5))
	e.glow_strength = 1.0
	e.glow_bloom = 0.0
	e.glow_hdr_threshold = 1.8
	e.glow_hdr_scale = 2.0
	e.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN
	for i in 7:
		e.set_glow_level(i, [0.0, 0.7, 1.0, 0.6, 0.25, 0.0, 0.0][i])
	# oclusao de ambiente e luz indireta em espaco de tela (so Forward+)
	e.ssao_enabled = t == "pc"
	e.ssao_radius = 1.1
	e.ssao_intensity = 1.5
	e.ssao_power = 1.4
	e.ssao_detail = 0.6
	e.ssao_horizon = 0.06
	e.ssao_sharpness = 0.98
	e.ssao_light_affect = 0.12
	e.ssil_enabled = t == "pc"
	e.ssil_radius = 3.0
	e.ssil_intensity = 0.45
	e.ssil_sharpness = 0.98
	e.ssil_normal_rejection = 1.0


## Ajusta a luz do sol por nivel grafico (sombras suaves PCSS no PC, baratas no mobile/web).
static func style_sun(sun: DirectionalLight3D, max_dist: float = 70.0) -> void:
	var t := tier()
	sun.shadow_enabled = true
	sun.shadow_bias = 0.03
	sun.shadow_normal_bias = 1.2
	sun.directional_shadow_max_distance = max_dist
	sun.directional_shadow_blend_splits = true
	match t:
		"pc":
			sun.light_angular_distance = 1.4
			sun.shadow_blur = 1.2
			sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
		"mobile":
			sun.light_angular_distance = 0.0
			sun.shadow_blur = 1.5
			sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
		_:
			# Compatibility nao tem tonemap HDR completo: luz um pouco menor evita estourar
			if is_compat():
				sun.light_energy *= 0.85
			sun.light_angular_distance = 0.0
			sun.shadow_blur = 1.0
			sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
			sun.directional_shadow_max_distance = minf(max_dist, 40.0)
