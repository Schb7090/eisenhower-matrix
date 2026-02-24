"""Individual task card widget with drag support — Material Design 3 dark."""

from __future__ import annotations

from PyQt6.QtCore import Qt, QMimeData, pyqtSignal, QPoint
from PyQt6.QtGui import QDrag, QMouseEvent, QFont
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QGraphicsDropShadowEffect,
    QMenu,
)

from models import Task

# ── MD3 Design Tokens ────────────────────────────────────────
FONT_FAMILY = '"Segoe UI Variable", "Segoe UI", system-ui, sans-serif'

QUADRANT_ACCENT_COLORS = {
    0: "#A78BFA",   # purple — inbox
    1: "#CF6679",   # red
    2: "#4A9EF5",   # blue
    3: "#F0A500",   # amber
    4: "#6E6E73",   # gray
}

STATUS_COLORS = {
    "tervezes":    {"label": "🔴 Tervezés",    "color": "#CF6679"},
    "folyamatban": {"label": "🟡 Folyamatban", "color": "#F5A623"},
    "elvegzett":   {"label": "✅ Elvégzett",    "color": "#4CAF50"},
}

# Card surface
_CARD_BG = "#2C2C2E"
_CARD_HOVER = "#3A3A3C"
_PRIMARY_TEXT = "#F5F5F7"
_SECONDARY_TEXT = "#8E8E93"


class TaskCard(QFrame):
    """A single task card displayed inside a quadrant."""

    deleted = pyqtSignal(str)          # task id
    edit_requested = pyqtSignal(str)   # task id
    clicked = pyqtSignal(str)          # task id — single click opens detail
    drag_started = pyqtSignal()
    send_to_ideas = pyqtSignal(str)    # task id → convert to idea
    mark_done = pyqtSignal(str)        # task id → set status elvegzett

    def __init__(self, task: Task, parent=None):
        super().__init__(parent)
        self.task = task
        self._drag_start_pos: QPoint | None = None
        self._did_drag = False
        self._setup_ui()

    def _setup_ui(self):
        accent = QUADRANT_ACCENT_COLORS.get(self.task.quadrant, "#6E6E73")
        overdue = self.task.is_overdue()
        border_color = "#CF6679" if overdue else accent

        self.setObjectName("TaskCard")
        self.setStyleSheet(f"""
            #TaskCard {{
                background-color: {_CARD_BG};
                border-left: 3px solid {border_color};
                border-radius: 10px;
                margin: 2px 0px;
            }}
            #TaskCard:hover {{
                background-color: {_CARD_HOVER};
            }}
        """)
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(14, 12, 14, 12)
        main_layout.setSpacing(6)

        # ── Top row: title + delete ──
        top_row = QHBoxLayout()
        top_row.setSpacing(8)

        self.title_label = QLabel(self.task.title)
        self.title_label.setFont(QFont("Segoe UI Variable", 14, QFont.Weight.Medium))
        self.title_label.setStyleSheet(f"color: {_PRIMARY_TEXT}; background: transparent;")
        self.title_label.setWordWrap(True)
        top_row.addWidget(self.title_label, stretch=1)

        # Delete button — subtle, hover reveals
        self.delete_btn = QPushButton("✕")
        self.delete_btn.setFixedSize(26, 26)
        self.delete_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                border: none;
                font-size: 13px;
                color: {_SECONDARY_TEXT};
                border-radius: 13px;
            }}
            QPushButton:hover {{
                color: #CF6679;
                background-color: rgba(207, 102, 121, 0.15);
            }}
        """)
        self.delete_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.delete_btn.clicked.connect(lambda: self.deleted.emit(self.task.id))
        top_row.addWidget(self.delete_btn, alignment=Qt.AlignmentFlag.AlignTop)
        main_layout.addLayout(top_row)

        # ── Status pill ──
        if self.task.status and self.task.status in STATUS_COLORS:
            info = STATUS_COLORS[self.task.status]
            r, g, b = self._hex_to_rgb(info["color"])
            pill = QLabel(f"  {info['label']}  ")
            pill.setFont(QFont("Segoe UI Variable", 10))
            pill.setStyleSheet(f"""
                color: {info['color']};
                background: rgba({r},{g},{b}, 0.30);
                border-radius: 8px;
                padding: 4px 10px;
            """)
            main_layout.addWidget(pill, alignment=Qt.AlignmentFlag.AlignLeft)

        # ── Deadline chip ──
        if self.task.deadline:
            chip = QLabel(f"  {self.task.deadline}  ")
            chip.setFont(QFont("Segoe UI Variable", 11))

            if overdue:
                chip_bg = "rgba(207, 102, 121, 0.20)"
                chip_fg = "#CF6679"
            else:
                # Use accent color at 20% opacity
                r, g, b = self._hex_to_rgb(accent)
                chip_bg = f"rgba({r},{g},{b}, 0.20)"
                chip_fg = accent

            chip.setStyleSheet(f"""
                color: {chip_fg};
                background: {chip_bg};
                border-radius: 8px;
                padding: 2px 8px;
            """)
            main_layout.addWidget(chip, alignment=Qt.AlignmentFlag.AlignLeft)

    @staticmethod
    def _hex_to_rgb(hex_color: str) -> tuple:
        h = hex_color.lstrip("#")
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)

    # ── Drag support ──────────────────────────────────────────
    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_start_pos = event.pos()
            self._did_drag = False
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent):
        if self._drag_start_pos is None:
            return
        if (event.pos() - self._drag_start_pos).manhattanLength() < 20:
            return

        self._did_drag = True
        self.drag_started.emit()
        drag = QDrag(self)
        mime = QMimeData()
        mime.setText(self.task.id)
        drag.setMimeData(mime)
        self.setCursor(Qt.CursorShape.ClosedHandCursor)
        drag.exec(Qt.DropAction.MoveAction)
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self._drag_start_pos = None

    def mouseDoubleClickEvent(self, event: QMouseEvent):
        self._did_drag = True  # suppress the single-click on double
        self.edit_requested.emit(self.task.id)

    def mouseReleaseEvent(self, event: QMouseEvent):
        if (
            event.button() == Qt.MouseButton.LeftButton
            and self._drag_start_pos is not None
            and not self._did_drag
        ):
            self.clicked.emit(self.task.id)
        self._did_drag = False
        self._drag_start_pos = None
        super().mouseReleaseEvent(event)

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #2C2C2E;
                color: #F5F5F7;
                border: 1px solid #3A3A3C;
                border-radius: 8px;
                padding: 4px;
            }
            QMenu::item {
                padding: 8px 20px;
                border-radius: 6px;
            }
            QMenu::item:selected {
                background-color: #3A3A3C;
            }
        """)
        ideas_action = menu.addAction("💡  Küldés: Ötletek")
        done_action = menu.addAction("✓  Megjelölés: Kész")
        action = menu.exec(event.globalPos())
        if action == ideas_action:
            self.send_to_ideas.emit(self.task.id)
        elif action == done_action:
            self.mark_done.emit(self.task.id)
