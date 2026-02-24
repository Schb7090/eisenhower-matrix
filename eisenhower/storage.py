"""JSON persistence for tasks and bin."""

from __future__ import annotations

import json
import os
import sys
from typing import List, Tuple

from models import Task

# When frozen (PyInstaller .exe), __file__ points to a temp dir that vanishes.
# Use the directory containing the .exe (or the script dir in dev).
if getattr(sys, "frozen", False):
    _APP_DIR = os.path.dirname(sys.executable)
else:
    _APP_DIR = os.path.dirname(os.path.abspath(__file__))

DATA_FILE = os.path.join(_APP_DIR, "tasks.json")


def _read_json(path: str) -> dict:
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, KeyError):
        return {}


def _write_json(data: dict, path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def load_tasks(path: str = DATA_FILE) -> List[Task]:
    """Load active tasks from JSON file."""
    data = _read_json(path)
    return [Task.from_dict(t) for t in data.get("tasks", [])]


def load_bin(path: str = DATA_FILE) -> List[Task]:
    """Load bin tasks, auto-purging those older than 30 days."""
    data = _read_json(path)
    bin_tasks = [Task.from_dict(t) for t in data.get("bin", [])]
    # Filter out tasks older than 30 days
    valid = [t for t in bin_tasks if t.days_until_purge() > 0]
    if len(valid) != len(bin_tasks):
        # Auto-purge expired — save back immediately
        data["bin"] = [t.to_dict() for t in valid]
        _write_json(data, path)
    return valid


def save_tasks(tasks: List[Task], path: str = DATA_FILE) -> None:
    """Save active tasks (preserves bin)."""
    data = _read_json(path)
    data["tasks"] = [t.to_dict() for t in tasks]
    _write_json(data, path)


def save_bin(bin_tasks: List[Task], path: str = DATA_FILE) -> None:
    """Save bin tasks (preserves active tasks)."""
    data = _read_json(path)
    data["bin"] = [t.to_dict() for t in bin_tasks]
    _write_json(data, path)
