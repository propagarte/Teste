class_name Hud
extends Control
## Painel de voo desenhado à mão e comandos de toque com vários dedos ao mesmo tempo.

signal botao(nome: String)

const BR := Color(1, 1, 1, 0.94)
const FR := Color(1, 1, 1, 0.78)
const LA := Color(1.0, 0.52, 0.16)
const AZ := Color(0.20, 0.72, 1.0)
const VID := Color(0.03, 0.04, 0.06, 0.38)
const R_STICK := 92.0

var drone: Drone
var camera: CameraVoo
var corrida: Corrida
var modo := ""
var limpo := false
var aviso := ""
var sub := ""
var instrucao := ""
var grande := ""
var destino = null
var destino_nome := ""
var passagens := 0
var total_passagens := 0
var recorde := 0.0
var mostra_toque := true
var _t_aviso := 0.0
var _dedos := {}
var _botoes: Array[Dictionary] = []
var _centro_e := Vector2.ZERO
var _centro_d := Vector2.ZERO
var _alt := 0.0
var _t_alt := 0.0
var _mapa: Texture2D
var _f1: Font
var _f2: Font
var _f3: Font


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_f1 = load("res://fontes/barlow-condensed-latin-700-normal.woff2")
	_f2 = load("res://fontes/barlow-latin-600-normal.woff2")
	_f3 = load("res://fontes/barlow-condensed-latin-800-normal.woff2")
	_mapa = Materiais.tex("minimapa")
	resized.connect(_arruma)
	_arruma()


func _arruma() -> void:
	var s := size
	_centro_e = Vector2(178, s.y - 168)
	_centro_d = Vector2(s.x - 178, s.y - 168)
	_botoes = [
		{n = "pausa", p = Vector2(s.x - 66, 58), r = 32.0},
		{n = "camera", p = Vector2(s.x - 148, 58), r = 32.0},
		{n = "limpar", p = Vector2(s.x - 230, 58), r = 32.0},
		{n = "precisao", p = Vector2(s.x - 352, s.y - 82), r = 44.0},
		{n = "lente_cima", p = Vector2(s.x - 60, s.y * 0.5 - 92), r = 27.0},
		{n = "solo", p = Vector2(s.x - 60, s.y * 0.5 - 30), r = 27.0},
		{n = "lente_baixo", p = Vector2(s.x - 60, s.y * 0.5 + 32), r = 27.0},
	]


func diz(t: String, s := "", dur := 2.6) -> void:
	aviso = t
	sub = s
	_t_aviso = dur


func solta_tudo() -> void:
	_dedos.clear()
	Comandos.toque_esq = Vector2.ZERO
	Comandos.toque_dir = Vector2.ZERO


func _process(dt: float) -> void:
	if not visible:
		return
	_t_aviso = maxf(0.0, _t_aviso - dt)
	_t_alt -= dt
	if _t_alt <= 0.0 and drone and drone.is_inside_tree():
		_t_alt = 0.1
		_alt = maxf(0.0, drone.global_position.y)
	queue_redraw()


func _input(ev: InputEvent) -> void:
	if not visible or not Comandos.ativo:
		return
	if ev is InputEventJoypadMotion and absf(ev.axis_value) > 0.4:
		mostra_toque = false
	elif ev is InputEventScreenTouch and ev.pressed and not mostra_toque:
		mostra_toque = true
	if ev is InputEventScreenTouch:
		var p: Vector2 = get_global_transform_with_canvas().affine_inverse() * ev.position
		if ev.pressed:
			if not limpo:
				for b in _botoes:
					if p.distance_to(b.p) < b.r + 14.0:
						_dedos[ev.index] = {t = "botao", n = b.n}
						botao.emit(b.n)
						return
				if p.distance_to(Vector2(142, 190)) < 86.0:
					botao.emit("mapa")
					return
				if p.distance_to(size * 0.5) < 46.0:
					botao.emit("nivelar")
					return
			if p.y > size.y * 0.36 and p.x < size.x * 0.36:
				_dedos[ev.index] = {t = "esq", o = p, p = p}
			elif p.y > size.y * 0.36 and p.x > size.x * 0.70:
				_dedos[ev.index] = {t = "dir", o = p, p = p}
			else:
				_dedos[ev.index] = {t = "lente", p = p, o = p}
		else:
			# tela limpa: os polegares continuam pilotando; um toque curto fora deles traz o painel de volta
			var s: Dictionary = _dedos.get(ev.index, {})
			if limpo and s.get("t", "") == "lente" and p.distance_to(s.o) < 14.0:
				limpo = false
			_dedos.erase(ev.index)
			_eixos()
	elif ev is InputEventScreenDrag and _dedos.has(ev.index):
		var p: Vector2 = get_global_transform_with_canvas().affine_inverse() * ev.position
		var d: Dictionary = _dedos[ev.index]
		if d.t == "lente":
			botao.emit("lente:%f" % ((d.p.y - p.y) * 0.16))
		d.p = p
		if d.t in ["esq", "dir"]:
			# a base acompanha o polegar quando ele passa do limite
			var v: Vector2 = p - d.o
			if v.length() > R_STICK * 1.25:
				d.o = p - v.normalized() * R_STICK * 1.25
			_eixos()


