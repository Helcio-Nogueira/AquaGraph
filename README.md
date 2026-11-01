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
├── mocks/                       # Especificação do dataset demonstrativo e lacunas deliberadas
│   └── README.md
└── docs/
    ├── produto.md               # Problema, público-alvo, proposta de valor e regras invioláveis
    ├── arquitetura.md           # Monólito modular em camadas, matriz de componentes e segurança
    ├── dados.md                 # Dicionário de entidades e as 4 dimensões (Origem, Disponibilidade, etc.)
    ├── validacao.md             # Estratégia de testes, matriz de rastreabilidade e critérios canônicos (CA-001 a CA-010)
    ├── decisoes.md              # Registro formal de decisões técnicas (ADRs) aceitas, propostas e pendentes
    ├── pendencias.md            # Registro detalhado de questões abertas e impactos
    ├── roadmap.md               # Sequência das Etapas A (MVP), B (WNTR) e C (Dados Reais)
    ├── coordenacao-agentes.md   # Coordenação de tarefas, isolamento e consumo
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
        └── F09-assistente-ia/
```

---

## 3. Stack Tecnológica Verificada

- **Linguagem:** Python 3.12 (executado no ambiente virtual `.venv`)
- **Simulação Hidráulica:** WNTR 1.5.0 (inclui motor EPANET C embutido)
- **Topologia de Redes:** networkx 3.7
- **Computação Numérica e Séries:** numpy 2.5.4, pandas 3.1.0, scipy 1.18.1
- **Visualização Base:** matplotlib 3.11.2
- **Interface / Frontend:** Web App em Python com **Streamlit** (DEC-005)
- **Assistente de IA Local:** **Ollama** executando **Nemotron 3 Nano 4B** (DEC-010)

---

## 4. Estado Verificado e Próxima Etapa

A estrutura SDD e os contratos estão documentados, mas a implementação e a implantação ainda **não estão verificadas**. Na auditoria de 2026-10-30, não foram encontrados diretórios `src/` ou `tests/` rastreados, datasets concretos em `mocks/` nem arquivo `.inp` da Net3 no repositório. Portanto, as funcionalidades e a implantação híbrida estão classificadas como especificadas ou planejadas, não como implementadas.

O ponto de partida recomendado é a funcionalidade **`F01: Integrar e normalizar dados demonstrativos`**, tarefa `T01-01`, após a consolidação dos contratos e a criação dos primeiros testes executáveis. Consulte o [relatório de auditoria](docs/auditoria.md) para o estado detalhado e as limitações da evidência.

O fluxo de distribuição e integração de tarefas está descrito em
[docs/coordenacao-agentes.md](docs/coordenacao-agentes.md). A primeira rodada
tem somente T01-01 pronta; não há paralelismo seguro adicional enquanto os
modelos e os mocks concretos não existirem.

O desenho de implantação e operação está em [docs/implantacao.md](docs/implantacao.md). Provedor, domínio, data de início, backups e capacidade permanecem pendentes.
