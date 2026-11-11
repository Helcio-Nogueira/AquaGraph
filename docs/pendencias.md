# AquaGraph — Registro de Pendências e Questões Abertas

| Campo | Valor |
|---|---|
| **Projeto** | AquaGraph |
| **Responsável** | Helcio Nogueira |
| **Metodologia** | SDD — Spec-Driven Development |
| **Status** | Ativo |

---

## 1. Visão Geral das Pendências

Este registro mapeia formalmente todas as incertezas, decisões dependentes de aprovação humana e validações operacionais que impactam o rumo do projeto. As pendências são geridas de modo a **não bloquear** o avanço das tarefas independentes de especificação e desenvolvimento de protótipo com mocks.

---

## 2. Tabela Consolidada de Pendências

| ID | Questão | Impacto | Responsável | Condição para Resolução | Status |
|---|---|---|---|---|---|
| **PND-001** | Definição final de comprador, usuário-alvo e modelo de acesso aos dados | **Alto:** orienta tom de voz da UI, relatórios executivos e requisitos de segurança | Helcio Nogueira | Entrevistas com operadores e decisão estratégica de mercado | **RESOLVIDA (Foco estrito em concessionárias e autarquias de saneamento — DEC-012)** |
| **PND-002** | Escolha da tecnologia de frontend (Web Python vs SPA React vs Desktop) | **Alto:** define a estrutura do diretório `src/ui/` e as dependências de visualização | Helcio Nogueira | Definição do formato prioritário da banca do Desafio SONDA 2026 | **RESOLVIDA (Web App Python Streamlit — DEC-005)** |
| **PND-003** | Validação da hipótese de baixa integração entre sistemas no mercado | **Médio:** confirma a magnitude da dor relatada e calibra o discurso de valor | Helcio Nogueira | Realização de rodadas de validação com ao menos 2 a 3 profissionais de saneamento | **Aberta (Em andamento)** |
| **PND-004** | Acesso e autorização para uso de dados reais de rede na Etapa C | **Alto:** (crítico apenas para a Etapa C; não bloqueia Etapas A e B) | Helcio Nogueira | Acordo de confidencialidade/parceria com companhia de saneamento ou uso de base aberta calibrada | **Pendente de Etapa** |
| **PND-005** | Calibração dos limiares de atualidade (Freshness) para telemetria | **Médio:** afeta gatilhos de alerta de sensores desatualizados | Equipe Técnica / Helcio | Levantamento das rotinas de pooling típicas em SCADA de saneamento (proposta provisória: 2 horas) | **Em Análise** |
| **PND-006** | Metodologia de priorização preventiva de ativos da rede | **Médio:** calibra o ranking visual de ativos para manutenção no MVP | Helcio Nogueira | Definição da abordagem analítica de priorização | **RESOLVIDA (Opção C: Modelagem Preditiva de Machine Learning / Sobrevivência — DEC-008)** |
| **PND-007** | Escopo e viabilidade de modelagem de sensores acústicos | **Baixo:** acústica requer modelo complementar não nativo do EPANET | Equipe Técnica | Manter fora do MVP (Etapa A/B) e tratar no roadmap futuro | **Postergar para Etapa C** |
| **PND-008** | Formalização do horizonte temporal e evento de falha para ML | **Baixo:** especificação do target e split temporal do modelo | Helcio Nogueira | Definição de evento, horizonte e ausência de data leakage | **RESOLVIDA (Evento: rompimento com reparo; Horizonte: 12 meses; Split temporal — DEC-008)** |
| **PND-009** | Seleção de modelo e infraestrutura para Assistente de IA Local (Camada 5) | **Médio:** (não bloqueia MVP; afeta o incremento F09) | Helcio Nogueira | Escolha de runtime local e modelo balanceado em footprint | **RESOLVIDA (Ollama local com Nemotron 3 Nano 4B — DEC-010)** |
| **PND-010** | Disponibilização e inspeção do arquivo Net3 `.inp` | **Alto:** bloqueia a execução e a evidência do experimento hidráulico Net3 | Equipe Técnica / Helcio | Fornecer o arquivo, origem, licença/uso permitido e referência de versão/hash | **RESOLVIDA — obtenção/inspeção aprovadas e referência versionada** |
| **PND-011** | Elegibilidade da base temporal para treinar e avaliar F07 | **Alto:** impede declarar propensão de falha calibrada em 12 meses | Helcio Nogueira / Equipe Técnica | Histórico com ativos sem falha, períodos de observação e eventos datados; registrar decisão sobre dependência `scikit-learn` | **Aberta — não bloqueia contratos e testes de estrutura** |
| **PND-012** | Provedor, plano, domínio e data de início da VPS | **Alto:** bloqueia implantação externa e início do mês de avaliação | Helcio Nogueira | Definir provedor, orçamento por pelo menos um mês, domínio, data e capacidade inicial | **Aberta — DEC-013** |
| **PND-013** | RPO/RTO, retenção e destino externo dos backups | **Alto:** afeta recuperação de dados e artefatos | Equipe Técnica / Helcio | Definir metas, destino, retenção e executar teste de restauração | **Aberta — DEC-013** |
| **PND-014** | Capacidade real da VPS e do endpoint Ollama privado | **Médio:** pode limitar filas, simulações e interação agêntica | Equipe Técnica | Medir CPU, RAM, disco, latência, timeout e acelerador efetivo | **Aberta — não bloqueia desenho documental** |
| **PND-015** | Valores de incerteza_cadastral em AvaliacaoPrioridade | **Alto:** enum obrigatório indefinido bloqueava conformidade integral do modelo | Helcio Nogueira | Aprovar valores e semântica, sem redução automática da prioridade preventiva | **RESOLVIDA em 2026-10-31 — DEC-014: baixa, media, alta, indeterminada** |
| **PND-016** | Obtenção e inspeção do arquivo Net3 `.inp` | **Alto:** bloqueia preparação da base fixa e a reprodução da Tela 1 | Equipe Técnica / Helcio | Seguir procedimento de `docs/implantacao.md`, registrar origem, hash, licença, unidades e contagens observadas | **RESOLVIDA — referência Net3 versionada, séries preparadas e replay local implementado** |
| **PND-017** | Esquema de referência completa versus amostras liberadas | **Alto:** evita acesso a dados futuros pelos detectores | Dados e Integração / Simulação | Definir tabelas/consultas restritas, cursor, idempotência e política de reinício | **Backend validado; schema 3 na main (DEC-019/021); schema 5 na branch `feature/ui-explicacoes-visual`, com avaliações agendadas gravadas e lidas só para amostras liberadas (DEC-029, provisória)** |
| **PND-018** | Configuração do relógio de demonstração | **Médio:** define relação entre tempo real, simulado e frequência de consulta | Especificação e Produto | Aprovar passo, frequência, aceleração, pausa, retomada e fim da série | **RESOLVIDA quanto à configuração — DEC-017; opção de 30 s por hora simulada e Tela 1 ao vivo na branch (DEC-028, ratificação na PND-024); controles visuais do relógio pendentes** |
| **PND-019** | Gerador e dataset de mock data complementar | **Médio:** evita dados sintéticos incoerentes ou mutáveis | Dados e Integração / Validação | Definir regras, faixas, semente, versão e data de referência | **Gerador/dataset aprovados e versionados; integração complementar F01/PostgreSQL/UI implementada/em revisão — DEC-020/021** |
| **PND-023** | Limiar do instrumento e regra de ganho dos sensores virtuais (F06) | **Médio:** define quando um ponto sai `sem_ganho`; com 0,5 mca, ΔP entre 0,2 e 0,5 mca também é tratado como sem ganho | Helcio Nogueira | Ratificar limiar padrão de pressão 0,5 mca (plan.md) ou 0,2 mca (CA-008), vazão 1,0 L/s, pisos 0,2 mca / 0,1 L/s, saturação em 5 × o limiar e cortes de prioridade 0,4/0,6 | **Aberta — DEC-030 provisória; não bloqueia a F06 implementada** |
| **PND-024** | Velocidade de 30 s por hora simulada, lançador e Tela 1 ao vivo (DEC-028) | **Médio:** acrescenta uma velocidade à configuração aprovada na DEC-017 e muda a navegação da DEC-022 (com a chave ligada, o snapshot segue o cursor) | Helcio Nogueira | Ratificar 30 s/h como opção (60 s segue padrão do banco; 30 s é o padrão do lançador), consulta a cada ~2 s, reprodução padrão pela atividade do worker (30 s), indício de serviço parado após 15 s sem atividade e o modo "Acompanhar ao vivo" ligado por padrão | **Aberta — DEC-028 provisória; não bloqueia a demonstração** |
| **PND-025** | Níveis e limiares da avaliação agendada de riscos (DEC-029) | **Médio:** define quando a tela recomenda atenção ou acionar a equipe; na série Net3, a queda passa de 10 mca em 78 das 168 amostras comparáveis e de 20 mca em 5 | Helcio Nogueira | Ratificar o modelo heurístico `risco-operacional-limiar-v1`, a métrica (maior queda de pressão em relação à média das amostras liberadas), os limiares de 10 e 20 mca, o conteúdo gravado (Top 5 F07 e RF em listas separadas), 1 amostra por ciclo e que "Acionar equipe técnica" seja só recomendação na tela, sem notificação | **Aberta — DEC-029 provisória; calibração e F10 continuam pendentes** |
| **PND-026** | Ratificação do provedor em nuvem (Groq) para o assistente F09 (DEC-032) | **Alto:** substitui o alvo local da DEC-010 e envia o contexto da tela para fora da máquina | Helcio Nogueira | Ratificar ou rejeitar a DEC-032 (Groq padrão, Ollama por configuração, assistente desligado por padrão, modo roteirizado como degradação) | **Aberta — DEC-032 provisória** |
| **PND-027** | Persistência do estado “lida” das notificações por operador | **Médio:** hoje a leitura vale só na sessão do navegador; outro operador ou nova sessão vê tudo como não lido | Helcio Nogueira / Equipe Técnica | Definir identidade do operador, tabela/função de gravação e retenção; a interface atual tem papel leitor e não grava no banco | **Aberta — leitura só na sessão** |
| **PND-028** | Privacidade, termos de uso e retenção de dados do provedor de LLM em nuvem | **Alto:** com dados reais, contexto e notas de campo sairiam da concessionária (spec F09 §7) | Helcio Nogueira | Aprovação de segurança/concessionária, análise dos termos e da retenção do provedor ou retorno ao LLM local (DEC-010); até lá, só dados sintéticos | **Aberta — bloqueia dados reais no modo IA** |
| **PND-029** | Homologação do modelo com tool calling (Groq `openai/gpt-oss-120b`; Nemotron no Ollama) | **Médio:** qualidade, aderência às regras e latência não foram medidas em bateria | Equipe Técnica / Helcio | Bateria de perguntas reais do operador com metas de acerto de ferramenta, recusa (CA-012), injeção (CA-013) e latência; instalar o Ollama só com autorização | **Aberta — só uma chamada real curta registrada** |
| **PND-030** | Demonstração mobile da equipe de campo (DEC-033) | **Médio:** cria estado de chamado fora do PostgreSQL e expõe uma página sem autenticação na rede local | Helcio Nogueira | Ratificar o fluxo (enviar, etapas, cancelar), o armazenamento em arquivo local e a exposição só na rede local; decidir se chamados vão para o banco e se haverá identificação de equipe/operador | **Aberta — DEC-033 provisória; só demonstração** |

