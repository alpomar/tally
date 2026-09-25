# Tally

Wire Claude Code's session hooks to your own database so every session your
team runs is captured, stored, and parsed into usage metrics automatically -
by feature, not just by person or by month.

## How it works

Claude Code fires a `SessionStart` hook when a session opens and a
`SessionEnd` hook when it closes.

- The start hook reminds engineers to include a feature ID in their first
  prompt (e.g. `PROJ-123`) and checks in again a few prompts later if they
  didn't.
- The end hook asynchronously writes the raw session transcript to a
  `session` table.
- A separate batch job - run on a schedule or by hand - reads unprocessed
  sessions and extracts metrics into `session_insight`: tokens, an estimated
  cost, duration, model, and feature IDs mentioned.

Once `session_insight` is populated, you can group by feature ID and get a
real answer to "what did this feature cost to build with an assistant" -
ready to plug into whatever BI tool you already use.

## Repo structure

- `hooks/tally-reminder.py` - SessionStart hook, asks Claude to prompt for a feature ID
- `hooks/tally-trigger.py` - SessionEnd hook, hands off to `tally-push.py` in the background
- `hooks/tally-push.py` - writes the raw transcript to the `session` table
- `jobs/schema.sql` - `session` and `session_insight` table definitions
- `jobs/tally-etl.py` - batch job, parses unprocessed sessions into `session_insight`
- `settings.json` - wires the two hooks up; `settings.local.json` (gitignored, see
  `settings.local.json.example`) holds the DB credentials