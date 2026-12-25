class_name Partida
extends Node3D
## Partidas contra sete pilotos virtuais, num trecho delimitado do mapa.
## Moedas: 90 segundos, quem junta mais vence. Batalha: tiros de energia, anel que encolhe, vence o último ativo.
## Em rede, o dono da sala apita: move os pilotos virtuais, desconta a energia e conta o que houve. Cada pessoa resolve no próprio
## aparelho o que depende do que ela vê: os próprios tiros e os itens que tocou.

signal terminou(r: Dictionary)
signal aviso(texto: String, sub: String)
signal pegou(quem: int)            ## moeda ou carga apanhada
signal ferido(de: Vector3, quanto: float)  ## o jogador levou um tiro
signal acertou(derrubou: bool)     ## o jogador acertou alguém
signal cai()                       ## em rede: o jogador saiu da batalha, mas ela continua

const TEMPO_MOEDAS := 90.0
const VOLTA_MOEDA := 7.0
const VOLTA_CARGA := 14.0
const CURA := 25.0
const DANO_JOGADOR := 25.0         ## cada acerto direto do jogador
const DANO_NO_JOGADOR := 12.0
const DANO_ENTRE_RIVAIS := 11.0
const DANO_ENTRE_PESSOAS := 17.0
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
var papel := ""                      ## "" sozinho; "dono" ou "visita" numa partida em rede
var correndo := false
var tempo := 0.0
var _da_vaga := {}                   ## número da vaga na sala -> posição em "pilotos"
var _t_placar := 0.0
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
var _br: Brilho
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
	_br = Brilho.new()
	_br.drone = d
	_br.camera = c
	add_child(_br)
	Rede.evento.connect(_recebe)
	Rede.pedido.connect(_atende)
	Rede.largou_vaga.connect(_sumiu)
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
	_br.estoura(p)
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
	papel = ""
	pilotos.clear()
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


## Sorteio da partida: oito largadas em volta do centro, os itens e o ponto onde o anel termina, tudo como número de ponto do grafo.
func sorteia(i: int, qual: String, gente := 1, semente := 0) -> Dictionary:
	_r.seed = semente if semente != 0 else randi()
	var ar: Dictionary = lista()[i]
	var c := Mundo.v3(ar.centro)
	var a := _grafo(i)
	var giro := _r.randf() * TAU
	var usados := {}
	for k in 8:
		var an := giro + TAU * k / 8.0
		var alvo: Vector3 = c + Vector3(cos(an), 0, sin(an)) * ar.raio * 0.62
		alvo.y = c.y + 5.0
		var no := -1
		var melhor := 1e9
		for q in a.get_point_ids():
			var e := a.get_point_position(q).distance_squared_to(alvo) + (1e6 if usados.has(q) else 0.0)
			if e < melhor:
				melhor = e
				no = q
		usados[no] = true
	# o anel termina em volta de um ponto livre, perto do meio da região
	var fim := a.get_closest_point(c + Vector3(_r.randf_range(-0.35, 0.35), 0, _r.randf_range(-0.35, 0.35)) * ar.raio + Vector3(0, 6, 0))
	var largada := usados.keys()
	var perto := []
	for k in gente:
		perto.append(a.get_point_position(largada[k * 8 / gente]))
	return {largada = largada, itens = _espalha_itens(a, 30 if qual == "moedas" else 11, perto), fim = fim}