---

## 3. Detalhamento e Histórico de Resolução das Pendências

### Estado da revisão F07 — concluída no recorte experimental em 2026-11-09

Branch `feature/f07-modelo-treinado-sintetico`, base `e652661`, sem alterações
locais ao iniciar. Reproduzido 5 TP/29 FN/1 FP/82 TN (0,50). Candidata escolhida
na validação foi rejeitada: top-30 bruto de teste caiu de 14 para 11. Árvores
originais preservadas; política `review-v2` adota corte 0,25 calculado na
validação: 25 TP/9 FN/41 FP/42 TN, ranking inalterado. 29 regressões unitárias
e 118 testes completos passaram. Catálogo EPANET: 13 cenários, 9 perturbações
separadas e 111.033 observações correlacionadas; não são rótulos anuais novos.
Fila integrada por AppTest/PostgreSQL isolado: Pipe 329, amostra 5, score
0,510313; mapa/ficha/detalhe e janela de pressão conferidos sem mutar replay.
Navegador físico pendente: host indisponível. Checkpoint de análise `d5dd423`;
integração no checkpoint seguinte. PND-011 operacional aberta. Estado detalhado:
`implement/reports/f07-revisao-preditiva.md`. Próxima tarefa: base prognóstica
anual coerente, com acompanhamento e variáveis hidráulicas na origem, teste
externo reservado e definição de K/custo FP/FN pelo PO; não retunar o teste divulgado.

