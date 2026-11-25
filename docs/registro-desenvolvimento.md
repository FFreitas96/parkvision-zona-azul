# Registro do Desenvolvimento

Problemas encontrados e soluções adotadas, com data (item 28 da documentação).

## 24/11/2026: primeiros testes com vídeos públicos

Vídeos usados, de licença livre (Mixkit License), guardados em `videos/` e fora do Git:

| Arquivo | Origem | Conteúdo |
| --- | --- | --- |
| `mixkit_47958.mp4` | [mixkit.co, vídeo 47958](https://mixkit.co/free-stock-video/seemingly-endless-view-of-a-rental-car-park-47958/) | estacionamento lotado, vista elevada e oblíqua, câmera em movimento (drone) |
| `mixkit_35890.mp4` | [mixkit.co, vídeo 35890](https://mixkit.co/free-stock-video/cars-and-people-passing-in-a-parking-lot-35890/) | câmera fixa, carros passando e um caminhão parado o tempo todo |

### Problema 1: veículos pequenos na imagem não são detectados com a entrada de 640 pixels

No estacionamento lotado (quadro 1280x720), o YOLOv8n detectou 6 veículos com `tamanho_entrada` 640 e 72 com 1280. Trocar de modelo não resolveu: o YOLOv8s achou 3 veículos em 640 e 38 em 1280. Na câmera fixa, o caminhão parado ao fundo só foi detectado em 1280.

| Modelo | Entrada | Veículos detectados | Tempo por quadro (CPU) |
| --- | --- | --- | --- |
| YOLOv8n | 640 | 6 | 73 ms |
| YOLOv8n | 1280 | 72 | 121 ms |
| YOLOv8s | 640 | 3 | 92 ms |
| YOLOv8s | 1280 | 38 | 323 ms |

**Causa.** O modelo reduz o quadro para o tamanho de entrada. Em 640, um carro distante fica com poucos pixels.

**Solução proposta.** Manter 640 como padrão e escolher o valor com o vídeo do trecho real. Se os carros mais distantes do trecho não forem detectados, usar 1280 (o pipeline completo rodou a 6,7 FPS sem janela, acima dos 5 FPS do RNF02, mas com pouca folga). Outras opções: aproximar ou elevar a câmera, ou recortar a imagem só na região das vagas.

### Problema 2: com veículos muito juntos, o ponto de referência cai na vaga vizinha

No estacionamento lotado, as caixas se sobrepõem, e o centro da base de uma caixa às vezes fica dentro da vaga da frente. É o risco "ângulo ruim e oclusão" do item 25.

**Solução proposta.** Câmera o mais alta possível, para a vista ficar mais próxima de cima, e polígonos desenhados sobre a área do chão onde as rodas de trás ficam. Verificar no V1 com o trecho real.

### Teste do filtro temporal (RF04): aprovado

No vídeo de câmera fixa, com `tamanho_entrada` 1280, a vaga de teste na faixa por onde os carros só passam ficou livre o tempo todo, e a vaga sob o caminhão parado ficou ocupada desde o início (100% de ocupação). Parâmetros: 5 FPS e 15 quadros para ocupar.

### Limitação dos vídeos públicos

Os bancos de vídeo gratuitos têm quase só tomadas curtas (10 a 60 s), com drone em movimento ou closes. Nenhum dos vídeos encontrados mostra câmera fixa com carros estacionando e saindo de vagas por vários minutos, então o cronômetro e a validação continuam dependendo da filmagem da equipe. Pexels e Pixabay bloqueiam download automático; esses vídeos devem ser baixados pelo navegador.

## 24/11/2026: testes com o VIRAT Video Dataset (Release 2.0, Kitware)

Termo de uso aceito pela equipe em data.kitware.com. Os vídeos não podem ser redistribuídos e ficam fora do Git. Cenas escolhidas pelas miniaturas do menor clipe de cada uma das 11 cenas:

| Cena | Conteúdo | Uso |
| --- | --- | --- |
| 0500 | rua com carros estacionados em paralelo no meio-fio, câmera alta e distante, 1920x1080 | mais parecida com a Zona Azul |
| 0503 | estacionamento com vagas pintadas, poucos carros, câmera mais próxima, 1920x1080 | vagas mudando de estado |

### Problema 3: detecção de carro parado falha em alguns quadros

Com polígonos desenhados sob cada veículo do primeiro quadro, medimos em quantos quadros (5 por segundo) cada carro parado foi detectado:

| Clipe | Entrada | Carros parados detectados em pelo menos 90% dos quadros | Maior sequência de falhas |
| --- | --- | --- | --- |
| 0500 (28 s) | 640 | 1 | 4 quadros |
| 0500 (28 s) | 1280 | 7 | 5 quadros (1 s) |
| 0503 (36 s) | 640 | 3 | 1 quadro |
| 0503 (36 s) | 1280 | 5 | 5 quadros (1 s) |

**Consequência.** O RF04 exige quadros consecutivos. Um carro detectado em 92% dos quadros tem cerca de 29% de chance (0,92 elevado a 15) de completar 15 quadros seguidos em cada janela, então a confirmação demora e o início da permanência é datado no começo da última sequência sem falha. Com 80% de detecção, a chance cai para cerca de 4% por janela.

**Solução proposta (a decidir).** Trocar "N quadros consecutivos" por "pelo menos X% dos últimos N quadros", o que exige ajustar o texto do RF04.

### Problema 4: falsos positivos fora das vagas e veículos parados no trânsito

Em 1280, barreiras de obra da cena 0500 foram detectadas como veículos. Como só contam pontos dentro dos polígonos, isso só afeta vagas que tenham esse tipo de objeto em cima. Na mesma cena, carros param no semáforo ao lado das vagas: se o polígono invadir a faixa de rolamento, um carro parado no sinal por mais de 3 s ocupa a vaga.

**Solução proposta.** Polígonos justos na faixa de estacionamento e um tempo de confirmação maior (por exemplo, 60 s). Como o evento é datado no início da sequência, confirmar mais devagar não altera a permanência gravada, só o atraso no painel.

### Conclusão sobre a resolução

Nas duas cenas, gravadas em 1920x1080, a entrada de 1280 detectou bem mais carros parados que a de 640. O padrão de 640 só é suficiente com a câmera próxima do trecho.

## 24/11/2026: comparação de regras de ocupação nos vídeos longos do VIRAT

Vídeos: `VIRAT_S_050000_01_000207_000361` (rua, 154 s) e `VIRAT_S_050301_01_000083_000320` (estacionamento, 236 s), YOLOv8n com entrada 1280, 5 quadros por segundo. Nenhum carro chega ou sai das vagas nesses trechos; o movimento é do trânsito. A imagem foi dividida em células de 60 px: células com ponto de referência em pelo menos 70% dos quadros contam como carro parado, e células com 2% a 30% contam como trânsito. A detecção média nas células paradas foi de 95%.

| Regra | Rua: parados confirmados (atraso) | Rua: trânsito marcado como ocupado | Estacionamento: parados confirmados (atraso) | Estacionamento: trânsito marcado como ocupado |
| --- | --- | --- | --- | --- |
| 15 consecutivos (3 s, atual) | 8/8 (2,8 s) | 1/34 | 6/6 (3,1 s) | 7/48 |
| 80% de 15 (3 s) | 8/8 (2,8 s) | 4/34 | 6/6 (2,8 s) | 9/48 |
| 300 consecutivos (60 s) | 4/8 (66 s) | 0/34 | 3/6 (62 s) | 0/48 |
| 80% de 300 (60 s) | 8/8 (60 s) | 0/34 | 6/6 (60 s) | 0/48 |

**Conclusão.** Com 3 s de confirmação, a regra de porcentagem não melhora nada e marca um pouco mais de trânsito como ocupado. O que elimina os falsos positivos do trânsito é aumentar o tempo de confirmação. Com 60 s, porém, a regra de quadros consecutivos deixa de confirmar metade dos carros parados, porque uma falha de detecção em 300 quadros é quase certa. A regra de porcentagem só é necessária para tornar viável a confirmação longa.

**Limitações.** As células de trânsito cobrem a imagem toda, e não só vagas demarcadas, então superestimam os falsos positivos de um trecho real. Os vídeos não têm chegadas nem saídas, então a liberação e o cronômetro não foram testados aqui.

## 24/11/2026: vídeo com vista vertical (de cima) não funciona com o YOLO pré-treinado

Vídeo: `carPark.mp4` do repositório [verjin-dev/Car_Parking_Space_Detection](https://github.com/verjin-dev/Car_Parking_Space_Detection) (licença MIT do repositório; o mesmo vídeo circula em tutoriais e sua origem não está documentada, então não deve ser exibido na apresentação), salvo como `videos/github_verjin_carPark.mp4`. Estacionamento filmado por drone na vertical, 1100x720, 28 s.

| Modelo | Confiança mínima | Veículos detectados | Outras detecções |
| --- | --- | --- | --- |
| YOLOv8n | 0,35 | 0 | 1 pia |
| YOLOv8n | 0,05 | 0 | micro-ondas, fornos, pias |
| YOLOv8s | 0,35 | 0 | nenhuma |
| YOLOv8s | 0,05 | 0 | tigelas, copos, garrafas |

**Causa.** O YOLOv8 pré-treinado aprendeu com o conjunto COCO, de fotos tiradas na altura de uma pessoa. Visto de cima, o teto de um carro não se parece com nenhum carro que o modelo viu. Por isso os projetos do GitHub que usam esse vídeo classificam cada vaga pela contagem de pixels, e não com detecção de objetos.

**Decisão para a filmagem.** A câmera deve ficar elevada, mas **oblíqua** (vendo a lateral ou a traseira dos carros), como nos vídeos do VIRAT que funcionaram, e nunca apontada na vertical. Isso confirma a orientação do item 12 ("visão oblíqua do trecho"). Uma vista de cima só funcionaria com treino próprio, que está no escopo negativo.

### Outras fontes verificadas no GitHub

A maioria dos repositórios de detecção de vagas não guarda vídeos (só código, com demonstrações no YouTube ou imagens no Google Drive). O tópico `parking-slot-detection` não trouxe nenhum vídeo. O dataset do Roboflow `yolo-ck9oq/parking-lot-monitoring-system` bloqueia acesso automático e precisa ser avaliado pelo navegador.

## 24/11/2026: acerto por vaga no CNRPark-EXT

Dataset [CNRPark-EXT](http://cnrpark.it) (licença ODbL 1.0): 4.081 fotos de 9 câmeras oblíquas de um estacionamento em Pisa, com sol, céu nublado e chuva, e 144.965 vagas marcadas como livre ou ocupada. Script: `python -m software.metricas.cnrpark videos/cnrpark --tamanhos 640 1280`. Resumo completo em `data/cnrpark_resultado.csv`.

As vagas do dataset são quadrados sobre o corpo do carro, e não polígonos no chão como os da nossa demarcação. Por isso foram medidos dois pontos de referência: a base da caixa (regra do sistema) e o centro da caixa (equivale a um polígono desenhado onde o carro aparece na imagem).

| Entrada | Ponto | Acerto | Precisão (ocupada) | Revocação (ocupada) |
| --- | --- | --- | --- | --- |
| 640 | base | 67,7% | 98,3% | 41,7% |
| 640 | centro | 87,6% | 99,6% | 77,8% |
| 1280 | base | 69,9% | 98,5% | 45,7% |
| 1280 | centro | **89,1%** | 99,5% | 80,4% |

Entrada 1280 e ponto no centro, por clima: chuva 90,1%, nublado 92,5%, sol 86,0%. Por câmera: de 91,1% a 93,2% nas câmeras 4 a 9, e de 74,4% a 84,1% nas câmeras 1 a 3.

**Conclusões.**

1. **Quando o sistema diz "ocupada", quase sempre acerta (precisão de 99,5%).** Os erros são vagas ocupadas dadas como livres (revocação de 80%): carros que o YOLO não detectou.
2. **A posição do polígono em relação ao ponto de referência pesa mais que a resolução.** Trocar a base pelo centro subiu o acerto em cerca de 20 pontos; trocar 640 por 1280 subiu cerca de 2 pontos. Na demarcação, o polígono deve cobrir a região da imagem onde fica a base do carro vista pela câmera, e não só as faixas pintadas no chão.
3. **Sol foi o pior clima** (86,0%), provavelmente pelas sombras fortes. Chuva não piorou o resultado.
4. **O ângulo de câmera muda tudo.** As câmeras 4 a 9, que veem fileiras de carros de cima e de lado, passaram da meta de 90%; as câmeras 1 a 3, com carros distantes ou muito próximos e cortados pela borda da imagem, ficaram abaixo.
5. O resultado geral (89,1%) ficou logo abaixo da meta de 90% do RNF04, com fotos isoladas. Em vídeo, a janela de 60 s com 80% de presença suaviza falhas ocasionais, mas não recupera um carro que o YOLO nunca detecta.

### Limiar de confiança (CNRPark-EXT, entrada 1280, ponto no centro)

O YOLO rodou uma vez com confiança 0,10 e as caixas foram filtradas por limiares maiores (`--confiancas 0.1 0.15 0.2 0.25 0.3 0.35`, resumo em `data/cnrpark_confianca.csv`). O limiar de 0,35 reproduziu o teste anterior (89,1%).

| Confiança mínima | Acerto | Precisão (ocupada) | Revocação (ocupada) | Sol | Nublado | Chuva |
| --- | --- | --- | --- | --- | --- | --- |
| 0,35 (atual) | 89,1% | 99,5% | 80,4% | 86,0% | 92,5% | 90,1% |
| 0,30 | 90,0% | 99,5% | 82,1% | 87,2% | 93,2% | 90,9% |
| 0,25 | 90,9% | 99,5% | 83,8% | 88,3% | 93,9% | 91,7% |
| 0,20 | 91,8% | 99,5% | 85,4% | 89,5% | 94,5% | 92,4% |
| 0,15 | 92,6% | 99,5% | 87,0% | 90,5% | 95,0% | 93,3% |
| 0,10 | 93,5% | 99,4% | 88,7% | 91,8% | 95,5% | 94,1% |

**Conclusão.** Baixar o limiar recupera carros perdidos sem quase nenhum falso positivo: a precisão ficou em 99,4% a 99,5% em todos os limiares, porque só contam detecções com o ponto dentro de uma vaga. Com 0,20, as câmeras 4 a 9 ficaram entre 94,2% e 95,4%.

**Ressalva.** O CNRPark-EXT é um estacionamento fechado, com quase nada além de carros dentro das vagas. Numa rua da Zona Azul há pedestres, motos em trânsito, lixeiras e barreiras de obra (que o YOLO já confundiu com veículos na cena 0500 do VIRAT). Com limiar baixo, esses objetos podem virar falsos positivos dentro das vagas; a janela de 60 s descarta os passageiros, mas não os parados. O limiar deve ser confirmado com a filmagem da equipe.

## 24/11/2026: primeiro uso da ferramenta de demarcação

**Problema 5: cliques não marcavam pontos.** O título da janela tinha acentos ("demarcação"). No Windows, o OpenCV associava o mouse e a imagem a janelas diferentes. **Solução:** título sem acentos (commit `ad17c9b`). Depois disso, a demarcação funcionou.

**Teste com 6 vagas demarcadas pelo usuário** na cena 0500 do VIRAT (rua), quadro aos 70 s, entrada 1280, confiança 0,20:

| Vaga | Tipo | Real | Sistema | Motivo |
| --- | --- | --- | --- | --- |
| V01 | carro | ocupada | ocupada | ponto da base do carro dentro do polígono |
| V02 | carro | ocupada | **livre** | o polígono cobre o corpo da pickup; o ponto da base ficou logo abaixo da borda |
| V03 | moto | ocupada | ocupada | quem ocupou foi o ponto da **van** à frente, e não a moto (encoberta pela van) |
| V04 | carro | ocupada | ocupada | ponto da base dentro do polígono |
| V05 | carro | ocupada | **livre** | mesmo caso da V02 |
| V06 | moto | livre | livre | faixa vazia |

**Problema 6: objetos de obra detectados como caminhão com confiança baixa.** Com o limiar de 0,20, dois cones (confiança 0,21 e 0,25) e uma barreira (0,30) foram detectados como "caminhão". Estavam fora das vagas e não afetaram o resultado, mas é o risco previsto na escolha do limiar: um cone dentro de uma vaga da Zona Azul a marcaria como ocupada.

**Lições para a demarcação do trecho real.**
1. Desenhar o polígono **mais abaixo**, cobrindo a ponta do veículo mais próxima da borda inferior da imagem, onde o sistema coloca o ponto de referência. O painel mostra esses pontos em branco: o jeito prático é rodar o painel, ver onde os pontos caem e ajustar.
2. Em vagas de moto atrás de carros, a moto pode ficar encoberta, e a vaga ser ocupada pelo ponto do carro vizinho.

**Melhoria e novo teste.** A ferramenta de demarcação passou a mostrar em amarelo os pontos de referência dos veículos detectados no quadro (commit `89c05f9`). Com ela, o usuário redesenhou as vagas da mesma cena e o painel acertou **6 de 6** (antes, 4 de 6): 5 vagas com veículo ocupadas e a vaga vazia na pista livre, a 6,0 FPS com o painel aberto.
