class_name Porto
extends Node3D
## Porto Azul: cais, pátio de contêineres, navio, mercado do peixe, farol, píer e praia. Planta em porto.json (arte/porto_mapa.py).
## Árvores, postes e bancos entram nas listas do mundo; aqui ficam o chão, as peças do bairro, o que se mexe e a gente.

const AREA := Rect2(44, 178, 388, 264)
const NOMES := {"porto_portico": "Bem-vindo ao Porto Azul", "porto_mercado": "Pelo Mercado do Peixe", "porto_armazem": "Por dentro do armazém", "porto_tunel": "Pelo túnel de contêineres",
	"porto_guindaste": "Por baixo do guindaste", "porto_rtg": "Pelo pórtico do pátio", "porto_navio": "Por dentro do navio", "porto_farol": "Pelo arco do farol", "porto_pier": "Por baixo do píer"}
const LADO := 12.19    ## comprimento, altura e largura do contêiner
const ALTO := 2.59
const VIGA := 30.6     ## altura da viga dos guindastes sobre o cais
## O vaivém do guindaste: [segundo, quanto do caminho até o navio, quanto da subida]
const CICLO := [[0.0, 0.0, 0.0], [3.0, 0.0, 0.0], [13.0, 0.0, 1.0], [20.0, 1.0, 1.0], [29.0, 1.0, 0.0], [33.0, 1.0, 0.0], [42.0, 1.0, 1.0], [49.0, 0.0, 1.0], [59.0, 0.0, 0.0]]
const V_CARRETA := 6.0
const V_REBOCADOR := 3.2

var mundo: Mundo
var d: Dictionary
var dentro := false
var maquinas := true   ## falso só nos testes: guindastes, carretas e rebocador parados
var _vida: Node3D
var _gente: Multidao
var _andantes: Andantes
var _capim_mat: ShaderMaterial
var _barcos: Array[Node3D] = []
var _guindastes: Array[Dictionary] = []
var _carretas: Array[Dictionary] = []
var _volta: PackedVector3Array
var _volta_s: PackedFloat32Array
var _rebocador: AnimatableBody3D
var _rota: PackedVector3Array
var _rota_s: PackedFloat32Array
var _s_reb := 0.0
var _t := 0.0
var _farol: Node3D
var _feixe: Array[MeshInstance3D] = []
var _buzina: AudioStreamPlayer3D
var _t_buzina := 25.0
var _t_gaivota := 4.0


## Antes de o mundo ser erguido: põe as árvores, postes e bancos do Porto nas listas gerais.
func junta(m: Mundo) -> void:
	mundo = m
	d = JSON.parse_string(FileAccess.get_file_as_string("res://modelos/porto.json"))
	for k in ["arvores", "longe", "postes", "bancos"]:
		m.d[k].append_array(d[k])


func monta() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_chao()
	mundo.pai = self
	for q in d.pecas:
		var tinta := Color(0.03, 0.22, 0.42)
		if q[0] == "porto_armazem":
			tinta = {167: Color(0.03, 0.27, 0.22), 187: Color(0.42, 0.06, 0.04), 206: Color(0.05, 0.16, 0.38)}.get(int(q[1]), tinta)
		var alc := 900.0 if q[0] == "porto_farol" else (150.0 if q[0] == "porto_pier" else 420.0)
		mundo.poe(q[0], Mundo.giro(q[4], Vector3(q[1], q[2], q[3])), Color.WHITE, tinta).visibility_range_end = alc
	await mundo._passo(0.965, "Descarregando contêineres no Porto")
	_faixas()
	_guindastes_fixos()
	mundo.poe("porto_navio", Mundo.giro(90, Vector3(d.navio[0], mundo.d.agua, d.navio[1]))).visibility_range_end = 1400.0
	_conteineres()
	_cais()
	_miudezas()
	_ao_longe()
	mundo.pai = mundo
	await mundo._passo(0.972, "Soltando as gaivotas")
	_vida = Node3D.new()
	add_child(_vida)
	_povo()
	_atracados()
	_monta_cargas()
	_monta_carretas()
	_monta_rebocador()
	_gaivotas()
	_monta_farol()
	Sons.no_espaco(self, "mar", Vector3(96, 0, 306), 18.0, 210.0, "Ambiente")
	Sons.no_espaco(self, "mar", Vector3(236, 0, 408), 11.0, 120.0, "Ambiente")
	_buzina = AudioStreamPlayer3D.new()
	_buzina.stream = Sons.fluxo("buzina")
	_buzina.bus = "Efeitos"
	_buzina.unit_size = 24.0
	_buzina.max_distance = 600.0
	_buzina.position = Vector3(d.navio[0] + 55.0, 28, d.navio[1])
	add_child(_buzina)
	mostra(false)