### PND-011 — experimento sintético autorizado em 2026-11-09

O PO autorizou treino sintético explicitamente identificado, registrado na
DEC-026. A base complementar atual foi avaliada por ferramenta executável e
permanece bloqueada como dataset supervisionado: sem períodos de observação,
negativos confirmados ou snapshots anteriores aos eventos. O novo experimento
usa cobertura/eventos gerados separadamente, Random Forest treinada e teste
temporal com desfechos purgados no corte. `scikit-learn==1.9.1` e transitivas
pinadas foram justificadas e instaladas. Isso atende ao experimento e **não
encerra PND-011 para uso operacional**. Evidência em
`implement/reports/f07-modelo-sintetico.md`.

### PND-001: Usuário-Alvo e Mercado (Resolvida via DEC-012)
- **Decisão:** Aprovada a **Opção A** pelo Product Owner Helcio Nogueira.
- **Resolução:** O produto foca estritamente nos **profissionais técnicos e de engenharia de operadoras de saneamento básico (concessionárias estaduais, privadas e autarquias municipais)**. Afasta-se a presunção de operação direta por prefeituras.

### PND-002: Framework de Apresentação da Interface (Resolvida via DEC-005)
- **Decisão:** Aprovada a **Opção A** pelo Product Owner Helcio Nogueira.
- **Resolução:** Adoção de **Web App em Python com Streamlit**, unificando a stack em Python 3.12, acelerando o desenvolvimento e viabilizando a demonstração interativa no navegador.

