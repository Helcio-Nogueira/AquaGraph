# Design — referência visual do AquaGraph

Registro exigido pela [DEC-052](../decisoes.md) (item 5), criado na TUI-02 (`docs/plano/05-marcos.md` §5.4.6).

## `frontend-reference.png`

| Campo | Valor |
|---|---|
| Arquivo | `docs/design/frontend-reference.png` (não é renomeado) |
| Formato real | **JPEG** (JFIF 1.01), apesar da extensão `.png` |
| Dimensões | 1705 × 933 px |
| Tamanho | 247.729 bytes |
| SHA-256 | `283951ff79f04b787643cd4007c1481ccde4540da9207affc8340d45eaab658c` |
| Natureza | **Inspiração não normativa**, só de layout e tema (DEC-052, item 1) |

Formato e dimensões conferidos na TUI-02 pelo cabeçalho do arquivo (marcador SOI `FF D8 FF` e segmento SOF0) e
pelo teste `test_referencia_visual_registrada_como_inspiracao_nao_normativa` (`implement/tests/test_ui_shell.py`).

## O que se mantém (DEC-052, item 2)

- Tema escuro azul-marinho com acento ciano: tokens em `implement/src/ui/components/theme.py`, espelhados em
  `theme.css` e em `implement/.streamlit/config.toml` (cap. 4 §4.2 e §4.3).
- Barra lateral com **dois itens**: "Monitoramento Operacional" e "Simulação e Testes" (DEC-015, DEC-051).
- Cartões com borda esquerda de severidade; mapa como protagonista, com painel de detalhes à direita; tooltip com
  linha de proveniência (a partir do M5).
- Fontes de dados num único popover "Fontes de dados" no rodapé de cada tela, com o texto da DEC-052; não se repetem
  na barra lateral nem na legenda do mapa.
- Cabeçalho com o instante simulado (na faixa de reprodução: `Dia N · HH:MM UTC`, DEC-035).
- Faixa do ciclo "Detecta → Localiza → Investiga → Prioriza → Aprende" (opcional; o ciclo fica nas abas da Tela 1).

## O que se descarta (DEC-052, item 3)

Cidade real e mapa-base OSM; "ao vivo"; métricas sem lastro (km, ligações, habitantes, 9 setores, "cobertura 68%",
"+4,8 p.p."); seca, enchentes e clima; qualquer probabilidade ("86%"); avatar e notificações; rosa-dos-ventos e
escala em km; botão "Iniciar Demo" para avaliadores; tagline não documentada. O `test_ui_shell` confere que as duas
telas não exibem esse conteúdo.

## Regras de qualidade (DEC-052, item 4)

Contraste de texto ≥ 4,5:1 (WCAG AA; pares de tokens no cap. 4 §4.2), severidade nunca só por cor (ícone + texto) e
nenhum número decorativo: "sem informação desnecessária" (checklist do cap. 4 §4.9).

## Onde está o sistema visual

- Especificação: [`docs/plano/04-visual-telas.md`](../plano/04-visual-telas.md) (tokens, componentes, telas, estados,
  textos canônicos e testes de UI).
- Implementação: `implement/src/ui/` (casca e faixa mínima desde a TUI-02) e `implement/.streamlit/config.toml`.
- Marca: `implement/src/ui/assets/aquagraph.svg` (gota com um grafo de três nós e o nome; fontes do sistema).
