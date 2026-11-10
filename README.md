# AquaGraph — Inteligência Topológica e Hidráulica para Redes de Abastecimento

| Campo | Valor |
|---|---|
| **Projeto** | AquaGraph |
| **Contexto** | Desafio SONDA 2026 — Fase Final |
| **Instituição** | Universidade Presbiteriana Mackenzie |
| **Product Owner** | Helcio Nogueira |
| **Metodologia** | SDD — Spec-Driven Development |
| **Princípio Norteador** | Problema $\to$ Valor Operacional $\to$ Validação **ANTES** de escolhas tecnológicas |

---

## 1. Visão Geral do Produto

O **AquaGraph** é uma solução de apoio à decisão para operadoras e profissionais de saneamento básico, integrando cadastro geográfico (GIS), telemetria e séries temporais (SCADA), ordens de manutenção preventiva/corretiva e simulação hidráulica (EPANET / WNTR) sob uma malha unificada de identificadores consistentes.

A proposta combina três capacidades centrais:
- **A. Integração de Dados:** Unificação semântica de múltiplas fontes com rastreamento de proveniência e frescor.
- **B. Planejamento Estratégico de Sensores:** Análise de sensibilidade topológica e hidráulica para redução de incerteza em pontos de observação.
- **C. Priorização Preventiva de Manutenção:** Ordenação transparente e explicável de tubulações para inspeção, tratando ausência de dados cadastrais sem atenuar o risco.

### Fluxo Operacional:
$$\text{Detecta} \longrightarrow \text{Localiza} \longrightarrow \text{Investiga} \longrightarrow \text{Prioriza} \longrightarrow \text{Aprende}$$

---

## 2. Estrutura de Governança SDD e Documentação

Todas as decisões, modelos e tarefas do projeto estão documentados e versionados nas seguintes seções:

```
├── AGENTS.md                    # Regras fundamentais, limites operacionais e formato de entrega
├── agents/                      # Definição dos 5 papéis de responsabilidade e fluxos
│   └── README.md
├── contracts/                   # Esquemas e contratos JSON de todas as 13 entidades de domínio
│   └── README.md
├── mocks/                       # Catálogo; dataset complementar aprovado na feature PND-019
│   └── README.md
├── requirements.txt             # Snapshot pinado do ambiente local, incluindo Streamlit
├── implement/                   # Código, testes, ferramentas e evidências locais
│   ├── src/                     # Domínio, persistência, preparação hidráulica e replay
│   ├── tests/
│   ├── tools/
│   ├── data/                    # Net3, séries preparadas e manifestos sanitizados
│   └── reports/                 # Relatórios de entrega e logs versionados
└── docs/
    ├── produto.md               # Problema, público-alvo, proposta de valor e regras invioláveis
    ├── arquitetura.md           # Monólito modular em camadas, matriz de componentes e segurança
    ├── dados.md                 # Dicionário de entidades e as 4 dimensões (Origem, Disponibilidade, etc.)
    ├── validacao.md             # Estratégia de testes, matriz de rastreabilidade e critérios canônicos (CA-001 a CA-010)
    ├── decisoes.md              # Registro formal de decisões técnicas (ADRs) aceitas, propostas e pendentes
    ├── pendencias.md            # Registro detalhado de questões abertas e impactos
    ├── roadmap.md               # Sequência das Etapas A (MVP), B (WNTR) e C (Dados Reais)
    ├── coordenacao-agentes.md   # Coordenação de tarefas, isolamento e consumo
    ├── implantacao.md           # Operação local verificada e implantação externa planejada
    ├── requirements.md          # Registro formal de requisitos funcionais (RF) e não-funcionais (RNF)
    └── specs/                   # Especificações de Features com spec.md, plan.md e tasks.md
        ├── F01-integracao-dados/
        ├── F02-consulta-setor/
        ├── F03-inspecao-trecho/
        ├── F04-investigacao-ocorrencia/
        ├── F05-comparacao-cenarios/
        ├── F06-avaliacao-sensores/
        ├── F07-priorizacao-manutencao/
        ├── F08-registro-campo/
        ├── F09-assistente-ia/
        └── F10-deteccao-localizacao/
```

---

## 3. Stack Tecnológica Verificada

- **Linguagem:** Python 3.12 (executado no ambiente virtual `.venv`)
- **Simulação Hidráulica:** WNTR 1.5.0 (inclui motor EPANET C embutido)
- **Topologia de Redes:** networkx 3.7
- **Computação Numérica e Séries:** numpy 2.5.4, pandas 3.1.0, scipy 1.18.1
- **Visualização Base:** matplotlib 3.11.2
- **Banco local:** PostgreSQL 17.11, `aquagraph_dev` em `127.0.0.1:55432`; cliente `psql` existente, sem driver Python adicional.
- **Interface / Frontend:** **Streamlit 1.67.0**, instalado e validado com AppTest na feature de integração (DEC-005/021).
- **Assistente de IA Local:** **Ollama + Nemotron 3 Nano 4B**, escolha aprovada (DEC-010); integração e disponibilidade não verificadas.

