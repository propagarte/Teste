extends Node3D
## Junta tudo: carrega o mundo, troca de modo, liga câmera, clima, festival, HUD e qualidade gráfica.

## Vistas desenhadas durante o carregamento: [posição, para onde olha].
const AQUECE := [[Vector3(0, 6, 24), Vector3(0, 3, -20)], [Vector3(0, 1.8, -37), Vector3(0.6, 1.4, -41)], [Vector3(-20, 5, -125), Vector3(0, 0, -160)], [Vector3(0, 9, -285), Vector3(0, 8, -352)],
	[Vector3(-24, 10, -376), Vector3(40, 10, -310)], [Vector3(1.5, 3.4, -343), Vector3(0, 2.6, -352)],
	[Vector3(186, 5, -300), Vector3(290, 8, -300)], [Vector3(284, 14, -262), Vector3(330, 6, -330)], [Vector3(246, 3, -318), Vector3(246, 3, -340)], [Vector3(202, 3, -280), Vector3(202, 2, -250)]]
const LUGARES := [
	{nome = "Rua da Varanda", p = Vector3(0, 5, 23), r = 0.0},
	{nome = "Praça da Igreja", p = Vector3(24, 7, 3), r = -PI / 2},
	{nome = "Ponte de Pedra", p = Vector3(0, 9, -112), r = 0.0},
	{nome = "Festival Aurora", p = Vector3(0, 6, -238), r = 0.0},
	{nome = "Distrito Neon", p = Vector3(160, 6.5, -299.5), r = -PI / 2},
]
const ARCOS_TREINO := [[0, 5.0, 12, 2.1], [0, 5.4, 1, 2.1], [0, 5.8, -10, 2.1]]

var mundo: Mundo
var clima: Clima
var drone: Drone
var camera: CameraVoo
var corridas: Array[Corrida] = []
var corrida: Corrida         ## a pista escolhida
var arcos_treino: Corrida
var treino := Treino.new()
var passagens: Passagens
var hud: Hud
var tela: Interface
var modo := ""
var pronto := false
var _escala := 1.0
var _t_adapta := 0.0
var _soma := 0.0
var _soma_cpu := 0.0
var _n := 0
var _pior := 0.0
var _folga := 0.0      ## segundos seguidos dentro da meta
var _aperto_t := 0.0   ## segundos seguidos abaixo da meta
var _provou := 0.0     ## uma melhoria acabou de ser tentada
var _espera := 0.0     ## tempo até poder tentar outra
var _fps: Label
var _inicio := 0
var _area := ""
var _vila: AudioStreamPlayer
var _cidade: AudioStreamPlayer
var _larga := 0
var _qual := {}


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	get_tree().quit_on_go_back = false
	Input.use_accumulated_input = false
	var cv := CanvasLayer.new()
	add_child(cv)
	hud = Hud.new()
	hud.visible = false
	cv.add_child(hud)
	tela = Interface.new()
	tela.lugares = LUGARES
	cv.add_child(tela)
	_fps = Label.new()
	_fps.position = Vector2(64, 340)
	_fps.add_theme_font_size_override("font_size", 16)
	_fps.modulate = Color(1, 1, 1, 0.75)
	cv.add_child(_fps)
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	clima = Clima.new()
	add_child(clima)
	camera = CameraVoo.new()
	camera.position = Vector3(0, 6, 40)
	add_child(camera)
	camera.make_current()
	get_viewport().disable_3d = true  # nada de desenhar o mundo pela metade enquanto carrega
	await get_tree().process_frame
	await get_tree().process_frame
	mundo = Mundo.new()
	mundo.process_mode = Node.PROCESS_MODE_PAUSABLE
	mundo.progresso.connect(tela.progresso)
	add_child(mundo)
	await mundo.monta()
	drone = Drone.new()
	drone.process_mode = Node.PROCESS_MODE_PAUSABLE
	add_child(drone)
	drone.bateu.connect(_bateu)
	camera.drone = drone
	camera.mundo = mundo
	for i in Corrida.PISTAS.size():
		var c := _nova_corrida([mundo.d.arcos, mundo.neon.d.arcos][i], Corrida.PISTAS[i].id)
		c.passou.connect(_passou)
		c.terminou.connect(_fim_corrida)
		corridas.append(c)
	corrida = corridas[0]
	arcos_treino = _nova_corrida(ARCOS_TREINO, "")
	arcos_treino.passou.connect(_passou_treino)
	passagens = Passagens.new(mundo.vaos)
	passagens.completou.connect(_travessia)
	treino.avancou.connect(func(_e):
		Sons.toca("arco", 1.2)
		Comandos.vibra(0.35, 0.05)
		if treino.etapa == 5:
			arcos_treino.prepara(drone.global_position)
			arcos_treino.larga())
	treino.concluiu.connect(_fim_treino)
	hud.drone = drone
	hud.camera = camera
	hud.corrida = corrida
	hud.total_passagens = mundo.construcoes
	hud.botao.connect(_botao)
	_vila = Sons.continuo(self, "vila")
	_cidade = Sons.continuo(self, "cidade")
	Comandos.acao.connect(_botao)
	Comandos.controle_mudou.connect(_controle)
	Config.mudou.connect(aplica_graficos)
	aplica_graficos(true)
	tela.pediu.connect(_pediu)
	tela.prepara()
	tela.progresso(1.0, "Pronto")
	menu()
	tela.move_to_front()
	tela.segura_carga()
	clima.atualiza(camera.global_position, true)
	mundo.atualiza(drone.global_position, 0.0, true)
	get_viewport().disable_3d = false
	# alguns quadros por trás da tela de abertura para o aparelho preparar os efeitos
	if OS.has_feature("mobile"):
		await _aquece()
	else:
		await get_tree().process_frame
	tela.solta_carga()
	pronto = true


