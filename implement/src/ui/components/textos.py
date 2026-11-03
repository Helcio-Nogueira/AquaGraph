"""TUI-03 / DF-02 (cap. 4 §4.7, §4.8, §4.2.2–§4.2.4 e §4.2.9; DEC-051, DEC-052): textos canônicos de UI — fonte
única para as telas e os testes.

A tabela inteira do cap. 4 §4.7 (DEC-051 com os acréscimos (+) incorporados), mais os rótulos de apresentação que os
componentes usam: severidades (`alerta` → "Alto"), quádrupla de qualidade (RNF-003), tipos de alerta, tipos de
elemento, KPIs da F02, estados do cap. 4 §4.8 e o painel "Controle da demonstração" (DEC-042; DF-02).

Regras (DEC-051): pt-BR, vírgula decimal e unidade separada por espaço; inicial maiúscula em cada palavra só em
botões e selos. Os testes importam estas constantes e nunca copiam as strings. Marcas nos comentários: (+) acréscimo
do cap. 4 §4.7 incorporado à DEC-051; (TUI-02) e (DF-02) textos da casca e da fundação visual que não estão na
tabela (saem ou mudam com a fatia que os substituir). Os serviços não importam este módulo (cap. 2 §2.3.1): devolvem
dados (enums, valores, durações) e a UI escolhe o texto aqui.
"""

from types import MappingProxyType


# -- Telas e cabeçalhos (DEC-015, DEC-028, DEC-029, DEC-051) -----------------------------------------------------

TELA_1 = "Monitoramento Operacional"
TELA_2 = "Simulação e Testes"
SETOR = "Net3 — setor demonstrativo"
CABECALHO_TELA_2 = "Ambiente de testes — resultados não alteram a Tela 1"          # (+) CA-020 §2
ROTULO_MAPA = "Esquema da rede Net3 — sem localização geográfica"                  # DEC-029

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
INSTANTE_ANTERIOR = "{data} · {hora} UTC"                                           # (DF-03) antes do Dia 1: "30/10 · 09:00 UTC"
ROTULO_UTC = "UTC · data de demonstração"                                           # DEC-035
VELOCIDADE = "1 h simulada = 1 min (60×)"                                           # (+) DEC-017
VELOCIDADE_AJUSTADA = "1 h simulada = {segundos} s"                                 # (DF-01) perfil demo, outra velocidade
PROCESSAMENTO = MappingProxyType({
    "ativo": "Processamento: ativo",
    "indisponivel": "Processamento: indisponível",
})
MARCA_DIA = "D{dia}"
NOVA_AMOSTRA_FORMULARIO = "Nova amostra disponível — a tela será atualizada ao fechar o formulário"   # (+) §4.6.4
SEM_ATUALIZACAO = "Sem atualização há {minutos} min"                                # (+) só depois de 90 s

# -- Controle da demonstração (DEC-042; cap. 4 §4.6.7; DF-02: só com AQUAGRAPH_MODO_OPERADOR=1 no perfil demo) ----

CONTROLE_DEMONSTRACAO = "Controle da demonstração"
CONTROLE_ALCANCE = "Vale para todas as sessões abertas."                            # (DF-02)
CONTROLE_VELOCIDADE = "Velocidade (1 h simulada em)"                                # (DF-02)
CONTROLE_SEGUNDOS = "{segundos} s"                                                  # (DF-02) opção de velocidade
CONTROLE_RECUSADO = "A reprodução mudou de estado antes do comando; nada foi alterado."   # (DF-02)
CONTROLE_REINICIADA = "Nova reprodução iniciada na amostra 1"                      # (DF-02) st.toast
CONTROLE_VELOCIDADE_AJUSTADA = "Velocidade ajustada: 1 h simulada = {segundos} s"   # (DF-02) st.toast

# -- Proveniência, natureza e selos (DEC-033, DEC-047, DEC-049, DEC-051, DEC-052) ------------------------------

