class_name Clima
extends Node3D
## Céu, sol, névoa e exposição. No modo automático, o entardecer da vila vira noite a caminho do Festival e sol alto a caminho do Porto Azul.

const AUTO := 0
const NOMES := ["Automática", "Entardecer", "Noite", "Manhã"]
const Q := {
	"tarde": {sol = Vector3(-0.90, 0.205, 0.33), cor = Color(1.0, 0.72, 0.46), forca = 2.7, noite = 0.0, quente = 1.0, lamp = 0.42, nevoa = Color(0.70, 0.58, 0.55), dens = 0.0010, amb = 1.0, exp = 1.0},
	"noite": {sol = Vector3(0.45, 0.50, -0.55), cor = Color(0.52, 0.64, 1.0), forca = 0.20, noite = 1.0, quente = 1.0, lamp = 1.0, nevoa = Color(0.050, 0.055, 0.095), dens = 0.0016, amb = 1.0, exp = 1.25},
	"porto": {sol = Vector3(-0.44, 0.66, -0.46), cor = Color(1.0, 0.94, 0.85), forca = 2.45, noite = 0.0, quente = 0.0, lamp = 0.10, nevoa = Color(0.63, 0.75, 0.87), dens = 0.0006, amb = 1.0, exp = 0.95},
	"manha": {sol = Vector3(0.52, 0.60, 0.42), cor = Color(1.0, 0.95, 0.86), forca = 2.3, noite = 0.0, quente = 0.0, lamp = 0.10, nevoa = Color(0.66, 0.75, 0.84), dens = 0.0008, amb = 1.0, exp = 0.95},
}

var amb: Environment
var sol: DirectionalLight3D
var ceu: ShaderMaterial
var noite := 0.0
var lampada := 0.4
var _k := -1.0
var _expo := 1.0
var _olho := 1.0
var _modo := -1
var _kn := -1.0
var _kp := -1.0
var _ang := 9.0
var _alcance := 100.0

const NEVOA_NEON := Color(0.105, 0.045, 0.120)


func _ready() -> void:
	ceu = ShaderMaterial.new()
	ceu.shader = load("res://shaders/ceu.gdshader")
	ceu.set_shader_parameter("t_ruido", Materiais.tex("ruido"))
	var s := Sky.new()
	s.sky_material = ceu
	s.process_mode = Sky.PROCESS_MODE_INCREMENTAL
	s.radiance_size = Sky.RADIANCE_SIZE_256
	amb = Environment.new()
	amb.background_mode = Environment.BG_SKY
	amb.sky = s
	amb.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	amb.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	amb.tonemap_mode = Environment.TONE_MAPPER_AGX
	amb.fog_enabled = true
	amb.fog_aerial_perspective = 0.55
	amb.fog_sky_affect = 0.0
	amb.fog_sun_scatter = 0.18
	amb.fog_height = -1.0
	amb.fog_height_density = 0.012
	amb.glow_enabled = true
	amb.glow_intensity = 0.55
	amb.glow_bloom = 0.03
	amb.glow_hdr_threshold = 1.05
	amb.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN
	amb.adjustment_enabled = true
	amb.adjustment_contrast = 1.02
	amb.adjustment_saturation = 1.12
	var w := WorldEnvironment.new()
	w.environment = amb
	add_child(w)
	sol = DirectionalLight3D.new()
	sol.shadow_enabled = true
	sol.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sol.directional_shadow_blend_splits = true
	sol.directional_shadow_split_1 = 0.07
	sol.directional_shadow_split_2 = 0.20
	sol.directional_shadow_split_3 = 0.48
	sol.directional_shadow_fade_start = 0.85
	sol.shadow_normal_bias = 1.2
	sol.shadow_bias = 0.04
	sol.light_angular_distance = 0.5
	sol.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY
	add_child(sol)
	aplica_qualidade()


func aplica_qualidade() -> void:
	var n := Config.cena()
	RenderingServer.directional_shadow_atlas_set_size(n.sombra, true)
	_alcance = n.alcance
	sol.directional_shadow_max_distance = lerpf(_alcance, _alcance * 0.45, noite)
	var quatro := Config.nivel_cena() > 2 # cada faixa a mais desenha outra vez tudo o que projeta sombra
	sol.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS if quatro else DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sol.directional_shadow_split_1 = 0.07 if quatro else 0.15
	sol.directional_shadow_blend_splits = quatro
	amb.glow_enabled = n.brilho
	amb.sky.radiance_size = Sky.RADIANCE_SIZE_128 if Config.d.qualidade < 2 else Sky.RADIANCE_SIZE_256


