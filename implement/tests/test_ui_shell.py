"""TUI-02 (cap. 4 §4.3, §4.6.1, §4.6.7 e §4.10.1; docs/plano/05-marcos.md §5.4.6; DEC-015, DEC-042, DEC-051, DEC-052):
casca da UI, tema e faixa mínima de reprodução.

Cobre o "Pronto quando" da TUI-02:
- duas páginas com os nomes da DEC-015 e nenhuma exceção (`AppTest`, perfil `memoria`);
- faixa mínima lida de `ReplayService.estado_operacional()`: estado, `Amostra k de N` e `Dia N · HH:MM UTC`, com a
  trilha liberada só até o cursor; estados vazio, indisponível (CA-042) e falha (CA-042); fim sinalizado (CA-051);
- reexecutar a página (e abrir uma sessão nova, o F5) não altera o cursor nem libera amostras, mesmo com o relógio
  além da próxima liberação: só o tick do worker avança (CA-019, parte da Tela 1);
- a interface só lê: nenhum controle da reprodução para avaliadores (DEC-042) e o serviço da UI não tem como comandar;
- `app.py` para com mensagem clara fora de `implement/` e, no perfil `dev`, fora do loopback;
- REV-M2.a, achado A1: no perfil `postgres`, o contexto do processo usa sempre o login `aquagraph_app_login`, sem
  papel, seja qual for o `AQUAGRAPH_DB_USUARIO`/`AQUAGRAPH_DB_PAPEL`; e a página para com `st.error` se a sessão do
  banco não for a desse login (`SessaoWebAppPostgresTests`, no `aquagraph_test`: falha com o dono e com `SET ROLE`);
- tema escuro: as 47 chaves do `config.toml` válidas no Streamlit fixado, cores = tokens, CSS sem `<` e só com
  seletores permitidos; nada do conteúdo descartado da imagem de referência (DEC-052).

A captura da faixa avançando no navegador depende da TUI-08 (passo seguinte do M2).

DF-01 (DEC-054; `CascaDemoUITests`): a mesma casca roda no perfil `demo`, sem PostgreSQL nem worker, com a faixa lida
do relógio de demonstração do processo (compartilhado entre sessões pelo `st.cache_resource`) e avançando com o tempo;
reexecutar e abrir sessão nova não avançam; a velocidade configurada aparece no popover.

DF-02 (achados B1–B5 da revisão do M2; DEC-042): a faixa numa linha (rótulo do modo na borda superior, trilha fina na
borda inferior, popover "Proveniência" dentro da linha, sem o selo repetido); marcador estático sem processamento
(B2); processamento indisponível como falha, com marcador de status próprio (B3); texto coerente da Tela 2 (B4);
documento em `pt-BR` (B5); painel "Controle da demonstração" só com `AQUAGRAPH_MODO_OPERADOR=1` no perfil `demo`,
sempre pelo serviço `ControleDemonstracao` (`ControleDemonstracaoUITests`).
"""

from datetime import datetime, timedelta, timezone
import html
import os
from pathlib import Path
import re
import struct
import tempfile
import tomllib
import unittest
from unittest import mock
import xml.etree.ElementTree as ET

from apoio import (
    SEM_ENV, CasoPostgres, CasoUI, IMPLEMENT, REPOSITORIO, contexto_demo, contexto_memoria, rastreia, sinal_do_worker,
)
from src.config import carregar_configuracao
from src.domain.replay import EstadoOperacionalDTO, EstadoReproducao
from src.services.replay_service import ReplayService
from src.ui import state
from src.ui.components import replay_bar, textos, theme


CONFIG_TOML = IMPLEMENT / ".streamlit" / "config.toml"
MARCA_SVG = IMPLEMENT / "src" / "ui" / "assets" / "aquagraph.svg"
README_DESIGN = REPOSITORIO / "docs" / "design" / "README.md"
IMAGEM_REFERENCIA = REPOSITORIO / "docs" / "design" / "frontend-reference.png"
PAGINA_TELA_2 = "pages/tela2_simulacao.py"
INICIO_SIMULADO = datetime(2026, 11, 1, tzinfo=timezone.utc)          # reference-v1 (DEC-035: Dia 1)

DESCARTADOS_DA_REFERENCIA = (                                          # DEC-052, item 3
    r"ribeir[aã]o", r"\bao vivo\b", r"iniciar demo", r"probabilidade", r"\bclima\b", r"\bseca\b", r"enchente",
    r"\bkm\b", r"habitantes", r"posi[cç][aã]o real", r"medi[cç][aã]o real", r"%",
)
SELETOR_PERMITIDO = re.compile(
    r'^(?::root|\.ag-[\w-]+(?:::?[\w-]+)?(?:\s+\.ag-[\w-]+)?|\.st-key-[\w-]+(?:\s+[a-z*]+)*'
    r'|\[class\*="st-key-ag-[\w-]*"\](?:\s+[a-z*]+)*|from|to|\d+%(?:,\d+%)*)$')


# --------------------------------------------------------------------------------------------------
# Auxiliares


def _textos_da_arvore(no, *, com_popover: bool = True) -> list[str]:
    """Textos visíveis do `AppTest` (markdown, legendas, títulos, rótulos e HTML sem tags), sem o `<style>`."""
    filhos = getattr(no, "children", None)
    if isinstance(filhos, dict):
        if not com_popover and getattr(no, "type", None) == "popover":
            return []
        saida = []
        for filho in filhos.values():
            saida.extend(_textos_da_arvore(filho, com_popover=com_popover))
        return saida
    corpo = getattr(getattr(no, "proto", None), "body", None)
    if getattr(no, "type", None) == "html" and isinstance(corpo, str):
        if corpo.lstrip().startswith("<style"):
            return []
        return [html.unescape(re.sub(r"<[^>]+>", " ", corpo))]
    textos_no = []
    for atributo in ("value", "label"):
        try:
            valor = getattr(no, atributo, None)
        except Exception:                                    # widgets sem estado no AppTest
            valor = None
        if isinstance(valor, str):
            textos_no.append(valor)
    return textos_no


def texto_visivel(at, *, com_popover: bool = True) -> str:
    return "\n".join(_textos_da_arvore(at._tree, com_popover=com_popover))


def html_da_faixa(at) -> str:
    """O HTML da faixa como a caixa `ag-faixa` o desenha (rótulo do modo, linha e trilha; sem o popover), concatenado
    na ordem — igual a `replay_bar.html_faixa(vm)`."""
    corpos = [elemento.proto.body for elemento in at.html if 'class="ag-replay"' in elemento.proto.body]
    if len(corpos) != 1:
        raise AssertionError(f"esperada uma faixa de reprodução, encontradas {len(corpos)}")
    caixa = bloco_com_chave(at._tree, replay_bar.CHAVE_FAIXA)

    def corpos_fora_do_popover(no):
        if getattr(no, "type", None) == "popover":
            return []
        if getattr(no, "type", None) == "html":
            return [no.proto.body]
        filhos = getattr(no, "children", None)
        return [corpo for filho in filhos.values() for corpo in corpos_fora_do_popover(filho)] \
            if isinstance(filhos, dict) else []

    return "".join(corpos_fora_do_popover(caixa))


