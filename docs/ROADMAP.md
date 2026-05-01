# Roadmap

This file lists planned or intentionally deferred work for
`openClaw-codex-bridge`.

## Deferred

- Claude CLI / ACP integration: useful as a future optional harness, but not
  part of v1. The v1 deployment path does not require Claude CLI and should not
  install it by default.
- Mac Hermes compatibility tests: Mac remains an external boundary for v1.
- Group chat support: DMs are the default. Groups require mention gating and
  stricter command policy.

## Planned

- Strict OpenClaw command bridge registration for the full Telegram command
  protocol.
- Project switching with a pre-approved workspace allowlist.
- Stronger audit records that bind OpenClaw native approval ids to local task
  ids.
- Project-specific review and test profiles.
- Packaged install command for repeatable Windows WSL2 bootstrap.

## Non-Goals for v1

- Automatic synchronization between Windows and Mac nodes.
- Arbitrary shell execution from Telegram.
- Automatic deploys or database migrations.
- Storing tokens or API keys in the repository.
