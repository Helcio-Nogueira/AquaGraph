# DataStore — T01-09

Implementação in-memory em `data_store.py`, dependente somente dos modelos
da T01-01 e da biblioteca padrão. Os 13 tipos de entidade do contrato 2.1–2.13
são suportados; subestruturas são armazenadas dentro das entidades.

```python
from src.domain.models import Setor
from src.persistence.data_store import DataStore

store = DataStore()
# setor é uma instância Setor já validada pela integração:
# store.add(setor)
setor = store.get(Setor, "setor-alpha")  # None se ausente
setores = store.list_entities(Setor)    # [] quando vazio
```

## Semântica da API

- `add(entity) -> None`: insere cópia profunda e revalida invariantes locais
  do modelo. IDs duplicados, inclusive entre tipos ou reenvios idênticos,
  geram `ValueError` sem sobrescrever o registro existente.
- `get(tipo, id)`: retorna uma cópia da entidade ou `None`. ID não textual
  gera `TypeError`.
- `list_entities(tipo)`: retorna cópias em ordem de inserção.
- Tipos não suportados geram `TypeError`. Cada instância é independente.
- Cópias preservam desconhecidos como `None`, unidades, fonte, timestamps,
  dimensões de qualidade e valores sentinela. Não há preenchimento automático.
- Alterar uma entrada, uma consulta ou um cenário não altera registros internos.

## Limites e validação

A integração deverá validar referências, compatibilidade entre unidade de leitura
e sensor, metadados de importação e registros sem vínculo antes de publicar dados
no repositório. O DataStore não certifica essas condições contextuais.
Não há importação, resolução de conflitos, normalização, execução de cenários,
atualização/exclusão, gravação em disco, transações ou garantia de concorrência.
A rejeição de duplicatas não implementa o reprocessamento completo da F01.
Não foram alterados os contratos de entidades ou adicionadas dependências.

Verificação direcionada, a partir de `implement`:

```powershell
python -B -m unittest discover -s tests -p test_data_store.py -v
```

Os dados dos testes são sintéticos e não substituem mocks concretos nem validação
operacional. T01-02 a T01-05 e T01-10 não são implementadas nesta entrega.
