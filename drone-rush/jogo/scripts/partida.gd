class_name Partida
extends Node3D
## Partidas contra sete pilotos virtuais, num trecho delimitado do mapa.
## Moedas: 90 segundos, quem junta mais vence. Batalha: tiros de energia, anel que encolhe, vence o último ativo.

signal terminou(r: Dictionary)
signal aviso(texto: String, sub: String)
signal pegou(quem: int)            ## moeda ou carga apanhada
signal ferido(de: Vector3, quanto: float)  ## o jogador levou um tiro
signal acertou(derrubou: bool)     ## o jogador acertou alguém

const TEMPO_MOEDAS := 90.0
const VOLTA_MOEDA := 7.0
const VOLTA_CARGA := 14.0
const CURA := 25.0
const DANO_JOGADOR := 25.0         ## cada acerto direto do jogador
const DANO_NO_JOGADOR := 12.0
const DANO_ENTRE_RIVAIS := 11.0
const CADENCIA := 0.45
const V_TIRO := 74.0
const ALCANCE := 60.0
const MIRA_LONGE := 40.0            ## a mira assistida só trava até aqui
const ANEL_ESPERA := 12.0
const ANEL_FECHA := 100.0          ## segundos até o anel ficar pequeno
const ANEL_MIN := 13.0
const MAX_TIROS := 72

static var arenas: Array = []
static var em_batalha := false      ## a pausa usa para bloquear o reposicionamento

var tipo := ""
var correndo := false
var tempo := 0.0
var arena: Dictionary
var pilotos: Array[Dictionary] = []  ## o jogador é o primeiro
var itens: Array[Dictionary] = []    ## moedas ou cargas: {p, falta}
var anel_c := Vector3.ZERO
var anel_r := 0.0
var mira := -1                       ## piloto na mira assistida do jogador
var drone: Drone
var camera: CameraVoo
var spawn := {}
var automatico := true                ## dispara sozinho com um alvo na mira
var _parado := 0.0                    ## segundos sem nenhum comando: o tiro automático ajuda quem pilota, não joga sozinho
var _meio_passo := false
var _rivais: Array[Rival] = []
var _astar := {}
var _tiros: Array[Dictionary] = []
var _mm_itens: MultiMeshInstance3D
var _mm_tiros: MultiMeshInstance3D
var _parede: MeshInstance3D
var _ex: Explosoes
var _c0 := Vector3.ZERO
var _c1 := Vector3.ZERO
var _recarga := 0.0
var _t_mira := 0.0
var _r := RandomNumberGenerator.new()
var _raio := PhysicsRayQueryParameters3D.new()


static func lista() -> Array:
	if arenas.is_empty():
		arenas = JSON.parse_string(FileAccess.get_file_as_string("res://modelos/arenas.json"))
	return arenas


func monta(d: Drone, c: CameraVoo) -> void:
	drone = d
	camera = c
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	for i in 7:
		var r := Rival.new()
		r.monta([1, 3, 4, 2, 0, 3, 1][i], Rival.CORES[i])
		r.visible = false
		add_child(r)
		_rivais.append(r)
	_mm_itens = _multi(null, 48)
	_mm_tiros = _multi(null, MAX_TIROS)
	var q := QuadMesh.new()
	q.size = Vector2.ONE
	var mt := ShaderMaterial.new()
	mt.shader = load("res://shaders/tiro.gdshader")
	q.material = mt
	_mm_tiros.multimesh.mesh = q
	var cil := CylinderMesh.new()
	cil.top_radius = 1.0
	cil.bottom_radius = 1.0
	cil.height = 70.0
	cil.radial_segments = 96
	cil.rings = 1
	cil.cap_top = false
	cil.cap_bottom = false
	var ma := ShaderMaterial.new()
	ma.shader = load("res://shaders/anel.gdshader")
	cil.material = ma
	_parede = MeshInstance3D.new()
	_parede.mesh = cil
	_parede.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_parede)
	_ex = Explosoes.new()
	add_child(_ex)
	para()


