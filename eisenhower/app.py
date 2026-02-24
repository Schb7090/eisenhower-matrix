"""Main window — Eisenhower Matrix · Material Design 3 Dark."""

from __future__ import annotations

from typing import List, Optional

from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QFont, QIcon
from PyQt6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QLineEdit,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QTextEdit,
    QComboBox,
    QDateEdit,
    QCheckBox,
    QMessageBox,
    QSizePolicy,
    QApplication,
    QPushButton,
    QScrollArea,
    QFrame,
)
from datetime import date

from models import Task
from storage import load_tasks, save_tasks, load_bin, save_bin, load_ideas, save_ideas
from widgets.quadrant import QuadrantPanel, QUADRANT_NAMES_CLEAN
from widgets.task_card import QUADRANT_ACCENT_COLORS
from widgets.detail_panel import DetailPanel
from widgets.inbox_panel import InboxPanel
from widgets.ideas_panel import IdeasPanel
from widgets.completed_panel import CompletedPanel
from widgets.sidebar import SidebarSystem

# ── MD3 Design Tokens ────────────────────────────────────────
_BG = "#0F0F0F"
_SURFACE = "#1C1C1E"
_SURFACE_VARIANT = "#2C2C2E"
_BORDER = "#3A3A3C"
_PRIMARY_TEXT = "#F5F5F7"
_SECONDARY_TEXT = "#8E8E93"
_ACCENT_BLUE = "#4A9EF5"
_ACCENT_RED = "#CF6679"
_ACCENT_GREEN = "#34C759"

_FONT = '"Segoe UI Variable", "Segoe UI", system-ui, sans-serif'

# ── Shared QSS fragments ─────────────────────────────────────
_DIALOG_QSS = f"""
    QDialog {{
        background-color: {_SURFACE};
        color: {_PRIMARY_TEXT};
    }}
    QLabel {{
        color: {_PRIMARY_TEXT};
        font-family: {_FONT};
        font-size: 13px;
    }}
    QLineEdit, QTextEdit, QComboBox, QDateEdit {{
        background-color: {_SURFACE_VARIANT};
        color: {_PRIMARY_TEXT};
        border: 1px solid {_BORDER};
        border-radius: 8px;
        padding: 8px 12px;
        font-family: {_FONT};
        font-size: 13px;
        selection-background-color: {_ACCENT_BLUE};
    }}
    QLineEdit:focus, QTextEdit:focus, QComboBox:focus, QDateEdit:focus {{
        border: 1px solid {_ACCENT_BLUE};
    }}
    QComboBox::drop-down {{
        border: none;
        padding-right: 8px;
    }}
    QComboBox QAbstractItemView {{
        background-color: {_SURFACE_VARIANT};
        color: {_PRIMARY_TEXT};
        border: 1px solid {_BORDER};
        border-radius: 8px;
        selection-background-color: rgba(74,158,245,0.25);
    }}
    QPushButton {{
        background-color: {_ACCENT_BLUE};
        color: white;
        border: none;
        border-radius: 8px;
        padding: 10px 22px;
        font-family: {_FONT};
        font-size: 13px;
        font-weight: 500;
    }}
    QPushButton:hover {{
        background-color: #5AABFF;
    }}
    QCheckBox {{
        color: {_PRIMARY_TEXT};
        font-family: {_FONT};
        font-size: 13px;
        spacing: 8px;
    }}
    QCheckBox::indicator {{
        width: 18px;
        height: 18px;
        border-radius: 4px;
        border: 2px solid {_BORDER};
        background: {_SURFACE_VARIANT};
    }}
    QCheckBox::indicator:checked {{
        background: {_ACCENT_BLUE};
        border-color: {_ACCENT_BLUE};
    }}
"""

_SCROLLBAR_QSS = f"""
    QScrollArea {{
        border: none;
        background: transparent;
    }}
    QScrollBar:vertical {{
        background: transparent;
        width: 6px;
        border-radius: 3px;
    }}
    QScrollBar::handle:vertical {{
        background: {_BORDER};
        border-radius: 3px;
        min-height: 30px;
    }}
    QScrollBar::add-line:vertical,
    QScrollBar::sub-line:vertical {{
        height: 0;
    }}
    QScrollBar::add-page:vertical,
    QScrollBar::sub-page:vertical {{
        background: none;
    }}
"""


