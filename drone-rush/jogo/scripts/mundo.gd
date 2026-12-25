class_name Mundo
extends Node3D
## Monta a Vila do Sol, o canal e o Festival a partir de mundo.json (gerado em arte/mundo.py).

signal progresso(v: float, texto: String)

var d: Dictionary
var vaos: Array[Dictionary] = []      ## aberturas atravessáveis, em coordenadas do mundo
var interiores: Array[Dictionary] = [] ## {inv: Transform3D, caixa: AABB}
var construcoes := 0                   ## quantas construções podem ser atravessadas
var festival: Festival
var neon: Neon
var vale: Vale
var porto: Porto
var noite := 0.0                       ## 0 dia, 1 noite: quem dá é o clima
var pai: Node3D = self                 ## onde entram as próximas peças
var _pecas := {}
var _estatico: StaticBody3D
var _arv_mmi: Array[MultiMeshInstance3D] = []
var _imp_mmi: Array[MultiMeshInstance3D] = []
var _capim_dados: PackedByteArray
var _capim_blocos := {}
var _capim_vivos := {}
var _capim_malha: Array[Mesh] = []
var _capim_fila: Array = []
var _capim_centro := Vector2(1e9, 1e9)
var _lampadas: Array[Vector3] = []
var _luzes: Array[OmniLight3D] = []
var _t_luz := 0.0
var _vagas: Array[Dictionary] = []     # lâmpada real -> qual ponto de luz ela representa agora
var _quer: Array = []
var _forca_lamp := 1.0
var _ids_viaduto := {}
var _casas_perto: Array[MeshInstance3D] = []
var _casas_longe: Array[MeshInstance3D] = []
var _casas_distantes: Array[MeshInstance3D] = []

const COR_POSTE := Color(1.0, 0.70, 0.40)


func peca(nome: String) -> Dictionary:
	if _pecas.has(nome):
		return _pecas[nome]
	var r := {malha = null, detalhe = null, forma = null, nomes = [], dados = {}}
	var cena: Node = (load("res://modelos/%s.glb" % nome) as PackedScene).instantiate()
	for m: MeshInstance3D in cena.find_children("*", "MeshInstance3D", true, false):
		if String(m.name).ends_with("_col") or m.get_child_count() > 0: # a malha com corpo é a da colisão
			continue
		if String(m.name).ends_with("_det"):
			r.detalhe = m.mesh # letras miúdas, trincos, frutas: só de perto
		else:
			r.malha = m.mesh
	for c: CollisionShape3D in cena.find_children("*", "CollisionShape3D", true, false):
		var f := c.shape as ConcavePolygonShape3D
		f.backface_collision = true
		r.forma = f
	cena.free()
	for malha: Mesh in [r.malha, r.detalhe]:
		if malha == null:
			continue
		for i in malha.get_surface_count():
			var mt := malha.surface_get_material(i)
			if malha == r.malha:
				r.nomes.append(mt.resource_name)
			malha.surface_set_material(i, Materiais.pega(mt.resource_name, nome))
	var j := "res://modelos/%s.json" % nome
	if FileAccess.file_exists(j):
		r.dados = JSON.parse_string(FileAccess.get_file_as_string(j))
	_pecas[nome] = r
	return r


static func v3(a) -> Vector3:
	return Vector3(a[0], a[1], a[2])


static func cor(a) -> Color:
	return Color(a[0], a[1], a[2])