func mostra(sim: bool) -> void:
	dentro = sim
	_vida.visible = sim


static func distancia(p: Vector3) -> float:
	var c := AREA.get_center()
	return Vector2(maxf(absf(p.x - c.x) - AREA.size.x * 0.5, 0.0), maxf(absf(p.z - c.y) - AREA.size.y * 0.5, 0.0)).length()


# ------------------------------------------------------------------ montagem

func area() -> Vector4:
	return Vector4(d.area[0], d.area[1], d.area[2], d.area[3])


func _chao() -> void:
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/chao.gdshader")
	for n in ["cor", "normal", "orm"]:
		mat.set_shader_parameter("t_" + n, load("res://texturas/chao_%s.webp" % n))
	mat.set_shader_parameter("t_mapa", Materiais.tex("porto_mapa"))
	mat.set_shader_parameter("t_luz", Materiais.tex("porto_luz"))
	mat.set_shader_parameter("t_ruido", Materiais.tex("ruido"))
	mat.set_shader_parameter("area", area())
	mat.set_shader_parameter("camada_r", 5) # no lugar das pedras de rua: concreto do cais e asfalto gasto
	mat.set_shader_parameter("camada_g", 6)
	mat.set_shader_parameter("tom_areia", Vector3(1.55, 1.42, 1.18))
	mat.set_shader_parameter("fundo", Vector3(0.035, 0.115, 0.115))
	var cena: Node = (load("res://modelos/porto_chao.glb") as PackedScene).instantiate()
	for m: MeshInstance3D in cena.find_children("*", "MeshInstance3D", true, false):
		var n := MeshInstance3D.new()
		n.mesh = m.mesh
		n.transform = m.transform
		n.material_override = mat
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(n)
		mundo._forma(m.mesh.create_trimesh_shape(), m.transform)
	cena.free()


func capim() -> ShaderMaterial:
	if not _capim_mat:
		_capim_mat = Materiais._sh("capim", {t_ruido = Materiais.tex("ruido"), t_luz = Materiais.tex("porto_luz"), area = area()})
	return _capim_mat


func _faixas() -> void:
	var m := MeshInstance3D.new()
	m.mesh = mundo.peca("porto_faixas").malha
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(m)


## Cópias iguais em blocos de 40 m: cada bloco some sozinho quando fica longe.
func _grupos(nome: String, ts: Array, alcance: float, sombra := true, tinta := Color.WHITE) -> void:
	var p := mundo.peca(nome)
	var g := {}
	for t: Transform3D in ts:
		var ch := Vector2i(floori(t.origin.x / 40.0), floori(t.origin.z / 40.0))
		if not g.has(ch):
			g[ch] = []
		g[ch].append(t)
		if p.forma:
			mundo._forma(p.forma, t)
	for ch in g:
		var n := mundo.multi(p.malha, g[ch])
		n.visibility_range_end = alcance
		n.set_instance_shader_parameter("cor_tinta", tinta)
		if not sombra:
			n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _guindastes_fixos() -> void:
	for q in d.guindastes:
		var base := Vector3(q[0], d.cais, d.zg)
		mundo.poe("porto_guindaste", Mundo.giro(0, base)).visibility_range_end = 1200.0
		var eixo := base + Vector3(0, VIGA, 10.0)
		var baixa: bool = q[1] == 1
		var l := Transform3D(Basis(Vector3.RIGHT, 0.0 if baixa else deg_to_rad(-80.0)), eixo)
		mundo.poe("porto_lanca", l).visibility_range_end = 1200.0
		if baixa:
			mundo.poe("porto_tirantes", Transform3D(Basis(), eixo)).visibility_range_end = 700.0


func _caixa_de(q: Array) -> Transform3D:
	return Mundo.giro(q[3], Vector3(q[0], q[1], q[2]))


func _pintura(q: Array) -> Color:
	var c: Array = d.cores[int(q[4])]
	return Color(c[0], c[1], c[2], q[5] + (fposmod(q[0] * 0.713 + q[1] * 1.37 + q[2] * 0.291, 0.96) if q[5] >= 0 else 0.0))


