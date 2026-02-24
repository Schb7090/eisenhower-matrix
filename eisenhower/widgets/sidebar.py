"""Two-part navigation sidebar (Rail + Collapsible Panel)."""

from PyQt6.QtCore import Qt, pyqtSignal, QPropertyAnimation, QEasingCurve, QSize
from PyQt6.QtGui import QFont, QCursor
from PyQt6.QtWidgets import (
    QFrame,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QStackedWidget,
    QWidget,
    QSizePolicy
)

_RAIL_BG = "#0D0D0F"
_PANEL_BG = "#111113"
_BORDER = "rgba(255,255,255,0.06)"
_TEXT_DEFAULT = "#48484A"
_TEXT_HOVER = "#8E8E93"
_ACCENT_INBOX = "#A78BFA"
_ACCENT_IDEAS = "#F5A623"
_ACCENT_COMPLETED = "#34C759"
_ACCENT_COLORS = [_ACCENT_INBOX, _ACCENT_IDEAS, _ACCENT_COMPLETED]


class NavRailButton(QPushButton):
    """A custom square button for the rail."""
    def __init__(self, icon_text: str, index: int, parent=None):
        super().__init__(icon_text, parent)
        self.index = index
        self._is_active = False
        self.setFixedSize(36, 36)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.setFont(QFont("Segoe UI Symbol", 16))
        self._update_style()

    def set_active(self, active: bool):
        self._is_active = active
        self._update_style()

    def _update_style(self):
        accent = _ACCENT_COLORS[self.index]
        if self._is_active:
            self.setStyleSheet(f"""
                QPushButton {{
                    background: rgba(255,255,255,0.06);
                    color: {accent};
                    border: none;
                    border-left: 2px solid {accent};
                    border-radius: 8px;
                }}
            """)
        else:
            self.setStyleSheet(f"""
                QPushButton {{
                    background: transparent;
                    color: {_TEXT_DEFAULT};
                    border: none;
                    border-left: 2px solid transparent;
                    border-radius: 8px;
                }}
                QPushButton:hover {{
                    background: rgba(255,255,255,0.06);
                    color: {_TEXT_HOVER};
                }}
            """)


class SidebarSystem(QFrame):
    """Combines the 48px rail and the 225px collapsible panel container."""

    def __init__(self, panel_inbox: QWidget, panel_ideas: QWidget, panel_completed: QWidget, parent=None):
        super().__init__(parent)
        self.setObjectName("SidebarSystem")
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        
        # Will animate this container's max/min width
        self.panel_open = True
        self.active_index = 0
        self.panels = [panel_inbox, panel_ideas, panel_completed]

        self._setup_ui()
        self._update_rail()

    def _setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # ── Icon Rail ──────────────────────────────────────────────
        self.rail = QFrame()
        self.rail.setFixedWidth(48)
        self.rail.setStyleSheet(f"""
            QFrame {{
                background-color: {_RAIL_BG};
                border-right: 1px solid {_BORDER};
            }}
        """)
        rail_layout = QVBoxLayout(self.rail)
        rail_layout.setContentsMargins(6, 16, 6, 16)
        rail_layout.setSpacing(12)
        rail_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)

        self.btn_inbox = NavRailButton("☰", 0)
        self.btn_ideas = NavRailButton("💡", 1)
        self.btn_completed = NavRailButton("✓", 2)

        rail_layout.addWidget(self.btn_inbox)
        rail_layout.addWidget(self.btn_ideas)
        rail_layout.addWidget(self.btn_completed)

        self.btn_inbox.clicked.connect(lambda: self._on_rail_click(0))
        self.btn_ideas.clicked.connect(lambda: self._on_rail_click(1))
        self.btn_completed.clicked.connect(lambda: self._on_rail_click(2))

        layout.addWidget(self.rail)

        # ── Collapsible Panel ──────────────────────────────────────
        self.panel_container = QFrame()
        self.panel_container.setStyleSheet(f"""
            QFrame {{
                background-color: {_PANEL_BG};
                border-right: 1px solid {_BORDER};
            }}
        """)
        # Set exact width for open state initially
        self.panel_container.setFixedWidth(225)
        
        container_layout = QVBoxLayout(self.panel_container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        
        self.stacked = QStackedWidget()
        self.stacked.addWidget(self.panels[0])
        self.stacked.addWidget(self.panels[1])
        self.stacked.addWidget(self.panels[2])
        
        container_layout.addWidget(self.stacked)
        layout.addWidget(self.panel_container)

        # Animation setup
        self.anim = QPropertyAnimation(self.panel_container, b"maximumWidth")
        self.anim.setDuration(250)
        self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    def _on_rail_click(self, index: int):
        if self.active_index == index:
            # Toggle open/close if clicking the same icon
            self.toggle_panel()
        else:
            # Switch view. If closed, open it.
            self.active_index = index
            self.stacked.setCurrentIndex(index)
            if not self.panel_open:
                self.toggle_panel()
            else:
                self._update_rail()

    def toggle_panel(self):
        self.panel_open = not self.panel_open
        
        start_w = 225 if not self.panel_open else 0
        end_w = 0 if not self.panel_open else 225
        
        # We animate maximumWidth (and sync minimumWidth to keep rigid size)
        self.anim.stop()
        self.anim.setStartValue(start_w)
        self.anim.setEndValue(end_w)
        
        # Connect to sync minimum width so the layout obeys strictly
        def update_min_width():
            w = self.panel_container.maximumWidth()
            self.panel_container.setMinimumWidth(w)
            
        try:
            self.anim.valueChanged.disconnect()
        except TypeError:
            pass
        self.anim.valueChanged.connect(update_min_width)
        
        self._update_rail()
        self.anim.start()

    def _update_rail(self):
        self.btn_inbox.set_active(self.active_index == 0 and self.panel_open)
        self.btn_ideas.set_active(self.active_index == 1 and self.panel_open)
        self.btn_completed.set_active(self.active_index == 2 and self.panel_open)
