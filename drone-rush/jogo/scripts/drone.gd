class_name Drone
extends CharacterBody3D
## Voo estabilizado: comandos proporcionais viram velocidade-alvo; o corpo inclina, acelera, freia e paira.

signal bateu(forca: float)
signal ligou_turbo

const V_LIVRE := 16.0
const V_TREINO := 9.0
const V_PRECISAO := 4.0
const TURBO := 1.85            ## quantas vezes mais rápido
const TURBO_DURA := 3.5        ## segundos de carga nas disputas; no voo livre não acaba
const TURBO_VOLTA := 5.5       ## segundos para encher
const TETO := 96.0
const LIMITES: Array[Rect2] = [Rect2(-150, -430, 300, 580), Rect2(110, -430, 312, 262), Rect2(-424, -122, 284, 238), Rect2(44, 90, 388, 352)] ## Vila e Festival; estrada e Distrito Neon; Vale dos Trilhos (x, z)

var vmax := V_LIVRE
var turbo := false
var turbo_carga := 1.0
var turbo_livre := true        ## sem gasto de carga
var impulso := 0.0             ## 0 a 1, o turbo suavizado (câmera, som, rastro)
var _seco := false             ## a carga acabou: espera recuperar um pouco
var _solto := 0.0
var ativo := false
var rumo := 0.0
var vel := Vector3.ZERO
var acel := Vector3.ZERO
var giro_vel := 0.0
var pousado := false
var limites := LIMITES ## as partidas usam um trecho só
var teto := TETO
var fora := false
var modelo: Node3D
var gimbal: Node3D
var proximo := {}  ## alertas de proximidade: esq, dir, cima, baixo, frente
var _inclina := Vector2.ZERO
var _helices: Array[MeshInstance3D] = []
var _chamas: Array[Node3D] = []
var _id := 0
var _a_vista := true
var _rot := 0.0
var _forca := 0.0
var _farol: SpotLight3D
var _motor: AudioStreamPlayer
var _vento: AudioStreamPlayer
var _rastros: Array[Node3D] = []
var _rastro := -1
var _semente := randf() * 100.0
var _tempo := 0.0


func _ready() -> void:
	motion_mode = CharacterBody3D.MOTION_MODE_FLOATING
	wall_min_slide_angle = 0.0
	max_slides = 5
	safe_margin = 0.02
	var c := CollisionShape3D.new()
	var b := BoxShape3D.new()
	b.size = Vector3(0.64, 0.34, 0.64)
	c.shape = b
	add_child(c)
	_troca_modelo()
	_farol = SpotLight3D.new()
	_farol.position = Vector3(0, -0.05, -0.2)
	_farol.rotation.x = -0.16
	_farol.spot_range = 24.0
	_farol.spot_angle = 34.0
	_farol.light_color = Color(0.86, 0.94, 1.0)
	_farol.light_energy = 0.0
	add_child(_farol)
	_motor = Sons.continuo(self, "motor", "Drone")
	_vento = Sons.continuo(self, "vento", "Drone")
	aplica_visual()
	Config.mudou.connect(aplica_visual)


