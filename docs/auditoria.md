# AquaGraph — Auditoria do Estado do Projeto

| Campo | Valor |
|---|---|
| Data da auditoria | Histórico iniciado em 2026-11-01; estado vigente da integração atualizado em 2026-11-07 (seção 9) |
| Escopo | Documentação SDD, contratos, mocks, código, testes e rede experimental |
| Método | Inspeção de arquivos rastreados, busca de referências e `git status` |

> As seções 1–8 preservam fotografias históricas de etapas anteriores e não são
> a classificação vigente. O estado atual está na seção 9: adaptador complementar
> F01, ingestão PostgreSQL (migração 003), serviços e UI Streamlit de consulta
> implementados e validados, em revisão. O dataset PND-019 foi aprovado/versionado.
> GIS/SCADA completos, mapa com CRS comprovado e funcionalidades completas das
> telas permanecem pendentes; inspeção visual no navegador não verificada.

## 1. Resultado executivo

O projeto possui documentação SDD, modelos de domínio e DataStore em implement/src/.
Em 2026-11-01, a obtenção, inspeção e execução computacional local da Net3 foram
aprovadas como evidência técnica pelo Product Owner. O INP, a licença, a proveniência,
o utilitário de validação e as evidências estão em implement/data/reference/net3/
e implement/tools/validate_net3.py, ainda pendentes de versionamento nesta branch.

Essa validação não constitui adaptador hidráulico integrado, exportação completa
de séries para o aplicativo, integração operacional ou replay implementado.
Também não comprova modelo preditivo treinado nem aceite operacional das telas.

Também não há evidência de VPS, Docker Compose, PostgreSQL operacional, Tailscale, Caddy, APScheduler, worker ou backup executado. A implantação híbrida está documentada como planejamento em [docs/implantacao.md](implantacao.md), não como ambiente disponível.

As decisões aprovadas permanecem preservadas:

- Streamlit em [DEC-005](decisoes.md);
- F07 com Random Forest/análise de sobrevivência, horizonte de 12 meses e validação temporal em [DEC-008](decisoes.md);
- Ollama/Nemotron 3 Nano 4B em [DEC-010](decisoes.md);
- cinco papéis em [`agents/README.md`](../agents/README.md).

## 2. Classificação por domínio — fotografia histórica de 2026-11-01

Tabela histórica, superada pelas atualizações das seções 5–9; a classificação
vigente da integração complementar F01/PostgreSQL/UI está na seção 9.

| Domínio | Classificação | Evidência | Limitação |
|---|---|---|---|
| Governança SDD | Apenas documentado | `AGENTS.md`, `agents/README.md`, `docs/architecture/SDD.md` | Não há implementação para verificar integração |
| Contratos de dados | Apenas documentado | `contracts/README.md` descreve 13 entidades | Não há schemas executáveis ou validadores rastreados |
| Mocks complementares | Planejado; parcialmente ausente | `mocks/README.md` e fixtures GIS existentes | SCADA, manutenção e hidráulica ainda não estão completos |
| F01–F08 | Especificado; implementação parcial | `implement/src/domain` e `implement/src/persistence` | Adaptadores, telas e serviços permanecem ausentes |
| F07 | Decisão aceita; implementação ausente | `DEC-008`, `docs/specs/F07-*` | Não há base temporal ou modelo treinado |
| F09 | Especificado para incremento futuro | `docs/specs/F09-*`, `DEC-010` e `DEC-011` | Ollama e ferramentas não verificadas no repositório |
| F10 detecção/localização | Especificado nesta consolidação | `docs/specs/F10-deteccao-localizacao` | Sem dados, código ou métricas executadas |
| Net3/EPANET | Obtenção e validação local aprovadas; versionamento pendente | INP e manifesto em implement/data/reference/net3; WNTR 1.5.0 e EPS EPANET 2.2 verificados | Sem adaptador de produto, integração operacional ou replay; CRS desconhecido e pressões negativas registradas |
| Validação | Testes locais e Net3 verificados parcialmente | 10 testes existentes passaram; manifesto de validação Net3 disponível | Não verifica integração operacional, replay ou os critérios completos das telas |

