# Entrega — preparação Net3, relógio isolado e PostgreSQL dev

## Tarefas Concluídas
- TNET3-03: preparação completa, identificada e verificável das séries hidráulicas Net3.
- Configuração PND-018 / DEC-017: 1 hora simulada por 60 segundos reais, consulta planejada a cada segundo.
- Ambiente PostgreSQL de desenvolvimento preparado e verificado (DEC-018).
- TNET3-04 parcialmente implementada: núcleo isolado do relógio; não é replay operacional persistente.

## Arquivos Alterados

### Arquivos desta entrega — lista permitida para versionamento

Caminhos relativos à raiz do Git, com links para os caminhos absolutos reais.
A raiz é `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III`. Cada caminho abaixo existe e aparece uma única vez.
São 25 arquivos: 3 documentos modificados e 22 arquivos novos. A lista foi
comparada com o diff em relação a 49cd26f e com os arquivos não rastreados,
executando os comandos a partir da raiz do Git, sem acrescentar implement duas vezes.

| Estado | Caminho relativo à raiz do repositório / link absoluto |
|---|---|
| Novo | [contracts/replay-temporal.md](<C:/Users/helci/OneDrive/Documentos/Mackenzie/Desafio Sonda Documentos/MVP/MVP - versão III/contracts/replay-temporal.md>) |
| Modificado | [docs/auditoria.md](<C:/Users/helci/OneDrive/Documentos/Mackenzie/Desafio Sonda Documentos/MVP/MVP - versão III/docs/auditoria.md>) |
| Modificado | [docs/decisoes.md](<C:/Users/helci/OneDrive/Documentos/Mackenzie/Desafio Sonda Documentos/MVP/MVP - versão III/docs/decisoes.md>) |
| Modificado | [docs/pendencias.md](<C:/Users/helci/OneDrive/Documentos/Mackenzie/Desafio Sonda Documentos/MVP/MVP - versão III/docs/pendencias.md>) |
| Novo | [implement/data/environment/postgres-dev-validation.json](<C:/Users/helci/OneDrive/Documentos/Mackenzie/Desafio Sonda Documentos/MVP/MVP - versão III/implement/data/environment/postgres-dev-validation.json>) |
| Novo | [implement/data/prepared/net3/.gitattributes](<C:/Users/helci/OneDrive/Documentos/Mackenzie/Desafio Sonda Documentos/MVP/MVP - versão III/implement/data/prepared/net3/.gitattributes>) |
| Novo | [implement/data/prepared/net3/.gitignore](<C:/Users/helci/OneDrive/Documentos/Mackenzie/Desafio Sonda Documentos/MVP/MVP - versão III/implement/data/prepared/net3/.gitignore>) |
| Novo | [implement/data/prepared/net3/reference-v1/epanet_report.rpt](<C:/Users/helci/OneDrive/Documentos/Mackenzie/Desafio Sonda Documentos/MVP/MVP - versão III/implement/data/prepared/net3/reference-v1/epanet_report.rpt>) |
| Novo | [implement/data/prepared/net3/reference-v1/links.csv](<C:/Users/helci/OneDrive/Documentos/Mackenzie/Desafio Sonda Documentos/MVP/MVP - versão III/implement/data/prepared/net3/reference-v1/links.csv>) |
| Novo | [implement/data/prepared/net3/reference-v1/manifest.json](<C:/Users/helci/OneDrive/Documentos/Mackenzie/Desafio Sonda Documentos/MVP/MVP - versão III/implement/data/prepared/net3/reference-v1/manifest.json>) |
| Novo | [implement/data/prepared/net3/reference-v1/nodes.csv](<C:/Users/helci/OneDrive/Documentos/Mackenzie/Desafio Sonda Documentos/MVP/MVP - versão III/implement/data/prepared/net3/reference-v1/nodes.csv>) |
| Novo | [implement/data/prepared/net3/reference-v1/samples.csv](<C:/Users/helci/OneDrive/Documentos/Mackenzie/Desafio Sonda Documentos/MVP/MVP - versão III/implement/data/prepared/net3/reference-v1/samples.csv>) |
| Novo | [implement/data/prepared/net3/reference-v1/scenario.json](<C:/Users/helci/OneDrive/Documentos/Mackenzie/Desafio Sonda Documentos/MVP/MVP - versão III/implement/data/prepared/net3/reference-v1/scenario.json>) |
| Novo | [implement/reports/net3-preparacao-postgres.md](<C:/Users/helci/OneDrive/Documentos/Mackenzie/Desafio Sonda Documentos/MVP/MVP - versão III/implement/reports/net3-preparacao-postgres.md>) |
| Novo | [implement/src/replay/README.md](<C:/Users/helci/OneDrive/Documentos/Mackenzie/Desafio Sonda Documentos/MVP/MVP - versão III/implement/src/replay/README.md>) |
| Novo | [implement/src/replay/clock.py](<C:/Users/helci/OneDrive/Documentos/Mackenzie/Desafio Sonda Documentos/MVP/MVP - versão III/implement/src/replay/clock.py>) |
| Novo | [implement/src/simulation/README.md](<C:/Users/helci/OneDrive/Documentos/Mackenzie/Desafio Sonda Documentos/MVP/MVP - versão III/implement/src/simulation/README.md>) |
| Novo | [implement/src/simulation/preparation.py](<C:/Users/helci/OneDrive/Documentos/Mackenzie/Desafio Sonda Documentos/MVP/MVP - versão III/implement/src/simulation/preparation.py>) |
| Novo | [implement/tests/test_hydraulic_preparation.py](<C:/Users/helci/OneDrive/Documentos/Mackenzie/Desafio Sonda Documentos/MVP/MVP - versão III/implement/tests/test_hydraulic_preparation.py>) |
| Novo | [implement/tests/test_replay_clock.py](<C:/Users/helci/OneDrive/Documentos/Mackenzie/Desafio Sonda Documentos/MVP/MVP - versão III/implement/tests/test_replay_clock.py>) |
| Novo | [implement/tools/POSTGRES-DEV.md](<C:/Users/helci/OneDrive/Documentos/Mackenzie/Desafio Sonda Documentos/MVP/MVP - versão III/implement/tools/POSTGRES-DEV.md>) |
| Novo | [implement/tools/postgres_dev.ps1](<C:/Users/helci/OneDrive/Documentos/Mackenzie/Desafio Sonda Documentos/MVP/MVP - versão III/implement/tools/postgres_dev.ps1>) |
| Novo | [implement/tools/prepare_net3.py](<C:/Users/helci/OneDrive/Documentos/Mackenzie/Desafio Sonda Documentos/MVP/MVP - versão III/implement/tools/prepare_net3.py>) |
| Novo | [implement/tools/setup_postgres_dev.ps1](<C:/Users/helci/OneDrive/Documentos/Mackenzie/Desafio Sonda Documentos/MVP/MVP - versão III/implement/tools/setup_postgres_dev.ps1>) |
| Novo | [implement/tools/verify_postgres_dev.ps1](<C:/Users/helci/OneDrive/Documentos/Mackenzie/Desafio Sonda Documentos/MVP/MVP - versão III/implement/tools/verify_postgres_dev.ps1>) |

