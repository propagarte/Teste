class_name Interface
extends Control
## Menus: abertura, hangar, ajustes, mapa, pausa e resultado. Funciona com dedo, controle e teclado.

signal pediu(acao: String, dado)

const LA := Color(1.0, 0.52, 0.16)
const TXT := Color(0.96, 0.97, 0.98)
const FRA := Color(0.96, 0.97, 0.98, 0.62)
const FUNDO := Color(0.035, 0.042, 0.058, 0.90)
const NOMES_COR := ["Laranja", "Azul", "Rosa", "Violeta", "Verde", "Amarelo"]

var atual := ""
var lugares: Array = []
var _f_t: Font
var _f_b: Font
var _f_n: Font
var _telas := {}
var _barra: ProgressBar
var _carga: Label
var _pilha: Array[String] = []
var _aba := 0
var _grupo := {}
var _atualizar: Array[Callable] = []
var _teste: Control
var medidas := {}      ## região -> somas de fluidez, preenchidas durante o voo


func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	process_mode = Node.PROCESS_MODE_ALWAYS
	_f_t = load("res://fontes/barlow-condensed-latin-800-normal.woff2")
	_f_b = load("res://fontes/barlow-condensed-latin-700-normal.woff2")
	_f_n = load("res://fontes/barlow-latin-500-normal.woff2")
	theme = _tema()
	_telas.carga = _tela_carga()
	_mostra("carga")


func _caixa(c: Color, raio := 10, borda := 0, cb := Color.TRANSPARENT, mx := 20.0, my := 10.0) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = c
	s.set_corner_radius_all(raio)
	s.set_border_width_all(borda)
	s.border_color = cb
	s.content_margin_left = mx
	s.content_margin_right = mx
	s.content_margin_top = my
	s.content_margin_bottom = my
	return s


func _tema() -> Theme:
	var t := Theme.new()
	t.default_font = _f_n
	t.default_font_size = 22
	t.set_color("font_color", "Label", TXT)
	t.set_font("font", "Button", _f_b)
	t.set_font_size("font_size", "Button", 26)
	for e in ["font_color", "font_focus_color", "font_hover_color", "font_pressed_color", "font_hover_pressed_color"]:
		t.set_color(e, "Button", TXT)
	t.set_color("font_pressed_color", "Button", Color(0.10, 0.05, 0.01))
	t.set_color("font_hover_pressed_color", "Button", Color(0.10, 0.05, 0.01))
	t.set_stylebox("normal", "Button", _caixa(Color(1, 1, 1, 0.09)))
	t.set_stylebox("hover", "Button", _caixa(Color(1, 1, 1, 0.16)))
	t.set_stylebox("pressed", "Button", _caixa(LA))
	t.set_stylebox("hover_pressed", "Button", _caixa(LA))
	t.set_stylebox("disabled", "Button", _caixa(Color(1, 1, 1, 0.04)))
	t.set_color("font_disabled_color", "Button", Color(1, 1, 1, 0.38))
	t.set_stylebox("focus", "Button", _caixa(Color.TRANSPARENT, 10, 3, TXT))
	var trilho := _caixa(Color(1, 1, 1, 0.18), 5, 0, Color.TRANSPARENT, 0, 5)
	t.set_stylebox("slider", "HSlider", trilho)
	t.set_stylebox("grabber_area", "HSlider", _caixa(LA, 5, 0, Color.TRANSPARENT, 0, 5))
	t.set_stylebox("grabber_area_highlight", "HSlider", _caixa(LA, 5, 0, Color.TRANSPARENT, 0, 5))
	var im := Image.create_empty(40, 40, false, Image.FORMAT_RGBA8)
	for y in 40:
		for x in 40:
			var d := Vector2(x - 19.5, y - 19.5).length()
			im.set_pixel(x, y, Color(1, 1, 1, clampf(18.5 - d, 0.0, 1.0)))
	var g := ImageTexture.create_from_image(im)
	for n in ["grabber", "grabber_highlight", "grabber_disabled"]:
		t.set_icon(n, "HSlider", g)
	t.set_stylebox("background", "ProgressBar", _caixa(Color(1, 1, 1, 0.14), 3, 0, Color.TRANSPARENT, 0, 0))
	t.set_stylebox("fill", "ProgressBar", _caixa(LA, 3, 0, Color.TRANSPARENT, 0, 0))
	return t


# ------------------------------------------------------------------ peças

func _rot(t: String, tam := 22, c := TXT, f: Font = null) -> Label:
	var l := Label.new()
	l.text = t
	l.add_theme_font_size_override("font_size", tam)
	l.add_theme_color_override("font_color", c)
	if f:
		l.add_theme_font_override("font", f)
	return l


func _bt(t: String, cb: Callable, tam := 26, alto := 56.0) -> Button:
	var b := Button.new()
	b.text = t
	b.custom_minimum_size.y = alto
	b.add_theme_font_size_override("font_size", tam)
	b.pressed.connect(func():
		Sons.toca("toque", 1.0, 0.6)
		cb.call())
	return b


func _principal(b: Button, c := LA) -> Button:
	b.add_theme_stylebox_override("normal", _caixa(c))
	b.add_theme_stylebox_override("hover", _caixa(c.lightened(0.15)))
	for e in ["font_color", "font_focus_color", "font_hover_color"]:
		b.add_theme_color_override(e, Color(0.10, 0.05, 0.01))
	return b


func _linha(sep := 12) -> HBoxContainer:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", sep)
	return h


func _coluna(sep := 12) -> VBoxContainer:
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", sep)
	return v


## Escolha em segmentos: todas as opções à vista, a atual em laranja.
func _opcoes(titulo: String, nomes: Array, chave: String, valores := []) -> Control:
	var v := _coluna(8)
	v.add_child(_rot(titulo, 19, FRA))
	var h := _linha(8)
	var gr := ButtonGroup.new()
	for i in nomes.size():
		var val = i if valores.is_empty() else valores[i]
		var b := _bt(nomes[i], func(): Config.muda(chave, val), 22, 48)
		b.toggle_mode = true
		b.button_group = gr
		b.size_flags_horizontal = SIZE_EXPAND_FILL
		h.add_child(b)
		_atualizar.append(func(): b.set_pressed_no_signal(Config.d[chave] == val))
	v.add_child(h)
	return v


