# Drone Rush: do navegador para o Android

Este plano parte do guia da versão 5 e mostra o que já existe na versão nativa, o que falta e em que ordem fazer.

## Por que sair do navegador

No navegador, o jogo divide a memória e a GPU com o Chrome, recebe texturas sem a compressão do aparelho e fica preso ao WebGL 2. Como aplicativo, ele usa a GPU do S24 Ultra direto pelo Vulkan. Isso muda quatro coisas:

| | V5 no navegador | Versão nativa |
|---|---|---|
| Gráficos | WebGL 2 | Vulkan, com a GPU Adreno 750 inteira para o jogo |
| Texturas | Imagens comuns na memória | ASTC, o formato nativo do aparelho, com relevo e brilho por material |
| Física | Mesma linha de execução da tela | 120 cálculos por segundo, separados da imagem |
| Tela | Depende do navegador | Tela cheia, 60 ou 120 quadros por segundo |

## Ferramentas

- **Blender 5.3**: casas, igreja, ponte, árvores, drone, palco e público. Os modelos nascem de programas em Python (`arte/`), então mudar a altura de uma porta ou criar outro sobrado é editar um número e rodar de novo.
- **Godot 4.8**: o jogo em si. É gratuito, de código aberto e não cobra porcentagem das vendas.
- **Poly Haven e MakeHuman**: materiais fotografados e corpos de base, ambos de domínio público (veja `LICENCAS.md`).
- **Aparelho alvo**: Galaxy S24 Ultra (Snapdragon 8 Gen 3, tela de 3120 × 1440 a 120 Hz).

## O que mudou no visual

A V5 imitava um diorama em pixels. Esta versão usa materiais realistas: reboco, pedra, madeira, asfalto, tijolo e metal vêm de fotografias, com cor, relevo, rugosidade e sombra próprias. A luz que entra pelas portas e a das lâmpadas foi calculada no Blender e gravada nos modelos, o que dá aparência de luz real sem pesar no celular.

## O que entrou na versão 0.8

| Seu pedido | O que foi feito |
|---|---|
| Pessoas piscando perto do palco | Cada pessoa trocava de nível de detalhe junto com o grupo inteiro. Agora a troca é individual e feita na placa de vídeo |
| Pessoas diferentes de dia | Mesma causa: de dia aparecia a versão simplificada. Corrigido |
| 30 quadros por segundo | Público, casas, sombras, serra e Distrito Neon visto de longe com menos triângulos, sincronismo de tela corrigido e ajuste automático de qualidade mais esperto. Falta medir no aparelho |
| Trem flutuando | O monotrilho agora anda encostado na viga |
| Vale dos Trilhos | Bairro pronto, ligado por estrada à Vila, com trem a vapor, sete travessias e a terceira pista de corrida |
| Moedas ou Battle Royale | Os dois, nas quatro regiões |

## O que entrou na versão 0.9

| Item | O que foi feito |
|---|---|
| Porto Azul | Bairro pronto, ligado por estrada à Vila: cais com 495 contêineres, navio cargueiro, guindastes que descarregam, carretas, rebocador, armazéns, Mercado do Peixe, praia, píer e farol, com 11 travessias |
| Mar | Água aberta até o horizonte, com ondas, espuma na praia, ilhas e barcos |
| Corrida e partidas | Quarta pista de corrida e quinta região para moedas e Battle Royale |
| Som | Mar, gaivotas e buzina do navio |
| Menus | Regiões em duas colunas, porque a lista já não cabia na tela |

## O que entrou na versão 0.10

| Pedido | O que foi feito |
|---|---|
| Jogar com amigos por conexão local | Salas no mesmo Wi-Fi ou direto de um celular para o outro (Wi-Fi Direct), até oito pessoas, em voo livre, Battle Royale, moedas e corrida |
| Mais velocidade | Turbo de 1,85 vez a velocidade, com botão próprio, e velocidade do voo ajustável de 60% a 180% (o padrão subiu para 120%) |
| Brilho ao pegar moedas | Estouro dourado no lugar da moeda, e faíscas que voam até o contador |
| Sons fracos | Todos refeitos e nivelados, com volumes separados para drone, banda, música de fundo, efeitos e ambiente |
| Ruído do drone alto | Padrão em 40%, controle próprio, e recua sozinho perto do palco e dentro das construções |
| Músicas próprias | Uma por lugar, e a banda toca uma lista. O jogador troca pelas dele em Ajustes › Som e luz › Minhas músicas |
| Público do show | Braços que sobem e descem, conversas, palmas e luz de celular, trocando de tempos em tempos |
| Carros de ré | Todos andam de frente no Distrito Neon |
| Vão no monotrilho | Vagões encostados, também nas curvas |

