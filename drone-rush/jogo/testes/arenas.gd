extends Node
## Mede onde um drone cabe em cada região e grava a malha de voo dos pilotos virtuais em modelos/arenas.json.
## Rodar depois de mudar qualquer mapa: godot --headless --path jogo res://testes/arenas.tscn

const FOLGA := 1.15
const PASSO := 7.0
const LUGARES := [
	{nome = "Vila do Sol", sobre = "Entre os telhados, a igreja e a praça.", centro = [2, 0, -28], raio = 62.0, niveis = [2.6, 7.0, 12.0, 18.0]},
	{nome = "Festival Aurora", sobre = "Em volta do palco e da roda-gigante.", centro = [0, 0, -312], raio = 62.0, niveis = [4.6, 9.0, 14.5, 21.0]},
	{nome = "Distrito Neon", sobre = "Avenidas, galeria e passarela entre as torres.", centro = [268, 0, -300], raio = 66.0, niveis = [4.4, 9.5, 16.0, 24.0]},
	{nome = "Vale dos Trilhos", sobre = "Estação, oficina e viaduto sobre o córrego.", centro = [-258, 6.6, 0], raio = 62.0, niveis = [2.4, 7.0, 12.0, 18.0]},
	{nome = "Porto Azul", sobre = "Entre contêineres, guindastes e o navio.", centro = [300, 0.9, 262], raio = 66.0, niveis = [3.0, 8.0, 14.5, 21.5]},
]


func _ready() -> void:
	# sem o arquivo pronto, o jogo abre com regiões provisórias
	if not FileAccess.file_exists("res://modelos/arenas.json"):
		_grava(LUGARES.map(func(l): return {nome = l.nome, sobre = l.sobre, centro = l.centro, raio = l.raio, nos = [l.centro], liga = []}))
	var j: Node3D = (load("res://cenas/principal.tscn") as PackedScene).instantiate()
	add_child(j)
	while not j.pronto:
		await get_tree().process_frame
	j.mundo.vale.mostra(false)
	j.mundo.porto.mostra(false)
	for i in 4:
		await get_tree().physics_frame
	var esp: PhysicsDirectSpaceState3D = j.get_world_3d().direct_space_state
	# linhas de trem e ruas com carros ficam de fora
	var trilhos := []
	for m in [[j.mundo.vale._linha, 0.0, 6.2], [j.mundo.neon._linha, 8.0, 19.0]]:
		for k in m[0].size() - 1:
			trilhos.append([m[0][k], m[0][k + 1], m[1], m[2]])
	# no Porto, o circuito das carretas e o caminho das cargas dos guindastes também
	var volta: PackedVector3Array = j.mundo.porto._volta
	for k in volta.size():
		trilhos.append([volta[k], volta[(k + 1) % volta.size()], -1.0, 6.0])
	var cargas := []
	for g in j.mundo.porto._guindastes:
		cargas.append(AABB(Vector3(g.x - 8.0, 0, g.terra - 3.5), Vector3(16, 26, g.mar - g.terra + 7.0)))
	# copas de árvore não têm colisão, mas moeda escondida em folha não serve: [centro, raio, base, topo]
	var copas := []
	for a in j.mundo.d.arvores:
		if "arbusto" in a[0]:
			continue
		var m: AABB = j.mundo.peca(a[0]).malha.get_aabb()
		var e: float = a[5]
		var alto := m.end.y * e
		copas.append([Vector3(a[1], a[2], a[3]), 0.46 * maxf(m.size.x, m.size.z) * e, a[2] + alto * (0.55 if "arauc" in a[0] else 0.28), a[2] + alto])
	var esfera := SphereShape3D.new()
	esfera.radius = FOLGA
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = esfera
	q.exclude = [j.drone.get_rid()]
	var sai := []
	for l in LUGARES:
		var c := Mundo.v3(l.centro)
		var nos := {}
		var n := int(l.raio / PASSO)
		for a in range(-n, n + 1):
			for b in range(-n, n + 1):
				for h in l.niveis.size():
					var p := c + Vector3(a * PASSO, l.niveis[h], b * PASSO)
					if Vector2(p.x - c.x, p.z - c.z).length() > l.raio - 2.0:
						continue
					if trilhos.any(func(t): return _perto(p, t)):
						continue
					if copas.any(func(t): return p.y > t[2] - 0.8 and p.y < t[3] + 0.8 and Partida._plano(p, t[0]) < t[1] + 0.6):
						continue
					if cargas.any(func(t): return t.has_point(p)):
						continue
					q.transform = Transform3D(Basis(), p)
					q.motion = Vector3.ZERO
					if esp.intersect_shape(q, 1).is_empty():
						nos[Vector3i(a, h, b)] = p
		# liga vizinhos quando a esfera passa de um ao outro sem encostar
		var viz := {}
		for k: Vector3i in nos:
			viz[k] = []
		for k: Vector3i in nos:
			for d in [Vector3i(1, 0, 0), Vector3i(0, 0, 1), Vector3i(1, 0, 1), Vector3i(1, 0, -1), Vector3i(0, 1, 0), Vector3i(1, 1, 0), Vector3i(-1, 1, 0), Vector3i(0, 1, 1), Vector3i(0, 1, -1)]:
				var o: Vector3i = k + d
				if not nos.has(o):
					continue
				q.transform = Transform3D(Basis(), nos[k])
				q.motion = nos[o] - nos[k]
				if esp.cast_motion(q)[0] >= 1.0:
					viz[k].append(o)
					viz[o].append(k)
		# só o maior pedaço ligado: o resto é o interior fechado de alguma construção
		var visto := {}
		var maior := []
		for k: Vector3i in nos:
			if visto.has(k):
				continue
			var pilha := [k]
			visto[k] = true
			var parte := []
			while not pilha.is_empty():
				var x = pilha.pop_back()
				parte.append(x)
				for y in viz[x]:
					if not visto.has(y):
						visto[y] = true
						pilha.append(y)
			if parte.size() > maior.size():
				maior = parte
		var ind := {}
		var pts := []
		for k in maior:
			ind[k] = pts.size()
			var p: Vector3 = nos[k]
			pts.append([snappedf(p.x, 0.1), snappedf(p.y, 0.1), snappedf(p.z, 0.1)])
		var liga := []
		for k in maior:
			for o in viz[k]:
				if ind[k] < ind[o]:
					liga.append([ind[k], ind[o]])
		print("  %s: %d pontos de %d livres, %d ligações" % [l.nome, pts.size(), nos.size(), liga.size()])
		sai.append({nome = l.nome, sobre = l.sobre, centro = l.centro, raio = l.raio, nos = pts, liga = liga})
	_grava(sai)
	get_tree().quit()


static func _perto(p: Vector3, t: Array) -> bool:
	if p.y < t[0].y + t[2] or p.y > t[0].y + t[3]:
		return false
	var a := Vector3(t[0].x, 0, t[0].z)
	var b := Vector3(t[1].x, 0, t[1].z)
	var o := Vector3(p.x, 0, p.z)
	return Geometry3D.get_closest_point_to_segment(o, a, b).distance_to(o) < 3.4


func _grava(x: Array) -> void:
	FileAccess.open("res://modelos/arenas.json", FileAccess.WRITE).store_string(JSON.stringify(x))