func _nivel(titulo: String, chave: String, a: float, z: float, fmt: Callable) -> Control:
	var v := _coluna(4)
	var h := _linha()
	var n := _rot(titulo, 19, FRA)
	n.size_flags_horizontal = SIZE_EXPAND_FILL
	var q := _rot("", 19, TXT, _f_b)
	h.add_child(n)
	h.add_child(q)
	v.add_child(h)
	var s := HSlider.new()
	s.min_value = a
	s.max_value = z
	s.step = 0.01
	s.custom_minimum_size.y = 44
	s.value_changed.connect(func(x):
		q.text = fmt.call(x)
		Config.muda(chave, x))
	v.add_child(s)
	_atualizar.append(func():
		s.set_value_no_signal(Config.d[chave])
		q.text = fmt.call(Config.d[chave]))
	return v


func _sombra_esq(larg: float) -> TextureRect:
	var g := Gradient.new()
	g.colors = PackedColorArray([Color(0.02, 0.025, 0.04, 0.88), Color(0.02, 0.025, 0.04, 0.62), Color(0.02, 0.025, 0.04, 0.0)])
	g.offsets = PackedFloat32Array([0.0, 0.55, 1.0])
	var t := GradientTexture2D.new()
	t.gradient = g
	t.width = 256
	t.height = 4
	var r := TextureRect.new()
	r.texture = t
	r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	r.stretch_mode = TextureRect.STRETCH_SCALE
	r.set_anchors_and_offsets_preset(PRESET_LEFT_WIDE)
	r.offset_right = larg
	r.mouse_filter = MOUSE_FILTER_IGNORE
	return r


func _tela() -> Control:
	var c := Control.new()
	c.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	c.mouse_filter = MOUSE_FILTER_IGNORE
	c.visible = false
	add_child(c)
	return c


func _painel(pai: Control, larg: float, alto: float) -> VBoxContainer:
	var cc := CenterContainer.new()
	cc.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	pai.add_child(cc)
	var p := PanelContainer.new()
	p.custom_minimum_size = Vector2(larg, alto)
	p.add_theme_stylebox_override("panel", _caixa(FUNDO, 18, 0, Color.TRANSPARENT, 40, 30))
	cc.add_child(p)
	var v := _coluna(16)
	p.add_child(v)
	return v


# ------------------------------------------------------------------ telas

func _tela_carga() -> Control:
	var c := _tela()
	var f := ColorRect.new()
	f.color = Color(0.03, 0.035, 0.05)
	f.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	c.add_child(f)
	var v := _coluna(14)
	v.position = Vector2(96, 470)
	v.custom_minimum_size.x = 620
	c.add_child(v)
	v.add_child(_rot("DRONE RUSH", 88, TXT, _f_t))
	_carga = _rot("Abrindo a vila", 22, FRA)
	v.add_child(_carga)
	_barra = ProgressBar.new()
	_barra.max_value = 1.0
	_barra.show_percentage = false
	_barra.custom_minimum_size.y = 6
	v.add_child(_barra)
	return c


func progresso(x: float, t: String) -> void:
	_barra.value = x
	_carga.text = t


## Mantém a abertura por cima enquanto os primeiros quadros 3D são preparados; depois ela se desfaz.
func segura_carga() -> void:
	_telas.carga.visible = true
	_telas.carga.move_to_front()


func solta_carga() -> void:
	var t := create_tween()
	t.tween_property(_telas.carga, "modulate:a", 0.0, 0.5)
	t.tween_callback(func():
		_telas.carga.visible = false
		_telas.carga.modulate.a = 1.0)


## Chamada quando o mundo já existe: cria as demais telas.
func prepara() -> void:
	_telas.menu = _tela_menu()
	_telas.hangar = _tela_hangar()
	_telas.pistas = _tela_pistas()
	_telas.moedas = _tela_partidas("moedas")
	_telas.batalha = _tela_partidas("batalha")
	_telas.junto = _tela_junto()
	_telas.sala = _tela_sala()
	_telas.ajustes = _tela_ajustes()
	_telas.relatorio = _tela_relatorio()
	_telas.musicas = _tela_musicas()
	_telas.mapa = _tela_mapa()
	_telas.pausa = _tela_pausa()
	_telas.fim = _tela_fim()
	Config.mudou.connect(_sincroniza)
	_sincroniza()
	Rede.mudou.connect(func():
		if Rede.estado == "sala" and not Rede.em_jogo and atual == "junto": # entrou: vai direto para a sala
			_mostra("sala")
		elif atual == "fim" and _refaz_fim.is_valid():
			_refaz_fim.call())


func _sincroniza() -> void:
	for f in _atualizar:
		f.call()


func _tela_menu() -> Control:
	var c := _tela()
	c.add_child(_sombra_esq(900))
	var v := _coluna(10)
	v.position = Vector2(96, 84)
	v.custom_minimum_size.x = 430
	c.add_child(v)
	v.add_child(_rot("DRONE RUSH", 96, TXT, _f_t))
	var s := _rot("Vila do Sol, Festival Aurora, Distrito Neon, Vale dos Trilhos e Porto Azul", 23, FRA)
	v.add_child(s)
	var e := Control.new()
	e.custom_minimum_size.y = 22
	v.add_child(e)
	var a := _principal(_bt("Voo livre", func(): pediu.emit("modo", "livre"), 34, 74))
	a.alignment = HORIZONTAL_ALIGNMENT_LEFT
	v.add_child(a)
	for par in [[["Corrida", func(): abre("pistas")], ["Treinamento", func(): pediu.emit("modo", "treino")]], [["Moedas", func(): abre("moedas")], ["Battle Royale", func(): abre("batalha")]]]:
		var lp := _linha(10)
		for q in par:
			var b := _bt(q[0], q[1], 29, 66)
			b.alignment = HORIZONTAL_ALIGNMENT_LEFT
			b.size_flags_horizontal = SIZE_EXPAND_FILL
			b.size_flags_stretch_ratio = 1.0
			b.custom_minimum_size.x = 210
			lp.add_child(b)
		v.add_child(lp)
	var h := _linha(10)
	for q in [["Jogar junto", "junto"], ["Hangar", "hangar"], ["Ajustes", "ajustes"]]:
		var b := _bt(q[0], func(): abre(q[1]), 26, 58)
		b.size_flags_horizontal = SIZE_EXPAND_FILL
		h.add_child(b)
	v.add_child(h)
	var r := _rot("", 20, FRA)
	v.add_child(r)
	_atualizar.append(func():
		r.text = "Primeira vez? Comece pelo treinamento." if not Config.d.treino_feito else "")
	return c


