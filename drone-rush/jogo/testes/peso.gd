extends Node
## Desenhos e triângulos de cada vista, na tela e nas sombras. godot res://testes/peso.tscn -- [chave=valor ...] (configurações)
const VISTAS := {
	"decolagem": [Vector3(0, 5, 23), Vector3(0, 4, -20)], "rua": [Vector3(-1.5, 3, 4), Vector3(0, 3, -40)], "praca": [Vector3(20, 6, 8), Vector3(60, 5, -4)], "alto": [Vector3(20, 46, 60), Vector3(0, 0, -60)],
	"ponte": [Vector3(0, 9, -112), Vector3(0, 5, -200)], "festival": [Vector3(0, 9, -285), Vector3(0, 7, -352)], "atras": [Vector3(-22, 9, -374), Vector3(30, 4, -300)], "publico": [Vector3(0, 4, -322), Vector3(0, 1, -300)],
	"roda": [Vector3(34, 14, -262), Vector3(70, 10, -310)], "neon": [Vector3(236, 5, -298), Vector3(300, 4, -300)], "neon_alto": [Vector3(205, 66, -215), Vector3(290, 0, -300)],
	"vale": [Vector3(-236, 11, 3), Vector3(-236, 9, 40)], "vale_alto": [Vector3(-215, 40, -40), Vector3(-280, 8, 30)], "vale_trem": [Vector3(-292, 11, 60), Vector3(-270, 8, 40)], "vale_mata": [Vector3(-330, 14, -40), Vector3(-370, 10, 40)],
	"porto": [Vector3(141.8, 6, 181), Vector3(190, 4, 260)], "porto_alto": [Vector3(150, 62, 190), Vector3(262, 0, 300)], "porto_cais": [Vector3(262, 9, 289), Vector3(330, 12, 290)], "porto_mercado": [Vector3(156, 4, 248.6), Vector3(190, 3, 249)],
	"porto_praia": [Vector3(128, 7, 300), Vector3(70, 1, 270)], "porto_navio": [Vector3(228, 16, 352), Vector3(318, 12, 306)], "porto_volta": [Vector3(300, 14, 380), Vector3(280, 8, 270)],
	"vale_chega": [Vector3(-150, 18, -14), Vector3(-300, 6, 10)], "vale_corrego": [Vector3(-312, 5.5, 74), Vector3(-304, 6, 20)],
}
func _ready() -> void:
	Config.d = Config.PADRAO.duplicate(true)
	Config.d.adaptavel = false
	var quais := []
	for a in OS.get_cmdline_user_args():
		if "=" in a: Config.d[a.get_slice("=", 0)] = int(a.get_slice("=", 1))
		else: quais.append(a)
	var j: Node3D = (load("res://cenas/principal.tscn") as PackedScene).instantiate()
	add_child(j)
	get_viewport().disable_3d = true
	while not j.pronto:
		await get_tree().process_frame
	j.comeca("livre")
	j.camera.drone = null
	for n in (quais if quais else VISTAS.keys()):
		var v: Array = VISTAS[n]
		j.camera.global_position = v[0]
		j.camera.look_at(v[1])
		j.mundo.atualiza(v[0], 0.0, true)
		j.clima.atualiza(v[0], true)
		get_viewport().disable_3d = true
		for i in 4: await get_tree().process_frame
		get_viewport().disable_3d = false
		for i in 2: await RenderingServer.frame_post_draw
		var r := get_viewport().get_viewport_rid()
		var l := []
		for t in [RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_SHADOW]:
			l.append("%5d desenhos %8d tri" % [RenderingServer.viewport_get_render_info(r, t, RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME), RenderingServer.viewport_get_render_info(r, t, RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME)])
		print("PESO %-12s tela %s   sombra %s" % [n, l[0], l[1]])
	print("PESO fim")