[requirements.txt](requirements.txt) registra 49 dependências diretas/transitivas
com versões exatas do ambiente local, incluindo a stack científica e o Streamlit.
É um snapshot de versões, sem hashes de distribuição ou garantia de portabilidade
para a VPS. Não substitui a preparação do PostgreSQL nem a validação do ambiente.

---

## 4. Estado verificado em 2026-11-07

O projeto já possui código e testes em `implement/`, referência Net3 identificada,
séries hidráulicas preparadas e replay persistente validado no PostgreSQL local.
As conclusões de ausência de código/INP da auditoria inicial são históricas.

Estado vigente após integração da branch de mocks, PostgreSQL/UI e monitoramento
na `main`. As contagens abaixo identificam as execuções históricas correspondentes.

| Entrega | Estado e localização |
|---|---|
| T01-01/T01-09 | Modelos de domínio e DataStore implementados na main |
| Net3 e séries preparadas | Na main: 97 nós, 119 ligações, 169 instantes; 16.393 resultados nodais e 20.111 de ligações |
| Replay PostgreSQL | Na main: migrações 001/002, importação idempotente, worker/agendador e leitor restrito; evidência de 43 testes com PostgreSQL real, zero ignorados |
| PND-019 | Gerador/dataset aprovados no commit 242c79e e incorporados à main |
| Integração complementar F01/PostgreSQL/UI | Aprovada e commitada em ec52038, branch feature/f01-integracao-mocks-postgresql-ui; migração 003, 168 registros/117 tubulações e UI de consulta; 59 testes com PostgreSQL/AppTest, zero ignorados |
| Implantação externa | Planejada; VPS, domínio, TLS, rede privada e backups não executados/validados |

Na main também está a Tela 1 (`6d5f040`): mapa esquemático Net3 selecionável,
ficha e detalhe no mesmo snapshot; evidência de 65 testes PostgreSQL/AppTest
aprovados, zero ignorados, em
[manifesto](implement/data/environment/tela1-monitoramento-validation.json).
Tela 2 continua somente especificada na `main`.

### Entrega local de 2026-11-08 (branches empilhadas, aguardando validação do PO)

| Branch | Conteúdo | Evidência |
|---|---|---|
| `feature/tela1-refinamento-visual` | Centro Operacional: cabeçalho, KPIs (117 tubulações, 65,7 km do modelo Net3), ficha em cartões, ponto de atenção descritivo com Níveis A/B/C (DEC-023) | 72 testes PostgreSQL/AppTest — `implement/reports/tela1-refinamento-visual.md` |
| `feature/f05-tela2-simulacao` | Tela 2: entrada pelo snapshot, execução pareada WNTR (bomba 10, vazamento no ponto médio), ΔP/ΔQ, isolamento CA-020 (DEC-024) | 85 testes — `implement/reports/f05-tela2-simulacao.md` |
| `feature/f07-priorizacao-preventiva` | Ranking preventivo F07 por heurística transparente com incerteza aditiva (CA-009) e camada no mapa (DEC-025) | 90 testes — `implement/reports/f07-priorizacao-preventiva.md` |

Cada branch parte da anterior; a integração à `main` é feita pelo PO. A
priorização F07 não é o modelo treinado da DEC-008 (PND-011 aberta).

Correção local de 2026-11-09, sem integração de branches/commit: T07-02/T07-07
reabertas e reverificadas com a heurística `f07-heuristica-transparente-v2`.
Ausências usam limite superior normalizado, laudo inconclusivo não comprova
zero falhas e qualidade completa usa o enum canônico. Suíte PostgreSQL/AppTest
isolada: **96 OK, zero ignorados**. Veja
[entrega e limites da correção](implement/reports/f07-correcao-ca009-v2.md).

### Experimento de modelo treinado — branch `feature/f07-modelo-treinado-sintetico`

**Estado vigente após revisão de 2026-11-09:** árvores originais preservadas;
política `review-v2`, corte experimental **0,25**, escolhido na validação.
Teste congelado: 5/34 → **25/34 positivos recuperados**, com FP **1 → 41**;
**nenhuma melhora de ranking** (14 positivos no top-30 bruto em ambas as versões).
A candidata balanceada foi rejeitada por piorar top-30. A fila RF experimental
agora permite escolher K ilustrativo e **“Inspecionar trecho da fila RF no mapa”**,
sincronizando mapa/ficha/detalhe no mesmo instante. A atenção por ausência é
separada do escore bruto e pode alterar a ordem; a fila heurística v2 permanece.
Estado completo e roteiro: [revisão preditiva](implement/reports/f07-revisao-preditiva.md).

