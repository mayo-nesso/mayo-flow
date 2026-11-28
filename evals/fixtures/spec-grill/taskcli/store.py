import json
from pathlib import Path


def load_tasks(path):
    """The stored tasks, oldest first. A missing file holds no tasks."""
    path = Path(path)
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def save_tasks(path, tasks):
    Path(path).write_text(json.dumps(tasks, indent=2) + "\n",
                          encoding="utf-8")


def add_task(path, title, tags=()):
    tasks = load_tasks(path)
    task = {"id": len(tasks) + 1, "title": title, "tags": list(tags)}
    save_tasks(path, [*tasks, task])
    return task


def filter_tasks(tasks, tag=None):
    if tag is None:
        return list(tasks)
    return [t for t in tasks if tag in t["tags"]]
