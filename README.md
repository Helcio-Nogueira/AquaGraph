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

---

## 5. Resumo da Arquitetura SDD

O AquaGraph segue **SDD (Spec-Driven Development)**: o problema operacional,
o valor esperado e os critérios de validação são definidos antes das escolhas
tecnológicas. Cada entrega deve ser rastreável a uma especificação, plano,
tarefa, contrato estável e critério de aceite verificável em formato
Dado/Quando/Então. A arquitetura detalhada está em
[docs/architecture/SDD.md](docs/architecture/SDD.md) e
[docs/arquitetura.md](docs/arquitetura.md).

### 5.1 Problema, valor e escopo

O problema central é a baixa integração entre GIS, SCADA, manutenção e
modelos hidráulicos, que dificulta localizar anomalias, planejar
instrumentação e priorizar manutenção preventiva. O resultado esperado é uma
plataforma de apoio à decisão para o ciclo:

**Detecta → Localiza → Investiga → Prioriza → Aprende**

No MVP (Etapa A), o escopo inclui:

- um setor principal com investigação de ocorrências e lacunas cadastrais;
- um segundo setor mínimo para validar filtros e isolamento de contexto;
- Tela 1 — Monitoramento e Diagnóstico;
- Tela 2 — Simulação e Planejamento;
- comparação de cenários operacionais, detecção/localização experimental e
  planejamento de sensores virtuais;
- priorização preventiva explicável, com horizonte de 12 meses e incerteza
  cadastral explícita;
- registro de inspeções e resultados de campo para retroalimentar o histórico.

Ficam fora do MVP o controle físico acidental da rede, o retreinamento
automático, conexões proprietárias em tempo real e a simulação de ruído
acústico de vazamentos no EPANET.

### 5.2 Princípios arquiteturais

- **Problema e valor antes da tecnologia:** complexidade só é adotada quando
  agrega valor operacional verificável.
- **Seis camadas lógicas, não seis microsserviços:** no MVP, o sistema é um
  monólito modular Python; a separação física planejada em containers não cria
  microsserviços de domínio independentes.
- **Contratos antes da implementação:** modelos, interfaces, unidades,
  proveniência, nulabilidade e invariantes devem estar estáveis antes dos
  adaptadores e serviços consumidores.
- **Estado observado imutável:** cenários hipotéticos e simulações nunca
  sobrescrevem cadastro, leituras ou histórico observados.
- **Independência do LLM:** mapas, alertas, rankings e simulações continuam
  funcionando sem o assistente de IA.
- **EPANET isolado:** detalhes de arquivos `.inp` e do motor de cálculo ficam
  encapsulados no adaptador WNTR.
- **Desconhecido não é zero:** lacunas, pendências, dados inválidos,
  desatualizados ou não vinculados são preservados e sinalizados
  explicitamente.

### 5.3 As seis camadas lógicas

1. **Fontes de dados existentes:** GIS, SCADA, cadastro de ativos, manutenção,
   sensores de campo e arquivos EPANET. As fontes externas são tratadas como
   somente leitura; no MVP, conectores reais são substituídos por dados
   demonstrativos identificados.
2. **Núcleo de integração:** executa o fluxo
   **Receber → Validar → Normalizar → Vincular → Registrar → Disponibilizar**,
   mantendo mapeamento explícito de identificadores, conflitos, proveniência,
   auditoria e registros sem vínculo.
3. **Modelo Digital Integrado:** reúne topologia e ativos, estado hidráulico e
   histórico/eventos. Leituras preservam as dimensões ortogonais de **origem**,
   **disponibilidade**, **validade** e **atualidade**, além do instante de
   referência.
4. **Motores de inteligência e decisão:** diagnóstico de anomalias,
   observabilidade e planejamento de sensores, risco de falhas e simulação
   hidráulica. Os motores consomem somente contratos do Modelo Digital.
5. **Assistente de IA contextual:** componente opcional, local e desacoplado,
   usado para consultas, explicações e resumos baseados em fatos recuperados.
   Não decide, não altera dados e não é dependência do núcleo operacional.
6. **Interface AquaGraph:** duas telas Streamlit para monitoramento/diagnóstico
   e simulação/planejamento, além do painel opcional do assistente. A UI
   apresenta contratos; não implementa fórmulas hidráulicas, treinamento,
   inferência ou regras de risco.

### 5.4 Motores analíticos e regras de confiança

- **Diagnóstico:** compara leituras e referências, produz ocorrências,
  evidências e trechos candidatos. Anomalia não é confirmação de vazamento; se
  hipóteses não forem distinguíveis, isso deve ser declarado.
