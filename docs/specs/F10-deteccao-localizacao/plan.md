# Plano de Implementação: F10 — Detecção e Localização

## Componentes previstos

- `src/analysis/leak_detection.py`: baseline e candidato Random Forest.
- `src/analysis/leak_localization.py`: ranking de candidatos e evidências.
- `src/domain/models.py`: contratos de entrada/saída quando aprovados pelo Papel 2.
- `tests/test_detection_split.py` e `tests/test_localization_uncertainty.py`.

## Ordem

1. Estabilizar leituras, eventos, cenários e proveniência.
2. Definir unidade de análise, janela e rótulos.
3. Implementar baseline explicável.
4. Implementar candidato Random Forest apenas após dependência e dataset elegível.
5. Avaliar por eventos independentes e registrar versão dos dados/modelo.
6. Integrar resultados à investigação sem substituir hipóteses concorrentes.

## Limitações

Resultados na Net3 ou em mocks são experimentais. Não representam desempenho em rede real.

