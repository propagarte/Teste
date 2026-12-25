extends Node
## Jogar junto: acha salas na mesma rede Wi-Fi, liga celulares direto um no outro e mantém todos a par do que acontece.
## Quem cria a sala é o dono e apita a partida; as visitas mandam a própria posição, os próprios tiros e mostram o que o dono conta.
## Nada sai para a internet: a conversa fica entre os aparelhos da sala.

signal mudou                          ## salas achadas, jogadores, escolha ou recado
signal comecou(d: Dictionary)         ## o dono deu a largada (ou voltou para a sala: d vazio)
signal acabou(motivo: String)         ## a sala fechou ou a ligação caiu
signal entrou(nome: String)
signal saiu(nome: String)
signal evento(nome: String, a: Array)               ## do dono para as visitas
signal pedido(vaga: int, nome: String, a: Array)    ## de uma visita para o dono
signal largou_vaga(vaga: int)         ## alguém saiu no meio da partida

const PORTA := 47812
const PORTA_AVISO := 47810
const PORTA_PERGUNTA := 47811
const MAXIMO := 8
const RITMO := 1.0 / 30.0
const MODOS := ["livre", "batalha", "moedas", "corrida"]
const NOMES_MODO := ["Voo livre", "Battle Royale", "Moedas", "Corrida"]

var estado := ""            ## "", "abrindo", "ligando" ou "sala"
var recado := ""            ## o que mostrar na tela de salas
var dono := false
var direta := false         ## sala por Wi-Fi Direct
var codigo := ""
var em_jogo := false
var velocidade := 1.2       ## a mesma para todos: a do dono
var salas := {}             ## endereço -> {nome, codigo, n, porta, modo, visto}
var jogadores := {}         ## id -> {nome, modelo, cor, vaga, no, am, bruto, mostra}
var escolha := {modo = 0, lugar = 0, bots = true}
var progresso := {}         ## corrida: vaga -> [arcos, tempo, acabou]
var bots := {}              ## no dono: vaga -> nó; na visita: vaga -> Amostras
var palco: Node3D           ## onde os drones dos outros são desenhados
var meu: Drone
var _ouve: PacketPeerUDP    ## recebe os avisos das salas e pergunta quem está aí
var _balcao: PacketPeerUDP  ## no dono: responde às perguntas
var _t_aviso := 0.0
var _t_envio := 0.0
var _t0 := 0.0
var _wifi := WifiDireto.new()
var _tenta := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	multiplayer.peer_disconnected.connect(_foi)
	multiplayer.connected_to_server.connect(func(): _apresenta.rpc_id(1, _cartao()))
	multiplayer.connection_failed.connect(func(): _fecha("Não consegui entrar nessa sala. Ela ainda está aberta?"))
	multiplayer.server_disconnected.connect(func(): _fecha("A sala foi fechada ou a ligação caiu."))
	get_tree().on_request_permissions_result.connect(func(p: String, deu: bool):
		if not deu and p in [WifiDireto.PERTO, WifiDireto.LOCAL]:
			_negou = true)


static func limpa_nome(n: String) -> String:
	var r := ""
	for c in n.strip_edges():
		if c.unicode_at(0) >= 32:
			r += c
	return r.left(14).strip_edges()


func meu_nome() -> String:
	if Config.d.nome == "":
		Config.d.nome = "Piloto %d" % randi_range(10, 99)
		Config.salva()
	return Config.d.nome


func versao() -> String:
	return ProjectSettings.get_setting("application/config/version")


func _cartao() -> Dictionary:
	return {versao = versao(), nome = meu_nome(), modelo = Config.d.modelo, cor = Config.d.cor}


func meu_id() -> int:
	return multiplayer.get_unique_id() if estado == "sala" else 0


func minha_vaga() -> int:
	return jogadores[meu_id()].vaga if jogadores.has(meu_id()) else 0


func outros() -> Array:
	return jogadores.values().filter(func(j): return j.no != null)


func nome_dono() -> String:
	return jogadores[1].nome if jogadores.has(1) else ""


func _diz(t: String) -> void:
	recado = t
	mudou.emit()


# ------------------------------------------------------------------ endereços