func _multi(m: Mesh, n: int) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.use_colors = true
	mm.mesh = m
	mm.instance_count = n
	mm.visible_instance_count = 0
	var no := MultiMeshInstance3D.new()
	no.multimesh = mm
	no.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	no.custom_aabb = AABB(Vector3(-600, -60, -600), Vector3(1200, 260, 1200))
	add_child(no)
	return no


## Desenha tudo uma vez, na carga, para o aparelho preparar os efeitos.
func aquece(p: Vector3) -> void:
	visible = true
	_parede.visible = true
	_parede.position = p
	_parede.scale = Vector3(6, 1, 6)
	_ex.explode(p + Vector3(0, 1, 0))
	_ex.faisca(p)
	for n in ["moeda", "carga"]:
		_mm_itens.multimesh.mesh = _malha(n)
		_mm_itens.multimesh.visible_instance_count = 1
		_mm_itens.multimesh.set_instance_transform(0, Transform3D(Basis(), p))
		_mm_itens.multimesh.set_instance_custom_data(0, Color(1, 0, 0))
	_mm_tiros.multimesh.visible_instance_count = 1
	_mm_tiros.multimesh.set_instance_transform(0, Transform3D(Basis(), p))
	_mm_tiros.multimesh.set_instance_custom_data(0, Color(1, 0, 0))


static func _malha(n: String) -> Mesh:
	var cena: Node = (load("res://modelos/%s.glb" % n) as PackedScene).instantiate()
	var m: Mesh = cena.find_children("*", "MeshInstance3D", true, false)[0].mesh
	cena.free()
	for i in m.get_surface_count():
		m.surface_set_material(i, Materiais.pega(m.surface_get_material(i).resource_name))
	return m


func para() -> void:
	correndo = false
	visible = false
	tipo = ""
	em_batalha = false
	mira = -1
	_tiros.clear()
	for r in _rivais:
		r.visible = false


# ------------------------------------------------------------------ preparação

func _grafo(i: int) -> AStar3D:
	if not _astar.has(i):
		var a := AStar3D.new()
		var q: Dictionary = lista()[i]
		a.reserve_space(q.nos.size())
		for k in q.nos.size():
			a.add_point(k, Mundo.v3(q.nos[k]))
		for l in q.liga:
			a.connect_points(int(l[0]), int(l[1]))
		_astar[i] = a
	return _astar[i]


## Sorteia lugares de largada, itens e pilotos. Devolve onde o jogador nasce.
func prepara(qual: String, i: int, semente := 0) -> Dictionary:
	_r.seed = semente if semente != 0 else randi()
	tipo = qual
	arena = lista()[i]
	em_batalha = qual == "batalha"
	arena.i = i
	visible = true
	correndo = false
	tempo = 0.0
	mira = -1
	_recarga = 0.0
	_parado = 0.0
	_tiros.clear()
	pilotos.clear()
	var c := Mundo.v3(arena.centro)
	_c0 = c
	anel_c = c
	anel_r = arena.raio
	var a := _grafo(i)
	# largada: oito pontos espalhados em volta do centro
	var giro := _r.randf() * TAU
	var usados := {}
	for k in 8:
		var an := giro + TAU * k / 8.0
		var alvo: Vector3 = c + Vector3(cos(an), 0, sin(an)) * arena.raio * 0.62
		alvo.y = c.y + 5.0
		var no := -1
		var melhor := 1e9
		for q in a.get_point_ids():
			var e := a.get_point_position(q).distance_squared_to(alvo) + (1e6 if usados.has(q) else 0.0)
			if e < melhor:
				melhor = e
				no = q
		usados[no] = true
		var p := a.get_point_position(no)
		var rumo := atan2(p.x - c.x, p.z - c.z)
		if k == 0:
			spawn = {p = p, r = rumo}
			pilotos.append({nome = "Você", cor = Color(1.0, 0.52, 0.16), p = p, vel = Vector3.ZERO, vivo = true, energia = 100.0, abates = 0, pontos = 0, quando = 0.0, no = drone, pos = 0, t_ia = 0.0, alvo = -1, tiro = 0.0, item = -1, nivel = 1.0})
		else:
			var r := _rivais[k - 1]
			r.visible = true
			r.coloca(p, rumo)
			var niv: float = [1.0, 0.86, 0.72, 0.58, 0.46, 0.34, 0.22][k - 1]
			r.veloz = lerpf(4.8, 8.8, niv) if tipo == "moedas" else lerpf(6.0, 9.0, niv)
			r.pressa = 0.0
			pilotos.append({nome = Rival.NOMES[k - 1], cor = Rival.CORES[k - 1], p = p, vel = Vector3.ZERO, vivo = true, energia = 100.0, abates = 0, pontos = 0, quando = 0.0, no = r, pos = 0, t_ia = _r.randf_range(0.0, 0.6), alvo = -1, tiro = _r.randf_range(1.0, 2.5), item = -1, nivel = niv, foge = -1})
	_espalha_itens(a, 30 if tipo == "moedas" else 11)
	_mm_itens.multimesh.mesh = _malha("moeda" if tipo == "moedas" else "carga")
	_parede.visible = tipo == "batalha"
	if tipo == "batalha":
		# o anel termina em volta de um ponto livre, perto do meio da região
		var no := a.get_closest_point(c + Vector3(_r.randf_range(-0.35, 0.35), 0, _r.randf_range(-0.35, 0.35)) * arena.raio + Vector3(0, 6, 0))
		_c1 = a.get_point_position(no)
		_c1.y = c.y
	_classifica()
	_desenha()
	return spawn


