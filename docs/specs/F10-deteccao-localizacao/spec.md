# Feature F10: Detecção e Localização Experimental

| Campo | Valor |
|---|---|
| Identificador | F10 |
| Status | Especificada; não implementada |
| Requisitos | RF-009, RF-010, RNF-006 |
| Dependências | F01, F04, F05, contratos de leitura e cenário |

## 1. Objetivo

Separar a identificação de uma possível anomalia atual da localização de trechos compatíveis com as evidências. A Random Forest é candidata para detecção, comparada a uma baseline de regras ou desvios. Nenhuma saída pode ser apresentada como probabilidade calibrada sem avaliação específica.

## 2. Entradas e limites

- Leituras de pressão e vazão disponíveis no instante da inferência.
- Condições operacionais conhecidas, com origem e atualidade.
- Cenários/eventos independentes para treino, validação e teste.
- Dados ausentes e ruído preservados como condições de teste.

O detector não pode acessar rótulos, parâmetros ocultos do cenário ou informações futuras. A localização pode retornar vários candidatos, região suspeita e evidência insuficiente; não promete posição exata.

## 3. Critérios de aceite

- **CA-014:** split por evento/cenário sem janelas compartilhadas e comparação de métricas com baseline.
- **CA-015:** ranking com múltiplos candidatos, evidências e distinção entre score e probabilidade calibrada.

## 4. Fora de escopo

- Diagnóstico confirmado de vazamento.
- Generalização para redes reais a partir de uma única rede simulada.
- Comandos operacionais ou alteração física da rede.

