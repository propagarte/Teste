class_name Musicas
extends Node
## Trilha do jogo: uma lista por lugar, música de fundo que troca com a região e a lista que a banda toca no palco.
## As músicas que a pessoa coloca pelo celular ficam em user://musicas e tomam o lugar das do jogo naquele lugar.

signal mudou_lista(lugar: String)

const NOMES := {festival = "Palco do Festival", menu = "Menu", vila = "Vila do Sol", neon = "Distrito Neon", vale = "Vale dos Trilhos", porto = "Porto Azul", corrida = "Corrida", batalha = "Battle Royale"}
const MINHAS := "user://musicas"
const DO_JOGO := "res://musicas"

var lugar := ""              ## o que deveria estar tocando de fundo
var peso := 1.0              ## 0 perto do palco: ali quem manda é a banda
var tocando := ""            ## nome da música de fundo atual
var _tocadores: Array[AudioStreamPlayer] = []
var _vez := 0
var _no_ar := ""
var _vol: Array[float] = [0.0, 0.0]
var _ordem := {}
var _t := 0.0
var _pedido := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for i in 2:
		var p := AudioStreamPlayer.new()
		p.bus = "Fundo"
		p.volume_linear = 0.0
		add_child(p)
		p.finished.connect(func():
			if i == _vez and _no_ar != "":
				_comeca(_no_ar))
		_tocadores.append(p)


# ------------------------------------------------------------------ listas

static func _fichas(pasta: String) -> Dictionary:
	var a := pasta + "/lista.json"
	if not FileAccess.file_exists(a):
		return {}
	var d = JSON.parse_string(FileAccess.get_file_as_string(a))
	return d if typeof(d) == TYPE_DICTIONARY else {}


static func minhas(onde: String) -> Array:
	return _varre(MINHAS, onde)


static func lista(onde: String) -> Array:
	var m := _varre(MINHAS, onde)
	return m if not m.is_empty() else _varre(DO_JOGO, onde)


static func _varre(pasta: String, onde: String) -> Array:
	var f := _fichas(pasta)
	var r := []
	for k: String in f:
		if k.get_slice("/", 0) == onde:
			var q: Dictionary = f[k]
			r.append({arq = pasta + "/" + k, chave = k, nome = str(q.get("nome", "")), bpm = clampf(float(q.get("bpm", 120.0)), 50.0, 220.0), inicio = float(q.get("inicio", 0.0))})
	r.sort_custom(func(a, b): return a.chave < b.chave)
	return r


static func abre(arq: String) -> AudioStream:
	if arq.begins_with("res://"):
		var s: AudioStream = load(arq)
		return s
	match arq.get_extension():
		"mp3": return AudioStreamMP3.load_from_file(arq)
		"ogg": return AudioStreamOggVorbis.load_from_file(arq)
		"wav": return AudioStreamWAV.load_from_file(arq)
	return null


## Próxima da lista, sem repetir a mesma enquanto houver outra.
func proxima(onde: String) -> Dictionary:
	var l := lista(onde)
	if l.is_empty():
		return {}
	var i: int = _ordem.get(onde, randi() % l.size() if onde != "festival" else -1) + 1
	_ordem[onde] = i % l.size()
	return l[_ordem[onde]]


# ------------------------------------------------------------------ fundo

## O arquivo é aberto fora do quadro: uma música longa não engasga o voo.
func _comeca(onde: String) -> void:
	var q := proxima(onde)
	_no_ar = onde
	_pedido += 1
	if q.is_empty():
		_vez = 1 - _vez
		_tocadores[_vez].stop()
		return
	var n := _pedido
	WorkerThreadPool.add_task(func():
		var s := Musicas.abre(q.arq)
		(func():
			if n != _pedido or s == null:
				return
			if s is AudioStreamOggVorbis or s is AudioStreamMP3:
				s.loop = false
			_vez = 1 - _vez
			_vol[_vez] = 0.0
			tocando = q.nome
			_tocadores[_vez].stream = s
			_tocadores[_vez].volume_linear = 0.0
			_tocadores[_vez].play()).call_deferred())


func _process(dt: float) -> void:
	_t -= dt
	if lugar != _no_ar and _t <= 0.0:
		_t = 1.5
		_comeca(lugar)
	var alto := (0.45 if get_tree().paused else 1.0) * peso
	for i in 2:
		var alvo := alto if i == _vez and _no_ar != "" else 0.0
		_vol[i] = move_toward(_vol[i], alvo, dt * (0.45 if i == _vez else 0.7))
		_tocadores[i].volume_linear = _vol[i]
		if i != _vez and _vol[i] <= 0.0 and _tocadores[i].playing:
			_tocadores[i].stop()


