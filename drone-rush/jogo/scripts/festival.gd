class_name Festival
extends Node3D
## Festival Aurora: palco, telões, refletores com feixe, fogos, roda-gigante e público no compasso.

const CORES := [Color(1.0, 0.18, 0.42), Color(0.10, 0.75, 1.0), Color(1.0, 0.62, 0.10), Color(0.55, 0.22, 1.0), Color(0.15, 1.0, 0.55)]

var mundo: Mundo
signal comecou(nome: String)

static var volta := 124.0 / 240.0   ## voltas das animações por segundo: quem caminha pela cidade usa o mesmo relógio

var bpm := 124.0
var musica: AudioStreamPlayer3D
var nome_musica := ""
var _inicio := 0.0
var _base := 0.0              ## batidas já contadas nas músicas anteriores: a dança não dá salto na troca
var _espera := 0.0            ## intervalo entre músicas, com a plateia gritando
var _abrindo := false
var plateia: AudioStreamPlayer3D
var batida := 0.0
var _feixes: Array[Dictionary] = []
var _roda: Node3D
var _gondolas: Array[MeshInstance3D] = []
var _raio := 13.0
var _spots: Array[SpotLight3D] = []
var _frente: Array[SpotLight3D] = []
var _omni: OmniLight3D
var _fogos: Array[GPUParticles3D] = []
var _clarao := 0.0
var _clarao_p := Vector3(0, 60, -380)
var banda: Banda
var _publico: Multidao
var _passeio: Multidao
var _andantes: Andantes
var _t_fogos := 6.0
var _palco := Vector3.ZERO
var _aceso := true


func monta(d: Dictionary) -> void:
	var f: Dictionary = d.festival
	_palco = Mundo.v3(f.palco)
	var t := Mundo.giro(0, _palco)
	mundo.poe("palco", t, Color.WHITE, Color(0.75, 0.05, 0.08)).layers = 3
	mundo.poe("portal", Mundo.giro(0, Mundo.v3(f.portal)))
	for z in [0.56, -0.56]:
		var l := Label3D.new()
		l.text = "FESTIVAL AURORA"
		l.font = load("res://fontes/barlow-condensed-latin-800-normal.woff2")
		l.font_size = 220
		l.pixel_size = 0.0078
		l.outline_size = 0
		l.modulate = Color(3.2, 2.9, 2.6)
		l.position = Mundo.v3(f.portal) + Vector3(0, 7.65, z)
		l.rotation.y = 0.0 if z > 0 else PI
		add_child(l)
	for p in f.torres:
		mundo.poe("torre_som", Mundo.giro(0, Mundo.v3(p)))
	for b in f.barracas:
		mundo.poe("barraca", Mundo.giro(b[3], Vector3(b[0], 0, b[2]))).visibility_range_end = 260.0
	_monta_roda(Mundo.v3(f.roda))
	_monta_luzes(t)
	_monta_gente(d, t)
	_monta_fogos()
	musica = AudioStreamPlayer3D.new()
	musica.bus = "Musica"
	musica.unit_size = 30.0
	musica.max_distance = 420.0
	musica.max_db = 0.0
	musica.attenuation_filter_cutoff_hz = 6500.0
	musica.position = _palco + Vector3(0, 7, 6)
	add_child(musica)
	musica.finished.connect(func(): _espera = 3.2)
	Sons.musicas.mudou_lista.connect(func(l):
		if l == "festival":
			toca_proxima())
	toca_proxima()
	musica.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE
	musica.panning_strength = 0.6
	plateia = Sons.no_espaco(self, "publico", _palco + Vector3(0, 2, 30), 12.0, 130.0, "Ambiente")


## 1 junto ao palco, 0 longe: quanto a banda domina o som.
func presenca(p: Vector3) -> float:
	return smoothstep(230.0, 110.0, p.distance_to(_palco)) * smoothstep(235.0, 190.0, p.x)


func toca_proxima() -> void:
	var q := Sons.musicas.proxima("festival")
	_espera = 0.0
	if q.is_empty() or _abrindo:
		return
	_abrindo = true
	WorkerThreadPool.add_task(func():
		var s := Musicas.abre(q.arq)
		(func():
			_abrindo = false
			if s == null:
				_espera = 1.0
				return
			if s is AudioStreamOggVorbis or s is AudioStreamMP3:
				s.loop = false
			_base = ceilf(batida / 16.0) * 16.0
			bpm = q.bpm
			while bpm > 150.0: # música muito rápida ou lenta: o público acompanha na metade ou no dobro
				bpm *= 0.5
			while bpm < 75.0:
				bpm *= 2.0
			volta = bpm / 240.0
			_inicio = q.inicio
			nome_musica = q.nome
			musica.stream = s
			musica.play()
			comecou.emit(q.nome)).call_deferred())