# ══════════════════════════════════════════════════════════════
#  Task Dialog
# ══════════════════════════════════════════════════════════════
class TaskDialog(QDialog):
    """Dialog for adding or editing a task."""

    def __init__(self, parent=None, task: Optional[Task] = None, default_quadrant: int = 1):
        super().__init__(parent)
        self.task = task
        self.setWindowTitle("Feladat szerkesztése" if task else "Új feladat")
        self.setMinimumWidth(450)
        self.setStyleSheet(_DIALOG_QSS)

        form = QFormLayout(self)
        form.setSpacing(14)
        form.setContentsMargins(24, 24, 24, 24)

        # Title
        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("Feladat címe...")
        if task:
            self.title_edit.setText(task.title)
        form.addRow("Cím:", self.title_edit)

        # Description
        self.desc_edit = QTextEdit()
        self.desc_edit.setPlaceholderText("Leírás (opcionális)...")
        self.desc_edit.setMaximumHeight(100)
        if task:
            self.desc_edit.setPlainText(task.description)
        form.addRow("Leírás:", self.desc_edit)

        # Quadrant
        self.quadrant_combo = QComboBox()
        for q in (0, 1, 2, 3, 4):
            prefix = "📥" if q == 0 else f"Q{q}"
            self.quadrant_combo.addItem(f"{prefix}: {QUADRANT_NAMES_CLEAN[q]}", q)
        selected_q = task.quadrant if task else default_quadrant
        self.quadrant_combo.setCurrentIndex(selected_q)
        form.addRow("Kvadráns:", self.quadrant_combo)

        # Deadline
        self.deadline_check = QCheckBox("Határidő beállítása")
        self.deadline_edit = QDateEdit()
        self.deadline_edit.setCalendarPopup(True)
        self.deadline_edit.setDate(
            date.today() if not (task and task.deadline) else date.fromisoformat(task.deadline)
        )
        self.deadline_edit.setDisplayFormat("yyyy-MM-dd")
        self.deadline_edit.setEnabled(False)

        if task and task.deadline:
            self.deadline_check.setChecked(True)
            self.deadline_edit.setEnabled(True)

        self.deadline_check.toggled.connect(self.deadline_edit.setEnabled)

        dl_layout = QHBoxLayout()
        dl_layout.setSpacing(12)
        dl_layout.addWidget(self.deadline_check)
        dl_layout.addWidget(self.deadline_edit)
        form.addRow("Határidő:", dl_layout)

        # Buttons
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Mentés")
        cancel_btn = buttons.button(QDialogButtonBox.StandardButton.Cancel)
        cancel_btn.setText("Mégse")
        cancel_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {_SECONDARY_TEXT};
                border: 1px solid {_BORDER};
            }}
            QPushButton:hover {{
                background-color: {_SURFACE_VARIANT};
                color: {_PRIMARY_TEXT};
            }}
        """)
        buttons.accepted.connect(self._validate_and_accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def _validate_and_accept(self):
        if not self.title_edit.text().strip():
            QMessageBox.warning(self, "Hiba", "A cím megadása kötelező!")
            return
        self.accept()

    def get_task_data(self) -> dict:
        return {
            "title": self.title_edit.text().strip(),
            "description": self.desc_edit.toPlainText().strip(),
            "quadrant": self.quadrant_combo.currentData(),
            "deadline": (
                self.deadline_edit.date().toString("yyyy-MM-dd")
                if self.deadline_check.isChecked()
                else None
            ),
        }


# ══════════════════════════════════════════════════════════════
#  Bin Dialog
# ══════════════════════════════════════════════════════════════
class BinDialog(QDialog):
    """Dialog showing deleted tasks (recycle bin)."""

    def __init__(self, bin_tasks: List[Task], parent=None):
        super().__init__(parent)
        self.bin_tasks = list(bin_tasks)
        self.changed = False
        self.restored_tasks: List[Task] = []
        self.setWindowTitle("🗑️ Kuka")
        self.setMinimumSize(560, 460)
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {_SURFACE};
                color: {_PRIMARY_TEXT};
            }}
            QLabel {{
                color: {_PRIMARY_TEXT};
                font-family: {_FONT};
            }}
            QPushButton {{
                font-family: {_FONT};
                border-radius: 8px;
                padding: 8px 16px;
                font-size: 12px;
                font-weight: 500;
            }}
        """)
        self._build()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        # Header
        header = QHBoxLayout()
        title = QLabel(f"🗑️ Kuka  ·  {len(self.bin_tasks)} feladat")
        title.setFont(QFont("Segoe UI Variable", 18, QFont.Weight.DemiBold))
        title.setStyleSheet(f"color: {_PRIMARY_TEXT}; background: transparent;")
        header.addWidget(title)
        header.addStretch()

        if self.bin_tasks:
            clear_btn = QPushButton("Összes törlése")
            clear_btn.setStyleSheet(f"""
                QPushButton {{ background: rgba(207,102,121,0.15); color: {_ACCENT_RED}; border: 1px solid rgba(207,102,121,0.3); }}
                QPushButton:hover {{ background: rgba(207,102,121,0.25); }}
            """)
            clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            clear_btn.clicked.connect(self._clear_all)
            header.addWidget(clear_btn)

        layout.addLayout(header)

        # Scrollable list
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet(_SCROLLBAR_QSS)

        self.list_widget = QWidget()
        self.list_widget.setStyleSheet("background: transparent;")
        self.list_layout = QVBoxLayout(self.list_widget)
        self.list_layout.setContentsMargins(0, 0, 0, 0)
        self.list_layout.setSpacing(6)

        self._populate_list()

        scroll.setWidget(self.list_widget)
        layout.addWidget(scroll, stretch=1)

        # Close button
        close_btn = QPushButton("Bezárás")
        close_btn.setStyleSheet(f"""
            QPushButton {{ background: {_ACCENT_BLUE}; color: white; padding: 10px 28px; font-size: 13px; }}
            QPushButton:hover {{ background: #5AABFF; }}
        """)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn, alignment=Qt.AlignmentFlag.AlignRight)

    def _populate_list(self):
        while self.list_layout.count():
            item = self.list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not self.bin_tasks:
            empty_label = QLabel("A kuka üres.")
            empty_label.setFont(QFont("Segoe UI Variable", 13))
            empty_label.setStyleSheet(f"color: {_SECONDARY_TEXT}; background: transparent;")
            empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.list_layout.addWidget(empty_label)
            return

        for task in self.bin_tasks:
            accent = QUADRANT_ACCENT_COLORS.get(task.quadrant, "#6E6E73")
            card = QFrame()
            card.setStyleSheet(f"""
                QFrame {{
                    background: {_SURFACE_VARIANT};
                    border-radius: 10px;
                    border-left: 3px solid {accent};
                }}
            """)
            row = QHBoxLayout(card)
            row.setContentsMargins(14, 10, 14, 10)

            # Task info
            info_col = QVBoxLayout()
            info_col.setSpacing(3)
            name_lbl = QLabel(task.title)
            name_lbl.setFont(QFont("Segoe UI Variable", 13, QFont.Weight.Medium))
            name_lbl.setStyleSheet(f"color: {_PRIMARY_TEXT}; background: transparent;")
            info_col.addWidget(name_lbl)

            days = task.days_until_purge()
            meta_text = f"Q{task.quadrant}  ·  {days} nap van hátra"
            meta = QLabel(meta_text)
            meta.setFont(QFont("Segoe UI Variable", 11))
            meta_color = _ACCENT_RED if days <= 5 else _SECONDARY_TEXT
            meta.setStyleSheet(f"color: {meta_color}; background: transparent;")
            info_col.addWidget(meta)
            row.addLayout(info_col, stretch=1)

            # Restore button
            restore_btn = QPushButton("Visszaállítás")
            restore_btn.setStyleSheet(f"""
                QPushButton {{ background: rgba(52,199,89,0.12); color: {_ACCENT_GREEN}; border: 1px solid rgba(52,199,89,0.25); }}
                QPushButton:hover {{ background: rgba(52,199,89,0.22); }}
            """)
            restore_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            restore_btn.clicked.connect(lambda _, tid=task.id: self._restore(tid))
            row.addWidget(restore_btn)

            # Permanent delete
            del_btn = QPushButton("✕")
            del_btn.setFixedSize(32, 32)
            del_btn.setStyleSheet(f"""
                QPushButton {{ background: rgba(207,102,121,0.12); color: {_ACCENT_RED}; border-radius: 8px; font-size: 14px; }}
                QPushButton:hover {{ background: rgba(207,102,121,0.25); }}
            """)
            del_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            del_btn.clicked.connect(lambda _, tid=task.id: self._perm_delete(tid))
            row.addWidget(del_btn)

            self.list_layout.addWidget(card)

        self.list_layout.addStretch()

    def _restore(self, task_id: str):
        task = next((t for t in self.bin_tasks if t.id == task_id), None)
        if task:
            task.deleted_at = None
            self.restored_tasks.append(task)
            self.bin_tasks = [t for t in self.bin_tasks if t.id != task_id]
            self.changed = True
            self._populate_list()

    def _perm_delete(self, task_id: str):
        reply = QMessageBox.question(
            self,
            "Végleges törlés",
            "Biztosan véglegesen törölni szeretnéd ezt a feladatot?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.bin_tasks = [t for t in self.bin_tasks if t.id != task_id]
            self.changed = True
            self._populate_list()

    def _clear_all(self):
        reply = QMessageBox.question(
            self,
            "Kuka ürítése",
            f"Biztosan törölni szeretnéd az összes ({len(self.bin_tasks)}) feladatot a kukából?\n\nEz a művelet nem visszavonható!",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.bin_tasks.clear()
            self.changed = True
            self._populate_list()


# ══════════════════════════════════════════════════════════════
#  Main Window
# ══════════════════════════════════════════════════════════════
class MainWindow(QMainWindow):
    """Eisenhower Matrix main application window."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Eisenhower Mátrix")
        self.setMinimumSize(QSize(1200, 800))
        self.tasks: List[Task] = load_tasks()
        self.ideas: List[Task] = load_ideas()
        self.bin_tasks: List[Task] = load_bin()
        self.filter_text = ""
        self._setup_ui()
        self._refresh_all()

    def _setup_ui(self):
        # Global dark theme
        self.setStyleSheet(f"""
            QMainWindow {{
                background-color: {_BG};
            }}
            QToolTip {{
                background-color: {_SURFACE_VARIANT};
                color: {_PRIMARY_TEXT};
                border: 1px solid {_BORDER};
                border-radius: 6px;
                padding: 4px 8px;
                font-family: {_FONT};
            }}
        """)

        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(16, 0, 16, 16)
        root_layout.setSpacing(12)

        # ── Top bar ──────────────────────────────────────────
        top_bar_frame = QFrame()
        top_bar_frame.setFixedHeight(56)
        top_bar_frame.setStyleSheet(f"""
            QFrame {{
                background: {_BG};
                border-bottom: 1px solid {_BORDER};
            }}
        """)
        top_bar = QHBoxLayout(top_bar_frame)
        top_bar.setContentsMargins(4, 0, 4, 0)
        top_bar.setSpacing(16)

        # Title
        title_label = QLabel("Eisenhower Mátrix")
        title_label.setFont(QFont("Segoe UI Variable", 22, QFont.Weight.DemiBold))
        title_label.setStyleSheet(f"color: {_PRIMARY_TEXT}; background: transparent; border: none;")
        top_bar.addWidget(title_label)

        top_bar.addStretch()

        # Search bar
        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("Keresés...")
        self.search_bar.setFixedWidth(320)
        self.search_bar.setFont(QFont("Segoe UI Variable", 13))
        self.search_bar.setStyleSheet(f"""
            QLineEdit {{
                background-color: {_SURFACE_VARIANT};
                color: {_PRIMARY_TEXT};
                border: 1px solid transparent;
                border-radius: 8px;
                padding: 8px 14px;
                font-family: {_FONT};
                selection-background-color: {_ACCENT_BLUE};
            }}
            QLineEdit:focus {{
                border: 1px solid {_ACCENT_BLUE};
            }}
        """)
        self.search_bar.textChanged.connect(self._on_search)
        top_bar.addWidget(self.search_bar)

        # Bin button
        self.bin_btn = QPushButton("🗑️  Kuka")
        self.bin_btn.setFont(QFont("Segoe UI Variable", 12, QFont.Weight.Medium))
        self.bin_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.bin_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {_SURFACE_VARIANT};
                color: {_SECONDARY_TEXT};
                border: 1px solid {_BORDER};
                border-radius: 8px;
                padding: 8px 16px;
                font-family: {_FONT};
            }}
            QPushButton:hover {{
                background-color: {_BORDER};
                color: {_PRIMARY_TEXT};
            }}
        """)
        self.bin_btn.clicked.connect(self._open_bin)
        self._update_bin_badge()
        top_bar.addWidget(self.bin_btn)

        root_layout.addWidget(top_bar_frame)

        content_row = QHBoxLayout()
        content_row.setSpacing(0)

        # Inbox panel
        self.inbox_panel = InboxPanel()
        self.inbox_panel.task_deleted.connect(self._delete_task)
        self.inbox_panel.task_edit_requested.connect(self._edit_task)
        self.inbox_panel.task_clicked.connect(self._show_detail)
        self.inbox_panel.task_dropped.connect(self._move_task)
        self.inbox_panel.quick_add.connect(self._quick_add_inbox)
        self.inbox_panel.task_send_to_ideas.connect(self._task_to_idea)
        self.inbox_panel.task_mark_done.connect(self._mark_task_done)

        # Ideas panel
        self.ideas_panel = IdeasPanel()
        self.ideas_panel.idea_deleted.connect(self._delete_idea)
        self.ideas_panel.idea_added.connect(self._add_idea)
        self.ideas_panel.idea_send_to_inbox.connect(self._idea_to_inbox)

        # Completed panel
        self.completed_panel = CompletedPanel()
        self.completed_panel.perm_delete_requested.connect(self._perm_delete_completed)
        self.completed_panel.task_restore_to_inbox.connect(self._restore_to_inbox)
        self.completed_panel.task_clicked.connect(self._show_detail)
        
        # Combined custom sidebar layout
        self.sidebar_system = SidebarSystem(self.inbox_panel, self.ideas_panel, self.completed_panel)
        content_row.addWidget(self.sidebar_system)

        grid = QGridLayout()
        grid.setSpacing(12)

        self.quadrants: dict[int, QuadrantPanel] = {}
        positions = {1: (0, 0), 2: (0, 1), 3: (1, 0), 4: (1, 1)}

        for q, (row, col) in positions.items():
            panel = QuadrantPanel(q)
            panel.task_deleted.connect(self._delete_task)
            panel.task_edit_requested.connect(self._edit_task)
            panel.task_clicked.connect(self._show_detail)
            panel.task_dropped_at.connect(self._move_task_at)
            panel.add_task_requested.connect(self._add_task)
            panel.task_send_to_ideas.connect(self._task_to_idea)
            panel.task_mark_done.connect(self._mark_task_done)
            grid.addWidget(panel, row, col)
            self.quadrants[q] = panel

        grid_wrapper = QWidget()
        grid_wrapper.setLayout(grid)
        content_row.addWidget(grid_wrapper, stretch=1)

        # Detail panel (hidden initially)
        self.detail_panel = DetailPanel()
        self.detail_panel.setVisible(False)
        self.detail_panel.task_updated.connect(self._on_detail_updated)
        self.detail_panel.close_requested.connect(self._close_detail)
        content_row.addWidget(self.detail_panel)

        root_layout.addLayout(content_row, stretch=1)

    # ── Actions ────────────────────────────────────────────

    def _refresh_all(self):
        for panel in self.quadrants.values():
            panel.refresh(self.tasks, self.filter_text)
        self.inbox_panel.refresh(self.tasks, self.filter_text)
        self.ideas_panel.refresh(self.ideas)
        self.completed_panel.refresh(self.tasks)

    def _save_and_refresh(self):
        save_tasks(self.tasks)
        save_ideas(self.ideas)
        self._refresh_all()

    def _on_search(self, text: str):
        self.filter_text = text
        self._refresh_all()

    def _add_task(self, quadrant: int):
        dlg = TaskDialog(self, default_quadrant=quadrant)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            data = dlg.get_task_data()
            task = Task(
                title=data["title"],
                description=data["description"],
                quadrant=data["quadrant"],
                deadline=data["deadline"],
            )
            self.tasks.append(task)
            self._save_and_refresh()

    def _edit_task(self, task_id: str):
        self._show_detail(task_id)

    def _delete_task(self, task_id: str):
        task = self._find_task(task_id)
        if not task:
            return
        reply = QMessageBox.question(
            self,
            "Feladat törlése",
            f"Biztosan törölni szeretnéd a következő feladatot?\n\n\"{task.title}\"",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            task.deleted_at = date.today().isoformat()
            self.tasks = [t for t in self.tasks if t.id != task_id]
            self.bin_tasks.append(task)
            save_tasks(self.tasks)
            save_bin(self.bin_tasks)
            self._update_bin_badge()
            self._refresh_all()

    def _move_task(self, task_id: str, new_quadrant: int):
        if task_id.startswith("idea:"):
            real_id = task_id.split(":", 1)[1]
            idea = next((i for i in self.ideas if i.id == real_id), None)
            if idea:
                self.ideas.remove(idea)
                idea.quadrant = new_quadrant
                self.tasks.append(idea)
                self._save_and_refresh()
            return

        task = self._find_task(task_id)
        if task and task.quadrant != new_quadrant:
            task.quadrant = new_quadrant
            # Clear completed status when dragging back
            if task.status == "elvegzett":
                task.status = None
            self._save_and_refresh()

    def _move_task_at(self, task_id: str, new_quadrant: int, position: int):
        """Move a task to a specific position within a quadrant."""
        if task_id.startswith("idea:"):
            real_id = task_id.split(":", 1)[1]
            idea = next((i for i in self.ideas if i.id == real_id), None)
            if not idea:
                return
            self.ideas.remove(idea)
            idea.quadrant = new_quadrant
            task = idea
            self.tasks.append(idea)
        else:
            task = self._find_task(task_id)

        if not task:
            return

        task.quadrant = new_quadrant
        # Clear completed status when dragging back to a quadrant
        if task.status == "elvegzett":
            task.status = None

        # Get all tasks in the target quadrant sorted by order, excluding the moved one
        siblings = sorted(
            [t for t in self.tasks if t.quadrant == new_quadrant and t.id != task.id],
            key=lambda t: t.order,
        )

        # Insert at position
        position = max(0, min(position, len(siblings)))
        siblings.insert(position, task)

        # Reassign order values
        for i, t in enumerate(siblings):
            t.order = i

        self._save_and_refresh()

    def _find_task(self, task_id: str) -> Optional[Task]:
        for t in self.tasks:
            if t.id == task_id:
                return t
        return None

    def _update_bin_badge(self):
        count = len(self.bin_tasks)
        self.bin_btn.setText(f"🗑️  Kuka ({count})" if count else "🗑️  Kuka")

    def _open_bin(self):
        dlg = BinDialog(self.bin_tasks, self)
        dlg.exec()
        if dlg.changed:
            self.bin_tasks = dlg.bin_tasks
            for task in dlg.restored_tasks:
                self.tasks.append(task)
            save_tasks(self.tasks)
            save_bin(self.bin_tasks)
            self._update_bin_badge()
            self._refresh_all()

    # ── Detail panel ──────────────────────────────────────────

    def _show_detail(self, task_id: str):
        task = self._find_task(task_id)
        if not task:
            return
        self.detail_panel.set_task(task)
        self.detail_panel.setVisible(True)

    def _close_detail(self):
        self.detail_panel.setVisible(False)

    def _on_detail_updated(self):
        """The detail panel changed a task field — save and refresh."""
        self._save_and_refresh()

    def _quick_add_inbox(self, title: str):
        task = Task(title=title, quadrant=0)
        self.tasks.append(task)
        self._save_and_refresh()

    def _add_idea(self, title: str):
        task = Task(title=title, quadrant=0)
        self.ideas.append(task)
        self._save_and_refresh()

    def _delete_idea(self, task_id: str):
        idea = next((i for i in self.ideas if i.id == task_id), None)
        if idea:
            self.ideas.remove(idea)
            self._save_and_refresh()

    def _task_to_idea(self, task_id: str):
        """Convert an inbox task into an idea."""
        task = self._find_task(task_id)
        if task:
            self.tasks.remove(task)
            task.status = None
            task.quadrant = 0
            self.ideas.append(task)
            self._save_and_refresh()

    def _mark_task_done(self, task_id: str):
        """Mark a task as completed (elvegzett) via context menu."""
        task = self._find_task(task_id)
        if task:
            task.status = "elvegzett"
            self._save_and_refresh()

    def _idea_to_inbox(self, idea_id: str):
        """Promote an idea to an inbox task."""
        idea = next((i for i in self.ideas if i.id == idea_id), None)
        if idea:
            self.ideas.remove(idea)
            idea.quadrant = 0
            self.tasks.append(idea)
            self._save_and_refresh()

    def _restore_to_inbox(self, task_id: str):
        """Unmark a completed task and move it back to the inbox."""
        task = self._find_task(task_id)
        if task:
            task.status = None
            task.quadrant = 0
            self._save_and_refresh()

    def _perm_delete_completed(self, task_id: str):
        reply = QMessageBox.question(
            self,
            "Feladat végleges törlése",
            "Biztosan véglegesen törölni szeretnéd ezt a feladatot?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.tasks = [t for t in self.tasks if t.id != task_id]
            self._save_and_refresh()
