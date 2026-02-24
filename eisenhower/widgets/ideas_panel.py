"""Ideas Panel — independent from tasks, allows dragging to quadrants."""

from __future__ import annotations

from typing import List

from PyQt6.QtCore import Qt, QMimeData, pyqtSignal, QPoint
from PyQt6.QtGui import QFont, QDrag, QMouseEvent
from PyQt6.QtWidgets import (
    QFrame,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QWidget,
    QLineEdit,
    QMenu,
)

from models import Task

# Variables matching the requested design
_SURFACE = "transparent"
_SURFACE_VARIANT = "#2C2C2E"
_CARD_HOVER = "#3A3A3C"
_TEXT_PRIMARY = "#F5F5F7"
_TEXT_SECONDARY = "#8E8E93"
_BORDER = "rgba(255,255,255,0.06)"
_ACCENT = "#F5A623" # Idea accent
_FONT = '"Segoe UI Variable", "Segoe UI", system-ui, sans-serif'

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

class IdeaCard(QFrame):
    delete_requested = pyqtSignal(str)
    drag_started = pyqtSignal()
    send_to_inbox = pyqtSignal(str)    # idea_id → promote to inbox task

    def __init__(self, idea: Task, parent=None):
        super().__init__(parent)
        self.idea = idea
        self._drag_start_pos = None
        self._setup_ui()

    def _setup_ui(self):
        self.setObjectName("IdeaCard")
        self.setStyleSheet(f"""
            #IdeaCard {{
                background-color: {_SURFACE_VARIANT};
                border-radius: 10px;
                margin: 2px 0px;
            }}
            #IdeaCard:hover {{
                background-color: {_CARD_HOVER};
            }}
        """)
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.setFixedHeight(80) # simpler fixed height or flexible

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(4)

        top_row = QHBoxLayout()
        self.title_lbl = QLabel(self.idea.title)
        self.title_lbl.setFont(QFont("Segoe UI Variable", 13, QFont.Weight.Medium))
        self.title_lbl.setStyleSheet(f"color: {_TEXT_PRIMARY}; background: transparent;")
        self.title_lbl.setWordWrap(True)
        top_row.addWidget(self.title_lbl, stretch=1)

        self.del_btn = QPushButton("✕")
        self.del_btn.setFixedSize(20, 20)
        self.del_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent; border: none; font-size: 11px; color: {_TEXT_SECONDARY}; border-radius: 10px;
            }}
            QPushButton:hover {{ color: #CF6679; background: rgba(207,102,121,0.15); }}
        """)
        self.del_btn.clicked.connect(lambda: self.delete_requested.emit(self.idea.id))
        top_row.addWidget(self.del_btn, alignment=Qt.AlignmentFlag.AlignTop)
        
        layout.addLayout(top_row)

        if self.idea.status:
            stat_lbl = QLabel(self.idea.status.upper())
            stat_lbl.setFont(QFont("Segoe UI Variable", 9))
            stat_lbl.setStyleSheet(f"color: {_ACCENT}; background: transparent;")
            layout.addWidget(stat_lbl)

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_start_pos = event.pos()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent):
        if self._drag_start_pos is None:
            return
        if (event.pos() - self._drag_start_pos).manhattanLength() < 10:
            return
        self.drag_started.emit()
        drag = QDrag(self)
        mime = QMimeData()
        # Prefix idea IDs so drop targets know it's an idea
        mime.setText(f"idea:{self.idea.id}")
        drag.setMimeData(mime)
        self.setCursor(Qt.CursorShape.ClosedHandCursor)
        drag.exec(Qt.DropAction.MoveAction)
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self._drag_start_pos = None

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
        inbox_action = menu.addAction("📥  Küldés: Beérkező")
        action = menu.exec(event.globalPos())
        if action == inbox_action:
            self.send_to_inbox.emit(self.idea.id)


class IdeasPanel(QFrame):
    """Panel 2: Ötletek"""
    idea_deleted = pyqtSignal(str)
    idea_added = pyqtSignal(str)           # Emits title
    idea_send_to_inbox = pyqtSignal(str)   # idea_id → promote to inbox task

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background: transparent;")
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 0)
        layout.setSpacing(10)

        # Header
        header = QHBoxLayout()
        title = QLabel("ÖTLETEK")
        header_font = QFont("Segoe UI Variable", 11, QFont.Weight.DemiBold)
        header_font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 0.8)
        title.setFont(header_font)
        title.setStyleSheet(f"color: {_TEXT_PRIMARY};")
        header.addWidget(title)
        
        header.addStretch()
        
        add_btn = QPushButton("＋")
        add_btn.setFixedSize(24, 24)
        add_btn.setStyleSheet(f"""
            QPushButton {{ background: rgba(255,255,255,0.06); color: {_TEXT_PRIMARY}; border-radius: 4px; border: none; }}
            QPushButton:hover {{ background: rgba(255,255,255,0.12); }}
        """)
        add_btn.clicked.connect(self._on_add)
        header.addWidget(add_btn)
        
        layout.addLayout(header)

        # Quick Add Input (hidden default)
        self.quick_add = QLineEdit()
        self.quick_add.setPlaceholderText("Új ötlet...")
        self.quick_add.setStyleSheet(f"""
            QLineEdit {{
                background: {_SURFACE_VARIANT}; color: {_TEXT_PRIMARY};
                border: 1px solid transparent; border-radius: 6px; padding: 6px 10px;
            }}
            QLineEdit:focus {{ border-color: {_ACCENT}; }}
        """)
        self.quick_add.hide()
        self.quick_add.returnPressed.connect(self._submit_add)
        layout.addWidget(self.quick_add)

        # List
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet(_SCROLLBAR_QSS)

        self.list_container = QWidget()
        self.list_container.setStyleSheet("background: transparent;")
        self.list_layout = QVBoxLayout(self.list_container)
        self.list_layout.setContentsMargins(0, 0, 4, 10)
        self.list_layout.setSpacing(8)
        self.list_layout.addStretch()

        scroll.setWidget(self.list_container)
        layout.addWidget(scroll, stretch=1)

    def _on_add(self):
        self.quick_add.setVisible(not self.quick_add.isVisible())
        if self.quick_add.isVisible():
            self.quick_add.setFocus()

    def _submit_add(self):
        text = self.quick_add.text().strip()
        if text:
            self.idea_added.emit(text)
            self.quick_add.clear()
            self.quick_add.hide()

    def refresh(self, ideas: List[Task]):
        while self.list_layout.count() > 1:
            item = self.list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
                
        for idea in ideas:
            card = IdeaCard(idea)
            card.delete_requested.connect(self.idea_deleted.emit)
            card.send_to_inbox.connect(self.idea_send_to_inbox.emit)
            self.list_layout.insertWidget(self.list_layout.count() - 1, card)
