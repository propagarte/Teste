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
- **Aparelho alvo**: Galaxy S24 Ultra (Snapdragon 8 Gen 3, tela de 3120 × 1440 a 120 Hz).

## O que mudou no visual

A V5 imitava um diorama em pixels. Esta versão usa materiais realistas: cada superfície tem cor, relevo, rugosidade e sombra própria. A luz que entra pelas portas e a das lâmpadas foi calculada no Blender e gravada nos modelos, o que dá aparência de luz real sem pesar no celular.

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
| Corrida de 14 arcos, centro, recorde e fantasma | Pronta em uma pista |
| Cartão PNG da corrida | Fase 2 |
| Vila do Sol | Pronta, com 59 casas e 52 construções atravessáveis |
| Ponte até o Festival | Pronta, 1 das 12 |
| Festival Aurora: palco, banda, telões, fogos, roda-gigante, público | Pronto |
| Os outros sete bairros | Fases 3 e 4 |
| Voo livre sem interrupção entre bairros | Pronto entre a Vila e o Festival |
| Hangar com seis cores | Pronto para o Falcão |
| Cometa e Vórtice | Fase 2 |
| Rastro Eco por três centros | Pronto |
| Faísca e Aurora (vitrine e preços de teste) | Fase 5 |
| Corrida de moedas com sete rivais | Fase 3 |
| Battle Royale com oito drones | Fase 4 |
| REC de até 30 segundos no Festival | Fase 2 |
| Apagar os dados do jogador | Pronto |
| Pagamento real e lojas | Fase 5 |

## Fases seguintes

**Fase 1: medir no seu S24 Ultra.** É a próxima etapa e depende de você. Instale o APK, ligue "Mostrar quadros por segundo" em Ajustes e voe da Vila ao Festival nos níveis Detalhado e Ultra. Os números que aparecerem decidem quanto detalhe ainda cabe.

**Fase 2: completar a experiência atual.** Gravação de 30 segundos com o codificador de vídeo do Android, cartão da corrida, Cometa e Vórtice, segunda pista e ajustes de pilotagem a partir do seu teste.

**Fase 3: três bairros e moedas.** Distrito Neon, Estaleiro e Vale dos Trilhos, reaproveitando ruas, vegetação e iluminação. A Corrida de moedas entra junto, com os pilotos virtuais.

**Fase 4: mapa completo e batalha.** Obra Alta, Canteiro, Porto Azul e Neo City, com as 12 pontes, os 912 × 912 m e o Battle Royale.

**Fase 5: lançamento.** Chave de assinatura definitiva, conta na Google Play, classificação indicativa, política de privacidade e LGPD, e as compras de Faísca e Aurora com confirmação em servidor.

## Decisões que são suas

1. **Estilo do drone.** O Falcão atual é um quadricóptero realista. Cometa e Vórtice eram naves na V5. Quer manter naves ou transformar em drones de corrida reais?
2. **Fotografia nos materiais.** Hoje todas as texturas são geradas por programa, sem licença de terceiros. Trocar as principais por materiais fotografados de uso livre (Poly Haven, ambientCG) aumentaria o realismo.
3. **Ordem dos bairros.** Sugiro o Distrito Neon primeiro, porque a noite já está pronta e rende boas imagens.