func _espalha_itens(a: AStar3D, n: int) -> void:
	itens.clear()
	var ids := Array(a.get_point_ids())
	for i in range(ids.size() - 1, 0, -1): # embaralha com o sorteio da partida
		var j := _r.randi() % (i + 1)
		var t = ids[i]
		ids[i] = ids[j]
		ids[j] = t
	var folga := 15.0
	while itens.size() < n and folga > 4.0:
		for k in ids:
			if itens.size() >= n:
				break
			var p := a.get_point_position(k)
			var ok: bool = p.distance_to(spawn.p) > 9.0
			for q in itens:
				if p.distance_squared_to(q.p) < folga * folga:
					ok = false
					break
			if ok:
				itens.append({p = p, no = k, falta = 0.0, tam = 1.0})
		folga *= 0.8


func larga() -> void:
	correndo = true


# ------------------------------------------------------------------ quadro a quadro

func passo(dt: float) -> void:
	if tipo == "":
		return
	if not correndo: # na contagem e depois do fim os rivais só pairam ou terminam a manobra
		for r in _rivais:
			if r.visible:
				r.anda(dt)
		return
	tempo += dt
	var eu := pilotos[0]
	eu.p = drone.global_position
	eu.vel = drone.vel
	for i in range(1, pilotos.size()):
		var q := pilotos[i]
		if not q.vivo:
			continue
		q.t_ia -= dt
		if tipo == "moedas":
			_pensa_moedas(i, q)
		else:
			_pensa_batalha(i, q, dt)
		q.no.anda(dt)
		q.p = q.no.position
		q.vel = q.no.vel
	_itens(dt)
	if tipo == "moedas":
		_classifica()
		if tempo >= TEMPO_MOEDAS:
			_fim()
		return
	_anel(dt)
	if not correndo:
		return
	_recarga = maxf(0.0, _recarga - dt)
	_t_mira -= dt
	if _t_mira <= 0.0:
		_t_mira = 0.05
		mira = _procura_alvo()
	var mexe := absf(Comandos.lado) + absf(Comandos.frente) + absf(Comandos.sobe) + absf(Comandos.giro) + absf(Comandos.inclina)
	_parado = 0.0 if mexe > 0.02 or Comandos.atira else _parado + dt
	if _recarga <= 0.0 and Comandos.ativo and (Comandos.atira or (automatico and mira >= 0 and _parado < 2.0)):
		_recarga = CADENCIA
		_atira_jogador()
	_meio_passo = not _meio_passo
	if _meio_passo:
		_voa_tiros(dt * 2.0)


