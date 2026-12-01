"""Run directories, hashing and tool discovery shared by both judges."""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

RUNS_ROOT = Path(__file__).resolve().parent.parent / "runs"


def resolve_recorded(path: str | Path, runs_root: Path | None = None) -> Path:
    """Find, on this machine, a run folder that a results file recorded as an absolute path.

    Results files record run folders as absolute paths on the machine that made them (often a Windows path such as
    ``C:\\...\\runs\\rr_arbiter\\1118-101626_campaign_dev``).  If that path does not exist here, the folder is looked up by
    its last two parts (``<design>/<folder>``) under this repository's ``runs/``, which is also where committed copies of
    run folders live.  If neither exists, the recorded path is returned unchanged, so the caller's error names it.
    """
    p = Path(path)
    if p.exists():
        return p
    parts = [x for x in re.split(r"[\\/]", str(path)) if x]
    if len(parts) >= 2:
        candidate = (runs_root or RUNS_ROOT) / parts[-2] / parts[-1]
        if candidate.exists():
            return candidate
    return p


def sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def safe_name(text: str) -> str:
    """A string that is a legal file/folder name on Windows as well as Linux.

    Model and detector names contain ':' and '/' (e.g. ``llm::groq:openai/gpt-oss-120b::s0``),
    which Windows forbids in paths.
    """
    return re.sub(r'[<>:"/\\|?*\s]+', "_", text).strip("._") or "unnamed"


def short_model(label: str) -> str:
    """'groq:openai/gpt-oss-120b' -> 'gpt-oss-120b';  'gemini:gemma-3-27b-it' -> 'gemma-3-27b-it'."""
    return safe_name(label.split(":", 1)[-1].split("/")[-1]) or "model"


def new_run_dir(kind: str, design: str, root: Path | None = None) -> Path:
    """Create a fresh, never-reused run directory: runs/<design>/<MMDD-HHMMSS>_<kind>.

    The timestamp comes first so folders sort by time and differ at the start.
    """
    base = (root or RUNS_ROOT) / design
    base.mkdir(parents=True, exist_ok=True)
    stamp = _dt.datetime.now().strftime("%m%d-%H%M%S")
    kind = safe_name(kind)
    for n in range(1, 1000):
        candidate = base / (f"{stamp}_{kind}" if n == 1 else f"{stamp}_{kind}_{n}")
        try:
            candidate.mkdir()  # fails if it exists: runs are never overwritten
            return candidate
        except FileExistsError:
            continue
    raise RuntimeError("could not allocate a run directory")


def tool_versions() -> dict:
    out = {}
    for name, args in {"iverilog": ["-V"], "yosys": ["-V"], "sby": ["--help"], "z3": ["--version"]}.items():
        exe = shutil.which(name)
        if not exe:
            out[name] = None
            continue
        try:
            r = subprocess.run([exe, *args], capture_output=True, text=True, timeout=20)
            first = (r.stdout or r.stderr).strip().splitlines()
            out[name] = first[0] if first and name != "sby" else exe
        except (OSError, subprocess.TimeoutExpired):
            out[name] = exe
    return out


def write_json(path: Path, data: dict) -> None:
    Path(path).write_text(json.dumps(data, indent=2, sort_keys=False, default=str), encoding="utf-8")
