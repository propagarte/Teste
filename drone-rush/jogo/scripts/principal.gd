extends Node3D
## Junta tudo: carrega o mundo, troca de modo, liga câmera, clima, festival, HUD e qualidade gráfica.

## Vistas desenhadas durante o carregamento: [posição, para onde olha].
const AQUECE := [[Vector3(0, 6, 24), Vector3(0, 3, -20)], [Vector3(0, 1.8, -37), Vector3(0.6, 1.4, -41)], [Vector3(-20, 5, -125), Vector3(0, 0, -160)], [Vector3(0, 9, -285), Vector3(0, 8, -352)],
	[Vector3(-24, 10, -376), Vector3(40, 10, -310)], [Vector3(1.5, 3.4, -343), Vector3(0, 2.6, -352)],
	[Vector3(186, 5, -300), Vector3(290, 8, -300)], [Vector3(284, 14, -262), Vector3(330, 6, -330)], [Vector3(246, 3, -318), Vector3(246, 3, -340)], [Vector3(202, 3, -280), Vector3(202, 2, -250)],
	[Vector3(-236, 12, 6), Vector3(-236, 9, 30)], [Vector3(-262, 9.5, 46), Vector3(-262, 8.5, 38)], [Vector3(-300, 4, 62), Vector3(-306, 4, 36)],
	[Vector3(142, 6, 181), Vector3(190, 4, 250)], [Vector3(176, 3, 248.6), Vector3(190, 2, 249)], [Vector3(258, 9, 283), Vector3(340, 8, 270)], [Vector3(100, 5, 330), Vector3(110, 1, 268)]]
const LUGARES := [
	{nome = "Rua da Varanda", p = Vector3(0, 5, 23), r = 0.0},
	{nome = "Praça da Igreja", p = Vector3(24, 7, 3), r = -PI / 2},
	{nome = "Ponte de Pedra", p = Vector3(0, 9, -112), r = 0.0},
	{nome = "Festival Aurora", p = Vector3(0, 6, -238), r = 0.0},
	{nome = "Distrito Neon", p = Vector3(160, 6.5, -299.5), r = -PI / 2},
	{nome = "Vale dos Trilhos", p = Vector3(-236, 10.8, 3), r = PI},
	{nome = "Porto Azul", p = Vector3(141.8, 5.8, 181), r = PI + 0.146},
	{nome = "Viaduto do Vale", p = Vector3(-297, 10.0, 44.3), r = -PI / 2, so_corrida = true},
]
const ARCOS_TREINO := [[0, 5.0, 12, 2.1], [0, 5.4, 1, 2.1], [0, 5.8, -10, 2.1]]

var mundo: Mundo
var clima: Clima
var drone: Drone
var camera: CameraVoo
var corridas: Array[Corrida] = []
var corrida: Corrida         ## a pista escolhida
var arcos_treino: Corrida
var partida: Partida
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
var _largou := true     ## falso durante a contagem de três
var em_pausa := false   ## menu aberto por cima do voo; em rede o jogo continua por trás
var _qual := {}
var _t_alerta := 0.0
var _anel_avisou := false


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
	_fps.position = Vector2(64, 400)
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
		var c := _nova_corrida([mundo.d.arcos, mundo.neon.d.arcos, mundo.vale.d.arcos, mundo.porto.d.arcos][i], Corrida.PISTAS[i].id)
		c.passou.connect(_passou)
		c.terminou.connect(_fim_corrida)
		corridas.append(c)
	corrida = corridas[0]
	arcos_treino = _nova_corrida(ARCOS_TREINO, "")
	arcos_treino.passou.connect(_passou_treino)
	partida = Partida.new()
	partida.process_mode = Node.PROCESS_MODE_PAUSABLE
	add_child(partida)
	partida.monta(drone, camera)
	partida.terminou.connect(_fim_partida)
	partida.aviso.connect(func(t, s): hud.diz(t, s, 2.0))
	partida.pegou.connect(_pegou)
	partida.ferido.connect(_ferido)
	partida.cai.connect(_cai)
	partida.acertou.connect(func(caiu):
		hud.acertou(caiu)
		Sons.toca("acerto", 0.8 if caiu else 1.0, 0.8)
		if caiu:
			Comandos.vibra(0.6, 0.10))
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
	hud.partida = partida
	hud.total_passagens = mundo.construcoes
	hud.botao.connect(_botao)
	mundo.festival.comecou.connect(func(n):
		if modo == "livre" and mundo.festival.presenca(camera.global_position) > 0.3:
			hud.diz("No palco: " + n, "", 3.0))
	_vila = Sons.continuo(self, "vila", "Ambiente")
	_cidade = Sons.continuo(self, "cidade", "Ambiente")
	Comandos.acao.connect(_botao)
	Comandos.controle_mudou.connect(_controle)
	Config.mudou.connect(aplica_graficos)
	Config.mudou.connect(func(): drone.vmax = _velocidade())
	drone.ligou_turbo.connect(func():
		Sons.toca("turbo", randf_range(0.95, 1.05), 0.9)
		Comandos.vibra(0.4, 0.10))
	aplica_graficos(true)
	Rede.palco = self
	Rede.meu = drone
	Rede.comecou.connect(_junto)
	Rede.acabou.connect(func(_m):
		if modo != "" or tela.atual in ["sala", "fim"]:
			menu()
			tela.abre("junto"))
	Rede.entrou.connect(func(n): _gente(n + " entrou"))
	Rede.saiu.connect(func(n): _gente(n + " saiu"))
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
		partida.aquece(v[0].move_toward(v[1], 5.0))
		for i in 3:
			await get_tree().process_frame
	partida.para()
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
	em_pausa = false
	hud.assiste = false
	camera.segue = null
	modo = ""
	_larga += 1
	_para_tudo()
	hud.visible = false
	Comandos.ativo = false
	drone.ativo = false
	drone.coloca(Vector3(0, 4.2, 9), 2.4)
	camera.orbita = true
	camera.aplica_visao()
	hud.solta_tudo()
	tela.abre("menu", true)