## De perto cada contêiner tem moldura, cantoneiras e trancas; de longe são cinco faces. A troca é por blocos de 40 m.
func _conteineres() -> void:
	var perto: Mesh = mundo.peca("porto_container").malha
	var longe: Mesh = mundo.peca("porto_container_longe").malha
	var g := {}
	for q in d.conteineres:
		var ch := Vector2i(floori(q[0] / 40.0), floori(q[2] / 40.0))
		if not g.has(ch):
			g[ch] = [[], []]
		g[ch][0].append(_caixa_de(q))
		g[ch][1].append(_pintura(q))
	for ch in g:
		var cx := AABB(g[ch][0][0].origin, Vector3.ZERO)
		for t: Transform3D in g[ch][0]:
			cx = cx.expand(t.origin)
		cx = cx.grow(LADO * 0.5)
		var troca := 38.0 + cx.size.length() * 0.35
		var a := mundo.multi(perto, g[ch][0], g[ch][1])
		a.visibility_range_end = troca
		var b := mundo.multi(longe, g[ch][0], g[ch][1])
		b.visibility_range_begin = troca
		b.visibility_range_end = 1300.0
		var so := mundo.multi(longe, g[ch][0], g[ch][1])
		for n: MultiMeshInstance3D in [a, b, so]:
			n.custom_aabb = cx
			n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY if n == so else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for q in d.blocos:
		var f := BoxShape3D.new()
		f.size = Vector3(q[3], q[4], q[5])
		mundo._forma(f, Transform3D(Basis(), Vector3(q[0], q[1], q[2])))


func _cais() -> void:
	_grupos("porto_muro", d.muros.map(func(q): return Transform3D(Basis(Vector3.UP, deg_to_rad(q[2])) * Basis().scaled(Vector3(q[3], 1, 1)), Vector3(q[0], d.cais, q[1]))), 420.0, false)
	_grupos("porto_tetrapode", d.tetra.map(func(q): return Transform3D(Basis.from_euler(Vector3(q[3], q[4], q[5])).scaled(Vector3.ONE * q[6]), Vector3(q[0], q[1], q[2]))), 300.0)
	_grupos("vale_pedras", d.pedras.map(func(q): return Mundo.giro(q[3], Vector3(q[0], q[1], q[2]), q[4])), 220.0, false)
	# o molhe é uma muralha só para o drone: os blocos soltos não têm corpo


func _miudezas() -> void:
	_grupos("porto_torre", d.torres.map(func(q): return Mundo.giro(0, Vector3(q[0], d.cais, q[1]))), 500.0)
	_grupos("porto_carreta", d.carretas.map(func(q): return Mundo.giro(q[2], Vector3(q[0], d.cais + 0.02, q[1]))), 260.0)
	_grupos("porto_caixas", d.caixas.map(func(q): return Mundo.giro(q[3], Vector3(q[0], q[1], q[2]))), 90.0, false)
	_grupos("porto_rede", d.redes.map(func(q): return Mundo.giro(q[3], Vector3(q[0], q[1], q[2]))), 90.0, false)
	for i in 4:
		var cor: Color = [Color(0.62, 0.05, 0.04), Color(0.03, 0.20, 0.50), Color(0.80, 0.42, 0.03), Color(0.03, 0.36, 0.30)][i]
		_grupos("porto_guarda_sol", d.sois.filter(func(q): return int(q[4]) == i).map(func(q): return Mundo.giro(q[3], Vector3(q[0], q[1], q[2]))), 200.0, true, cor)
	for q in d.carros:
		var c: Color = [Color(0.75, 0.76, 0.78), Color(0.42, 0.03, 0.03), Color(0.02, 0.02, 0.025), Color(0.03, 0.12, 0.35), Color(0.5, 0.5, 0.52), Color(0.60, 0.42, 0.08), Color(0.05, 0.2, 0.15), Color(0.72, 0.73, 0.75)][int(q[4])]
		var m := mundo.poe(q[0], Mundo.giro(q[3], Vector3(q[1], d.cais + 0.02, q[2])))
		m.set_instance_shader_parameter("cor", c)
		m.visibility_range_end = 200.0


