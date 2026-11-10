# AquaGraph — Especificação de Produto

| Campo | Valor |
|---|---|
| **Projeto** | AquaGraph |
| **Responsável** | Helcio Nogueira |
| **Metodologia** | SDD — Spec-Driven Development |
| **Status** | Especificação Estável de Produto |

---

## 1. Problema e Hipótese Central

A hipótese central do AquaGraph é que a **baixa integração entre sistemas de informação** utilizados na operação de redes de abastecimento de água — tais como GIS/SIG, SCADA/telemetria, sistemas de manutenção e modelagem hidráulica — dificulta:

- **Investigação de anomalias hidráulicas:** sem cruzamento entre dados de telemetria, cadastro e histórico, o operador precisa consultar múltiplos sistemas manualmente para entender o que está acontecendo na rede.
- **Planejamento de medições:** sem visão integrada da topologia da rede e dos pontos de observação existentes, é difícil avaliar onde uma nova medição traria mais benefício para a compreensão do sistema.
- **Priorização de inspeções e manutenção preventiva:** sem reunir informações de idade, material, histórico de rompimentos, pressão operacional e outros fatores em um único contexto, a organização das ações de manutenção pode depender excessivamente de experiência individual ou de critérios parciais.

> [!IMPORTANT]
> Esta é uma **hipótese a ser validada com profissionais de saneamento**. Não se afirma que todas as empresas de saneamento apresentam esse problema, nem que todas utilizam as mesmas ferramentas ou fluxos de trabalho. A severidade do problema e as ferramentas envolvidas variam conforme a organização, a região e o porte do sistema.

---

## 2. Contexto Institucional e Competição

- **Competição:** Projeto desenvolvido para a fase final do **Desafio SONDA 2026**.
- **Instituição:** Em desenvolvimento na **Universidade Presbiteriana Mackenzie**.
- **Estágio:** MVP (Minimum Viable Product) — versão III.

---

## 3. Usuários e Atores

### Foco Atual (Operacional)
Os usuários prioritários do AquaGraph são **profissionais de saneamento básico**:
- **Engenheiros de operação e manutenção:** responsáveis por diagnosticar anomalias, planejar investigações de campo e priorizar preventivas.
- **Técnicos de operação e telemetria:** acompanham pressões e vazões em tempo real, monitoram alarmes e registram eventos operacionais.
- **Planejadores de rede:** avaliam planos de instrumentação, zonas de pressão e reabilitação de ativos.

### Definição do Perfil de Mercado e Usuário (DEC-012)
- **Usuário e Comprador Alvo:** Foco estrito em **concessionárias de água e saneamento (estaduais e privadas) e autarquias municipais**, representadas por suas equipes técnicas de engenharia, telemetria e manutenção de redes.
- **Acesso aos dados:** Acesso via exportações e logs de sistemas operacionais das concessionárias (GIS, SCADA, histórico de ordens de serviço).
- **Prefeituras e órgãos públicos:** Mantém-se o entendimento de que prefeituras atuam como poder concedente/fiscalizador, sem operação física direta da rede no dia a dia. Relatórios executivos para agentes públicos permanecem como evolução pós-MVP.

---

## 4. Proposta de Valor e Três Capacidades Centrais

O AquaGraph unifica as informações da infraestrutura hídrica para entregar três capacidades essenciais:

### A. Integração de Dados
Relacionar cadastro geográfico, medições de telemetria, eventos operacionais, histórico de manutenção e modelos hidráulicos através de **identificadores mapeados e proveniência transparente**, sem duplicidades nem correlações forçadas.

### B. Planejamento Estratégico de Sensores
Utilizar a topologia da rede e a simulação de cenários alternativos para mapear limitações de observabilidade e avaliar onde um sensor adicional efetivamente **reduz a incerteza**, diferenciando ganhos reais de pontos insensíveis.

### C. Priorização Preventiva de Manutenção
Organizar a carteira de tubulações para inspeção e intervenção preventiva combinando idade, material, histórico de rompimentos e pressão de operação, através de uma regra aberta e auditável que **trata a incerteza cadastral sem diminuir a atenção sobre ativos sem histórico**.

---

## 5. Fluxo do Produto e Correspondência com a Arquitetura

O produto opera sob o ciclo de cinco momentos operacionais, suportado pelas seis camadas da arquitetura de referência:

| Etapa Operacional | Descrição do Comportamento no Produto | Papel na Arquitetura em 6 Camadas |
|---|---|---|
| **1. Detecta** | Reconhece alterações hidráulicas relevantes (quedas atípicas de pressão, desvios de vazão) em relação à linha de base. | **Camada 4-A (Motor de Diagnóstico):** analisa leituras telemétricas da Camada 3 contra a referência histórica. |
| **2. Localiza** | Apresenta trechos candidatos sob suspeita considerando a propagação hidráulica e a estrutura da rede. | **Camada 4-A (Motor de Diagnóstico):** cruza anomalias e topologia para delimitar a zona crítica. |
| **3. Investiga** | Recomenda a próxima ação informacional (nova medição temporária, simulação ou inspeção) para reduzir a incerteza. | **Camadas 4-B (Observabilidade) e 4-D (Simulação):** comparam cenários concorrentes e avaliam instrumentação virtual. |
| **4. Prioriza** | Organiza as ações de inspeção e intervenção considerando severidade, urgência operacional e custo. | **Serviços de Aplicação e Camada 4-C (Motor de Risco):** separam prioridade de investigação pontual da prioridade preventiva de ativos. |
| **5. Aprende** | Registra resultados de campo (laudos confirmatórios ou inconclusivos) para permitir auditoria posterior. | **Camada 2 (Integração) e Camada 3 (Histórico):** registram laudos e retroalimentam a base para reavaliação humana. |

