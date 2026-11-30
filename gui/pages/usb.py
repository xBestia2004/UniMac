"""Create the USB drive: pick a drive, pick versions, watch it build."""
import threading
import time

from PySide6.QtCore import Qt, QTimer, Signal, QObject
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QWidget, QHBoxLayout, QVBoxLayout, QPushButton, QStackedWidget,
                               QMessageBox, QPlainTextEdit, QProgressBar, QLabel)

from engine.catalog import load_versions
from engine.platform_info import USE_RECOVERY
from logic_drive import detect_drives

from .. import theme as T
from ..i18n import t
from ..icons import pixmap, icon
from ..widgets import (Card, Chip, VersionTile, DriveCard, CapacityBar, FlowLayout, label,
                       clear_layout, human, shadow)
from ..workers import LOG, start
from .base import Page


def section(text, right=None):
    row = QHBoxLayout()
    row.setContentsMargins(0, 10, 0, 0)
    row.addWidget(label(text.upper(), "Section"))
    row.addStretch()
    if right:
        row.addWidget(right)
    return row


class SelectView(Page):
    build_requested = Signal(dict, list)
    download_requested = Signal(str)

    def __init__(self):
        super().__init__(t("usb.title"), t("usb.sub.recovery" if USE_RECOVERY else "usb.sub.mac"))
        self.drives = []
        self.drive_cards = []
        self.tiles = []
        self.selected_drive = None
        self._drive_job = None

        refresh = QPushButton(t("usb.refresh"))
        refresh.setObjectName("Link")
        refresh.setIcon(icon("refresh", T.ACCENT))
        refresh.clicked.connect(self.refresh_drives)
        self.body_layout.addLayout(section("1  ·  " + t("usb.step.drive"), refresh))
        self.drive_box = QWidget()
        self.drive_flow = FlowLayout(self.drive_box)
        self.body_layout.addWidget(self.drive_box)

        sel_all = QPushButton(t("usb.select_all"))
        sel_all.setObjectName("Link")
        sel_all.clicked.connect(self.select_all_local)
        self.body_layout.addLayout(section("2  ·  " + t("usb.step.versions"), sel_all))
        self.tile_box = QWidget()
        self.tile_flow = FlowLayout(self.tile_box)
        self.body_layout.addWidget(self.tile_box)
        self.body_layout.addStretch()

        # sticky bottom bar
        bar = QWidget()
        bar.setObjectName("BottomBar")
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(36, 14, 36, 14)
        bl.setSpacing(18)
        col = QVBoxLayout()
        col.setSpacing(6)
        self.cap_label = label("", "Muted")
        col.addWidget(self.cap_label)
        self.cap_bar = CapacityBar()
        col.addWidget(self.cap_bar)
        bl.addLayout(col, 1)
        self.create_btn = QPushButton(t("usb.create"))
        self.create_btn.setObjectName("Primary")
        self.create_btn.setCursor(Qt.PointingHandCursor)
        self.create_btn.clicked.connect(self._confirm)
        shadow(self.create_btn, 24, 90, 6)
        bl.addWidget(self.create_btn)
        self.outer.addWidget(bar)

        self.poll = QTimer(self)
        self.poll.setInterval(4000)
        self.poll.timeout.connect(self.refresh_drives)

    # -- data -------------------------------------------------------------
    def on_show(self):
        self.reload_versions()
        self.refresh_drives()
        self.poll.start()

    def on_hide(self):
        self.poll.stop()

    def reload_versions(self):
        selected = {tl.version.name for tl in self.tiles if tl.selected}
        clear_layout(self.tile_flow)
        self.tiles = []
        for v in load_versions():
            if v.local:
                kind, text = "ok", t("ver.ready")
            else:
                kind, text = "muted", t("ver.missing")
            tile = VersionTile(v, text, kind)
            tile.enabled_for_select = v.local
            if not v.local:
                tile.setToolTip(t("dl.get"))
                tile.mouseReleaseEvent = lambda e, n=v.name: self.download_requested.emit(n)
            tile.toggled.connect(self._update_bar)
            if v.name in selected and v.local:
                tile.set_selected(True)
            self.tile_flow.addWidget(tile)
            self.tiles.append(tile)
        self._update_bar()

    def refresh_drives(self):
        if self._drive_job is not None:
            return

        def work(job):
            return detect_drives()

        def done(drives):
            self._drive_job = None
            self._set_drives(drives)

        def failed(_):
            self._drive_job = None

        self._drive_job = start(work, parent=self, on_done=done, on_failed=failed)

    def _set_drives(self, drives):
        if [d["device"] for d in drives] == [d["device"] for d in self.drives] and self.drive_cards:
            return
        self.drives = drives
        keep = self.selected_drive["device"] if self.selected_drive else None
        self.selected_drive = None
        clear_layout(self.drive_flow)
        self.drive_cards = []
        if not drives:
            empty = Card()
            empty.setFixedSize(420, 86)
            el = QHBoxLayout(empty)
            el.setContentsMargins(18, 0, 18, 0)
            ic = QLabel()
            ic.setPixmap(pixmap("usb", 28, T.SUB))
            el.addWidget(ic)
            el.addWidget(label(t("usb.no_drives"), "Muted"), 1)
            self.drive_flow.addWidget(empty)
        for d in drives:
            card = DriveCard(d)
            card.toggled.connect(lambda on, c=card: self._pick_drive(c) if on else None)
            self.drive_flow.addWidget(card)
            self.drive_cards.append(card)
            if d["device"] == keep or len(drives) == 1:
                card.set_selected(True)
        self._update_bar()

    def _pick_drive(self, card):
        self.selected_drive = card.drive
        for c in self.drive_cards:
            if c is not card:
                c.set_selected(False)
        self._update_bar()

    def select_all_local(self):
        for tl in self.tiles:
            if tl.version.local:
                tl.set_selected(True)

    # -- bottom bar -------------------------------------------------------
    def selected_versions(self):
        return [tl.version for tl in self.tiles if tl.selected]

    def _update_bar(self, *_):
        vers = self.selected_versions()
        used = sum(v.usb_bytes for v in vers)
        total = self.selected_drive.get("size_bytes", 0) if self.selected_drive else 0
        self.cap_bar.set_data(total, [(v.name, v.usb_bytes) for v in vers])
        if not self.selected_drive:
            self.cap_label.setText(t("usb.pick_drive"))
        elif not vers:
            self.cap_label.setText(t("usb.pick_versions"))
        elif used > total:
            self.cap_label.setText(f"{t('usb.too_small')}: " + t("usb.capacity", used=human(used), total=human(total)))
        else:
            names = ", ".join(v.name for v in vers)
            self.cap_label.setText(t("usb.capacity", used=human(used), total=human(total)) + f"   ·   {names}")
        self.create_btn.setEnabled(bool(self.selected_drive and vers and used <= total))

    def _confirm(self):
        d = self.selected_drive
        vers = self.selected_versions()
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Warning)
        box.setWindowTitle(t("usb.confirm.title"))
        box.setText(f"<b>{t('usb.confirm.title')}</b>")
        box.setInformativeText(t("usb.confirm.body", drive=d.get("name") or d["device"],
                                 size=human(d.get("size_bytes", 0)),
                                 versions=", ".join(f"macOS {v.name}" for v in vers)))
        ok = box.addButton(t("usb.confirm.ok"), QMessageBox.DestructiveRole)
        ok.setObjectName("Danger")
        box.addButton(t("common.cancel"), QMessageBox.RejectRole)
        box.exec()
        if box.clickedButton() is ok:
            self.build_requested.emit(d, vers)


