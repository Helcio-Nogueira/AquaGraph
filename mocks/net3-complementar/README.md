# PND-019 — enriquecimento complementar Net3 v1

Artefato auxiliar sintético para demonstrar integração cadastral e de manutenção.
Responsabilidade: Dados e Integração. Não é um contrato compartilhado novo nem
uma entidade Trecho/Sensor completa: as geometrias canônicas exigem WGS84 e a
Net3 só possui coordenadas de desenho sem CRS comprovado. Nenhum consumidor
existente foi alterado para carregar esses arquivos automaticamente.

## Configuração e reprodução

- Versão do dataset: 1; gerador: 1.0.0; semente padrão: 19019.
- Referência: 2026-11-01T00:00:00+00:00, início sintético do replay preparado.
- IDs obtidos pelo adaptador WNTR somente das tubulações Pipe; bombas excluídas.
- Setor único: net3. Referência conferida pelo SHA-256 da proveniência Net3.
- Atribuição por SHA-256 de versão/semente/ID/campo, sem relógio do computador,
  UUID ou aleatoriedade global. Ordem de entrada não altera os bytes gerados.
- Saída exige diretório novo; atualizações de tela não executam o gerador.

Em `implement`, usando o ambiente existente (Python 3.12 / WNTR 1.5.0):

```powershell
..\.venv\Scripts\python.exe -B tools/generate_complementary_mocks.py --output ../mocks/net3-complementar/v1
# Para reproduzir sem sobrescrever o dataset versionado:
..\.venv\Scripts\python.exe -B tools/generate_complementary_mocks.py --output ../scratch/pnd019-repro --seed 19019 --reference 2026-11-01T00:00:00+00:00
..\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_complementary_mocks.py -v
```

## Arquivos e regras

| Arquivo | Conteúdo |
|---|---|
| v1/manifest.json | Origem mock, versão, semente, referência, hash Net3, regras/faixas, contagens, hashes e limitações |
| v1/atributos.json | Um registro por Pipe: material, instalação, idade na referência e profundidade |
| v1/eventos.json | Rompimento, vazamento ou manutenção histórica sintética com vínculos explícitos |
| v1/inspecoes.json | Inspeções conforme campos/enums canônicos, incluindo laudo inconclusivo |
| v1/intervencoes.json | Reparos/substituições/prevenção; mesmo trecho_id, sem sobrescrever cadastro |
| v1/sensores_acusticos.json | Inventário mock desativado, sem coordenadas, leitura ou última comunicação inventadas |

Materiais: ferro fundido, PVC, PEAD, ferro dúctil. Anos de instalação: 1960–2015;
mês 1–12, dia 1. Profundidade: 0,6–2,0 m em passos de 0,1 m. Índices ordenados
múltiplos de 10/13/9 omitem respectivamente material/instalação/profundidade.
Instalação desconhecida implica idade null. Idade usa aniversário da instalação;
não é recalculada conforme a data real do computador. Materiais conhecidos são
rotulados estimativa com hipótese sintética, nunca cadastro real.

Índices múltiplos de 7 com instalação conhecida recebem um evento entre 30 e
3650 dias antes da referência, inspeção na mesma data e intervenção de 4 horas.
Todos os eventos são posteriores à instalação e anteriores à referência.
Índices múltiplos de 20 recebem inventário acústico. Essas distribuições são
escolhas ilustrativas reversíveis; não são parâmetros operacionais calibrados.

`fonte=mock` aparece em todos os registros; versão/semente/referência são
metadados do conjunto no manifesto. `atualizado_em` define quando o registro
fica conhecido. `records_as_of` exclui registros posteriores ao instante de
consulta; atributos estáticos ficam conhecidos na referência. Não reconstrói
snapshots antigos nem recalcula idade passada. Importadores futuros precisam
preservar esse limite temporal e os hashes; não alimentar detectores com o
arquivo completo sem filtrar disponibilidade.

## Aceite e limites

Aceite: cobertura exclusiva dos IDs Pipe; reprodução byte a byte e hashes;
faixas e desconhecidos explícitos; cronologia e FKs consistentes; nenhum fato
futuro exposto pelo filtro; recusa de sobrescrita e de INP adulterado;
imutabilidade da referência e ausência de sinais acústicos/hidráulicos fictícios.

Não comprova treinamento/calibração F07, detecção F10, ausência de falhas nos
ativos sem eventos ou tempo sob observação. Não substitui resultados EPANET,
SCADA real ou validação de concessionária. Adaptadores F01 e importação destes
arquivos no PostgreSQL são tarefas posteriores; PND-011 permanece aberta.