func _para_tudo() -> void:
	corrida.para()
	arcos_treino.para()
	partida.para()
	treino.etapa = -1
	drone.limites = Drone.LIMITES
	drone.teto = Drone.TETO


## O dono da sala deu a largada, ou chamou todos de volta para a sala.
func _junto(d: Dictionary) -> void:
	if d.is_empty():
		menu()
		tela.abre("sala")
		return
	var m := str(d.get("modo", ""))
	var lugar := int(d.get("lugar", 0))
	if m in ["moedas", "batalha"]:
		comeca(m, clampi(lugar, 0, Partida.lista().size() - 1), d)
	elif m == "corrida":
		comeca(m, Corrida.PISTAS[clampi(lugar, 0, Corrida.PISTAS.size() - 1)].lugar, d)
	else:
		comeca("livre", clampi(lugar, 0, LUGARES.size() - 2), d)


func _gente(t: String) -> void:
	Sons.toca("entrou")
	if modo != "":
		hud.diz(t, "", 1.8)


## Sirene curta quando o anel começa a fechar e enquanto o drone está do lado de fora.
func _alerta_anel(dt: float) -> void:
	_t_alerta -= dt
	if not _anel_avisou and partida.anel_falta() <= 0.0:
		_anel_avisou = true
		_t_alerta = 0.0
	elif not partida.fora_do_anel():
		return
	if _t_alerta <= 0.0:
		_t_alerta = 1.3
		Sons.toca("alerta", 1.0, 0.7)


## Cada pessoa decola um pouco ao lado da outra.
func _lado_a_lado(l: Dictionary) -> Dictionary:
	var v := Rede.minha_vaga()
	var d := Vector3([0.0, 1.3, -1.3][v % 3], 0.0, (v / 3) * 1.4)
	return {p = l.p + Basis(Vector3.UP, l.r) * d, r = l.r}


## `lugar` é o ponto de decolagem; nas partidas, a região escolhida. `junto` é a largada combinada pelo dono da sala.
func comeca(m: String, lugar := 0, junto := {}) -> void:
	get_tree().paused = false
	em_pausa = false
	hud.assiste = false
	camera.segue = null
	modo = m
	_larga += 1
	var vez := _larga
	_inicio = lugar
	hud.solta_tudo()
	tela.fecha()
	_para_tudo()
	var disputa := m in ["moedas", "batalha"]
	var l: Dictionary = partida.prepara(m, lugar, 0, junto) if disputa else LUGARES[lugar]
	if junto and not disputa:
		l = _lado_a_lado(l)
	drone.visivel(true)
	if disputa:
		var a := partida.arena
		var meia: float = a.raio + (12.0 if m == "moedas" else 30.0)
		drone.limites = [Rect2(a.centro[0] - meia, a.centro[2] - meia, meia * 2.0, meia * 2.0)] as Array[Rect2]
		drone.teto = a.centro[1] + 46.0
	if m == "corrida":
		for i in corridas.size():
			if Corrida.PISTAS[i].lugar == lugar:
				corrida = corridas[i]
		hud.corrida = corrida
	drone.vmax = _velocidade()
	drone.turbo_livre = m == "livre"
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
	_largou = true
	mundo.atualiza(l.p, 0.0, true)
	clima.atualiza(l.p, true)
	if m == "livre":
		if lugar == 0 and not junto:
			_rota(3)
	elif m == "treino":
		drone.coloca(Vector3(0, 5, 23), 0.0)
		treino.comeca(drone.global_position, drone.rumo)
	elif m == "corrida":
		var rec = Config.d.recordes.get(corrida.pista)
		hud.recorde = rec.tempo if rec else 0.0
		corrida.prepara(l.p, not junto)
		if await _contagem(vez, ""):
			corrida.larga()
	elif disputa:
		if await _contagem(vez, "Junte mais moedas que os rivais" if m == "moedas" else "Vence o último drone no ar"):
			partida.larga()


