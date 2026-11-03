"""Fila persistente de tarefas: enfileirar, estado e listar (TOP-01; cap. 2 §2.2.4 e §2.5.6; CA-037).

Ferramenta do operador e das evidências, sobre o `TaskService` (`src/services/task_service.py`) e a fila no
PostgreSQL (`TarefasPostgres`, `src/persistence/postgres/tarefas.py`):

- `enfileirar --tipo T --chave K [--parametros JSON] [--prioridade N] [--janela J] [--rede-versao R]
  [--modelo-versao M]`: registra a tarefa (origem `interface`) **de forma idempotente**: a mesma chave devolve a
  tarefa já registrada, sem nenhum efeito (`"resultado": "existente"`). Os tipos do replay (`liberacao_replay`,
  `controle_replay`) são recusados aqui: o tick é registrado pelo agendador e os comandos, pelo `replay_ctl.py`
  ou pelo painel do operador (DEC-041, DEC-042).
- `estado ID`: a tarefa e os seus eventos (histórico append-only).
- `listar [--limite N]`: as tarefas mais recentes.

Conexão (sem senha no código; DEC-026, item 4): a `Configuracao` do processo (`implement/.env` e variáveis
`AQUAGRAPH_DB_*`), com `NullPool` e o papel `aquagraph_worker` (padrão quando `AQUAGRAPH_DB_PAPEL` não está
definido nem no ambiente nem no `.env`); usuário padrão `aquagraph_dev`, com a mesma regra. A senha vem do
`pgpass-processos.conf`. O schema precisa estar migrado até a `0002_tarefas_artefatos`.

Saída: 0 = feito; 1 = recusado (tarefa inexistente, parâmetros inválidos ou tipo reservado; nada foi gravado);
2 = uso, configuração, banco indisponível ou sem migração, ou outro erro do banco (`"resultado": "erro"` com o
tipo e o SQLSTATE, sem a mensagem do servidor). A última linha do stdout é sempre um JSON com o resultado.

Uso, a partir de implement/:
    <venv>\\Scripts\\python.exe -B tools\\tarefa.py enfileirar --tipo ingestao --chave ingestao:manual:1
    <venv>\\Scripts\\python.exe -B tools\\tarefa.py estado tarefa-<uuid>
    <venv>\\Scripts\\python.exe -B tools\\tarefa.py listar --limite 20
"""

import argparse
from collections.abc import Mapping, Sequence
import dataclasses
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.config import ARQUIVO_ENV_PADRAO, carregar_configuracao, ler_arquivo_env  # noqa: E402
from src.domain.tarefas import TIPOS_LEVES, TIPOS_TAREFA  # noqa: E402


USUARIO_PADRAO = "aquagraph_dev"
PAPEL_PADRAO = "aquagraph_worker"            # SELECT, INSERT, UPDATE em analytical_tasks (cap. 2 §2.6.4)
USUARIOS_PROIBIDOS = ("aquagraph_admin", "postgres")
APLICACAO = "aquagraph-tarefa"
ORIGEM = "interface"

SAIDA_OK, SAIDA_RECUSADA, SAIDA_ERRO = 0, 1, 2


def _relatar(resultado: dict, mensagem: str, *, erro: bool = False) -> None:
    print(mensagem, file=sys.stderr if erro else sys.stdout)
    print(json.dumps(resultado, ensure_ascii=False, default=str))


def definida_em(nome: str, variaveis: Mapping[str, str], arquivo_env: Path | None) -> bool:
    """`nome` tem valor não vazio no ambiente ou no `.env`; os padrões só entram quando nenhum o define."""
    if (variaveis.get(nome) or "").strip():
        return True
    arquivo = ARQUIVO_ENV_PADRAO if arquivo_env is None else Path(arquivo_env)
    return arquivo.is_file() and bool((ler_arquivo_env(arquivo).get(nome) or "").strip())


def _erro_do_banco(erro: BaseException) -> dict:
    """Tipo e SQLSTATE de um erro do banco, sem a mensagem do servidor (que pode citar dados)."""
    original = getattr(erro, "orig", None) or erro
    return {"tipo": type(original).__name__, "sqlstate": getattr(original, "sqlstate", None)}


def _tarefa_json(tarefa) -> dict:
    return {campo: (valor.isoformat() if isinstance(valor, datetime) else valor)
            for campo, valor in dataclasses.asdict(tarefa).items()}