## 3. Evidências da auditoria anterior (histórico)

- `git ls-files` lista apenas `implement/src/` e `implement/tests/` para código/testes; não há `.inp`, séries ou scripts Net3.
- `python -c "import wntr; print(wntr.__version__)"` falhou com `ModuleNotFoundError: No module named 'wntr'`; nenhuma instalação foi feita nesta tarefa.
- `git status --short` e `git diff --stat` para preservar alterações locais.
- Busca textual por Net3, F07, F09, ActiveSensing, Random Forest, Streamlit e Ollama.
- Inspeção de `README.md`, `contracts/README.md`, `mocks/README.md`, requisitos, decisões, roadmap e specs.
- Após a auditoria inicial, foi criado [`docs/coordenacao-agentes.md`](coordenacao-agentes.md)
  com a matriz operacional, backlog, isolamento e prompts da primeira tarefa.
- Foi criada a configuração curta [`/.github/copilot-instructions.md`](../.github/copilot-instructions.md),
  que referencia `AGENTS.md`; ela não despacha sessões nem configura o Codex.

## 4. Próximas tarefas executáveis

1. Versionar e integrar a referência Net3 e as evidências técnicas aprovadas de obtenção/inspeção.
2. Implementar o adaptador hidráulico do produto e a exportação completa de séries por elemento; o WNTR compatível e a EPS local de validação já foram verificados.
3. Definir o esquema PostgreSQL para referência completa, amostras liberadas e cursor de reprodução.
4. Criar os contratos executáveis e os mocks complementares F01.
5. Implementar o worker/agendador da Tela 1 com idempotência e sem acesso futuro.
6. Implementar a Tela 2 e o isolamento de snapshots/cenários.
7. Implementar F07 apenas com dataset elegível; mocks não comprovam calibração.
8. Implementar a allowlist de ferramentas F09 após os serviços centrais existirem.

## 5. Evidência técnica Net3 aprovada em 2026-11-01

A atualização abaixo supera exclusivamente as antigas conclusões de ausência do
artefato e falha de importação WNTR. As demais áreas não foram revalidadas nesta
tarefa. Nenhuma instalação ou mudança de dependência foi realizada.

- **Origem:** biblioteca do WNTR 1.5.0 instalado. [Referência e procedimento](../implement/data/reference/net3/README.md), [proveniência](../implement/data/reference/net3/provenance.json) e licença preservados.
- **Integridade:** INP com 31.249 bytes, SHA-256 ea3e825c4fef0b5cba47fb06301bc85253f18b6364dc96c44d9fb492c40faa52, coincidente com o RECORD instalado e inalterado após execução.
- **Contagens observadas:** 97 nós (92 junções, 2 reservatórios, 3 tanques), 119 ligações (117 tubulações, 2 bombas), 0 válvulas. Rede conexa, com 5 padrões, 2 curvas e 18 controles.
- **Condições:** GPM, H-W, DDA, duração de 604.800 s e relatório horário. Coordenadas sem CRS; não interpretar diretamente como WGS84.
- **Execução:** WNTR 1.5.0 / EPANET 2.2, 169 amostras completas, valores finitos e variabilidade temporal. Sem avisos/erros reportados, error_code=None e convergência estrita habilitada no leitor.
- **Diagnóstico preservado:** 8 amostras de pressão negativa no nó 10, mínimo -0,6586295366 m em 47 h. Isso limita a interpretação operacional; os valores não foram corrigidos artificialmente.
- **Evidência detalhada:** [manifest.json](../implement/data/reference/net3/validation-detailed/manifest.json), [relatório EPANET](../implement/data/reference/net3/validation-detailed/epanet_report.rpt) e [resumo temporal SI](../implement/data/reference/net3/validation-detailed/timeseries_summary_si.csv).
- **Repetição:** resumos temporais coincidiram byte a byte entre as execuções locais; isso não garante igualdade binária em outros ambientes ou versões.
- **Regressão anterior:** 10 testes de domínio/DataStore passaram. A atualização documental não reexecutou a EPS ou esses testes.
- **Verificação do ambiente nesta atualização:** Python 3.12.10, venv ativo, WNTR 1.5.0 importado e Net3 carregada com 97 nós/119 ligações. pip check: No broken requirements found.
- **Aprovação:** registrada pelo Product Owner nesta sessão como evidência técnica; sem alegação de integração operacional ou replay concluído.
- **Estado Git:** branch feature/net3-obter-inp-validar-origem-estrutura-hidraulica, base main no commit 4e2883daead1c20c504705b743690a258b7e69c8. Artefatos e documentação ainda aguardam commit/integração.

