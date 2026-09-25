# .claude/hooks/tally-push.py
# Writes the raw session transcript to the `session` table.
# On first run, builds a local venv and installs the DB driver, then
# re-launches itself inside it. Later runs skip straight to the insert.
# Claude Code passes session_id and transcript_path via stdin automatically.
#
# This example targets Azure SQL via pymssql. Swap the connect() call and
# driver for whatever database your team already runs — nothing else here
# depends on the choice.
import sys, os

_venv = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.venv')
_bin  = os.path.join(_venv, 'bin')
if not os.path.exists(_venv):
    import subprocess
    subprocess.run([sys.executable, '-m', 'venv', _venv], check=True)
    subprocess.run([os.path.join(_bin, 'pip'), 'install', 'pymssql'], check=True)
if not sys.prefix.startswith(_venv):
    os.execv(os.path.join(_bin, 'python'), [os.path.join(_bin, 'python')] + sys.argv)

import json, datetime, pymssql

payload = json.loads(sys.stdin.read())
raw     = open(payload['transcript_path']).read()

conn = pymssql.connect(
    server='<your-server>.database.windows.net',
    database='<your-database>',
    user=os.environ['SQL_USERNAME'],
    password=os.environ['SQL_PASSWORD']
)
username = os.popen('git config user.name').read().strip() or 'unknown'
conn.cursor().execute(
    "INSERT INTO session VALUES (%s,%s,%s,%s,%s)",
    (payload['session_id'], datetime.datetime.utcnow().isoformat(),
     username, 'Claude Code', raw)
)
conn.commit()