SELO_SIMULADO = "Simulado — Net3/WNTR"
SELO_MODELO = "Modelo Net3 — exemplo EPANET"                                        # atributos do .inp
CHIP_MODELO = "Modelo"
SELO_SINTETICO = "Sintético — dado demonstrativo"
SELO_ILUSTRATIVO = "Resultado Ilustrativo — Mock Demonstrativo"
SELO_F07 = "Modelo demonstrativo — histórico sintético, não validado em rede real"   # DEC-047
SELO_EXPERIMENTAL = "Experimental — eventos sintéticos"                             # DEC-049
SELO_NAO_CALIBRADO = "Não calibrado"                                                # (+) DEC-044, DEC-049
SELO_ESTIMADO = "Estimado"
SELOS = MappingProxyType({
    "simulado": SELO_SIMULADO,
    "modelo": SELO_MODELO,
    "sintetico": SELO_SINTETICO,
    "ilustrativo": SELO_ILUSTRATIVO,
    "experimental": SELO_EXPERIMENTAL,
    "estimado": SELO_ESTIMADO,
})
"""Tipo de selo (`SeloVM.tipo`) → texto canônico."""
EXPERIMENTAL = "Experimental"                                                       # (+)
COLUNA_PONTUACAO = "Pontuação (não calibrada)"                                      # (+) produto §6.4

PROVENIENCIA = "Proveniência"
DETALHE_VELOCIDADE = "Velocidade"
DETALHE_FUSO = "Fuso"
DETALHE_CENARIO = "Cenário"
DETALHE_PREPARACAO = "Preparação"
DETALHE_REPRODUCAO = "Reprodução"
DETALHE_INSTANTE = "Instante simulado (ISO 8601)"
DETALHE_CONJUNTO = "Conjunto"                                                       # (DF-02) popover de proveniência
DETALHE_GERADO_POR = "Gerado por"                                                   # (DF-02) gerador e semente
DETALHE_LOTE = "Lote"                                                               # (DF-02)
FONTES_DE_DADOS = "Fontes de dados"
FONTES_TEXTO = ("Rede: Net3 (WNTR 1.5.0) · Resultados: simulados (EPANET 2.2) · "
                "Cadastro complementar: sintético · Telemetria: simulada (reprodução)")   # DEC-052, item 2

# -- Severidade (cap. 4 §4.2.2; DEC-042) --------------------------------------------------------------------------

SEVERIDADES = MappingProxyType({                                                    # (+) SeveridadeUI → rótulo
    "critico": "Crítico",
    "alto": "Alto",
    "atencao": "Atenção",
    "normal": "Normal",
    "informativo": "Informativo",
})
"""Rótulo de cada nível da UI. O valor de contrato `alerta` aparece como "Alto" (evita "Alerta: alerta")."""
BANNER_UMA_SITUACAO = "1 situação exige atenção"                                    # DEC-042
BANNER_SITUACOES = "{n} situações exigem atenção"                                   # DEC-042 (n ≥ 2)
SEM_ALERTAS = "Sem alertas ativos na janela liberada (até {instante})."             # (+) CA-042

# -- Qualidade do dado: quádrupla e exceções (RNF-003; cap. 4 §4.2.4; DEC-034, DEC-036) ------------------------

ORIGENS_LEITURA = MappingProxyType({                                                # (DF-02) eixo A da leitura
    "medida": "Medida",
    "simulada": "Simulada",
    "estimada": "Estimada",
    "interpolada": "Interpolada",
    "default": "Valor padrão",
})
DISPONIBILIDADES = MappingProxyType({"disponivel": "Disponível", "indisponivel": "Indisponível"})
VALIDADES = MappingProxyType({
    "valida": "Válida",
    "suspeita": "Suspeita",
    "invalida": "Inválida",
    "nao_verificada": "Não verificada",
})
ATUALIDADES = MappingProxyType({"atual": "Atual", "desatualizada": "Desatualizada"})
DESATUALIZADA_HA = "Desatualizada há {duracao}"                                     # chip fantasma (CA-003)
SEPARADOR = " · "

