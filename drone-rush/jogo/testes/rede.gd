extends Node
## Teste do jogar junto com duas cópias do jogo conversando de verdade pela rede local, sem tela e em tempo real:
##   PASTA=/tmp/x godot --headless --path jogo res://testes/rede.tscn -- dono
##   PASTA=/tmp/x godot --headless --path jogo res://testes/rede.tscn -- visita
## As duas combinam os passos por arquivos vazios em PASTA; tudo o que se confere veio pela rede.

var falhas := 0
var j: Node3D
var sou := ""
var pasta := OS.get_environment("PASTA")


func ok(c: bool, t: String) -> void:
	print(("OK     " if c else "FALHA  ") + sou + ": " + t)
	falhas += int(not c)


func seg(t: float) -> void:
	await get_tree().create_timer(t).timeout


func ate(f: Callable, lim := 12.0) -> bool:
	var t := 0.0
	while not f.call():
		await get_tree().physics_frame
		t += 1.0 / 120.0
		if t > lim:
			return false
	return true


## Os dois só seguem quando ambos chegam ao mesmo ponto.
func junta(n: String) -> void:
	FileAccess.open("%s/%s_%s" % [pasta, n, sou], FileAccess.WRITE).close()
	if not await ate(func(): return FileAccess.file_exists("%s/%s_dono" % [pasta, n]) and FileAccess.file_exists("%s/%s_visita" % [pasta, n]), 150.0):
		print("FALHA  %s: o outro não chegou em %s" % [sou, n])
		get_tree().quit(1)
		await seg(5.0)


func outro() -> Dictionary:
	return Rede.outros()[0] if not Rede.outros().is_empty() else {}


## Rede ruim de mentira: atraso de 20 a 70 ms que varia a cada pacote e um em cada vinte perdido.
func tremor() -> void:
	var a := Amostras.new()
	var onde := func(t: float) -> Vector3: return Vector3(cos(t * 1.6) * 10.0, sin(t) * 2.0, sin(t * 1.6) * 10.0)
	var t0 := Amostras.agora()
	var fila := []
	var prox := 0.0
	var antes := Vector3.INF
	var passo_max := 0.0
	var erro := 0.0
	var tq := 0.0
	while Amostras.agora() - t0 < 5.0:
		var t := Amostras.agora() - t0
		if t >= prox:
			prox += 1.0 / 30.0
			if randf() > 0.05:
				fila.append([t + randf_range(0.02, 0.07), t])
		for q in fila.duplicate():
			if q[0] <= t:
				fila.erase(q)
				a.poe(q[1], onde.call(q[1]), 0.0, (onde.call(q[1] + 0.005) - onde.call(q[1] - 0.005)) / 0.01)
		if t > 0.6 and a.tem():
			var p: Vector3 = a.pega().p
			if antes != Vector3.INF:
				passo_max = maxf(passo_max, p.distance_to(antes) / maxf(t - tq, 0.001))
			antes = p
			tq = t
			erro = maxf(erro, p.distance_to(onde.call(t - Amostras.ATRASO - 0.02)))
		await get_tree().process_frame
	ok(erro < 0.7 and passo_max < 30.0, "com a rede tremendo o drone do amigo anda liso (erro %.2f m, pico %.0f m/s num voo de 16)" % [erro, passo_max])