func _tela_pistas() -> Control:
	var c := _tela()
	c.add_child(_sombra_esq(1240))
	var v := _coluna(18)
	v.position = Vector2(96, 84)
	c.add_child(v)
	v.add_child(_rot("Corrida", 72, TXT, _f_t))
	v.add_child(_rot("14 arcos contra o relógio. Seu melhor tempo vira um fantasma.", 21, FRA))
	var g := _grade(v)
	for i in Corrida.PISTAS.size():
		var q: Dictionary = Corrida.PISTAS[i]
		var r := _regiao(g, _bt(q.nome, func(): pediu.emit("correr", i), 34, 74), i == 0)
		_atualizar.append(func():
			var x = Config.d.recordes.get(q.id)
			r.text = "%s\nRecorde %s" % [q.sobre, Hud.relogio(x.tempo)] if x else "%s\nAinda sem recorde" % q.sobre)
	_volta_menu(v)
	return c


## Regiões em duas colunas: cabem todas na tela, com folga para as próximas.
func _grade(v: VBoxContainer) -> GridContainer:
	var g := GridContainer.new()
	g.columns = 2
	g.add_theme_constant_override("h_separation", 20)
	g.add_theme_constant_override("v_separation", 14)
	v.add_child(g)
	return g


func _regiao(g: GridContainer, b: Button, primeira: bool) -> Label:
	var q := _coluna(6)
	b.custom_minimum_size.x = 396
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	if primeira:
		_principal(b)
	q.add_child(b)
	var r := _rot("", 19, FRA)
	r.custom_minimum_size.x = 396
	r.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	q.add_child(r)
	g.add_child(q)
	return r


func _volta_menu(v: VBoxContainer) -> void:
	var b := _bt("Voltar", volta, 24, 56)
	b.custom_minimum_size.x = 220
	b.size_flags_horizontal = SIZE_SHRINK_BEGIN
	v.add_child(b)


## Escolha da região para as partidas contra os sete pilotos virtuais.
func _tela_partidas(tipo: String) -> Control:
	var c := _tela()
	c.add_child(_sombra_esq(1240))
	var v := _coluna(12)
	v.position = Vector2(96, 40)
	c.add_child(v)
	v.add_child(_rot("Moedas" if tipo == "moedas" else "Battle Royale", 66, TXT, _f_t))
	var t := _rot("90 segundos contra sete pilotos. Cada moeda volta depois de 7 segundos; vence quem juntar mais." if tipo == "moedas"
		else "Oito drones num anel que encolhe. Quatro acertos derrubam um rival e as cargas verdes devolvem energia.", 20, FRA)
	t.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	t.custom_minimum_size.x = 812
	v.add_child(t)
	var g := _grade(v)
	for i in Partida.lista().size():
		var q: Dictionary = Partida.lista()[i]
		var r := _regiao(g, _bt(q.nome, func(): pediu.emit(tipo, i), 30, 60), i == 0)
		_atualizar.append(func():
			var x := int(Config.d.partidas.get("%s:%s" % [tipo, q.nome], 0))
			var e := "Ainda sem recorde" if tipo == "moedas" else "Ainda sem vitória"
			if x > 0:
				e = "Seu melhor: %d moedas" % x if tipo == "moedas" else ("1 vitória" if x == 1 else "%d vitórias" % x)
			r.text = "%s\n%s" % [q.sobre, e])
	_volta_menu(v)
	return c


# ------------------------------------------------------------------ jogar junto

func _campo(larg: float, dica: String, maximo: int, teclado := LineEdit.KEYBOARD_TYPE_DEFAULT) -> LineEdit:
	var e := LineEdit.new()
	e.custom_minimum_size = Vector2(larg, 58)
	e.placeholder_text = dica
	e.max_length = maximo
	e.virtual_keyboard_type = teclado
	e.context_menu_enabled = false
	e.add_theme_font_override("font", _f_b)
	e.add_theme_font_size_override("font_size", 26)
	e.add_theme_stylebox_override("normal", _caixa(Color(1, 1, 1, 0.10), 10, 0, Color.TRANSPARENT, 18, 8))
	e.add_theme_stylebox_override("focus", _caixa(Color(1, 1, 1, 0.06), 10, 3, LA, 18, 8))
	return e


## Procurar, abrir ou entrar numa sala. Duas formas de se achar: a mesma rede Wi-Fi, ou um celular ligado direto no outro.
func _tela_junto() -> Control:
	var c := _tela()
	var v := _painel(c, 1240, 640)
	var topo := _linha(14)
	var t := _rot("Jogar junto", 44, TXT, _f_t)
	t.size_flags_horizontal = SIZE_EXPAND_FILL
	topo.add_child(t)
	topo.add_child(_rot("Seu nome", 20, FRA))
	var nome := _campo(230, "Piloto", 14)
	nome.text_changed.connect(func(x: String):
		Config.d.nome = Rede.limpa_nome(x))
	nome.text_submitted.connect(func(_x): nome.release_focus())
	nome.focus_exited.connect(func(): Config.salva())
	topo.add_child(nome)
	topo.add_child(_principal(_bt("Voltar", volta, 24, 52), TXT))
	v.add_child(topo)
	var q := _duas()
	v.add_child(q[0])
	# mesma rede
	q[1].add_child(_rot("No mesmo Wi-Fi", 28, TXT, _f_b))
	q[1].add_child(_nota("Todos na mesma rede, ou ligados no ponto de acesso de um dos celulares."))
	q[1].add_child(_principal(_bt("Criar sala", func(): pediu.emit("criar_sala", false), 28, 62)))
	var procura := _rot("Procurando salas…", 19, FRA)
	q[1].add_child(procura)
	var lista := _coluna(8)
	q[1].add_child(lista)
	# um celular no outro
	q[2].add_child(_rot("Sem rede: um celular no outro", 28, TXT, _f_b))
	q[2].add_child(_nota("Deixe o Wi-Fi ligado nos dois celulares, mesmo sem estar em rede nenhuma, e fiquem perto um do outro."))
	var cd := _bt("Criar sala direta", func(): pediu.emit("criar_sala", true), 28, 62)
	q[2].add_child(cd)
	q[2].add_child(_rot("Entrar com o código que aparece no outro celular", 19, FRA))
	var lc := _linha(10)
	var cod := _campo(230, "0000", 15, LineEdit.KEYBOARD_TYPE_NUMBER_DECIMAL)
	lc.add_child(cod)
	var ir := _bt("Entrar", func():
		cod.release_focus()
		pediu.emit("codigo_sala", cod.text), 26, 58)
	ir.custom_minimum_size.x = 150
	lc.add_child(ir)
	cod.text_submitted.connect(func(_x): ir.pressed.emit())
	q[2].add_child(lc)
	var aviso := _rot("", 21, LA)
	aviso.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	aviso.custom_minimum_size = Vector2(1100, 56)
	aviso.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	aviso.size_flags_vertical = SIZE_EXPAND_FILL
	v.add_child(aviso)
	var ver := func():
		if not c.visible:
			return
		aviso.text = Rede.recado
		cd.disabled = not WifiDireto.existe()
		var ocupado: bool = Rede.estado in ["abrindo", "ligando"]
		ir.disabled = ocupado
		for x in lista.get_children():
			lista.remove_child(x)
			x.queue_free()
		procura.text = "Procurando salas…" if Rede.salas.is_empty() else "Toque para entrar"
		for e in Rede.salas.keys().slice(0, 3):
			var s: Dictionary = Rede.salas[e]
			var b := _bt("Sala de %s     %s     %d de %d     %s" % [s.nome, Rede.NOMES_MODO[s.modo], s.n, Rede.MAXIMO, s.codigo], func(): pediu.emit("entrar_sala", e), 22, 54)
			b.alignment = HORIZONTAL_ALIGNMENT_LEFT
			b.clip_text = true
			b.disabled = ocupado
			lista.add_child(b)
	c.visibility_changed.connect(func():
		if c.visible:
			var r: String = Rede.recado
			Rede.procura(true)
			Rede.recado = r
			nome.text = Rede.meu_nome()
			ver.call()
		else:
			Rede.procura(false)
			if Rede.estado in ["abrindo", "ligando"]:
				Rede.sai())
	Rede.mudou.connect(ver)
	return c


