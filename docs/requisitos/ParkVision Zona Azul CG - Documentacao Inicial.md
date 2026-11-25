# ParkVision Zona Azul CG - Documentação Inicial

Oct 13, 2026 · @Chat IFPB

O ParkVision monitora, em um trecho piloto de 10 a 20 vagas da Zona Azul do Centro de Campina Grande-PB, a ocupação e o tempo de permanência dos veículos, usando uma câmera, Python e YOLOv8, com custo de software de R$ 0,00.

## 1. Identificação do Projeto

| Campo | Informação |
| --- | --- |
| Nome do projeto | ParkVision Zona Azul: monitoramento de vagas do estacionamento rotativo do Centro de Campina Grande-PB por visão computacional |
| Sigla | ParkVision ZA |
| Integrantes | \[preencher com os nomes da equipe\] |
| Curso | Bacharelado em Engenharia de Computação, IFPB, campus Campina Grande |
| Disciplina | Técnicas de Prototipagem |
| Turma | \[preencher\] |
| Data | 13/10/2026 |
| Versão da documentação | 2.0, adaptação do ParkVision original para a Zona Azul de Campina Grande |

## 2. Descrição da Ideia do Projeto

No Centro de Campina Grande, as vagas da Zona Azul existem para girar: o motorista paga, fica no máximo duas horas e libera a vaga para o próximo. Na prática, quem chega ao Centro não sabe quais vagas estão livres, circula pelas ruas procurando e, quando não acha, estaciona em local irregular. Quem fiscaliza também não tem um retrato contínuo de quanto tempo cada veículo está parado.

O ParkVision ZA é um protótipo de software em Python que transforma uma câmera comum, apontada para um trecho de rua com Zona Azul, em um sensor de ocupação. O operador marca uma única vez o contorno de cada vaga sobre a imagem. A partir daí, o modelo YOLOv8 detecta carros e motos no vídeo e o sistema decide, vaga por vaga, se ela está livre ou ocupada.

O painel do operador mostra cada vaga em verde (livre) ou vermelho (ocupada), um contador do tipo "Vagas livres: 8 / 15" e um cronômetro de permanência. Quando um veículo passa do limite regulamentar de 2 horas, a vaga muda de cor para alertar o operador. Todos os eventos são gravados em arquivo CSV, de onde saem a taxa de ocupação e o tempo médio de permanência.

Os usuários previstos são a STTP e as entidades que operam a Zona Azul (monitoramento e planejamento), os comerciantes do Centro e, em uma versão futura, os próprios motoristas. Nesta etapa da disciplina, o usuário é o operador que acompanha o painel.

O diferencial está em três pontos: usa câmeras comuns em vez de um sensor por vaga, incorpora a regra local de 2 horas da Zona Azul e é validado com dados reais de uma pequena amostra do Centro, comparando o resultado do sistema com a contagem manual.

## 3. Contexto e Justificativa

Campina Grande tem uma frota registrada de 237.280 veículos para 419.379 habitantes, e o Centro concentra comércio, serviços e a Zona Azul, o estacionamento rotativo nas ruas. Os números abaixo sustentam por que monitorar essas vagas é relevante.

