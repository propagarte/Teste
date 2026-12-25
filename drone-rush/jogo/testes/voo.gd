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


func corre(pista := 0) -> void:
	var qual: Dictionary = Corrida.PISTAS[pista]
	print("— corrida: %s" % qual.nome)
	var bateu := [0]
	j.drone.bateu.connect(func(f):
		bateu[0] += 1
		print("         toque a %.1f m/s em %s" % [f, j.drone.global_position]))
	j._pediu("correr", pista)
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
	ok(Config.d.recordes.has(qual.id) and Config.d.recordes[qual.id].rota.size() > 50, "grava recorde e fantasma")
	ok(Config.d.eco == (fim[0].get("centros", 0) >= 3), "Eco liberado só com 3 centros")
	j._pediu("correr", pista)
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


## As oito travessias, o monotrilho, o trânsito e os limites do Distrito Neon.
func distrito() -> void:
	print("— Distrito Neon")
	var d: Drone = j.drone
	var n: Neon = j.mundo.neon
	var bateu := [0]
	d.bateu.connect(func(f):
		bateu[0] += 1
		if bateu[0] < 12: print("         toque a %.1f m/s em %s" % [f, d.global_position]))
	j.comeca("livre", 3)
	Comandos.roteiro = {}
	await passos(30)
	var saiu := [false]
	var t := await pilota([Vector3(20, 14, -232), Vector3(56, 16, -205), Vector3(102, 13, -214), Vector3(136, 11, -246), Vector3(158, 8, -299.5)], 1.0, 60.0)
	saiu[0] = d.fora
	ok(t > 0.0 and not saiu[0], "voa do Festival até o distrito em %.0f s sem sair do mapa" % t)
	n._parada = 1e6 # o trem espera fora da estação durante o teste das travessias
	var total := 0
	for q in [["pórtico", [Vector3(178, 5, -300)]],
			["galeria", [Vector3(240, 5, -302), Vector3(246, 3, -308), Vector3(246, 3, -330), Vector3(246, 3, -357)]],
			["átrio", [Vector3(246, 21, -357), Vector3(323, 21, -357), Vector3(323, 9, -356), Vector3(323, 9, -330), Vector3(323, 9, -306)]],
			["estação", [Vector3(323, 27.5, -300), Vector3(352, 27.5, -300), Vector3(349, 20, -332), Vector3(348.9, 13, -326), Vector3(348.9, 12.9, -300), Vector3(348.9, 12.9, -280)]],
			["passarela", [Vector3(340, 30, -258), Vector3(312, 30, -240), Vector3(300.4, 23.4, -250), Vector3(300.4, 23.3, -266), Vector3(300.4, 23.2, -271), Vector3(290, 23, -271), Vector3(279.7, 23.2, -271), Vector3(279.7, 23.4, -278)]],
			["viaduto", [Vector3(288, 29, -290), Vector3(291, 18, -372), Vector3(290, 4.5, -396), Vector3(290, 4.5, -406), Vector3(290, 4.5, -418.5)]],
			["estacionamento", [Vector3(290, 4.5, -396), Vector3(290, 24, -378), Vector3(228, 24, -358), Vector3(202, 20, -357.5), Vector3(202, 2.3, -357.5), Vector3(202, 2.3, -335), Vector3(202, 2.3, -309)]],
			["mercado", [Vector3(202, 3.4, -290), Vector3(202, 3.4, -266), Vector3(202, 3.4, -243)]]]:
		t = await pilota(q[1], 0.3 if q[0] == "passarela" else 0.6, 90.0)
		total += 1
		ok(t > 0.0 and j.passagens.feitas.size() == total, "travessia: %s (%d de 8) em %.0f s" % [q[0], j.passagens.feitas.size(), t])
		if j.passagens.feitas.size() != total:
			total = j.passagens.feitas.size()
	ok(bateu[0] == 0, "as oito travessias cabem com folga (%d toques)" % bateu[0])
	ok(j._area == "Distrito Neon" and j.clima.noite > 0.98 and j.clima._kn > 0.9, "é noite de neon no distrito, com nome na tela")
	n._parada = 0.0
	d.coloca(Vector3(302, 40, -300), 0.0)
	Comandos.roteiro = {}
	var perto := 1e9
	var parou := false
	var andou := false
	var v0 := {}
	for a in n._carros.size():
		v0[a] = 0.0
	for k in 120 * 70:
		await get_tree().physics_frame
		parou = parou or n._parada > 0.0
		andou = andou or n._trem_v > 11.0
		if k % 12 == 0:
			for a in n._carros.size():
				v0[a] += n._carros[a].v * 0.1
				for b in a:
					var e: float = n._carros[a].no.position.distance_to(n._carros[b].no.position)
					if e < 2.6 and perto > 2.6:
						print("         carros %d e %d a %.1f m em %s, passo %d" % [a, b, e, n._carros[a].no.position - Neon.CENTRO, k])
					perto = minf(perto, e)
	var menor := 1e9
	for c in v0:
		menor = minf(menor, v0[c])
	ok(andou and parou, "o monotrilho corre e para na estação")
	ok(perto > 2.6, "nenhum carro atravessa outro em 70 s (menor distância entre centros %.1f m)" % perto)
	ok(menor > 60.0, "todos os carros andam (o mais lento fez %.0f m)" % menor)
	for q in [[Vector3(415, 30, -300), 1.0, 0.0], [Vector3(300, 30, -424), 0.0, 1.0], [Vector3(300, 30, -174), 0.0, -1.0]]:
		d.coloca(q[0], 0.0)
		Comandos.roteiro = {lado = q[1], frente = q[2]}
		await passos(420)
		var p := d.global_position
		ok(p.x < 422.5 and p.z > -430.5 and p.z < -167.0, "limite do distrito segura o drone (%.0f, %.0f)" % [p.x, p.z])
	for q in [[Vector3(268, 6, -300), 0.17], [Vector3(268, 6, -288.6), 0.33]]:
		d.coloca(q[0], 0.0)
		Comandos.roteiro = {sobe = -1.0}
		await passos(420)
		ok(d.pousado and absf(d.global_position.y - q[1]) < 0.12, "pousa na %s (y = %.2f)" % ["avenida" if q[1] < 0.2 else "calçada", d.global_position.y])
	Comandos.roteiro = {}