## Põe uma peça no mundo com malha, colisão e aberturas registradas.
func poe(nome: String, t: Transform3D, parede := Color.WHITE, tinta := Color(0.05, 0.25, 0.4), lampada := 1.0) -> MeshInstance3D:
	var p := peca(nome)
	var m := MeshInstance3D.new()
	m.mesh = p.malha
	m.transform = t
	m.set_instance_shader_parameter("cor_parede", parede)
	m.set_instance_shader_parameter("cor_tinta", tinta)
	m.set_instance_shader_parameter("lampada", lampada)
	pai.add_child(m)
	if p.detalhe:
		var de := MeshInstance3D.new()
		de.mesh = p.detalhe
		de.transform = t
		de.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		# a distância conta do centro da peça: soma o raio dela
		de.visibility_range_end = 62.0 + p.detalhe.get_aabb().size.length() * 0.5
		pai.add_child(de)
	if p.forma:
		_forma(p.forma, t)
		_sombra(m, p, t)
	if p.forma and "barro" in p.nomes:
		_de_longe(m, p, t, [parede, tinta, lampada])
	var trechos: bool = nome in ["neon_viaduto", "vale_viaduto", "porto_guindaste", "porto_rtg", "porto_pier"] # várias cópias iguais contam como uma travessia só
	var direto: bool = trechos or nome in ["ponte", "portal", "palco", "neon_portico", "vale_passarela", "vale_pontilhao", "porto_portico"]
	var lst: Array = p.dados.get("vaos", [])
	if lst.size() > 1 or direto:
		var id := construcoes
		if trechos:
			if not _ids_viaduto.has(nome):
				_ids_viaduto[nome] = id
				construcoes += 1
			id = _ids_viaduto[nome]
		else:
			construcoes += 1
		for v in lst:
			vaos.append({id = id, tipo = nome, direto = direto, c = t * v3(v.c), n = (t.basis * v3(v.n)).normalized(), w = v.w, h = v.h})
	for v in p.dados.get("volumes", []):
		var a := v3(v.min)
		interiores.append({inv = t.affine_inverse(), caixa = AABB(a, v3(v.max) - a), malha = m})
	return m


## Média das cores de cada material (linear) e o que tingir na malha de longe: 1 parede, 2 esquadria, 3 lâmpada.
const LONGE := {"reboco": [0.58, 0.55, 0.48, 1], "barra": [0.56, 0.53, 0.47, 2], "pintura": [0.60, 0.58, 0.55, 2], "branco": [0.56, 0.53, 0.47, 0], "madeira": [0.118, 0.046, 0.017, 0], "laje_pedra": [0.27, 0.21, 0.14, 0],
	"parede_pedra": [0.24, 0.20, 0.15, 0], "azulejo": [0.28, 0.35, 0.42, 0], "luz": [1.0, 1.0, 1.0, 3]}


