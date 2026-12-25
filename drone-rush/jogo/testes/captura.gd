extends Node
## Gera imagens do jogo para conferência: godot --path jogo res://testes/captura.tscn -- pasta cena1 cena2 ...

const CENAS := {
	"menu": {menu = "menu"},
	"hangar": {menu = "hangar"},
	"hangar1": {menu = "hangar", modelo = 1},
	"hangar2": {menu = "hangar", modelo = 2},
	"hangar3": {menu = "hangar", modelo = 3},
	"hangar4": {menu = "hangar", modelo = 4},
	"voo1": {p = Vector3(1.0, 4.2, 6), r = 0.12, fpv = false, modelo = 1, vel = Vector3(0, 0, -12)},
	"ajustes": {menu = "ajustes"},
	"relatorio": {menu = "relatorio"},
	"decolagem": {p = Vector3(0, 5, 23), r = 0.0, fpv = true},
	"terceira": {p = Vector3(1.0, 4.2, 6), r = 0.12, fpv = false},
	"rua": {p = Vector3(-1.5, 2.6, 4), r = 0.0, fpv = false, vel = Vector3(0, 0, -9), inc = 6.0},
	"casa": {p = Vector3(0.4, 1.9, -36.2), r = 0.35, fpv = true, inc = -4.0},
	"sala": {p = Vector3(3.6, 1.8, -39.6), r = 0.95, fpv = true, inc = -6.0},
	"porta": {p = Vector3(0, 1.7, -27.0), r = 0.0, fpv = false},
	"praca": {p = Vector3(-33, 6, -56), r = 0.0, fpv = false, inc = 8.0},
	"igreja": {p = Vector3(20, 6, 8), r = -1.35, fpv = false, inc = 8.0},
	"ponte": {p = Vector3(-26, 4.5, -128), r = -0.7, fpv = false, inc = 0.0},
	"arco_ponte": {p = Vector3(-14, 0.6, -152), r = -PI / 2, fpv = false, inc = 3.0},
	"alto": {p = Vector3(20, 46, 60), r = 0.18, fpv = true, inc = -20.0},
	"vila_longe": {livre = Vector3(10, 26, -150), alvo = Vector3(0, 0, -20), p = Vector3(0, 60, -150), r = PI, fpv = false},
	"vila_noite": {livre = Vector3(10, 26, -150), alvo = Vector3(0, 0, -20), p = Vector3(0, 60, -150), r = PI, fpv = false, luz = 2},
	"portal": {p = Vector3(0, 5, -190), r = 0.0, fpv = false, inc = 4.0},
	"festival": {p = Vector3(0, 9, -285), r = 0.0, fpv = false, inc = 2.0, fogos = true},
	"palco": {p = Vector3(-14, 6.5, -318), r = -0.45, fpv = false, inc = 6.0},
	"banda": {livre = Vector3(-3.2, 3.6, -337.5), alvo = Vector3(0.2, 2.7, -349), p = Vector3(-20, 14, -330), r = 0.0, fpv = false},
	"bateria": {livre = Vector3(2.4, 4.5, -355.2), alvo = Vector3(0, 3.35, -356.6), p = Vector3(-20, 14, -330), r = 0.0, fpv = false},
	"guitarra": {livre = Vector3(-4.9, 3.0, -345.6), alvo = Vector3(-4.3, 2.75, -348), p = Vector3(-20, 14, -330), r = 0.0, fpv = false},
	"baixo": {livre = Vector3(4.9, 3.0, -345.8), alvo = Vector3(4.3, 2.75, -348.2), p = Vector3(-20, 14, -330), r = 0.0, fpv = false},
	"teclado": {livre = Vector3(-8.6, 3.9, -350.0), alvo = Vector3(-7.0, 2.75, -351.8), p = Vector3(-20, 14, -330), r = 0.0, fpv = false},
	"voz": {livre = Vector3(0.7, 3.2, -345.1), alvo = Vector3(0, 2.95, -346.7), p = Vector3(-20, 14, -330), r = 0.0, fpv = false},
	"publico": {livre = Vector3(-2.5, 3.6, -340.8), alvo = Vector3(1.5, 1.2, -331), p = Vector3(-20, 14, -330), r = 0.0, fpv = false},
	"plateia": {p = Vector3(3, 3.4, -314), r = 0.05, fpv = false, inc = 3.0},
	"atras": {p = Vector3(-22, 9, -374), r = -2.2, fpv = false, inc = 4.0, fogos = true},
	"gente_praca": {livre = Vector3(-6, 2.4, 12), alvo = Vector3(2, 1.0, 0), p = Vector3(0, 30, 40), r = 0.0, fpv = false},
	"roda": {p = Vector3(34, 14, -262), r = -0.7, fpv = false, inc = 3.0, fogos = true},
	"manha": {p = Vector3(-6, 7, 14), r = 0.1, fpv = true, inc = -3.0, luz = 3},
	"noite": {p = Vector3(1.0, 3.6, 2), r = 0.1, fpv = false, luz = 2},
	"corrida": {p = Vector3(-13, 7.4, -30), r = 0.95, fpv = false, modo = "corrida", arco = 2},
	"perto": {livre = Vector3(0.75, 4.5, 5.0), alvo = Vector3(0, 4.18, 6), p = Vector3(0, 4.2, 6), r = 0.0, fpv = false},
	"neon": {p = Vector3(160, 6.0, -299.5), r = -PI / 2, fpv = false, inc = 4.0},
	"neon_avenida": {p = Vector3(236, 5.0, -298), r = -PI / 2 + 0.05, fpv = false, inc = 5.0},
	"neon_cruza": {p = Vector3(286, 7.0, -276), r = 0.25, fpv = false, inc = 6.0},
	"neon_galeria": {p = Vector3(246, 3.0, -318), r = 0.0, fpv = false},
	"neon_atrio": {p = Vector3(323, 8.0, -302), r = 0.0, fpv = false, inc = 6.0},
	"neon_mercado": {p = Vector3(202, 3.2, -287), r = PI, fpv = false},
	"neon_vagas": {p = Vector3(202, 2.4, -309), r = 0.0, fpv = false},
	"neon_estacao": {p = Vector3(352, 13.4, -326), r = PI, fpv = false},
	"neon_trem_curva": {p = Vector3(352, 16, -270), r = PI, fpv = false, segue = "neon", s = 108.0, de = Vector3(16, 9, 20), hud = false},
	"neon_trem": {p = Vector3(352, 16, -270), r = PI, fpv = false, segue = "neon", de = Vector3(9, 2.5, 13), hud = false},
	"publico_dia": {livre = Vector3(4, 3.2, -322), alvo = Vector3(-3, 1.4, -335), p = Vector3(-20, 14, -330), r = 0.0, fpv = false, luz = 1},
	"publico_noite": {livre = Vector3(4, 3.2, -322), alvo = Vector3(-3, 1.4, -335), p = Vector3(-20, 14, -330), r = 0.0, fpv = false},
	"neon_passarela": {p = Vector3(290, 24.0, -240), r = 0.0, fpv = false, inc = -4.0},
	"neon_viaduto": {p = Vector3(290, 4.0, -384), r = 0.0, fpv = false, inc = 2.0},
	"neon_alto": {p = Vector3(205, 66, -215), r = -0.85, fpv = true, inc = -20.0},
	"neon_rua": {p = Vector3(300, 3.4, -238.2), r = -PI / 2, fpv = false, inc = 3.0},
	"neon_calcada": {livre = Vector3(262, 1.9, -289.6), alvo = Vector3(276, 2.6, -286.5), p = Vector3(268, 9, -300), r = 0.0, fpv = false},
	"neon_vitrine": {livre = Vector3(247, 2.2, -286.8), alvo = Vector3(242, 2.6, -280), p = Vector3(268, 9, -300), r = 0.0, fpv = false},
	"neon_longe": {p = Vector3(70, 34, -246), r = -PI / 2 + 0.2, fpv = true, inc = -4.0},
	"neon_estrada": {p = Vector3(128, 9, -244), r = -PI / 2 - 0.45, fpv = false, inc = 3.0},
	"neon_corrida": {p = Vector3(232, 5.0, -302), r = -1.35, fpv = false, modo = "corrida", pista = 1, arco = 2},
	"vale": {p = Vector3(-236, 10.8, 3), r = PI, fpv = false, inc = 2.0},
	"vale_alto": {p = Vector3(-215, 40, -40), r = PI - 0.75, fpv = true, inc = -18.0},
	"vale_plataforma": {livre = Vector3(-224, 9.4, 37.4), alvo = Vector3(-246, 8.8, 39.0), p = Vector3(-236, 14, 20), r = 0.0, fpv = false},
	"vale_trem": {p = Vector3(-262, 12, 10), r = PI, fpv = false, segue = "vale", de = Vector3(-9, 1.2, 8.5), hud = false},
	"vale_fumaca": {p = Vector3(-262, 12, 10), r = PI, fpv = false, segue = "vale", s = 10.0, v = 8.0, de = Vector3(-15, 3.0, 15), hud = false},
	"vale_pluma": {p = Vector3(-262, 12, 10), r = PI, fpv = false, segue = "vale", s = 16.0, v = 8.0, quadros = 32, de = Vector3(-30, 6.0, 26), hud = false},
	"vale_viaduto": {p = Vector3(-312, 5.5, 74), r = -0.15, fpv = false, inc = 6.0, trem = -48.0},
	"vale_oficina": {p = Vector3(-364, 9.5, 54), r = PI / 2, fpv = false, inc = 2.0},
	"vale_rua": {p = Vector3(-214, 9.0, -6), r = PI / 2, fpv = false, inc = 3.0},
	"vale_tunel": {p = Vector3(-352, 9.4, -87), r = PI / 2, fpv = false, inc = 3.0},
	"vale_pontilhao": {p = Vector3(-317, 3.0, 16), r = 0.0, fpv = false, inc = 3.0},
	"vale_noite": {p = Vector3(-236, 10.8, 3), r = PI, fpv = false, inc = 2.0, luz = 2},
	"porto": {p = Vector3(141.8, 5.8, 181), r = PI + 0.146, fpv = false, inc = 2.0},
	"porto_alto": {livre = Vector3(150, 62, 190), alvo = Vector3(262, 0, 300), p = Vector3(150, 40, 200), r = PI, fpv = false},
	"porto_cais": {p = Vector3(262, 9, 289), r = -PI / 2, fpv = false, inc = 6.0},
	"porto_mercado": {p = Vector3(156, 3.6, 248.6), r = -PI / 2, fpv = false, inc = 2.0},
	"porto_dentro": {p = Vector3(176, 3.0, 248.6), r = -PI / 2, fpv = false, inc = 0.0},
	"porto_doca": {livre = Vector3(150, 9, 290), alvo = Vector3(196, 2, 262), p = Vector3(190, 12, 285), r = 0.0, fpv = false},
	"porto_praia": {p = Vector3(128, 7, 300), r = PI / 2 - 0.5, fpv = false, inc = -2.0},
	"porto_pier": {p = Vector3(102, 2.0, 350), r = PI / 2 + 0.2, fpv = false, inc = 3.0},
	"porto_farol": {p = Vector3(236, 9, 380), r = PI + 0.9, fpv = false, inc = 6.0},
	"porto_patio": {p = Vector3(281.5, 4.2, 242), r = -PI / 2 - 1.05, fpv = false, inc = 4.0},
	"porto_tunel": {p = Vector3(296, 2.9, 260.4), r = -PI / 2, fpv = false, inc = 0.0},
	"porto_navio": {livre = Vector3(228, 16, 352), alvo = Vector3(318, 12, 306), p = Vector3(250, 30, 350), r = 0.0, fpv = false},
	"porto_conves": {p = Vector3(363.6, 9.2, 299), r = PI, fpv = false, inc = 2.0},
	"porto_mar": {p = Vector3(300, 14, 380), r = PI, fpv = false, inc = -2.0},
	"porto_noite": {p = Vector3(262, 9, 289), r = -PI / 2, fpv = false, inc = 6.0, luz = 2},
	"porto_farol_noite": {p = Vector3(236, 9, 380), r = PI + 0.9, fpv = false, inc = 8.0, luz = 2},
	"porto_tarde": {livre = Vector3(228, 16, 352), alvo = Vector3(318, 12, 306), p = Vector3(250, 30, 350), r = 0.0, fpv = false, luz = 1},
	"porto_estrada": {p = Vector3(98, 9, 96), r = PI + 0.6, fpv = false, inc = 2.0},
	"porto_corrida": {p = Vector3(330.2, 2.9, 260.4), r = -PI / 2 - 0.55, fpv = false, inc = 4.0, modo = "corrida", arco = 6, pista = 3},
	"porto_farol_noite2": {livre = Vector3(214, 8, 372), alvo = Vector3(268, 14, 408), p = Vector3(240, 30, 380), r = 0.0, fpv = false, luz = 2},
	"porto_noite_alto": {livre = Vector3(222, 34, 350), alvo = Vector3(318, 6, 280), p = Vector3(250, 40, 350), r = 0.0, fpv = false, luz = 2},
	"mapa_porto": {menu = "mapa"},
	"vale_chega": {p = Vector3(-160, 18, -14), r = PI / 2 + 0.25, fpv = false, inc = -6.0},
	"moedas": {disputa = "moedas", regiao = 3, seg = 14.0},
	"batalha": {disputa = "batalha", regiao = 0, seg = 22.0},
	"batalha_neon": {disputa = "batalha", regiao = 2, seg = 30.0},
	"batalha_acao": {disputa = "batalha", regiao = 0, seg = 18.0, acao = true},
	"explosao": {disputa = "batalha", regiao = 0, seg = 1.0, boom = 2},
	"explosao2": {disputa = "batalha", regiao = 0, seg = 1.0, boom = 5},
	"moeda_perto": {disputa = "moedas", regiao = 3, seg = 1.0, perto = true},
	"t_moedas": {menu = "moedas"},
	"t_batalha": {menu = "batalha"},
	"publico_frente": {livre = Vector3(0, 4.6, -334), alvo = Vector3(1.5, 1.2, -300), p = Vector3(-20, 14, -330), r = 0.0, fpv = false, luz = 2},
	"publico_perto": {livre = Vector3(3.0, 2.3, -321.5), alvo = Vector3(0.5, 1.45, -312), p = Vector3(-20, 14, -330), r = 0.0, fpv = false, luz = 2},
	"publico_meio": {livre = Vector3(-6.0, 3.2, -299), alvo = Vector3(-3.0, 1.2, -290), p = Vector3(-20, 14, -330), r = 0.0, fpv = false, luz = 2},
	"turbo": {p = Vector3(0, 9, 4), r = 0.0, fpv = false, vel = Vector3(0, 0, -30), inc = 2.0, turbo = true, n = 16},
	"turbo_fpv": {p = Vector3(0, 5, -190), r = 0.0, fpv = true, vel = Vector3(0, 0, -30), inc = 2.0, turbo = true, n = 16},
	"moeda_brilho": {disputa = "moedas", regiao = 0, seg = 6.0, brilho = 2},
	"moeda_brilho_fpv": {disputa = "moedas", regiao = 0, seg = 6.0, brilho = 2, fpv = true},
	"ajustes_som": {menu = "ajustes", aba = 2},
	"ajustes_controles": {menu = "ajustes", aba = 0},
	"musicas": {menu = "musicas"},
	"fim_partida": {menu = "fim", resultado = true},
	"junto": {menu = "junto", sala = "procura"},
	"sala_dono": {menu = "sala", sala = "dono"},
	"sala_direta": {menu = "sala", sala = "direta"},
	"sala_visita": {menu = "sala", sala = "visita"},
	"junto_livre": {p = Vector3(0, 5, 23), r = 0.0, fpv = false, sala = "dono", amigos = [Vector3(-1.6, 5.6, 16), Vector3(2.4, 4.6, 12), Vector3(30, 9, -40)]},
	"junto_pausa": {p = Vector3(0, 5, 23), r = 0.0, fpv = false, sala = "dono", amigos = [Vector3(-1.6, 5.6, 16), Vector3(2.4, 4.6, 12), Vector3(30, 9, -40)], painel = "pausa"},
	"junto_corrida": {menu = "fim", sala = "dono", corrida = true},
	"pistas": {menu = "pistas"},
	"mapa": {p = Vector3(0, 5, 23), r = 0.0, fpv = true, painel = "mapa"},
	"pausa": {p = Vector3(0, 5, 23), r = 0.0, fpv = false, painel = "pausa"},
}


