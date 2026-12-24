extends Node
## Varre o traçado da corrida com uma esfera e diz o que está no caminho.
func _ready() -> void:
	var j: Node3D = (load("res://cenas/principal.tscn") as PackedScene).instantiate()
	add_child(j)
	while not j.pronto:
		await get_tree().process_frame
	await get_tree().physics_frame
	var e: PhysicsDirectSpaceState3D = j.get_world_3d().direct_space_state
	var ns := j.mundo._estatico.get_children() as Array
	var esf := SphereShape3D.new()
	esf.radius = 0.75
	var rota: Array = [Vector3(0, 5, 23)]
	for a in j.corrida.arcos:
		rota.append(a.p - a.n * 2.5)
		rota.append(a.p + a.n * 1.5)
	for i in rota.size() - 1:
		var visto := {}
		for k in 40:
			var p: Vector3 = rota[i].lerp(rota[i + 1], k / 40.0)
			var q := PhysicsShapeQueryParameters3D.new()
			q.shape = esf
			q.transform.origin = p
			q.exclude = [j.drone.get_rid()]
			for r in e.intersect_shape(q, 4):
				if not visto.has(r.shape):
					visto[r.shape] = true
					var c: CollisionShape3D = ns[r.shape]
					print("arco %d%s em %s: %s em %s" % [i / 2, " (chegando)" if i % 2 == 0 else "", p.snapped(Vector3.ONE * 0.1), c.shape.resource_path if c.shape.resource_path != "" else c.shape.get_class(), c.position])
	get_tree().quit()