func _process(_dt: float) -> void:
	if visible and tipo != "":
		_desenha()


func _rota(q: Dictionary, no: int) -> void:
	var a := _grafo(arena.i)
	var r: Rival = q.no
	var ini := r.destino if r.chegou() and r.destino >= 0 else a.get_closest_point(r._guia)
	if not r.chegou(): # continua do próximo ponto da rota atual: não corta caminho por dentro de paredes
		ini = a.get_closest_point(r.rota[0])
	var resto := PackedVector3Array() if r.chegou() else PackedVector3Array([r.rota[0]])
	var c := a.get_point_path(ini, no)
	if c.is_empty():
		return
	if not resto.is_empty() and resto[0].distance_squared_to(c[0]) < 0.01:
		resto = PackedVector3Array()
	resto.append_array(c)
	r.rota = resto
	r.destino = no


# ------------------------------------------------------------------ itens

func _itens(dt: float) -> void:
	for i in itens.size():
		var t := itens[i]
		if t.falta > 0.0:
			t.falta -= dt
			if t.falta <= 0.0 and tipo == "batalha" and _plano(t.p, anel_c) > anel_r - 3.0:
				t.falta = 2.0 # cargas só voltam dentro do anel
			continue
		t.tam = minf(1.0, t.tam + dt * 4.0)
		for k in pilotos.size():
			var q := pilotos[k]
			if not q.vivo or q.p.distance_squared_to(t.p) > (3.2 if k == 0 else 1.7):
				continue
			if tipo == "batalha":
				if q.energia >= 100.0:
					continue
				q.energia = minf(100.0, q.energia + CURA)
				t.falta = VOLTA_CARGA
			else:
				q.pontos += 1
				q.quando = tempo
				t.falta = VOLTA_MOEDA
			t.tam = 0.0
			pegou.emit(k)
			break


func _pensa_moedas(i: int, q: Dictionary) -> void:
	var r: Rival = q.no
	if q.item >= 0:
		# apanhou, perdeu para outro ou não alcançou: leva um instante para escolher a próxima (é o que separa os bons dos distraídos)
		if itens[q.item].falta > 0.0 or (r.chegou() and q.t_ia < -2.0):
			q.item = -1
			q.t_ia = lerpf(1.9, 0.45, q.nivel) * _r.randf_range(0.6, 1.4)
		return
	if q.t_ia > 0.0:
		return
	var melhor := 1e9
	for k in itens.size():
		if itens[k].falta > 0.0:
			continue
		var c: float = r.position.distance_to(itens[k].p) + _r.randf_range(0.0, lerpf(26.0, 8.0, q.nivel))
		for o in range(1, pilotos.size()):
			if o != i and pilotos[o].item == k:
				c += 18.0
		if c < melhor:
			melhor = c
			q.item = k
	q.t_ia = 0.5
	if q.item >= 0:
		_rota(q, itens[q.item].no)


func _classifica() -> void:
	var o := range(pilotos.size())
	o.sort_custom(func(a, b):
		var x := pilotos[a]
		var y := pilotos[b]
		if x.pontos != y.pontos:
			return x.pontos > y.pontos
		return x.quando < y.quando) # empate: vence quem chegou primeiro à pontuação
	for k in o.size():
		pilotos[o[k]].pos = k + 1


func lider() -> Dictionary:
	for q in pilotos:
		if q.pos == 1:
			return q
	return pilotos[0]


# ------------------------------------------------------------------ batalha

static func _plano(a: Vector3, b: Vector3) -> float:
	return Vector2(a.x - b.x, a.z - b.z).length()


func vivos() -> int:
	var n := 0
	for q in pilotos:
		n += int(q.vivo)
	return n


## Segundos até o anel começar a fechar (zero depois disso).
func anel_falta() -> float:
	return maxf(0.0, ANEL_ESPERA - tempo)