## A partir de certa distância (Config), cada casa vira uma malha só, sem as telhas uma a uma (elas são três quartos dos triângulos).
func _de_longe(m: MeshInstance3D, p: Dictionary, t: Transform3D, cores: Array) -> void:
	if not p.has("longe"):
		var pv := PackedVector3Array()
		var pn := PackedVector3Array()
		var pc := PackedColorArray()
		var pu := PackedVector2Array()
		for i in p.malha.get_surface_count():
			if not LONGE.has(p.nomes[i]):
				continue
			var q: Array = LONGE[p.nomes[i]]
			var ar: Array = p.malha.surface_get_arrays(i)
			for k: int in ar[Mesh.ARRAY_INDEX]:
				pv.append(ar[Mesh.ARRAY_VERTEX][k])
				pn.append(ar[Mesh.ARRAY_NORMAL][k])
				pc.append(Color(q[0], q[1], q[2]))
				pu.append(Vector2(q[3], 0))
		var f: PackedVector3Array = (p.forma as ConcavePolygonShape3D).get_faces()
		for k in range(0, f.size(), 3):
			var n := (f[k + 2] - f[k]).cross(f[k + 1] - f[k]).normalized()
			if absf(n.y) > 0.3 and absf(n.y) < 0.98 and minf(f[k].y, minf(f[k + 1].y, f[k + 2].y)) > 2.2:
				for j in 3:
					pv.append(f[k + j] + Vector3(0, 0.05, 0))
					pn.append(n * signf(n.y))
					pc.append(Color(0.224, 0.087, 0.043))
					pu.append(Vector2(4, 0))
		var st := []
		st.resize(Mesh.ARRAY_MAX)
		st[Mesh.ARRAY_VERTEX] = pv
		st[Mesh.ARRAY_NORMAL] = pn
		st[Mesh.ARRAY_COLOR] = pc
		st[Mesh.ARRAY_TEX_UV] = pu
		var junta := SurfaceTool.new()
		var am := ArrayMesh.new()
		am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, st)
		junta.create_from(am, 0)
		junta.index()
		p.longe = junta.commit()
		var mt := ShaderMaterial.new()
		mt.shader = load("res://shaders/casa_longe.gdshader")
		p.longe.surface_set_material(0, mt)
		# do outro lado do rio só se veem paredes e telhado: ficam os triângulos que passam de um palmo quadrado
		var gp := []
		gp.resize(Mesh.ARRAY_MAX)
		var gv := PackedVector3Array()
		var gn := PackedVector3Array()
		var gc := PackedColorArray()
		var gu := PackedVector2Array()
		for k in range(0, pv.size(), 3):
			if (pv[k + 1] - pv[k]).cross(pv[k + 2] - pv[k]).length() < 0.24 or pu[k].x == 0.0:
				continue
			for j in 3:
				gv.append(pv[k + j])
				gn.append(pn[k + j])
				gc.append(pc[k + j])
				gu.append(pu[k + j])
		gp[Mesh.ARRAY_VERTEX] = gv
		gp[Mesh.ARRAY_NORMAL] = gn
		gp[Mesh.ARRAY_COLOR] = gc
		gp[Mesh.ARRAY_TEX_UV] = gu
		p.distante = ArrayMesh.new()
		p.distante.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, gp)
		p.distante.surface_set_material(0, mt)
	_casas_perto.append(m)
	for malha: Mesh in [p.longe, p.distante]:
		var l := MeshInstance3D.new()
		l.mesh = malha
		l.transform = t
		l.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		l.custom_aabb = m.mesh.get_aabb() # mesmo centro: a troca acontece no mesmo quadro
		l.set_instance_shader_parameter("cor_parede", cores[0])
		l.set_instance_shader_parameter("cor_tinta", cores[1])
		l.set_instance_shader_parameter("lampada", cores[2])
		pai.add_child(l)
		(_casas_longe if malha == p.longe else _casas_distantes).append(l)


## A sombra das construções sai de uma malha simples (a mesma da colisão), dezenas de vezes mais leve que as telhas.
func _sombra(m: MeshInstance3D, p: Dictionary, t: Transform3D) -> void:
	malha_sombra(p)
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var s := MeshInstance3D.new()
	s.mesh = p.sombra
	s.transform = t * Transform3D(Basis().scaled(Vector3(0.993, 1.0, 0.993)), Vector3(0, -0.07, 0))
	s.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	pai.add_child(s)


func malha_sombra(p: Dictionary) -> Mesh:
	if not p.has("sombra"):
		var ar := []
		ar.resize(Mesh.ARRAY_MAX)
		ar[Mesh.ARRAY_VERTEX] = (p.forma as ConcavePolygonShape3D).get_faces()
		var am := ArrayMesh.new()
		am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, ar)
		var mt := StandardMaterial3D.new()
		mt.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		mt.cull_mode = BaseMaterial3D.CULL_DISABLED
		am.surface_set_material(0, mt)
		p.sombra = am
	return p.sombra


func _forma(f: Shape3D, t: Transform3D) -> void:
	var c := CollisionShape3D.new()
	c.shape = f
	c.transform = t
	_estatico.add_child(c)


static func giro(graus: float, pos: Vector3, esc := 1.0) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, deg_to_rad(graus)).scaled(Vector3.ONE * esc), pos)


func _passo(v: float, texto: String) -> void:
	progresso.emit(v, texto)
	await get_tree().process_frame