func _nota(t: String) -> Label:
	var l := _rot(t, 18, FRA)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size = Vector2(480, 50)
	return l


## Quem está na sala e, para o dono, o que jogar.
func _tela_sala() -> Control:
	var c := _tela()
	var v := _painel(c, 1240, 640)
	var topo := _linha(14)
	var t := _rot("", 44, TXT, _f_t)
	t.size_flags_horizontal = SIZE_EXPAND_FILL
	topo.add_child(t)
	topo.add_child(_bt("Sair da sala", func(): pediu.emit("sair_sala", null), 24, 52))
	v.add_child(topo)
	var q := _duas()
	q[0].size_flags_vertical = SIZE_EXPAND_FILL
	v.add_child(q[0])
	q[1].size_flags_stretch_ratio = 0.62
	var como := _rot("", 20, FRA)
	como.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	como.custom_minimum_size = Vector2(380, 78)
	q[1].add_child(como)
	var lista := _coluna(7)
	q[1].add_child(lista)
	var modos := _coluna(8)
	modos.add_child(_rot("O que jogar", 19, FRA))
	var lm := _linha(8)
	modos.add_child(lm)
	var gm := ButtonGroup.new()
	var bm: Array[Button] = []
	for i in Rede.NOMES_MODO.size():
		var b := _bt(Rede.NOMES_MODO[i], func(): Rede.escolhe("modo", i), 23, 54)
		b.toggle_mode = true
		b.button_group = gm
		b.size_flags_horizontal = SIZE_EXPAND_FILL
		lm.add_child(b)
		bm.append(b)
	q[2].add_child(modos)
	q[2].add_child(_rot("Onde", 19, FRA))
	var onde := GridContainer.new()
	onde.columns = 3
	onde.add_theme_constant_override("h_separation", 8)
	onde.add_theme_constant_override("v_separation", 8)
	q[2].add_child(onde)
	var bb := _bt("", func(): Rede.escolhe("bots", not Rede.escolha.bots), 23, 54)
	bb.toggle_mode = true
	q[2].add_child(bb)
	var vai := _principal(_bt("Começar", func(): pediu.emit("largar", null), 32, 68))
	vai.size_flags_vertical = SIZE_SHRINK_END | SIZE_EXPAND
	q[2].add_child(vai)
	var espera := _rot("", 24, LA, _f_b)
	espera.size_flags_vertical = SIZE_SHRINK_END | SIZE_EXPAND
	q[2].add_child(espera)
	var ver := func():
		if not c.visible or Rede.estado != "sala":
			return
		t.text = "Sala de %s" % Rede.nome_dono()
		if not Rede.dono:
			como.text = "Ligação pronta. Código da sala: %s" % Rede.codigo
		elif Rede.direta:
			como.text = "Código da sala: %s\nNo outro celular: Jogar junto, digite o código e toque em Entrar." % Rede.codigo
		else:
			var e := Rede.enderecos()
			como.text = "Código da sala: %s\nNo mesmo Wi-Fi ela aparece sozinha.%s" % [Rede.codigo, " Se não aparecer, digite %s no outro celular." % e[0] if not e.is_empty() else ""]
		for x in lista.get_children():
			lista.remove_child(x)
			x.queue_free()
		var js: Array = Rede.jogadores.values()
		js.sort_custom(func(a, b): return a.vaga < b.vaga)
		for j in js:
			var li := _linha(12)
			var cor := Panel.new()
			cor.custom_minimum_size = Vector2(24, 24)
			cor.size_flags_vertical = SIZE_SHRINK_CENTER
			cor.add_theme_stylebox_override("panel", _caixa(Config.CORES_DRONE[j.cor], 12))
			li.add_child(cor)
			li.add_child(_rot(j.nome, 25, LA if j.no == null else TXT, _f_b))
			li.add_child(_rot(Config.MODELOS[j.modelo].nome, 19, FRA))
			lista.add_child(li)
		var m: int = Rede.escolha.modo
		for i in bm.size():
			bm[i].set_pressed_no_signal(i == m)
			bm[i].disabled = not Rede.dono and i != m
		for x in onde.get_children():
			onde.remove_child(x)
			x.queue_free()
		var nomes: Array = Partida.lista().map(func(x): return x.nome)
		if m == 0:
			nomes = lugares.filter(func(x): return not x.has("so_corrida")).map(func(x): return x.nome)
		elif m == 3:
			nomes = Corrida.PISTAS.map(func(x): return x.nome)
		for i in nomes.size():
			var b := _bt(nomes[i], func(): Rede.escolhe("lugar", i), 20, 46)
			b.toggle_mode = true
			b.set_pressed_no_signal(i == Rede.escolha.lugar)
			b.disabled = not Rede.dono and i != Rede.escolha.lugar
			b.size_flags_horizontal = SIZE_EXPAND_FILL
			b.custom_minimum_size.x = 214
			onde.add_child(b)
		bb.visible = m in [1, 2]
		bb.text = "Pilotos virtuais completam a partida" if Rede.escolha.bots else "Só quem está na sala"
		bb.set_pressed_no_signal(Rede.escolha.bots)
		bb.disabled = not Rede.dono
		vai.visible = Rede.dono
		vai.disabled = Rede.jogadores.size() < 2
		vai.text = "Começar" if Rede.jogadores.size() > 1 else "Esperando alguém entrar"
		espera.visible = not Rede.dono
		espera.text = "Partida em andamento: você entra na próxima." if Rede.em_jogo else "%s escolhe e dá a largada." % Rede.nome_dono()
	c.visibility_changed.connect(ver)
	Rede.mudou.connect(ver)
	return c


