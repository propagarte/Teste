extends Node
## Testes de voo sem tela: godot --headless --path jogo res://testes/voo.tscn

var falhas := 0
var j: Node3D


func ok(c: bool, t: String) -> void:
	print(("OK     " if c else "FALHA  ") + t)
	falhas += int(not c)


func passos(n: int) -> void:
	for i in n:
		await get_tree().physics_frame


func pilota(pontos: Array, vmax := 1.0, lim := 60.0) -> float:
	## Piloto automático simples: segue os pontos usando os mesmos comandos do jogador.
	var t := 0.0
	for q: Vector3 in pontos:
		while true:
			var d: Drone = j.drone
			var e := q - d.global_position
			if e.length() < 0.9:
				break
			var alvo_r := atan2(-e.x, -e.z) if Vector2(e.x, e.z).length() > 1.0 else d.rumo
			var dr := angle_difference(d.rumo, alvo_r)
			var loc := Basis(Vector3.UP, d.rumo).inverse() * e
			var f := minf(vmax, maxf(0.16, Vector2(e.x, e.z).length() * 0.16))
			var h := Vector2(loc.x, -loc.z)
			h = h.normalized() * f if h.length() > 0.2 else Vector2.ZERO
			Comandos.roteiro = {giro = clampf(-dr * 1.6, -1, 1), sobe = clampf(e.y * 0.6, -1, 1), frente = h.y, lado = h.x}
			await get_tree().physics_frame
			t += 1.0 / 120.0
			if t > lim:
				print("         parado em %s indo para %s" % [d.global_position, q])
				Comandos.roteiro = {}
				return -1.0
	Comandos.roteiro = {}
	return t


func corre() -> void:
	print("— corrida")
	var bateu := [0]
	j.drone.bateu.connect(func(f):
		bateu[0] += 1
		print("         toque a %.1f m/s em %s" % [f, j.drone.global_position]))
	j.comeca("corrida")
	Comandos.roteiro = {}
	while not j.corrida.correndo:
		await get_tree().physics_frame
	var fim := [{}]
	j.corrida.passou.connect(func(i, c): print("         arco %d aos %.1f s%s" % [i, j.corrida.tempo, " no centro" if c else ""]))
	j.corrida.terminou.connect(func(r): fim[0] = r)
	var rota: Array = []
	for a in j.corrida.arcos:
		rota.append(a.p - a.n * 5.0)
		rota.append(a.p - a.n * 2.0)
		rota.append(a.p + a.n * 1.5)
	var t: float = await pilota(rota, 0.75, 240.0)
	ok(not fim[0].is_empty(), "completa os 14 arcos (%s, %d no centro, %d toques)" % [Hud.relogio(fim[0].get("tempo", 0.0)), fim[0].get("centros", 0), bateu[0]])
	ok(bateu[0] == 0, "o traçado dos arcos não esbarra em nada")
	ok(Config.d.recordes.has(Corrida.PISTA) and Config.d.recordes[Corrida.PISTA].rota.size() > 50, "grava recorde e fantasma")
	ok(Config.d.eco == (fim[0].get("centros", 0) >= 3), "Eco liberado só com 3 centros")
	j.comeca("corrida")
	await passos(30)
	ok(j.corrida._rota_f.size() > 50, "a segunda corrida carrega o fantasma")



## Dedos de verdade: passam pelo mesmo caminho dos eventos de toque do Android.
func dedo(i: int, p: Vector2, aperta: bool) -> void:
	var e := InputEventScreenTouch.new()
	e.index = i
	e.position = get_viewport().get_final_transform() * p
	e.pressed = aperta
	Input.parse_input_event(e)
	await get_tree().process_frame


func arrasta(i: int, de: Vector2, ate: Vector2) -> void:
	for k in 4:
		var e := InputEventScreenDrag.new()
		e.index = i
		e.position = get_viewport().get_final_transform() * de.lerp(ate, (k + 1) / 4.0)
		Input.parse_input_event(e)
		await get_tree().process_frame


func toca(p: Vector2) -> void:
	await dedo(5, p, true)
	await dedo(5, p, false)