## Monta a partida. Sozinho, sorteia tudo; em rede, `junto` traz o sorteio e a lista de pilotos feitos pelo dono. Devolve onde o jogador nasce.
func prepara(qual: String, i: int, semente := 0, junto := {}) -> Dictionary:
	var plano: Dictionary = junto.plano if junto else sorteia(i, qual, 1, semente)
	papel = "" if junto.is_empty() else ("dono" if Rede.dono else "visita")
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
	_t_placar = 0.0
	_tiros.clear()
	pilotos.clear()
	_da_vaga.clear()
	for r in _rivais:
		r.visible = false
	var c := Mundo.v3(arena.centro)
	_c0 = c
	anel_c = c
	anel_r = arena.raio
	var a := _grafo(i)
	var vagas: Array = junto.vagas.duplicate() if junto else range(8).map(func(k): return {id = 0, vaga = k, bot = k, largada = k})
	if junto: # o jogador é sempre o primeiro da própria lista
		vagas.sort_custom(func(x, y): return int(x.vaga == Rede.minha_vaga()) > int(y.vaga == Rede.minha_vaga()))
	for v: Dictionary in vagas:
		var p := a.get_point_position(plano.largada[v.largada])
		var rumo := atan2(p.x - c.x, p.z - c.z)
		var q := {nome = "Você", cor = Color(1.0, 0.52, 0.16), p = p, vel = Vector3.ZERO, vivo = true, energia = 100.0, abates = 0, pontos = 0, quando = 0.0, no = drone, pos = 0, t_ia = 0.0, alvo = -1, tiro = 0.0, item = -1, nivel = 1.0,
			foge = -1, vaga = v.vaga, bot = v.bot > 0, longe = false, id = v.id, am = null}
		if pilotos.is_empty():
			spawn = {p = p, r = rumo}
		elif q.bot:
			var r := _rivais[v.bot - 1]
			r.visible = true
			r.coloca(p, rumo)
			q.no = r
			q.nome = Rival.NOMES[v.bot - 1]
			q.cor = Rival.CORES[v.bot - 1]
			q.nivel = [1.0, 0.86, 0.72, 0.58, 0.46, 0.34, 0.22][v.bot - 1]
			q.t_ia = _r.randf_range(0.0, 0.6)
			q.tiro = _r.randf_range(1.0, 2.5)
			r.veloz = lerpf(4.8, 8.8, q.nivel) if tipo == "moedas" else lerpf(6.0, 9.0, q.nivel)
			r.pressa = 0.0
			if papel == "dono":
				Rede.bots[q.vaga] = r
			elif papel == "visita":
				q.am = Amostras.new()
				Rede.bots[q.vaga] = q.am
		else:
			q.longe = true
			q.nome = v.nome
			q.cor = Config.CORES_DRONE[v.cor]
			q.no = Rede.jogadores[v.id].no if Rede.jogadores.has(v.id) else null
			if q.no:
				q.no.coloca(p, rumo)
		_da_vaga[v.vaga] = pilotos.size()
		pilotos.append(q)
	itens.clear()
	for k: int in plano.itens:
		itens.append({p = a.get_point_position(k), no = k, falta = 0.0, tam = 1.0, pedi = 0.0})
	_mm_itens.multimesh.mesh = _malha("moeda" if tipo == "moedas" else "carga")
	_parede.visible = tipo == "batalha"
	if tipo == "batalha":
		_c1 = a.get_point_position(plano.fim)
		_c1.y = c.y
	_classifica()
	_desenha()
	return spawn


func _espalha_itens(a: AStar3D, n: int, longe_de: Array) -> Array:
	var r := []
	var ids := Array(a.get_point_ids())
	for i in range(ids.size() - 1, 0, -1): # embaralha com o sorteio da partida
		var j := _r.randi() % (i + 1)
		var t = ids[i]
		ids[i] = ids[j]
		ids[j] = t
	var folga := 15.0
	while r.size() < n and folga > 4.0:
		for k in ids:
			if r.size() >= n:
				break
			var p := a.get_point_position(k)
			var ok: bool = longe_de.all(func(q): return p.distance_to(q) > 9.0)
			for q in r:
				if not ok or p.distance_squared_to(a.get_point_position(q)) < folga * folga:
					ok = false
					break
			if ok:
				r.append(k)
		folga *= 0.8
	return r


func larga() -> void:
	correndo = true


# ------------------------------------------------------------------ quadro a quadro

func passo(dt: float) -> void:
	if tipo == "":
		return
	if not correndo: # na contagem e depois do fim os rivais só pairam ou terminam a manobra
		for q in pilotos:
			if q.bot and q.no.visible:
				if papel == "visita":
					_segue(q, dt)
				else:
					q.no.anda(dt)
		return
	tempo += dt
	var eu := pilotos[0]
	eu.p = drone.global_position
	eu.vel = drone.vel
	for i in range(1, pilotos.size()):
		var q := pilotos[i]
		if not q.vivo or (q.longe and not is_instance_valid(q.no)):
			continue
		if q.longe or papel == "visita":
			if q.bot:
				_segue(q, dt)
			q.p = q.no.position
			q.vel = q.no.vel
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
	if papel == "dono":
		_t_placar -= dt
		if _t_placar <= 0.0:
			_t_placar = 0.1
			var b := PackedFloat32Array()
			for q in pilotos:
				b.append_array([q.vaga, q.energia, float(q.vivo), q.abates, q.pontos, q.quando])
			Rede.placar(tempo, b)
	if tipo == "moedas":
		_classifica()
		if tempo >= TEMPO_MOEDAS and papel != "visita":
			_fim()
		return
	_anel(dt)
	if not correndo:
		return
	_recarga = maxf(0.0, _recarga - dt)
	_t_mira -= dt
	if not eu.vivo: # em rede a batalha segue sem ele
		mira = -1
	elif _t_mira <= 0.0:
		_t_mira = 0.05
		mira = _procura_alvo()
	var mexe := absf(Comandos.lado) + absf(Comandos.frente) + absf(Comandos.sobe) + absf(Comandos.giro) + absf(Comandos.inclina)
	_parado = 0.0 if mexe > 0.02 or Comandos.atira else _parado + dt
	if _recarga <= 0.0 and eu.vivo and Comandos.ativo and (Comandos.atira or (automatico and mira >= 0 and _parado < 2.0)):
		_recarga = CADENCIA
		_atira_jogador()
	_meio_passo = not _meio_passo
	if _meio_passo:
		_voa_tiros(dt * 2.0)


