"""Tela 1 — conteúdo ilustrativo da demonstração visual (DEC-054); será trocado pelos serviços reais nos marcos de
back-end, cap. 6 §6.4.

Só dados estáticos, sem regra nem importação do projeto: o que as abas do ciclo da Tela 1 (cap. 4 §4.6.3 e §4.6.4)
mostram enquanto F04, F07, F08, F10 e F01 não têm serviço. Tudo ancorado no catálogo único de fixtures (cap. 3
§3.5.2 e §3.8; `src/demo/catalogo.py`): o ramal `N-141 → T-149 → N-143 → T-151 → N-15`, os sensores `S-001`…`S-006`,
a `OCO-2026-001` com as hipóteses H1 (vazamento de 10 L/s no `T-151`) e H2 (+10 L/s de consumo no `N-15`), o cadastro
incompleto `T-169`, o conflito de diâmetro `T-101` e o registro `OS-999` (ID externo `PIPE-XYZ`) em quarentena.

Cada bloco é desenhado com selo de proveniência (sintético ou ilustrativo). Nenhuma probabilidade nem porcentagem:
as pontuações são não calibradas e as contribuições são diferenças de pontuação (ablação).
"""

# -- Detecta: detector experimental (F10, DEC-049) ------------------------------------------------------------------

F10_SEM_DETECCAO = "Sem detecção"
F10_SEM_DETECCAO_DETALHE = ("A reprodução de referência não tem resíduo: nenhum alarme na janela liberada.")
F10_EVENTO_TESTE = "Vazamento sintético de 10 L/s no T-151 · sensor S-001 (pressão no N-143)"
F10_REGRA = "Alarme quando o resíduo passa do limiar em 2 janelas seguidas."
F10_COLUNAS = ("Janela", "Resíduo S-001", "Limiar", "Alarme")
F10_JANELAS = (                                                   # (janela, resíduo em mca, limiar em mca, alarme)
    ("J1 · 01:00–02:00", -0.1, 0.3, False),
    ("J2 · 02:00–03:00", -0.4, 0.3, True),
    ("J3 · 03:00–04:00", -0.5, 0.3, True),
)
F10_CANDIDATOS = ("T-149", "T-151")

# -- Localiza e investiga: OCO-2026-001 (F04, DEC-044) --------------------------------------------------------------

OCORRENCIA = {
    "id": "OCO-2026-001",
    "tipo": "anomalia_pressao",
    "status": "em_investigacao",
    "origem": "Manual (relato)",
    "registrada": "30/10 · 09:00 UTC",
    "local": "N-15",
    "ramal": "N-141 → T-149 → N-143 → T-151 → N-15",
}
EVIDENCIAS = (                                                    # (natureza, texto)
    ("relato", "Relato EV-001: baixa pressão de madrugada no consumidor industrial do N-15"),
    ("inspecao", "Inspeção INSP-002 (acústica) no T-151: inconclusiva"),
    ("sensor", "S-001 (pressão no N-143): dentro da faixa — não distingue H1 de H2"),
    ("ausente", "S-002 (vazão no T-149): sem comunicação desde o início da reprodução"),
    ("ausente", "Pressão no N-15: sem medição"),
)
CANDIDATOS = (                                                    # em ordem de ID, sem pontuação (DEC-044)
    ("T-149", "Derivação do ramal (N-141–N-143)"),
    ("T-151", "Única ligação do N-15 (N-143–N-15)"),
)
HIPOTESES = (
    {"id": "H1", "titulo": "Vazamento de 10 L/s no T-151", "cenario": "C-ALT-01",
     "favor": "Relato EV-001 (baixa pressão no N-15)", "contra": None, "ausente": "Pressão no N-15"},
    {"id": "H2", "titulo": "Consumo extra de 10 L/s no N-15", "cenario": "C-ALT-02",
     "favor": "Horário do relato (madrugada)", "contra": None, "ausente": "Hidrômetro do consumidor do N-15"},
)
RECOMENDACOES = (
    {"titulo": "Medir a pressão no N-15",
     "evidencias": "Só no N-15 as hipóteses se separam no modelo (diferença de 0,99 mca entre H1 e H2).",
     "limitacoes": "Diferença calculada no modelo Net3, não calibrado.",
     "ausentes": "Pressão no N-15."},
    {"titulo": "Correlação acústica noturna no T-151",
     "evidencias": "Inspeção INSP-002 inconclusiva no período diurno.",
     "limitacoes": "Ruído de fundo alto durante o dia.",
     "ausentes": "Nenhuma."},
    {"titulo": "Comparar H1 e H2 no simulador",
     "evidencias": "Cenários C-ALT-01 (H1) e C-ALT-02 (H2) prontos para execução.",
     "limitacoes": "A comparação usa só o período já reproduzido.",
     "ausentes": "Magnitude real do vazamento ou do consumo."},
)

# -- Prioriza: fila preventiva (F07, DEC-047) ------------------------------------------------------------------------