## Atualiza conforme a posição: -120 (cais) ainda é poente; -215 (portal) já é noite.
func atualiza(pos: Vector3, forca := false) -> void:
	var modo: int = Config.d.luz
	var k := smoothstep(-118.0, -222.0, pos.z) if modo == AUTO else 0.0
	var kn := snappedf(smoothstep(80.0, 5.0, Neon.distancia(pos)), 0.02)
	if modo == AUTO:
		k = maxf(k, kn) # no Distrito Neon é sempre noite, venha de onde vier
	k = snappedf(k, 0.01)
	var kp := snappedf(smoothstep(88.0, 8.0, Porto.distancia(pos)), 0.01) if modo == AUTO else 0.0
	var dc := Neon.CENTRO - pos
	var ang := snappedf(atan2(dc.z, dc.x), 0.08)
	if modo == _modo and is_equal_approx(k, _k) and is_equal_approx(kn, _kn) and is_equal_approx(kp, _kp) and is_equal_approx(ang, _ang) and not forca:
		return
	_ang = ang
	_kn = kn
	_kp = kp
	_modo = modo
	_k = k
	var a: Dictionary = Q[["tarde", "tarde", "noite", "manha"][modo]]
	if kp > 0.0:
		a = _mistura(a, Q.porto, kp)
	var b: Dictionary = Q.noite if modo == AUTO else a
	noite = lerpf(a.noite, b.noite, k)
	lampada = lerpf(a.lamp, b.lamp, k)
	sol.directional_shadow_max_distance = lerpf(_alcance, _alcance * 0.45, noite) # a sombra da lua mal aparece ao longe
	# o sol se apaga até a metade do caminho; a luz da lua assume na outra metade
	var dia := k < 0.5
	var f := absf(1.0 - 2.0 * k) if b != a else 1.0
	var u := a if dia else b
	sol.look_at_from_position(Vector3.ZERO, -(u.sol as Vector3), Vector3.UP)
	sol.light_color = u.cor.lerp(Color(1.0, 0.42, 0.22), (1.0 - f) * 0.7) if dia else u.cor
	sol.light_energy = u.forca * f
	ceu.set_shader_parameter("sol", (a.sol as Vector3).normalized() - Vector3(0, 0.20 * k, 0))
	ceu.set_shader_parameter("noite", noite)
	ceu.set_shader_parameter("quente", a.quente)
	ceu.set_shader_parameter("lua", Q.noite.sol)
	amb.fog_light_color = a.nevoa.lerp(b.nevoa, smoothstep(0.1, 0.8, k))
	amb.fog_density = lerpf(a.dens, b.dens, k)
	amb.ambient_light_energy = lerpf(1.55, 1.0, noite)
	amb.ambient_light_sky_contribution = lerpf(1.0, 0.45, noite)
	amb.ambient_light_color = Color(0.105, 0.125, 0.215)
	# clarão roxo e azul da cidade na névoa, no céu e na luz ambiente
	var c := kn * noite
	ceu.set_shader_parameter("cidade", c)
	ceu.set_shader_parameter("rumo_cidade", Vector3(cos(_ang), (1.0 - kn) * smoothstep(620.0, 160.0, Vector2(dc.x, dc.z).length()), sin(_ang)))
	amb.fog_light_color = amb.fog_light_color.lerp(NEVOA_NEON, c)
	amb.fog_density = lerpf(amb.fog_density, 0.0034, c)
	amb.ambient_light_color = amb.ambient_light_color.lerp(Color(0.165, 0.110, 0.260), c)
	amb.ambient_light_energy = lerpf(amb.ambient_light_energy, 1.15, c)
	_expo = lerpf(a.exp, b.exp, k)
	amb.tonemap_exposure = _expo * _olho
	RenderingServer.global_shader_parameter_set("g_sol", (u.sol as Vector3).normalized())
	RenderingServer.global_shader_parameter_set("g_noite", noite)
	RenderingServer.global_shader_parameter_set("g_lampada", lampada)


## Meio-termo entre dois momentos do dia: o sol percorre o céu de um ao outro.
static func _mistura(a: Dictionary, b: Dictionary, k: float) -> Dictionary:
	var r := {}
	for c in a:
		if a[c] is Vector3:
			r[c] = (a[c] as Vector3).normalized().slerp((b[c] as Vector3).normalized(), k)
		else:
			r[c] = lerp(a[c], b[c], k)
	return r


## Como a câmera de um drone real, a exposição abre devagar ao entrar numa casa e fecha ao sair.
func adapta_olho(dentro: bool, dt: float) -> void:
	var alvo := lerpf(1.75, 1.35, noite) if dentro else 1.0
	_olho = lerpf(_olho, alvo, 1.0 - exp(-dt * (1.8 if dentro else 3.0)))
	amb.tonemap_exposure = _expo * _olho
