extends Node
## Preferências, recordes e níveis de gráfico. Tudo fica só no aparelho (user://).

signal mudou

const ARQ := "user://dados.json"
const QUALIDADES := ["Leve", "Normal", "Detalhado", "Ultra"]
## escala da imagem 3D, MSAA, tamanho e alcance da sombra, alcance e densidade da grama, viés de LOD, alcance das árvores 3D e das casas com telha a telha
const NIVEIS := [
	{escala = 0.52, msaa = 1, sombra = 2048, alcance = 50.0, capim = 18.0, densidade = 0.45, lod = 4.0, arvores = 24.0, casas = 40.0, brilho = true},
	{escala = 0.62, msaa = 1, sombra = 2048, alcance = 75.0, capim = 28.0, densidade = 0.70, lod = 2.6, arvores = 34.0, casas = 52.0, brilho = true},
	{escala = 0.75, msaa = 1, sombra = 3072, alcance = 100.0, capim = 40.0, densidade = 0.85, lod = 1.8, arvores = 46.0, casas = 66.0, brilho = true},
	{escala = 1.00, msaa = 2, sombra = 4096, alcance = 150.0, capim = 60.0, densidade = 1.0, lod = 1.0, arvores = 75.0, casas = 110.0, brilho = true},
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
	velocidade = 1.2, som = 0.9, musica = 0.8, fundo = 0.5, efeitos = 1.0, ambiente = 0.8, som_drone = 0.4, nome = "", modelo = 0, cor = 0, rastro = 0, eco = false, treino_feito = false,
	recordes = {}, casas_max = 0, partidas = {}, tiro_auto = 1,
}

var d: Dictionary = PADRAO.duplicate(true)
var aperto := 0            ## 0 a 2: quanto o jogo já simplificou sozinho a cena para manter a fluidez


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
	d.velocidade = clampf(d.velocidade, 0.6, 1.8)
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


## O nível escolhido; quando o aparelho não dá conta só baixando a resolução, a cena simplifica junto.
func nivel() -> Dictionary:
	return NIVEIS[d.qualidade]


func nivel_cena() -> int:
	return maxi(0, d.qualidade - aperto)


func cena() -> Dictionary:
	return NIVEIS[nivel_cena()]


func cor_drone() -> Color:
	return CORES_DRONE[d.cor]