## Desenha uma vez, escondido e em baixa resolução, cada tipo de cena do jogo: assim nenhum efeito é preparado no meio do voo.
func _aquece() -> void:
	var cam := Camera3D.new()
	cam.fov = 100.0
	cam.far = camera.far
	cam.attributes = camera.attributes
	add_child(cam)
	cam.make_current()
	get_viewport().scaling_3d_scale = 0.4
	for v in AQUECE:
		cam.position = v[0]
		cam.look_at(v[1])
		clima.atualiza(v[0], true)
		mundo.atualiza(v[0], 0.0, true)
		mundo.lampadas(clima.lampada)
		mundo.festival.aquece()
		mundo.festival.atualiza(v[0], 0.016, clima.noite)
		for i in 3:
			await get_tree().process_frame
	cam.queue_free()
	camera.make_current()
	clima.atualiza(camera.global_position, true)
	mundo.atualiza(drone.global_position, 0.0, true)
	mundo.lampadas(clima.lampada)
	aplica_graficos(true)
	for i in 2:
		await get_tree().process_frame


func _nova_corrida(lista: Array, pista: String) -> Corrida:
	var c := Corrida.new()
	c.pista = pista
	c.oficial = pista != ""
	c.process_mode = Node.PROCESS_MODE_PAUSABLE
	add_child(c)
	c.monta(lista)
	return c


# ------------------------------------------------------------------ modos

func menu() -> void:
	get_tree().paused = false
	modo = ""
	_larga += 1
	corrida.para()
	arcos_treino.para()
	treino.etapa = -1
	hud.visible = false
	Comandos.ativo = false
	drone.ativo = false
	drone.coloca(Vector3(0, 4.2, 9), 2.4)
	camera.orbita = true
	camera.aplica_visao()
	hud.solta_tudo()
	tela.abre("menu", true)