func _ready() -> void:
	sou = OS.get_cmdline_user_args()[0]
	Config.d = Config.PADRAO.duplicate(true)
	Config.d.nome = "Ana" if sou == "dono" else "Beto"
	Config.d.modelo = 1 if sou == "dono" else 3
	Config.d.cor = 1 if sou == "dono" else 4
	Config.d.velocidade = 1.5 if sou == "dono" else 0.8
	j = (load("res://cenas/principal.tscn") as PackedScene).instantiate()
	add_child(j)
	while not j.pronto:
		await get_tree().process_frame
	var d: Drone = j.drone
	var pa: Partida = j.partida
	if sou == "dono":
		await tremor()
	await junta("pronto")

	print("— sala")
	j.tela.abre("junto")
	if sou == "dono":
		j._pediu("criar_sala", false)
		ok(await ate(func(): return Rede.estado == "sala" and j.tela.atual == "sala"), "abre a sala %s em %s" % [Rede.codigo, Rede.enderecos()])
		await junta("aberta")
	else:
		await junta("aberta")
		ok(await ate(func(): return not Rede.salas.is_empty(), 6.0), "acha a sala sozinha na rede: %s" % [Rede.salas])
		if Rede.salas.is_empty():
			Rede.entra("127.0.0.1")
		else:
			j._pediu("codigo_sala", Rede.salas.values()[0].codigo)
	ok(await ate(func(): return Rede.jogadores.size() == 2 and Rede.estado == "sala"), "os dois na sala: %s" % [Rede.jogadores.values().map(func(x): return x.nome)])
	ok(j.tela.atual == "sala" and outro().get("nome") == ("Beto" if sou == "dono" else "Ana") and outro().modelo == (3 if sou == "dono" else 1), "vê o nome e o drone do outro")
	await junta("sala")

	print("— voo livre junto")
	if sou == "dono":
		Rede.escolhe("modo", 0)
		Rede.escolhe("lugar", 1)
		j._pediu("largar", null)
	ok(await ate(func(): return j.modo == "livre" and Rede.em_jogo), "os dois decolam")
	ok(absf(d.vmax - Drone.V_LIVRE * 1.5) < 0.01, "mesma velocidade para os dois: a do dono (%.1f m/s)" % d.vmax)
	ok(d.global_position.distance_to(j.LUGARES[1].p) < 2.0, "no lugar escolhido")
	Comandos.roteiro = {}
	await junta("voando")
	d.coloca(Vector3(20 if sou == "dono" else -20, 40, 60), 0.0 if sou == "dono" else 1.0)
	await seg(1.0)
	var o: Rival = outro().no
	ok(o.visible and o.position.distance_to(Vector3(-20 if sou == "dono" else 20, 40, 60)) < 0.6 and absf(angle_difference(o.rotation.y, 1.0 if sou == "dono" else 0.0)) < 0.1, "vê o outro onde ele está (%s)" % o.position)
	await junta("lado")
	# o visitante voa em linha reta e o dono mede se o movimento chega liso
	if sou == "visita":
		Comandos.roteiro = {frente = 1.0}
		await seg(3.0)
		Comandos.roteiro = {}
	else:
		await seg(1.4)
		var antes := o.position
		var menor := 1e9
		var maior := 0.0
		var tranco := 0.0
		var va := -1.0
		for i in 120:
			await get_tree().physics_frame
			var v := o.position.distance_to(antes) * 120.0
			antes = o.position
			if i > 0:
				if va >= 0.0:
					tranco = maxf(tranco, absf(v - va))
				va = v
				menor = minf(menor, v)
				maior = maxf(maior, v)
		print("       velocidade vista: de %.1f a %.1f m/s (acelerando até 24), maior variação entre dois passos %.1f" % [menor, maior, tranco])
		ok(tranco < 3.0 and maior < 27.0, "sem trancos")
		ok(o.vel.length() > 18.0, "vê o outro voando (%.1f m/s)" % o.vel.length())
	await seg(1.2)
	await junta("liso")
	# menu aberto não para o jogo do outro
	if sou == "dono":
		j.pausa()
		ok(not get_tree().paused and j.tela.atual == "pausa" and not Comandos.ativo, "abrir o menu não para o jogo")
		await seg(0.5)
		j._pediu("ate_amigo", null)
		await seg(0.3)
		ok(d.global_position.distance_to(o.position) < 3.0, "ir até o amigo (%.1f m)" % d.global_position.distance_to(o.position))
		j._pediu("voltar_sala", null)
	ok(await ate(func(): return j.modo == "" and j.tela.atual == "sala" and not Rede.em_jogo), "todos de volta à sala")
	await junta("volta1")

	print("— moedas")
	if sou == "dono":
		Rede.escolhe("modo", 2)
		Rede.escolhe("lugar", 1)
		j._pediu("largar", null)
	ok(await ate(func(): return pa.correndo and pa.tipo == "moedas", 15.0), "a disputa começa")
	ok(pa.pilotos.size() == 8 and pa.pilotos.filter(func(q): return q.bot).size() == 6, "duas pessoas e seis pilotos virtuais")
	await seg(4.0)
	ok(pa.pilotos[0].nome == "Você" and pa.pilotos.any(func(q): return q.longe and q.nome == outro().nome), "cada um é o primeiro da própria lista")
	await junta("moedas")
	# posições dos pilotos virtuais: iguais nos dois aparelhos, a menos do atraso
	var fs := FileAccess.open("%s/onde_%s" % [pasta, sou], FileAccess.WRITE)
	for q in pa.pilotos:
		if q.bot:
			fs.store_line("%d %f %f %f" % [q.vaga, q.p.x, q.p.y, q.p.z])
	fs.close()
	await junta("bots")
	if sou == "visita":
		var dele := {}
		for l in FileAccess.get_file_as_string(pasta + "/onde_dono").split("\n", false):
			var x := l.split_floats(" ")
			dele[int(x[0])] = Vector3(x[1], x[2], x[3])
		var longe := 0.0
		for l in FileAccess.get_file_as_string(pasta + "/onde_visita").split("\n", false):
			var x := l.split_floats(" ")
			longe = maxf(longe, Vector3(x[1], x[2], x[3]).distance_to(dele[int(x[0])]))
		ok(longe < 3.5, "os pilotos virtuais aparecem no mesmo lugar nos dois (diferença de até %.1f m, voando)" % longe)
	# cada um pega duas moedas
	var brilhos := [0]
	pa.pegou.connect(func(k): brilhos[0] += int(k == 0))
	for n in 2:
		for i in (range(pa.itens.size()) if sou == "dono" else range(pa.itens.size() - 1, -1, -1)):
			if pa.itens[i].falta <= 0.0:
				var antes: int = pa.pilotos[0].pontos
				d.coloca(pa.itens[i].p, 0.0)
				await ate(func(): return pa.pilotos[0].pontos > antes, 2.0)
				break
	d.coloca(Vector3(pa.arena.centro[0], pa.arena.centro[1] + 40.0, pa.arena.centro[2]), 0.0)
	await junta("pegou")
	await seg(0.5)
	var dele2: Dictionary = pa.pilotos.filter(func(q): return q.longe)[0]
	ok(pa.pilotos[0].pontos >= 2 and brilhos[0] == pa.pilotos[0].pontos, "pega moedas, com brilho em cada uma (%d)" % pa.pilotos[0].pontos)
	ok(dele2.pontos >= 2, "vê as moedas do outro (%d)" % dele2.pontos)
	await junta("contou")
	var res := [{}]
	pa.terminou.connect(func(r): res[0] = r)
	if sou == "dono":
		pa.tempo = Partida.TEMPO_MOEDAS - 0.5
	ok(await ate(func(): return not res[0].is_empty(), 6.0), "a disputa acaba nos dois")
	var tab: Array = res[0].tabela.map(func(x): return "%s:%d" % [x.nome if not x.eu else Config.d.nome, x.pontos])
	FileAccess.open("%s/tab_%s" % [pasta, sou], FileAccess.WRITE).store_string(", ".join(tab))
	await junta("tabela")
	ok(FileAccess.get_file_as_string(pasta + "/tab_dono") == FileAccess.get_file_as_string(pasta + "/tab_visita"), "mesmo resultado nos dois: %s" % ", ".join(tab))
	ok(await ate(func(): return j.tela.atual == "fim", 5.0), "mostra o resultado")
	ok(Config.d.partidas.is_empty(), "os recordes de quem joga sozinho não mudam")
	await junta("fim_moedas")

	print("— batalha só entre os dois")
	if sou == "dono":
		j._pediu("voltar_sala", null)
		await seg(0.4)
		Rede.escolhe("modo", 1)
		Rede.escolhe("lugar", 0)
		Rede.escolhe("bots", false)
		j._pediu("largar", null)
	res[0] = {}
	ok(await ate(func(): return pa.correndo and pa.tipo == "batalha", 15.0), "a batalha começa")
	ok(pa.pilotos.size() == 2 and Partida.em_batalha, "só as duas pessoas")
	var c := Mundo.v3(pa.arena.centro) + Vector3(0, 38, 0)
	d.coloca(c + Vector3(0, 0, 8 if sou == "dono" else -8), 0.0 if sou == "dono" else PI)
	await junta("frente")
	var feriu := [0]
	pa.ferido.connect(func(_a, _b): feriu[0] += 1)
	if sou == "visita":
		Comandos.ativo = true
		Comandos.roteiro = {atira = true}
		ok(await ate(func(): return pa.pilotos[1].energia < 90.0, 8.0), "acerta o outro (energia dele %.0f)" % pa.pilotos[1].energia)
	else:
		ok(await ate(func(): return feriu[0] > 0, 8.0), "sente o tiro do outro (energia %.0f)" % pa.pilotos[0].energia)
	ok(await ate(func(): return not res[0].is_empty(), 25.0), "a batalha acaba")
	if sou == "visita":
		ok(res[0].venceu and res[0].abates == 1, "quem derrubou vence")
	else:
		ok(res[0].pos == 2 and not res[0].vivo, "quem caiu fica em segundo")
	Comandos.roteiro = {}
	await ate(func(): return j.tela.atual == "fim", 5.0)
	await junta("fim_duelo")

	print("— batalha com pilotos virtuais: quem cai assiste")
	if sou == "dono":
		Rede.escolhe("bots", true)
		j._pediu("recomecar", null)
	res[0] = {}
	await seg(0.5)
	ok(await ate(func(): return pa.correndo and pa.tipo == "batalha", 15.0), "recomeça da tela de resultado")
	await junta("oito")
	if sou == "dono":
		pa._fere(pa._quem(outro().vaga), 200.0, pa._quem(Partida.MAX_TIROS)) # -1: ninguém
		await seg(1.0)
		ok(pa.correndo and res[0].is_empty(), "o dono segue jogando depois que o outro cai")
		ok(not outro().no.visible, "o drone caído some")
		await junta("plateia")
		pa._fere(0, 200.0, -1)
	else:
		ok(await ate(func(): return j.hud.assiste, 5.0), "quem cai vira plateia")
		await seg(0.5)
		ok(j.camera.segue != null and j.camera.global_position.distance_to(j.camera.segue.position) < 9.0, "a câmera acompanha %s" % j.hud.assistido)
		await junta("plateia")
	ok(await ate(func(): return not res[0].is_empty(), 8.0), "sem ninguém de pé, a batalha acaba")
	ok(await ate(func(): return j.tela.atual == "fim", 5.0) and d.ativo and not j.hud.assiste, "mostra o resultado e devolve o drone")
	await junta("fim_oito")

	print("— corrida")
	if sou == "dono":
		j._pediu("voltar_sala", null)
		await seg(0.4)
		Rede.escolhe("modo", 3)
		Rede.escolhe("lugar", 1)
		j._pediu("largar", null)
	await seg(0.8)
	ok(await ate(func(): return j.corrida.correndo, 15.0) and j.corrida.pista == "distrito_neon", "largam na mesma pista")
	for i in (14 if sou == "dono" else 5):
		var a: Dictionary = j.corrida.arcos[i]
		d.coloca(a.p - a.n * 0.8, 0.0)
		await get_tree().physics_frame
		await get_tree().physics_frame
		d.coloca(a.p + a.n * 0.8, 0.0)
		await get_tree().physics_frame
		await get_tree().physics_frame
	await seg(0.6)
	var oc := Rede.ordem_corrida()
	ok(oc[0].nome == "Ana" and oc[0].fim and oc[1].nome == "Beto" and oc[1].arcos == 5, "a lista mostra quem está na frente: %s" % [oc.map(func(x): return "%s %d" % [x.nome, x.arcos])])
	if sou == "dono":
		ok(j.tela.atual == "fim", "quem termina vê o resultado enquanto o outro voa")
	await junta("corrida")

	print("— saída no meio da batalha")
	if sou == "dono":
		j._pediu("voltar_sala", null)
		await seg(0.4)
		Rede.escolhe("modo", 1)
		Rede.escolhe("bots", false)
		j._pediu("largar", null)
	res[0] = {}
	await seg(0.8)
	ok(await ate(func(): return pa.correndo and pa.tipo == "batalha", 15.0), "a batalha começa")
	await junta("fuga")
	if sou == "visita":
		j._pediu("sair_sala", null)
		ok(Rede.estado == "" and j.tela.atual == "junto", "sai da sala")
		await junta("saiu")
		ok(await ate(func(): return not Rede.salas.is_empty(), 6.0), "acha a sala de novo")
		Rede.entra("127.0.0.1")
		ok(await ate(func(): return Rede.estado == "sala" and j.modo == "livre"), "volta pelo endereço e cai direto no voo livre que já estava no ar")
		ok(await ate(func(): return not Rede.outros().is_empty() and outro().no.visible), "e vê o outro")
		await junta("voltou")
		ok(await ate(func(): return Rede.estado == "" and j.tela.atual == "junto" and Rede.recado != "", 15.0), "avisa quando a sala fecha: %s" % Rede.recado)
		Rede.entra_codigo("1234")
		ok(Rede.recado != "", "código que não existe: %s" % Rede.recado)
	else:
		ok(await ate(func(): return Rede.jogadores.size() == 1, 8.0), "percebe que o outro saiu")
		ok(await ate(func(): return not res[0].is_empty(), 5.0) and res[0].venceu, "sozinho na batalha, vence")
		await ate(func(): return j.tela.atual == "fim", 5.0)
		j._pediu("voltar_sala", null)
		Rede.escolhe("modo", 0)
		j._pediu("largar", null)
		await junta("saiu")
		await junta("voltou")
		j._pediu("sair_sala", null)
	await seg(1.0)
	Comandos.roteiro = null
	print("FALHAS: %d" % falhas)
	get_tree().quit(mini(falhas, 100))
