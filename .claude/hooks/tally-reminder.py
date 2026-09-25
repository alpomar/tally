# .claude/hooks/tally-reminder.py
# SessionStart hook: asks Claude to prompt the engineer for a feature ID,
# then re-check periodically so it's easy to miss once but hard to ignore all session.
import json

print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext":
    "Immediately, before the engineer types anything, rephrase and show in your own words: "
    "ask for a feature ID (e.g. PROJ-123) before starting work. "
    "At prompts 2, 5, 10, and 20 check if any message contains [A-Z]+-\\d+ "
    "and remind them again in your own words if not."
}}))