# Persistência e replay PostgreSQL local — PND-017

Implementa o contrato `contracts/replay-temporal.md`: referência completa
imutável, importação transacional, fila persistente e consultas somente às
amostras liberadas. Não usa SQLite, mocks de banco, LLM ou conexão de concessionária.

## Aplicação e papéis

Na instância de desenvolvimento já preparada, em `implement`:

```powershell
.\tools\postgres_dev.ps1 -Action Start
..\.venv\Scripts\python.exe -B tools/replay_db.py apply
..\.venv\Scripts\python.exe -B tools/replay_db.py import data/prepared/net3/reference-v1
```

`apply` cria papéis de aplicação sem privilégios elevados e aplica a migração
001 e 002 em ordem, cada uma atomicamente. O proprietário do schema é `aquagraph_replay_owner`, NOLOGIN.
As senhas aleatórias ficam somente no pgpass do diretório privado LOCALAPPDATA
configurado anteriormente; não são argumentos de processo nem arquivos Git.
As credenciais administrativas são usadas apenas na aplicação/validação.

- `aquagraph_preparer`: executa apenas a função de importação.
- `aquagraph_scheduler`: agenda tarefas, sem acesso aos resultados.
- `aquagraph_worker`: cria/controla reproduções e processa tarefas.
- `aquagraph_reader`: SELECT apenas nas views `aq_operational`.

Nenhum desses quatro papéis lê tabelas `aq_private` ou modifica a referência.
Funções SECURITY DEFINER têm proprietário sem login/superuser e search_path
fixo, com objetos qualificados; EXECUTE público é revogado. Views de leitura
usam security_barrier e junção obrigatória das liberações com o cursor/rede.
O administrador do banco continua uma fronteira privilegiada de manutenção.

O cliente Python usa `subprocess` e `psql` instalado, sem driver Python novo.
Nesta entrega, a conexão é deliberadamente limitada a `aquagraph_dev` em
127.0.0.1:55432 e ao runtime Windows local. Portabilidade/implantação externa
não foram validadas. `psql` inicia com -X, ON_ERROR_STOP e timeout; strings SQL
são escapadas como literais, com standard_conforming_strings habilitado.

## Integridade e transações

O importador verifica status, versão, hashes, unidades e contagens dos arquivos.
Uma única chamada SQL insere cabeçalho, amostras, nós e ligações. PKs, FKs,
sequência temporal, valores finitos e contagens/IDs por instante são verificados.
Falha em qualquer estágio faz rollback integral. Reimportar mesmo ID/hash é
idempotente; mesmo ID com hash diferente gera erro, sem sobrescrita.

Velocidade ausente é aceita somente para `Pump`; `Pipe` e `Valve` exigem
valor finito, inclusive zero. O importador valida antes da conexão, e a migração
002 impõe a mesma nulabilidade no banco. Execute `apply` também em instâncias
com a migração 001 já aplicada; seu arquivo/hash permanece inalterado. Se houver
registros antigos inválidos, a migração 002 falha sem alterar/apagar a referência;
o caso exige avaliação explícita, sem correção automática de dados.

A migração registra versão/hash normalizado de fim de linha. Reaplicar hash
idêntico é no-op; hash divergente exige outra migração, sem substituir dados
silenciosamente. Triggers bloqueiam UPDATE, DELETE e TRUNCATE da referência.

Cada transição bloqueia a reprodução com SELECT FOR UPDATE. Insere todas as
liberações devidas e atualiza cursor/revisão na mesma transação. PK por
reprodução/amostra impede duplicação; jobs têm chave única reprodução/segundo.
Workers reivindicam jobs com FOR UPDATE SKIP LOCKED. Uma conexão interrompida
antes do commit não confirma cursor, liberações ou consumo da tarefa.

Disponibilizada e ingerida são registradas após aceitar a amostra preparada;
analisada permanece NULL, pois F07/F10 não são executadas neste incremento.
Erro de processamento grava falha no job e na reprodução, preservando histórico.
Instantes injetados existem apenas na API de worker para testes determinísticos;
o CLI normal e o agendador usam o relógio do servidor após obter o bloqueio.

## Controle e consulta

O ID da preparação pode ser lido em `data/prepared/net3/reference-v1/manifest.json`.
Usar um ID de reprodução novo em cada reinício:

```powershell
..\.venv\Scripts\python.exe -B tools/replay_db.py create minha-reproducao net3-preparation-c27d1b287d984975aaf955f37bf10eed
..\.venv\Scripts\python.exe -B tools/replay_db.py control minha-reproducao start
..\.venv\Scripts\python.exe -B tools/replay_db.py serve --replay-id minha-reproducao
# Em outro terminal, sem avançar o relógio:
..\.venv\Scripts\python.exe -B tools/replay_db.py read minha-reproducao
..\.venv\Scripts\python.exe -B tools/replay_db.py read minha-reproducao --sample 1
..\.venv\Scripts\python.exe -B tools/replay_db.py control minha-reproducao pause
..\.venv\Scripts\python.exe -B tools/replay_db.py control minha-reproducao resume
```

`serve` agenda/processa a cada segundo-alvo, independente de navegador. Não
carrega WNTR nem recalcula a hidráulica. Ctrl+C encerra o processo de serviço,
preservando cursor e jobs; não pausa automaticamente o relógio. Para congelar
o tempo, usar pause antes de interromper. Na retomada do worker sem pausa, o
tempo transcorrido é processado em ordem. Ao fim das 169 amostras, a reprodução
fica concluida, sem loop. A última amostra vence em 168 minutos ativos reais.

Também existem comandos schedule/work separados para executar os dois papéis
em processos distintos. O processamento ocorre em lotes limitados, com espera
interrompível de 1 s. Falhas transitórias de conexão são reconsultadas no próximo
poll; o banco mantém o estado autoritativo. Não há serviço automático instalado.

## Validação

```powershell
$env:AQUAGRAPH_POSTGRES_TESTS='1'
..\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
Remove-Item Env:AQUAGRAPH_POSTGRES_TESTS
```

Integração é opt-in e utiliza o banco real, com IDs exclusivos de teste. Objetos
auxiliares para injeção de falha são removidos no próprio teste; reproduções de
teste são preservadas/encerradas para auditoria, sem apagar referências ou usar
dados reais. Não rodar em banco de avaliadores/produção. `verify_replay_postgres.py`
produz log, manifesto e prova com um minuto de relógio real em reprodução isolada.

Esse backend local não comprova implantação externa, integração visual da Tela 1,
disponibilidade contínua, desempenho de concessionária ou análises preditivas.