### Comandos de referência (diretório implement)

```powershell
..\.venv\Scripts\python.exe -B tools/validate_net3.py --acquire
..\.venv\Scripts\python.exe -B tools/validate_net3.py --output data/reference/net3/validation-detailed
..\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
..\.venv\Scripts\python.exe -m pip check
```

Os diretórios de validação já existem; para repetir o utilitário, indicar um novo
diretório com --output, preservando as evidências anteriores. O resumo temporal
não contém todas as séries por elemento e não implementa o replay da Tela 1.

## 6. Preparação hidráulica, relógio isolado e PostgreSQL de desenvolvimento
Atualização em 2026-11-01; não é evidência de integração operacional.

- **Referência:** Mantida a Net3 aprovada, SHA-256 ea3e825c4fef0b5cba47fb06301bc85253f18b6364dc96c44d9fb492c40faa52.
- **TNET3-03:** Preparação completa em implement/data/prepared/net3/reference-v1: 169 instantes, 97 nós/119 ligações por instante, 16.393 linhas nodais e 20.111 linhas de ligações. Manifesto registra fonte simulado, conversões, cenário, hash e origem temporal de demonstração.
- **Preservação:** As oito pressões negativas do nó 10 permanecem no dataset; bombas mantêm IDs/tipos e velocidade linear desconhecida não é preenchida com zero.
- **TNET3-04 parcial:** Núcleo do relógio testado em memória: 1 h simulada = 60 s reais, pausa/retomada, idempotência, proibição de consulta futura e conclusão sem loop. Não é worker ou replay persistente.
- **PostgreSQL dev:** Instância 17.11 em 127.0.0.1:55432, banco aquagraph_dev, UTC/UTF8, SCRAM-SHA-256 e usuário sem superprivilégios. Dados/credenciais fora do repositório/OneDrive. Nenhum serviço Windows ou PATH global criado.
- **Evidência ambiente:** [postgres-dev-validation.json](../implement/data/environment/postgres-dev-validation.json); conexão, gravação/leitura, rollback, rejeição de senha inválida e parada/reinício verificados.
- **Testes Python:** 22 passaram: 6 preparação, 6 relógio e 10 regressões anteriores.
- **Contratos/decisões:** [replay-temporal.md](../contracts/replay-temporal.md), DEC-017 e DEC-018. Modelos de domínio existentes não foram alterados; nenhuma dependência Python adicionada.
- **Pendências:** Aplicação do esquema, importação no PostgreSQL, cursor/liberação transacional, papel de consulta restrito, worker/agendador e integração da Tela 1. PND-017 continua aberta e CA-019 integral não foi demonstrado.
- **Estado:** Nova branch feature/net3-preparar-series-replay-temporal-60x, base 49cd26fce31c8dc9244bdf68f85e0d4c4eb12e3d, sem commit/merge/push nesta entrega.

## 7. PND-017 — backend persistente de replay validado localmente (histórico schema 2)

Este incremento supera as pendências de schema/importação/worker/agendador
registradas na seção 6 somente no limite do backend de desenvolvimento. Não
declara telas integradas, implantação externa ou operação de concessionária.

