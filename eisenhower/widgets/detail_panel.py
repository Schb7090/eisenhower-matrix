"""Task detail panel — right-side drawer showing task details,
Google Drive link, and project folder integration."""

from __future__ import annotations

import os
import re
import webbrowser
from typing import Optional

from PyQt6.QtCore import Qt, pyqtSignal, QSize
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QFrame,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QDateEdit,
    QCheckBox,
    QMessageBox,
    QSizePolicy,
    QWidget,
    QScrollArea,
    QTextEdit,
    QComboBox,
)
from datetime import date

from models import Task
from widgets.task_card import QUADRANT_ACCENT_COLORS, STATUS_COLORS, TaskCard

# Import quadrant names for the combo box
from widgets.quadrant import QUADRANT_NAMES_CLEAN

# ── Config ────────────────────────────────────────────────────
BASE_PROJECTS_PATH = r"C:\Eisenhower-mátrix app\memo"

# ── MD3 tokens (shared with app.py) ──────────────────────────
_SURFACE = "#1C1C1E"
_SURFACE_VARIANT = "#2C2C2E"
_BORDER = "#3A3A3C"
_PRIMARY_TEXT = "#F5F5F7"
_SECONDARY_TEXT = "#8E8E93"
_ACCENT_BLUE = "#4A9EF5"
_ACCENT_RED = "#CF6679"
_FONT = '"Segoe UI Variable", "Segoe UI", system-ui, sans-serif'


def _sanitize_folder_name(name: str) -> str:
    """Create a filesystem-safe folder name from a task title."""
    name = re.sub(r'[<>:"/\\|?*]', '', name)
    name = name.strip('. ')
    return name[:100] or "project"


