class_name Neon
extends Node3D
## Distrito Neon: monta o bairro a partir de neon.json (arte/neon_mapa.py) e dá vida a ele: trânsito com semáforo, monotrilho, pedestres e vapor.
## De longe, o bairro inteiro vira uma malha única e leve.

const CENTRO := Vector3(290, 0, -300)
const MEIA := 120.0
const LINHAS := [-113.0, -62.0, 0.0, 62.0, 113.0]
const POSICOES := [-113.0, -88.0, -62.0, -31.0, 0.0, 31.0, 62.0, 88.0, 113.0]
## Volumes maciços que escondem o que está atrás: [largura, fundo, altura, deslocamento x, base]
const TAPA := {
	"neon_loja_a": [[11.4, 11.4, 12.0, 0.0, 0.0]], "neon_loja_b": [[15.4, 11.4, 9.0, 0.0, 0.0]], "neon_loja_c": [[9.4, 11.4, 18.0, 0.0, 0.0]], "neon_loja_d": [[19.4, 12.4, 15.0, 0.0, 0.0]],
	"neon_torre_a": [[19.4, 19.4, 57.0, 0.0, 0.0]], "neon_torre_b": [[10.0, 17.0, 38.0, -6.0, 0.0], [10.0, 17.0, 38.0, 6.0, 0.0]], "neon_torre_c": [[14.0, 14.0, 66.0, 0.0, 0.0]],
	"neon_atrio": [[10.6, 34.0, 23.5, -14.4, 0.0], [10.6, 34.0, 23.5, 14.4, 0.0], [13.0, 27.0, 40.0, -11.5, 24.0], [13.0, 27.0, 30.0, 11.5, 24.0]], "neon_galeria": [[5.5, 38.0, 9.0, -6.8, 0.0], [5.5, 38.0, 9.0, 6.8, 0.0]],
}
const AMARELO := [0.86, 0.55, 0.05]
const CICLO := 21.0 ## segundos de um semáforo completo
const VAGAO := 11.7       ## de um vagão ao seguinte
const MEIO_VAGAO := 5.68  ## do centro à ponta, onde o bico encosta

var mundo: Mundo
var d: Dictionary
var dentro := false      ## câmera dentro do bairro
var peso := 0.0          ## 0 fora, 1 no bairro (clima, som)
var _perto: Node3D
var _vida: Node3D
var _longe: MeshInstance3D
var _lam := {}           ## Vector2i -> [[posição, cor, energia]]
var _gente: Multidao
var _andantes: Andantes
var _rotas: Array[Dictionary] = []
var _carros: Array[Dictionary] = []
var _blocos: Array[AnimatableBody3D] = []
var _trem: Array[Dictionary] = []
var _sanfonas: Array[MeshInstance3D] = []
var _alto_trem := 0.0
var _linha: PackedVector3Array
var _linha_s: PackedFloat32Array
var _trem_s := 0.0
var _trem_v := 0.0
var _parada := 0.0
var _estacao := 0.0
var _tempo := 0.0


static func pontos_reflexo() -> PackedVector2Array:
	var r := PackedVector2Array()
	for dir in 2:
		for l in 5:
			for i in 9:
				var p := Vector2(POSICOES[i], LINHAS[l]) if dir == 0 else Vector2(LINHAS[l], POSICOES[i])
				if not p in r:
					r.append(p)
	return r


## Tabela para o piso molhado: qual panorama vale em cada trecho de cada rua.
static func nos_reflexo() -> PackedVector4Array:
	var u := pontos_reflexo()
	var r := PackedVector4Array()
	for dir in 2:
		for l in 5:
			for i in 9:
				var p := Vector2(POSICOES[i], LINHAS[l]) if dir == 0 else Vector2(LINHAS[l], POSICOES[i])
				r.append(Vector4(p.x, p.y, u.find(p), 0.0))
	return r


