"""TUI-02 (cap. 4 §4.7; DEC-051, DEC-052): textos canônicos de UI — fonte única para as telas e os testes.

Versão mínima, só com os textos que a casca e a faixa mínima usam. A TUI-03 completa o módulo com a tabela inteira
do cap. 4 §4.7 (selos, ausências, CA-006…CA-011, severidades). Os testes importam estas constantes e nunca copiam
as strings. Os textos marcados (+) são os acréscimos do cap. 4 §4.7 incorporados à DEC-051; os marcados (TUI-02)
são provisórios da casca e saem quando a fatia que os substitui chegar.
"""

from types import MappingProxyType


# -- Telas e cabeçalhos (DEC-015, DEC-028, DEC-051) -------------------------------------------------------------

TELA_1 = "Monitoramento Operacional"
TELA_2 = "Simulação e Testes"
SETOR = "Net3 — setor demonstrativo"
CABECALHO_TELA_2 = "Ambiente de testes — resultados não alteram a Tela 1"          # (+) CA-020 §2

# -- Faixa de reprodução (SDD §5.1; DEC-017, DEC-035, DEC-041, DEC-042) -----------------------------------------

FAIXA_MODO = "Modo demonstração — telemetria simulada"
REPRODUCAO_NAO_INICIADA = "Reprodução não iniciada"
ESTADOS_REPRODUCAO = MappingProxyType({
    "pendente": REPRODUCAO_NAO_INICIADA,
    "executando": "Reprodução em andamento",
    "pausada": "Reprodução pausada",
    "concluida": "Reprodução concluída — sem reinício automático",
    "encerrada": "Reprodução encerrada pelo operador",
    "falhou": "Reprodução interrompida por falha",
})
"""Estado da reprodução (`EstadoReproducao.state`) → texto da faixa (DEC-051). Sem reprodução: `REPRODUCAO_NAO_INICIADA`."""

AMOSTRA = "Amostra {numero} de {total}"                                             # número = cursor + 1
INSTANTE = "Dia {dia} · {hora} UTC"                                                 # (+) DEC-035: Dia 1 = 2026-11-01
ROTULO_UTC = "UTC · data de demonstração"                                           # DEC-035
VELOCIDADE = "1 h simulada = 1 min (60×)"                                           # (+) DEC-017
VELOCIDADE_AJUSTADA = "1 h simulada = {segundos} s"                                 # (DF-01) perfil demo, outra velocidade
PROCESSAMENTO = MappingProxyType({
    "ativo": "Processamento: ativo",
    "indisponivel": "Processamento: indisponível",
})
MARCA_DIA = "D{dia}"

# -- Proveniência (DEC-033, DEC-051, DEC-052) --------------------------------------------------------------------

SELO_SIMULADO = "Simulado — Net3/WNTR"
PROVENIENCIA = "Proveniência"
DETALHE_VELOCIDADE = "Velocidade"
DETALHE_FUSO = "Fuso"
DETALHE_CENARIO = "Cenário"
DETALHE_PREPARACAO = "Preparação"
DETALHE_REPRODUCAO = "Reprodução"
DETALHE_INSTANTE = "Instante simulado (ISO 8601)"
FONTES_DE_DADOS = "Fontes de dados"
FONTES_TEXTO = ("Rede: Net3 (WNTR 1.5.0) · Resultados: simulados (EPANET 2.2) · "
                "Cadastro complementar: sintético · Telemetria: simulada (reprodução)")   # DEC-052, item 2

# -- Estados (cap. 4 §4.8; CA-042) -------------------------------------------------------------------------------

SEM_LEITURAS = "Sem leituras disponíveis"                                           # DEC-051 (estados vazios)
SEM_LEITURAS_DETALHE = "A reprodução ainda não liberou nenhuma amostra."            # (TUI-02)
FALHA_DADOS = "Falha ao obter os dados da reprodução."                              # (+) CA-042
FALHA_NAO_INDICA = "Isto não indica ausência de anomalia."                          # (+) CA-042
PROCESSAMENTO_INDISPONIVEL = "Processamento indisponível"                           # (+) cap. 2 §2.7.3
PROCESSAMENTO_INDISPONIVEL_DETALHE = ("Nenhum worker deu sinal recente: novas amostras só são liberadas quando o "
                                      "processamento voltar.")                       # (TUI-02)
TENTAR_NOVAMENTE = "Tentar Novamente"                                               # (+)

# -- Casca: placeholders honestos (TUI-02; saem com as fatias M5 e M10) -----------------------------------------

EXECUCAO_FORA_DE_IMPLEMENT = (
    "O AquaGraph roda a partir da pasta implement/: lá estão o tema (.streamlit/config.toml) e a configuração. "
    "Execute: cd implement; python -B -m streamlit run src/ui/app.py --server.address 127.0.0.1")
ENDERECO_FORA_DO_LOOPBACK = (
    "No perfil dev, o AquaGraph só escuta em 127.0.0.1. Endereço configurado: {endereco}. "
    "Use --server.address 127.0.0.1.")
LOGIN_WEB_APP_RECUSADO = (                                                           # (REV-M2.a)
    "A interface só lê o banco pelo login aquagraph_app_login, sem papel e sem acesso de dono. Esta sessão entrou "
    "como {usuario} (papel {papel}). Confira o PGPASSFILE e use tools/aquagraph_dev.ps1 -Componente app.")
TELA_1_EM_CONSTRUCAO = "Mapa e painéis em construção"
TELA_1_EM_CONSTRUCAO_DETALHE = ("Esta versão mostra a reprodução da Net3. O mapa da rede, os alertas e os detalhes "
                                "entram nas próximas entregas.")
TELA_2_EM_CONSTRUCAO = "Cenários e planejamento de sensores em construção"
TELA_2_EM_CONSTRUCAO_DETALHE = ("Nada é simulado nesta versão. Os cenários operacionais e o planejamento de sensores "
                                "entram nas próximas entregas.")
