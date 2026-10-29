# Development workflow

Use a short specification → design → implementation → verification cycle.

1. **Define the outcome.** Add or refine requirements with observable acceptance conditions.
2. **Specify one feature.** Copy the feature template and describe its successful and failure scenarios.
3. **Design the boundaries.** Update the SDD sections affected by the feature. Record consequential decisions in an ADR, including alternatives and tradeoffs.
4. **Implement a complete slice.** Deliver one usable scenario with only the components it requires.
5. **Verify behavior.** Run relevant checks and record evidence against the acceptance criteria.
6. **Synchronize documentation.** Update requirement status, the feature index, decisions, and roadmap.

## Ready to implement

- The feature has a clear outcome and scope.
- Its requirements and acceptance criteria are identified.
- Necessary contracts and failure behavior are defined.
- Blocking questions are resolved; remaining assumptions are explicit.

## Done

- The accepted behavior is implemented and verified.
- Applicable quality requirements have evidence.
- Setup and usage instructions match the implementation.
- Design documents and decision records match the delivered structure.

## Source layout

Select folders after the first feature and component boundaries are understood. Keep production code, tests, and documentation distinguishable. Record the chosen layout and dependency rules in the SDD; avoid creating unused layers in advance.
