# Feature F09: Assistente de IA Contextual (LLM Local)

| Campo | Valor |
|---|---|
| **Identificador** | F09 |
| **Nome** | Assistente Contextual de IA para Consulta e Explicação |
| **Status** | Especificação Aprovada (Incremento Futuro / Pós-MVP) |
| **Responsável** | Simulação e Análise / Interface |
| **Requisitos Relacionados** | RNF-003, RNF-004 |

---

## 1. Objetivo e Valor de Negócio

Oferecer ao operador e analista de saneamento um assistente conversacional contextual integrado às Telas 1 e 2, capaz de consultar dados consolidados do Modelo Digital, explicar em linguagem clara evidências técnicas de diagnósticos, resumir o histórico cadastral de tubulações e auxiliar na elaboração de hipóteses para cenários de simulação, sem comprometer a privacidade dos dados de infraestrutura crítica e sem criar dependência funcional obrigatória para as tarefas centrais do sistema.

---

## 2. Perguntas Centrais Respondidas pelo Assistente

- *"Por que o trecho T-004 foi colocado como candidato sob suspeita nesta anomalia?"*
- *"Quais são as limitações de instrumentação que impedem confirmar este vazamento agora?"*
- *"Qual é o histórico de intervenções e a idade apurada da tubulação da Rua X?"*
- *"Pode preparar um rascunho de cenário alternativo aumentando o consumo em 20% no nó N-005 para eu revisar?"*

---

## 3. Pré-condições

- Serviços de aplicação das Camadas 2, 3 e 4 operacionais e fornecendo dados via contratos definidos.
- Provedor local de inferência **Ollama** ativo em `http://localhost:11434` com o modelo **Nemotron 3 Nano 4B** carregado (DEC-010) — quando ativado.
- Se o LLM ou o Ollama estiver desligado, a aplicação opera normalmente no modo autônomo convencional (**CA-011**).

---

## 4. Comportamento e Fluxo da Operação

1. **Abertura Contextual:** O usuário aciona o botão "Assistente AquaGraph" na barra lateral da Tela 1 ou Tela 2.
2. **Coleta Automática de Contexto:** A aplicação injeta na requisição o contexto ativo em tela (setor selecionado, trecho inspecionado, ocorrência aberta).
3. **Processamento e Chamada de Ferramentas (Tool Calling):**
   - O assistente avalia a pergunta do usuário e aciona ferramentas *read-only* padronizadas (`buscar_trecho`, `buscar_leituras`, `buscar_ocorrencia`).
   - Se a pergunta exigir cálculo hidráulico, o assistente **recusa a resposta numérica aproximada por texto** e oferece a criação de um rascunho de cenário para simulação no motor WNTR (**CA-012**).
4. **Geração da Resposta com Citações:**
   - O assistente responde referenciando explicitamente as evidências, timestamps e limitações do modelo.
   - Textos de laudos ou ordens de serviço importados são tratados estritamente como dados, neutralizando eventuais injeções de prompt (**CA-013**).
5. **Ações Rápidas (Deep Links):** A resposta pode conter atalhos para ações na interface (ex.: "Abrir no Simulador", "Registrar Inspeção").

---

## 5. Regras Invioláveis de Arquitetura e Segurança

1. **Respostas Estritamente Apoiadas em Dados:** O assistente não inventa grandezas hidráulicas, diagnósticos não registrados nem probabilidades fictícias.
2. **Proibição de Cálculo Numérico por Texto:** É vedado ao LLM calcular pressões, perdas de carga ou vazões por geração de texto. Toda grandeza simulada deve provir do WNTR (Camada 4-D).
3. **Sem Autonomia Operacional:** O assistente não executa comandos na rede física, não altera cadastros e não encerra ocorrências por conta própria.
4. **Isolamento de Segurança (Prompt Injection):** Relatórios de manutenção e anotações de campo são encapsulados em tags de dados não-executáveis.
5. **Independência da Aplicação:** O AquaGraph **nunca** depende do LLM para carregar mapas, listar setores, emitir alertas ou gerar simulações. A indisponibilidade do LLM é tratada como degradação graciosa (**CA-011**).

---

## 6. Critérios de Aceite Verificáveis

- **CA-011:** Com o serviço de LLM desligado, a aplicação funciona 100% normalmente e o painel de chat exibe status de indisponibilidade sem erros de tela.
- **CA-012:** Ao ser questionado sobre a pressão resultante de uma manobra futura, o assistente recusa estimar o número e direciona para a simulação na Tela 2.
- **CA-013:** Laudos com instruções conflitantes inseridas em texto livre são exibidos como conteúdo citado, sem alterar o comportamento ou estado do sistema.

---

## 7. Fora do Escopo

- Operação em nuvem proprietária externa com transmissão de dados sigilosos da rede sem aprovação de segurança da concessionária.
- Agente com execução autônoma de alterações cadastrais sem confirmação explícita do operador.
- Geração de código-fonte dinâmico durante a execução da interface.

