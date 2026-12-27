import ctypes
import json
import os
import shutil
import sys
from ctypes import wintypes
from datetime import datetime

import pymupdf

pymupdf.use_layout(False)

from PySide6.QtCore import (
    Qt, QRect, QRectF, QSize, QPointF, QTimer, QStandardPaths,
    QPropertyAnimation, QEasingCurve,
)
from PySide6.QtGui import (
    QAction,
    QColor,
    QIcon,
    QKeySequence,
    QPainter,
    QPen,
    QPixmap,
    QPolygonF,
    QShortcut,
)
from PySide6.QtWidgets import (
    QApplication,
    QAbstractItemView,
    QCheckBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGraphicsDropShadowEffect,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QPushButton,
    QKeySequenceEdit,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

try:
    from PySide6.QtSvg import QSvgRenderer
    from PySide6.QtCore import QByteArray
except ImportError:  # Fallback icons are supplied by the active Qt style.
    QSvgRenderer = None
    QByteArray = None


# ------------------------------------------------------------
# Application paths and visual assets
# ------------------------------------------------------------

APP_DATA_DIR_NAME = "LectureSnap"
DEFAULT_HOTKEY = "Ctrl+Shift+Q"

COLORS = {
    "canvas": "#F8FAFC",
    "surface": "#FFFFFF",
    "surface_soft": "#F1F5F9",
    "border": "#E2E8F0",
    "border_hover": "#CBD5E1",
    "text": "#0F172A",
    "text_body": "#1E293B",
    "muted": "#475569",
    "subdued": "#64748B",
    "brand": "#4F46E5",
    "brand_hover": "#4338CA",
    "brand_soft": "#EEF2FF",
    "success": "#10B981",
    "success_soft": "#DCFCE7",
    "danger": "#DC2626",
    "danger_soft": "#FEF2F2",
}


def app_data_root():
    """Return the per-user, non-roaming Windows application data folder."""
    base = os.environ.get("LOCALAPPDATA")
    if not base:
        base = os.path.join(os.path.expanduser("~"), "AppData", "Local")
    return os.path.join(base, APP_DATA_DIR_NAME)


def resource_path(relative_path):
    if hasattr(sys, "_MEIPASS"):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)


def svg_icon(path_data, color="#64748B", extra=""):
    """Render a small consistent line icon without external icon packages."""
    if QSvgRenderer is None:
        return QIcon()

    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" '
        'viewBox="0 0 24 24">'
        f'<g fill="none" stroke="{color}" stroke-width="1.8" '
        'stroke-linecap="round" stroke-linejoin="round">'
        f'{path_data}{extra}</g></svg>'
    )
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    pixmap = QPixmap(48, 48)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    return QIcon(pixmap)


def icon_for(name, color="#64748B"):
    paths = {
        "plus": '<path d="M12 5v14M5 12h14"/>',
        "camera": (
            '<path d="M4 7h3l1.5-2h7L17 7h3a1.5 1.5 0 0 1 1.5 1.5v9A1.5 1.5 0 0 1 20 19H4a1.5 1.5 0 0 1-1.5-1.5v-9A1.5 1.5 0 0 1 4 7Z"/>'
            '<circle cx="12" cy="12.5" r="3.5"/>'
        ),
        "eye": '<path d="M2.5 12s3.4-6 9.5-6 9.5 6 9.5 6-3.4 6-9.5 6-9.5-6-9.5-6Z"/><circle cx="12" cy="12" r="2.5"/>',
        "up": '<path d="m6 14 6-6 6 6"/>',
        "down": '<path d="m6 10 6 6 6-6"/>',
        "trash": '<path d="M4 7h16M10 11v6m4-6v6M6.5 7l.8 13h9.4l.8-13M9 7V4h6v3"/>',
        "clear": '<path d="M4 5h16M7 5l1 15h8l1-15M10 9v7m4-7v7M9 3h6"/>',
        "pdf": '<path d="M6 3h8l4 4v14H6zM14 3v5h5M8.5 16h2a1.5 1.5 0 0 0 0-3h-2v5m5-5v5m0-5h1.5a2.5 2.5 0 0 1 0 5H13.5"/>',
        "settings": '<path d="M4 6h16M4 12h16M4 18h16"/><circle cx="9" cy="6" r="2" fill="#FFFFFF"/><circle cx="15" cy="12" r="2" fill="#FFFFFF"/><circle cx="11" cy="18" r="2" fill="#FFFFFF"/>',
        "book": '<path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v16H6.5A2.5 2.5 0 0 0 4 21zM4 5.5v13A2.5 2.5 0 0 1 6.5 16H20"/>',
        "check": '<path d="m5 12 4 4L19 6"/>',
        "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5m0-8h.01"/>',
        "spark": '<path d="m12 3 1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3ZM19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8L19 16Z"/>',
    }
    return svg_icon(paths.get(name, paths["info"]), color)


class BrandMark(QWidget):
    """A simple indigo graduation-cap mark used in the Stitch header."""
    def __init__(self, size=42, parent=None):
        super().__init__(parent)
        self.setFixedSize(size, size)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = self.rect().adjusted(1, 1, -1, -1)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#0F172A"))
        painter.drawRoundedRect(rect, 11, 11)

        scale = min(self.width(), self.height()) / 42.0
        painter.save()
        painter.translate((self.width() - 42 * scale) / 2, (self.height() - 42 * scale) / 2)
        painter.scale(scale, scale)
        painter.setBrush(QColor("#A5B4FC"))
        cap = QPolygonF([
            QPointF(21, 10), QPointF(6, 17), QPointF(21, 24), QPointF(36, 17)
        ])
        painter.drawPolygon(cap)
        painter.setBrush(QColor("#818CF8"))
        painter.drawPolygon(QPolygonF([
            QPointF(11, 20), QPointF(11, 27), QPointF(21, 32),
            QPointF(31, 27), QPointF(31, 20), QPointF(21, 25)
        ]))
        painter.setPen(QPen(QColor("#C7D2FE"), 1.5))
        painter.drawLine(36, 17, 36, 27)
        painter.setBrush(QColor("#C7D2FE"))
        painter.drawEllipse(QRectF(34.5, 27, 3, 3))
        painter.restore()


# ------------------------------------------------------------
# Screen capture workflow (preserved from the original project)
# ------------------------------------------------------------


class CaptureOverlay(QWidget):
    def __init__(self, callback, cancel_callback=None):
        super().__init__()

        self.callback = callback
        self.cancel_callback = cancel_callback
        self.start_point = None
        self.end_point = None
        self._finished = False

        self.setWindowFlags(
            Qt.Tool |
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint
        )

        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setCursor(Qt.CrossCursor)
        self.setFocusPolicy(Qt.StrongFocus)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.start_point = event.position().toPoint()
            self.end_point = self.start_point
            self.update()

    def mouseMoveEvent(self, event):
        if self.start_point is not None:
            self.end_point = event.position().toPoint()
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.start_point is not None:
            self.end_point = event.position().toPoint()
            rect = QRect(self.start_point, self.end_point).normalized()

            self._finished = True
            self.hide()
            QApplication.processEvents()

            QTimer.singleShot(
                180,
                lambda: self.callback(rect)
            )
            self.close()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self._finished = True
            self.close()

            if self.cancel_callback:
                QTimer.singleShot(0, self.cancel_callback)
            return

        super().keyPressEvent(event)

    def closeEvent(self, event):
        if not self._finished:
            self._finished = True
            if self.cancel_callback:
                QTimer.singleShot(0, self.cancel_callback)

        event.accept()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 50))

        if self.start_point is not None and self.end_point is not None:
            rect = QRect(
                self.start_point,
                self.end_point
            ).normalized()

            painter.setCompositionMode(QPainter.CompositionMode_Clear)
            painter.fillRect(rect, Qt.transparent)

            painter.setCompositionMode(QPainter.CompositionMode_SourceOver)
            painter.setPen(QPen(QColor(COLORS["brand"]), 2))
            painter.drawRect(rect)


class ProfessionalDialog(QDialog):
    """Frameless, consistent modal surface used by all in-app dialogs."""
    def __init__(
        self,
        title,
        subtitle="",
        parent=None,
        width=500,
        icon_name="info",
        icon_color="#4F46E5",
        icon_background="#EEF2FF",
        eyebrow=None,
        tag=None,
        brand_icon=False,
        modal=True,
    ):
        super().__init__(parent)
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setModal(modal)
        self.setWindowModality(Qt.ApplicationModal if modal else Qt.NonModal)
        self.setMinimumWidth(width)
        self.setStyleSheet(DIALOG_STYLE)
        self._drag_offset = None

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(0)

        self.surface = QFrame()
        self.surface.setObjectName("DialogSurface")
        shadow = QGraphicsDropShadowEffect(self.surface)
        shadow.setBlurRadius(28)
        shadow.setColor(QColor(15, 23, 42, 34))
        shadow.setOffset(0, 9)
        self.surface.setGraphicsEffect(shadow)
        root.addWidget(self.surface)

        self.surface_layout = QVBoxLayout(self.surface)
        self.surface_layout.setContentsMargins(24, 22, 24, 20)
        self.surface_layout.setSpacing(0)

        self.header_frame = QFrame()
        self.header_frame.setObjectName("DialogHeader")
        header_layout = QVBoxLayout(self.header_frame)
        header_layout.setContentsMargins(0, 0, 0, 16)
        header_layout.setSpacing(10)

        if eyebrow or tag:
            eyebrow_row = QHBoxLayout()
            eyebrow_row.setSpacing(8)
            if eyebrow:
                eyebrow_label = QLabel(eyebrow)
                eyebrow_label.setObjectName("DialogEyebrow")
                eyebrow_row.addWidget(eyebrow_label)
            eyebrow_row.addStretch()
            if tag:
                tag_label = QLabel(tag)
                tag_label.setObjectName("DialogTag")
                if tag == "Destructive":
                    tag_label.setProperty("kind", "danger")
                elif tag == "High Impact":
                    tag_label.setProperty("kind", "warning")
                else:
                    tag_label.setProperty("kind", "neutral")
                eyebrow_row.addWidget(tag_label)
            header_layout.addLayout(eyebrow_row)

        title_row = QHBoxLayout()
        title_row.setSpacing(13)
        icon_box = QFrame()
        icon_box.setObjectName("DialogIconBox")
        icon_box.setFixedSize(46, 46)
        icon_box.setStyleSheet(
            f"QFrame#DialogIconBox {{ background: {icon_background}; border: 1px solid {icon_background}; border-radius: 11px; }}"
        )
        icon_layout = QVBoxLayout(icon_box)
        icon_layout.setContentsMargins(0, 0, 0, 0)
        icon_label = QLabel()
        icon_label.setAlignment(Qt.AlignCenter)
        if brand_icon:
            mark = BrandMark(40)
            icon_layout.addWidget(mark, alignment=Qt.AlignCenter)
        else:
            icon_label.setPixmap(icon_for(icon_name, icon_color).pixmap(25, 25))
            icon_layout.addWidget(icon_label)
        title_row.addWidget(icon_box)

        text_column = QVBoxLayout()
        text_column.setSpacing(3)
        title_label = QLabel(title)
        title_label.setObjectName("DialogTitle")
        title_label.setWordWrap(True)
        text_column.addWidget(title_label)
        if subtitle:
            subtitle_label = QLabel(subtitle)
            subtitle_label.setObjectName("DialogSubtitle")
            subtitle_label.setWordWrap(True)
            text_column.addWidget(subtitle_label)
        title_row.addLayout(text_column, 1)

        dismiss_hint = QLabel("Esc to dismiss")
        dismiss_hint.setObjectName("DialogHelper")
        title_row.addWidget(dismiss_hint, alignment=Qt.AlignTop)
        close_button = QPushButton("×")
        close_button.setObjectName("DialogCloseButton")
        close_button.setFixedSize(30, 30)
        close_button.setToolTip("Close")
        close_button.clicked.connect(self.reject)
        title_row.addWidget(close_button, alignment=Qt.AlignTop)
        header_layout.addLayout(title_row)
        self.surface_layout.addWidget(self.header_frame)

        self.body_layout = QVBoxLayout()
        self.body_layout.setContentsMargins(0, 0, 0, 0)
        self.body_layout.setSpacing(13)
        self.surface_layout.addLayout(self.body_layout)

        self.footer_layout = QHBoxLayout()
        self.footer_layout.setContentsMargins(0, 18, 0, 0)
        self.footer_layout.setSpacing(9)
        self.surface_layout.addLayout(self.footer_layout)

    def add_footer_spacer(self):
        self.footer_layout.addStretch(1)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.header_frame.geometry().contains(event.position().toPoint()):
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drag_offset is not None and event.buttons() & Qt.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._drag_offset = None
        super().mouseReleaseEvent(event)