func monta(m: Mundo) -> void:
	mundo = m
	d = JSON.parse_string(FileAccess.get_file_as_string("res://modelos/neon.json"))
	_perto = Node3D.new()
	add_child(_perto)
	_vida = Node3D.new()
	add_child(_vida)
	mundo.pai = _perto
	_piso()
	await mundo._passo(0.90, "Erguendo o Distrito Neon")
	var k := 0
	for q in d.pecas:
		var t := Mundo.giro(q[4], Vector3(q[1], q[2], q[3]))
		mundo.poe(q[0], t)
		_oclusor(q[0], t)
		k += 1
		if k % 16 == 0:
			await mundo._passo(0.90 + 0.04 * k / d.pecas.size(), "Erguendo o Distrito Neon")
	_mobilia()
	mundo.pai = mundo
	await mundo._passo(0.95, "Ligando os letreiros")
	_monta_longe()
	_horizonte()
	_povo()
	_transito()
	_monotrilho()
	for l in d.lampadas:
		var ch := Vector2i(floori(l[0] / 24.0), floori(l[2] / 24.0))
		if not _lam.has(ch):
			_lam[ch] = []
		_lam[ch].append([Vector3(l[0], l[1], l[2]), Color(l[3], l[4], l[5]).lerp(Color.WHITE, 0.12), l[6]])
	mostra(false)


func mostra(sim: bool) -> void:
	dentro = sim
	_perto.visible = sim
	_vida.visible = sim
	_longe.visible = not sim
	if is_inside_tree():
		get_viewport().use_occlusion_culling = sim
	if not sim:
		for b in _blocos:
			b.position.y = -80.0


# ------------------------------------------------------------------ montagem

func _caixa(c: Vector3, t: Vector3) -> void:
	var f := BoxShape3D.new()
	f.size = t
	mundo._forma(f, Transform3D(Basis(), c))


func _piso() -> void:
	var lista: Array[String] = ["neon_mureta"]
	for a in 3:
		for b in 3:
			lista.append("neon_chao_%d%d" % [a, b])
	for a in 4:
		for b in 4:
			lista.append("neon_quadra_%d%d" % [a, b])
	for n in lista:
		var m := MeshInstance3D.new()
		m.mesh = mundo.peca(n).malha
		m.position = CENTRO
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(m)
	_caixa(CENTRO - Vector3(0, 1.0, 0), Vector3(MEIA * 2.0, 2.0, MEIA * 2.0))
	for q in d.quadras:
		_caixa(Vector3((q[0] + q[2]) * 0.5, d.calcada - 0.5, (q[1] + q[3]) * 0.5), Vector3(q[2] - q[0], 1.0, q[3] - q[1]))
	for q in d.muretas:
		_caixa(Vector3(q[0], q[1], q[2]), Vector3(q[3], q[4], q[5]))


func _oclusor(nome: String, t: Transform3D) -> void:
	for q in TAPA.get(nome, []):
		var o := OccluderInstance3D.new()
		var b := BoxOccluder3D.new()
		b.size = Vector3(q[0], q[2], q[1])
		o.occluder = b
		o.transform = t * Transform3D(Basis(), Vector3(q[3], q[4] + q[2] * 0.5, 0))
		_perto.add_child(o)


## Cópias iguais agrupadas por região: cada grupo é desenhado de uma vez e some sozinho quando fica longe.
func _grupos(nome: String, itens: Array, alcance: float, cores := false, colisao := true) -> void:
	var p := mundo.peca(nome)
	var g := {}
	for i in itens:
		var t: Transform3D = i[0]
		var ch := Vector2i(floori(t.origin.x / 50.0), floori(t.origin.z / 50.0))
		if not g.has(ch):
			g[ch] = []
		g[ch].append(i)
		if colisao and p.forma:
			mundo._forma(p.forma, t)
	for ch in g:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = cores
		mm.mesh = p.malha
		mm.instance_count = g[ch].size()
		for k in g[ch].size():
			mm.set_instance_transform(k, g[ch][k][0])
			if cores:
				mm.set_instance_color(k, g[ch][k][1])
		var n := MultiMeshInstance3D.new()
		n.multimesh = mm
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		n.visibility_range_end = alcance
		_perto.add_child(n)


