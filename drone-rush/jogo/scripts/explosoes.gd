class_name Explosoes
extends Node3D
## Reserva de explosões e faíscas prontas para usar: nada é criado no meio da batalha.

var _i := 0
var _j := 0
var _grandes: Array[Dictionary] = []
var _faiscas: Array[GPUParticles3D] = []


func _ready() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	for k in 3:
		var no := Node3D.new()
		add_child(no)
		var fogo := _emissor(30, 0.80, 1.5, 9.0, 3.3, [Color(1.9, 1.35, 0.60, 1.0), Color(1.7, 0.62, 0.10, 0.95), Color(0.75, 0.13, 0.02, 0.75), Color(0.03, 0.025, 0.025, 0.0)], 1.0)
		var faiscas := _emissor(40, 1.0, 8.0, 20.0, 0.26, [Color(2.0, 1.4, 0.7), Color(1.9, 0.75, 0.15), Color(1.2, 0.25, 0.03), Color(0.4, 0.04, 0.0, 0.0)])
		var fumo := _emissor(22, 2.4, 1.0, 5.5, 5.2, [Color(0.5, 0.24, 0.10, 0.0), Color(0.13, 0.12, 0.12, 0.75), Color(0.20, 0.20, 0.21, 0.45), Color(0.25, 0.25, 0.26, 0.0)], 0.0)
		no.add_child(fumo)
		no.add_child(fogo)
		no.add_child(faiscas)
		var q := QuadMesh.new()
		q.size = Vector2.ONE
		var c := MeshInstance3D.new()
		c.mesh = q
		var m := StandardMaterial3D.new()
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		m.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
		m.billboard_keep_scale = true
		m.albedo_texture = _bola()
		m.disable_fog = true
		c.material_override = m
		c.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		c.visible = false
		no.add_child(c)
		var s := AudioStreamPlayer3D.new()
		s.stream = Sons.fluxo("explosao")
		s.bus = "Efeitos"
		s.unit_size = 14.0
		s.max_distance = 260.0
		no.add_child(s)
		_grandes.append({no = no, faiscas = faiscas, fogo = fogo, fumo = fumo, clarao = c, mat = m, som = s})
	for k in 8:
		var f := _emissor(12, 0.35, 3.0, 8.0, 0.07, [Color(1.8, 1.9, 2.0), Color(0.6, 1.2, 2.0), Color(0.25, 0.8, 2.0), Color(0.1, 0.3, 1.0, 0.0)])
		add_child(f)
		_faiscas.append(f)


static func _bola() -> GradientTexture2D:
	var g := GradientTexture2D.new()
	g.width = 64
	g.height = 64
	g.fill = GradientTexture2D.FILL_RADIAL
	g.fill_from = Vector2(0.5, 0.5)
	g.fill_to = Vector2(1.0, 0.5)
	g.gradient = Gradient.new()
	g.gradient.colors = PackedColorArray([Color.WHITE, Color(1, 1, 1, 0.55), Color(1, 1, 1, 0.16), Color(1, 1, 1, 0.03), Color(1, 1, 1, 0)])
	g.gradient.offsets = PackedFloat32Array([0.0, 0.14, 0.38, 0.68, 1.0])
	return g


func _emissor(n: int, vida: float, v0: float, v1: float, tam: float, cores: Array, brilho := -1.0) -> GPUParticles3D:
	var fumo := brilho >= 0.0 # rolos macios; sem isso, faíscas pequenas
	var p := GPUParticles3D.new()
	p.amount = n
	p.lifetime = vida
	p.one_shot = true
	p.emitting = false
	p.explosiveness = 0.95
	p.visibility_aabb = AABB(Vector3(-9, -9, -9), Vector3(18, 18, 18))
	var q := QuadMesh.new()
	q.size = Vector2.ONE * (1.0 if fumo else tam)
	if fumo:
		var mt := ShaderMaterial.new()
		mt.shader = load("res://shaders/fumaca.gdshader")
		mt.set_shader_parameter("t_ruido", Materiais.tex("ruido"))
		mt.set_shader_parameter("brilho", brilho)
		q.material = mt
	else:
		var m := StandardMaterial3D.new()
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
		m.vertex_color_use_as_albedo = true
		m.albedo_texture = _bola()
		m.disable_fog = true
		q.material = m
	p.draw_pass_1 = q
	var pm := ParticleProcessMaterial.new()
	pm.spread = 180.0
	pm.initial_velocity_min = v0
	pm.initial_velocity_max = v1
	pm.damping_min = v0
	pm.damping_max = v1
	pm.gravity = Vector3(0, 1.4 if fumo else -8.0, 0)
	pm.angle_max = 360.0
	pm.scale_min = tam * 0.7 if fumo else 0.6
	pm.scale_max = tam * 1.3 if fumo else 1.3
	var g := GradientTexture1D.new()
	g.use_hdr = brilho != 0.0 # sem isso o motor corta as cores em 1 e o laranja vira amarelo; o renderizador do celular guarda até 2
	g.gradient = Gradient.new()
	g.gradient.colors = PackedColorArray(cores)
	g.gradient.offsets = PackedFloat32Array([0.0, 0.16, 0.5, 1.0])
	pm.color_ramp = g
	if fumo:
		var c := Curve.new()
		c.add_point(Vector2(0, 0.45))
		c.add_point(Vector2(1, 1))
		var ct := CurveTexture.new()
		ct.curve = c
		pm.scale_curve = ct
	p.process_material = pm
	return p


func explode(p: Vector3) -> void:
	var e := _grandes[_i]
	_i = (_i + 1) % _grandes.size()
	e.no.position = p
	for q: GPUParticles3D in [e.fumo, e.fogo, e.faiscas]:
		q.restart()
		q.emitting = true
	e.som.play()
	var c: MeshInstance3D = e.clarao
	c.visible = true
	c.scale = Vector3.ONE * 2.0
	e.mat.albedo_color = Color(5.0, 3.2, 1.6)
	var t := create_tween().set_parallel()
	t.tween_property(c, "scale", Vector3.ONE * 11.0, 0.26)
	t.tween_property(e.mat, "albedo_color", Color(0, 0, 0), 0.26).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)
	t.chain().tween_callback(func(): c.visible = false)


func faisca(p: Vector3) -> void:
	var f := _faiscas[_j]
	_j = (_j + 1) % _faiscas.size()
	f.position = p
	f.restart()
	f.emitting = true
