import sys
import os
import ctypes

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from lecturesnap.main_window import LectureSnap


def resource_path(relative_path):
    if hasattr(sys, "_MEIPASS"):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))

    return os.path.join(base_path, relative_path)


# Windows taskbar / app identity
if sys.platform == "win32":
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "samad.lecturesnap.1.0"
        )
    except (AttributeError, OSError):
        pass

app = QApplication(sys.argv)
app.setStyle("Fusion")

app.setApplicationName("Lecture Snap")
app.setApplicationDisplayName("Lecture Snap")

icon_path = resource_path(
    os.path.join(
        "assets",
        "app_icon.png"
    )
)

if os.path.exists(icon_path):
    app.setWindowIcon(
        QIcon(icon_path)
    )

window = LectureSnap()
window.showMaximized()

sys.exit(app.exec())