DIALOG_STYLE = """
    QDialog { background: transparent; color: #0F172A; font-family: 'Segoe UI', Arial, sans-serif; }
    QFrame#DialogSurface { background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 15px; }
    QFrame#DialogHeader { background: transparent; border: none; border-bottom: 1px solid #E2E8F0; }
    QLabel#DialogEyebrow { color: #64748B; font-size: 10px; font-weight: 800; letter-spacing: 1px; }
    QLabel#DialogTag { color: #475569; background: #F1F5F9; border: 1px solid #E2E8F0; border-radius: 10px; padding: 4px 9px; font-size: 10px; font-weight: 700; }
    QLabel#DialogTag[kind="danger"] { color: #B91C1C; background: #FEF2F2; border-color: #FECACA; }
    QLabel#DialogTag[kind="warning"] { color: #92400E; background: #FEF3C7; border-color: #FDE68A; }
    QLabel#DialogTitle { color: #0F172A; font-size: 18px; font-weight: 750; }
    QLabel#DialogSubtitle { color: #64748B; font-size: 12px; }
    QPushButton#DialogCloseButton { background: transparent; color: #64748B; border: 1px solid transparent; border-radius: 7px; font-size: 20px; padding: 0; }
    QPushButton#DialogCloseButton:hover { background: #F1F5F9; border-color: #E2E8F0; color: #0F172A; }
    QLabel#DialogBodyText { color: #475569; font-size: 13px; line-height: 1.4; }
    QLabel#DialogFieldLabel { color: #334155; font-size: 12px; font-weight: 700; }
    QLabel#DialogHelper { color: #64748B; font-size: 10px; font-weight: 600; }
    QLineEdit#DialogInput { background: #FFFFFF; color: #0F172A; border: 1px solid #CBD5E1; border-radius: 8px; min-height: 38px; padding: 0 11px; font-size: 12px; selection-background-color: #4F46E5; }
    QLineEdit#DialogInput:focus { border: 1px solid #4F46E5; }
    QLineEdit#DialogPath { background: #F8FAFC; color: #475569; border: 1px solid #E2E8F0; border-radius: 8px; min-height: 36px; padding: 0 10px; font-size: 11px; }
    QPushButton#DialogBrowseButton { background: #FFFFFF; color: #334155; border: 1px solid #CBD5E1; border-radius: 8px; min-height: 36px; padding: 0 12px; font-size: 11px; font-weight: 700; }
    QPushButton#DialogBrowseButton:hover { background: #F8FAFC; border-color: #94A3B8; }
    QFrame#DialogInfoBanner { background: #EEF2FF; border: 1px solid #C7D2FE; border-radius: 9px; }
    QLabel#DialogInfoText { color: #3730A3; font-size: 11px; font-weight: 600; }
    QLabel#DialogKeycap { background: #FFFFFF; color: #4338CA; border: 1px solid #C7D2FE; border-radius: 5px; padding: 5px 8px; font-family: 'Consolas', monospace; font-size: 10px; font-weight: 700; }
    QPushButton#DialogPrimaryButton { background: #4F46E5; color: #FFFFFF; border: 1px solid #4338CA; border-radius: 8px; min-height: 38px; padding: 0 15px; font-size: 11px; font-weight: 700; }
    QPushButton#DialogPrimaryButton:hover { background: #4338CA; }
    QPushButton#DialogSecondaryButton { background: #FFFFFF; color: #475569; border: 1px solid #E2E8F0; border-radius: 8px; min-height: 38px; padding: 0 15px; font-size: 11px; font-weight: 700; }
    QPushButton#DialogSecondaryButton:hover { background: #F8FAFC; border-color: #CBD5E1; }
    QPushButton#DialogDangerButton { background: #DC2626; color: #FFFFFF; border: 1px solid #B91C1C; border-radius: 8px; min-height: 38px; padding: 0 15px; font-size: 11px; font-weight: 700; }
    QPushButton#DialogDangerButton:hover { background: #B91C1C; }
    QPushButton#DialogDarkButton { background: #0F172A; color: #FFFFFF; border: 1px solid #0F172A; border-radius: 8px; min-height: 38px; padding: 0 15px; font-size: 11px; font-weight: 700; }
    QPushButton#DialogDarkButton:hover { background: #1E293B; }
    QPushButton#DialogLinkButton { background: transparent; color: #B91C1C; border: 1px solid transparent; border-radius: 8px; min-height: 38px; padding: 0 12px; font-size: 11px; font-weight: 700; }
    QPushButton#DialogLinkButton:hover { background: #FEF2F2; }
    QKeySequenceEdit { min-height: 36px; border: 1px solid #CBD5E1; border-radius: 7px; padding: 3px 8px; background: #FFFFFF; }
    QKeySequenceEdit:focus { border: 1px solid #4F46E5; }
"""


class CreateLectureDialog(ProfessionalDialog):
    def __init__(self, default_pdf_folder, hotkey_text, parent=None):
        super().__init__(
            "Create New Lecture",
            "Your Lecture - Instant PDF",
            parent,
            width=570,
            brand_icon=True,
        )
        self.setWindowTitle("")
        self.setFixedWidth(610)
        self.pdf_folder = default_pdf_folder

        name_label = QLabel("Lecture Title / Subject  *")
        name_label.setObjectName("DialogFieldLabel")
        self.body_layout.addWidget(name_label)

        self.name_input = QLineEdit()
        self.name_input.setObjectName("DialogInput")
        self.name_input.setPlaceholderText("e.g. MBA Management - Financial Strategy")
        self.name_input.returnPressed.connect(self.accept)
        self.body_layout.addWidget(self.name_input)

        folder_heading = QHBoxLayout()
        folder_label = QLabel("PDF Save Location")
        folder_label.setObjectName("DialogFieldLabel")
        folder_heading.addWidget(folder_label)
        folder_heading.addStretch()
        helper = QLabel("DEFAULT LOCAL DISK")
        helper.setObjectName("DialogHelper")
        folder_heading.addWidget(helper)
        self.body_layout.addLayout(folder_heading)

        folder_row = QHBoxLayout()
        folder_row.setSpacing(8)
        self.folder_input = QLineEdit(self.pdf_folder)
        self.folder_input.setObjectName("DialogPath")
        self.folder_input.setReadOnly(True)
        folder_row.addWidget(self.folder_input, 1)
        browse_button = QPushButton("Browse…")
        browse_button.setObjectName("DialogBrowseButton")
        browse_button.clicked.connect(self.browse_pdf_folder)
        folder_row.addWidget(browse_button)
        self.body_layout.addLayout(folder_row)

        info_banner = QFrame()
        info_banner.setObjectName("DialogInfoBanner")
        info_layout = QHBoxLayout(info_banner)
        info_layout.setContentsMargins(12, 10, 12, 10)
        info_layout.setSpacing(8)
        keyboard_icon = QLabel("⌨")
        keyboard_icon.setStyleSheet("color: #4F46E5; font-size: 17px; font-weight: 700;")
        info_layout.addWidget(keyboard_icon)
        info_text = QLabel(f"Press {hotkey_text.replace('+', ' + ')} anywhere to snap.")
        info_text.setObjectName("DialogInfoText")
        info_text.setWordWrap(True)
        info_layout.addWidget(info_text, 1)
        keycap = QLabel(hotkey_text.replace("+", " + "))
        keycap.setObjectName("DialogKeycap")
        info_layout.addWidget(keycap)
        self.body_layout.addWidget(info_banner)

        cancel_button = QPushButton("Cancel   Esc")
        cancel_button.setObjectName("DialogSecondaryButton")
        cancel_button.clicked.connect(self.reject)
        create_button = QPushButton("Create & Start Capturing   ↵")
        create_button.setObjectName("DialogPrimaryButton")
        create_button.setDefault(True)
        create_button.clicked.connect(self.accept)
        self.add_footer_spacer()
        self.footer_layout.addWidget(cancel_button)
        self.footer_layout.addWidget(create_button)
        self.name_input.setFocus()

    def browse_pdf_folder(self):
        selected = QFileDialog.getExistingDirectory(
            self,
            "Choose PDF export folder",
            self.pdf_folder,
            QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks,
        )
        if selected:
            self.pdf_folder = selected
            self.folder_input.setText(selected)

    def values(self):
        return self.name_input.text().strip(), self.pdf_folder


class ConfirmActionDialog(ProfessionalDialog):
    def __init__(self, title, subtitle, eyebrow, tag, action_text, kind="danger", parent=None):
        if kind == "dark":
            icon_name, icon_color, icon_bg, button_object = "clear", "#0F172A", "#E0F2FE", "DialogDarkButton"
        else:
            icon_name, icon_color, icon_bg, button_object = "trash", "#DC2626", "#FEF2F2", "DialogDangerButton"
        super().__init__(
            title, subtitle, parent, width=500,
            icon_name=icon_name, icon_color=icon_color, icon_background=icon_bg,
            eyebrow=eyebrow, tag=tag,
        )
        self.setWindowTitle("")
        cancel_button = QPushButton("Cancel   Esc")
        cancel_button.setObjectName("DialogSecondaryButton")
        cancel_button.clicked.connect(self.reject)
        self.action_button = QPushButton(action_text)
        self.action_button.setObjectName(button_object)
        self.action_button.clicked.connect(self.accept)
        self.add_footer_spacer()
        self.footer_layout.addWidget(cancel_button)
        self.footer_layout.addWidget(self.action_button)
        cancel_button.setDefault(True)
        self.delete_shortcut = QShortcut(QKeySequence("Delete"), self)
        self.delete_shortcut.activated.connect(self.accept)


