class_name Banda
extends Node3D
## Os músicos do Festival: cada um toca no compasso da música, com o instrumento acompanhando o corpo e as mãos.

var _m: Array[Dictionary] = []


func monta(mundo: Mundo, t: Transform3D, lugares: Dictionary) -> void:
	for nome in lugares:
		var l: Array = lugares[nome]
		var tr := t * Transform3D(Basis(Vector3.UP, l[3]), Vector3(l[0], l[1], l[2]))
		var p := Pessoa.pega(nome)
		var no := MultiMeshInstance3D.new()
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.use_custom_data = true
		mm.mesh = p.malhas[0]
		mm.instance_count = 1
		var c1: Color = {"voz": Color(0.80, 0.10, 0.14), "guitarra": Color(0.10, 0.10, 0.12), "baixo": Color(0.90, 0.88, 0.82), "bateria": Color(0.08, 0.09, 0.11), "teclado": Color(0.95, 0.66, 0.16)}[nome]
		var c2: Color = {"voz": Color(0.05, 0.05, 0.06), "guitarra": Color(0.11, 0.13, 0.20), "baixo": Color(0.18, 0.24, 0.36), "bateria": Color(0.25, 0.26, 0.28), "teclado": Color(0.05, 0.05, 0.06)}[nome]
		c1 = c1.srgb_to_linear() * 1.6
		c2 = c2.srgb_to_linear() * 2.2
		c1.a = 0.0
		c2.a = 1.0
		mm.set_instance_transform(0, Transform3D.IDENTITY)
		mm.set_instance_color(0, c2)
		mm.set_instance_custom_data(0, c1)
		no.multimesh = mm
		no.transform = tr
		no.layers = 3
		no.custom_aabb = AABB(Vector3(-1.2, -0.3, -1.2), Vector3(2.4, 2.9, 2.4))
		add_child(no)
		var presos := []
		for k in p.info.presos:
			var g := MeshInstance3D.new()
			g.mesh = mundo.peca(k.peca).malha
			g.layers = 3
			add_child(g)
			presos.append({no = g, osso = int(k.osso), x = matriz(k.m)})
		_m.append({no = no, mm = mm, p = p, n = 0, t = tr, presos = presos, im = p.ossos.get_image()})


static func matriz(m: Array) -> Transform3D:
	return Transform3D(Basis(Vector3(m[0], m[4], m[8]), Vector3(m[1], m[5], m[9]), Vector3(m[2], m[6], m[10])), Vector3(m[3], m[7], m[11]))


static func _osso(im: Image, b: int, f: int) -> Transform3D:
	var x := im.get_pixel(b * 3, f)
	var y := im.get_pixel(b * 3 + 1, f)
	var z := im.get_pixel(b * 3 + 2, f)
	return Transform3D(Basis(Vector3(x.r, y.r, z.r), Vector3(x.g, y.g, z.g), Vector3(x.b, y.b, z.b)), Vector3(x.a, y.a, z.a))


func atualiza(cam: Vector3, batida: float) -> void:
	for m in _m:
		var d := cam.distance_to(m.t.origin)
		var n := 0 if d < 8.0 else (3 if d < 26.0 else (1 if d < 55.0 else 2))
		m.no.visible = d < 150.0
		for k in m.presos:
			k.no.visible = d < 90.0
		if d > 150.0:
			continue
		if n != m.n:
			m.n = n
			m.mm.mesh = m.p.malhas[n]
		var q: float = fposmod(batida * 0.25, 1.0) * m.p.info.quadros
		var f := int(q)
		var g := (f + 1) % int(m.p.info.quadros)
		for k in m.presos:
			var a := _osso(m.im, k.osso, f)
			var b := _osso(m.im, k.osso, g)
			var w := q - f
			var x := Transform3D(Basis(a.basis.x.lerp(b.basis.x, w), a.basis.y.lerp(b.basis.y, w), a.basis.z.lerp(b.basis.z, w)), a.origin.lerp(b.origin, w))
			k.no.transform = m.t * x * k.x