func _mobilia() -> void:
	var y: float = d.calcada
	var faz := func(lista: Array) -> Array: return lista.map(func(q): return [Mundo.giro(q[2], Vector3(q[0], y, q[1]))])
	_grupos("neon_poste", faz.call(d.postes), 170.0)
	_grupos("neon_maquina", faz.call(d.maquinas), 110.0)
	_grupos("neon_tenda", faz.call(d.tendas), 110.0)
	_grupos("neon_cacamba", faz.call(d.cacambas), 90.0)
	var por := {}
	for q in d.parados:
		if not por.has(q[0]):
			por[q[0]] = []
		var c: Array = AMARELO if q[0] == "neon_taxi" else d.cores[int(q[5])]
		por[q[0]].append([Mundo.giro(q[4], Vector3(q[1], q[2], q[3])), Color(c[0], c[1], c[2])])
	for n in por:
		_grupos(n, por[n], 125.0, true)
	var ql := QuadMesh.new()
	ql.size = Vector2(2.6, 5.0)
	ql.center_offset = Vector3(0, 2.5, 0)
	ql.subdivide_depth = 4
	var mv := ShaderMaterial.new()
	mv.shader = load("res://shaders/vapor.gdshader")
	mv.set_shader_parameter("t_ruido", Materiais.tex("ruido"))
	ql.material = mv
	for i in d.vapor.size():
		var q: Array = d.vapor[i]
		var n := MeshInstance3D.new()
		n.mesh = ql
		n.position = Vector3(q[0], q[1], q[2])
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		n.visibility_range_end = 80.0
		n.custom_aabb = AABB(Vector3(-2.5, 0, -2.5), Vector3(5, 5.5, 5))
		n.set_instance_shader_parameter("cor", [Color(1.0, 0.35, 0.62), Color(0.35, 0.75, 1.0), Color(1.0, 0.62, 0.30)][i % 3])
		_perto.add_child(n)


## O bairro visto do Festival ou da Vila: tudo costurado numa malha só, um desenho por material.
func _monta_longe() -> void:
	var st := {}
	for q in d.pecas:
		var p := mundo.peca(q[0])
		var t := Mundo.giro(q[4], Vector3(q[1], q[2], q[3]))
		for i in p.malha.get_surface_count():
			var nome: String = p.nomes[i]
			if not (nome.begins_with("fachada_") or nome in ["neon_letreiros", "neon_tubo", "painel_led", "vitrine"]):
				continue # o concreto sai da malha de colisão, cinco vezes mais leve
			if not st.has(nome):
				st[nome] = SurfaceTool.new()
				st[nome].begin(Mesh.PRIMITIVE_TRIANGLES)
			st[nome].append_from(p.malha, i, t)
		if p.forma:
			if not st.has("concreto"):
				st.concreto = SurfaceTool.new()
				st.concreto.begin(Mesh.PRIMITIVE_TRIANGLES)
			var f: PackedVector3Array = (p.forma as ConcavePolygonShape3D).get_faces()
			for k in range(0, f.size(), 3):
				if minf(f[k].y, minf(f[k + 1].y, f[k + 2].y)) < -0.1 or (f[k + 1] - f[k]).cross(f[k + 2] - f[k]).length() < 1.2:
					continue
				var no := (t.basis * (f[k + 2] - f[k]).cross(f[k + 1] - f[k])).normalized()
				for j in 3:
					st.concreto.set_normal(no)
					st.concreto.set_uv(Vector2(f[k + j].x + f[k + j].z, f[k + j].y) * 0.3)
					st.concreto.add_vertex(t * (f[k + j] - f[k].direction_to(f[k + 1]).cross(f[k].direction_to(f[k + 2])).normalized() * -0.04))
	var am := ArrayMesh.new()
	for nome in st:
		st[nome].set_material(Materiais.pega(nome))
		st[nome].commit(am)
	_longe = MeshInstance3D.new()
	_longe.mesh = am
	_longe.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_longe)


func _horizonte() -> void:
	var m := MeshInstance3D.new()
	m.mesh = mundo.peca("neon_horizonte").malha
	m.position = CENTRO
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(m)


func _povo() -> void:
	var r := RandomNumberGenerator.new()
	r.seed = 21
	var l := []
	for g in d.gente:
		l.append({t = Pessoa.PUBLICO[r.randi() % Pessoa.PUBLICO.size()], x = Transform3D(Basis(Vector3.UP, g[3]).scaled(Vector3.ONE * g[4]), Vector3(g[1], g[5], g[2])), a = int(g[0]), f = r.randf()})
	_gente = Multidao.new()
	_vida.add_child(_gente)
	_gente.monta(l, 21)
	_andantes = Andantes.new()
	_vida.add_child(_andantes)
	_andantes.monta(d.caminhos, 3, 33, 85.0)


# ------------------------------------------------------------------ trânsito