def bloco_com_chave(no, chave: str):
    """O bloco (contêiner, popover…) da árvore do `AppTest` com a `key` dada, ou None."""
    if getattr(no, "key", None) == chave:
        return no
    filhos = getattr(no, "children", None)
    if isinstance(filhos, dict):
        for filho in filhos.values():
            achado = bloco_com_chave(filho, chave)
            if achado is not None:
                return achado
    return None


def popover_da_faixa(at):
    """O popover "Proveniência" **dentro** da caixa da faixa (`key="ag-faixa"`; achado B1), com o rótulo em `.label`."""
    faixa = bloco_com_chave(at._tree, replay_bar.CHAVE_FAIXA)
    if faixa is None:
        raise AssertionError("caixa da faixa (ag-faixa) ausente")
    popover = bloco_com_chave(faixa, replay_bar.CHAVE_PROVENIENCIA)
    if popover is None:
        raise AssertionError("popover Proveniência fora da caixa da faixa")
    popover.label = popover.proto.popover.label
    return popover


CONTROLES = ("checkbox", "toggle", "radio", "selectbox", "slider", "segmented_control", "button_group", "pills")
"""Tipos de widget de controle no `AppTest` (o `st.segmented_control` aparece como `button_group`)."""
CHAVES_DA_TELA_1 = frozenset({"ag_camada", "ag_sobreposicoes", "ag_busca"})
"""DF-03: os controles da Tela 1 no perfil demo (camada, sobreposições e busca) — nenhum controla a reprodução."""
ROTULOS_DA_TELA_1 = frozenset(textos.ACOES[chave] for chave in (
    "abrir_investigacao", "ver_no_mapa", "investigar_simulador", "registrar_campo"))
"""DF-03: a ação do banner da Tela 1 (abre o resumo da ocorrência) e as das abas do ciclo (DEC-054: ver no mapa,
investigar no simulador, registrar resultado de campo); nenhum botão controla a reprodução."""
ROTULOS_DE_CONTROLE = frozenset(textos.ACOES[chave] for chave in ("pausar", "retomar", "reiniciar"))


def sem_controle_da_reproducao(caso, at, *, area=None) -> None:
    """Nenhum controle da reprodução (DEC-042): só os botões e widgets da Tela 1 (DF-03), nenhum rótulo de controle."""
    area = at if area is None else area
    rotulos = {botao.label for botao in area.button}
    caso.assertLessEqual(rotulos, ROTULOS_DA_TELA_1)
    caso.assertFalse(rotulos & ROTULOS_DE_CONTROLE)
    for tipo in CONTROLES:
        caso.assertLessEqual({widget.key for widget in area.get(tipo)}, CHAVES_DA_TELA_1, tipo)
    caso.assertIsNone(bloco_com_chave(at._tree if area is at else area, replay_bar.CHAVE_CONTROLE))


def reproducao(state_: str = "executando", *, cursor: int = 24, total: int = 169,
               replay_id: str = "replay-teste") -> EstadoReproducao:
    instante = INICIO_SIMULADO + timedelta(hours=cursor) if cursor >= 0 else None
    return EstadoReproducao(
        replay_id=replay_id, preparation_id="net3-preparation-teste", scenario_id="net3-reference-v1",
        rede_versao="0" * 64, state=state_, cursor=cursor, sample_count=total,
        started_at=INICIO_SIMULADO if cursor >= 0 else None, last_real_at=None, revision=1, erro=None,
        instante_simulado_cursor=instante)


def estado_operacional(replay: EstadoReproducao | None, *, processamento: str = "ativo") -> EstadoOperacionalDTO:
    return EstadoOperacionalDTO(replay=replay, processamento=processamento,
                                segundos_sem_sinal=1.0 if processamento == "ativo" else None,
                                limite_sem_sinal_s=10.0, consultado_em=datetime.now(timezone.utc))


def chaves_toml(dados: dict, prefixo: str = "") -> list[str]:
    chaves = []
    for chave, valor in dados.items():
        if isinstance(valor, dict):
            chaves.extend(chaves_toml(valor, f"{prefixo}{chave}."))
        else:
            chaves.append(f"{prefixo}{chave}")
    return chaves


# --------------------------------------------------------------------------------------------------
# Tema: config.toml, CSS, tokens e marca (sem Streamlit em execução)


class TemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = tomllib.loads(CONFIG_TOML.read_text(encoding="utf-8"))
        cls.css = theme.ARQUIVO_CSS.read_text(encoding="utf-8")

    def test_config_toml_47_chaves_validas_no_streamlit_fixado(self):
        """O Streamlit só avisa no log quando acha chave inválida: as 47 chaves do cap. 4 §4.3.1 existem no 1.66.1."""
        from streamlit.config import get_config_options

        chaves = chaves_toml(self.config)
        self.assertEqual(len(chaves), 47)
        self.assertEqual([chave for chave in chaves if chave not in get_config_options()], [])

    def test_config_toml_tema_escuro_local_e_cores_iguais_aos_tokens(self):
        self.assertEqual(self.config["theme"]["base"], "dark")
        self.assertEqual(self.config["server"]["address"], "127.0.0.1")
        self.assertEqual(self.config["client"]["toolbarMode"], "viewer")
        self.assertEqual(self.config["client"]["showErrorDetails"], "none")
        self.assertIs(self.config["browser"]["gatherUsageStats"], False)
        for chave, token in theme.CONFIG_TEMA.items():
            valor = self.config
            for parte in chave.split("."):
                valor = valor[parte]
            self.assertEqual(valor.upper(), theme.TOKENS[token].upper(), chave)

    def test_css_variaveis_de_root_iguais_aos_tokens(self):
        raiz = re.search(r":root\{(.*?)\}", self.css, re.S).group(1)
        variaveis = dict(re.findall(r"(--ag-[\w-]+)\s*:\s*([^;]+);", raiz))
        for variavel, token in theme.VARIAVEIS_CSS.items():
            self.assertEqual(variaveis[variavel].strip().upper(), theme.TOKENS[token].upper(), variavel)

    def test_css_sem_sinal_menor_e_so_seletores_permitidos(self):
        """Cap. 4 §4.3.3, regras 2 e 3: um `<` (mesmo em comentário) anula o tema; nada de classes internas."""
        self.assertNotIn("<", self.css)
        sem_comentarios = re.sub(r"/\*.*?\*/", "", self.css, flags=re.S)
        self.assertNotRegex(sem_comentarios, r"data-testid|\.css-|\.st[A-Z]|\biframe\b")
        corpo = re.sub(r"@media[^{]*\{", "", sem_comentarios)
        corpo = re.sub(r"@keyframes\s+[\w-]+\s*\{", "", corpo)
        for bloco in re.findall(r"([^{}]+)\{[^{}]*\}", corpo):
            for seletor in bloco.split(","):
                seletor = seletor.strip()
                if seletor:
                    self.assertRegex(seletor, SELETOR_PERMITIDO, f"seletor fora da lista do cap. 4 §4.3.3: {seletor}")

    def test_marca_svg_local_sem_recurso_externo(self):
        texto = MARCA_SVG.read_text(encoding="utf-8")
        raiz = ET.fromstring(texto)
        self.assertTrue(raiz.tag.endswith("svg"))
        self.assertIn("AquaGraph", texto)
        self.assertNotRegex(texto, r"https?://(?!www\.w3\.org/2000/svg)|@import|<image|<script|href=")

    def test_referencia_visual_registrada_como_inspiracao_nao_normativa(self):
        """DEC-052, item 5: o README do design registra a DEC e o formato real (JPEG 1705×933), sem renomear."""
        dados = IMAGEM_REFERENCIA.read_bytes()
        self.assertEqual(dados[:3], b"\xff\xd8\xff")             # JPEG, apesar da extensão .png
        posicao, dimensoes = 2, None
        while posicao + 9 < len(dados):
            marcador, tamanho = dados[posicao + 1], struct.unpack(">H", dados[posicao + 2:posicao + 4])[0]
            if marcador in (0xC0, 0xC1, 0xC2):
                altura, largura = struct.unpack(">HH", dados[posicao + 5:posicao + 9])
                dimensoes = (largura, altura)
                break
            posicao += 2 + tamanho
        self.assertEqual(dimensoes, (1705, 933))
        readme = README_DESIGN.read_text(encoding="utf-8")
        for trecho in ("DEC-052", "JPEG", "1705", "933", "não normativa", "frontend-reference.png"):
            self.assertIn(trecho, readme)


