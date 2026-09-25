# .claude/hooks/tally-trigger.py
# SessionEnd hook: Claude Code waits for SessionEnd hooks to finish before
# closing, so this fires the DB write as a detached background process and
# returns immediately rather than blocking the engineer.
import sys, json, subprocess

payload = json.loads(sys.stdin.read())
proc = subprocess.Popen(
    ['python3', '.claude/hooks/tally-push.py'],
    stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
)
# Write and close stdin without waiting on the child - .communicate() would
# block until it exits, defeating the point of running it in the background.
proc.stdin.write(json.dumps(payload).encode())
proc.stdin.close()