## Outro navio do lado de fora da barra e um bem no horizonte, só para os olhos.
func _ao_longe() -> void:
	var malha: Mesh = mundo.peca("porto_navio").malha
	var carga := []
	var pinta := []
	for q in d.conteineres:
		if q[1] > 7.0 and absf(q[2] - d.navio[1]) < 12.0 and absf(q[0] - d.navio[0]) < 60.0:
			carga.append(Transform3D(Basis(), Vector3(-d.navio[0], -mundo.d.agua, -d.navio[1])) * _caixa_de(q))
			pinta.append(_pintura(q))
	for q in [[Vector3(-150, 0, 1010), 155.0], [Vector3(905, 0, 1420), -62.0]]:
		var n := Node3D.new()
		n.transform = Mundo.giro(q[1], q[0] + Vector3(0, mundo.d.agua, 0))
		add_child(n)
		var m := MeshInstance3D.new()
		m.mesh = malha
		m.transform = Mundo.giro(90, Vector3.ZERO)
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		n.add_child(m)
		mundo.pai = n
		mundo.multi(mundo.peca("porto_container_longe").malha, carga, pinta).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mundo.pai = self


func _povo() -> void:
	var r := RandomNumberGenerator.new()
	r.seed = 90
	var l := []
	for g in d.gente:
		l.append({t = Pessoa.PUBLICO[r.randi() % Pessoa.PUBLICO.size()], x = Transform3D(Basis(Vector3.UP, g[3]).scaled(Vector3.ONE * g[4]), Vector3(g[1], g[5], g[2])), a = int(g[0]), f = r.randf()})
	_gente = Multidao.new()
	_vida.add_child(_gente)
	_gente.monta(l, 90)
	_andantes = Andantes.new()
	_vida.add_child(_andantes)
	_andantes.monta(d.caminhos, 3, 92, 85.0)


# ------------------------------------------------------------------ barcos

func _atracados() -> void:
	mundo.pai = self
	var i := 0
	for q in d.barcos:
		var alto := 0.32 if q[0] in ["barco", "barco_cabine"] else 0.0
		var c := Color(q[4][0], q[4][1], q[4][2])
		var m := mundo.poe(q[0], Mundo.giro(q[3], Vector3(q[1], mundo.d.agua + alto, q[2])), Color(0.90, 0.88, 0.82), c)
		m.visibility_range_end = 300.0
		m.set_meta("base", m.transform)
		m.set_meta("fase", i * 1.7)
		_barcos.append(m)
		i += 1
	for q in d.boias:
		var m := mundo.poe("porto_boia", Mundo.giro(0, Vector3(q[0], mundo.d.agua, q[1])), Color.WHITE, Color(q[2][0], q[2][1], q[2][2]))
		m.visibility_range_end = 260.0
		m.set_meta("base", m.transform)
		m.set_meta("fase", i * 1.7)
		_barcos.append(m)
		i += 1
	mundo.pai = mundo


func _corpo(nome: String) -> AnimatableBody3D:
	var p := mundo.peca(nome)
	var b := AnimatableBody3D.new()
	b.sync_to_physics = false
	b.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON
	var m := MeshInstance3D.new()
	m.mesh = p.malha
	m.visibility_range_end = 420.0
	b.add_child(m)
	if p.forma:
		var c := CollisionShape3D.new()
		c.shape = p.forma
		b.add_child(c)
	_vida.add_child(b)
	return b


## Um contêiner preso a um corpo que se mexe.
func _leva(corpo: Node3D, pos: Vector3, giro: float, cor: int, marca: int) -> void:
	var c: Array = d.cores[cor]
	mundo.pai = corpo
	mundo.multi(mundo.peca("porto_container").malha, [Mundo.giro(giro, pos)], [Color(c[0], c[1], c[2], marca + 0.4)]).visibility_range_end = 420.0
	mundo.pai = mundo
	var f := CollisionShape3D.new()
	var x := BoxShape3D.new()
	x.size = Vector3(LADO, ALTO, 2.44)
	f.shape = x
	f.transform = Mundo.giro(giro, pos + Vector3(0, ALTO * 0.5, 0))
	corpo.add_child(f)


func _monta_rebocador() -> void:
	_rebocador = _corpo("porto_rebocador")
	var r: Array = d.rota
	for i in r.size():
		var q := []
		for k in 4:
			var z: Array = r[(i + k + r.size() - 1) % r.size()]
			q.append(Vector3(z[0], mundo.d.agua, z[1]))
		for k in 12:
			_rota.append((q[1] as Vector3).cubic_interpolate(q[2], q[0], q[3], k / 12.0))
	_rota_s = _acumula(_rota)
	var pl := PlaneMesh.new()
	pl.size = Vector2(26, 60)
	var e := MeshInstance3D.new()
	e.mesh = pl
	e.material_override = Materiais._sh("esteira", {t_ruido = Materiais.tex("ruido")})
	e.position = Vector3(0, 0.05, 27.0)
	e.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	e.visibility_range_end = 420.0
	_rebocador.add_child(e)
	_anda_barco(0.0)


