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

## 25/11/2026: calibração em vídeo do Pexels com carros entrando e saindo

Vídeo: Pexels 14286402 (licença Pexels), salvo como `videos/pexels_14286402.mp4`. Drone parado no ar com vista **oblíqua** de um estacionamento grande, 3840x2160, 30 FPS, 119 s, com cerca de 250 carros visíveis. Durante o vídeo, 5 carros saem das vagas e 3 chegam. O drone deriva entre 12 e 36 px (em 4K) ao longo do vídeo.

Outros vídeos verificados e descartados: Pexels 12125602 (drone na vertical: 0 ou 1 veículo detectado), `dlp_annotation.mp4` (vertical e com caixas já desenhadas na imagem) e os vídeos dos repositórios SoftServeInc/smartparking (fotos em sequência, sem movimento contínuo) e verjin-dev/Car_Parking_Space_Detection (o mesmo `github_verjin_carPark.mp4` já testado).

**Vagas** (`config/vagas.pexels_14286402.json`, 28 vagas). V01 a V19 foram geradas automaticamente a partir de caixas paradas no mesmo lugar ao longo do vídeo (yolov8s, 1920, um quadro a cada 2 s) e escolhidas em três grupos: 5 com saída de carro, 9 com carro detectado em 90% ou mais dos quadros e 5 com carro parado detectado só em parte dos quadros. V20 a V28 foram demarcadas pelo usuário: 4 carros sem ponto amarelo na fileira mais próxima da câmera, 3 vagas vazias e 2 que recebem carro no fim do vídeo. Como as vagas automáticas saem do próprio detector, as manuais evitam que a avaliação fique inflada.

**Gabarito.** Estado real de cada vaga conferido em recortes do vídeo, com o instante de cada troca. Os 3 s em volta de cada troca, com o carro manobrando, ficaram fora da avaliação.

**Acerto por vaga quadro a quadro, sem o filtro temporal** (1 quadro/s, 28 vagas, 3.276 verificações):

| Modelo | Entrada | Confiança | Acerto | Ocupada vista como livre | Livre vista como ocupada |
| --- | --- | --- | --- | --- | --- |
| YOLOv8n | 1280 | 0,20 (padrão) | 61,5% | 1.252 | 9 |
| YOLOv8n | 1280 | 0,10 | 75,0% | 792 | 27 |
| YOLOv8n | 1920 | 0,10 | 77,7% | 721 | 8 |
| YOLOv8s | 1920 | 0,20 | 78,2% | 712 | 2 |
| YOLOv8s | 1920 | 0,10 | **82,4%** | 565 | 13 |
| YOLOv8s | 2560 | 0,10 | 77,4% | 712 | 29 |

Por vaga, com YOLOv8s, 1920 e 0,10: vagas vazias de 91% a 100%, carros estáveis de 93% a 100%, vagas com saída de 88% a 100%, carros intermitentes de 45% a 99%, e as 4 vagas da fileira mais próxima da câmera (V20 a V23) de 0% a 25%. Com o padrão, essas 4 vagas ficaram em 0%.

**Com o filtro temporal**, simulado sobre as mesmas detecções. Foram excluídos os primeiros 60 s (o filtro ainda não confirmou nenhuma ocupação), o atraso projetado depois de cada troca (60 s para ocupar, 30 s para liberar) e as vagas V20 a V23, sobrando 24 vagas:

| Configuração | `presenca_minima` 0,5 | 0,6 | 0,8 (padrão) |
| --- | --- | --- | --- |
| YOLOv8n, 1280, 0,20 (padrão) | 70,9% | 70,8% | 61,0% |
| YOLOv8s, 1920, 0,10 | 96,8% | 96,1% | 94,2% |

**Desempenho.** Inferência em CPU num quadro 4K: cerca de 0,1 s com YOLOv8n em 1280 e cerca de 0,8 s com YOLOv8s em 1920, o que dá cerca de 1,2 quadro por segundo e não atende o RNF02 (5 quadros por segundo com YOLOv8n).

**Conclusões.**
1. **Cena ampla com carros pequenos pede modelo e entrada maiores.** Com drone alto e cerca de 250 carros no quadro, o padrão perde mais da metade dos carros. YOLOv8s em 1920 com confiança 0,10 passa da meta do RNF04 (90%) sem mudar os 80% de presença do RF04. Esses parâmetros ficaram salvos em `config/parametros.pexels.json`.
2. **Entrada maior que 1920 piorou.** Em 2560 e 3840, os dois modelos encontraram menos carros.
3. **A borda do quadro com vista quase vertical não funciona**, com qualquer configuração. É o mesmo problema do vídeo do verjin: a regra de câmera oblíqua vale também para as bordas da imagem, e vagas nessa região não devem ser demarcadas.
4. **Detecção intermitente é o principal erro com o filtro.** Carros parados detectados em menos de 80% dos quadros nunca ficam ocupados. Baixar a confiança reduziu esse problema mais do que baixar a `presenca_minima`.