func toque() -> void:
	print("— toque na tela")
	Comandos.roteiro = null
	Config.d.esquema = 0
	j.comeca("livre")
	var d: Drone = j.drone
	var h: Hud = j.hud
	d.coloca(Vector3(0, 50, 60), 0.0)
	await passos(30)
	var e: Vector2 = h._centro_e
	var r: Vector2 = h._centro_d
	var meio: Vector2 = h.size * 0.5
	var bt := func(n: String) -> Vector2:
		for b in h._botoes:
			if b.n == n:
				return b.p
		return Vector2.ZERO

	await dedo(0, e, true)
	await dedo(1, r, true)
	await arrasta(0, e, e + Vector2(0, -92))
	await arrasta(1, r, r + Vector2(0, -92))
	await passos(300)
	ok(d.vel.y > 5.0 and d.vel.z < -14.0, "dois polegares ao mesmo tempo: sobe a %.1f e avança a %.1f m/s" % [d.vel.y, -d.vel.z])
	var fpv: bool = j.camera.fpv
	await toca(bt.call("camera"))
	await passos(20)
	ok(j.camera.fpv != fpv and d.vel.z < -14.0, "terceiro dedo troca a câmera sem soltar os analógicos")
	await dedo(0, e, false)
	await dedo(1, r, false)
	await passos(300)
	ok(d.vel.length() < 0.3, "soltar os dois dedos freia e paira (%.2f m/s)" % d.vel.length())

	for esq in 2:
		Config.d.esquema = esq
		d.coloca(Vector3(0, 50, 60), 0.0)
		await dedo(0, e, true)
		await arrasta(0, e, e + Vector2(92, 0))
		await passos(120)
		var ce: Array = [Comandos.lado > 0.9, Comandos.giro > 0.9]
		await dedo(0, e, false)
		await dedo(1, r, true)
		await arrasta(1, r, r + Vector2(92, 0))
		await passos(120)
		var cd: Array = [Comandos.lado > 0.9, Comandos.giro > 0.9]
		await dedo(1, r, false)
		ok(ce == [esq == 0, esq == 1] and cd == [esq == 1, esq == 0], "%s: esquerdo %s, direito %s" % [["Personalizado", "Modo 2"][esq], "desliza" if ce[0] else "gira", "desliza" if cd[0] else "gira"])
	Config.d.esquema = 0

	var i0: float = j.camera.inclinacao
	await dedo(2, meio + Vector2(0, -120), true)
	await arrasta(2, meio + Vector2(0, -120), meio + Vector2(0, 60))
	await dedo(2, meio + Vector2(0, 60), false)
	await passos(80) # a lente chega ao ângulo em meio segundo
	ok(absf(j.camera.inclinacao - i0) > 15.0, "arrastar no centro inclina a lente (%.0f°)" % (j.camera.inclinacao - i0))
	await toca(meio)
	await passos(80)
	ok(absf(j.camera.inclinacao) < 0.5, "tocar na mira nivela a lente")
	await toca(bt.call("solo"))
	await passos(80)
	ok(j.camera.inclinacao < -89.0, "botão 90° olha o chão")
	await toca(bt.call("solo"))
	await toca(bt.call("precisao"))
	await passos(5)
	ok(Comandos.precisao, "botão Precisão liga")
	await toca(bt.call("precisao"))

	await toca(bt.call("limpar"))
	await dedo(1, r, true)
	await arrasta(1, r, r + Vector2(0, -92))
	await passos(120)
	ok(h.limpo and Comandos.frente > 0.9, "tela limpa continua pilotando com os polegares")
	await dedo(1, r, false)
	await toca(meio + Vector2(0, 40))
	ok(not h.limpo, "toque no centro traz o painel de volta")

	await dedo(1, r, true)
	await arrasta(1, r, r + Vector2(0, -92))
	await toca(bt.call("pausa"))
	ok(get_tree().paused and j.tela.atual == "pausa", "botão de pausa abre o menu")
	await dedo(1, r, false)
	for k in 5:
		await get_tree().process_frame
	var c: Button = null
	for b: Button in j.tela.find_children("*", "Button", true, false):
		if b.text == "Continuar" and b.is_visible_in_tree():
			c = b
	await toca(c.get_global_rect().get_center() if c else Vector2.ZERO)
	for k in 5:
		await get_tree().process_frame
	await passos(10)
	ok(c != null and not get_tree().paused and absf(Comandos.frente) < 0.01, "tocar em Continuar retoma o voo com os analógicos soltos")
	await toca(Vector2(142, 190))
	ok(j.tela.atual == "mapa", "tocar no minimapa abre o mapa")
	j.pausa(false)
	Comandos.roteiro = {}


