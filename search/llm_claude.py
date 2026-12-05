"""Search-track proposer for OpenEvolve (S0): claude-opus-5-5 through the local `claude` CLI with every tool disabled,
plugged in through OpenEvolve's documented `llm.models[].init_client` hook. Ported from Vidur-RL EXP102
(evolve/oe102/llm102.py + evolve/proposer.py ClaudeCodeProposer._once), without the SSH relay, because our evaluator
runs on the same Mac.

* Command: `claude -p --tools "" --system-prompt ... --model claude-opus-5-5 --output-format json
  --no-session-persistence --strict-mcp-config`, in an empty temporary directory, with CLAUDE_CODE_OAUTH_TOKEN from
  ~/.config/decode-chassis/claude_oauth_token if the environment lacks it (the token is never logged).
* At most 4 calls at once across all OpenEvolve worker processes (file-lock slots in <run>/slots/).
* A usage limit writes <run>/USAGE_LIMIT. The runner stops and saves its accepted population.
  Codex gpt-6.2-sol is used instead only if OE_ALLOW_CODEX=1 (set by the launcher only while Claude is
  limited, per AGENTS.md).
* Every call is logged to <run>/llm_calls.jsonl (id, seed, seconds, tokens, error; never the token).
"""
from __future__ import annotations

import asyncio
import fcntl
import json
import os
import subprocess
import tempfile
import time
import uuid
from pathlib import Path
from typing import Dict, List

from openevolve.llm.base import LLMInterface

MODEL = "claude-opus-5-5"
CODEX_MODEL = "gpt-6.2-sol"
MAX_CONCURRENT = 4
TIMEOUT_S = 1800
TOKEN_FILE = Path.home() / ".config" / "decode-chassis" / "claude_oauth_token"


class UsageLimitError(RuntimeError):
    pass


class Stopped(RuntimeError):
    pass


def stop_reason(directory: Path) -> str | None:
    deadline = os.environ.get("OE_DEADLINE")
    if deadline and time.time() >= float(deadline):
        return "deadline: the run's wall-clock budget is spent"
    if (directory / "STOP").exists():
        return "STOP"
    if (directory / "USAGE_LIMIT").exists() and os.environ.get("OE_ALLOW_CODEX") != "1":
        return "USAGE_LIMIT"
    return None


def _env() -> dict:
    env = {k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")}
    for k in ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_CODE_SESSION_ID", "CLAUDE_CODE_CHILD_SESSION"):
        env.pop(k, None)   # allow running from inside an agent session
    if not env.get("CLAUDE_CODE_OAUTH_TOKEN") and TOKEN_FILE.exists():
        env["CLAUDE_CODE_OAUTH_TOKEN"] = TOKEN_FILE.read_text().strip()
    return env


def _invoke(cmd, user, timeout, cwd, stop_check):
    expires = time.monotonic() + timeout
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True, cwd=cwd, env=_env()) as proc:
        try:
            while True:
                why = stop_check() if stop_check is not None else None
                if why:
                    raise Stopped(why)
                remaining = expires - time.monotonic()
                if remaining <= 0:
                    raise subprocess.TimeoutExpired(cmd, timeout)
                try:
                    stdout, stderr = proc.communicate(input=user, timeout=min(0.25, remaining))
                except subprocess.TimeoutExpired:
                    user = None  # communicate keeps the original input and partial output.
                    continue
                return subprocess.CompletedProcess(cmd, proc.returncode, stdout, stderr)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate()


def claude_once(system: str, user: str, timeout: int = TIMEOUT_S, model: str = MODEL, stop_check=None) -> dict:
    cmd = ["claude", "-p", "--tools", "", "--system-prompt", system, "--model", model, "--output-format", "json",
           "--no-session-persistence", "--strict-mcp-config"]
    # The CLI's auto-update briefly removes the binary (EXP05 lost 39 proposals to that on 2026-12-05); wait it out.
    for attempt in range(10):
        try:
            with tempfile.TemporaryDirectory(prefix="oe_claude_") as cwd:
                proc = _invoke(cmd, user, timeout, cwd, stop_check)
            break
        except FileNotFoundError:
            if attempt == 9:
                raise
            time.sleep(30)
    try:
        out = json.loads(proc.stdout)
    except json.JSONDecodeError:
        tail = (proc.stderr or proc.stdout)[-500:]
        if "limit" in tail.lower():
            raise UsageLimitError(tail[:300]) from None
        raise RuntimeError(f"claude exited {proc.returncode}: {tail}") from None
    if out.get("is_error"):
        msg = str(out.get("result", ""))
        if "limit" in msg.lower():
            raise UsageLimitError(msg[:300])
        raise RuntimeError(f"claude error: {msg[:500]}")
    return out