## Endereços IPv4 deste aparelho nas redes locais (Wi-Fi, ponto de acesso, Wi-Fi Direct), sem os da operadora.
static func enderecos() -> PackedStringArray:
	var r := PackedStringArray()
	for i in IP.get_local_interfaces():
		var n: String = i.name
		if n.begins_with("lo") or n.begins_with("rmnet") or n.begins_with("ccmni") or n.begins_with("dummy") or n.begins_with("tun"):
			continue
		for e: String in i.addresses:
			if e.count(".") == 3 and not e.begins_with("127.") and not e.begins_with("169.254."):
				r.append(e)
	return r


func _espalha(s: PacketPeerUDP, porta: int, d: Dictionary) -> void:
	var b := JSON.stringify(d).to_utf8_buffer()
	var alvos := {"255.255.255.255": true}
	for e in enderecos():
		alvos[e.get_slice(".", 0) + "." + e.get_slice(".", 1) + "." + e.get_slice(".", 2) + ".255"] = true
	for a in alvos:
		if s.set_dest_address(a, porta) == OK:
			s.put_packet(b)


static func _le(b: PackedByteArray) -> Dictionary:
	if b.size() > 600:
		return {}
	var d = JSON.parse_string(b.get_string_from_utf8())
	return d if typeof(d) == TYPE_DICTIONARY and int(d.get("drone_rush", 0)) == 1 else {}


# ------------------------------------------------------------------ procurar salas

func procura(liga: bool) -> void:
	if not liga:
		if _ouve:
			_ouve.close()
			_ouve = null
		return
	if _ouve:
		return
	salas.clear()
	recado = ""
	_ouve = PacketPeerUDP.new()
	_ouve.set_broadcast_enabled(true)
	if _ouve.bind(PORTA_AVISO, "0.0.0.0") != OK: # outra cópia já usa a porta: fica só com as respostas às perguntas
		_ouve.bind(0, "0.0.0.0")
	_t_aviso = 0.0
	mudou.emit()


func _process(dt: float) -> void:
	_t_aviso -= dt
	if _ouve:
		if _t_aviso <= 0.0:
			_t_aviso = 1.0
			_espalha(_ouve, PORTA_PERGUNTA, {drone_rush = 1, q = "quem"})
			for e in salas.keys():
				if Time.get_ticks_msec() - salas[e].visto > 4500:
					salas.erase(e)
					mudou.emit()
		while _ouve and _ouve.get_available_packet_count() > 0:
			var d := _le(_ouve.get_packet())
			var e := _ouve.get_packet_ip()
			if d.get("q") == "sala" and e != "":
				var s := {nome = limpa_nome(str(d.get("nome", ""))), codigo = str(d.get("codigo", "")).left(4), n = clampi(int(d.get("n", 1)), 1, MAXIMO), porta = clampi(int(d.get("porta", PORTA)), 1024, 65535),
					modo = clampi(int(d.get("modo", 0)), 0, 3), versao = str(d.get("versao", "")).left(12), visto = Time.get_ticks_msec()}
				# a mesma sala pode responder por dois caminhos: fica um só
				var igual := false
				for x in salas:
					if x != e and salas[x].codigo == s.codigo and salas[x].nome == s.nome and Time.get_ticks_msec() - salas[x].visto < 4500:
						igual = true
				if igual:
					continue
				var novo: bool = not salas.has(e) or salas[e].n != s.n or salas[e].modo != s.modo
				salas[e] = s
				if novo:
					mudou.emit()
	elif _balcao and estado == "sala":
		if _t_aviso <= 0.0:
			_t_aviso = 1.0
			_espalha(_balcao, PORTA_AVISO, _anuncio())
		while _balcao.get_available_packet_count() > 0:
			var d := _le(_balcao.get_packet())
			if d.get("q") == "quem" and _balcao.get_packet_ip() != "":
				_balcao.set_dest_address(_balcao.get_packet_ip(), _balcao.get_packet_port())
				_balcao.put_packet(JSON.stringify(_anuncio()).to_utf8_buffer())


func _anuncio() -> Dictionary:
	return {drone_rush = 1, q = "sala", nome = meu_nome(), codigo = codigo, n = jogadores.size(), porta = PORTA, modo = escolha.modo, versao = versao()}