# ------------------------------------------------------------------ músicas da pessoa

static func pode_escolher() -> bool:
	return DisplayServer.has_feature(DisplayServer.FEATURE_NATIVE_DIALOG_FILE)


## Abre o seletor de arquivos do aparelho. "avisa" recebe um texto para mostrar.
func escolhe(onde: String, avisa: Callable) -> void:
	var e := DisplayServer.file_dialog_show("Escolher músicas", "", "", false, DisplayServer.FILE_DIALOG_MODE_OPEN_FILES, PackedStringArray(["*.mp3,*.ogg,*.wav;Músicas;audio/mpeg,audio/ogg,audio/x-wav,audio/wav"]),
		func(ok: bool, arqs: PackedStringArray, _f: int):
			if not ok or arqs.is_empty():
				avisa.call("")
				return
			avisa.call("Preparando a música…")
			WorkerThreadPool.add_task(func():
				var certas := 0
				var erro := ""
				for a in arqs:
					var r := Musicas.importa(onde, a)
					if r == "":
						certas += 1
					else:
						erro = r
				(func():
					mudou_lista.emit(onde)
					if onde == _no_ar:
						_comeca(onde)
					avisa.call(erro if erro != "" else ("Música colocada em %s" if certas == 1 else str(certas) + " músicas colocadas em %s") % NOMES[onde])).call_deferred()))
	if e != OK:
		avisa.call("Este aparelho não abriu a escolha de arquivos.")


## Copia o arquivo para dentro do jogo, descobre o nome e o andamento. Devolve "" ou o motivo de não ter dado certo.
static func importa(onde: String, origem: String) -> String:
	var f := FileAccess.open(origem, FileAccess.READ)
	if not f:
		return "Não consegui abrir esse arquivo."
	var n := f.get_length()
	if n < 2000 or n > 80 * 1024 * 1024:
		return "O arquivo precisa ter até 80 MB."
	var dados := f.get_buffer(n)
	f.close()
	var tipo := tipo_de(dados)
	if tipo == "":
		return "Esse formato o jogo não abre. Use MP3, OGG ou WAV."
	var nome := _titulo(dados) if tipo == "mp3" else ""
	if nome == "":
		nome = _nome_arquivo(origem)
	if nome == "":
		nome = "Música %d" % (minhas(onde).size() + 1)
	var curto := nome.to_snake_case().validate_filename().replace(" ", "_").left(48)
	var chave := "%s/%s.%s" % [onde, curto if curto != "" else "musica", tipo]
	DirAccess.make_dir_recursive_absolute(MINHAS + "/" + onde)
	var g := FileAccess.open(MINHAS + "/" + chave, FileAccess.WRITE)
	if not g:
		return "Sem espaço para guardar a música."
	g.store_buffer(dados)
	g.close()
	var s := abre(MINHAS + "/" + chave)
	if s == null or s.get_length() < 1.0:
		DirAccess.remove_absolute(MINHAS + "/" + chave)
		return "Esse arquivo parece danificado."
	var m := mede(s)
	var d := _fichas(MINHAS)
	d[chave] = {nome = nome.left(60), bpm = m.x, inicio = m.y}
	_guarda(d)
	return ""


static func _guarda(d: Dictionary) -> void:
	var g := FileAccess.open(MINHAS + "/lista.json", FileAccess.WRITE)
	if g:
		g.store_string(JSON.stringify(d, " "))


func remove_minhas(onde: String) -> void:
	var d := _fichas(MINHAS)
	for k: String in d.keys():
		if k.get_slice("/", 0) == onde:
			DirAccess.remove_absolute(MINHAS + "/" + k)
			d.erase(k)
	_guarda(d)
	mudou_lista.emit(onde)
	if onde == _no_ar:
		_comeca(onde)


static func tipo_de(b: PackedByteArray) -> String:
	if b.size() < 12:
		return ""
	var c := b.slice(0, 4).get_string_from_ascii()
	if c == "OggS":
		return "ogg"
	if c == "RIFF" and b.slice(8, 12).get_string_from_ascii() == "WAVE":
		return "wav"
	if c.begins_with("ID3") or (b[0] == 0xFF and (b[1] & 0xE6) == 0xE2):
		return "mp3"
	return ""


