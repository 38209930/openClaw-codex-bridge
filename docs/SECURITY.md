# Security

`openClaw-codex-bridge` is designed for a single-operator remote coding node.
Treat Telegram access as remote command access to your local workspace.

## Secrets

Never commit:

- Telegram bot tokens
- OpenAI or model provider API keys
- OpenClaw gateway tokens
- App secrets
- SSH keys or Git credentials

Use user-level files such as:

```bash
~/.config/openclaw/windows-openclaw.env
~/.config/openclaw/openclaw-gateway.env
```

Repository files must only contain placeholders such as
`<telegram-bot-token>` and `<telegram-user-id>`.

## Telegram Access Control

- Use a dedicated bot token for each node.
- Use numeric user-id allowlists for DMs.
- Keep groups disabled by default.
- If groups are enabled later, require mentions and restrict commands.
- Do not reuse a Mac or production bot token on a Windows test node.

## Approval Policy

High-risk actions require approval:

- Writing files
- Running non-trivial commands
- Committing
- Pushing
- Deploying
- Database migrations
- Destructive filesystem operations

Approval defaults:

- Every high-risk action has one task id.
- Only the latest matching waiting task can be approved.
- Approval expires after 30 minutes.
- Approvals, rejections, commands, exit codes, and summaries are audited.

## Denied Commands

The adapter rejects dangerous command patterns by default, including:

```text
rm -rf
git reset --hard
git push --force
database migration
deploy
```

Use explicit test allowlists instead of arbitrary shell execution.

## Audit Logs

Audit logs should capture:

- Timestamp
- Node name
- Telegram user id or operator identity when available
- Command
- Task id
- Approval decision
- Executed command
- Exit code
- Short result summary

Keep audit logs local unless you intentionally export them.

## Node Isolation

- Windows node state stays in the Windows WSL2 workspace.
- Do not read Mac `.hermes`, Mac Codex sessions, or Mac project state.
- Transfer work between nodes through Git, patch files, or human-reviewed
  summaries.
