# Plano — feedback do PO e da equipe em 10/11/2026

| Campo | Valor |
|---|---|
| **Origem** | Dois vídeos de 10/11/2026: (V1) três áudios do PO explicando as duas telas, 4 min 54 s; (V2) percurso narrado pelo protótipo, 8 min 26 s |
| **Base** | `origin/main` @ `9e54a84` (118 testes aprovados com PostgreSQL em 10/11/2026) |
| **Status** | Em execução |
| **Decisões novas** | DEC-028, DEC-029 e DEC-030, provisórias, aguardando ratificação do PO |

Os vídeos não foram versionados. Este plano registra o que foi pedido, com o instante de cada fala, sem transcrição literal.

## 1. O que foi pedido

| # | Pedido | Onde foi dito | Situação na `main` |
|---|---|---|---|
| P1 | A Tela 1 acompanha uma rede "em tempo real": um agendador automático muda as medições, com "30 segundos como se fosse uma hora simulada" | V1 00:12–00:55; V2 00:42–02:02 | O replay existe no backend (60 s por hora, DEC-017), mas a demonstração fica pausada e a tela só muda no botão "Atualizar consulta" |
| P2 | Os valores da ficha do trecho mudam junto com a rede | V2 02:45–03:16 | Ficha estática |
| P3 | O modelo roda de forma agendada sobre a telemetria simulada gravada no banco e mostra ao operador os riscos e onde dar prioridade de atenção; se o risco for grave, aciona a equipe técnica | V1 01:00–02:13 | Ponto de atenção e ranking F07 são calculados só quando a página é aberta; nada roda por agendamento nem fica registrado |
| P4 | "Constante atualização das situações mais críticas" | V2 01:40–02:02 | Não existe lista de situações críticas |
| P5 | Tela 2 continua simulando bomba e vazamento num trecho e mostrando o impacto no resto da rede | V1 02:38–03:34 | Pronto (F05) |
| P6 | Não treinar o modelo com dado simulado da Tela 2 | V1 03:34–04:00 | Mantido: nada da Tela 2 alimenta o F07 |
| P7 | Opção de acrescentar sensores novos na intervenção hipotética, com "ganho de sensitividade", citado no workshop como diferencial | V1 04:02–04:31; V2 08:07–08:23 | F06 só especificada |
| P8 | A equipe não entendeu camada de prioridade preventiva, horizonte comparado, maiores variações de pressão e vazão, curva no horizonte e mca | V2 01:08–01:23, 03:47, 05:41–07:46 | Sem explicações na tela |
| P9 | Deixar a interface mais bonita e legível para todos | Pedido do usuário em 10/11/2026 | Tema escuro do Centro Operacional, sem revisão visual dedicada |

## 2. Branches

Uma worktree por feature, sem tocar a `main`:

1. `feature/tela1-ao-vivo` — P1 a P4. Base `origin/main`.
2. `feature/f06-sensores-virtuais` — P7. Base `origin/main`, em paralelo com a anterior.
3. `feature/ui-explicacoes-visual` — P8 e P9, revisão de código e sincronização da documentação. Recebe as duas anteriores por merge.

O PO integra a terceira, que já contém as outras duas.

## 3. Tarefas

### 3.1 Tela 1 ao vivo e avaliação agendada (`feature/tela1-ao-vivo`)

| ID | Tarefa | Pronto quando |
|---|---|---|
| TAV-01 | Migração 004: velocidade do replay escolhida na criação, 60 s (padrão, DEC-017) ou 30 s por hora simulada; `transition` passa a usar a coluna `acceleration`; CLI `create --segundos-por-hora` | Replay de 30 s libera a amostra 1 aos 30 s e a 2 aos 60 s; replay de 60 s mantém o comportamento e os testes atuais; outro valor é recusado pelo banco |
| TAV-02 | Migração 005 e `risk_monitor`: a cada amostra liberada, o serviço agendado avalia riscos e grava o resultado (tabela privada, função do worker, view do leitor que só mostra amostras liberadas); marca `analyzed_at` | Uma avaliação por amostra liberada, idempotente; nenhuma avaliação de amostra futura; falha na avaliação não trava a liberação das amostras |
| TAV-03 | Níveis de risco operacional por limiar heurístico declarado sobre a maior queda de pressão em relação à média das amostras liberadas: **Monitorar** (< 10 mca), **Atenção do operador** (10 a 20 mca), **Acionar equipe técnica** (≥ 20 mca). Prioridade preventiva (F07) fica em lista separada | Níveis, trechos candidatos e as 5 primeiras prioridades F07 gravados com modelo, limiar e limitações; textos dizem que não é vazamento confirmado |
| TAV-04 | Lançador `tools/demo_ao_vivo.py`: prepara dados (idempotente), cria replay novo a 30 s/h, inicia e roda o serviço com avaliação agendada | Um comando deixa a rede mudando sozinha e as avaliações sendo gravadas |
| TAV-05 | Tela 1 ao vivo: modo "Acompanhar ao vivo" que consulta o cursor a cada 2 s e recarrega o snapshot quando sai amostra nova, sem avançar o relógio; reprodução em execução vira a escolha padrão; ficha e mapa acompanham; gráfico da evolução do trecho selecionado nas amostras liberadas; painel "Situações mais críticas" lido das avaliações gravadas, com histórico dos níveis | AppTest: nova amostra liberada aparece sem clicar; trecho selecionado é mantido; Tela 2 continua com origem fixa |

