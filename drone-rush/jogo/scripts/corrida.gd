class_name Corrida
extends Node3D
## Contrarrelógio de 14 arcos, com acerto no centro, recorde e fantasma da melhor volta.

signal passou(indice: int, centro: bool)
signal terminou(r: Dictionary)

const PISTAS := [
	{id = "vila_do_sol", nome = "Vila do Sol", sobre = "Ruas, ponte e praça ao entardecer.", lugar = 0},
	{id = "distrito_neon", nome = "Distrito Neon", sobre = "Galeria, átrio, estação e passarela entre torres.", lugar = 4},
	{id = "vale_dos_trilhos", nome = "Vale dos Trilhos", sobre = "Viaduto, pontilhão, túnel velho e oficina das locomotivas.", lugar = 7},
	{id = "porto_azul", nome = "Porto Azul", sobre = "Mercado do peixe, túnel de contêineres, navio e farol.", lugar = 6},
]
const CENTRO := 0.62
const NOTAS := [0, 3, 5, 7, 10, 12, 15, 12, 10, 7, 10, 12, 15, 19]

var arcos: Array[Dictionary] = []
var pista := ""              ## vazio nos arcos do treinamento
var atual := 0
var oficial := true          ## falso nos arcos do treinamento: vale nos dois sentidos e não grava recorde
var tempo := 0.0
var correndo := false
var centros := 0
var rota: Array = []
var _antes := Vector3.INF
var _t_grava := 0.0
var _fantasma: Node3D
var _id_fantasma := 0
var _rota_f: Array = []


func monta(lista: Array) -> void:
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/arco.gdshader")
	for i in lista.size():
		var a: Array = lista[i]
		var p := Vector3(a[0], a[1], a[2])
		# o arco olha para a bissetriz da curva: metade de quem chega, metade de quem sai
		var chao := func(k: int) -> Vector3: return Vector3(lista[k][0], 0, lista[k][2])
		var dir := Vector3.ZERO
		if i > 0:
			dir += (chao.call(i) - chao.call(i - 1)).normalized()
		if i < lista.size() - 1:
			dir += (chao.call(i + 1) - chao.call(i)).normalized()
		dir = dir.normalized()
		if a.size() > 4: # passagem estreita: o arco olha para o corredor, não para o próximo arco
			dir = Vector3(a[4], 0, a[5]).normalized()
		var t := TorusMesh.new()
		t.outer_radius = a[3] + 0.17
		t.inner_radius = a[3]
		t.rings = 48
		t.ring_segments = 12
		var m := MeshInstance3D.new()
		m.mesh = t
		m.material_override = mat
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		m.basis = Basis.looking_at(dir) * Basis(Vector3.RIGHT, PI / 2)
		m.position = p
		add_child(m)
		# o centro dourado: acertar aqui vale a harmonia
		var tc := TorusMesh.new()
		tc.outer_radius = CENTRO + 0.07
		tc.inner_radius = CENTRO - 0.02
		tc.rings = 32
		tc.ring_segments = 8
		var mc := MeshInstance3D.new()
		mc.mesh = tc
		mc.material_override = mat
		mc.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mc.set_instance_shader_parameter("cor", Color(1.0, 0.62, 0.12, 0.9))
		m.add_child(mc)
		arcos.append({p = p, n = dir, r = float(a[3]), malha = m})
	_novo_fantasma()
	para()


func _novo_fantasma() -> void:
	if _fantasma:
		_fantasma.queue_free()
	_id_fantasma = Config.d.modelo
	_fantasma = Drone.monta_modelo()
	var fm := StandardMaterial3D.new()
	fm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	fm.albedo_color = Color(0.45, 0.85, 1.0, 0.28)
	fm.emission_enabled = true
	fm.emission = Color(0.2, 0.6, 1.0)
	fm.emission_energy_multiplier = 0.5
	for x: MeshInstance3D in _fantasma.find_children("*", "MeshInstance3D", true, false):
		x.material_override = fm
		x.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_fantasma)


func para() -> void:
	correndo = false
	visible = false
	_fantasma.visible = false


func prepara(p: Vector3, com_fantasma := true) -> void:
	if _id_fantasma != Config.d.modelo:
		_novo_fantasma()
	visible = true
	atual = 0
	tempo = 0.0
	centros = 0
	rota.clear()
	_antes = p
	correndo = false
	var rec = Config.d.recordes.get(pista)
	_rota_f = rec.rota if rec and oficial and com_fantasma else []
	_pinta()


func larga() -> void:
	correndo = true


func _pinta() -> void:
	for i in arcos.size():
		var m: MeshInstance3D = arcos[i].malha
		m.visible = i >= atual and i < atual + 3
		m.get_child(0).visible = i == atual
		m.set_instance_shader_parameter("cor", [Color(0.08, 0.62, 1.0, 1.0), Color(1.0, 0.66, 0.08, 0.75), Color(0.9, 0.9, 1.0, 0.18)][clampi(i - atual, 0, 2)])


func passo(p: Vector3, rumo: float, dt: float) -> void:
	if not correndo:
		_antes = p
		return
	tempo += dt
	_t_grava -= dt
	if _t_grava <= 0.0:
		_t_grava += 0.1
		rota.append([snappedf(p.x, 0.01), snappedf(p.y, 0.01), snappedf(p.z, 0.01), snappedf(rumo, 0.01)])
	var a := arcos[atual]
	var s0: float = (_antes - a.p).dot(a.n)
	var s1: float = (p - a.p).dot(a.n)
	if (s0 < 0.0 and s1 >= 0.0) or (not oficial and s0 > 0.0 and s1 <= 0.0):
		var q := _antes.lerp(p, s0 / (s0 - s1)).distance_to(a.p)
		if q <= a.r:
			var c: bool = q < CENTRO
			centros += int(c)
			var i := atual
			atual += 1
			passou.emit(i, c)
			if atual >= arcos.size():
				_fim()
				return
			_pinta()
	_antes = p


func _process(_dt: float) -> void:
	_fantasma.visible = correndo and _rota_f.size() > 1 and tempo * 10.0 < _rota_f.size() - 1
	if _fantasma.visible:
		var i := int(tempo * 10.0)
		var f := tempo * 10.0 - i
		var a: Array = _rota_f[i]
		var b: Array = _rota_f[i + 1]
		_fantasma.position = Vector3(a[0], a[1], a[2]).lerp(Vector3(b[0], b[1], b[2]), f)
		_fantasma.rotation.y = lerp_angle(a[3], b[3], f)


func _fim() -> void:
	correndo = false
	_fantasma.visible = false
	for a in arcos:
		a.malha.visible = false
	if not oficial:
		return
	var rec = Config.d.recordes.get(pista)
	var antes: float = rec.tempo if rec else 0.0
	var novo := antes <= 0.0 or tempo < antes
	if novo:
		Config.d.recordes[pista] = {tempo = snappedf(tempo, 0.001), centros = centros, rota = rota.duplicate()}
	var eco := false
	if centros >= 3 and not Config.d.eco:
		Config.d.eco = true
		eco = true
	Config.salva()
	terminou.emit({tempo = tempo, centros = centros, recorde = novo, antes = antes, eco = eco})
