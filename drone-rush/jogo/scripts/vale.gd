class_name Vale
extends Node3D
## Vale dos Trilhos: estação de 1881, viaduto, oficina, túneis e a maria-fumaça. Planta em vale.json (arte/vale_mapa.py).
## Casas, árvores, postes e bancos entram nas listas do mundo; aqui ficam o chão, as peças do bairro, o trem e a gente.

const CENTRO := Vector3(-290, 0, -4)
const MEIA := Vector2(132, 118)
const NOMES := {"vale_estacao": "Pela estação de 1881", "vale_oficina": "Por dentro da oficina", "vale_caixa": "Por baixo da caixa-d'água", "vale_passarela": "Por baixo da passarela",
	"vale_tunel_velho": "Pelo túnel velho", "vale_pontilhao": "Por baixo do pontilhão", "vale_viaduto": "Pelos arcos do viaduto"}
const CORES_VAGAO := [Color(0.30, 0.040, 0.030), Color(0.30, 0.040, 0.030), Color(0.055, 0.15, 0.10)]
## Posição de cada veículo em relação ao centro da locomotiva e a distância dos truques ao centro dele.
const COMPOSICAO := [["vale_loco", 0.0, 2.6], ["vale_tender", -6.35, 1.35], ["vale_vagao", -14.75, 3.6], ["vale_vagao", -26.65, 3.6], ["vale_vagao", -38.55, 3.6]]
const RAIO_RODA := 0.60
const MANIVELA := 0.25
const ESPERA := 11.0   ## segundos com o trem escondido no túnel

var mundo: Mundo
var d: Dictionary
var dentro := false
var _vida: Node3D
var _gente: Multidao
var _andantes: Andantes
var _linha: PackedVector3Array
var _linha_s: PackedFloat32Array
var _boca_e := 0.0      ## metros percorridos até o fundo de cada túnel
var _boca_o := 0.0
var _para_em := 0.0
var _trem: Array[Dictionary] = []
var _rodas: Array[Node3D] = []
var _bielas: Node3D
var _s := 0.0
var _v := 0.0
var _parado := 0.0
var _partiu := false
var _fora := 0.0
var _giro := 0.0
var _fumaca: GPUParticles3D
var _vapor: Array[GPUParticles3D] = []
var _som: AudioStreamPlayer3D
var _apito: AudioStreamPlayer3D
var _brasa: OmniLight3D
var _capim_mat: ShaderMaterial


## Antes de o mundo ser erguido: põe as casas, árvores e postes do Vale nas listas gerais.
func junta(m: Mundo) -> void:
	mundo = m
	d = JSON.parse_string(FileAccess.get_file_as_string("res://modelos/vale.json"))
	for k in ["casas", "arvores", "longe", "postes", "bancos"]:
		m.d[k].append_array(d[k])


func monta() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_chao()
	await mundo._passo(0.955, "Assentando os trilhos do Vale")
	mundo.pai = self
	for q in d.pecas:
		_longe(mundo.poe(q[0], Mundo.giro(q[4], Vector3(q[1], q[2], q[3]))), 430.0)
	for q in d.parados:
		var c: Array = q[4]
		_longe(mundo.poe(q[0], Mundo.giro(q[3], Vector3(q[1], d.trilho, q[2])), Color.WHITE, Color(c[0], c[1], c[2])), 260.0)
	_via()
	_miudezas()
	mundo.pai = mundo
	_vida = Node3D.new()
	add_child(_vida)
	_povo()
	_monta_trem()
	Sons.no_espaco(self, "agua", Vector3(-306, 0, 30), 3.6, 50.0, "Ambiente")
	mostra(false)


func mostra(sim: bool) -> void:
	dentro = sim
	_vida.visible = sim


static func distancia(p: Vector3) -> float:
	return Vector2(maxf(absf(p.x - CENTRO.x) - MEIA.x, 0.0), maxf(absf(p.z - CENTRO.z) - MEIA.y, 0.0)).length()


# ------------------------------------------------------------------ montagem

func _longe(m: GeometryInstance3D, alcance: float) -> void:
	m.visibility_range_end = alcance


func area() -> Vector4:
	return Vector4(d.area[0], d.area[1], d.area[2], d.area[3])