func _tela_hangar() -> Control:
	var c := _tela()
	c.add_child(_sombra_esq(900))
	var v := _coluna(16)
	v.position = Vector2(96, 84)
	v.custom_minimum_size.x = 470
	c.add_child(v)
	var nome := _rot("", 72, TXT, _f_t)
	var sobre := _rot("", 21, FRA)
	v.add_child(nome)
	v.add_child(sobre)
	_atualizar.append(func():
		nome.text = Config.MODELOS[Config.d.modelo].nome
		sobre.text = Config.MODELOS[Config.d.modelo].sobre)
	var lm := _linha(8)
	var gm := ButtonGroup.new()
	for i in Config.MODELOS.size():
		var b := _bt(Config.MODELOS[i].nome, func(): Config.muda("modelo", i), 23, 54)
		b.toggle_mode = true
		b.button_group = gm
		b.custom_minimum_size.x = 100
		lm.add_child(b)
		_atualizar.append(func(): b.set_pressed_no_signal(Config.d.modelo == i))
	v.add_child(lm)
	v.add_child(_rot("Todos voam igual: escolha pelo visual.", 18, FRA))
	v.add_child(_rot("Pintura", 19, FRA))
	var g := _linha(12)
	for i in Config.CORES_DRONE.size():
		var b := Button.new()
		b.custom_minimum_size = Vector2(64, 64)
		b.tooltip_text = NOMES_COR[i]
		b.accessibility_name = NOMES_COR[i]
		b.pressed.connect(func():
			Sons.toca("toque", 1.0, 0.6)
			Config.muda("cor", i))
		g.add_child(b)
		_atualizar.append(func():
			var on: bool = Config.d.cor == i
			for e in ["normal", "hover", "pressed"]:
				b.add_theme_stylebox_override(e, _caixa(Config.CORES_DRONE[i], 32, 5 if on else 0, TXT))
			b.add_theme_stylebox_override("focus", _caixa(Color.TRANSPARENT, 32, 3, LA)))
	v.add_child(g)
	v.add_child(_rot("Rastro de luz", 19, FRA))
	var h := _linha(8)
	var gr := ButtonGroup.new()
	for i in 2:
		var b := _bt(["Sem rastro", "Eco"][i], func(): Config.muda("rastro", i), 22, 50)
		b.toggle_mode = true
		b.button_group = gr
		b.size_flags_horizontal = SIZE_EXPAND_FILL
		h.add_child(b)
		_atualizar.append(func():
			b.set_pressed_no_signal(Config.d.rastro == i)
			b.disabled = i == 1 and not Config.d.eco)
	v.add_child(h)
	var dica := _rot("Para liberar o Eco, acerte o centro de 3 arcos numa corrida.", 18, FRA)
	v.add_child(dica)
	_atualizar.append(func(): dica.visible = not Config.d.eco)
	var vb := _bt("Voltar", volta, 24, 54)
	v.add_child(vb)
	return c


func _tela_ajustes() -> Control:
	var c := _tela()
	var v := _painel(c, 1180, 620)
	var topo := _linha(10)
	var t := _rot("Ajustes", 44, TXT, _f_t)
	t.size_flags_horizontal = SIZE_EXPAND_FILL
	topo.add_child(t)
	v.add_child(topo)
	var corpo := Control.new()
	corpo.size_flags_vertical = SIZE_EXPAND_FILL
	v.add_child(corpo)
	var gr := ButtonGroup.new()
	var abas: Array[Control] = [_aba_controles(), _aba_graficos(), _aba_som()]
	for i in 3:
		var b := _bt(["Controles", "Gráficos", "Som e luz"][i], func():
			for k in 3:
				abas[k].visible = k == i, 24, 52)
		b.toggle_mode = true
		b.button_group = gr
		b.button_pressed = i == 0
		b.custom_minimum_size.x = 150
		topo.add_child(b)
		abas[i].visible = i == 0
		abas[i].set_anchors_and_offsets_preset(PRESET_FULL_RECT)
		corpo.add_child(abas[i])
	topo.add_child(_principal(_bt("Pronto", volta, 24, 52), TXT))
	return c


func _duas() -> Array:
	var h := _linha(48)
	var a := _coluna(18)
	var b := _coluna(18)
	a.size_flags_horizontal = SIZE_EXPAND_FILL
	b.size_flags_horizontal = SIZE_EXPAND_FILL
	a.size_flags_stretch_ratio = 1.0
	h.add_child(a)
	h.add_child(b)
	return [h, a, b]


func _aba_controles() -> Control:
	var q := _duas()
	q[1].add_child(_opcoes("Esquema dos analógicos", ["Personalizado", "Modo 2"], "esquema"))
	var ex := _rot("", 20, TXT)
	ex.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	ex.custom_minimum_size = Vector2(480, 84)
	q[1].add_child(ex)
	_atualizar.append(func():
		ex.text = ("Esquerdo: sobe, desce e desliza para os lados.\nDireito: avança, recua e gira." if Config.d.esquema == 0
			else "Esquerdo: sobe, desce e gira.\nDireito: avança, recua e desliza para os lados."))
	q[1].add_child(_nivel("Velocidade do voo", "velocidade", 0.6, 1.8, func(x): return "%d%%, até %d km/h (turbo %d km/h)" % [roundi(x * 100), roundi(Drone.V_LIVRE * x * 3.6), roundi(Drone.V_LIVRE * x * 3.6 * Drone.TURBO)]))
	q[1].add_child(_nivel("Velocidade do giro", "sensibilidade", 0.4, 1.6, func(x): return "%d%%" % roundi(x * 100)))
	q[1].add_child(_nivel("Zona morta", "zona_morta", 0.02, 0.35, func(x): return "%d%%" % roundi(x * 100)))
	_teste = Control.new()
	_teste.custom_minimum_size = Vector2(480, 170)
	_teste.draw.connect(_desenha_teste)
	q[2].add_child(_opcoes("Tiro automático com alvo na mira (Battle Royale)", ["Desligado", "No toque", "Sempre"], "tiro_auto"))
	q[2].add_child(_opcoes("Vibração", ["Desligada", "Ligada"], "vibrar", [false, true]))
	q[2].add_child(_rot("Teste do controle", 19, FRA))
	q[2].add_child(_teste)
	var l := _rot("Controle Bluetooth: X câmera, Y reposicionar, cruz vertical inclina a lente, cruz esquerda aponta para o chão, LT precisão, RT turbo (na batalha atira), LB turbo, RB limpa a tela, Start pausa.", 18, FRA)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size.x = 480
	q[2].add_child(l)
	return q[0]


