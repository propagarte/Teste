class_name Materiais
## Biblioteca de materiais: o nome gravado no Blender escolhe textura, escala e acabamento.

const SUP := "res://shaders/superficie.gdshader"
## t = textura, m = tamanho real em metros, c = cor, k = tingir (1 parede, 2 esquadria), s = sujeira, r = rugosidade, n = relevo
const TAB := {
	"reboco": {t = "reboco", m = 2.5, k = 1, s = 0.75},
	"reboco_int": {t = "reboco", m = 2.5, c = Color(0.98, 0.95, 0.88), s = 0.15},
	"barra": {t = "reboco", m = 2.5, k = 2, s = 0.9, n = 1.4},
	"pintura": {t = "madeira_pintada", m = 1.0, k = 2},
	"branco": {t = "madeira_pintada", m = 1.0, c = Color(0.97, 0.96, 0.93)},
	"madeira": {t = "madeira", m = 1.6},
	"barro": {t = "barro", m = Vector2(1.76, 2.1), r = 1.0},
	"parede_pedra": {t = "parede_pedra", m = 2.4, s = 0.5},
	"laje_pedra": {t = "laje_pedra", m = 3.0, c = Color(1.0, 0.96, 0.90), n = 0.6, s = 0.4},
	"pedra_rua": {t = "pedra_rua", m = 2.8},
	"ladrilho": {t = "ladrilho", m = 0.8, r = 0.75},
	"concreto": {t = "concreto", m = 3.0},
	"ferro": {t = "metal", m = 1.0, c = Color(0.030, 0.032, 0.036), r = 1.1, n = 0.4},
	"metal": {t = "metal", m = 1.0, c = Color(0.80, 0.80, 0.82), met = 1.0, r = 0.75},
	"aluminio": {t = "metal", m = 1.0, c = Color(0.62, 0.63, 0.65), met = 0.9, r = 0.85},
	"dourado": {t = "metal", m = 1.0, c = Color(0.95, 0.66, 0.25), met = 1.0, r = 0.7},
	"bronze": {t = "metal", m = 1.0, c = Color(0.46, 0.33, 0.17), met = 1.0, r = 0.9},
	"zinco": {t = "metal", m = 1.0, c = Color(0.36, 0.42, 0.42), met = 0.4, r = 1.3, s = 0.5},
	"tecido": {t = "tecido", m = 0.5},
	"tecido_a": {t = "tecido", m = 0.5, c = Color(0.86, 0.50, 0.22)},
	"tecido_b": {t = "tecido", m = 0.5, c = Color(0.27, 0.42, 0.50)},
	"tecido_vermelho": {t = "tecido", m = 0.5, c = Color(0.68, 0.09, 0.07)},
	"lona": {t = "tecido", m = 0.5, c = Color(0.62, 0.63, 0.66)},
	"vidrado": {t = "metal", m = 1.0, c = Color(0.10, 0.30, 0.42), r = 0.35, v = 0.6},
	"azulejo": {t = "ladrilho", m = 0.8, c = Color(0.78, 0.86, 0.95), r = 0.5},
	"azul_teto": {t = "madeira_pintada", m = 1.0, c = Color(0.42, 0.60, 0.72)},
	"barco": {t = "madeira_pintada", m = 1.0, k = 2, r = 0.8},
	"barco_faixa": {t = "madeira_pintada", m = 1.0, k = 1, r = 0.8},
	"palco_piso": {t = "madeira", m = 1.6, c = Color(0.10, 0.10, 0.11), r = 0.8},
	"caixa_som": {t = "metal", m = 1.0, c = Color(0.022, 0.022, 0.025), r = 1.4},
	"roda": {t = "metal", m = 1.0, c = Color(0.85, 0.85, 0.88), r = 0.9},
	"drone_cor": {t = "metal", m = 0.35, c = Color.WHITE, k = 2, r = 0.62, n = 0.15, v = 0.8},
	"drone_branco": {t = "metal", m = 0.35, c = Color(0.95, 0.95, 0.94), r = 0.62, n = 0.15, v = 0.8},
	"drone_escuro": {t = "metal", m = 0.25, c = Color(0.030, 0.031, 0.034), r = 1.15, n = 0.2},
	"grafite": {t = "metal", m = 0.25, c = Color(0.085, 0.09, 0.10), r = 0.95, n = 0.2, met = 0.3},
	"carbono": {t = "carbono", m = 0.03, r = 0.8, v = 0.9},
	"borracha": {t = "tecido", m = 0.1, c = Color(0.02, 0.02, 0.02)},
	"helice": {t = "metal", m = 0.2, c = Color(0.03, 0.03, 0.035), r = 0.9},
	"cobre": {t = "metal", m = 0.1, c = Color(0.85, 0.40, 0.18), met = 1.0, r = 0.8},
	"lente": {t = "metal", m = 1.0, c = Color(0.004, 0.005, 0.012), r = 0.12, n = 0.0, v = 1.0},
	"casca": {t = "casca", m = 1.0},
}

