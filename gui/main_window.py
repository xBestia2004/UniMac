import time

from PySide6.QtCore import Qt

from PySide6.QtWidgets import (QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QPushButton,
                               QStackedWidget, QButtonGroup, QLabel, QMessageBox)

from engine.platform_info import PLATFORM_NAME, USE_RECOVERY, is_admin


from . import theme as T
from .i18n import t
from .icons import icon, ICON_SIZE
from .widgets import label, app_logo
from .pages.usb import UsbPage
from .pages.download import DownloadPage
from .pages.vm import VmPage
from .pages.tools import ToolsPage
from .pages.log import LogPage


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("UniMac")
        self.resize(1120, 760)
        self.setMinimumSize(940, 620)

        root = QWidget()
        root.setObjectName("Root")
        h = QHBoxLayout(root)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)

        # ---- sidebar ----
        side = QWidget()
        side.setObjectName("Sidebar")
        side.setFixedWidth(240)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(16, 22, 16, 18)
        sl.setSpacing(4)
        brand = QHBoxLayout()
        brand.setSpacing(10)
        logo = QLabel()
        logo.setPixmap(app_logo(38))
        brand.addWidget(logo)
        bcol = QVBoxLayout()
        bcol.setSpacing(0)
        bcol.addWidget(label("UniMac", "Brand"))
        bcol.addWidget(label(t("app.tagline"), "BrandSub"))
        brand.addLayout(bcol, 1)
        sl.addLayout(brand)
        sl.addSpacing(22)

        self.stack = QStackedWidget()
        self.pages = {}
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        for key, ic, page in [
            ("usb", "usb", UsbPage()),
            ("download", "download", DownloadPage()),
            ("vm", "vm", VmPage()),
            ("tools", "tools", ToolsPage()),
            ("log", "log", LogPage()),
        ]:
            b = QPushButton("  " + t(f"nav.{key}"))
            b.setObjectName("Nav")
            b.setCheckable(True)
            b.setIcon(icon(ic, T.SUB))
            b.setIconSize(ICON_SIZE)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, k=key: self.show_page(k))
            self.group.addButton(b)
            sl.addWidget(b)
            self.pages[key] = (b, page)
            self.stack.addWidget(page)
        sl.addStretch()

        mode = "Apple Recovery" if USE_RECOVERY else "createinstallmedia"
        admin = "admin" if is_admin() else ("pkexec" if PLATFORM_NAME == "Linux" else
                                             "UAC" if PLATFORM_NAME == "Windows" else "sudo")
        sl.addWidget(label(f"{PLATFORM_NAME}  ·  {mode}  ·  {admin}", "Platform"))

        h.addWidget(side)
        h.addWidget(self.stack, 1)
        self.setCentralWidget(root)

        self.pages["usb"][1].download_requested.connect(self._download_one)
        self.pages["download"][1].changed.connect(self._downloads_changed)
        self.current = None
        self.show_page("usb")

    def show_page(self, key):
        btn, page = self.pages[key]
        if self.current and self.current != key:
            old = self.pages[self.current][1]
            if hasattr(old, "on_hide"):
                old.on_hide()
            self.pages[self.current][0].setIcon(icon(self._icon_name(self.current), T.SUB))
        btn.setChecked(True)
        btn.setIcon(icon(self._icon_name(key), T.TEXT))
        self.current = key
        self.stack.setCurrentWidget(page)

        page.on_show()

    @staticmethod
    def _icon_name(key):
        return {"usb": "usb", "download": "download", "vm": "vm", "tools": "tools", "log": "log"}[key]


    def closeEvent(self, e):
        build = self.pages["usb"][1].build
        if build.timer.isActive():  # a build is running
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Warning)
            box.setText(f"<b>{t('usb.cancel.q')}</b>")
            box.setInformativeText(t("usb.cancel.body"))
            stop = box.addButton(t("common.cancel"), QMessageBox.DestructiveRole)
            box.addButton(t("usb.back"), QMessageBox.RejectRole)
            box.exec()
            if box.clickedButton() is not stop:
                e.ignore()
                return
            build.engine.cancel()
            time.sleep(0.5)  # let the cancel flag reach the writer
        e.accept()

    def _download_one(self, name):
        self.show_page("download")
        self.pages["download"][1].focus(name)

    def _downloads_changed(self):
        usb = self.pages["usb"][1]
        if usb.currentWidget() is usb.select:
            usb.select.reload_versions()
