"""Snapshot of what a trial left in its fixture, kept for a later judge.

The fixture is a temp dir deleted after the trial; the snapshot keeps the text
files new or changed vs the fixture's base commit (tracked, untracked and
ignored alike, so excluded files such as .claude/handoff.md count), the
paths deleted or renamed away (key `deleted`, only when there are some), the
branch, the commit subjects since the base, the task prompt and the final
reply. Binary files are skipped; each file and the total are size-capped.
Files in `planted` (path -> bytes the harness put there before the run) are
left out unless the run changed them.
It can also keep `inputs`: files as they were at the base commit, which the
work started from (same per-file cap, outside the total).
"""
import json
import subprocess
from pathlib import Path

MAX_FILE = 20_000
MAX_TOTAL = 200_000


def _git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True,
                          capture_output=True, text=True).stdout


def _inputs_at(repo, base, paths, max_file):
    """The snapshot keys for `paths` as they were at the base commit."""
    inputs, cut, missing = {}, [], []
    for rel in paths:
        r = subprocess.run(["git", "-C", str(repo), "cat-file", "blob",
                            f"{base}:{rel}"], capture_output=True)
        if r.returncode != 0:
            missing.append(rel)
            continue
        inputs[rel] = r.stdout[:max_file].decode("utf-8", errors="ignore")
        if len(r.stdout) > max_file:
            cut.append(rel)
    return {"inputs": inputs, "inputs_truncated": cut,
            "inputs_missing": missing}


def take_snapshot(repo, base, *, prompt, result_text, inputs=None,
                  planted=None, max_file=MAX_FILE, max_total=MAX_TOTAL):
    repo = Path(repo)
    # --no-renames: a rename must show its old path as deleted
    changed = _git(repo, "diff", "-z", "--name-only", "--no-renames",
                   base).split("\0")
    untracked = _git(repo, "ls-files", "-z", "--others").split("\0")
    files, truncated, omitted, total, deleted = {}, [], [], 0, []
    root = repo.resolve()
    for rel in sorted({p for p in changed + untracked if p}):
        path = repo / rel
        if not path.is_file():
            if not path.exists() and not path.is_symlink():
                deleted.append(rel)
            continue
        if not path.resolve().is_relative_to(root):
            continue  # a link out of the repo: never copy what it points at
        data = path.read_bytes()
        if planted and planted.get(rel) == data:
            continue
        if b"\0" in data:
            continue
        try:
            data.decode("utf-8")
        except UnicodeDecodeError:
            continue
        cut = len(data) > max_file
        data = data[:max_file]
        if total + len(data) > max_total:
            omitted.append(rel)
            continue
        total += len(data)
        files[rel] = data.decode("utf-8", errors="ignore")
        if cut:
            truncated.append(rel)
    snap = {
        "prompt": prompt,
        "result_text": result_text,
        "branch": _git(repo, "branch", "--show-current").strip(),
        "commits": _git(repo, "log", "--reverse", "--format=%s",
                        f"{base}..HEAD").splitlines(),
        "files": files,
        "truncated": truncated,
        "omitted": omitted,
    }
    if deleted:
        snap["deleted"] = deleted
    if inputs:
        snap.update(_inputs_at(repo, base, inputs, max_file))
    return snap


def snapshot_path(trace_path):
    """The snapshot lives beside its trace: <stem>.snapshot.json."""
    trace_path = Path(trace_path)
    return trace_path.with_name(trace_path.stem + ".snapshot.json")


def write_snapshot(path, snap):
    Path(path).write_text(json.dumps(snap, indent=1, sort_keys=True),
                          encoding="utf-8")