func _chao() -> void:
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/chao.gdshader")
	for n in ["cor", "normal", "orm"]:
		mat.set_shader_parameter("t_" + n, load("res://texturas/chao_%s.webp" % n))
	mat.set_shader_parameter("t_mapa", Materiais.tex("vale_mapa"))
	mat.set_shader_parameter("t_luz", Materiais.tex("vale_luz"))
	mat.set_shader_parameter("t_ruido", Materiais.tex("ruido"))
	mat.set_shader_parameter("area", area())
	var cena: Node = (load("res://modelos/vale_chao.glb") as PackedScene).instantiate()
	for m: MeshInstance3D in cena.find_children("*", "MeshInstance3D", true, false):
		var n := MeshInstance3D.new()
		n.mesh = m.mesh
		n.transform = m.transform
		n.material_override = mat
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(n)
		mundo._forma(m.mesh.create_trimesh_shape(), m.transform)
	cena.free()


## O capim do Vale lê o próprio mapa de luz.
func capim() -> ShaderMaterial:
	if not _capim_mat:
		_capim_mat = Materiais._sh("capim", {t_ruido = Materiais.tex("ruido"), t_luz = Materiais.tex("vale_luz"), area = area()})
	return _capim_mat


func _via() -> void:
	var m := MeshInstance3D.new()
	m.mesh = mundo.peca("vale_via").malha
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(m)
	var ts: Array = d.dormentes.map(func(q): return Mundo.giro(q[2], Vector3(q[0], 0, q[1])))
	_grupos(mundo.peca("vale_dormente"), ts, 150.0, false, false)
	# a brita também é chão para o drone
	for i in d.linha.size() - 1:
		var a := Vector3(d.linha[i][0], 6.70, d.linha[i][1])
		var b := Vector3(d.linha[i + 1][0], 6.70, d.linha[i + 1][1])
		var f := BoxShape3D.new()
		f.size = Vector3(2.8, 0.24, a.distance_to(b))
		mundo._forma(f, Transform3D(Basis.looking_at((b - a).normalized()), (a + b) * 0.5))


## Cópias iguais em blocos de 40 m: cada bloco some sozinho quando fica longe.
func _grupos(p: Dictionary, ts: Array, alcance: float, sombra := true, colisao := true) -> void:
	var g := {}
	for t: Transform3D in ts:
		var ch := Vector2i(floori(t.origin.x / 40.0), floori(t.origin.z / 40.0))
		if not g.has(ch):
			g[ch] = []
		g[ch].append(t)
		if colisao and p.forma:
			mundo._forma(p.forma, t)
	for ch in g:
		var n := mundo.multi(p.malha, g[ch])
		n.visibility_range_end = alcance
		if not sombra:
			n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _miudezas() -> void:
	_grupos(mundo.peca("vale_cerca"), d.cercas.map(func(q): return Mundo.giro(q[3], Vector3(q[0], q[1], q[2]))), 130.0)
	_grupos(mundo.peca("vale_feno"), d.feno.map(func(q): return Mundo.giro(q[3], Vector3(q[0], q[1], q[2]))), 220.0)
	_grupos(mundo.peca("vale_pedras"), d.pedras.map(func(q): return Mundo.giro(q[3], Vector3(q[0], q[1], q[2]), q[4])), 150.0, false)


func _povo() -> void:
	var r := RandomNumberGenerator.new()
	r.seed = 81
	var l := []
	for g in d.gente:
		l.append({t = Pessoa.PUBLICO[r.randi() % Pessoa.PUBLICO.size()], x = Transform3D(Basis(Vector3.UP, g[3]).scaled(Vector3.ONE * g[4]), Vector3(g[1], g[5], g[2])), a = int(g[0]), f = r.randf()})
	_gente = Multidao.new()
	_vida.add_child(_gente)
	_gente.monta(l, 81)
	_andantes = Andantes.new()
	_vida.add_child(_andantes)
	_andantes.monta(d.caminhos, 3, 83, 85.0)


# ------------------------------------------------------------------ maria-fumaça