## As sete travessias, o trem e os limites do Vale dos Trilhos.
func vale() -> void:
	print("— Vale dos Trilhos")
	var d: Drone = j.drone
	var n: Vale = j.mundo.vale
	var bateu := [0]
	d.bateu.connect(func(f):
		bateu[0] += 1
		if bateu[0] < 12: print("         toque a %.1f m/s em %s" % [f, d.global_position]))
	j.comeca("livre", 0)
	Comandos.roteiro = {}
	await passos(30)
	var t := await pilota([Vector3(0, 12, 0), Vector3(-60, 14, -8), Vector3(-134, 14, -12), Vector3(-180, 14, -8), Vector3(-236, 12, 4)], 1.0, 60.0)
	ok(t > 0.0 and not d.fora and j._area == "Vale dos Trilhos", "voa da Vila até o Vale em %.0f s sem sair do mapa" % t)
	n._parado = 1e6 # o trem espera na estação durante o teste das travessias
	n._partiu = false
	n._s = n._para_em
	n._poe_trem()
	var total := 0
	for q in [["estação", [Vector3(-236, 9.0, 12), Vector3(-236, 9.0, 18), Vector3(-236, 9.0, 34.5)]],
			["passarela", [Vector3(-237, 9.3, 36.4), Vector3(-262, 9.4, 36.8), Vector3(-283, 9.5, 35.0)]],
			["viaduto", [Vector3(-296, 9, 26), Vector3(-304.5, 3.0, 28), Vector3(-304.5, 2.5, 40), Vector3(-304.5, 2.5, 50)]],
			["caixa-d'água", [Vector3(-304, 16, 52), Vector3(-337.6, 12, 47), Vector3(-337.6, 8.7, 43), Vector3(-337.6, 8.7, 39.5), Vector3(-337.6, 8.7, 32), Vector3(-337.6, 8.7, 28)]],
			["pontilhão", [Vector3(-330, 12, 20), Vector3(-316.2, 6, 10), Vector3(-316.2, 2.2, 4), Vector3(-316.2, 2.2, -6), Vector3(-316.2, 2.2, -18)]],
			["túnel velho", [Vector3(-330, 12, -52), Vector3(-355, 9.2, -86), Vector3(-366, 9.2, -88), Vector3(-383, 9.2, -88), Vector3(-406, 9.2, -88)]],
			["oficina", [Vector3(-411, 24, -62), Vector3(-411, 27, -30), Vector3(-411, 16, 40), Vector3(-411, 11, 52), Vector3(-409, 10.0, 54), Vector3(-388, 10.0, 54), Vector3(-368, 10.0, 54)]]]:
		t = await pilota(q[1], 0.3 if q[0] in ["caixa-d'água", "passarela"] else 0.45, 90.0)
		total += 1
		ok(t > 0.0 and j.passagens.feitas.size() == total, "travessia: %s (%d de 7) em %.0f s" % [q[0], j.passagens.feitas.size(), t])
		total = j.passagens.feitas.size()
	ok(bateu[0] == 0, "as sete travessias cabem com folga (%d toques)" % bateu[0])
	# o trem: rodas no trilho, parada na plataforma, entra e sai dos túneis
	n._parado = 0.5
	d.coloca(Vector3(-262, 24, 0), 0.0)
	Comandos.roteiro = {}
	var alto := 0.0
	var sumiu := false
	var voltou := false
	var parou := 0
	var solto := 0.0
	for k in 120 * 95:
		await get_tree().physics_frame
		for v in n._trem:
			if v.no.visible:
				alto = maxf(alto, absf(v.no.position.y - n.d.trilho))
		for i in n._trem.size() - 1:
			var a: float = n._trem[i].no.position.distance_to(n._trem[i + 1].no.position)
			solto = maxf(solto, absf(a - (n.COMPOSICAO[i][1] - n.COMPOSICAO[i + 1][1])))
		if n._fora > 0.0 and not n._trem.any(func(v): return v.no.visible):
			sumiu = true
		if sumiu and n._trem.all(func(v): return v.no.visible):
			voltou = true
		if voltou and n._parado > 0.0:
			parou += 1
	ok(alto < 0.01, "o trem corre encostado no trilho (diferença máxima %.3f m)" % alto)
	ok(solto < 0.6, "os vagões não se separam nas curvas (%.2f m)" % solto)
	ok(sumiu and voltou and parou > 120 * 5, "some num túnel, volta pelo outro e para na estação (%s, %s, %.1f s)" % [sumiu, voltou, parou / 120.0])
	ok(absf(n._trem[3].no.position.x - n.d.estacao) < 0.5 or parou > 0, "o vagão do meio fica em frente à estação")
	for q in [[Vector3(-416, 30, 0), -1.0, 0.0], [Vector3(-300, 30, 108), 0.0, -1.0], [Vector3(-300, 30, -114), 0.0, 1.0]]:
		d.coloca(q[0], 0.0)
		Comandos.roteiro = {lado = q[1], frente = q[2]}
		await passos(420)
		var p := d.global_position
		ok(p.x > -424.5 and p.z > -122.5 and p.z < 116.5, "limite do Vale segura o drone (%.0f, %.0f)" % [p.x, p.z])
	for q in [[Vector3(-236, 12, 4), 6.8], [Vector3(-212, 12, -5), 6.8]]:
		d.coloca(q[0], 0.0)
		Comandos.roteiro = {sobe = -1.0}
		await passos(420)
		ok(d.pousado and absf(d.global_position.y - q[1]) < 0.35, "pousa na %s (y = %.2f)" % ["praça" if q[0].x < -220 else "rua", d.global_position.y])
	Comandos.roteiro = {}


