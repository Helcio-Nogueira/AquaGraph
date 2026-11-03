# AquaGraph — Instruções para Agentes de Implementação

| Campo             | Valor                                      |
|-------------------|--------------------------------------------|
| **Projeto**       | AquaGraph                                  |
| **Product Owner** | Helcio Nogueira                            |
| **Metodologia**   | SDD — Spec-Driven Development              |
| **Princípio**     | Problema → valor operacional → validação **ANTES** de escolhas tecnológicas |

---

## 1. Fluxo de Trabalho SDD

Todo agente **deve** seguir esta sequência antes e durante qualquer implementação:

1. **Ler TODAS as instruções e especificações relevantes** antes de editar qualquer arquivo.
2. **Identificar as tarefas atribuídas** e suas dependências no backlog ou na especificação.
3. **Verificar que contratos e interfaces estão estáveis** antes de iniciar a implementação — se houver pendência de aprovação, registrar o bloqueio e seguir para tarefas independentes.
4. **Implementar a menor fatia completa** que entregue valor verificável (vertical slice).
5. **Verificar os critérios de aceite** com evidências concretas (logs, screenshots, saída de testes).
6. **Atualizar a documentação** para que reflita o estado real da implementação.
7. **Reportar a conclusão** utilizando o **formato obrigatório de entrega** descrito abaixo.

---

## 2. Limites dos Agentes

Todos os agentes estão sujeitos às seguintes regras, sem exceção:

1. Ler as instruções e a especificação aplicável antes de editar.
2. Trabalhar apenas nas tarefas atribuídas.
3. Atualizar especificações quando houver mudança autorizada de comportamento.
4. Não alterar contratos compartilhados silenciosamente.
5. Não reescrever trabalho de outro agente nem executar alterações destrutivas.
6. Evitar edições simultâneas no mesmo arquivo.
7. Não adicionar dependências sem verificar a stack e justificar a necessidade.
8. Não substituir integrações reais por mocks sem identificação.
9. Não apresentar heurísticas como modelos treinados.
10. Não apresentar demonstrações como validação operacional.
11. Não inventar comandos, resultados de testes ou funcionalidades concluídas.
12. Não realizar deploy, acessar sistemas operacionais ou modificar dados reais sem autorização específica.
13. Ao encontrar bloqueio, registrar o impacto e continuar tarefas independentes.

> [!CAUTION]
> Violação de qualquer regra acima invalida a entrega. O agente deve corrigir antes de reportar conclusão.

---

## 3. Regras Arquiteturais Obrigatórias para Agentes

Ao projetar e implementar qualquer componente do AquaGraph, os agentes devem respeitar estritamente:

1. **Desacoplamento Visual:** Componentes visuais da interface não devem implementar fórmulas de diagnóstico, cálculo hidráulico ou regras de risco.
2. **Conectores Isolados:** Adaptadores de entrada não devem implementar regras de apresentação ou interface de usuário.
3. **Independência de Fornecedores:** Os motores da Camada 4 devem consumir exclusivamente os contratos do Modelo Digital Integrado, sem depender diretamente de formatos proprietários de fornecedores legados.
4. **Isolamento do EPANET:** O adaptador EPANET/WNTR deve encapsular e isolar todos os detalhes de baixo nível e sintaxe de arquivos do motor de cálculo.
5. **Imutabilidade do Estado Observado:** Cenários hipotéticos e simulações "e se" nunca devem sobrescrever o estado observado ou cadastral da rede.
6. **Desacoplamento do LLM:** O Assistente de IA não deve ser dependência obrigatória das funções centrais (mapas, alertas, rankings, simulações).
7. **Governança de Contratos:** Alterações em contratos compartilhados exigem atualização síncrona dos consumidores, especificações e suítes de validação afetadas.
8. **Simplicidade de Implantação:** Não criar um serviço independente ou microsserviço para cada camada sem justificativa formal aprovada.
9. **Distinção de Papéis de IA:** Não confundir agentes de desenvolvimento (que escrevem código e documentação) com o assistente de IA contextual do produto final.

---

## 4. Formato Obrigatório de Entrega

Toda entrega de agente **deve** conter as seguintes seções:

### Tarefas Concluídas
- Lista de tarefas com seus IDs (ex.: `TASK-012`, `US-003`).

> **Nota (DEC-020, item 6):** os exemplos `TASK-012`/`US-003`/`REQ-001` são apenas ilustrativos. Os IDs canônicos são os já em uso: RF-, RNF-, CA-, DEC-, PND-, Txx-yy, TNET3-xx, TOP-xx. Tarefas novas recebem ID no backlog do `PLANO_MESTRE.md`.

### Arquivos Alterados
- Caminhos completos de todos os arquivos criados, modificados ou removidos.

### Critérios Verificados e Evidências
- Para cada critério de aceite: o critério, o resultado observado e a evidência (log, captura, saída de teste).

### Testes Executados e Resultado
- Nome do teste, comando executado, resultado (✅ passou / ❌ falhou) e saída relevante.

### Limitações e Pendências
- Qualquer restrição conhecida, caso de borda não coberto ou tarefa que ficou pendente, com justificativa.

### Mudanças de Contrato ou Decisões Necessárias
- Alterações propostas a contratos compartilhados, decisões que precisam de aprovação do Product Owner ou de outro agente.

---

## 4-A. Stack Verificada

