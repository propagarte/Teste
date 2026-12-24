extends Node3D
## Tira de imagens dos efeitos de partículas, sem abrir o jogo: godot --path jogo --fixed-fps 20 res://testes/efeitos.tscn -- saida.png

func _ready() -> void:
	var sai := OS.get_cmdline_user_args()[0]
	var a := WorldEnvironment.new()
	a.environment = Environment.new()
	a.environment.background_mode = Environment.BG_COLOR
	a.environment.background_color = Color(0.42, 0.47, 0.56)
	a.environment.tonemap_mode = Environment.TONE_MAPPER_AGX # iguais aos do jogo (clima.gd)
	a.environment.glow_enabled = true
	a.environment.glow_intensity = 0.55
	a.environment.glow_bloom = 0.03
	a.environment.glow_hdr_threshold = 1.05
	a.environment.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN
	a.environment.adjustment_enabled = true
	a.environment.adjustment_contrast = 1.02
	a.environment.adjustment_saturation = 1.12
	add_child(a)
	RenderingServer.global_shader_parameter_set("g_noite", 0.0)
	var cam := Camera3D.new()
	cam.position = Vector3(0, 6, 22)
	cam.fov = 50.0
	add_child(cam)
	var ex := Explosoes.new()
	add_child(ex)
	var v := Vale.new() # só para usar o gerador de partículas do trem
	var trem := Node3D.new()
	add_child(trem)
	var f := v._particulas(64, 4.0, Vector2(2.0, 6.0), Color(0.34, 0.33, 0.33), 0.72)
	trem.add_child(f)
	trem.position = Vector3(16, 0, 0)
	var tira := Image.create_empty(480 * 4, 270 * 2, false, Image.FORMAT_RGB8)
	var n := 0
	for i in 82:
		trem.position.x -= 8.0 * 0.05
		if i == 40:
			ex.explode(Vector3(2, 9, 0))
			ex.faisca(Vector3(-7, 10, 0))
		await get_tree().process_frame
		if i in [20, 39, 42, 44, 47, 52, 60, 80]:
			await RenderingServer.frame_post_draw
			var im := get_viewport().get_texture().get_image()
			im.convert(Image.FORMAT_RGB8)
			im.resize(480, 270)
			tira.blit_rect(im, Rect2i(0, 0, 480, 270), Vector2i(n % 4 * 480, n / 4 * 270))
			n += 1
	tira.save_png(sai)
	v.free()
	get_tree().quit()
