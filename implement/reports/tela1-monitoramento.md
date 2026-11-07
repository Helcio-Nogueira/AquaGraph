# Entrega — Tela 1: monitoramento pelo mapa

## Integração na main — 2026-11-07

A entrega `6d5f040`, a integração complementar e os mocks foram incorporados à
main preservando os commits existentes. Os conflitos de F02/F03 foram resolvidos
mantendo as classificações detalhadas da main e acrescentando T02-08/09 e T03-07;
T02-04 passou a parcial. O requirements completo da main foi preservado e recebeu
`plotly==6.5.0`. README, implantação, testes, validação, requisitos e tarefas
F01–F03 foram sincronizados quanto à incorporação. O código/testes resultantes
coincidem com a branch da entrega. O relato original abaixo é histórico.

Revalidação após resolução, em `implement`, com `AQUAGRAPH_POSTGRES_TESTS=1`:

```text
..\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
Ran 65 tests in 56.842s
OK
# Zero testes ignorados.
..\.venv\Scripts\python.exe -m pip check
No broken requirements found.
```

`git diff --cached --check` passou; nenhum conflito permaneceu.
Sem nova validação visual, implementação da Tela 2 ou publicação remota.

## Relato original da entrega

Data: 2026-11-07. Continuação do trabalho local na branch
`feature/f01-integracao-mocks-postgresql-ui`, base `c09f787`.
As alterações herdadas foram integradas, sem descarte. Não foi feito commit.

### Tarefas Concluídas

- T02-08 e T02-09: recorte de monitoramento esquemático e validação local automatizada.
- T03-07: continuidade ficha → detalhe → mapa, mantendo seleção e snapshot.
- Especificação de T05-08 a T05-12, que permanecem **pendentes de implementação**.

Diagnóstico: as Telas 1 e 2 são descritas em `docs/arquitetura.md`; F02 define
consulta do setor, F03 inspeção do trecho e F05 comparação de cenários. A aplicação
anterior consultava o trecho por lista em `src/ui/app.py`, com dados carregados por
`NetworkQueryService` e compostos por `pipe_detail`. O trabalho herdado introduzia
o mapa, mas apresentava falha no AppTest de abertura do detalhe, seleção concorrente
entre mapa/lista e atualização implícita da amostra durante a navegação.

Agora o adaptador fornece o traçado, o serviço verifica o hash do modelo e consulta
o snapshot, e a UI apresenta mapa/ficha/detalhe. O desenho considera vértices,
sem atribuir CRS às coordenadas. O PNG `docs/design/frontend-reference.png` foi
consultado como referência de composição; não se afirma inspeção dos vídeos.
Não foram inventados indicadores de risco, medições ou dados operacionais.

### Arquivos Alterados

Lista completa de caminhos absolutos da entrega, incluindo trabalho herdado:

- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\contracts\integracao-mocks.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\auditoria.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\decisoes.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\roadmap.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\specs\F02-consulta-setor\plan.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\specs\F02-consulta-setor\spec.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\specs\F02-consulta-setor\tasks.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\specs\F03-inspecao-trecho\plan.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\specs\F03-inspecao-trecho\spec.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\specs\F03-inspecao-trecho\tasks.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\specs\F05-comparacao-cenarios\spec.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\specs\F05-comparacao-cenarios\tasks.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\data\environment\tela1-monitoramento-validation.json`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\reports\.gitignore`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\reports\tela1-monitoramento.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\reports\tela1-monitoramento-tests.log`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\src\adapters\net3_inventory.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\src\services\network_query.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\src\ui\app.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\src\ui\schematic_map.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\tests\test_mock_integration.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\tests\test_schematic_map.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\tools\verify_monitoring.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\requirements.txt`

### Critérios Verificados e Evidências

- Traçado e seleção: 117 IDs Pipe da Net3; vértices preservados e pontos de clique
  internos ao traçado. Testes de geometria em `tests/test_schematic_map.py`.
- Duas tubulações: AppTest verifica mudança conjunta do identificador, ficha,
  vazão, destaque e detalhe; eventos Plotly são simulados pelo protocolo nativo
  WidgetStates, **não cliques físicos no navegador**.