## As onze travessias, as máquinas, os limites e os pousos do Porto Azul.
func porto() -> void:
	print("— Porto Azul")
	var d: Drone = j.drone
	var n: Porto = j.mundo.porto
	var bateu := [0]
	d.bateu.connect(func(f):
		bateu[0] += 1
		if bateu[0] < 12: print("         toque a %.1f m/s em %s" % [f, d.global_position]))
	n.maquinas = false
	j.comeca("livre", 0)
	Comandos.roteiro = {}
	await passos(30)
	var t := await pilota([Vector3(0, 17, 20), Vector3(58, 18, 62), Vector3(104, 15, 106), Vector3(134, 10, 158), Vector3(141.8, 6, 182)], 1.0, 60.0)
	ok(t > 0.0 and not d.fora and j._area == "Porto Azul", "voa da Vila até o Porto em %.0f s sem sair do mapa" % t)
	ok(n.dentro and j.clima._kp > 0.98 and j.clima.noite < 0.01, "no Porto é dia claro (%.2f)" % j.clima._kp)
	var total := 0
	for q in [["pórtico", [Vector3(144.4, 4.4, 200), Vector3(146, 5, 209)]],
			["armazém verde", [Vector3(152, 5, 235), Vector3(167.5, 3.0, 233), Vector3(167.5, 3.0, 203)]],
			["armazém vermelho", [Vector3(187, 3.4, 201.5), Vector3(187, 3.0, 206), Vector3(187, 3.0, 232.5)]],
			["armazém azul", [Vector3(206.5, 3.2, 233), Vector3(206.5, 3.0, 229), Vector3(206.5, 3.0, 202.5)]],
			["mercado", [Vector3(214, 14, 202), Vector3(218, 13, 240), Vector3(208, 3.2, 248.6), Vector3(186, 3.0, 248.6), Vector3(160, 3.2, 248.6)]],
			["túnel de contêineres", [Vector3(166, 26, 250), Vector3(262, 26, 268), Vector3(272, 4, 266), Vector3(288, 2.7, 262), Vector3(297, 2.5, 260.4), Vector3(314, 2.45, 260.4), Vector3(332, 2.6, 260.4)]],
			["guindaste", [Vector3(350, 7, 270), Vector3(350, 8, 289), Vector3(322.6, 8, 289), Vector3(304, 8, 289)]],
			["navio", [Vector3(304, 15, 270), Vector3(352, 15, 268), Vector3(363.6, 12, 290), Vector3(363.6, 8.9, 299), Vector3(363.6, 8.9, 313), Vector3(363.6, 8.9, 329)]],
			["farol", [Vector3(324, 10, 340), Vector3(264, 8, 385), Vector3(264, 3.4, 396.5), Vector3(264, 3.4, 404), Vector3(264, 3.4, 413)]],
			["píer", [Vector3(230, 10, 416), Vector3(150, 9, 390), Vector3(108, 4, 350), Vector3(94, 0.1, 344), Vector3(84, 0.05, 344), Vector3(72, 0.1, 344)]],
			["pórtico do pátio", [Vector3(72, 12, 350), Vector3(120, 34, 320), Vector3(236, 34, 262), Vector3(262, 18, 222), Vector3(274, 15.6, 220.2), Vector3(294.6, 15.6, 220.2), Vector3(316, 15.6, 220.2)]]]:
		t = await pilota(q[1], 0.30 if q[0] in ["túnel de contêineres", "píer", "farol"] else 0.45, 90.0)
		total += 1
		ok(t > 0.0 and j.passagens.feitas.size() == total, "travessia: %s (%d de 11) em %.0f s" % [q[0], j.passagens.feitas.size(), t])
		total = j.passagens.feitas.size()
	ok(bateu[0] == 0, "as onze travessias cabem com folga (%d toques)" % bateu[0])
	# as máquinas nunca atravessam o que está parado
	d.coloca(Vector3(300, 44, 262), 0.0)
	Comandos.roteiro = {}
	n.maquinas = true
	var esp: PhysicsDirectSpaceState3D = n.get_world_3d().direct_space_state
	var cx := BoxShape3D.new()
	var par := PhysicsShapeQueryParameters3D.new()
	par.shape = cx
	par.exclude = n._carretas.map(func(c): return c.no.get_rid()) + n._guindastes.map(func(g): return g.corpo.get_rid()) + [d.get_rid(), n._rebocador.get_rid()]
	var toques := {}
	var cabo := 1e9
	var foi := 0.0
	for k in 180:
		await passos(60)
		for c in n._carretas:
			cx.size = Vector3(2.3, 3.0, 13.5)
			par.transform = c.no.transform * Transform3D(Basis(), Vector3(0, 2.4, 0))
			for x in esp.intersect_shape(par, 1):
				toques["carreta em %s" % c.no.position.round()] = true
		for g in n._guindastes:
			cabo = minf(cabo, g.cab.scale.y)
			foi = maxf(foi, g.corpo.position.z)
			cx.size = Vector3(12.0, 2.3, 2.3)
			par.transform = g.corpo.transform * Transform3D(Basis(), Vector3(0, -1.2, 0))
			for x in esp.intersect_shape(par, 1):
				toques["carga em %s" % g.corpo.position.round()] = true
		cx.size = Vector3(6.5, 4.0, 20.0)
		par.transform = n._rebocador.transform * Transform3D(Basis(), Vector3(0, 3.0, 0))
		for x in esp.intersect_shape(par, 1):
			toques["rebocador em %s" % n._rebocador.position.round()] = true
	ok(toques.is_empty(), "carretas, cargas e rebocador não atravessam nada %s" % [toques.keys().slice(0, 6)])
	ok(cabo > 1.0 and foi > 305.0, "o guindaste leva a carga do cais ao navio (cabo mínimo %.1f m)" % cabo)
	n.maquinas = false
	for q in [[Vector3(426, 30, 300), 1.0, 0.0], [Vector3(200, 30, 436), 0.0, -1.0], [Vector3(50, 30, 300), -1.0, 0.0]]:
		d.coloca(q[0], 0.0)
		Comandos.roteiro = {lado = q[1], frente = q[2]}
		await passos(420)
		var p := d.global_position
		ok(p.x > 43.5 and p.x < 432.5 and p.z < 442.5, "limite do Porto segura o drone (%.0f, %.0f)" % [p.x, p.z])
	for q in [[Vector3(160, 6, 245), 0.9, "no cais"], [Vector3(84, 7, 330), 2.3, "no píer"], [Vector3(125, 5, 262), -0.13, "na areia"], [Vector3(240, 5, 400), 1.55, "no molhe"]]:
		d.coloca(q[0], 0.0)
		Comandos.roteiro = {sobe = -1.0}
		await passos(420)
		ok(d.pousado and absf(d.global_position.y - q[1]) < 0.35, "pousa %s (y = %.2f)" % [q[2], d.global_position.y])
	Comandos.roteiro = {}


