class_name CameraVoo
extends Camera3D
## Primeira pessoa (câmera estabilizada do drone) e terceira pessoa com desvio de paredes; foco automático.

var drone: Drone
var mundo: Mundo
var fpv := true
var inclinacao := 0.0       ## graus, -90 (solo) a 65
var orbita := false          ## vitrine do menu
var segue: Node3D            ## drone de outra pessoa, para quem já saiu da batalha
var _alvo_inc := 0.0
var _antes_solo := 0.0
var _pos := Vector3.ZERO
var _olha := Vector3.ZERO
var _dist := 2.7
var _tremor := 0.0
var _foco := 0.0
var _foco_d := 6.0
var dentro := false        ## a câmera está dentro de uma construção
var _t_foco := 0.0
var _ang := 0.6
var atr: CameraAttributesPractical


func _ready() -> void:
	near = 0.04
	far = 2600.0
	fov = 62.0
	process_mode = Node.PROCESS_MODE_ALWAYS
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	atr = CameraAttributesPractical.new()
	attributes = atr


func alterna() -> void:
	fpv = not fpv
	aplica_visao()


func aplica_visao() -> void:
	drone.visivel(not fpv or orbita)
	_pos = drone.global_position + Basis(Vector3.UP, drone.rumo) * Vector3(0, 0.9, 2.7)
	_olha = drone.global_position


func inclina_por(graus: float) -> void:
	_alvo_inc = clampf(_alvo_inc + graus, -90.0, 65.0)


func solo() -> void:
	if _alvo_inc < -80.0:
		_alvo_inc = _antes_solo if _antes_solo > -80.0 else 0.0
	else:
		_antes_solo = 0.0
		_alvo_inc = -90.0


func nivela() -> void:
	_alvo_inc = 0.0


func treme(f: float) -> void:
	_tremor = minf(1.0, _tremor + f)


func _process(dt: float) -> void:
	if not drone:
		return
	var t := drone.get_global_transform_interpolated()
	var p := t.origin
	if orbita:
		_ang += dt * 0.10
		var b := Vector3(sin(_ang), 0.16, cos(_ang)) * 1.18
		global_position = p + b
		look_at(p + Vector3(0, -0.02, 0) + Basis(Vector3.UP, _ang) * Vector3(-0.42, 0, 0))
		fov = lerpf(fov, 44.0, minf(1.0, dt * 4.0))
		_aplica_foco(dt, 1.2, 1.0)
		return
	if get_tree().paused:
		return
	if segue != null and is_instance_valid(segue):
		var ts := segue.get_global_transform_interpolated()
		var o := ts.origin + Vector3(0, 0.12, 0)
		var atras := Basis(Vector3.UP, ts.basis.get_euler().y) * Vector3(0, 0.75, 2.9)
		var rr := PhysicsRayQueryParameters3D.create(o, o + atras * 1.08)
		var bate := get_world_3d().direct_space_state.intersect_ray(rr)
		var onde: Vector3 = o + atras * (clampf(o.distance_to(bate.position) / atras.length() - 0.08, 0.15, 1.0) if bate else 1.0)
		_pos = onde if _pos.distance_to(onde) > 25.0 else _pos.lerp(onde, 1.0 - exp(-dt * 7.0))
		_olha = o if _olha.distance_to(o) > 25.0 else _olha.lerp(o, 1.0 - exp(-dt * 12.0))
		global_position = _pos
		look_at(_olha + Vector3(0, 0.2, 0))
		fov = lerpf(fov, 62.0, 1.0 - exp(-dt * 4.0))
		_mede_foco(dt)
		return
	inclina_por(Comandos.inclina * dt * 60.0)
	inclinacao = lerpf(inclinacao, _alvo_inc, 1.0 - exp(-dt * 12.0))
	_tremor = maxf(0.0, _tremor - dt * 3.0)
	var tt := Time.get_ticks_msec() * 0.001
	var sac := Vector3(sin(tt * 61.0), sin(tt * 73.0 + 1.0), sin(tt * 67.0 + 2.0)) * _tremor * _tremor * 0.035
	var inc := drone.inclinacao()
	var v := clampf(drone.vel.length() / Drone.V_LIVRE, 0.0, 1.0)
	var turbo := smoothstep(0.0, 1.0, drone.impulso) * clampf(drone.vel.length() / 22.0, 0.0, 1.0)
	sac += Vector3(sin(tt * 47.0), sin(tt * 59.0 + 1.3), 0.0) * turbo * 0.0035
	var rumo := t.basis.get_euler().y
	if fpv:
		var b := Basis(Vector3.UP, rumo)
		# a lente estabiliza quase todo o balanço; sobra um pouco de rolagem para sentir a curva
		b = b * Basis(Vector3.RIGHT, deg_to_rad(inclinacao) + inc.y * 0.10) * Basis(Vector3.BACK, -inc.x * 0.30)
		global_transform = Transform3D(b, p + Basis(Vector3.UP, rumo) * Vector3(0, -0.055, -0.20) + sac)
		fov = lerpf(fov, 64.0 + 7.0 * v * v + 15.0 * turbo, 1.0 - exp(-dt * 4.0))
	else:
		var a := deg_to_rad(clampf(inclinacao, -80.0, 35.0))
		var dir := Basis(Vector3.UP, rumo) * Basis(Vector3.RIGHT, a - 0.20) * Vector3.BACK
		var quer := 2.15 + v * 0.75 + turbo * 0.55
		var q := PhysicsShapeQueryParameters3D.new()
		var s := SphereShape3D.new()
		s.radius = 0.16
		q.shape = s
		q.transform = Transform3D(Basis(), p + Vector3(0, 0.12, 0))
		q.motion = dir * quer
		q.exclude = [drone.get_rid()]
		var livre := get_world_3d().direct_space_state.cast_motion(q)
		var k: float = livre[0] if livre.size() > 0 else 1.0
		_dist = minf(lerpf(_dist, quer, 1.0 - exp(-dt * 3.0)), maxf(quer * k, 0.45))
		_pos = p + Vector3(0, 0.12, 0) + dir * _dist
		global_position = _pos + sac
		_olha = _olha.lerp(p + Vector3(0, 0.16, 0) + drone.vel * 0.035, 1.0 - exp(-dt * 14.0))
		var cima := Vector3.UP if absf(dir.y) < 0.97 else Basis(Vector3.UP, rumo) * Vector3.FORWARD
		look_at(_olha, cima)
		rotate_object_local(Vector3.BACK, -inc.x * 0.12)
		fov = lerpf(fov, 58.0 + 9.0 * v * v + 15.0 * turbo, 1.0 - exp(-dt * 4.0))
	drone.gimbal.rotation.x = deg_to_rad(inclinacao) - drone.modelo.rotation.x
	_mede_foco(dt)