### PND-006 & PND-008: Abordagem de Priorização Preventiva e Modelagem de Falhas (Resolvidas via DEC-008)
- **Decisão:** Aprovada a **Opção C** pelo Product Owner Helcio Nogueira.
- **Resolução:** Adoção de modelagem preditiva de Machine Learning (Random Forest / Análise de Sobrevivência).
  - *Evento de Falha:* Rompimento estrutural ou vazamento expressivo que exigiu ordem de reparo/substituição.
  - *Horizonte Temporal:* 12 meses.
  - *Validação Temporal:* Divisão cronológica dos dados (*train/test temporal split*) sem vazamento de dados pós-evento.
  - *Explicabilidade:* Importância de variáveis calculada e apresentada para cada ativo.
  - *Tratamento de Incerteza:* Dados incompletos ativam ajuste de incerteza, mantendo o ativo sob atenção preventiva (**CA-009**).

### PND-009: Modelo e Runtime do Assistente de IA Local (Resolvida via DEC-010)
- **Decisão:** Aprovada a **Opção A** pelo Product Owner Helcio Nogueira.
- **Resolução:** Inferência 100% local via **Ollama**, utilizando o modelo **Nemotron 3 Nano 4B** (~2,8–2,9 GB de download). Garante privacidade total de dados críticos e execução fluida em computadores de demonstração.

### Integração à main — 2026-11-10

- Integradas, por solicitação do PO, `origin/feature/f07-priorizacao-preventiva` (d4aa9de) e `feature/f07-modelo-treinado-sintetico` (8c53853), com commits de merge e sem conflitos.
- Ambas as pontas são ancestrais da main. A árvore imediatamente após os merges coincide integralmente com 8c53853: não houve alteração adicional de código, contratos, dependências ou dados.
- Evidência de testes preservada: 118 aprovados em PostgreSQL descartável durante a recuperação do ambiente; suíte não repetida nesta integração porque a árvore executável é idêntica. A verificação visual no navegador permanece pendente.
- As demais branches não foram integradas por esta solicitação. Próximo passo: conferir a demonstração visual a partir da main.

### Ambiente local — recuperação em 2026-11-09

- Python 3.12.10 restaurado e `.venv` atualizada preservando os pacotes existentes; causa: interpretador base anterior removido.
- Stack idêntica ao `requirements.txt`, `pip check` sem conflitos e 118 testes aprovados em PostgreSQL descartável (89,785 s).
- Streamlit disponível em `http://127.0.0.1:8501`; health retornou `ok`. Verificação visual pelo operador pendente.
- O interpretador base recuperado fica em `scratch/python-runtime`; não remover essa pasta enquanto a `.venv` depender dela. Procedimento e limitações: [relatório de recuperação](../implement/reports/recuperacao-python-2026-11-09.md).