# --------------------------------------------------------------------------------------------------
# View-model e HTML da faixa (funções puras)


class FaixaVmTests(unittest.TestCase):
    def test_faixa_vm_seis_estados_com_textos_canonicos(self):
        """DEC-051: os textos dos estados vêm de textos.py; sem reprodução, "Reprodução não iniciada"."""
        self.assertEqual(replay_bar.vm_reproducao(estado_operacional(None)).estado_rotulo,
                         textos.REPRODUCAO_NAO_INICIADA)
        for estado, rotulo in textos.ESTADOS_REPRODUCAO.items():
            cursor = -1 if estado == "pendente" else 24
            vm = replay_bar.vm_reproducao(estado_operacional(reproducao(estado, cursor=cursor)))
            self.assertEqual(vm.estado_rotulo, rotulo)
            self.assertIn(rotulo, replay_bar.html_faixa(vm))
        self.assertEqual(len(set(textos.ESTADOS_REPRODUCAO.values())), 6)

    def test_faixa_vm_cursor_24_mostra_amostra_25_dia_2_e_trilha_so_ate_o_cursor(self):
        vm = replay_bar.vm_reproducao(estado_operacional(reproducao(cursor=24)))
        self.assertEqual(vm.amostra_rotulo, "Amostra 25 de 169")
        self.assertEqual(vm.instante_rotulo, "Dia 2 · 00:00 UTC")
        self.assertAlmostEqual(vm.fracao_liberada, 24 / 168)
        self.assertEqual([rotulo for rotulo, _ in vm.marcas], [f"D{dia}" for dia in range(1, 9)])
        self.assertEqual([round(posicao, 4) for _, posicao in vm.marcas], [round(dia / 7, 4) for dia in range(8)])
        self.assertEqual(vm.selo.texto, textos.SELO_SIMULADO)
        self.assertIsNone(vm.estado_bloco)
        faixa = replay_bar.html_faixa(vm)
        self.assertIn('style="width:14.29%"', faixa)
        self.assertIn(textos.FAIXA_MODO, faixa)
        self.assertNotIn("replay-teste", faixa)               # IDs técnicos só no popover (cap. 4 §4.9)

    def test_faixa_html_numa_linha_com_modo_na_borda_e_trilha_fina_sem_selo_repetido(self):
        """Achado B1 (cap. 4 §4.6.2 e §4.6.7): uma linha de texto — o rótulo do modo (borda superior), uma única linha
        com estado, amostra, instante e processamento, e a trilha (borda inferior) só até o cursor; sem a cabeça da
        TUI-02, sem a linha D1–D8 (as divisas dos dias são marcas na trilha) e sem o selo, que já está dito no rótulo
        do modo e fica no popover "Proveniência"."""
        vm = replay_bar.vm_reproducao(estado_operacional(reproducao(cursor=47)))
        faixa = replay_bar.html_faixa(vm)
        self.assertEqual(faixa.count('class="ag-replay__modo"'), 1)
        self.assertEqual(faixa.count('class="ag-replay__linha"'), 1)
        self.assertEqual(faixa.count('class="ag-replay__trilha"'), 1)
        self.assertNotIn("ag-replay__cabeca", faixa)
        self.assertNotIn("ag-replay__marcas", faixa)
        self.assertNotIn(textos.SELO_SIMULADO, faixa)
        self.assertNotIn("ag-selo", faixa)
        linha = re.search(r'class="ag-replay__linha">(.*?)</div>', faixa).group(1)
        texto_linha = html.unescape(re.sub(r"<[^>]+>", " ", linha))
        for trecho in (textos.ESTADOS_REPRODUCAO["executando"], "Amostra 48 de 169", "Dia 2 · 23:00 UTC",
                       textos.PROCESSAMENTO["ativo"]):
            self.assertIn(trecho, texto_linha)
        self.assertEqual(re.findall(r'title="(D\d)"', faixa), [f"D{dia}" for dia in range(2, 8)])   # divisas internas
        self.assertNotRegex(re.sub(r'title="D\d"', "", faixa), r">D\d<")                         # sem texto D1…D8
        self.assertIn('style="width:27.98%"', faixa)                                               # 47/168, nunca além

    def test_faixa_vm_dia_2_23h_no_cursor_47(self):
        """Exemplo do cap. 4 §4.6.2: cursor 47 = "Amostra 48 de 169" · "Dia 2 · 23:00 UTC"."""
        vm = replay_bar.vm_reproducao(estado_operacional(reproducao(cursor=47)))
        self.assertEqual((vm.amostra_rotulo, vm.instante_rotulo), ("Amostra 48 de 169", "Dia 2 · 23:00 UTC"))

    def test_faixa_vm_antes_do_inicio_sem_amostra_sem_instante_e_sem_zero(self):
        for dto in (estado_operacional(None), estado_operacional(reproducao("pendente", cursor=-1))):
            vm = replay_bar.vm_reproducao(dto)
            self.assertEqual((vm.amostra_rotulo, vm.instante_rotulo), ("", ""))
            self.assertIsNone(vm.selo)
            self.assertEqual(vm.fracao_liberada, 0.0)
            self.assertEqual(vm.estado_bloco.titulo, textos.SEM_LEITURAS)
            self.assertNotRegex(replay_bar.html_faixa(vm), r"Amostra|\b0 de\b")

    @rastreia("CA-042", "TUI-02")
    def test_faixa_vm_processamento_indisponivel_vira_estado_de_falha_com_marcador_de_status(self):
        """Achados B2 e B3: worker sem sinal é **falha** (não espera), com marcador de status próprio — não a classe
        de qualidade do dado (`.ag-q`) — e, com a reprodução "em andamento", o marcador do estado fica estático."""
        vm = replay_bar.vm_reproducao(estado_operacional(reproducao(), processamento="indisponivel"))
        self.assertEqual(vm.processamento_rotulo, textos.PROCESSAMENTO["indisponivel"])
        self.assertEqual((vm.estado_bloco.tipo, vm.estado_bloco.titulo),
                         ("falha", textos.PROCESSAMENTO_INDISPONIVEL))
        faixa = replay_bar.html_faixa(vm)
        self.assertIn(textos.PROCESSAMENTO["indisponivel"], faixa)
        self.assertIn(f'<span class="ag-status ag-status--falha">{textos.PROCESSAMENTO["indisponivel"]}</span>', faixa)
        self.assertNotIn("ag-q", faixa)
        self.assertNotIn("ag-pulso", faixa)                                        # B2: nada pulsa sem processamento
        self.assertIn("ag-replay__parado", faixa)
        self.assertIn(textos.ESTADOS_REPRODUCAO["executando"], faixa)              # o texto canônico se mantém
        ativo = replay_bar.html_faixa(replay_bar.vm_reproducao(estado_operacional(reproducao())))
        self.assertIn("ag-pulso", ativo)
        self.assertNotIn("ag-status--falha", ativo)

    @rastreia("CA-051", "TUI-02")
    def test_faixa_vm_concluida_na_ultima_amostra_sem_pulso_e_trilha_cheia(self):
        vm = replay_bar.vm_reproducao(estado_operacional(reproducao("concluida", cursor=168)))
        self.assertEqual(vm.estado_rotulo, "Reprodução concluída — sem reinício automático")
        self.assertEqual((vm.amostra_rotulo, vm.fracao_liberada), ("Amostra 169 de 169", 1.0))
        self.assertNotIn("ag-pulso", replay_bar.html_faixa(vm))
        self.assertIn("ag-pulso", replay_bar.html_faixa(replay_bar.vm_reproducao(estado_operacional(reproducao()))))

    def test_faixa_html_escapa_texto_vindo_dos_dados(self):
        vm = replay_bar.vm_reproducao(estado_operacional(reproducao(replay_id="replay-<script>x</script>")))
        self.assertNotIn("<script>", replay_bar.html_faixa(vm))
        from src.ui.components import badges

        self.assertNotIn("<script>", badges.html_selo(vm.selo))

    def test_execucao_local_fora_de_implement_ou_fora_do_loopback_recusada(self):
        with tempfile.TemporaryDirectory(prefix="aquagraph-tui-02-") as pasta:
            self.assertEqual(state.problema_execucao_local(cwd=Path(pasta), endereco="127.0.0.1", perfil="dev"),
                             textos.EXECUCAO_FORA_DE_IMPLEMENT)
        self.assertIsNone(state.problema_execucao_local(cwd=IMPLEMENT, endereco="127.0.0.1", perfil="dev"))
        self.assertIsNone(state.problema_execucao_local(cwd=IMPLEMENT, endereco="", perfil="producao"))
        for endereco in ("", "0.0.0.0", None):
            self.assertIn("127.0.0.1", state.problema_execucao_local(cwd=IMPLEMENT, endereco=endereco, perfil="dev"))
            self.assertIsNotNone(state.problema_execucao_local(cwd=IMPLEMENT, endereco=endereco, perfil=None))


