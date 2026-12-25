extends Node
## Une toque, controle Bluetooth e teclado num só conjunto de eixos.
## Esquema 0 (personalizado): esquerdo sobe/desce e desliza; direito avança/recua e gira.
## Esquema 1 (Modo 2): troca apenas as duas funções horizontais.

signal controle_mudou(ligado: bool, nome: String)
signal acao(nome: String)

var lado := 0.0
var frente := 0.0
var sobe := 0.0
var giro := 0.0
var inclina := 0.0
var precisao := false
var atira := false
var toque_tiro := false
var turbo := false
var toque_turbo := false      ## na tela o turbo fica ligado depois do toque: os polegares estão ocupados pilotando

var toque_esq := Vector2.ZERO
var toque_dir := Vector2.ZERO
var precisao_toque := false
var ativo := false
var controle := -1
## Usado nos testes automáticos: quando definido, substitui todas as entradas.
var roteiro = null


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Input.joy_connection_changed.connect(_joy)
	for j in Input.get_connected_joypads():
		_joy(j, true)


func _joy(id: int, ligado: bool) -> void:
	if ligado:
		controle = id
	elif id == controle:
		var resto := Input.get_connected_joypads()
		controle = resto[0] if resto.size() > 0 else -1
	controle_mudou.emit(controle >= 0, Input.get_joy_name(controle) if controle >= 0 else "")


func _eixo(e: int) -> float:
	return Input.get_joy_axis(controle, e) if controle >= 0 else 0.0


## Zona morta radial e curva suave: movimentos pequenos ficam precisos.
func trata(v: Vector2) -> Vector2:
	var z: float = Config.d.zona_morta
	var m := v.length()
	if m <= z:
		return Vector2.ZERO
	var k: float = clampf((m - z) / (1.0 - z), 0.0, 1.0)
	return v / m * lerpf(k, k * k, 0.35)


func eixos_brutos() -> Array[Vector2]:
	return [Vector2(_eixo(JOY_AXIS_LEFT_X), _eixo(JOY_AXIS_LEFT_Y)), Vector2(_eixo(JOY_AXIS_RIGHT_X), _eixo(JOY_AXIS_RIGHT_Y))]


func _process(_dt: float) -> void:
	if roteiro != null:
		lado = roteiro.get("lado", 0.0); frente = roteiro.get("frente", 0.0)
		sobe = roteiro.get("sobe", 0.0); giro = roteiro.get("giro", 0.0)
		precisao = roteiro.get("precisao", false); inclina = 0.0
		atira = roteiro.get("atira", false)
		turbo = roteiro.get("turbo", false)
		return
	if not ativo:
		lado = 0.0; frente = 0.0; sobe = 0.0; giro = 0.0; inclina = 0.0; precisao = false; atira = false; turbo = false; toque_turbo = false
		return
	var b := eixos_brutos()
	var tecla := func(a: Key, c: Key) -> float: return float(Input.is_physical_key_pressed(c)) - float(Input.is_physical_key_pressed(a))
	var e: Vector2 = trata(b[0]) + trata(toque_esq) + Vector2(tecla.call(KEY_A, KEY_D), tecla.call(KEY_W, KEY_S))
	var r: Vector2 = trata(b[1]) + trata(toque_dir) + Vector2(tecla.call(KEY_LEFT, KEY_RIGHT), tecla.call(KEY_UP, KEY_DOWN))
	e = e.limit_length(1.0)
	r = r.limit_length(1.0)
	sobe = -e.y
	frente = -r.y
	lado = e.x if Config.d.esquema == 0 else r.x
	giro = (r.x if Config.d.esquema == 0 else e.x) * Config.d.sensibilidade
	inclina = float(Input.is_physical_key_pressed(KEY_I)) - float(Input.is_physical_key_pressed(KEY_K))
	if controle >= 0:
		inclina += float(Input.is_joy_button_pressed(controle, JOY_BUTTON_DPAD_UP)) - float(Input.is_joy_button_pressed(controle, JOY_BUTTON_DPAD_DOWN))
	precisao = precisao_toque or Input.is_physical_key_pressed(KEY_SHIFT) or _eixo(JOY_AXIS_TRIGGER_LEFT) > 0.4
	var gatilho := Input.is_physical_key_pressed(KEY_SPACE) or _eixo(JOY_AXIS_TRIGGER_RIGHT) > 0.4
	atira = toque_tiro or (gatilho and Partida.em_batalha)
	# fora da batalha o gatilho direito não atira: vira acelerador
	turbo = toque_turbo or Input.is_physical_key_pressed(KEY_CTRL) or (gatilho and not Partida.em_batalha) or (controle >= 0 and Input.is_joy_button_pressed(controle, JOY_BUTTON_LEFT_SHOULDER))


func _unhandled_input(ev: InputEvent) -> void:
	if not ev.is_pressed() or ev.is_echo():
		return
	var n := ""
	if ev is InputEventJoypadButton:
		match ev.button_index:
			JOY_BUTTON_X: n = "camera"
			JOY_BUTTON_Y: n = "reposicionar"
			JOY_BUTTON_START: n = "pausa"
			JOY_BUTTON_BACK: n = "mapa"
			JOY_BUTTON_DPAD_LEFT: n = "solo"
			JOY_BUTTON_DPAD_RIGHT: n = "nivelar"
			JOY_BUTTON_RIGHT_SHOULDER: n = "limpar"
	elif ev is InputEventKey:
		match ev.physical_keycode:
			KEY_C: n = "camera"
			KEY_R: n = "reposicionar"
			KEY_ESCAPE, KEY_P: n = "pausa"
			KEY_M: n = "mapa"
			KEY_G: n = "solo"
			KEY_J: n = "nivelar"
			KEY_V: n = "limpar"
	if n != "":
		acao.emit(n)


func vibra(forca: float, tempo := 0.12) -> void:
	if not Config.d.vibrar:
		return
	if controle >= 0:
		Input.start_joy_vibration(controle, forca * 0.6, forca, tempo)
	elif OS.has_feature("mobile"):
		Input.vibrate_handheld(int(tempo * 1000.0 * clampf(forca, 0.2, 1.0)))
