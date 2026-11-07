# Preparação hidráulica — TNET3-03

`preparation.prepare_reference` encapsula WNTR/EPANET e exporta um diretório
novo, identificado e verificável. Não executa consultas de UI, replay ou SQL.
Contrato: `contracts/replay-temporal.md` v1; modelos de domínio não alterados.

```powershell
# Em implement; Python 3.12 / WNTR 1.5.0:
..\.venv\Scripts\python.exe -B tools/prepare_net3.py --output data/prepared/net3/reference-v1 --scenario-id net3-reference-v1 --simulated-start 2026-11-01T00:00:00+00:00
```

O destino já foi criado nesta entrega. Para repetir, usar outro diretório e ID.
A data é de **demonstração sintética**, fornecida explicitamente; não representa
observação histórica da Net3.

Preparação realizada: 169 instantes, 16.393 linhas nodais e 20.111 linhas de
ligações, com pressão/carga/demanda/TRACE nos nós e vazão/velocidade/perda de
carga/estado nas ligações. Bombas mantêm tipo e ID próprios; sua velocidade
linear fica vazia, sem usar zero como valor inventado.

Vazões são convertidas de m³/s para L/s. Pressões negativas e vazões assinadas
são preservadas. Diferença de carga entre extremos é assinada: bombas podem
apresentar perda negativa (ganho). Não converte coordenadas para WGS84.

O manifesto registra fonte simulado, rede/hash, cenário, opções, unidades,
ambiente, avisos, contagens e hashes. Status failed ou checksum divergente
impedem importação válida. A referência é conferida antes e depois da execução.

Em 2026-11-01: **22 testes passaram** (6 da preparação, 6 do relógio isolado e
10 anteriores). Conferem conversões contra a evidência SI aprovada, integridade,
contagens, pressões negativas, bombas e rejeição de origem/destino inválidos.

Na entrega posterior PND-017, os CSVs foram importados transacionalmente no
PostgreSQL local, com worker/agendador e consultas temporais restritas.
Ver src/persistence/REPLAY-POSTGRES.md e as evidências em data/environment.
A preparação continua desacoplada do replay e não executa SQL ou funções de UI.
A integração visual e a implantação externa permanecem pendentes.