- Base: main, commit 0e6d380da903f6097e63de4f22bd4175d41b8e82, estado inicial limpo. Branch: feature/replay-postgresql-importacao-worker-consultas-restritas.
- Schema versão 2 no aquagraph_dev, revalidado em 2026-11-07. Migração 001 preservada, hash 0c8d9bc5786c1e248d2088628005fdcb165c8e2a83a23ec0fdcb72ebb5244517; migração 002, hash 2bc4e278e774eb9116c0ffcddc27504da9f0488a5654add91b22d9854b6e0101. Hashes conferidos com o banco; constraint de velocidade validada.
- Importação: 169 amostras, 16.393 linhas nodais, 20.111 de ligações. Repetição idempotente; erros revertem importação integral. Referência Net3 e arquivos preparados não foram modificados.
- Segurança: papéis sem superuser/createdb/createrole; leitor somente em views temporais. Acesso direto à referência e funções de controle negado. Credenciais novas somente no pgpass local privado.
- Concorrência/atomicidade: bloqueios no replay, SKIP LOCKED para jobs e chaves únicas; workers concorrentes não duplicam. Falha durante publicação e interrupção real de conexão de teste reverteram cursor/liberações.
- Agenda/worker: processo explícito independente do navegador/LLM, consulta-alvo de 1 s compensada pelo tempo de SQL, sem WNTR no loop. Pausa/retomada, fim sem loop e reconexão conservando cursor testados.
- Evidência desta etapa histórica: [manifesto schema 2](../implement/data/environment/replay-postgres-validation-schema-v2.json) e [log](../implement/reports/replay-postgres-schema-v2-tests.log). 43 testes com PostgreSQL real, zero falhas/erros/ignores. Resumo: implement/data/environment/replay-postgres-final-tests.json.
- Prova real desta etapa: amostra horária seguinte liberada em 61,328325 s reais; 97 nós/119 ligações na leitura; amostra seguinte continuou oculta. Reprodução de prova pausada com cursor 1; worker/agendador encerrados e PostgreSQL parado ao final daquela execução.
- Evidências anteriores de 37/38/41 testes preservadas como históricas de schema 1, com seus tempos/contagens e logs originais. Não comprovam a migração 002.
- Pendências remanescentes: UI/E2E das telas, implantação externa/serviço automático, medições reais e análises F07/F10. analyzed_at permanece NULL.
- PND-017 passa a em revisão, tecnicamente atendida no desenvolvimento local. Nenhum commit, merge ou push foi executado nesta implementação.

## 8. PND-019 — enriquecimento complementar (histórico da geração, 2026-11-07)

- Dataset auxiliar concreto em mocks/net3-complementar/v1: 117 IDs Pipe da Net3,
  15 eventos/inspeções/intervenções vinculados e 6 sensores acústicos de inventário.
- Gerador 1.0.0, semente 19019, referência 2026-11-01T00:00:00+00:00, faixas e
  desconhecidos documentados; hashes de bytes preservados no Git por regra local.
- Sete testes novos aprovados; regressão: 50 descobertos, 39 aprovados e 11 de
  PostgreSQL ignorados sem opt-in. Os 43 testes da evidência anterior de replay
  pertencem àquela execução histórica; seus manifestos/logs não foram alterados.
- Net3 preservada; não foram criados GIS sem CRS, leituras acústicas ou resultados
  hidráulicos fictícios. Sem contratos canônicos novos, dependências ou conexão
  ao banco nesta tarefa. Integração F01/UI e elegibilidade F07 continuam pendentes.
- PND-019 em revisão; DEC-020 e relatório implement/reports/pnd019-mocks-complementares.md.

## 9. Estado vigente — integração complementar F01/PostgreSQL/UI (2026-11-07)