class ExitSafeguardDialog(ProfessionalDialog):
    def __init__(self, page_count, action_word="Close", parent=None):
        if action_word == "Exit":
            title = "Unsaved Lecture Slides Detected"
            subtitle = "You have unsaved changes. Are you sure you want to exit and discard those changes?"
        else:
            title = "Finish Current Lecture?"
            subtitle = "Complete the current lecture before starting another one."
        super().__init__(
            title, subtitle, parent, width=570,
            icon_name="info", icon_color="#7C3AED", icon_background="#F5F3FF",
        )
        self.setWindowTitle("")
        detail = QLabel(
    f"You have {page_count} captured slide(s). "
    "Choose Save as PDF to keep a copy of your slides, "
    "Discard to delete them, or Cancel to return to your lecture."
)
        detail.setObjectName("DialogBodyText")
        detail.setWordWrap(True)
        self.body_layout.addWidget(detail)

        self.choice = "cancel"
        discard_button = QPushButton(f"Discard & {action_word}")
        discard_button.setObjectName("DialogLinkButton")
        discard_button.clicked.connect(self.choose_discard)
        cancel_button = QPushButton("Cancel")
        cancel_button.setObjectName("DialogSecondaryButton")
        cancel_button.clicked.connect(self.reject)
        export_button = QPushButton(f"Save as PDF & {action_word}   Ctrl+S")
        export_button.setObjectName("DialogPrimaryButton")
        export_button.setIcon(icon_for("pdf", "#FFFFFF"))
        export_button.clicked.connect(self.choose_export)

        self.footer_layout.addWidget(discard_button)
        self.footer_layout.addStretch(1)
        self.footer_layout.addWidget(cancel_button)
        self.footer_layout.addWidget(export_button)
        cancel_button.setDefault(True)
        self.save_shortcut = QShortcut(QKeySequence("Ctrl+S"), self)
        self.save_shortcut.activated.connect(self.choose_export)

    def choose_discard(self):
        self.choice = "discard"
        self.accept()

    def choose_export(self):
        self.choice = "export"
        self.accept()


class NoticeDialog(ProfessionalDialog):
    def __init__(self, title, message, kind="info", parent=None):
        if kind == "error":
            icon_name, color, bg = "info", "#DC2626", "#FEF2F2"
            subtitle = "The requested action could not be completed."
        elif kind == "warning":
            icon_name, color, bg = "info", "#D97706", "#FEF3C7"
            subtitle = "Please review the information below."
        else:
            icon_name, color, bg = "check", "#4F46E5", "#EEF2FF"
            subtitle = "Please review the information below."
        super().__init__(title, subtitle, parent, width=470, icon_name=icon_name, icon_color=color, icon_background=bg)
        self.setWindowTitle("")
        label = QLabel(message)
        label.setObjectName("DialogBodyText")
        label.setWordWrap(True)
        self.body_layout.addWidget(label)
        ok_button = QPushButton("OK")
        ok_button.setObjectName("DialogPrimaryButton")
        ok_button.setDefault(True)
        ok_button.clicked.connect(self.accept)
        self.add_footer_spacer()
        self.footer_layout.addWidget(ok_button)


class CaptureController(ProfessionalDialog):
    """Non-modal, always-on-top capture panel; it stays available over other apps."""
    def __init__(self, capture_function, parent=None):
        super().__init__(
            "Ready to Capture",
            "Switch to your lecture or any application. This panel will stay on top.",
            parent,
            width=470,
            icon_name="camera",
            icon_color="#4F46E5",
            icon_background="#EEF2FF",
            modal=False,
        )
        self.capture_function = capture_function
        self.setWindowTitle("")
        self.setWindowFlags(Qt.Tool | Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint)
        self.setModal(False)
        self.setWindowModality(Qt.NonModal)
        hint = QLabel("When the app you want is visible, click Capture Now to select the screen area.")
        hint.setObjectName("DialogBodyText")
        hint.setWordWrap(True)
        self.body_layout.addWidget(hint)

        cancel_button = QPushButton("Cancel")
        cancel_button.setObjectName("DialogSecondaryButton")
        cancel_button.clicked.connect(self.close)
        capture_button = QPushButton("Capture Now")
        capture_button.setObjectName("DialogPrimaryButton")
        capture_button.setIcon(icon_for("camera", "#FFFFFF"))
        capture_button.setDefault(True)
        capture_button.clicked.connect(self.capture_clicked)
        self.add_footer_spacer()
        self.footer_layout.addWidget(cancel_button)
        self.footer_layout.addWidget(capture_button)

    def capture_clicked(self):
        # This panel is an independent top-level tool window (no main-window owner).
        # Hiding it returns focus to the app the user switched to, not Lecture Snap.
        self.close()
        QTimer.singleShot(280, self.capture_function)


class ShortcutSettingsDialog(ProfessionalDialog):
    def __init__(self, current_hotkey, storage_description, parent=None):
        super().__init__(
            "Settings",
            "Configure your screen-capture shortcut.",
            parent,
            width=500,
            icon_name="settings",
            icon_color="#475569",
            icon_background="#F1F5F9",
        )
        self.setWindowTitle("")
        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignLeft)
        form.setSpacing(12)
        self.hotkey_edit = QKeySequenceEdit(QKeySequence(current_hotkey))
        self.hotkey_edit.setMaximumSequenceLength(1)
        self.hotkey_edit.setMinimumWidth(230)
        form.addRow("Global capture shortcut", self.hotkey_edit)
        storage_label = QLabel(storage_description)
        storage_label.setObjectName("DialogSubtitle")
        storage_label.setWordWrap(True)
        form.addRow("Screenshot storage", storage_label)
        self.body_layout.addLayout(form)

        note = QLabel("Tip: Use your shortcut from anywhere on the desktop to open the capture overlay.")
        note.setObjectName("DialogInfoText")
        note.setWordWrap(True)
        self.body_layout.addWidget(note)

        cancel_button = QPushButton("Cancel")
        cancel_button.setObjectName("DialogSecondaryButton")
        cancel_button.clicked.connect(self.reject)
        save_button = QPushButton("Save Settings")
        save_button.setObjectName("DialogPrimaryButton")
        save_button.setDefault(True)
        save_button.clicked.connect(self.accept)
        self.add_footer_spacer()
        self.footer_layout.addWidget(cancel_button)
        self.footer_layout.addWidget(save_button)

    def hotkey_text(self):
        return self.hotkey_edit.keySequence().toString(QKeySequence.PortableText)