def codex_once(system: str, user: str, timeout: int = TIMEOUT_S, stop_check=None) -> dict:
    with tempfile.TemporaryDirectory(prefix="oe_codex_") as cwd:
        last = Path(cwd) / "last.txt"
        cmd = ["codex", "exec", "-m", CODEX_MODEL, "--skip-git-repo-check", "-s", "read-only",
               "--output-last-message", str(last), "-C", cwd, "-"]
        proc = _invoke(cmd, f"{system}\n\n{user}", timeout, cwd, stop_check)
        if proc.returncode != 0 or not last.exists():
            raise RuntimeError(f"codex exited {proc.returncode}: {(proc.stderr or proc.stdout)[-500:]}")
        return {"result": last.read_text(), "usage": {}, "backend": "codex"}


class _Slot:
    """Cross-process semaphore: hold one of MAX_CONCURRENT lock files."""

    def __init__(self, d: Path):
        self.d = d
        d.mkdir(parents=True, exist_ok=True)
        self.fh = None

    def __enter__(self):
        while True:
            for i in range(MAX_CONCURRENT):
                fh = open(self.d / f"slot{i}", "a")
                try:
                    fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    self.fh = fh
                    return self
                except BlockingIOError:
                    fh.close()
            time.sleep(1.0)

    def __exit__(self, *a):
        fcntl.flock(self.fh, fcntl.LOCK_UN)
        self.fh.close()


class ClaudeCLI(LLMInterface):
    def __init__(self, model_cfg=None, run_dir: str | None = None):
        self.model = getattr(model_cfg, "name", None) or MODEL
        if self.model != MODEL:
            raise ValueError(f"the search track uses {MODEL}; config asks for {self.model}")
        self.dir = Path(run_dir or os.environ["OE_RUN_DIR"])
        self.dir.mkdir(parents=True, exist_ok=True)
        self.log = self.dir / "llm_calls.jsonl"

    async def generate(self, prompt: str, **kwargs) -> str:
        return await self.generate_with_context(kwargs.pop("system_message", "") or "",
                                                [{"role": "user", "content": prompt}], **kwargs)

    async def generate_with_context(self, system_message: str, messages: List[Dict[str, str]], **kwargs) -> str:
        user = "\n\n".join(m.get("content", "") for m in messages if m.get("role") == "user")
        return await asyncio.get_event_loop().run_in_executor(None, self._call, system_message, user, kwargs.get("seed"))

    def _call(self, system: str, user: str, seed) -> str:
        rid, t0 = uuid.uuid4().hex[:16], time.time()
        rec = {"id": rid, "seed": seed, "t0": t0, "pid": os.getpid(), "user_chars": len(user)}
        try:
            with _Slot(self.dir / "slots"):
                why = stop_reason(self.dir)
                if why:
                    # Let the coordinator observe the stop before OpenEvolve
                    # can rapidly submit another skipped proposal.
                    time.sleep(0.25)
                    raise Stopped(why)
                use_codex = (self.dir / "USAGE_LIMIT").exists() and os.environ.get("OE_ALLOW_CODEX") == "1"
                def check():
                    return stop_reason(self.dir)

                proposer = codex_once if use_codex else claude_once
                try:
                    out = proposer(system, user, stop_check=check)
                except UsageLimitError as e:
                    (self.dir / "USAGE_LIMIT").write_text(f"{time.ctime()}: {e}")
                    raise
            text = out.get("result") or ""
            if not text.strip():
                raise RuntimeError("empty response")
            u = out.get("usage") or {}
            rec.update(ok=True, backend="codex" if use_codex else "claude", out_chars=len(text),
                       input_tokens=u.get("input_tokens"), output_tokens=u.get("output_tokens"),
                       cache_read=u.get("cache_read_input_tokens"))
            return text
        except Exception as e:
            rec.update(ok=False, error=f"{type(e).__name__}: {str(e)[:300]}")
            raise
        finally:
            rec["s"] = round(time.time() - t0, 1)
            with open(self.log, "a") as f:
                fcntl.flock(f, fcntl.LOCK_EX)
                f.write(json.dumps(rec) + "\n")
                fcntl.flock(f, fcntl.LOCK_UN)


def init_claude_client(model_cfg):
    """OpenEvolve's init_client hook (LLMModelConfig.init_client)."""
    return ClaudeCLI(model_cfg)