func _curva(pts: Array, y: float) -> Dictionary:
	# cantos arredondados, para o carro virar em vez de girar no lugar
	var r := PackedVector3Array()
	var n := pts.size()
	for i in n:
		var a := Vector3(pts[(i + n - 1) % n][0], y, pts[(i + n - 1) % n][1])
		var b := Vector3(pts[i][0], y, pts[i][1])
		var c := Vector3(pts[(i + 1) % n][0], y, pts[(i + 1) % n][1])
		var raio := minf(5.5, minf(a.distance_to(b), b.distance_to(c)) * 0.48)
		var p0 := b + (a - b).normalized() * raio
		var p1 := b + (c - b).normalized() * raio
		for k in 7:
			var f := k / 6.0
			r.append(p0.lerp(b, f).lerp(b.lerp(p1, f), f))
	var s := PackedFloat32Array([0.0])
	for i in r.size():
		s.append(s[i] + r[i].distance_to(r[(i + 1) % r.size()]))
	return {p = r, s = s, total = s[s.size() - 1], paradas = [], carros = []}


static func _em(rota: Dictionary, s: float) -> Transform3D:
	s = fposmod(s, rota.total)
	var i: int = clampi(rota.s.bsearch(s) - 1, 0, rota.p.size() - 1)
	var a: Vector3 = rota.p[i]
	var b: Vector3 = rota.p[(i + 1) % rota.p.size()]
	var dir := (b - a).normalized()
	return Transform3D(Basis.looking_at(dir), a.lerp(b, (s - rota.s[i]) / maxf(rota.s[i + 1] - rota.s[i], 0.001)))


## Distância até o cruzamento com semáforo mais próximo.
static func _no_perto(p: Vector3) -> float:
	var r := 1e9
	for no in [Vector2.ZERO, Vector2(1, 0), Vector2(-1, 0), Vector2(0, 1), Vector2(0, -1)]:
		r = minf(r, Vector2(p.x - CENTRO.x, p.z - CENTRO.z).distance_to(no * 113.0))
	return r


func _transito() -> void:
	var r := RandomNumberGenerator.new()
	r.seed = 5
	for t in d.trafego:
		_rotas.append(_curva(t, 0.0))
	_rotas.append(_curva(d.via_elevada, 9.22))
	# onde duas rotas se cruzam há um semáforo: a de número menor abre primeiro
	var passa := {} # por quais cruzamentos cada rota passa
	for i in 4:
		var s := 0.0
		while s < _rotas[i].total:
			var p := _em(_rotas[i], s).origin
			var no := (Vector3(p.x - CENTRO.x, 0, p.z - CENTRO.z) / 113.0).round()
			if p.distance_to(CENTRO + no * 113.0) < 12.0:
				passa[[i, no]] = true
			s += 1.0
	for i in 4:
		for j in 4:
			if i == j:
				continue
			var s := 0.0
			var antes := false
			while s < _rotas[i].total:
				var p := _em(_rotas[i], s).origin
				var no := (Vector3(p.x - CENTRO.x, 0, p.z - CENTRO.z) / 113.0).round()
				var c := CENTRO + no * 113.0
				var perto := false
				if minf(i, j) < 2 and (i > 1 or j > 1 or no == Vector3.ZERO):
					perto = passa.has([j, no]) and p.distance_to(c) < (11.5 if no == Vector3.ZERO else 10.0)
				if perto and not antes:
					_rotas[i].paradas.append({s = s, fase = 0 if i < j else 1, atraso = (no.x * 3.0 + no.z * 5.0)})
				antes = perto
				s += 0.5
	var mf := QuadMesh.new()
	mf.size = Vector2(3.4, 9.0)
	mf.orientation = PlaneMesh.FACE_Y
	var sm := ShaderMaterial.new()
	sm.shader = load("res://shaders/facho_chao.gdshader")
	mf.material = sm
	for i in _rotas.size():
		var ro := _rotas[i]
		var n := [8, 7, 8, 7, 9][i] as int
		for k in n:
			var tipo: String = ["neon_carro", "neon_taxi", "neon_carro", "neon_furgao", "neon_carro"][(k + i) % 5]
			var p := mundo.peca(tipo)
			var no := Node3D.new()
			no.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON
			_vida.add_child(no)
			for ma: Mesh in [p.malha]:
				var m := MeshInstance3D.new()
				m.mesh = ma
				m.rotation.y = PI # a peça tem a frente em +Z; quem anda aponta para -Z
				m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				m.visibility_range_end = 150.0
				var c: Array = AMARELO if tipo == "neon_taxi" else d.cores[r.randi() % d.cores.size()]
				m.set_instance_shader_parameter("cor", Color(c[0], c[1], c[2]))
				no.add_child(m)
			var f := MeshInstance3D.new()
			f.mesh = mf
			f.position = Vector3(0, 0.03, -float(p.dados.pontos.tamanho[2]) * 0.5 - 4.3)
			f.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			f.visibility_range_end = 90.0
			no.add_child(f)
			var ca := {no = no, s = ro.total * (k + r.randf_range(-0.2, 0.2)) / n, v = 7.0, vmax = r.randf_range(8.0, 11.0) * (1.6 if i == 4 else 1.0), tam = p.dados.pontos.tamanho}
			while i < 4 and _no_perto(_em(ro, ca.s).origin) < 16.0: # ninguém nasce no meio de um cruzamento
				ca.s = fposmod(ca.s + 3.0, ro.total)
			ro.carros.append(ca)
			_carros.append(ca)
		ro.carros.sort_custom(func(a, b): return a.s < b.s)
	for i in 5:
		var b := AnimatableBody3D.new()
		b.sync_to_physics = false
		var c := CollisionShape3D.new()
		var f := BoxShape3D.new()
		f.size = Vector3(1.8, 1.5, 4.4)
		c.shape = f
		c.position.y = 0.78
		b.add_child(c)
		b.position = Vector3(CENTRO.x + i * 4.0, -80.0, CENTRO.z)
		add_child(b)
		_blocos.append(b)


