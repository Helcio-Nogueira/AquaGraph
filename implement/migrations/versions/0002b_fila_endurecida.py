"""fila_endurecida — evento de registro por gatilho, CHECKs iguais às invariantes e RLS do pedido do Web App (REV-M2.a).

Revisão 0002b (revisa: 0002a), criada em 2026-11-03 por
`python -B -m alembic -c alembic.ini revision -m fila_endurecida --rev-id 0002b` e escrita à mão.

Fonte: revisão independente do M2, achados A2 e A3 (`C:\\Users\\lucas\\.aquagraph\\revisoes\\M2-achados.md`);
`docs/plano/02-arquitetura.md` §2.6.4 (privilégios: o Web App tem SELECT e INSERT em `analytical_tasks` e nada em
`analytical_task_events`) e §2.6.5 (append-only); `contracts/README.md` §5.4 (v2, sem mudança: os CHECKs só repetem
no banco as invariantes que `AnalyticalTask.__post_init__` já impunha); DEC-041; DEC-042.

- **A2 — evento de registro por gatilho.** `REVOKE INSERT ON analytical_task_events FROM aquagraph_app`: a 0002 dava
  ao login do Web App INSERT sem restrição no histórico append-only (forjava eventos de qualquer tarefa; um `seq`
  2147483647 fazia o `max(seq) + 1` estourar em todo claim). O evento de registro (`seq` 1, `de` NULL, `para` o
  estado, `em` = `criada_em`, `detalhe` "registrada (origem …)", o mesmo de `detalhe_do_evento`) passa a ser
  gravado pelo gatilho `AFTER INSERT` `analytical_tasks_evento_de_registro`, com a função
  `registrar_evento_de_registro()` do dono, `SECURITY DEFINER` e `search_path` fixo (o schema corrente e, por último,
  `pg_temp`). `TarefasPostgres.enqueue` deixa de gravar o evento; worker e ferramentas (`aquagraph_worker`,
  `aquagraph_prep`) continuam gravando os eventos das transições.
- **A3 — CHECKs iguais às invariantes.** `analytical_tasks_textos_nao_brancos`: `id` e `chave_idempotencia`, e os
  textos opcionais quando presentes, têm algum caractere fora do conjunto de espaços do `str.strip()` do Python
  (`ESPACOS`, conferido código a código pelo `test_pg_task_queue`); `analytical_tasks_parametros_sem_segredo`: nenhuma
  chave de `parametros`, em nenhum nível, casa com `CHAVES_SECRETAS` (`PADRAO_SEGREDO`: o mesmo padrão, com as
  variantes Unicode que o `re.IGNORECASE` do Python aceita — ſ, K, İ, ı —, porque o banco é `C`).
- **A3 — RLS em `analytical_tasks`.** Com a tabela sob RLS, cada papel tem a sua política: `aquagraph_worker` e
  `aquagraph_prep` operam sem filtro de linha (os GRANTs da 0002 continuam limitando os comandos); `aquagraph_app`
  lê tudo e só insere **o pedido que a UI registra** (`ReplayService.pedir`, DEC-042): `controle_replay`, origem
  `interface`, `pendente`, prioridade até 10, ID `tarefa-<uuid4 hex>`, parâmetros exatamente `replay_id`, `acao`
  (uma das 4 ações) e `solicitado_por`, chave `controle:{replay_id}:{acao}:{revision}` e nada de execução
  preenchido. A regra "só no modo operador" continua na aplicação (DEC-042; o banco não sabe do modo). O dono
  (migrações, testes) não é afetado (RLS sem `FORCE`). A fatia que der ao Web App outro pedido (ex.: `simulacao`,
  T05-10) amplia esta política numa revisão nova.

Regras (TOP-05; DEC-027, item 1; cap. 2 §2.6.6):
- escrita à mão, sem autogenerate: funções, gatilhos, restrições, políticas e grants por `op.execute` com SQL explícito;
- o SQL NÃO qualifica o schema (vem do search_path definido pelo migrations/env.py); o `search_path` da função usa
  `format('%I', current_schema())`, como os grants do schema;
- nenhuma tabela nem coluna nova: `src/persistence/postgres/tabelas.py` não muda;
- revisão aplicada nunca é editada: a correção é uma revisão nova. `downgrade` só serve ao desenvolvimento.
"""
from typing import Sequence, Union

from alembic import op


revision: str = '0002b'
down_revision: Union[str, Sequence[str], None] = '0002a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


ESPACOS = r"\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028-\u2029\u202f\u205f\u3000"
"""Os 29 caracteres de `str.isspace()` do Python (os que `str.strip()` remove), como classe de expressão regular."""
NAO_BRANCO = f"'[^{ESPACOS}]'"
"""Expressão regular (literal SQL) de um texto com algum caractere fora de `ESPACOS`: o `_texto` do domínio."""

PADRAO_SEGREDO = (r"[s\u017f]enha|pa[s\u017f][s\u017f]word|pa[s\u017f][s\u017f]wd|[s\u017f]ecret|[s\u017f]egredo|"
                  r"to[k\u212a]en|ap[i\u0130\u0131]_?[k\u212a]ey|credenc[i\u0130\u0131]a")
"""`CHAVES_SECRETAS` (`src/domain/tarefas.py`) com `flag "i"` no `like_regex`; as variantes ſ (U+017F), K (U+212A),
İ (U+0130) e ı (U+0131) são as que o `re.IGNORECASE` do Python aceita além do ASCII."""
CAMINHO_SEGREDO = ('strict $.** ? (@.type() == "object").keyvalue() '
                   f'? (@.key like_regex "{PADRAO_SEGREDO}" flag "i")')
