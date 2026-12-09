# ParkVision Zona Azul (ParkVision ZA)

Monitoramento de vagas do estacionamento rotativo do Centro de Campina Grande-PB por visão computacional.

| | |
| --- | --- |
| Integrantes | Ana Beatriz Belo de Assis Menezes, Felipe de Freitas Sales dos Santos e Irene Isley Silva de Vasconcelos |
| Curso | Bacharelado em Engenharia de Computação, IFPB, campus Campina Grande |
| Disciplina | Técnicas de Prototipagem |

## Descrição

O ParkVision ZA transforma uma câmera comum, apontada para um trecho de rua com Zona Azul, em um sensor de ocupação. O operador marca uma vez o contorno de cada vaga; o YOLOv8n detecta carros e motos e o sistema decide, vaga por vaga, se ela está livre ou ocupada, cronometra a permanência e alerta quando passa do limite de 2 horas. Os eventos vão para CSV, de onde saem a taxa de ocupação, a permanência média e a validação contra a contagem manual.

## Problema

Falta visibilidade da ocupação da Zona Azul em tempo real: o motorista só descobre que a vaga está ocupada ao chegar, e o gestor não tem dados objetivos de ocupação, rotatividade e permanência acima do limite. Detalhes, dados de Campina Grande e requisitos no [documento final em PDF](docs/ParkVision%20Zona%20Azul%20CG%20-%20Documentacao%20do%20Projeto%20-%20final.pdf).

## Arquitetura

```text
câmera ──> captura (OpenCV) ──> detecção (YOLOv8n) ──> regras de vaga ──> painel do operador
                                                        (polígonos,        (janela OpenCV)
                                                         filtro temporal, ──> CSV de eventos ──> resumo e validação
                                                         cronômetro)
```

| Módulo | Função | Requisitos |
| --- | --- | --- |
| `software/demarcacao/` | ferramenta de demarcação e leitura/gravação de `config/vagas.json` | RF01 |
| `software/deteccao/fonte.py` | entrada de vídeo, webcam ou celular | RF02 |
| `software/deteccao/detector.py` | YOLOv8n, ponto de referência na caixa, por padrão o centro da base (`altura_ponto_referencia`) | RF03 |
| `software/deteccao/estado.py` | filtro temporal, cronômetro e limite de permanência | RF04, RF07 |
| `software/deteccao/aparencia.py` | aparência do veículo, para perceber troca de carro na vaga | RF07 |
| `software/painel/` | cores das vagas, contador de vagas livres e alertas | RF05, RF06 |
| `software/metricas/registro.py` | CSV de eventos | RF08 |
| `software/metricas/resumo.py` | ocupação e permanência média por vaga | RF09 |
| `software/metricas/validacao.py` | planilha de contagem manual, métricas de acerto e erro da permanência | RF07, RNF04 |
| `software/metricas/cnrpark.py` | acerto por vaga no dataset público CNRPark-EXT, por câmera e por clima | RNF04 |
| `software/executar.py` | programa principal | |

## Hardware

Celular Android (câmera Full HD) ou webcam, notebook sem placa de vídeo dedicada e suporte ou tripé. Não há microcontrolador: a solução é de software sobre vídeo.

## Software

Python 3.11 ou superior (exigido pelo pandas, NumPy e PyTorch das versões fixadas), OpenCV, Ultralytics YOLOv8n, pandas e pytest. Custo de software: R$ 0,00. O YOLOv8 tem licença AGPL-3.0, o que exige publicar o código se o sistema for distribuído.

## Instalação

```powershell
python -m venv .venv
.venv\Scripts\activate          # Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Na primeira execução, o Ultralytics baixa o modelo `yolov8n.pt` (6 MB) para a pasta do projeto.

> Se o projeto estiver numa pasta do OneDrive, crie o ambiente virtual fora dela (ex.: `python -m venv C:\Users\<voce>\.venvs\parkvision-za`) para o OneDrive não sincronizar o PyTorch.

## Demonstração rápida

Com o vídeo `VIRAT_S_050301_01_000083_000320.mp4` do [VIRAT Video Dataset](https://data.kitware.com/#collection/56f56db28d777f753209ba9f) (exige aceitar o termo de uso) salvo em `videos/`, o arquivo `config/vagas.virat_0503.json` já traz 10 vagas demarcadas (8 com carro parado e 2 na pista):

```powershell
python -m software.executar --fonte videos\VIRAT_S_050301_01_000083_000320.mp4 --vagas config\vagas.virat_0503.json
```

As vagas começam verdes e ficam vermelhas depois de cerca de 45 s, o tempo da janela de confirmação; o cronômetro conta desde o início do vídeo.

## Como usar

Todos os comandos são executados na raiz do repositório.

**1. Demarcar as vagas** sobre um quadro do vídeo (ou da câmera, com `--fonte 0`):

```powershell
python -m software.demarcacao.demarcar --fonte videos\sessao_A.mp4 --segundo 30
```

Clique nos cantos de cada vaga, feche com Enter ou botão direito, use `t` para alternar entre carro e moto, `z` para desfazer e `s` para salvar em `config/vagas.json`. Os pontos amarelos são os pontos de referência dos veículos detectados no quadro: desenhe cada polígono cobrindo o ponto amarelo do veículo estacionado na vaga, ou a vaga não será marcada como ocupada. Se a resolução do vídeo mudar depois, os polígonos são reescalados automaticamente.

Para uma fileira de vagas iguais (comum em estacionamentos), clique nos 4 cantos em volta da fileira inteira, os 2 primeiros no lado onde as vagas se repetem, digite a quantidade e aperte `d`. A divisão respeita a perspectiva da câmera. Confira se cada polígono cobre o ponto amarelo.

**2. Monitorar:**

```powershell
# vídeo gravado, datando os eventos pela hora real da gravação
python -m software.executar --fonte videos\sessao_A.mp4 --inicio "2026-11-03 09:00:00"