# -- Ausências e valores do modelo (DEC-031, DEC-034, DEC-051; CA-002) -------------------------------------------

DESCONHECIDO = "Desconhecido"                                                       # origem explicitamente desconhecida
NAO_INFORMADO = "Não informado"                                                     # demais nulos cadastrais
NAO_SE_APLICA = "Não se aplica"                                                     # velocidade de bomba
PRESSAO_NEGATIVA_LEGENDA = "< 0 mca · valor do modelo preservado"                   # legenda do mapa
PRESSAO_NEGATIVA_VALOR = "{valor} mca (abaixo de zero; valor do modelo preservado)" # DEC-034
SENTIDOS = MappingProxyType({                                                       # (+) DEC-034
    "montante_para_jusante": "sentido montante→jusante",
    "jusante_para_montante": "sentido jusante→montante",
})
FECHAR_TUBULACAO = "Fechar tubulação (equivale a fechar registro)"                  # DEC-031
TRACO = "{valor} % de água do {fonte}"                                              # §4.2.9 (TRACE, 0 casas)
EPANET = "EPANET {id}"                                                              # DEC-030

ATRIBUTOS = MappingProxyType({                                                      # (DF-02) atributo → rótulo
    "diametro_mm": "Diâmetro",
    "extensao_m": "Extensão",
    "rugosidade": "Rugosidade",
    "estado_inicial": "Estado inicial",
    "material": "Material",
    "ano_instalacao": "Ano de instalação",
    "profundidade_m": "Profundidade",
    "elevacao_m": "Cota",
    "diametro_cadastral_mm": "Diâmetro no cadastro",                                # (DF-03) conflito FX-16
    "carga_reservatorio_m": "Carga do reservatório",                                # (DF-03)
    "nivel_inicial_m": "Nível inicial",                                             # (DF-03) tanque
    "nivel_min_m": "Nível mínimo",
    "nivel_max_m": "Nível máximo",
    "diametro_m": "Diâmetro do tanque",
})
VALORES_ATRIBUTO = MappingProxyType({                                               # (DF-03) códigos → rótulo
    "material": MappingProxyType({
        "aco": "Aço", "ferro_fundido": "Ferro fundido", "ferro_ductil": "Ferro dúctil",
        "cimento_amianto": "Cimento-amianto", "pvc": "PVC", "pead": "PEAD",
    }),
    "estado_inicial": MappingProxyType({
        "aberto": "Aberto", "fechado": "Fechado", "ligada": "Ligada", "desligada": "Desligada",
    }),
})
"""Valores codificados de atributos (cap. 3 §3.3.5) → texto; código desconhecido aparece como veio."""
ELEMENTOS = MappingProxyType({                                                      # (DF-02) tipo → nome
    "junção": "Nó",
    "no": "Nó",
    "tanque": "Tanque",
    "reservatório": "Reservatório",
    "tubulacao": "Tubulação",
    "trecho": "Tubulação",
    "bomba": "Bomba",
    "valvula": "Válvula",
    "sensor": "Sensor",
    "ocorrencia": "Ocorrência",
    "reproducao": "Reprodução",
    "deteccao": "Detecção",
})

# -- Alertas e KPIs da Tela 1 (F02; cap. 3 §3.3.16-B; cap. 4 §4.6.2 e §4.6.3) -------------------------------------

ALERTAS = MappingProxyType({                                                        # (DF-02) Alerta.tipo → rótulo
    "sensor_sem_comunicacao": "Sem comunicação",
    "sensor_intermitente": "Comunicação intermitente",
    "leitura_desatualizada": "Leitura desatualizada",
    "leitura_suspeita": "Leitura suspeita",
    "leitura_invalida": "Leitura inválida",
    "ocorrencia_aberta": "Ocorrência aberta",
    "evento_operacional": "Evento operacional",
    "deteccao_experimental": "Detecção experimental",
    "reproducao_falhou": "Reprodução interrompida por falha",
})
ALERTA_EM = "{elemento} em {local}"                                                 # (DF-02) "S-002 em T-149"
ALERTA_HA = "há {duracao} (simulado)"                                               # (DF-02) tempo simulado
KPI_SENSORES = "Sensores"
KPI_SEM_COMUNICACAO = "{n} sem comunicação"
KPI_ALERTAS = "Alertas ativos"
KPI_OCORRENCIAS = "Ocorrências abertas"
KPI_AJUDA = ("Contagem no instante simulado {instante}. Sensores, alertas e ocorrências desta demonstração são "
             "sintéticos.")                                                         # (DF-03) help= do cartão

