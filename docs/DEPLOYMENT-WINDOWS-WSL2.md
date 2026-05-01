# Windows WSL2 Deployment

This document describes how to deploy `openClaw-codex-bridge` on Windows with
WSL2 Ubuntu. Windows is only the desktop, Telegram client, and optional proxy
environment. OpenClaw, Codex CLI, Git, project state, and audit logs run inside
WSL2.

## 1. Install WSL2 Ubuntu

From an elevated Windows PowerShell:

```powershell
wsl --install -d Ubuntu-22.04
wsl --set-default-version 2
```

Then open Ubuntu:

```powershell
wsl -d Ubuntu-22.04
```

Install basic packages if needed:

```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl git build-essential python3 python3-venv python3-pip
```

## 2. Install OpenClaw and Codex CLI

Clone the repository and run the bootstrap script:

```bash
cd /mnt/<drive>/<path>/openClaw-codex-bridge
chmod +x scripts/setup_windows_openclaw_wsl.sh
./scripts/setup_windows_openclaw_wsl.sh
source ~/.profile
```

Verify:

```bash
openclaw --version
node --version
npm --version
codex --version
```

## 3. Log In to Codex CLI

```bash
codex login --device-auth
codex login status
```

Run a basic project check:

```bash
cd ~/openclaw-workspace/projects/current
codex
codex resume --last
```

## 4. Create Telegram Bot

Use BotFather to create a dedicated Windows/OpenClaw bot. Do not reuse a bot
token from another node.

Find your Telegram numeric user id by sending `/start` to the bot and checking
updates through the Bot API, or by using another trusted Telegram user-id
method.

Create a user-level env file:

```bash
mkdir -p ~/.config/openclaw
cp config/openclaw-ops.env.example ~/.config/openclaw/windows-openclaw.env
nano ~/.config/openclaw/windows-openclaw.env
```

Set:

```bash
TELEGRAM_BOT_TOKEN=<telegram-bot-token>
TELEGRAM_ALLOWED_USERS=<telegram-user-id>
TELEGRAM_HOME_CHANNEL=<telegram-user-id>
```

Do not commit this file.

## 5. Configure OpenClaw Gateway

Install or enable the gateway using the OpenClaw command appropriate for your
version:

```bash
openclaw onboard --install-daemon
# or
openclaw gateway install
```

If using a Windows proxy from WSL2, configure the current WSL default gateway
and proxy port:

```bash
WIN_HOST=$(ip route | awk '/default/ {print $3; exit}')
openclaw config patch --stdin <<EOF
{"proxy":{"enabled":true,"proxyUrl":"http://$WIN_HOST:<proxy-port>"}}
EOF
```

Start or restart:

```bash
openclaw gateway restart
openclaw gateway status
openclaw channels status --deep
```

## 6. Validate the Bridge

Inside WSL2:

```bash
python3 scripts/openclaw_ops.py status
python3 scripts/openclaw_ops.py diff
python3 scripts/openclaw_ops.py test "pytest"
```

From Telegram DM:

```text
/status
/run update a test note
/diff
/review
```

Expected behavior:

- `/run` returns a plan and waits for approval.
- No file writes happen before approval.
- Non-allowlisted Telegram users are rejected.
- Test commands outside `OPENCLAW_OPS_ALLOWED_TESTS` are rejected.

## 7. Keep Nodes Isolated

- Use a unique Telegram bot token per node.
- Keep Windows workspaces separate from Mac or other node workspaces.
- Do not reuse Mac Hermes state, `.hermes`, Codex sessions, or project
  directories.
- Use Git, Telegram summaries, or manual copy to transfer results between
  nodes.
