class_name Multidao
extends Node3D
## Muita gente com pouco custo. Há quatro malhas por tipo de pessoa, da detalhada à de 118 triângulos.
## O processador só separa quem está por perto (com folga); a placa de vídeo decide, pessoa por pessoa, qual malha aparece.

const LADO := 5.0
const PASSO := 0.5      ## a separação é refeita quando a câmera anda isto
const FOLGA := 0.8      ## metros além da faixa que cada nível já deixa pronto
const N := 20           ## números por pessoa no buffer
const MALHA := [0, 1, 2, 4] ## nível -> malha em Pessoa (a 3 é o telefone)
const CAMISAS := [Color(0.85, 0.84, 0.80), Color(0.10, 0.11, 0.13), Color(0.72, 0.10, 0.09), Color(0.95, 0.62, 0.12), Color(0.12, 0.28, 0.58), Color(0.10, 0.42, 0.32), Color(0.86, 0.30, 0.42), Color(0.42, 0.20, 0.52),
	Color(0.30, 0.55, 0.72), Color(0.45, 0.47, 0.50), Color(0.93, 0.80, 0.52), Color(0.28, 0.30, 0.16)]
const CALCAS := [Color(0.19, 0.26, 0.39), Color(0.10, 0.13, 0.20), Color(0.06, 0.06, 0.07), Color(0.36, 0.44, 0.55), Color(0.52, 0.44, 0.32), Color(0.26, 0.27, 0.29)]

static var _malhas := {}  ## tipo -> malhas com materiais próprios; valem para todos os grupos
static var _so_sombra := {}
static var _raios := [4.0, 10.0, 25.0]

var total := 0
var alcance := 230.0    ## além disso ninguém aparece
var _cel := {}          ## Vector2i -> {c: centro, d: {tipo: PackedFloat32Array}}
var _mm := []           ## nível -> tipo -> {mm, no, cheio}
var _quem := [{}, {}, {}, {}] ## nível -> pedaços que estão nele agora
var _antes := Transform3D(Basis(), Vector3.INF)


## pessoas: [{t: tipo, x: Transform3D, a: animação, f: fase}] ; cores são sorteadas aqui.
func monta(pessoas: Array, semente := 7, sombra := false) -> void:
	# o motor "desliza" cada item de uma posição para outra entre dois passos da física; aqui isso embaralhava as pessoas por um quadro
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	var r := RandomNumberGenerator.new()
	r.seed = semente
	var caixa := AABB()
	var tipos := {}
	var fones := {}
	var pes := PackedFloat32Array()
	for p in pessoas:
		var x: Transform3D = p.x
		var ch := Vector2i(floori(x.origin.x / LADO), floori(x.origin.z / LADO))
		if not _cel.has(ch):
			_cel[ch] = {c = Vector3((ch.x + 0.5) * LADO, x.origin.y + 1.0, (ch.y + 0.5) * LADO), d = {}}
		var c1: Color = p.get("cima", CAMISAS[r.randi() % CAMISAS.size()])
		var c2: Color = p.get("baixo", CALCAS[r.randi() % CALCAS.size()])
		var v := r.randf_range(0.82, 1.12)
		c1 = (c1 * v).srgb_to_linear()
		c2 = (c2 * r.randf_range(0.85, 1.15)).srgb_to_linear()
		var b := x.basis
		var o := x.origin
		if not _cel[ch].d.has(p.t):
			_cel[ch].d[p.t] = PackedFloat32Array()
		# a cor do tecido claro já vem com 0,6 a 0,8 de brilho: compensa aqui
		var eu := PackedFloat32Array([b.x.x, b.y.x, b.z.x, o.x, b.x.y, b.y.y, b.z.y, o.y, b.x.z, b.y.z, b.z.z, o.z,
			c2.r * 2.2, c2.g * 2.2, c2.b * 2.2, r.randf_range(0.88, 1.08), c1.r * 1.6, c1.g * 1.6, c1.b * 1.6, p.a + clampf(p.f, 0.0, 0.998)])
		_cel[ch].d[p.t].append_array(eu)
		pes.append_array(eu.slice(0, 12))
		tipos[p.t] = tipos.get(p.t, 0) + 1
		if p.a in Pessoa.COM_FONE:
			if not fones.has(p.t):
				fones[p.t] = PackedFloat32Array()
			fones[p.t].append_array(eu)
		caixa = AABB(o, Vector3.ZERO) if total == 0 else caixa.expand(o)
		total += 1
	caixa = caixa.grow(2.0)
	for t in tipos:
		if not _malhas.has(t):
			_malhas[t] = MALHA.map(func(i): return Pessoa.copia(t, i))
	for n in 4:
		var linha := {}
		for t in tipos:
			var no := _no(_malhas[t][n], caixa)
			no.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			no.visible = false
			linha[t] = {mm = no.multimesh, no = no, cheio = 0}
		_mm.append(linha)
	for t in fones:
		var no := _no(Pessoa.pega(t).malhas[3], caixa)
		@warning_ignore("integer_division")
		no.multimesh.instance_count = fones[t].size() / N
		no.multimesh.buffer = fones[t]
		no.visibility_range_end = 60.0
		no.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_lanternas(t, fones[t], caixa)
	if sombra: # a sombra sai da malha mais leve: ninguém nota a diferença no chão
		for t in tipos:
			var tudo := PackedFloat32Array()
			for ch in _cel:
				tudo.append_array(_cel[ch].d.get(t, PackedFloat32Array()))
			var no := _no(_malha_sombra(t), caixa)
			@warning_ignore("integer_division")
			no.multimesh.instance_count = tudo.size() / N
			no.multimesh.buffer = tudo
			no.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	else:
		_manchas(pes, caixa)
	_acerta_faixas()


