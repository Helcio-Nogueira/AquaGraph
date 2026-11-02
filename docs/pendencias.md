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
| **PND-005** | Calibração dos limiares de atualidade (Freshness) para telemetria | **Médio:** afeta gatilhos de alerta de sensores desatualizados | Equipe Técnica / Helcio | Levantamento das rotinas de pooling típicas em SCADA de saneamento (proposta provisória: 2 horas) | **Resolvida provisoriamente (2 h / 24 h em tempo simulado) — DEC-036** |
| **PND-006** | Metodologia de priorização preventiva de ativos da rede | **Médio:** calibra o ranking visual de ativos para manutenção no MVP | Helcio Nogueira | Definição da abordagem analítica de priorização | **RESOLVIDA (Opção C: Modelagem Preditiva de Machine Learning / Sobrevivência — DEC-008)** |
| **PND-007** | Escopo e viabilidade de modelagem de sensores acústicos | **Baixo:** acústica requer modelo complementar não nativo do EPANET | Equipe Técnica | Manter fora do MVP (Etapa A/B) e tratar no roadmap futuro | **Postergar para Etapa C** |
| **PND-008** | Formalização do horizonte temporal e evento de falha para ML | **Baixo:** especificação do target e split temporal do modelo | Helcio Nogueira | Definição de evento, horizonte e ausência de data leakage | **RESOLVIDA (Evento: rompimento com reparo; Horizonte: 12 meses; Split temporal — DEC-008)** |
| **PND-009** | Seleção de modelo e infraestrutura para Assistente de IA Local (Camada 5) | **Médio:** (não bloqueia MVP; afeta o incremento F09) | Helcio Nogueira | Escolha de runtime local e modelo balanceado em footprint | **RESOLVIDA (Ollama local com Nemotron 3 Nano 4B — DEC-010)** |
| **PND-010** | Disponibilização e inspeção do arquivo Net3 `.inp` | **Alto:** bloqueia a execução e a evidência do experimento hidráulico Net3 | Equipe Técnica / Helcio | Fornecer o arquivo, origem, licença/uso permitido e referência de versão/hash | **RESOLVIDA tecnicamente em 2026-11-01 — obtenção/inspeção aprovadas; artefatos versionados (`49cd26f`, `0e6d380`) — DEC-022** |
| **PND-011** | Elegibilidade da base temporal para treinar e avaliar F07 | **Alto:** impede declarar propensão de falha calibrada em 12 meses | Helcio Nogueira / Equipe Técnica | Histórico com ativos sem falha, períodos de observação e eventos datados (a decisão sobre a dependência `scikit-learn` foi registrada provisoriamente em 2026-11-02 — DEC-027/DEC-047) | **Aberta quanto à elegibilidade da base real — dependência scikit-learn decidida provisoriamente (DEC-027/DEC-047); a F07 roda sobre base sintética rotulada e suas métricas não são evidência de desempenho** |
| **PND-012** | Provedor, plano, domínio e data de início da VPS | **Alto:** bloqueia implantação externa e início do mês de avaliação | Helcio Nogueira | Definir provedor, orçamento por pelo menos um mês, domínio, data e capacidade inicial | **Aberta — DEC-013; artefatos de implantação preparados sem execução (DEC-053)** |
| **PND-013** | RPO/RTO, retenção e destino externo dos backups | **Alto:** afeta recuperação de dados e artefatos | Equipe Técnica / Helcio | Definir metas, destino, retenção e executar teste de restauração | **Aberta — DEC-013; artefatos de implantação preparados sem execução (DEC-053)** |
| **PND-014** | Capacidade real da VPS e do endpoint Ollama privado | **Médio:** pode limitar filas, simulações e interação agêntica | Equipe Técnica | Medir CPU, RAM, disco, latência, timeout e acelerador efetivo | **Aberta — não bloqueia desenho documental; artefatos de implantação preparados sem execução (DEC-053)** |
| **PND-015** | Valores de incerteza_cadastral em AvaliacaoPrioridade | **Alto:** enum obrigatório indefinido bloqueava conformidade integral do modelo | Helcio Nogueira | Aprovar valores e semântica, sem redução automática da prioridade preventiva | **RESOLVIDA em 2026-10-31 — DEC-014: baixa, media, alta, indeterminada** |
| **PND-016** | Obtenção e inspeção do arquivo Net3 `.inp` | **Alto:** bloqueia preparação da base fixa e a reprodução da Tela 1 | Equipe Técnica / Helcio | Seguir procedimento de `docs/implantacao.md`, registrar origem, hash, licença, unidades e contagens observadas | **RESOLVIDA tecnicamente em 2026-11-01 — evidência Net3 aprovada; artefatos versionados (`49cd26f`, `0e6d380`) — DEC-022; adaptador/replay não implementados** |
| **PND-017** | Esquema de referência completa versus amostras liberadas | **Alto:** evita acesso a dados futuros pelos detectores | Dados e Integração / Simulação | Definir tabelas/consultas restritas, cursor, idempotência e política de reinício | **Aberta — esquema registrado e PostgreSQL dev disponível; faltam persistência e validação do replay; implementação local pelas tarefas TNET3-05 em diante (DEC-041)** |
| **PND-018** | Configuração do relógio de demonstração | **Médio:** define relação entre tempo real, simulado e frequência de consulta | Especificação e Produto | Aprovar passo, frequência, aceleração, pausa, retomada e fim da série | **RESOLVIDA quanto à configuração — DEC-017: 1 h simulada / 60 s reais; implementação pendente** |
| **PND-019** | Gerador e dataset de mock data complementar | **Médio:** evita dados sintéticos incoerentes ou mutáveis | Dados e Integração / Validação | Definir regras, faixas, semente, versão e data de referência | **Resolvida provisoriamente quanto aos parâmetros; geração pendente — DEC-037, DEC-038** |
| **PND-020** | Ratificação das decisões provisórias DEC-019..DEC-053, com a lista à parte de desvios da resolução recomendada pelo verificador (ver detalhamento) | **Alto:** uma decisão rejeitada exige um commit de correção guiado pelo mapa de reversão (§9 do `PROJECT_STATE.md`); o desvio C-08 tem reversão de custo alto depois da TCV-02.b (M3) | Helcio Nogueira | Ratificação ou rejeição de cada DEC pelo PO (status "Aceita" ou "Rejeitada") e decisão explícita sobre cada desvio da lista à parte | **Aberta — DEC-019** |
| **PND-021** | Georreferência real da rede (CRS) | **Médio:** sem CRS, o mapa da Net3 é esquemático (`ESQUEMA:net3`) e a exportação para GIS fica proibida | Helcio Nogueira | Só com dados autorizados (Etapa C) | **Aberta — DEC-029** |
| **PND-022** | Análise de sobrevivência da F07 (parte da DEC-008 adiada) | **Médio:** a DEC-008 fica atendida em parte; o MVP usa Random Forest sobre base sintética rotulada "não validada" | Helcio Nogueira | Decisão do PO sobre quando implementar a parte adiada da DEC-008 | **Aberta — DEC-047** |

