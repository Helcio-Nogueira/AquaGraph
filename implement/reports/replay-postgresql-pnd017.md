# Entrega — backend PostgreSQL de replay Net3

> Histórico das entregas anteriores: as contagens de 37, 38 e 41 testes e o
> schema 1 abaixo descrevem execuções antigas. A revalidação com 43 testes e
> schema 2 está registrada ao final deste relatório e é a evidência vigente.
> O resumo atual é `data/environment/replay-postgres-final-tests.json`;
> os logs antigos permanecem preservados com seus hashes originais.

### Tarefas Concluídas

- PND-017: tabelas aplicadas, importação completa, cursor/liberação transacionais, consultas restritas, worker e agendador persistentes. Validado no PostgreSQL real local; em revisão antes do fechamento administrativo.
- Continuação da integração TNET3-04; TNET3-03 preservada. Integração visual e CA-019 integral não declarados concluídos.

### Arquivos Alterados

Lista completa do diff e arquivos novos, com caminhos absolutos existentes, sem duplicação:

- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\.gitattributes`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\contracts\replay-temporal.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\auditoria.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\decisoes.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\pendencias.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\data\environment\replay-postgres-final-tests.json`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\data\environment\replay-postgres-validation-fixed-rate.json`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\data\environment\replay-postgres-validation.json`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\reports\.gitattributes`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\reports\.gitignore`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\reports\replay-postgres-final-tests.log`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\reports\replay-postgres-fixed-rate-tests.log`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\reports\replay-postgres-tests.log`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\reports\replay-postgresql-pnd017.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\src\persistence\REPLAY-POSTGRES.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\src\persistence\postgres.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\src\persistence\sql\001_replay.sql`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\src\replay\README.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\src\replay\importer.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\src\replay\postgres.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\src\replay\service.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\src\simulation\README.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\tests\test_postgres_client.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\tests\test_replay_importer.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\tests\test_replay_postgres.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\tests\test_replay_service.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\tools\POSTGRES-DEV.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\tools\replay_db.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\tools\verify_replay_postgres.py`

Todos os arquivos acima pertencem à entrega. A árvore estava limpa na base main/0e6d380da903f6097e63de4f22bd4175d41b8e82, sem alterações locais preexistentes. Relatórios anteriores e CSVs preparados preservados. Cluster, binários, runtime, pgpass, senhas e logs do servidor em LOCALAPPDATA são artefatos locais não versionáveis, fora desta lista. Sem staging ou commits.

### Critérios Verificados e Evidências

- Banco: 169 amostras, 16.393 linhas nodais e 20.111 de ligações; oito pressões negativas preservadas. Hashes, unidades, fonte simulado e desconhecidos preservados. Evidência: data/environment/replay-postgres-validation-fixed-rate.json.
- Importação atômica/idempotente, referência imutável, hash divergente rejeitado, FK inválida com rollback integral: testes reais aprovados.
- Dois workers sem duplicação, revisão obsoleta rejeitada; falha injetada e interrupção real de conexão demonstram rollback e retentativa segura.
- Quatro papéis sem superuser/createdb/createrole. Leitor não acessa tabelas privadas nem controle; views filtram por liberações/cursor e preparação correta.
- 59/60 s, atraso, pausa/retomada e conclusão sem loop testados. Prova real: 3600 s simulados liberados em 60,465618 s reais, com 97 nós/119 ligações; amostra seguinte oculta. Consultas não avançam cursor.
- Fila persistente, reivindicação concorrente e reconexão verificadas. Worker/agendador independem de UI/LLM/WNTR. Cadência-alvo 1 s desconta processamento; atraso não permite antecipação.
- Migração 1 aplicada, SHA-256 normalizado: 0c8d9bc5786c1e248d2088628005fdcb165c8e2a83a23ec0fdcb72ebb5244517.

### Testes Executados e Resultado

Diretório: implement; Python do ambiente existente com -B.

- Suíte final: AQUAGRAPH_POSTGRES_TESTS=1; unittest.defaultTestLoader.discover('tests') e TextTestRunner(verbosity=2), equivalentes a `..\.venv\Scripts\python.exe -B -m unittest discover -s tests -v`, com captura em arquivo. Passou: 41 testes em 20,055 s, zero falhas/erros/skips. Variável removida ao terminar. Evidências: data/environment/replay-postgres-final-tests.json e reports/replay-postgres-final-tests.log; SHA-256 do log 92aee6a8566afce339e619ddcf852161691fbb01e66e0733c2ebafbd776704ab.
- `..\.venv\Scripts\python.exe -B tools/verify_replay_postgres.py --output data/environment/replay-postgres-validation-fixed-rate.json --test-log reports/replay-postgres-fixed-rate-tests.log`: passou, 38 testes naquela versão e prova real de 64 s. Suíte final acrescenta três testes do cliente (timeout, credenciais/comando, restrição ao ambiente), preservando migração e relógio. Evidências anteriores não sobrescritas.
- CLI tools/replay_db.py apply/import e reaplicação/reimportação idempotentes: passaram no banco real; instruções reproduzíveis em src/persistence/REPLAY-POSTGRES.md.
- `.\tools\postgres_dev.ps1 -Action Stop`: passou; saída server stopped. Reprodução de prova pausada e serviço encerrado antes da parada.
- `git diff --check`: passou, sem erros de whitespace; apenas avisos de conversão LF/CRLF. Lista de arquivos conferida contra Git, caminhos existentes e únicos.

### Limitações e Pendências

- PND-017 em revisão: backend local atendido; Tela 1 e consumidores visuais pendentes. Sem deploy externo, telemetria real ou validação operacional de concessionária.
- Execução integral de 168 minutos reais não realizada; conclusão validada deterministicamente e relação temporal comprovada em um minuto real.
- Cliente via psql existente limitado ao Windows local, 127.0.0.1:55432/aquagraph_dev. Sem dependências Python adicionais.
- analyzed_at permanece NULL: F07/F10 não executadas. Nenhuma análise preditiva inventada.
- Inicialização de worker/agendador explícita via CLI, sem serviço automático. Parar o processo não pausa o relógio; pause explícito congela tempo.
- Testes/reproduções preservados no cluster para auditoria. PostgreSQL deixado parado; iniciar pelo script para usar novamente. Nenhum dado real alterado.

### Mudanças de Contrato ou Decisões Necessárias

- contracts/replay-temporal.md 1.1 explicita API SQL, papéis, views, fila, timestamps e transações. DEC-019 registra a escolha técnica no escopo solicitado. Pendências e auditoria sincronizadas.
- Artefatos preparados v1, fator 60 da DEC-017, setor único net3 e contratos/dataclasses existentes preservados. Novo ReplayReader consome somente views liberadas; nenhum consumidor existente migrado silenciosamente.
- Sem dependências novas, mudanças de UI/análise/cálculo hidráulico ou configurações globais. README de simulação apenas sincronizado com importação realizada.
- Revisão e integração pelo fluxo do projeto permanecem necessárias. Nenhum commit, merge ou push executado.

### Estado anterior à revisão (histórico; substituído pela correção abaixo)

Correção do bloqueio de versionamento: reports/.gitattributes aplica `*.log -text whitespace=-trailing` aos logs de evidência atuais e futuros neste diretório e subdiretórios. Os bytes e hashes dos logs são preservados. A regra adicional `.gitattributes` na raiz aplica `* whitespace=-trailing` a todos os arquivos atuais e futuros do repositório. O Git deixa de bloquear trailing whitespace (incluindo linhas em branco no final); outras verificações, como espaço antes de tabulação na indentação, continuam ativas. Regras -text dos artefatos permanecem preservadas. Configuração versionada do repositório, sem alteração de configuração global da máquina. Validar o diff preparado em índice temporário antes do staging definitivo; nenhuma aprovação de commit é inferida desta correção.

Branch feature/replay-postgresql-importacao-worker-consultas-restritas; base main/0e6d380da903f6097e63de4f22bd4175d41b8e82. Pronto para revisão local. PostgreSQL parado; dados/cursor persistidos, sem worker/agendador de prova ativo.

Validação da correção de whitespace: índice temporário com os 29 arquivos reais; `git diff --cached --check` passou. Cinco caminhos sintéticos (.txt, .md, .py, .log e .csv) também passaram com trailing whitespace; espaço antes de tabulação foi corretamente rejeitado. Os três hashes dos logs coincidem com os manifestos originais. Índice real preservado, sem staging/commit.

### Correção da revisão — PND-017 (2026-11-03)

Os achados da revisão substituem o estado anterior: removida a regra global de
whitespace da raiz; permanece somente a exceção para logs em reports/.gitattributes.
O importador rejeita velocidade ausente em Pipe/Valve antes da conexão e mantém
None para Pump. A migração 002_link_velocity.sql adiciona a restrição ao banco,
validando também registros existentes, sem alterar a migração 001 ou dados.
O comando apply verifica os hashes e aplica migrações pendentes em ordem.
Contrato e instruções de persistência explicitam a nulabilidade já exigida.

Mesma branch feature/replay-postgresql-importacao-worker-consultas-restritas,
por autorização do PO; base d335e6a. Árvore inicialmente limpa, mesmo diretório.
Sem dependências novas. Sem commit, merge ou push; nova revisão necessária.

Testes acrescentados: CSV com hash recalculado rejeita velocidade ausente para
Pipe/Valve e aceita Pump; chamada direta à API SQL rejeita ambos os tipos
inválidos pela constraint e verifica rollback das quatro tabelas da referência.

Comandos executados em implement:

- `..\.venv\Scripts\python.exe -B -m unittest discover -s tests -v`:
  `Ran 43 tests in 13.569s`, `OK (skipped=11)`; 32 aprovados sem integração opt-in.
- `..\.venv\Scripts\python.exe -B tools/replay_db.py apply` duas vezes:
  schema_version 2, already_applied false/true; SHA-256 da migração 002:
  2bc4e278e774eb9116c0ffcddc27504da9f0488a5654add91b22d9854b6e0101.
- `.\tools\postgres_dev.ps1 -Action Start`: PostgreSQL iniciado.
- `$env:AQUAGRAPH_POSTGRES_TESTS='1'; ..\.venv\Scripts\python.exe -B -m unittest discover -s tests -v`:
  `Ran 43 tests in 35.659s`, `OK`; sem falhas/erros/skips, inclusive rejeição de
  NULL em Pipe/Valve no banco, rollback e 338 velocidades desconhecidas de bombas.
- `Remove-Item Env:AQUAGRAPH_POSTGRES_TESTS` e
  `.\tools\postgres_dev.ps1 -Action Stop`: `server stopped`.
- Na raiz, `git diff --check`: código 0, somente avisos LF/CRLF.
- `git check-attr whitespace -- implement/src/replay/importer.py implement/reports/replay-postgres-tests.log`:
  importador `unspecified`; log `-trailing`.
- `git diff -- implement/src/persistence/sql/001_replay.sql`: vazio; migração
  original preservada. Diff completo revisado; arquivo SQL novo inspecionado.

Arquivos desta correção (caminhos completos; nenhum outro arquivo alterado):

- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\.gitattributes`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\contracts\replay-temporal.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\reports\replay-postgresql-pnd017.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\src\persistence\REPLAY-POSTGRES.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\src\persistence\sql\002_link_velocity.sql`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\src\replay\importer.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\tests\test_replay_importer.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\tests\test_replay_postgres.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\tools\replay_db.py`

