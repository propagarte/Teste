extends Node
## Fotografa as ruas do Distrito Neon para o reflexo do piso molhado.
## Uso: godot --path jogo res://testes/reflexos.tscn -- pasta parte partes   (depois: python arte/neon_reflexos.py pasta)

const LADO := 192


func _ready() -> void:
	var a := OS.get_cmdline_user_args()
	Config.d = Config.PADRAO.duplicate(true)
	Config.d.adaptavel = false
	Config.d.luz = 0
	var j: Node3D = (load("res://cenas/principal.tscn") as PackedScene).instantiate()
	add_child(j)
	get_viewport().disable_3d = true
	while not j.pronto:
		await get_tree().process_frame
	get_viewport().disable_3d = true
	get_tree().paused = true
	j.drone.visible = false
	j.hud.visible = false
	j.tela.visible = false
	j.clima.atualiza(Neon.CENTRO, true)
	j.mundo.neon.mostra(true)
	j.mundo.neon._vida.visible = false
	for t in j.mundo.neon._trem:
		t.no.visible = false
	var amb: Environment = j.clima.amb.duplicate()
	amb.background_mode = Environment.BG_COLOR
	amb.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	amb.tonemap_exposure = 1.0
	amb.glow_enabled = false
	amb.adjustment_enabled = false
	amb.fog_enabled = false
	var v := SubViewport.new()
	v.size = Vector2i(LADO, LADO)
	v.use_hdr_2d = true
	v.msaa_3d = Viewport.MSAA_2X
	v.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(v)
	v.world_3d = j.get_world_3d()
	var c := Camera3D.new()
	c.environment = amb
	c.fov = 90.0
	c.near = 0.1
	c.far = 700.0
	v.add_child(c)
	c.make_current()
	RenderingServer.global_shader_parameter_set("g_lampada", 1.0)
	RenderingServer.global_shader_parameter_set("g_noite", 1.0)
	var pts := Neon.pontos_reflexo()
	for i in pts.size():
		if i % int(a[2]) != int(a[1]):
			continue
		var p := Neon.CENTRO + Vector3(pts[i].x, 1.7, pts[i].y)
		c.position = p
		for l in j.mundo._luzes:
			l.visible = false
		for f in 5:
			c.basis = Basis(Vector3.RIGHT, PI / 2) if f == 4 else Basis(Vector3.UP, f * PI / 2)
			for fundo in 2:
				amb.background_color = Color.WHITE if fundo else Color.BLACK
				amb.background_energy_multiplier = 1.0
				v.render_target_update_mode = SubViewport.UPDATE_ONCE
				await RenderingServer.frame_post_draw
				var im := v.get_texture().get_image()
				im.convert(Image.FORMAT_RGBF)
				var arq := FileAccess.open("%s/p%02d_%d_%d.raw" % [a[0], i, f, fundo], FileAccess.WRITE)
				arq.store_buffer(im.get_data())
		print("ponto ", i)
	get_tree().quit()
