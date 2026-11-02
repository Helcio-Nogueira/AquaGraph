# Evidência da demonstração — M0

Demonstração do M0 (`docs/plano/05-marcos.md` §5.6, M0, "Demonstração"), executada em 2026-11-02 no
passo de fechamento FECHA-M0, na branch `feature/mvp-aquagraph` sobre `e606518`. Máquina de
desenvolvimento: Windows 11 (`Windows-11-10.0.26200-SP0`), Python 3.12.0. Comandos rodados no Git Bash a
partir de `implement/`. Os trechos abaixo são cópias literais das saídas (encurtadas com "…" onde
indicado); as saídas completas ficaram fora do repositório, no scratchpad da sessão.

Rótulo (AGENTS.md §2, regra 10): é uma demonstração de ambiente e de linha de base, não validação
operacional. O M0 não tem CA de produto como critério de saída.

## 1. `PY -B tools/verificar_ambiente.py` (venv de trabalho)

`PY` = `/c/Users/lucas/.venvs/aquagraph/Scripts/python.exe`.

```text
$ PYTHONIOENCODING=utf-8 $PY -B tools/verificar_ambiente.py
exit=0
{
  "ok": true,
  "python": {
    "versao": "3.12.0",
    "exigido": "3.12",
    "ok": true,
    "executavel": "C:\\Users\\lucas\\.venvs\\aquagraph\\Scripts\\python.exe"
  },
  "plataforma": "Windows-11-10.0.26200-SP0",
  …
  "imports": [
    {
      "modulo": "wntr",
      "ok": true,
      "versao": "1.5.0"
    },
    {
      "modulo": "streamlit",
      "ok": true,
      "versao": "1.66.1"
    }
  ],
  "site_packages_concorrentes": [],
  "divergencias": [],
  "nao_verificado": [
    "PostgreSQL acessível — a partir do M1 (TOP-04)",
    "migrações em head — a partir do M1 (TOP-05)"
  ]
}
```

Os 9 pins de `requirements.txt` (`wntr`, `numpy`, `pandas`, `scipy`, `networkx`, `matplotlib`, `six`,
`python-dateutil`, `streamlit`) aparecem com `"ok": true`. Com `--lock`: `"ok": true`, saída 0, 53 pins
conferidos (9 com origem `requirements` + 44 com origem `lock`), nenhum `"ok": false`, `"divergencias": []`.

## 2. Venv descartável em `%TEMP%` instalado só a partir do lock

Venv criado com o Python 3.12.0 base (`C:\Users\lucas\AppData\Local\Programs\Python\Python312`) em
`C:\Users\lucas\AppData\Local\Temp\aquagraph-m0-demo` (fora do OneDrive e do repositório) e apagado ao
fim da demonstração.

```text
== 2026-11-02T22:39:29Z criar venv
exit=0
Python 3.12.0
== pip install -r requirements-lock.txt
Collecting altair==6.3.0 (from -r requirements-lock.txt (line 5))
…
Successfully installed Jinja2-3.1.6 MarkupSafe-3.0.4 altair-6.3.0 anyio-4.16.0 attrs-26.1.0 certifi-2026.10.23 charset-normalizer-3.5.2 click-8.5.0 contourpy-1.4.0 cycler-0.12.1 fonttools-4.68.0 h11-0.16.0 idna-3.20 itsdangerous-2.2.0 jsonschema-4.26.0 jsonschema-specifications-2025.9.1 kiwisolver-1.5.1 matplotlib-3.11.2 narwhals-2.28.0 networkx-3.7 numpy-2.5.4 packaging-26.3 pandas-3.1.0 pillow-13.0.0 protobuf-7.36.2 pyarrow-26.0.0 pydeck-0.9.3 pyparsing-3.3.3 python-dateutil-4.0.0 python-multipart-0.0.33 referencing-0.37.0 requests-2.34.2 rpds-py-2026.9.1 scipy-1.18.1 six-1.17.0 starlette-1.10.0 streamlit-1.66.1 typing_extensions-4.16.0 tzdata-2026.6 urllib3-2.8.0 uvicorn-0.54.0 watchdog-6.0.0 websockets-17.4 wntr-1.5.0
exit=0
== pip check
No broken requirements found.
exit=0
== fim instalação 2026-11-02T22:42:40Z
== pip freeze x lock
pins no lock: 44; pacotes no freeze: 44
freeze = lock (diff vazio)
== import wntr
wntr 1.5.0 | streamlit 1.66.1
exit=0
== verificar_ambiente.py --lock (venv descartável)
exit=0
{
  "ok": true,
…
  "divergencias": [],
== suíte (venv descartável)
exit=0
----------------------------------------------------------------------
Ran 194 tests in 18.931s

OK
== matriz_ca --marco M0 (venv descartável; saída fora do repositório)
matriz_ca: relatório em C:/Users/lucas/AppData/Local/Temp/claude/…/scratchpad/M0-demo.md
matriz_ca: marco M0 aprovado (saída 0); alvos com teste aprovado: 11/63; testes anotados executados: 29; pulados: 0; alvos inválidos: 0
exit=0
```

Observações:
- O `pip` resolveu os índices no PyPI e usou as wheels do cache local do `pip` (88 linhas "Using cached",
  nenhum "Downloading"): a instalação parte só do lock, mas não prova o download de uma máquina sem cache.
- O venv descartável não tem o pytest (fora do lock, DEC-027 item 4): a suíte roda só com `unittest`.
- `import wntr` (com `six` e `streamlit`) foi feito com `-B -c` no Git Bash, onde as aspas são preservadas.

## 3. `PY -B tools/matriz_ca.py --marco M0` (venv de trabalho)

```text
$ PYTHONIOENCODING=utf-8 $PY -B tools/matriz_ca.py --marco M0 --saida reports/aceite/M0.md
matriz_ca: relatório em implement/reports/aceite/M0.md
matriz_ca: marco M0 aprovado (saída 0); alvos com teste aprovado: 11/63; testes anotados executados: 29; pulados: 0; alvos inválidos: 0
exit=0
```

Linha de base honesta: os 40 CAs de produto aparecem como "sem teste" (`CAs sem teste: 40 de 40`) e a
saída é 0, porque o M0 não tem CA de produto como critério de saída. Relatório completo:
[`../../aceite/M0.md`](../../aceite/M0.md).

## 4. Suíte completa (venv de trabalho)

```text
$ $PY -B -m unittest discover -s tests -v
…
----------------------------------------------------------------------
Ran 194 tests in 19.399s

OK
```

Contagem por módulo (linhas `ok` da saída `-v`): `test_data_store` 7, `test_hydraulic_preparation` 6,
`test_incerteza_cadastral` 3, `test_replay_clock` 6 (os 22 existentes antes do M0);
`test_verificar_ambiente` 8, `test_config` 31, `test_arquitetura` 26, `test_contrato_modelos` 21,
`test_domain_invariants` 61, `test_matriz_ca` 25 (172 novos no M0). Pulados: 0.

## 5. Não executado

- PostgreSQL e migrações no `verificar_ambiente.py`: declarados "não verificados" até o M1 (TOP-04/TOP-05).
- `AQUAGRAPH_EXIGIR_PG=1`: vale a partir do M1 (§5.5.3, item 1); o M0 não tem teste de banco.
- Capturas de tela: o M0 não tem interface.
