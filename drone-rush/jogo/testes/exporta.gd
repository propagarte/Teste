extends Node
## Leva o mundo montado para fora do jogo: malhas, posições e materiais, para o Blender renderizar o trailer.
## Uso: godot --path jogo --rendering-method mobile res://testes/exporta.tscn -- pasta

var _malhas := {}
var _mats := {}
var _bin: FileAccess
var saida := {malhas = [], materiais = [], nos = [], marcas = {}}


func _ready() -> void:
	var pasta: String = OS.get_cmdline_user_args()[0]
	Config.d = Config.PADRAO.duplicate(true)
	Config.d.adaptavel = false
	Config.d.grafico = 3
	seed(7)
	var j: Node3D = (load("res://cenas/principal.tscn") as PackedScene).instantiate()
	add_child(j)
	get_viewport().disable_3d = true
	while not j.pronto:
		await get_tree().process_frame
	j.comeca("livre")
	j.drone.coloca(Vector3(0, 60, 40), 0.0)
	for q in [j.mundo.vale, j.mundo.porto]:
		q.mostra(true)
	j.mundo.neon.mostra(true)
	await get_tree().process_frame
	j.set_process(false)
	j.set_physics_process(false)
	for q in [j.mundo.vale, j.mundo.porto, j.mundo.neon]:
		q.mostra(true)
	_bin = FileAccess.open(pasta + "/cena.bin", FileAccess.WRITE)
	for n in find_children("*", "GeometryInstance3D", true, false):
		if n is MeshInstance3D or n is MultiMeshInstance3D:
			_no(n, j)
	saida.marcas = {estatica = str(get_path_to(j))}
	var f := FileAccess.open(pasta + "/cena.json", FileAccess.WRITE)
	f.store_string(JSON.stringify(saida))
	f.close()
	_bin.close()
	print("EXPORTOU malhas %d materiais %d nós %d" % [saida.malhas.size(), saida.materiais.size(), saida.nos.size()])
	get_tree().quit()


func _t(t: Transform3D) -> Array:
	return [t.basis.x.x, t.basis.x.y, t.basis.x.z, t.basis.y.x, t.basis.y.y, t.basis.y.z, t.basis.z.x, t.basis.z.y, t.basis.z.z, t.origin.x, t.origin.y, t.origin.z]


func _no(n: GeometryInstance3D, j: Node) -> void:
	if n.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY or n.visibility_range_begin > 0.0:
		return
	var malha: Mesh = n.multimesh.mesh if n is MultiMeshInstance3D and n.multimesh else (n.mesh if n is MeshInstance3D else null)
	if malha == null:
		return
	var q := {nome = str(j.get_path_to(n)), malha = _malha(malha), visivel = n.is_visible_in_tree(), alcance = n.visibility_range_end, t = _t(n.global_transform), mats = []}
	for s in malha.get_surface_count():
		var m: Material = n.material_override
		if m == null and n is MeshInstance3D:
			m = n.get_surface_override_material(s)
		if m == null:
			m = malha.surface_get_material(s)
		q.mats.append(_mat(m))
	for p in ["cor_parede", "cor_tinta", "lampada", "cor", "tom"]:
		var v = n.get_instance_shader_parameter(p)
		if v != null:
			q[p] = _valor(v)
	if n is MultiMeshInstance3D:
		var mm: MultiMesh = n.multimesh
		var quantos := mm.visible_instance_count if mm.visible_instance_count >= 0 else mm.instance_count
		var d := PackedFloat32Array()
		for i in quantos:
			d.append_array(PackedFloat32Array(_t(mm.get_instance_transform(i))))
			var c := mm.get_instance_color(i) if mm.use_colors else Color.WHITE
			var e := mm.get_instance_custom_data(i) if mm.use_custom_data else Color(0, 0, 0, 0)
			d.append_array(PackedFloat32Array([c.r, c.g, c.b, c.a, e.r, e.g, e.b, e.a]))
		q.multi = {n = quantos, em = _bin.get_position(), cores = mm.use_colors, dados = mm.use_custom_data}
		_bin.store_buffer(d.to_byte_array())
	saida.nos.append(q)


func _malha(m: Mesh) -> int:
	var id := m.get_instance_id()
	if _malhas.has(id):
		return _malhas[id]
	var q := {arq = m.resource_path, nome = m.resource_name, sup = []}
	for s in m.get_surface_count():
		var a := m.surface_get_arrays(s)
		var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var r := {nv = v.size(), tipo = m.surface_get_primitive_type(s) if m is ArrayMesh else 3}
		r.v = _bin.get_position(); _bin.store_buffer(v.to_byte_array())
		if a[Mesh.ARRAY_NORMAL] != null:
			r.n = _bin.get_position(); _bin.store_buffer((a[Mesh.ARRAY_NORMAL] as PackedVector3Array).to_byte_array())
		if a[Mesh.ARRAY_TEX_UV] != null:
			r.uv = _bin.get_position(); _bin.store_buffer((a[Mesh.ARRAY_TEX_UV] as PackedVector2Array).to_byte_array())
		if a[Mesh.ARRAY_TEX_UV2] != null:
			r.uv2 = _bin.get_position(); _bin.store_buffer((a[Mesh.ARRAY_TEX_UV2] as PackedVector2Array).to_byte_array())
		if a[Mesh.ARRAY_COLOR] != null:
			r.cor = _bin.get_position(); _bin.store_buffer((a[Mesh.ARRAY_COLOR] as PackedColorArray).to_byte_array())
		if a[Mesh.ARRAY_INDEX] != null:
			var i: PackedInt32Array = a[Mesh.ARRAY_INDEX]
			r.ni = i.size()
			r.i = _bin.get_position(); _bin.store_buffer(i.to_byte_array())
		q.sup.append(r)
	saida.malhas.append(q)
	_malhas[id] = saida.malhas.size() - 1
	return _malhas[id]


func _valor(v) -> Variant:
	if v is Color: return [v.r, v.g, v.b, v.a]
	if v is Vector2: return [v.x, v.y]
	if v is Vector3: return [v.x, v.y, v.z]
	if v is Vector4: return [v.x, v.y, v.z, v.w]
	if v is Resource: return v.resource_path
	if v is float or v is int or v is bool or v is String: return v
	return str(v)


func _mat(m: Material) -> int:
	if m == null:
		return -1
	var id := m.get_instance_id()
	if _mats.has(id):
		return _mats[id]
	var q := {nome = m.resource_name, p = {}}
	if m is ShaderMaterial:
		q.shader = m.shader.resource_path.get_file().get_basename() if m.shader else ""
		if m.shader:
			for u in m.shader.get_shader_uniform_list():
				var v = m.get_shader_parameter(u.name)
				if v != null:
					q.p[u.name] = _valor(v)
	elif m is StandardMaterial3D:
		q.shader = "padrao"
		q.p = {cor = _valor(m.albedo_color), tex = m.albedo_texture.resource_path if m.albedo_texture else "", rug = m.roughness, met = m.metallic, sem_luz = m.shading_mode == 0, alfa = m.transparency, vc = m.vertex_color_use_as_albedo,
			emis = _valor(m.emission) if m.emission_enabled else [0, 0, 0, 1], forca = m.emission_energy_multiplier}
	saida.materiais.append(q)
	_mats[id] = saida.materiais.size() - 1
	return _mats[id]