**Decisão.** A configuração padrão (YOLOv8n, 1280, 0,20) continua, porque a Zona Azul é filmada de perto, com poucas vagas e carros grandes na imagem, como no CNRPark-EXT (91,8%) e no VIRAT, e porque o YOLOv8s em 1920 não atende o RNF02. A confiança de 0,20 também fica, pelo risco de cones serem detectados dentro das vagas (Problema 6). A configuração final será conferida com a mesma avaliação no vídeo do trecho real; se os carros ficarem pequenos na imagem, o perfil `parametros.pexels.json` é a alternativa já medida.

## 25/11/2026: rua com carros junto à calçada (cena próxima da Zona Azul)

Vídeo: Pexels 16796860 (licença Pexels). Rua com carros estacionados junto à calçada, filmada do alto de um prédio em frente, com câmera parada e vista **oblíqua**, 3840x2160, 30 FPS, 92 s. Os mesmos carros ficam estacionados o vídeo todo, e o trânsito passa na frente das vagas (4 carros cruzam a cena, um deles por dentro da borda de baixo da V04).

**Problema 7: vídeo que abre mas não decodifica.** O arquivo original abre no OpenCV, mas nenhum quadro é lido: a conversão de cor embutida no OpenCV não aceita a curva de transferência do vídeo (`log100`), comum em gravações HDR de celular. O `executar` encerrava a sessão sem processar nenhum quadro e sem mostrar erro. **Solução:** o `abrir_fonte` passou a ler o primeiro quadro dos arquivos e, se falhar, mostra um erro que sugere gravar com o HDR desligado ou converter o vídeo (commit `8541bdb`, com 2 testes novos). O vídeo foi convertido para 1920x1080 (`videos/pexels_16796860_1080p.mp4`), lendo pelo Media Foundation do Windows e gravando com o OpenCV. **Para o vídeo real:** gravar com o HDR do celular desligado, em 1080p e 30 FPS.

**Teste com a configuração padrão** (YOLOv8n, 1280, confiança 0,20, 5 quadros por segundo) e 4 vagas demarcadas pelo usuário (`config/vagas.pexels_16796860.json`):

| Vaga | Real | Detecção quadro a quadro (460 quadros) | Sistema |
| --- | --- | --- | --- |
| V01 | ocupada | 100% | ocupada o vídeo todo |
| V02 | ocupada | 100% | ocupada o vídeo todo |
| V03 | ocupada | 100% | ocupada o vídeo todo |
| V04 | ocupada | 100% | ocupada o vídeo todo |

O sistema completo rodou a 6,4 FPS sem janela. Os carros que passaram na frente não fizeram o detector perder nenhum carro estacionado, e o ponto de referência de nenhum deles caiu dentro de uma vaga. Em 21 quadros, uma vaga recebeu um segundo ponto de detecções fracas (confiança de 0,20 a 0,37): a frente do carro vizinho, uma bicicleta classificada como moto e um objeto pequeno. Numa vaga vazia, isso ficaria muito abaixo dos 80% de presença que o filtro exige.

**Conclusão.** Na cena mais parecida com a Zona Azul, a configuração padrão acertou todas as vagas, o que confirma a decisão de mantê-la. Este vídeo não tem chegadas nem saídas, nem vagas vazias; a troca de estado só foi testada no vídeo do drone, e deve ser conferida no vídeo real.

## 25/11/2026: troca rápida de carro na mesma vaga

**Problema 8: duas permanências fundidas em uma.** Se um carro saía e outro entrava antes dos 30 s de `segundos_para_liberar`, o sistema tratava a ausência como falha de detecção. Numa simulação, dois carros de cerca de 600 s viraram uma permanência de 1.200 s, o que poderia gerar alerta falso de mais de 2 horas.

**Solução.** Depois de pelo menos 5 s vazia, o veículo que volta é comparado com o que estava na vaga: correlação entre miniaturas em tons de cinza do miolo da caixa (`software/deteccao/aparencia.py`), pela mediana de 5 s. Abaixo de `semelhanca_mesmo_carro`, a permanência anterior é encerrada no instante em que a vaga esvaziou. A miniatura fica só na memória (RNF06).