func _eixos() -> void:
	var e := Vector2.ZERO
	var r := Vector2.ZERO
	for k in _dedos:
		var d: Dictionary = _dedos[k]
		if d.t == "esq":
			e = ((d.p - d.o) / R_STICK).limit_length(1.0)
		elif d.t == "dir":
			r = ((d.p - d.o) / R_STICK).limit_length(1.0)
	Comandos.toque_esq = e
	Comandos.toque_dir = r


# ------------------------------------------------------------------ desenho

func _txt(f: Font, p: Vector2, t: String, tam: int, c: Color, al := HORIZONTAL_ALIGNMENT_LEFT) -> void:
	var w := f.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, tam).x
	if al == HORIZONTAL_ALIGNMENT_CENTER:
		p.x -= w * 0.5
	elif al == HORIZONTAL_ALIGNMENT_RIGHT:
		p.x -= w
	draw_string_outline(f, p + Vector2(0, 1), t, HORIZONTAL_ALIGNMENT_LEFT, -1, tam, 6, Color(0.02, 0.03, 0.05, 0.40 * c.a))
	draw_string(f, p, t, HORIZONTAL_ALIGNMENT_LEFT, -1, tam, c)


func _placa(r: Rect2, c := VID, raio := 12) -> void:
	var s := StyleBoxFlat.new()
	s.bg_color = c
	s.set_corner_radius_all(raio)
	s.anti_aliasing = true
	draw_style_box(s, r)


func _draw() -> void:
	if not drone:
		return
	var s := size
	if limpo:
		if aviso == "Tela limpa":
			_aviso(s)
		return
	_telemetria()
	_bussola(Vector2(s.x * 0.5, 40))
	_mira(s * 0.5)
	_minimapa(Vector2(142, 190), 78.0)
	_alertas(s)
	if mostra_toque:
		_stick(_centro_e, "esq", ["SOBE", "DESCE"], "LADO" if Config.d.esquema == 0 else "GIRO")
		_stick(_centro_d, "dir", ["AVANÇA", "RECUA"], "GIRO" if Config.d.esquema == 0 else "LADO")
	for b in _botoes:
		if mostra_toque or b.n in ["pausa", "camera", "limpar"]:
			_botao(b)
	_painel_modo(s)
	if destino != null:
		_seta(destino, AZ, destino_nome)
	if instrucao != "":
		var w := _f2.get_string_size(instrucao, HORIZONTAL_ALIGNMENT_LEFT, -1, 24).x
		_placa(Rect2(s.x * 0.5 - w * 0.5 - 24, 112, w + 48, 48), Color(0.03, 0.04, 0.06, 0.62), 24)
		_txt(_f2, Vector2(s.x * 0.5, 145), instrucao, 24, BR, HORIZONTAL_ALIGNMENT_CENTER)
	if grande != "":
		_txt(_f3, Vector2(s.x * 0.5, s.y * 0.44), grande, 150, BR, HORIZONTAL_ALIGNMENT_CENTER)
	_aviso(s)
	if drone.fora:
		_txt(_f1, Vector2(s.x * 0.5, s.y * 0.70), "LIMITE DA ÁREA DE VOO", 28, LA, HORIZONTAL_ALIGNMENT_CENTER)