func monta() -> void:
	# só o que anda no passo da física (carros, trens, drones) é interpolado; o resto é posto direto na imagem
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	d = JSON.parse_string(FileAccess.get_file_as_string("res://modelos/mundo.json"))
	vale = Vale.new()
	vale.junta(self)
	porto = Porto.new()
	porto.junta(self)
	_estatico = StaticBody3D.new()
	_estatico.name = "Estatico"
	add_child(_estatico)
	await _passo(0.05, "Moldando a serra")
	_terreno()
	await _passo(0.18, "Erguendo o casario")
	for i in d.casas.size():
		var c: Dictionary = d.casas[i]
		var tom: float = c.tom
		var cp := cor(c.cor)
		poe(c.t, giro(c.g, v3(c.p)), Color(cp.r * tom, cp.g * tom, cp.b * tom), cor(c.tinta), 0.75 + 0.5 * fposmod(i * 0.618, 1.0))
		if i % 6 == 0:
			await _passo(0.18 + 0.30 * i / d.casas.size(), "Erguendo o casario")
	for o in d.objetos:
		poe(o.t, giro(o.g, v3(o.p)), cor(o.get("cor", [1, 1, 1])), cor(o.get("tinta", [0.05, 0.29, 0.22])))
		await _passo(0.52, "Assentando a ponte e a praça")
	_mobiliario()
	await _passo(0.58, "Plantando ipês e palmeiras")
	_arvores()
	await _passo(0.72, "Semeando a grama")
	_prepara_capim()
	await _passo(0.80, "Montando o Festival Aurora")
	festival = Festival.new()
	festival.mundo = self
	add_child(festival)
	festival.monta(d)
	neon = Neon.new()
	add_child(neon)
	await neon.monta(self)
	add_child(vale)
	await vale.monta()
	add_child(porto)
	await porto.monta()
	await _passo(0.97, "Acendendo as luzes")
	_pool_luzes()
	Sons.no_espaco(self, "agua", Vector3(0, 1.5, -2), 2.6, 38.0, "Ambiente")
	aplica_qualidade()


func _terreno() -> void:
	var arr := func(n: String) -> TextureLayered: return load("res://texturas/chao_%s.webp" % n)
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/chao.gdshader")
	for n in ["cor", "normal", "orm"]:
		mat.set_shader_parameter("t_" + n, arr.call(n))
	mat.set_shader_parameter("t_mapa", Materiais.tex("chao_mapa"))
	mat.set_shader_parameter("t_luz", Materiais.tex("chao_luz"))
	mat.set_shader_parameter("t_ruido", Materiais.tex("ruido"))
	var serra := ShaderMaterial.new()
	serra.shader = load("res://shaders/serra.gdshader")
	serra.set_shader_parameter("t_ruido", Materiais.tex("ruido"))
	var cena: Node = (load("res://modelos/terreno.glb") as PackedScene).instantiate()
	for m: MeshInstance3D in cena.find_children("*", "MeshInstance3D", true, false):
		var longe := String(m.name).begins_with("serra")
		var n := MeshInstance3D.new()
		n.mesh = m.mesh
		n.transform = m.transform
		n.material_override = serra if longe else mat
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(n)
		if not longe:
			_forma(m.mesh.create_trimesh_shape(), m.transform)
	cena.free()
	var agua := MeshInstance3D.new()
	var pl := PlaneMesh.new()
	pl.size = Vector2(5600, 3700)
	agua.mesh = pl
	agua.position = Vector3(0, d.agua, 950) # canal, baía e, do Porto Azul para o sul, o mar aberto
	var ma := ShaderMaterial.new()
	ma.shader = load("res://shaders/agua.gdshader")
	ma.set_shader_parameter("t_onda", Materiais.tex("agua_normal"))
	ma.set_shader_parameter("t_luz", Materiais.tex("chao_luz"))
	ma.set_shader_parameter("t_luz2", Materiais.tex("vale_luz"))
	ma.set_shader_parameter("area2", vale.area())
	ma.set_shader_parameter("t_luz3", Materiais.tex("porto_luz"))
	ma.set_shader_parameter("area3", porto.area())
	ma.set_shader_parameter("t_ruido", Materiais.tex("ruido"))
	agua.material_override = ma
	agua.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(agua)
	var fundo := BoxShape3D.new()
	fundo.size = Vector3(1200, 1.0, 1700)
	_forma(fundo, Transform3D(Basis(), Vector3(0, d.agua - 0.5, 98)))