> **Numeração (DEC-022, item 5):** esta seção era o segundo "## 4." e passou a "4-A" **sem renumerar** as §5 e §6, que o plano e a orquestração citam.
>
> **Raiz do código (DEC-024):** `implement/` é a raiz Python. Os caminhos `src/…` e `tests/…` das specs, planos, tasks e de `agents/README.md` são relativos a ela (`src/…` = `implement/src/…`); os imports usam `from src.<pacote> import …` e os comandos rodam a partir de `implement/`. Nenhum `src/` ou `tests/` é criado na raiz.

| Componente    | Versão    | Observação                        |
|---------------|-----------|-----------------------------------|
| Python        | 3.12      | Executado em `venv`               |
| WNTR          | 1.5.0     | Inclui motor EPANET embutido      |
| networkx      | 3.7       | Análise de grafos                  |
| numpy         | 2.5.4     | Computação numérica                |
| pandas        | 3.1.0     | Manipulação de dados tabulares     |
| scipy         | 1.18.1    | Algoritmos científicos             |
| matplotlib    | 3.11.2    | Visualização e gráficos            |
| six           | 1.17.0    | Correção: o WNTR 1.5.0 importa `six` sem declará-lo (DEC-027; verificado na T00-11) |
| python-dateutil | 4.0.0   | Transitiva fixada (pandas, matplotlib) (DEC-027; verificado na T00-11) |
| psycopg[binary] | 3.3.6 | Driver PostgreSQL (psycopg 3.3.6 + psycopg-binary 3.3.6, libpq embutida) (DEC-027, DEC-040); verificado na TOP-04 (`test_pg_conexao`) |
| SQLAlchemy | 2.1.6 | Só **Core**, sem ORM: engine e pool em `implement/src/persistence/postgres/engine.py` (DEC-027); verificado na TOP-04 |
| alembic | 1.20.1 | Migrações escritas à mão (`op.execute`, sem `autogenerate`): `implement/alembic.ini` e `implement/migrations/` (DEC-027, item 1); traz o `Mako` 1.4.3 (o `MarkupSafe` 3.0.4 já estava no lock); verificado na TOP-05 (`test_pg_migracoes`) |
| APScheduler | 3.11.3 | Agendador: `BlockingScheduler` em `implement/src/tasks/scheduler.py` (`python -m src.tasks.scheduler`), com `max_instances=1` e `coalesce=True`; instância única por schema pelo lock consultivo (DEC-013, DEC-027, item 3); traz o `tzlocal` 5.4.5 (o `tzdata` já estava no lock); verificado na TOP-06.c (`test_scheduler`) |
| websockets | 17.4 | Só a ferramenta de evidência `implement/tools/capturar_telas.py` (Chrome/Edge headless por CDP, `websockets.sync.client`; cap. 4 §4.10.4); nenhum módulo de `src/` a importa (DEC-027); já era transitiva do Streamlit (`websockets<18,>=12.0.0`), sem download novo; verificado na TUI-08 (capturas do M2 em `implement/reports/evidencias/M2/ui/`) |
| **Frontend**  | Streamlit 1.66.1 | Web App Python em `implement/src/ui/` (DEC-005, DEC-024); pin verificado na T00-11 (DEC-027) |
| **LLM Local** | Ollama    | Nemotron 3 Nano 4B (DEC-010, F09). Não instalado nesta execução: F09 opcional e por último; instalação só com nova confirmação do usuário (DEC-050) |

### Planejadas (DEC-027, provisória)

Pacotes previstos pela DEC-027 (critério do mínimo necessário, dentro da stack aprovada). Cada pacote só passa para a tabela "Verificada" acima no commit que o instala e testa, com pin exato em `implement/requirements.txt` e o lock `implement/requirements-lock.txt` regenerado. Justificativa completa de cada pacote em `docs/decisoes.md` (DEC-027).

| Pacote (pin) | Tipo | Entra |
|---|---|---|
| `pydeck==0.9.3` | direta (já transitiva) | 1º commit de UI |
| `altair==6.3.0` | direta (já transitiva) | 1º commit de UI |
| `scikit-learn==1.9.1` (+ `joblib==1.6.0`, `threadpoolctl==3.7.0`, `cloudpickle==3.1.2`, transitivos) | direta, **condicionada à PND-011** | M7 (T07-09) |

Os pacotes da tabela "Verificada" (stack aprovada pela DEC-002/DEC-003) também ganham pin em `implement/requirements.txt` no 1º commit de ambiente (T00-11). O `unittest` (biblioteca padrão) continua sendo o executor de testes; o pytest instalado no venv é opcional e não entra em `requirements.txt` (DEC-027, item 4).

> [!IMPORTANT]
> Nenhuma dependência adicional pode ser adicionada sem seguir a Política de Dependências abaixo.

---

## 5. Política de Dependências

1. **Antes de adicionar qualquer pacote**, o agente deve:
   - Verificar se a funcionalidade já é coberta pela stack existente ou pela biblioteca padrão do Python.
   - Justificar por escrito a necessidade do novo pacote.
   - Documentar a decisão em `docs/decisoes.md`.
2. **Preferir** a biblioteca padrão e os pacotes já incluídos na stack.
3. **Registrar version pins** exatos no `implement/requirements.txt` (ex.: `pacote==1.2.3`; DEC-024, DEC-027).

---

## 6. Critérios de Conclusão

Uma entrega só é considerada completa quando **todos** os itens abaixo forem verdadeiros:

- ✅ Todos os critérios de aceite passam com evidências concretas.
- ✅ A documentação reflete o estado real da implementação.
- ✅ Nenhum contrato compartilhado foi alterado silenciosamente.
- ✅ Nenhum resultado de teste foi inventado ou simulado sem identificação.