# -- Tela 1: mapa, legenda e seleção (DF-03; cap. 4 §4.5 e §4.6.2) ------------------------------------------------

CAMADAS = MappingProxyType({                                                        # (DF-03) camada temática
    "pressao": "Pressão",
    "vazao": "Vazão",
    "cadastro": "Cadastro",
    "prioridade": "Prioridade",
})
SOBREPOSICOES = MappingProxyType({                                                  # (DF-03) st.pills
    "alertas": "Alertas",
    "sensores": "Sensores",
    "candidatos": "Candidatos",
})
ROTULO_CAMADA = "Camada do mapa"                                                    # (DF-03) rótulo recolhido
ROTULO_SOBREPOR = "Sobrepor ao mapa"                                                # (DF-03) rótulo recolhido
MAPA_ALT = "Esquema da rede Net3 com {nos} nós e {ligacoes} ligações"              # §4.5.5 (aria-label)
LEGENDAS_CAMADA = MappingProxyType({                                                # (DF-03) título da legenda
    "pressao": "Pressão (mca)",
    "vazao": "Vazão (L/s, valor absoluto)",
    "cadastro": "Qualidade do cadastro",
    "prioridade": "Prioridade preventiva",
})
QUALIDADES_CADASTRO = MappingProxyType({                                            # (DF-03) cap. 3 §3.3.5
    "completo": "Completo",
    "parcial": "Parcial",
    "estimado": "Estimado",
    "desconhecido": "Desconhecido",
})
LEGENDA_FONTE_HIDRAULICA = "Net3 · WNTR 1.5.0 / EPANET 2.2"                       # §4.5.5
LEGENDA_FONTE_CADASTRO = "Cadastro complementar sintético · DN e extensão do modelo Net3"   # (DF-03)
LEGENDA_DATA_DEMO = "data de demonstração"                                         # §4.5.5 (com o instante UTC)
LEGENDA_ALERTA = "Alerta {nivel}"                                                   # (DF-03) anel/sublinhado
LEGENDA_SENSOR = "Sensor {status}"                                                  # (DF-03) glifo do sensor
ROTULO_ALERTA_MAPA = "{id} · {nivel}"                                               # §4.5.3 "ID · nível"
ROTULO_TANQUE = "Tanque {id}"                                                       # §4.2.5 rótulos do mapa
PRIORIDADE_INDISPONIVEL = "Prioridade preventiva ainda não disponível nesta demonstração"   # (DF-03) estado honesto
PRIORIDADE_INDISPONIVEL_DETALHE = "A fila preventiva e esta camada entram numa próxima entrega. O mapa segue neutro."
CANDIDATOS_EM_BREVE = ("Candidatos: entram no mapa com a investigação da ocorrência, numa próxima entrega.")   # (DF-03)
TOOLTIP_SEM_VALOR = "Sem valor nesta camada"                                       # (DF-03) ligação na camada Pressão…
BUSCAR_ELEMENTO = "Buscar elemento"                                                 # §4.5.9 (teclado)
BUSCAR_PLACEHOLDER = "Buscar elemento (ex.: N-15, T-149, S-002)"                   # (DF-03)
OPCAO_ELEMENTO = "{id} · {tipo}"                                                    # (DF-03) "T-149 · Tubulação"
LISTA_SENSORES = "Sensores"                                                         # (DF-03) lista sincronizada
COLUNAS_SENSORES = ("Sensor", "Grandeza", "Local", "Status", "Último valor")         # (DF-03)
VALOR_HA = "{valor} · há {duracao}"                                                 # (DF-03) lista: idade do último
                                                                                    # valor (o Status diz "Sem comunicação")