func _monta_roda(p: Vector3) -> void:
	mundo.poe("roda_base", Mundo.giro(0, p))
	var r := mundo.peca("roda_gigante")
	_raio = r.dados.pontos.raio
	_roda = Node3D.new()
	_roda.position = p + Vector3(0, 15.0, 0)
	add_child(_roda)
	var m := MeshInstance3D.new()
	m.mesh = r.malha
	_roda.add_child(m)
	var n: int = r.dados.pontos.gondolas
	for i in n:
		var g := MeshInstance3D.new()
		g.mesh = mundo.peca("gondola").malha
		g.set_instance_shader_parameter("cor_tinta", CORES[i % 5])
		add_child(g)
		_gondolas.append(g)


static func _cone(comp: float, r0: float, r1: float) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n := 20
	for i in n:
		var a0 := TAU * i / n
		var a1 := TAU * (i + 1) / n
		var q := [[a0, 0.0], [a1, 0.0], [a1, 1.0], [a0, 0.0], [a1, 1.0], [a0, 1.0]]
		for v in q:
			var r := lerpf(r0, r1, v[1])
			st.set_normal(Vector3(cos(v[0]), sin(v[0]), 0.0))
			st.set_uv(Vector2(v[0] / TAU, v[1]))
			st.add_vertex(Vector3(cos(v[0]) * r, sin(v[0]) * r, -comp * v[1]))
	return st.commit()


func _monta_luzes(t: Transform3D) -> void:
	var pt: Dictionary = mundo.peca("palco").dados.pontos
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/feixe.gdshader")
	mat.set_shader_parameter("t_ruido", Materiais.tex("ruido"))
	var cone := _cone(46.0, 0.14, 2.6)
	cone.surface_set_material(0, mat)
	var fino := _cone(70.0, 0.05, 0.9)
	fino.surface_set_material(0, mat)
	var corpo: Mesh = mundo.peca("refletor").malha
	var i := 0
	for grupo in ["refletores", "laterais", "piso"]:
		for p in pt[grupo]:
			var n := Node3D.new()
			n.position = t * Mundo.v3(p)
			add_child(n)
			var c := MeshInstance3D.new()
			c.mesh = corpo
			n.add_child(c)
			var b := MeshInstance3D.new()
			b.mesh = fino if grupo == "laterais" else cone
			b.position.z = -0.24
			b.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			if grupo == "refletores" and i >= 18:  # a última fileira só ilumina: seus feixes ficavam escondidos no fundo do palco
				b.queue_free()
				i += 1
				continue
			n.add_child(b)
			_feixes.append({no = n, feixe = b, grupo = grupo, i = i, x = float(p[0])})
			i += 1
	# luzes reais: banho do palco e varredura do público
	for k in 3: # luz branca de frente, só na banda e no palco: o rosto e o instrumento aparecem
		var s := SpotLight3D.new()
		s.position = t * Vector3([-9.0, 9.0, 0.0][k], [9.5, 9.5, 13.0][k], [18.0, 18.0, -6.5][k])
		s.spot_range = 34.0
		s.spot_angle = 26.0 if k < 2 else 48.0
		s.spot_angle_attenuation = 0.7
		s.light_color = Color(1.0, 0.90, 0.78) if k < 2 else Color(0.62, 0.72, 1.0)
		s.light_specular = 0.7
		s.light_cull_mask = 2
		add_child(s)
		s.look_at(t * Vector3([1.5, -1.5, 0.0][k], 2.4, [1.0, 1.0, 1.5][k]), Vector3.UP)
		_frente.append(s)
	for k in 5:
		var s := SpotLight3D.new()
		s.light_cull_mask = 1 if k > 2 else 2
		s.position = t * Vector3([-11.0, 0.0, 11.0, -13.0, 13.0][k], 13.2, 7.0)
		s.spot_range = 62.0 if k > 2 else 24.0
		s.spot_angle = 24.0 if k > 2 else 38.0
		s.spot_angle_attenuation = 1.4
		s.shadow_enabled = false
		add_child(s)
		_spots.append(s)
	_omni = OmniLight3D.new()
	_omni.position = t * Vector3(0, 7.5, 9.0)
	_omni.omni_range = 46.0
	_omni.omni_attenuation = 1.2
	add_child(_omni)