func _aviso(s: Vector2) -> void:
	if _t_aviso <= 0.0:
		return
	var a := minf(1.0, _t_aviso * 2.0)
	_txt(_f3, Vector2(s.x * 0.5, s.y * 0.28), aviso, 46, Color(1, 1, 1, a), HORIZONTAL_ALIGNMENT_CENTER)
	if sub != "":
		_txt(_f2, Vector2(s.x * 0.5, s.y * 0.28 + 32), sub, 22, Color(LA, a), HORIZONTAL_ALIGNMENT_CENTER)


func _telemetria() -> void:
	var y := 64.0
	_txt(_f3, Vector2(64, y), "%.1f" % _alt, 44, BR)
	var w := _f3.get_string_size("%.1f" % _alt, HORIZONTAL_ALIGNMENT_LEFT, -1, 44).x
	_txt(_f2, Vector2(68 + w, y), "m", 20, FR)
	_txt(_f2, Vector2(64, 84), "ALTURA", 13, FR)
	var v := "%d" % roundi(drone.velocidade_kmh())
	_txt(_f3, Vector2(192, y), v, 44, BR)
	w = _f3.get_string_size(v, HORIZONTAL_ALIGNMENT_LEFT, -1, 44).x
	_txt(_f2, Vector2(196 + w, y), "km/h", 20, FR)
	_txt(_f2, Vector2(192, 84), "VELOCIDADE", 13, FR)
	if Comandos.precisao:
		_placa(Rect2(306, 36, 104, 32), LA, 16)
		_txt(_f1, Vector2(358, 59), "PRECISÃO", 20, Color(0.08, 0.04, 0.0), HORIZONTAL_ALIGNMENT_CENTER)


func _bussola(c: Vector2) -> void:
	var g := fposmod(-rad_to_deg(drone.rumo), 360.0)
	var lg := 190.0
	for k in range(-60, 61, 5):
		var a := snappedf(g, 5.0) + k
		var x := (a - g) * 3.1
		if absf(x) > lg:
			continue
		var al := pow(1.0 - absf(x) / lg, 0.7)
		var ai := posmod(roundi(a), 360)
		var maior := ai % 45 == 0
		draw_line(c + Vector2(x, 14), c + Vector2(x, 4 if maior else 9), Color(1, 1, 1, 0.75 * al), 2.0 if maior else 1.2, true)
		if maior:
			_txt(_f1, c + Vector2(x, -2), ["N", "NE", "L", "SE", "S", "SO", "O", "NO"][ai / 45], 21, Color(LA if ai == 0 else BR, al), HORIZONTAL_ALIGNMENT_CENTER)
	draw_colored_polygon(PackedVector2Array([c + Vector2(-6, 25), c + Vector2(6, 25), c + Vector2(0, 17)]), LA)


func _mira(c: Vector2) -> void:
	for d in [Vector2(1, 0), Vector2(-1, 0)]:
		draw_line(c + d * 11, c + d * 26, Color(1, 1, 1, 0.65), 2.0, true)
	draw_circle(c, 2.4, Color(1, 1, 1, 0.8), true, -1.0, true)
	if absf(camera.inclinacao) > 1.0:
		_txt(_f1, c + Vector2(38, 7), "%d°" % roundi(camera.inclinacao), 21, FR)


func _minimapa(c: Vector2, r: float) -> void:
	var p := drone.global_position
	var esc := 0.75 # px por metro
	var area := Rect2(-160, -480, 640, 640)
	var pts := PackedVector2Array()
	var uvs := PackedVector2Array()
	var cs := PackedColorArray()
	for i in 40:
		var a := TAU * i / 40.0
		var o := Vector2(cos(a), sin(a)) * r
		pts.append(c + o)
		var m := o.rotated(-drone.rumo) / esc + Vector2(p.x, p.z)
		uvs.append((m - area.position) / area.size)
		cs.append(Color(1, 1, 1, 0.86))
	draw_polygon(pts, cs, uvs, _mapa)
	draw_arc(c, r, 0, TAU, 64, Color(1, 1, 1, 0.45), 2.0, true)
	var marca := func(w: Vector3, cor: Color, t: float) -> void:
		var o := (Vector2(w.x - p.x, w.z - p.z) * esc).rotated(drone.rumo).limit_length(r - 5)
		draw_circle(c + o, t, cor, true, -1.0, true)
	if modo == "corrida" and corrida.atual < corrida.arcos.size():
		if corrida.atual + 1 < corrida.arcos.size():
			marca.call(corrida.arcos[corrida.atual + 1].p, Color(1.0, 0.7, 0.1), 4.0)
		marca.call(corrida.arcos[corrida.atual].p, AZ, 6.0)
	if destino != null:
		marca.call(destino, AZ, 6.0)
	draw_colored_polygon(PackedVector2Array([c + Vector2(0, -10), c + Vector2(7, 8), c + Vector2(0, 4), c + Vector2(-7, 8)]), LA)
	var no := Vector2(0, -1).rotated(drone.rumo) * r
	_txt(_f1, c + no + Vector2(0, 6), "N", 17, LA, HORIZONTAL_ALIGNMENT_CENTER)


