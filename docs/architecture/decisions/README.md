# Registros de decisão de arquitetura (ADR) — não usado

> [!IMPORTANT]
> **Não usado — registro canônico em `docs/decisoes.md` (DEC-021).**

Esta pasta deixou de ser usada (DEC-021, item 2; T00-10). Todas as decisões do AquaGraph, inclusive as de arquitetura, ficam em [`docs/decisoes.md`](../../decisoes.md), numeradas `DEC-NNN` em sequência e sem reutilização. Não crie ADRs `0001-…` aqui.

- O formato de uma DEC nova e o processo de registro estão em [`docs/development.md`](../../development.md), seção 6.
- [`0000-template.md`](0000-template.md) permanece só como histórico; nada desta pasta é apagado.
- Como reverter (DEC-021): reativar a pasta com um ADR `0001` que aponte para `docs/decisoes.md`.

---

Texto anterior, mantido só como histórico (sem efeito desde a DEC-021):

> Use an ADR for a consequential choice such as component boundaries, persistence, an external integration, or deployment. Routine implementation details do not need an ADR.
>
> Copy [0000-template.md](0000-template.md) to `0001-short-title.md`, then increment the number for each new decision.
>
> | ADR | Title | Status |
> | --- | --- | --- |
> | None yet | — | — |
>
> Statuses: Proposed, Accepted, Rejected, Superseded.
>
> When an accepted decision changes, create a new ADR and link it from the superseded record to preserve the rationale.