## Agrupa cópias numa única chamada de desenho.
func multi(malha: Mesh, ts: Array, dados: Array = [], cores := false) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = not dados.is_empty()
	mm.use_colors = cores
	mm.mesh = malha
	mm.instance_count = ts.size()
	for i in ts.size():
		mm.set_instance_transform(i, ts[i])
		if not dados.is_empty():
			mm.set_instance_custom_data(i, dados[i])
	var n := MultiMeshInstance3D.new()
	n.multimesh = mm
	pai.add_child(n)
	return n


func _mobiliario() -> void:
	for t in ["poste", "poste_curto"]:
		var p := peca(t)
		var ts: Array = []
		for q in d.postes:
			if q[0] == t:
				var tr := giro(fposmod(q[1] * 7.0, 60.0), Vector3(q[1], q[2], q[3]))
				ts.append(tr)
				_forma(p.forma, tr)
				_lampadas.append(tr * v3(p.dados.pontos.lampada))
		# por quadras: só as próximas são desenhadas; de longe, o clarão no chão basta
		var qd := {}
		for tr: Transform3D in ts:
			var ch := Vector2i(floori(tr.origin.x / 60.0), floori(tr.origin.z / 60.0))
			if not qd.has(ch):
				qd[ch] = []
			qd[ch].append(tr)
		for ch in qd:
			var perto := multi(p.malha, qd[ch])
			perto.visibility_range_end = 170.0
			perto.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			var so := multi(malha_sombra(p), qd[ch])
			so.visibility_range_end = 70.0
			so.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	var b := peca("banco")
	var tb: Array = []
	for q in d.bancos:
		var tr := giro(q[2], Vector3(q[0], q[3] if q.size() > 3 else 0.0, q[1]))
		tb.append(tr)
		_forma(b.forma, tr)
	var bairro := func(t: Transform3D) -> int: return 1 if t.origin.x < -160.0 else (2 if t.origin.z > 160.0 else 0)
	for lista: Array in [0, 1, 2].map(func(k): return tb.filter(func(t): return bairro.call(t) == k)):
		multi(b.malha, lista).visibility_range_end = 220.0
	for i in d.barcos.size():
		var q: Array = d.barcos[i]
		var m := poe(q[0], giro(q[3], Vector3(q[1], d.agua + 0.32, q[2])), [Color(0.95, 0.92, 0.85), Color(0.85, 0.15, 0.1), Color(0.95, 0.75, 0.15)][i % 3],
			[Color(0.05, 0.30, 0.55), Color(0.80, 0.45, 0.06), Color(0.10, 0.42, 0.30), Color(0.62, 0.10, 0.08)][i % 4])
		m.set_meta("fase", i * 1.7)
		m.add_to_group("barcos")
	var tv: Array = []
	for q in d.varais:
		tv.append(giro(q[3], Vector3(q[0], q[1], q[2])))
	var va := multi(peca("bandeirinhas").malha, tv)
	va.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# primaveras caindo dos beirais das casas térreas
	var tp: Array = []
	for i in d.casas.size():
		var c: Dictionary = d.casas[i]
		if i % 4 == 1 and c.t in ["casa_a", "casa_e", "casa_d"]:
			var p: float = {"casa_a": 4.5, "casa_e": 4.5, "casa_d": 4.7}[c.t]
			var y: float = 3.35 if c.t != "casa_d" else 6.6
			tp.append(giro(c.g, v3(c.p)) * Transform3D(Basis(), Vector3(1.9 if i % 8 == 1 else -1.7, y, p + 0.12)))
	multi(peca("trepadeira").malha, tp)