# --------------------------------------------------------------------------------------------------
# Casca no AppTest (perfil memoria, contexto injetado)


class CascaUITests(CasoUI):
    def rodar(self, contexto, *, pagina: str | None = None):
        at = self.app(contexto)
        at.run()
        if pagina is not None:
            at.switch_page(pagina).run()
        self.assertEqual(len(at.exception), 0, [excecao.value for excecao in at.exception])
        return at

    def test_casca_duas_paginas_com_nomes_da_dec_015_sem_excecao(self):
        contexto = contexto_memoria(cursor=24)
        at = self.rodar(contexto)
        paginas = sorted((info.get("page_name"), info.get("url_pathname")) for info in at._registered_pages.values())
        # a Tela 1 é a padrão: servida na raiz "/" (url_path "monitoramento" declarado no st.Page)
        self.assertEqual(paginas, sorted([(textos.TELA_1, ""), (textos.TELA_2, "simulacao")]))
        self.assertEqual([cabecalho.value for cabecalho in at.header], [textos.TELA_1])
        self.assertIn(textos.SETOR, [legenda.value for legenda in at.caption])
        self.assertIn(textos.FONTES_TEXTO, texto_visivel(at))
        at.switch_page(PAGINA_TELA_2).run()
        self.assertEqual(len(at.exception), 0)
        self.assertEqual([cabecalho.value for cabecalho in at.header], [textos.TELA_2])
        self.assertIn(textos.CABECALHO_TELA_2, texto_visivel(at))
        self.assertIn(textos.TELA_2_EM_CONSTRUCAO, texto_visivel(at))
        # B4: a Tela 2 não diz que "nada é simulado" logo abaixo de uma faixa de telemetria simulada
        self.assertIn(textos.TELA_2_EM_CONSTRUCAO_DETALHE, texto_visivel(at))
        self.assertNotRegex(texto_visivel(at).lower(), r"nada é simulado")

    def test_casca_faixa_minima_lida_do_estado_operacional(self):
        contexto = contexto_memoria(cursor=24)
        with mock.patch.object(ReplayService, "estado_operacional", autospec=True,
                               side_effect=ReplayService.estado_operacional) as consulta:
            at = self.rodar(contexto)
        self.assertGreaterEqual(consulta.call_count, 1)
        faixa = html_da_faixa(at)
        for trecho in (textos.FAIXA_MODO, "Reprodução em andamento", "Amostra 25 de 169", "Dia 2 · 00:00 UTC",
                       textos.PROCESSAMENTO["ativo"]):
            self.assertIn(trecho, faixa)
        esperado = replay_bar.vm_reproducao(state.leitura_replay(contexto).estado_operacional())
        self.assertEqual(faixa, replay_bar.html_faixa(esperado))
        corpo = texto_visivel(at, com_popover=False)
        self.assertNotIn(contexto.repos.replay_leitura.ativo().replay_id, corpo)   # IDs só no popover
        self.assertNotIn(textos.SELO_SIMULADO, corpo)                              # B1: o selo só no popover
        self.assertIn(contexto.repos.replay_leitura.ativo().replay_id, texto_visivel(at))
        self.assertIn(textos.SELO_SIMULADO, texto_visivel(at))
        self.assertEqual(popover_da_faixa(at).label, textos.PROVENIENCIA)           # B1: o popover dentro da faixa

    @rastreia("CA-019", "TUI-02")
    def test_casca_reexecutar_pagina_e_nova_sessao_nao_alteram_cursor(self):
        """DEC-015: atualizar o navegador não avança o relógio. Com o relógio 5 min além da próxima liberação, três
        reexecuções e duas sessões novas (F5) deixam o cursor, a `revision`, as liberações e a fila intactos; só o
        tick do worker avança, e a faixa acompanha."""
        contexto = contexto_memoria(cursor=24)
        replay_id = contexto.repos.replay_leitura.ativo().replay_id
        contexto.relogio.avancar(minutes=5)
        sinal_do_worker(contexto)
        antes = contexto.repos.replay.obter(replay_id)
        liberacoes = len(contexto.repos.replay.liberacoes(replay_id))
        comandos = {nome: mock.patch.object(ReplayService, nome, autospec=True,
                                            side_effect=AssertionError(f"a UI chamou {nome}"))
                    for nome in ("liberar", "aplicar_controle", "pedir", "registrar_liberacoes_devidas",
                                 "criar", "falhar")}
        espioes = {nome: patch.start() for nome, patch in comandos.items()}
        try:
            at = self.rodar(contexto)
            for _ in range(3):
                at.run()
                self.assertEqual(len(at.exception), 0)
            for _ in range(2):                                  # F5: sessão nova, mesmo processo
                self.rodar(contexto)
        finally:
            for patch in comandos.values():
                patch.stop()
        for nome, espiao in espioes.items():
            self.assertEqual(espiao.call_count, 0, nome)
        depois = contexto.repos.replay.obter(replay_id)
        self.assertEqual((depois.cursor, depois.revision), (antes.cursor, antes.revision))
        self.assertEqual(len(contexto.repos.replay.liberacoes(replay_id)), liberacoes)
        self.assertEqual(contexto.repos.tarefas.list_recent(), [])
        self.assertIn("Amostra 25 de 169", html_da_faixa(at))

        ReplayService(contexto.repos, relogio=contexto.relogio).liberar(replay_id)   # o tick do worker
        at.run()
        self.assertIn("Amostra 30 de 169", html_da_faixa(at))
        self.assertIn("Dia 2 · 05:00 UTC", html_da_faixa(at))

    def test_casca_ui_so_le_e_nao_tem_como_comandar_o_replay(self):
        """DEC-041/042: o serviço da UI é montado só com a leitura restrita ao cursor e os sinais de vida."""
        contexto = contexto_memoria(cursor=0)
        replay_id = contexto.repos.replay_leitura.ativo().replay_id
        leitura = state.leitura_replay(contexto)
        self.assertEqual(leitura.estado_operacional().cursor, 0)
        contexto.relogio.avancar(minutes=3)
        with self.assertLogs("aquagraph.replay", level="WARNING"), self.assertRaises((AttributeError, TypeError)):
            leitura.liberar(replay_id)                           # o tick conta como falha e não grava nada
        for comando in (lambda: leitura.aplicar_controle(replay_id, "pausar", solicitado_por="avaliador"),
                        lambda: leitura.pedir(replay_id, "pausar", solicitado_por="avaliador")):
            with self.assertRaises((AttributeError, TypeError)):
                comando()
        self.assertEqual(contexto.repos.replay.obter(replay_id).cursor, 0)
        self.assertEqual(contexto.repos.tarefas.list_recent(), [])

    def test_casca_avaliador_sem_nenhum_controle_da_reproducao(self):
        """DEC-042 (pendência da TOP-07): sem o modo operador, nenhuma das telas oferece botão ou controle."""
        contexto = contexto_memoria(cursor=24)
        for pagina in (None, PAGINA_TELA_2):
            at = self.rodar(contexto, pagina=pagina)
            self.assertEqual(list(at.button), [])
            for tipo in CONTROLES:
                self.assertEqual(len(at.get(tipo)), 0, tipo)
            self.assertNotRegex(texto_visivel(at), r"\b(Iniciar|Pausar|Retomar|Encerrar|Reiniciar)\b")

    def test_casca_sem_conteudo_descartado_da_referencia_visual(self):
        """DEC-052, item 3: nada de cidade, "ao vivo", probabilidade, clima, métricas sem lastro ou "Iniciar Demo"."""
        contexto = contexto_memoria(cursor=24)
        for pagina in (None, PAGINA_TELA_2):
            visivel = texto_visivel(self.rodar(contexto, pagina=pagina))
            for padrao in DESCARTADOS_DA_REFERENCIA:
                self.assertNotRegex(visivel.lower(), padrao)

    def test_casca_sem_reproducao_mostra_nao_iniciada_e_vazio_sem_zero(self):
        contexto = contexto_memoria()
        sinal_do_worker(contexto)
        at = self.rodar(contexto)
        faixa = html_da_faixa(at)
        self.assertIn(textos.REPRODUCAO_NAO_INICIADA, faixa)
        self.assertNotRegex(faixa, r"Amostra|Dia \d|\b0 de\b|ag-replay__trilha")
        self.assertIn(textos.SEM_LEITURAS, texto_visivel(at))
        self.assertNotIn(textos.SELO_SIMULADO, texto_visivel(at))

    @rastreia("CA-042", "TUI-02")
    def test_casca_worker_sem_sinal_mostra_processamento_indisponivel(self):
        contexto = contexto_memoria(cursor=24, worker_ativo=False)
        at = self.rodar(contexto)
        faixa = html_da_faixa(at)
        self.assertIn(textos.PROCESSAMENTO["indisponivel"], faixa)
        self.assertNotIn("ag-pulso", faixa)                                         # B2
        self.assertIn("ag-status--falha", faixa)                                    # B3
        visivel = texto_visivel(at)
        self.assertIn(textos.PROCESSAMENTO_INDISPONIVEL, visivel)
        self.assertIn(f":material/error: **{textos.PROCESSAMENTO_INDISPONIVEL}**", [m.value for m in at.markdown])
        self.assertNotIn("Normal", visivel)

    @rastreia("CA-042", "TUI-02")
    def test_casca_falha_na_consulta_vira_estado_de_falha_com_tentar_novamente(self):
        contexto = contexto_memoria(cursor=24)
        with mock.patch.object(ReplayService, "estado_operacional", autospec=True,
                               side_effect=RuntimeError("banco indisponível")), \
                self.assertLogs("aquagraph.ui", level="ERROR"):
            at = self.rodar(contexto)
        visivel = texto_visivel(at)
        self.assertIn(textos.FALHA_DADOS, visivel)
        self.assertIn(textos.FALHA_NAO_INDICA, visivel)
        self.assertNotIn(textos.SEM_LEITURAS, visivel)
        self.assertNotIn("banco indisponível", visivel)                    # sem detalhe técnico na tela
        self.assertEqual([botao.label for botao in at.button], [textos.TENTAR_NOVAMENTE])
        self.assertEqual([corpo for corpo in at.html if 'class="ag-replay"' in corpo.proto.body], [])
        at.button[0].click().run()                                         # de volta: a consulta funciona
        self.assertEqual(len(at.exception), 0)
        self.assertIn("Amostra 25 de 169", html_da_faixa(at))

    @rastreia("CA-051", "TUI-02")
    def test_casca_reproducao_concluida_sinalizada_sem_reinicio(self):
        contexto = contexto_memoria(cursor=168)
        self.assertEqual(contexto.repos.replay_leitura.ativo().state, "concluida")
        faixa = html_da_faixa(self.rodar(contexto))
        self.assertIn(textos.ESTADOS_REPRODUCAO["concluida"], faixa)
        self.assertIn("Amostra 169 de 169", faixa)
        self.assertIn("Dia 8 · 00:00 UTC", faixa)

    def test_casca_app_para_com_mensagem_fora_de_implement(self):
        contexto = contexto_memoria(cursor=24)
        anterior = os.getcwd()
        with tempfile.TemporaryDirectory(prefix="aquagraph-tui-02-") as pasta:
            os.chdir(pasta)
            try:
                at = self.app(contexto)
                at.run()
            finally:
                os.chdir(anterior)
        self.assertEqual(len(at.exception), 0)
        self.assertEqual([erro.value for erro in at.error], [textos.EXECUCAO_FORA_DE_IMPLEMENT])
        self.assertEqual(list(at.header), [])
        self.assertEqual([corpo for corpo in at.html if 'class="ag-replay"' in corpo.proto.body], [])

    def test_casca_perfil_dev_recusa_endereco_fora_do_loopback(self):
        from streamlit import config as config_streamlit

        contexto = contexto_memoria(cursor=24, ambiente={"AQUAGRAPH_PERFIL": "dev"})
        anterior = config_streamlit.get_option("server.address")
        try:
            config_streamlit.set_option("server.address", "0.0.0.0")
            at = self.app(contexto)
            at.run()
            self.assertEqual(len(at.exception), 0)
            self.assertEqual(len(at.error), 1)
            self.assertIn("0.0.0.0", at.error[0].value)
            self.assertEqual(list(at.header), [])
            config_streamlit.set_option("server.address", "127.0.0.1")
            at = self.rodar(contexto)
            self.assertEqual(list(at.error), [])
            self.assertEqual([cabecalho.value for cabecalho in at.header], [textos.TELA_1])
        finally:
            config_streamlit.set_option("server.address", anterior)