**Escolha da medida** (CNRPark-EXT, 2.493 pares do mesmo carro e 419 trocas, fotos com 30 minutos de intervalo): tons de cinza 24x24 teve AUC 0,955, cor 12x12 teve 0,955 e histograma HSV, 0,789.

| Limiar | Trocas percebidas | Mesmo carro visto como outro |
| --- | --- | --- |
| 0,4 | 40,8% | 2,1% |
| 0,5 | 54,9% | 3,0% |
| **0,6** | **70,6%** | **5,0%** |
| 0,7 | 85,4% | 8,4% |

Em intervalos curtos o mesmo carro varia menos: abaixo de 0,6 em 1,1% (Pexels 16796860) e 1,6% (VIRAT 0500) das comparações de um quadro. No vídeo do Pexels, com falha de 15 s simulada, nenhum de 12 casos do mesmo carro foi separado, e 24 de 36 trocas simuladas (com a imagem do carro de outra vaga) foram percebidas.

**Limites.** Cerca de 3 em cada 10 trocas ainda passam (carros parecidos). Uma troca com menos de 5 s vazia não é verificada. Falta confirmar com uma troca real no vídeo do trecho, inclusive com mudança de luz e sombra.

## 25/11/2026: atraso acumulado na câmera ao vivo

**Problema 9: o painel ficava cada vez mais atrasado.** Com a detecção (cerca de 5 quadros por segundo) mais lenta que a câmera (30), os quadros não lidos se acumulavam na fila. Numa câmera HTTP simulada (MJPEG que guarda a fila), o atraso chegou a 25,5 s depois de 30 s de sessão. Os horários gravados no CSV ficariam errados do mesmo modo.

**Solução.** Ao vivo, uma thread lê a câmera sem parar e só o quadro mais novo é processado (`software/deteccao/fonte.py`). Na mesma simulação, o atraso ficou estável, em cerca de 0,1 s. Falta confirmar com o celular e a webcam reais (RF02).

## 25/11/2026: medição da permanência e reconexão da câmera

**Permanência (RF07).** O `validacao.py` só comparava livre ou ocupada. O novo comando `permanencia` compara carros cronometrados à mão com as permanências do CSV: encontradas, perdidas, a mais e erro da entrada, da saída e da duração (meta: erro médio de até 2 minutos). Ainda não há medição real, só testes com sessão simulada.

**Problema 10: a queda da câmera encerrava a sessão.** Uma leitura que falhava terminava o programa, arriscado num piloto de horas. **Solução:** ao vivo, a câmera é reaberta até voltar, e a janela continua respondendo. Testado com uma câmera HTTP simulada, fora do ar por 10 s; falta testar com o celular e a webcam reais.

**Durante a queda nada é visto.** Um intervalo sem quadros conta como ausência na comparação de aparência (uma troca de carro é percebida na volta) e zera a janela de ocupação. A permanência de quem continuou na vaga inclui a queda. Se o carro saiu durante a queda e a vaga voltou vazia, a saída é registrada no momento da volta, ou seja, com atraso.

## 06/12/2026: ponto de referência configurável

**Motivo.** No CNRPark-EXT (entrada 1280, confiança 0,20), o ponto na base da caixa acertou 71,0% e o centro da caixa, 91,8%. O 91,8% citado nas decisões anteriores é o do **centro**, enquanto o sistema usa a **base**. A diferença vem em parte da geometria do dataset: as vagas dele são quadrados sobre o corpo do carro, não polígonos no chão. Nos vídeos da Zona Azul (VIRAT, Pexels), com polígonos desenhados sobre o ponto amarelo, a base acertou (6 de 6 e 4 de 4).

**Mudança.** O parâmetro `altura_ponto_referencia` (`parametros.json`) define o ponto da caixa como fração da altura a partir do topo: 1,0 é a base (padrão, comportamento anterior), 0,5 é o centro. O `executar`, a ferramenta de demarcação (pontos amarelos) e o `cnrpark` (agora com base, 75% e centro) usam a mesma função (`detector.ponto_na_caixa`). Mudar o parâmetro exige redesenhar as vagas sobre os novos pontos amarelos. 4 testes novos (`tests/test_detector.py`).

**Pendente.** Medir base, 75% e centro no vídeo real do trecho, com a planilha de contagem manual, e fixar o valor de acordo com o acerto, a precisão e a revocação.