### 3.2 Sensores virtuais (`feature/f06-sensores-virtuais`)

| ID | Tarefa | Pronto quando |
|---|---|---|
| T06-01 | `sensor_evaluation.py`: compara duas hipóteses simuladas no WNTR a partir da origem da Tela 2 (sem evento × vazamento no trecho de origem, ou vazamento em dois trechos candidatos) e mede, em cada sensor virtual, o maior \|ΔP\| ou \|ΔQ\| no horizonte | Limiares configuráveis: 0,5 mca para pressão e 1,0 L/s para vazão (DEC-030) |
| T06-02 | Caso sem ganho: diferença abaixo do limiar gera `RecomendacaoSensor` com `sem_ganho = true` e justificativa; campo `sem_ganho` entra no contrato 2.12 e no modelo de domínio | CA-008 |
| T06-03 | Tela 2: terceira opção "Sensores novos (virtuais)", com escolha de nós (pressão) e trechos (vazão) e sugestão dos 5 pontos de maior ganho calculados sobre toda a rede, um ponto por vez | Usuário acrescenta sensores, executa e vê o ganho de cada um no mapa e na tabela |
| T06-04 | Justificativas, limitações e ausências ao lado do resultado: acústica fora do cálculo, ruído do instrumento assumido, sem otimização combinatória | Painel textual |
| T06-05 | Teste do CA-008: ponto insensível retorna `sem_ganho = true` | `tests/test_sensor_no_gain.py` |
| T06-06 | Teste de invariância: sensor virtual não altera resultados hidráulicos | `tests/test_virtual_sensor_invariance.py` |

### 3.3 Explicações, revisão visual e revisão de código (`feature/ui-explicacoes-visual`)

| ID | Tarefa | Pronto quando |
|---|---|---|
| TUI-01 | Explicações na própria tela: "Como ler esta tela" na Tela 1 e na Tela 2, ajudas nos controles e textos curtos para camada F07, horizonte comparado, maiores variações, curvas no horizonte, mca, ΔP e ΔQ | Cada termo citado em P8 tem explicação visível |
| TUI-02 | Revisão visual por revisor de front-end independente sobre capturas reais: paleta harmônica, contraste, escala tipográfica, espaçamentos, hierarquia | Recomendações aplicadas no `theme.py` e no layout, sem regra de negócio na UI |
| TUI-03 | Revisão de código do diff completo contra `origin/main` e correção dos achados | Achados corrigidos ou justificados; suíte verde |
| TUI-04 | Documentação: README, especificações F02/F05/F06, requisitos, validação, decisões, pendências, roadmap, contratos e relatórios | Cada status cita a implementação e a evidência atual |

## 4. Fora deste plano

- Treinar ou retreinar o F07 com resultados da Tela 2 (P6).
- Injetar vazamento sintético na série de monitoramento, para o detector F10 encontrar. Com a série Net3 atual, sem vazamento, os níveis de risco refletem a operação normal (demanda e bombas) e a tela diz isso.
- Otimização combinatória de vários sensores ao mesmo tempo e simulação acústica (fora do escopo da F06).
- Deploy externo e assistente F09.

## 5. Riscos

- **Limiares sem calibração.** Na série Net3, a maior queda passa de 10 mca em cerca de metade das horas e de 20 mca em 5 das 168. Os níveis servem para demonstrar o mecanismo, não para operar.
- **Banco compartilhado.** As migrações 004 e 005 são aplicadas ao PostgreSQL de desenvolvimento. Os testes das duas branches usam IDs únicos.
- **Tempo de cálculo.** A avaliação de sensores roda duas simulações WNTR. Horizonte limitado a 24 h, como na F05.