Limites: migração testada como atualização da instância local com 001 aplicada;
instalação do zero não repetida. Se uma instância contiver valores legados inválidos,
002 recusa a aplicação sem remediar dados. Novas reproduções de teste usam IDs
exclusivos e são preservadas/encerradas. Logs/evidências anteriores não sobrescritos.
Nova revisão do Copilot no VS Code necessária antes de versionar, conforme o
fluxo do projeto; nenhum commit adicional criado nesta execução.

Tentativas iniciais: .venv sem elevação não acessou o interpretador fora da
sandbox (`No Python at ...`); com elevação na raiz, discovery falhou com oito
erros `ModuleNotFoundError: No module named 'src'`. Resolvidos executando com
acesso ao interpretador instalado e diretório implement. Nenhum runtime alterado.

## Revalidação das evidências — 2026-11-07 (vigente)

### Tarefas Concluídas

- PND-017: corrigidos os dois achados documentais da revisão. Gerador de
  evidências passa a consultar todas as migrações, conferir seus hashes com
  os arquivos locais, registrar a última versão e exigir a constraint validada.
- Continuação da mesma tarefa na branch
  feature/replay-postgresql-importacao-worker-consultas-restritas, base inicial
  a6ba579af6476abac14308fe9ae88c033aa9ea79, árvore inicialmente limpa.
  PND-019 permanece aberta; nenhum mock complementar implementado nesta rodada.