*O Modelo Digital (Camada 3) é a base de verdade de todas as etapas. O Assistente de IA com LLM Local (Camada 5) apoia transversalmente na explicação e consulta.*

---

## 6. Regras Fundamentais e Invioláveis do Produto

1. **Anomalia NÃO equivale a vazamento confirmado:** Qualquer detecção representa uma hipótese investigativa, nunca um diagnóstico definitivo precoce.
2. **Localização inicial significa trechos candidatos:** O sistema delimita trechos suspeitos com base em evidências, sem falsa promessa de localização pontual milimétrica.
3. **Prioridade de ocorrência $\neq$ Prioridade preventiva de ativo:** A urgência de investigar um vazamento ativo com água na rua é uma decisão operacional imediata; a prioridade preventiva de reformar uma tubulação antiga de ferro fundido é uma decisão de gestão patrimonial. Ambas são tratadas em separado.
4. **Pontuação preventiva NÃO equivale a probabilidade calibrada de falha:** O ranking é uma ordenação estruturada de apoio à decisão, e não um cálculo atuarial preditivo fechado.
5. **Significado de "Aprende" no MVP:** Consiste estritamente em registrar resultados de campo, associá-los aos ativos e permitir auditoria e reavaliação humana posterior. **Não implica nem promete retreinamento automático de algoritmos no MVP**.
6. **Transparência de Limitações:** Toda recomendação, ranking ou diagnóstico emitido pelo sistema deve exibir explicitamente suas evidências de suporte, limitações conhecidas e dados ausentes.
7. **Proibição de métricas inventadas:** É vedado exibir números sem lastro empírico, tais como "redução de perdas em 28,4%" ou "precisão diagnóstica de 95%".

---

## 7. Assistente de IA (LLM Local) como Apoio Cognitivo

O produto contempla a inclusão de um **Assistente de IA Contextual executado localmente** (Camada 5), subordinado às seguintes diretrizes:

- **Papel estrito de consulta e explicação:** O assistente auxilia o operador a navegar pela investigação, resumir históricos cadastrais de tubulações e interpretar evidências técnicas.
- **Não substitui os motores analíticos:** Cálculos de perda de carga, propagação de pressões e equações de Navier-Stokes/Hazen-Williams são monopólio do EPANET/WNTR, jamais do gerador de texto do LLM.
- **Fidelidade aos dados e ausência de alucinação:** Toda afirmação do assistente deve se basear em fatos e entidades recuperadas do Modelo Digital. Em caso de falta de dados, o assistente declara explicitamente a ausência da informação.
- **Caráter Auxiliar e Opcional:** A interface opera de forma autônoma e completa via serviços determinísticos. Se o LLM estiver desligado ou indisponível, nenhuma funcionalidade central do produto é degradada.

---

## 8. Telas Principais do Produto

- **Tela 1 — Monitoramento e Diagnóstico:** *"O que está acontecendo na rede e onde preciso prestar atenção?"* Concentra mapa georreferenciado, seleção sincronizada de setores, alertas operacionais, painel detalhado de tubulação, investigação de ocorrências e a fila de priorização preventiva integrada.
- **Tela 2 — Simulação e Planejamento:** *"O que aconteceria se eu alterasse esta condição da rede?"* Permite criar cópias seguras de cenários, simular manobras e vazamentos, comparar deltas de pressão/vazão e posicionar sensores virtuais para avaliar ganhos reais de observabilidade.

### 8.1 Recorte demonstrável em 2026-11-10

A descrição acima é o objetivo do produto. O que a demonstração mostra hoje, na Net3
simulada com cadastro mock (branch `feature/ui-explicacoes-visual`, aguardando integração
pelo PO):

- **Tela 1:** acompanha a reprodução ao vivo (1 hora simulada a cada 30 ou 60 s, consulta a
  cada ~2 s, sem avançar o relógio). Mostra o nível da avaliação agendada (Monitorar,
  Atenção do operador ou Acionar equipe técnica, por limiares heurísticos de 10 e 20 mca), o
  mapa esquemático (sem fundo cartográfico), o ponto de atenção com trechos candidatos, a
  ficha do trecho com a evolução nas amostras liberadas e as prioridades preventivas F07 e
  RF em listas separadas. "Acionar equipe técnica" é uma recomendação na tela; nada é
  enviado. Não há alertas de sensores nem investigação de ocorrências com hipóteses.
- **Tela 2:** parte do instante fixado na Tela 1 e compara referência × alternativa para
  manobra da bomba 10 ou vazamento hipotético, com horizonte de 0 a 24 h, ou avalia sensores
  virtuais (limiar assumido de 0,5 mca e 1,0 L/s; abaixo dele, sem ganho). Nada é gravado e
  nada alimenta o F07.
- **Nas duas telas:** "Como ler esta tela", "Glossário" e ajudas junto de cada elemento
  explicam termos como mca, ΔP, ΔQ, horizonte comparado e camada F07, e dizem o que é
  sintético, simulado ou heurístico (regra 6 da seção 6).

Estado e evidências: [README](../README.md), seção 4, e
[plano do feedback de 10/11/2026](plano-feedback-po-2026-11-10.md).
