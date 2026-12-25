# Drone Rush para Android

Versão nativa do Drone Rush, feita para o Galaxy S24 Ultra com Godot 4.8 (Vulkan) e modelos criados no Blender.
O plano completo, comparado item a item com o guia da V5, está em [docs/PLANO.md](docs/PLANO.md).

![Casa da varanda, na Vila do Sol](docs/imagens/porta.jpg)

| | |
|---|---|
| ![Avenida do Distrito Neon](docs/imagens/neon_avenida.jpg) | ![Pórtico do Distrito Neon](docs/imagens/neon.jpg) |
| ![Galeria do Distrito Neon](docs/imagens/neon_galeria.jpg) | ![Mercado do Distrito Neon](docs/imagens/neon_mercado.jpg) |
| ![Porto Azul visto do alto](docs/imagens/porto_alto.jpg) | ![Voo por dentro dos guindastes do Porto Azul](docs/imagens/porto_cais.jpg) |
| ![Mercado do Peixe e barcos no Porto Azul](docs/imagens/porto_doca.jpg) | ![Praia e píer do Porto Azul](docs/imagens/porto_praia.jpg) |
| ![Navio Estrela do Sul descarregando](docs/imagens/porto_navio.jpg) | ![Farol do Porto Azul à noite](docs/imagens/porto_farol.jpg) |
| ![Maria-fumaça no viaduto do Vale dos Trilhos](docs/imagens/vale_fumaca.jpg) | ![Estação do Vale dos Trilhos](docs/imagens/vale.jpg) |
| ![Battle Royale na Vila do Sol](docs/imagens/batalha.jpg) | ![Disputa de moedas no Vale](docs/imagens/moedas.jpg) |
| ![Festival Aurora](docs/imagens/festival.jpg) | ![Banda no palco](docs/imagens/banda.jpg) |
| ![Corrida pela vila](docs/imagens/corrida.jpg) | ![Praça da Igreja](docs/imagens/igreja.jpg) |
| ![Nave Cometa no hangar](docs/imagens/hangar1.jpg) | ![Drone de corrida Raio no hangar](docs/imagens/hangar3.jpg) |

## Instalar no celular

1. Copie o `DroneRush.apk` para o S24 Ultra (Drive, WhatsApp ou cabo) e toque nele em **Meus Arquivos**.
2. O Android vai pedir para permitir a instalação por esse aplicativo. Autorize e toque em **Instalar**.
3. Se a tela avisar que o **Bloqueador automático** impediu a instalação, desligue-o em Configurações › Segurança e privacidade, instale e ligue de novo.

O jogo não usa internet, câmera nem microfone. A única permissão é a de vibração.

Quem já tem uma versão anterior instala a nova por cima: recordes e ajustes continuam.

## O que tem no jogo

- **Cinco lugares sem interrupção de carga entre eles:** Vila do Sol, Festival Aurora, Distrito Neon, Vale dos Trilhos e Porto Azul.
- **Porto Azul:** mar aberto, navio cargueiro, guindastes que descarregam contêineres, carretas, rebocador, Mercado do Peixe, armazéns, praia, píer e um farol que acende à noite.
- **Vale dos Trilhos:** estação de 1881, maria-fumaça que para na plataforma e atravessa o viaduto, oficina das locomotivas, túneis, córrego e mata de araucárias.
- **Disputa de moedas:** 90 segundos contra sete pilotos virtuais, em qualquer das cinco regiões. Cada moeda volta depois de 7 segundos.
- **Battle Royale:** oito drones num anel que encolhe, tiros de energia com mira assistida, cargas verdes de recuperação. Vence o último no ar.
- **Cinco modelos no Hangar:** o Falcão, as naves Cometa e Vórtice e os drones de corrida Raio e Flecha, cada um em seis cores. Todos voam igual: a escolha é pelo visual.
- **Quatro pistas de corrida** de 14 arcos, com recorde e fantasma separados.
- **85 travessias** para encontrar: portas, arcos, pontes, a galeria, o átrio, as estações, o túnel de contêineres, a passagem do navio, o farol e outras.

## Como jogar

| | Personalizado (padrão) | Modo 2 |
|---|---|---|
| Analógico esquerdo | Sobe, desce e desliza | Sobe, desce e gira |
| Analógico direito | Avança, recua e gira | Avança, recua e desliza |

| Ação | Tela | Controle Bluetooth | Teclado |
|---|---|---|---|
| Trocar câmera | FPV / 3ª | X | C |
| Inclinar a lente | Arrastar no centro ou setas | Cruz para cima e para baixo | I / K |
| Olhar o chão e voltar | 90° / 0° | Cruz para a esquerda | G |
| Nivelar a lente | Tocar na mira | Cruz para a direita | J |
| Precisão | Botão Precisão | LT | Shift |
| Atirar (Battle Royale) | Botão vermelho com a mira; AUTO dispara sozinho com um alvo na mira, enquanto você pilota | RT | Espaço |
| Mapa | Tocar no minimapa | Select | M |
| Reposicionar (não vale na batalha) | Pausa › Reposicionar | Y | R |
| Limpar a tela para filmar | Botão vermelho; toque no centro para voltar | RB | V |
| Pausar | Botão de pausa ou voltar do Android | Start | Esc ou P |

Para gravar um vídeo, limpe a tela e use o gravador do próprio Samsung. Os dois analógicos continuam funcionando, só ficam invisíveis.

## Pastas

| Pasta | O que tem |
|---|---|
| `jogo/` | Projeto Godot: abra o `project.godot` no Godot 4.8 |
| `arte/` | Programas em Python que criam texturas, casas, árvores, drone, terreno e sons no Blender |
| `ferramentas/` | Geração do APK sem Android Studio |
| `docs/` | Plano e imagens |