# ------------------------------------------------------------------ abrir, entrar e sair

func cria(por_direto := false) -> void:
	sai()
	procura(false)
	estado = "abrindo"
	direta = por_direto
	codigo = "%04d" % randi_range(1000, 9999)
	_tenta += 1
	var vez := _tenta
	if direta:
		_diz("Preparando a ligação direta…")
		if not await _permite() or vez != _tenta:
			if vez == _tenta:
				_fecha(recado)
			return
		await _wifi.cria(codigo)
		if vez != _tenta:
			return
		if _wifi.estado != "aberto":
			_fecha(_wifi.motivo)
			return
	var p := ENetMultiplayerPeer.new()
	p.set_bind_ip("0.0.0.0")
	if p.create_server(PORTA, MAXIMO - 1) != OK:
		_fecha("Não consegui abrir a sala. Feche outra cópia do jogo e tente de novo.")
		return
	multiplayer.multiplayer_peer = p
	dono = true
	estado = "sala"
	_t0 = Amostras.agora()
	jogadores = {1: _cadeira(_cartao(), 0)}
	_balcao = PacketPeerUDP.new()
	_balcao.set_broadcast_enabled(true)
	_balcao.bind(PORTA_PERGUNTA, "0.0.0.0")
	_t_aviso = 0.0
	recado = ""
	mudou.emit()


func entra(endereco: String, porta := PORTA) -> void:
	sai()
	procura(false)
	estado = "ligando"
	_tenta += 1
	_diz("Entrando na sala…")
	_liga(endereco, porta)


func _liga(endereco: String, porta: int) -> void:
	var p := ENetMultiplayerPeer.new()
	if p.create_client(endereco, porta) != OK:
		_fecha("Esse endereço não funcionou.")
		return
	multiplayer.multiplayer_peer = p
	var vez := _tenta
	await get_tree().create_timer(9.0).timeout
	if vez == _tenta and estado == "ligando":
		_fecha("A sala não respondeu. Os dois celulares precisam estar na mesma rede.")


## Aceita o código de quatro números ou o endereço completo (192.168.0.10).
func entra_codigo(t: String) -> void:
	t = t.strip_edges().replace(",", ".").replace(" ", "")
	if t.is_valid_ip_address() and t.count(".") == 3:
		entra(t)
		return
	if t.length() != 4 or not t.is_valid_int():
		_diz("O código da sala tem quatro números.")
		return
	for e in salas:
		if salas[e].codigo == t:
			entra(e, salas[e].porta)
			return
	if not WifiDireto.existe():
		_diz("Não achei a sala %s nesta rede." % t)
		return
	sai()
	procura(false)
	estado = "ligando"
	direta = true
	codigo = t
	_tenta += 1
	var vez := _tenta
	_diz("Procurando a sala %s…" % t)
	if not await _permite() or vez != _tenta:
		if vez == _tenta:
			_fecha(recado)
		return
	await _wifi.entra(t)
	if vez != _tenta:
		return
	if _wifi.estado != "aberto":
		_fecha(_wifi.motivo)
		return
	_diz("Ligando os dois celulares…")
	for i in 50:
		await get_tree().create_timer(0.5).timeout
		if vez != _tenta:
			return
		var e := _wifi.endereco_dono()
		if e != "":
			await get_tree().create_timer(0.6).timeout
			if vez == _tenta:
				_liga(e, PORTA)
			return
	_fecha("Não encontrei a sala %s. Confira o código e deixe os celulares perto um do outro." % t)


func _permite() -> bool:
	var p := WifiDireto.permissao()
	if p == "":
		return true
	_negou = false
	if p == WifiDireto.LOCAL:
		OS.request_permissions() # no Android 12 a localização exata só pode ser pedida junto com a aproximada
	else:
		OS.request_permission(p)
	var t := 0.0
	while t < 60.0:
		await get_tree().create_timer(0.3).timeout
		t += 0.3
		if WifiDireto.permissao() == "":
			return true
		if _negou:
			break
	recado = "A ligação direta precisa da permissão de %s. Ela fica em Configurações, Aplicativos, Drone Rush, Permissões." % ("aparelhos por perto" if p == WifiDireto.PERTO else "localização")
	return false