Random Forest treinada exclusivamente em base temporal **sintética**, com 585
exemplos de treino e 117 de teste posterior, exportação JSON e avaliação contra
baseline constante. Não validada operacionalmente; PND-011 real permanece aberta.
Na Tela 1, expandir **“Modelo treinado F07 · experimento sintético”**, abaixo do
ranking. O painel acompanha trecho/amostra, mostra escore, proteção por ausências,
explicações e métricas do teste sintético. O ranking principal continua heurístico v2.

Artefatos versionados em `implement/data/models/f07/synthetic-v1`. Para reproduzir
sem sobrescrever a versão entregue, a partir da raiz:

```powershell
.\.venv\Scripts\python.exe -B implement/tools/train_priority_experiment.py --output scratch/f07-experimento-novo
```

Treino é explícito e nunca executa no rerun. Métricas/resultados, comandos e
limites estão na [entrega do modelo sintético](implement/reports/f07-modelo-sintetico.md).

Evidência disponível na main: [manifesto schema 2](implement/data/environment/replay-postgres-validation-schema-v2.json)
e [relatório do replay](implement/reports/replay-postgresql-pnd017.md). A evidência
da feature é `implement/data/environment/integration-mocks-postgres-validation.json`,
com relatório `implement/reports/integration-mocks-postgresql.md`, ambos no commit
ec52038. Ali, a prova real registrou 3600 s simulados em 61,443276 s reais;
fatos futuros permaneceram ocultos e rerun da UI não avançou o cursor.
Esses testes são execuções registradas, não novas execuções desta atualização.

Permanecem pendentes GIS/SCADA completos, mapa com CRS comprovado, timeline SCADA,
controles visuais do relógio, Tela 2, elegibilidade/calibração F07/F10 e inspeção
visual no navegador. F01/F02/F03 completas e operação real de concessionária
não foram demonstradas. A UI existente é de consulta, não de controle da rede.

Próximo passo de versionamento: a coordenação incorporar a feature aprovada à
main. Provedor, domínio, data de início, backups e capacidade da VPS dependem
das decisões PND-012–014. Consulte o [guia de operação/implantação](docs/implantacao.md),
os [contratos de replay](contracts/replay-temporal.md) e o
[fluxo de coordenação](docs/coordenacao-agentes.md).

## 5. Operação local

Execução a partir da raiz do repositório (PowerShell), com PostgreSQL ativo:

```powershell
$env:PYTHONPATH = "implement"
$env:AQUAGRAPH_POSTGRES_TESTS = "1"   # opcional: inclui PostgreSQL/AppTest
.\.venv\Scripts\python.exe -m unittest discover -s implement/tests -p "test_*.py"
.\.venv\Scripts\python.exe -m streamlit run implement/src/ui/app.py --server.headless=true --server.address=127.0.0.1 --server.port=8501 --browser.gatherUsageStats=false
```

Em banco recém-preparado, importar a preparação Net3 antes da suíte com
PostgreSQL (`tools/replay_db.py apply` e `import`, em `implement`): a classe de
integração complementar depende dela. O tema visual está em `.streamlit/config.toml`
(raiz e `implement/`).

Pré-requisitos: Windows, Python 3.12 no venv e instância PostgreSQL local já
preparada conforme [POSTGRES-DEV.md](implement/tools/POSTGRES-DEV.md).
Instalação dos pacotes, quando necessária, a partir da raiz:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

As ferramentas do replay na main são executadas em `implement`. O procedimento
de importação, criação de ID novo, controle e consulta está em
[REPLAY-POSTGRES.md](implement/src/persistence/REPLAY-POSTGRES.md).
O relógio usa 1 h simulada/60 s reais (DEC-017) ou, escolhido na criação, 30 s reais
(DEC-028, provisória); consulta não inicia ou avança o replay. Demonstração ao vivo em
um comando: `..\.venv\Scripts\python.exe -B tools/demo_ao_vivo.py` (em `implement`),
com avaliação agendada de riscos (DEC-029) e a Tela 1 em "Acompanhar ao vivo".

A UI e suas ferramentas estão incorporadas à main. Em `implement`:

```powershell
# PostgreSQL e schema preparados conforme docs/implantacao.md.
# Usar um ID novo: o comando não substitui uma reprodução existente.
..\.venv\Scripts\python.exe -B tools/prepare_integration_demo.py minha-integracao-nova
..\.venv\Scripts\python.exe -B -m streamlit run src/ui/app.py --server.headless=true --server.address=127.0.0.1 --server.port=8501 --browser.gatherUsageStats=false
```

Abrir `http://127.0.0.1:8501` e selecionar a reprodução criada. A demonstração
fica pausada no cursor 0; atualização da página apenas consulta os dados.
Endereço local não representa serviço público ou disponibilidade contínua.