static func _acumula(l: PackedVector3Array) -> PackedFloat32Array:
	var s := PackedFloat32Array([0.0])
	for i in l.size():
		s.append(s[i] + l[i].distance_to(l[(i + 1) % l.size()]))
	return s


static func _em(l: PackedVector3Array, ac: PackedFloat32Array, s: float) -> Vector3:
	s = fposmod(s, ac[ac.size() - 1])
	var i := clampi(ac.bsearch(s) - 1, 0, l.size() - 1)
	return l[i].lerp(l[(i + 1) % l.size()], (s - ac[i]) / maxf(ac[i + 1] - ac[i], 0.001))


func _anda_barco(dt: float) -> void:
	_s_reb += V_REBOCADOR * dt
	var a := _em(_rota, _rota_s, _s_reb + 5.0)
	var b := _em(_rota, _rota_s, _s_reb - 5.0)
	var bal := Basis(Vector3.RIGHT, 0.012 * sin(_t * 0.9) + 0.014) * Basis(Vector3.BACK, 0.020 * sin(_t * 0.7))
	_rebocador.transform = Transform3D(Basis.looking_at((a - b).normalized()) * bal, (a + b) * 0.5)


# ------------------------------------------------------------------ guindastes e carretas

func _monta_cargas() -> void:
	var i := 0
	for q in d.guindastes:
		if q[1] != 1:
			continue
		var car := MeshInstance3D.new()
		car.mesh = mundo.peca("porto_carrinho").malha
		car.visibility_range_end = 500.0
		_vida.add_child(car)
		var cab := MeshInstance3D.new()
		cab.mesh = mundo.peca("porto_cabos").malha
		cab.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		cab.visibility_range_end = 220.0
		_vida.add_child(cab)
		var c := _corpo("porto_spreader")
		_leva(c, Vector3(0, -ALTO, 0), 0.0, [1, 0][i % 2], [4, 1][i % 2])
		_guindastes.append({x = float(q[0]), car = car, cab = cab, corpo = c, t = i * 31.0, terra = float(d.carga_terra[i][0]), mar = float(d.carga_mar[i][0]), y_terra = float(d.carga_terra[i][1]), y_mar = float(d.carga_mar[i][1])})
		i += 1
	_ica(0.0)


func _ica(dt: float) -> void:
	for g in _guindastes:
		g.t = fposmod(g.t + dt, CICLO[CICLO.size() - 1][0])
		var k := 0
		while CICLO[k + 1][0] < g.t:
			k += 1
		var f := smoothstep(float(CICLO[k][0]), float(CICLO[k + 1][0]), float(g.t))
		var ao_mar := lerpf(CICLO[k][1], CICLO[k + 1][1], f)
		var alto := lerpf(CICLO[k][2], CICLO[k + 1][2], f)
		var z := lerpf(g.terra, g.mar, ao_mar)
		var y := lerpf(lerpf(g.y_terra, g.y_mar, ao_mar), d.cais + 18.5, alto) + ALTO
		var viga: float = d.cais + VIGA
		g.car.position = Vector3(g.x, viga, z)
		g.cab.transform = Transform3D(Basis().scaled(Vector3(1, viga - 0.7 - y - 1.1, 1)), Vector3(g.x, y + 1.1, z))
		g.corpo.position = Vector3(g.x, y, z)


func _monta_carretas() -> void:
	var v: Array = d.volta
	var n := v.size()
	for i in n: # cantos arredondados
		var p := Vector3(v[i][0], d.cais + 0.02, v[i][1])
		var a := p + (Vector3(v[(i + n - 1) % n][0], p.y, v[(i + n - 1) % n][1]) - p).normalized() * 11.0
		var b := p + (Vector3(v[(i + 1) % n][0], p.y, v[(i + 1) % n][1]) - p).normalized() * 11.0
		for k in 9:
			var t := k / 8.0
			_volta.append(a.lerp(p, t).lerp(p.lerp(b, t), t))
	_volta_s = _acumula(_volta)
	for i in 3:
		var c := _corpo("porto_carreta")
		if i != 1:
			_leva(c, Vector3(0, 1.42, 0.85), 90.0, [3, 2][i / 2], [2, 5][i / 2])
		_carretas.append({no = c, s = _volta_s[_volta_s.size() - 1] * i / 3.0})
	_roda(0.0)


