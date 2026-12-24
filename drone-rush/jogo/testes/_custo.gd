extends Node
## Custo relativo de cada parte da cena no renderizador por software.
func _ready() -> void:
	Config.d = Config.PADRAO.duplicate(true)
	Config.d.adaptavel = false
	var j: Node3D = (load("res://cenas/principal.tscn") as PackedScene).instantiate()
	add_child(j)
	var t0 := Time.get_ticks_msec()
	while not j.pronto:
		await get_tree().process_frame
	print("carregou %.1f s" % ((Time.get_ticks_msec() - t0) / 1000.0))
	j.comeca("livre")
	j.drone.coloca(Vector3(1, 4.2, 6), 0.12)
	for i in 3: await get_tree().process_frame
	get_tree().paused = true
	var mede := func(n: String) -> float:
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var t := Time.get_ticks_usec()
		await RenderingServer.frame_post_draw
		var ms := (Time.get_ticks_usec() - t) / 1000.0
		print("%-22s %7.0f ms" % [n, ms])
		return ms
	await mede.call("tudo")
	j.clima.sol.shadow_enabled = false
	await mede.call("sem sombra")
	j.clima.sol.shadow_enabled = true
	j.clima.amb.background_mode = Environment.BG_COLOR
	await mede.call("sem céu")
	j.clima.amb.background_mode = Environment.BG_SKY
	var m: Mundo = j.mundo
	var grupos := {"grama": [], "arvores": m._arv_mmi, "impostores": m._imp_mmi, "festival": [m.festival], "outros": []}
	for ch in m._capim_vivos: grupos.grama.append(m._capim_vivos[ch][0])
	var ag := []
	var chao := []
	var serra := []
	var casas := []
	for c in m.get_children():
		if c is MeshInstance3D:
			if c.material_override and c.material_override.shader.resource_path.ends_with("agua.gdshader"): ag.append(c)
			elif c.material_override and c.material_override.shader.resource_path.ends_with("chao.gdshader"): chao.append(c)
			elif c.material_override and c.material_override.shader.resource_path.ends_with("serra.gdshader"): serra.append(c)
			else: casas.append(c)
		elif c is MultiMeshInstance3D and not (c in grupos.arvores or c in grupos.impostores or c in grupos.grama): grupos.outros.append(c)
	grupos.agua = ag; grupos.chao = chao; grupos.serra = serra; grupos.casas = casas
	for g in grupos:
		for n in grupos[g]: n.visible = false
		await mede.call("sem " + g)
		for n in grupos[g]: n.visible = true
	j.camera.atr.dof_blur_far_enabled = false
	j.clima.amb.glow_enabled = false
	await mede.call("sem brilho/desfoque")
	get_viewport().msaa_3d = Viewport.MSAA_DISABLED
	await mede.call("e sem MSAA")
	get_tree().quit()