func _ready() -> void:
	var a := OS.get_cmdline_user_args()
	var pasta := a[0]
	Config.d = Config.PADRAO.duplicate(true)
	Config.d.adaptavel = false
	var quais: Array = []
	for x in a.slice(1):
		if "=" in x:
			var k := x.get_slice("=", 0)
			Config.d[k] = int(x.get_slice("=", 1))
		else:
			quais.append(x)
	if quais.is_empty():
		quais = CENAS.keys()
	seed(7)
	var j: Node3D = (load("res://cenas/principal.tscn") as PackedScene).instantiate()
	add_child(j)
	var t0 := Time.get_ticks_msec()
	var et := ""
	get_viewport().disable_3d = true # o aquecimento da carga não interessa às imagens
	while not j.pronto:
		await get_tree().process_frame
		if j.tela._carga.text != et:
			et = j.tela._carga.text
			print("%6.1f s  %s" % [(Time.get_ticks_msec() - t0) / 1000.0, et])
	get_viewport().disable_3d = false
	j.clima.amb.sky.process_mode = Sky.PROCESS_MODE_QUALITY # com poucos quadros, o reflexo do céu precisa sair de uma vez
	print("carregou em %.1f s" % ((Time.get_ticks_msec() - t0) / 1000.0))
	print("memória: jogo %d MB, vídeo %d MB (texturas %d, malhas %d)" % [Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0, Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0,
		Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1048576.0, Performance.get_monitor(Performance.RENDER_BUFFER_MEM_USED) / 1048576.0])
	for n: String in quais:
		t0 = Time.get_ticks_msec()
		var c: Dictionary = CENAS[n]
		Config.d.luz = c.get("luz", 0)
		if c.get("modelo", 0) != Config.d.modelo:
			Config.muda("modelo", c.get("modelo", 0))
		if c.has("sala"):
			_faz_sala(c)
		if c.has("menu"):
			j.menu()
			if c.has("corrida"):
				j.tela.resultado({tempo = 61.4, centros = 6, recorde = false, antes = 58.2, eco = false, total = 14, junto = true})
			if c.has("resultado"):
				j.tela.resultado({tipo = "batalha", arena = "Vila do Sol", pos = 2, venceu = false, pontos = 0, abates = 3, tempo = 96.0, antes = 1, vitorias = 1,
					tabela = [["Gavião", 2], ["Você", 3], ["Trovão", 1], ["Faísca", 1], ["Corisco", 0], ["Zumbido", 0], ["Libélula", 0], ["Beija-Flor", 0]].map(func(q): return {nome = q[0], abates = q[1], pontos = 0, eu = q[0] == "Você"})})
			elif c.menu != "menu" and not c.has("corrida"):
				j.tela.abre(c.menu)
				if c.has("aba"):
					var bs: Array = j.tela._telas.ajustes.find_children("*", "Button", true, false).filter(func(b): return b.text in ["Controles", "Gráficos", "Som e luz"])
					bs[c.aba].button_pressed = true
					bs[c.aba].pressed.emit()
			get_viewport().disable_3d = true
			for i in 8:
				await get_tree().process_frame
			get_viewport().disable_3d = false
			await get_tree().process_frame
		elif c.has("disputa"):
			await _disputa(j, c)
		else:
			j.comeca("livre")
			j.camera.fpv = c.fpv
			j.drone.coloca(c.p, c.r)
			if c.has("modo"):
				j.modo = c.modo
				j.corrida = j.corridas[c.get("pista", 0)]
				j.hud.corrida = j.corrida
				j.hud.modo = c.modo
				j.hud.destino = null
				j.corrida.prepara(c.p)
				j.corrida.atual = c.arco
				j.corrida._pinta()
				j.corrida.tempo = 14.62
				j.corrida.larga()
			j.camera.aplica_visao()
			j.camera._alvo_inc = c.get("inc", 0.0)
			j.mundo.atualiza(c.p, 0.0, true)
			j.clima.atualiza(c.p, true)
			if c.has("amigos"):
				Rede.em_jogo = true
				var k := 0
				for q in Rede.outros():
					q.no.coloca(c.amigos[k], 0.3 * k)
					q.no.visible = true
					k += 1
			if c.has("vel"):
				j.drone.vel = c.vel
			if c.has("turbo"):
				j.drone.turbo = true
				j.drone.impulso = 1.0
				Comandos.roteiro = {frente = 1.0, turbo = true}
			else:
				Comandos.roteiro = null
			if c.has("livre"):
				j.camera.drone = null
				j.hud.visible = false
				j.camera.global_position = c.livre
				j.camera.look_at(c.alvo)
				j.camera.fov = 45.0
				j.camera.atr.dof_blur_far_enabled = false
			get_viewport().disable_3d = true
			for i in c.get("n", 3 if c.has("vel") else 10):
				await get_tree().process_frame
			if c.has("segue"): # fotografa o trem de perto, onde ele estiver
				var q: Node3D = j.mundo.get(c.segue)._trem[1].no
				j.camera.drone = null
				j.hud.visible = false
				if c.segue == "neon" and c.has("s"):
					j.mundo.neon._trem_s = c.s
					j.mundo.neon._anda_trem(0.001)
				if c.segue == "vale": # um pouco antes de parar na estação, com a fumaça já formada
					var va: Vale = j.mundo.vale
					va._s = va._para_em + c.get("s", -14.0)
					Engine.max_physics_steps_per_frame = 60
					get_viewport().disable_3d = false # partículas só andam em quadros desenhados
					va._v = c.get("v", 5.0)
					va._parado = 0.0
					va._partiu = c.has("s")
					va._fumaca.amount_ratio = 1.0
					va._fumaca.preprocess = 3.5
					va._fumaca.restart()
					for i in c.get("quadros", 4): # com FPS=8, cada quadro vale no máximo 0,1 s para as partículas
						await get_tree().process_frame
				j.camera.global_position = q.global_position + Vector3(0, 11.5 if c.segue == "neon" else 1.5, 0) + c.de
				j.camera.look_at(q.global_position + Vector3(0, 11.0 if c.segue == "neon" else 1.5, 0))
				j.camera.fov = 50.0
			get_viewport().disable_3d = false
			await get_tree().process_frame
			if c.get("fogos", false):
				j.mundo.festival.solta_fogos(6)
				for i in 5: # com --fixed-fps 3, cerca de 1,6 s de queima (sem desenhar o mundo)
					get_viewport().disable_3d = i < 4
					await get_tree().process_frame
			if c.has("painel"):
				j.pausa(true, c.painel)
				for i in 2:
					await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s/%s.png" % [pasta, n])
		if c.has("livre") or c.has("segue"):
			j.camera.drone = j.drone
		var v := get_viewport().get_viewport_rid()
		print("%s  %.1f s  objetos %d  chamadas %d  triângulos %d" % [n, (Time.get_ticks_msec() - t0) / 1000.0,
			RenderingServer.viewport_get_render_info(v, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, RenderingServer.VIEWPORT_RENDER_INFO_OBJECTS_IN_FRAME),
			RenderingServer.viewport_get_render_info(v, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME),
			RenderingServer.viewport_get_render_info(v, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME)])
	get_tree().quit()


