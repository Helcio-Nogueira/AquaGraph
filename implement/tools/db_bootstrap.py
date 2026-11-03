"""Bootstrap do PostgreSQL local em fases, com autocommit (TOP-05; DEC-026, item 5; cap. 2 §2.6.4 e §2.6.6).

Ferramenta de ADMINISTRAÇÃO: conecta como o superusuário local (`runtime.json: admin_user`) pelo
`pgpass.conf` do setup (`runtime.json: passfile`). Nenhum processo da aplicação nem os testes a executam
(DEC-026, item 4). Nunca imprime senhas: a libpq lê o arquivo de senhas; as mensagens são do catálogo
e do driver.

Fases (uma vez por cluster; idempotente):
  (a) no banco `postgres`, `migrations/bootstrap/00_papeis.sql`: papéis NOLOGIN `aquagraph_app`,
      `aquagraph_worker` e `aquagraph_prep` e `GRANT … TO aquagraph_dev WITH SET TRUE`, em blocos
      `DO … IF NOT EXISTS`;
  (b) consulta `pg_database` e, só se faltar, `CREATE DATABASE aquagraph_test OWNER aquagraph_dev`,
      emitido fora de transação (`CREATE DATABASE` não roda em bloco DO, função ou transação);
  (c) o schema `aquagraph` não é criado aqui: fica com o `migrations/env.py` do Alembic
      (`CREATE SCHEMA IF NOT EXISTS`), que roda como `aquagraph_dev`.

O estado é lido do catálogo antes e depois; a saída relata os objetos criados (a 2ª execução relata 0)
e termina com uma linha JSON. Saída 0 = estado esperado; 1 = divergência no catálogo (ex.: papel com
LOGIN, banco de teste com outro dono); 2 = instância ausente ou sem acesso.

Depois do bootstrap: `powershell -File tools\\postgres_dev.ps1 -Action PrepararAcessos` (login
`aquagraph_app_login` e `pgpass-processos.conf`, sem o superusuário).

Uso, a partir de implement/:
    <venv>\\Scripts\\python.exe -B tools\\db_bootstrap.py
"""

import argparse
import json
import os
from pathlib import Path
import re
import sys

import psycopg
from psycopg import sql


IMPLEMENT = Path(__file__).resolve().parents[1]
PAPEIS_SQL = IMPLEMENT / "migrations" / "bootstrap" / "00_papeis.sql"
PASTA_POSTGRES_DEV = Path("AquaGraph") / "PostgreSQL-17.11-5"      # igual a src/config.py (DEC-026)
PAPEIS = ("aquagraph_app", "aquagraph_worker", "aquagraph_prep")
DONO = "aquagraph_dev"                                              # fixado em 00_papeis.sql
BANCO_TESTE_PADRAO = "aquagraph_test"
IDENTIFICADOR = re.compile(r"[a-z_][a-z0-9_]{0,62}")
PREFIXO_AVISO = "aquagraph-bootstrap:"


def ler_runtime(pasta: Path) -> dict:
    """`runtime.json` da instância local (gravado pelo setup_postgres_dev.ps1)."""
    caminho = pasta / "runtime.json"
    if not caminho.is_file():
        raise FileNotFoundError(f"runtime.json ausente em {pasta}: execute setup_postgres_dev.ps1 primeiro")
    runtime = json.loads(caminho.read_text(encoding="utf-8-sig"))
    faltam = [chave for chave in ("host", "port", "user", "admin_user", "passfile") if not runtime.get(chave)]
    if faltam:
        raise ValueError(f"runtime.json sem {', '.join(faltam)}")
    if runtime["user"] != DONO:
        raise ValueError(f"runtime.json: usuário {runtime['user']!r}; 00_papeis.sql concede os papéis a {DONO!r}")
    return runtime


def ler_estado(conexao, banco_teste: str) -> dict:
    """Objetos do bootstrap presentes no catálogo e divergências (nunca altera nada)."""
    objetos: set[tuple[str, str]] = set()
    divergencias: list[str] = []
    linhas = conexao.execute(
        "SELECT rolname, rolcanlogin, rolsuper, rolcreatedb, rolcreaterole, rolreplication, rolbypassrls "
        "FROM pg_catalog.pg_roles WHERE rolname = ANY(%s)", (list(PAPEIS),)).fetchall()
    for nome, *atributos in linhas:
        if any(atributos):
            divergencias.append(f"papel {nome} existe com LOGIN ou privilégio de sistema; corrigir à mão")
        else:
            objetos.add(("papel", nome))
    membros = conexao.execute(
        "SELECT r.rolname FROM pg_catalog.pg_auth_members m "
        "JOIN pg_catalog.pg_roles r ON r.oid = m.roleid JOIN pg_catalog.pg_roles u ON u.oid = m.member "
        "WHERE u.rolname = %s AND r.rolname = ANY(%s) AND m.set_option", (DONO, list(PAPEIS))).fetchall()
    objetos.update(("membership", f"{nome}->{DONO}") for (nome,) in membros)
    banco = conexao.execute(
        "SELECT pg_catalog.pg_get_userbyid(datdba), pg_catalog.pg_encoding_to_char(encoding) "
        "FROM pg_catalog.pg_database WHERE datname = %s", (banco_teste,)).fetchone()
    if banco is not None:
        dono, codificacao = banco
        if dono != DONO or codificacao != "UTF8":
            divergencias.append(f"banco {banco_teste} com dono {dono} e codificação {codificacao}; "
                                f"esperado {DONO} e UTF8")
        else:
            objetos.add(("banco", banco_teste))
    return {"objetos": objetos, "divergencias": divergencias}