func comeca(m: String, lugar := 0) -> void:
	get_tree().paused = false
	modo = m
	_larga += 1
	var vez := _larga
	_inicio = lugar
	var l: Dictionary = LUGARES[lugar]
	hud.solta_tudo()
	tela.fecha()
	corrida.para()
	arcos_treino.para()
	if m == "corrida":
		for i in corridas.size():
			if Corrida.PISTAS[i].lugar == lugar:
				corrida = corridas[i]
		hud.corrida = corrida
	treino.etapa = -1
	drone.vmax = Drone.V_TREINO if m == "treino" else Drone.V_LIVRE
	drone.coloca(l.p, l.r)
	drone.ativo = true
	camera.orbita = false
	camera.nivela()
	camera.aplica_visao()
	_area = ""
	passagens.zera(l.p)
	hud.modo = m
	hud.passagens = 0
	hud.destino = null
	hud.instrucao = ""
	hud.grande = ""
	hud.visible = true
	Comandos.precisao_toque = false
	Comandos.ativo = true
	mundo.atualiza(l.p, 0.0, true)
	clima.atualiza(l.p, true)
	if m == "livre":
		if lugar == 0:
			_rota(3)
	elif m == "treino":
		drone.coloca(Vector3(0, 5, 23), 0.0)
		treino.comeca(drone.global_position, drone.rumo)
	elif m == "corrida":
		Comandos.ativo = false
		var rec = Config.d.recordes.get(corrida.pista)
		hud.recorde = rec.tempo if rec else 0.0
		corrida.prepara(l.p)
		for t in ["3", "2", "1"]:
			hud.grande = t
			Sons.toca("toque", 0.8)
			await get_tree().create_timer(0.8, false).timeout
			if vez != _larga:
				return
		hud.grande = ""
		hud.diz("Vai!", "", 0.9)
		Sons.toca("arco", 1.5)
		Comandos.ativo = true
		corrida.larga()


func _rota(i: int) -> void:
	hud.destino = LUGARES[i].p
	hud.destino_nome = LUGARES[i].nome


func pausa(p := true, qual := "pausa") -> void:
	if modo == "" or (p and get_tree().paused):
		return
	hud.solta_tudo()
	get_tree().paused = p
	hud.visible = not p
	Comandos.ativo = not p and not (modo == "corrida" and not corrida.correndo)
	if p:
		tela.pos_drone = drone.global_position
		tela.rumo_drone = drone.rumo
		tela.abre(qual, true)
	else:
		tela.fecha()


func _pediu(a: String, v) -> void:
	match a:
		"modo": comeca(v)
		"correr": comeca("corrida", Corrida.PISTAS[v].lugar)
		"continuar": pausa(false) if modo != "" else menu()
		"recomecar": comeca(modo, _inicio)
		"reposicionar":
			pausa(false)
			_reposiciona()
		"sem_rota":
			hud.destino = null
			pausa(false)
		"menu": menu()
		"rota":
			_rota(v)
			pausa(false)
		"decolar": comeca("livre", v)


func _botao(n: String) -> void:
	if not pronto:
		return
	if modo == "":
		if n == "pausa" and tela.atual == "menu" and Comandos.controle >= 0 and Input.is_joy_button_pressed(Comandos.controle, JOY_BUTTON_START):
			comeca("livre")
		return
	if get_tree().paused:
		if n == "pausa":
			pausa(false)
		return
	if n.begins_with("lente:"):
		camera.inclina_por(n.get_slice(":", 1).to_float())
		return
	match n:
		"pausa": pausa()
		"mapa": pausa(true, "mapa")
		"camera": camera.alterna()
		"limpar":
			hud.limpo = not hud.limpo
			if hud.limpo:
				hud.diz("Tela limpa", "Continue pilotando; toque no centro para voltar", 1.8)
		"precisao": Comandos.precisao_toque = not Comandos.precisao_toque
		"solo": camera.solo()
		"nivelar": camera.nivela()
		"lente_cima": camera.inclina_por(10.0)
		"lente_baixo": camera.inclina_por(-10.0)
		"reposicionar": _reposiciona()