### PND-015: Enum de incerteza cadastral (Resolvida via DEC-014)
- **Resolução:** PO aprovou em 2026-10-31 os valores baixa, media, alta e indeterminada, definidos no contrato 2.13. Campo obrigatório, não nulável, sem padrão ou conversão silenciosa.
- **Governança:** A incerteza não reduz automaticamente a prioridade preventiva. A decisão não define limiares ou fórmula F07 e não resolve a elegibilidade temporal da PND-011.

### PND-010 e PND-016: Obtenção e inspeção da Net3 (histórico da aprovação técnica)
- **Data:** 2026-11-01.
- **Aprovação registrada:** O Product Owner confirmou nesta sessão que a obtenção e validação da Net3 estão aprovadas como evidência técnica. A aprovação não declara integração operacional nem replay implementado.
- **Artefato:** [Net3.inp](../implement/data/reference/net3/Net3.inp), copiado da biblioteca do WNTR 1.5.0 já instalado, preservado byte a byte e conferido contra o RECORD da distribuição.
- **SHA-256:** ea3e825c4fef0b5cba47fb06301bc85253f18b6364dc96c44d9fb492c40faa52.
- **Origem/licença:** [provenance.json](../implement/data/reference/net3/provenance.json) e [LICENSE-WNTR.md](../implement/data/reference/net3/LICENSE-WNTR.md); versão instalada conhecida, commit upstream não informado.
- **Inspeção:** 92 junções, 2 reservatórios, 3 tanques, 117 tubulações, 2 bombas, 0 válvulas, 5 padrões, 2 curvas e 18 controles. Unidades originais GPM; coordenadas de desenho sem CRS identificado.
- **Validação local:** EPS original de 168 h com EPANET 2.2, 169 amostras horárias, sem avisos/erros reportados; [manifesto detalhado](../implement/data/reference/net3/validation-detailed/manifest.json). Referência e resumos numéricos preservados entre execuções.
- **Ambiente confirmado novamente:** Python 3.12.10 e WNTR 1.5.0 importáveis no venv; Net3 carregada com 97 nós e 119 ligações; pip check informou No broken requirements found. Nenhuma instalação necessária.
- **Limitações:** 8 amostras de pressão negativa no nó 10, mínimo -0,6586295366 m em 47 h, preservadas para interpretação. Convergência numérica não é aceitabilidade operacional. Não existe conversão geográfica comprovada para WGS84.
- **Encaminhamento:** Artefatos e esta atualização aguardam versionamento/integração. Adaptador hidráulico do produto, exportação completa das séries, PostgreSQL e replay permanecem pendentes; PND-017, PND-018 e PND-019 continuam abertas.

### PND-017 e PND-018: Preparação do replay e ambiente de desenvolvimento (histórico da etapa anterior)
- **PND-018:** Configuração aprovada pelo PO e registrada na DEC-017: 3600 s simulados para 60 s reais, consulta a cada segundo, pausa/retomada explícitas, conclusão sem loop.
- **PND-017:** Esquema e invariantes registrados em contracts/replay-temporal.md antes da liberação operacional. PostgreSQL local preparado e verificado (DEC-018); ainda não há tabelas de replay aplicadas, cursor transacional, views restritas, worker ou agendador.
- **Preparação TNET3-03:** implement/data/prepared/net3/reference-v1 contém 169 amostras, 16.393 linhas nodais e 20.111 linhas de ligações, fonte simulado, unidades canônicas e hashes. Datas de demonstração explícitas; nenhuma alteração da referência.
- **Núcleo TNET3-04 (parcial):** Relógio imutável isolado, com fator 60 e controle de consultas futuras testados em memória. Não substitui integração PostgreSQL nem comprova CA-019 integral.
- **Verificação:** 22 testes Python aprovados; ambiente PostgreSQL local aprovado separadamente. Dados preparados ainda não foram importados para o banco.