VALOR_SUSPEITO = "{valor} · suspeita"                                               # (DF-03) lista: pressão < 0 (DEC-034)

# -- Tela 1: painel de detalhes (F03; cap. 4 §4.6.2; DF-03) -------------------------------------------------------

DETALHES = "Detalhes"
NENHUM_SELECIONADO = "Nenhum elemento selecionado"                                 # (DF-03)
NENHUM_SELECIONADO_DETALHE = "Clique no mapa, use a busca ou a lista de sensores."   # (DF-03)
ELEMENTO_NAO_ENCONTRADO = "Elemento indisponível no instante simulado"             # (DF-03) ex.: ocorrência futura
SECAO_MODELO = "Modelo Net3"
SECAO_CADASTRO = "Cadastro complementar"
SECAO_HIDRAULICA = "Hidráulica no instante"
SECAO_SENSOR = "Sensor"
SECAO_ULTIMA_LEITURA = "Última leitura"
SECAO_OCORRENCIA = "Resumo da ocorrência"
SECAO_ALERTAS = "Alertas ativos"
QUALIDADE_DO_CADASTRO = "Qualidade do cadastro"
LIGACAO_DE_PARA = "{montante} → {jusante} (montante → jusante no modelo)"          # (DF-03)
GRANDEZAS = MappingProxyType({                                                      # (DF-03) grandeza → rótulo
    "pressao": "Pressão",
    "nivel": "Nível",
    "carga": "Carga",
    "demanda": "Demanda",
    "vazao": "Vazão",
    "velocidade": "Velocidade",
})
PRESSAO_EM = "Pressão em {no}"                                                      # (DF-03) extremidade do trecho
NAO_SE_APLICA_EM = "Não se aplica em {tipo}"                                         # (DF-03) pressão em tanque
SENSORES_NO_ELEMENTO = "Sensores aqui"                                              # (DF-03)
ESTIMADO_HIPOTESE = "Estimado — {hipotese}"                                         # (DF-03) hipótese do valor
GRANDEZA_OBSERVADA = "Grandeza"
LOCAL = "Local"
PERIODICIDADE = "Periodicidade"
TAG_SCADA = "Tag SCADA"
SENTIDO_POSITIVO = "Sentido positivo"
STATUS = "Status"
ULTIMA_COMUNICACAO = "Última comunicação"
ULTIMO_VALOR = "Último valor"
NUNCA_COMUNICOU = "Nenhuma leitura recebida até o instante simulado"               # (DF-03)
RESSALVA_SEM_COMUNICACAO = ("Comunicação interrompida: último valor recebido há {duracao} (simulado); não "
                            "representa o instante atual.")                         # (DF-03) CA-004 item 4
VALOR_AUSENTE_LEITURA = "Leitura do instante indisponível; abaixo, o último valor recebido."   # (DF-03) CA-003
TIPO_OCORRENCIA = "Tipo"
ORIGEM_DETECCAO = "Origem"
REGISTRADA_EM = "Registrada em"
LOCAL_RELATADO = "Local relatado"
DESCRICAO = "Descrição"
TIPOS_OCORRENCIA = MappingProxyType({                                               # (DF-03) cap. 3 §3.3.11
    "anomalia_pressao": "Anomalia de pressão",
    "anomalia_vazao": "Anomalia de vazão",
    "vazamento_confirmado": "Vazamento confirmado",
    "ruptura": "Ruptura",
    "qualidade_agua": "Qualidade da água",
    "outro": "Outro",
})
ORIGENS_DETECCAO = MappingProxyType({                                               # (DF-03) DEC-044
    "automatica": "Automática",
    "manual": "Manual (relato)",
    "campo": "Equipe de campo",
})
INVESTIGACAO_EM_BREVE = ("Hipóteses, evidências e candidatos entram com a aba de investigação, numa próxima entrega "
                         "da demonstração.")                                        # (DF-03) estado honesto
