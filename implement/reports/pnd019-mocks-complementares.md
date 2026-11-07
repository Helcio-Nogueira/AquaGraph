# Entrega PND-019 — mocks complementares Net3

### Tarefas Concluídas

- PND-019: gerador determinístico e dataset auxiliar cadastral/histórico Net3 v1,
  com testes, regras/faixas, semente, data de referência e hashes documentados.
- Papel: Dados e Integração, com testes autorizados pela tarefa.
- Branch feature/pnd-019-mocks-complementares, criada de main no commit
  bc7135c6225ae3efd609bd49707908c40e9a5dcc, base confirmada pelo PO.
  Diretório de trabalho original; árvore inicialmente limpa, sem alterações
  não relacionadas. Worktree adicional desnecessário. Sem commit/merge/push.

### Arquivos Alterados

- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\auditoria.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\decisoes.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\pendencias.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\specs\F01-integracao-dados\plan.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\reports\pnd019-mocks-complementares.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\src\adapters\net3_inventory.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\src\mock_data\generator.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\tests\test_complementary_mocks.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\tools\generate_complementary_mocks.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\mocks\net3-complementar\.gitattributes`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\mocks\net3-complementar\README.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\mocks\net3-complementar\v1\atributos.json`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\mocks\net3-complementar\v1\eventos.json`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\mocks\net3-complementar\v1\inspecoes.json`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\mocks\net3-complementar\v1\intervencoes.json`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\mocks\net3-complementar\v1\manifest.json`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\mocks\net3-complementar\v1\sensores_acusticos.json`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\mocks\README.md`

### Critérios Verificados e Evidências

- IDs exatos: 117 tubulações Pipe, bombas excluídas, setor único net3;
  15 eventos, 15 inspeções, 15 intervenções e 6 sensores acústicos de inventário.
  Evidência: mocks/net3-complementar/v1/manifest.json e testes de cobertura.
- Reprodutibilidade: dataset versionado e duas gerações com ordem inversa
  comparados byte a byte; hashes SHA-256 conferidos. Semente 19019, gerador
  1.0.0 e referência 2026-11-01T00:00:00+00:00. Sem UUID/data real na geração.
- Cadastro: faixas explícitas e lacunas null; idade derivada do aniversário da
  instalação na referência. Material sintético identificado como estimativa.
- Histórico: eventos posteriores à instalação e anteriores à referência;
  inspeção/intervenção com FKs consistentes e validação pelas dataclasses
  existentes. Reparos/substituições preservam o ID e não alteram o cadastro.
- Tempo: records_as_of exclui registros conhecidos após o instante consultado;
  testados imediatamente antes e no instante de disponibilidade.
- Isolamento: hash INP preservado; INP adulterado e saída existente recusados.
  Sem coordenadas WGS84, sinal acústico, leituras ou resultados hidráulicos
  fabricados. Nenhum banco, cenário, cursor ou estado observado modificado.
- Documentação: DEC-020, pendências, auditoria, catálogo e plano F01 atualizados;
  arquivos do catálogo legado seguem planejados, sem declaração de adaptadores
  F01 concluídos. PND-019 em revisão antes do fechamento formal.

### Testes Executados e Resultado

Comandos reais em implement, usando o ambiente existente:

- `..\.venv\Scripts\python.exe -B tools/generate_complementary_mocks.py --output ../mocks/net3-complementar/v1`
  — passou; saída: atributos.json 117; eventos.json 15; inspecoes.json 15;
  intervencoes.json 15; sensores_acusticos.json 6.
- `..\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_complementary_mocks.py -v`
  — passou: `Ran 7 tests in 5.187s`, `OK`.
- `..\.venv\Scripts\python.exe -B -m unittest discover -s tests -v`
  — passou: `Ran 50 tests in 6.808s`, `OK (skipped=11)`;
  39 aprovados e 11 PostgreSQL não executados por falta de opt-in.
- Na raiz: `git diff --check` — passou, código 0, somente aviso LF/CRLF no
  plano F01. Diff e 18 caminhos reais conferidos; arquivos novos inspecionados.