func _anel(dt: float) -> void:
	var f := clampf((tempo - ANEL_ESPERA) / (ANEL_FECHA - ANEL_ESPERA), 0.0, 1.0)
	anel_c = _c0.lerp(_c1, f)
	anel_r = lerpf(arena.raio, ANEL_MIN, pow(f, 0.85))
	if tempo > ANEL_FECHA + 25.0: # ninguém decide: o anel some e a energia acaba
		anel_r = maxf(0.0, ANEL_MIN - (tempo - ANEL_FECHA - 25.0) * 0.7)
	var queima := 5.0 + 7.0 * f
	for i in pilotos.size():
		var q := pilotos[i]
		if q.vivo and _plano(q.p, anel_c) > anel_r:
			_fere(i, queima * dt, -1)
			if not correndo:
				return


func fora_do_anel() -> bool:
	return tipo == "batalha" and _plano(pilotos[0].p, anel_c) > anel_r


func _livre(a: Vector3, b: Vector3) -> bool:
	_raio.from = a
	_raio.to = b
	_raio.exclude = [drone.get_rid()]
	return get_world_3d().direct_space_state.intersect_ray(_raio).is_empty()


## Mira assistida: o rival mais perto do centro da tela, sem parede no meio. Na vertical a folga é maior, porque o drone não empina.
func _procura_alvo() -> int:
	var b := Basis(Vector3.UP, drone.rumo) * Basis(Vector3.RIGHT, deg_to_rad(camera.inclinacao))
	var melhor := 1.0
	var r := -1
	for i in range(1, pilotos.size()):
		var q := pilotos[i]
		if not q.vivo:
			continue
		var e: Vector3 = q.p - drone.global_position
		var d := e.length()
		if d > MIRA_LONGE:
			continue
		var l := b.inverse() * (e / d)
		if l.z >= 0.0:
			continue
		var h := atan2(l.x, -l.z)
		var v := asin(clampf(l.y, -1.0, 1.0))
		var nota := Vector2(h / deg_to_rad(12.0), v / deg_to_rad(30.0)).length() + d * 0.002 - (0.12 if i == mira else 0.0)
		if nota < melhor and _livre(drone.global_position, q.p):
			melhor = nota
			r = i
	return r


## Onde mirar para o tiro encontrar um alvo em movimento.
static func _antecipa(de: Vector3, p: Vector3, v: Vector3) -> Vector3:
	var t := de.distance_to(p) / V_TIRO
	return p + v * t


func _atira_jogador() -> void:
	var b := Basis(Vector3.UP, drone.rumo) * Basis(Vector3.RIGHT, deg_to_rad(camera.inclinacao))
	var de: Vector3 = drone.global_position + b * Vector3(0, -0.05, -0.55)
	var dir := -b.z
	if mira >= 0:
		# a assistência aponta, mas não garante: quanto mais longe, mais tiros se perdem
		var solto := 0.042 * de.distance_to(pilotos[mira].p)
		dir = (_antecipa(de, pilotos[mira].p, pilotos[mira].vel) + Vector3(_r.randfn(0.0, solto), _r.randfn(0.0, solto * 0.7), _r.randfn(0.0, solto)) - de).normalized()
	_dispara(0, de, dir)
	Sons.toca("tiro", randf_range(0.96, 1.05), 0.55)
	Comandos.vibra(0.18, 0.03)


func _dispara(quem: int, de: Vector3, dir: Vector3) -> void:
	if _tiros.size() >= MAX_TIROS:
		_tiros.pop_front()
	_tiros.append({p = de, v = dir * V_TIRO, de = quem, vida = ALCANCE / V_TIRO, ini = de})


