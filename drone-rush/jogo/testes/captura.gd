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
		if c.has("menu"):
			j.menu()
			if c.menu != "menu":
				j.tela.abre(c.menu)
			get_viewport().disable_3d = true
			for i in 8:
				await get_tree().process_frame
			get_viewport().disable_3d = false
			await get_tree().process_frame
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
			if c.has("vel"):
				j.drone.vel = c.vel
			if c.has("livre"):
				j.camera.drone = null
				j.hud.visible = false
				j.camera.global_position = c.livre
				j.camera.look_at(c.alvo)
				j.camera.fov = 45.0
				j.camera.atr.dof_blur_far_enabled = false
			get_viewport().disable_3d = true
			for i in (3 if c.has("vel") else 10):
				await get_tree().process_frame
			if c.has("segue"): # fotografa o trem de perto, onde ele estiver
				var q: Node3D = j.mundo.get(c.segue)._trem[1].no
				j.camera.drone = null
				j.hud.visible = false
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