## Três, dois, um. Devolve falso se o jogador saiu no meio.
func _contagem(vez: int, dica: String) -> bool:
	Comandos.ativo = false
	_largou = false
	_anel_avisou = false
	if dica != "":
		hud.diz(dica, "", 2.4)
	for t in ["3", "2", "1"]:
		hud.grande = t
		Sons.toca("toque", 0.8)
		await get_tree().create_timer(0.8, false).timeout
		if vez != _larga:
			return false
	hud.grande = ""
	hud.diz("Vai!", "", 0.9)
	Sons.toca("arco", 1.5)
	Comandos.ativo = true
	_largou = true
	return true


func _velocidade() -> float:
	return Drone.V_TREINO if modo == "treino" else Drone.V_LIVRE * (Rede.velocidade if Rede.em_jogo else Config.d.velocidade)


func _rota(i: int) -> void:
	hud.destino = LUGARES[i].p
	hud.destino_nome = LUGARES[i].nome


func pausa(p := true, qual := "pausa") -> void:
	if modo == "" or (p and em_pausa) or tela.atual == "fim":
		return
	hud.solta_tudo()
	em_pausa = p
	get_tree().paused = p and not Rede.em_jogo # em rede ninguém para o voo dos outros: o drone só fica pairando
	hud.visible = not p
	Comandos.ativo = not p and _largou and not hud.assiste
	if p:
		tela.pos_drone = drone.global_position
		tela.rumo_drone = drone.rumo
		tela.abre(qual, true)
	else:
		tela.fecha()


func _pediu(a: String, v) -> void:
	match a:
		"modo": comeca(v)
		"moedas", "batalha": comeca(a, v)
		"correr": comeca("corrida", Corrida.PISTAS[v].lugar)
		"continuar": pausa(false) if modo != "" else menu()
		"recomecar":
			if Rede.em_jogo:
				_larga_junto()
			else:
				comeca(modo, _inicio)
		"criar_sala": Rede.cria(v)
		"entrar_sala": Rede.entra(v, Rede.salas[v].porta)
		"codigo_sala": Rede.entra_codigo(v)
		"largar": _larga_junto()
		"voltar_sala": Rede.volta_sala()
		"sair_sala":
			Rede.sai()
			menu()
			tela.abre("junto")
		"ate_amigo":
			pausa(false)
			_ate_amigo()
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
		"proxima_musica": mundo.festival.toca_proxima()


## Só o dono da sala: sorteia e dá a largada para todos.
func _larga_junto() -> void:
	if not Rede.dono:
		return
	var m: String = Rede.MODOS[Rede.escolha.modo]
	Rede.larga(partida.sorteia(Rede.escolha.lugar, m, Rede.jogadores.size()) if m in ["moedas", "batalha"] else {})


## No voo livre em rede, leva o drone para onde está a pessoa mais próxima.
func _ate_amigo() -> void:
	if modo != "livre":
		return
	var perto := 1e9
	var qual = null
	for q in Rede.outros():
		var d: float = q.no.position.distance_to(drone.global_position)
		if q.no.visible and d < perto:
			perto = d
			qual = q
	if qual:
		drone.coloca(qual.no.position, qual.no.rotation.y)
		passagens.salta(qual.no.position)
		camera.aplica_visao()


