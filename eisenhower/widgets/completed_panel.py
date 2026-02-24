"""Completed Tasks Panel — read-only list of finished tasks."""

from __future__ import annotations

from typing import List
from datetime import date

from PyQt6.QtCore import Qt, QMimeData, pyqtSignal, QPoint
from PyQt6.QtGui import QFont, QDrag, QMouseEvent
from PyQt6.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QWidget
)

from models import Task

_SURFACE_VARIANT = "#2C2C2E"
_TEXT_PRIMARY = "#F5F5F7"
_TEXT_SECONDARY = "#8E8E93"
_FONT = '"Segoe UI Variable", "Segoe UI", system-ui, sans-serif'
_ACCENT_RED = "#CF6679"

_SCROLLBAR_QSS = """
    QScrollArea {
        border: none;
        background: transparent;
    }
    QScrollBar:vertical {
        background: transparent;
        width: 2px;
    }
    QScrollBar::handle:vertical {
        background: rgba(255,255,255,0.1);
        min-height: 20px;
    }
    QScrollBar::add-line:vertical,
    QScrollBar::sub-line:vertical {
        height: 0;
    }
"""

class CompletedCard(QFrame):
    perm_delete_requested = pyqtSignal(str)
    restore_to_inbox = pyqtSignal(str)     # task_id → unmark done, move to inbox
    task_clicked = pyqtSignal(str)         # task_id → open detail panel

    def __init__(self, task: Task, parent=None):
        super().__init__(parent)
        self.task = task
        self._drag_start_pos = None
        self._setup_ui()

    def _setup_ui(self):
        self.setObjectName("CompletedCard")
        # Simulate opacity 0.6 with rgba
        self.setStyleSheet(f"""
            #CompletedCard {{
                background-color: rgba(44, 44, 46, 0.6);
                border-radius: 10px;
                margin: 2px 0px;
            }}
        """)
        self.setFixedHeight(64)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(8)

        info_col = QVBoxLayout()
        info_col.setSpacing(2)

        self.title_lbl = QLabel(self.task.title)
        self.title_lbl.setFont(QFont("Segoe UI Variable", 12))
        self.title_lbl.setStyleSheet("color: rgba(245, 245, 247, 0.6); background: transparent;")
        info_col.addWidget(self.title_lbl)

        if self.task.quadrant:
            from widgets.quadrant import QUADRANT_NAMES_CLEAN
            q_name = QUADRANT_NAMES_CLEAN.get(self.task.quadrant, "")
            meta = QLabel(f"Q{self.task.quadrant} • {q_name}")
            meta.setFont(QFont("Segoe UI Variable", 9))
            meta.setStyleSheet("color: rgba(142, 142, 147, 0.6); background: transparent;")
            info_col.addWidget(meta)

        layout.addLayout(info_col, stretch=1)

        self.restore_btn = QPushButton("↩")
        self.restore_btn.setFixedSize(24, 24)
        self.restore_btn.setToolTip("Visszaállítás: Beérkező")
        self.restore_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent; border: none; font-size: 14px; color: rgba(142, 142, 147, 0.6); border-radius: 12px;
            }}
            QPushButton:hover {{ color: #4A9EF5; background: rgba(74,158,245,0.15); }}
        """)
        self.restore_btn.clicked.connect(lambda: self.restore_to_inbox.emit(self.task.id))
        layout.addWidget(self.restore_btn, alignment=Qt.AlignmentFlag.AlignTop)

        self.del_btn = QPushButton("🗑")
        self.del_btn.setFixedSize(24, 24)
        self.del_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent; border: none; font-size: 14px; color: rgba(142, 142, 147, 0.6); border-radius: 12px;
            }}
            QPushButton:hover {{ color: {_ACCENT_RED}; background: rgba(207,102,121,0.15); }}
        """)
        self.del_btn.clicked.connect(lambda: self.perm_delete_requested.emit(self.task.id))
        layout.addWidget(self.del_btn, alignment=Qt.AlignmentFlag.AlignTop)

    # ── Drag support ──────────────────────────────────────────
    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_start_pos = event.pos()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent):
        if self._drag_start_pos is None:
            return
        if (event.pos() - self._drag_start_pos).manhattanLength() < 10:
            return
        drag = QDrag(self)
        mime = QMimeData()
        mime.setText(self.task.id)
        drag.setMimeData(mime)
        self.setCursor(Qt.CursorShape.ClosedHandCursor)
        drag.exec(Qt.DropAction.MoveAction)
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self._drag_start_pos = None

    def mouseReleaseEvent(self, event: QMouseEvent):
        if (
            event.button() == Qt.MouseButton.LeftButton
            and self._drag_start_pos is not None
        ):
            # Click (not drag) → open detail
            self.task_clicked.emit(self.task.id)
        self._drag_start_pos = None
        super().mouseReleaseEvent(event)