## Comparação com o guia da V5

| Item da V5 | Situação na versão nativa |
|---|---|
| Voo estabilizado, 16 / 9 / 4 m/s, colisão de 64 × 34 cm | Pronto |
| Esquemas Personalizado e Modo 2 | Pronto |
| Toque com dois polegares, controle Bluetooth, teclado | Pronto |
| Zona morta, sensibilidade e teste dos eixos | Pronto |
| Pausar ao perder o foco ou desconectar o controle | Pronto |
| Primeira e terceira pessoa, lente de 65° a −90° | Pronto |
| Foco automático e desfoque Desligado, Suave, Cinema | Pronto |
| Altitude, velocidade, bússola, mira, alertas e minimapa | Pronto |
| Gráficos Leve, Normal, Detalhado | Pronto, com um nível Ultra a mais |
| Treinamento em seis etapas | Pronto |
| Corrida de 14 arcos, centro, recorde e fantasma | Pronta em quatro pistas: Vila do Sol, Distrito Neon, Vale dos Trilhos e Porto Azul |
| Cartão PNG da corrida | Fase 2 |
| Vila do Sol | Pronta, com 59 casas e 52 construções atravessáveis |
| Distrito Neon | Pronto, com 52 prédios, trânsito, monotrilho e 8 travessias |
| Vale dos Trilhos | Pronto, com estação, maria-fumaça, viaduto, oficina e 7 travessias |
| Porto Azul | Pronto, com navio, guindastes, mercado, praia, farol e 11 travessias |
| Ponte até o Festival | Pronta, 1 das 12 |
| Festival Aurora: palco, banda, telões, fogos, roda-gigante, público | Pronto |
| Os outros quatro bairros | Fases 3 e 4 |
| Voo livre sem interrupção entre bairros | Pronto entre a Vila, o Festival, o Distrito Neon, o Vale e o Porto |
| Hangar com seis cores | Pronto para os cinco modelos |
| Cometa e Vórtice | Prontos, junto com os drones de corrida Raio e Flecha |
| Rastro Eco por três centros | Pronto |
| Faísca e Aurora (vitrine e preços de teste) | Fase 5 |
| Corrida de moedas com sete rivais | Pronta: 90 segundos, moedas voltam em 7, desempate por quem chegou antes |
| Battle Royale com oito drones | Pronto: 100 de energia, 25 por acerto e por carga, anel que encolhe, tiro automático opcional |
| REC de até 30 segundos no Festival | Fase 2 |
| Jogar com amigos (novo, fora da V5) | Pronto em rede local: mesmo Wi-Fi ou direto de um celular para o outro, até oito pessoas |
| Turbo e velocidade ajustável (novo) | Pronto |
| Música por lugar e músicas do próprio celular (novo) | Pronto |
| Apagar os dados do jogador | Pronto |
| Pagamento real e lojas | Fase 5 |

## Fases seguintes

**Fase 1: medir de novo no seu S24 Ultra.** Voe um minuto em cada região e abra Ajustes › Gráficos › Relatório de fluidez. Uma foto dessa tela mostra se o peso está na placa de vídeo ou no processador, e em que lugar.

**Fase 2: completar a experiência atual.** Gravação de 30 segundos com o codificador de vídeo do Android, cartão da corrida, dificuldade dos rivais e ajustes de pilotagem a partir do seu teste.

**Fase 3: Estaleiro.** Navio em construção, dique seco e galpões, vizinho do Porto Azul e aproveitando o mar que já existe.

**Fase 4: mapa completo.** Obra Alta, Canteiro e Neo City, com as 12 pontes e os 912 × 912 m.

**Fase 5: lançamento.** Chave de assinatura definitiva, conta na Google Play, classificação indicativa, política de privacidade e LGPD, e as compras de Faísca e Aurora com confirmação em servidor.

## Decisões que são suas

1. **Dificuldade dos rivais.** Está no meio-termo: um piloto automático mediano venceu 44 de 84 batalhas simuladas. Diga se ficou fácil ou difícil na sua mão.
2. **Próximo bairro.** Sugiro a Obra Alta, porque traz voo vertical entre andares, andaimes e gruas, bem diferente do que já existe. O Estaleiro é a alternativa mais rápida, por aproveitar o Porto.