# --------------------------------------------------------------------------------------------------
# Perfil demo (DF-01; DEC-054)


class CascaDemoUITests(CasoUI):
    """A casca da TUI-02 no perfil `demo`: sem PostgreSQL nem worker, a faixa vem do relógio de demonstração."""

    def rodar(self, contexto, *, pagina: str | None = None):
        at = self.app(contexto)
        at.run()
        if pagina is not None:
            at.switch_page(pagina).run()
        self.assertEqual(len(at.exception), 0, [excecao.value for excecao in at.exception])
        return at

    def test_demo_casca_duas_paginas_sem_excecao_e_faixa_avancando_com_o_relogio(self):
        contexto = contexto_demo()
        at = self.rodar(contexto)
        self.assertEqual([cabecalho.value for cabecalho in at.header], [textos.TELA_1])
        faixa = html_da_faixa(at)
        for trecho in (textos.FAIXA_MODO, textos.ESTADOS_REPRODUCAO["executando"], "Amostra 1 de 169",
                       "Dia 1 · 00:00 UTC", textos.PROCESSAMENTO["ativo"]):
            self.assertIn(trecho, faixa)
        self.assertIn(textos.SELO_SIMULADO, texto_visivel(at))                    # no popover da faixa
        self.assertEqual(faixa, replay_bar.html_faixa(replay_bar.vm_reproducao(contexto.replay.estado_operacional())))
        self.assertIn(textos.VELOCIDADE, texto_visivel(at))                       # 60 s por amostra (padrão)
        contexto.relogio.avancar(minutes=47)
        at.run()
        self.assertIn("Amostra 48 de 169", html_da_faixa(at))
        self.assertIn("Dia 2 · 23:00 UTC", html_da_faixa(at))
        at.switch_page(PAGINA_TELA_2).run()
        self.assertEqual(len(at.exception), 0)
        self.assertEqual([cabecalho.value for cabecalho in at.header], [textos.TELA_2])
        self.assertIn("Amostra 48 de 169", html_da_faixa(at))

    @rastreia("CA-019")
    def test_demo_casca_reexecutar_e_sessao_nova_nao_avancam_a_reproducao(self):
        """DEC-015 no perfil demo: com o relógio parado, reexecutar a página e abrir sessões novas (F5) não mudam o
        cursor nem a `revision`; só o tempo real decorrido avança a faixa."""
        contexto = contexto_demo(cursor=5)
        contexto.relogio.avancar(seconds=30)
        antes = contexto.replay.estado_ativo()
        at = self.rodar(contexto)
        for _ in range(3):
            at.run()
            self.assertEqual(len(at.exception), 0)
        for _ in range(2):
            self.rodar(contexto)
        depois = contexto.replay.estado_ativo()
        self.assertEqual((depois.replay_id, depois.cursor, depois.revision),
                         (antes.replay_id, antes.cursor, antes.revision))
        self.assertIn("Amostra 6 de 169", html_da_faixa(at))
        contexto.relogio.avancar(seconds=30)
        at.run()
        self.assertIn("Amostra 7 de 169", html_da_faixa(at))

    def test_demo_casca_sem_controles_para_avaliador_e_sem_conteudo_descartado(self):
        """DEC-042: sem `AQUAGRAPH_MODO_OPERADOR=1`, nenhuma tela do perfil demo oferece controle (o painel
        "Controle da demonstração" é só do operador)."""
        contexto = contexto_demo(cursor=24)
        self.assertFalse(contexto.config.modo_operador)
        for pagina in (None, PAGINA_TELA_2):
            at = self.rodar(contexto, pagina=pagina)
            if pagina == PAGINA_TELA_2:                           # DF-06/DF-07: botões e campos da Tela 2, nenhum
                self.assertFalse({botao.label for botao in at.button} & ROTULOS_DE_CONTROLE)   # da reprodução
                self.assertIsNone(bloco_com_chave(at._tree, replay_bar.CHAVE_CONTROLE))
            else:
                sem_controle_da_reproducao(self, at)              # DF-03: só os controles do mapa e da busca
            visivel = texto_visivel(at)
            self.assertNotIn(textos.CONTROLE_DEMONSTRACAO, visivel)
            self.assertNotRegex(visivel, r"\b(Iniciar|Pausar|Retomar|Encerrar|Reiniciar)\b")
            for padrao in DESCARTADOS_DA_REFERENCIA:
                self.assertNotRegex(visivel.lower(), padrao)

    def test_demo_casca_velocidade_configurada_no_popover_da_faixa(self):
        """`AQUAGRAPH_DEMO_S_POR_AMOSTRA=5`: o popover mostra a velocidade real do relógio, nunca a padrão."""
        contexto = contexto_demo(ambiente={"AQUAGRAPH_DEMO_S_POR_AMOSTRA": "5"})
        at = self.rodar(contexto)
        visivel = texto_visivel(at)
        self.assertIn(textos.VELOCIDADE_AJUSTADA.format(segundos=5), visivel)
        self.assertNotIn(textos.VELOCIDADE, visivel)
        contexto.relogio.avancar(seconds=10)
        at.run()
        self.assertIn("Amostra 3 de 169", html_da_faixa(at))

    def test_demo_contexto_do_processo_compartilhado_entre_sessoes(self):
        """`AQUAGRAPH_PERSISTENCIA=demo` no ambiente do processo: o contexto (e o relógio da demonstração) é um só,
        guardado pelo `st.cache_resource`; a faixa usa o relógio da demo, não o `ReplayService` de leitura."""
        import streamlit as st

        config = carregar_configuracao({"AQUAGRAPH_PERFIL": "teste", "AQUAGRAPH_PERSISTENCIA": "demo",
                                        "AQUAGRAPH_DIR_DADOS": str(Path(tempfile.gettempdir()) / "aquagraph-testes")},
                                       SEM_ENV)
        try:
            with mock.patch.object(state, "carregar_configuracao", return_value=config):
                primeiro = state._contexto_do_processo()
                segundo = state._contexto_do_processo()
            self.assertIs(primeiro, segundo)
            self.assertIs(state.servico_reproducao(primeiro), primeiro.replay)
            self.assertEqual(primeiro.replay.estado_ativo().cursor, 0)
            self.assertIsInstance(state.servico_reproducao(contexto_memoria(cursor=0)), ReplayService)
        finally:
            st.cache_resource.clear()


