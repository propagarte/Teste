# Drone Rush para Android

Versão nativa do Drone Rush, feita para o Galaxy S24 Ultra com Godot 4.8 (Vulkan) e modelos criados no Blender.
O plano completo, comparado item a item com o guia da V5, está em [docs/PLANO.md](docs/PLANO.md).

![Casa da varanda, na Vila do Sol](docs/imagens/porta.jpg)

| | |
|---|---|
| ![Avenida do Distrito Neon](docs/imagens/neon_avenida.jpg) | ![Pórtico do Distrito Neon](docs/imagens/neon.jpg) |
| ![Galeria do Distrito Neon](docs/imagens/neon_galeria.jpg) | ![Mercado do Distrito Neon](docs/imagens/neon_mercado.jpg) |
| ![Festival Aurora](docs/imagens/festival.jpg) | ![Banda no palco](docs/imagens/banda.jpg) |
| ![Corrida pela vila](docs/imagens/corrida.jpg) | ![Praça da Igreja](docs/imagens/igreja.jpg) |
| ![Nave Cometa no hangar](docs/imagens/hangar1.jpg) | ![Drone de corrida Raio no hangar](docs/imagens/hangar3.jpg) |

## Instalar no celular

1. Copie o `DroneRush.apk` para o S24 Ultra (Drive, WhatsApp ou cabo) e toque nele em **Meus Arquivos**.
2. O Android vai pedir para permitir a instalação por esse aplicativo. Autorize e toque em **Instalar**.
3. Se a tela avisar que o **Bloqueador automático** impediu a instalação, desligue-o em Configurações › Segurança e privacidade, instale e ligue de novo.

O jogo não usa internet, câmera nem microfone. A única permissão é a de vibração.

Quem já tem a versão 0.6 instala a nova por cima: recordes e ajustes continuam.

## O que tem no jogo

- **Três lugares sem interrupção de carga entre eles:** Vila do Sol, Festival Aurora e Distrito Neon.
- **Cinco modelos no Hangar:** o Falcão, as naves Cometa e Vórtice e os drones de corrida Raio e Flecha, cada um em seis cores. Todos voam igual: a escolha é pelo visual.
- **Duas pistas de corrida** de 14 arcos, com recorde e fantasma separados.
- **60 travessias** para encontrar: portas, arcos, pontes, a galeria, o átrio, a estação e outras.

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
| Mapa | Tocar no minimapa | Select | M |
| Reposicionar | Pausa › Reposicionar | Y | R |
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
python arte/sons.py jogo/audio
python arte/icone.py jogo
python ferramentas/importa.py   # prepara tudo para o Godot

# reflexo das ruas molhadas: fotografa o distrito dentro do jogo e junta as fotos
godot --path jogo --rendering-method mobile res://testes/reflexos.tscn -- pasta 0 1
python arte/neon_reflexos.py pasta

# testes de voo, colisão, travessias, corrida e treinamento; depois, os do Distrito Neon
godot --headless --path jogo --fixed-fps 60 res://testes/voo.tscn
godot --headless --path jogo --fixed-fps 60 res://testes/voo.tscn -- neon
godot --headless --path jogo --fixed-fps 60 res://testes/voo.tscn -- neon_corrida

# imagens de conferência
godot --path jogo --rendering-method mobile res://testes/captura.tscn -- pasta rua festival

# APK assinado, com os shaders já preparados (precisa de vídeo; sem monitor, use TELA="xvfb-run -a")
TELA=env GODOT=/caminho/do/godot ferramentas/gera_apk.sh
```

O APK usa a chave de teste `ferramentas/teste.keystore` (senha pública "android"). Ela serve só para instalar no seu aparelho. Para a Google Play será preciso criar uma chave própria e guardá-la fora do repositório.

## O que foi testado e o que não foi

- 63 verificações automáticas passam no motor do jogo: voo, freio, colisões, limites, travessias, as duas corridas, treinamento, toque com vários dedos, o voo da Vila ao Festival e do Festival ao Distrito Neon, o monotrilho e o trânsito sem batidas.
- O conteúdo do APK foi aberto fora do projeto, em Linux, e carrega até o fim sem arquivos faltando.
- As imagens foram geradas pelo mesmo renderizador usado no Android, rodando em computador e sem placa de vídeo.
- A versão 0.6 rodou no S24 Ultra. **A 0.7 ainda não rodou em um celular.** Falta medir nele a fluidez atrás do palco, na avenida e no mercado do Distrito Neon, além de aquecimento e controle Bluetooth.

## Licenças

Modelos, sons e música são originais. As fotografias de materiais (Poly Haven) e os corpos de base das pessoas (MakeHuman) são de domínio público, as fontes usam a licença OFL e o Godot, a MIT. Todas permitem vender o jogo. A lista completa está em [LICENCAS.md](LICENCAS.md).
