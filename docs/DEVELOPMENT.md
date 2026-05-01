# Development

This document explains the business scenarios, architecture, protocol adapter,
and extension points of `openClaw-codex-bridge`.

## Business Scenarios

- Mobile coding operations: send tasks from Telegram while the Windows machine
  keeps the WSL2 agent runtime online.
- Remote code review: request status, diff, review, and allowlisted tests
  without opening a remote desktop session.
- Human approval for risky work: plan first, then require per-task approval
  before writes or other high-risk actions.
- Node isolation: a Windows node does not read or reuse Mac Hermes state, Mac
  Codex sessions, or another node's workspace.

## Architecture

```text
Telegram command
  |
  v
OpenClaw Telegram gateway
  |
  v
openclaw_ops.py protocol adapter
  |
  +-- Codex CLI read-only planning/review
  +-- Codex CLI workspace-write after approval
  +-- Git status and diff summaries
  +-- Allowlisted test commands
  +-- Local task state and audit JSONL
```

Windows remains the desktop and Telegram client environment. The actual runtime
is WSL2 Ubuntu.

## Protocol Adapter

`scripts/openclaw_ops.py` implements the local protocol surface:

- `status`: node, WSL, project, Git branch, dirty state, and recent task.
- `run`: create task id, run read-only planning, enter `waiting_approval`.
- `review`: ask Codex for prioritized review findings without writing files.
- `diff`: summarize Git status, diff stats, and key files.
- `test`: execute exact commands from the allowlist only.
- `approve`: accept only the latest matching waiting task and run the approved
  stage.
- `reject`: mark a waiting task rejected.
- `revise`: regenerate a plan from human feedback.

State is stored under:

```bash
~/.local/state/windows-openclaw-ops
```

## Task Lifecycle

```text
created -> planned -> waiting_approval -> running -> completed
```

Exceptional states:

```text
rejected
failed
expired
```

Implementation rules:

- Each high-risk action must have one task id.
- Only the latest matching `waiting_approval` task can be approved.
- Approval TTL defaults to 1800 seconds.
- All command requests and execution results should be audited.

## Configuration

User-level environment:

```bash
~/.config/openclaw/windows-openclaw.env
```

Important variables:

```bash
OPENCLAW_OPS_NODE_NAME=windows-openclaw
OPENCLAW_OPS_PROJECT=<workspace-path>
OPENCLAW_OPS_APPROVAL_TTL_SECONDS=1800
OPENCLAW_OPS_ALLOWED_TESTS="npm test;npm run test;pytest;python -m pytest"
TELEGRAM_BOT_TOKEN=<telegram-bot-token>
TELEGRAM_ALLOWED_USERS=<telegram-user-id>
TELEGRAM_HOME_CHANNEL=<telegram-user-id>
```

OpenClaw config shape is version-dependent. Keep
`config/openclaw-windows-node.config.example.jsonc` as a reference, not as a
blind copy target.

## Testing Strategy

- Unit-style CLI checks: run `status`, `diff`, `test`, `run`, `reject`, and
  `revise` directly against a disposable Git workspace.
- Approval regression: verify wrong, expired, and non-latest task ids are
  rejected.
- Safety regression: verify destructive commands and non-allowlisted tests are
  rejected.
- Telegram integration: verify allowlist, `/status`, `/run` plan-only behavior,
  approval flow, and failure summaries.
- Isolation: verify each bot only sees its own workspace and uses a unique
  token.

## Extension Points

- Register the protocol adapter as OpenClaw custom commands or a channel skill.
- Add project switching through a pre-registered directory allowlist.
- Expand `/review` to support project-specific static checks.
- Forward OpenClaw native approval ids into local task audit records.
- Add optional integrations listed in `ROADMAP.md`.