func _verde(p: Dictionary) -> bool:
	var t := fposmod(_tempo + p.atraso, CICLO) / CICLO
	return t < 0.31 if p.fase == 0 else (t > 0.5 and t < 0.81) # sobra tempo para o cruzamento esvaziar


func _anda_carros(dt: float) -> void:
	for ro in _rotas:
		var n: int = ro.carros.size()
		for k in n:
			var c: Dictionary = ro.carros[k]
			var f: Dictionary = ro.carros[(k + 1) % n]
			var livre: float = fposmod(f.s - c.s, ro.total) - (f.tam[2] + c.tam[2]) * 0.5 - 1.8
			for p in ro.paradas:
				var falta: float = fposmod(p.s - c.s, ro.total) - c.tam[2] * 0.5 - 1.0
				if falta > -0.5 and falta < livre and not _verde(p) and falta > c.v * c.v * 0.07 - 0.8:
					livre = falta
			var alvo := minf(c.vmax, sqrt(maxf(livre, 0.0) * 5.0))
			c.v = move_toward(c.v, alvo, dt * (3.0 if alvo > c.v else 9.0))
			c.s = fposmod(c.s + c.v * dt, ro.total)
			# dois eixos na pista dão a direção certa nas curvas
			var a := _em(ro, c.s + 1.2)
			var b := _em(ro, c.s - 1.2)
			c.no.transform = Transform3D(Basis.looking_at((a.origin - b.origin).normalized()), (a.origin + b.origin) * 0.5)


# ------------------------------------------------------------------ monotrilho

func _monotrilho() -> void:
	_linha = PackedVector3Array() # no chão: a altura da via já está nas peças do trem
	for q in d.trem:
		_linha.append(Vector3(q[0], 0.0, q[1]))
	_linha_s = PackedFloat32Array([0.0])
	for i in _linha.size():
		_linha_s.append(_linha_s[i] + _linha[i].distance_to(_linha[(i + 1) % _linha.size()]))
	var ro := {p = _linha, s = _linha_s, total = _linha_s[_linha_s.size() - 1]}
	var melhor := 1e9
	for k in int(ro.total):
		var e := _em(ro, k).origin.distance_to(CENTRO + Vector3(62, 0, 0))
		if e < melhor:
			melhor = e
			_estacao = k
	_trem_s = _estacao - 60.0
	for i in 3:
		var b := AnimatableBody3D.new()
		b.sync_to_physics = false
		b.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON
		_veste(b, "neon_trem", Transform3D.IDENTITY)
		# o bico é preso na ponta do vagão, sem vão; ele olha para -X da peça
		if i == 0:
			_veste(b, "neon_frente_trem", Transform3D(Basis(Vector3.UP, PI), Vector3(MEIO_VAGAO, 0, 0)))
		elif i == 2:
			_veste(b, "neon_frente_trem", Transform3D(Basis(), Vector3(-MEIO_VAGAO, 0, 0)))
		add_child(b)
		_trem.append({no = b, i = i})
	# sanfona: um tambor escuro na junção fecha o vão também nas curvas
	var cil := CylinderMesh.new()
	cil.top_radius = 1.16
	cil.bottom_radius = 1.16
	cil.height = 2.7
	cil.radial_segments = 18
	cil.rings = 1
	cil.material = Materiais.pega("plastico_escuro")
	for i in 2:
		var m := MeshInstance3D.new()
		m.mesh = cil
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		m.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON
		add_child(m)
		_sanfonas.append(m)
	var cx: AABB = mundo.peca("neon_trem").malha.get_aabb()
	_alto_trem = cx.end.y - 1.52
	_poe_trem(ro)