FILA_COLUNAS = ("Pos.", "Trecho", "Categoria", "Pontuação (não calibrada)", "Incerteza cadastral", "Ausentes")
FILA = (
    {"trecho": "T-149", "categoria": "Alta", "pontuacao": 0.82, "incerteza": "Incerteza Média",
     "fatores": (("Idade (instalado em 1968)", 0.24), ("Material: ferro fundido", 0.18),
                 ("Ponte do ramal industrial", 0.15), ("Pressão de operação", 0.09)),
     "ausentes": ("Histórico de falhas",), "ajuste": 0.05,
     "consequencia": "Interrompe o abastecimento do ramal N-143 → N-15.",
     "recomendacao": "Inspeção preventiva no próximo ciclo."},
    {"trecho": "T-169", "categoria": "Alta", "pontuacao": 0.74, "incerteza": "Incerteza Alta — Dados Insuficientes",
     "fatores": (("Pressão de operação", 0.12), ("Vazão média", 0.08)),
     "ausentes": ("Material", "Ano de instalação", "Profundidade"), "ajuste": 0.30,
     "consequencia": "Afeta os consumidores a jusante do trecho.",
     "recomendacao": "Completar o cadastro antes de decidir."},
    {"trecho": "T-60", "categoria": "Média", "pontuacao": 0.61, "incerteza": "Baixa",
     "fatores": (("Idade (instalado em 1972)", 0.20), ("Material: aço", 0.11), ("Saída do reservatório River", 0.14)),
     "ausentes": (), "ajuste": 0.0,
     "consequencia": "Reduz a vazão de saída do River.",
     "recomendacao": "Acompanhar no próximo ciclo."},
    {"trecho": "T-101", "categoria": "Média", "pontuacao": 0.55, "incerteza": "Incerteza Média",
     "fatores": (("Diâmetro em conflito (cadastro × modelo)", 0.10), ("Pressão de operação", 0.09)),
     "ausentes": (), "ajuste": 0.08,
     "consequencia": "Afeta a adutora principal.",
     "recomendacao": "Conferir o diâmetro em campo."},
    {"trecho": "T-151", "categoria": "Baixa", "pontuacao": 0.38, "incerteza": "Baixa",
     "fatores": (("Ponte do ramal industrial", 0.15), ("Material: ferro dúctil (1998)", 0.04)),
     "ausentes": (), "ajuste": 0.0,
     "consequencia": "Interrompe o abastecimento do N-15.",
     "recomendacao": "Sem ação preventiva; segue em investigação (OCO-2026-001)."},
    {"trecho": "T-333", "categoria": "Baixa", "pontuacao": 0.29, "incerteza": "Baixa",
     "fatores": (("Idade (instalado em 1985)", 0.12), ("Material: aço", 0.08)),
     "ausentes": (), "ajuste": 0.0,
     "consequencia": "Impacto local.",
     "recomendacao": "Sem ação no ciclo."},
)

# -- Aprende: registros de campo (F08, DEC-048) ----------------------------------------------------------------------

HISTORICO = (                                                     # do mais recente ao mais antigo
    {"quando": "31/10 · 15:00 UTC", "titulo": "Inspeção acústica INSP-002 no T-151 — inconclusiva",
     "texto": "Laudo vigente · versão 1",
     "citacao": "Recomenda-se reagendamento em período noturno ou realização de correlação acústica."},
    {"quando": "30/10 · 09:30 UTC", "titulo": "Em investigação",
     "texto": "Candidatos T-149 e T-151 · hipóteses H1 e H2", "citacao": None},
    {"quando": "30/10 · 09:00 UTC", "titulo": "Ocorrência aberta (relato EV-001)",
     "texto": "Baixa pressão de madrugada no N-15", "citacao": None},
)
TIPOS_INSPECAO = ("Visual", "Acústica", "Correlação", "Escavação", "CCTV", "Outro")
RESULTADOS = ("Confirmado", "Inconclusivo", "Outro problema")
REGISTRO_ALVO = ("OCO-2026-001", "T-151")

# -- Pendências de integração (F01, DEC-039, CA-005) -----------------------------------------------------------------

LOTE = {"rotulo": "Lote de manutenção (sintético)", "recebidos": 24, "validados": 23, "rejeitados": 0,
        "quarentena": 1, "conflitos": 1}
QUARENTENA_COLUNAS = ("Registro", "Fonte", "ID externo", "Situação", "Status", "Motivo")
QUARENTENA = (
    ("OS-999", "Manutenção (sintético)", "PIPE-XYZ", "Sem vínculo conhecido", "pendente",
     "Trecho inexistente na Net3"),
)
CONFLITOS_COLUNAS = ("Elemento", "Atributo", "Cadastro", "Modelo", "Prevalece")
CONFLITOS = (
    ("T-101", "Diâmetro", "DN 400", "457,2 mm", "Modelo (simulação)"),
)