func _desenha_teste() -> void:
	var b := Comandos.eixos_brutos()
	var nome := Input.get_joy_name(Comandos.controle) if Comandos.controle >= 0 else "Nenhum controle conectado"
	_teste.draw_string(_f_n, Vector2(0, 20), nome, HORIZONTAL_ALIGNMENT_LEFT, 480, 20, TXT)
	for i in 2:
		var c := Vector2(66 + i * 160, 98)
		_teste.draw_circle(c, 60, Color(1, 1, 1, 0.07), true, -1.0, true)
		_teste.draw_arc(c, 60, 0, TAU, 64, Color(1, 1, 1, 0.4), 2.0, true)
		_teste.draw_circle(c, 60 * Config.d.zona_morta, Color(1, 1, 1, 0.12), true, -1.0, true)
		_teste.draw_circle(c + b[i].limit_length(1.0) * 60, 12, LA, true, -1.0, true)


func _aba_graficos() -> Control:
	var q := _duas()
	q[1].add_child(_opcoes("Qualidade", Config.QUALIDADES, "qualidade"))
	q[1].add_child(_opcoes("Quadros por segundo", ["60", "120"], "fps", [60, 120]))
	q[1].add_child(_opcoes("Resolução adaptável", ["Fixa", "Ajusta sozinha"], "adaptavel", [false, true]))
	q[2].add_child(_opcoes("Desfoque da câmera", ["Desligado", "Suave", "Cinema"], "desfoque"))
	q[2].add_child(_opcoes("Mostrar quadros por segundo", ["Não", "Sim"], "mostra_fps", [false, true]))
	var l := _rot("A resolução adaptável reduz a nitidez por instantes para manter o voo fluido. A 120 quadros o aparelho esquenta mais e a bateria dura menos.", 18, FRA)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size.x = 480
	q[2].add_child(l)
	q[1].add_child(_bt("Relatório de fluidez", func(): abre("relatorio"), 21, 50))
	return q[0]


## Médias do aparelho por região desde que o jogo abriu: uma foto desta tela diz onde está o peso.
func _tela_relatorio() -> Control:
	var c := _tela()
	var v := _painel(c, 1180, 600)
	var topo := _linha(10)
	var t := _rot("Relatório de fluidez", 44, TXT, _f_t)
	t.size_flags_horizontal = SIZE_EXPAND_FILL
	topo.add_child(t)
	topo.add_child(_principal(_bt("Voltar", volta, 24, 52), TXT))
	v.add_child(topo)
	var g := GridContainer.new()
	g.columns = 7
	g.add_theme_constant_override("h_separation", 34)
	g.add_theme_constant_override("v_separation", 12)
	v.add_child(g)
	var nota := _rot("", 18, FRA)
	nota.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	nota.custom_minimum_size.x = 1080
	v.add_child(nota)
	c.visibility_changed.connect(func():
		if not c.visible:
			return
		for x in g.get_children():
			x.queue_free()
		for x in ["Região", "Tempo", "Quadros/s", "Menor", "Vídeo", "Processador", "Nitidez"]:
			g.add_child(_rot(x, 18, FRA))
		for k in medidas:
			var m: Dictionary = medidas[k]
			for x in [k, "%d s" % roundi(m.t), "%d" % roundi(m.q / m.t), "%d" % roundi(m.min) if m.min < 999.0 else "-", "%.1f ms" % (m.gpu / m.t), "%.1f ms" % (m.cpu / m.t), "%d%%" % roundi(m.esc / m.t * 100.0)]:
				g.add_child(_rot(x, 24, TXT, _f_b))
		nota.text = "Voe um pouco por cada região e volte aqui: os números aparecem sozinhos." if medidas.is_empty() else "%s, tela de %d × %d, qualidade %s, meta de %d quadros. Uma foto desta tela ajuda a acertar o desempenho." % [
			RenderingServer.get_video_adapter_name(), DisplayServer.window_get_size().x, DisplayServer.window_get_size().y, Config.QUALIDADES[Config.d.qualidade], Config.d.fps])
	return c


func _aba_som() -> Control:
	var q := _duas()
	var pc := func(x): return "%d%%" % roundi(x * 100)
	var ql := [["Volume geral", "som"], ["Ruído do drone", "som_drone"], ["Banda no palco", "musica"], ["Música de fundo", "fundo"], ["Efeitos (tiros, moedas, turbo)", "efeitos"], ["Ambiente (mar, rua, público)", "ambiente"]]
	for i in ql.size():
		q[1 if i < 4 else 2].add_child(_nivel(ql[i][0], ql[i][1], 0.0, 1.0, pc))
	q[2].add_child(_bt("Minhas músicas", func(): abre("musicas"), 21, 50))
	q[2].add_child(_opcoes("Hora do dia", Clima.NOMES, "luz"))
	var l := _rot("Na automática, a vila fica no entardecer e a noite cai no caminho do Festival.", 18, FRA)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size.x = 480
	q[2].add_child(l)
	var ap := Button.new()
	ap.text = "Apagar recordes e ajustes"
	ap.custom_minimum_size.y = 50
	ap.add_theme_font_size_override("font_size", 21)
	ap.pressed.connect(func():
		if ap.text.begins_with("Toque"):
			Config.apaga_tudo()
			ap.text = "Dados apagados"
		else:
			ap.text = "Toque de novo para apagar tudo")
	ap.focus_exited.connect(func(): ap.text = "Apagar recordes e ajustes")
	q[1].add_child(ap)
	return q[0]


