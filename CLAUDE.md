# AquaGraph — instruções de sessão

> ⏸ **Trabalho pausado em 2026-11-03, no M2 (passo 13/14, TUI-08 parcial e não commitada).**
> Comece pelo bloco **"⏸ PAUSA"** no topo do [PROJECT_STATE.md](PROJECT_STATE.md): ele diz exatamente
> onde parou e como continuar. Daqui em diante vale o **modo de esforço reduzido** (abaixo).

Antes de qualquer ação:

1. Leia o bloco "⏸ PAUSA" e a §1 do [PROJECT_STATE.md](PROJECT_STATE.md). O resto do arquivo é referência: consulte só o necessário.
2. Leia, em [docs/plano/05-marcos.md](docs/plano/05-marcos.md) §5.6, o marco atual e, em §5.4, a linha da tarefa
   (arquivos e critério "Pronto quando"). [PLANO_MESTRE.md](PLANO_MESTRE.md) dá a visão geral.
3. Siga as regras obrigatórias do [AGENTS.md](AGENTS.md).

Modo de esforço reduzido (pedido do usuário em 2026-11-03):

- Execute os passos direto na sessão, **sem workflows multiagentes**. Por passo, uma verificação: suíte verde + critério "Pronto quando".
- Atualizações curtas do `PROJECT_STATE.md`: o bloco PAUSA ou a §1, a linha do marco na §4 e uma §8 de 5–10 linhas.
- Corte de escopo (F09/M16, M15, F10/M13, revisões formais de marco) só com confirmação do usuário.

Regras desta execução:

- Trabalhe na branch `feature/mvp-aquagraph`. Nunca commite nem faça push na `main`.
- Cada passo concluído e verificado vira **um commit atômico**, com o ID da tarefa na mensagem.
- Atualize o `PROJECT_STATE.md` no mesmo commit de cada passo.
- Push da branch somente ao fim de cada marco verificado.
- Python: use o venv `C:\Users\lucas\.venvs\aquagraph` (3.12), não o `python` do PATH.
- Testes: a partir de `implement/`, rode `python -B -m unittest discover -s tests -v`
  (com `AQUAGRAPH_EXIGIR_PG=1` quando o passo toca o banco). A suíte completa leva de 6 a 10+ min.
  Rodar só os testes do passo (`-p "test_x.py"`) também vale, e a suíte completa roda antes do commit.
- PostgreSQL local: `powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools/postgres_dev.ps1 -Action Status|Start`
  (a partir de `implement/`). Ele não inicia sozinho depois de reiniciar o Windows.