func _monta_gente(d: Dictionary, t: Transform3D) -> void:
	_publico = _multidao(_repertorio(d.gente), 5)
	_passeio = _multidao(d.passeio, 9, true)
	_andantes = Andantes.new()
	add_child(_andantes)
	_andantes.monta(d.caminhos, 3)
	banda = Banda.new()
	add_child(banda)
	var pt: Dictionary = mundo.peca("palco").dados.pontos
	banda.monta(mundo, t, pt.artistas)
	for e in pt.equipamento:
		var m := mundo.poe("inst_" + e[0], t * Transform3D(Basis(Vector3.UP, e[4]), Vector3(e[1], e[2], e[3])))
		m.layers = 3
		m.visibility_range_end = 100.0
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## O mapa diz onde cada pessoa está e do que ela gosta; aqui cada uma ganha um repertório que muda ao longo da música.
## [animação, x, z, giro, escala]
func _repertorio(gente: Array) -> Array:
	var r := RandomNumberGenerator.new()
	r.seed = 41
	var l := gente.map(func(g): return (g as Array).duplicate())
	var casa := {}
	for i in l.size():
		casa[Vector2i(roundi(l[i][1] / 0.62), roundi(l[i][2] / 0.62))] = i
	var usado := {}
	for i in l.size():
		var g: Array = l[i]
		if usado.has(i):
			continue
		var frente: bool = g[2] < -300.0
		# duplas conversando, mais no meio e no fundo
		if r.randf() < (0.035 if frente else 0.11):
			for v in [Vector2i(1, 0), Vector2i(0, 1), Vector2i(1, 1), Vector2i(-1, 1)]:
				var j: int = casa.get(Vector2i(roundi(g[1] / 0.62), roundi(g[2] / 0.62)) + v, -1)
				if j < 0 or usado.has(j):
					continue
				var o: Array = l[j]
				# os dois ficam meio de lado: um para o outro, sem dar as costas ao palco
				var a := atan2(o[1] - g[1], o[2] - g[2])
				g[3] = a + clampf(angle_difference(a, g[3]), -0.45, 0.45)
				o[3] = a + PI + clampf(angle_difference(a + PI, o[3]), -0.45, 0.45)
				g[0] = Pessoa.PAPO
				o[0] = Pessoa.PAPO
				usado[i] = true
				usado[j] = true
				break
			if usado.has(i):
				continue
		var s := r.randf()
		match int(g[0]):
			Pessoa.CELULAR: g[0] = Pessoa.CELULAR if s < 0.40 else (Pessoa.LANTERNA if s < 0.62 else Pessoa.FILMA)
			Pessoa.SALTO, Pessoa.PUNHO:
				g[0] = Pessoa.AGITA if s < 0.62 else (Pessoa.TORCE if s < 0.86 else g[0])
			Pessoa.PALMAS: g[0] = Pessoa.EMBALA if s < 0.6 else (Pessoa.TORCE if s < 0.85 else g[0])
			Pessoa.BALANCO: g[0] = Pessoa.EMBALA if s < 0.55 else (Pessoa.LANTERNA if s < 0.68 else (Pessoa.OLHA if s < 0.88 else g[0]))
			Pessoa.DANCA: g[0] = Pessoa.EMBALA if s < 0.5 else (Pessoa.OLHA if s < 0.7 else g[0])
			_: g[0] = Pessoa.OLHA if s < 0.7 else g[0]
	return l


func _multidao(lista: Array, semente: int, sombra := false) -> Multidao:
	var r := RandomNumberGenerator.new()
	r.seed = semente
	var l := []
	for g in lista:
		var a := int(g[0])
		# pulo, palmas e punho seguem a batida; os outros movimentos ficam soltos
		var f := (r.randi() % 4) * 0.25 + r.randf_range(0.0, 0.035) if a <= Pessoa.PUNHO or a >= Pessoa.AGITA else r.randf()
		l.append({t = Pessoa.PUBLICO[r.randi() % 10], x = Transform3D(Basis(Vector3.UP, g[3]).scaled(Vector3.ONE * g[4]), Vector3(g[1], 0.0, g[2])), a = a, f = f})
	var m := Multidao.new()
	add_child(m)
	m.monta(l, semente, sombra)
	return m