func _monta_trem() -> void:
	for q in d.linha:
		_linha.append(Vector3(q[0], d.trilho, q[1]))
	_linha_s = PackedFloat32Array([0.0])
	for i in _linha.size() - 1:
		_linha_s.append(_linha_s[i] + _linha[i].distance_to(_linha[i + 1]))
	var total := _linha_s[_linha_s.size() - 1]
	_boca_e = _linha[0].x - (d.bocas[0] + 26.5)
	_boca_o = total - (d.bocas[1] - 26.5 - _linha[_linha.size() - 1].x)
	_para_em = _linha[0].x - (d.estacao - 26.65)
	for i in COMPOSICAO.size():
		var q: Array = COMPOSICAO[i]
		var p := mundo.peca(q[0])
		var b := AnimatableBody3D.new()
		b.sync_to_physics = false
		b.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON
		var cor: Color = CORES_VAGAO[maxi(i - 2, 0)]
		_malhas(b, p, cor)
		var so := MeshInstance3D.new()
		so.mesh = mundo.malha_sombra(p)
		so.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		b.add_child(so)
		var c := CollisionShape3D.new()
		c.shape = p.forma
		b.add_child(c)
		_vida.add_child(b)
		_trem.append({no = b, desvio = q[1], eixo = q[2], forma = c})
	var loco: Node3D = _trem[0].no
	var pt: Dictionary = mundo.peca("vale_loco").dados.pontos
	for q in pt.motrizes:
		var n := Node3D.new()
		n.position = Vector3(0, RAIO_RODA, q[0])
		_malhas(n, mundo.peca("vale_rodeiro"), Color.WHITE)
		loco.add_child(n)
		_rodas.append(n)
	_bielas = Node3D.new()
	_malhas(_bielas, mundo.peca("vale_bielas"), Color.WHITE)
	loco.add_child(_bielas)
	_fumaca = _particulas(64, 4.0, Vector2(2.0, 6.0), Color(0.34, 0.33, 0.33), 0.72)
	_fumaca.position = Mundo.v3(pt.chamine)
	loco.add_child(_fumaca)
	for q in pt.vapor:
		var p := _particulas(16, 1.5, Vector2(0.35, 2.4), Color(0.85, 0.87, 0.9), 0.40)
		(p.process_material as ParticleProcessMaterial).direction = Vector3(signf(q[0]), 0.15, 0)
		p.position = Mundo.v3(q)
		loco.add_child(p)
		_vapor.append(p)
	_brasa = OmniLight3D.new()
	_brasa.light_color = Color(1.0, 0.72, 0.38)
	_brasa.omni_range = 13.0
	_brasa.light_energy = 0.0
	_brasa.position = Mundo.v3(pt.farol) + Vector3(0, -0.4, -4.0)
	loco.add_child(_brasa)
	_som = Sons.no_espaco(loco, "trem", Vector3(0, 1.5, 0), 9.0, 170.0, "Ambiente")
	_apito = AudioStreamPlayer3D.new()
	_apito.stream = Sons.fluxo("apito")
	_apito.bus = "Efeitos"
	_apito.unit_size = 16.0
	_apito.max_distance = 420.0
	loco.add_child(_apito)
	_s = _para_em - 40.0
	_poe_trem()


func _malhas(no: Node3D, p: Dictionary, cor: Color) -> void:
	for ma: Mesh in [p.malha, p.detalhe]:
		if ma == null:
			continue
		var m := MeshInstance3D.new()
		m.mesh = ma
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		m.visibility_range_end = 300.0 if ma == p.malha else 70.0
		m.set_instance_shader_parameter("cor_tinta", cor)
		no.add_child(m)


func _particulas(n: int, vida: float, tam: Vector2, cor: Color, opaco: float) -> GPUParticles3D:
	var q := QuadMesh.new()
	q.size = Vector2.ONE
	var mt := ShaderMaterial.new()
	mt.shader = load("res://shaders/fumaca.gdshader")
	mt.set_shader_parameter("t_ruido", Materiais.tex("ruido"))
	q.material = mt
	var p := GPUParticles3D.new()
	p.amount = n
	p.lifetime = vida
	p.local_coords = false
	p.draw_pass_1 = q
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	p.visibility_aabb = AABB(Vector3(-14, -4, -14), Vector3(28, 22, 44))
	var pm := ParticleProcessMaterial.new()
	pm.direction = Vector3.UP
	pm.spread = 9.0
	pm.initial_velocity_min = 3.6
	pm.initial_velocity_max = 5.0
	pm.damping_min = 1.4
	pm.damping_max = 2.0
	pm.gravity = Vector3(0.35, 0.25, 0.15)
	pm.angle_min = 0.0
	pm.angle_max = 360.0
	pm.scale_min = tam.y * 0.8
	pm.scale_max = tam.y * 1.2
	var c := Curve.new()
	c.add_point(Vector2(0, tam.x / tam.y))
	c.add_point(Vector2(1, 1))
	var ct := CurveTexture.new()
	ct.curve = c
	pm.scale_curve = ct
	var g := GradientTexture1D.new()
	g.gradient = Gradient.new()
	g.gradient.colors = PackedColorArray([Color(cor, 0.0), Color(cor, opaco), Color(cor.lerp(Color(0.6, 0.6, 0.62), 0.5), opaco * 0.55), Color(0.6, 0.6, 0.62, 0.0)])
	g.gradient.offsets = PackedFloat32Array([0.0, 0.07, 0.4, 1.0])
	pm.color_ramp = g
	p.process_material = pm
	return p