func _botao(n: String) -> void:
	if not pronto:
		return
	if modo == "":
		if n == "pausa" and tela.atual == "menu" and Comandos.controle >= 0 and Input.is_joy_button_pressed(Comandos.controle, JOY_BUTTON_START):
			comeca("livre")
		return
	if em_pausa:
		if n == "pausa":
			pausa(false)
		return
	if hud.assiste:
		if n == "pausa":
			pausa()
		return
	if n.begins_with("lente:"):
		camera.inclina_por(n.get_slice(":", 1).to_float())
		return
	match n:
		"pausa": pausa()
		"mapa": pausa(true, "mapa")
		"camera": camera.alterna()
		"auto": Config.muda("tiro_auto", 0 if partida.automatico else (1 if hud.mostra_toque else 2))
		"limpar":
			hud.limpo = not hud.limpo
			if hud.limpo:
				hud.diz("Tela limpa", "Continue pilotando; toque no centro para voltar", 1.8)
		"precisao": Comandos.precisao_toque = not Comandos.precisao_toque
		"turbo": Comandos.toque_turbo = not Comandos.toque_turbo
		"solo": camera.solo()
		"nivelar": camera.nivela()
		"lente_cima": camera.inclina_por(10.0)
		"lente_baixo": camera.inclina_por(-10.0)
		"reposicionar": _reposiciona()


func _reposiciona() -> void:
	if not drone.ativo or modo == "" or modo == "batalha": # na batalha não há fuga
		return
	if modo == "moedas":
		if _largou:
			drone.coloca(partida.spawn.p, partida.spawn.r)
			passagens.salta(partida.spawn.p)
			camera.aplica_visao()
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
			if modo != "" and not em_pausa and tela.atual == "":
				pausa()
			elif tela.atual == "menu":
				get_tree().quit()
			elif tela.atual == "sala":
				_pediu("sair_sala", null)
			elif tela.atual == "fim":
				if not Rede.em_jogo:
					menu()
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
	if Rede.em_jogo and i + 1 < corrida.arcos.size():
		Rede.avancei(i + 1, corrida.tempo, false)


func _fim_corrida(r: Dictionary) -> void:
	r.total = corrida.arcos.size()
	r.junto = Rede.em_jogo
	if Rede.em_jogo:
		Rede.avancei(r.total, r.tempo, true)
	Sons.toca("fim")
	Comandos.ativo = false
	hud.visible = false
	modo = "corrida"
	camera.fpv = false
	camera.orbita = true
	camera.aplica_visao()
	tela.resultado(r)


func _pegou(quem: int) -> void:
	if quem != 0:
		return
	if modo == "moedas":
		Sons.toca("moeda", 1.0 + 0.02 * (partida.pilotos[0].pontos % 8))
		Comandos.vibra(0.35, 0.05)
		hud.ganhou_moeda()
	else:
		Sons.toca("carga")
		hud.diz("Energia recuperada", "", 1.0)


func _ferido(de: Vector3, _quanto: float) -> void:
	hud.feriu(de)
	Sons.toca("colisao", 1.5, 0.45)
	Comandos.vibra(0.6, 0.08)
	camera.treme(0.22)


## Em rede, quem cai vira plateia: a câmera acompanha quem ainda voa até a batalha acabar.
func _cai() -> void:
	hud.solta_tudo()
	Comandos.ativo = false
	drone.ativo = false
	drone.vel = Vector3.ZERO
	drone.visivel(false)
	camera.treme(1.0)
	hud.assiste = true
	hud.diz("Drone destruído", "Assistindo até o fim", 2.4)
	_acompanha()


func _acompanha() -> void:
	var melhor = null
	for q in partida.pilotos: # de preferência, uma pessoa
		if q.vivo and q.no and q.no != drone and (melhor == null or (melhor.bot and not q.bot)):
			melhor = q
	camera.segue = melhor.no if melhor else null
	hud.assistido = melhor.nome if melhor else ""


func _fim_partida(r: Dictionary) -> void:
	if r.junto:
		_fim_junto(r)
		return
	var vez := _larga
	var chave := "%s:%s" % [r.tipo, r.arena]
	var antes: int = int(Config.d.partidas.get(chave, 0))
	r.antes = antes
	if r.tipo == "moedas":
		r.recorde = r.pontos > antes
		Config.d.partidas[chave] = maxi(antes, r.pontos)
	else:
		r.vitorias = antes + int(r.venceu)
		Config.d.partidas[chave] = r.vitorias
	Config.salva()
	Comandos.ativo = false
	hud.solta_tudo()
	if r.tipo == "batalha" and not partida.pilotos[0].vivo:
		drone.ativo = false
		drone.vel = Vector3.ZERO
		drone.visivel(false)
		camera.treme(1.0)
		hud.diz("Drone destruído", "", 1.6)
	else:
		hud.diz("Você venceu" if r.venceu else "Fim da partida", "", 1.6)
	Sons.toca("fim", 1.0 if r.venceu else 0.8)
	await get_tree().create_timer(1.7, false).timeout
	if vez != _larga:
		return
	hud.visible = false
	drone.visivel(true)
	drone.ativo = true
	camera.fpv = false
	camera.orbita = true
	camera.aplica_visao()
	tela.resultado(r)