---

## 3. Detalhamento e Histórico de Resolução das Pendências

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

### PND-015: Enum de incerteza cadastral (Resolvida via DEC-014)
- **Resolução:** PO aprovou em 2026-10-31 os valores baixa, media, alta e indeterminada, definidos no contrato 2.13. Campo obrigatório, não nulável, sem padrão ou conversão silenciosa.
- **Governança:** A incerteza não reduz automaticamente a prioridade preventiva. A decisão não define limiares ou fórmula F07 e não resolve a elegibilidade temporal da PND-011.

### PND-010 e PND-016: Obtenção e inspeção da Net3 (Resolução técnica aprovada)
- **Data:** 2026-11-01.
- **Aprovação registrada:** O Product Owner confirmou nesta sessão que a obtenção e validação da Net3 estão aprovadas como evidência técnica. A aprovação não declara integração operacional nem replay implementado.
- **Artefato:** [Net3.inp](../implement/data/reference/net3/Net3.inp), copiado da biblioteca do WNTR 1.5.0 já instalado, preservado byte a byte e conferido contra o RECORD da distribuição.
- **SHA-256:** ea3e825c4fef0b5cba47fb06301bc85253f18b6364dc96c44d9fb492c40faa52.
- **Origem/licença:** [provenance.json](../implement/data/reference/net3/provenance.json) e [LICENSE-WNTR.md](../implement/data/reference/net3/LICENSE-WNTR.md); versão instalada conhecida, commit upstream não informado.
- **Inspeção:** 92 junções, 2 reservatórios, 3 tanques, 117 tubulações, 2 bombas, 0 válvulas, 5 padrões, 2 curvas e 18 controles. Unidades originais GPM; coordenadas de desenho sem CRS identificado.
- **Validação local:** EPS original de 168 h com EPANET 2.2, 169 amostras horárias, sem avisos/erros reportados; [manifesto detalhado](../implement/data/reference/net3/validation-detailed/manifest.json). Referência e resumos numéricos preservados entre execuções.
- **Ambiente confirmado novamente:** Python 3.12.10 e WNTR 1.5.0 importáveis no venv; Net3 carregada com 97 nós e 119 ligações; pip check informou No broken requirements found. Nenhuma instalação necessária.
- **Limitações:** 8 amostras de pressão negativa no nó 10, mínimo -0,6586295366 m em 47 h, preservadas para interpretação. Convergência numérica não é aceitabilidade operacional. Não existe conversão geográfica comprovada para WGS84.
- **Encaminhamento:** Artefatos e esta atualização aguardam versionamento/integração. Adaptador hidráulico do produto, exportação completa das séries, PostgreSQL e replay permanecem pendentes; PND-017, PND-018 e PND-019 continuam abertas. *Atualizado em 2026-11-02 — ver DEC-022: os artefatos estão versionados (`49cd26f`, `0e6d380`); continuam pendentes o adaptador hidráulico do produto e o replay persistente.*

