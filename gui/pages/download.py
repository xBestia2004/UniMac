"""Download macOS: Apple osrecovery (Linux/Windows) or softwareupdate (macOS)."""
import os

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QPushButton, QProgressBar, QLabel, QMessageBox

from engine import catalog
from engine.platform_info import USE_RECOVERY, IS_MAC, open_folder

from .. import theme as T
from ..i18n import t
from ..icons import icon
from ..widgets import Card, Chip, label, clear_layout, human
from ..workers import start
from .base import Page


class Row(Card):
    def __init__(self, page, v):
        super().__init__()
        self.page, self.v = page, v
        self.job = None
        lay = QHBoxLayout(self)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(14)
        art = QLabel()
        pm = QPixmap(v.icon).scaled(96, 96, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        pm.setDevicePixelRatio(2.0)
        art.setPixmap(pm)
        art.setFixedSize(48, 48)
        lay.addWidget(art)

        col = QVBoxLayout()
        col.setSpacing(3)
        name = label(f"macOS {v.name}")
        name.setStyleSheet("font-weight: 700; font-size: 14px;")
        col.addWidget(name)
        self.sub = label("", "Muted")
        col.addWidget(self.sub)
        self.bar = QProgressBar()
        self.bar.setFixedHeight(6)
        self.bar.hide()
        col.addWidget(self.bar)
        lay.addLayout(col, 1)

        self.chip = Chip()
        lay.addWidget(self.chip, 0, Qt.AlignVCenter)
        self.folder_btn = QPushButton()
        self.folder_btn.setIcon(icon("folder"))
        self.folder_btn.setToolTip(t("dl.folder"))
        self.folder_btn.clicked.connect(lambda: open_folder(os.path.dirname(self.v.path)))
        lay.addWidget(self.folder_btn)
        self.del_btn = QPushButton()
        self.del_btn.setIcon(icon("trash", T.BAD))
        self.del_btn.setToolTip(t("dl.delete"))
        self.del_btn.clicked.connect(self._delete)
        lay.addWidget(self.del_btn)
        self.get_btn = QPushButton(t("dl.get"))
        self.get_btn.setIcon(icon("download"))
        self.get_btn.setCursor(Qt.PointingHandCursor)
        self.get_btn.clicked.connect(self.download)
        lay.addWidget(self.get_btn)
        self.cancel_btn = QPushButton(t("common.cancel"))
        self.cancel_btn.setIcon(icon("x", T.BAD))
        self.cancel_btn.clicked.connect(self.cancel)
        lay.addWidget(self.cancel_btn)
        self.cancel_event = None
        self.refresh()

    def refresh(self):
        v = self.v
        parts = [v.number, str(v.year)]
        if v.size_bytes:
            parts.append(human(v.size_bytes))
        if IS_MAC and v.apple_version:
            parts.append(f"Apple {v.apple_version}")
        self.sub.setText("  ·  ".join(parts))
        busy = self.job is not None
        if busy:
            pass
        elif v.local and v.verified:
            self.chip.set("✓ " + t("ver.verified"), "ok")
        elif v.local and v.verified is False:
            self.chip.set(t("dl.error"), "bad")
        elif v.local:
            self.chip.set(t("ver.ready"), "ok")
        elif not v.downloadable:
            self.chip.set(t("ver.unavailable"), "muted")
        else:
            self.chip.set(t("ver.missing"), "muted")
        self.chip.setVisible(busy or v.local or not v.downloadable)
        self.folder_btn.setVisible(v.local and not busy)
        self.del_btn.setVisible(v.local and USE_RECOVERY and not busy)
        self.get_btn.setVisible(not busy and v.downloadable)
        self.cancel_btn.setVisible(busy)
        self.get_btn.setText(t("dl.again") if v.local else t("dl.get"))
        self.get_btn.setObjectName("" if v.local else "PrimarySmall")
        self.get_btn.style().unpolish(self.get_btn)
        self.get_btn.style().polish(self.get_btn)

    def download(self):
        if self.job:
            return
        import threading

        self.bar.setValue(0)
        self.bar.show()
        self.chip.set("0%", "info")
        self.cancel_event = threading.Event()
        cancel = self.cancel_event

        def work(job, v):
            return catalog.download(v, lambda p: job.progress.emit(p, ""), job.log.emit, cancel)

        def prog(p, _):
            self.bar.setValue(p)
            self.chip.set(f"{p}%", "info")

        self.job = start(work, self.v, parent=self, on_progress=prog,
                         on_done=lambda _: self._finished(None), on_failed=self._finished)
        self.refresh()

    def cancel(self):
        if self.cancel_event:
            self.cancel_event.set()
            self.chip.set(t("common.cancelling"), "warn")
            self.cancel_btn.setEnabled(False)

    def _finished(self, err):
        cancelled = bool(self.cancel_event and self.cancel_event.is_set())
        self.job = None
        self.cancel_event = None
        self.cancel_btn.setEnabled(True)
        self.bar.hide()
        if err and not cancelled:
            QMessageBox.warning(self, t("dl.error"), err)
        self.page.reload()

    def _delete(self):
        if QMessageBox.question(self, t("dl.delete"), t("dl.delete.q", name=self.v.name)) == QMessageBox.Yes:
            catalog.delete_local(self.v)
            self.page.reload()


class DownloadPage(Page):
    changed = Signal()

    def __init__(self):
        super().__init__(t("dl.title"), t("dl.sub.recovery" if USE_RECOVERY else "dl.sub.mac"))
        self.rows = {}
        self.loading = label(t("dl.loading"), "Muted")
        self.body_layout.addWidget(self.loading)
        self.list = QVBoxLayout()
        self.list.setSpacing(10)
        self.body_layout.addLayout(self.list)
        self.body_layout.addStretch()
        self._loaded = False
        self._pending = None

    def on_show(self):
        if not self._loaded:
            self.reload()

    def reload(self):
        self.loading.setVisible(IS_MAC and not self.rows)

        def work(job):
            return catalog.load_versions(with_apple_list=IS_MAC)

        start(work, parent=self, on_done=self._fill)

    def _fill(self, versions):
        self._loaded = True
        self.loading.hide()
        if self.rows:  # update in place; rows with a running download keep their state
            for v in versions:
                r = self.rows.get(v.name)
                if r and not r.job:
                    r.v = v
                    r.refresh()
        else:
            clear_layout(self.list)
            for v in versions:
                r = Row(self, v)
                self.list.addWidget(r)
                self.rows[v.name] = r
        self.changed.emit()
        if USE_RECOVERY:
            self._verify([v for v in versions if v.local])
        if self._pending:
            name, self._pending = self._pending, None
            self.focus(name)

    def _verify(self, versions):
        from engine.recovery import is_verified

        def work(job, vs):
            return [(v.name, is_verified(v.name)) for v in vs]

        def done(res):
            for name, ok in res:
                r = self.rows.get(name)
                if r and not r.job:
                    r.v.verified = ok
                    r.refresh()

        if versions:
            start(work, versions, parent=self, on_done=done)

    def focus(self, name):
        """Called from the USB page when a missing version is clicked."""
        r = self.rows.get(name)
        if not r:
            self._pending = name
            return
        if not r.v.local and r.v.downloadable:
            r.download()
