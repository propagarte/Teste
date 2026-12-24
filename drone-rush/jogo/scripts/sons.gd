extends Node
## Mixagem: canais "Musica" e "Efeitos", com o show atenuado pela distância do palco.

var _curtos := {}
var _pontos: Array[AudioStreamPlayer3D] = []
var _vez := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for n in ["Musica", "Efeitos"]:
		AudioServer.add_bus()
		AudioServer.set_bus_name(AudioServer.bus_count - 1, n)
	Config.mudou.connect(aplica)
	aplica()


func aplica() -> void:
	AudioServer.set_bus_volume_linear(0, Config.d.som)
	AudioServer.set_bus_volume_linear(AudioServer.get_bus_index("Musica"), Config.d.musica)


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