func _voa_tiros(dt: float) -> void:
	var esp := get_world_3d().direct_space_state
	var i := 0
	while i < _tiros.size():
		var t := _tiros[i]
		var b: Vector3 = t.p + t.v * dt
		t.vida -= dt
		var morre: bool = t.vida <= 0.0
		_raio.from = t.p
		_raio.to = b
		_raio.exclude = [drone.get_rid()]
		var bate := esp.intersect_ray(_raio)
		if bate:
			b = bate.position
			morre = true
		for k in pilotos.size():
			var q := pilotos[k]
			if k == t.de or not q.vivo:
				continue
			if Geometry3D.get_closest_point_to_segment(q.p, t.p, b).distance_squared_to(q.p) < (0.42 if k == 0 else 0.72):
				b = q.p
				morre = true
				bate = {}
				if k == 0:
					ferido.emit(t.ini, DANO_NO_JOGADOR)
				_fere(k, DANO_JOGADOR if t.de == 0 else (DANO_NO_JOGADOR if k == 0 else DANO_ENTRE_RIVAIS), t.de)
				_ex.faisca(b)
				if not correndo:
					return
				break
		if bate:
			_ex.faisca(bate.position)
		if morre:
			_tiros.remove_at(i)
		else:
			t.p = b
			i += 1


func _fere(k: int, quanto: float, de: int) -> void:
	var q := pilotos[k]
	q.energia -= quanto
	if q.energia > 0.0:
		if k > 0 and de >= 0: # atingido: acelera e muda de rumo
			q.no.pressa = 1.8
			q.foge = de
			q.t_ia = 0.0
		if de == 0:
			acertou.emit(false)
		return
	q.energia = 0.0
	q.vivo = false
	q.pos = vivos() + 1
	_ex.explode(q.p)
	if de >= 0:
		pilotos[de].abates += 1
	if k > 0:
		q.no.visible = false
	if de == 0:
		acertou.emit(true)
	var resta := vivos()
	if k == 0:
		_fim()
	elif resta == 1:
		pilotos[0].pos = 1
		_fim()
	else:
		aviso.emit("Você derrubou %s" % q.nome if de == 0 else ("%s caiu fora do anel" % q.nome if de < 0 else "%s derrubou %s" % [pilotos[de].nome, q.nome]), "Restam %d" % resta)


func _pensa_batalha(i: int, q: Dictionary, dt: float) -> void:
	var r: Rival = q.no
	q.tiro -= dt
	# escolhe para onde ir
	if q.t_ia <= 0.0:
		q.t_ia = lerpf(1.7, 0.9, q.nivel) * _r.randf_range(0.8, 1.3)
		var a := _grafo(arena.i)
		var folga: float = anel_r - _plano(q.p, anel_c)
		# quem está mais fácil de atacar: perto, à vista e sem outros em cima
		var melhor := 1e9
		q.alvo = -1
		for k in pilotos.size():
			var o := pilotos[k]
			if k == i or not o.vivo:
				continue
			var c: float = q.p.distance_to(o.p) + _r.randf_range(0.0, 22.0)
			var outros := 0
			for z in range(1, pilotos.size()):
				if z != i and pilotos[z].vivo and pilotos[z].alvo == k:
					c += 12.0
					outros += 1
			if k == 0 and outros >= 2 and vivos() > 4: # o jogador nunca vira alvo de todos ao mesmo tempo
				c += 500.0
			if c < melhor:
				melhor = c
				q.alvo = k
		var meta := Vector3.INF
		if folga < 9.0:
			var v: Vector3 = anel_c - q.p
			v.y = 0.0
			meta = q.p + v.normalized() * (anel_r * 0.55 + 8.0 - folga)
		elif q.energia < 45.0:
			var perto := 60.0
			for t in itens:
				if t.falta <= 0.0 and _plano(t.p, anel_c) < anel_r - 2.0 and q.p.distance_to(t.p) < perto:
					perto = q.p.distance_to(t.p)
					meta = t.p
		if meta == Vector3.INF and q.foge >= 0: # escapa de lado de quem o acertou, e revida
			var l: Vector3 = (q.p - pilotos[q.foge].p).cross(Vector3.UP).normalized() * (1.0 if _r.randf() < 0.5 else -1.0)
			meta = q.p + l * 20.0 + Vector3(0, _r.randf_range(-6.0, 8.0), 0)
			if pilotos[q.foge].vivo and _r.randf() < 0.6:
				q.alvo = q.foge
			if _plano(meta, anel_c) > anel_r - 4.0:
				meta = anel_c + Vector3(0, meta.y - anel_c.y, 0)
		q.foge = -1
		if meta == Vector3.INF and q.alvo >= 0:
			var o: Dictionary = pilotos[q.alvo]
			var an := _r.randf() * TAU
			meta = o.p + Vector3(cos(an), 0, sin(an)) * _r.randf_range(18.0, 34.0) + Vector3(0, _r.randf_range(-3.0, 5.0), 0)
			var pl := meta - anel_c
			pl.y = 0.0
			if pl.length() > anel_r - 5.0:
				var y := meta.y
				meta = anel_c + pl.normalized() * maxf(0.0, anel_r - 6.0)
				meta.y = y
		if meta != Vector3.INF:
			var no := a.get_closest_point(meta)
			if no != r.destino:
				_rota(q, no)
	# aponta e atira
	if q.alvo >= 0 and pilotos[q.alvo].vivo:
		var o: Dictionary = pilotos[q.alvo]
		var d: float = q.p.distance_to(o.p)
		r.olhar = o.p if d < 60.0 else null
		if q.tiro <= 0.0:
			q.tiro = lerpf(1.7, 0.9, q.nivel) * _r.randf_range(0.75, 1.35)
			if d < 44.0 and tempo > 5.0 and _livre(q.p, o.p):
				var de: Vector3 = q.p + (o.p - q.p).normalized() * 0.6
				var m := _antecipa(de, o.p, o.vel * _r.randf_range(0.5, 1.05))
				var erro: float = (lerpf(0.054, 0.030, q.nivel) + 0.0024 * o.vel.length()) * d # quem se mexe é difícil de acertar
				m += Vector3(_r.randfn(0.0, erro), _r.randfn(0.0, erro * 0.7), _r.randfn(0.0, erro))
				_dispara(i, de, (m - de).normalized())
				Sons.toca_em("tiro", de, _r.randf_range(0.78, 0.9), 0.8)
	else:
		r.olhar = null


