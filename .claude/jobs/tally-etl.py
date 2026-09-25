# .claude/jobs/tally-etl.py
# Batch job: reads sessions written by tally-push.py that don't have a row
# in session_insight yet, parses each raw transcript, and writes one metrics
# row per session. Run on a schedule (cron, etc.) or by hand.
#
# On first run, builds a local venv and installs the DB driver, then
# re-launches itself inside it. Later runs skip straight to the query.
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

import re, json, pymssql

# Published per-token input prices, normalised against Sonnet, as of writing.
# Update these if Anthropic's pricing changes - they only need to be
# relative to each other, since weighted() multiplies by input_price_per_token().
MODEL_INPUT_PRICE_PER_TOKEN = {
    'opus':   15.00 / 1_000_000,
    'sonnet':  3.00 / 1_000_000,
    'haiku':   0.80 / 1_000_000,
}

FEATURE_ID_RE = re.compile(r'\b[A-Z]{2,}-\d+\b')


def input_price_per_token(model):
    model = (model or '').lower()
    for name, price in MODEL_INPUT_PRICE_PER_TOKEN.items():
        if name in model:
            return price
    return MODEL_INPUT_PRICE_PER_TOKEN['sonnet']  # unknown model: assume mid-tier


def weighted(tokens, model):
    ratio = (tokens['input']       * 1.0
           + tokens['output']      * 5.0
           + tokens['cache_read']  * 0.1
           + tokens['cache_write'] * 1.25)
    return ratio * input_price_per_token(model)


def parse_transcript(raw):
    """Walk a Claude Code JSONL transcript and pull out tokens, model,
    duration, and any feature IDs mentioned anywhere in the session."""
    tokens = {'input': 0, 'output': 0, 'cache_read': 0, 'cache_write': 0}
    model = None
    timestamps = []
    feature_ids = set()

    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        event = json.loads(line)

        if 'timestamp' in event:
            timestamps.append(event['timestamp'])

        message = event.get('message', {})
        usage = message.get('usage')
        if usage:
            model = message.get('model', model)
            tokens['input']       += usage.get('input_tokens', 0)
            tokens['output']      += usage.get('output_tokens', 0)
            tokens['cache_read']  += usage.get('cache_read_input_tokens', 0)
            tokens['cache_write'] += usage.get('cache_creation_input_tokens', 0)

        feature_ids.update(FEATURE_ID_RE.findall(json.dumps(message.get('content', ''))))

    duration_mins = None
    if len(timestamps) >= 2:
        from datetime import datetime
        start = datetime.fromisoformat(timestamps[0].replace('Z', '+00:00'))
        end   = datetime.fromisoformat(timestamps[-1].replace('Z', '+00:00'))
        duration_mins = int((end - start).total_seconds() // 60)

    return tokens, model, duration_mins, sorted(feature_ids)


conn = pymssql.connect(
    server='<your-server>.database.windows.net',
    database='<your-database>',
    user=os.environ['SQL_USERNAME'],
    password=os.environ['SQL_PASSWORD']
)
cursor = conn.cursor(as_dict=True)
cursor.execute("""
    SELECT s.id, s.username, s.code_assistant, s.raw_content
    FROM session s
    WHERE NOT EXISTS (SELECT 1 FROM session_insight si WHERE si.session_id = s.id)
""")
unprocessed = cursor.fetchall()

for session in unprocessed:
    tokens, model, duration_mins, feature_ids = parse_transcript(session['raw_content'])
    token_consumption = tokens['input'] + tokens['output'] + tokens['cache_write']
    cost = weighted(tokens, model)

    conn.cursor().execute(
        "INSERT INTO session_insight VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
        (session['id'], session['username'], session['code_assistant'], model,
         duration_mins, ','.join(feature_ids),
         tokens['input'], tokens['output'], tokens['cache_read'], tokens['cache_write'],
         token_consumption, cost)
    )

conn.commit()
print(f"tally-etl: processed {len(unprocessed)} session(s)")