### PND-017 e PND-018: Preparação do replay e ambiente de desenvolvimento
- **PND-018:** Configuração aprovada pelo PO e registrada na DEC-017: 3600 s simulados para 60 s reais, consulta a cada segundo, pausa/retomada explícitas, conclusão sem loop.
- **PND-017:** Esquema e invariantes registrados em contracts/replay-temporal.md antes da liberação operacional. PostgreSQL local preparado e verificado (DEC-018); ainda não há tabelas de replay aplicadas, cursor transacional, views restritas, worker ou agendador. *Atualizado em 2026-11-02 — ver DEC-026: o PostgreSQL 17.11 dev também está instalado na máquina desta execução (`127.0.0.1:55432`, fora do repositório); as tabelas de replay continuam não aplicadas.*
- **Preparação TNET3-03:** implement/data/prepared/net3/reference-v1 contém 169 amostras, 16.393 linhas nodais e 20.111 linhas de ligações, fonte simulado, unidades canônicas e hashes. Datas de demonstração explícitas; nenhuma alteração da referência.
- **Núcleo TNET3-04 (parcial):** Relógio imutável isolado, com fator 60 e controle de consultas futuras testados em memória. Não substitui integração PostgreSQL nem comprova CA-019 integral.
- **Verificação:** 22 testes Python aprovados; ambiente PostgreSQL local aprovado separadamente. Dados preparados ainda não foram importados para o banco.

