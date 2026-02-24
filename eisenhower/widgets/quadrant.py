"""Quadrant panel widget — Material Design 3 dark mode."""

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
)

from models import Task
from widgets.task_card import TaskCard, QUADRANT_ACCENT_COLORS

# ── MD3 Design Tokens ────────────────────────────────────────
_SURFACE = "#1C1C1E"
_BORDER = "#3A3A3C"
_PRIMARY_TEXT = "#F5F5F7"
_SECONDARY_TEXT = "#8E8E93"

# Hungarian labels with icons
QUADRANT_NAMES = {
    1: "⚡ Sürgős + Fontos",
    2: "🎯 Fontos + Nem sürgős",
    3: "📋 Sürgős + Nem fontos",
    4: "🗂️ Sem sürgős, sem fontos",
}

# Clean names for export / combo boxes (no icons)
QUADRANT_NAMES_CLEAN = {
    0: "Beérkező",
    1: "Sürgős és Fontos",
    2: "Nem Sürgős de Fontos",
    3: "Sürgős de Nem Fontos",
    4: "Nem Sürgős és Nem Fontos",
}

# Thin scrollbar style reused across quadrants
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


def _accent_at_opacity(hex_color: str, opacity: float) -> str:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r},{g},{b},{opacity})"


class QuadrantPanel(QFrame):
    """A single quadrant of the Eisenhower matrix — MD3 surface card."""

    task_deleted = pyqtSignal(str)
    task_edit_requested = pyqtSignal(str)
    task_clicked = pyqtSignal(str)         # single click → detail panel
    task_dropped_at = pyqtSignal(str, int, int)  # task_id, quadrant, position
    add_task_requested = pyqtSignal(int)
    task_send_to_ideas = pyqtSignal(str)   # task_id → convert to idea
    task_mark_done = pyqtSignal(str)       # task_id → mark as elvegzett

    def __init__(self, quadrant: int, parent=None):
        super().__init__(parent)
        self.quadrant = quadrant
        self._accent = QUADRANT_ACCENT_COLORS[quadrant]
        self.setAcceptDrops(True)
        self._setup_ui()

    # ── Default panel style ──
    def _base_qss(self, highlight: bool = False) -> str:
        border = self._accent if highlight else _accent_at_opacity(self._accent, 0.30)
        width = "2px" if highlight else "1px"
        return f"""
            #QuadrantPanel {{
                background-color: {_SURFACE};
                border-radius: 16px;
                border: {width} solid {border};
            }}
        """

    def _setup_ui(self):
        self.setObjectName("QuadrantPanel")
        self.setStyleSheet(self._base_qss())
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 8)
        layout.setSpacing(0)

        # ── Header row ───────────────────────────────────────
        header_row = QHBoxLayout()
        header_row.setContentsMargins(0, 0, 0, 10)

        self.name_label = QLabel(QUADRANT_NAMES[self.quadrant])
        header_font = QFont("Segoe UI Variable", 11, QFont.Weight.DemiBold)
        header_font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 0.8)
        self.name_label.setFont(header_font)
        self.name_label.setStyleSheet(f"color: {_PRIMARY_TEXT}; background: transparent; text-transform: uppercase;")
        header_row.addWidget(self.name_label)

        header_row.addStretch()

        # Count badge
        self.count_label = QLabel("0")
        self.count_label.setFont(QFont("Segoe UI Variable", 11, QFont.Weight.DemiBold))
        self.count_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.count_label.setMinimumWidth(28)
        self.count_label.setStyleSheet(f"""
            color: {self._accent};
            background: {_accent_at_opacity(self._accent, 0.25)};
            border-radius: 6px;
            padding: 2px 8px;
        """)
        header_row.addWidget(self.count_label)

        layout.addLayout(header_row)

        # ── Scrollable task area ─────────────────────────────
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

        # ── Add task button ──────────────────────────────────
        add_btn = QPushButton(f"＋  Feladat hozzáadása")
        add_btn.setFont(QFont("Segoe UI Variable", 12, QFont.Weight.Medium))
        add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        add_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {self._accent};
                border: none;
                border-radius: 8px;
                padding: 10px 0;
                margin-top: 4px;
            }}
            QPushButton:hover {{
                background-color: {_accent_at_opacity(self._accent, 0.08)};
            }}
        """)
        add_btn.clicked.connect(lambda: self.add_task_requested.emit(self.quadrant))
        layout.addWidget(add_btn)

    def refresh(self, tasks: List[Task], filter_text: str = ""):
        """Rebuild the card list from the given tasks."""
        while self.card_layout.count() > 1:
            item = self.card_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        # Remove drop indicator if present
        if hasattr(self, '_drop_indicator') and self._drop_indicator:
            self._drop_indicator.hide()

        quadrant_tasks = sorted(
            [
                t for t in tasks
                if t.quadrant == self.quadrant
                and t.status != "elvegzett"
                and (not filter_text or filter_text.lower() in t.title.lower())
            ],
            key=lambda t: t.order,
        )

        for task in quadrant_tasks:
            card = TaskCard(task)
            card.deleted.connect(self.task_deleted.emit)
            card.edit_requested.connect(self.task_edit_requested.emit)
            card.clicked.connect(self.task_clicked.emit)
            card.send_to_ideas.connect(self.task_send_to_ideas.emit)
            card.mark_done.connect(self.task_mark_done.emit)
            self.card_layout.insertWidget(self.card_layout.count() - 1, card)

        self.count_label.setText(str(len(quadrant_tasks)))

    def _get_drop_index(self, pos) -> int:
        """Calculate the insert position based on cursor Y coordinate."""
        mapped = self.card_container.mapFrom(self, pos)
        y = mapped.y()
        for i in range(self.card_layout.count() - 1):  # -1 for stretch
            w = self.card_layout.itemAt(i).widget()
            if w and y < w.y() + w.height() // 2:
                return i
        return self.card_layout.count() - 1  # before stretch

    def _show_drop_indicator(self, pos):
        """Show a 2px accent-colored line at the drop position."""
        if not hasattr(self, '_drop_indicator'):
            self._drop_indicator = QFrame(self.card_container)
            self._drop_indicator.setFixedHeight(2)
            self._drop_indicator.setStyleSheet(f"background: {self._accent};")
            self._drop_indicator.raise_()

        idx = self._get_drop_index(pos)
        mapped = self.card_container.mapFrom(self, pos)

        # Calculate Y position for the indicator
        if idx < self.card_layout.count() - 1:
            w = self.card_layout.itemAt(idx).widget()
            if w:
                indicator_y = w.y() - 3
            else:
                indicator_y = mapped.y()
        else:
            # After last card
            last_idx = self.card_layout.count() - 2
            if last_idx >= 0:
                w = self.card_layout.itemAt(last_idx).widget()
                if w:
                    indicator_y = w.y() + w.height() + 1
                else:
                    indicator_y = mapped.y()
            else:
                indicator_y = 4

        self._drop_indicator.setGeometry(4, indicator_y, self.card_container.width() - 8, 2)
        self._drop_indicator.show()

    def _hide_drop_indicator(self):
        if hasattr(self, '_drop_indicator') and self._drop_indicator:
            self._drop_indicator.hide()

    # ── Drop support ──────────────────────────────────────────
    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasText():
            event.acceptProposedAction()
            self.setStyleSheet(self._base_qss(highlight=True))

    def dragMoveEvent(self, event):
        if event.mimeData().hasText():
            event.acceptProposedAction()
            self._show_drop_indicator(event.position().toPoint())

    def dragLeaveEvent(self, event):
        self.setStyleSheet(self._base_qss())
        self._hide_drop_indicator()

    def dropEvent(self, event: QDropEvent):
        task_id = event.mimeData().text()
        drop_index = self._get_drop_index(event.position().toPoint())
        self.task_dropped_at.emit(task_id, self.quadrant, drop_index)
        event.acceptProposedAction()
        self.setStyleSheet(self._base_qss())
        self._hide_drop_indicator()
