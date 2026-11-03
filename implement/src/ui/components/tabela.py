"""DF-02 (cap. 4 §4.2.9, §4.3.3 e §4.9): tabela genérica da UI — `st.dataframe` com todas as colunas em texto pt-BR.

`NumberColumn(format="%.2f")` usa ponto decimal (verificado no planejamento), então os números chegam já formatados
por `formatting.py` e cada coluna é `TextColumn`. A ordem das linhas é a do serviço (a tabela não reordena nem
reclassifica); a seleção é de uma linha e devolve a **chave** da linha (ex.: o ID canônico), nunca um índice. Sem
linhas, a tabela não aparece vazia: mostra o estado vazio do `TabelaVM` (cap. 4 §4.8). Nada de `ProgressColumn`
(sugere probabilidade, cap. 4 §4.4.4).

- `vm_tabela(colunas, linhas, chaves=…, vazio=…)` (pura): confere a forma (toda linha com todas as colunas, uma chave
  por linha, só texto) e devolve o `TabelaVM`;
- `tabela(vm, key=…, on_selecionar=…)`: desenha e devolve a chave selecionada (ou None).
"""

from collections.abc import Callable, Sequence

import pandas as pd
import streamlit as st

from src.ui.components import states
from src.ui.components.vm import EstadoVM, TabelaVM


def vm_tabela(colunas: Sequence[str], linhas: Sequence[Sequence[str]], *, chaves: Sequence[str] = (),
              vazio: EstadoVM | None = None) -> TabelaVM:
    """`TabelaVM` com a forma conferida: valores só texto (já formatados), chaves únicas, uma por linha."""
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
    return TabelaVM(colunas=colunas, linhas=linhas, chaves=chaves, vazio=vazio)


def tabela(vm: TabelaVM, *, key: str, on_selecionar: Callable[[str], None] | None = None) -> str | None:
    """Desenha a tabela (ou o estado vazio). Com `on_selecionar` e chaves, a seleção de uma linha devolve a chave."""
    if not vm.linhas:
        if vm.vazio is not None:
            states.estado(vm.vazio, key=key)
        return None
    quadro = pd.DataFrame(list(vm.linhas), columns=list(vm.colunas))
    configuracao = {coluna: st.column_config.TextColumn(coluna) for coluna in vm.colunas}
    selecionavel = on_selecionar is not None and bool(vm.chaves)
    evento = st.dataframe(quadro, key=key, hide_index=True, column_config=configuracao, width="stretch",
                          on_select="rerun" if selecionavel else "ignore",
                          selection_mode="single-row" if selecionavel else "multi-row")
    if not selecionavel:
        return None
    linhas = getattr(getattr(evento, "selection", None), "rows", None) or []
    if not linhas:
        return None
    chave = vm.chaves[linhas[0]]
    on_selecionar(chave)
    return chave