func _reposiciona() -> void:
	if not drone.ativo or modo == "":
		return
	var alvo: Vector3 = LUGARES[_inicio].p
	var rumo: float = LUGARES[_inicio].r
	if modo == "corrida":
		if not corrida.correndo:
			return
		# na corrida, volta para logo depois do último arco cruzado; o relógio continua
		if corrida.atual > 0:
			var a := corrida.arcos[corrida.atual - 1]
			alvo = a.p + a.n * 1.2
			rumo = atan2(-a.n.x, -a.n.z)
	elif modo == "livre":
		var perto := 1e9
		for l in LUGARES:
			var d: float = l.p.distance_to(drone.global_position)
			if d < perto:
				perto = d
				alvo = l.p
				rumo = l.r
	drone.coloca(alvo, rumo)
	if modo == "corrida":
		corrida._antes = alvo
	passagens.salta(alvo)
	camera.aplica_visao()


func _notification(o: int) -> void:
	if not pronto:
		return
	match o:
		NOTIFICATION_WM_GO_BACK_REQUEST:
			if modo != "" and not get_tree().paused:
				pausa()
			elif tela.atual == "menu":
				get_tree().quit()
			else:
				tela.volta()
		NOTIFICATION_APPLICATION_PAUSED, NOTIFICATION_APPLICATION_FOCUS_OUT:
			if OS.has_feature("mobile"):
				Config.salva()
				if modo != "" and drone.ativo and tela.atual == "":
					pausa()


func _controle(ligado: bool, nome: String) -> void:
	hud.mostra_toque = not ligado
	if ligado:
		hud.diz("Controle conectado", nome)
		if tela.atual != "":
			tela._foca()
	elif modo != "" and drone.ativo:
		pausa()


# ------------------------------------------------------------------ acontecimentos

func _bateu(f: float) -> void:
	Sons.toca("colisao", randf_range(0.9, 1.1), clampf(f / 9.0, 0.25, 1.0))
	Comandos.vibra(clampf(f / 9.0, 0.3, 1.0), 0.12)
	camera.treme(clampf(f / 11.0, 0.2, 0.9))


func _passou(i: int, centro: bool) -> void:
	Sons.toca("centro" if centro else "arco", pow(2.0, Corrida.NOTAS[i % Corrida.NOTAS.size()] / 24.0))
	Comandos.vibra(0.7 if centro else 0.35, 0.06)
	if centro:
		hud.diz("No centro", "", 0.7)


func _fim_corrida(r: Dictionary) -> void:
	r.total = corrida.arcos.size()
	Sons.toca("fim")
	Comandos.ativo = false
	hud.visible = false
	modo = "corrida"
	camera.fpv = false
	camera.orbita = true
	camera.aplica_visao()
	tela.resultado(r)


func _passou_treino(_i: int, _c: bool) -> void:
	treino.arcos_feitos += 1
	Sons.toca("arco", 1.0 + treino.arcos_feitos * 0.12)
	Comandos.vibra(0.35, 0.06)


func _fim_treino() -> void:
	Config.muda("treino_feito", true)
	Sons.toca("fim")
	Comandos.ativo = false
	hud.visible = false
	hud.instrucao = ""
	hud.destino = null
	camera.orbita = true
	camera.aplica_visao()
	tela.resultado({treino = true})


func _travessia(tipo: String, total: int) -> void:
	hud.passagens = total
	if modo != "livre":
		return
	Config.d.casas_max = maxi(Config.d.casas_max, total)
	var nomes := {"ponte": "Por baixo da ponte", "portal": "Bem-vindo ao Festival", "palco": "Pelo palco", "igreja": "Por dentro da igreja", "coreto": "Pelo coreto",
		"neon_portico": "Bem-vindo ao Distrito Neon", "neon_galeria": "Pela galeria", "neon_atrio": "Pelo vão da torre", "neon_mercado": "Por dentro do mercado", "neon_estacionamento": "Pelo estacionamento",
		"neon_estacao": "Pela estação do monotrilho", "neon_passarela": "Pela passarela", "neon_viaduto": "Por baixo do viaduto"}
	hud.diz(nomes.get(tipo, "Casa atravessada"), "%d de %d travessias" % [total, mundo.construcoes])
	Sons.toca("centro", 1.0, 0.7)
	Comandos.vibra(0.5, 0.08)


