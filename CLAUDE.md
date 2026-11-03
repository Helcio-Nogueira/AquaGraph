# AquaGraph — instruções de sessão

> **Estado (2026-11-03):** a demo visual completa está pronta (`implement/tools/demo.ps1`, perfil `demo`, DEC-054).
> O back-end está pausado no M2, passo 14. A ordem de retomada está no bloco do topo do [PROJECT_STATE.md](PROJECT_STATE.md):
> revisar o `8cc6eba` → REV-M2.b → FECHA-M2 → M3…, trocando a vitrine estática `src/ui/vitrine/` pelos serviços reais.

Antes de qualquer ação:

1. Leia o bloco do topo e a §1 do [PROJECT_STATE.md](PROJECT_STATE.md). O resto do arquivo é referência: consulte só o necessário.
2. Leia, em [docs/plano/05-marcos.md](docs/plano/05-marcos.md) §5.6, o marco atual e, em §5.4, a linha da tarefa
   (arquivos e critério "Pronto quando"). O [PLANO_MESTRE.md](PLANO_MESTRE.md) dá a visão geral.
3. Siga as regras obrigatórias do [AGENTS.md](AGENTS.md).

Modo de execução (decisão do usuário em 2026-11-03: effort xhigh, "mesmas métricas anteriores"):

- **Por passo:** um executor implementa, testa, atualiza o `PROJECT_STATE.md` e escreve a mensagem de commit. Em seguida, um **revisor adversarial independente** confere escopo, critério "Pronto quando", fidelidade ao plano, AGENTS.md e suíte. As correções vão até a aprovação, e então vem o commit atômico.
- **Nos marcos críticos** (M1, M2, M3, M8, M10, M12): revisão do diff do marco por lentes independentes antes do fechamento.
- **Push** ao fim de cada marco verificado.

Regras desta execução:

- Trabalhe na branch `feature/mvp-aquagraph`. Nunca commite nem faça push na `main`.
- Cada passo concluído e verificado vira **um commit atômico**, com o ID da tarefa na mensagem.
- Atualize o `PROJECT_STATE.md` no mesmo commit de cada passo.
- Python: use o venv `C:\Users\lucas\.venvs\aquagraph` (3.12), não o `python` do PATH.
- Testes: a partir de `implement/`, rode `python -B -m unittest discover -s tests -v`, com `AQUAGRAPH_EXIGIR_PG=1`
  quando o passo toca o banco. A suíte completa leva de 6 a 12 minutos.
- PostgreSQL local: `powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools/postgres_dev.ps1 -Action Status|Start`
  (a partir de `implement/`). Não inicia sozinho depois de reiniciar o Windows.