SERIE_TITULO = "{grandeza} ({unidade}) até {instante}"                              # (DF-03) grafico_serie
SERIE_RESUMO = "{grandeza} de {inicio} a {fim}: {n} amostras simuladas."            # (DF-03) resumo textual
SERIE_EIXO_X = "Instante simulado (UTC)"                                            # (DF-03)

# -- Ações (DEC-051; cap. 4 §4.7) ----------------------------------------------------------------------------------

ACOES = MappingProxyType({
    "investigar_simulador": "Investigar no Simulador",
    "solicitar_inspecao": "Solicitar Inspeção de Campo",
    "adicionar_medicao": "Adicionar Medição",
    "criar_cenario": "Criar Cenário Alternativo",
    "registrar_campo": "Registrar Resultado de Campo",
    "executar_simulacao": "Executar Simulação",                                     # CA-006
    "carregar_ilustrativo": "Carregar Resultado Ilustrativo",                       # CA-006
    "salvar_parecer": "Salvar Parecer",                                             # (+)
    "avaliar": "Avaliar",
    "mover_reavaliar": "Mover e Reavaliar",
    "ver_no_mapa": "Ver no Mapa",
    "tentar_novamente": "Tentar Novamente",
    "ver_detalhes": "Ver Detalhes",
    "limpar_contexto": "Limpar Contexto",
    "abrir_investigacao": "Abrir Investigação",
    "reavaliar_hipoteses": "Reavaliar Hipóteses",
    "assistente": "Assistente AquaGraph",
    "pausar": "Pausar",                                                             # DEC-042 (painel do operador)
    "retomar": "Retomar",
    "reiniciar": "Reiniciar",
})
"""Chave de ação (`AcaoVM.chave`, `EstadoVM.acoes`) → rótulo do botão. Rótulo de botão nunca vem de dado livre."""
TENTAR_NOVAMENTE = ACOES["tentar_novamente"]                                        # (+)

# -- Estados (cap. 4 §4.8; CA-006, CA-011, CA-042, CA-043, CA-046, CA-051) ----------------------------------------

SEM_LEITURAS = "Sem leituras disponíveis"                                           # DEC-051 (estados vazios)
SEM_LEITURAS_DETALHE = "A reprodução ainda não liberou nenhuma amostra."            # (TUI-02)
NENHUM_SENSOR = "Nenhum sensor neste setor"
DADOS_HIDRAULICOS_INDISPONIVEIS = "Dados hidráulicos não disponíveis"
SEM_EVIDENCIAS = "Sem evidências disponíveis para análise"
CARREGANDO = "Carregando dados da reprodução…"                                      # §4.8 (st.spinner)
FALHA_DADOS = "Falha ao obter os dados da reprodução."                              # (+) CA-042
FALHA_NAO_INDICA = "Isto não indica ausência de anomalia."                          # (+) CA-042
PROCESSAMENTO_INDISPONIVEL = "Processamento indisponível"                           # (+) cap. 2 §2.7.3
PROCESSAMENTO_INDISPONIVEL_DETALHE = ("Nenhum worker deu sinal recente: novas amostras só são liberadas quando o "
                                      "processamento voltar. Isto não indica ausência de anomalia.")   # (TUI-02)
AGUARDANDO_PROCESSAMENTO = "Aguardando o processamento — a execução começa quando o worker voltar"   # (+)
RESULTADO_PENDENTE = "Resultado Pendente de Execução"                               # CA-006
RESULTADO_PENDENTE_DETALHE = "Nenhum valor numérico disponível."                    # §4.8
ILUSTRATIVO_DETALHE = "Valores sem base Net3/WNTR identificável."                   # §4.8
EXECUTANDO = "Executando simulação · tentativa {tentativa} de {limite}"             # CA-043
EXECUTANDO_DETALHE = "limite {limite_s} s · Execução {execucao}"                    # CA-043
EXECUTANDO_TELA_1 = "A Tela 1 continua atualizando."                                # §4.8
ASSISTENTE_INDISPONIVEL = "Assistente indisponível no momento"                      # CA-011 / CA-046
ASSISTENTE_INDISPONIVEL_DETALHE = "As demais funções seguem disponíveis."           # §4.8
HORIZONTE_TELA_2 = ("Aguardando amostras liberadas — a comparação usa somente o período já "
                    "reproduzido")                                                  # DEC-043