## Malha só para projetar sombra: a mais leve, até 45 m da câmera.
static func _malha_sombra(t: String) -> Mesh:
	if not _so_sombra.has(t):
		_so_sombra[t] = Pessoa.copia(t, 4)
		(_so_sombra[t].surface_get_material(0) as ShaderMaterial).set_shader_parameter("faixa", Vector2(-1.0, 45.0))
	return _so_sombra[t]


## Um clarão por telefone aceso, preso à mão de quem segura.
func _lanternas(t: String, dados: PackedFloat32Array, caixa: AABB) -> void:
	var acesos := PackedFloat32Array()
	for k in range(0, dados.size(), N):
		if int(dados[k + N - 1]) != Pessoa.CELULAR:
			acesos.append_array(dados.slice(k, k + N))
	if acesos.is_empty():
		return
	var p := Pessoa.pega(t)
	var a: Array = p.malhas[3].surface_get_arrays(0)
	var meio := Vector3.ZERO
	for v: Vector3 in a[Mesh.ARRAY_VERTEX]:
		meio += v / a[Mesh.ARRAY_VERTEX].size()
	var q := QuadMesh.new()
	q.size = Vector2.ONE * 2.0
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/pessoa_luz.gdshader")
	m.set_shader_parameter("t_ossos", p.ossos)
	m.set_shader_parameter("quadros", float(p.info.quadros))
	m.set_shader_parameter("ponto", meio)
	m.set_shader_parameter("osso_mao", int(a[Mesh.ARRAY_CUSTOM0][0]))
	q.material = m
	var no := _no(q, caixa)
	@warning_ignore("integer_division")
	no.multimesh.instance_count = acesos.size() / N
	no.multimesh.buffer = acesos
	no.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _no(malha: Mesh, caixa: AABB) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.use_custom_data = true
	mm.mesh = malha
	var no := MultiMeshInstance3D.new()
	no.multimesh = mm
	no.custom_aabb = caixa
	no.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	add_child(no)
	return no


func _manchas(pes: PackedFloat32Array, caixa: AABB) -> void:
	var q := QuadMesh.new()
	q.size = Vector2.ONE
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/pessoa_sombra.gdshader")
	q.material = m
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = q
	mm.instance_count = total
	mm.buffer = pes
	var no := MultiMeshInstance3D.new()
	no.multimesh = mm
	no.custom_aabb = caixa
	no.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(no)