func _alertas(s: Vector2) -> void:
	var q: Dictionary = drone.proximo
	for k in q:
		var f: float = q[k]
		if f < 0.12 or (k == "baixo" and drone.pousado):
			continue
		var c := Color(1.0, 0.75, 0.15).lerp(Color(1.0, 0.18, 0.12), f)
		c.a = 0.35 + 0.6 * f
		var m := s * 0.5
		match k:
			"esq": draw_arc(m, 150, PI - 0.38, PI + 0.38, 20, c, 4.0 + 5.0 * f, true)
			"dir": draw_arc(m, 150, -0.38, 0.38, 20, c, 4.0 + 5.0 * f, true)
			"cima", "frente": draw_arc(m, 150, -PI * 0.5 - 0.38, -PI * 0.5 + 0.38, 20, c, 4.0 + 5.0 * f, true)
			"baixo": draw_arc(m, 150, PI * 0.5 - 0.38, PI * 0.5 + 0.38, 20, c, 4.0 + 5.0 * f, true)


func _stick(c: Vector2, lado: String, v: Array, h: String) -> void:
	var o := c
	var p := c
	var on := false
	for k in _dedos:
		var d: Dictionary = _dedos[k]
		if d.t == lado:
			o = d.o
			p = d.o + (d.p - d.o).limit_length(R_STICK)
			on = true
	draw_circle(o, R_STICK, Color(0.02, 0.03, 0.05, 0.22 if on else 0.14), true, -1.0, true)
	draw_arc(o, R_STICK, 0, TAU, 72, Color(1, 1, 1, 0.55 if on else 0.30), 2.0, true)
	if not on:
		_txt(_f1, o + Vector2(0, -R_STICK + 26), v[0], 15, FR, HORIZONTAL_ALIGNMENT_CENTER)
		_txt(_f1, o + Vector2(0, R_STICK - 14), v[1], 15, FR, HORIZONTAL_ALIGNMENT_CENTER)
		_txt(_f1, o + Vector2(-R_STICK + 10, 5), h, 15, FR)
		_txt(_f1, o + Vector2(R_STICK - 10, 5), h, 15, FR, HORIZONTAL_ALIGNMENT_RIGHT)
	draw_circle(p, 38, Color(1, 1, 1, 0.30 if on else 0.16), true, -1.0, true)
	draw_arc(p, 38, 0, TAU, 48, LA if on else Color(1, 1, 1, 0.55), 2.5, true)


func _botao(b: Dictionary) -> void:
	var c: Vector2 = b.p
	var r: float = b.r
	var on: bool = (b.n == "precisao" and Comandos.precisao) or (b.n == "solo" and camera.inclinacao < -80.0)
	draw_circle(c, r, Color(LA, 0.85) if on else Color(0.03, 0.04, 0.06, 0.40), true, -1.0, true)
	draw_arc(c, r, 0, TAU, 48, Color(1, 1, 1, 0.38), 1.6, true)
	var k := BR
	match b.n:
		"pausa":
			draw_rect(Rect2(c + Vector2(-9, -11), Vector2(6, 22)), k)
			draw_rect(Rect2(c + Vector2(3, -11), Vector2(6, 22)), k)
		"camera":
			_txt(_f1, c + Vector2(0, 8), "FPV" if camera.fpv else "3ª", 23, k, HORIZONTAL_ALIGNMENT_CENTER)
		"limpar":
			draw_circle(c, 9, Color(1.0, 0.22, 0.18), true, -1.0, true)
			draw_arc(c, 14, 0, TAU, 32, k, 2.0, true)
		"precisao":
			_txt(_f1, c + Vector2(0, 7), "PRECISÃO", 18, k, HORIZONTAL_ALIGNMENT_CENTER)
		"lente_cima":
			draw_polyline(PackedVector2Array([c + Vector2(-9, 5), c + Vector2(0, -5), c + Vector2(9, 5)]), k, 3.0, true)
		"lente_baixo":
			draw_polyline(PackedVector2Array([c + Vector2(-9, -5), c + Vector2(0, 5), c + Vector2(9, -5)]), k, 3.0, true)
		"solo":
			_txt(_f1, c + Vector2(0, 7), "90°" if not on else "0°", 19, k, HORIZONTAL_ALIGNMENT_CENTER)