### PND-017: Implementação persistente validada (histórico schema 2)
- **Incremento:** Tabelas e funções aplicadas no aquagraph_dev local; importação integral de 169 amostras, 16.393 linhas nodais e 20.111 de ligações, com hashes/unidades e oito pressões negativas preservados.
- **Atendido no backend:** Cursor/liberações transacionais, PKs/FKs, importação idempotente, consultas por papéis restritos, fila persistente, worker e agendador independentes de navegador.
- **Evidências atualizadas em 2026-11-07:** 43 testes com PostgreSQL real, sem falhas/erros/ignores; schema versão 2, hashes das migrações 001/002 conferidos e constraint de velocidade validada. Interrupção real de conexão fez rollback e retentativa segura; prova de relógio real liberou 3600 s simulados em 61,328325 s reais, sem liberar a amostra futura.
- **Referências desta etapa histórica:** DEC-019, contracts/replay-temporal.md (adendo 1.1), implement/data/environment/replay-postgres-validation-schema-v2.json e implement/reports/replay-postgres-schema-v2-tests.log. Estado vigente: integração complementar schema 3 descrita abaixo.
- **Revisão:** A implementação desta pendência está tecnicamente atendida no desenvolvimento local; aguarda revisão e integração antes do encerramento formal pela coordenação.
- **Fora da evidência:** Integração visual das telas, serviço automático/implantação externa, telemetria real e execução de análises F07/F10. A reprodução de prova foi pausada e o serviço de prova encerrado.

### PND-023: Limiar e regra de ganho dos sensores virtuais (F06) — aberta em 2026-11-10

- **Origem:** DEC-030 (provisória), branch `feature/f06-sensores-virtuais`, integrada em `feature/ui-explicacoes-visual`. O `plan.md` F06 fixa 0,5 mca como limiar padrão; o CA-008 chama de desprezível ΔP < 0,2 mca.
- **Implementado:** padrão 0,5 mca / 1,0 L/s, configurável na Tela 2 com piso de 0,2 mca e 0,1 L/s (abaixo disso o Δ se confunde com o ruído de convergência da execução pareada); ganho `min(1, |Δ|/(5·L))`; prioridade alta ≥ 0,6 e média ≥ 0,4.
- **Decisão do PO:** confirmar ou trocar o padrão de pressão (0,5 ou 0,2 mca), a vazão padrão, os pisos, a saturação em 5 × o limiar e os cortes de prioridade. Nenhum desses valores foi medido em instrumento real.

### PND-024: Velocidade de 30 s/h, lançador e Tela 1 ao vivo (DEC-028) — aberta em 2026-11-10

- **Origem:** pedido P1/P2 do PO em 10/11/2026 ([plano](plano-feedback-po-2026-11-10.md)). DEC-028 provisória, branch `feature/tela1-ao-vivo`, integrada em `feature/ui-explicacoes-visual`.
- **Implementado:** migração 004 (60 ou 30 s reais por hora simulada, escolhida na criação; outro valor recusado pelo banco), lançador `tools/demo_ao_vivo.py` (padrão 30 s/h, pausa ao sair) e chave "Acompanhar ao vivo" (consulta a cada ~2 s, recarga com amostra nova, sem avançar o relógio). A 30 s/h, as 169 amostras terminam em 84 minutos.
- **Decisão do PO:** confirmar a opção de 30 s/h e o padrão do lançador; o modo ao vivo ligado por padrão para reprodução em execução, com "Atualizar consulta" quando desligado; a reprodução padrão pela atividade do worker (últimos 30 s); e o indício "serviço de reprodução parado?" após 15 s sem atividade do worker.

### PND-025: Níveis e limiares da avaliação agendada (DEC-029) — aberta em 2026-11-10

- **Origem:** pedidos P3/P4 do PO em 10/11/2026. DEC-029 provisória, branch `feature/tela1-ao-vivo`, integrada em `feature/ui-explicacoes-visual`.
- **Implementado:** migração 005 e `risk_monitor`: o serviço grava uma avaliação por amostra liberada, com nível Monitorar (< 10 mca), Atenção do operador (10 a 20 mca) ou Acionar equipe técnica (≥ 20 mca) sobre a maior queda de pressão em relação à média das amostras liberadas; Top 5 F07 e Top 5 RF em listas separadas; limitações no payload. Na série Net3 completa: 1 indisponível, 90 monitorar, 73 atenção e 5 acionar equipe. A série não tem vazamento injetado: os níveis refletem demanda e bombas.
- **Decisão do PO:** confirmar ou trocar a métrica e os limiares, o conteúdo gravado e o significado de "Acionar equipe técnica" (hoje, só recomendação na tela; nenhuma notificação). Os limiares não foram calibrados; isso e o detector F10 continuam pendentes.