- Mapa e lista: mesma seleção produz os mesmos dados no mesmo snapshot.
- Navegação: “Ver mais opções” abre as seções existentes para o mesmo ID;
  “Voltar ao mapa” preserva trecho, dataset, reprodução e amostra.
- Tempo: worker de teste avança a reprodução; navegação mantém o snapshot;
  somente “Atualizar consulta” carrega a nova amostra. A UI não avança o replay.
- Ausência de leitura: fixture identificada de snapshot incompleto no AppTest,
  sem alterar o banco, comprova que a geometria permanece selecionável e a ficha
  informa a ausência. Pressão é identificada pelo nó, vazão/velocidade pelo trecho.
- Imutabilidade: hashes dos arquivos de referência, resultados preparados e mocks
  antes/depois coincidem (`reference_inputs_unchanged: true`).
- Evidência consolidada: `../data/environment/tela1-monitoramento-validation.json`;
  log `tela1-monitoramento-tests.log`, SHA-256
  `27008dba38d615de065e61d88abcacdeb862cdabd910b793596d4d93929a6d47`.

Como reproduzir localmente, com PostgreSQL e replay preparados conforme
`docs/implantacao.md`: no diretório `implement`, execute
`..\.venv\Scripts\python.exe -m streamlit run src/ui/app.py` e abra
`http://127.0.0.1:8501/`. Use a reprodução disponível (opções técnicas permitem
trocar replay/dataset), clique em uma tubulação do mapa e depois em outra, ou use
a lista alternativa. Confira a ficha, abra “Ver mais opções” e retorne ao mapa.
O instante permanece visível; “Atualizar consulta” busca o último instante liberado.
Esse é o roteiro de conferência manual, não uma declaração de validação visual.

### Testes Executados e Resultado

Comandos executados a partir de `implement`:

```text
..\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_schematic_map.py -v
Ran 3 tests in 4.249s
OK

# AQUAGRAPH_POSTGRES_TESTS=1
..\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_mock_integration.py -v
Ran 12 tests in 39.200s
OK

..\.venv\Scripts\python.exe -B tools/verify_monitoring.py --output data/environment/tela1-monitoramento-validation.json --test-log reports/tela1-monitoramento-tests.log
Ran 65 tests in 71.195s
OK
# Manifesto: run=65, failures=0, errors=0, skipped=0

..\.venv\Scripts\python.exe -m pip check
No broken requirements found.
```

Na raiz: `git diff --check` passou, sem erros de whitespace (Git emite avisos
sobre normalização LF/CRLF). O runner consolidado habilita o opt-in PostgreSQL
e restaura o ambiente ao terminar. Versões observadas: Streamlit 1.67.0,
Plotly 6.5.0 e WNTR 1.5.0.

Durante a continuação, foi reproduzida a falha herdada de navegação (9 testes,
1 falha). Um erro de sintaxe no novo componente foi corrigido antes das execuções
aprovadas acima. Esses resultados iniciais não são apresentados como aprovação.

### Limitações e Pendências

- Inspeção visual e cliques físicos no navegador **não realizados**: a ferramenta
  retornou `The browser access host is unavailable`. AppTest não comprova layout
  visual final nem substitui essa conferência manual.
- Demonstração sintética local, sem validação operacional de concessionária.
- F02/F03 completas e integrações multifonte permanecem fora deste recorte.
- Tela 2 apenas especificada: T05-08 entrada com origem fixa; T05-09 reconstituição
  hidráulica; T05-10 intervenção compatível de bomba; T05-11 execução/comparação;
  T05-12 isolamento e continuidade. Resultados preparados de pressão/vazão não
  constituem checkpoint hidráulico completo. A especificação exige reconstrução
  e validação da referência, sem leitura de fatos futuros, antes de liberar cenário.

### Mudanças de Contrato ou Decisões Necessárias

- DEC-022 justifica e fixa `plotly==6.5.0`; nenhuma outra dependência foi adicionada.
- Adendo em `contracts/integracao-mocks.md` documenta layout validado por hash,
  campos auxiliares de consulta e snapshot estável até atualização explícita.
  Não houve mudança silenciosa dos contratos canônicos, migração ou escrita
  de cenários no estado observado.
- Nenhum motor de simulação da Tela 2 foi implementado nesta entrega.