## Separa quem cada nível precisa ter pronto. Longe, por pedaços de 5 m; perto, pessoa por pessoa, porque ali cada uma custa caro.
func atualiza(cam: Vector3, forca := false) -> void:
	if not visible:
		return
	var v := get_viewport().get_camera_3d()
	var b := v.global_basis if v else Basis.IDENTITY
	if not forca and cam.distance_squared_to(_antes.origin) < PASSO * PASSO and b.z.dot(_antes.basis.z) > 0.9985:
		return
	_antes = Transform3D(b, cam)
	var planos: Array[Plane] = v.get_frustum() if v else ([] as Array[Plane])
	var quer := [{}, {}, {}, {}]
	var lim0: float = _raios[0] * 1.1 + FOLGA
	var lim1: float = _raios[1] * 1.1 + FOLGA
	var min1: float = _raios[0] * 0.9 - FOLGA
	var junto0 := {}
	var junto1 := {}
	for ch in _cel:
		var c: Vector3 = _cel[ch].c
		var d := cam.distance_to(c)
		if d > alcance:
			continue
		var fora := false
		for p in planos:
			if p.distance_to(c) > 5.0 + d * 0.08: # folga para giros rápidos entre duas escolhas
				fora = true
				break
		if fora:
			continue
		# cada pessoa varia 10% na própria distância de troca; o pedaço tem 3,6 m do centro ao canto
		var de := (d - 3.6) * 0.9 - FOLGA
		var ate := (d + 3.6) * 1.1 + FOLGA
		if ate >= _raios[1] and de <= _raios[2]:
			quer[2][ch] = true
		if ate >= _raios[2]:
			quer[3][ch] = true
		if d - 3.6 > lim1:
			continue
		for t in _cel[ch].d:
			var l: PackedFloat32Array = _cel[ch].d[t]
			for k in range(0, l.size(), N):
				var q := Vector3(l[k + 3], l[k + 7] + 1.0, l[k + 11])
				var e := cam.distance_to(q)
				if e > lim1:
					continue
				fora = false
				for p in planos:
					if p.distance_to(q) > 1.6 + e * 0.08:
						fora = true
						break
				if fora:
					continue
				var eu := l.slice(k, k + N)
				if e <= lim0:
					if not junto0.has(t):
						junto0[t] = PackedFloat32Array()
					junto0[t].append_array(eu)
				if e >= min1:
					if not junto1.has(t):
						junto1[t] = PackedFloat32Array()
					junto1[t].append_array(eu)
	for t in _mm[0]:
		_enche(_mm[0][t], junto0.get(t, PackedFloat32Array()))
		_enche(_mm[1][t], junto1.get(t, PackedFloat32Array()))
	for n in [2, 3]:
		if quer[n].size() == _quem[n].size() and quer[n].has_all(_quem[n].keys()) and not forca:
			continue
		_quem[n] = quer[n]
		var junto := {}
		for t in _mm[n]:
			junto[t] = PackedFloat32Array()
		for ch in quer[n]:
			var d: Dictionary = _cel[ch].d
			for t in d:
				junto[t].append_array(d[t])
		for t in junto:
			_enche(_mm[n][t], junto[t])


## O tamanho reservado só cresce: refazer a reserva no meio do voo custa caro para a placa de vídeo.
func _enche(g: Dictionary, dados: PackedFloat32Array) -> void:
	var mm: MultiMesh = g.mm
	@warning_ignore("integer_division")
	var q := dados.size() / N
	g.no.visible = q > 0
	if q == 0:
		return
	if q > g.cheio:
		g.cheio = q + 8 + q / 4
		mm.instance_count = g.cheio
	dados.resize(g.cheio * N)
	mm.buffer = dados
	mm.visible_instance_count = q


## Quanto mais leve o modo gráfico, mais cedo as pessoas simplificam.
func qualidade(nivel: int) -> void:
	_raios = [[2.0, 6.0, 16.0], [2.6, 7.5, 19.0], [3.2, 9.0, 24.0], [6.0, 16.0, 40.0]][nivel]
	_acerta_faixas()
	if _antes.origin != Vector3.INF:
		atualiza(_antes.origin, true)


static func _acerta_faixas() -> void:
	for t in _malhas:
		for n in 4:
			var m: Mesh = _malhas[t][n]
			for i in m.get_surface_count():
				(m.surface_get_material(i) as ShaderMaterial).set_shader_parameter("faixa", Vector2(_raios[n - 1] if n > 0 else -1.0, _raios[n] if n < 3 else 1e6))