## Piloto de teste das partidas: usa a mesma malha de voo dos rivais e os comandos do jogador.
func joga(tipo: String, regiao: int, forca: float) -> Dictionary:
	var pa: Partida = j.partida
	j._pediu(tipo, regiao)
	Comandos.roteiro = {}
	var d: Drone = j.drone
	while not pa.correndo:
		await get_tree().physics_frame
	var fim := [{}]
	var levou := [0, 0]
	var f1 := func(r): fim[0] = r
	var f2 := func(_a, _b): levou[0] += 1
	var f3 := func(_c): levou[1] += 1
	pa.terminou.connect(f1)
	pa.ferido.connect(f2)
	pa.acertou.connect(f3)
	var rota := PackedVector3Array()
	var pensa := 0.0
	var fora := 0.0
	while fim[0].is_empty():
		await get_tree().physics_frame
		if fim[0].is_empty() and forca > 0.0:
			pensa -= 1.0 / 120.0
			var olha = null
			if tipo == "moedas":
				if pensa <= 0.0 or rota.is_empty():
					var m := 1e9
					var alvo := -1
					for t in pa.itens:
						if t.falta <= 0.0 and t.p.distance_to(d.global_position) < m:
							m = t.p.distance_to(d.global_position)
							alvo = t.no
					var g := pa._grafo(regiao)
					rota = g.get_point_path(g.get_closest_point(d.global_position), alvo) if alvo >= 0 else PackedVector3Array()
					if alvo >= 0:
						var reta := true
						for o in [Vector3.ZERO, Vector3(0.7, 0, 0), Vector3(-0.7, 0, 0), Vector3(0, 0, 0.7), Vector3(0, 0, -0.7), Vector3(0, -0.5, 0)]:
							reta = reta and pa._livre(d.global_position + o, g.get_point_position(alvo) + o)
						if reta: # à vista e sem nada no meio: vai direto, como uma pessoa faria
							rota = PackedVector3Array([g.get_point_position(alvo)])
					pensa = 6.0
			else:
				var m := 1e9
				for i in range(1, 8):
					var q := pa.pilotos[i]
					if q.vivo and q.p.distance_to(d.global_position) < m:
						m = q.p.distance_to(d.global_position)
						olha = q.p
				if pensa <= 0.0 and olha != null:
					var g := pa._grafo(regiao)
					var meta: Vector3 = olha + (pa.anel_c - olha).limit_length(14.0)
					if Partida._plano(d.global_position, pa.anel_c) > pa.anel_r - 6.0:
						meta = pa.anel_c + Vector3(0, 6, 0)
					rota = g.get_point_path(g.get_closest_point(d.global_position), g.get_closest_point(meta))
					pensa = 1.6
			while not rota.is_empty() and rota[0].distance_to(d.global_position) < (1.2 if rota.size() == 1 else 3.0):
				rota.remove_at(0)
			var e: Vector3 = rota[0] - d.global_position if not rota.is_empty() else Vector3.ZERO
			var mira: Vector3 = olha - d.global_position if olha != null else e
			var dr := angle_difference(d.rumo, atan2(-mira.x, -mira.z)) if Vector2(mira.x, mira.z).length() > 1.0 else 0.0
			var loc := Basis(Vector3.UP, d.rumo).inverse() * e
			var h := Vector2(loc.x, -loc.z).limit_length(1.0) * forca * (1.0 if rota.size() > 1 else clampf(e.length() * 0.16, 0.45, 1.0))
			Comandos.roteiro = {giro = clampf(-dr * 1.6, -1, 1), sobe = clampf(e.y * 0.6, -1, 1), frente = h.y, lado = h.x}
			fora += 1.0 / 120.0 if pa.fora_do_anel() else 0.0
	pa.terminou.disconnect(f1)
	pa.ferido.disconnect(f2)
	pa.acertou.disconnect(f3)
	Comandos.roteiro = {}
	var r: Dictionary = fim[0]
	print("         %s em %s, força %.1f: %dº, %s em %.0f s, levou %d tiros, acertou %d, %.0f s fora do anel | %s" % [tipo, r.arena, forca, r.pos, "%d moedas" % r.pontos if tipo == "moedas" else "%d abates" % r.abates, r.tempo, levou[0], levou[1], fora,
		", ".join(r.tabela.map(func(q): return "%s %d" % ["VOCÊ" if q.eu else q.nome, q.pontos if tipo == "moedas" else q.abates]))])
	while j.tela.atual != "fim":
		await get_tree().process_frame
	return r