## Deixa a partida correr sem desenhar e fotografa um momento em que há um rival à frente.
func _disputa(j: Node3D, c: Dictionary) -> void:
	get_viewport().disable_3d = true
	j._pediu(c.disputa, c.regiao)
	j.camera.fpv = false
	j.camera.aplica_visao()
	var pa: Partida = j.partida
	while not pa.correndo:
		await get_tree().process_frame
	Comandos.roteiro = {}
	while pa.correndo and pa.tempo < c.seg:
		pa.pilotos[0].energia = 72.0
		await get_tree().process_frame
	var melhor := 1e9
	var alvo := Vector3.ZERO
	for i in range(1, 8):
		var q := pa.pilotos[i]
		if q.vivo and q.p.distance_to(pa.anel_c) < melhor:
			melhor = q.p.distance_to(pa.anel_c)
			alvo = q.p
	var a: AStar3D = pa._grafo(c.regiao)
	var de := a.get_point_position(a.get_closest_point(alvo + (pa.anel_c - alvo).normalized() * 13.0 + Vector3(0, 1, 0)))
	j.drone.coloca(de, atan2(de.x - alvo.x, de.z - alvo.z))
	j.camera.aplica_visao()
	for i in 4:
		await get_tree().process_frame
	get_viewport().disable_3d = false
	if c.has("perto"):
		var m := 1e9
		for t in pa.itens:
			if t.falta <= 0.0 and t.p.y < 14.0 and t.p.z < 16.0 and pa._livre(t.p, t.p + Vector3(0.9, 0.9, 6.0)) and t.p.distance_to(Vector3(-236, 9, 12)) < m:
				m = t.p.distance_to(Vector3(-236, 9, 12))
				alvo = t.p
		j.drone.coloca(alvo + Vector3(0.9, 0.2, 3.6), 0.25)
		j.camera.aplica_visao()
	if c.has("acao"): # um rival explodindo, outro trocando tiros
		var b := Basis(Vector3.UP, j.drone.rumo)
		var o: Vector3 = j.drone.global_position
		for k in [[1, Vector3(-2.6, 1.0, -8.5)], [2, Vector3(4.6, 2.4, -15)], [3, Vector3(1.2, 1.6, -9.0)]]:
			pa.pilotos[k[0]].no.coloca(o + b * k[1], j.drone.rumo + PI + k[0] * 0.5)
			pa.pilotos[k[0]].p = o + b * k[1]
			pa.pilotos[k[0]].t_ia = 9.0
		pa._fere(3, 200.0, 0)
		for k in 3:
			pa._dispara(0, o + b * Vector3(-0.2 - 0.6 * k, 0.1 + 0.2 * k, -1.5 - 1.8 * k), (b * Vector3(-0.3, 0.12, -1)).normalized())
			pa._dispara(2, o + b * Vector3(4.4 - 0.9 * k, 2.3 - 0.4 * k, -13.0 + 2.6 * k), (b * Vector3(-0.32, -0.16, 1)).normalized())
		j.hud.feriu(o + b * Vector3(4.6, 0, -15))
		pa.correndo = false
	if c.has("brilho"):
		j.camera.fpv = c.get("fpv", false)
		j.camera.aplica_visao()
		pa.correndo = false
		for i in 3:
			await get_tree().process_frame
		pa._br.estoura(j.drone.global_position + Vector3(0, 0, -0.5), Brilho.OURO, true)
		pa.pilotos[0].pontos = 7
		j.hud._voam = [0.25, 0.7] as Array[float]
		for i in c.brilho - 1:
			await get_tree().process_frame
	if c.has("boom"):
		j.drone.coloca(Vector3(-33, 9, -52), 0.0)
		j.camera.aplica_visao()
		pa.correndo = false
		await get_tree().process_frame
		pa._ex.explode(Vector3(-32, 9.6, -61))
		for i in c.boom - 1:
			await get_tree().process_frame
	for i in (2 if c.has("acao") else 1):
		await get_tree().process_frame