## Uma linha por lugar: o que toca ali e os botões para trocar pelas músicas do celular.
func _tela_musicas() -> Control:
	var c := _tela()
	var v := _painel(c, 1180, 640)
	v.add_theme_constant_override("separation", 10)
	var topo := _linha(10)
	var t := _rot("Minhas músicas", 44, TXT, _f_t)
	t.size_flags_horizontal = SIZE_EXPAND_FILL
	topo.add_child(t)
	topo.add_child(_bt("Próxima no palco", func(): pediu.emit("proxima_musica", null), 21, 52))
	topo.add_child(_principal(_bt("Voltar", volta, 24, 52), TXT))
	v.add_child(topo)
	var nota := _rot("", 18, FRA)
	nota.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	nota.custom_minimum_size = Vector2(1080, 50)
	v.add_child(nota)
	var padrao := "Escolha músicas do celular para cada lugar (MP3, OGG ou WAV). Elas entram no lugar das músicas do jogo e ficam só no seu aparelho." if Musicas.pode_escolher() else "Neste aparelho não dá para escolher arquivos: as músicas do jogo continuam tocando."
	var g := GridContainer.new()
	g.columns = 4
	g.add_theme_constant_override("h_separation", 14)
	g.add_theme_constant_override("v_separation", 6)
	v.add_child(g)
	for k: String in Musicas.NOMES:
		var n := _rot(Musicas.NOMES[k], 23, TXT, _f_b)
		n.custom_minimum_size.x = 230
		g.add_child(n)
		var quais := _rot("", 19, FRA)
		quais.size_flags_horizontal = SIZE_EXPAND_FILL
		quais.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		quais.clip_text = true
		g.add_child(quais)
		var mais := _bt("Colocar música", func(): Sons.musicas.escolhe(k, func(x): nota.text = x if x != "" else padrao), 20, 46)
		mais.disabled = not Musicas.pode_escolher()
		g.add_child(mais)
		var tira := _bt("Usar as do jogo", func(): Sons.musicas.remove_minhas(k), 20, 46)
		g.add_child(tira)
		var ver := func():
			var l := Musicas.lista(k)
			quais.text = ", ".join(l.map(func(m): return m.nome))
			tira.disabled = Musicas.minhas(k).is_empty()
		c.visibility_changed.connect(func():
			if c.visible:
				nota.text = padrao
				ver.call())
		Sons.musicas.mudou_lista.connect(func(_l): ver.call())
	return c


func _tela_mapa() -> Control:
	var c := _tela()
	var v := _painel(c, 1240, 620)
	var topo := _linha(10)
	var t := _rot("Mapa", 44, TXT, _f_t)
	t.size_flags_horizontal = SIZE_EXPAND_FILL
	topo.add_child(t)
	topo.add_child(_principal(_bt("Voltar ao voo", func(): pediu.emit("continuar", null), 24, 52), TXT))
	v.add_child(topo)
	var h := _linha(36)
	v.add_child(h)
	var m := TextureRect.new()
	m.texture = Materiais.tex("mapa_geral")
	m.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	m.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	m.custom_minimum_size = Vector2(690, 460)
	m.name = "mapa"
	m.draw.connect(_desenha_mapa.bind(m))
	h.add_child(m)
	var l := _coluna(12)
	l.size_flags_horizontal = SIZE_EXPAND_FILL
	h.add_child(l)
	for i in lugares.size():
		var q: Dictionary = lugares[i]
		if q.has("so_corrida"):
			continue
		var li := _linha(10)
		var n := _rot("%d  %s" % [i + 1, q.nome], 25, TXT, _f_b)
		n.size_flags_horizontal = SIZE_EXPAND_FILL
		li.add_child(n)
		li.add_child(_bt("Marcar rota", func(): pediu.emit("rota", i), 21, 50))
		li.add_child(_bt("Decolar daqui", func(): pediu.emit("decolar", i), 21, 50))
		l.add_child(li)
	l.add_child(_bt("Limpar rota", func(): pediu.emit("sem_rota", null), 21, 50))
	return c


var pos_drone := Vector3.ZERO
var rumo_drone := 0.0

func _desenha_mapa(m: TextureRect) -> void:
	var esc := minf(m.size.x / 960.0, m.size.y / 960.0)
	var o := (m.size - Vector2(960, 960) * esc) * 0.5
	var ponto := func(p: Vector3) -> Vector2: return o + Vector2(p.x + 480.0, p.z + 480.0) * esc
	for q in Rede.outros():
		if Rede.em_jogo and q.no.visible:
			var pa: Vector2 = ponto.call(q.no.position)
			m.draw_circle(pa, 9, Color.BLACK, true, -1.0, true)
			m.draw_circle(pa, 7, Config.CORES_DRONE[q.cor], true, -1.0, true)
	for i in lugares.size():
		if lugares[i].has("so_corrida"):
			continue
		var p: Vector2 = ponto.call(lugares[i].p)
		m.draw_circle(p, 13, Color(0.04, 0.05, 0.07, 0.9), true, -1.0, true)
		m.draw_string(_f_b, p + Vector2(-5, 7), str(i + 1), HORIZONTAL_ALIGNMENT_LEFT, -1, 20, TXT)
	var d: Vector2 = ponto.call(pos_drone)
	var pts := PackedVector2Array()
	for q in [Vector2(0, -13), Vector2(9, 10), Vector2(0, 5), Vector2(-9, 10)]:
		pts.append(d + q.rotated(-rumo_drone))
	m.draw_colored_polygon(pts, LA)


func _tela_pausa() -> Control:
	var c := _tela()
	c.add_child(_sombra_esq(900))
	var v := _coluna(12)
	v.position = Vector2(96, 84)
	v.custom_minimum_size.x = 400
	c.add_child(v)
	var tp := _rot("Voo pausado", 64, TXT, _f_t)
	v.add_child(tp)
	var a := _principal(_bt("Continuar", func(): pediu.emit("continuar", null), 32, 70))
	a.alignment = HORIZONTAL_ALIGNMENT_LEFT
	v.add_child(a)
	c.visibility_changed.connect(func(): tp.text = "O jogo continua" if Rede.em_jogo else "Voo pausado")
	for q in [["Reposicionar", "reposicionar"], ["Ir até o amigo", "ate_amigo"], ["Recomeçar", "recomecar"], ["Mapa", "mapa"], ["Ajustes", "ajustes"], ["Voltar todos para a sala", "voltar_sala"], ["Sair para o menu", "menu"]]:
		var b := _bt(q[0], func():
			if q[1] in ["ajustes", "mapa"]:
				abre(q[1])
			else:
				pediu.emit("sair_sala" if q[1] == "menu" and Rede.em_jogo else q[1], null), 26, 58)
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		v.add_child(b)
		c.visibility_changed.connect(func(): _ajusta_pausa(b, q[1]))
	return c


## Em rede mudam as saídas da pausa: ninguém recomeça sozinho e só o dono chama todos para a sala.
func _ajusta_pausa(b: Button, n: String) -> void:
	match n:
		"reposicionar":
			b.disabled = Partida.em_batalha
		"ate_amigo":
			b.visible = Rede.em_jogo and Rede.MODOS[Rede.escolha.modo] == "livre"
		"recomecar":
			b.visible = not Rede.em_jogo
		"voltar_sala":
			b.visible = Rede.em_jogo and Rede.dono
		"menu":
			b.text = "Sair da sala" if Rede.em_jogo else "Sair para o menu"