func _nome_area(p: Vector3) -> String:
	if Neon.distancia(p) < 4.0:
		return "Distrito Neon"
	return "Festival Aurora" if p.z < -206.0 else ("Canal da Ponte" if p.z < -122.0 else "Vila do Sol")


# ------------------------------------------------------------------ quadro a quadro

func _physics_process(dt: float) -> void:
	if modo == "" or get_tree().paused or not drone or not drone.ativo:
		return
	var p := drone.global_position
	passagens.passo(p)
	corrida.passo(p, drone.rumo, dt)
	mundo.neon.fisica(p, dt)
	arcos_treino.passo(p, drone.rumo, dt)
	if modo == "treino" and treino.etapa >= 0:
		treino.passo(drone, dt)
		hud.instrucao = treino.texto()
		hud.destino = arcos_treino.arcos[arcos_treino.atual].p if treino.etapa == 5 and arcos_treino.correndo else null
		hud.destino_nome = ""
	if modo == "livre":
		if hud.destino != null and p.distance_to(hud.destino) < 14.0:
			hud.destino = null
		var a := _nome_area(p)
		if a != _area:
			if a == "Festival Aurora" and _area != "":
				mundo.festival.solta_fogos(5)
			_area = a
			if hud.destino_nome == a:
				hud.destino = null
			hud.diz(a, "", 3.2)


func _process(dt: float) -> void:
	if not pronto:
		return
	var p := camera.global_position
	if not get_tree().paused:
		clima.atualiza(p)
		clima.adapta_olho(camera.dentro, dt)
		mundo.atualiza(p, dt)
		mundo.lampadas(clima.lampada)
		mundo.festival.atualiza(p, dt, clima.noite)
		drone.farol(clima.noite if drone.ativo else 0.0)
	var som_neon := 0.0 if get_tree().paused else 0.62 * mundo.neon.peso
	_cidade.volume_linear = move_toward(_cidade.volume_linear, som_neon, dt)
	_vila.volume_linear = move_toward(_vila.volume_linear, 0.0 if get_tree().paused else 0.55 * smoothstep(-175.0, -95.0, p.z) * smoothstep(230.0, 150.0, p.x), dt)
	_adapta(dt)


# ------------------------------------------------------------------ gráficos

func aplica_graficos(tudo := false) -> void:
	var q := [Config.d.qualidade, Config.d.fps]
	if tudo or _qual.get("q") != q:
		_qual.q = q
		Config.aperto = 0
		var n := Config.nivel()
		var v := get_viewport()
		v.msaa_3d = Viewport.MSAA_4X if n.msaa == 2 else Viewport.MSAA_2X
		v.mesh_lod_threshold = n.lod
		_escala = n.escala
		v.scaling_3d_scale = _escala
		Engine.max_fps = Config.d.fps
		clima.aplica_qualidade()
		mundo.aplica_qualidade()
		mundo.festival.aplica_qualidade()
	if not Config.d.adaptavel:
		_escala = Config.nivel().escala
		get_viewport().scaling_3d_scale = _escala
	_fps.visible = Config.d.mostra_fps
	if pronto:
		clima.atualiza(camera.global_position, true)


