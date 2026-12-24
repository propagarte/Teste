extends Node
## Preferências, recordes e níveis de gráfico. Tudo fica só no aparelho (user://).

signal mudou

const ARQ := "user://dados.json"
const QUALIDADES := ["Leve", "Normal", "Detalhado", "Ultra"]
## escala da imagem 3D, MSAA, tamanho e alcance da sombra, alcance e densidade da grama, viés de LOD, alcance das árvores 3D
const NIVEIS := [
	{escala = 0.55, msaa = 1, sombra = 2048, alcance = 60.0, capim = 20.0, densidade = 0.45, lod = 3.0, arvores = 28.0, brilho = true},
	{escala = 0.70, msaa = 1, sombra = 2048, alcance = 90.0, capim = 34.0, densidade = 0.75, lod = 1.8, arvores = 42.0, brilho = true},
	{escala = 0.85, msaa = 2, sombra = 4096, alcance = 130.0, capim = 50.0, densidade = 1.0, lod = 1.2, arvores = 60.0, brilho = true},
	{escala = 1.00, msaa = 2, sombra = 4096, alcance = 170.0, capim = 68.0, densidade = 1.0, lod = 0.9, arvores = 85.0, brilho = true},
]
const CORES_DRONE := [Color(0.92, 0.27, 0.05), Color(0.05, 0.36, 0.80), Color(0.88, 0.16, 0.42), Color(0.42, 0.16, 0.78), Color(0.10, 0.55, 0.24), Color(0.95, 0.68, 0.06)]
const MODELOS := [
	{id = "corpo", nome = "Falcão", sobre = "Drone de câmera: braços de carbono e lente estabilizada"},
	{id = "cometa", nome = "Cometa", sobre = "Nave de asas em flecha, dois rotores embutidos e propulsores"},
	{id = "vortice", nome = "Vórtice", sobre = "Nave em anel com dois rotores centrais em sentidos opostos"},
	{id = "raio", nome = "Raio", sobre = "Drone de corrida aberto: carbono, bateria presa por fita e antenas"},
	{id = "flecha", nome = "Flecha", sobre = "Drone de corrida fechado, casco fino e braços em perfil de asa"},
]
const PADRAO := {
	qualidade = 2, adaptavel = true, fps = 60, desfoque = 1, luz = 0, mostra_fps = false,
	esquema = 0, sensibilidade = 1.0, zona_morta = 0.12, vibrar = true,
	som = 0.9, musica = 0.8, modelo = 0, cor = 0, rastro = 0, eco = false, treino_feito = false,
	recordes = {}, casas_max = 0,
}

var d: Dictionary = PADRAO.duplicate(true)


func _ready() -> void:
	carrega()


func carrega() -> void:
	if not FileAccess.file_exists(ARQ):
		return
	var lido = JSON.parse_string(FileAccess.get_file_as_string(ARQ))
	if typeof(lido) != TYPE_DICTIONARY:
		return
	for k in PADRAO:
		if lido.has(k):
			d[k] = int(lido[k]) if typeof(PADRAO[k]) == TYPE_INT else lido[k]
	d.qualidade = clampi(d.qualidade, 0, NIVEIS.size() - 1)
	d.modelo = clampi(d.modelo, 0, MODELOS.size() - 1)
	d.cor = clampi(d.cor, 0, CORES_DRONE.size() - 1)


func salva() -> void:
	var f := FileAccess.open(ARQ, FileAccess.WRITE)
	if f:
		f.store_string(JSON.stringify(d))


func muda(chave: String, valor) -> void:
	d[chave] = valor
	salva()
	mudou.emit()


func apaga_tudo() -> void:
	d = PADRAO.duplicate(true)
	salva()
	mudou.emit()


func nivel() -> Dictionary:
	return NIVEIS[d.qualidade]


func cor_drone() -> Color:
	return CORES_DRONE[d.cor]