var _negou := false

func sai() -> void:
	_tenta += 1
	var tinha := estado != ""
	estado = ""
	dono = false
	em_jogo = false
	codigo = ""
	for j in jogadores.values():
		if j.no:
			j.no.queue_free()
	jogadores.clear()
	bots.clear()
	progresso.clear()
	if _balcao:
		_balcao.close()
		_balcao = null
	if tinha and multiplayer.multiplayer_peer:
		multiplayer.multiplayer_peer.close()
		multiplayer.multiplayer_peer = null
	if direta:
		_wifi.fecha()
	direta = false
	if tinha:
		mudou.emit()


func _fecha(motivo: String) -> void:
	var jogava := em_jogo or estado == "sala"
	sai()
	recado = motivo
	if jogava:
		acabou.emit(motivo)
	else:
		procura(true)
		recado = motivo
	mudou.emit()


# ------------------------------------------------------------------ sala

func _cadeira(c: Dictionary, vaga: int) -> Dictionary:
	return {nome = limpa_nome(str(c.get("nome", ""))), modelo = clampi(int(c.get("modelo", 0)), 0, Config.MODELOS.size() - 1), cor = clampi(int(c.get("cor", 0)), 0, Config.CORES_DRONE.size() - 1),
		vaga = vaga, no = null, am = Amostras.new(), bruto = PackedFloat32Array(), mostra = true}


@rpc("any_peer", "call_remote", "reliable")
func _apresenta(c: Dictionary) -> void:
	if not dono:
		return
	var id := multiplayer.get_remote_sender_id()
	if jogadores.has(id):
		return
	if str(c.get("versao", "")) != versao():
		_recusa.rpc_id(id, "As versões do jogo são diferentes. Instale a mesma nos dois celulares.")
		return
	var usadas := jogadores.values().map(func(j): return j.vaga)
	var vaga := 1
	while vaga in usadas:
		vaga += 1
	if vaga >= MAXIMO:
		_recusa.rpc_id(id, "A sala está cheia.")
		return
	jogadores[id] = _cadeira(c, vaga)
	if jogadores[id].nome == "":
		jogadores[id].nome = "Piloto %d" % (vaga + 1)
	_monta_no(id)
	_conta_sala()
	entrou.emit(jogadores[id].nome)
	if em_jogo and MODOS[escolha.modo] == "livre": # no voo livre dá para entrar a qualquer hora
		_comeca.rpc_id(id, _largada())


@rpc("authority", "call_remote", "reliable")
func _recusa(motivo: String) -> void:
	_fecha(motivo)


func _conta_sala() -> void:
	var l := {}
	for id in jogadores:
		var j: Dictionary = jogadores[id]
		l[id] = {nome = j.nome, modelo = j.modelo, cor = j.cor, vaga = j.vaga}
	_sala.rpc(codigo, escolha, l, em_jogo)
	mudou.emit()


@rpc("authority", "call_remote", "reliable")
func _sala(cod: String, e: Dictionary, l: Dictionary, jogando: bool) -> void:
	var antes := jogadores.keys()
	if estado != "sala":
		estado = "sala"
		recado = ""
		_t0 = Amostras.agora()
		antes = l.keys() # quem já estava não é novidade
	codigo = cod
	escolha = {modo = clampi(int(e.get("modo", 0)), 0, 3), lugar = maxi(0, int(e.get("lugar", 0))), bots = bool(e.get("bots", true))}
	for id in jogadores.keys():
		if not l.has(id):
			_tira(id)
	for id in l:
		if not jogadores.has(id):
			jogadores[id] = _cadeira(l[id], int(l[id].vaga))
			_monta_no(id)
			if not id in antes:
				entrou.emit(jogadores[id].nome)
	if em_jogo and not jogando:
		em_jogo = false
		comecou.emit({})
	mudou.emit()


func _monta_no(id: int) -> void:
	if id == multiplayer.get_unique_id() or not palco:
		return
	var j: Dictionary = jogadores[id]
	var r := Rival.new()
	r.monta(j.modelo, Config.CORES_DRONE[j.cor])
	r.visible = false
	palco.add_child(r)
	j.no = r