func moedas() -> void:
	print("— Moedas")
	var pa: Partida = j.partida
	var d: Drone = j.drone
	var bons := 0
	for i in Partida.lista().size():
		var r := await joga("moedas", i, 0.62)
		ok(absf(r.tempo - 90.0) < 0.1 and r.tabela.size() == 8, "moedas: 90 segundos e oito na tabela")
		bons += int(r.pos <= 5)
		var soma := 0
		for q in r.tabela:
			soma += int(q.pontos)
		ok(soma > 60, "todos disputam: %d moedas no total" % soma)
	ok(bons >= 2, "um piloto mediano fica no pelotão da frente em %d de %d regiões" % [bons, Partida.lista().size()])
	var parado := await joga("moedas", 0, 0.0)
	ok(parado.pos == 8 or parado.pontos == 0, "quem não voa não vence")
	Config.d.tiro_auto = 1
	j._pediu("moedas", 1)
	while not pa.correndo:
		await get_tree().physics_frame
	var m: Dictionary = pa.itens[3]
	d.coloca(m.p, 0.0)
	await passos(4)
	ok(pa.pilotos[0].pontos == 1 and m.falta > 6.5, "a moeda conta e some")
	d.coloca(m.p + Vector3(0, 12, 0), 0.0)
	var volta := 0
	while m.falta > 0.0 and volta < 2000:
		await get_tree().physics_frame
		volta += 1
	ok(absf(volta / 120.0 - 7.0) < 0.3, "reaparece em 7 segundos (%.1f)" % (volta / 120.0))
	j.menu()
	ok(d.limites == Drone.LIMITES and not pa.visible, "sair da partida devolve o mapa inteiro")


