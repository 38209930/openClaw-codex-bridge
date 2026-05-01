# openClaw-codex-bridge

`openClaw-codex-bridge` is a Windows + WSL2 deployment template that connects
OpenClaw, Codex CLI, and Telegram into a controlled remote coding workflow.

The goal is simple: send tasks from Telegram, let an agent produce a plan or
review summary, and require explicit approval before high-risk actions such as
writing files, running selected tests, committing, pushing, or deploying.

## What It Does

- Runs OpenClaw inside WSL2 Ubuntu while Windows stays the desktop and Telegram
  client environment.
- Installs and verifies Codex CLI in the same WSL2 environment.
- Exposes a consistent Telegram command protocol for status, run, review, diff,
  test, approval, rejection, and revision.
- Keeps secrets outside the repository in user-level env files.
- Stores local task state and audit logs for commands, approvals, exit codes,
  and summaries.
- Keeps Windows and Mac or other nodes isolated by design.

## Architecture

```text
Telegram DM
  |
  v
OpenClaw Telegram channel
  |
  v
OpenClaw Gateway in WSL2 Ubuntu
  |
  +-- Codex CLI / OpenClaw agent flow
  |
  +-- openclaw_ops.py protocol adapter
  |
  +-- Local workspace, task state, audit logs
```

## Quick Start

1. Install WSL2 Ubuntu on Windows.
2. Clone this repository into a Windows or WSL-accessible project directory.
3. Run the WSL bootstrap script:

```bash
cd /mnt/<drive>/<path>/openClaw-codex-bridge
chmod +x scripts/setup_windows_openclaw_wsl.sh
./scripts/setup_windows_openclaw_wsl.sh
```

4. Log in to Codex CLI:

```bash
codex login --device-auth
codex login status
```

5. Create a Telegram bot with BotFather and put secrets in a user-level env
   file, not in this repository:

```bash
mkdir -p ~/.config/openclaw
nano ~/.config/openclaw/windows-openclaw.env
```

Use `config/openclaw-ops.env.example` as the template.

6. Install/start the OpenClaw gateway and validate:

```bash
openclaw gateway status
openclaw channels status --deep
python3 scripts/openclaw_ops.py status
```

## Telegram Commands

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

By default, `/run` should create a plan and wait for approval before entering a
high-risk stage.

## Documentation

- [Usage](docs/USAGE.md)
- [Windows WSL2 Deployment](docs/DEPLOYMENT-WINDOWS-WSL2.md)
- [Development](docs/DEVELOPMENT.md)
- [Security](docs/SECURITY.md)
- [Roadmap](docs/ROADMAP.md)

## Author

Contact: `38209930@qq.com`

## License

MIT. See [LICENSE](LICENSE).
