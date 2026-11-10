# Recuperação do ambiente Python — 2026-11-09

## Tarefas concluídas

Manutenção do ambiente local: restaurado Python 3.12.10 sem substituir dependências, código, modelos ou dados.

## Diagnóstico e procedimento

A `.venv/pyvenv.cfg` referenciava uma instalação removida em `%LOCALAPPDATA%/Programs/Python/Python312`. Os pacotes continuavam presentes. O cache padrão do uv também estava indisponível. Foi utilizado cache separado no workspace.

Comandos executados a partir da raiz:

```powershell
uv --cache-dir scratch/uv-cache python install 3.12.10 --install-dir scratch/python-runtime
Copy-Item .venv/pyvenv.cfg scratch/pyvenv-before-repair.cfg
& './scratch/python-runtime/cpython-3.12.10-windows-x86_64-none/python.exe' -m venv --upgrade .venv
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip check
```

O download exigiu acesso de rede fora do sandbox. A configuração anterior foi preservada; os pacotes não foram reinstalados. O interpretador base agora fica em `scratch/python-runtime/cpython-3.12.10-windows-x86_64-none`. **Não remover essa pasta enquanto esta `.venv` estiver em uso.** Ambos são locais e ignorados pelo Git.

## Critérios verificados e evidências

- Python 3.12.10 executável; Streamlit 1.67.0, WNTR 1.5.0, sklearn 1.9.1, NumPy 2.5.4 e pandas 3.1.0 importáveis.
- `pip check`: `No broken requirements found.`
- `pip freeze` comparado ao `requirements.txt`: nenhuma diferença.
- `python -B docs/auditoria-2026-11-09/run_isolated.py`: **118 testes aprovados em 89,785 s**; PostgreSQL descartável, sem escrita no banco do usuário. Log local: `scratch/python-repair-tests.txt`.
- Streamlit iniciado com acesso à configuração PostgreSQL local; `http://127.0.0.1:8501/_stcore/health` retornou `ok`.

## Execução da demonstração

Na pasta `implement`:

```powershell
$env:MPLCONFIGDIR=(Join-Path (Get-Location) '../scratch/matplotlib')
..\.venv\Scripts\python.exe -B -m streamlit run src/ui/app.py --server.headless=true --server.address=127.0.0.1 --server.port=8501 --browser.gatherUsageStats=false
```

O cache separado de Matplotlib evita o aviso de acesso negado ao cache padrão observado no sandbox. O servidor precisa ler a configuração local do PostgreSQL em `%LOCALAPPDATA%/AquaGraph`; dentro do sandbox restrito esse acesso foi negado, e a execução autorizada fora dele funcionou. Nenhuma credencial foi alterada ou registrada.

## Arquivos alterados

Arquivos locais ignorados: `.venv` (executáveis/configuração), `scratch/python-runtime`, `scratch/uv-cache`, `scratch/matplotlib`, backup e log acima. Documentos versionados: este relatório e `docs/pendencias.md`.

## Limitações e pendências

Servidor disponível para a verificação do usuário. Navegação visual não foi repetida nesta recuperação; o bloqueio anterior do Computer Use permanece sem diagnóstico adicional. Próximo passo: conferir a demonstração no navegador, conforme o roteiro da revisão preditiva.

## Mudanças de contrato ou decisões necessárias

Nenhuma. Stack, pins, artefatos do modelo e contratos preservados.
