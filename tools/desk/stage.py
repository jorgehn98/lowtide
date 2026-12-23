#!/usr/bin/env python3
"""Builds a stage for trying the app without real accounts: made-up logins and a `curl` that answers from files.

usage: stage.py DIR    then, before starting the app:  . DIR/env
There are two accounts of Codex, Claude and OpenCode Go and one of MiniMax. Every account of a service gets the same answer.
Answers live in DIR/answers/{codex,claude,opencode,minimax}: the headers, a blank line and the body, with @SECONDS@ standing for
a date that many seconds ahead, or @SECONDSZ@ for the same as text and @SECONDSM@ in milliseconds. Edit them to try other situations; an empty file means no connection.
DIR/asked gets a line per question, without the token.
"""

import base64, json, os, sqlite3, sys, time

root = os.path.abspath(sys.argv[1])
for folder in (
    "bin",
    "answers",
    "home/.codex",
    "home/.codex-work",
    "home/.claude",
    "home/.claude-work",
):
    os.makedirs(os.path.join(root, folder), exist_ok=True)


def write(path, text, mode=0o600):
    path = os.path.join(root, path)
    with open(path, "w") as f:
        f.write(text)
    os.chmod(path, mode)


claims = (
    base64.urlsafe_b64encode(json.dumps({"exp": int(time.time()) + 86400}).encode())
    .decode()
    .rstrip("=")
)
for account in ("", "-work"):
    write(
        "home/.codex%s/auth.json" % account,
        json.dumps(
            {
                "tokens": {
                    "access_token": "head.%s.sign%s" % (claims, account),
                    "account_id": "stage",
                }
            }
        ),
    )
    write(
        "home/.claude%s/.credentials.json" % account,
        json.dumps(
            {
                "claudeAiOauth": {
                    "accessToken": "stage" + account,
                    "expiresAt": int(time.time() + 86400) * 1000,
                    "subscriptionType": "max",
                    "rateLimitTier": "default_claude_max_5x",
                }
            }
        ),
    )
db = sqlite3.connect(os.path.join(root, "opencode.db"))
db.execute("PRAGMA journal_mode = wal")
db.execute(
    "CREATE TABLE IF NOT EXISTS credential (id text PRIMARY KEY, integration_id text, label text NOT NULL, value text NOT NULL, active integer, time_created integer NOT NULL)"
)
for row in (
    ("1", "opencode-go", "OpenCode Go", "stage", 1, 1),
    ("2", "opencode-go", "OpenCode Go", "stage-2", None, 2),
    ("3", "minimax", "MiniMax Token Plan", "sk-cp-stage", 1, 3),
):
    db.execute(
        "INSERT OR REPLACE INTO credential VALUES (?, ?, ?, ?, ?, ?)",
        row[:3] + (json.dumps({"type": "key", "key": row[3]}),) + row[4:],
    )
db.commit()
db.close()

OK = "HTTP/2 200 \r\ncontent-type: application/json\r\n\r\n"
write(
    "answers/codex",
    OK
    + """{"plan_type":"pro","rate_limit":{
 "primary_window":{"used_percent":0,"limit_window_seconds":18000,"reset_after_seconds":18000,"reset_at":@18000@},
 "secondary_window":{"used_percent":100,"limit_window_seconds":604800,"reset_after_seconds":190000,"reset_at":@190000@}},
 "credits":{"has_credits":true,"unlimited":false,"balance":"1250.5"}}""",
)
write(
    "answers/claude",
    OK
    + """{"five_hour":null,"limits":[
 {"kind":"weekly_all","percent_precise":36.2,"resets_at":"@353000Z@","scope":null},
 {"kind":"weekly_scoped","percent":12,"resets_at":"@353000Z@","scope":{"model":{"display_name":"Fable"}}}]}""",
)
write(
    "answers/opencode",
    OK
    + """{"usage":{"rolling":{"percent":78,"resetsAt":"@9000Z@"},
 "weekly":{"percent":14,"resetsAt":"@250000Z@"},"monthly":{"percent":55,"resetsAt":"@900000Z@"}}}""",
)
write(
    "answers/minimax",
    OK
    + """{"model_remains":[{"model_name":"general",
 "current_interval_status":1,"current_interval_remaining_percent":88,"end_time":@9000M@,
 "current_weekly_status":1,"current_weekly_remaining_percent":29,"weekly_end_time":@200000M@}],"base_resp":{"status_code":0}}""",
)

write(
    "bin/curl",
    """#!/usr/bin/env python3
import datetime, os, re, sys, time
root = %r
asked = re.search(r'url = "([^"]+)"', sys.stdin.read()).group(1)
name = next(n for h, n in (("chatgpt", "codex"), ("anthropic", "claude"), ("minimax", "minimax"), ("opencode", "opencode")) if h in asked)
with open(os.path.join(root, "asked"), "a") as f:
    f.write("%%d %%s\\n" %% (time.time(), name))
with open(os.path.join(root, "answers", name), newline="") as f:
    text = f.read()
if not text:
    sys.exit(6)
def date(m):
    at = int(time.time()) + int(m.group(1))
    return datetime.datetime.fromtimestamp(at, datetime.timezone.utc).strftime("%%Y-%%m-%%dT%%H:%%M:%%SZ") if m.group(2) == "Z" else str(at * 1000 if m.group(2) else at)
time.sleep(0.2)
sys.stdout.write(re.sub(r"@(\\d+)([ZM]?)@", date, text))
"""
    % root,
    0o755,
)
write(
    "env",
    "unset CODEX_HOME CLAUDE_CONFIG_DIR; export PATH=%s/bin:$PATH HOME=%s/home XDG_CONFIG_HOME=%s/home/.config OPENCODE_DB=%s/opencode.db\n"
    % (root, root, root, root),
)