- **Observabilidade:** avalia zonas cegas e ganho de discriminação de sensores.
  Cobertura espacial não equivale à capacidade de distinguir hipóteses; um
  sensor sem ganho deve retornar `sem_ganho = true`.
- **Risco de falhas:** o Papel 4 implementa o pipeline de priorização
  preventiva, com horizonte de 12 meses, fatores explicativos, fatores
  ausentes e incerteza cadastral. Escore de prioridade não é probabilidade
  calibrada; cadastro incompleto não reduz artificialmente o risco.
- **Simulação:** calcula cenários alternativos e deltas de pressão, vazão e
  velocidade, mantendo a referência original imutável. Resultados pendentes,
  ilustrativos e calculados devem ser diferenciados na interface.

Métricas, calibração e alegações de desempenho só podem ser apresentadas
quando houver dados históricos elegíveis, divisão temporal sem *data leakage* e
validação auditável. Mocks demonstram fluxo, contratos e interface; não
comprovam modelo treinado ou desempenho operacional.

### 5.5 Contratos e modelo de dados

O Modelo Digital padroniza 13 entidades de domínio, identificadores,
proveniência e unidades (`mca`, `L/s`, `m`, `mm` e ISO 8601). Registros sem
correspondência não são descartados nem associados por proximidade: permanecem
marcados como sem vínculo conhecido para auditoria. As regras de contrato e o
dicionário de entidades estão em [contracts/README.md](contracts/README.md) e
[docs/dados.md](docs/dados.md).

O contrato mínimo de priorização contém escore/propensão no horizonte de
12 meses, versão do modelo e dataset, fatores presentes e ausentes, índice e
classificação de incerteza cadastral e indicação explícita quando a saída for
ilustrativa, não treinada ou não validada operacionalmente.

### 5.6 Fronteiras dos cinco papéis

| Papel | Responsabilidade | Limite principal |
|---|---|---|
| **1. Especificação e Produto** | Requisitos, decisões, contratos aprovados e critérios de aceite | Não implementa produção, análise ou testes |
| **2. Dados e Integração** | Contratos, modelos, adaptadores, normalização e proveniência | Não calcula risco nem define apresentação |
| **3. Interface** | Telas, mapas, gráficos e interações em Streamlit | Não implementa regras analíticas ou fórmulas |
| **4. Simulação e Análise** | WNTR/EPANET, diagnóstico, observabilidade, risco e cenários | Não altera estado observado nem depende da UI/LLM |
| **5. Validação** | Testes, rastreabilidade e evidências dos critérios | Não substitui evidência operacional por demonstração visual |

Alterações de contratos compartilhados exigem atualização síncrona dos
consumidores, especificações e testes. Cada entrega deve registrar arquivos,
comportamento, testes, limitações, bloqueios e impactos de contrato.

### 5.7 Implantação e operação planejadas

As camadas permanecem limites lógicos mesmo na implantação externa planejada.
Web App, persistência, agendador, workers, motores analíticos, simulação e
artefatos podem executar em containers na VPS; o Ollama/Nemotron permanece no
notebook, acessível por rede privada Tailscale. O núcleo não depende do LLM.

O agendador apenas registra tarefas no PostgreSQL. Um worker as reivindica de
forma atômica, executa com limites e persiste status, resultados, versões,
*heartbeat* e erros. Renderizações da interface não iniciam trabalho pesado.
Essa implantação ainda é planejada e não deve ser apresentada como evidência
operacional verificada.

### 5.8 Validação SDD

A validação combina:

1. **Testes unitários** para normalização, conflitos, frescor, features e
   explicabilidade;
2. **Testes de integração** para adaptadores, persistência, mapeamento de IDs e
   isolamento entre setores;
3. **Cenários ponta a ponta** para o ciclo Detecta → Localiza → Investiga →
   Prioriza → Aprende.

Os critérios canônicos CA-001 a CA-018 cobrem, entre outros, troca de setor,
cadastro incompleto, leitura desatualizada, sensor sem comunicação, registro
sem vínculo, cenário pendente, hipóteses indistinguíveis, ganho de sensor,
priorização preventiva, proveniência e operação sem LLM. A fonte completa é
[docs/validacao.md](docs/validacao.md).

### 5.9 Estado da arquitetura

A arquitetura SDD, os contratos e as especificações estão documentados, mas
implementação, dados reais, integração EPANET e implantação ainda dependem de
evidências executáveis. O ponto de partida operacional continua sendo
`F01`/`T01-01`, conforme a [auditoria](docs/auditoria.md) e o guia de
[coordenação de agentes](docs/coordenacao-agentes.md).
