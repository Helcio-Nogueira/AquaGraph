"""Importa uma preparação hidráulica validada no PostgreSQL (TNET3-08; DEC-041, itens 5 e 6; cap. 2 §2.2.4).

1. `carregar_preparacao(--preparacao)` (`src/replay/preparacao.py`): status `passed`, SHA-256 de cada
   arquivo do manifesto, hash da rede, contagens e índices contíguos; `manifest_sha256` = SHA-256 dos
   bytes LF do manifesto, calculado em memória (nada é regravado).
2. `PreparacoesPostgres.importar` (`src/persistence/postgres/replay.py`): uma única transação com `COPY`;
   reimportação recusada sem nenhum efeito (append-only, CA-040).

Conexão (sem senha no código; DEC-026, item 4): a `Configuracao` do processo (`implement/.env` e variáveis
`AQUAGRAPH_DB_*`; `implement/.env.example`), com `NullPool` (ferramenta) e o papel `aquagraph_prep`
(`SET ROLE`; padrão quando `AQUAGRAPH_DB_PAPEL` não está definido). Usuário padrão: `aquagraph_dev`. A senha
vem do `pgpass-processos.conf`; o `pgpass.conf` do setup (superusuário) é recusado pelo engine.
O schema precisa estar migrado antes: `PY -B -m alembic -c alembic.ini upgrade head`.

Saída: 0 = importada; 1 = recusada (preparação inválida ou já registrada; nada foi gravado);
2 = uso, configuração ou banco indisponível/sem migração. A última linha é um JSON com o resultado.

Uso, a partir de implement/:
    <venv>\\Scripts\\python.exe -B tools\\importar_preparacao.py --preparacao data\\prepared\\net3\\reference-v1
"""

import argparse
from collections.abc import Mapping, Sequence
import dataclasses
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.config import carregar_configuracao  # noqa: E402
from src.replay.preparacao import PreparacaoInvalida, PreparacaoJaRegistrada, carregar_preparacao  # noqa: E402


USUARIO_PADRAO = "aquagraph_dev"
PAPEL_PADRAO = "aquagraph_prep"              # SELECT, INSERT nas hydraulic_* (cap. 2 §2.6.4)
USUARIOS_PROIBIDOS = ("aquagraph_admin", "postgres")   # superusuário: só ferramentas de administração
APLICACAO = "aquagraph-importar-preparacao"

SAIDA_IMPORTADA, SAIDA_RECUSADA, SAIDA_ERRO = 0, 1, 2


def _relatar(resultado: dict, mensagem: str, *, erro: bool = False) -> None:
    print(mensagem, file=sys.stderr if erro else sys.stdout)
    print(json.dumps(resultado, ensure_ascii=False))


def main(argv: Sequence[str] | None = None, *, ambiente: Mapping[str, str] | None = None,
         arquivo_env: Path | None = None) -> int:
    parser = argparse.ArgumentParser(description="Importa uma preparação hidráulica validada (TNET3-08).")
    parser.add_argument("--preparacao", type=Path, required=True,
                        help="diretório da preparação (ex.: data/prepared/net3/reference-v1)")
    args = parser.parse_args(argv)

    variaveis = dict(os.environ if ambiente is None else ambiente)
    if not (variaveis.get("AQUAGRAPH_DB_USUARIO") or "").strip():
        variaveis["AQUAGRAPH_DB_USUARIO"] = USUARIO_PADRAO
    if not (variaveis.get("AQUAGRAPH_DB_PAPEL") or "").strip():
        variaveis["AQUAGRAPH_DB_PAPEL"] = PAPEL_PADRAO
    resultado = {"resultado": "erro", "preparacao": str(args.preparacao)}
    try:
        config = carregar_configuracao(variaveis, arquivo_env)
    except ValueError as erro:
        _relatar(resultado, f"erro de configuração: {erro}", erro=True)
        return SAIDA_ERRO
    if config.persistencia != "postgres" or config.banco is None:
        _relatar(resultado, "erro: a importação exige AQUAGRAPH_PERSISTENCIA=postgres", erro=True)
        return SAIDA_ERRO
    banco = dataclasses.replace(config.banco, sem_pool=True)
    if banco.usuario in USUARIOS_PROIBIDOS:
        _relatar(resultado, f"erro: {banco.usuario} é superusuário; a importação usa {USUARIO_PADRAO} "
                            f"com o papel {PAPEL_PADRAO} (DEC-026, item 4)", erro=True)
        return SAIDA_ERRO
    resultado.update(banco=banco.nome, schema=banco.schema, usuario=banco.usuario, papel=banco.papel)

    try:
        preparacao = carregar_preparacao(args.preparacao)
    except PreparacaoInvalida as erro:
        resultado["resultado"] = "recusada"
        _relatar(resultado, f"recusada: preparação inválida: {erro}", erro=True)
        return SAIDA_RECUSADA
    resultado.update(id=preparacao.id, manifest_sha256=preparacao.manifest_sha256,
                     network_sha256=preparacao.network_sha256, contagens=preparacao.contagens)

    import sqlalchemy as sa

    from src.persistence.postgres.engine import criar_engine, diagnosticar_conexao
    from src.persistence.postgres.replay import PreparacoesPostgres

    motivo = diagnosticar_conexao(banco, aplicacao=APLICACAO)
    if motivo is not None:
        _relatar(resultado, f"erro: PostgreSQL indisponível ({banco.host}:{banco.porta}/{banco.nome}): {motivo}",
                 erro=True)
        return SAIDA_ERRO
    engine = criar_engine(banco, aplicacao=APLICACAO)
    try:
        with engine.connect() as conexao:
            migrado = conexao.execute(sa.text("SELECT to_regclass('hydraulic_preparations')")).scalar_one()
        if migrado is None:
            _relatar(resultado, f"erro: o schema {banco.schema} de {banco.nome} não tem a revisão 0001_replay_temporal; "
                                "execute antes: PY -B -m alembic -c alembic.ini upgrade head", erro=True)
            return SAIDA_ERRO
        try:
            PreparacoesPostgres(engine).importar(preparacao)
        except (PreparacaoJaRegistrada, PreparacaoInvalida) as erro:
            resultado["resultado"] = "recusada"
            _relatar(resultado, f"recusada: {erro}", erro=True)
            return SAIDA_RECUSADA
    finally:
        engine.dispose()

    resultado["resultado"] = "importada"
    contagens = preparacao.contagens
    _relatar(resultado, (
        f"importada: {preparacao.id} em {banco.nome}/{banco.schema} — manifest_sha256 {preparacao.manifest_sha256}, "
        f"network_sha256 {preparacao.network_sha256}, {contagens['samples']} amostras, "
        f"{contagens['node_rows']} linhas de nó, {contagens['link_rows']} de ligação, fonte {preparacao.source}"))
    return SAIDA_IMPORTADA


if __name__ == "__main__":
    sys.exit(main())