func _arvores() -> void:
	var esc: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://modelos/impostores.json"))
	var ordem := ["arvore_a", "arvore_b", "ipe", "palmeira_b", "araucaria", "araucaria_b"]
	var grupos := {}
	var troncos := {}
	for a in d.arvores:
		var bl := 28.0
		var ch := "%s|%d|%d" % [a[0], floori(a[1] / bl), floori(a[3] / bl)]
		if not grupos.has(ch):
			grupos[ch] = []
		grupos[ch].append(Transform3D(Basis(Vector3.UP, a[4]).scaled(Vector3.ONE * a[5]), Vector3(a[1], a[2], a[3])))
		if not String(a[0]).begins_with("arbusto"):
			var tr: Array = peca(a[0]).dados.pontos.tronco
			var k := "%s|%.1f" % [a[0], a[5]]
			if not troncos.has(k):
				var cy := CylinderShape3D.new()
				cy.radius = tr[0] * a[5]
				cy.height = tr[1] * a[5]
				troncos[k] = cy
			_forma(troncos[k], Transform3D(Basis(), Vector3(a[1], a[2] + troncos[k].height * 0.5, a[3])))
	var q := QuadMesh.new()
	q.size = Vector2.ONE
	q.center_offset = Vector3(0, 0.48, 0)
	var mi := ShaderMaterial.new()
	mi.shader = load("res://shaders/impostor.gdshader")
	mi.set_shader_parameter("t_cor", Materiais.tex("impostor_cor"))
	mi.set_shader_parameter("t_normal", Materiais.tex("impostor_normal"))
	q.material = mi
	var qs := q.duplicate() as QuadMesh
	var ms := ShaderMaterial.new()
	ms.shader = load("res://shaders/impostor_sombra.gdshader")
	ms.set_shader_parameter("t_cor", Materiais.tex("impostor_cor"))
	qs.material = ms
	# de longe, todas as espécies do bloco viram um desenho só; a caixa comum faz a troca acontecer junto com a das árvores de perto
	var blocos := {}
	for ch in grupos:
		var tipo: String = ch.get_slice("|", 0)
		var n := multi(peca(tipo).malha, grupos[ch])
		if tipo.begins_with("arbusto"):
			n.visibility_range_end = 90.0
			continue
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_arv_mmi.append(n)
		var c := ordem.find(tipo if tipo != "palmeira" else "palmeira_b")
		var bl: String = ch.substr(tipo.length() + 1)
		if not blocos.has(bl):
			blocos[bl] = [[], [], []]
		var ts: Array = blocos[bl][0]
		var dd: Array = blocos[bl][1]
		blocos[bl][2].append(n)
		for t: Transform3D in grupos[ch]:
			var s: float = t.basis.get_scale().x * esc[ordem[c]] * (1.35 if tipo == "palmeira" else 1.0)
			ts.append(Transform3D(Basis().scaled(Vector3.ONE * s), t.origin))
			dd.append(Color(c, fposmod(t.origin.x * 0.37, 1.0), 0, 0))
	for bl in blocos:
		var ts: Array = blocos[bl][0]
		var dd: Array = blocos[bl][1]
		var cx := AABB(ts[0].origin, Vector3.ZERO)
		for t: Transform3D in ts:
			cx = cx.expand(t.origin)
		cx = cx.grow(7.0).expand(cx.get_center() + Vector3(0, 16, 0))
		for n: MultiMeshInstance3D in blocos[bl][2]:
			n.custom_aabb = cx
		var im := multi(q, ts, dd)
		im.custom_aabb = cx
		im.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_imp_mmi.append(im)
		var so := multi(qs, ts, dd)
		so.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	var tl: Array = []
	var dl: Array = []
	for a in d.longe:
		tl.append(Transform3D(Basis().scaled(Vector3.ONE * esc[ordem[a[0]]] * a[4]), Vector3(a[1], a[2], a[3])))
		dl.append(Color(a[0] if a[0] != 2 or int(a[1]) % 5 == 0 else 0, fposmod(a[1] * 0.37, 1.0), 0, 0))
	var im := multi(q, tl, dl)
	im.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	im.custom_aabb = AABB(Vector3(-1200, -20, -1100), Vector3(3600, 400, 3700))


