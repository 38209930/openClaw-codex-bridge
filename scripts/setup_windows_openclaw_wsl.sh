#!/usr/bin/env bash
set -euo pipefail

# Bootstrap helper for the openClaw-codex-bridge Windows + Telegram + Codex CLI node.
# Run inside WSL2 Ubuntu. It installs user-level tooling and never writes
# Telegram/OpenAI secrets into the project repository.

OPENCLAW_PREFIX="${OPENCLAW_PREFIX:-$HOME/.local/openclaw-cli}"
OPENCLAW_WORKSPACE_DIR="${OPENCLAW_WORKSPACE_DIR:-$HOME/openclaw-workspace}"
OPENCLAW_NODE_VERSION="${OPENCLAW_NODE_VERSION:-22.22.0}"
INSTALL_SYSTEM_PACKAGES="${INSTALL_SYSTEM_PACKAGES:-0}"

if ! grep -qi microsoft /proc/version 2>/dev/null; then
  echo "This script is intended to run inside WSL2 Ubuntu." >&2
  exit 2
fi

if [ "$INSTALL_SYSTEM_PACKAGES" = "1" ]; then
  if sudo -n true >/dev/null 2>&1; then
    sudo apt-get update
    sudo apt-get install -y ca-certificates curl gnupg git build-essential python3 python3-venv python3-pip
  else
    echo "Skipping apt packages because sudo requires a password." >&2
  fi
fi

for required in curl git python3; do
  if ! command -v "$required" >/dev/null 2>&1; then
    echo "Missing required command: $required" >&2
    echo "Install it in WSL Ubuntu, then rerun this script." >&2
    exit 1
  fi
done

mkdir -p "$OPENCLAW_WORKSPACE_DIR/projects" "$OPENCLAW_WORKSPACE_DIR/memory" "$OPENCLAW_WORKSPACE_DIR/docs"

export OPENCLAW_NODE_VERSION
curl -fsSL --proto '=https' --tlsv1.2 https://openclaw.ai/install-cli.sh \
  | bash -s -- --prefix "$OPENCLAW_PREFIX"

export PATH="$OPENCLAW_PREFIX/tools/node/bin:$OPENCLAW_PREFIX/bin:$PATH"
npm install -g @openai/codex@latest

profile="$HOME/.profile"
start="# >>> windows-openclaw-codex path >>>"
end="# <<< windows-openclaw-codex path <<<"
block="$start
export PATH=\"$OPENCLAW_PREFIX/tools/node/bin:$OPENCLAW_PREFIX/bin:\$PATH\"
$end"
touch "$profile"
if grep -Fq "$start" "$profile"; then
  tmp="$(mktemp)"
  awk -v start="$start" -v end="$end" -v block="$block" '
    $0 == start { print block; skip=1; next }
    $0 == end { skip=0; next }
    !skip { print }
  ' "$profile" > "$tmp"
  mv "$tmp" "$profile"
else
  printf "\n%s\n" "$block" >> "$profile"
fi

echo "== versions =="
node --version
npm --version
codex --version || true
openclaw --version || true

echo
echo "Next manual steps:"
echo "1. Run: codex login --device-auth"
echo "2. Run: codex login status"
echo "3. Put Telegram/OpenAI secrets in ~/.config/openclaw/windows-openclaw.env"
echo "4. Run: openclaw onboard --install-daemon or openclaw gateway install"
echo "5. Start or restart the OpenClaw gateway."