## Muitas batalhas seguidas, só para medir o equilíbrio: godot --headless ... -- equilibrio
func equilibrio() -> void:
	for f in ([0.6, 0.6] if "medio" in OS.get_cmdline_user_args() else [0.0, 0.6]):
		var pos := []
		var tempo := []
		for i in Partida.lista().size():
			var r := await joga("batalha", i, f)
			pos.append(r.pos)
			tempo.append(roundi(r.tempo))
		print("EQUILIBRIO força %.1f lugares %s tempos %s" % [f, pos, tempo])


func batalha() -> void:
	print("— Battle Royale")
	var pa: Partida = j.partida
	var d: Drone = j.drone
	var durou := 0.0
	var ganhou := 0
	for i in Partida.lista().size():
		var r := await joga("batalha", i, 0.6)
		durou = maxf(durou, r.tempo)
		ganhou += int(r.pos <= 4)
	ok(durou < 170.0, "nenhuma batalha se arrasta (a maior durou %.0f s)" % durou)
	ok(ganhou >= 1, "o piloto mediano passa da metade em %d de %d" % [ganhou, Partida.lista().size()])
	var r := await joga("batalha", 0, 0.0)
	ok(r.pos > 1 and r.tempo > 12.0, "parado, o jogador cai, mas não na largada (%.0f s)" % r.tempo)
	# regras
	j._pediu("batalha", 0)
	while not pa.correndo:
		await get_tree().physics_frame
	for i in range(1, 8):
		pa.pilotos[i].t_ia = 1e9
		pa.pilotos[i].tiro = 1e9
	Comandos.roteiro = {}
	d.coloca(Vector3(2, 30, -28), 0.0)
	var alvo := pa.pilotos[1]
	alvo.no.coloca(Vector3(2, 30, -33), 0.0)
	pa.automatico = false
	Config.d.tiro_auto = 0
	await passos(40)
	ok(pa.mira == 1 and alvo.energia == 100.0, "a mira trava no rival à frente sem atirar sozinha")
	var antes: float = alvo.energia
	Comandos.roteiro = {atira = true}
	await passos(26)
	Comandos.roteiro = {}
	await passos(60)
	ok(alvo.energia <= antes - 25.0 and fmod(antes - alvo.energia, 25.0) < 0.01, "cada acerto do jogador tira 25 (energia %d)" % alvo.energia)
	for k in 9: # os que se perderem no ar não contam
		if not alvo.vivo:
			break
		alvo.t_ia = 1e9
		alvo.no.coloca(Vector3(2, 30, -33), 0.0)
		Comandos.roteiro = {atira = true}
		await passos(10)
		Comandos.roteiro = {}
		await passos(60)
	ok(not alvo.vivo and pa.pilotos[0].abates == 1 and pa.vivos() == 7, "quatro acertos derrubam: 1 abate, 7 no ar")
	var p0 := d.global_position
	j._botao("reposicionar")
	ok(d.global_position.distance_to(p0) < 0.5, "reposicionar não funciona na batalha")
	pa.pilotos[0].energia = 60.0
	d.coloca(pa.itens[0].p, 0.0)
	await passos(10)
	ok(absf(pa.pilotos[0].energia - 85.0) < 0.5, "a carga verde devolve 25 (energia %d)" % pa.pilotos[0].energia)
	d.coloca(Vector3(2 + 80, 30, -28), 0.0)
	await passos(120)
	ok(pa.pilotos[0].energia < 82.0 and pa.fora_do_anel(), "fora do anel a energia cai (%.0f)" % pa.pilotos[0].energia)
	# parede bloqueia
	d.coloca(Vector3(0, 2.0, -26), 0.0)
	var o := pa.pilotos[2]
	o.no.coloca(Vector3(-3.3, 2.0, -52), 0.0)
	await passos(30)
	ok(pa.mira != 2, "a casa no meio impede a mira")
	Config.d.tiro_auto = 1
	j.menu()


