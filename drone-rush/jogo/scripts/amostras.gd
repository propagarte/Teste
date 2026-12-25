class_name Amostras
## Guarda as últimas posições recebidas de um drone distante e devolve onde ele está agora, um pouco atrasado, para o movimento sair liso mesmo com a rede tremendo.

const ATRASO := 0.11
const PREVE := 0.22      ## sem notícias, segue em frente no máximo por este tempo

var _l: Array[Dictionary] = []
var _desvio := INF       ## menor diferença vista entre o relógio daqui e o de lá
var ultima := -1.0       ## quando chegou a última notícia (relógio daqui)


static var _rel := -1.0


## Relógio que anda junto com os passos da física. O do aparelho não serve direto: a 60 quadros, dois passos caem no mesmo instante e o drone do outro sairia aos trancos.
static func agora() -> float:
	return _rel if _rel >= 0.0 else Time.get_ticks_usec() * 1e-6


static func anda(dt: float) -> void:
	var real := Time.get_ticks_usec() * 1e-6
	_rel += dt
	_rel = real if absf(real - _rel) > 0.25 else _rel + (real - _rel) * 0.02


func poe(t: float, p: Vector3, rumo: float, vel: Vector3, inc := Vector2.ZERO) -> void:
	var a := agora()
	ultima = a
	if not _l.is_empty() and t <= _l[-1].t:
		if t > _l[-1].t - 5.0:
			return
		_l.clear() # o relógio de lá recomeçou
		_desvio = INF
	_desvio = minf(_desvio + 0.0004, a - t)
	_l.append({t = t, p = p, r = rumo, v = vel, i = inc})
	if _l.size() > 24:
		_l.pop_front()


func limpa() -> void:
	_l.clear()
	_desvio = INF


func tem() -> bool:
	return not _l.is_empty()


func pega() -> Dictionary:
	var t := agora() - _desvio - ATRASO
	var n := _l.size()
	if t >= _l[n - 1].t:
		var u: Dictionary = _l[n - 1]
		var d := minf(t - u.t, PREVE)
		return {p = u.p + u.v * d, r = u.r, v = u.v if t - u.t < PREVE else Vector3.ZERO, i = u.i}
	for k in range(n - 2, -1, -1):
		var a: Dictionary = _l[k]
		if t >= a.t:
			var b: Dictionary = _l[k + 1]
			var h: float = b.t - a.t
			var x: float = (t - a.t) / h
			if a.p.distance_squared_to(b.p) > 400.0: # mudou de lugar de uma vez: não atravessa o mapa voando
				return {p = b.p, r = b.r, v = b.v, i = b.i}
			# curva que respeita a velocidade nas duas pontas
			var x2 := x * x
			var x3 := x2 * x
			var p: Vector3 = a.p * (2.0 * x3 - 3.0 * x2 + 1.0) + a.v * h * (x3 - 2.0 * x2 + x) + b.p * (3.0 * x2 - 2.0 * x3) + b.v * h * (x3 - x2)
			return {p = p, r = lerp_angle(a.r, b.r, x), v = a.v.lerp(b.v, x), i = a.i.lerp(b.i, x)}
	return {p = _l[0].p, r = _l[0].r, v = Vector3.ZERO, i = _l[0].i}