func _veste(b: Node3D, nome: String, t: Transform3D) -> void:
	var p := mundo.peca(nome)
	for ma: Mesh in [p.malha, p.detalhe]:
		if ma == null:
			continue
		var m := MeshInstance3D.new()
		m.mesh = ma
		m.transform = t
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		b.add_child(m)
	if p.forma:
		var c := CollisionShape3D.new()
		c.shape = p.forma
		c.transform = t
		b.add_child(c)


func _poe_trem(ro: Dictionary) -> void:
	for t in _trem:
		var s: float = _trem_s - (t.i - 1.0) * VAGAO
		var a := _em(ro, s + 3.6).origin
		var b := _em(ro, s - 3.6).origin
		var x := (a - b).normalized()
		t.no.transform = Transform3D(Basis(x, Vector3.UP, x.cross(Vector3.UP)), (a + b) * 0.5)
	for i in 2:
		var a: Vector3 = _trem[i].no.transform * Vector3(-MEIO_VAGAO, _alto_trem, 0)
		var b: Vector3 = _trem[i + 1].no.transform * Vector3(MEIO_VAGAO, _alto_trem, 0)
		_sanfonas[i].position = (a + b) * 0.5


func _anda_trem(dt: float) -> void:
	var total := _linha_s[_linha_s.size() - 1]
	if _parada > 0.0:
		_parada -= dt
	else:
		var falta := fposmod(_estacao - _trem_s, total)
		if falta < 0.15 and _trem_v < 1.0:
			_parada = 6.0
			_trem_v = 0.0
			_trem_s += 0.2
		else:
			var alvo := minf(14.0, maxf(0.5, sqrt(falta * 2.4)))
			_trem_v = move_toward(_trem_v, alvo, dt * (1.6 if alvo > _trem_v else 5.0))
	_trem_s = fposmod(_trem_s + _trem_v * dt, total)
	_poe_trem({p = _linha, s = _linha_s, total = total})


# ------------------------------------------------------------------ quadro a quadro

static func distancia(p: Vector3) -> float:
	return Vector2(maxf(absf(p.x - CENTRO.x) - MEIA, 0.0), maxf(absf(p.z - CENTRO.z) - MEIA, 0.0)).length()


func atualiza(cam: Vector3, dt: float) -> void:
	var dist := distancia(cam)
	peso = smoothstep(75.0, 8.0, dist)
	if dentro != (dist < (62.0 if dentro else 55.0)):
		mostra(not dentro)
	if not dentro:
		return
	_tempo += dt
	_gente.atualiza(cam)
	_andantes.atualiza(cam, dt, Festival.volta)


## Peças móveis andam no passo da física, para o choque com o drone ser justo.
func fisica(p: Vector3, dt: float) -> void:
	if not dentro:
		return
	_anda_carros(dt)
	_anda_trem(dt)
	var perto := []
	for c in _carros:
		var e: float = c.no.position.distance_squared_to(p)
		if e < 900.0:
			perto.append([e, c])
	perto.sort_custom(func(a, b): return a[0] < b[0])
	for i in _blocos.size():
		if i < perto.size():
			_blocos[i].transform = perto[i][1].no.transform
		elif _blocos[i].position.y > -50.0:
			_blocos[i].position.y = -80.0


## As lâmpadas coloridas mais próximas da câmera: [[posição, cor, energia]].
func lampadas(cam: Vector3, quantas: int) -> Array:
	var l := []
	var c := Vector2i(floori(cam.x / 24.0), floori(cam.z / 24.0))
	for i in range(-1, 2):
		for j in range(-1, 2):
			for q in _lam.get(c + Vector2i(i, j), []):
				var e: float = (q[0] as Vector3).distance_squared_to(cam)
				if e < 484.0:
					l.append([e, q])
	l.sort_custom(func(a, b): return a[0] < b[0])
	return l.slice(0, quantas).map(func(a): return a[1])
