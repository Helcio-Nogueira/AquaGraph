# Feature F08: Registrar Resultados de Campo

| Campo | Valor |
|---|---|
| **Identificador** | F08 |
| **Nome** | Registro de Resultados de Campo e Fechamento do Ciclo Operacional |
| **Status** | Especificação Aprovada |
| **Responsável** | Dados e Integração |
| **Requisitos Relacionados** | RF-008, RNF-003 |

---

## 1. Objetivo e Valor de Negócio

Permitir o registro formal dos achados de inspeções de campo e das intervenções de reparo realizadas pelas equipes operacionais, viabilizando o encerramento do ciclo **Aprende** do produto, atualizando os históricos cadastrais dos trechos e criando a base de evidências necessária para auditar a eficácia das recomendações anteriores.

---

## 2. Pergunta Central do Usuário

> *"O que a equipe de campo encontrou na inspeção, a anomalia foi confirmada e como esse resultado atualiza a investigação e o histórico do trecho?"*

---

## 3. Pré-condições

- Ocorrência em aberto ou trecho cadastrado no setor ativo.
- Tipos de inspeção e intervenção padronizados disponíveis.

---

## 4. Comportamento e Fluxo da Operação

1. **Abertura do Formulário:** A partir da Tela 1 (painel da ocorrência ou do trecho), o usuário aciona "Registrar Resultado de Campo".
2. **Preenchimento do Laudo de Inspeção:**
   - Tipo de inspeção executada: `visual`, `acustica`, `correlacao`, `escavacao` ou `outro`.
   - Data e hora do atendimento.
   - Resultado apurado: `confirmado`, `nao_encontrado`, `inconclusivo` ou `outro_problema`.
   - Coordenadas exatas do ponto verificado (quando houver divergência em relação ao trecho suspeito).
   - Notas e parecer do inspetor.
3. **Registro de Reparo (Intervenção):** Se a falha foi confirmada e sanada:
   - Tipo de reparo: `reparo_pontual`, `substituicao_trecho`, `reabilitacao`.
   - Material utilizado e diâmetro instalado.
4. **Atualização Automática de Estados:**
   - Se `resultado = "confirmado"` $\to$ Ocorrência passa a `"confirmada"` ou `"resolvida"`.
   - Se `resultado = "nao_encontrado"` $\to$ Ocorrência passa a `"descartada"` com justificativa obrigatória.
   - Se `resultado = "inconclusivo"` $\to$ Ocorrência permanece em `"em_investigacao"` e o sistema recomenda método alternativo (**CA-010**).
5. **Retroalimentação do Cadastro:** O histórico de intervenções do trecho é incrementado imediatamente.

---

## 5. Regras Invioláveis

- **Significado de "Aprende" no MVP:** Significa **armazenar o laudo com rastreabilidade para auditoria humana e avaliação retrospectiva**. Não implica e nem promete retreinamento automático de modelos de Machine Learning no MVP.
- **Resultado Inconclusivo não encerra ocorrência:** Uma inspeção frustrada por ruído, tráfego ou falta de acesso **não** autoriza o encerramento da anomalia (**CA-010**).
- **Preservação de Laudos:** Nenhum laudo anterior pode ser sobrescrito; novos registros geram novas versões no histórico.

---

## 6. Critérios de Aceite Verificáveis

### Critério Canônico CA-010: Inspeção Inconclusiva
- **Dado** a ocorrência `OCO-2026-001` no estado `"em_investigacao"`.
- **Quando** o operador submete um laudo de inspeção acústica com resultado `"inconclusivo"` e observação "ruído excessivo devido a obras vizinhas".
- **Então**:
  1. O status da ocorrência `OCO-2026-001` permanece estritamente `"em_investigacao"`;
  2. O laudo é anexado à ocorrência e ao histórico de intervenções do trecho;
  3. O sistema exibe sugestão indicando: "Recomenda-se reagendamento em período noturno ou realização de correlação acústica".

---

## 7. Fora do Escopo

- Aplicativo móvel nativo (iOS/Android) offline com GPS de alta precisão.
- Reconhecimento automático de imagens de valas ou poços.
- Retreinamento online de pesos de priorização.

