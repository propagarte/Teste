class_name Passagens
extends RefCounted
## Conta travessias completas: entrar por uma abertura e sair por outra. Cada construção vale uma vez por voo.

signal completou(tipo: String, total: int)

var vaos: Array[Dictionary]
var feitas := {}
var _entrada := {}
var _antes := Vector3.INF


func _init(lista: Array[Dictionary]) -> void:
	vaos = lista
	for v in vaos:
		v.d = (v.n as Vector3).cross(Vector3.UP).normalized()


func zera(p: Vector3) -> void:
	feitas.clear()
	_entrada.clear()
	_antes = p


## Um salto de posição (reposicionar) não pode contar como travessia.
func salta(p: Vector3) -> void:
	_entrada.clear()
	_antes = p


func passo(p: Vector3) -> void:
	if _antes == Vector3.INF or _antes.distance_squared_to(p) > 9.0:
		salta(p)
		return
	for i in vaos.size():
		var v := vaos[i]
		var c: Vector3 = v.c
		var alc := maxf(9.0, v.w * 0.5 + 3.0)
		if absf(p.x - c.x) > alc or absf(p.z - c.z) > alc:
			continue
		var n: Vector3 = v.n
		var a := (_antes - c).dot(n)
		var b := (p - c).dot(n)
		if (a > 0.0) == (b > 0.0) or is_equal_approx(a, b):
			continue
		var q := _antes.lerp(p, a / (a - b)) - c
		if absf(q.dot(v.d)) > v.w * 0.5 or absf(q.y) > v.h * 0.5:
			continue
		if v.direto:
			_conta(v)
		elif a > 0.0:
			if not _entrada.has(v.id):
				_entrada[v.id] = i
		else:
			if _entrada.has(v.id) and _entrada[v.id] != i:
				_conta(v)
			_entrada.erase(v.id)
	_antes = p


func _conta(v: Dictionary) -> void:
	if feitas.has(v.id):
		return
	feitas[v.id] = true
	completou.emit(v.tipo, feitas.size())