class CompletedPanel(QFrame):
    perm_delete_requested = pyqtSignal(str)
    task_restore_to_inbox = pyqtSignal(str)   # task_id → restore to inbox
    task_clicked = pyqtSignal(str)             # task_id → open detail panel

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background: transparent;")
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 0)
        layout.setSpacing(10)

        header = QLabel("ELVÉGZETT")
        header_font = QFont("Segoe UI Variable", 11, QFont.Weight.DemiBold)
        header_font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 0.8)
        header.setFont(header_font)
        header.setStyleSheet(f"color: {_TEXT_PRIMARY}; margin-bottom: 8px;")
        layout.addWidget(header)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet(_SCROLLBAR_QSS)

        self.list_container = QWidget()
        self.list_container.setStyleSheet("background: transparent;")
        self.list_layout = QVBoxLayout(self.list_container)
        self.list_layout.setContentsMargins(0, 0, 4, 10)
        self.list_layout.setSpacing(6)
        self.list_layout.addStretch()

        scroll.setWidget(self.list_container)
        layout.addWidget(scroll, stretch=1)

    def _add_section_header(self, text: str):
        lbl = QLabel(text)
        lbl.setFont(QFont("Segoe UI Variable", 10, QFont.Weight.Medium))
        lbl.setStyleSheet(f"color: {_TEXT_SECONDARY}; margin-top: 12px; margin-bottom: 4px;")
        self.list_layout.insertWidget(self.list_layout.count() - 1, lbl)

    def refresh(self, tasks: List[Task]):
        while self.list_layout.count() > 1:
            item = self.list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        # Filter completed tasks that are not in the bin
        completed = [t for t in tasks if t.status == "elvegzett" and not t.deleted_at]
        # Sort by created_at desc
        completed.sort(key=lambda t: t.created_at, reverse=True)

        today = date.today()
        # "Ma" (today), "Ezen a héten" (this week => last 7 days), "Régebben" (older)
        ma_tasks = []
        heten_tasks = []
        regebben_tasks = []

        for t in completed:
            try:
                dt = date.fromisoformat(t.created_at)
                diff = (today - dt).days
                if diff == 0:
                    ma_tasks.append(t)
                elif diff <= 7:
                    heten_tasks.append(t)
                else:
                    regebben_tasks.append(t)
            except:
                regebben_tasks.append(t)

        if ma_tasks:
            self._add_section_header("Ma")
            for t in ma_tasks:
                card = CompletedCard(t)
                card.perm_delete_requested.connect(self.perm_delete_requested.emit)
                card.restore_to_inbox.connect(self.task_restore_to_inbox.emit)
                card.task_clicked.connect(self.task_clicked.emit)
                self.list_layout.insertWidget(self.list_layout.count() - 1, card)

        if heten_tasks:
            self._add_section_header("Ezen a héten")
            for t in heten_tasks:
                card = CompletedCard(t)
                card.perm_delete_requested.connect(self.perm_delete_requested.emit)
                card.restore_to_inbox.connect(self.task_restore_to_inbox.emit)
                card.task_clicked.connect(self.task_clicked.emit)
                self.list_layout.insertWidget(self.list_layout.count() - 1, card)

        if regebben_tasks:
            self._add_section_header("Régebben")
            for t in regebben_tasks:
                card = CompletedCard(t)
                card.perm_delete_requested.connect(self.perm_delete_requested.emit)
                card.restore_to_inbox.connect(self.task_restore_to_inbox.emit)
                card.task_clicked.connect(self.task_clicked.emit)
                self.list_layout.insertWidget(self.list_layout.count() - 1, card)