## Sala de mentira, só para fotografar as telas.
func _faz_sala(c: Dictionary) -> void:
	Rede.sai()
	Rede.estado = "" if c.sala == "procura" else "sala"
	Rede.dono = c.sala in ["dono", "direta"]
	multiplayer.multiplayer_peer = OfflineMultiplayerPeer.new()
	Rede.direta = false
	Rede.codigo = "4821"
	Config.d.nome = "Ana"
	if c.sala == "procura":
		Rede.salas = {}
		(func():
			for i in 2:
				Rede.salas["192.168.0.1%d" % i] = {nome = ["Beto", "Carla"][i], codigo = ["4821", "7350"][i], n = 2 - i, porta = 47812, modo = i, versao = "", visto = Time.get_ticks_msec() + 99999}
			Rede.mudou.emit()).call_deferred()
		return
	Rede.direta = c.sala == "direta"
	Rede.escolha = {modo = 0 if c.has("amigos") else 1, lugar = 0, bots = true}
	var l := [["Ana", 0, 0], ["Beto", 3, 4], ["Carla", 1, 1], ["Dudu", 4, 2]]
	for i in l.size():
		var id := (1 if Rede.dono else 2) if i == 0 else (i + 9 if Rede.dono or i > 1 else 1)
		Rede.jogadores[id] = Rede._cadeira({nome = l[i][0], modelo = l[i][1], cor = l[i][2]}, i)
		if i > 0:
			Rede._monta_no(id)
		Rede.progresso[i] = [[14, 61.4, true], [14, 58.9, true], [11, 50.0, false], [9, 48.0, false]][i]
	Rede.em_jogo = c.has("amigos") or c.has("corrida")