func _ready() -> void:
	Config.d = Config.PADRAO.duplicate(true)
	j = (load("res://cenas/principal.tscn") as PackedScene).instantiate()
	add_child(j)
	while not j.pronto:
		await get_tree().process_frame
	Engine.max_fps = 0
	Engine.time_scale = 1.0
	var d: Drone = j.drone

	var so := OS.get_cmdline_user_args()
	if so.has("corrida"):
		await corre()
		get_tree().quit()
		return
	await toque()
	if so.has("toque"):
		print("FALHAS: %d" % falhas)
		get_tree().quit(mini(falhas, 100))
		return
	print("— voo")
	j.comeca("livre")
	Comandos.roteiro = {}
	await passos(120)
	ok(d.global_position.distance_to(Vector3(0, 5, 23)) < 0.4, "paira no lugar (%.2f m de deriva)" % d.global_position.distance_to(Vector3(0, 5, 23)))
	d.coloca(Vector3(0, 60, 60), 0.0)
	Comandos.roteiro = {frente = 1.0}
	await passos(480)
	ok(absf(d.vel.length() - 16.0) < 0.6, "chega a 16 m/s (%.1f)" % d.vel.length())
	var p0 := d.global_position
	Comandos.roteiro = {}
	var n := 0
	while d.vel.length() > 0.4 and n < 600:
		await get_tree().physics_frame
		n += 1
	ok(p0.distance_to(d.global_position) < 18.0, "freia em %.1f m e %.1f s" % [p0.distance_to(d.global_position), n / 120.0])
	d.coloca(Vector3(0, 60, 60), 0.0)
	Comandos.roteiro = {frente = 1.0, precisao = true}
	await passos(300)
	ok(absf(d.vel.length() - 4.0) < 0.3, "precisão limita a 4 m/s (%.1f)" % d.vel.length())
	j.drone.vmax = Drone.V_TREINO
	Comandos.roteiro = {lado = 1.0}
	await passos(360)
	ok(absf(d.vel.length() - 9.0) < 0.5 and d.vel.x > 8.0, "treino limita a 9 m/s e o deslize vai para a direita (%.1f)" % d.vel.length())
	j.drone.vmax = Drone.V_LIVRE
	d.coloca(Vector3(0, 60, 60), 0.0)
	Comandos.roteiro = {giro = 1.0}
	await passos(60)
	ok(d.rumo < -0.3, "giro para a direita vira para a direita")

	print("— colisão")
	var bateu := [0]
	d.bateu.connect(func(f):
		bateu[0] += 1
		if bateu[0] < 6: print("         toque a %.1f m/s em %s" % [f, d.global_position]))
	d.coloca(Vector3(-3.3, 1.0, -32), 0.0)
	Comandos.roteiro = {frente = 1.0}
	await passos(300)
	ok(d.global_position.z > -37.7, "não atravessa a parede da casa (z = %.2f)" % d.global_position.z)
	ok(bateu[0] > 0, "registra o impacto")
	d.coloca(Vector3(0, 6, 20), 0.0)
	Comandos.roteiro = {sobe = -1.0}
	await passos(420)
	ok(d.global_position.y > 0.1 and d.global_position.y < 0.6 and d.pousado, "pousa na rua (y = %.2f)" % d.global_position.y)
	# muitos pousos, com a brisa em fases diferentes: nenhum pode quicar alto nem deixar de assentar
	var quique := 0.0
	var firmes := 0
	for k in 12:
		d.coloca(Vector3(-0.6 + 0.11 * k, 3.0 + 0.23 * k, 18.0 + 0.37 * k), 0.4 * k)
		var tocou := false
		for n2 in 300:
			await get_tree().physics_frame
			tocou = tocou or d.global_position.y < 0.2
			if tocou:
				quique = maxf(quique, d.global_position.y - 0.17)
		firmes += int(d.pousado)
	ok(firmes == 12 and quique < 0.25, "12 pousos seguidos assentam sem quicar (maior quique %.2f m, %d firmes)" % [quique, firmes])
	d.coloca(Vector3(140, 20, 0), 0.0)
	Comandos.roteiro = {lado = 1.0}
	await passos(600)
	ok(d.global_position.x < 151.0, "limite do mapa segura o drone (x = %.1f)" % d.global_position.x)
	d.coloca(Vector3(0, 90, 0), 0.0)
	Comandos.roteiro = {sobe = 1.0}
	await passos(500)
	ok(d.global_position.y < 97.0, "teto de voo (y = %.1f)" % d.global_position.y)

	print("— rota do teste de aceitação: Vila do Sol → casa da varanda → ponte → Festival")
	j.comeca("livre")
	bateu[0] = 0
	var t := await pilota([Vector3(0, 5, 10), Vector3(0, 4, -24), Vector3(0, 1.7, -32), Vector3(0, 1.6, -36.5), Vector3(0, 1.6, -42.6), Vector3(0, 1.6, -49.5), Vector3(0, 3, -53)], 0.45, 60.0)
	ok(t > 0.0, "atravessa a casa da varanda em %.0f s, %d toques" % [t, bateu[0]])
	ok(j.passagens.feitas.size() == 1, "conta uma travessia (%d)" % j.passagens.feitas.size())
	var antes: int = j.passagens.feitas.size()
	t = await pilota([Vector3(0, 1.6, -49.5), Vector3(0, 1.6, -36.5), Vector3(0, 2, -30)], 0.45, 60.0)
	ok(t > 0.0 and j.passagens.feitas.size() == antes, "a mesma casa não conta duas vezes")
	t = await pilota([Vector3(0, 14, -30), Vector3(0, 14, -110), Vector3(0, 7, -152), Vector3(0, 6, -200), Vector3(0, 5, -218), Vector3(0, 6, -245)], 1.0, 90.0)
	ok(t > 0.0 and j._area == "Festival Aurora", "chega ao Festival no mesmo voo em %.0f s" % t)
	ok(j.clima.noite > 0.95, "já é noite no Festival (%.2f)" % j.clima.noite)
	t = await pilota([Vector3(-10, 9, -200), Vector3(-24, 9, -160), Vector3(-24, 0.4, -152), Vector3(0, 0.35, -152), Vector3(20, 0.6, -152)], 0.5, 90.0)
	ok(t > 0.0 and j.passagens.feitas.size() >= 3, "passa por baixo da ponte (%d travessias)" % j.passagens.feitas.size())

	await corre()

	print("— treinamento")
	Config.d.esquema = 0
	j.comeca("treino")
	Comandos.roteiro = {sobe = 1.0}
	while j.treino.etapa == 0: await get_tree().physics_frame
	Comandos.roteiro = {}
	while j.treino.etapa == 1: await get_tree().physics_frame
	Comandos.roteiro = {sobe = -1.0}
	while j.treino.etapa == 2: await get_tree().physics_frame
	Comandos.roteiro = {lado = 1.0}
	while j.treino.etapa == 3: await get_tree().physics_frame
	Comandos.roteiro = {giro = 1.0}
	while j.treino.etapa == 4: await get_tree().physics_frame
	ok(j.treino.etapa == 5, "cinco exercícios concluídos em ordem")
	t = await pilota([Vector3(0, 5, 15), Vector3(0, 5.2, 9), Vector3(0, 5.4, -2), Vector3(0, 5.8, -13)], 0.6, 60.0)
	ok(j.treino.etapa == 6 and Config.d.treino_feito, "três arcos cruzados e treinamento concluído")
	Comandos.roteiro = null
	DirAccess.remove_absolute(ProjectSettings.globalize_path(Config.ARQ))
	print("FALHAS: %d" % falhas)
	get_tree().quit(mini(falhas, 100))