### PND-030: Demonstração mobile da equipe de campo (DEC-033) — aberta em 2026-11-11

- **Origem:** pedido do usuário de 11/11/2026. DEC-033 provisória, branch `feature/mobile-equipes`.
- **Implementado:** `src/services/field_dispatch.py` (chamados em arquivo local), `src/mobile/server.py` e `campo.html` (celular), `src/ui/field_panel.py` (botão, etapa e QR code na seção 3) e `tools/demo_celular.py`. Testes: `tests/test_campo_mobile.py` (arquivo, servidor HTTP e faixa) e `test_secoes_app` (clique em “Enviar equipe” com PostgreSQL).
- **Decisão do PO:** manter em arquivo ou levar ao banco; identidade da equipe e do operador; autenticação antes de qualquer uso fora de demonstração.

### PND-026 a PND-029: Assistente F09 com provedor em nuvem (DEC-032) — abertas em 2026-11-10

- **Origem:** decisão do usuário de 10/11/2026 (Groq no lugar do Ollama local). DEC-032 provisória, branch `feature/f09-assistente-ia` (serviço) e `feature/f09-assistente-ui` (interface).
- **Implementado (serviço):** `implement/src/assistant/` com configuração por ambiente/`.env`, clientes Groq, Ollama e roteirizado, allowlist de ferramentas, prompt com recusa de cálculo por texto e sanitização de notas de campo. 57 testes unitários sem rede externa (`implement/reports/f09-assistente-ia-servico-tests.log`) e uma chamada real curta à Groq com dados sintéticos.
- **Decisão do PO:** PND-026 ratificar o provedor; PND-027 decidir se e como gravar a leitura por operador; PND-028 aprovar privacidade e termos antes de qualquer dado real; PND-029 definir a bateria de homologação e autorizar (ou não) a instalação do Ollama.

### PND-019: Mocks complementares (histórico da entrega do gerador/dataset)

- **Entrega:** Gerador 1.0.0 e dataset auxiliar em mocks/net3-complementar/v1; semente 19019, referência 2026-11-01T00:00:00+00:00, regras/faixas/hashes no manifesto. 117 tubulações, 15 eventos, 15 inspeções, 15 intervenções e 6 sensores acústicos de inventário.
- **Validação:** Sete testes direcionados aprovados: reprodução byte a byte, hash Net3 preservado, IDs e vínculos, cronologia, desconhecidos, filtro temporal, recusa de sobrescrita e de referência adulterada. Ver implement/reports/pnd019-mocks-complementares.md.
- **Limites:** Sem importação F01/PostgreSQL, GIS/CRS inventado, leituras acústicas, calibração F07/F10 ou telemetria real. Sem dependências ou contratos canônicos novos. Revisão/integração pendentes antes do fechamento formal; PND-011 continua aberta. Menções anteriores à PND-019 aberta descrevem as etapas históricas.

### Estado vigente: integração complementar F01/PostgreSQL/UI — em revisão

- **Entregue:** PND-019 aprovada/versionada em 242c79e; adaptador complementar, serviços de ingestão/consulta, migração 003 e UI Streamlit implementados nesta branch. 168 registros importados: 117 atributos, 15 eventos, 15 inspeções, 15 intervenções e 6 sensores de inventário.
- **Verificado:** Schema 3, hashes, idempotência, rollback, papéis restritos, referência imutável e ocultação de fatos futuros. AppTest valida Desconhecido, histórico e rerun sem avanço do cursor. Suíte com PostgreSQL habilitado: 59 aprovados, zero ignorados. Prova real: 3600 s simulados em 61,443276 s reais.
- **Referências:** DEC-021, contracts/integracao-mocks.md, implement/data/environment/integration-mocks-postgres-validation.json, implement/reports/integration-mocks-postgres-tests.log e relatório implement/reports/integration-mocks-postgresql.md.
- **Pendente:** Adaptadores GIS/SCADA completos, mapa/CRS comprovado, timeline SCADA, controles visuais do relógio, Tela 2, implantação externa e elegibilidade/calibração F07/F10. Inspeção visual no navegador não verificada; sem alegação de validação operacional.
- **Revisão:** Correção documental solicitada após revisão técnica; requer nova revisão antes de integrar/versionar a entrega. As ausências registradas nas subseções históricas não descrevem o estado desta integração.