class Bridge(QObject):
    progress = Signal(str, int)
    log = Signal(str)
    one_done = Signal(str)
    complete = Signal()
    error = Signal(str)


class BuildView(Page):
    back = Signal()

    def __init__(self):
        super().__init__(t("usb.building"), "", scroll=False)
        card = Card()
        cl = QVBoxLayout(card)
        cl.setContentsMargins(26, 22, 26, 22)
        cl.setSpacing(10)
        top = QHBoxLayout()
        self.pct = label("0%")
        self.pct.setStyleSheet("font-size: 44px; font-weight: 800;")
        top.addWidget(self.pct)
        top.addStretch()
        self.elapsed = label("", "Muted")
        top.addWidget(self.elapsed, 0, Qt.AlignBottom)
        self.cancel_btn = QPushButton(t("common.cancel"))
        self.cancel_btn.setIcon(icon("x", T.BAD))
        self.cancel_btn.clicked.connect(self._cancel)
        top.addSpacing(12)
        top.addWidget(self.cancel_btn, 0, Qt.AlignBottom)
        cl.addLayout(top)
        self.msg = label("", "Muted")
        cl.addWidget(self.msg)
        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        self.bar.setFixedHeight(10)
        cl.addWidget(self.bar)
        self.rows_box = QVBoxLayout()
        self.rows_box.setSpacing(8)
        cl.addSpacing(8)
        cl.addLayout(self.rows_box)
        self.body_layout.addWidget(card)

        self.result = Card()
        rl = QHBoxLayout(self.result)
        rl.setContentsMargins(22, 18, 22, 18)
        self.result_icon = QLabel()
        rl.addWidget(self.result_icon)
        rc = QVBoxLayout()
        self.result_title = label("")
        self.result_title.setStyleSheet("font-size: 16px; font-weight: 700;")
        rc.addWidget(self.result_title)
        self.result_text = label("", "Muted", wrap=True)
        rc.addWidget(self.result_text)
        rl.addLayout(rc, 1)
        self.back_btn = QPushButton(t("usb.back"))
        self.back_btn.clicked.connect(self.back.emit)
        rl.addWidget(self.back_btn)
        self.result.hide()
        self.body_layout.addWidget(self.result)

        self.logview = QPlainTextEdit()
        self.logview.setReadOnly(True)
        self.logview.setMaximumBlockCount(400)
        self.body_layout.addWidget(self.logview, 1)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self._shown = 0.0
        self._target = 0.0

    def start(self, drive, versions):
        from engine.build_engine import BuildEngine

        self.title.setText(t("usb.building"))
        self.subtitle.setText(f"{drive.get('name')} · {drive['device']}")
        self.result.hide()
        self.logview.clear()
        self._shown = self._target = 0.0
        self.t0 = time.time()
        clear_layout(self.rows_box)
        self.rows = {}
        for v in versions:
            row = QHBoxLayout()
            art = QLabel()
            pm = QPixmap(v.icon).scaled(56, 56, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            pm.setDevicePixelRatio(2.0)
            art.setPixmap(pm)
            row.addWidget(art)
            row.addWidget(label(f"macOS {v.name}"), 1)
            chip = Chip("…", "muted")
            row.addWidget(chip)
            w = QWidget()
            w.setLayout(row)
            self.rows_box.addWidget(w)
            self.rows[v.name] = chip

        self.bridge = Bridge()
        self.bridge.progress.connect(self._on_progress)
        self.bridge.log.connect(self._on_log)
        self.bridge.one_done.connect(self._on_one_done)
        self.bridge.complete.connect(self._on_complete)
        self.bridge.error.connect(self._on_error)
        b = self.bridge
        engine = BuildEngine(
            installers=[v.as_installer() for v in versions], drive=drive,
            on_progress=lambda m, p: b.progress.emit(m, p),
            on_complete=b.complete.emit, on_error=b.error.emit, on_log=b.log.emit)
        engine.on_installer_done = b.one_done.emit
        self.engine = engine
        self.cancel_btn.setEnabled(True)
        self.cancel_btn.show()
        threading.Thread(target=engine.run, daemon=True).start()
        self.timer.start(30)

    def _tick(self):
        self._shown += (self._target - self._shown) * 0.12
        self.bar.setValue(int(self._shown * 10))
        self.pct.setText(f"{int(round(self._shown))}%")
        s = int(time.time() - self.t0)
        self.elapsed.setText(t("usb.elapsed", t=f"{s // 60}:{s % 60:02d}"))

    def _on_progress(self, msg, pct):
        self._target = max(self._target, float(pct))
        self.msg.setText(msg)
        for name, chip in self.rows.items():
            if name in msg and chip.text() == "…":
                chip.set("●", "info")

    def _on_log(self, line):
        self.logview.appendPlainText(line)
        LOG.line.emit(line)

    def _on_one_done(self, name):
        key = name.replace("Install macOS ", "")
        if key in self.rows:
            self.rows[key].set("✓", "ok")

    def _cancel(self):
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Question)
        box.setWindowTitle(t("usb.cancel.q"))
        box.setText(f"<b>{t('usb.cancel.q')}</b>")
        box.setInformativeText(t("usb.cancel.body"))
        stop = box.addButton(t("common.cancel"), QMessageBox.DestructiveRole)
        box.addButton(t("usb.back"), QMessageBox.RejectRole)
        box.exec()
        if box.clickedButton() is stop:
            self.engine.cancel()
            self.cancel_btn.setEnabled(False)
            self.msg.setText(t("common.cancelling"))

    def _finish(self, ok, title, text):
        self.timer.stop()
        self.cancel_btn.hide()
        if ok:
            self._shown = self._target = 100
            self._tick()
        self.title.setText(title)
        self.result_icon.setPixmap(pixmap("check" if ok else "alert", 34, T.OK if ok else T.BAD))
        self.result_title.setText(title)
        self.result_text.setText(text)
        self.result.show()

    def _on_complete(self):
        for chip in self.rows.values():
            chip.set("✓", "ok")
        self._finish(True, t("usb.done"), t("usb.done.hint"))

    def _on_error(self, msg):
        if self.engine.cancel_event.is_set():
            self._finish(False, t("usb.cancelled"), t("usb.cancelled.hint"))
        else:
            self._finish(False, t("usb.failed"), msg)


class UsbPage(QStackedWidget):
    download_requested = Signal(str)

    def __init__(self):
        super().__init__()
        self.select = SelectView()
        self.build = BuildView()
        self.addWidget(self.select)
        self.addWidget(self.build)
        self.select.build_requested.connect(self._build)
        self.select.download_requested.connect(self.download_requested)
        self.build.back.connect(self._back)

    def on_show(self):
        if self.currentWidget() is self.select:
            self.select.on_show()

    def on_hide(self):
        self.select.on_hide()

    def _build(self, drive, versions):
        self.select.on_hide()
        self.setCurrentWidget(self.build)
        self.build.start(drive, versions)

    def _back(self):
        self.setCurrentWidget(self.select)
        self.select._set_drives([])  # force a fresh drive list
        self.select.drives = []
        self.select.on_show()
