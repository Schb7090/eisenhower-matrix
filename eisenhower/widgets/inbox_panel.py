"""Inbox (left sidebar) — unsorted tasks waiting to be placed on the matrix."""

from __future__ import annotations

from typing import List

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QDragEnterEvent, QDropEvent, QFont
from PyQt6.QtWidgets import (
    QFrame,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QWidget,
    QSizePolicy,
    QLineEdit,
)

from models import Task
from widgets.task_card import TaskCard, QUADRANT_ACCENT_COLORS

# ── MD3 tokens ────────────────────────────────────────────────
_SURFACE = "#1C1C1E"
_SURFACE_VARIANT = "#2C2C2E"
_BORDER = "#3A3A3C"
_PRIMARY_TEXT = "#F5F5F7"
_SECONDARY_TEXT = "#8E8E93"
_ACCENT = "#A78BFA"   # soft purple for inbox accent
_FONT = '"Segoe UI Variable", "Segoe UI", system-ui, sans-serif'

_SCROLLBAR_QSS = """
    QScrollArea {
        border: none;
        background: transparent;
    }
    QScrollBar:vertical {
        background: transparent;
        width: 6px;
        border-radius: 3px;
        margin: 4px 0;
    }
    QScrollBar::handle:vertical {
        background: #3A3A3C;
        border-radius: 3px;
        min-height: 30px;
    }
    QScrollBar::add-line:vertical,
    QScrollBar::sub-line:vertical {
        height: 0;
    }
    QScrollBar::add-page:vertical,
    QScrollBar::sub-page:vertical {
        background: none;
    }
"""


class InboxPanel(QFrame):
    """Left sidebar panel for unsorted / neutral tasks."""

    task_deleted = pyqtSignal(str)
    task_edit_requested = pyqtSignal(str)
    task_clicked = pyqtSignal(str)
    task_dropped = pyqtSignal(str, int)   # task_id, quadrant (0 = inbox)
    quick_add = pyqtSignal(str)           # title of new task to add
    task_send_to_ideas = pyqtSignal(str)  # task_id → convert task to idea
    task_mark_done = pyqtSignal(str)      # task_id → mark as elvegzett

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("InboxPanel")
        self.setAcceptDrops(True)
        self.setStyleSheet(f"""
            #InboxPanel {{
                background-color: {_SURFACE};
                border-right: 1px solid {_BORDER};
            }}
        """)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 16, 14, 10)
        layout.setSpacing(0)

        # ── Header ──
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 12)

        title = QLabel("📥  Beérkező")
        title_font = QFont("Segoe UI Variable", 14, QFont.Weight.DemiBold)
        title.setFont(title_font)
        title.setStyleSheet(f"color: {_PRIMARY_TEXT}; background: transparent;")
        header.addWidget(title)

        header.addStretch()

        self.count_label = QLabel("0")
        self.count_label.setFont(QFont("Segoe UI Variable", 11, QFont.Weight.DemiBold))
        self.count_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.count_label.setMinimumWidth(28)
        self.count_label.setStyleSheet(f"""
            color: {_ACCENT};
            background: rgba(167,139,250,0.20);
            border-radius: 6px;
            padding: 2px 8px;
        """)
        header.addWidget(self.count_label)

        layout.addLayout(header)

        # ── Quick-add input ──
        self.quick_input = QLineEdit()
        self.quick_input.setPlaceholderText("＋  Gyors feladat...")
        self.quick_input.setFont(QFont("Segoe UI Variable", 12))
        self.quick_input.setStyleSheet(f"""
            QLineEdit {{
                background: {_SURFACE_VARIANT};
                color: {_PRIMARY_TEXT};
                border: 1px solid transparent;
                border-radius: 8px;
                padding: 9px 12px;
                font-family: {_FONT};
            }}
            QLineEdit:focus {{
                border-color: {_ACCENT};
            }}
        """)
        self.quick_input.returnPressed.connect(self._on_quick_add)
        layout.addWidget(self.quick_input)

        layout.addSpacing(10)

        # ── Scrollable task list ──
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet(_SCROLLBAR_QSS)

        self.card_container = QWidget()
        self.card_container.setStyleSheet("background: transparent;")
        self.card_layout = QVBoxLayout(self.card_container)
        self.card_layout.setContentsMargins(0, 0, 4, 0)
        self.card_layout.setSpacing(6)
        self.card_layout.addStretch()

        scroll.setWidget(self.card_container)
        layout.addWidget(scroll, stretch=1)

        # ── Hint ──
        hint = QLabel("Húzd a feladatot egy kvadránsba →")
        hint.setFont(QFont("Segoe UI Variable", 10))
        hint.setStyleSheet(f"color: {_SECONDARY_TEXT}; background: transparent; padding: 8px 0 2px 0;")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setWordWrap(True)
        layout.addWidget(hint)

    def _on_quick_add(self):
        text = self.quick_input.text().strip()
        if text:
            self.quick_add.emit(text)
            self.quick_input.clear()

    def refresh(self, tasks: List[Task], filter_text: str = ""):
        """Rebuild the card list with inbox tasks (quadrant == 0)."""
        while self.card_layout.count() > 1:
            item = self.card_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        inbox_tasks = sorted(
            [
                t for t in tasks
                if t.quadrant == 0
                and t.status != "elvegzett"
                and (not filter_text or filter_text.lower() in t.title.lower())
            ],
            key=lambda t: t.order,
        )

        for task in inbox_tasks:
            card = TaskCard(task)
            card.deleted.connect(self.task_deleted.emit)
            card.edit_requested.connect(self.task_edit_requested.emit)
            card.clicked.connect(self.task_clicked.emit)
            card.send_to_ideas.connect(self.task_send_to_ideas.emit)
            card.mark_done.connect(self.task_mark_done.emit)
            self.card_layout.insertWidget(self.card_layout.count() - 1, card)

        self.count_label.setText(str(len(inbox_tasks)))

    # ── Drop support (accept tasks dragged back to inbox) ─────
    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasText():
            event.acceptProposedAction()
            self.setStyleSheet(f"""
                #InboxPanel {{
                    background-color: {_SURFACE};
                    border-right: 2px solid {_ACCENT};
                }}
            """)

    def dragLeaveEvent(self, event):
        self.setStyleSheet(f"""
            #InboxPanel {{
                background-color: {_SURFACE};
                border-right: 1px solid {_BORDER};
            }}
        """)

    def dropEvent(self, event: QDropEvent):
        task_id = event.mimeData().text()
        self.task_dropped.emit(task_id, 0)
        event.acceptProposedAction()
        self.setStyleSheet(f"""
            #InboxPanel {{
                background-color: {_SURFACE};
                border-right: 1px solid {_BORDER};
            }}
        """)