- Verificação PowerShell com `Get-FileHash -Algorithm SHA256` — passou:
  `PASS: cinco hashes do dataset e hash Net3 conferidos.`
- `git check-attr text -- mocks/net3-complementar/v1/atributos.json mocks/net3-complementar/v1/manifest.json`
  — ambos `text: unset`, preservando bytes e hashes em futuros checkouts.

### Limitações e Pendências

- Dataset auxiliar de preparação, sem ingestão F01/PostgreSQL ou UI. GIS exige
  CRS comprovado; não forçar geometrias nas entidades canônicas.
- Inventário acústico sintético, sem modelo acústico ou integração real;
  não constitui ampliação analítica F10 nem validação de concessionária.
- Valores/faixas ilustrativos não calibrados, ausência de eventos não é ausência
  de falha. PND-011 permanece aberta; nenhum treinamento/calibração declarado.
- PostgreSQL não iniciado nem acessado nesta tarefa; 11 testes opt-in ignorados
  são registrados como não executados, nunca como aprovados.
- records_as_of filtra disponibilidade; não reconstrói snapshots cadastrais nem
  recalcula idades em datas passadas. Importadores futuros devem respeitar isso.

### Mudanças de Contrato ou Decisões Necessárias

- Nenhuma alteração nas entidades/contratos compartilhados ou consumidores.
  Formato auxiliar documentado localmente; integração futura segue governança.
- Sem dependências novas: biblioteca padrão e WNTR existente isolado no adaptador
  de inventário, sem simular. DEC-020 registra faixas e fronteiras da entrega.
- Revisão Copilot e integração pela coordenação antes de versionar/fechar PND-019.

## Correção documental após revisão — 2026-11-07

### Tarefas Concluídas

- PND-019: atendidos os dois achados documentais da aprovação condicionada.
  Mesma branch e escopo; implementação funcional e dataset preservados.

### Arquivos Alterados

- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\roadmap.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\auditoria.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\reports\pnd019-mocks-complementares.md`

### Critérios Verificados e Evidências

- Roadmap registra gerador/dataset concreto e PND-019 implementada/em revisão.
  Distingue backend de replay existente da ingestão dos mocks ainda pendente.
- Auditoria identifica explicitamente as seções 1–4 e a tabela de classificação
  como fotografia histórica de 2026-11-01, remetendo à seção 8 para a PND-019.
- Ambos preservam como pendentes os adaptadores F01, a ingestão dos mocks no
  PostgreSQL e sua integração com a UI. Não há declaração de aceite das telas.

### Testes Executados e Resultado

- Verificação documental com PowerShell (presença dos estados e limites):
  passou, `PASS: roadmap com PND-019 implementada/em revisão; auditoria
  histórica explícita; integração F01/PostgreSQL/UI pendente.` A primeira
  expressão não considerava o prefixo Markdown de citação entre linhas;
  corrigida a verificação para removê-lo antes da comparação, sem mudar o texto.
- `git diff --check`: passou, código 0, apenas aviso LF/CRLF no plano F01
  preexistente. Diff das correções documentais revisado.
- Suítes Python não reexecutadas nesta correção exclusivamente documental;
  resultados anteriores de 7 testes e regressão de 50 permanecem históricos.

### Limitações e Pendências

- A aprovação funcional recebida não equivale a integração/versionamento.
  Mantidas todas as alterações locais preexistentes da PND-019.

### Mudanças de Contrato ou Decisões Necessárias

- Nenhuma. Somente correção da classificação documental e registro da revisão.

## Aprovação para versionamento — 2026-11-07

O Product Owner comunicou revisão aprovada, sem achados relevantes, e autorizou
explicitamente o commit de toda a PND-019, incluindo arquivos modificados e não
rastreados de código, testes, dataset e documentação. Os 18 arquivos da entrega
inicial e docs/roadmap.md totalizam 19 arquivos no commit. Autorização restrita
ao versionamento na branch da tarefa; integração/merge e push não executados.
Os estados anteriores deste relatório são históricos. Nenhum novo teste Python
foi necessário para as correções documentais, conforme a revisão aprovada.