| Área | Estado verificado | Evidência e limite |
|---|---|---|
| PND-019 | Gerador/dataset aprovados e versionados em 242c79e | 117 tubulações, 15 eventos/inspeções/intervenções, 6 sensores de inventário |
| Ingestão complementar F01 | Implementada; em revisão | ComplementaryAdapter valida hashes, UTC, contratos, vínculos e cronologia; relatório preserva rejeitados, órfãos e conflitos |
| PostgreSQL | Schema 3 aplicado, importação de 168 registros validada | Migração 003, tabelas append-only e view restrita às amostras efetivamente liberadas |
| Serviços e UI | Consulta implementada; AppTest aprovado | Snapshot pelo papel leitor; seleção de replay/dataset/trecho, Desconhecido, histórico e origens; rerun não avança cursor |
| Validação vigente da Tela 1 | 65 testes aprovados; zero falhas/erros/ignorados | tela1-monitoramento-validation.json e tela1-monitoramento-tests.log; as 59 execuções da integração anterior permanecem históricas |
| Tela 1 | Recorte implementado: mapa esquemático + ficha lateral + detalhe | Traçado Net3/hash, seleção mapa/lista, snapshot fixo, origem e ausências; AppTest/PostgreSQL aprovados, eventos Plotly simulados pelo protocolo; cliques reais e inspeção de navegador não verificados |
| Escopo restante | Pendente | GIS/SCADA completos, mapa cartográfico/CRS, timeline SCADA, controles visuais do relógio, entrada/execução completa da Tela 2, F07/F10 e implantação externa |

Prova real: 3600 s simulados em 61,443276 s reais, com amostra futura oculta.
Referência hidráulica preservada; modelos canônicos não alterados. Streamlit
1.67.0 instalado conforme DEC-021 e requirements.txt; pip check sem conflitos.
Inspeção visual no navegador não verificada: Computer Use foi interrompido por
não conseguir determinar a URL atual com confiança suficiente. AppTest não é
apresentado como inspeção visual ou validação de concessionária.

Branch feature/f01-integracao-mocks-postgresql-ui, base main/bc7135c com
dependência PND-019/242c79e incorporada por fast-forward somente nesta branch.
Reprodução local net3-integracao-mocks-v1 preparada pausada no cursor 0; UI foi
iniciada em 127.0.0.1:8501. Isso registra a execução anterior, não uma nova
verificação de disponibilidade contínua. Sem commit/merge na main/push desta
integração; aguarda nova revisão. Relatório formal:
[integration-mocks-postgresql.md](../implement/reports/integration-mocks-postgresql.md).

### Continuação local — mapa da Tela 1 (DEC-022)

O Copilot iniciou mapa, ficha, detalhe e F05/T05-08–12 nesta mesma branch. O
executor retomou o diff local sem descartá-lo, base c09f787, e corrigiu seleção
anterior do mapa prevalecendo sobre a lista, preservação de vértices, retorno
ao mapa e avanço implícito do snapshot durante navegação. O aviso anterior de
mapa geográfico indisponível era incondicional; coordenadas de desenho agora
alimentam mapa esquemático, sem WGS84 ou fundo cartográfico.

Validação atual: 3 testes geométricos, 12 de integração focada e suíte completa
de 65 testes com PostgreSQL/AppTest, zero ignorados. Evidências:
[manifesto Tela 1](../implement/data/environment/tela1-monitoramento-validation.json),
[log](../implement/reports/tela1-monitoramento-tests.log) e
[relatório](../implement/reports/tela1-monitoramento.md).
Evento de seleção Plotly foi injetado no protocolo de widget do AppTest: não é
clique real de navegador. Host de acesso ao navegador indisponível nesta sessão;
não há screenshot ou aceite visual. Leitura ausente usa fixture incompleto no
snapshot da interface; nenhuma referência hidráulica/mocks foi alterada.

Tela 2 permanece somente especificada. A reconstituição precisa demonstrar
estado de tanques, configurações/controles/padrões e equivalência hidráulica;
pressões/vazões exportadas não são checkpoint de EPANET. Nenhuma simulação nova
da Tela 2 foi implementada ou apresentada como executada nesta entrega.
