class_name Pessoa
## Carrega uma pessoa gerada por arte/pessoas.py: quatro níveis de malha, matrizes de animação e materiais.

const PUBLICO := ["ana", "bia", "clara", "duda", "elis", "beto", "caio", "davi", "enzo", "fabio"]
const SALTO := 0
const PALMAS := 1
const PUNHO := 2
const CELULAR := 3
const DANCA := 4
const BALANCO := 5
const PARADO := 6
const CONVERSA := 7
const ANDAR := 8
const SENTADO := 9
const ERGUE := 10
const LANTERNA := 11
const GRITA := 12
const ACENA := 13
const COCHICHO := 14
## Repertórios: a pessoa troca de gesto ao longo da música (tabela REP em gesto.gdshaderinc).
const AGITA := 20
const EMBALA := 21
const OLHA := 22
const PAPO := 23
const FILMA := 24
const TORCE := 25
const COM_FONE := [CELULAR, LANTERNA, FILMA]

static var _cache := {}


static func pega(nome: String) -> Dictionary:
	if _cache.has(nome):
		return _cache[nome]
	var b := FileAccess.get_file_as_bytes("res://modelos/pessoa_%s.bin" % nome)
	var n := b.decode_u32(0)
	var info: Dictionary = JSON.parse_string(b.slice(4, 4 + n).get_string_from_utf8())
	var o := 4 + n
	var linhas := int(info.animacoes * info.quadros)
	var im := Image.create_from_data(int(info.ossos) * 3, linhas, false, Image.FORMAT_RGBAH, _corta(b, o, info.matrizes))
	var ossos := ImageTexture.create_from_image(im)
	var p := {t_cor = load("res://modelos/pessoa_%s_cor.webp" % nome), t_normal = load("res://modelos/pessoa_%s_normal.webp" % nome), t_ossos = ossos, quadros = float(info.quadros)}
	var r := {info = info, malhas = [], ossos = ossos, param = p}
	for i in info.niveis.size():
		var m := ArrayMesh.new()
		for s in info.niveis[i]:
			var a := []
			a.resize(Mesh.ARRAY_MAX)
			a[Mesh.ARRAY_VERTEX] = _corta(b, o, s.pos).to_vector3_array()
			a[Mesh.ARRAY_NORMAL] = _corta(b, o, s.nor).to_vector3_array()
			if i in [0, 3] and s.cam == "corpo":
				a[Mesh.ARRAY_TANGENT] = _corta(b, o, s.tan).to_float32_array()
			a[Mesh.ARRAY_TEX_UV] = _corta(b, o, s.uv).to_vector2_array()
			a[Mesh.ARRAY_CUSTOM0] = _corta(b, o, s.osso)
			a[Mesh.ARRAY_CUSTOM1] = _corta(b, o, s.peso)
			a[Mesh.ARRAY_INDEX] = _corta(b, o, s.ind).to_int32_array()
			m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, [], {},
				(Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT) | (Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT))
			m.surface_set_material(m.get_surface_count() - 1, material("pessoa_" + s.cam if s.cam != "corpo" else ["pessoa", "pessoa_longe", "pessoa_longe", "pessoa", "pessoa_ponto"][i], p))
		m.custom_aabb = AABB(Vector3(-1, -0.2, -1), Vector3(2, 2.8, 2))
		r.malhas.append(m)
	_cache[nome] = r
	return r


## A mesma malha com materiais próprios, para um grupo ter as suas distâncias de troca sem mexer nos outros.
static func copia(nome: String, nivel: int) -> ArrayMesh:
	var m: ArrayMesh = (pega(nome).malhas[nivel] as ArrayMesh).duplicate()
	for i in m.get_surface_count():
		m.surface_set_material(i, m.surface_get_material(i).duplicate())
	return m


static func material(sombra: String, p: Dictionary) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/%s.gdshader" % sombra)
	for k in p:
		m.set_shader_parameter(k, p[k])
	return m


static func _corta(b: PackedByteArray, o: int, r: Array) -> PackedByteArray:
	return b.slice(o + int(r[0]), o + int(r[0]) + int(r[1]))