func _roda(dt: float) -> void:
	for c in _carretas:
		c.s += V_CARRETA * dt
		var a := _em(_volta, _volta_s, c.s + 5.6)
		var b := _em(_volta, _volta_s, c.s - 5.6)
		c.no.transform = Transform3D(Basis.looking_at((a - b).normalized()), (a + b) * 0.5)


# ------------------------------------------------------------------ gaivotas e farol

## Cada gaivota roda em volta de um ponto; o voo inteiro é calculado na placa de vídeo.
func _gaivotas() -> void:
	var r := RandomNumberGenerator.new()
	r.seed = 12
	var ts := []
	var dd := []
	for q in [[Vector3(186, 13, 268), 9, 16.0], [Vector3(100, 10, 292), 8, 22.0], [Vector3(264, 24, 402), 7, 14.0], [Vector3(330, 34, 330), 8, 34.0], [Vector3(88, 7, 372), 5, 12.0]]:
		for i in q[1]:
			ts.append(Transform3D(Basis(), q[0] + Vector3(r.randf_range(-9, 9), r.randf_range(-3, 7), r.randf_range(-9, 9))))
			var raio: float = q[2] * r.randf_range(0.5, 1.3)
			dd.append(Color(raio, r.randf_range(5.5, 8.0) / raio * (1.0 if r.randf() < 0.6 else -1.0), r.randf() * TAU, r.randf_range(0.8, 1.15)))
	mundo.pai = _vida
	var n := mundo.multi(mundo.peca("porto_gaivota").malha, ts, dd)
	mundo.pai = mundo
	n.custom_aabb = AABB(Vector3(40, -2, 220), Vector3(360, 60, 220))
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _monta_farol() -> void:
	var p := Vector3(d.farol[0], 1.57, d.farol[1]) + Mundo.v3(mundo.peca("porto_farol").dados.pontos.lanterna)
	_farol = Node3D.new()
	_farol.position = p
	add_child(_farol)
	var cone := Festival._cone(190.0, 0.7, 11.0)
	cone.surface_set_material(0, Materiais._sh("feixe", {t_ruido = Materiais.tex("ruido")}))
	for s in 2:
		var m := MeshInstance3D.new()
		m.mesh = cone
		m.rotation.y = PI * s
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_farol.add_child(m)
		_feixe.append(m)


# ------------------------------------------------------------------ quadro a quadro

func atualiza(cam: Vector3, dt: float) -> void:
	var dist := distancia(cam)
	var noite: float = mundo.noite
	var facho := smoothstep(0.35, 0.9, noite) * smoothstep(520.0, 160.0, dist)
	_farol.visible = facho > 0.01
	if _farol.visible:
		_farol.rotation.y = fposmod(_farol.rotation.y + dt * 0.55, TAU)
		for m in _feixe:
			m.set_instance_shader_parameter("cor", Color(1.0, 0.90, 0.68, 1.7 * facho))
	if dentro != (dist < (150.0 if dentro else 135.0)):
		mostra(not dentro)
	if not dentro:
		return
	_t += dt
	_gente.atualiza(cam)
	_andantes.atualiza(cam, dt, Festival.volta)
	for b in _barcos:
		var f: float = b.get_meta("fase")
		var t: Transform3D = b.get_meta("base")
		b.transform = t * Transform3D(Basis.from_euler(Vector3(sin(_t * 0.7 + f) * 0.012, 0, sin(_t * 0.55 + f * 2.0) * 0.026)), Vector3(0, sin(_t * 0.8 + f) * 0.06, 0))
	if dt <= 0.0:
		return
	_t_gaivota -= dt
	if _t_gaivota < 0.0:
		_t_gaivota = randf_range(3.5, 11.0)
		Sons.toca_em("gaivota", cam + Vector3(randf_range(-26, 26), randf_range(6, 14), randf_range(-26, 26)), randf_range(0.88, 1.12), 0.8)
	_t_buzina -= dt
	if _t_buzina < 0.0:
		_t_buzina = randf_range(75.0, 130.0)
		_buzina.play()


func fisica(dt: float) -> void:
	if dentro and maquinas:
		_ica(dt)
		_roda(dt)
		_anda_barco(dt)