## A cada meio segundo compara os quadros entregues com a meta. Se faltar, baixa a resolução 3D (gargalo na placa de vídeo) ou simplifica a cena
## (gargalo no processador, ou resolução já no mínimo). Com folga por alguns segundos, devolve a qualidade; se a tentativa derrubar os quadros, desiste dela por um tempo.
func _adapta(dt: float) -> void:
	var vp := get_viewport()
	_soma += RenderingServer.viewport_get_measured_render_time_gpu(vp.get_viewport_rid())
	_soma_cpu += RenderingServer.viewport_get_measured_render_time_cpu(vp.get_viewport_rid()) + RenderingServer.get_frame_setup_time_cpu() + Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0
	_n += 1
	_t_adapta += dt
	_pior = maxf(_pior, dt)
	if _t_adapta < 0.5:
		return
	var gpu := _soma / _n
	var cpu := _soma_cpu / _n
	var fps := _n / _t_adapta
	var trecho := _t_adapta
	var pior := _pior
	_soma = 0.0
	_soma_cpu = 0.0
	_n = 0
	_t_adapta = 0.0
	_pior = 0.0
	if _fps.visible:
		_fps.text = "%d qps   GPU %.1f ms   CPU %.1f ms   nitidez %d%%%s\n%d desenhos   %d mil triângulos" % [roundi(fps), gpu, cpu, roundi(_escala * 100), "   cena -%d" % Config.aperto if Config.aperto else "",
			Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME) / 1000.0)]
	if get_tree().paused:
		_folga = 0.0
		return
	if modo != "" and drone.ativo:
		_anota(_nome_area(drone.global_position), trecho, fps, gpu, cpu, pior)
	if not Config.d.adaptavel:
		return
	var alvo: float = Config.nivel().escala
	var minimo := minf(0.45, alvo)
	var quadro: float = 1000.0 / Config.d.fps
	_espera = maxf(0.0, _espera - trecho)
	if fps < Config.d.fps * 0.93:
		_folga = 0.0
		_aperto_t += trecho
		if _provou > 0.0: # a última melhoria foi demais: volta atrás e só tenta de novo daqui a pouco
			_espera = 25.0
		if _aperto_t < 1.0 and fps > Config.d.fps * 0.8:
			return # um tropeço isolado não muda nada
		_aperto_t = 0.0
		var na_gpu := gpu > quadro * 0.6 or gpu < 0.05
		if na_gpu and _escala > minimo + 0.01:
			# o custo cai com a área: desce de uma vez para o tamanho que cabe
			var f := sqrt(clampf(quadro * 0.85 / maxf(gpu, 0.1), 0.5, 0.97)) if gpu > 0.05 else 0.9
			_muda_escala(maxf(minimo, _escala * f))
		elif Config.aperto < 2:
			Config.aperto += 1
			_aplica_cena()
	else:
		_aperto_t = 0.0
		_folga += trecho
		_provou = maxf(0.0, _provou - trecho)
		if _folga >= 4.0 and _espera <= 0.0 and (gpu < quadro * 0.72 or gpu < 0.05):
			_folga = 0.0
			_provou = 3.0
			if _escala < minf(alvo, 0.6):
				_muda_escala(minf(alvo, _escala + 0.06))
			elif Config.aperto > 0 and gpu < quadro * 0.6:
				Config.aperto -= 1
				_aplica_cena()
			elif _escala < alvo:
				_muda_escala(minf(alvo, _escala + 0.06))


func _muda_escala(x: float) -> void:
	_escala = x
	get_viewport().scaling_3d_scale = x


## Simplifica ou devolve detalhes da cena: sombras, árvores, casas, grama e pessoas.
func _aplica_cena() -> void:
	get_viewport().mesh_lod_threshold = Config.cena().lod
	clima.aplica_qualidade()
	mundo.aplica_qualidade()
	mundo.festival.aplica_qualidade()


## Guarda a fluidez de cada região, para o relatório em Ajustes.
func _anota(area: String, t: float, fps: float, gpu: float, cpu: float, pior: float) -> void:
	var m: Dictionary = tela.medidas.get_or_add(area, {t = 0.0, q = 0.0, gpu = 0.0, cpu = 0.0, esc = 0.0, min = 999.0, pior = 0.0})
	m.t += t
	m.q += fps * t
	m.gpu += gpu * t
	m.cpu += cpu * t
	m.esc += _escala * t
	if m.t > 3.0: # os primeiros segundos incluem a chegada
		m.min = minf(m.min, fps)
		m.pior = maxf(m.pior, pior * 1000.0)
