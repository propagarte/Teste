class_name Multidao
extends Node3D
## Muita gente com pouco custo: cada pedaço de 5 m escolhe o nível de detalhe pela distância da câmera;
## os pedaços do mesmo nível viram um único desenho por tipo de pessoa.

const LADO := 5.0
const CAMISAS := [Color(0.85, 0.84, 0.80), Color(0.10, 0.11, 0.13), Color(0.72, 0.10, 0.09), Color(0.95, 0.62, 0.12), Color(0.12, 0.28, 0.58), Color(0.10, 0.42, 0.32), Color(0.86, 0.30, 0.42), Color(0.42, 0.20, 0.52),
	Color(0.30, 0.55, 0.72), Color(0.45, 0.47, 0.50), Color(0.93, 0.80, 0.52), Color(0.28, 0.30, 0.16)]
const CALCAS := [Color(0.19, 0.26, 0.39), Color(0.10, 0.13, 0.20), Color(0.06, 0.06, 0.07), Color(0.36, 0.44, 0.55), Color(0.52, 0.44, 0.32), Color(0.26, 0.27, 0.29)]

var total := 0
var _cel := {}  # Vector2i -> {c: centro, n: nível, d: {tipo: PackedFloat32Array}}
var _mm := []   # nível -> tipo -> MultiMesh
var _antes := Transform3D(Basis(), Vector3.INF)
var _raios := [6.5, 24.0]


## pessoas: [{t: tipo, x: Transform3D, a: animação, f: fase}] ; cores são sorteadas aqui.
func monta(pessoas: Array, semente := 7, sombra := false) -> void:
	var r := RandomNumberGenerator.new()
	r.seed = semente
	var caixa := AABB()
	var tipos := {}
	var fones := {}
	for p in pessoas:
		var x: Transform3D = p.x
		var ch := Vector2i(floori(x.origin.x / LADO), floori(x.origin.z / LADO))
		if not _cel.has(ch):
			_cel[ch] = {c = Vector3((ch.x + 0.5) * LADO, x.origin.y + 1.0, (ch.y + 0.5) * LADO), n = -1, d = {}}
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
		_cel[ch].d[p.t].append_array(PackedFloat32Array([b.x.x, b.y.x, b.z.x, o.x, b.x.y, b.y.y, b.z.y, o.y, b.x.z, b.y.z, b.z.z, o.z,
			c2.r * 2.2, c2.g * 2.2, c2.b * 2.2, r.randf_range(0.88, 1.08), c1.r * 1.6, c1.g * 1.6, c1.b * 1.6, p.a + clampf(p.f, 0.0, 0.998)]))
		tipos[p.t] = true
		if p.a == Pessoa.CELULAR:
			var tudo: PackedFloat32Array = _cel[ch].d[p.t]
			if not fones.has(p.t):
				fones[p.t] = PackedFloat32Array()
			fones[p.t].append_array(tudo.slice(tudo.size() - 20))
		caixa = AABB(o, Vector3.ZERO) if total == 0 else caixa.expand(o)
		total += 1
	caixa = caixa.grow(2.0)
	for n in 3:
		var linha := {}
		for t in tipos:
			var mm := MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.use_colors = true
			mm.use_custom_data = true
			mm.mesh = Pessoa.pega(t).malhas[n]
			var no := MultiMeshInstance3D.new()
			no.multimesh = mm
			no.custom_aabb = caixa
			no.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if sombra and n < 2 else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			no.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
			add_child(no)
			linha[t] = mm
		_mm.append(linha)
	for t in fones:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.use_custom_data = true
		mm.mesh = Pessoa.pega(t).malhas[3]
		@warning_ignore("integer_division")
		mm.instance_count = fones[t].size() / 20
		mm.buffer = fones[t]
		var no := MultiMeshInstance3D.new()
		no.multimesh = mm
		no.custom_aabb = caixa
		no.visibility_range_end = 60.0
		no.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(no)


## Perto da câmera, só entra o pedaço que aparece na tela (com folga para giros rápidos); longe, as figuras são leves e ficam sempre prontas.
func atualiza(cam: Vector3, forca := false) -> void:
	var v := get_viewport().get_camera_3d()
	var b := v.global_basis if v else Basis.IDENTITY
	if not forca and cam.distance_squared_to(_antes.origin) < 1.0 and b.z.dot(_antes.basis.z) > 0.997:
		return
	_antes = Transform3D(b, cam)
	var mudou := [false, false, false, false]
	var planos: Array[Plane] = v.get_frustum() if v else ([] as Array[Plane])
	for ch in _cel:
		var c: Dictionary = _cel[ch]
		var d: float = maxf(0.0, cam.distance_to(c.c) - LADO * 0.6)
		var n := 0 if d < _raios[0] else (1 if d < _raios[1] else 2)
		# folga na troca, para um pedaço na divisa não ficar piscando
		if n > c.n and c.n >= 0 and c.n < 2 and d < _raios[c.n] * 1.12:
			n = c.n
		if n < 2 and d > 1.0:
			var folga := 4.5 if c.n == 3 else 7.0 + d * 0.5
			for p in planos:
				if p.distance_to(c.c) > folga:
					n = 3
					break
		if n != c.n:
			if c.n >= 0:
				mudou[c.n] = true
			mudou[n] = true
			c.n = n
	for n in 3: # 3 = guardado, fora da tela
		if not mudou[n]:
			continue
		var junto := {}
		for t in _mm[n]:
			junto[t] = PackedFloat32Array()
		for ch in _cel:
			var c: Dictionary = _cel[ch]
			if c.n == n:
				for t in c.d:
					junto[t].append_array(c.d[t])
		for t in junto:
			var mm: MultiMesh = _mm[n][t]
			@warning_ignore("integer_division")
			mm.instance_count = junto[t].size() / 20
			if mm.instance_count:
				mm.buffer = junto[t]


## Quanto mais leve o modo gráfico, mais cedo as pessoas simplificam.
func qualidade(nivel: int) -> void:
	_raios = [[3.0, 12.0], [4.5, 17.0], [6.5, 23.0], [9.0, 32.0]][nivel]
	if _antes.origin != Vector3.INF:
		atualiza(_antes.origin, true)