## Na visita, o piloto virtual fica onde o dono disse.
func _segue(q: Dictionary, dt: float) -> void:
	if q.am.tem():
		q.no.mostra(q.am.pega(), dt)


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
		t.pedi = maxf(0.0, t.pedi - dt)
		for k in (1 if papel == "visita" else pilotos.size()):
			var q := pilotos[k]
			if not q.vivo or q.longe or q.p.distance_squared_to(t.p) > (3.2 if k == 0 else 1.7) or (tipo == "batalha" and q.energia >= 100.0):
				continue
			if papel == "visita": # pede ao dono: se dois tocarem na mesma moeda, ela é de quem o dono ouvir primeiro
				if t.pedi <= 0.0:
					t.pedi = 0.4
					Rede.pede("item", [i])
				continue
			_apanha(i, k)
			break


func _apanha(i: int, k: int) -> void:
	var t := itens[i]
	var q := pilotos[k]
	if tipo == "batalha":
		q.energia = minf(100.0, q.energia + CURA)
		t.falta = VOLTA_CARGA
	else:
		q.pontos += 1
		q.quando = tempo
		t.falta = VOLTA_MOEDA
	t.tam = 0.0
	if papel == "dono":
		Rede.conta("item", [i, q.vaga])
	_br.estoura(t.p, Brilho.OURO if tipo == "moedas" else Brilho.VERDE, k == 0)
	pegou.emit(k)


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
	if papel == "visita":
		return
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
	if papel == "dono":
		Rede.conta("tiro", [pilotos[0].vaga, de, dir])
	elif papel == "visita":
		Rede.pede("tiro", [de, dir])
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
				# quem atirou é que decide se acertou: o tiro vale pelo que essa pessoa viu na tela dela
				if t.de == 0 or (papel != "visita" and pilotos[t.de].bot):
					if papel == "visita":
						Rede.pede("acerto", [q.vaga, t.ini])
					else:
						_fere(k, _dano(t.de, k), t.de, t.ini)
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


func _dano(de: int, k: int) -> float:
	if pilotos[de].bot:
		return DANO_ENTRE_RIVAIS if pilotos[k].bot else DANO_NO_JOGADOR
	return DANO_JOGADOR if pilotos[k].bot else DANO_ENTRE_PESSOAS


## Desconta a energia e decide se a batalha acabou. Só roda em quem apita: sozinho ou no dono da sala.
func _fere(k: int, quanto: float, de: int, ini := Vector3.ZERO) -> void:
	var q := pilotos[k]
	if not q.vivo:
		return
	q.energia = maxf(0.0, q.energia - quanto)
	var caiu: bool = q.energia <= 0.0
	if papel == "dono" and (de >= 0 or caiu):
		Rede.conta("dano", [q.vaga, quanto, pilotos[de].vaga if de >= 0 else -1, q.energia, ini])
	_sente(k, quanto, de, ini)
	if caiu:
		_confere_fim()


func _confere_fim() -> void:
	if not correndo or tipo != "batalha" or papel == "visita":
		return
	var gente := pilotos.filter(func(x): return x.vivo and not x.bot).size()
	if vivos() <= 1 or gente == 0:
		_fim()


## O que se vê e se ouve de um acerto, igual em todos os aparelhos.
func _sente(k: int, quanto: float, de: int, ini: Vector3) -> void:
	var q := pilotos[k]
	if k == 0 and de >= 0:
		ferido.emit(ini, quanto)
	if q.energia > 0.0:
		if q.bot and de >= 0 and papel != "visita": # atingido: acelera e muda de rumo
			q.no.pressa = 1.8
			q.foge = de
			q.t_ia = 0.0
		if de == 0:
			acertou.emit(false)
		return
	q.vivo = false
	q.pos = vivos() + 1
	_ex.explode(q.p)
	if de >= 0:
		pilotos[de].abates += 1
	if q.bot:
		q.no.visible = false
	elif q.longe and Rede.jogadores.has(q.id):
		Rede.jogadores[q.id].mostra = false
	if de == 0:
		acertou.emit(true)
	var resta := vivos()
	if k == 0:
		if papel != "":
			cai.emit()
	elif resta > 1:
		aviso.emit("Você derrubou %s" % q.nome if de == 0 else ("%s caiu fora do anel" % q.nome if de < 0 else "%s derrubou %s" % [pilotos[de].nome, q.nome]), "Restam %d" % resta)