func _na_linha(s: float) -> Vector3:
	var i := clampi(_linha_s.bsearch(s) - 1, 0, _linha.size() - 2)
	return _linha[i].lerp(_linha[i + 1], (s - _linha_s[i]) / (_linha_s[i + 1] - _linha_s[i]))


func _poe_trem() -> void:
	for t in _trem:
		var s: float = _s + t.desvio
		var a := _na_linha(s + t.eixo)
		var b := _na_linha(s - t.eixo)
		t.no.transform = Transform3D(Basis.looking_at((a - b).normalized()), (a + b) * 0.5)
		var v := s > _boca_e and s < _boca_o # no fundo dos túneis o trem deixa de existir
		if t.no.visible != v:
			t.no.visible = v
			t.forma.disabled = not v
			t.no.reset_physics_interpolation()
	for r in _rodas:
		r.rotation.x = _giro
	_bielas.position = Vector3(0, RAIO_RODA + MANIVELA * sin(_giro), -MANIVELA * cos(_giro))


func _anda(dt: float) -> void:
	var ultimo: float = COMPOSICAO[COMPOSICAO.size() - 1][1]
	if _fora > 0.0:
		_fora -= dt
		if _fora <= 0.0:
			_s = _boca_e - 8.0
			_v = 7.0
			_partiu = false
			_poe_trem()
			for t in _trem:
				t.no.reset_physics_interpolation()
			_fumaca.restart()
		return
	if _parado > 0.0:
		var antes := _parado
		_parado -= dt
		if antes > 1.6 and _parado <= 1.6:
			_apito.play()
		if _parado <= 0.0:
			_partiu = true
		return
	var alvo := 10.5
	if not _partiu:
		var falta := _para_em - _s
		if falta < 0.12:
			_parado = 9.0
			_v = 0.0
			return
		alvo = minf(9.0, maxf(0.35, sqrt(falta * 1.7)))
	_v = move_toward(_v, alvo, dt * (0.95 if alvo > _v else 3.0))
	_s += _v * dt
	_giro = wrapf(_giro - _v * dt / RAIO_RODA, -PI, PI)
	if _partiu and _s + ultimo > _boca_o:
		_fora = ESPERA
	_poe_trem()


## Posição da locomotiva, para as capturas de tela.
func locomotiva() -> Node3D:
	return _trem[0].no


# ------------------------------------------------------------------ quadro a quadro

func atualiza(cam: Vector3, dt: float) -> void:
	var dist := distancia(cam)
	if dentro != (dist < (135.0 if dentro else 120.0)):
		mostra(not dentro)
	if not dentro:
		if _som.volume_linear > 0.0:
			_som.volume_linear = 0.0
		return
	_gente.atualiza(cam)
	_andantes.atualiza(cam, dt, Festival.volta)
	var anda := clampf(_v / 10.0, 0.0, 1.0)
	var some := _fora > 0.0
	_som.pitch_scale = lerpf(0.42, 1.25, anda)
	_som.volume_linear = move_toward(_som.volume_linear, 0.0 if some else lerpf(0.18, 1.0, anda), dt)
	_fumaca.emitting = not some
	_fumaca.amount_ratio = lerpf(0.30, 1.0, anda)
	for p in _vapor:
		p.emitting = not some and _v < 3.0
	_brasa.light_energy = 2.2 * mundo._forca_lamp
	_brasa.visible = _brasa.light_energy > 0.05 and _trem[0].no.visible


func fisica(dt: float) -> void:
	if dentro:
		_anda(dt)