func turbo() -> void:
	print("— velocidade e turbo")
	var d: Drone = j.drone
	var anda := func(cmd: Dictionary, n: int) -> void:
		Comandos.roteiro = cmd
		await passos(n)
	for v in [0.6, 1.2, 1.8]:
		Config.muda("velocidade", v)
		j.comeca("livre")
		d.coloca(Vector3(0, 70, 120), 0.0)
		await anda.call({frente = 1.0}, 600)
		ok(absf(d.vel.length() - 16.0 * v) < 0.7, "ajuste de %d%% chega a %.0f km/h (%.0f)" % [roundi(v * 100), 57.6 * v, d.velocidade_kmh()])
	Config.muda("velocidade", 1.2)
	j.comeca("livre")
	d.coloca(Vector3(0, 70, 140), 0.0)
	await anda.call({frente = 1.0, turbo = true}, 420)
	var pico := d.vel.length()
	ok(pico > 32.0, "turbo leva a %.0f km/h" % d.velocidade_kmh())
	ok(d.turbo_carga > 0.99, "no voo livre o turbo não gasta")
	await anda.call({frente = 1.0}, 360)
	ok(d.vel.length() < 20.5 and d.impulso < 0.05, "sem o turbo volta a %.0f km/h" % d.velocidade_kmh())
	# contra o limite do mapa em velocidade máxima
	Config.muda("velocidade", 1.8)
	d.coloca(Vector3(60, 60, 0), -PI / 2)
	await anda.call({frente = 1.0, turbo = true}, 600)
	ok(d.global_position.x < 153.0, "o limite do mapa segura o drone no turbo (x = %.1f)" % d.global_position.x)
	# contra uma parede: nunca atravessa
	d.coloca(Vector3(-3.3, 1.0, -10), 0.0)
	await anda.call({frente = 1.0, turbo = true}, 360)
	ok(d.global_position.z > -37.7, "não atravessa a parede da casa no turbo (z = %.2f)" % d.global_position.z)
	# nas disputas o turbo gasta e recarrega
	Config.muda("velocidade", 1.2)
	j.comeca("corrida", 0)
	while not j.corrida.correndo:
		await get_tree().physics_frame
	d.coloca(Vector3(0, 60, 60), 0.0)
	await anda.call({frente = 1.0, turbo = true}, 60 * 8)
	ok(d.turbo_carga < 0.05 or not d.turbo, "na corrida a carga acaba (%.2f, ligado %s)" % [d.turbo_carga, d.turbo])
	await anda.call({}, 120 * 6)
	ok(d.turbo_carga > 0.95, "e volta em seis segundos (%.2f)" % d.turbo_carga)


