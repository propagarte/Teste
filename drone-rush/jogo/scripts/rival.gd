class_name Rival
extends Node3D
## Piloto virtual: segue rotas livres de obstáculos (arenas.json), inclina como um drone de verdade e nunca atravessa paredes.

const NOMES := ["Faísca", "Gavião", "Corisco", "Libélula", "Trovão", "Zumbido", "Beija-Flor"]
const CORES := [Color(0.95, 0.16, 0.10), Color(0.10, 0.42, 0.95), Color(0.98, 0.72, 0.08), Color(0.62, 0.20, 0.92), Color(0.10, 0.72, 0.32), Color(0.96, 0.30, 0.62), Color(0.10, 0.76, 0.80)]

var vel := Vector3.ZERO
var veloz := 9.0             ## velocidade de cruzeiro, m/s
var rota: PackedVector3Array ## pontos que faltam percorrer
var olhar = null             ## ponto para onde o nariz aponta (nulo: para onde voa)
var destino := -1            ## nó do fim da rota
var pressa := 0.0            ## segundos de aceleração extra, ao fugir
var _guia := Vector3.ZERO    ## ponto que corre pela rota; o corpo o persegue com atraso
var _v := 0.0
var _modelo: Node3D
var _helices: Array[Node3D] = []
var _giro := 0.0
var _rumo := 0.0
var _tempo := randf() * 9.0


func monta(modelo: int, cor: Color) -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON
	_modelo = Drone.monta_modelo(null, modelo, cor)
	add_child(_modelo)
	for m: GeometryInstance3D in _modelo.find_children("*", "GeometryInstance3D", true, false):
		m.visibility_range_end = 190.0
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if m.has_meta("sentido"):
			_helices.append(m)


func coloca(p: Vector3, rumo: float) -> void:
	position = p
	_guia = p
	_rumo = rumo
	rotation = Vector3(0, rumo, 0)
	vel = Vector3.ZERO
	_v = 0.0
	rota = PackedVector3Array()
	olhar = null
	destino = -1
	reset_physics_interpolation()


func chegou() -> bool:
	return rota.is_empty()


func anda(dt: float) -> void:
	_tempo += dt
	pressa = maxf(0.0, pressa - dt)
	var quer := veloz * (1.6 if pressa > 0.0 else 1.0) if not rota.is_empty() else 0.0
	_v = move_toward(_v, quer, dt * (9.0 if rota.is_empty() else (16.0 if pressa > 0.0 else 6.0)))
	var passo := _v * dt
	while passo > 0.0 and not rota.is_empty():
		var e := _guia.distance_to(rota[0])
		if e <= passo:
			passo -= e
			_guia = rota[0]
			rota.remove_at(0)
		else:
			_guia = _guia.move_toward(rota[0], passo)
			passo = 0.0
	var antes := position
	position = position.lerp(_guia + Vector3(0, sin(_tempo * 1.4) * 0.10, 0), 1.0 - exp(-dt * 5.5))
	var v := (position - antes) / maxf(dt, 0.0001)
	var acel := (v - vel) / maxf(dt, 0.0001)
	vel = v
	var alvo: float = _rumo
	if olhar != null:
		alvo = atan2(position.x - olhar.x, position.z - olhar.z)
	elif Vector2(vel.x, vel.z).length() > 1.0:
		alvo = atan2(-vel.x, -vel.z)
	_rumo = lerp_angle(_rumo, alvo, 1.0 - exp(-dt * 5.0))
	rotation = Vector3(0, _rumo, 0)
	var loc := Basis(Vector3.UP, _rumo).inverse() * (vel * 0.030 + acel.limit_length(14.0) * 0.02)
	_modelo.rotation = _modelo.rotation.lerp(Vector3(clampf(loc.z, -0.5, 0.5), 0, clampf(-loc.x, -0.5, 0.5)), 1.0 - exp(-dt * 7.0))
	_giro += dt * 70.0
	for h in _helices:
		h.rotation.y = _giro * h.get_meta("sentido")


## Drone de outra pessoa (ou piloto virtual contado pelo dono da sala): fica onde a rede disse que está.
func mostra(e: Dictionary, dt: float, salta := false) -> void:
	salta = salta or position.distance_squared_to(e.p) > 400.0
	position = e.p
	vel = e.v
	_rumo = e.r
	rotation = Vector3(0, _rumo, 0)
	# mesma inclinação que o drone de quem pilota desenha
	_modelo.rotation = _modelo.rotation.lerp(Vector3(e.i.y, 0, -e.i.x), 1.0 - exp(-dt * 14.0))
	_giro += dt * 70.0
	for h in _helices:
		h.rotation.y = _giro * h.get_meta("sentido")
	if salta:
		reset_physics_interpolation()
