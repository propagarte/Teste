extends Node
## Mixagem: um canal com volume próprio para cada coisa; no fim, um limitador deixa tudo alto sem estourar.

const CANAIS := {Musica = "musica", Fundo = "fundo", Efeitos = "efeitos", Ambiente = "ambiente", Drone = "som_drone"}

var musicas: Musicas
var recuo_drone := 0.0        ## 0 a 1: o motor recua no show e em lugares fechados
var _curtos := {}
var _pontos: Array[AudioStreamPlayer3D] = []
var _vez := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for n in CANAIS:
		AudioServer.add_bus()
		AudioServer.set_bus_name(AudioServer.bus_count - 1, n)
	var lim := AudioEffectHardLimiter.new()
	lim.ceiling_db = -0.5
	lim.pre_gain_db = 2.5
	lim.release = 0.12
	AudioServer.add_bus_effect(0, lim)
	musicas = Musicas.new()
	add_child(musicas)
	Config.mudou.connect(aplica)
	aplica()


func aplica() -> void:
	AudioServer.set_bus_volume_linear(0, Config.d.som)
	for n in CANAIS:
		var v: float = Config.d[CANAIS[n]]
		if n == "Drone":
			v *= lerpf(1.0, 0.35, recuo_drone)
		AudioServer.set_bus_volume_linear(AudioServer.get_bus_index(n), v)


## Chamado a cada quadro: o motor baixa aos poucos onde há música ao vivo ou quando o drone entra numa construção.
func recua_drone(alvo: float, dt: float) -> void:
	var n := move_toward(recuo_drone, alvo, dt * 0.8)
	if n != recuo_drone:
		recuo_drone = n
		AudioServer.set_bus_volume_linear(AudioServer.get_bus_index("Drone"), Config.d.som_drone * lerpf(1.0, 0.35, n))


static func fluxo(nome: String, laco := false) -> AudioStream:
	var s: AudioStreamOggVorbis = load("res://audio/%s.ogg" % nome)
	s.loop = laco
	return s


func toca(nome: String, tom := 1.0, volume := 1.0) -> void:
	if not _curtos.has(nome):
		var p := AudioStreamPlayer.new()
		p.stream = fluxo(nome)
		p.bus = "Efeitos"
		p.max_polyphony = 5
		add_child(p)
		_curtos[nome] = p
	var a: AudioStreamPlayer = _curtos[nome]
	a.pitch_scale = tom
	a.volume_linear = volume
	a.play()


## Som curto num ponto do mundo, tirado de uma reserva pequena.
func toca_em(nome: String, pos: Vector3, tom := 1.0, volume := 1.0) -> void:
	if _pontos.size() < 8:
		var n := AudioStreamPlayer3D.new()
		n.bus = "Efeitos"
		n.unit_size = 9.0
		n.max_distance = 110.0
		add_child(n)
		_pontos.append(n)
	_vez = (_vez + 1) % _pontos.size()
	var p := _pontos[_vez]
	if not _curtos.has("3d_" + nome):
		_curtos["3d_" + nome] = fluxo(nome)
	p.stream = _curtos["3d_" + nome]
	p.position = pos
	p.pitch_scale = tom
	p.volume_linear = volume
	p.play()


func continuo(pai: Node, nome: String, canal := "Efeitos") -> AudioStreamPlayer:
	var p := AudioStreamPlayer.new()
	p.stream = fluxo(nome, true)
	p.bus = canal
	p.volume_linear = 0.0
	pai.add_child(p)
	p.play()
	return p


func no_espaco(pai: Node, nome: String, pos: Vector3, tamanho: float, maximo: float, canal := "Efeitos") -> AudioStreamPlayer3D:
	var p := AudioStreamPlayer3D.new()
	p.stream = fluxo(nome, true)
	p.bus = canal
	p.unit_size = tamanho
	p.max_distance = maximo
	p.max_db = 0.0
	p.attenuation_filter_cutoff_hz = 6500.0
	p.position = pos
	pai.add_child(p)
	p.play()
	return p