## Junta as peças do modelo escolhido no hangar. `dono` guarda as referências das hélices (nulo para vitrines simples).
static func monta_modelo(dono: Drone = null, qual := -1, cor = null) -> Node3D:
	var r := Node3D.new()
	var id: String = Config.MODELOS[qual if qual >= 0 else Config.d.modelo].id
	var pos: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://modelos/drone_%s.json" % id)).pontos
	var malha := func(n: String) -> MeshInstance3D:
		var cena: Node = (load("res://modelos/%s.glb" % n) as PackedScene).instantiate()
		var o: MeshInstance3D = cena.find_children("*", "MeshInstance3D", true, false)[0]
		var m := MeshInstance3D.new()
		m.mesh = o.mesh
		for i in m.mesh.get_surface_count():
			m.mesh.surface_set_material(i, Materiais.pega(m.mesh.surface_get_material(i).resource_name, n))
		cena.free()
		return m
	r.add_child(malha.call("drone_" + id))
	if pos.has("gimbal"):
		var g: MeshInstance3D = malha.call("drone_gimbal")
		g.name = "gimbal"
		g.position = Mundo.v3(pos.gimbal)
		r.add_child(g)
		var gf: MeshInstance3D = malha.call("drone_garfo")
		gf.position = g.position
		r.add_child(gf)
	else: # câmera fixa no casco
		var g := Node3D.new()
		g.name = "gimbal"
		r.add_child(g)
	var raio: float = pos.get("raio", 0.118)
	var q := QuadMesh.new()
	q.size = Vector2.ONE * raio * 2.0
	q.orientation = PlaneMesh.FACE_Y
	var md := ShaderMaterial.new()
	md.shader = load("res://shaders/helice.gdshader")
	q.material = md
	var i := 0
	for p in pos.motores:
		var h: MeshInstance3D = malha.call("drone_helice")
		h.position = Mundo.v3(p) + Vector3(0, 0.012 if raio > 0.06 else 0.004, 0)
		h.scale = Vector3.ONE * raio / 0.118
		h.set_meta("sentido", 1.0 if i in [0, 3] else -1.0)
		r.add_child(h)
		var dc := MeshInstance3D.new()
		dc.mesh = q
		dc.position = h.position + Vector3(0, 0.005 * raio / 0.118, 0)
		dc.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		dc.set_meta("some", true)
		r.add_child(dc)
		if dono:
			dono._helices.append(h)
		i += 1
	if pos.has("propulsores"):
		var c := CylinderMesh.new()
		c.top_radius = 0.0155
		c.bottom_radius = 0.004
		c.height = 0.17
		c.radial_segments = 20
		c.cap_top = false
		c.cap_bottom = false
		var mc := ShaderMaterial.new()
		mc.shader = load("res://shaders/chama.gdshader")
		c.material = mc
		for p in pos.propulsores:
			var eixo := Node3D.new()
			eixo.position = Mundo.v3(p)
			eixo.rotation.x = -PI / 2
			var f := MeshInstance3D.new()
			f.mesh = c
			f.position.y = -0.083
			f.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			f.set_meta("some", true)
			eixo.add_child(f)
			r.add_child(eixo)
			if dono:
				dono._chamas.append(eixo)
	Drone.pinta(r, cor if cor != null else Config.cor_drone())
	return r


func _troca_modelo() -> void:
	var some := modelo != null and not _a_vista
	if modelo:
		modelo.queue_free()
	_helices.clear()
	_chamas.clear()
	_id = Config.d.modelo
	modelo = Drone.monta_modelo(self)
	add_child(modelo)
	gimbal = modelo.get_node("gimbal")
	if some:
		visivel(false)


static func pinta(n: Node, c: Color) -> void:
	for m: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		m.set_instance_shader_parameter("cor_tinta", c)
		if m.mesh is QuadMesh and m.mesh.material is ShaderMaterial:
			m.mesh.material.set_shader_parameter("ponta", c)


func aplica_visual() -> void:
	if _id != Config.d.modelo:
		_troca_modelo()
	Drone.pinta(modelo, Config.cor_drone())
	if _rastro == Config.d.rastro:
		return
	_rastro = Config.d.rastro
	for r in _rastros:
		r.queue_free()
	_rastros.clear()
	var eco: bool = Config.d.rastro > 0
	# sem o Eco, o rastro só aparece no turbo
	for s in [-1.0, 1.0]:
		var t := Trail3D.new()
		t.position = Vector3(0.2 * s, 0.04, 0.16)
		t.width = 0.06 if eco else 0.05
		var cur := Curve.new()
		cur.add_point(Vector2(0, 1))
		cur.add_point(Vector2(1, 0))
		t.width_curve = cur
		var sh := Shader.new()
		# some junto da câmera (senão vira uma faixa chapada na frente da tela) e apaga nas beiradas da fita
		sh.code = "shader_type spatial;\nrender_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled;\n" \
			+ "void vertex(){ if (dot(CUSTOM0.xyz, CUSTOM0.xyz) > 0.0) { vec3 p = VERTEX - (inverse(MODELVIEW_MATRIX) * vec4(0.0, 0.0, 0.0, 1.0)).xyz; VERTEX += CUSTOM0.w * normalize(cross(p, CUSTOM0.xyz)); } }\n" \
			+ "void fragment(){ float b = 1.0 - abs(UV.y * 2.0 - 1.0); ALBEDO = COLOR.rgb * (0.6 + 1.6 * b * b); ALPHA = COLOR.a * smoothstep(0.0, 0.8, b) * smoothstep(1.2, 3.4, -VERTEX.z); }"
		var m := ShaderMaterial.new()
		m.shader = sh
		t.material_mode = LineBase3D.MATERIAL_MODE_CUSTOM
		t.material = m
		t.color = Color(0.15, 0.65, 1.0) if eco else Color(1.0, 0.42, 0.10)
		var g := Gradient.new()
		g.colors = PackedColorArray([Color(1, 1, 1, 0.75 if eco else 0.55), Color(1, 1, 1, 0.0)])
		t.color_gradient = g
		t.lifetime = 0.9 if eco else 0.40
		t.emitting = eco
		add_child(t)
		_rastros.append(t)


