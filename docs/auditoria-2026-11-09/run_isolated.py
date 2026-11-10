"""Audit harness: real disposable PostgreSQL, no changes to product configuration."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
sys.stderr = sys.stdout  # PowerShell treats native stderr as command failure even for unittest progress.

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'implement'))
sys.path.insert(0, str(ROOT / 'implement/tools'))
os.environ['AQUAGRAPH_POSTGRES_TESTS'] = '1'
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
from src.persistence.postgres import Postgres

runtime = json.loads((Path(os.environ['LOCALAPPDATA']) / 'AquaGraph/PostgreSQL-17.11-5/runtime.json').read_text(encoding='utf-8-sig'))
binary = Path(runtime['binaries']) / 'bin'
temporary = tempfile.TemporaryDirectory(prefix='aquagraph-audit-')
directory = Path(temporary.name)
original_init = Postgres.__init__

def isolated_init(self, role, runtime=None):
    original_init(self, role, runtime)
    if runtime is None:
        self.config = dict(self.config, port=55433, passfile=str(directory / 'pgpass'))

def command(name, *args):
    # A server on Windows can inherit pipe handles and keep communicate() waiting.
    with (directory / 'launcher.txt').open('a', encoding='utf-8') as output:
        result = subprocess.run([str(binary / (name + '.exe')), *map(str, args)], stdout=output, stderr=output, timeout=90)
    if result.returncode:
        raise RuntimeError(name + ': ' + (directory / 'launcher.txt').read_text(encoding='utf-8', errors='replace'))

started = False
try:
    (directory / 'pgpass').write_text('', encoding='utf-8')
    command('initdb', '-D', directory / 'data', '-U', 'aquagraph_admin', '-A', 'trust', '--encoding=UTF8', '--locale=C')
    command('pg_ctl', '-D', directory / 'data', '-l', directory / 'server.log', '-o', '-h 127.0.0.1 -p 55433 -c timezone=UTC', '-w', 'start')
    started = True
    command('createdb', '-h', '127.0.0.1', '-p', '55433', '-U', 'aquagraph_admin', 'aquagraph_dev')
    Postgres.__init__ = isolated_init
    from replay_db import bootstrap
    from src.replay.importer import import_preparation
    print('ISOLATED PostgreSQL 127.0.0.1:55433; disposable cluster; trust only for audit; no product credentials copied.', flush=True)
    print('MIGRATIONS', bootstrap(), flush=True)
    print('IMPORT', import_preparation(ROOT / 'implement/data/prepared/net3/reference-v1'), flush=True)
    print('REAPPLY', bootstrap(), flush=True)
    suite = unittest.defaultTestLoader.discover(str(ROOT / 'implement/tests'))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
finally:
    if started:
        command('pg_ctl', '-D', directory / 'data', '-m', 'fast', '-w', 'stop')
    temporary.cleanup()
