# Tarefas: F10 — Detecção e Localização

> **Caminhos relativos a `implement/` (DEC-024).** `src/…` = `implement/src/…` e `tests/…` = `implement/tests/…`; os componentes de UI citados como `src/ui/<componente>.*` ficam em `implement/src/ui/components/<componente>.py`; `contracts/` e `mocks/` continuam na raiz do repositório (`docs/plano/02-arquitetura.md` §2.2.6).

| ID | Objetivo | Responsável | Pré-requisito | Verificação |
|---|---|---|---|---|
| T10-01 | Definir unidade, janela, rótulos e informações disponíveis | Especificação e Produto | F01/F04 | Spec aprovada |
| T10-02 | Implementar baseline de regras/desvios | Simulação e Análise | T10-01 | Teste de saída e limites |
| T10-03 | Implementar candidato Random Forest | Simulação e Análise | T10-02, dados elegíveis | Teste sem leakage |
| T10-04 | Implementar ranking de localização e evidências | Simulação e Análise | T10-02 | Teste de múltiplos candidatos |
| T10-05 | Validar separação por evento e métricas | Validação | T10-03 | CA-014 |
| T10-06 | Validar incerteza e score não calibrado | Validação | T10-04 | CA-015 |
| T10-07 | Integrar resultados à Tela 1 | Interface | T10-04 | Teste de componente |