func coloca(p: Vector3, r: float) -> void:
	global_position = p
	rumo = r
	vel = Vector3.ZERO
	acel = Vector3.ZERO
	giro_vel = 0.0
	turbo = false
	turbo_carga = 1.0
	_seco = false
	Comandos.toque_turbo = false
	_inclina = Vector2.ZERO
	rotation = Vector3(0, rumo, 0)
	reset_physics_interpolation()


func visivel(v: bool) -> void:
	_a_vista = v
	for m: GeometryInstance3D in modelo.find_children("*", "GeometryInstance3D", true, false):
		if m.has_meta("some"):
			m.visible = v
		else:
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if v else GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY


func velocidade_kmh() -> float:
	return vel.length() * 3.6


func _physics_process(dt: float) -> void:
	RenderingServer.global_shader_parameter_set("g_drone", global_position)
	if not ativo:
		turbo = false
		impulso = move_toward(impulso, 0.0, dt * 2.0)
		_forca = move_toward(_forca, 0.55, dt)
		_anima(dt)
		return
	var prec := Comandos.precisao
	var vm := V_PRECISAO if prec else vmax
	var base := Basis(Vector3.UP, rumo)
	var pedido := Vector3(Comandos.lado, 0.0, -Comandos.frente).limit_length(1.0)
	_passo_turbo(pedido, prec, dt)
	if turbo:
		vm *= TURBO
	var alvo := base * (pedido * vm)
	alvo.y = Comandos.sobe * (2.2 if prec else (6.0 if Comandos.sobe > 0.0 else 4.6)) * (1.5 if turbo else 1.0)
	# respiração do pairar: brisa leve quando os comandos estão soltos
	_tempo += dt
	var t := _tempo + _semente
	if pedido.length() < 0.05:
		alvo += Vector3(sin(t * 0.9), sin(t * 1.3) * 0.7, cos(t * 0.7)) * 0.045
	# limite do mapa: a contenção cresce e empurra de volta
	var p := global_position
	fora = false
	# as áreas se encostam: vale a folga da melhor delas; perto da borda, empurra para dentro dessa
	var melhor := limites[0]
	var folga := -1e9
	for r in limites:
		var g := minf(minf(p.x - r.position.x, r.end.x - p.x), minf(p.z - r.position.y, r.end.y - p.z))
		if g > folga:
			folga = g
			melhor = r
	if folga < 6.0:
		fora = true
		var dentro := Vector2(clampf(p.x, melhor.position.x + 6.0, melhor.end.x - 6.0), clampf(p.z, melhor.position.y + 6.0, melhor.end.y - 6.0))
		for e in 2:
			var emp := dentro.x - p.x if e == 0 else dentro.y - p.z
			if emp != 0.0:
				var k := clampf(absf(emp) / 6.0, 0.0, 1.0)
				if e == 0:
					alvo.x = lerpf(alvo.x, signf(emp) * 4.0 * k, k)
				else:
					alvo.z = lerpf(alvo.z, signf(emp) * 4.0 * k, k)
	# em alta velocidade é preciso começar a frear antes: olha onde o drone pararia
	for e in [0, 2]:
		if absf(vel[e]) > 9.0:
			var para := p
			para[e] += signf(vel[e]) * (vel[e] * vel[e] / 26.0 + 2.0)
			if not limites.any(func(r: Rect2): return r.has_point(Vector2(para.x, para.z))) and alvo[e] * vel[e] > 0.0:
				alvo[e] = 0.0
	if p.y > teto - 3.0:
		alvo.y = minf(alvo.y, (teto - p.y) * 1.5)
	var erro := alvo - vel
	var freando := pedido.length() < 0.05 or alvo.dot(vel) < 0.0
	var amax := 15.0 if prec else ((14.0 + maxf(0.0, vel.length() - V_LIVRE) * 0.6) if freando else (24.0 if turbo else 11.5))
	var quer := (erro * (4.6 if prec else 3.1)).limit_length(amax)
	acel = acel.lerp(quer, 1.0 - exp(-dt * 11.0))
	vel += acel * dt
	var gmax := deg_to_rad(52.0 if prec else 118.0)
	giro_vel = lerpf(giro_vel, -Comandos.giro * gmax, 1.0 - exp(-dt * (9.0 if absf(Comandos.giro) > 0.05 else 13.0)))
	rumo = wrapf(rumo + giro_vel * dt, -PI, PI)
	rotation = Vector3(0, rumo, 0)
	velocity = vel
	var antes := vel
	move_and_slide()
	pousado = false
	var pancada := 0.0
	for i in get_slide_collision_count():
		var n := get_slide_collision(i).get_normal()
		if n.y > 0.7 and antes.length() < 3.0:
			pousado = true
		# a velocidade já corrigida: vários contatos com a mesma parede contam como um só
		var vn := vel.dot(n)
		if vn < 0.0:
			vel -= n * vn * (1.18 if vn < -2.0 else 1.0)
			acel -= n * minf(acel.dot(n), 0.0)
			pancada = maxf(pancada, -vn)
	if pancada > 1.6:
		vel *= 0.82
		bateu.emit(pancada)
	var loc := base.inverse() * acel
	var vl := base.inverse() * vel
	var inc := Vector2(loc.x / 9.8 * 0.75 + vl.x * 0.017, loc.z / 9.8 * 0.75 + vl.z * 0.017)
	if pousado:
		inc *= 0.1
	_inclina = _inclina.lerp(inc.limit_length(0.56), 1.0 - exp(-dt * 9.0))
	_forca = lerpf(_forca, 0.62 + clampf(acel.length() * 0.022 + vel.length() * 0.008 + maxf(vel.y, 0.0) * 0.03, 0.0, 0.45) - (0.30 if pousado else 0.0), 1.0 - exp(-dt * 7.0))
	_alertas()
	_anima(dt)


