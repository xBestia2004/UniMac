import os
import sys

# Packaged builds (PyInstaller) re-launch themselves elevated as the USB writer.
if len(sys.argv) > 1 and sys.argv[1] == "--usb-writer":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "engine"))
    from engine import usb_writer
    sys.exit(usb_writer.main(sys.argv[2:]))

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PySide6.QtGui import QIcon, QFont  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from engine.utils import resource_path  # noqa: E402
from gui.theme import QSS  # noqa: E402
from gui.main_window import MainWindow  # noqa: E402


def main():
    QApplication.setApplicationName("UniMac")
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    font = QFont()
    font.setFamilies(["SF Pro Text", "Inter", "Segoe UI Variable", "Segoe UI", "Cantarell", "Noto Sans"])
    font.setPointSizeF(10.5)
    app.setFont(font)
    app.setStyleSheet(QSS)
    app.setWindowIcon(QIcon(resource_path("assets/multimac.png")))
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