class DetailPanel(QFrame):
    """Right-side detail panel for a selected task."""

    task_updated = pyqtSignal()   # emitted when any field changes
    close_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._task: Optional[Task] = None
        self.setObjectName("DetailPanel")
        self.setFixedWidth(380)
        self.setStyleSheet(f"""
            #DetailPanel {{
                background-color: {_SURFACE};
                border-left: 1px solid {_BORDER};
            }}
        """)
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(0)

        # ── Close button row ──
        close_row = QHBoxLayout()
        close_row.addStretch()
        close_btn = QPushButton("✕")
        close_btn.setFixedSize(30, 30)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent; border: none;
                color: {_SECONDARY_TEXT}; font-size: 16px; border-radius: 15px;
            }}
            QPushButton:hover {{ background: {_SURFACE_VARIANT}; color: {_PRIMARY_TEXT}; }}
        """)
        close_btn.clicked.connect(self.close_requested.emit)
        close_row.addWidget(close_btn)
        root.addLayout(close_row)

        # ── Title ──
        self.title_edit = QLineEdit()
        self.title_edit.setFont(QFont("Segoe UI Variable", 18, QFont.Weight.DemiBold))
        self.title_edit.setStyleSheet(f"""
            QLineEdit {{
                background: transparent; border: none; color: {_PRIMARY_TEXT};
                padding: 4px 0; font-family: {_FONT};
            }}
            QLineEdit:focus {{ border-bottom: 2px solid {_ACCENT_BLUE}; }}
        """)
        self.title_edit.editingFinished.connect(self._on_title_changed)
        root.addWidget(self.title_edit)

        root.addSpacing(12)

        # ── Deadline row ──
        dl_row = QHBoxLayout()
        dl_row.setSpacing(10)
        dl_icon = QLabel("📅")
        dl_icon.setStyleSheet("background: transparent;")
        dl_row.addWidget(dl_icon)

        self.deadline_check = QCheckBox("Határidő")
        self.deadline_check.setStyleSheet(f"""
            QCheckBox {{ color: {_SECONDARY_TEXT}; font-family: {_FONT}; font-size: 13px; spacing: 6px; background: transparent; }}
            QCheckBox::indicator {{ width: 16px; height: 16px; border-radius: 4px;
                border: 2px solid {_BORDER}; background: {_SURFACE_VARIANT}; }}
            QCheckBox::indicator:checked {{ background: {_ACCENT_BLUE}; border-color: {_ACCENT_BLUE}; }}
        """)
        self.deadline_check.toggled.connect(self._on_deadline_toggled)
        dl_row.addWidget(self.deadline_check)

        self.deadline_edit = QDateEdit()
        self.deadline_edit.setCalendarPopup(True)
        self.deadline_edit.setDisplayFormat("yyyy-MM-dd")
        self.deadline_edit.setStyleSheet(f"""
            QDateEdit {{
                background: {_SURFACE_VARIANT}; color: {_PRIMARY_TEXT};
                border: 1px solid {_BORDER}; border-radius: 6px;
                padding: 4px 8px; font-family: {_FONT}; font-size: 12px;
            }}
            QDateEdit:focus {{ border-color: {_ACCENT_BLUE}; }}
        """)
        self.deadline_edit.dateChanged.connect(self._on_deadline_changed)
        dl_row.addWidget(self.deadline_edit)
        dl_row.addStretch()
        root.addLayout(dl_row)

        root.addSpacing(14)

        # ── Quadrant selector ──
        q_row = QHBoxLayout()
        q_row.setSpacing(10)
        q_icon = QLabel("📌")
        q_icon.setStyleSheet("background: transparent;")
        q_row.addWidget(q_icon)

        q_label = QLabel("Kvadráns:")
        q_label.setFont(QFont("Segoe UI Variable", 13))
        q_label.setStyleSheet(f"color: {_SECONDARY_TEXT}; background: transparent;")
        q_row.addWidget(q_label)

        self.quadrant_combo = QComboBox()
        for q in (0, 1, 2, 3, 4):
            prefix = "📥" if q == 0 else f"Q{q}"
            self.quadrant_combo.addItem(f"{prefix}: {QUADRANT_NAMES_CLEAN[q]}", q)
        self.quadrant_combo.setStyleSheet(f"""
            QComboBox {{
                background: {_SURFACE_VARIANT}; color: {_PRIMARY_TEXT};
                border: 1px solid {_BORDER}; border-radius: 6px;
                padding: 4px 10px; font-family: {_FONT}; font-size: 12px;
                min-width: 180px;
            }}
            QComboBox:focus {{ border-color: {_ACCENT_BLUE}; }}
            QComboBox::drop-down {{ border: none; padding-right: 8px; }}
            QComboBox QAbstractItemView {{
                background: {_SURFACE_VARIANT}; color: {_PRIMARY_TEXT};
                border: 1px solid {_BORDER}; border-radius: 6px;
                selection-background-color: rgba(74,158,245,0.25);
            }}
        """)
        self.quadrant_combo.currentIndexChanged.connect(self._on_quadrant_changed)
        q_row.addWidget(self.quadrant_combo)
        q_row.addStretch()
        root.addLayout(q_row)

        root.addSpacing(14)

        # ── Status segmented control ──
        status_label = QLabel("Státusz")
        status_label.setFont(QFont("Segoe UI Variable", 12, QFont.Weight.Medium))
        status_label.setStyleSheet(f"color: {_SECONDARY_TEXT}; background: transparent;")
        root.addWidget(status_label)

        root.addSpacing(6)

        status_row = QHBoxLayout()
        status_row.setSpacing(4)

        status_frame = QFrame()
        status_frame.setStyleSheet(f"""
            QFrame {{
                background: {_SURFACE_VARIANT};
                border-radius: 8px;
                padding: 3px;
            }}
        """)
        status_inner = QHBoxLayout(status_frame)
        status_inner.setContentsMargins(3, 3, 3, 3)
        status_inner.setSpacing(3)

        self.status_buttons: dict[str, QPushButton] = {}
        for key, info in STATUS_COLORS.items():
            btn = QPushButton(info["label"])
            btn.setCheckable(True)
            btn.setFont(QFont("Segoe UI Variable", 11))
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            color = info["color"]
            r, g, b = TaskCard._hex_to_rgb(color)
            btn.setStyleSheet(f"""
                QPushButton {{
                    background: transparent;
                    color: {_SECONDARY_TEXT};
                    border: none;
                    border-radius: 6px;
                    padding: 6px 12px;
                    font-family: {_FONT};
                }}
                QPushButton:hover {{
                    background: rgba({r},{g},{b}, 0.12);
                    color: {_PRIMARY_TEXT};
                }}
                QPushButton:checked {{
                    background: rgba({r},{g},{b}, 0.25);
                    color: {color};
                    font-weight: 600;
                }}
            """)
            btn.toggled.connect(lambda checked, k=key: self._on_status_toggled(k, checked))
            status_inner.addWidget(btn)
            self.status_buttons[key] = btn

        root.addWidget(status_frame)

        root.addSpacing(14)

        # ── Description ──
        desc_label = QLabel("Leírás")
        desc_label.setFont(QFont("Segoe UI Variable", 12, QFont.Weight.Medium))
        desc_label.setStyleSheet(f"color: {_SECONDARY_TEXT}; background: transparent;")
        root.addWidget(desc_label)

        root.addSpacing(4)

        self.desc_edit = QTextEdit()
        self.desc_edit.setPlaceholderText("Leírás hozzáadása...")
        self.desc_edit.setMaximumHeight(120)
        self.desc_edit.setFont(QFont("Segoe UI Variable", 12))
        self.desc_edit.setStyleSheet(f"""
            QTextEdit {{
                background: {_SURFACE_VARIANT}; color: {_PRIMARY_TEXT};
                border: 1px solid transparent; border-radius: 8px;
                padding: 8px 10px; font-family: {_FONT};
            }}
            QTextEdit:focus {{ border-color: {_ACCENT_BLUE}; }}
        """)
        self.desc_edit.textChanged.connect(self._on_desc_changed)
        root.addWidget(self.desc_edit)

        root.addSpacing(16)

        # ── Divider ──
        divider = QFrame()
        divider.setFixedHeight(1)
        divider.setStyleSheet(f"background: {_BORDER};")
        root.addWidget(divider)

        root.addSpacing(16)

        # ── Google Drive row ──
        drive_header = self._action_row_header("🔺", "Google Drive")
        self.drive_label = drive_header["label"]
        self.drive_row_btn = drive_header["frame"]
        self.drive_row_btn.mousePressEvent = lambda e: self._toggle_drive_input()
        root.addWidget(self.drive_row_btn)

        # Drive link input (hidden initially)
        self.drive_input_frame = QFrame()
        self.drive_input_frame.setStyleSheet("background: transparent;")
        self.drive_input_frame.setVisible(False)
        di_layout = QVBoxLayout(self.drive_input_frame)
        di_layout.setContentsMargins(32, 4, 0, 0)
        di_layout.setSpacing(8)

        self.drive_input = QLineEdit()
        self.drive_input.setPlaceholderText("Google Drive URL beillesztése...")
        self.drive_input.setFont(QFont("Segoe UI Variable", 12))
        self.drive_input.setStyleSheet(f"""
            QLineEdit {{
                background: {_SURFACE_VARIANT}; color: {_PRIMARY_TEXT};
                border: 1px solid transparent; border-radius: 8px;
                padding: 8px 12px; font-family: {_FONT};
            }}
            QLineEdit:focus {{ border-color: {_ACCENT_BLUE}; }}
        """)
        di_layout.addWidget(self.drive_input)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        self.drive_save_btn = QPushButton("Mentés")
        self.drive_save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.drive_save_btn.setStyleSheet(self._text_btn_qss())
        self.drive_save_btn.clicked.connect(self._save_drive_link)
        btn_row.addWidget(self.drive_save_btn)

        self.drive_open_btn = QPushButton("Megnyitás")
        self.drive_open_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.drive_open_btn.setStyleSheet(self._text_btn_qss())
        self.drive_open_btn.clicked.connect(self._open_drive_link)
        btn_row.addWidget(self.drive_open_btn)

        btn_row.addStretch()
        di_layout.addLayout(btn_row)
        root.addWidget(self.drive_input_frame)

        root.addSpacing(8)

        # ── Project Folder row ──
        folder_header = self._action_row_header("📁", "Projektmappa")
        self.folder_label = folder_header["label"]
        self.folder_row_btn = folder_header["frame"]
        self.folder_row_btn.mousePressEvent = lambda e: self._handle_folder_click()
        root.addWidget(self.folder_row_btn)

        root.addStretch()

    # ── Helpers ───────────────────────────────────────────────

    def _action_row_header(self, icon_text: str, label_text: str) -> dict:
        frame = QFrame()
        frame.setCursor(Qt.CursorShape.PointingHandCursor)
        frame.setStyleSheet(f"""
            QFrame {{
                background: transparent;
                border-radius: 8px;
                padding: 6px 8px;
            }}
            QFrame:hover {{
                background: {_SURFACE_VARIANT};
            }}
        """)
        row = QHBoxLayout(frame)
        row.setContentsMargins(8, 8, 8, 8)
        row.setSpacing(12)

        icon = QLabel(icon_text)
        icon.setFixedWidth(24)
        icon.setStyleSheet(f"font-size: 18px; background: transparent; color: {_ACCENT_BLUE};")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        row.addWidget(icon)

        label = QLabel(label_text)
        label.setFont(QFont("Segoe UI Variable", 13, QFont.Weight.Medium))
        label.setStyleSheet(f"color: {_PRIMARY_TEXT}; background: transparent;")
        label.setWordWrap(True)
        row.addWidget(label, stretch=1)

        arrow = QLabel("›")
        arrow.setStyleSheet(f"color: {_SECONDARY_TEXT}; font-size: 18px; background: transparent;")
        row.addWidget(arrow)

        return {"frame": frame, "label": label}

    @staticmethod
    def _text_btn_qss() -> str:
        return f"""
            QPushButton {{
                background: transparent; color: {_ACCENT_BLUE};
                border: none; font-family: {_FONT}; font-size: 13px;
                font-weight: 500; padding: 6px 14px; border-radius: 6px;
            }}
            QPushButton:hover {{ background: rgba(74,158,245,0.12); }}
        """

    # ── Public API ────────────────────────────────────────────

    def set_task(self, task: Task):
        """Populate the panel with a task's data."""
        self._task = task
        self.title_edit.setText(task.title)

        # Deadline
        has_dl = task.deadline is not None
        self.deadline_check.blockSignals(True)
        self.deadline_check.setChecked(has_dl)
        self.deadline_check.blockSignals(False)
        self.deadline_edit.setVisible(has_dl)
        if has_dl:
            self.deadline_edit.blockSignals(True)
            self.deadline_edit.setDate(date.fromisoformat(task.deadline))
            self.deadline_edit.blockSignals(False)

        # Drive link
        if task.drive_link:
            truncated = task.drive_link[:40] + "..." if len(task.drive_link) > 40 else task.drive_link
            self.drive_label.setText(truncated)
            self.drive_input.setText(task.drive_link)
        else:
            self.drive_label.setText("Google Drive")
            self.drive_input.clear()
        self.drive_input_frame.setVisible(False)

        # Folder
        if task.folder_path and os.path.isdir(task.folder_path):
            self.folder_label.setText(task.folder_path)
        elif task.folder_path:
            self.folder_label.setText(f"{task.folder_path} (hiányzik)")
        else:
            self.folder_label.setText("Projektmappa")

        # Description
        self.desc_edit.blockSignals(True)
        self.desc_edit.setPlainText(task.description or "")
        self.desc_edit.blockSignals(False)

        # Quadrant
        self.quadrant_combo.blockSignals(True)
        self.quadrant_combo.setCurrentIndex(task.quadrant)
        self.quadrant_combo.blockSignals(False)

        # Status
        for key, btn in self.status_buttons.items():
            btn.blockSignals(True)
            btn.setChecked(task.status == key)
            btn.blockSignals(False)

    # ── Slots ─────────────────────────────────────────────────

    def _sync_readme(self):
        """Update README.md in the project folder if it exists."""
        if self._task and self._task.folder_path and os.path.isdir(self._task.folder_path):
            self._write_project_readme(self._task.folder_path)

    def _on_title_changed(self):
        if self._task and self.title_edit.text().strip():
            self._task.title = self.title_edit.text().strip()
            self.task_updated.emit()
            self._sync_readme()

    def _on_status_toggled(self, key: str, checked: bool):
        if not self._task:
            return
        if checked:
            # Uncheck other buttons (radio behavior)
            for k, btn in self.status_buttons.items():
                if k != key:
                    btn.blockSignals(True)
                    btn.setChecked(False)
                    btn.blockSignals(False)
            self._task.status = key
        else:
            # Toggling off → no status
            self._task.status = None
        self.task_updated.emit()
        self._sync_readme()

    def _on_desc_changed(self):
        if self._task:
            self._task.description = self.desc_edit.toPlainText().strip()
            self.task_updated.emit()
            self._sync_readme()

    def _on_quadrant_changed(self, index: int):
        if self._task:
            new_q = self.quadrant_combo.currentData()
            if new_q is not None and self._task.quadrant != new_q:
                self._task.quadrant = new_q
                self.task_updated.emit()
                self._sync_readme()

    def _on_deadline_toggled(self, checked: bool):
        self.deadline_edit.setVisible(checked)
        if self._task:
            if checked:
                self._task.deadline = self.deadline_edit.date().toString("yyyy-MM-dd")
            else:
                self._task.deadline = None
            self.task_updated.emit()
            self._sync_readme()

    def _on_deadline_changed(self, qdate):
        if self._task and self.deadline_check.isChecked():
            self._task.deadline = qdate.toString("yyyy-MM-dd")
            self.task_updated.emit()
            self._sync_readme()

    def _toggle_drive_input(self):
        self.drive_input_frame.setVisible(not self.drive_input_frame.isVisible())

    def _save_drive_link(self):
        if self._task:
            url = self.drive_input.text().strip()
            self._task.drive_link = url if url else None
            if url:
                truncated = url[:40] + "..." if len(url) > 40 else url
                self.drive_label.setText(truncated)
            else:
                self.drive_label.setText("Google Drive")
            self.drive_input_frame.setVisible(False)
            self.task_updated.emit()
            # Update README if folder exists
            if self._task.folder_path and os.path.isdir(self._task.folder_path):
                self._write_project_readme(self._task.folder_path)

    def _open_drive_link(self):
        if self._task and self._task.drive_link:
            webbrowser.open(self._task.drive_link)

    def _write_project_readme(self, folder_path: str):
        """Create / overwrite a README.md inside the project folder."""
        if not self._task:
            return
        t = self._task
        lines = [f"# {t.title}", ""]

        if t.deadline:
            lines.append(f"**Határidő:** {t.deadline}")
            lines.append("")

        lines.append(f"**Létrehozva:** {t.created_at}")
        lines.append("")

        if t.description:
            lines.append("## Leírás")
            lines.append("")
            lines.append(t.description)
            lines.append("")

        if t.drive_link:
            lines.append("## Google Drive")
            lines.append("")
            lines.append(f"[Megnyitás]({t.drive_link})")
            lines.append("")

        md_path = os.path.join(folder_path, "README.md")
        with open(md_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

    def _handle_folder_click(self):
        if not self._task:
            return

        if self._task.folder_path and os.path.isdir(self._task.folder_path):
            # Folder exists → open it
            os.startfile(self._task.folder_path)
            return

        if self._task.folder_path and not os.path.isdir(self._task.folder_path):
            # Path was saved but folder is missing — offer to re-create
            reply = QMessageBox.question(
                self,
                "Mappa hiányzik",
                f"A projektmappa nem található:\n{self._task.folder_path}\n\nSzeretnéd újra létrehozni?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes,
            )
            if reply == QMessageBox.StandardButton.Yes:
                os.makedirs(self._task.folder_path, exist_ok=True)
                self._write_project_readme(self._task.folder_path)
                self.folder_label.setText(self._task.folder_path)
                self.task_updated.emit()
                os.startfile(self._task.folder_path)
            return

        # No folder set yet — ask to create
        folder_name = _sanitize_folder_name(self._task.title)
        target_path = os.path.join(BASE_PROJECTS_PATH, folder_name)

        reply = QMessageBox.question(
            self,
            "Projektmappa létrehozása",
            f"Szeretnéd létrehozni a projektmappát?\n\n{target_path}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if reply == QMessageBox.StandardButton.Yes:
            os.makedirs(target_path, exist_ok=True)
            self._task.folder_path = target_path
            self._write_project_readme(target_path)
            self.folder_label.setText(target_path)
            self.task_updated.emit()
            os.startfile(target_path)