# webcam ou celular (app IP Webcam, por exemplo)
python -m software.executar --fonte 0
python -m software.executar --fonte http://192.168.0.10:8080/video

# processar sem janela, mais rápido, para os vídeos longos das sessões
python -m software.executar --fonte videos\sessao_A.mp4 --inicio "2026-11-03 09:00:00" --sem-janela
```

Se a webcam ou o celular cair, o sistema tenta reconectar até o sinal voltar (`q` ou Ctrl+C encerra). O que aconteceu na vaga durante a queda não é visto.

No painel, `p` pausa e `q` encerra. Ao fim, o sistema grava `data/eventos_<data>.csv` e `data/resumo_<data>.csv` e mostra o resumo e a média de FPS. O resumo também pode ser refeito a qualquer momento com `python -m software.metricas.resumo data\eventos_<data>.csv`.

**3. Validar contra a contagem manual:**

```powershell
# gera a planilha com um instante a cada 5 minutos por vaga
python -m software.metricas.validacao modelo data\eventos_<data>.csv
# preencha a coluna status com livre ou ocupada, assistindo ao vídeo em tempo_video
python -m software.metricas.validacao comparar data\eventos_<data>.csv data\contagem_manual_<data>.csv
```

Mostra acerto, precisão e revocação da classe "ocupada" e a matriz de confusão, e salva a comparação linha a linha.

**4. Validar a permanência (RF07):** o comando `modelo` acima também cria `data/permanencias_manual_<data>.csv`. Cronometre pelo menos 5 carros, uma linha por carro, com o tempo do vídeo como H:MM:SS e a saída vazia se o carro ainda estava lá no fim:

```
vaga,entrada,saida
V01,0:02:10,0:14:35
V03,0:05:00,
```

```powershell
python -m software.metricas.validacao permanencia data\eventos_<data>.csv data\permanencias_manual_<data>.csv
```

Mostra quantas permanências o sistema encontrou, perdeu ou criou a mais e o erro médio da duração (meta: até 2 minutos). Duas permanências fundidas aparecem como uma encontrada, com erro grande, e uma perdida.

**Escolher o ponto de referência.** O `software.metricas.cnrpark` agora compara base, 75% e centro da caixa. Atenção: as vagas do CNRPark são quadrados sobre o corpo do carro, o que favorece o centro; nos vídeos da Zona Azul, com polígonos no chão, o melhor ponto deve ser medido com o `validacao` (acerto, precisão e revocação) trocando `altura_ponto_referencia` e rodando a mesma sessão.

**Desempenho na demonstração:** `--sem-janela` dá o maior FPS; com o painel aberto, reduza `largura_exibicao` ou `tamanho_entrada` se ficar abaixo de 5 FPS.

**Testes automatizados:** `python -m pytest`

## Parâmetros (`config/parametros.json`)

| Parâmetro | Padrão | Significado |
| --- | --- | --- |
| `modelo` | `yolov8n.pt` | troque por `yolov8s.pt` se a acurácia do n for insuficiente |
| `tamanho_entrada` | 1280 | resolução em que o YOLO analisa o quadro; 640 é mais rápido, mas perdeu veículos distantes nos testes |
| `altura_ponto_referencia` | 1,0 | ponto da caixa que decide a vaga, como fração da altura a partir do topo: 1,0 é a base (onde o carro toca o chão), 0,5 é o centro. Com câmera muito oblíqua, 0,75 ou 0,5 pode detectar mais carros; meça nos seus vídeos antes de mudar |
| `confianca_minima` | 0,20 | detecções abaixo disso são descartadas; 0,20 deu 91,8% de acerto no CNRPark-EXT contra 89,1% com 0,35 |
| `classes_veiculo` | carro, moto, ônibus, caminhão | classes do COCO consideradas veículo (caminhonetes às vezes saem como caminhão) |
| `taxa_processamento_fps` | 5 | quadros analisados por segundo de vídeo (0 = todos) |
| `segundos_para_ocupar` | 45 | janela de tempo observada antes de a vaga ficar ocupada |
| `presenca_minima` | 0,8 | fração mínima dos quadros da janela com veículo na vaga |
| `segundos_para_liberar` | 45 | tempo vazia para a vaga ficar livre e o cronômetro zerar |
| `semelhanca_mesmo_carro` | 0,6 | abaixo disso, o veículo que volta é outro carro e o cronômetro recomeça |
| `segundos_verificar_troca` | 5 | ausência mínima para comparar o veículo, e duração da comparação |
| `limite_permanencia_min` | 120 | limite da Zona Azul; reduza para 2 no teste do RF05 |
| `largura_exibicao` | 1280 | largura máxima da janela do painel |

A vaga fica ocupada quando há veículo em pelo menos `presenca_minima` dos quadros dos últimos `segundos_para_ocupar` segundos. A janela longa descarta carros parados no trânsito ou no semáforo, e a fração tolera as falhas curtas de detecção de um carro estacionado (ver `docs/registro-desenvolvimento.md`). Por isso o painel só fica vermelho cerca de 45 s depois da chegada, mas a permanência gravada conta desde a chegada. Os valores são pontos de partida e devem ser calibrados com o vídeo do trecho real.

Perfil alternativo `config/parametros.pexels.json` (`yolov8s.pt`, entrada 1920): para cenas amplas, com carros pequenos na imagem. Num estacionamento filmado por drone, subiu o acerto com o filtro de 61% para 94%, mas roda a cerca de 1,2 quadro por segundo em CPU, abaixo do RNF02. Use com `--parametros config/parametros.pexels.json`.

## Formato do CSV de eventos

`data_hora, t_video_s, evento, vaga, tipo, status, permanencia_s`, onde `evento` é `inicio_sessao`, `mudanca` ou `fim_sessao` e `status` é `livre`, `ocupada` ou `excedida` (acima do limite). Os eventos são datados no momento efetivo da mudança, e não no momento em que o filtro temporal a confirmou, para que a permanência gravada seja a real. O atraso de exibição no painel é o que o RNF03 mede.

Limitação: um veículo que já estava parado quando a sessão começou tem a permanência contada a partir do início da sessão.

## Trabalho em equipe

- **Vídeos fora do Git:** `videos/` e os formatos `*.mp4`, `*.avi`, `*.mov` e `*.mkv` são ignorados, por tamanho e por privacidade (RNF06). Cada integrante guarda os vídeos localmente; combinem um local compartilhado (Drive ou OneDrive) para as gravações das sessões.
- **Modelos e saídas:** `*.pt`, `*.onnx` e os CSVs `data/eventos_*.csv` e `data/resumo_*.csv` também ficam fora. O Ultralytics baixa o modelo na primeira execução.
- **Demarcação por vídeo:** cada vídeo tem seu arquivo `config/vagas.<nome_do_video>.json`. Versione o arquivo da gravação final junto com a contagem manual (`data/contagem_manual_*.csv`).
- **Fluxo:** a `main` fica estável. Cada tarefa vai numa branch (`feat/...`, `fix/...`) e entra por pull request. Antes de abrir, rode `python -m pytest`.
- **Commits:** em português, no padrão `feat:`, `fix:`, `docs:`, `chore:`.

## Situação atual

| Etapa | Situação |
| --- | --- |
| Software V2 (RF01 a RF09) | implementado, com 44 testes automatizados (`python -m pytest`): alerta de limite de permanência, detecção de troca de carro, ponto de referência configurável, tempos de 45 s para ocupar e liberar e detecção isolada ignorada na contagem de vaga vazia |
| Demonstração | cena de câmera pública de rua (Collingwood) com 10 vagas (`config/vagas.collingwood.json`) e limite de 10 min só para mostrar o amarelo (`config/parametros.collingwood.json`); 20 min de vídeo com 7 chegadas e 7 saídas registradas |
| Testes com dados públicos | Mixkit, VIRAT (cenas 0500 e 0503), CNRPark-EXT (71,0% de acerto por vaga com o ponto na base da caixa, regra do sistema, e 91,8% com o centro, confiança 0,20) e Pexels 14286402 (calibração com carros entrando e saindo); resultados em `docs/registro-desenvolvimento.md` |
| Validação | ferramenta pronta (`software.metricas.validacao`); o acerto em vídeo de rua ainda não foi medido contra contagem manual independente, e nenhuma permanência real acima de 2 horas foi observada |
| Desempenho (RNF02) | YOLOv8n com entrada 1280 em CPU, sem placa de vídeo: de 2,4 a 7,0 FPS conforme a cena e a máquina; na cena de Collingwood fica abaixo da meta de 5 FPS |
| Pendências | testar com um trecho real da Zona Azul de Campina Grande, avaliar motos estacionadas, validar a operação ao vivo (webcam e celular) e desfocar placas e rostos nos vídeos exibidos |