Escopo documental incluído: seção 6 de docs/auditoria.md; DEC-017/DEC-018 de
docs/decisoes.md; alterações de PND-017/PND-018 e seu detalhamento em
docs/pendencias.md. Preservar o restante desses documentos, herdado da base.

### Alterações preexistentes ou paralelas — fora do commit desta entrega

Na abertura da tarefa em 49cd26f, o estado local estava limpo. Na conferência
desta correção não foram identificadas alterações locais adicionais fora da
lista acima. Isso é uma observação desta captura, não autorização para incluir
novas alterações que apareçam depois.

O conteúdo já versionado na base não é parte do novo diff: inclui a obtenção e
validação anterior da Net3 em implement/data/reference/net3/, o utilitário
implement/tools/validate_net3.py e a documentação normativa consolidada até
49cd26f. Alterações documentais daquela etapa não devem ser reapresentadas como
novidades desta fatia; somente os trechos documentais descritos acima pertencem
a esta entrega.

Se a conferência do commitador mostrar outros arquivos ou novos trechos não
relacionados, preservá-los sem stage e interromper o versionamento para revisar
a divergência. Não presumir autoria ou aprovação apenas por estarem na branch.

### Artefatos locais não versionáveis — excluir do stage

Fora do repositório, em %LOCALAPPDATA%/AquaGraph/PostgreSQL-17.11-5/:

- binários pgsql/ e o ZIP do PostgreSQL;
- cluster data/, arquivos de controle e logs do servidor/pg_ctl;
- pgpass.conf, credentials.dpapi.json e quaisquer temporários de senha;
- runtime.json com os caminhos e a configuração específica desta máquina.

Nenhum desses arquivos deve ser copiado para o Git. A evidência sanitizada
implement/data/environment/postgres-dev-validation.json é distinta desses
artefatos e está explicitamente incluída na lista permitida.

### Conferência obrigatória do commitador

Conferir branch, base, aprovação e escopo. Fazer stage somente da lista permitida;
não usar git add . ou git add -A indiscriminadamente. Revisar git diff --cached
para confirmar que não há credenciais, arquivos extras ou trechos alheios à entrega.
Esta correção de relatório não executa stage, commit, amend, merge ou push.
## Critérios Verificados e Evidências
- 169 amostras completas: 16.393 linhas nodais e 20.111 linhas de ligações, mantendo 97 nós e 119 ligações por amostra.
- Fonte simulado, IDs nativos, cenário, hash Net3 e origem temporal sintética explícitos; unidades L/s, mca, m e m/s conforme contrato.
- Perda de carga assinada entre extremos; bombas não renomeadas para trechos, velocidade linear não definida fica vazia.
- Oito pressões negativas no nó 10 preservadas; mínimo -0,6586295366 mca. Nenhum zero inventado.
- Referência Net3 e todos os checksums dos arquivos preparados conferidos; manifesto status passed.
- Relógio: limites 59/60 s, consulta futura rejeitada, atraso contíguo, idempotência, pausa/retomada e conclusão sem loop verificados.
- PostgreSQL 17.11 em 127.0.0.1:55432, banco aquagraph_dev, usuário sem superuser/createdb/createrole, UTF8, UTC e SCRAM-SHA-256.
- Conexão, gravação/leitura com rollback, autenticação inválida rejeitada e parada/reinício aprovados. Evidência sanitizada em data/environment/postgres-dev-validation.json.

