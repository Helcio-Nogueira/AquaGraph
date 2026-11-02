# AquaGraph — Estado do Projeto

> **Leia este arquivo primeiro.** Ele diz exatamente onde o trabalho parou e qual
> é o próximo passo. É atualizado a cada passo concluído (cada passo = 1 commit).
> O plano completo está em [PLANO_MESTRE.md](PLANO_MESTRE.md) (em elaboração) e
> as regras obrigatórias em [AGENTS.md](AGENTS.md).

---

## 1. Onde estamos agora

| Campo | Valor |
|---|---|
| **Última atualização** | 2026-11-02 |
| **Branch de trabalho** | `feature/mvp-aquagraph` (base `main` @ `0e6d380`) |
| **Marco atual** | M0 — Planejamento e fundação |
| **Último passo concluído** | Leitura integral do repositório e verificação do ambiente (22 testes passando) |
| **Passo em andamento** | Elaboração do `PLANO_MESTRE.md`: decisões provisórias, arquitetura alvo, contrato v2, sistema visual e marcos |
| **Próximo passo exato** | Concluir e commitar o `PLANO_MESTRE.md`; depois atualizar a seção 4 deste arquivo com a tabela de marcos do plano |

---

## 2. Como retomar uma sessão

1. Abrir o repositório e conferir a branch (Git Bash):
   ```bash
   cd "/c/Users/lucas/OneDrive/Área de Trabalho/aquagraphvideo/AquaGraph"
   git checkout feature/mvp-aquagraph
   git status
   git log --oneline -5
   ```
2. Ler, nesta ordem: este arquivo → a seção do marco atual no `PLANO_MESTRE.md` → `AGENTS.md`.
3. Subir o PostgreSQL local (não inicia sozinho após reiniciar o Windows), conferir o
   ambiente e rodar a suíte (resultado esperado: todos os testes OK):
   ```bash
   cd implement
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools/postgres_dev.ps1 -Action Status
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools/postgres_dev.ps1 -Action Start   # se estiver parado
   /c/Users/lucas/.venvs/aquagraph/Scripts/python.exe -B -c "import wntr, streamlit; print(wntr.__version__, streamlit.__version__)"
   /c/Users/lucas/.venvs/aquagraph/Scripts/python.exe -B -m unittest discover -s tests -v
   ```
4. Executar o **próximo passo exato** da seção 1. Ao terminar cada passo: rodar os
   testes, atualizar este arquivo (seções 1, 4 e 7) e fazer **um commit**.

---

## 3. Ambiente de desenvolvimento verificado

| Item | Valor |
|---|---|
| Sistema | Windows 11, PowerShell 5.1 + Git Bash, 15,8 GB RAM, sem GPU dedicada |
| Python | 3.12.0 no venv **fora do OneDrive**: `C:\Users\lucas\.venvs\aquagraph` (o `python` do PATH é 3.13 e não deve ser usado) |
| Pacotes | wntr 1.5.0, networkx 3.7, numpy 2.5.4, pandas 3.1.0, scipy 1.18.1, matplotlib 3.11.2, six 1.17.0 (exigido pelo WNTR e não declarado por ele), streamlit 1.66.1 (com pydeck 0.9.3 e altair 6.3.0), pytest 9.2.0 (opcional) |
| Testes | unittest, a partir de `implement/`: `-B -m unittest discover -s tests -v` → `Ran 22 tests ... OK` (~12 s) |
| PostgreSQL | **17.11 instalado em 2026-11-02** via `implement/tools/setup_postgres_dev.ps1`: `127.0.0.1:55432`, banco `aquagraph_dev`, usuário `aquagraph_dev`, só loopback, sem serviço Windows; binários/dados/credenciais em `%LOCALAPPDATA%\AquaGraph\PostgreSQL-17.11-5` (fora do repo). SHA-256 do ZIP `80379b2c…f82f`, igual ao registrado em `implement/tools/POSTGRES-DEV.md`. Smoke test: passou. **Não inicia com o Windows**: ver passo 3 da seção 2. Não sobrescrever `implement/data/environment/postgres-dev-validation.json` (evidência do PO); evidência desta máquina vai em arquivo separado |
| Ollama / LLM | Ausente. F09 fica por último; instalar só com nova confirmação do usuário |
| Docker | Ausente |

Cuidados conhecidos:
- `core.autocrlf=true`: artefatos com SHA-256 em manifesto precisam de regra `-text` no `.gitattributes`.
- No PowerShell 5.1, `python -c "..."` perde aspas. Prefira scripts `.py` ou o Git Bash.
- `validate_net3.py` e `prepare_net3.py` só escrevem em um `--output` novo. Para verificações, use um diretório fora do repositório e nunca use `--acquire` sem necessidade.

---

## 4. Progresso por marco

> A tabela completa de marcos (M0..Mn) será preenchida a partir do `PLANO_MESTRE.md`.

| Marco | Objetivo | Estado |
|---|---|---|
| M0 | Planejamento e fundação | 🟡 em andamento |

Legenda: ⚪ não iniciado · 🟡 em andamento · ✅ concluído e verificado · ⛔ bloqueado

---

## 5. Decisões do usuário (2026-11-02)

1. As decisões reservadas ao PO (Helcio Nogueira) são adotadas como **provisórias**,
   com status "Provisória — aguarda ratificação do PO" em `docs/decisoes.md`, e
   implementadas de forma fácil de reverter.
2. PostgreSQL 17 dev autorizado nesta máquina.
3. F09 (assistente com Ollama + Nemotron 3 Nano 4B) por último; o núcleo funciona sem ele.
4. Commits atômicos na branch `feature/mvp-aquagraph`; push ao fim de cada marco
   verificado; nada na `main`. Deploy em VPS **não** autorizado (só preparar artefatos).
5. Visual agradável, limpo, sem informação desnecessária e funcional. A imagem
   `docs/design/frontend-reference.png` é inspiração, não requisito.

---

## 6. Bloqueios e pendências abertas

- Decisões provisórias aguardando ratificação do PO: a lista completa ficará no
  `PLANO_MESTRE.md` (capítulo de decisões) e em `docs/decisoes.md`.
- A documentação tem 45 conflitos verificados (IDs de CA duplicados, raiz de código
  `src/` × `implement/src`, setor único × Alpha/Beta, mapa sem CRS etc.). O
  tratamento de cada um está no plano.

---

## 7. Histórico de sessões

| Data | Sessão | O que foi feito | Commit |
|---|---|---|---|
| 2026-11-02 | 1 | Clone; branch `feature/mvp-aquagraph`; leitura integral do repositório (10 agentes); venv Python 3.12 criado e 22 testes verificados; decisões do usuário registradas; início do plano mestre | `078a34e` |
| 2026-11-02 | 1 | PostgreSQL 17.11 dev instalado e smoke test aprovado (sem alterar arquivos rastreados) | (este commit) |
