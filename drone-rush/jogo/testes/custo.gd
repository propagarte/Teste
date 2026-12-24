extends Node
## Custo relativo de cada parte vista de um ponto. args: x y z ax ay az
func _ready() -> void:
	Config.d = Config.PADRAO.duplicate(true)
	Config.d.adaptavel = false
	var j: Node3D = (load("res://cenas/principal.tscn") as PackedScene).instantiate()
	add_child(j)
	get_viewport().disable_3d = true
	while not j.pronto:
		await get_tree().process_frame
	var a := OS.get_cmdline_user_args()
	var p := Vector3(float(a[0]), float(a[1]), float(a[2]))
	j.comeca("livre")
	j.drone.coloca(p, 0.0)
	j.camera.drone = null
	j.camera.global_position = p
	j.camera.look_at(Vector3(float(a[3]), float(a[4]), float(a[5])))
	j.mundo.atualiza(p, 0.0, true)
	j.clima.atualiza(p, true)
	for i in 6: await get_tree().process_frame
	get_viewport().disable_3d = false
	for i in 2: await get_tree().process_frame
	get_tree().paused = true
	var mede := func(n: String) -> float:
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var t := Time.get_ticks_usec()
		await RenderingServer.frame_post_draw
		var ms := (Time.get_ticks_usec() - t) / 1000.0
		var v := get_viewport().get_viewport_rid()
		print("%-22s %6.0f ms  %4d chamadas %8d tri" % [n, ms, RenderingServer.viewport_get_render_info(v, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME),
			RenderingServer.viewport_get_render_info(v, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME)])
		return ms
	await mede.call("tudo")
	var soma := {}
	for n: GeometryInstance3D in j.find_children("*", "GeometryInstance3D", true, false):
		if not n.is_visible_in_tree() or not (n is MeshInstance3D or n is MultiMeshInstance3D):
			continue
		var me: Mesh = n.mesh if n is MeshInstance3D else n.multimesh.mesh
		if me == null:
			continue
		var cx: AABB = n.global_transform * n.get_aabb()
		var dist := Vector3(maxf(absf(p.x - cx.get_center().x) - cx.size.x / 2, 0), 0, maxf(absf(p.z - cx.get_center().z) - cx.size.z / 2, 0)).length()
		if n.visibility_range_end > 0 and dist > n.visibility_range_end or dist < n.visibility_range_begin:
			continue
		var fora := false
		for pl: Plane in j.camera.get_frustum():
			fora = fora or pl.distance_to(cx.get_support(-pl.normal)) > 0
		if fora:
			continue
		var tri := 0
		for k in me.get_surface_count():
			tri += (me.surface_get_array_index_len(k) if me.surface_get_array_index_len(k) > 0 else me.surface_get_array_len(k)) / 3 if me is ArrayMesh else 2
		var q: int = 1 if n is MeshInstance3D else (n.multimesh.instance_count if n.multimesh.visible_instance_count < 0 else n.multimesh.visible_instance_count)
		var ch := "%s %s" % [n.get_parent().name if n.get_parent() else "", me.resource_name if me.resource_name else me.get_class()]
		var v: Array = soma.get(ch, [0, 0, 0])
		soma[ch] = [v[0] + tri * q, v[1] + me.get_surface_count(), v[2] + q]
	var ord := soma.keys()
	ord.sort_custom(func(a, b): return soma[a][0] > soma[b][0])
	for ch in ord.slice(0, 18):
		print("%8d tri %4d superfícies %5d cópias  ms  %s" % [soma[ch][0], soma[ch][1], soma[ch][2], ch])
	soma = {}
	for n: GeometryInstance3D in j.find_children("*", "GeometryInstance3D", true, false):
		if not n.is_visible_in_tree() or n.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF or not (n is MeshInstance3D or n is MultiMeshInstance3D):
			continue
		var me: Mesh = n.mesh if n is MeshInstance3D else n.multimesh.mesh
		var cx: AABB = n.global_transform * n.get_aabb()
		var dist := Vector3(maxf(absf(p.x - cx.get_center().x) - cx.size.x / 2, 0), 0, maxf(absf(p.z - cx.get_center().z) - cx.size.z / 2, 0)).length()
		if me == null or dist > Config.cena().alcance or n.visibility_range_end > 0 and dist > n.visibility_range_end or dist < n.visibility_range_begin:
			continue
		var tri := 0
		for k in me.get_surface_count():
			tri += (me.surface_get_array_index_len(k) if me.surface_get_array_index_len(k) > 0 else me.surface_get_array_len(k)) / 3 if me is ArrayMesh else 2
		var q: int = 1 if n is MeshInstance3D else (n.multimesh.instance_count if n.multimesh.visible_instance_count < 0 else n.multimesh.visible_instance_count)
		var ch := "%s %s" % [n.get_parent().name if n.get_parent() else "", me.resource_name if me.resource_name else me.get_class()]
		var v: Array = soma.get(ch, [0, 0, 0])
		soma[ch] = [v[0] + tri * q, v[1] + me.get_surface_count(), v[2] + q]
	ord = soma.keys()
	ord.sort_custom(func(a, b): return soma[a][0] > soma[b][0])
	print("sombras  ms")
	for ch in ord.slice(0, 14):
		print("%8d tri %4d superfícies %5d cópias  ms  %s" % [soma[ch][0], soma[ch][1], soma[ch][2], ch])
	if a.size() > 6:
		print("0 ms fim")
		get_tree().quit()
		return
	var f: Festival = j.mundo.festival
	var fx := []
	for q in f._feixes: fx.append(q.feixe)
	var grupos := {"publico": [f._publico], "feixes": fx, "banda": [f.banda], "roda": [f._roda] + f._gondolas, "luzes": f._spots + f._frente + [f._omni], "arvores": j.mundo._arv_mmi, "impostores": j.mundo._imp_mmi}
	var gr := []
	for ch in j.mundo._capim_vivos: gr.append(j.mundo._capim_vivos[ch][0])
	grupos.grama = gr
	var ne: Neon = j.mundo.neon
	if ne.dentro:
		grupos.gente_neon = [ne._gente]
		grupos.andantes_neon = [ne._andantes]
		grupos.carros = ne._carros.map(func(c): return c.no)
		grupos.trem = ne._trem.map(func(c): return c.no)
		grupos.passeio = [f._passeio, f._andantes]
		for g in ["neon_carro", "neon_mercado", "neon_poste"]:
			grupos[g] = ne._perto.get_children().filter(func(n): return (n is MeshInstance3D and n.mesh in [j.mundo.peca(g).malha, j.mundo.peca(g).detalhe]) or (n is MultiMeshInstance3D and n.multimesh.mesh == j.mundo.peca(g).malha))
	for g in grupos:
		for n in grupos[g]: n.visible = false
		await mede.call("sem " + g)
		for n in grupos[g]: n.visible = true
	j.clima.sol.shadow_enabled = false
	await mede.call("sem sombra do sol")
	j.clima.amb.glow_enabled = false
	await mede.call("e sem brilho")
	get_tree().quit()