class IdiomaDocumentoUITests(CasoUI):
    """Achado B5 (WCAG 3.1.1): o Streamlit 1.66.1 serve `<html lang="en">` sem opção de configuração; a casca ajusta
    `document.documentElement.lang` para `pt-BR` com um script constante (API pública `unsafe_allow_javascript`) num
    contêiner oculto que não ocupa espaço. A execução no navegador real é conferida por CDP nas capturas do MF."""

    def test_casca_documento_marcado_como_pt_br_por_script_constante_oculto(self):
        for contexto in (contexto_memoria(cursor=24), contexto_demo()):
            at = self.app(contexto)
            at.run()
            self.assertEqual(len(at.exception), 0)
            bloco = bloco_com_chave(at._tree, theme.CHAVE_IDIOMA)
            self.assertIsNotNone(bloco)
            corpos = [filho for filho in bloco.children.values() if getattr(filho, "type", None) == "html"]
            self.assertEqual(len(corpos), 1)
            self.assertEqual(corpos[0].proto.body, theme.SCRIPT_IDIOMA)
            self.assertTrue(corpos[0].proto.unsafe_allow_javascript)
            self.assertEqual(theme.SCRIPT_IDIOMA, '<script>document.documentElement.lang="pt-BR";</script>')
            scripts = [html_.proto.body for html_ in at.html if "<script" in html_.proto.body]
            self.assertEqual(scripts, [theme.SCRIPT_IDIOMA])                 # nenhum outro script na página
        css = theme.ARQUIVO_CSS.read_text(encoding="utf-8")
        self.assertIn(f".st-key-{theme.CHAVE_IDIOMA}{{display:none}}", css)