# ------------------------------------------------------------- grama por blocos em volta da câmera

func _prepara_capim() -> void:
	_capim_dados = FileAccess.get_file_as_bytes("res://modelos/capim.bin")
	for b in d.capim.blocos:
		_capim_blocos[Vector2i(int(b[0]), int(b[1]))] = Vector2i(int(b[2]), int(b[3]))
	# o capim do Vale e o do Porto vêm depois do da Vila, no mesmo pacote de dados
	for q in [["vale", vale.d], ["porto", porto.d]]:
		var ja := _capim_dados.size() / 8
		_capim_dados.append_array(FileAccess.get_file_as_bytes("res://modelos/%s_capim.bin" % q[0]))
		for b in q[1].capim:
			_capim_blocos[Vector2i(int(b[0]), int(b[1]))] = Vector2i(int(b[2]) + ja, int(b[3]))
	_capim_malha = [peca("capim").malha, peca("capim_longe").malha]


func _faz_capim(ch: Vector2i, nivel: int, dens: float) -> MultiMeshInstance3D:
	var r: Vector2i = _capim_blocos[ch]
	var n := int(r.y * dens)
	var bl: float = d.capim.bloco
	var buf := PackedFloat32Array()
	buf.resize(n * 16)
	var o := r.x * 8
	for i in n:
		var x := _capim_dados.decode_u16(o) / 65535.0 * bl + ch.x
		var z := _capim_dados.decode_u16(o + 2) / 65535.0 * bl + ch.y
		var y := _capim_dados.decode_u16(o + 4) / 65535.0 * 60.0 - 10.0
		var q := _capim_dados.decode_u16(o + 6)
		var a := (q >> 8) / 255.0 * TAU
		var v := (q & 255) / 160.0
		var s := 0.62 + v * 0.55
		var c := cos(a) * s
		var e := sin(a) * s
		var k := i * 16
		buf[k] = c; buf[k + 1] = 0.0; buf[k + 2] = e; buf[k + 3] = x
		buf[k + 4] = 0.0; buf[k + 5] = s * (0.7 + v * 0.5); buf[k + 6] = 0.0; buf[k + 7] = y
		buf[k + 8] = -e; buf[k + 9] = 0.0; buf[k + 10] = c; buf[k + 11] = z
		buf[k + 12] = clampf(v * 0.75, 0.0, 1.0)
		o += 8
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = _capim_malha[nivel]
	mm.instance_count = n
	mm.buffer = buf
	var m := MultiMeshInstance3D.new()
	m.multimesh = mm
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if ch.x < -160:
		m.material_override = vale.capim()
	elif ch.y >= 160:
		m.material_override = porto.capim()
	add_child(m)
	return m


func atualiza(cam: Vector3, dt: float, tudo := false) -> void:
	var c2 := Vector2(cam.x, cam.z)
	var nv := Config.cena()
	var alc: float = nv.capim
	var bl: float = d.capim.bloco
	if c2.distance_to(_capim_centro) > 3.0 or tudo:
		_capim_centro = c2
		var quer := {}
		var h := maxf(0.0, cam.y - 2.0)
		for ch: Vector2i in _capim_blocos:
			var p := Vector2(ch) + Vector2(bl, bl) * 0.5
			var dist := Vector2(p.distance_to(c2) - bl * 0.7, h).length()
			if dist < alc:
				quer[ch] = 0 if dist < 15.0 else 1
		for ch in _capim_vivos.keys():
			if not quer.has(ch):
				_capim_vivos[ch][0].queue_free()
				_capim_vivos.erase(ch)
		_capim_fila.clear()
		for ch in quer:
			if not _capim_vivos.has(ch) or _capim_vivos[ch][1] != quer[ch]:
				_capim_fila.append([ch, quer[ch], (Vector2(ch) + Vector2(bl, bl) * 0.5).distance_squared_to(c2)])
		_capim_fila.sort_custom(func(a, b): return a[2] < b[2])
	var n := 0
	while not _capim_fila.is_empty() and (n < 2 or tudo):
		var f: Array = _capim_fila.pop_front()
		if _capim_vivos.has(f[0]):
			_capim_vivos[f[0]][0].queue_free()
		_capim_vivos[f[0]] = [_faz_capim(f[0], f[1], nv.densidade), f[1]]
		n += 1
	neon.atualiza(cam, dt)
	vale.atualiza(cam, dt)
	porto.atualiza(cam, dt)
	_segue_luzes(cam, dt, tudo)
	var t := Time.get_ticks_msec() * 0.001
	for b: Node3D in get_tree().get_nodes_in_group("barcos"):
		var f: float = b.get_meta("fase")
		b.position.y = d.agua + 0.32 + sin(t * 0.8 + f) * 0.045
		b.rotation.z = sin(t * 0.6 + f * 2.0) * 0.022