## Foco automático: nítido no panorama; perto de fachadas, interiores ou pessoas o fundo suaviza.
func _mede_foco(dt: float) -> void:
	_t_foco -= dt
	if _t_foco <= 0.0:
		_t_foco = 0.1
		dentro = mundo.dentro(global_position)
		var esp := get_world_3d().direct_space_state
		var soma := 0.0
		var peso := 0.0
		for o in [Vector2.ZERO, Vector2(-0.22, 0), Vector2(0.22, 0), Vector2(0, 0.16), Vector2(0, -0.16)]:
			var dir := (global_basis * Vector3(o.x, o.y, -1.0)).normalized()
			var q := PhysicsRayQueryParameters3D.create(global_position, global_position + dir * 60.0)
			q.exclude = [drone.get_rid()]
			var r := esp.intersect_ray(q)
			var w := 2.5 if o == Vector2.ZERO else 1.0
			soma += w / (global_position.distance_to(r.position) if r else 60.0)
			peso += w
		_foco_d = clampf(peso / soma, 0.6, 60.0)
	var perto := smoothstep(9.0, 2.5, _foco_d)
	if dentro:
		perto = maxf(perto, 0.85)
	if not fpv:
		perto *= 0.8
	_aplica_foco(dt, _foco_d if fpv else maxf(_dist, 1.0), perto)


func _aplica_foco(dt: float, dist: float, forca: float) -> void:
	var n: float = [0.0, 0.055, 0.115][Config.d.desfoque]
	if Config.d.qualidade == 0:
		n = 0.0
	_foco = lerpf(_foco, forca * n, 1.0 - exp(-dt * 4.0))
	atr.dof_blur_far_enabled = _foco > 0.004
	if atr.dof_blur_far_enabled:
		atr.dof_blur_amount = _foco
		atr.dof_blur_far_distance = lerpf(atr.dof_blur_far_distance, dist * 1.6 + 1.2, 1.0 - exp(-dt * 6.0))
		atr.dof_blur_far_transition = dist * 2.0 + 5.0
