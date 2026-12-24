extends Node
## Custo de processador (sem desenhar): voa em linha reta por alguns lugares e mede cada parte. godot --headless --fixed-fps 60 res://testes/perfil.tscn
const VOOS := {"vila": [Vector3(0, 5, 40), Vector3(0, 0, -11)], "publico": [Vector3(0, 5, -250), Vector3(0, 0, -9)], "atras": [Vector3(-30, 9, -380), Vector3(8, 0, 5)], "neon": [Vector3(200, 5, -298), Vector3(12, 0, 0)], "cais": [Vector3(-40, 5, -100), Vector3(10, 0, -4)]}
func _ready() -> void:
	Config.d = Config.PADRAO.duplicate(true)
	var j: Node3D = (load("res://cenas/principal.tscn") as PackedScene).instantiate()
	add_child(j)
	while not j.pronto:
		await get_tree().process_frame
	for n in VOOS:
		j.comeca("livre")
		var p: Vector3 = VOOS[n][0]
		j.drone.coloca(p, 0.0)
		j.mundo.atualiza(p, 0.0, true)
		for i in 5: await get_tree().process_frame
		j.process_mode = Node.PROCESS_MODE_DISABLED
		var t := {}
		var pior := {}
		var mede := func(k: String, f: Callable) -> void:
			var a := Time.get_ticks_usec()
			f.call()
			var e := Time.get_ticks_usec() - a
			t[k] = t.get(k, 0) + e
			pior[k] = maxi(pior.get(k, 0), e)
		var q := 240
		for i in q:
			p += VOOS[n][1] / 60.0
			j.camera.global_position = p
			var fe: Festival = j.mundo.festival
			mede.call("clima", func(): j.clima.atualiza(p))
			mede.call("neon", func(): j.mundo.neon.atualiza(p, 0.0166))
			mede.call("mundo", func(): j.mundo.atualiza(p, 0.0166))
			mede.call("festival", func(): fe.atualiza(p, 0.0166, j.clima.noite))
			mede.call("  publico", func(): fe._publico._antes.origin.x += 2.0; fe._publico.atualiza(p))
			mede.call("  passeio", func(): fe._andantes.atualiza(p, 0.0166, 0.5))
			mede.call("  banda", func(): fe.banda.atualiza(p, fe.batida))
			mede.call("fisica neon", func(): j.mundo.neon.fisica(p, 0.0083))
			mede.call("travessias", func(): j.passagens.passo(p))
			mede.call("camera", func(): j.camera._process(0.0166))
			mede.call("hud", func(): j.hud._process(0.0166))
			mede.call("hud desenho", func(): j.hud.notification(CanvasItem.NOTIFICATION_DRAW) if false else null)
			if i % 40 == 0: await get_tree().process_frame
		j.process_mode = Node.PROCESS_MODE_ALWAYS
		print("== ", n)
		for k in t:
			if t[k] / q > 15 or pior[k] > 1000:
				print("  %-14s media %6.2f ms   pior %6.2f ms" % [k, t[k] / 1000.0 / q, pior[k] / 1000.0])
	get_tree().quit()