func _tela_fim() -> Control:
	var c := _tela()
	c.add_child(_sombra_esq(980))
	var v := _coluna(12)
	v.position = Vector2(96, 96)
	v.custom_minimum_size.x = 460
	c.add_child(v)
	for q in [["titulo", 34, LA, _f_b], ["tempo", 116, TXT, _f_t], ["dif", 24, TXT, null], ["centros", 24, FRA, null], ["eco", 24, LA, null]]:
		var l := _rot("", q[1], q[2], q[3])
		l.name = q[0]
		v.add_child(l)
	var a := _principal(_bt("Correr de novo", func(): pediu.emit("recomecar", null), 32, 70))
	a.name = "bis"
	v.add_child(a)
	var s := _bt("Voltar ao menu", func(): pediu.emit(("voltar_sala" if Rede.dono else "sair_sala") if Rede.em_jogo else "menu", null), 26, 58)
	s.name = "sai"
	v.add_child(s)
	var g := GridContainer.new()
	g.name = "tabela"
	g.columns = 3
	g.position = Vector2(640, 150)
	g.add_theme_constant_override("h_separation", 26)
	g.add_theme_constant_override("v_separation", 12)
	c.add_child(g)
	return c


var _refaz_fim := Callable()

func resultado(r: Dictionary) -> void:
	_refaz_fim = Callable()
	_preenche_fim(r)
	abre("fim", true)
	if r.get("junto", false) and not r.has("tabela"): # na corrida os outros ainda podem estar voando: a tabela acompanha
		_refaz_fim = _preenche_fim.bind(r)


func _preenche_fim(r: Dictionary) -> void:
	var junto: bool = r.get("junto", false)
	var v: Control = _telas.fim.get_child(1)
	var g: GridContainer = _telas.fim.get_node("tabela")
	for x in g.get_children():
		g.remove_child(x)
		x.queue_free()
	v.get_node("bis").visible = not junto or Rede.dono
	v.get_node("sai").text = "Voltar ao menu" if not junto else ("Voltar todos para a sala" if Rede.dono else "Sair da sala")
	if r.has("tabela"):
		var moedas: bool = r.tipo == "moedas"
		v.get_node("titulo").text = "%s, %s" % ["Moedas" if moedas else "Battle Royale", r.arena]
		v.get_node("tempo").text = "Vitória" if r.venceu else "%dº lugar" % r.pos
		v.get_node("tempo").add_theme_font_size_override("font_size", 104)
		v.get_node("dif").text = "%d moedas" % r.pontos if moedas else "%s em %d s" % ["1 abate" if r.abates == 1 else "%d abates" % r.abates, roundi(r.tempo)]
		if not junto:
			v.get_node("centros").text = ("Seu novo melhor" if r.recorde else "Seu melhor: %d moedas" % r.antes) if moedas else ("Vitórias aqui: %d" % r.vitorias)
		v.get_node("eco").text = ""
		if junto:
			v.get_node("centros").text = "" if Rede.dono else "%s escolhe a próxima." % Rede.nome_dono()
		v.get_node("bis").text = "Jogar de novo"
		for i in r.tabela.size():
			var q: Dictionary = r.tabela[i]
			var cor := LA if q.eu else TXT
			g.add_child(_rot("%d" % (i + 1), 27, FRA, _f_b))
			var n := _rot(q.nome, 27, cor, _f_b)
			n.custom_minimum_size.x = 190
			g.add_child(n)
			g.add_child(_rot(str(q.pontos) if moedas else ("%d abate" % q.abates if q.abates == 1 else "%d abates" % q.abates), 27, cor, _f_b))
	elif r.has("treino"):
		v.get_node("titulo").text = "Treinamento concluído"
		v.get_node("tempo").text = "Pronto para voar"
		v.get_node("dif").text = "Os seis exercícios estão feitos."
		v.get_node("centros").text = "Sugestão: tente a corrida ou siga até o Festival."
		v.get_node("eco").text = ""
		v.get_node("bis").text = "Treinar de novo"
		v.get_node("tempo").add_theme_font_size_override("font_size", 72)
	else:
		v.get_node("titulo").text = "Novo recorde" if r.recorde else "Corrida concluída"
		v.get_node("tempo").text = Hud.relogio(r.tempo)
		v.get_node("tempo").add_theme_font_size_override("font_size", 116)
		v.get_node("dif").text = "" if r.antes <= 0.0 else ("%.2f s mais rápido que antes" % (r.antes - r.tempo) if r.recorde else "%.2f s acima do seu recorde" % (r.tempo - r.antes))
		v.get_node("centros").text = "Centros acertados: %d de %d" % [r.centros, r.total]
		v.get_node("eco").text = "Rastro Eco liberado no hangar" if r.eco else ""
		v.get_node("bis").text = "Correr de novo"
		if junto:
			var o: Array = Rede.ordem_corrida()
			for i in o.size():
				var q: Dictionary = o[i]
				g.add_child(_rot("%d" % (i + 1), 27, FRA, _f_b))
				var n := _rot(q.nome, 27, LA if q.eu else TXT, _f_b)
				n.custom_minimum_size.x = 190
				g.add_child(n)
				g.add_child(_rot(Hud.relogio(q.tempo) if q.fim else "arco %d de %d" % [q.arcos, r.total], 27, LA if q.eu else TXT, _f_b))
				if q.eu:
					v.get_node("titulo").text = "Vitória" if i == 0 else "%dº lugar" % (i + 1)
	for n in ["dif", "eco", "centros"]:
		v.get_node(n).visible = v.get_node(n).text != ""


# ------------------------------------------------------------------ navegação

func _mostra(n: String) -> void:
	atual = n
	for k in _telas:
		_telas[k].visible = k == n
	if n != "" and Comandos.controle >= 0:
		_foca.call_deferred()


func _foca() -> void:
	if atual == "" or not _telas.has(atual):
		return
	for b: Button in _telas[atual].find_children("*", "Button", true, false):
		if b.is_visible_in_tree() and not b.disabled:
			b.grab_focus()
			return


func abre(n: String, limpa := false) -> void:
	if limpa:
		_pilha.clear()
	elif atual != "" and atual != "carga":
		_pilha.append(atual)
	_sincroniza_se()
	_mostra(n)


func _sincroniza_se() -> void:
	if _telas.size() > 1:
		_sincroniza()


func volta() -> void:
	if _pilha.is_empty():
		pediu.emit("continuar", null)
	else:
		_mostra(_pilha.pop_back())


func fecha() -> void:
	_pilha.clear()
	_mostra("")


func _unhandled_input(ev: InputEvent) -> void:
	if atual in ["", "carga", "menu", "fim", "sala"]:
		return
	if ev.is_action_pressed("ui_cancel"):
		volta()
		get_viewport().set_input_as_handled()


func _process(_dt: float) -> void:
	if atual == "ajustes" and _teste and _teste.is_visible_in_tree():
		_teste.queue_redraw()
	elif atual == "mapa":
		_telas.mapa.find_child("mapa", true, false).queue_redraw()
