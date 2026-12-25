class_name WifiDireto
extends RefCounted
## Liga dois ou mais celulares sem roteador, pelo Wi-Fi Direct (a mesma tecnologia que o Quick Share usa).
## Quem cria a sala vira um ponto de encontro com nome e senha tirados do código da sala; quem digita o código entra nele.
## Conversa com o Android por JavaClassWrapper, sem plugin. Precisa do Android 10 ou mais novo.

const PERTO := "android.permission.NEARBY_WIFI_DEVICES"
const LOCAL := "android.permission.ACCESS_FINE_LOCATION"

var estado := ""          ## "", "abrindo", "aberto", "falhou"
var motivo := ""
var _g = null             ## WifiP2pManager
var _canal = null
var _ouvinte = null
var _resposta := -99      ## -1 deu certo; 0 ou mais é o motivo da recusa; -99 ainda não respondeu
var _curioso = null
var _dono := ""           ## endereço de quem abriu o ponto de encontro


static func existe() -> bool:
	return OS.get_name() == "Android" and Engine.has_singleton("AndroidRuntime") and _versao() >= 29


static func _versao() -> int:
	return int(JavaClassWrapper.wrap("android.os.Build$VERSION").SDK_INT)


## Permissão que falta pedir à pessoa, ou "" se já está tudo certo.
static func permissao() -> String:
	var p := PERTO if _versao() >= 33 else LOCAL
	return "" if p in OS.get_granted_permissions() else p


# O Android responde em outra linha de execução: as três funções abaixo só passam o recado para a do jogo.

func onSuccess() -> void:
	set_deferred("_resposta", -1)


func onFailure(r: int) -> void:
	set_deferred("_resposta", r)


func onConnectionInfoAvailable(info) -> void:
	_viu.call_deferred(info)


func _viu(info) -> void:
	if info != null and info.groupFormed and not info.isGroupOwner and info.groupOwnerAddress != null:
		_dono = str(info.groupOwnerAddress.getHostAddress())


## Endereço do celular que abriu a sala, assim que a ligação estiver de pé ("" enquanto não estiver).
func endereco_dono() -> String:
	if _dono != "":
		return _dono
	if _g != null and _curioso != null:
		_g.requestConnectionInfo(_canal, _curioso)
	for e in Rede.enderecos(): # o Android usa sempre esta faixa no Wi-Fi Direct, e o dono é o .1
		if e.begins_with("192.168.49.") and e != "192.168.49.1":
			return "192.168.49.1"
	return ""


func _prepara() -> bool:
	if _g != null:
		return true
	var rt = Engine.get_singleton("AndroidRuntime")
	var at = rt.getActivity()
	if at == null:
		return false
	_g = at.getSystemService("wifip2p")
	if _g == null:
		motivo = "Este aparelho não tem Wi-Fi Direct."
		return false
	_canal = _g.initialize(at, at.getMainLooper(), null)
	_ouvinte = JavaClassWrapper.create_proxy(self, PackedStringArray(["android.net.wifi.p2p.WifiP2pManager$ActionListener"]))
	_curioso = JavaClassWrapper.create_proxy(self, PackedStringArray(["android.net.wifi.p2p.WifiP2pManager$ConnectionInfoListener"]))
	return _canal != null


static func nome_rede(codigo: String) -> String:
	return "DIRECT-dr-DroneRush" + codigo


static func senha(codigo: String) -> String:
	return "voo" + (codigo + "drone").sha256_text().left(12)


func _receita(codigo: String):
	var c = JavaClassWrapper.wrap("android.net.wifi.p2p.WifiP2pConfig$Builder").call("WifiP2pConfig$Builder")
	c.setNetworkName(nome_rede(codigo))
	c.setPassphrase(senha(codigo))
	c.enablePersistentMode(false)
	return c.build()


## O connect() do Android tem o mesmo nome do connect() de sinais do Godot, que passa na frente e engoliria a chamada.
## Por isso ele é achado na lista de métodos da classe e chamado por ela.
func _conecta(r) -> void:
	for m in _g.getClass().getMethods():
		if m.getName() == "connect":
			m.invoke(_g, [_canal, r, _ouvinte])
			return
	_resposta = 0


## Abre o ponto de encontro. Acompanhar por passo().
func cria(codigo: String) -> void:
	await _comeca(codigo, true)


func entra(codigo: String) -> void:
	await _comeca(codigo, false)


func _comeca(codigo: String, dono: bool) -> void:
	estado = "abrindo"
	motivo = ""
	_dono = ""
	if not _prepara():
		estado = "falhou"
		if motivo == "":
			motivo = "O Wi-Fi Direct não respondeu."
		return
	var arvore: SceneTree = Engine.get_main_loop()
	for tenta in 3:
		# um grupo antigo, deste jogo ou de outro aplicativo, impede criar o novo
		_g.removeGroup(_canal, null)
		await arvore.create_timer(0.6 + tenta * 0.8).timeout
		if estado != "abrindo":
			return
		_resposta = -99
		var r = _receita(codigo)
		if dono:
			_g.createGroup(_canal, r, _ouvinte)
		else:
			_conecta(r)
		if JavaClassWrapper.get_exception() != null:
			_resposta = 9
		var t := 0.0
		while _resposta == -99 and t < 8.0:
			await arvore.create_timer(0.1).timeout
			t += 0.1
			if estado != "abrindo":
				return
		if _resposta == -1:
			estado = "aberto"
			return
	estado = "falhou"
	motivo = {1: "Este aparelho não aceita Wi-Fi Direct.", 9: "Falta a permissão de aparelhos por perto. Ela fica em Configurações, Aplicativos, Drone Rush."}.get(_resposta,
		"O Wi-Fi Direct não abriu. Ligue o Wi-Fi do celular, mesmo sem rede, e tente de novo.")


func fecha() -> void:
	if estado != "" and _g != null and _canal != null:
		_g.cancelConnect(_canal, null)
		_g.removeGroup(_canal, null)
	estado = ""
