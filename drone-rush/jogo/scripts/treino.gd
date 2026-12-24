class_name Treino
extends RefCounted
## Seis lições: subir, pairar, descer, deslizar, girar e cruzar três arcos.

signal avancou(etapa: int)
signal concluiu

var etapa := -1
var _t := 0.0
var _p0 := Vector3.ZERO
var _r0 := 0.0
var arcos_feitos := 0


func comeca(p: Vector3, r: float) -> void:
	etapa = 0
	_t = 0.0
	_p0 = p
	_r0 = r
	arcos_feitos = 0


func texto() -> String:
	var pers: bool = Config.d.esquema == 0
	var e := "analógico esquerdo"
	var r := "analógico direito"
	match etapa:
		0: return "Suba até 8 m: %s para cima" % e
		1: return "Solte tudo e paire por 1 segundo"
		2: return "Desça até 5 m: %s para baixo" % e
		3: return "Deslize 3 m para um lado: %s na horizontal" % (e if pers else r)
		4: return "Gire 30°: %s na horizontal" % (r if pers else e)
		5: return "Cruze os três arcos (%d de 3): %s para a frente" % [arcos_feitos, r]
	return ""


func passo(d: Drone, dt: float) -> void:
	if etapa < 0 or etapa > 5:
		return
	var p := d.global_position
	var ok := false
	match etapa:
		0: ok = p.y >= 8.0
		1:
			_t = _t + dt if d.vel.length() < 0.35 else 0.0
			ok = _t >= 1.0
		2: ok = p.y <= 5.1
		3: ok = absf((p - _p0).dot(Basis(Vector3.UP, _r0).x)) >= 3.0
		4: ok = absf(angle_difference(_r0, d.rumo)) >= deg_to_rad(30.0)
		5: ok = arcos_feitos >= 3
	if ok:
		etapa += 1
		_t = 0.0
		_p0 = p
		_r0 = d.rumo
		if etapa > 5:
			concluiu.emit()
		else:
			avancou.emit(etapa)
