# Plano de Implementação: F08 — Registrar Resultados de Campo

| Campo | Valor |
|---|---|
| **Feature** | F08 |
| **Componentes Afetados** | `InspectionRecorder`, `FieldResultService`, `OccurrenceInvestigationService`, `DataStore` |
| **Status** | Aprovado |

---

## 1. Contratos e Interfaces de Software

### Serviço `FieldResultService`
```python
class FieldResultService:
    def record_inspection(self, inspecao: Inspecao) -> Inspecao:
        """Salva a inspeção, atualiza ocorrência e histórico do trecho."""
        ...

    def record_intervention(self, intervencao: Intervencao) -> Intervencao:
        """Registra o reparo executado."""
        ...
```

---

## 2. Máquina de Estados da Ocorrência
- `detectada` $\to$ `em_investigacao` $\to$ `confirmada` $\to$ `resolvida`
- `em_investigacao` + `inconclusivo` $\to$ mantém `em_investigacao` (**CA-010**)
- `em_investigacao` + `nao_encontrado` $\to$ `descartada` (com justificativa)

---

## 3. Validação
- Teste de transição de estado da ocorrência após laudos confirmatórios, negativos e inconclusivos.
- Teste de integridade do histórico do trecho.