## Gerar de novo

```bash
# modelos e texturas (Python com o pacote bpy 5.3)
python arte/texturas.py jogo/texturas
python arte/casas.py            # aceita nomes: casa_a igreja ...
python arte/natureza.py
python arte/cena.py
python arte/drone.py
python arte/naves.py
MAKEHUMAN=/caminho/makehuman/data python arte/pessoas.py jogo/modelos
python arte/instrumentos.py
python arte/fotos.py jogo/texturas   # baixa os materiais da Poly Haven
python arte/letreiros.py jogo/texturas
python arte/interiores.py && python arte/interiores.py --junta
python arte/neon_letreiros.py
python arte/neon.py             # demora: calcula a luz de cada prédio
python arte/neon_mapa.py
python arte/mundo.py
python arte/vale_placas.py
python arte/vale.py             # estação, trem, viaduto, oficina
python arte/vale_mapa.py        # precisa do mundo.py pronto
python arte/porto_placas.py
python arte/porto.py            # contêineres, guindastes, navio, mercado, farol
python arte/porto_mapa.py       # precisa do mundo.py pronto
python arte/mapa_geral.py       # junta os mapas dos bairros no mapa do jogo
python arte/partidas.py         # moeda e carga de energia
python arte/sons.py jogo/audio
python arte/icone.py jogo
python ferramentas/importa.py   # prepara tudo para o Godot

# reflexo das ruas molhadas: fotografa o distrito dentro do jogo e junta as fotos
godot --path jogo --rendering-method mobile res://testes/reflexos.tscn -- pasta 0 1
python arte/neon_reflexos.py pasta

# malha de voo dos pilotos virtuais: refazer sempre que um mapa mudar
godot --headless --path jogo res://testes/arenas.tscn

# testes de voo, colisão, travessias, corrida e treinamento; depois, os de cada bairro e modo
godot --headless --path jogo --fixed-fps 60 res://testes/voo.tscn
godot --headless --path jogo --fixed-fps 60 res://testes/voo.tscn -- neon
godot --headless --path jogo --fixed-fps 60 res://testes/voo.tscn -- neon_corrida
godot --headless --path jogo --fixed-fps 60 res://testes/voo.tscn -- vale          # também: vale_corrida, porto, porto_corrida, moedas, batalha; "equilibrio" mede muitas batalhas seguidas

# fogo e fumaça em poucos segundos, sem abrir o jogo
godot --path jogo --rendering-method mobile --fixed-fps 20 res://testes/efeitos.tscn -- saida.png

# imagens de conferência
godot --path jogo --rendering-method mobile res://testes/captura.tscn -- pasta rua festival

# APK assinado, com os shaders já preparados (precisa de vídeo; sem monitor, use TELA="xvfb-run -a")
TELA=env GODOT=/caminho/do/godot ferramentas/gera_apk.sh
```

O APK usa a chave de teste `ferramentas/teste.keystore` (senha pública "android"). Ela serve só para instalar no seu aparelho. Para a Google Play será preciso criar uma chave própria e guardá-la fora do repositório.

## Trailer

O trailer de 1 minuto (horizontal 1920×1080 e vertical 1080×1920, 24 quadros por segundo, sem áudio) é feito com os cenários do jogo em qualidade de cinema, fora do aplicativo. O código está em `arte/trailer/`; os vídeos não entram no repositório por causa do tamanho.

```bash
export TRAILER_DADOS=/pasta/com/espaco          # quadros e vídeos intermediários (vários GB)
python arte/trailer/tomada.py vila              # quadros-chave de uma cena (retoma de onde parou)
python arte/trailer/monta.py vila               # movimento, hélices, desfoque e cor, nos dois formatos
python arte/trailer/textos.py h saida/DroneRush-trailer-horizontal.mp4   # títulos e vídeo final; "v" para o vertical
```

A ordem e a duração das cenas ficam em `arte/trailer/roteiro.json`, e os títulos, em `arte/trailer/textos.py`. Os cortes caem no compasso de uma música de 120 batidas por minuto. Sem placa de vídeo, o render completo leva muitas horas.

## O que foi testado e o que não foi

- 153 verificações automáticas passam no motor do jogo: voo, freio, colisões, limites, as quatro corridas, treinamento, toque com vários dedos, as travessias do Distrito Neon, do Vale e do Porto, o monotrilho, o trânsito, a maria-fumaça no trilho, os guindastes, carretas e rebocador do Porto e as regras das moedas e da batalha.
- O equilíbrio do Battle Royale foi medido em 128 partidas simuladas: um piloto automático mediano venceu 44 de 84, e um jogador parado não venceu nenhuma de 44.
- O conteúdo do APK foi aberto fora do projeto, em Linux, e carrega até o fim sem arquivos faltando.
- As imagens foram geradas pelo mesmo renderizador usado no Android, rodando em computador e sem placa de vídeo.
- A versão 0.7 rodou no S24 Ultra, perto de 30 quadros por segundo. **Ainda não há medição da 0.8 nem da 0.9 em um celular.** O Porto Azul desenha de 65 mil a 250 mil triângulos por vista, menos que a Vila e o Festival, mas a fluidez real só aparece no aparelho: Ajustes › Gráficos › Relatório de fluidez mostra os números de cada lugar.

## Licenças

Modelos, sons e música são originais. As fotografias de materiais (Poly Haven) e os corpos de base das pessoas (MakeHuman) são de domínio público, as fontes usam a licença OFL e o Godot, a MIT. Todas permitem vender o jogo. A lista completa está em [LICENCAS.md](LICENCAS.md).