### Atualização de 2026-11-02: decisões provisórias DEC-019..DEC-053
- **Origem:** decisões provisórias registradas em `docs/decisoes.md` (DEC-019, política de provisórias), com o texto integral em `docs/decisoes.md` §2 (copiado da antiga §1.3 de `docs/plano/01-decisoes.md`, removida na T00-05); ações desta seção conforme `docs/plano/01-decisoes.md` §1.6 (tarefa T00-04). Nenhuma pendência foi resolvida por inferência silenciosa (`docs/coordenacao-agentes.md` §10): cada mudança de status cita a DEC que a provoca, e as DECs aguardam ratificação do PO (PND-020).
- **PND-005:** Resolvida provisoriamente (2 h / 24 h em tempo simulado) pela DEC-036: leitura desatualizada quando `agora_simulado − leitura.timestamp > 2 h`; `sem_comunicacao` quando `agora_simulado − ultima_comunicacao > 24 h`; tudo medido em tempo simulado.
- **PND-010 e PND-016:** os artefatos já estão versionados (`49cd26f`, `0e6d380`) — tarefa documental (DEC-022). O encaminhamento "aguardam versionamento/integração" do detalhamento de 2026-11-01 refere-se ao estado daquela data.
- **PND-011:** dependência scikit-learn **decidida provisoriamente** (DEC-027/DEC-047); a **elegibilidade da base real continua aberta**; a F07 roda sobre base sintética rotulada e suas métricas não são evidência de desempenho. Este registro é pré-condição para instalar o scikit-learn na T07-09; sem ele, vale a CT-03.
- **PND-012, PND-013 e PND-014:** continuam abertas; os artefatos de implantação são preparados sem execução (DEC-053).
- **PND-017:** implementação local pelas tarefas TNET3-05 em diante (DEC-041).
- **PND-019:** Resolvida provisoriamente quanto aos parâmetros (DEC-037: catálogo único de fixtures; DEC-038: gerador determinístico); a geração continua pendente.

### Atualização de 2026-11-02: sincronização do estado (T00-07)
- **Origem:** sincronização documental autorizada provisoriamente pela DEC-022 (item 5); fonte de verdade: o git. O histórico acima foi mantido, com notas "Atualizado em 2026-11-02".
- **Net3:** não há mais pendência de versionamento nem bloqueio da Net3. O `.inp`, a licença, a proveniência e as evidências de validação estão versionados no commit `49cd26f`, e a preparação `reference-v1`, no `0e6d380` (PND-010 e PND-016 resolvidas tecnicamente). Continuam pendentes o adaptador hidráulico do produto (M8) e o replay persistente (PND-017).
- **PostgreSQL:** 17.11 dev instalado nesta máquina (DEC-026); detalhes em `docs/auditoria.md` §7.
- **Registro central:** este arquivo continua sendo o registro das PNDs; o estado das tarefas e os bloqueios em curso ficam no `PROJECT_STATE.md` (§4 e §6), conforme a DEC-022 (item 6).
- **Numeração de CA (DEC-023):** as citações deste arquivo (CA-009 na PND-006/PND-008 e CA-019 na PND-017) já usam o sentido de `docs/validacao.md` §2; nenhuma renumeração foi necessária.

### PND-020: Ratificação das decisões provisórias DEC-019..DEC-053
- **Responsável:** Helcio Nogueira.
- **Questão:** ratificar ou rejeitar as decisões provisórias DEC-019..DEC-053, adotadas pela DEC-019 conforme a resolução recomendada pelo verificador cruzado. Se uma for rejeitada, o executor segue o "Como reverter" da DEC e registra uma DEC substituta; o mapa de reversão (commits e arquivos por DEC) está na §9 do `PROJECT_STATE.md`.
- **Lista à parte — desvios da resolução recomendada pelo verificador, para decisão explícita:**
  1. **C-08, DEC-031 item 5** — entidades `Bomba`/`Valvula` em vez de `Trecho.tipo_ligacao` (reversão de custo alto; pedido prioritário, antes da TCV-02.b) e nenhuma válvula experimental (custo baixo).
  2. **C-22, DEC-045 item 1** — "pendente de execução" derivado em `VisaoCenario`, não gravado em `Cenario.status` (custo baixo).
  3. **C-07, DEC-030 item 7** — vínculo narrativo → Net3 no catálogo de fixtures, não no `id_mapping.json` (custo baixo).

### PND-021: Georreferência real da rede (CRS)
- **Origem:** DEC-029 (mapa esquemático em coordenadas de desenho). As coordenadas da Net3 estão em unidades de desenho, sem CRS; o setor usa `Setor.sistema_coordenadas = "ESQUEMA:net3"` e nenhuma georreferência sintética é criada.
- **Condição:** georreferência real só com dados autorizados (Etapa C).

### PND-022: Análise de sobrevivência da F07
- **Origem:** DEC-047. A análise de sobrevivência não entra no MVP: a DEC-008 fica atendida em parte (Random Forest sobre base sintética rotulada "não validada"), e a parte adiada fica registrada nesta pendência.
