# Referência Net3 — obtenção e validação local

Entrega vinculada às **PND-010 e PND-016**, conforme `docs/implantacao.md` §5.1,
CA-017 e CA-021. Observado em **2026-11-01**, na branch
`feature/net3-obter-inp-validar-origem-estrutura-hidraulica`, base `main`,
commit-base `4e2883daead1c20c504705b743690a258b7e69c8`.

## Origem e integridade

O artefato foi **copiado da biblioteca do WNTR 1.5.0 já instalado**, em
`.venv/Lib/site-packages/wntr/library/networks/Net3.inp`. Não houve download
de fonte alternativa, modificação do modelo ou instalação de dependências.
A [documentação oficial da biblioteca](https://usepa.github.io/WNTR/libraries.html)
identifica a Net3 entre os modelos distribuídos pelo WNTR.

- Arquivo de referência: `Net3.inp`, **31.249 bytes**.
- SHA-256: `ea3e825c4fef0b5cba47fb06301bc85253f18b6364dc96c44d9fb492c40faa52`.
- Hash confirmado contra o `RECORD` da distribuição instalada; origem, tamanho,
  versão, data UTC, localização e execução de obtenção em `provenance.json`.
- Commit upstream não informado pela distribuição: registrado como `null`, sem
  inventar uma revisão. O RECORD é evidência de consistência com o pacote local,
  não uma assinatura criptográfica de autenticidade do publicador.
- Licença e atribuição: cópia integral de `LICENSE.md` da distribuição em
  `LICENSE-WNTR.md` (Revised BSD e avisos de terceiros). Não foi declarada uma
  licença independente para o dataset que não esteja presente na fonte obtida.
- `.gitattributes` local desabilita conversão de fim de linha no INP, na licença
  e nas evidências com hash, preservando seus bytes após versionamento.

O título do arquivo registra duas atualizações da própria distribuição: duração
de sete dias e coordenadas da junção 177. Nenhuma delas foi realizada pelo AquaGraph.

## Inspeção observada

| Elemento | Quantidade |
|---|---:|
| Junções | 92 |
| Reservatórios | 2 |
| Tanques | 3 |
| Nós totais | 97 |
| Tubulações | 117 |
| Bombas | 2 |
| Válvulas | 0 |
| Ligações totais | 119 |
| Elementos totais | 216 |
| Padrões | 5 |
| Curvas | 2 |
| Controles | 18 |

Essas contagens foram obtidas do arquivo, sem serem usadas como pré-condição
do carregamento. O grafo possui uma componente conexa e nenhuma autorreferência.
Foram encontradas 97 entradas de coordenadas.

O manifesto registra IDs nativos, padrões, controles, curvas, configurações,
condições de reservatórios e tanques e status de entrada. O modelo é tratado
como referência da rede inteira, **sem setores Alpha/Beta** (DEC-016).
Esta entrega não cria entidades Setor ou importa o modelo no DataStore.

## Unidades e condições

- INP: vazão **GPM**, comprimentos/cotas/cargas em **ft**, diâmetros em **in**,
  pressão em **psi**; perda de carga **Hazen-Williams**, demanda **DDA**.
- Qualidade configurada: `TRACE Lake`, percentual de água proveniente de Lake;
  não deve ser interpretado como uma medição química em mg/L.
- Coordenadas são de **desenho, sem CRS identificado**; `BACKDROP UNITS None`.
  Não são comprovadamente longitude/latitude. Não exportar para WGS84 sem
  transformação/mapeamento espacial documentado.
- Duração original **604.800 s (168 h)**, passo hidráulico e de relatório
  **3.600 s**, passo de qualidade **300 s** e de padrões **3.600 s**.
- WNTR usa SI nos resultados: pressão/carga em m, vazão/demanda em m³/s e
  velocidade em m/s. Não se deve interpretar m³/s como L/s: a conversão para os
  contratos do produto pertence à integração posterior.

## Validações executadas

Ambiente observado: Python **3.12.10**, WNTR **1.5.0**, numpy **2.5.4**,
pandas **3.1.0**, scipy **1.18.1**, networkx **3.7**, matplotlib **3.11.2**.
Motor identificado no relatório: **EPANET 2.2**.

Em `implement`:

```powershell
..\.venv\Scripts\python.exe -B tools/validate_net3.py --acquire
..\.venv\Scripts\python.exe -B tools/validate_net3.py --output data/reference/net3/validation-detailed
..\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

Resultado: aquisição e inspeção aprovadas; EPS original completou **169 amostras
horárias**, de 0 até 604.800 s, com `convergence_error=True`, `error_code=None`,
sem avisos Python ou `WARNING`/`ERROR` no relatório EPANET. Todas as séries
inspecionadas possuem valores finitos, cobertura temporal completa e associação
de pressão/carga/demanda aos nós e vazão/velocidade às ligações.

Houve variabilidade temporal em 95 nós para pressão e nas 119 ligações para
vazão. Os resumos CSV das execuções têm o mesmo SHA-256:
`179d8f656e4d01a343663e4b6cab57470fb070cdfb9d38abea2eeab1c92e0455`.
O INP manteve seu hash antes e depois das simulações. Os **10 testes existentes**
de domínio/DataStore passaram; não são testes de replay ou validação operacional.

### Observação hidráulica preservada

Foram observadas **8 amostras de pressão negativa no nó 10**, com mínimo de
**−0,6586295366 m em 169.200 s (47 h)**. O valor não foi truncado nem substituído
por zero. O modelo preserva `UNBALANCED CONTINUE 10` e demais opções originais.
Convergência numérica não equivale a aceitabilidade física/operacional do regime
DDA; essas observações devem ser consideradas na interpretação futura.

## Evidências e repetição

- `validation/`: aquisição/inspeção e primeira EPS, com manifesto, relatório
  EPANET e resumo temporal SI.
- `validation-detailed/`: manifesto com diagnóstico de pressões negativas,
  relatório EPANET e resumo temporal SI. Esta é a evidência detalhada da entrega.
- `../../../tools/validate_net3.py`: utilitário de validação isolado das
  funções do produto. Falha explicitamente em versões incompatíveis ou
  divergência de hash e registra traceback no manifesto de validação.

O comando exige um **diretório de saída novo**, para não sobrescrever evidências.
Para repetir, usar `--output data/reference/net3/validation-nova`. `--acquire`
não sobrescreve uma referência divergente e não modifica a biblioteca instalada.
Datas/IDs de execução e cabeçalhos EPANET variam; o resumo numérico foi idêntico
nas execuções deste ambiente. Isso não garante identidade binária entre versões
de motor, plataformas ou dependências diferentes.

## Limites e encaminhamento

Não implementa banco/PostgreSQL, persistência de todas as séries por elemento,
agendador, replay, adaptadores de produto, sensores, enriquecimento cadastral,
simulações alternativas ou atualização de contratos. O CSV é um resumo por
instante, insuficiente para alimentar sozinho a Tela 1.

Em 2026-11-01, o Product Owner aprovou a obtenção e validação como evidência
técnica. PND-010/PND-016 e a auditoria documental registram essa aprovação.
Os arquivos aguardam versionamento/integração; a aprovação não declara adaptador
hidráulico do produto, integração operacional ou replay implementado. A obtenção
do INP não resolve as pendências de persistência, relógio ou mocks complementares.

Verificação adicional do ambiente: Python 3.12.10 e WNTR 1.5.0 importados no
venv, Net3 carregada com 97 nós e 119 ligações; `pip check` sem dependências
quebradas. Não houve reinstalação nem alteração de dependências.