static var _cache := {}


static func tex(nome: String) -> Texture2D:
	return load("res://texturas/%s.webp" % nome)


static func _sh(nome: String, p := {}) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/%s.gdshader" % nome)
	for k in p:
		m.set_shader_parameter(k, p[k])
	return m


static func _luminoso(cor: Color, forca: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = Color(cor.r * forca, cor.g * forca, cor.b * forca)
	return m


## `peca` é o nome do modelo: define qual atlas de luz pré-calculada usar.
static func pega(nome: String, peca := "") -> Material:
	var arq := "res://modelos/%s_luz.webp" % peca
	var tem_luz := peca != "" and ResourceLoader.exists(arq)
	var ch := nome + ("|" + peca if tem_luz else "")
	if not _cache.has(ch):
		_cache[ch] = _cria(nome, arq if tem_luz else "")
		_cache[ch].resource_name = nome
	return _cache[ch]


static func _cria(nome: String, luz: String) -> Material:
	match nome:
		"vidro": return _sh("vidro", {t_ruido = tex("ruido")})
		"folhagem": return _sh("folhagem", {t_cor = tex("folhagem_cor"), t_normal = tex("folhagem_normal")})
		"capim": return _sh("capim", {t_ruido = tex("ruido"), t_luz = tex("chao_luz")})
		"bandeira": return _sh("bandeira")
		"gente": return _sh("gente", {t_ruido = tex("ruido")})
		"telao": return _sh("telao", {t_ruido = tex("ruido"), brilho = 1.25})
		"telao_lateral": return _sh("telao", {t_ruido = tex("ruido"), pixels = Vector2(120, 144), brilho = 1.1})
		"letreiro": return _sh("telao", {t_ruido = tex("ruido"), pixels = Vector2(260, 46), modo_fixo = 1.0, brilho = 0.5})
		"led_cor": return _sh("led", {modo = 0.0})
		"led_roda": return _sh("led", {modo = 1.0})
		"tela_celular": return _luminoso(Color(0.6, 0.8, 1.0), 1.1)
		"led_frente": return _luminoso(Color(0.72, 0.92, 1.0), 3.0)
		"led_tras": return _luminoso(Color(1.0, 0.08, 0.04), 2.6)
		"luz":
			return _sh("superficie", {t_cor = tex("reboco_cor"), t_normal = tex("reboco_normal"), t_orm = tex("reboco_orm"), cor = Color(0.95, 0.8, 0.6), relevo = 0.0,
				emissao = Color(1.0, 0.72, 0.42) , emissao_noite = 0.85, rugosidade = 0.5})
		"vidro_lampiao":
			var m := StandardMaterial3D.new()
			m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			m.albedo_color = Color(1.0, 0.82, 0.58, 0.20)
			m.roughness = 0.1
			m.cull_mode = BaseMaterial3D.CULL_DISABLED
			return m
		"agua_fonte":
			var m := StandardMaterial3D.new()
			m.albedo_color = Color(0.05, 0.13, 0.14)
			m.cull_mode = BaseMaterial3D.CULL_DISABLED
			m.roughness = 0.06
			m.normal_enabled = true
			m.normal_texture = tex("agua_normal")
			m.normal_scale = 0.5
			m.uv1_scale = Vector3(0.5, 0.5, 1)
			return m
	if not TAB.has(nome):
		push_warning("material sem definição: " + nome)
		return _luminoso(Color.MAGENTA, 1.0)
	var q: Dictionary = TAB[nome]
	var m = q.get("m", 1.0)
	var p := {
		t_cor = tex(q.t + "_cor"), t_normal = tex(q.t + "_normal"), t_orm = tex(q.t + "_orm"), t_ruido = tex("ruido"),
		metros = m if m is Vector2 else Vector2(m, m), cor = q.get("c", Color.WHITE), tingir = q.get("k", 0), sujeira = q.get("s", 0.0),
		rugosidade = q.get("r", 1.0), relevo = q.get("n", 1.0), metalico = q.get("met", 0.0), verniz = q.get("v", 0.0),
	}
	if nome == "casca":
		p.usa_cor_vertice = 0.0
	if luz != "":
		p.t_luz = load(luz)
		p.usa_luz = 1.0
	return _sh("superficie", p)