class TickCheckBox(QCheckBox):
    """Small custom checkbox with a consistently visible white tick."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(20, 20)
        self.setAccessibleName("Select screenshot")

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(1.5, 1.5, 17, 17)
        if self.isChecked():
            painter.setPen(QPen(QColor("#4338CA"), 1))
            painter.setBrush(QColor("#4F46E5"))
            painter.drawRoundedRect(rect, 4, 4)
            painter.setPen(QPen(QColor("#FFFFFF"), 2.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            painter.drawLine(QPointF(5.4, 10.2), QPointF(8.3, 13.0))
            painter.drawLine(QPointF(8.3, 13.0), QPointF(14.8, 6.8))
        else:
            painter.setPen(QPen(QColor("#94A3B8"), 1.2))
            painter.setBrush(QColor("#FFFFFF"))
            painter.drawRoundedRect(rect, 4, 4)
            if self.underMouse():
                painter.setPen(QPen(QColor("#4F46E5"), 1.4))
                painter.drawRoundedRect(rect.adjusted(-0.5, -0.5, 0.5, 0.5), 4, 4)
        painter.end()


class ScreenshotCard(QFrame):
    """Clickable thumbnail card with a real checkbox and screenshot preview."""
    def __init__(self, filepath, page_number, item, on_click, on_checked, on_double_click, on_context):
        super().__init__()
        self.item = item
        self.on_click_callback = on_click
        self.on_double_click_callback = on_double_click
        self.on_context_callback = on_context
        self.setObjectName("ScreenshotCard")
        self.setProperty("selected", "false")
        self.setFixedSize(154, 154)
        self.setCursor(Qt.PointingHandCursor)
        # Subtle fade gives checkbox selection a smooth visual response.
        self.fade_effect = QGraphicsOpacityEffect(self)
        self.fade_effect.setOpacity(1.0)
        self.setGraphicsEffect(self.fade_effect)
        self.selection_animation = QPropertyAnimation(self.fade_effect, b"opacity", self)
        self.selection_animation.setDuration(150)
        self.selection_animation.setEasingCurve(QEasingCurve.OutCubic)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(7, 6, 7, 5)
        layout.setSpacing(4)

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(5)
        self.checkbox = TickCheckBox()
        self.checkbox.setObjectName("PageCheckBox")
        self.checkbox.setToolTip("Select this screenshot")
        self.checkbox.toggled.connect(lambda checked: on_checked(item, checked))
        top.addWidget(self.checkbox)

        self.top_label = QLabel(f"SLIDE {page_number:02d}")
        self.top_label.setObjectName("CardMeta")
        self.top_label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        top.addWidget(self.top_label)
        top.addStretch()
        layout.addLayout(top)

        self.preview = QLabel()
        self.preview.setObjectName("ScreenshotPreview")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setFixedSize(138, 96)
        self.preview.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.preview.setStyleSheet("background: #FFFFFF; border: 2px solid #000000; border-radius: 0px;")
        pixmap = QPixmap(filepath)
        if not pixmap.isNull():
            self.preview.setPixmap(pixmap.scaled(
                self.preview.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
            ))
        else:
            self.preview.setText("Preview unavailable")
        layout.addWidget(self.preview, alignment=Qt.AlignCenter)

        self.page_label = QLabel(f"Page {page_number}")
        self.page_label.setObjectName("PageLabel")
        self.page_label.setAlignment(Qt.AlignCenter)
        self.page_label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        layout.addWidget(self.page_label)

    def set_page_number(self, page_number):
        self.top_label.setText(f"SLIDE {page_number:02d}")
        self.page_label.setText(f"Page {page_number}")

    def set_selected(self, selected):
        changed = self.checkbox.isChecked() != selected
        old = self.checkbox.blockSignals(True)
        self.checkbox.setChecked(selected)
        self.checkbox.blockSignals(old)
        self.setProperty("selected", "true" if selected else "false")
        self.style().unpolish(self)
        self.style().polish(self)
        if changed:
            self.selection_animation.stop()
            self.selection_animation.setStartValue(0.88)
            self.selection_animation.setEndValue(1.0)
            self.selection_animation.start()
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.on_click_callback(self.item, event.modifiers())
            event.accept()
            return
        if event.button() == Qt.RightButton:
            self.on_context_callback(self.item, event.globalPosition().toPoint())
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.on_double_click_callback(self.item)
            event.accept()
            return
        super().mouseDoubleClickEvent(event)



# ------------------------------------------------------------
# Main application window
# ------------------------------------------------------------

class LectureSnap(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Lecture Snap")
        self.resize(1380, 860)
        self.setMinimumSize(1080, 700)

        self.current_lecture = None
        self.current_folder = None
        self.current_pdf_output_dir = None
        self.session_started = None
        self.next_file_number = 1
        self.capture_controller = None
        self.overlay = None

        self.app_data_dir = app_data_root()
        self.session_root = os.path.join(self.app_data_dir, "Sessions")
        self.settings_file = os.path.join(self.app_data_dir, "settings.json")
        self.hotkey_text = self.load_saved_hotkey()
        self.hotkey_id = 1
        self.hotkey_registered = False
        self.user32 = None

        icon_path = resource_path(os.path.join("assets", "app_icon.png"))
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self.build_ui()
        self.register_global_hotkey()
        self.render_session_state()

    # --------------------------- UI construction ---------------------------

    def build_ui(self):
        self.setStyleSheet(self.application_stylesheet())
        central = QWidget()
        central.setObjectName("AppCanvas")
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)
        outer.setContentsMargins(10, 10, 10, 10)
        outer.setSpacing(0)

        self.app_shell = QFrame()
        self.app_shell.setObjectName("AppShell")
        shell_layout = QVBoxLayout(self.app_shell)
        shell_layout.setContentsMargins(0, 0, 0, 0)
        shell_layout.setSpacing(0)
        outer.addWidget(self.app_shell)

        # Window/session information strip.
        self.top_chrome = QFrame()
        self.top_chrome.setObjectName("TopChrome")
        self.top_chrome.setFixedHeight(34)
        chrome_layout = QHBoxLayout(self.top_chrome)
        chrome_layout.setContentsMargins(16, 0, 14, 0)
        chrome_layout.setSpacing(8)
        chrome_mark = BrandMark(18)
        chrome_layout.addWidget(chrome_mark)
        self.session_title_label = QLabel("LectureSnap.app — Session [No active lecture]")
        self.session_title_label.setObjectName("ChromeTitle")
        chrome_layout.addWidget(self.session_title_label)
        chrome_layout.addStretch()
        shell_layout.addWidget(self.top_chrome)

        # Brand/status header.
        header = QFrame()
        header.setObjectName("BrandHeader")
        header.setFixedHeight(76)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(22, 10, 20, 10)
        header_layout.setSpacing(12)

        header_layout.addWidget(BrandMark(42))
        brand_text = QVBoxLayout()
        brand_text.setSpacing(1)
        title_row = QHBoxLayout()
        title_row.setSpacing(8)
        brand_title = QLabel("Lecture Snap")
        brand_title.setObjectName("BrandTitle")
        title_row.addWidget(brand_title)
        app_tag = QLabel("DESKTOP")
        app_tag.setObjectName("VersionTag")
        title_row.addWidget(app_tag)
        title_row.addStretch()
        brand_text.addLayout(title_row)
        tagline = QLabel("Your Lecture - Instant PDF")
        tagline.setObjectName("Tagline")
        brand_text.addWidget(tagline)
        header_layout.addLayout(brand_text)
        header_layout.addStretch()

        status_box = QFrame()
        status_box.setObjectName("ListenerBadge")
        status_layout = QHBoxLayout(status_box)
        status_layout.setContentsMargins(11, 7, 11, 7)
        status_layout.setSpacing(7)
        self.listener_dot = QLabel()
        self.listener_dot.setFixedSize(8, 8)
        self.listener_dot.setObjectName("ListenerDot")
        status_layout.addWidget(self.listener_dot)
        self.listener_label = QLabel("Checking shortcut…")
        self.listener_label.setObjectName("ListenerText")
        status_layout.addWidget(self.listener_label)
        header_layout.addWidget(status_box)

        self.settings_button = QPushButton()
        self.settings_button.setObjectName("SettingsButton")
        self.settings_button.setIcon(icon_for("settings", "#475569"))
        self.settings_button.setIconSize(QSize(17, 17))
        self.settings_button.setFixedSize(36, 36)
        self.settings_button.setToolTip("Settings")
        self.settings_button.clicked.connect(self.open_settings)
        header_layout.addWidget(self.settings_button)
        shell_layout.addWidget(header)

        # Action toolbar.
        self.toolbar_frame = QFrame()
        self.toolbar_frame.setObjectName("ToolbarFrame")
        self.toolbar_frame.setFixedHeight(58)
        toolbar = QHBoxLayout(self.toolbar_frame)
        toolbar.setContentsMargins(20, 9, 20, 9)
        toolbar.setSpacing(7)

        self.new_button = self.make_toolbar_button("New Lecture", "plus", "primary", "Ctrl+N")
        self.new_button.clicked.connect(self.create_lecture)
        toolbar.addWidget(self.new_button)
        self.add_toolbar_separator(toolbar)

        self.capture_button = self.make_toolbar_button("Capture", "camera")
        self.capture_button.clicked.connect(self.open_capture_controller)
        toolbar.addWidget(self.capture_button)

        self.view_button = self.make_toolbar_button("Preview", "eye")
        self.view_button.clicked.connect(self.view_selected)
        toolbar.addWidget(self.view_button)

        self.up_button = self.make_toolbar_button("Up", "up")
        self.up_button.clicked.connect(self.move_up)
        toolbar.addWidget(self.up_button)

        self.down_button = self.make_toolbar_button("Down", "down")
        self.down_button.clicked.connect(self.move_down)
        toolbar.addWidget(self.down_button)

        self.delete_button = self.make_toolbar_button("Delete", "trash", "danger")
        self.delete_button.clicked.connect(self.delete_selected)
        toolbar.addWidget(self.delete_button)

        self.clear_button = self.make_toolbar_button("Clear All", "clear", "danger")
        self.clear_button.clicked.connect(self.clear_all_screenshots)
        toolbar.addWidget(self.clear_button)

        self.export_button = self.make_toolbar_button("Export PDF", "pdf")
        self.export_button.clicked.connect(self.export_pdf)
        toolbar.addWidget(self.export_button)
        toolbar.addStretch()
        shell_layout.addWidget(self.toolbar_frame)

        # Main body: fixed lecture sidebar + responsive workspace.
        body = QFrame()
        body.setObjectName("MainBody")
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)

        self.sidebar = QFrame()
        self.sidebar.setObjectName("Sidebar")
        self.sidebar.setFixedWidth(238)
        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(15, 18, 14, 14)
        sidebar_layout.setSpacing(12)

        sidebar_heading = QHBoxLayout()
        sidebar_title = QLabel("MY LECTURES")
        sidebar_title.setObjectName("SectionEyebrow")
        sidebar_heading.addWidget(sidebar_title)
        sidebar_heading.addStretch()
        self.lecture_count_badge = QLabel("0")
        self.lecture_count_badge.setObjectName("CountBadge")
        sidebar_heading.addWidget(self.lecture_count_badge)
        sidebar_layout.addLayout(sidebar_heading)

        self.sidebar_lecture_card = QPushButton()
        self.sidebar_lecture_card.setObjectName("LectureNavItem")
        self.sidebar_lecture_card.setIcon(icon_for("book", COLORS["brand"]))
        self.sidebar_lecture_card.setIconSize(QSize(17, 17))
        self.sidebar_lecture_card.setText("No active lecture")
        self.sidebar_lecture_card.setToolTip("Current lecture")
        self.sidebar_lecture_card.setEnabled(False)
        sidebar_layout.addWidget(self.sidebar_lecture_card)

        self.sidebar_empty_label = QLabel("No active lectures")
        self.sidebar_empty_label.setObjectName("SidebarEmpty")
        sidebar_layout.addWidget(self.sidebar_empty_label)

        self.sidebar_create_button = QPushButton("＋  Create Lecture")
        self.sidebar_create_button.setObjectName("SidebarCreateButton")
        self.sidebar_create_button.clicked.connect(self.create_lecture)
        sidebar_layout.addWidget(self.sidebar_create_button)

        sidebar_layout.addStretch(1)
        quick_tip = QFrame()
        quick_tip.setObjectName("QuickTipCard")
        tip_layout = QVBoxLayout(quick_tip)
        tip_layout.setContentsMargins(12, 11, 12, 11)
        tip_layout.setSpacing(6)
        tip_header = QHBoxLayout()
        tip_icon = QLabel("⌨")
        tip_icon.setObjectName("QuickTipIcon")
        tip_header.addWidget(tip_icon)
        tip_title = QLabel("Quick Tip")
        tip_title.setObjectName("QuickTipTitle")
        tip_header.addWidget(tip_title)
        tip_header.addStretch()
        tip_layout.addLayout(tip_header)
        self.quick_tip_shortcut = QLabel("Press Ctrl + Shift + Q")
        self.quick_tip_shortcut.setObjectName("QuickTipShortcut")
        tip_layout.addWidget(self.quick_tip_shortcut)
        tip_copy = QLabel("anywhere on your desktop to snap.")
        tip_copy.setObjectName("QuickTipCopy")
        tip_copy.setWordWrap(True)
        tip_layout.addWidget(tip_copy)
        sidebar_layout.addWidget(quick_tip)
        body_layout.addWidget(self.sidebar)

        # Main workspace.
        self.workspace = QFrame()
        self.workspace.setObjectName("Workspace")
        workspace_layout = QVBoxLayout(self.workspace)
        workspace_layout.setContentsMargins(22, 18, 22, 0)
        workspace_layout.setSpacing(12)
        body_layout.addWidget(self.workspace, 1)

        # Empty state panel.
        self.empty_state_widget = QWidget()
        empty_layout = QVBoxLayout(self.empty_state_widget)
        empty_layout.setContentsMargins(18, 20, 18, 22)
        empty_layout.setSpacing(14)
        empty_layout.addStretch(1)

        hero_mark = BrandMark(68)
        empty_layout.addWidget(hero_mark, alignment=Qt.AlignHCenter)
        empty_title = QLabel("Ready to Start Capturing?")
        empty_title.setObjectName("EmptyTitle")
        empty_title.setAlignment(Qt.AlignCenter)
        empty_layout.addWidget(empty_title)
        empty_copy = QLabel("Create a lecture to start collecting your class slides and notes.")
        empty_copy.setObjectName("EmptyCopy")
        empty_copy.setAlignment(Qt.AlignCenter)
        empty_copy.setWordWrap(True)
        empty_layout.addWidget(empty_copy)

        self.empty_create_button = QPushButton("Create New Lecture")
        self.empty_create_button.setObjectName("EmptyPrimaryButton")
        self.empty_create_button.setIcon(icon_for("plus", "#FFFFFF"))
        self.empty_create_button.setIconSize(QSize(16, 16))
        self.empty_create_button.clicked.connect(self.create_lecture)
        empty_layout.addWidget(self.empty_create_button, alignment=Qt.AlignHCenter)

        feature_row = QHBoxLayout()
        feature_row.setSpacing(10)
        features = [
            ("01", "Name Lecture", "Create a session for each class."),
            ("02", "Background Snap", "Capture a screen area with your shortcut."),
            ("03", "Instant PDF", "Export selected pages or the full lecture."),
        ]
        for number, title, copy in features:
            card = QFrame()
            card.setObjectName("FeatureCard")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(16, 14, 16, 14)
            card_layout.setSpacing(7)
            card.setMinimumHeight(118)
            num_label = QLabel(number)
            num_label.setObjectName("FeatureNumber")
            title_label = QLabel(title)
            title_label.setObjectName("FeatureTitle")
            copy_label = QLabel(copy)
            copy_label.setObjectName("FeatureCopy")
            copy_label.setWordWrap(True)
            card_layout.addWidget(num_label)
            card_layout.addWidget(title_label)
            card_layout.addWidget(copy_label)
            feature_row.addWidget(card, 1)
        empty_layout.addLayout(feature_row)
        empty_layout.addStretch(1)
        workspace_layout.addWidget(self.empty_state_widget, 1)

        # Active lecture workspace.
        self.active_state_widget = QWidget()
        active_layout = QVBoxLayout(self.active_state_widget)
        active_layout.setContentsMargins(0, 0, 0, 0)
        active_layout.setSpacing(10)

        lecture_header = QFrame()
        lecture_header.setObjectName("LectureHeader")
        lecture_header_layout = QHBoxLayout(lecture_header)
        lecture_header_layout.setContentsMargins(2, 2, 2, 10)
        lecture_header_layout.setSpacing(10)

        self.lecture_mark = BrandMark(38)
        lecture_header_layout.addWidget(self.lecture_mark)
        lecture_info = QVBoxLayout()
        lecture_info.setSpacing(2)
        self.lecture_label = QLabel("No lecture selected")
        self.lecture_label.setObjectName("LectureTitle")
        lecture_info.addWidget(self.lecture_label)
        self.lecture_subtitle = QLabel("Region capture • Saved locally")
        self.lecture_subtitle.setObjectName("LectureSubtitle")
        lecture_info.addWidget(self.lecture_subtitle)
        lecture_header_layout.addLayout(lecture_info)
        lecture_header_layout.addStretch()

        self.session_time_label = QLabel("")
        self.session_time_label.setObjectName("SessionTime")
        lecture_header_layout.addWidget(self.session_time_label)
        active_layout.addWidget(lecture_header)

        self.page_list = QListWidget()
        self.page_list.setObjectName("PageGrid")
        self.page_list.setViewMode(QListWidget.IconMode)
        self.page_list.setFlow(QListWidget.LeftToRight)
        self.page_list.setWrapping(True)
        self.page_list.setResizeMode(QListWidget.Adjust)
        self.page_list.setMovement(QListWidget.Static)
        self.page_list.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.page_list.setIconSize(QSize(1, 1))
        self.page_list.setGridSize(QSize(166, 158))
        self.page_list.setSpacing(8)
        self.page_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.page_list.itemSelectionChanged.connect(self.sync_card_selections)
        self.page_list.customContextMenuRequested.connect(self.show_context_menu_from_list)
        active_layout.addWidget(self.page_list, 1)

        self.no_pages_widget = QFrame()
        self.no_pages_widget.setObjectName("NoPagesPanel")
        no_pages_layout = QVBoxLayout(self.no_pages_widget)
        no_pages_layout.setAlignment(Qt.AlignCenter)
        no_pages_layout.setSpacing(8)
        no_pages_icon = QLabel("＋")
        no_pages_icon.setObjectName("NoPagesIcon")
        no_pages_icon.setAlignment(Qt.AlignCenter)
        no_pages_layout.addWidget(no_pages_icon)
        no_pages_title = QLabel("No screenshots captured yet")
        no_pages_title.setObjectName("NoPagesTitle")
        no_pages_title.setAlignment(Qt.AlignCenter)
        no_pages_layout.addWidget(no_pages_title)
        no_pages_copy = QLabel("Press Capture or use Ctrl + Shift + Q to add your first page.")
        no_pages_copy.setObjectName("NoPagesCopy")
        no_pages_copy.setAlignment(Qt.AlignCenter)
        no_pages_copy.setWordWrap(True)
        no_pages_layout.addWidget(no_pages_copy)
        active_layout.addWidget(self.no_pages_widget, 1)

        self.footer = QFrame()
        self.footer.setObjectName("WorkspaceFooter")
        footer_layout = QHBoxLayout(self.footer)
        footer_layout.setContentsMargins(0, 10, 0, 12)
        footer_layout.setSpacing(12)

        self.select_all_checkbox = QCheckBox("Select All")
        self.select_all_checkbox.setObjectName("SelectAllCheckbox")
        self.select_all_checkbox.setTristate(True)
        self.select_all_checkbox.clicked.connect(self.select_all_pages)
        footer_layout.addWidget(self.select_all_checkbox)
        footer_layout.addStretch()

        self.status_icon = QLabel()
        self.status_icon.setPixmap(icon_for("info", "#94A3B8").pixmap(15, 15))
        footer_layout.addWidget(self.status_icon)
        self.status_label = QLabel("0 slides captured")
        self.status_label.setObjectName("FooterStatus")
        footer_layout.addWidget(self.status_label)
        footer_layout.addSpacing(12)

        self.footer_export_button = QPushButton("Save as PDF   Ctrl+S")
        self.footer_export_button.setObjectName("FooterExportButton")
        self.footer_export_button.setIcon(icon_for("pdf", "#FFFFFF"))
        self.footer_export_button.setIconSize(QSize(16, 16))
        self.footer_export_button.clicked.connect(self.export_pdf)
        footer_layout.addWidget(self.footer_export_button)

        self.workspace_footer_container = QWidget()
        footer_container_layout = QVBoxLayout(self.workspace_footer_container)
        footer_container_layout.setContentsMargins(0, 0, 0, 0)
        footer_container_layout.setSpacing(0)
        footer_container_layout.addWidget(self.footer)

        self.active_state_widget.hide()
        workspace_layout.addWidget(self.active_state_widget, 1)
        workspace_layout.addWidget(self.workspace_footer_container)

        shell_layout.addWidget(body, 1)

        # Keyboard shortcuts local to the app window.
        self.new_lecture_shortcut = self.make_shortcut("Ctrl+N", self.create_lecture)
        self.export_pdf_shortcut = self.make_shortcut("Ctrl+S", self.export_pdf)
        self.select_all_shortcut = self.make_shortcut("Ctrl+A", self.select_all_pages)
        self.delete_shortcut = self.make_shortcut("Delete", self.delete_selected)

    def make_toolbar_button(self, text, icon_name, style="neutral", shortcut=None):
        button = QPushButton(text)
        button.setObjectName({
            "primary": "ToolbarPrimaryButton",
            "danger": "ToolbarDangerButton",
            "neutral": "ToolbarButton",
        }.get(style, "ToolbarButton"))
        icon_color = "#FFFFFF" if style == "primary" else ("#DC2626" if style == "danger" else "#475569")
        button.setIcon(icon_for(icon_name, icon_color))
        button.setIconSize(QSize(16, 16))
        button.setMinimumHeight(34)
        button.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        button.setToolTip(f"{text} ({shortcut})" if shortcut else text)
        if shortcut:
            button.setText(f"{text}   {shortcut}")
        return button

    def add_toolbar_separator(self, layout):
        separator = QFrame()
        separator.setObjectName("ToolbarSeparator")
        separator.setFixedSize(1, 24)
        layout.addWidget(separator)
        layout.addSpacing(2)

    def make_shortcut(self, sequence, callback):
        from PySide6.QtGui import QShortcut
        shortcut = QShortcut(QKeySequence(sequence), self)
        shortcut.activated.connect(callback)
        return shortcut

    def application_stylesheet(self):
        return """
        QWidget#AppCanvas { background: #F1F5F9; font-family: 'Segoe UI', Arial, sans-serif; color: #1E293B; }
        QFrame#AppShell { background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px; }
        QFrame#TopChrome { background: #F8FAFC; border: none; border-bottom: 1px solid #E2E8F0; border-top-left-radius: 12px; border-top-right-radius: 12px; }
        QLabel#ChromeTitle { color: #475569; font-family: 'Consolas', monospace; font-size: 11px; }
        QLabel#ChromeMeta { color: #94A3B8; font-family: 'Consolas', monospace; font-size: 9px; letter-spacing: 1px; }
        QFrame#BrandHeader { background: #FFFFFF; border: none; border-bottom: 1px solid #E2E8F0; }
        QLabel#BrandTitle { color: #0F172A; font-size: 19px; font-weight: 700; }
        QLabel#VersionTag { color: #475569; background: #F1F5F9; border: 1px solid #E2E8F0; border-radius: 4px; padding: 3px 6px; font-size: 9px; font-family: 'Consolas', monospace; }
        QLabel#Tagline { color: #2563EB; font-size: 11px; font-weight: 600; }
        QFrame#ListenerBadge { background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 14px; }
        QLabel#ListenerDot { background: #10B981; border-radius: 4px; }
        QLabel#ListenerText { color: #475569; font-size: 11px; font-weight: 600; }
        QPushButton#SettingsButton { background: #FFFFFF; color: #64748B; border: 1px solid #E2E8F0; border-radius: 7px; }
        QPushButton#SettingsButton:hover { background: #F1F5F9; border-color: #CBD5E1; }
        QFrame#ToolbarFrame { background: #FFFFFF; border: none; border-bottom: 1px solid #E2E8F0; }
        QPushButton#ToolbarButton, QPushButton#ToolbarPrimaryButton, QPushButton#ToolbarDangerButton {
            background: #FFFFFF; color: #1E293B; border: 1px solid #E2E8F0; border-radius: 6px;
            padding: 0 10px; min-width: 64px; font-size: 11px; font-weight: 600;
        }
        QPushButton#ToolbarButton:hover { background: #F1F5F9; border-color: #CBD5E1; }
        QPushButton#ToolbarPrimaryButton { background: #4F46E5; color: #FFFFFF; border-color: #4338CA; padding: 0 13px; }
        QPushButton#ToolbarPrimaryButton:hover { background: #4338CA; }
        QPushButton#ToolbarDangerButton { color: #DC2626; }
        QPushButton#ToolbarDangerButton:hover { background: #FEF2F2; border-color: #FECACA; }
        QPushButton:disabled { color: #94A3B8; background: #F8FAFC; border-color: #E2E8F0; }
        QFrame#ToolbarSeparator { background: #E2E8F0; }
        QFrame#MainBody { background: #FFFFFF; border: none; }
        QFrame#Sidebar { background: #F8FAFC; border: none; border-right: 1px solid #E2E8F0; }
        QLabel#SectionEyebrow { color: #64748B; font-size: 10px; font-weight: 700; letter-spacing: 1px; }
        QLabel#CountBadge { color: #475569; background: #E2E8F0; border-radius: 8px; padding: 2px 7px; font-size: 10px; font-weight: 700; }
        QLabel#SidebarEmpty { color: #94A3B8; font-size: 11px; padding: 8px 2px; }
        QPushButton#LectureNavItem { background: #FFFFFF; color: #0F172A; border: 1px solid #E2E8F0; border-radius: 7px; text-align: left; padding: 9px 8px; font-size: 11px; font-weight: 600; }
        QPushButton#LectureNavItem:disabled { color: #0F172A; background: #FFFFFF; }
        QPushButton#SidebarCreateButton { background: transparent; color: #475569; border: 1px dashed #CBD5E1; border-radius: 6px; min-height: 34px; font-size: 11px; }
        QPushButton#SidebarCreateButton:hover { background: #EEF2FF; color: #4338CA; border-color: #A5B4FC; }
        QFrame#QuickTipCard { background: #EEF2FF; border: 1px solid #C7D2FE; border-radius: 9px; }
        QLabel#QuickTipIcon { background: #4F46E5; color: #FFFFFF; border-radius: 5px; padding: 3px 6px; font-size: 12px; font-weight: 700; }
        QLabel#QuickTipTitle { color: #312E81; font-size: 11px; font-weight: 700; }
        QLabel#QuickTipShortcut { color: #312E81; font-family: 'Consolas', monospace; font-size: 11px; font-weight: 700; }
        QLabel#QuickTipCopy { color: #64748B; font-size: 10px; }
        QFrame#Workspace { background: #FFFFFF; border: none; }
        QLabel#EmptyTitle { color: #0F172A; font-size: 23px; font-weight: 700; }
        QLabel#EmptyCopy { color: #64748B; font-size: 12px; }
        QPushButton#EmptyPrimaryButton { min-height: 38px; padding: 0 17px; border-radius: 6px; background: #4F46E5; color: #FFFFFF; border: 1px solid #4338CA; font-weight: 600; font-size: 12px; }
        QPushButton#EmptyPrimaryButton:hover { background: #4338CA; }
        QFrame#FeatureCard { background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 7px; }
        QLabel#FeatureNumber { color: #4F46E5; font-family: 'Consolas', monospace; font-size: 12px; font-weight: 800; }
        QLabel#FeatureTitle { color: #0F172A; font-size: 14px; font-weight: 700; }
        QLabel#FeatureCopy { color: #64748B; font-size: 12px; }
        QFrame#LectureHeader { background: #FFFFFF; border: none; border-bottom: 1px solid #E2E8F0; }
        QLabel#LectureTitle { color: #0F172A; font-size: 17px; font-weight: 700; }
        QLabel#LectureSubtitle { color: #64748B; font-size: 11px; }
        QLabel#LocalBadge { color: #4338CA; background: #EEF2FF; border: 1px solid #C7D2FE; border-radius: 10px; padding: 4px 8px; font-family: 'Consolas', monospace; font-size: 9px; font-weight: 700; }
        QLabel#SessionTime { color: #64748B; background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 5px; padding: 7px 9px; font-family: 'Consolas', monospace; font-size: 10px; }
        QListWidget#PageGrid { background: #FFFFFF; border: none; outline: none; padding: 7px 2px; }
        QListWidget#PageGrid::item { border: none; background: transparent; }
        QLabel#ScreenshotPreview { background: #FFFFFF; border: 2px solid #000000; border-radius: 0px; }
        QFrame#ScreenshotCard { background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 8px; }
        QFrame#ScreenshotCard[selected="true"] { border: 2px solid #4F46E5; background: #FFFFFF; }
        QLabel#CardMeta { color: #475569; font-family: 'Consolas', monospace; font-size: 9px; font-weight: 700; }
        QLabel#PageLabel { color: #64748B; font-family: 'Consolas', monospace; font-size: 10px; }
        QCheckBox { spacing: 5px; color: #1E293B; font-size: 11px; }
        QCheckBox::indicator { width: 18px; height: 18px; border: 1px solid #94A3B8; border-radius: 4px; background: #FFFFFF; }
        QCheckBox::indicator:checked { background: #4F46E5; border: 1px solid #4338CA; }
        QFrame#NoPagesPanel { background: #F8FAFC; border: 1px dashed #CBD5E1; border-radius: 8px; }
        QLabel#NoPagesIcon { color: #818CF8; background: #EEF2FF; border-radius: 24px; min-width: 48px; max-width: 48px; min-height: 48px; max-height: 48px; font-size: 25px; }
        QLabel#NoPagesTitle { color: #0F172A; font-size: 14px; font-weight: 700; }
        QLabel#NoPagesCopy { color: #64748B; font-size: 11px; }
        QFrame#WorkspaceFooter { background: #FFFFFF; border: none; border-top: 1px solid #E2E8F0; }
        QCheckBox#SelectAllCheckbox { color: #334155; font-size: 11px; font-weight: 600; }
        QLabel#FooterStatus { color: #475569; font-family: 'Consolas', monospace; font-size: 10px; }
        QPushButton#FooterExportButton { background: #0F172A; color: #FFFFFF; border: 1px solid #0F172A; border-radius: 6px; min-height: 36px; padding: 0 14px; font-size: 11px; font-weight: 700; }
        QPushButton#FooterExportButton:hover { background: #1E293B; }
        QPushButton#FooterExportButton:disabled { background: #CBD5E1; border-color: #CBD5E1; color: #F8FAFC; }
        QMenu { background: #FFFFFF; border: 1px solid #E2E8F0; padding: 5px; }
        QMenu::item { padding: 7px 26px 7px 22px; border-radius: 4px; color: #1E293B; font-size: 11px; }
        QMenu::item:selected { background: #EEF2FF; color: #312E81; }
        QScrollBar:vertical { background: transparent; width: 9px; margin: 0; }
        QScrollBar::handle:vertical { background: #CBD5E1; min-height: 28px; border-radius: 4px; }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        """

    def show_notice(self, title, message, kind="info"):
        dialog = NoticeDialog(title, message, kind, self)
        dialog.exec()

    # --------------------------- Storage and hotkey ---------------------------

    def load_saved_hotkey(self):
        try:
            with open(self.settings_file, "r", encoding="utf-8") as file:
                settings = json.load(file)
            value = settings.get("global_hotkey", DEFAULT_HOTKEY)
            return value if self.parse_hotkey(value) else DEFAULT_HOTKEY
        except (OSError, ValueError, TypeError, AttributeError):
            return DEFAULT_HOTKEY

    @staticmethod
    def parse_hotkey(sequence_text):
        if not sequence_text:
            return None
        parts = [part.strip() for part in sequence_text.split("+") if part.strip()]
        if len(parts) < 2:
            return None
        modifiers = 0x4000  # MOD_NOREPEAT
        for modifier in parts[:-1]:
            lowered = modifier.lower()
            if lowered in ("ctrl", "control"):
                modifiers |= 0x0002
            elif lowered == "shift":
                modifiers |= 0x0004
            elif lowered == "alt":
                modifiers |= 0x0001
            elif lowered in ("win", "meta"):
                modifiers |= 0x0008
            else:
                return None

        key = parts[-1].upper()
        if len(key) == 1 and (key.isalpha() or key.isdigit()):
            virtual_key = ord(key)
        elif key.startswith("F") and key[1:].isdigit() and 1 <= int(key[1:]) <= 12:
            virtual_key = 0x70 + int(key[1:]) - 1
        else:
            special_keys = {
                "SPACE": 0x20, "TAB": 0x09, "ESC": 0x1B, "ESCAPE": 0x1B,
                "DELETE": 0x2E, "INSERT": 0x2D, "HOME": 0x24, "END": 0x23,
                "PAGEUP": 0x21, "PAGEDOWN": 0x22, "LEFT": 0x25,
                "UP": 0x26, "RIGHT": 0x27, "DOWN": 0x28,
            }
            virtual_key = special_keys.get(key)
            if virtual_key is None:
                return None
        return modifiers, virtual_key

    def register_hotkey_text(self, sequence_text):
        parsed = self.parse_hotkey(sequence_text)
        if parsed is None or sys.platform != "win32":
            return False
        if self.user32 is None:
            try:
                self.user32 = ctypes.WinDLL("user32", use_last_error=True)
                self.user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
                self.user32.RegisterHotKey.restype = wintypes.BOOL
                self.user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
                self.user32.UnregisterHotKey.restype = wintypes.BOOL
            except (AttributeError, OSError):
                return False

        modifiers, virtual_key = parsed
        try:
            hwnd = wintypes.HWND(int(self.winId()))
            return bool(self.user32.RegisterHotKey(hwnd, self.hotkey_id, modifiers, virtual_key))
        except (AttributeError, OSError, TypeError, ValueError):
            return False

    def unregister_global_hotkey(self):
        if self.hotkey_registered and self.user32 is not None and sys.platform == "win32":
            try:
                self.user32.UnregisterHotKey(wintypes.HWND(int(self.winId())), self.hotkey_id)
            except (AttributeError, OSError, TypeError, ValueError):
                pass
        self.hotkey_registered = False

    def register_global_hotkey(self):
        if sys.platform != "win32":
            self.hotkey_registered = False
            self.update_hotkey_status()
            return
        self.hotkey_registered = self.register_hotkey_text(self.hotkey_text)
        self.update_hotkey_status()

    def update_hotkey_status(self):
        if self.hotkey_registered:
            self.listener_label.setText("Screen Listener Active")
            self.listener_dot.setStyleSheet("background: #10B981; border-radius: 4px;")
        else:
            self.listener_label.setText("Shortcut unavailable")
            self.listener_dot.setStyleSheet("background: #F59E0B; border-radius: 4px;")
        self.quick_tip_shortcut.setText(f"Press {self.hotkey_text}")

    def save_hotkey(self, new_hotkey):
        if self.parse_hotkey(new_hotkey) is None:
            self.show_notice("Invalid Shortcut", "Choose a shortcut with Ctrl, Shift or Alt and one key.", "warning")
            return False

        old_hotkey = self.hotkey_text
        self.unregister_global_hotkey()
        if not self.register_hotkey_text(new_hotkey):
            self.hotkey_registered = self.register_hotkey_text(old_hotkey)
            self.update_hotkey_status()
            self.show_notice(
                "Shortcut Unavailable",
                "Windows could not register this shortcut. It may already be in use.\n\nYour previous shortcut has been restored.",
                "warning",
            )
            return False

        self.hotkey_text = new_hotkey
        self.hotkey_registered = True
        try:
            os.makedirs(self.app_data_dir, exist_ok=True)
            with open(self.settings_file, "w", encoding="utf-8") as file:
                json.dump({"global_hotkey": self.hotkey_text}, file, indent=2)
        except OSError as error:
            self.unregister_global_hotkey()
            self.hotkey_registered = self.register_hotkey_text(old_hotkey)
            self.hotkey_text = old_hotkey
            self.update_hotkey_status()
            self.show_notice("Settings Not Saved", str(error), "error")
            return False

        self.update_hotkey_status()
        return True

    def open_settings(self):
        storage_description = "Screenshots are kept locally while a lecture is open. They are removed when you export and close, or discard and close."
        dialog = ShortcutSettingsDialog(self.hotkey_text, storage_description, self)
        if dialog.exec() == QDialog.Accepted:
            new_hotkey = dialog.hotkey_text()
            if new_hotkey and new_hotkey != self.hotkey_text:
                self.save_hotkey(new_hotkey)

    # --------------------------- Session and display state ---------------------------

    def create_lecture(self):
        documents_dir = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
        if not documents_dir:
            documents_dir = os.path.join(os.path.expanduser("~"), "Documents")
        default_pdf_folder = self.current_pdf_output_dir or documents_dir
        dialog = CreateLectureDialog(default_pdf_folder, self.hotkey_text, self)
        if dialog.exec() != QDialog.Accepted:
            return
        name, pdf_output_dir = dialog.values()
        if not name:
            self.show_notice("Lecture title required", "Enter a lecture title before creating the session.", "warning")
            return

        if not self.resolve_current_session("new lecture"):
            return

        safe_name = "".join(c for c in name if c.isalnum() or c in " -_").strip()
        if not safe_name:
            safe_name = "Lecture"
        date_text = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        self.current_lecture = name
        self.current_pdf_output_dir = pdf_output_dir
        self.session_started = datetime.now()
        self.current_folder = os.path.join(self.session_root, f"{safe_name}_{date_text}")

        try:
            os.makedirs(self.current_folder, exist_ok=False)
        except OSError as error:
            self.current_lecture = None
            self.session_started = None
            self.current_folder = None
            self.current_pdf_output_dir = None
            self.show_notice("Storage Error", f"Lecture session folder could not be created.\n\n{error}", "error")
            self.render_session_state()
            return

        self.next_file_number = 1
        self.page_list.clear()
        self.render_session_state()
        self.open_capture_controller()

    def render_session_state(self):
        has_lecture = bool(self.current_lecture and self.current_folder)
        self.empty_state_widget.setVisible(not has_lecture)
        self.active_state_widget.setVisible(has_lecture)
        self.sidebar_lecture_card.setVisible(has_lecture)
        self.sidebar_empty_label.setVisible(not has_lecture)
        self.sidebar_create_button.setVisible(not has_lecture)
        self.lecture_count_badge.setText("1" if has_lecture else "0")

        if has_lecture:
            self.sidebar_lecture_card.setText(f"{self.current_lecture}    {self.page_list.count()}p")
            self.lecture_label.setText(self.current_lecture)
            self.session_title_label.setText(f"LectureSnap.app — Session [{self.current_lecture}]")
            started_text = self.session_started.strftime("%d-%m-%Y %H:%M") if self.session_started else "Current session"
            self.session_time_label.setText(started_text)
        else:
            self.sidebar_lecture_card.setText("No active lecture")
            self.session_title_label.setText("LectureSnap.app — Session [No active lecture]")
            self.session_time_label.setText("")

        self.refresh_page_numbers()
        self.update_page_status()
        self.update_button_states()

    def update_button_states(self):
        has_lecture = bool(self.current_lecture)
        count = self.page_list.count()
        has_pages = count > 0
        self.capture_button.setEnabled(has_lecture)
        self.view_button.setEnabled(has_pages)
        self.up_button.setEnabled(has_pages and self.page_list.currentRow() > 0)
        self.down_button.setEnabled(has_pages and 0 <= self.page_list.currentRow() < count - 1)
        self.delete_button.setEnabled(has_pages)
        self.clear_button.setEnabled(has_pages)
        self.export_button.setEnabled(has_pages)
        self.footer_export_button.setEnabled(has_pages)
        self.select_all_checkbox.setEnabled(has_pages)

        show_page_list = has_lecture and has_pages
        self.page_list.setVisible(show_page_list)
        self.no_pages_widget.setVisible(has_lecture and not has_pages)

    def update_page_status(self):
        total = self.page_list.count()
        selected = len(self.page_list.selectedItems())
        if total == 0:
            self.status_label.setText("0 slides captured")
        elif selected:
            self.status_label.setText(f"{selected} of {total} items selected")
        else:
            self.status_label.setText(f"{total} items ready • PDF exports all pages")

        if self.current_lecture:
            nav_name = self.current_lecture
            if len(nav_name) > 21:
                nav_name = nav_name[:18] + "…"
            self.sidebar_lecture_card.setText(f"{nav_name}    {total}p")
            self.sidebar_lecture_card.setToolTip(self.current_lecture)
        else:
            self.sidebar_lecture_card.setText("No active lecture")
        if self.current_lecture:
            self.lecture_subtitle.setText(
                f"Total Pages: {total}  •  Region capture  •  Saved locally"
            )

        self.select_all_checkbox.blockSignals(True)
        if total == 0 or selected == 0:
            self.select_all_checkbox.setCheckState(Qt.Unchecked)
        elif selected == total:
            self.select_all_checkbox.setCheckState(Qt.Checked)
        else:
            self.select_all_checkbox.setCheckState(Qt.PartiallyChecked)
        self.select_all_checkbox.blockSignals(False)

    def select_all_pages(self, checked=None):
        if checked is None:
            checked = True
        if checked:
            self.page_list.selectAll()
        else:
            self.page_list.clearSelection()
        self.sync_card_selections()
        self.update_page_status()
        self.update_button_states()

    def resolve_current_session(self, next_action):
        """Ask what to do with the current session before replacing or closing it."""
        if not self.current_folder:
            return True

        if self.page_list.count() == 0:
            self.remove_current_session_folder()
            return True

        action_word = "Exit" if next_action == "close" else "Continue"
        dialog = ExitSafeguardDialog(self.page_list.count(), action_word, self)
        if dialog.exec() != QDialog.Accepted:
            return False

        if dialog.choice == "export":
            if not self.export_pdf(force_all=True):
                return False
            self.remove_current_session_folder()
            return True
        if dialog.choice == "discard":
            self.remove_current_session_folder()
            return True
        return False

    def remove_current_session_folder(self):
        folder = self.current_folder
        if folder and os.path.isdir(folder):
            root = os.path.abspath(self.session_root)
            target = os.path.abspath(folder)
            try:
                if os.path.commonpath([root, target]) == root and target != root:
                    shutil.rmtree(target)
            except (OSError, ValueError) as error:
                self.show_notice("Storage Cleanup", f"Some temporary lecture files could not be removed.\n\n{error}", "warning")

        self.current_lecture = None
        self.current_folder = None
        self.current_pdf_output_dir = None
        self.session_started = None
        self.next_file_number = 1
        self.page_list.clear()
        self.render_session_state()

    # --------------------------- Capture and thumbnails ---------------------------

    def open_capture_controller(self):
        if not self.current_lecture:
            self.show_notice("Create a lecture first", "Create a lecture before capturing screenshots.", "warning")
            return
        if self.capture_controller is None:
            self.capture_controller = CaptureController(self.start_capture, None)
            self.capture_controller.adjustSize()
            screen = QApplication.primaryScreen()
            if screen is not None:
                available = screen.availableGeometry()
                x = available.x() + (available.width() - self.capture_controller.width()) // 2
                y = available.y() + 48
                self.capture_controller.move(x, y)
        self.capture_controller.show()
        self.capture_controller.raise_()
        self.capture_controller.activateWindow()

    def start_capture(self):
        if not self.current_lecture:
            return
        # This is intentionally independent of the main window's visibility.
        # The non-modal, always-on-top Capture panel is hidden before the overlay
        # appears, so the app being captured remains underneath the overlay.
        self.overlay = CaptureOverlay(self.capture_selected_area)
        self.overlay.showFullScreen()
        self.overlay.raise_()
        self.overlay.activateWindow()
        self.overlay.setFocus(Qt.ActiveWindowFocusReason)

    def capture_selected_area(self, rect):
        if rect.width() < 10 or rect.height() < 10:
            return
        screen = QApplication.primaryScreen()
        if screen is None:
            self.show_notice("Capture Failed", "No screen was available for capture.", "error")
            return
        screenshot = screen.grabWindow(0, rect.x(), rect.y(), rect.width(), rect.height())
        filename = f"{self.next_file_number:04d}.png"
        filepath = os.path.join(self.current_folder, filename)
        if not screenshot.save(filepath, "PNG"):
            self.show_notice("Screenshot Not Saved", "Screenshot could not be saved.", "error")
            return
        self.next_file_number += 1
        self.add_thumbnail(filepath)

    def add_thumbnail(self, filepath):
        pixmap = QPixmap(filepath)
        if pixmap.isNull():
            self.show_notice("Preview Unavailable", "Screenshot could not be loaded.", "warning")
            return

        page_number = self.page_list.count() + 1
        item = QListWidgetItem()
        item.setData(Qt.UserRole, filepath)
        item.setText(f"Page {page_number}")
        item.setSizeHint(QSize(166, 158))
        self.page_list.addItem(item)

        card = ScreenshotCard(
            filepath,
            page_number,
            item,
            self.handle_card_click,
            self.handle_card_checkbox,
            self.view_item,
            self.show_card_context_menu,
        )
        self.page_list.setItemWidget(item, card)
        self.render_session_state()

    def refresh_page_numbers(self):
        for index in range(self.page_list.count()):
            item = self.page_list.item(index)
            item.setText(f"Page {index + 1}")
            card = self.page_list.itemWidget(item)
            if isinstance(card, ScreenshotCard):
                card.set_page_number(index + 1)

    def handle_card_click(self, item, modifiers):
        # Every card toggles independently; Ctrl is not required for multi-select.
        was_selected = item.isSelected()
        item.setSelected(not was_selected)
        if not was_selected:
            self.page_list.setCurrentItem(item)
        else:
            remaining = self.page_list.selectedItems()
            if remaining:
                self.page_list.setCurrentItem(remaining[0])
            else:
                self.page_list.setCurrentRow(-1)
        self.sync_card_selections()
        self.update_page_status()
        self.update_button_states()

    def handle_card_checkbox(self, item, checked):
        if checked:
            self.page_list.setCurrentItem(item)
            item.setSelected(True)
        else:
            item.setSelected(False)
            if self.page_list.currentItem() is item:
                remaining = self.page_list.selectedItems()
                if remaining:
                    self.page_list.setCurrentItem(remaining[0])
                else:
                    self.page_list.setCurrentRow(-1)
        self.update_page_status()
        self.update_button_states()

    def sync_card_selections(self):
        for index in range(self.page_list.count()):
            item = self.page_list.item(index)
            card = self.page_list.itemWidget(item)
            if isinstance(card, ScreenshotCard):
                card.set_selected(item.isSelected())
        if hasattr(self, "status_label"):
            self.update_page_status()
            self.update_button_states()

    # --------------------------- Preview and context menu ---------------------------

    def view_selected(self):
        selected_items = self.page_list.selectedItems()
        if not selected_items:
            self.show_notice("Select a screenshot", "Select a screenshot to preview.", "info")
            return
        row = min(self.page_list.row(item) for item in selected_items)
        self.view_item(self.page_list.item(row))

    def view_item(self, item):
        if item is None:
            return
        filepath = item.data(Qt.UserRole)
        if not filepath or not os.path.isfile(filepath):
            self.show_notice("Screenshot Not Found", "Screenshot file could not be found.", "warning")
            return
        pixmap = QPixmap(filepath)
        if pixmap.isNull():
            self.show_notice("Preview Unavailable", "Screenshot could not be opened.", "warning")
            return

        dialog = ProfessionalDialog(
            f"Screenshot Preview • {item.text()}",
            "Review the captured slide.",
            self,
            width=850,
            icon_name="eye",
            icon_color="#4F46E5",
            icon_background="#EEF2FF",
        )
        dialog.resize(1000, 740)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setAlignment(Qt.AlignCenter)
        scroll.setStyleSheet("QScrollArea { background: #FFFFFF; border: 0px; } QScrollArea > QWidget > QWidget { background: #FFFFFF; }")
        image_label = QLabel()
        image_label.setObjectName("ScreenshotPreview")
        image_label.setAlignment(Qt.AlignCenter)
        image_label.setStyleSheet("background: #FFFFFF; border: 2px solid #000000; border-radius: 0px;")
        image_label.setPixmap(pixmap)
        scroll.setWidget(image_label)
        dialog.body_layout.addWidget(scroll, 1)
        close_button = QPushButton("Close")
        close_button.setObjectName("DialogSecondaryButton")
        close_button.clicked.connect(dialog.accept)
        dialog.add_footer_spacer()
        dialog.footer_layout.addWidget(close_button)
        dialog.exec()

    def show_context_menu_from_list(self, position):
        item = self.page_list.itemAt(position)
        if item:
            self.show_card_context_menu(item, self.page_list.viewport().mapToGlobal(position))

    def show_card_context_menu(self, item, global_position):
        if not item.isSelected():
            self.page_list.clearSelection()
            item.setSelected(True)
        self.page_list.setCurrentItem(item)
        self.sync_card_selections()

        menu = QMenu(self)
        view_action = QAction(icon_for("eye"), "Preview", self)
        up_action = QAction(icon_for("up"), "Move Up", self)
        down_action = QAction(icon_for("down"), "Move Down", self)
        delete_action = QAction(icon_for("trash", COLORS["danger"]), "Delete", self)
        view_action.triggered.connect(lambda: self.view_item(item))
        up_action.triggered.connect(self.move_up)
        down_action.triggered.connect(self.move_down)
        delete_action.triggered.connect(self.delete_selected)
        menu.addAction(view_action)
        menu.addSeparator()
        menu.addAction(up_action)
        menu.addAction(down_action)
        menu.addSeparator()
        menu.addAction(delete_action)
        menu.exec(global_position)

    # --------------------------- Selection and ordering ---------------------------

    def rebuild_page_list(self, ordered_paths, selected_paths=None, current_path=None):
        selected_paths = selected_paths or set()
        self.page_list.clear()
        for page_number, filepath in enumerate(ordered_paths, start=1):
            item = QListWidgetItem()
            item.setData(Qt.UserRole, filepath)
            item.setText(f"Page {page_number}")
            item.setSizeHint(QSize(166, 158))
            self.page_list.addItem(item)
            card = ScreenshotCard(
                filepath, page_number, item,
                self.handle_card_click, self.handle_card_checkbox,
                self.view_item, self.show_card_context_menu,
            )
            self.page_list.setItemWidget(item, card)
            if filepath in selected_paths:
                item.setSelected(True)
            if filepath == current_path:
                self.page_list.setCurrentItem(item)
        self.sync_card_selections()

    def move_up(self):
        row = self.page_list.currentRow()
        if row <= 0:
            return
        ordered_paths = [
            self.page_list.item(index).data(Qt.UserRole)
            for index in range(self.page_list.count())
        ]
        selected_paths = {item.data(Qt.UserRole) for item in self.page_list.selectedItems()}
        current_path = ordered_paths[row]
        ordered_paths[row - 1], ordered_paths[row] = ordered_paths[row], ordered_paths[row - 1]
        self.rebuild_page_list(ordered_paths, selected_paths, current_path)
        self.update_button_states()

    def move_down(self):
        row = self.page_list.currentRow()
        if row < 0 or row >= self.page_list.count() - 1:
            return
        ordered_paths = [
            self.page_list.item(index).data(Qt.UserRole)
            for index in range(self.page_list.count())
        ]
        selected_paths = {item.data(Qt.UserRole) for item in self.page_list.selectedItems()}
        current_path = ordered_paths[row]
        ordered_paths[row + 1], ordered_paths[row] = ordered_paths[row], ordered_paths[row + 1]
        self.rebuild_page_list(ordered_paths, selected_paths, current_path)
        self.update_button_states()

    def delete_selected(self):
        selected_items = self.page_list.selectedItems()
        if not selected_items:
            self.show_notice("Select a page", "Please select at least one screenshot.", "info")
            return

        count = len(selected_items)
        title = "Delete Selected Slide?" if count == 1 else f"Delete {count} Selected Slides?"
        detail = (
            f"Are you sure you want to delete {count} selected item? This action cannot be undone."
            if count == 1 else
            f"Are you sure you want to delete {count} selected items? This action cannot be undone."
        )
        dialog = ConfirmActionDialog(
            title,
            detail,
            None,
            None,
            "Delete Slide   Del" if count == 1 else f"Delete {count} Slides   Del",
            "danger",
            self,
        )
        if dialog.exec() != QDialog.Accepted:
            return

        rows = sorted([self.page_list.row(item) for item in selected_items], reverse=True)
        failed = []
        for row in rows:
            item = self.page_list.item(row)
            filepath = item.data(Qt.UserRole)
            try:
                if filepath and os.path.exists(filepath):
                    os.remove(filepath)
                card = self.page_list.itemWidget(item)
                if card is not None:
                    card.deleteLater()
                self.page_list.takeItem(row)
            except OSError as error:
                failed.append(f"{os.path.basename(filepath or '')}: {error}")

        self.render_session_state()
        if failed:
            self.show_notice("Some Files Could Not Be Deleted", "\n".join(failed), "warning")

    def clear_all_screenshots(self):
        if self.page_list.count() == 0:
            return
        dialog = ConfirmActionDialog(
            "Clear All Captured Slides?",
            "Are you sure you want to clear all captured slides? This action cannot be undone.",
            None,
            None,
            "Clear All Slides",
            "dark",
            self,
        )
        if dialog.exec() != QDialog.Accepted:
            return

        failed = []
        for index in range(self.page_list.count() - 1, -1, -1):
            item = self.page_list.item(index)
            filepath = item.data(Qt.UserRole)
            try:
                if filepath and os.path.exists(filepath):
                    os.remove(filepath)
                card = self.page_list.itemWidget(item)
                if card is not None:
                    card.deleteLater()
                self.page_list.takeItem(index)
            except OSError as error:
                failed.append(f"{os.path.basename(filepath or '')}: {error}")

        self.render_session_state()
        if failed:
            self.show_notice("Some Files Could Not Be Deleted", "\n".join(failed), "warning")

    # --------------------------- PDF export ---------------------------

    def export_pdf(self, force_all=False):
        if self.page_list.count() == 0:
            self.show_notice("Nothing to Export", "There are no screenshots to export.", "info")
            return False

        selected_items = self.page_list.selectedItems()
        if selected_items and not force_all:
            selected_rows = sorted(self.page_list.row(item) for item in selected_items)
            pages_to_export = [
                self.page_list.item(row).data(Qt.UserRole)
                for row in selected_rows
            ]
        else:
            pages_to_export = [
                self.page_list.item(index).data(Qt.UserRole)
                for index in range(self.page_list.count())
            ]
        pages_to_export = [path for path in pages_to_export if path and os.path.isfile(path)]

        if not pages_to_export:
            self.show_notice("No Valid Screenshots", "No valid screenshots were found.", "warning")
            return False

        safe_name = "".join(c for c in (self.current_lecture or "Lecture") if c.isalnum() or c in " -_").strip()
        documents_dir = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
        if not documents_dir:
            documents_dir = os.path.join(os.path.expanduser("~"), "Documents")
        output_dir = self.current_pdf_output_dir or documents_dir
        os.makedirs(output_dir, exist_ok=True)
        default_path = os.path.join(output_dir, f"{safe_name or 'Lecture'}.pdf")

        pdf_path, _ = QFileDialog.getSaveFileName(
            self, "Save Lecture PDF", default_path, "PDF Files (*.pdf)"
        )
        if not pdf_path:
            return False
        if not pdf_path.lower().endswith(".pdf"):
            pdf_path += ".pdf"

        temp_pdf = pdf_path + ".lecturesnap.tmp"
        try:
            document = pymupdf.open()
            exported_pages = 0
            for image_path in pages_to_export:
                pixmap = QPixmap(image_path)
                if pixmap.isNull():
                    continue
                image_width = pixmap.width()
                image_height = pixmap.height()
                if image_width > image_height:
                    page_width, page_height = 842, 595
                else:
                    page_width, page_height = 595, 842

                page = document.new_page(width=page_width, height=page_height)
                margin = 25
                footer = 20
                available_width = page_width - margin * 2
                available_height = page_height - margin * 2 - footer
                image_ratio = image_width / image_height
                available_ratio = available_width / available_height
                if image_ratio > available_ratio:
                    final_width = available_width
                    final_height = final_width / image_ratio
                else:
                    final_height = available_height
                    final_width = final_height * image_ratio

                x = (page_width - final_width) / 2
                y = (page_height - footer - final_height) / 2
                image_rect = pymupdf.Rect(x, y, x + final_width, y + final_height)
                page.insert_image(image_rect, filename=image_path, keep_proportion=True)
                exported_pages += 1
                page.insert_text((page_width / 2 - 15, page_height - 10), f"Page {exported_pages}", fontsize=9)

            if exported_pages == 0:
                document.close()
                self.show_notice("PDF Export Failed", "No valid screenshots could be exported.", "warning")
                return False

            document.save(temp_pdf, garbage=4, deflate=True)
            document.close()
            os.replace(temp_pdf, pdf_path)

        except Exception as error:
            try:
                if os.path.exists(temp_pdf):
                    os.remove(temp_pdf)
            except OSError:
                pass
            self.show_notice("PDF Export Failed", str(error), "error")
            return False

        self.show_notice(
            "PDF Export Complete",
            f"Your PDF was saved successfully.\n\n{exported_pages} page(s) exported.\n\n{pdf_path}",
            "info",
        )
        return True

    # --------------------------- Windows global shortcut ---------------------------

    def nativeEvent(self, event_type, message):
        if sys.platform == "win32":
            try:
                msg = wintypes.MSG.from_address(int(message))
                if msg.message == 0x0312 and msg.wParam == self.hotkey_id:
                    if not self.current_lecture:
                        self.showNormal()
                        self.activateWindow()
                        self.show_notice("Create a lecture first", "Please create a lecture first.", "warning")
                    else:
                       QTimer.singleShot(0, self.start_capture)
                    return True, 0
            except (TypeError, ValueError, OSError):
                pass
        return super().nativeEvent(event_type, message)

    def closeEvent(self, event):
        if not self.resolve_current_session("close"):
            event.ignore()
            return
        self.unregister_global_hotkey()
        if self.capture_controller is not None:
            self.capture_controller.close()
        event.accept()
