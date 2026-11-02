# AquaGraph — instruções de sessão

Antes de qualquer ação:

1. Leia [PROJECT_STATE.md](PROJECT_STATE.md): onde o trabalho parou e o próximo passo exato.
2. Leia o [PLANO_MESTRE.md](PLANO_MESTRE.md) e, em [docs/plano/05-marcos.md](docs/plano/05-marcos.md) §5.6,
   o marco atual (cada passo = 1 commit; procedimento em §5.5.3; formato do estado em §5.11).
3. Siga as regras obrigatórias do [AGENTS.md](AGENTS.md).

Regras desta execução:

- Trabalhe na branch `feature/mvp-aquagraph`. Nunca commite nem faça push na `main`.
- Cada passo concluído e verificado vira **um commit atômico**, com o ID da tarefa na mensagem.
- Atualize o `PROJECT_STATE.md` no mesmo commit de cada passo.
- Push da branch somente ao fim de cada marco verificado.
- Python: use o venv `C:\Users\lucas\.venvs\aquagraph` (3.12), não o `python` do PATH.
- Testes: a partir de `implement/`, rode `python -B -m unittest discover -s tests -v`.