| Indicador | Valor | Fonte |
| --- | --- | --- |
| População | 419.379 habitantes em 2022, contra 384.737 em 2010 (+9%) | [IBGE, Censo 2022](https://www.ibge.gov.br/cidades-e-estados/pb/campina-grande.html); [Jornal da Paraíba](https://jornaldaparaiba.com.br/_/166142) |
| Área do município e densidade | 591,658 km² e 708,82 hab/km² | CEPS Brasil, com dados do [IBGE](https://cepsbrasil.com.br/pb/campina-grande/ibge) |
| Frota registrada em Campina Grande | 237.280 veículos em fev/2026, a 2ª maior da Paraíba | [A União, com dados do Detran-PB](https://auniao.pb.gov.br/noticias/caderno_paraiba/frota-de-veiculos-cresce-mais-que-a-populacao-paraibana-em-10-anos) |
| Frota da Paraíba | 1.809.823 veículos; motos, motonetas e ciclomotores: 862.410 (47,7%); carros: 672.867 (37,2%). Esta proporção é usada como estimativa para Campina Grande | A União (mesma matéria) |
| Veículos por habitante em Campina Grande | cerca de 0,57, ou 1 veículo para cada 1,8 habitantes (cálculo da equipe: frota 2026 dividida pela população 2022) | cálculo próprio |
| Fluxo de veículos no município | 3.376.363 em abril/2026 (cerca de 112,5 mil por dia, cálculo da equipe) e 4.172.265 em junho/2026 (+8,4% sobre junho/2025) | [STTP, via Jornal da Paraíba](https://jornaldaparaiba.com.br/_/219476) |
| Fluxo na região central | pico de 97 mil veículos em horário de maior movimento, antes de um feriadão decretado pela prefeitura | [STTP, via Jornal da Paraíba](https://jornaldaparaiba.com.br/_/129423) |
| Vagas de Zona Azul | cerca de 1.300 vagas (informação da equipe, a confirmar com a STTP); eram 1.110 em agosto de 2017. Divisão estimada: cerca de 1.067 vagas de carro e 233 de moto, mantendo a proporção de uma reportagem anterior (640 de carro e 140 de moto, total de 780) | informação da equipe; histórico de 2017: [STTP, via Jornal da Paraíba](https://jornaldaparaiba.com.br/cotidiano/vidaurbana/mais-tres-ruas-de-cg-passam-a-ter-estacionamento-zona-azul) |
| Regras da Zona Azul | permanência máxima de 2 horas, das 8h às 18h em dias úteis e das 8h às 12h aos sábados; infração grave de R$ 195,23 e 5 pontos na CNH (regras e horário mantidos, segundo a equipe; valor da multa citado em 2017, a confirmar) | mesma matéria da STTP |
| Operação | associações como a UCES, a RNP e a Cooperativa Paraibana de Pessoas com Deficiência, por convênios com a STTP | [Jornal da Paraíba](https://jornaldaparaiba.com.br/_/138917) |
| Tamanho do Centro | 1,60 km², medido pela equipe sobre o mapa e delimitado pela Avenida Canal e pelas ruas Raimundo Alves da Silva, João Alves de Oliveira, João Leôncio e Vigolvino Wanderley. Com 1.300 vagas, isso dá cerca de 810 vagas de Zona Azul por km² (cálculo da equipe) | medição da equipe |

A própria STTP reconhece o problema. Seu gerente de trânsito afirmou que a frota passou de 40.000 para 160.000 veículos em dez anos e que é impossível garantir estacionamento nas vias públicas para tantos veículos ([Portal do Trânsito](https://www.portaldotransito.com.br/noticias/boletim/denuncias/denuncia-faltam-vagas-de-estacionamento-nas-ruas-centrais-de-campina-grandepb/)). Um estudo da UFPB descreve a redução da mobilidade na área central, com malha viária radial-concêntrica e fluxo motorizado crescente ([UFPB](https://repositorio.ufpb.br/jspui/handle/tede/5817?mode=full)). Reportagens também registram motoristas que estacionam na calçada por não encontrarem vaga na Zona Azul ([Jornal da Paraíba](https://jornaldaparaiba.com.br/_/10456)).

**Soluções semelhantes e limitações.** Sensores ultrassônicos ou magnéticos em cada vaga custam caro para instalar e manter. A Zona Azul Digital de Campina Grande chegou a ser suspensa pela STTP após reclamações de falhas na operação ([Jornal da Paraíba](https://jornaldaparaiba.com.br/_/68809)). Outras cidades combinam aplicativo, agentes e veículos com leitura automática de placas, como em [Itatiba-SP](https://www.correiodamanha.com.br/nacional/sao-paulo/campinas/regiao-de-campinas/2026/04/amp/280571-itatiba-implanta-zona-azul-no-centro.html), o que exige contrato e infraestrutura fora do alcance de um projeto universitário.

**Contribuição do protótipo.** Mostrar, com uma câmera comum e software livre, que é possível medir ocupação e tempo de permanência em um trecho real do Centro e gerar dados que hoje não aparecem nas fontes públicas consultadas. Como os números de vagas e de fluxo vêm de anos diferentes, eles servem apenas como ordem de grandeza; a equipe deve confirmar os valores atuais com a STTP.

## 4. Definição do Problema

**Situação atual.** A Zona Azul do Centro de Campina Grande oferta vagas rotativas com limite de 2 horas. As reportagens consultadas descrevem a operação por associações conveniadas com a STTP e a fiscalização por agentes. O Centro recebe um fluxo diário muito superior ao número de vagas regulamentadas, e não existe um retrato público e contínuo de quais vagas estão livres ou de quanto tempo cada veículo permanece nelas.

**Problema identificado.** Falta visibilidade da ocupação em tempo real. O motorista só descobre que a vaga está ocupada depois de chegar, e o gestor não tem dados objetivos de ocupação, rotatividade e permanência acima do limite para planejar ou fiscalizar.

**Consequências.** Circulação extra de veículos em busca de vaga, tempo perdido, estacionamento irregular em calçadas, vagas ocupadas por mais de 2 horas e decisões sobre ampliação da Zona Azul tomadas sem medição.

**Solução proposta.** Um sistema de visão computacional que usa uma câmera fixa por trecho de rua, detecta veículos com YOLOv8 e informa o status de cada vaga e o tempo de permanência, validado em uma pequena amostra do Centro.

**Pergunta de projeto.** Como desenvolver um protótipo capaz de identificar, em tempo quase real e com custo de software zero, se as vagas de um trecho da Zona Azul de Campina Grande estão livres ou ocupadas e há quanto tempo, com acerto compatível com a contagem manual?

## 5. Público-Alvo

| Usuário ou público | Necessidade ou cenário de uso |
| --- | --- |
| Operador do sistema (STTP ou entidade que opera a Zona Azul) | Acompanha o painel do trecho monitorado, vê vagas livres e ocupadas e identifica veículos acima de 2 horas. É o usuário do protótipo desta etapa. |
| Gestores de mobilidade (STTP) | Usam o CSV de ocupação e permanência para medir rotatividade e embasar a ampliação ou o reordenamento das vagas. |
| Comerciantes e frequentadores do Centro | Beneficiários indiretos: mais rotatividade significa mais clientes com acesso a vagas. |
| Motoristas | Beneficiários finais em uma versão futura, com consulta de vagas livres antes de sair de casa (fora do escopo atual). |
| Equipe e professor da disciplina | Avaliam a viabilidade técnica por meio da comparação entre o sistema e a contagem manual. |

## 6. Objetivo Geral

Desenvolver um protótipo de software de monitoramento de vagas, capaz de detectar a ocupação e o tempo de permanência de veículos em um trecho piloto da Zona Azul do Centro de Campina Grande-PB, utilizando câmera, Python, OpenCV e o modelo YOLOv8.

## 7. Objetivos Específicos

1. Pesquisar soluções semelhantes e levantar os dados de Campina Grande e da Zona Azul (item 3).
2. Escolher o trecho piloto no Centro, medir sua área e contar suas vagas em campo.
3. Coletar vídeos curtos do trecho, em janelas de horário definidas, sem registrar placas ou rostos.
4. Implementar a interface de demarcação das vagas por polígonos, salvas em arquivo JSON.
5. Integrar o YOLOv8 pré-treinado para detectar carros e motos.
6. Implementar a regra de ocupação por vaga, com filtro temporal para ignorar veículos em trânsito.
7. Implementar o painel com cores, contador de vagas livres e cronômetro de permanência com alerta acima de 2 horas.
8. Registrar os eventos em arquivo CSV e gerar o resumo de ocupação.
9. Validar o sistema contra a contagem manual e calcular as métricas de acerto.
10. Documentar os resultados e preparar a demonstração com vídeo gravado.

## 8. Requisitos Funcionais

| Código | Requisito funcional |
| --- | --- |
| RF01 | O sistema deverá permitir ao usuário desenhar polígonos de vagas sobre um quadro da câmera, indicar se cada vaga é de carro ou de moto e salvar as coordenadas em JSON. |
| RF02 | O sistema deverá aceitar como entrada um vídeo gravado, uma webcam ou a câmera de um celular. |
| RF03 | O sistema deverá detectar carros e motos nos quadros processados usando o YOLOv8. |
| RF04 | O sistema deverá classificar uma vaga como ocupada quando um veículo detectado tiver o ponto de referência (base da caixa) dentro do polígono em uma fração mínima dos quadros processados durante um tempo mínimo, ambos configuráveis (padrão: 80% dos quadros em 60 segundos). |
| RF05 | O sistema deverá desenhar sobre cada vaga um contorno verde (livre), vermelho (ocupada) ou amarelo (ocupada há mais de 2 horas). |
| RF06 | O sistema deverá exibir no topo da tela o totalizador de vagas, por exemplo "Vagas livres: 8 / 15", separado entre carros e motos. |
| RF07 | O sistema deverá medir o tempo de permanência de cada vaga ocupada e zerá-lo quando a vaga permanecer livre por um tempo mínimo configurável. |
| RF08 | O sistema deverá gravar em CSV a data e hora, o código da vaga, o status e a permanência a cada mudança de estado. |
| RF09 | O sistema deverá gerar, ao fim da sessão, o resumo de ocupação média e permanência média por vaga. |

## 9. Requisitos Não Funcionais

| Código | Requisito não funcional |
| --- | --- |
| RNF01 | O custo de software deverá ser de R$ 0,00 e o gasto com hardware adicional deverá ser de no máximo R$ 200,00, além dos equipamentos que a equipe já possui. |
| RNF02 | O processamento deverá atingir no mínimo 5 quadros por segundo em notebook comum, sem placa de vídeo dedicada, usando o modelo YOLOv8n. |
| RNF03 | Uma mudança real de estado de vaga deverá aparecer no painel em até 5 segundos após a estabilização do filtro temporal. |
| RNF04 | O estado de cada vaga deverá coincidir com a contagem manual em pelo menos 90% das verificações da amostra (meta a validar no piloto). |
| RNF05 | O código deverá ser escrito em Python com bibliotecas abertas (OpenCV, Ultralytics, Streamlit ou Tkinter) e executar em Windows e Linux. |
| RNF06 | O sistema não deverá identificar placas nem rostos. Os vídeos deverão ficar armazenados localmente, serem usados apenas para fins acadêmicos e ser coletados com autorização do local de filmagem. |
| RNF07 | O protótipo deverá operar com luz natural, em horário comercial da Zona Azul (8h às 18h), com câmera fixa. |
| RNF08 | Vagas, limiares e parâmetros deverão ficar em arquivos de configuração, de modo que o experimento seja reproduzível a partir do repositório. |

## 10. Escopo Positivo

A versão final entregue na disciplina terá:

- demarcação das vagas por polígonos, com arquivo JSON salvo;
- detecção de carros e motos com YOLOv8 em vídeo gravado, webcam ou câmera de celular;
- status por vaga (verde, vermelho, amarelo), contador de vagas livres e cronômetro de permanência com alerta acima de 2 horas;
- registro em CSV e resumo de ocupação e permanência;
- um piloto com uma câmera, um trecho de 10 a 20 vagas e cerca de 8 horas de vídeo coletado;
- validação contra a contagem manual, com métricas de acerto;
- estrutura física básica: suporte ou tripé para a câmera.

## 11. Escopo Negativo

Não serão implementados nesta versão:

- cobertura de todo o Centro ou de várias câmeras ao mesmo tempo;
- leitura de placas (OCR), identificação de veículos, verificação de pagamento ou emissão de multas;
- integração com sistemas da STTP, aplicativo de pagamento ou da operadora da Zona Azul;
- aplicativo ou mapa público de vagas livres para motoristas;
- operação noturna, com chuva forte ou 24 horas por dia;
- treinamento de modelo próprio, que só será considerado como extensão se o piloto mostrar que o modelo pré-treinado não basta;
- extrapolação estatística da ocupação do trecho para o Centro inteiro.

## 12. Plano de Amostragem do Piloto

Como os recursos são limitados, o projeto não monitora o Centro inteiro. Ele valida a ideia em um trecho de rua com 10 a 20 vagas, observado por uma câmera, e compara o resultado do sistema com a contagem manual.

| Decisão | Definição proposta |
| --- | --- |
| Trecho piloto | um trecho contínuo de rua com Zona Azul no Centro, com 10 a 20 vagas visíveis para uma câmera fixa. Ruas citadas em reportagens sobre a Zona Azul, como Maciel Pinheiro, Tavares Cavalcante, Agamenon Magalhães e Euclides Vilar, são candidatas, mas a equipe deve confirmar em campo se o trecho ainda tem vagas regulamentadas. |
| Ponto da câmera | janela, sacada ou andar elevado de um estabelecimento que autorize, com visão oblíqua do trecho e sem obstrução por árvores ou ônibus. Evitar tripé exposto na calçada. |
| Medições em campo | comprimento do trecho em metros, número de vagas de carro e de moto, sentido da via e tipo de estacionamento (paralelo ou em ângulo). A área do Centro, medida em 1,60 km², serve para situar o trecho. |
| Verdade de referência | contagem manual do estado de cada vaga a cada 5 minutos, assistindo ao vídeo. Dois integrantes conferem em 10% dos instantes. |
| Fallback | caso a coleta em campo seja inviável: vídeos do VIRAT Video Dataset (câmeras fixas em estacionamentos e ruas, para testar o filtro temporal) e fotos do CNRPark-EXT (9 câmeras com cada vaga marcada como livre ou ocupada, para medir o acerto por vaga). O PKLot tem só imagens e não serve para testar o filtro temporal. |

| Sessão | Dia | Horário | Duração | Objetivo |
| --- | --- | --- | --- | --- |
| A | dia útil | 9h às 11h30 | 2h30 | observar permanências próximas ao limite de 2 horas |
| B | dia útil | 14h às 16h | 2h | período da tarde |
| C | outro dia útil | 9h às 11h | 2h | repetição em outro dia |
| D | sábado | 8h às 10h | 2h | regra de sábado (8h às 12h) |

As quatro sessões somam cerca de 8 horas e meia de vídeo. Com uma verificação a cada 5 minutos e 15 vagas, isso dá cerca de 1.500 comparações entre sistema e contagem manual.

**Métricas.** Acerto por vaga e instante, precisão e revocação da classe "ocupada", matriz de confusão, erro do tempo de permanência em minutos contra o cronometrado manualmente e quadros por segundo.

**Limite da amostra.** As comparações são correlacionadas no tempo, então a margem de erro real é maior do que o número de verificações sugere. O resultado vale para o trecho e os horários observados, não para o Centro inteiro. O que o piloto prova é a viabilidade técnica, e o método pode ser repetido em outros trechos.

**Privacidade.** Informar a STTP sobre a coleta, não registrar áudio, não identificar placas, guardar os vídeos apenas localmente e desfocar placas e rostos em qualquer vídeo exibido na apresentação.

## 13. Diagrama Conceitual

&#91;embedded content: diagrama conceitual · 6 blocos\]

A câmera filma o trecho de rua e envia as imagens ao notebook. O notebook lê as vagas demarcadas no JSON, detecta os veículos com YOLOv8 e decide o estado de cada vaga. O resultado aparece no painel do operador e os eventos são gravados em CSV, que também alimenta a validação contra a contagem manual.

## 14. Arquitetura Preliminar

Câmera → captura de vídeo (OpenCV) → detecção (YOLOv8n) → regras de vaga (polígonos, filtro temporal, cronômetro) → painel do operador e registro em CSV.

| Interface | Onde aparece | Para quê |
| --- | --- | --- |
| Arquivo de vídeo (MP4) ou USB (webcam) | câmera para notebook | entrada principal na coleta e na demonstração |
| Wi-Fi, HTTP ou RTSP | celular usado como câmera para notebook | transmissão ao vivo, se o aplicativo do celular permitir |
| JSON | demarcação para regras | guardar os polígonos das vagas |
| CSV | regras para disco | registrar eventos, status e permanência |

O protótipo não usa microcontrolador nem protocolos de barramento como I2C, SPI ou MQTT, porque a solução é de software sobre vídeo. Essa decisão segue o roteiro: o componente é consequência do requisito.

## 15. Divisão em Subsistemas

| Subsistema | Função | Responsável |
| --- | --- | --- |
| Alimentação | manter câmera e notebook ligados durante cada sessão | \[preencher\] |
| Sensoriamento | posicionar a câmera, enquadrar o trecho e gravar o vídeo | \[preencher\] |
| Demarcação das vagas | desenhar e salvar os polígonos em JSON | \[preencher\] |
| Processamento | detectar veículos com YOLOv8n e decidir o estado de cada vaga | \[preencher\] |
| Painel (aplicação) | exibir cores, contador e alertas de 2 horas | \[preencher\] |
| Registro e métricas | gravar CSV, gerar resumo e calcular acerto | \[preencher\] |
| Estrutura física | suporte ou tripé e fixação segura da câmera | \[preencher\] |
| Validação | contagem manual e comparação com o sistema | \[preencher\] |

## 16. Seleção e Justificativa dos Componentes

| Componente | Função | Qtd. | Custo estimado |
| --- | --- | --- | --- |
| Celular Android da equipe | câmera de vídeo Full HD | 1 | R$ 0,00 (já existente) |
| Notebook da equipe | executar Python, OpenCV e YOLOv8n | 1 | R$ 0,00 (já existente) |
| Suporte ou tripé para celular | manter a câmera fixa e elevada | 1 | R$ 30 a R$ 60 (estimativa, a cotar) |
| Extensão elétrica ou power bank | alimentar câmera e notebook | 1 | R$ 0 a R$ 40 (estimativa, a cotar) |
| HD externo ou pendrive | guardar cerca de 20 GB de vídeo (estimativa para 1080p) | 1 | R$ 0,00 (já existente) |
| Software (Python, OpenCV, Ultralytics, Streamlit ou Tkinter, Git) | todo o processamento | n/a | R$ 0,00 |

- **Celular como câmera.** O YOLOv8n redimensiona a entrada para o tamanho configurado (1280 pixels, escolhido nos testes com o VIRAT; 640 perdeu veículos distantes), então uma câmera Full HD é suficiente. O celular já está disponível e permite gravar o vídeo ou transmiti-lo, e a equipe pode escolher o ângulo mais elevado possível.
- **Notebook sem GPU.** O YOLOv8n leva 80,4 ms por imagem em CPU com ONNX e entrada de 640 pixels, segundo a documentação do fabricante, o que equivaleria a cerca de 12 quadros por segundo. Com a entrada de 1280 pixels adotada no projeto, o sistema completo mediu 7 quadros por segundo sem janela e de 5,1 a 6,0 com o painel aberto, em CPU com vídeo 1080p, o que atende o RNF02 com pouca folga. O desempenho no notebook da equipe ainda será medido.
- **YOLOv8n em vez de modelos maiores.** O modelo n tem 3,2 milhões de parâmetros e 37,3 de mAP no COCO. O modelo s (11,2 milhões de parâmetros, 44,9 de mAP, 128,4 ms em CPU, cerca de 7,8 quadros por segundo) fica como alternativa caso a acurácia do n seja insuficiente, ainda acima de 5 quadros por segundo.
- **OpenCV.** Cobre captura, desenho dos polígonos com o mouse, teste de ponto dentro do polígono e exibição, sem dependências extras.

## 17. Consulta à Documentação Técnica

Como o protótipo é de software, a documentação oficial consultada é a do modelo e a do conjunto de dados. Os campos de hardware ficam pendentes até a escolha do aparelho.

| Campo | YOLOv8n | PKLot (referência) |
| --- | --- | --- |
| Fabricante ou autor | Ultralytics | Almeida et al., UFPR |
| Modelo ou versão | yolov8n.pt, detecção, 80 classes do COCO | imagens de estacionamentos rotuladas como ocupado ou vazio |
| Entrada | 640 pixels | imagens de câmeras de vigilância |
| Precisão | 37,3 de mAP 50-95 no COCO | n/a |
| Velocidade | 80,4 ms em CPU ONNX e 0,99 ms em A100 com TensorRT | n/a |
| Tamanho | 3,2 M de parâmetros e 8,7 B de FLOPs | 12.416 imagens na versão do Roboflow |
| Licença | AGPL-3.0 ou licença Enterprise | CC BY 4.0, citando o artigo |
| Limitações | treinado no COCO, não em visão oblíqua de rua com oclusões; a Ultralytics não publicou artigo formal do modelo | só estacionamentos universitários, pode não generalizar para a rua |
| Fontes | [Ultralytics Docs](https://docs.ultralytics.com/models/yolov8/) | [Roboflow](https://public.roboflow.com/object-detection/pklot); [Voxel51](https://docs.voxel51.com/dataset_zoo/datasets_hf/pklot.html) |

Os dados do celular escolhido (fabricante, modelo, resolução, taxa de quadros, consumo e interface) devem ser preenchidos a partir do manual oficial do fabricante, e não de páginas de loja.

## 18. Tecnologias de Software

| Tecnologia | Aplicação | Justificativa |
| --- | --- | --- |
| Python 3 | linguagem do projeto | exigida pelo RNF05 e com o maior ecossistema de visão computacional |
| OpenCV | captura, demarcação com mouse, desenho e teste de ponto no polígono | biblioteca aberta, sem custo |
| Ultralytics YOLOv8n | detecção de carros e motos | modelo pré-treinado, dispensa treino próprio; licença AGPL-3.0 exige atenção se o código for distribuído |
| NumPy e pandas | CSV, resumo e métricas (matriz de confusão, precisão, revocação) | simplificam os cálculos da validação |
| OpenCV (janela) | painel do operador | escolhida no V1 no lugar de Tkinter ou Streamlit: mais simples, sem dependência extra e sem custo de desempenho |
| JSON e CSV | configuração das vagas e registro de eventos | formatos abertos e fáceis de auditar |
| Git e GitHub | versionamento | exigido pelo roteiro |
| Google Earth ou OpenStreetMap | medir o trecho e delimitar a área do Centro | ferramentas gratuitas |
| Datasets VIRAT e CNRPark-EXT | testes iniciais, calibração e contingência | públicos e sem custo; o VIRAT exige aceitar o termo de uso da Kitware |

## 19. Fluxo de Dados

1. A câmera capta a cena e gera um vídeo do trecho de rua.
2. O OpenCV lê os quadros na taxa configurada.
3. O YOLOv8n detecta carros e motos e devolve caixas com o grau de confiança.
4. Para cada caixa, o sistema calcula o ponto de referência (centro da base) e testa se ele está dentro de algum polígono de vaga.
5. O filtro temporal só marca uma vaga como ocupada quando há veículo na maior parte dos quadros de uma janela de tempo (padrão: 80% em 60 segundos), o que descarta veículos passando ou parados no trânsito e tolera falhas curtas de detecção.
6. Quando a vaga fica ocupada, o cronômetro começa. Quando ela fica livre por tempo suficiente, o cronômetro zera.
7. O painel mostra as cores, o contador de vagas livres e o alerta de mais de 2 horas.
8. Cada mudança de estado é gravada no CSV e, ao fim da sessão, o sistema gera o resumo e as métricas contra a contagem manual.

## 20. Sistema de Alimentação

O notebook é ligado à tomada e o celular funciona como câmera durante sessões de até 2h30, a maior das quatro sessões do plano de amostragem. A fonte preferida é a tomada do estabelecimento que autorizar a filmagem, com extensão elétrica. Um power bank é a alternativa quando não houver tomada próxima.

A autonomia mínima necessária é, portanto, de 2h30 por sessão. A estimativa inicial usa a aproximação do roteiro:

```latex
T \approx \frac{C_{bateria}}{I_{medio}}
```

onde T é o tempo de operação, C\_bateria é a capacidade do power bank e I\_médio é a corrente média consumida pelo celular gravando vídeo. A corrente será medida no V0, com o celular gravando em Full HD, e o power bank só será adotado se T ficar acima de 2h30 com folga.

Cuidados: usar o carregador original, evitar sol direto sobre o celular, que o esquenta, e prender os cabos de modo que não atrapalhem a passagem de pessoas.

## 21. Orçamento Inicial

| Item | Qtd. | Valor unitário | Subtotal | Fonte do preço |
| --- | --- | --- | --- | --- |
| Suporte ou tripé para celular | 1 | R$ 30 a R$ 60 | R$ 30 a R$ 60 | estimativa da equipe, a cotar |
| Extensão elétrica ou power bank | 1 | R$ 0 a R$ 40 | R$ 0 a R$ 40 | estimativa da equipe, a cotar |
| Celular, notebook e HD externo | 3 | R$ 0,00 | R$ 0,00 | equipamentos já existentes |
| Software (Python, OpenCV, Ultralytics, Git) | n/a | R$ 0,00 | R$ 0,00 | código aberto |
| **Custo total estimado** |  |  | **R$ 30 a R$ 100** | dentro do limite de R$ 200,00 do RNF01 |

Os valores são estimativas, não preços consultados. Antes da compra, a equipe deve cotar o suporte e a extensão em pelo menos duas lojas e registrar a loja, o link e a data de cada preço nesta tabela.

## 22. Cronograma

O cronograma usa semanas relativas, porque as datas finais da disciplina não foram informadas. A equipe deve convertê-las para o calendário da turma.

| Período | Etapa | Descrição | Responsável |
| --- | --- | --- | --- |
| Semana 1 | Pesquisa e requisitos | Fechar o problema, os dados de Campina Grande e esta documentação. | \[preencher\] |
| Semanas 1 e 2 | Arquitetura e componentes | Escolher o trecho, pedir autorização do ponto de filmagem, informar a STTP e cotar o suporte. | \[preencher\] |
| Semana 2 | Medições em campo | Medir o trecho, contar as vagas de carro e de moto e testar o ângulo da câmera. | \[preencher\] |
| Semanas 2 e 3 | Testes individuais (V0) | Rodar o YOLOv8n em vídeos de teste, medir os quadros por segundo e a corrente do celular. | \[preencher\] |
| Semanas 3 e 4 | Software (V1) | Demarcação das vagas, regras de ocupação, filtro temporal, painel básico e CSV. | \[preencher\] |
| Semanas 4 e 5 | Coleta | Gravar as quatro sessões (A, B, C e D) do plano de amostragem. | \[preencher\] |
| Semanas 5 e 6 | Integração | Processar os vídeos e montar a contagem manual de referência. | \[preencher\] |
| Semanas 6 e 7 | Validação (V2) | Calcular as métricas, ajustar parâmetros e repetir os casos com erro. | \[preencher\] |
| Semana 8 | Documentação e demonstração | Relatório final e vídeo de demonstração. | \[preencher\] |

## 23. Estratégia de Prototipagem

O desenvolvimento é incremental e mantém as três fases do ParkVision original (baixa, média e alta fidelidade), agora nomeadas como V0, V1 e V2 pelo roteiro.

**Protótipo V0, prova de conceito (baixa fidelidade).** Esboço da tela do operador, YOLOv8n rodando em vídeos de teste e em alguns minutos do trecho real, medição dos quadros por segundo e verificação do ângulo da câmera. Pronto quando o modelo detecta os veículos do vídeo e atinge 5 quadros por segundo.

```text
+----------------------------------------------------+
| Vagas livres: 8 / 15   (carros 6/11 · motos 2/4)   |
+----------------------------------------------------+
|                                                    |
|   [ vídeo do trecho com polígonos coloridos ]      |
|                                                    |
+----------------------------------------------------+
| Alertas: vaga 07 ocupada há 2h05                   |
+----------------------------------------------------+
```

**Protótipo V1, integração (média fidelidade).** Script de demarcação com JSON, regras de ocupação, filtro temporal, painel básico e CSV, funcionando sobre um vídeo gravado de 10 a 15 minutos do trecho. Pronto quando RF01 a RF08 funcionam nesse vídeo.

**Protótipo V2, funcional (alta fidelidade).** Cronômetro com alerta de 2 horas, coleta completa das quatro sessões, validação com métricas e demonstração gravada. Pronto quando os critérios do plano de testes forem avaliados com evidências.

## 24. Plano Inicial de Testes

| Req. | Teste | Resultado esperado | Critério de sucesso |
| --- | --- | --- | --- |
| RF01 | Desenhar 15 polígonos sobre um quadro, salvar e reabrir o JSON. | Os polígonos reaparecem nas mesmas posições. | 100% dos polígonos idênticos após reabrir. |
| RF02 | Executar o sistema com um MP4, com a webcam e com o celular. | O sistema processa as três entradas. | Funciona com o MP4 e com pelo menos mais uma entrada. |
| RF03 | Rodar em um vídeo com veículos estacionados contados à mão. | Carros e motos estacionados são detectados. | Pelo menos 90% dos veículos estacionados visíveis detectados. |
| RF04 | Comparar o estado de cada vaga com a contagem manual nas sessões A a D. | O estado do sistema coincide com a contagem manual. | Acerto de pelo menos 90% (RNF04). |
| RF05 | Inspecionar as cores em quadros com vagas livres, ocupadas e acima do limite (limite reduzido para 2 minutos no teste). | Verde, vermelho e amarelo nos casos corretos. | Cor correta em 100% dos casos de teste. |
| RF06 | Contar as vagas verdes em 10 quadros escolhidos e comparar com o totalizador. | O contador coincide com a contagem visual. | 10 de 10 quadros coincidentes. |
| RF07 | Cronometrar à mão 5 permanências e comparar com o sistema. | O cronômetro acompanha o tempo real. | Erro médio absoluto de até 2 minutos. |
| RF08 | Provocar 10 mudanças de estado em um vídeo e conferir o CSV. | Cada mudança gera uma linha com data e hora, vaga, status e permanência. | 10 de 10 mudanças registradas. |
| RF09 | Comparar o resumo com o cálculo em planilha sobre o mesmo CSV. | Ocupação média e permanência média iguais. | Valores idênticos aos da planilha. |
| RNF02 | Medir os quadros por segundo durante 5 minutos no notebook. | Taxa estável. | Pelo menos 5 quadros por segundo. |
| RNF03 | Provocar 10 mudanças de estado e medir o atraso no painel. | O painel acompanha a mudança. | Atraso de até 5 segundos em todas. |

**Orientação do roteiro.** O protótipo só será considerado funcional se houver evidência experimental (tabelas, gráficos e capturas de tela) de que esses critérios foram atendidos, e não apenas porque executou.

## 25. Riscos Técnicos

| Risco | Probabilidade | Impacto | Estratégia |
| --- | --- | --- | --- |
| Ângulo ruim da câmera e oclusão entre veículos | Alta | Alta | Câmera elevada, uso do ponto na base da caixa, ajuste dos polígonos e teste do ângulo no V0. |
| Falta de autorização para filmar do estabelecimento | Média | Alta | Pedir com antecedência a mais de um local e manter os datasets VIRAT e CNRPark-EXT como contingência. |
| Furto ou dano ao equipamento no Centro | Média | Alta | Filmar de dentro do estabelecimento e nunca deixar equipamento exposto na calçada. |
| Veículos em trânsito ou paradas rápidas geram falsos positivos | Alta | Média | Filtro temporal com fração mínima de quadros em uma janela de 60 segundos. |
| YOLOv8n erra em motos ou veículos parcialmente visíveis | Média | Média | Ajustar o limiar de confiança e testar o YOLOv8s. Treino próprio só como extensão. |
| Luz ruim, sombras ou chuva | Média | Média | Sessões em horário comercial com luz natural e reagendamento em dia de chuva. |
| Superaquecimento ou fim da bateria do celular | Média | Média | Tomada ou power bank, celular na sombra e sessões de no máximo 2h30. |
| Notebook lento | Baixa | Média | Reduzir resolução e taxa de quadros ou processar os vídeos depois da coleta. |
| Questão de privacidade nos vídeos | Baixa | Alta | Sem placas e rostos, armazenamento local, desfoque nos vídeos exibidos e aviso à STTP. |
| Atraso no cronograma | Média | Alta | Escopo negativo claro, amostra pequena e V0 e V1 curtos. |

## 26. Organização da Equipe

| Integrante | Responsabilidades |
| --- | --- |
| \[Integrante 1\] | Coleta em campo, autorização do ponto de filmagem e contagem manual de referência. |
| \[Integrante 2\] | Demarcação das vagas, regras de ocupação e filtro temporal. |
| \[Integrante 3\] | Integração do YOLOv8n, medição de desempenho e painel do operador. |
| \[Integrante 4\] | Registro em CSV, métricas de validação e documentação. |

A divisão de tarefas não dispensa ninguém de entender a arquitetura completa e o funcionamento básico do sistema. Ajuste a tabela ao número real de integrantes.

## 27. Repositório do Projeto

A estrutura segue o modelo do roteiro, sem as pastas de hardware e firmware, que não se aplicam a um projeto de software sobre vídeo.

```text
parkvision-zona-azul/
|-- README.md
|-- docs/
|   |-- requisitos/
|   |-- diagramas/
|   |-- referencias/
|-- software/
|   |-- demarcacao/
|   |-- deteccao/
|   |-- painel/
|   |-- metricas/
|-- config/        (vagas.json e parâmetros)
|-- data/          (CSV de eventos)
|-- tests/
|-- images/        (fotos do suporte e capturas de tela)
```

Os vídeos não vão para o Git, por tamanho e por privacidade, e ficam listados no .gitignore. O README.md terá nome do projeto, integrantes, descrição, problema, arquitetura, hardware (câmera e notebook), software, situação atual do desenvolvimento e instruções de execução.

## 28. Registro do Desenvolvimento

Guardar, a cada etapa, evidências que alimentem a documentação final:

- fotos do suporte e do enquadramento da câmera, sem placas legíveis;
- capturas de tela da demarcação e do painel em cada versão;
- tabelas de quadros por segundo e de acerto por sessão;
- matriz de confusão e gráficos de ocupação ao longo do dia;
- problemas encontrados e soluções adotadas, com data.

## 29. Próximos Passos

1. Apresentar esta documentação ao professor e fechar a equipe e os responsáveis.
2. Criar o repositório Git com a estrutura acima.
3. Visitar o Centro, escolher o trecho, medir o comprimento, contar as vagas e pedir a autorização do ponto de filmagem.
4. Rodar o YOLOv8n em vídeos de teste, no VIRAT e no CNRPark-EXT e medir os quadros por segundo.
5. Gravar de 10 a 15 minutos do trecho para o V1.
6. Implementar a demarcação das vagas e o JSON.
7. Cotar o suporte e a extensão e registrar a fonte dos preços.

**Dados a confirmar antes da entrega.** O número de 1.300 vagas da Zona Azul (informado pela equipe) e o valor da multa (citado em 2017), a divisão da frota de Campina Grande entre carros e motos (usamos como estimativa a proporção da Paraíba, a única encontrada) e os campos do celular escolhido. A STTP e o Detran-PB são os canais para obter esses dados.

## 30. Referências

Acesso a todas as páginas em 13 out. 2026.

- IBGE. Cidades e Estados: Campina Grande. Disponível em: [ibge.gov.br](https://www.ibge.gov.br/cidades-e-estados/pb/campina-grande.html).
- CEPS BRASIL. IBGE Campina Grande (Paraíba): dados demográficos. Disponível em: [cepsbrasil.com.br](https://cepsbrasil.com.br/pb/campina-grande/ibge).
- JORNAL DA PARAÍBA. Censo 2022: Campina Grande cresce menos que João Pessoa nos últimos 12 anos. 28 jun. 2023. Disponível em: [jornaldaparaiba.com.br](https://jornaldaparaiba.com.br/_/166142).
- A UNIÃO. Frota de veículos cresce mais que a população paraibana em 10 anos. 21 maio 2026. Disponível em: [auniao.pb.gov.br](https://auniao.pb.gov.br/noticias/caderno_paraiba/frota-de-veiculos-cresce-mais-que-a-populacao-paraibana-em-10-anos).
- JORNAL DA PARAÍBA. Mais de 4 milhões de veículos transitaram durante o São João, em Campina Grande. 2026. Disponível em: [jornaldaparaiba.com.br](https://jornaldaparaiba.com.br/_/219476).
- JORNAL DA PARAÍBA. Relatório aponta redução de 82% de veículos circulando em CG durante feriadão. Disponível em: [jornaldaparaiba.com.br](https://jornaldaparaiba.com.br/_/129423).
- JORNAL DA PARAÍBA. Mais três ruas de CG passam a ter estacionamento Zona Azul. 3 ago. 2017. Disponível em: [jornaldaparaiba.com.br](https://jornaldaparaiba.com.br/cotidiano/vidaurbana/mais-tres-ruas-de-cg-passam-a-ter-estacionamento-zona-azul).
- JORNAL DA PARAÍBA. Motoristas estacionam veículos nas calçadas. Disponível em: [jornaldaparaiba.com.br](https://jornaldaparaiba.com.br/_/10456).
- JORNAL DA PARAÍBA. STTP lança licitação para contratar empresa da Zona Azul de Campina. Disponível em: [jornaldaparaiba.com.br](https://jornaldaparaiba.com.br/_/138917).
- JORNAL DA PARAÍBA. Zona Azul Digital é temporariamente suspensa em Campina Grande. Disponível em: [jornaldaparaiba.com.br](https://jornaldaparaiba.com.br/_/68809).
- PORTAL DO TRÂNSITO. Denúncia: faltam vagas de estacionamento nas ruas centrais de Campina Grande/PB. Disponível em: [portaldotransito.com.br](https://www.portaldotransito.com.br/noticias/boletim/denuncias/denuncia-faltam-vagas-de-estacionamento-nas-ruas-centrais-de-campina-grandepb/).
- UFPB. Para onde (não) vamos?: análise dos impactos da frota de automóveis na área central de Campina Grande-PB. Repositório institucional. Disponível em: [repositorio.ufpb.br](https://repositorio.ufpb.br/jspui/handle/tede/5817?mode=full).
- CORREIO DA MANHÃ. Itatiba implanta Zona Azul no Centro. 2026. Disponível em: [correiodamanha.com.br](https://www.correiodamanha.com.br/nacional/sao-paulo/campinas/regiao-de-campinas/2026/04/amp/280571-itatiba-implanta-zona-azul-no-centro.html).
- ULTRALYTICS. Explore Ultralytics YOLOv8. Documentação. Disponível em: [docs.ultralytics.com](https://docs.ultralytics.com/models/yolov8/).
- ALMEIDA, P. R. L. et al. PKLot: a robust dataset for parking lot classification. Expert Systems with Applications, v. 42, n. 11, p. 4937-4949, 2015. DOI: [10.1016/j.eswa.2015.02.009](https://doi.org/10.1016/j.eswa.2015.02.009).
- ROBOFLOW. PKLot Dataset (CC BY 4.0). Disponível em: [public.roboflow.com](https://public.roboflow.com/object-detection/pklot).
- OH, S. et al. A large-scale benchmark dataset for event recognition in surveillance video. In: IEEE CONFERENCE ON COMPUTER VISION AND PATTERN RECOGNITION (CVPR), 2011. VIRAT Video Dataset, Release 2.0. Disponível em: [data.kitware.com](https://data.kitware.com/#collection/56f56db28d777f753209ba9f). Acesso em: 24 nov. 2026.
- AMATO, G. et al. Deep learning for decentralized parking lot occupancy detection. Expert Systems with Applications, v. 72, p. 327-334, 2017. CNRPark-EXT (ODbL 1.0). Disponível em: [cnrpark.it](http://cnrpark.it). Acesso em: 24 nov. 2026.