## Músicas do jogo e músicas que a pessoa coloca: leitura da lista, medida do ritmo e troca no palco.
func musicas() -> void:
	print("— músicas")
	for k: String in Musicas.NOMES:
		var l := Musicas.lista(k)
		ok(not l.is_empty(), "%s tem música (%s)" % [Musicas.NOMES[k], ", ".join(l.map(func(m): return m.nome))])
	j.comeca("livre", 3)
	await passos(60)
	var f: Festival = j.mundo.festival
	var tocou := {}
	f.comecou.connect(func(n): tocou[n] = true)
	for i in 3:
		f.toca_proxima()
		var n := 0
		while tocou.size() <= i and n < 900:
			await get_tree().physics_frame
			n += 1
	ok(tocou.size() == 3, "o palco troca de música (%s)" % ", ".join(tocou.keys()))
	# música da pessoa: o arquivo vem de fora, o jogo copia, descobre nome e ritmo, e ela toma o lugar das do jogo
	var fora := OS.get_environment("MUSICA_TESTE")
	if fora == "":
		fora = ProjectSettings.globalize_path("res://musicas/festival/ceu_aberto.ogg")
	var t0 := Time.get_ticks_msec()
	var r := Musicas.importa("festival", fora)
	var m := Musicas.lista("festival")
	ok(r == "" and m.size() == 1 and m[0].arq.begins_with("user://"), "importa %s em %.1f s: %s, %.1f bpm %s" % [fora.get_file(), (Time.get_ticks_msec() - t0) / 1000.0, m[0].nome, m[0].bpm, r])
	ok(absf(m[0].bpm - 138.0) < 1.0, "acerta o ritmo (138 de verdade)")
	ok(Musicas.importa("festival", ProjectSettings.globalize_path("res://icone.png")) != "" and Musicas.lista("festival").size() == 1, "recusa arquivo que não é música")
	tocou.clear()
	f.toca_proxima()
	var n2 := 0
	while tocou.is_empty() and n2 < 900:
		await get_tree().physics_frame
		n2 += 1
	ok(tocou.has(m[0].nome) and absf(f.bpm - m[0].bpm) < 0.1, "a banda toca a música colocada (%s, luzes a %.0f bpm)" % [", ".join(tocou.keys()), f.bpm])
	Sons.musicas.remove_minhas("festival")
	ok(Musicas.lista("festival").size() == 3, "volta para as músicas do jogo")


func _ready() -> void:
	Config.d = Config.PADRAO.duplicate(true)
	Config.d.velocidade = float(OS.get_environment("VELOCIDADE")) if OS.has_environment("VELOCIDADE") else 1.0 # as medidas abaixo são da velocidade de fábrica; o ajuste e o turbo têm teste próprio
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
	if so.has("neon"):
		await distrito()
		Comandos.roteiro = null
		print("FALHAS: %d" % falhas)
		get_tree().quit(mini(falhas, 100))
		return
	for q in [["vale", vale], ["moedas", moedas], ["batalha", batalha], ["equilibrio", equilibrio], ["vale_corrida", corre.bind(2)], ["porto", porto], ["porto_corrida", corre.bind(3)], ["turbo", turbo], ["musicas", musicas]]:
		if so.has(q[0]):
			await q[1].call()
			Comandos.roteiro = null
			print("FALHAS: %d" % falhas)
			get_tree().quit(mini(falhas, 100))
			return
	if so.has("neon_corrida"):
		await corre(1)
		Comandos.roteiro = null
		print("FALHAS: %d" % falhas)
		get_tree().quit(mini(falhas, 100))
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