"""SQL/JSON path: as chaves de todos os objetos de `parametros`, em qualquer nível, que parecem segredo."""

TEXTOS_OBRIGATORIOS = ("id", "chave_idempotencia")
TEXTOS_OPCIONAIS = ("janela_id", "executor_id", "rede_versao", "modelo_versao", "resultado_ref", "artefato_ref",
                    "erro_resumido", "log_ref")


def _textos_nao_brancos() -> str:
    condicoes = [f"{campo} ~ {NAO_BRANCO}" for campo in TEXTOS_OBRIGATORIOS]
    condicoes += [f"({campo} IS NULL OR {campo} ~ {NAO_BRANCO})" for campo in TEXTOS_OPCIONAIS]
    return ("ALTER TABLE analytical_tasks ADD CONSTRAINT analytical_tasks_textos_nao_brancos CHECK (\n      "
            + "\n      AND ".join(condicoes) + ")")


RESTRICOES = (
    _textos_nao_brancos(),
    f"""
    ALTER TABLE analytical_tasks ADD CONSTRAINT analytical_tasks_parametros_sem_segredo
      CHECK (NOT jsonb_path_exists(parametros, CAST('{CAMINHO_SEGREDO}' AS jsonpath)))""",
)

PREFIXO_CHAVE_CONTROLE = "('controle:' || (parametros ->> 'replay_id') || ':' || (parametros ->> 'acao') || ':')"
"""`controle:{replay_id}:{acao}:` — o prefixo de `chave_controle` (`src/services/replay_service.py`)."""

FUNCAO_EVENTO = """
    DO $do$
    BEGIN
      EXECUTE format($f$
        CREATE FUNCTION registrar_evento_de_registro() RETURNS trigger
        LANGUAGE plpgsql SECURITY DEFINER SET search_path = %I, pg_temp AS $corpo$
        BEGIN
          INSERT INTO analytical_task_events (tarefa_id, seq, de, para, em, executor_id, detalhe)
          VALUES (NEW.id, 1, NULL, NEW.estado, NEW.criada_em, NEW.executor_id,
                  'registrada (origem ' || NEW.origem || ')');
          RETURN NULL;
        END
        $corpo$$f$, current_schema());
    END $do$"""

GATILHO_EVENTO = (
    "REVOKE ALL ON FUNCTION registrar_evento_de_registro() FROM PUBLIC",
    "CREATE TRIGGER analytical_tasks_evento_de_registro AFTER INSERT ON analytical_tasks "
    "FOR EACH ROW EXECUTE FUNCTION registrar_evento_de_registro()",
)

POLITICAS = (
    "ALTER TABLE analytical_tasks ENABLE ROW LEVEL SECURITY",
    "CREATE POLICY worker_opera_a_fila ON analytical_tasks FOR ALL TO aquagraph_worker USING (true) WITH CHECK (true)",
    "CREATE POLICY prep_registra_na_fila ON analytical_tasks FOR ALL TO aquagraph_prep USING (true) WITH CHECK (true)",
    "CREATE POLICY app_le_a_fila ON analytical_tasks FOR SELECT TO aquagraph_app USING (true)",
    f"""
    CREATE POLICY app_pede_controle_replay ON analytical_tasks FOR INSERT TO aquagraph_app WITH CHECK (
      tipo = 'controle_replay' AND origem = 'interface' AND estado = 'pendente' AND prioridade <= 10
      AND id ~ '^tarefa-[0-9a-f]{{32}}$'
      AND parametros - CAST(ARRAY['replay_id', 'acao', 'solicitado_por'] AS text[]) = CAST('{{}}' AS jsonb)
      AND jsonb_typeof(parametros -> 'replay_id') = 'string'
      AND jsonb_typeof(parametros -> 'solicitado_por') = 'string'
      AND parametros ->> 'acao' IN ('iniciar', 'pausar', 'retomar', 'encerrar')
      AND starts_with(chave_idempotencia, {PREFIXO_CHAVE_CONTROLE})
      AND substr(chave_idempotencia, length({PREFIXO_CHAVE_CONTROLE}) + 1) ~ '^[0-9]+$'
      AND janela_id IS NULL AND executor_id IS NULL AND heartbeat_em IS NULL AND rede_versao IS NULL
      AND modelo_versao IS NULL AND resultado_ref IS NULL AND artefato_ref IS NULL AND erro_resumido IS NULL
      AND log_ref IS NULL AND limite_execucao_s IS NULL)""",
)

GRANTS = (
    "REVOKE INSERT ON analytical_task_events FROM aquagraph_app",
)


def upgrade() -> None:
    for comando in RESTRICOES + (FUNCAO_EVENTO,) + GATILHO_EVENTO + POLITICAS + GRANTS:
        op.execute(comando)


def downgrade() -> None:
    op.execute("GRANT INSERT ON analytical_task_events TO aquagraph_app")
    for politica in ("app_pede_controle_replay", "app_le_a_fila", "prep_registra_na_fila", "worker_opera_a_fila"):
        op.execute(f"DROP POLICY {politica} ON analytical_tasks")
    op.execute("ALTER TABLE analytical_tasks DISABLE ROW LEVEL SECURITY")
    op.execute("DROP TRIGGER analytical_tasks_evento_de_registro ON analytical_tasks")
    op.execute("DROP FUNCTION registrar_evento_de_registro()")
    for restricao in ("analytical_tasks_parametros_sem_segredo", "analytical_tasks_textos_nao_brancos"):
        op.execute(f"ALTER TABLE analytical_tasks DROP CONSTRAINT {restricao}")