## As seis lâmpadas reais seguem a câmera; as demais são só brilho e luz pintada. Quem troca de lugar apaga e acende devagar.
func _segue_luzes(cam: Vector3, dt: float, tudo: bool) -> void:
	_t_luz -= dt
	if _t_luz <= 0.0 or tudo:
		_t_luz = 0.25
		if neon.dentro:
			_quer = neon.lampadas(cam, _luzes.size())
		else:
			var ord := _lampadas.duplicate()
			ord.sort_custom(func(a, b): return a.distance_squared_to(cam) < b.distance_squared_to(cam))
			_quer = ord.slice(0, _luzes.size()).map(func(p): return [p, COR_POSTE, 1.5])
	var livres := _quer.duplicate()
	for s in _vagas:
		s.fica = livres.has(s.alvo)
		if s.fica:
			livres.erase(s.alvo)
	for i in _vagas.size():
		var s := _vagas[i]
		s.forca = 1.0 if tudo and s.fica else move_toward(s.forca, 1.0 if s.fica else 0.0, dt * 3.5)
		if not s.fica and (s.forca <= 0.0 or tudo) and not livres.is_empty():
			s.alvo = livres.pop_front()
			s.forca = 1.0 if tudo else 0.0
			_luzes[i].position = s.alvo[0]
			_luzes[i].light_color = s.alvo[1]
		_luzes[i].light_energy = _forca_lamp * s.forca * (s.alvo[2] if s.alvo else 0.0)
		_luzes[i].visible = _forca_lamp > 0.0 # a quantidade não muda no meio do voo: evita preparar efeitos de novo


func _pool_luzes() -> void:
	for i in 6: # o renderizador móvel aceita oito por objeto; duas vagas ficam para o palco e os fogos
		var l := OmniLight3D.new()
		l.light_color = COR_POSTE
		l.omni_range = 11.0
		l.omni_attenuation = 1.4
		l.light_specular = 0.6
		l.shadow_enabled = false
		add_child(l)
		_luzes.append(l)
		_vagas.append({alvo = [], forca = 0.0, fica = false})


func lampadas(forca: float) -> void:
	_forca_lamp = forca if forca > 0.05 else 0.0


func aplica_qualidade() -> void:
	var n := Config.cena()
	for m in _casas_perto:
		m.visibility_range_end = n.casas
	for m in _casas_longe:
		m.visibility_range_begin = n.casas
		m.visibility_range_end = n.casas * 2.2
	for m in _casas_distantes:
		m.visibility_range_begin = n.casas * 2.2
	for m in _arv_mmi:
		m.visibility_range_end = n.arvores
	for m in _imp_mmi:
		m.visibility_range_begin = n.arvores
	RenderingServer.global_shader_parameter_set("g_capim_alcance", n.capim)
	for ch in _capim_vivos:
		_capim_vivos[ch][0].queue_free()
	_capim_vivos.clear()
	_capim_centro = Vector2(1e9, 1e9)


## Distância até o interior mais próximo que contém o ponto (para o foco): true se está dentro de uma casa.
func dentro(p: Vector3) -> bool:
	for v in interiores:
		if (v.caixa as AABB).has_point(v.inv * p):
			return true
	return false