class ControleDemonstracaoUITests(CasoUI):
    """DEC-042 e DF-02: o painel "Controle da demonstração" (barra lateral) só existe com `AQUAGRAPH_MODO_OPERADOR=1`
    no perfil `demo`; pausa, retoma, reinicia e muda a velocidade **pelo serviço** `ControleDemonstracao` (espião), e
    a faixa acompanha. Sem o modo operador (avaliadores) ou fora do perfil demo, nenhum controle."""

    def rodar(self, contexto):
        at = self.app(contexto)
        at.run()
        self.assertEqual(len(at.exception), 0, [excecao.value for excecao in at.exception])
        return at

    def operador(self, **ambiente):
        return contexto_demo(cursor=3, ambiente={"AQUAGRAPH_MODO_OPERADOR": "1", **ambiente})

    def test_controle_painel_so_com_modo_operador_no_perfil_demo(self):
        at = self.rodar(self.operador())
        painel = bloco_com_chave(at.sidebar, replay_bar.CHAVE_CONTROLE)
        self.assertIsNotNone(painel)
        self.assertIn(textos.CONTROLE_DEMONSTRACAO, texto_visivel(at))
        self.assertEqual([botao.label for botao in at.sidebar.button],
                         [textos.ACOES["pausar"], textos.ACOES["reiniciar"]])
        sem_controle_da_reproducao(self, at, area=at.main)                     # nada de controle no corpo das telas
        self.assertIsNotNone(bloco_com_chave(at.sidebar, replay_bar.CHAVE_CONTROLE))
        velocidade = at.sidebar.selectbox[0]
        self.assertEqual((velocidade.key, velocidade.value, velocidade.label),
                         (replay_bar.CHAVE_VELOCIDADE, 60, textos.CONTROLE_VELOCIDADE))
        self.assertEqual(velocidade.options, ["60 s", "30 s", "10 s", "5 s", "1 s"])
        # avaliadores (sem o modo) e o modo operador fora do perfil demo (o painel postgres é da TUI-04): nada
        for contexto in (contexto_demo(cursor=3),
                         contexto_memoria(cursor=24, ambiente={"AQUAGRAPH_MODO_OPERADOR": "1"})):
            with self.subTest(persistencia=contexto.config.persistencia, operador=contexto.config.modo_operador):
                at = self.rodar(contexto)
                sem_controle_da_reproducao(self, at)
                self.assertNotIn(textos.CONTROLE_DEMONSTRACAO, texto_visivel(at))

    def test_controle_pausar_retomar_e_reiniciar_pelo_servico(self):
        from src.demo.relogio import RelogioDemonstracao

        contexto = self.operador()
        chamadas = []
        originais = {nome: getattr(RelogioDemonstracao, nome) for nome in ("pausar", "retomar", "reiniciar")}

        def espiao(nome):
            def chamar(servico, **argumentos):
                chamadas.append((nome, argumentos["solicitado_por"]))
                return originais[nome](servico, **argumentos)
            return chamar

        with mock.patch.multiple(RelogioDemonstracao, **{nome: espiao(nome) for nome in originais}):
            at = self.rodar(contexto)
            replay_id = contexto.replay.estado_ativo().replay_id
            at.sidebar.button[0].click().run()                                  # Pausar
            self.assertEqual(contexto.replay.estado_ativo().state, "pausada")
            self.assertIn(textos.ESTADOS_REPRODUCAO["pausada"], html_da_faixa(at))
            self.assertEqual([botao.label for botao in at.sidebar.button],
                             [textos.ACOES["retomar"], textos.ACOES["reiniciar"]])
            contexto.relogio.avancar(minutes=10)
            at.sidebar.button[0].click().run()                                  # Retomar: o tempo pausado não conta
            self.assertEqual((contexto.replay.estado_ativo().state, contexto.replay.estado_ativo().cursor),
                             ("executando", 3))
            contexto.relogio.avancar(minutes=2)
            at.run()
            self.assertIn("Amostra 6 de 169", html_da_faixa(at))
            at.sidebar.button[1].click().run()                                  # Reiniciar: nova reprodução
            novo = contexto.replay.estado_ativo()
            self.assertNotEqual(novo.replay_id, replay_id)
            self.assertEqual(novo.cursor, 0)
            self.assertIn("Amostra 1 de 169", html_da_faixa(at))
        self.assertEqual([nome for nome, _ in chamadas], ["pausar", "retomar", "reiniciar"])
        self.assertEqual({quem for _, quem in chamadas}, {state.OPERADOR_UI})
        self.assertEqual(len(at.exception), 0)

    def test_controle_velocidade_muda_pelo_servico_sem_salto_no_tempo(self):
        contexto = self.operador()
        at = self.rodar(contexto)
        antes = contexto.replay.estado_ativo()
        with mock.patch.object(type(contexto.replay), "ajustar_velocidade", autospec=True,
                               side_effect=type(contexto.replay).ajustar_velocidade) as espiao:
            at.sidebar.selectbox[0].set_value(5).run()
        self.assertEqual(len(at.exception), 0)
        self.assertEqual(espiao.call_count, 1)
        self.assertEqual(espiao.call_args.args[1:], (5,))
        self.assertEqual(contexto.replay.segundos_por_amostra, 5)
        depois = contexto.replay.estado_ativo()
        self.assertEqual((depois.replay_id, depois.cursor), (antes.replay_id, antes.cursor))
        self.assertIn(textos.VELOCIDADE_AJUSTADA.format(segundos=5), texto_visivel(at))   # popover da faixa
        contexto.relogio.avancar(seconds=5)
        at.run()
        self.assertIn("Amostra 5 de 169", html_da_faixa(at))
        self.assertEqual(at.sidebar.selectbox[0].value, 5)

    def test_controle_comando_fora_de_hora_recusado_sem_efeito(self):
        """O estado mudou entre o desenho e o clique: outra sessão pausou — o serviço recusa o segundo "Pausar", nada
        muda e a tela avisa; no fim da série, "Pausar" (desenhado antes) conclui e o aviso diz o estado real."""
        contexto = self.operador()
        at = self.rodar(contexto)
        pausada = contexto.replay.pausar(solicitado_por="outra sessão")         # o painel ainda mostra "Pausar"
        at.sidebar.button[0].click().run()
        self.assertEqual(len(at.exception), 0)
        self.assertEqual(contexto.replay.estado_ativo().revision, pausada.revision)
        self.assertIn(textos.CONTROLE_RECUSADO, [toast.value for toast in at.toast])
        self.assertEqual([botao.label for botao in at.sidebar.button],
                         [textos.ACOES["retomar"], textos.ACOES["reiniciar"]])

        contexto = self.operador()
        at = self.rodar(contexto)
        contexto.relogio.avancar(hours=3)                                       # 168 amostras: concluída
        at.sidebar.button[0].click().run()                                      # "Pausar" desenhado antes do fim
        self.assertEqual(len(at.exception), 0)
        self.assertEqual(contexto.replay.estado_ativo().state, "concluida")
        self.assertEqual([botao.label for botao in at.sidebar.button], [textos.ACOES["reiniciar"]])
        self.assertIn(textos.ESTADOS_REPRODUCAO["concluida"], [toast.value for toast in at.toast])


