"""Read-only audit probes and explicitly synthetic counterexamples."""
from copy import deepcopy
from datetime import datetime, timezone
from importlib.util import find_spec
from pathlib import Path
import sys
sys.stderr = sys.stdout
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'implement'))
from src.services.priority_service import evaluate
from src.persistence.postgres import Postgres

print('VIDEO_DECODERS', {name: find_spec(name) is not None for name in ('cv2', 'av', 'imageio', 'imageio_ffmpeg')})
try:
    print('LOCAL_DATABASE_READ_ONLY', Postgres('aquagraph_reader').query('(SELECT count(*) FROM aq_operational.runs)'))
except Exception as error:
    print('LOCAL_DATABASE_READ_ONLY', type(error).__name__, str(error))

ids = ['P', 'A', 'B', 'C', 'D']
assets = {ident: dict(material='PEAD', material_origem='cadastro', ano_instalacao=1966,
                      idade_anos=60, qualidade_cadastro='completo') for ident in ids}
assets['P']['material'] = 'ferro fundido'
history = {ident: [{'kind': 'eventos', 'data': {'tipo': 'rompimento'}}] for ident in ids}
pressure = dict.fromkeys(ids, 50.0)
def run(items, histories=history):
    return {r.trecho_id: r for r in evaluate(ids, items, histories, pressure,
            evaluated_at=datetime(2026, 11, 1, tzinfo=timezone.utc), dataset_id='audit-synthetic')}
before = run(assets)['P']
unknown = deepcopy(assets)
unknown['P'].update(material=None, material_origem='desconhecido')
after = run(unknown)['P']
print('MISSING_MATERIAL', {'before': [before.score_prioridade, before.categoria], 'after': [after.score_prioridade, after.categoria]})
print('CANONICAL_COMPLETE_UNCERTAINTY', run(assets)['A'].incerteza_cadastral)
empty = dict(history, P=[])
inspection = dict(history, P=[{'kind': 'inspecoes', 'data': {'resultado': 'inconclusivo'}}])
for label, records in [('NO_HISTORY', empty), ('INCONCLUSIVE_INSPECTION_ONLY', inspection)]:
    result = run(assets, records)['P']
    print(label, result.score_prioridade, [(f.nome, f.valor) for f in result.fatores if f.nome == 'Histórico de Falhas'])

from streamlit.testing.v1 import AppTest
app = AppTest.from_file(str(Path(__file__).resolve().parents[2] / 'implement/src/ui/app.py'), default_timeout=30).run()
print('ACTUAL_RUNTIME_APPTEST_EXCEPTIONS', [e.message for e in app.exception])
print('ACTUAL_RUNTIME_APPTEST_ERRORS', [e.value for e in app.error])