def _analisar(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fila persistente de tarefas (TOP-01).")
    comandos = parser.add_subparsers(dest="comando", required=True)
    enfileirar = comandos.add_parser("enfileirar", help="registra uma tarefa (idempotente pela chave)")
    enfileirar.add_argument("--tipo", required=True, choices=[t for t in TIPOS_TAREFA if t not in TIPOS_LEVES])
    enfileirar.add_argument("--chave", required=True, help="chave de idempotência")
    enfileirar.add_argument("--parametros", default="{}", help="objeto JSON, sem segredos")
    enfileirar.add_argument("--prioridade", type=int, default=None)
    enfileirar.add_argument("--janela", default=None)
    enfileirar.add_argument("--rede-versao", default=None)
    enfileirar.add_argument("--modelo-versao", default=None)
    estado = comandos.add_parser("estado", help="a tarefa e os seus eventos")
    estado.add_argument("tarefa_id")
    listar = comandos.add_parser("listar", help="as tarefas mais recentes")
    listar.add_argument("--limite", type=int, default=20)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None, *, ambiente: Mapping[str, str] | None = None,
         arquivo_env: Path | None = None) -> int:
    args = _analisar(argv)
    variaveis = dict(os.environ if ambiente is None else ambiente)
    resultado: dict = {"resultado": "erro", "comando": args.comando}
    try:
        for nome, padrao in (("AQUAGRAPH_DB_USUARIO", USUARIO_PADRAO), ("AQUAGRAPH_DB_PAPEL", PAPEL_PADRAO)):
            if not definida_em(nome, variaveis, arquivo_env):
                variaveis[nome] = padrao
        config = carregar_configuracao(variaveis, arquivo_env)
    except ValueError as erro:
        _relatar(resultado, f"erro de configuração: {erro}", erro=True)
        return SAIDA_ERRO
    if config.persistencia != "postgres" or config.banco is None:
        _relatar(resultado, "erro: a fila persistente exige AQUAGRAPH_PERSISTENCIA=postgres", erro=True)
        return SAIDA_ERRO
    banco = dataclasses.replace(config.banco, sem_pool=True)
    if banco.usuario in USUARIOS_PROIBIDOS:
        _relatar(resultado, f"erro: {banco.usuario} é superusuário; a ferramenta usa {USUARIO_PADRAO} com o papel "
                            f"{PAPEL_PADRAO} (DEC-026, item 4)", erro=True)
        return SAIDA_ERRO
    resultado.update(banco=banco.nome, schema=banco.schema, usuario=banco.usuario, papel=banco.papel)

    parametros = None
    if args.comando == "enfileirar":
        try:
            parametros = json.loads(args.parametros)
        except json.JSONDecodeError as erro:
            resultado["resultado"] = "recusada"
            _relatar(resultado, f"recusada: --parametros não é JSON válido ({erro.msg})", erro=True)
            return SAIDA_RECUSADA

    import psycopg
    import sqlalchemy as sa

    from src.domain.tarefas import PRIORIDADE_PADRAO
    from src.persistence.postgres.engine import criar_engine, diagnosticar_conexao
    from src.persistence.postgres.tarefas import TarefasPostgres
    from src.services.task_service import TaskService

    motivo = diagnosticar_conexao(banco, aplicacao=APLICACAO)
    if motivo is not None:
        _relatar(resultado, f"erro: PostgreSQL indisponível ({banco.host}:{banco.porta}/{banco.nome}): {motivo}",
                 erro=True)
        return SAIDA_ERRO
    engine = criar_engine(banco, aplicacao=APLICACAO)
    try:
        with engine.connect() as conexao:
            migrado = conexao.execute(sa.text("SELECT to_regclass('analytical_tasks')")).scalar_one()
        if migrado is None:
            _relatar(resultado, f"erro: o schema {banco.schema} de {banco.nome} não tem a revisão 0002_tarefas_artefatos; "
                                "execute antes: PY -B -m alembic -c alembic.ini upgrade head", erro=True)
            return SAIDA_ERRO
        servico = TaskService(SimpleNamespace(tarefas=TarefasPostgres(engine)), lambda: datetime.now(timezone.utc),
                              limites_s=config.worker.limites_s, limite_tentativas=config.worker.tentativas)
        if args.comando == "enfileirar":
            try:
                tarefa, criada = servico.registrar(
                    args.tipo, ORIGEM, parametros, chave_idempotencia=args.chave,
                    prioridade=PRIORIDADE_PADRAO if args.prioridade is None else args.prioridade,
                    janela_id=args.janela, rede_versao=args.rede_versao, modelo_versao=args.modelo_versao)
            except ValueError as erro:
                resultado["resultado"] = "recusada"
                _relatar(resultado, f"recusada: {erro}", erro=True)
                return SAIDA_RECUSADA
            resultado.update(resultado="registrada" if criada else "existente",
                             tarefa=_tarefa_json(tarefa))
            _relatar(resultado, f"{resultado['resultado']}: {tarefa.id} ({tarefa.tipo}, {tarefa.estado}, "
                                f"chave {tarefa.chave_idempotencia})")
            return SAIDA_OK
        if args.comando == "estado":
            tarefa = servico.status(args.tarefa_id)
            if tarefa is None:
                resultado["resultado"] = "inexistente"
                _relatar(resultado, f"recusada: tarefa inexistente: {args.tarefa_id}", erro=True)
                return SAIDA_RECUSADA
            eventos = [_tarefa_json(evento) for evento in servico.eventos(tarefa.id)]
            resultado.update(resultado="ok", tarefa=_tarefa_json(tarefa), eventos=eventos)
            _relatar(resultado, f"{tarefa.id}: {tarefa.tipo} em {tarefa.estado} "
                                f"({tarefa.tentativas}/{tarefa.limite_tentativas} tentativas, {len(eventos)} eventos)")
            return SAIDA_OK
        try:
            tarefas = servico.recent(args.limite)
        except ValueError as erro:
            resultado["resultado"] = "recusada"
            _relatar(resultado, f"recusada: {erro}", erro=True)
            return SAIDA_RECUSADA
        resultado.update(resultado="ok", tarefas=[_tarefa_json(tarefa) for tarefa in tarefas])
        _relatar(resultado, "\n".join(f"{t.criada_em.isoformat()}  {t.estado:<26} {t.tipo:<20} {t.id}"
                                      for t in tarefas) or "nenhuma tarefa registrada")
        return SAIDA_OK
    except (sa.exc.DBAPIError, psycopg.Error) as erro:
        detalhe = _erro_do_banco(erro)
        resultado.update(banco_erro=detalhe)
        _relatar(resultado, f"erro do banco ({detalhe['tipo']}, SQLSTATE {detalhe['sqlstate']}) como "
                            f"{banco.usuario} com o papel {banco.papel}; nada foi gravado", erro=True)
        return SAIDA_ERRO
    finally:
        engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