### Arquivos Alterados

- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\contracts\replay-temporal.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\auditoria.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\decisoes.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\pendencias.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\data\environment\replay-postgres-final-tests.json`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\data\environment\replay-postgres-validation-fixed-rate.json`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\data\environment\replay-postgres-validation.json`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\data\environment\replay-postgres-validation-schema-v2.json` (novo)
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\reports\.gitignore`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\reports\replay-postgres-schema-v2-tests.log` (novo)
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\reports\replay-postgresql-pnd017.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\tools\verify_replay_postgres.py`

### Critérios Verificados e Evidências

- Nova evidência `data/environment/replay-postgres-validation-schema-v2.json`:
  status passed; 43 testes, zero falhas/erros/ignores; schema.version 2.
- Migrações 001 e 002 registradas com applied_at e hashes conferidos. Hash 002:
  2bc4e278e774eb9116c0ffcddc27504da9f0488a5654add91b22d9854b6e0101.
  Constraint hydraulic_link_velocity_required com validated true e definição
  obtida diretamente de pg_constraint. Teste real rejeitou NULL em Pipe/Valve
  e comprovou rollback; 338 velocidades desconhecidas de bombas preservadas.
- Prova nova: 3600 s simulados em 61,328325 s reais, 97 nós/119 ligações,
  amostra futura oculta, reprodução pausada no cursor 1, sem falhas de jobs.
- Resumo final regenerado apontando ao novo log. Manifestos anteriores
  identificados como historical_schema_v1 e superseded_by; números, timestamps
  e hashes originais não foram convertidos em resultados da execução atual.
  Logs antigos preservados. DEC-019, auditoria, pendências e referência de
  evidências do contrato sincronizadas; não há mudança de comportamento contratual.

### Testes Executados e Resultado

Comandos em `implement` (instância local aquagraph_dev):

- `.\tools\postgres_dev.ps1 -Action Start`: passou, `PostgreSQL iniciado.`
- `..\.venv\Scripts\python.exe -B tools/replay_db.py apply`: passou,
  schema_version 2, already_applied true, hash 002 acima.
- `..\.venv\Scripts\python.exe -B tools/verify_replay_postgres.py --output data/environment/replay-postgres-validation-schema-v2.json --test-log reports/replay-postgres-schema-v2-tests.log`:
  passou. O verificador habilita AQUAGRAPH_POSTGRES_TESTS=1 e restaura o
  ambiente ao final. Log: `Ran 43 tests in 25.506s`, `OK`; manifesto passed.
  SHA-256 do log: b8cd90c54e10c0e49d7ae65a6bad458755d9e6ccd25c03f572563cb03b739834.
- `.\tools\postgres_dev.ps1 -Action Stop`: passou, `server stopped`.

Verificações finais na raiz: `git diff --check` passou (código 0; avisos
LF/CRLF apenas). Verificação PowerShell dos JSONs, SHA-256 do novo log,
resumo de 43 testes/schema 2 e comparação de todas as propriedades originais
dos manifestos históricos passou: `PASS: 43 testes/0 falhas/0 erros/0 skips;
schema 2; constraint validada; hashes e resumos consistentes; valores históricos
preservados.` Diff completo e novos artefatos inspecionados; novo log liberado
pela exceção local em reports/.gitignore, sem ampliar regras globais.

### Limitações e Pendências

- Validação local, sem UI/E2E das telas, implantação externa ou telemetria real.
  Instalação do schema do zero não repetida; aplicação idempotente do schema 2
  existente validada. PND-017 segue em revisão para integração formal.
- Consulta inicial de Status foi negada pela sandbox; início, aplicação,
  validação e parada foram executados após aprovação de acesso ao ambiente local.
- Sem commit, merge ou push. Banco deixado parado, registros de teste preservados.

### Mudanças de Contrato ou Decisões Necessárias

- Nenhuma mudança de contrato de dados, dependência ou código do produto.
  Alteração restrita ao gerador de evidências, manifestos e documentação.
- Revisão das evidências corrigidas necessária antes do versionamento/integração.