# ------------------------------------------------------------------ desenho e fim

func _desenha() -> void:
	var mm := _mm_itens.multimesh
	var n := 0
	for t in itens:
		if t.falta > 0.0:
			continue
		mm.set_instance_transform(n, Transform3D(Basis(), t.p))
		mm.set_instance_custom_data(n, Color(t.tam, 0, 0))
		n += 1
	mm.visible_instance_count = n
	mm = _mm_tiros.multimesh
	n = 0
	for t in _tiros:
		mm.set_instance_transform(n, Transform3D(Basis.looking_at(t.v.normalized(), Vector3.UP if absf(t.v.normalized().y) < 0.99 else Vector3.RIGHT), t.p))
		mm.set_instance_color(n, Color(1.0, 0.42, 0.10) if t.de == 0 else Color(0.25, 0.65, 1.0))
		mm.set_instance_custom_data(n, Color(1.0, 0, 0))
		n += 1
	mm.visible_instance_count = n
	if tipo == "batalha":
		_parede.position = Vector3(anel_c.x, _c0.y + 28.0, anel_c.z)
		_parede.scale = Vector3(maxf(anel_r, 0.01), 1.0, maxf(anel_r, 0.01))


func _fim() -> void:
	correndo = false
	mira = -1
	_tiros.clear()
	if tipo == "moedas":
		_classifica()
	else: # quem ainda voa fica à frente; entre eles, mais abates e mais energia
		var o := range(pilotos.size()).filter(func(k): return pilotos[k].vivo)
		o.sort_custom(func(a, b): return pilotos[a].abates > pilotos[b].abates or (pilotos[a].abates == pilotos[b].abates and pilotos[a].energia > pilotos[b].energia))
		for k in o.size():
			pilotos[o[k]].pos = k + 1
	var tab := pilotos.duplicate()
	tab.sort_custom(func(a, b): return a.pos < b.pos)
	terminou.emit({tipo = tipo, pos = pilotos[0].pos, venceu = pilotos[0].pos == 1, pontos = pilotos[0].pontos, abates = pilotos[0].abates, tempo = tempo, arena = arena.nome,
		tabela = tab.map(func(q): return {nome = q.nome, pontos = q.pontos, abates = q.abates, eu = q.no == drone})})
