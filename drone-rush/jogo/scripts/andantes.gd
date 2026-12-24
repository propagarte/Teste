class_name Andantes
extends Node3D
## Pessoas que caminham em voltas fechadas. Cada uma é um desenho próprio: some quando está longe ou fora da vista.

var _l: Array[Dictionary] = []
var _cam := Vector3.INF


## caminhos: listas de pontos [x, z]; por = quantas pessoas em cada um.
func monta(caminhos: Array, por := 3, semente := 11, alcance := 90.0, altura := 0.0) -> void:
	var r := RandomNumberGenerator.new()
	r.seed = semente
	for c in caminhos:
		var pts := PackedVector3Array()
		for q in c:
			pts.append(Vector3(q[0], altura if q.size() < 3 else q[2], q[1]))
		var comp := PackedFloat32Array([0.0])
		for i in pts.size():
			comp.append(comp[i] + pts[i].distance_to(pts[(i + 1) % pts.size()]))
		for k in por:
			var t: String = Pessoa.PUBLICO[r.randi() % Pessoa.PUBLICO.size()]
			var no := MultiMeshInstance3D.new()
			var mm := MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.use_colors = true
			mm.use_custom_data = true
			mm.mesh = Pessoa.pega(t).malhas[1]
			mm.instance_count = 1
			var c1: Color = Multidao.CAMISAS[r.randi() % Multidao.CAMISAS.size()].srgb_to_linear() * 1.6
			var c2: Color = Multidao.CALCAS[r.randi() % Multidao.CALCAS.size()].srgb_to_linear() * 2.2
			c2.a = 1.0
			c1.a = Pessoa.ANDAR
			mm.set_instance_transform(0, Transform3D.IDENTITY)
			mm.set_instance_color(0, c2)
			mm.set_instance_custom_data(0, c1)
			no.multimesh = mm
			no.visibility_range_end = alcance
			no.visibility_range_end_margin = 4.0
			add_child(no)
			var alt := r.randf_range(0.94, 1.06)
			_l.append({no = no, mm = mm, t = t, n = 1, pts = pts, comp = comp, s = r.randf() * comp[comp.size() - 1], sent = 1.0 if r.randf() < 0.5 else -1.0, lado = r.randf_range(-0.9, 0.9), alt = alt, giro = 0.0, cor = c1})


func atualiza(cam: Vector3, dt: float, volta: float) -> void:
	# o passo da animação dura quatro batidas e avança PASSO metros
	var v: float = float(Pessoa.pega(_l[0].t).info.passo) * volta if _l else 0.0
	for a in _l:
		var tot: float = a.comp[a.comp.size() - 1]
		a.s = fposmod(a.s + v * a.sent * dt, tot)
		var i := 0
		while a.comp[i + 1] < a.s:
			i += 1
		var p: Vector3 = a.pts[i]
		var q: Vector3 = a.pts[(i + 1) % a.pts.size()]
		var d := (q - p).normalized()
		var pos: Vector3 = p.lerp(q, (a.s - a.comp[i]) / maxf(a.comp[i + 1] - a.comp[i], 0.01)) + d.cross(Vector3.UP) * a.lado
		var alvo := atan2(d.x * a.sent, d.z * a.sent)
		a.giro = lerp_angle(a.giro, alvo, 1.0 - exp(-dt * 3.0)) if dt > 0.0 else alvo
		a.no.transform = Transform3D(Basis(Vector3.UP, a.giro).scaled(Vector3.ONE * a.alt), pos)
		var n := 0 if cam.distance_squared_to(pos) < 64.0 else 1
		if n != a.n:
			a.n = n
			a.mm.mesh = Pessoa.pega(a.t).malhas[n]