# ------------------------------------------------------------------ em rede

func _quem(v) -> int:
	return _da_vaga.get(int(v), -1)


## Na visita: o que o dono contou.
func _recebe(n: String, a: Array) -> void:
	if tipo == "" or papel != "visita":
		return
	match n:
		"placar":
			var dif: float = a[0] - tempo
			tempo += dif if absf(dif) > 0.4 else dif * 0.15
			var b: PackedFloat32Array = a[1]
			for i in range(0, b.size() - 5, 6):
				var k := _quem(b[i])
				if k < 0:
					continue
				var q := pilotos[k]
				q.energia = b[i + 1]
				q.abates = int(b[i + 3])
				q.pontos = int(b[i + 4])
				q.quando = b[i + 5]
				if q.vivo and b[i + 2] < 0.5 and q.energia <= 0.0: # o recado da queda ainda não chegou: ele vem em seguida
					q.energia = 0.01
		"item":
			var k := _quem(a[1])
			if k >= 0 and int(a[0]) in range(itens.size()):
				_apanha(int(a[0]), k)
		"tiro":
			var k := _quem(a[0])
			if k > 0:
				_tiro_de_fora(k, a[1], a[2])
		"dano":
			var k := _quem(a[0])
			if k >= 0 and pilotos[k].vivo:
				pilotos[k].energia = a[3]
				_sente(k, a[1], _quem(a[2]), a[4])
		"fim":
			for l in a[0]:
				var k := _quem(l[0])
				if k >= 0:
					pilotos[k].pos = l[1]
					pilotos[k].pontos = l[2]
					pilotos[k].abates = l[3]
			tempo = a[1]
			_encerra()


## No dono: o que uma visita fez no aparelho dela.
func _atende(vaga: int, n: String, a: Array) -> void:
	var k := _quem(vaga)
	if tipo == "" or papel != "dono" or not correndo or k <= 0 or not pilotos[k].vivo:
		return
	match n:
		"item":
			if a.size() == 1 and a[0] is int and a[0] >= 0 and a[0] < itens.size():
				var t := itens[a[0]]
				if t.falta <= 0.15 and pilotos[k].p.distance_to(t.p) < 9.0:
					_apanha(a[0], k)
		"tiro":
			if a.size() == 2 and a[0] is Vector3 and a[1] is Vector3 and a[1].is_normalized() and a[0].distance_to(pilotos[k].p) < 12.0:
				Rede.conta("tiro", [vaga, a[0], a[1]])
				_tiro_de_fora(k, a[0], a[1])
		"acerto":
			if a.size() == 2 and a[0] is int and a[1] is Vector3:
				var o := _quem(a[0])
				if o >= 0 and o != k and pilotos[o].vivo and a[1].distance_to(pilotos[o].p) < ALCANCE + 15.0:
					_fere(o, _dano(k, o), k, a[1])


func _tiro_de_fora(k: int, de: Vector3, dir: Vector3) -> void:
	_dispara(k, de, dir)
	Sons.toca_em("tiro", de, _r.randf_range(0.78, 0.9), 0.8)


## Alguém saiu da sala no meio da partida.
func _sumiu(vaga: int) -> void:
	var k := _quem(vaga)
	if tipo == "" or k <= 0:
		return
	var q := pilotos[k]
	q.no = null
	if q.vivo:
		q.vivo = false
		q.pos = vivos() + 1
		if correndo:
			aviso.emit("%s saiu da partida" % q.nome, "")
		_confere_fim()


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
			if not o.bot and outros >= 2 and vivos() > 4: # uma pessoa nunca vira alvo de todos ao mesmo tempo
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
				if papel == "dono":
					Rede.conta("tiro", [q.vaga, de, (m - de).normalized()])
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
	if papel == "dono":
		Rede.conta("fim", [pilotos.map(func(q): return [q.vaga, q.pos, q.pontos, q.abates]), tempo])
	_encerra()


func _encerra() -> void:
	correndo = false
	mira = -1
	_tiros.clear()
	var tab := pilotos.duplicate()
	tab.sort_custom(func(a, b): return a.pos < b.pos)
	terminou.emit({tipo = tipo, pos = pilotos[0].pos, venceu = pilotos[0].pos == 1, pontos = pilotos[0].pontos, abates = pilotos[0].abates, tempo = tempo, arena = arena.nome, junto = papel != "", vivo = pilotos[0].vivo,
		tabela = tab.map(func(q): return {nome = q.nome, pontos = q.pontos, abates = q.abates, pos = q.pos, eu = q.no == drone})})