func _monta_fogos() -> void:
	var q := QuadMesh.new()
	q.size = Vector2(0.55, 0.55)
	var g := GradientTexture2D.new()
	g.fill = GradientTexture2D.FILL_RADIAL
	g.fill_from = Vector2(0.5, 0.5)
	g.fill_to = Vector2(1.0, 0.5)
	g.gradient = Gradient.new()
	g.gradient.colors = PackedColorArray([Color.WHITE, Color(1, 1, 1, 0.25), Color(1, 1, 1, 0)])
	g.gradient.offsets = PackedFloat32Array([0.0, 0.25, 1.0])
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.albedo_texture = g
	m.vertex_color_use_as_albedo = true
	m.disable_fog = true
	q.material = m
	for i in 6:
		var p := GPUParticles3D.new()
		p.amount = 240
		p.lifetime = 2.6
		p.one_shot = true
		p.emitting = false
		p.explosiveness = 0.97
		p.draw_pass_1 = q
		p.visibility_aabb = AABB(Vector3(-40, -40, -40), Vector3(80, 80, 80))
		var pm := ParticleProcessMaterial.new()
		pm.direction = Vector3.UP
		pm.spread = 180.0
		pm.initial_velocity_min = 15.0
		pm.initial_velocity_max = 21.0
		pm.damping_min = 7.0
		pm.damping_max = 9.5
		pm.gravity = Vector3(0, -4.2, 0)
		pm.scale_min = 0.6
		pm.scale_max = 1.25
		p.process_material = pm
		add_child(p)
		_fogos.append(p)


## Queima muda, só para o aparelho preparar o desenho das faíscas durante o carregamento.
func aquece() -> void:
	for p in _fogos:
		p.position = _palco + Vector3(randf_range(-30, 30), 40, -30)
		p.restart()
		p.emitting = true
	_clarao = 1.0
	_t_fogos = 8.0


## Dispara uma queima; usada também nas capturas.
func solta_fogos(n := 3) -> void:
	for i in n:
		var p := _fogos.pop_front() as GPUParticles3D
		_fogos.append(p)
		var c: Color = CORES[randi() % 5].lerp(Color(1.0, 0.85, 0.5), randf() * 0.5)
		var gr := GradientTexture1D.new()
		gr.gradient = Gradient.new()
		gr.gradient.colors = PackedColorArray([Color(4.0, 3.8, 3.2), Color(c.r * 3.4, c.g * 3.4, c.b * 3.4), Color(c.r * 1.4, c.g * 1.2, c.b * 1.2, 0.8), Color(c.r * 0.4, c.g * 0.2, c.b * 0.2, 0.0)])
		gr.gradient.offsets = PackedFloat32Array([0.0, 0.12, 0.62, 1.0])
		(p.process_material as ParticleProcessMaterial).color_ramp = gr
		p.position = _palco + Vector3(randf_range(-46, 46), randf_range(38, 58), randf_range(-48, -20))
		get_tree().create_timer(i * randf_range(0.18, 0.5)).timeout.connect(func():
			p.restart()
			p.emitting = true
			_clarao = 2.2
			_clarao_p = p.position
			RenderingServer.global_shader_parameter_set("g_clarao_cor", Vector4(c.r, c.g, c.b, 1.0))
			var a := AudioStreamPlayer3D.new()
			a.stream = Sons.fluxo("fogos")
			a.unit_size = 40.0
			a.max_distance = 600.0
			a.bus = "Efeitos"
			a.pitch_scale = randf_range(0.85, 1.15)
			p.add_child(a)
			a.play()
			a.finished.connect(a.queue_free))


func aplica_qualidade() -> void:
	for m in [_publico, _passeio]:
		m.qualidade(Config.nivel_cena())


