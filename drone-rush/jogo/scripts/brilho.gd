class_name Brilho
extends Node3D
## Reserva de estouros de brilho. O de quem joga acompanha o drone: a 80 km/h, um brilho parado no ar ficaria para trás antes de ser visto.

const DURA := 0.75
const OURO := Color(1.0, 0.70, 0.20)
const VERDE := Color(0.25, 1.0, 0.45)

var _l: Array[Dictionary] = []
var _i := 0
var camera: CameraVoo
var drone: Drone


func _ready() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var r := RandomNumberGenerator.new()
	r.seed = 5
	for k in 30:
		var tipo := 1.0 if k == 0 else (2.0 if k == 1 else 0.0)
		var d := Vector3(r.randfn(), r.randfn() * 0.7, r.randfn()).normalized()
		var s := r.randf()
		for c in [Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, -1), Vector2(1, 1), Vector2(-1, 1)]:
			st.set_normal(d)
			st.set_uv(c * 0.5 + Vector2(0.5, 0.5))
			st.set_uv2(Vector2(s, tipo))
			st.add_vertex(Vector3(c.x, c.y, 0))
	var m := st.commit()
	var mt := ShaderMaterial.new()
	mt.shader = load("res://shaders/brilho.gdshader")
	m.surface_set_material(0, mt)
	for k in 6:
		var no := MeshInstance3D.new()
		no.mesh = m
		no.custom_aabb = AABB(Vector3(-2.5, -2.5, -2.5), Vector3(5, 5, 5))
		no.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		no.visible = false
		add_child(no)
		_l.append({no = no, t = 1.0, meu = false})


func estoura(p: Vector3, cor := OURO, meu := false) -> void:
	var e := _l[_i]
	_i = (_i + 1) % _l.size()
	e.t = 0.0
	e.meu = meu
	e.no.position = p
	e.no.scale = Vector3.ONE * (0.8 if meu else 1.2)
	e.no.visible = true
	e.no.set_instance_shader_parameter("cor", cor)
	e.no.set_instance_shader_parameter("idade", 0.0)


func _process(dt: float) -> void:
	for e in _l:
		if not e.no.visible:
			continue
		e.t += dt / DURA
		if e.t >= 1.0:
			e.no.visible = false
			continue
		if e.meu and drone:
			var alvo := drone.get_global_transform_interpolated().origin + Vector3(0, 0.05, 0)
			if camera and camera.fpv: # em primeira pessoa o brilho abre à frente da lente e escapa pelos lados
				alvo = camera.global_position - camera.global_basis.z * lerpf(1.9, 0.9, e.t)
			e.no.position = (e.no.position as Vector3).lerp(alvo, 1.0 - exp(-dt * 22.0))
		e.no.set_instance_shader_parameter("idade", e.t)
