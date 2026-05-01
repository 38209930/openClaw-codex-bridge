# Usage

This guide is for operating an already deployed `openClaw-codex-bridge` node
from Telegram and WSL2.

## Daily Checks

Run inside WSL2 Ubuntu:

```bash
source ~/.profile
codex login status
openclaw gateway status
openclaw channels status --deep
python3 scripts/openclaw_ops.py status
```

Expected:

- Codex CLI is logged in.
- OpenClaw gateway is running and reachable.
- Telegram channel is running in polling mode.
- The current project path, Git branch, dirty state, and recent task summary are
  visible.

## Telegram Command Protocol

```text
/status
/run <task>
/review
/diff
/test [cmd]
/approve <task_id>
/reject <task_id>
/revise <task_id> <message>
```

Command behavior:

- `/status` returns node name, current project, branch, dirty state, and recent
  task information.
- `/run <task>` creates a task and asks the agent for a plan, risks, and
  expected changes. It should not write files by default.
- `/review` runs a code review or static check and returns prioritized findings.
- `/diff` returns `git status --short`, diff stats, and key changed files.
- `/test [cmd]` runs only a configured allowlist command and returns pass/fail,
  exit code, and key logs.
- `/approve <task_id>` allows the latest matching waiting task to enter its
  high-risk stage.
- `/reject <task_id>` cancels a waiting task.
- `/revise <task_id> <message>` asks the agent to adjust the plan without
  entering the write stage.

## Task State Machine

```text
created -> planned -> waiting_approval -> running -> completed
```

Exceptional states:

```text
rejected
failed
expired
```

Approval defaults:

- Every high-risk action must be tied to one task id.
- `/approve` only applies to the latest `waiting_approval` task with the same
  task id.
- Waiting approvals expire after 30 minutes.
- Commands, approvals, rejections, exit codes, and summaries are written to the
  local audit log.

## Local CLI Usage

The protocol adapter can also be used directly:

```bash
python3 scripts/openclaw_ops.py status
python3 scripts/openclaw_ops.py run "update the test note"
python3 scripts/openclaw_ops.py diff
python3 scripts/openclaw_ops.py review
python3 scripts/openclaw_ops.py test "pytest"
python3 scripts/openclaw_ops.py approve <task_id>
```

Use exact test commands from `OPENCLAW_OPS_ALLOWED_TESTS`. Other commands are
rejected.

## Troubleshooting

- Telegram disconnected: wait 30 to 60 seconds, then rerun
  `openclaw channels status --deep`.
- Telegram API timeout: check proxy reachability from WSL2 and update
  `proxy.proxyUrl` if the Windows host IP or proxy port changed.
- Codex not logged in: run `codex login --device-auth`.
- Gateway missing env vars: check `~/.config/openclaw/windows-openclaw.env` and
  the systemd user service environment file.
- Wrong task id: rerun `/status` or inspect the state file to find the latest
  waiting task.