func atualiza(cam: Vector3, dt: float, noite: float) -> void:
	if musica.playing:
		var pos := musica.get_playback_position() + AudioServer.get_time_since_last_mix()
		batida = _base + (pos - _inicio) * bpm / 60.0
	else:
		batida += dt * bpm / 60.0
		if _espera > 0.0:
			_espera -= dt
			if _espera <= 0.0:
				toca_proxima()
	plateia.volume_linear = move_toward(plateia.volume_linear, 1.0 if _espera > 0.0 else 0.62, dt * 0.8)
	RenderingServer.global_shader_parameter_set("g_batida", batida)
	var perto := cam.distance_to(_palco) < 330.0 and cam.x < 235.0 # dentro do Distrito Neon, o show é só som ao longe
	if perto != _aceso:
		_aceso = perto
		for f in _feixes:
			f.feixe.visible = perto
	var ang := batida * 0.012
	_roda.rotation.z = ang
	for i in _gondolas.size():
		var a := ang + TAU * i / _gondolas.size()
		_gondolas[i].position = _roda.position + Vector3(cos(a) * _raio, sin(a) * _raio, 0.0)
		_gondolas[i].rotation.z = sin(batida * 0.35 + i) * 0.05
	_clarao = maxf(0.0, _clarao - dt * 2.8)
	RenderingServer.global_shader_parameter_set("g_clarao", Vector4(_clarao_p.x, _clarao_p.y, _clarao_p.z, _clarao))
	_passeio.atualiza(cam)
	_andantes.atualiza(cam, dt, volta)
	_publico.visible = perto and cam.distance_to(_palco) < 260.0
	banda.visible = perto
	if not perto:
		return
	_publico.atualiza(cam)
	banda.atualiza(cam, batida)
	var parte := int(batida / 32.0) % 4
	var pulso := exp(-fposmod(batida, 1.0) * 3.0)
	var forca := lerpf(0.25, 1.0, noite)
	for f in _feixes:
		var no: Node3D = f.no
		var i: int = f.i
		var lado := signf(f.x) if absf(f.x) > 0.1 else 1.0
		var b := batida * 0.25
		var az := 0.0
		var el := 0.0
		match f.grupo:
			"refletores":
				az = [sin(b * PI * 0.5 + i * 0.35) * 0.75, lado * (0.35 + 0.3 * sin(b * PI)), sin(b * PI * 0.25) * 0.9, (i % 9 - 4) * 0.17 + sin(b * PI) * 0.12][parte]
				el = [-0.50 + 0.30 * cos(b * PI * 0.5 + i * 0.35), -0.55 - 0.25 * sin(b * PI * 0.5), -0.25 + 0.35 * sin(b * PI * 0.5 + i), -0.42 + 0.2 * cos(b * PI)][parte]
			"laterais":
				az = -lado * (0.35 + 0.35 * sin(b * PI * 0.5 + i))
				el = 0.12 + 0.22 * sin(b * PI + i * 1.3)
			"piso":
				az = (f.x * 0.055) + 0.35 * sin(b * PI * 0.5 + i * 0.7)
				el = 0.95 + 0.25 * cos(b * PI * 0.5 + i * 0.5)
		# -Z do refletor aponta para o público (+Z do mundo)
		no.rotation = Vector3(el, PI + az, 0.0)
		var c: Color = CORES[(int(batida / 16.0) + (i % 2)) % 5]
		var br := 0.27 if f.grupo != "laterais" else 0.60
		if parte == 3 and f.grupo == "refletores":
			br *= 0.25 + pulso * 1.2
		c.a = br * forca
		f.feixe.set_instance_shader_parameter("cor", Vector4(c.r, c.g, c.b, c.a))
	for k in _spots.size():
		var s := _spots[k]
		s.light_color = CORES[(int(batida / 16.0) + k) % 5]
		s.light_energy = (7.0 if k < 3 else 16.0) * forca * (0.65 + 0.35 * pulso)
		var alvo := _palco + (Vector3(s.position.x * 0.5, 2.0, -1.0) if k < 3 else Vector3(sin(batida * 0.2 + k * 2.0) * 22.0, 1.0, 34.0 + 12.0 * cos(batida * 0.15 + k)))
		s.look_at(alvo, Vector3.UP)
	for k in 3:
		_frente[k].light_energy = (19.0 if k < 2 else 14.0) * forca
	_omni.light_color = CORES[int(batida / 16.0) % 5].lerp(Color(1.0, 0.78, 0.66), 0.72)
	_omni.light_energy = (2.4 + 1.1 * pulso) * forca
	_t_fogos -= dt
	if _t_fogos <= 0.0 and noite > 0.6:
		_t_fogos = randf_range(9.0, 17.0)
		solta_fogos(randi_range(2, 5))
