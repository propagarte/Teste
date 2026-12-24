class_name Materiais
## Biblioteca de materiais: o nome gravado no Blender escolhe textura, escala e acabamento.

const SUP := "res://shaders/superficie.gdshader"
## t = textura, m = tamanho real em metros, c = cor, k = tingir (1 parede, 2 esquadria), s = sujeira, r = rugosidade, n = relevo
const TAB := {
	"reboco": {t = "reboco", m = 1.8, k = 1, s = 0.75},
	"reboco_int": {t = "reboco", m = 1.8, c = Color(0.98, 0.95, 0.88), s = 0.15},
	"barra": {t = "reboco", m = 1.8, k = 2, s = 0.9, n = 1.4},
	"pintura": {t = "madeira_pintada", m = 1.6, k = 2},
	"branco": {t = "madeira_pintada", m = 1.6, c = Color(0.97, 0.96, 0.93)},
	"madeira": {t = "madeira", m = 2.0},
	"barro": {t = "barro", m = Vector2(1.76, 2.1), r = 1.0},
	"parede_pedra": {t = "parede_pedra", m = 2.0, s = 0.5},
	"laje_pedra": {t = "laje_pedra", m = 1.8, c = Color(1.0, 0.96, 0.90), n = 0.6, s = 0.4},
	"pedra_rua": {t = "pedra_rua", m = 2.2},
	"ladrilho": {t = "ladrilho", m = 0.8, r = 0.75},
	"concreto": {t = "concreto", m = 2.7},
	"ferro": {t = "metal", m = 1.0, c = Color(0.030, 0.032, 0.036), r = 1.1, n = 0.4},
	"metal": {t = "metal", m = 1.0, c = Color(0.80, 0.80, 0.82), met = 1.0, r = 0.75},
	"aluminio": {t = "metal", m = 1.0, c = Color(0.62, 0.63, 0.65), met = 0.9, r = 0.85},
	"dourado": {t = "metal", m = 1.0, c = Color(0.95, 0.66, 0.25), met = 1.0, r = 0.7},
	"bronze": {t = "metal", m = 1.0, c = Color(0.46, 0.33, 0.17), met = 1.0, r = 0.9},
	"zinco": {t = "metal", m = 1.0, c = Color(0.36, 0.42, 0.42), met = 0.4, r = 1.3, s = 0.5},
	"tecido": {t = "tecido", m = 0.4},
	"tecido_a": {t = "tecido", m = 0.4, c = Color(0.86, 0.50, 0.22)},
	"tecido_b": {t = "tecido", m = 0.4, c = Color(0.27, 0.42, 0.50)},
	"tecido_vermelho": {t = "tecido", m = 0.4, c = Color(0.68, 0.09, 0.07)},
	"lona": {t = "tecido", m = 0.4, c = Color(0.62, 0.63, 0.66)},
	"vidrado": {t = "metal", m = 1.0, c = Color(0.10, 0.30, 0.42), r = 0.35, v = 0.6},
	"azulejo": {t = "ladrilho", m = 0.8, c = Color(0.78, 0.86, 0.95), r = 0.5},
	"azul_teto": {t = "madeira_pintada", m = 1.6, c = Color(0.42, 0.60, 0.72)},
	"barco": {t = "madeira_pintada", m = 1.6, k = 2, r = 0.8},
	"barco_faixa": {t = "madeira_pintada", m = 1.6, k = 1, r = 0.8},
	"palco_piso": {t = "madeira", m = 2.4, c = Color(0.24, 0.23, 0.24), r = 0.55, n = 0.5},
	"caixa_som": {t = "metal", m = 1.0, c = Color(0.022, 0.022, 0.025), r = 1.4},
	"roda": {t = "metal", m = 1.0, c = Color(0.85, 0.85, 0.88), r = 0.9},
	"drone_cor": {t = "metal", m = 0.35, c = Color.WHITE, k = 2, r = 0.62, n = 0.15, v = 0.8},
	"drone_branco": {t = "metal", m = 0.35, c = Color(0.95, 0.95, 0.94), r = 0.62, n = 0.15, v = 0.8},
	"drone_escuro": {t = "metal", m = 0.25, c = Color(0.030, 0.031, 0.034), r = 1.15, n = 0.2},
	"grafite": {t = "metal", m = 0.25, c = Color(0.085, 0.09, 0.10), r = 0.95, n = 0.2, met = 0.3},
	"anodizado": {t = "metal", m = 0.4, c = Color.WHITE, k = 2, met = 1.0, r = 0.42, n = 0.1},
	"vidro_nave": {t = "metal", m = 1.0, c = Color(0.006, 0.009, 0.014), r = 0.10, n = 0.0, v = 1.0},
	"placa": {t = "metal", m = 0.5, c = Color(0.02, 0.12, 0.07), r = 0.8, n = 0.2},
	"amarelo": {t = "metal", m = 0.5, c = Color(0.92, 0.62, 0.05), r = 0.9, n = 0.1},
	"carbono": {t = "carbono", m = 0.03, r = 0.8, v = 0.9},
	"borracha": {t = "tecido", m = 0.1, c = Color(0.02, 0.02, 0.02)},
	"helice": {t = "metal", m = 0.2, c = Color(0.03, 0.03, 0.035), r = 0.9},
	"cobre": {t = "metal", m = 0.1, c = Color(0.85, 0.40, 0.18), met = 1.0, r = 0.8},
	"lente": {t = "metal", m = 1.0, c = Color(0.004, 0.005, 0.012), r = 0.12, n = 0.0, v = 1.0},
	"casca": {t = "casca", m = 1.0},
	# instrumentos e palco
	"verniz": {t = "metal", m = 1.0, cv = 1.0, r = 0.42, n = 0.05, v = 1.0},
	"verniz_azul": {t = "metal", m = 0.4, c = Color(0.08, 0.30, 0.62), r = 0.5, n = 0.1, v = 0.8},
	"verniz_verde": {t = "metal", m = 0.4, c = Color(0.10, 0.45, 0.22), r = 0.5, n = 0.1, v = 0.8},
	"vermelho_palco": {t = "metal", m = 0.4, c = Color(0.62, 0.05, 0.05), r = 0.5, n = 0.1, v = 0.8},
	"tambor": {t = "metal", m = 0.12, c = Color(0.40, 0.018, 0.022), r = 0.35, n = 0.6, v = 1.0, met = 0.35},
	"cromo": {t = "metal", m = 0.4, c = Color(0.90, 0.90, 0.92), met = 1.0, r = 0.24, n = 0.1},
	"cromo_escuro": {t = "metal", m = 0.4, c = Color(0.17, 0.175, 0.19), met = 0.9, r = 0.55, n = 0.2},
	"corda": {t = "metal", m = 0.1, c = Color(0.78, 0.74, 0.66), met = 1.0, r = 0.5, n = 0.0},
	"prato": {t = "metal", m = 0.3, c = Color(0.93, 0.70, 0.32), met = 1.0, r = 0.50, n = 0.5},
	"pele": {t = "reboco", m = 0.6, c = Color(0.95, 0.94, 0.90), r = 0.55, n = 0.15},
	"bordo": {t = "madeira", m = 0.9, c = Color(1.0, 0.98, 0.86), ganho = 2.6, r = 0.7, n = 0.15, v = 0.5},
	"jacaranda": {t = "madeira", m = 0.5, c = Color(0.62, 0.50, 0.46), r = 1.0, n = 0.3},
	"plastico_claro": {t = "metal", m = 0.4, c = Color(0.88, 0.87, 0.82), r = 0.6, n = 0.0},
	"plastico_escuro": {t = "metal", m = 0.4, c = Color(0.022, 0.022, 0.025), r = 0.8, n = 0.1},
	"tecla_branca": {t = "metal", m = 0.4, c = Color(0.92, 0.91, 0.87), r = 0.4, n = 0.0, v = 0.4},
	"tecla_preta": {t = "metal", m = 0.4, c = Color(0.012, 0.012, 0.014), r = 0.55, n = 0.0},
	"courvin": {t = "tecido", m = 0.12, c = Color(0.045, 0.045, 0.05), r = 0.75, n = 0.8},
	"tela_falante": {t = "tecido", m = 0.10, c = Color(0.075, 0.075, 0.08), r = 1.1, n = 1.5},
	"tela_metal": {t = "tecido", m = 0.03, c = Color(0.42, 0.42, 0.44), met = 0.8, r = 0.5, n = 1.6},
	"tecido_preto": {t = "tecido", m = 0.3, c = Color(0.03, 0.03, 0.033)},
	# Distrito Neon
	"concreto_forma": {t = "concreto_forma", m = 2.6, c = Color(0.72, 0.72, 0.76), s = 0.5},
	"pastilha": {t = "pastilha", m = 1.6},
	"placa_fachada": {t = "placa_fachada", m = 3.0, c = Color(0.42, 0.43, 0.48), r = 0.85},
	"porta_enrolar": {t = "porta_enrolar", m = 2.0, c = Color(0.70, 0.72, 0.76), s = 0.5},
	"chapa_xadrez": {t = "chapa_xadrez", m = 1.0, met = 0.7},
	"telha_metal": {t = "telha_metal", m = 2.0, met = 0.3, s = 0.3},
	"granito": {t = "granito", m = 2.0, r = 0.8},
	"tijolo": {t = "tijolo", m = 2.0, s = 0.5},
	"container": {t = "container", m = 3.0, c = Color(0.10, 0.34, 0.28), s = 0.7},
	"azul_caixa": {t = "metal", m = 1.0, c = Color(0.05, 0.20, 0.50), r = 1.0, n = 0.2, s = 0.4},
	"toldo": {t = "tecido", m = 0.5, cv = 1.0, s = 0.3},
	"fruta": {t = "reboco", m = 0.3, cv = 1.0, r = 0.5, n = 0.3},
	"terra_vaso": {t = "parede_pedra", m = 0.8, c = Color(0.20, 0.14, 0.09)},
	"ferro_verde": {t = "metal", m = 1.0, c = Color(0.05, 0.22, 0.18), r = 0.95, n = 0.4},
	"branco_metal": {t = "metal", m = 1.0, c = Color(0.78, 0.79, 0.82), r = 0.6, n = 0.2},
	"ladrilho_gal": {t = "granito", m = 1.6, c = Color(1.5, 1.45, 1.40), r = 0.45, n = 0.5},
	"asfalto_seco": {t = "asfalto", m = 3.0, r = 0.75},
	"faixa": {t = "reboco", m = 2.0, c = Color(0.62, 0.62, 0.60), r = 0.7},
	"faixa_amarela": {t = "reboco", m = 1.0, c = Color(0.80, 0.52, 0.05), r = 0.7},
	"faixa_alerta": {t = "reboco", m = 1.0, c = Color(0.80, 0.52, 0.05), r = 0.8, s = 0.6},
	"saco_lixo": {t = "metal", m = 0.3, c = Color(0.012, 0.012, 0.014), r = 0.55, n = 1.0},
	"roda_liga": {t = "metal", m = 0.5, c = Color(0.55, 0.56, 0.58), met = 1.0, r = 0.55, n = 0.1},
	"trem_branco": {t = "metal", m = 2.0, c = Color(0.86, 0.87, 0.90), r = 0.35, n = 0.05, v = 0.6},
	"placa_carro": {t = "metal", m = 0.5, c = Color(0.80, 0.82, 0.85), r = 0.7, n = 0.0},
	# Vale dos Trilhos
	"brita": {t = "brita", m = 1.7},
	"telha_barro": {t = "telha_barro", m = 2.2, s = 0.5},
	"tabua_velha": {t = "tabua_velha", m = 1.9},
	"zinco_velho": {t = "zinco_velho", m = 2.0, met = 0.25, s = 0.4},
	"loco_preto": {t = "metal", m = 1.0, c = Color(0.020, 0.021, 0.024), r = 0.62, n = 0.25, v = 0.7},
	"vermelho_trem": {t = "metal", m = 1.0, c = Color(0.36, 0.022, 0.016), r = 0.62, n = 0.15, v = 0.7},
	"vagao": {t = "madeira_pintada", m = 1.6, k = 2, r = 0.65, v = 0.5},
	"vagao_creme": {t = "madeira_pintada", m = 1.6, c = Color(0.86, 0.74, 0.50), r = 0.65, v = 0.4},
	"carvao": {t = "parede_pedra", m = 0.5, c = Color(0.035, 0.035, 0.038), r = 0.7, n = 1.6},
	"tora": {t = "madeira", m = 0.7, c = Color(1.0, 0.86, 0.62), ganho = 2.2},
	"ferrugem": {t = "metal", m = 1.0, c = Color(0.20, 0.085, 0.045), r = 1.3, n = 0.8, s = 0.7},
	"feno": {t = "tecido", m = 0.5, c = Color(0.60, 0.44, 0.17), n = 2.0},
	"rocha": {t = "concreto", m = 1.5, c = Color(0.46, 0.44, 0.41), n = 1.8, s = 0.5},
	"trilho": {t = "metal", m = 1.0, c = Color(0.42, 0.39, 0.37), met = 0.9, r = 0.75, n = 0.3},
	"tapete": {t = "tecido", m = 0.5, c = Color(0.34, 0.06, 0.07), n = 1.6},
	# Porto Azul
	"azul_guindaste": {pt = 1.5, t = "chapa_navio", m = 3.0, c = Color(0.045, 0.23, 0.62), r = 0.85, s = 0.45},
	"branco_guindaste": {pt = 1.5, t = "chapa_navio", m = 3.0, c = Color(0.92, 0.93, 0.95), r = 0.85, s = 0.5},
	"amarelo_rtg": {pt = 1.5, t = "chapa_navio", m = 3.0, c = Color(0.98, 0.56, 0.04), r = 0.85, s = 0.5},
	"casco": {pt = 1.5, t = "chapa_navio", m = 5.0, c = Color(0.035, 0.15, 0.42), r = 0.85, s = 0.5},
	"casco_fundo": {t = "chapa_navio", m = 4.0, c = Color(0.36, 0.045, 0.030), s = 0.8},
	"conves": {pt = 1.5, t = "chapa_navio", m = 4.0, c = Color(0.36, 0.13, 0.085), r = 1.1, s = 0.7},
	"navio_branco": {pt = 1.5, t = "chapa_navio", m = 5.0, c = Color(0.95, 0.96, 0.98), r = 0.8, s = 0.45},
	"cinza_navio": {pt = 1.5, t = "metal", m = 1.0, c = Color(0.42, 0.44, 0.47), r = 0.9, s = 0.4},
	"laranja": {pt = 1.5, t = "metal", m = 1.0, c = Color(0.86, 0.20, 0.02), r = 0.7, n = 0.2},
	"concreto_mar": {pt = 0.7, t = "concreto", m = 3.0, c = Color(0.80, 0.80, 0.74), n = 1.5, s = 1.0},
	"palha": {t = "tecido", m = 0.9, c = Color(0.50, 0.37, 0.17), n = 2.4, s = 0.4},
	"vela": {t = "tecido", m = 0.4, c = Color(0.90, 0.90, 0.87)},
	"gelo": {t = "reboco", m = 0.45, c = Color(0.86, 0.95, 1.0), r = 0.45, n = 1.8, v = 0.4},
	"peixe": {t = "metal", m = 0.2, cv = 1.0, r = 0.30, n = 0.3, met = 0.0, v = 0.6},
	"caixa_plastica": {t = "metal", m = 0.5, cv = 1.0, r = 0.8, n = 0.1},
	"rede": {t = "tecido", m = 0.22, c = Color(0.045, 0.17, 0.12), n = 2.4},
	"azul_porto": {t = "metal", m = 1.0, c = Color(0.03, 0.16, 0.42), r = 0.8, n = 0.2},
	"estaca": {t = "madeira", m = 1.2, c = Color(0.62, 0.56, 0.50), n = 1.4, s = 0.8},
	"farol_branco": {t = "reboco", m = 2.6, c = Color(1.0, 0.99, 0.95), s = 0.45},
	"farol_vermelho": {t = "reboco", m = 2.6, c = Color(0.62, 0.045, 0.030), s = 0.45},
	"boia": {t = "metal", m = 0.6, k = 2, r = 0.7, n = 0.2, s = 0.4},
	"lona_cor": {t = "tecido", m = 0.4, k = 2},
	"lona_branca": {t = "tecido", m = 0.4, c = Color(0.93, 0.92, 0.88)},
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


static func _pele_bumbo() -> Material:
	var m := StandardMaterial3D.new()
	m.albedo_texture = tex("bumbo")
	m.roughness = 0.45
	return m


static func _luminoso(cor: Color, forca: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = Color(cor.r * forca, cor.g * forca, cor.b * forca)
	return m


## `peca` é o nome do modelo: define qual atlas de luz pré-calculada usar.
static func pega(nome: String, peca := "") -> Material:
	if nome in ["vitrine", "neon_letreiros", "neon_tubo", "painel_led", "lataria", "neon_asfalto", "neon_calcada", "vidro_escuro", "vidro_carro"] or nome.begins_with("fachada_"):
		peca = "" # desenhados por conta própria: um material só para o bairro inteiro
	var arq := "res://modelos/%s_luz.webp" % peca
	var tem_luz := peca != "" and ResourceLoader.exists(arq)
	var ch := nome + ("|" + peca if tem_luz else "")
	if not _cache.has(ch):
		_cache[ch] = _cria(nome, arq if tem_luz else "")
		_cache[ch].resource_name = nome
	return _cache[ch]


static func _cria(nome: String, luz: String) -> Material:
	if nome.begins_with("fachada_"):
		return _fachada(nome.trim_prefix("fachada_"))
	match nome:
		"vitrine": return _sh("vitrine", {t_quartos = tex("neon_interiores")})
		"neon_letreiros": return _sh("letreiro_neon", {t_atlas = tex("neon_letreiros")})
		"neon_tubo": return _sh("tubo_neon")
		"painel_led": return _sh("painel_led", {t_anuncios = load("res://texturas/lista_anuncios.webp")})
		"maquina": return _sh("maquina", {t_ruido = tex("ruido")})
		"placas":
			var m := StandardMaterial3D.new()
			m.albedo_texture = tex("vale_placas")
			m.roughness = 0.45
			return m
		"porto_placas":
			var m := StandardMaterial3D.new()
			m.albedo_texture = tex("porto_placas")
			m.roughness = 0.45
			return m
		"container_porto": return _sh("container", {t_cor = tex("container_cor"), t_normal = tex("container_normal"), t_orm = tex("container_orm"), t_ruido = tex("ruido"), t_marcas = tex("porto_marcas"), t_patio = tex("porto_luz")})
		"gaivota": return _sh("gaivota")
		"janela_navio":
			return _sh("superficie", {t_cor = tex("metal_cor"), t_normal = tex("metal_normal"), t_orm = tex("metal_orm"), cor = Color(0.02, 0.03, 0.04), relevo = 0.0,
				emissao = Color(1.0, 0.70, 0.38), emissao_noite = 0.98, rugosidade = 0.15})
		"luz_farol":
			return _sh("superficie", {t_cor = tex("reboco_cor"), t_normal = tex("reboco_normal"), t_orm = tex("reboco_orm"), cor = Color(0.8, 0.78, 0.7), relevo = 0.0,
				emissao = Color(2.0, 1.7, 1.15), emissao_noite = 0.92, rugosidade = 0.3})
		"moeda_ouro": return _sh("item", {cor = Color(1.0, 0.70, 0.20), metal = 1.0, aspereza = 0.24, brilho = 0.30})
		"carga_verde": return _sh("item", {cor = Color(0.10, 1.0, 0.35), metal = 0.0, aspereza = 0.3, brilho = 1.6})
		"carga_metal": return _sh("item", {cor = Color(0.16, 0.17, 0.19), metal = 0.7, aspereza = 0.4, brilho = 0.0})
		"luz_verde": return _luminoso(Color(0.10, 1.0, 0.35), 3.0)
		"janela_vagao", "janela_trem": return _sh("janela_trem")
		"lataria": return _com_reflexo(_sh("lataria", {t_ruido = tex("ruido")}))
		"neon_asfalto": return _chao_neon({t_cor = tex("asfalto_cor"), t_normal = tex("asfalto_normal"), t_orm = tex("asfalto_orm"), t_cor2 = tex("asfalto_gasto_cor"), metros = 2.6})
		"neon_calcada": return _chao_neon({t_cor = tex("calcada_cor"), t_normal = tex("calcada_normal"), t_orm = tex("calcada_orm"), t_cor2 = tex("calcada_cor"), metros = 2.4, calcada = 1.0})
		"luz_quente": return _luminoso(Color(1.0, 0.72, 0.42), 2.6)
		"luz_fria": return _luminoso(Color(0.80, 0.92, 1.0), 2.4)
		"luz_vermelha": return _luminoso(Color(1.0, 0.06, 0.03), 4.0)
		"luz_taxi": return _luminoso(Color(1.0, 0.75, 0.20), 1.8)
		"lanterna": return _luminoso(Color(1.0, 0.16, 0.05), 2.0)
		"farol": return _luminoso(Color(0.95, 0.97, 1.0), 2.8)
		"lanterna_carro": return _luminoso(Color(1.0, 0.03, 0.02), 1.9)
		"vidro_escuro":
			var m := StandardMaterial3D.new()
			m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			m.albedo_color = Color(0.03, 0.05, 0.06, 0.34)
			m.roughness = 0.05
			m.metallic_specular = 0.7
			return m
		"vidro_carro":
			var m := StandardMaterial3D.new()
			m.albedo_color = Color(0.010, 0.013, 0.016)
			m.roughness = 0.05
			m.metallic_specular = 0.8
			return m
		"vidro": return _sh("vidro", {t_ruido = tex("ruido")})
		"folhagem": return _sh("folhagem", {t_cor = tex("folhagem_cor"), t_normal = tex("folhagem_normal")})
		"agulhas": return _sh("folhagem", {t_cor = tex("agulhas_cor"), t_normal = tex("agulhas_normal")})
		"capim": return _sh("capim", {t_ruido = tex("ruido"), t_luz = tex("chao_luz")})
		"bandeira": return _sh("bandeira")
		"pele_bumbo": return _pele_bumbo()
		"telao": return _sh("telao", {t_ruido = tex("ruido"), brilho = 1.25})
		"telao_lateral": return _sh("telao", {t_ruido = tex("ruido"), pixels = Vector2(120, 144), brilho = 1.1})
		"letreiro": return _sh("telao", {t_ruido = tex("ruido"), pixels = Vector2(260, 46), modo_fixo = 1.0, brilho = 0.5})
		"led_cor": return _sh("led", {modo = 0.0})
		"led_roda": return _sh("led", {modo = 1.0})
		"tela_celular": return _luminoso(Color(0.6, 0.8, 1.0), 1.1)
		"led_botao": return _luminoso(Color(1.0, 0.22, 0.10), 1.6)
		"tela_acesa": return _luminoso(Color(0.35, 0.75, 1.0), 0.9)
		"energia": return _luminoso(Color(0.22, 0.70, 1.0), 2.6)
		"led_frente": return _luminoso(Color(0.72, 0.92, 1.0), 3.0)
		"led_tras": return _luminoso(Color(1.0, 0.08, 0.04), 2.6)
		"luz":
			return _sh("superficie", {t_cor = tex("reboco_cor"), t_normal = tex("reboco_normal"), t_orm = tex("reboco_orm"), cor = Color(0.95, 0.8, 0.6), relevo = 0.0,
				emissao = Color(2.0, 1.45, 0.88), emissao_noite = 0.85, rugosidade = 0.5})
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
	if q.has("pt"):
		p.patio = q.pt
		p.t_patio = tex("porto_luz")
	if q.has("cv"):
		p.usa_cor_vertice = q.cv
	if q.has("ganho"):
		p.cor = Color(p.cor.r * q.ganho, p.cor.g * q.ganho, p.cor.b * q.ganho)
	if luz != "":
		p.t_luz = load(luz)
		p["luz_neon" if "/neon_" in luz else "usa_luz"] = 1.0
	return _sh("superficie", p)


## Tipos de prédio do Distrito Neon: tamanho dos vãos, revestimento fotografado e quem ocupa os cômodos.
const FACHADAS := {
	"escritorio": {t = "placa_fachada", m = 3.0, c = Color(0.30, 0.31, 0.35), celula = Vector2(3.0, 3.7), vao = Vector4(0.05, 0.20, 0.95, 0.90), acesas = 0.50, quais = Vector4(11, 12, 11, 15), cortina = 0.18, divisa = 2.0},
	"residencial": {t = "pastilha", m = 1.6, c = Color(0.62, 0.58, 0.55), celula = Vector2(3.1, 3.0), vao = Vector4(0.17, 0.26, 0.83, 0.86), acesas = 0.58, quais = Vector4(8, 9, 10, 13), cortina = 0.55, divisa = 2.0},
	"pastilha": {t = "pastilha", m = 1.6, c = Color(0.34, 0.50, 0.52), celula = Vector2(2.4, 3.2), vao = Vector4(0.20, 0.24, 0.80, 0.84), acesas = 0.60, quais = Vector4(8, 10, 13, 9), cortina = 0.45},
	"tijolo": {t = "tijolo", m = 2.0, c = Color(0.85, 0.80, 0.80), celula = Vector2(2.65, 3.2), vao = Vector4(0.22, 0.26, 0.78, 0.84), acesas = 0.52, quais = Vector4(13, 8, 10, 9), cortina = 0.42, divisa = 2.0},
	"hotel": {t = "granito", m = 2.0, c = Color(0.95, 0.86, 0.82), celula = Vector2(2.5, 3.2), vao = Vector4(0.20, 0.10, 0.80, 0.88), acesas = 0.55, quais = Vector4(14, 9, 14, 8), cortina = 0.60},
	"vidro": {t = "metal", m = 1.0, c = Color(0.05, 0.055, 0.065), celula = Vector2(1.75, 3.8), vao = Vector4(0.02, 0.10, 0.98, 0.985), acesas = 0.40, quais = Vector4(11, 12, 15, 11), cortina = 0.12, recuo = 0.05},
	"concreto": {t = "concreto_forma", m = 2.6, c = Color(0.55, 0.55, 0.60), celula = Vector2(4.2, 3.4), vao = Vector4(0.36, 0.40, 0.64, 0.80), acesas = 0.35, quais = Vector4(10, 13, 8, 10), cortina = 0.35},
}


static func _fachada(tipo: String) -> ShaderMaterial:
	var q: Dictionary = FACHADAS[tipo]
	var p := {t_quartos = tex("neon_interiores"), t_ruido = tex("ruido"), t_cor = tex(q.t + "_cor"), t_normal = tex(q.t + "_normal"), t_orm = tex(q.t + "_orm"), metros = Vector2(q.m, q.m), cor = q.c}
	for k in ["celula", "vao", "acesas", "quais", "cortina", "divisa", "recuo"]:
		if q.has(k):
			p[k] = q[k]
	return _sh("fachada", p)


static func _chao_neon(p: Dictionary) -> ShaderMaterial:
	p.t_mapa = tex("neon_chao_mapa")
	p.t_luz = tex("neon_chao_luz")
	p.t_onda = tex("agua_normal")
	return _com_reflexo(_sh("chao_neon", p))


static func _com_reflexo(m: ShaderMaterial) -> ShaderMaterial:
	var arq := "res://texturas/lista_reflexos.webp"
	if ResourceLoader.exists(arq):
		m.set_shader_parameter("t_pano", load(arq))
		m.set_shader_parameter("nos", Neon.nos_reflexo())
		m.set_shader_parameter("tem_pano", 1.0)
	return m