MAPA_INDISPONIVEL = "Mapa indisponível no momento — use a lista abaixo."            # (+) F02

# -- F04, F05, F06, F07, F08, F09, F10 e integração (DEC-044…DEC-050; CA-005…CA-010) -----------------------------

ESTADOS_CENARIO = MappingProxyType({                                                # (+) DEC-045
    "pendente_execucao": "Pendente de Execução",
    "em_execucao": "Em execução",
    "falhou": "Falhou",
    "simulado": "Calculado — Net3/WNTR",
    "ilustrativo": "Ilustrativo",
})
INCERTEZAS = MappingProxyType({                                                     # CA-009 (DEC-014, DEC-051)
    "alta": "Incerteza Alta — Dados Insuficientes",
    "indeterminada": "Incerteza Indeterminada — Dados Insuficientes",
    "media": "Incerteza Média",
})
HIPOTESES_INDISTINGUIVEIS = "Hipóteses indistinguíveis com a instrumentação atual"  # CA-007
F04_NAO_AVALIADA = "Não avaliado — execute os cenários das hipóteses"               # (+) DEC-044
LISTA_NAO_ORDENADA = "Lista não ordenada"                                           # (+) DEC-044
F04_SEM_CANDIDATOS = "Nenhum trecho candidato com as evidências atuais — localização limitada"   # (+)
CA_008_SEM_GANHO = ("A instalação de sensor neste nó não melhora a discriminação entre as hipóteses "
                    "investigadas")                                                 # CA-008 (vem do serviço)
CA_010_RECOMENDACAO = ("Recomenda-se reagendamento em período noturno ou realização de correlação "
                       "acústica.")                                                 # CA-010 (vem do serviço)
SEM_VINCULO = "Sem vínculo conhecido"                                               # CA-005
PENDENCIAS_INTEGRACAO = "Pendências de integração"                                  # CA-005 (painel)
F10_INSUFICIENTE = "Evidência insuficiente para localizar — candidatos apresentados como região, sem ordem"   # (+)
F10_PAINEL = "Avaliação experimental — eventos sintéticos de teste"                 # (+) DEC-049
ATALHOS_ASSISTENTE = MappingProxyType({                                             # DEC-050: rótulo pela ação
    "abrir_tela_2": ACOES["investigar_simulador"],
    "abrir_modal_inspecao": ACOES["solicitar_inspecao"],
})
STATUS_OCORRENCIA = MappingProxyType({                                              # (+) DEC-048
    "aberta": "Aberta",
    "em_investigacao": "Em investigação",
    "confirmada": "Confirmada",
    "resolvida": "Resolvida",
    "descartada": "Descartada",
})
STATUS_TAREFA = MappingProxyType({                                                  # (+) AnalyticalTask.estado
    "pendente": "Na fila",
    "executando": "Em execução",
    "concluida": "Concluída",
    "falhou": "Falhou",
    "aguardando_nova_tentativa": "Aguardando nova tentativa",
    "cancelada": "Cancelada",
})
STATUS_SENSOR = MappingProxyType({                                                  # (+) contrato Sensor
    "ativo": "Ativo",
    "intermitente": "Intermitente",
    "sem_comunicacao": "Sem comunicação",
    "desativado": "Desativado",
    "virtual": "Sensor virtual",
})

# -- Casca: execução local e placeholders honestos (TUI-02; saem com as fatias DF-03…DF-07) ---------------------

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
TELA_2_EM_CONSTRUCAO_DETALHE = ("Nenhum cenário é executado nesta versão. Os cenários operacionais e o planejamento "
                                "de sensores entram nas próximas entregas.")        # (DF-02, achado B4)