func _tira(id: int) -> void:
	if not jogadores.has(id):
		return
	var j: Dictionary = jogadores[id]
	jogadores.erase(id)
	progresso.erase(j.vaga)
	if em_jogo:
		largou_vaga.emit(j.vaga)
	if j.no:
		j.no.queue_free()
	saiu.emit(j.nome)


func _foi(id: int) -> void:
	if dono and jogadores.has(id):
		_tira(id)
		_conta_sala()


func escolhe(chave: String, valor) -> void:
	if dono and escolha[chave] != valor:
		escolha[chave] = valor
		if chave == "modo":
			escolha.lugar = 0
		_conta_sala()


# ------------------------------------------------------------------ largada

## Só o dono chama. `plano` é o sorteio da partida (largadas, itens e fim do anel), igual para todos.
func larga(plano := {}) -> void:
	if not dono or estado != "sala":
		return
	em_jogo = true
	velocidade = Config.d.velocidade
	_plano = plano
	_vagas = _distribui()
	_conta_sala()
	_comeca.rpc(_largada())


var _plano := {}
var _vagas: Array = []

func _largada() -> Dictionary:
	return {modo = MODOS[escolha.modo], lugar = escolha.lugar, velocidade = velocidade, plano = _plano, vagas = _vagas}


## Pessoas espalhadas em volta da arena; os pilotos virtuais, se pedidos, completam oito.
func _distribui() -> Array:
	var r := []
	var ids := jogadores.keys()
	ids.sort_custom(func(a, b): return jogadores[a].vaga < jogadores[b].vaga)
	var usadas := {}
	for k in ids.size():
		var l := k * MAXIMO / ids.size()
		usadas[l] = true
		var j: Dictionary = jogadores[ids[k]]
		r.append({id = ids[k], vaga = j.vaga, nome = j.nome, cor = j.cor, bot = 0, largada = l})
	if escolha.bots and MODOS[escolha.modo] in ["batalha", "moedas"]:
		var b := 2
		for l in MAXIMO:
			if not usadas.has(l) and b <= 7:
				r.append({id = 0, vaga = MAXIMO + b, nome = "", cor = 0, bot = b, largada = l})
				b += 1
	return r


@rpc("authority", "call_local", "reliable")
func _comeca(d: Dictionary) -> void:
	em_jogo = true
	velocidade = clampf(float(d.get("velocidade", 1.2)), 0.6, 1.8)
	progresso.clear()
	bots.clear()
	for j in jogadores.values():
		j.am.limpa()
		j.mostra = true
		if j.no:
			j.no.visible = false
		progresso[j.vaga] = [0, 0.0, false]
	comecou.emit(d)


## O dono encerra e todos voltam para a sala.
func volta_sala() -> void:
	if dono:
		em_jogo = false
		_conta_sala()
		comecou.emit({})


# ------------------------------------------------------------------ posições

func _physics_process(dt: float) -> void:
	Amostras.anda(dt)
	if not em_jogo or not meu:
		return
	_t_envio -= dt
	if _t_envio > 0.0:
		return
	_t_envio = maxf(_t_envio + RITMO, 0.0)
	var i := meu.inclinacao()
	var p := meu.global_position
	var eu := PackedFloat32Array([Amostras.agora() - _t0, p.x, p.y, p.z, meu.rumo, meu.vel.x, meu.vel.y, meu.vel.z, i.x, i.y])
	if not dono:
		if multiplayer.multiplayer_peer.get_connection_status() == MultiplayerPeer.CONNECTION_CONNECTED:
			_estou.rpc_id(1, eu)
		return
	var tudo := PackedFloat32Array([0.0])
	tudo.append_array(eu)
	for j in jogadores.values():
		if j.bruto.size() == 10:
			tudo.append(j.vaga)
			tudo.append_array(j.bruto)
	for v in bots:
		var r: Rival = bots[v]
		if r.visible:
			tudo.append_array([v, eu[0], r.position.x, r.position.y, r.position.z, r.rotation.y, r.vel.x, r.vel.y, r.vel.z, 0.0, 0.0])
	_estao.rpc(tudo)


static func _finitos(b: PackedFloat32Array) -> bool:
	for x in b:
		if not is_finite(x) or absf(x) > 1e6:
			return false
	return true