static func relogio(t: float) -> String:
	return "%d:%05.2f" % [int(t / 60.0), fmod(t, 60.0)]


func _painel_modo(s: Vector2) -> void:
	if modo == "corrida":
		_txt(_f3, Vector2(s.x * 0.5, 104), relogio(corrida.tempo), 40, BR, HORIZONTAL_ALIGNMENT_CENTER)
		_txt(_f2, Vector2(s.x * 0.5, 126), "Arco %d de %d" % [mini(corrida.atual + 1, corrida.arcos.size()), corrida.arcos.size()] + ("   Recorde " + relogio(recorde) if recorde > 0.0 else ""), 17, FR, HORIZONTAL_ALIGNMENT_CENTER)
		if corrida.atual < corrida.arcos.size():
			var p: Vector3 = corrida.arcos[corrida.atual].p
			_seta(p, AZ, "", corrida.arcos[corrida.atual].r)
	elif modo == "livre":
		_txt(_f1, Vector2(64, 300), "%d/%d travessias" % [passagens, total_passagens], 20, FR)


## Marca um ponto do mundo; quando está fora da tela, vira seta na borda.
func _seta(alvo: Vector3, cor: Color, nome: String, raio := 0.0) -> void:
	var s := size
	var c := s * 0.5
	var d := drone.global_position.distance_to(alvo)
	var atras := camera.is_position_behind(alvo)
	var q := camera.unproject_position(alvo) * (s / Vector2(get_viewport_rect().size))
	var margem := Rect2(Vector2(250, 120), (s - Vector2(500, 300)).maxf(40.0))
	var dh := alvo.y - drone.global_position.y
	var rot := "%d m" % roundi(d) + ("  ▲%d" % roundi(dh) if dh > 1.5 else ("  ▼%d" % roundi(-dh) if dh < -1.5 else ""))
	if nome != "":
		rot = nome + "  " + rot
	if atras or not margem.has_point(q):
		var v := (q - c) * (-1.0 if atras else 1.0)
		if v.length() < 1.0:
			v = Vector2(0, 1)
		var k := minf(margem.size.x * 0.5 / maxf(absf(v.x), 0.01), margem.size.y * 0.5 / maxf(absf(v.y), 0.01))
		var p := margem.get_center() + v * k
		var u := v.normalized()
		var n := u.orthogonal()
		draw_colored_polygon(PackedVector2Array([p + u * 22, p - u * 10 + n * 15, p - u * 3, p - u * 10 - n * 15]), cor)
		# o texto fica do lado de dentro da seta, sem encostar nela
		var meia := _f1.get_string_size(rot, HORIZONTAL_ALIGNMENT_LEFT, -1, 20).x * 0.5
		_txt(_f1, p - Vector2(u.x * (meia + 26.0), u.y * 34.0) + Vector2(0, 7), rot, 20, BR, HORIZONTAL_ALIGNMENT_CENTER)
	elif raio > 0.0:
		# arco da corrida: só a distância, acima do anel, para o centro dourado ficar à vista
		var topo := camera.unproject_position(alvo + Vector3.UP * (raio + 0.2)) * (s / Vector2(get_viewport_rect().size))
		if d > 6.0:
			_txt(_f1, Vector2(q.x, maxf(topo.y - 14.0, 150.0)), rot, 22, BR, HORIZONTAL_ALIGNMENT_CENTER)
	else:
		draw_arc(q, 12, 0, TAU, 32, cor, 3.0, true)
		# enquanto um aviso ocupa o centro, o texto do destino desce para não se misturar com ele
		var junto := _t_aviso > 0.0 and absf(q.y - 20.0 - s.y * 0.28) < 60.0 and absf(q.x - c.x) < 420.0
		_txt(_f1, q + Vector2(0, 40 if junto else -20), rot, 20, BR, HORIZONTAL_ALIGNMENT_CENTER)