## Liga e gasta a carga do turbo. Na tela ele se desliga sozinho quando o piloto solta os comandos.
func _passo_turbo(pedido: Vector3, prec: bool, dt: float) -> void:
	var anda := pedido.length() > 0.25 or absf(Comandos.sobe) > 0.5
	_solto = 0.0 if anda else _solto + dt
	if Comandos.toque_turbo and (_solto > 0.6 or prec or _seco):
		Comandos.toque_turbo = false
	var antes := turbo
	turbo = Comandos.turbo and anda and not prec and not _seco and vmax > V_TREINO
	if turbo and not turbo_livre:
		turbo_carga = maxf(0.0, turbo_carga - dt / TURBO_DURA)
		if turbo_carga <= 0.0:
			_seco = true
			turbo = false
	elif not turbo:
		turbo_carga = minf(1.0, turbo_carga + dt / TURBO_VOLTA)
		if turbo_carga > 0.3:
			_seco = false
	if turbo and not antes:
		ligou_turbo.emit()
	impulso = move_toward(impulso, 1.0 if turbo else 0.0, dt * (3.2 if turbo else 1.6))


func turbo_seco() -> bool:
	return _seco


func inclinacao() -> Vector2:
	return _inclina


func _anima(dt: float) -> void:
	var t := Time.get_ticks_msec() * 0.001 + _semente
	modelo.rotation = Vector3(_inclina.y + sin(t * 2.3) * 0.006, 0.0, -_inclina.x + sin(t * 1.9) * 0.006)
	_rot += dt * (34.0 + 40.0 * _forca)
	for h in _helices:
		h.rotation.y = _rot * h.get_meta("sentido")
	for c in _chamas:
		c.scale.y = 0.35 + 1.1 * _forca * clampf(0.35 + vel.length() / V_LIVRE, 0.0, 1.2) * (1.0 + 0.9 * impulso)
		c.get_child(0).set_instance_shader_parameter("forca", _forca)
	if Config.d.rastro == 0:
		for r in _rastros:
			r.emitting = impulso > 0.25 and _a_vista
	var som := 0.0 if get_tree().paused else 1.0
	_motor.pitch_scale = clampf(0.62 + _forca * 0.62 + impulso * 0.22, 0.5, 1.9)
	_motor.volume_linear = som * (0.10 + 0.22 * _forca)
	var v := vel.length() / V_LIVRE
	_vento.volume_linear = som * clampf(v * v * 0.55, 0.0, 0.6)
	_vento.pitch_scale = 0.8 + v * 0.5


func farol(noite: float) -> void:
	_farol.light_energy = 3.2 * noite
	_farol.visible = noite > 0.05


func _alertas() -> void:
	var esp := get_world_3d().direct_space_state
	var b := Basis(Vector3.UP, rumo)
	for k in [["esq", -b.x, 1.1], ["dir", b.x, 1.1], ["cima", Vector3.UP, 1.1], ["baixo", Vector3.DOWN, 0.9], ["frente", -b.z, 2.2]]:
		var q := PhysicsRayQueryParameters3D.create(global_position, global_position + k[1] * (k[2] + 0.35))
		q.exclude = [get_rid()]
		var r := esp.intersect_ray(q)
		proximo[k[0]] = clampf(1.0 - (global_position.distance_to(r.position) - 0.35) / k[2], 0.0, 1.0) if r else 0.0


func altura_do_solo() -> float:
	var q := PhysicsRayQueryParameters3D.create(global_position, global_position + Vector3.DOWN * 120.0)
	q.exclude = [get_rid()]
	var r := get_world_3d().direct_space_state.intersect_ray(q)
	return global_position.y - r.position.y - 0.17 if r else global_position.y
