"""Task data model for the Eisenhower Matrix app."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional


@dataclass
class Task:
    title: str
    quadrant: int  # 1-4
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    description: str = ""
    deadline: Optional[str] = None  # ISO format YYYY-MM-DD
    created_at: str = field(default_factory=lambda: date.today().isoformat())
    deleted_at: Optional[str] = None  # ISO date when moved to bin
    drive_link: Optional[str] = None   # Google Drive URL
    folder_path: Optional[str] = None  # Project folder path
    status: Optional[str] = None       # tervezes | folyamatban | elvegzett
    order: int = 0                     # vertical sort order within quadrant

    def is_overdue(self) -> bool:
        """Check if the task's deadline has passed."""
        if not self.deadline:
            return False
        try:
            deadline_date = datetime.strptime(self.deadline, "%Y-%m-%d").date()
            return deadline_date < date.today()
        except ValueError:
            return False

    def days_until_purge(self) -> int:
        """Days remaining before auto-purge (30-day window). -1 if not deleted."""
        if not self.deleted_at:
            return -1
        try:
            deleted = datetime.strptime(self.deleted_at, "%Y-%m-%d").date()
            return max(0, 30 - (date.today() - deleted).days)
        except ValueError:
            return 0

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "quadrant": self.quadrant,
            "deadline": self.deadline,
            "created_at": self.created_at,
            "deleted_at": self.deleted_at,
            "drive_link": self.drive_link,
            "folder_path": self.folder_path,
            "status": self.status,
            "order": self.order,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Task:
        return cls(
            id=data.get("id", str(uuid.uuid4())),
            title=data["title"],
            description=data.get("description", ""),
            quadrant=data.get("quadrant", 4),
            deadline=data.get("deadline"),
            created_at=data.get("created_at", date.today().isoformat()),
            deleted_at=data.get("deleted_at"),
            drive_link=data.get("drive_link"),
            folder_path=data.get("folder_path"),
            status=data.get("status"),
            order=data.get("order", 0),
        )
