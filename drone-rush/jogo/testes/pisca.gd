extends Node
## Filma quadros seguidos com a câmera andando sobre o público: args: pasta luz quadros x y z ax ay az vx vy vz
func _ready() -> void:
	Config.d = Config.PADRAO.duplicate(true)
	Config.d.adaptavel = false
	var a := OS.get_cmdline_user_args()
	Config.d.luz = int(a[1])
	Config.d.qualidade = 0
	var j: Node3D = (load("res://cenas/principal.tscn") as PackedScene).instantiate()
	add_child(j)
	get_viewport().disable_3d = true
	while not j.pronto:
		await get_tree().process_frame
	var p := Vector3(float(a[3]), float(a[4]), float(a[5]))
	var alvo := Vector3(float(a[6]), float(a[7]), float(a[8]))
	var v := Vector3(float(a[9]), float(a[10]), float(a[11]))
	j.comeca("livre")
	j.hud.visible = false
	j.drone.coloca(p + Vector3(0, 20, 60), 0.0)
	j.camera.drone = null
	j.camera.fov = 60.0
	j.camera.atr.dof_blur_far_enabled = false
	j.camera.global_position = p
	j.camera.look_at(alvo)
	j.clima.amb.sky.process_mode = Sky.PROCESS_MODE_QUALITY
	for i in 5: await get_tree().process_frame
	get_viewport().disable_3d = false
	for i in 2: await get_tree().process_frame
	for i in int(a[2]):
		j.camera.global_position += v
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_jpg("%s/%02d.jpg" % [a[0], i], 0.8)
	print("PISCA fim")
	get_tree().quit()