## Título gravado no próprio MP3 (ID3v2).
static func _titulo(b: PackedByteArray) -> String:
	if b.slice(0, 3).get_string_from_ascii() != "ID3":
		return ""
	var v := b[3]
	var fim := mini(b.size(), 10 + ((b[6] & 127) << 21 | (b[7] & 127) << 14 | (b[8] & 127) << 7 | (b[9] & 127)))
	var i := 10
	while i + 10 < fim and v >= 3:
		var id := b.slice(i, i + 4).get_string_from_ascii()
		var n := (b[i + 4] & 127) << 21 | (b[i + 5] & 127) << 14 | (b[i + 6] & 127) << 7 | (b[i + 7] & 127)
		if v == 3:
			n = b[i + 4] << 24 | b[i + 5] << 16 | b[i + 6] << 8 | b[i + 7]
		if id.length() < 4 or n <= 0 or i + 10 + n > fim:
			break
		if id == "TIT2":
			var t := b.slice(i + 11, i + 10 + n)
			match b[i + 10]:
				1: return t.get_string_from_utf16().strip_edges()
				2:
					var q := PackedByteArray([0xFE, 0xFF])
					q.append_array(t)
					return q.get_string_from_utf16().strip_edges()
				3: return t.get_string_from_utf8().strip_edges()
			var s := ""
			for c in t:
				if c > 0:
					s += String.chr(c)
			return s.strip_edges()
		i += 10 + n
	return ""


static func _nome_arquivo(origem: String) -> String:
	if origem.begins_with("content://"):
		var rt = Engine.get_singleton("AndroidRuntime") if Engine.has_singleton("AndroidRuntime") else null
		if rt:
			var uri = JavaClassWrapper.wrap("android.net.Uri").parse(origem)
			var c = rt.getApplicationContext().getContentResolver().query(uri, PackedStringArray(["_display_name"]), "", PackedStringArray(), "")
			if c:
				var s = c.getString(0) if c.moveToFirst() else ""
				c.close()
				if s is String and s != "":
					return s.get_basename()
		var fim := origem.uri_decode().get_file()
		return fim.get_basename() if fim.get_extension().to_lower() in ["mp3", "ogg", "wav"] else ""
	return origem.get_file().get_basename()


## Batidas por minuto e o instante da primeira batida (x, y), pela energia dos graves num trecho da música.
static func mede(s: AudioStream) -> Vector2:
	var pb := s.instantiate_playback()
	if pb == null:
		return Vector2(120, 0)
	var de := minf(s.get_length() * 0.25, 60.0)
	var dur := minf(36.0, s.get_length() - de)
	pb.start(de)
	var taxa := AudioServer.get_mix_rate()
	var quadro := 1024
	var env := PackedFloat32Array()
	var g := 0.0
	var a := 1.0 - exp(-TAU * 150.0 / taxa)
	var antes := 0.0
	for k in int(dur * taxa / quadro):
		var x := pb.mix_audio(1.0, quadro)
		if x.size() < quadro:
			break
		var e := 0.0
		for i in range(0, quadro, 2):
			g += (x[i].x + x[i].y - g) * a * 2.0
			e += g * g
		e = log(sqrt(e / quadro * 2.0) + 0.002)
		env.append(maxf(0.0, e - antes) if k > 0 else 0.0)
		antes = e
	pb.stop()
	var n := env.size()
	if n < 200:
		return Vector2(120, 0)
	var med := 0.0
	for v in env:
		med += v / n
	var melhor := Vector3(0, 120, 0)
	var fx := taxa / quadro
	var passo := 0.5
	var b := 70.0
	var fim := 178.0
	for volta in 2:
		while b <= fim:
			var w := TAU * b / 60.0 / fx
			var z := Vector2.ZERO
			var z2 := Vector2.ZERO
			for i in n:
				var v := env[i] - med
				if v > 0.02 or v < -0.02:
					var f := w * i
					z += Vector2(cos(f), -sin(f)) * v
					z2 += Vector2(cos(f * 2.0), -sin(f * 2.0)) * v
			var p := (z.length() + 0.5 * z2.length()) * exp(-0.5 * pow(log(b / 122.0) / log(2.0) / 0.55, 2.0))
			if p > melhor.x:
				melhor = Vector3(p, b, z.angle())
			b += passo
		b = melhor.y - 0.5
		fim = melhor.y + 0.5
		passo = 0.05
	var per := 60.0 / melhor.y
	return Vector2(snappedf(melhor.y, 0.01), fposmod(de - melhor.z / TAU * per, per))