def objetos_criados(antes: set, depois: set) -> list[str]:
    """Objetos presentes depois e ausentes antes, como `tipo:nome`, em ordem estável."""
    return [f"{tipo}:{nome}" for tipo, nome in sorted(depois - antes)]


def esperados(banco_teste: str) -> set[tuple[str, str]]:
    return ({("papel", nome) for nome in PAPEIS} | {("membership", f"{nome}->{DONO}") for nome in PAPEIS}
            | {("banco", banco_teste)})


def executar(pasta: Path, banco_teste: str, saida=sys.stdout) -> int:
    if not IDENTIFICADOR.fullmatch(banco_teste):
        raise ValueError(f"nome de banco inválido: {banco_teste!r}")
    runtime = ler_runtime(pasta)
    avisos: list[str] = []

    def guardar_aviso(diagnostico):
        texto = diagnostico.message_primary or ""
        if texto.startswith(PREFIXO_AVISO):
            avisos.append(texto)

    with psycopg.connect(host=runtime["host"], port=int(runtime["port"]), dbname="postgres",
                         user=runtime["admin_user"], passfile=str(runtime["passfile"]), autocommit=True,
                         connect_timeout=5, application_name="aquagraph-db-bootstrap") as conexao:
        conexao.add_notice_handler(guardar_aviso)
        antes = ler_estado(conexao, banco_teste)

        # (a) papéis e membership, no banco postgres, em autocommit
        conexao.execute(PAPEIS_SQL.read_text(encoding="utf-8"))
        depois_a = ler_estado(conexao, banco_teste)
        criados_a = objetos_criados(antes["objetos"], depois_a["objetos"])
        print(f"fase a (banco postgres, {PAPEIS_SQL.name}): {len(criados_a)} objeto(s) criado(s)", file=saida)

        # (b) banco de teste, fora de transação (autocommit), só se ausente em pg_database
        existe = conexao.execute("SELECT 1 FROM pg_catalog.pg_database WHERE datname = %s",
                                 (banco_teste,)).fetchone() is not None
        if existe:
            print(f"fase b (CREATE DATABASE fora de transação): {banco_teste} já existe; nada criado", file=saida)
        else:
            conexao.execute(sql.SQL("CREATE DATABASE {} OWNER {} ENCODING 'UTF8'").format(
                sql.Identifier(banco_teste), sql.Identifier(DONO)))
            print(f"fase b (CREATE DATABASE fora de transação): {banco_teste} criado, dono {DONO}", file=saida)
        depois = ler_estado(conexao, banco_teste)

    print("fase c: schema a cargo do migrations/env.py (python -B -m alembic -c alembic.ini upgrade head, "
          f"como {DONO}); nada criado aqui", file=saida)
    for aviso in avisos:
        print(f"  {aviso}", file=saida)
    criados = objetos_criados(antes["objetos"], depois["objetos"])
    faltando = sorted(f"{tipo}:{nome}" for tipo, nome in esperados(banco_teste) - depois["objetos"])
    resumo = {"objetos_criados": len(criados), "criados": criados, "faltando": faltando,
              "divergencias": depois["divergencias"]}
    print(f"objetos criados: {len(criados)}", file=saida)
    print(json.dumps(resumo, ensure_ascii=False), file=saida)
    return 0 if not faltando and not depois["divergencias"] else 1


def principal(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--banco-teste", default=os.environ.get("AQUAGRAPH_TESTE_DB_NOME") or BANCO_TESTE_PADRAO,
                        help="banco de teste a criar (padrão: aquagraph_test)")
    args = parser.parse_args(argv)
    local = os.environ.get("LOCALAPPDATA")
    if not local:
        print("erro: LOCALAPPDATA não definido", file=sys.stderr)
        return 2
    try:
        return executar(Path(local) / PASTA_POSTGRES_DEV, args.banco_teste)
    except (FileNotFoundError, ValueError) as erro:
        print(f"erro: {erro}", file=sys.stderr)
        return 2
    except psycopg.Error as erro:
        print(f"erro do PostgreSQL ({type(erro).__name__}): {str(erro).strip()}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(principal())
