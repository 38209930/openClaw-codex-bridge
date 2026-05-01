#!/usr/bin/env python3
"""Windows OpenClaw Telegram ops adapter.

This script is intentionally small and stateful. It is designed to be called
from OpenClaw Telegram custom commands or manually inside WSL2.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import shutil
import subprocess
import sys
import time
from typing import Any


NODE_NAME = os.environ.get("OPENCLAW_OPS_NODE_NAME", "windows-openclaw")
UTC = dt.timezone.utc
STATE_DIR = Path(
    os.environ.get(
        "OPENCLAW_OPS_STATE_DIR",
        Path.home() / ".local" / "state" / "windows-openclaw-ops",
    )
)
DEFAULT_PROJECT = Path(os.environ.get("OPENCLAW_OPS_PROJECT", os.getcwd())).expanduser()
APPROVAL_TTL_SECONDS = int(os.environ.get("OPENCLAW_OPS_APPROVAL_TTL_SECONDS", "1800"))
COMMAND_TIMEOUT_SECONDS = int(os.environ.get("OPENCLAW_OPS_COMMAND_TIMEOUT_SECONDS", "600"))
CODEX_MODEL = os.environ.get("OPENCLAW_OPS_CODEX_MODEL")

DEFAULT_ALLOWED_TESTS = [
    "npm test",
    "npm run test",
    "pnpm test",
    "pytest",
    "python -m pytest",
]

DANGEROUS_PATTERNS = [
    re.compile(r"\brm\s+-rf\b", re.IGNORECASE),
    re.compile(r"\bgit\s+reset\s+--hard\b", re.IGNORECASE),
    re.compile(r"\bgit\s+push\b.*\s(-f|--force)(\s|$)", re.IGNORECASE),
    re.compile(r"\b(drop|truncate)\s+database\b", re.IGNORECASE),
    re.compile(r"\b(database|schema)\s+migrat(e|ion)\b", re.IGNORECASE),
    re.compile(r"\b(kubectl|helm)\s+(apply|delete|upgrade)\b", re.IGNORECASE),
    re.compile(r"\b(terraform|tofu)\s+apply\b", re.IGNORECASE),
    re.compile(r"\b(fly|vercel|netlify|wrangler)\s+deploy\b", re.IGNORECASE),
]


def now_utc() -> str:
    return dt.datetime.now(UTC).replace(microsecond=0).isoformat()


def parse_ts(value: str) -> dt.datetime:
    return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))


def state_paths(state_dir: Path) -> tuple[Path, Path]:
    return state_dir / "tasks.json", state_dir / "audit.jsonl"


def ensure_state_dir(state_dir: Path) -> None:
    state_dir.mkdir(parents=True, exist_ok=True)


def load_tasks(state_dir: Path) -> dict[str, Any]:
    tasks_path, _ = state_paths(state_dir)
    if not tasks_path.exists():
        return {"tasks": []}
    with tasks_path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def save_tasks(state_dir: Path, data: dict[str, Any]) -> None:
    ensure_state_dir(state_dir)
    tasks_path, _ = state_paths(state_dir)
    tmp_path = tasks_path.with_suffix(".tmp")
    with tmp_path.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, sort_keys=True)
        handle.write("\n")
    tmp_path.replace(tasks_path)


def audit(state_dir: Path, event: str, **details: Any) -> None:
    ensure_state_dir(state_dir)
    _, audit_path = state_paths(state_dir)
    record = {"ts": now_utc(), "node": NODE_NAME, "event": event, **details}
    with audit_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, sort_keys=True) + "\n")


def run_process(
    argv: list[str],
    cwd: Path,
    timeout: int = COMMAND_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    started = time.time()
    try:
        proc = subprocess.run(
            argv,
            cwd=str(cwd),
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=timeout,
            check=False,
        )
        return {
            "argv": argv,
            "exit_code": proc.returncode,
            "duration_seconds": round(time.time() - started, 2),
            "output": proc.stdout or "",
        }
    except (FileNotFoundError, PermissionError, OSError) as exc:
        return {
            "argv": argv,
            "exit_code": 127,
            "duration_seconds": round(time.time() - started, 2),
            "output": str(exc),
        }
    except subprocess.TimeoutExpired as exc:
        return {
            "argv": argv,
            "exit_code": 124,
            "duration_seconds": round(time.time() - started, 2),
            "output": (exc.stdout or "") + f"\nTimed out after {timeout} seconds.",
        }


def compact_output(text: str, max_lines: int = 24) -> str:
    lines = [line.rstrip() for line in text.splitlines()]
    if len(lines) <= max_lines:
        return "\n".join(lines)
    head = lines[: max_lines // 2]
    tail = lines[-(max_lines // 2) :]
    return "\n".join(head + [f"... omitted {len(lines) - len(head) - len(tail)} lines ..."] + tail)


def allowed_tests() -> list[str]:
    raw = os.environ.get("OPENCLAW_OPS_ALLOWED_TESTS")
    if not raw:
        return DEFAULT_ALLOWED_TESTS
    return [item.strip() for item in raw.split(";") if item.strip()]


def is_dangerous(text: str) -> str | None:
    for pattern in DANGEROUS_PATTERNS:
        if pattern.search(text):
            return pattern.pattern
    return None


def git_value(project: Path, *args: str) -> str:
    result = run_process(["git", *args], project, timeout=15)
    if result["exit_code"] != 0:
        return "unavailable"
    return result["output"].strip() or "unavailable"


def git_dirty(project: Path) -> tuple[bool, str]:
    result = run_process(["git", "status", "--short"], project, timeout=15)
    output = result["output"].strip()
    return bool(output), output


def expire_old_tasks(data: dict[str, Any], state_dir: Path) -> None:
    changed = False
    current = dt.datetime.now(UTC)
    for task in data.get("tasks", []):
        if task.get("status") != "waiting_approval":
            continue
        expires_at = parse_ts(task["expires_at"])
        if expires_at <= current:
            task["status"] = "expired"
            task["updated_at"] = now_utc()
            audit(state_dir, "task_expired", task_id=task["task_id"])
            changed = True
    if changed:
        save_tasks(state_dir, data)


def recent_tasks(data: dict[str, Any], limit: int = 5) -> list[dict[str, Any]]:
    return list(reversed(data.get("tasks", [])[-limit:]))


def latest_waiting_task(data: dict[str, Any]) -> dict[str, Any] | None:
    for task in reversed(data.get("tasks", [])):
        if task.get("status") == "waiting_approval":
            return task
    return None


def new_task_id() -> str:
    stamp = dt.datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    return f"woc-{stamp}-{secrets.token_hex(3)}"


def codex_base_args(project: Path, sandbox: str) -> list[str]:
    args = ["codex", "exec", "-C", str(project), "-s", sandbox, "-a", "never"]
    if CODEX_MODEL:
        args.extend(["-m", CODEX_MODEL])
    return args


def codex_plan(project: Path, task_text: str) -> dict[str, Any]:
    prompt = (
        "You are preparing a remote-approved coding task. "
        "Do not edit files, run mutating commands, commit, push, deploy, or use secrets. "
        "Return a concise plan with risks and expected file changes for this task:\n\n"
        f"{task_text}"
    )
    return run_process(codex_base_args(project, "read-only") + [prompt], project)


def codex_apply(project: Path, task_text: str, task_id: str) -> dict[str, Any]:
    prompt = (
        f"Task {task_id} has been approved by the Telegram operator. "
        "Implement only the approved task. Do not commit, push, deploy, run database "
        "migrations, or execute destructive commands. Summarize files changed and tests run.\n\n"
        f"{task_text}"
    )
    return run_process(codex_base_args(project, "workspace-write") + [prompt], project)


def cmd_status(args: argparse.Namespace) -> int:
    project = args.project.expanduser().resolve()
    data = load_tasks(args.state_dir)
    expire_old_tasks(data, args.state_dir)
    branch = git_value(project, "rev-parse", "--abbrev-ref", "HEAD")
    dirty, dirty_text = git_dirty(project)
    openclaw = run_process(["openclaw", "--version"], project, timeout=20)
    codex = run_process(["codex", "login", "status"], project, timeout=20)
    if shutil.which("sh"):
        wsl = run_process(["sh", "-lc", "printf '%s' \"${WSL_DISTRO_NAME:-not-wsl}\""], project, timeout=10)
        wsl_name = wsl["output"].strip() or "unknown"
    else:
        wsl_name = "not-wsl"

    lines = [
        f"node: {NODE_NAME}",
        f"wsl: {wsl_name}",
        f"project: {project}",
        f"branch: {branch}",
        f"dirty: {'yes' if dirty else 'no'}",
        f"openclaw: {'ok' if openclaw['exit_code'] == 0 else 'missing'} {openclaw['output'].strip()}",
        f"codex_auth: {'ok' if codex['exit_code'] == 0 else 'check-login'}",
        "recent_tasks:",
    ]
    for task in recent_tasks(data):
        lines.append(
            f"- {task['task_id']} {task['status']} created={task['created_at']} "
            f"task={task['task'][:80]}"
        )
    if dirty_text:
        lines.extend(["dirty_files:", compact_output(dirty_text, max_lines=12)])
    print("\n".join(lines))
    audit(args.state_dir, "status", project=str(project), dirty=dirty, branch=branch)
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    project = args.project.expanduser().resolve()
    blocked_by = is_dangerous(args.task)
    if blocked_by:
        audit(args.state_dir, "run_rejected_dangerous", task=args.task, pattern=blocked_by)
        print(f"rejected: task contains a forbidden high-risk pattern: {blocked_by}")
        return 2

    data = load_tasks(args.state_dir)
    expire_old_tasks(data, args.state_dir)
    task_id = new_task_id()
    created_at = now_utc()
    expires_at = (
        dt.datetime.now(UTC) + dt.timedelta(seconds=APPROVAL_TTL_SECONDS)
    ).replace(microsecond=0).isoformat()

    task = {
        "task_id": task_id,
        "task": args.task,
        "status": "created",
        "created_at": created_at,
        "updated_at": created_at,
        "expires_at": expires_at,
        "project": str(project),
    }
    data.setdefault("tasks", []).append(task)
    save_tasks(args.state_dir, data)
    audit(args.state_dir, "task_created", task_id=task_id, task=args.task, project=str(project))

    task["status"] = "planned"
    task["updated_at"] = now_utc()
    plan_result = codex_plan(project, args.task)
    task["plan_exit_code"] = plan_result["exit_code"]
    task["plan_summary"] = compact_output(plan_result["output"])
    task["status"] = "waiting_approval" if plan_result["exit_code"] == 0 else "failed"
    task["updated_at"] = now_utc()
    save_tasks(args.state_dir, data)
    audit(
        args.state_dir,
        "task_planned",
        task_id=task_id,
        exit_code=plan_result["exit_code"],
        status=task["status"],
    )

    print(f"task_id: {task_id}")
    print(f"status: {task['status']}")
    print(f"expires_at: {expires_at}")
    print("plan:")
    print(task["plan_summary"])
    if task["status"] == "waiting_approval":
        print(f"\napprove with: /approve {task_id}")
    return 0 if plan_result["exit_code"] == 0 else plan_result["exit_code"]


def cmd_review(args: argparse.Namespace) -> int:
    project = args.project.expanduser().resolve()
    prompt = (
        "Review the current working tree. Prioritize correctness bugs, security risks, "
        "behavioral regressions, and missing tests. Do not edit files. Return findings first."
    )
    result = run_process(codex_base_args(project, "read-only") + [prompt], project)
    audit(args.state_dir, "review", project=str(project), exit_code=result["exit_code"])
    print(compact_output(result["output"], max_lines=args.lines))
    return int(result["exit_code"])


def cmd_diff(args: argparse.Namespace) -> int:
    project = args.project.expanduser().resolve()
    status = run_process(["git", "status", "--short"], project, timeout=20)
    stat = run_process(["git", "diff", "--stat"], project, timeout=20)
    names = run_process(["git", "diff", "--name-only"], project, timeout=20)
    audit(args.state_dir, "diff", project=str(project), exit_code=status["exit_code"])
    print("status:")
    print(status["output"].strip() or "clean")
    print("\ndiff_stat:")
    print(stat["output"].strip() or "no unstaged diff")
    print("\nkey_files:")
    print(names["output"].strip() or "none")
    return max(int(status["exit_code"]), int(stat["exit_code"]), int(names["exit_code"]))


def cmd_test(args: argparse.Namespace) -> int:
    project = args.project.expanduser().resolve()
    command = args.command or DEFAULT_ALLOWED_TESTS[0]
    allowed = allowed_tests()
    blocked_by = is_dangerous(command)
    if blocked_by:
        audit(args.state_dir, "test_rejected_dangerous", command=command, pattern=blocked_by)
        print(f"rejected: command contains a forbidden pattern: {blocked_by}")
        return 2
    if command not in allowed:
        audit(args.state_dir, "test_rejected_not_allowed", command=command, allowed=allowed)
        print("rejected: test command is not in OPENCLAW_OPS_ALLOWED_TESTS")
        print("allowed:")
        for item in allowed:
            print(f"- {item}")
        return 2
    result = run_process(shlex.split(command), project)
    audit(
        args.state_dir,
        "test",
        command=command,
        project=str(project),
        exit_code=result["exit_code"],
    )
    print(f"command: {command}")
    print(f"exit_code: {result['exit_code']}")
    print("output:")
    print(compact_output(result["output"], max_lines=args.lines))
    return int(result["exit_code"])


def cmd_approve(args: argparse.Namespace) -> int:
    data = load_tasks(args.state_dir)
    expire_old_tasks(data, args.state_dir)
    task = latest_waiting_task(data)
    if not task or task["task_id"] != args.task_id:
        audit(args.state_dir, "approve_rejected", task_id=args.task_id, reason="not_latest_waiting_task")
        print("rejected: approval only applies to the latest waiting_approval task")
        return 2

    project = Path(task["project"]).expanduser().resolve()
    task["status"] = "running"
    task["approved_at"] = now_utc()
    task["updated_at"] = task["approved_at"]
    save_tasks(args.state_dir, data)
    audit(args.state_dir, "task_approved", task_id=args.task_id, project=str(project))

    result = codex_apply(project, task["task"], task["task_id"])
    task["status"] = "completed" if result["exit_code"] == 0 else "failed"
    task["updated_at"] = now_utc()
    task["run_exit_code"] = result["exit_code"]
    task["run_summary"] = compact_output(result["output"])
    save_tasks(args.state_dir, data)
    audit(
        args.state_dir,
        "task_finished",
        task_id=args.task_id,
        status=task["status"],
        exit_code=result["exit_code"],
    )
    print(f"task_id: {args.task_id}")
    print(f"status: {task['status']}")
    print(f"exit_code: {result['exit_code']}")
    print("summary:")
    print(task["run_summary"])
    return int(result["exit_code"])


def cmd_reject(args: argparse.Namespace) -> int:
    data = load_tasks(args.state_dir)
    expire_old_tasks(data, args.state_dir)
    task = latest_waiting_task(data)
    if not task or task["task_id"] != args.task_id:
        audit(args.state_dir, "reject_rejected", task_id=args.task_id, reason="not_latest_waiting_task")
        print("rejected: reject only applies to the latest waiting_approval task")
        return 2
    task["status"] = "rejected"
    task["updated_at"] = now_utc()
    save_tasks(args.state_dir, data)
    audit(args.state_dir, "task_rejected", task_id=args.task_id)
    print(f"task_id: {args.task_id}")
    print("status: rejected")
    return 0


def cmd_revise(args: argparse.Namespace) -> int:
    data = load_tasks(args.state_dir)
    expire_old_tasks(data, args.state_dir)
    task = latest_waiting_task(data)
    if not task or task["task_id"] != args.task_id:
        audit(args.state_dir, "revise_rejected", task_id=args.task_id, reason="not_latest_waiting_task")
        print("rejected: revise only applies to the latest waiting_approval task")
        return 2
    project = Path(task["project"]).expanduser().resolve()
    task["task"] = f"{task['task']}\n\nRevision request:\n{args.message}"
    task["updated_at"] = now_utc()
    plan_result = codex_plan(project, task["task"])
    task["plan_exit_code"] = plan_result["exit_code"]
    task["plan_summary"] = compact_output(plan_result["output"])
    task["status"] = "waiting_approval" if plan_result["exit_code"] == 0 else "failed"
    task["expires_at"] = (
        dt.datetime.now(UTC) + dt.timedelta(seconds=APPROVAL_TTL_SECONDS)
    ).replace(microsecond=0).isoformat()
    save_tasks(args.state_dir, data)
    audit(args.state_dir, "task_revised", task_id=args.task_id, exit_code=plan_result["exit_code"])
    print(f"task_id: {args.task_id}")
    print(f"status: {task['status']}")
    print("plan:")
    print(task["plan_summary"])
    return int(plan_result["exit_code"])


def cmd_expire(args: argparse.Namespace) -> int:
    data = load_tasks(args.state_dir)
    expire_old_tasks(data, args.state_dir)
    waiting = [task["task_id"] for task in data.get("tasks", []) if task.get("status") == "waiting_approval"]
    print("waiting_approval:")
    print("\n".join(waiting) if waiting else "none")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Windows OpenClaw Telegram ops adapter")
    parser.add_argument("--project", type=Path, default=DEFAULT_PROJECT)
    parser.add_argument("--state-dir", type=Path, default=STATE_DIR)
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("status").set_defaults(func=cmd_status)

    run = sub.add_parser("run")
    run.add_argument("task", nargs="+")
    run.set_defaults(func=lambda args: cmd_run(with_joined_task(args)))

    review = sub.add_parser("review")
    review.add_argument("--lines", type=int, default=40)
    review.set_defaults(func=cmd_review)

    sub.add_parser("diff").set_defaults(func=cmd_diff)

    test = sub.add_parser("test")
    test.add_argument("command", nargs="?")
    test.add_argument("--lines", type=int, default=60)
    test.set_defaults(func=cmd_test)

    approve = sub.add_parser("approve")
    approve.add_argument("task_id")
    approve.set_defaults(func=cmd_approve)

    reject = sub.add_parser("reject")
    reject.add_argument("task_id")
    reject.set_defaults(func=cmd_reject)

    revise = sub.add_parser("revise")
    revise.add_argument("task_id")
    revise.add_argument("message", nargs="+")
    revise.set_defaults(func=lambda args: cmd_revise(with_joined_message(args)))

    sub.add_parser("expire").set_defaults(func=cmd_expire)
    return parser


def with_joined_task(args: argparse.Namespace) -> argparse.Namespace:
    args.task = " ".join(args.task)
    return args


def with_joined_message(args: argparse.Namespace) -> argparse.Namespace:
    args.message = " ".join(args.message)
    return args


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    if shutil.which("git") is None:
        print("warning: git not found in PATH", file=sys.stderr)
    parser = build_parser()
    args = parser.parse_args()
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
