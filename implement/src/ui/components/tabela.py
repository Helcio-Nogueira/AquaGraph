"""DF-02 (cap. 4 §4.2.9, §4.3.3 e §4.9): tabela genérica da UI — `st.dataframe` com todas as colunas em texto pt-BR.

`NumberColumn(format="%.2f")` usa ponto decimal (verificado no planejamento), então os números chegam já formatados
por `formatting.py` e cada coluna é `TextColumn`. A ordem das linhas é a do serviço (a tabela não reordena nem
reclassifica); a seleção é de uma linha e devolve a **chave** da linha (ex.: o ID canônico), nunca um índice. Sem
linhas, a tabela não aparece vazia: mostra o estado vazio do `TabelaVM` (cap. 4 §4.8). Nada de `ProgressColumn`
(sugere probabilidade, cap. 4 §4.4.4).

- `vm_tabela(colunas, linhas, chaves=…, vazio=…)` (pura): confere a forma (toda linha com todas as colunas, uma chave
  por linha, só texto) e devolve o `TabelaVM`;
- `tabela(vm, key=…, on_selecionar=…, selecionada=…)`: desenha e devolve a chave selecionada (ou None); a escolha do
  usuário chama `on_selecionar` uma vez, no callback (DF-03), e `selecionada` marca a linha da seleção vinda de fora.
"""

from collections.abc import Callable, Sequence

import pandas as pd
import streamlit as st

from src.ui.components import states
from src.ui.components.vm import EstadoVM, TabelaVM


def vm_tabela(colunas: Sequence[str], linhas: Sequence[Sequence[str]], *, chaves: Sequence[str] = (),
              vazio: EstadoVM | None = None, larguras: Sequence[int] = ()) -> TabelaVM:
    """`TabelaVM` com a forma conferida: valores só texto (já formatados), chaves únicas, uma por linha; `larguras`
    (DF-03): px de cada coluna, para que nada saia truncado (vazio = automático)."""
    colunas = tuple(colunas)
    if not colunas or len(set(colunas)) != len(colunas):
        raise ValueError("colunas devem ser não vazias e distintas")
    linhas = tuple(tuple(linha) for linha in linhas)
    for linha in linhas:
        if len(linha) != len(colunas) or not all(isinstance(valor, str) for valor in linha):
            raise ValueError("cada linha deve ter um texto por coluna (números já formatados em pt-BR)")
    chaves = tuple(chaves)
    if chaves and (len(chaves) != len(linhas) or len(set(chaves)) != len(chaves)):
        raise ValueError("chaves: uma por linha, sem repetição")
    larguras = tuple(larguras)
    if larguras and (len(larguras) != len(colunas) or any(type(px) is not int or px <= 0 for px in larguras)):
        raise ValueError("larguras: um inteiro positivo (px) por coluna")
    return TabelaVM(colunas=colunas, linhas=linhas, chaves=chaves, vazio=vazio, larguras=larguras)


def _linhas_selecionadas(estado) -> list[int]:
    selecao = estado.get("selection") if isinstance(estado, dict) else getattr(estado, "selection", None)
    linhas = selecao.get("rows") if isinstance(selecao, dict) else getattr(selecao, "rows", None)
    return list(linhas or [])


def tabela(vm: TabelaVM, *, key: str, on_selecionar: Callable[[str], None] | None = None,
           selecionada: str | None = None) -> str | None:
    """Desenha a tabela (ou o estado vazio). Com `on_selecionar` e chaves, escolher uma linha chama
    `on_selecionar(chave)` **uma vez**, no callback do Streamlit (antes da reexecução; DF-03 — antes, a cada execução
    com a linha marcada). `selecionada`: a linha marcada ao desenhar (seleção vinda de fora: mapa, busca), pela
    `selection_default` do `st.dataframe` — que só vale na primeira vez de cada `key`, então quem sincroniza troca a
    `key` junto com a seleção. Devolve a chave marcada (ou None)."""
    if not vm.linhas:
        if vm.vazio is not None:
            states.estado(vm.vazio, key=key)
        return None
    quadro = pd.DataFrame(list(vm.linhas), columns=list(vm.colunas))
    larguras = vm.larguras or (None,) * len(vm.colunas)
    configuracao = {coluna: st.column_config.TextColumn(coluna, width=largura)
                    for coluna, largura in zip(vm.colunas, larguras)}
    selecionavel = on_selecionar is not None and bool(vm.chaves)
    if not selecionavel:
        st.dataframe(quadro, key=key, hide_index=True, column_config=configuracao, width="stretch",
                     on_select="ignore")
        return None

    def _ao_selecionar() -> None:
        linhas = _linhas_selecionadas(st.session_state.get(key))
        if linhas and 0 <= linhas[0] < len(vm.chaves):
            on_selecionar(vm.chaves[linhas[0]])

    padrao = ({"selection": {"rows": [vm.chaves.index(selecionada)]}}
              if selecionada is not None and selecionada in vm.chaves else None)
    evento = st.dataframe(quadro, key=key, hide_index=True, column_config=configuracao, width="stretch",
                          on_select=_ao_selecionar, selection_mode="single-row", selection_default=padrao)
    linhas = _linhas_selecionadas(evento)
    return vm.chaves[linhas[0]] if linhas and 0 <= linhas[0] < len(vm.chaves) else None