# --------------------------------------------------------------------------------------------------
# Login do Web App (REV-M2.a, achado A1)


def config_postgres(**variaveis):
    """Configuração do perfil `postgres` só destas variáveis (nunca `os.environ` nem o `implement/.env`), com o
    usuário e o papel do `.env.example` (o dono) como padrão."""
    return carregar_configuracao({"AQUAGRAPH_PERFIL": "teste", "AQUAGRAPH_PERSISTENCIA": "postgres",
                                  "AQUAGRAPH_DB_USUARIO": "aquagraph_dev",
                                  "AQUAGRAPH_DIR_DADOS": str(Path(tempfile.gettempdir()) / "aquagraph-testes"),
                                  **variaveis}, SEM_ENV)


class LoginWebAppTests(unittest.TestCase):
    def setUp(self):
        import streamlit as st

        st.cache_resource.clear()

    def test_login_contexto_do_processo_usa_o_login_do_web_app_sem_papel_qualquer_que_seja_o_ambiente(self):
        """O `.env` do `.env.example` traz `AQUAGRAPH_DB_USUARIO=aquagraph_dev` (o dono); o Web App não o usa."""
        for papel in (None, "aquagraph_worker"):
            with self.subTest(papel=papel):
                config = config_postgres(**({"AQUAGRAPH_DB_PAPEL": papel} if papel else {}))
                self.assertEqual((config.banco.usuario, config.banco.papel), ("aquagraph_dev", papel))
                forcada = state.configuracao_do_web_app(config)
                self.assertEqual((forcada.banco.usuario, forcada.banco.papel), (state.LOGIN_WEB_APP, None))
                with mock.patch.object(state, "carregar_configuracao", return_value=config):
                    contexto = state._contexto_do_processo()            # o engine não conecta ao nascer
                try:
                    self.assertEqual((contexto.config.banco.usuario, contexto.config.banco.papel),
                                     (state.LOGIN_WEB_APP, None))
                    self.assertEqual(contexto.repos.engine.url.username, state.LOGIN_WEB_APP)
                finally:
                    contexto.repos.fechar()
                    import streamlit as st

                    st.cache_resource.clear()
        memoria = contexto_memoria().config
        self.assertIs(state.configuracao_do_web_app(memoria), memoria)  # sem banco: nada a fixar

    def test_login_sessao_recusada_com_o_dono_com_papel_ou_com_outro_usuario(self):
        login = state.LOGIN_WEB_APP
        self.assertIsNone(state.problema_da_sessao(login, login, "none", False))
        for sessao in (("aquagraph_dev", "aquagraph_dev", "none", True), (login, "aquagraph_app", "aquagraph_app", False),
                       (login, login, "none", True), ("aquagraph_admin", "aquagraph_admin", "none", True)):
            with self.subTest(sessao=sessao):
                self.assertEqual(state.problema_da_sessao(*sessao),
                                 textos.LOGIN_WEB_APP_RECUSADO.format(usuario=sessao[0], papel=sessao[2]))
        self.assertIsNone(state.problema_sessao_web_app(contexto_memoria()))   # memória: não há sessão a conferir


class SessaoWebAppPostgresTests(CasoUI, CasoPostgres):
    """A página contra o `aquagraph_test` (schema temporário migrado): com a sessão do dono — como saía do `.env` do
    `.env.example` antes da correção — ou com `SET ROLE`, para com `st.error` antes da faixa; com o contexto do processo
    (login do Web App forçado), abre e lê as views. Classe com PostgreSQL apesar do nome do arquivo sem o prefixo
    `test_pg_` (`docs/testing.md` §2), como as do `test_scheduler.py` e do `test_worker.py`: verifica o `state.py`."""

    def config_do_schema(self, **variaveis):
        return config_postgres(AQUAGRAPH_DB_HOST=self.banco.host, AQUAGRAPH_DB_PORTA=str(self.banco.porta),
                               AQUAGRAPH_DB_NOME=self.banco.nome, AQUAGRAPH_DB_SCHEMA=self.schema,
                               PGPASSFILE=str(self.banco.pgpassfile), **variaveis)

    def contexto(self, config):
        from src.bootstrap import criar_contexto

        contexto = criar_contexto(config, aplicacao=state.APLICACAO)
        self.addCleanup(contexto.repos.fechar)
        return contexto

    def rodar(self, contexto):
        at = self.app(contexto)
        at.run()
        self.assertEqual(len(at.exception), 0, [excecao.value for excecao in at.exception])
        return at

    @rastreia("RNF-008", "TUI-02")
    def test_pg_sessao_do_dono_ou_com_papel_para_a_pagina_antes_da_faixa(self):
        casos = {
            "dono": (self.config_do_schema(), "aquagraph_dev", "none"),
            "login com SET ROLE": (self.config_do_schema(AQUAGRAPH_DB_USUARIO=state.LOGIN_WEB_APP,
                                                         AQUAGRAPH_DB_PAPEL="aquagraph_app"),
                                   state.LOGIN_WEB_APP, "aquagraph_app"),
        }
        for nome, (config, usuario, papel) in casos.items():
            with self.subTest(caso=nome):
                contexto = self.contexto(config)
                esperado = textos.LOGIN_WEB_APP_RECUSADO.format(usuario=usuario, papel=papel)
                self.assertEqual(state.problema_sessao_web_app(contexto), esperado)
                at = self.rodar(contexto)
                self.assertEqual([erro.value for erro in at.error], [esperado])
                self.assertEqual(list(at.header), [])
                self.assertEqual([corpo for corpo in at.html if 'class="ag-replay"' in corpo.proto.body], [])

    @rastreia("RNF-008", "TUI-02")
    def test_pg_contexto_do_processo_entra_como_o_login_do_web_app_e_abre_a_pagina(self):
        with mock.patch.object(state, "carregar_configuracao", return_value=self.config_do_schema(
                AQUAGRAPH_DB_PAPEL="aquagraph_worker")):
            contexto = state._contexto_do_processo()
        self.addCleanup(contexto.repos.fechar)
        self.assertIsNone(state.problema_sessao_web_app(contexto))
        with contexto.repos.engine.connect() as conexao:
            sessao = tuple(conexao.exec_driver_sql(state.CONSULTA_SESSAO).one())
        self.assertEqual(sessao, (state.LOGIN_WEB_APP, state.LOGIN_WEB_APP, "none", False))
        at = self.rodar(contexto)
        self.assertEqual(list(at.error), [])
        self.assertEqual([cabecalho.value for cabecalho in at.header], [textos.TELA_1])
        self.assertIn(textos.REPRODUCAO_NAO_INICIADA, html_da_faixa(at))       # leu as views pelo login


if __name__ == "__main__":
    unittest.main()