## Testes Executados e Resultado
Diretório de execução: implement.

    .\tools\setup_postgres_dev.ps1
    .\tools\setup_postgres_dev.ps1 -ResumeSetup
    .\tools\postgres_dev.ps1 -Action Stop
    .\tools\postgres_dev.ps1 -Action Start
    .\tools\verify_postgres_dev.ps1
    ..\.venv\Scripts\python.exe -B tools/prepare_net3.py --output data/prepared/net3/reference-v1 --scenario-id net3-reference-v1 --simulated-start 2026-11-01T00:00:00+00:00
    ..\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
    git diff --check

Resultado final: 22 testes Python passaram (6 preparação, 6 relógio e 10 regressões), verificação PostgreSQL passou, sintaxe dos três scripts PowerShell aprovada e hashes íntegros. Falhas iniciais de espera/retorno do PowerShell foram corrigidas; a retomada preservou o cluster e as credenciais. A falha de autenticação com senha de teste inválida é esperada e explicitamente verificada.

## Limitações e Pendências
- PND-017 permanece aberta. Esquema registrado, mas nenhuma tabela de replay foi aplicada nem série importada no PostgreSQL.
- Não há liberação transacional, views operacionais restritas, worker, agendador ou integração da Tela 1. CA-019 integral não foi demonstrado.
- O banco foi preparado e verificado; posteriormente, o último comando solicitado pelo usuário foi postgres_dev.ps1 -Action Stop e retornou server stopped. Não foi reiniciado nesta correção documental. Não há serviço automático Windows ou mudança global de PATH.
- Dados e credenciais locais ficam fora do Git/OneDrive, com ACL privada; pgpass protegido por ACL e cópia DPAPI. Nenhum pacote/driver Python novo foi instalado.
- Coordenadas Net3 não têm CRS comprovado; não exportadas como WGS84. Convergência não comprova aceitabilidade operacional.
- A data 2026-11-01T00:00:00+00:00 é início de demonstração escolhido explicitamente para o artefato, não observação histórica.
- O checksum do ZIP PostgreSQL é o valor observado no download HTTPS da EDB, não uma comparação com checksum publicado independentemente.

## Mudanças de Contrato ou Decisões Necessárias
- Novo contracts/replay-temporal.md v1 registra arquivos preparados, relógio e desenho PostgreSQL antes da liberação operacional.
- DEC-017 registra a configuração do relógio aprovada pelo PO; DEC-018 registra ambiente local, versão, justificativa e isolamento.
- Modelos de domínio e contratos de entidades existentes não foram alterados. Sem nova dependência Python.
- Próxima fatia: aplicar e validar persistência PostgreSQL, importação, cursor/liberações atômicas e consultas sem acesso futuro; depois worker/agendador.

## Estado atual
- Branch: feature/net3-preparar-series-replay-temporal-60x.
- Branch-base: feature/net3-obter-inp-validar-origem-estrutura-hidraulica.
- Commit-base aprovado: 49cd26fce31c8dc9244bdf68f85e0d4c4eb12e3d.
- Estado inicial limpo, sem worktree adicional. Nenhum commit, merge ou push nesta entrega.
- Código e evidências aprovados pelo revisor/PO. Relatório corrigido quanto a caminhos e separação de escopo; conforme o veredito registrado na sessão, a fatia TNET3-03 + núcleo isolado TNET3-04 pode ser encaminhada ao commitador após sua conferência final. Replay operacional permanece pendente por PND-017.

## Verificação desta correção documental

- Alterado somente implement/reports/net3-preparacao-postgres.md.
- 25 caminhos únicos, existentes e iguais ao conjunto do diff/arquivos novos
  desta captura. Caminhos resolvidos explicitamente a partir da raiz do Git.
- Conteúdo de todos os outros 24 arquivos da lista preservado por comparação
  SHA-256 antes e depois da correção. Nenhum código, CSV ou evidência alterado.
- Comandos de conferência: git rev-parse --show-toplevel; git diff --name-only
  49cd26f; git ls-files --others --exclude-standard; git diff --cached --name-status;
  git diff --check. Consultas de lista/diff executadas com git -C na raiz real.
- Os 22 testes Python e os testes PostgreSQL citados acima são os resultados
  previamente aprovados; não foram reexecutados nesta correção de texto.
- Nenhuma alteração staged identificada antes da correção; nenhum stage/commit
  realizado por esta tarefa. Alterações futuras exigem nova conferência do diff.