@rpc("any_peer", "call_remote", "unreliable_ordered", 1)
func _estou(b: PackedFloat32Array) -> void:
	var id := multiplayer.get_remote_sender_id()
	if not dono or b.size() != 10 or not jogadores.has(id) or not _finitos(b):
		return
	jogadores[id].bruto = b
	_anota(jogadores[id].am, b, 0)


@rpc("authority", "call_remote", "unreliable_ordered", 1)
func _estao(b: PackedFloat32Array) -> void:
	if b.size() % 11 != 0 or not _finitos(b):
		return
	var am := {}
	for j in jogadores.values():
		if j.no:
			am[j.vaga] = j.am
	am.merge(bots)
	for k in range(0, b.size(), 11):
		if am.has(int(b[k])):
			_anota(am[int(b[k])], b, k + 1)


static func _anota(a: Amostras, b: PackedFloat32Array, k: int) -> void:
	a.poe(b[k], Vector3(b[k + 1], b[k + 2], b[k + 3]), b[k + 4], Vector3(b[k + 5], b[k + 6], b[k + 7]), Vector2(b[k + 8], b[k + 9]))


## Move os drones das outras pessoas; chamada a cada passo da física.
func passo(dt: float) -> void:
	for j in jogadores.values():
		if j.no and j.am.tem():
			var novo: bool = not j.no.visible and j.mostra
			j.no.visible = j.mostra
			j.no.mostra(j.am.pega(), dt, novo)


# ------------------------------------------------------------------ recados da partida

func conta(nome: String, a: Array) -> void:
	if dono and jogadores.size() > 1:
		_evento.rpc(nome, a)


@rpc("authority", "call_remote", "reliable")
func _evento(nome: String, a: Array) -> void:
	if em_jogo:
		evento.emit(nome, a)


func pede(nome: String, a: Array) -> void:
	if not dono and estado == "sala":
		_pedido.rpc_id(1, nome, a)


@rpc("any_peer", "call_remote", "reliable")
func _pedido(nome: String, a: Array) -> void:
	var id := multiplayer.get_remote_sender_id()
	if dono and em_jogo and jogadores.has(id):
		pedido.emit(jogadores[id].vaga, nome, a)


## Placar da partida, dez vezes por segundo: se um se perder, o próximo corrige.
func placar(tempo: float, b: PackedFloat32Array) -> void:
	if dono and jogadores.size() > 1:
		_placar.rpc(tempo, b)


@rpc("authority", "call_remote", "unreliable_ordered", 2)
func _placar(tempo: float, b: PackedFloat32Array) -> void:
	if em_jogo and _finitos(b):
		evento.emit("placar", [tempo, b])


# ------------------------------------------------------------------ corrida

func avancei(arcos: int, tempo: float, fim: bool) -> void:
	if dono:
		_avancou(minha_vaga(), arcos, tempo, fim)
	else:
		_avancei.rpc_id(1, arcos, tempo, fim)


@rpc("any_peer", "call_remote", "reliable")
func _avancei(arcos: int, tempo: float, fim: bool) -> void:
	var id := multiplayer.get_remote_sender_id()
	if dono and jogadores.has(id):
		_avancou(jogadores[id].vaga, arcos, tempo, fim)


func _avancou(vaga: int, arcos: int, tempo: float, fim: bool) -> void:
	_andou.rpc(vaga, arcos, tempo, fim)


@rpc("authority", "call_local", "reliable")
func _andou(vaga: int, arcos: int, tempo: float, fim: bool) -> void:
	progresso[vaga] = [arcos, tempo, fim]
	mudou.emit()


## Corredores do primeiro ao último: mais arcos; no empate, quem chegou antes.
func ordem_corrida() -> Array:
	var r := []
	for id in jogadores:
		var j: Dictionary = jogadores[id]
		var q: Array = progresso.get(j.vaga, [0, 0.0, false])
		r.append({nome = j.nome, cor = Config.CORES_DRONE[j.cor], eu = j.no == null, arcos = q[0], tempo = q[1], fim = q[2]})
	r.sort_custom(func(a, b): return a.arcos > b.arcos or (a.arcos == b.arcos and a.tempo < b.tempo))
	return r