## Fim de partida em rede: os recordes de quem joga sozinho não mudam.
func _fim_junto(r: Dictionary) -> void:
	var vez := _larga
	Comandos.ativo = false
	hud.solta_tudo()
	var quem: Array = r.tabela.filter(func(q): return q.pos == 1)
	hud.diz("Você venceu" if r.venceu else ("%s venceu" % quem[0].nome if quem else "Fim da partida"), "", 1.8)
	Sons.toca("fim", 1.0 if r.venceu else 0.8)
	await get_tree().create_timer(1.9, false).timeout
	if vez != _larga:
		return
	em_pausa = false
	hud.visible = false
	hud.assiste = false
	camera.segue = null
	drone.visivel(true)
	drone.ativo = true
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
	nomes.merge(Vale.NOMES)
	nomes.merge(Porto.NOMES)
	hud.diz(nomes.get(tipo, "Casa atravessada"), "%d de %d travessias" % [total, mundo.construcoes])
	Sons.toca("centro", 1.0, 0.7)
	Comandos.vibra(0.5, 0.08)


func _nome_area(p: Vector3) -> String:
	if Neon.distancia(p) < 4.0:
		return "Distrito Neon"
	if p.x < -160.0:
		return "Vale dos Trilhos"
	if p.z > 160.0:
		return "Porto Azul"
	return "Festival Aurora" if p.z < -206.0 else ("Canal da Ponte" if p.z < -122.0 else "Vila do Sol")


# ------------------------------------------------------------------ quadro a quadro

func _physics_process(dt: float) -> void:
	if Rede.em_jogo:
		Rede.passo(dt)
	if modo == "" or get_tree().paused or not drone or not (drone.ativo or hud.assiste):
		return
	if hud.assiste and (camera.segue == null or not is_instance_valid(camera.segue) or not camera.segue.visible):
		_acompanha()
	var p := drone.global_position if drone.ativo else camera.global_position
	passagens.passo(p)
	corrida.passo(p, drone.rumo, dt)
	partida.automatico = Config.d.tiro_auto == 2 or (Config.d.tiro_auto == 1 and hud.mostra_toque)
	partida.passo(dt)
	if modo == "batalha" and partida.correndo and drone.ativo:
		_alerta_anel(dt)
	mundo.neon.fisica(p, dt)
	mundo.vale.fisica(dt)
	mundo.porto.fisica(dt)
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
		mundo.noite = clima.noite
		mundo.atualiza(p, dt)
		mundo.lampadas(clima.lampada)
		mundo.festival.atualiza(p, dt, clima.noite)
		drone.farol(clima.noite if drone.ativo else 0.0)
	var som_neon := 0.0 if get_tree().paused else 0.62 * mundo.neon.peso
	_cidade.volume_linear = move_toward(_cidade.volume_linear, som_neon, dt)
	_vila.volume_linear = move_toward(_vila.volume_linear, 0.0 if get_tree().paused else 0.55 * smoothstep(-175.0, -95.0, p.z) * smoothstep(230.0, 150.0, p.x) * lerpf(0.4, 1.0, smoothstep(-260.0, -150.0, p.x)) * smoothstep(260.0, 130.0, p.z), dt)
	_trilha(p, dt)
	_adapta(dt)


## Escolhe a música de fundo pela região ou pela partida; perto do palco ela some e fica só a banda.
func _trilha(p: Vector3, dt: float) -> void:
	var m := Sons.musicas
	var show: float = mundo.festival.presenca(p)
	if modo == "" or modo == "menu":
		m.lugar = "menu"
		show = 0.0
	elif modo == "corrida" or modo == "batalha":
		m.lugar = modo
	else:
		m.lugar = {"Distrito Neon": "neon", "Vale dos Trilhos": "vale", "Porto Azul": "porto"}.get(_nome_area(p), "vila")
	m.peso = 1.0 - show
	Sons.recua_drone(1.0 if camera.orbita else maxf(show * 0.8, 0.5 if camera.dentro else 0.0), dt)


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
