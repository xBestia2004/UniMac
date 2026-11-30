"""Make a VM disk image: raw/VMDK/VHDX/QCOW2/VDI (recovery) or ISO via hdiutil (macOS)."""
import os

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (QHBoxLayout, QVBoxLayout, QPushButton, QComboBox, QLineEdit,
                               QFileDialog, QProgressBar, QButtonGroup, QLabel)

from engine import catalog
from engine.platform_info import USE_RECOVERY, open_folder
from engine.tools import qemu_img

from .. import theme as T
from ..i18n import t
from ..icons import icon, pixmap
from ..widgets import Card, label
from ..workers import start
from .base import Page

SEG_QSS = f"""
QPushButton {{ background: #232733; border: 1px solid {T.BORDER}; border-radius: 9px;
              padding: 9px 14px; font-weight: 600; color: {T.SUB}; }}
QPushButton:checked {{ color: white; border: 1px solid {T.ACCENT};
              background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #2b3f6b, stop:1 #3b2d66); }}
QPushButton:disabled {{ color: #4d5262; }}
"""


def field(title, widget):
    col = QVBoxLayout()
    col.setSpacing(6)
    col.addWidget(label(title.upper(), "Section"))
    if isinstance(widget, (QHBoxLayout, QVBoxLayout)):
        col.addLayout(widget)
    else:
        col.addWidget(widget)
    return col


class VmPage(Page):
    def __init__(self):
        super().__init__(t("vm.title"), t("vm.sub"))
        card = Card()
        cl = QVBoxLayout(card)
        cl.setContentsMargins(24, 22, 24, 22)
        cl.setSpacing(18)

        self.combo = QComboBox()
        self.combo.setIconSize(QPixmap(28, 28).size())
        self.combo.setMinimumWidth(320)
        cl.addLayout(field(t("vm.version"), self.combo))

        seg = QHBoxLayout()
        seg.setSpacing(8)
        self.group = QButtonGroup(self)
        if USE_RECOVERY:
            from engine.vm_export import FORMATS
            formats = {k: v[0] for k, v in FORMATS.items()}
        else:
            formats = {"iso": "ISO (.iso)"}
        has_qemu = bool(qemu_img())
        for key, text in formats.items():
            b = QPushButton(text)
            b.setCheckable(True)
            b.setStyleSheet(SEG_QSS)
            b.setProperty("fmt", key)
            needs_qemu = USE_RECOVERY and key != "img"
            if needs_qemu and not has_qemu:
                b.setEnabled(False)
                b.setToolTip(t("vm.need_qemu"))
            self.group.addButton(b)
            seg.addWidget(b)
        seg.addStretch()
        self.group.buttons()[0].setChecked(True)
        cl.addLayout(field(t("vm.format"), seg))
        if USE_RECOVERY and not has_qemu:
            cl.addWidget(label("ⓘ  VMDK / VHDX / QCOW2 / VDI " + t("vm.need_qemu"), "Muted"))

        out = QHBoxLayout()
        self.out = QLineEdit(os.path.expanduser("~/Downloads"))
        out.addWidget(self.out, 1)
        choose = QPushButton(t("vm.choose"))
        choose.setIcon(icon("folder"))
        choose.clicked.connect(self._choose)
        out.addWidget(choose)
        cl.addLayout(field(t("vm.output"), out))

        act = QHBoxLayout()
        self.bar = QProgressBar()
        self.bar.setFixedHeight(8)
        self.bar.hide()
        act.addWidget(self.bar, 1)
        self.status = label("", "Muted")
        act.addWidget(self.status, 1)
        self.make = QPushButton(t("vm.make"))
        self.make.setObjectName("Primary")
        self.make.setCursor(Qt.PointingHandCursor)
        self.make.clicked.connect(self._make)
        act.addWidget(self.make)
        cl.addSpacing(4)
        cl.addLayout(act)
        self.body_layout.addWidget(card)

        self.result = Card()
        rl = QHBoxLayout(self.result)
        rl.setContentsMargins(20, 14, 20, 14)
        ic = QLabel()
        ic.setPixmap(pixmap("check", 24, T.OK))
        rl.addWidget(ic)
        self.result_text = label("", wrap=True)
        rl.addWidget(self.result_text, 1)
        self.open_btn = QPushButton(t("dl.folder"))
        self.open_btn.setIcon(icon("folder"))
        rl.addWidget(self.open_btn)
        self.result.hide()
        self.body_layout.addWidget(self.result)
        self.body_layout.addStretch()

    def on_show(self):
        cur = self.combo.currentData()
        self.combo.clear()
        for v in catalog.load_versions():
            if v.local:
                self.combo.addItem(QIcon(v.icon), f"macOS {v.name}  ({v.number})", v)
        if self.combo.count() == 0:
            self.combo.addItem(t("vm.none"))
            self.make.setEnabled(False)
        else:
            self.make.setEnabled(True)
            if cur:
                for i in range(self.combo.count()):
                    if self.combo.itemData(i) and self.combo.itemData(i).name == cur.name:
                        self.combo.setCurrentIndex(i)

    def _choose(self):
        d = QFileDialog.getExistingDirectory(self, t("vm.output"), self.out.text())
        if d:
            self.out.setText(d)

    def _make(self):
        v = self.combo.currentData()
        outdir = self.out.text().strip()
        if not v or not os.path.isdir(outdir):
            self.status.setText(t("vm.output") + "?")
            return
        fmt = self.group.checkedButton().property("fmt")
        self.make.setEnabled(False)
        self.result.hide()
        self.bar.setValue(0)
        self.bar.show()
        self.status.setText("")

        def work(job, v, fmt, outdir):
            if USE_RECOVERY:
                from engine.vm_export import export_recovery
                return export_recovery(v.path, v.name, fmt, outdir,
                                       lambda p: job.progress.emit(p, ""), job.log.emit)
            from engine.build_engine import BuildEngine
            eng = BuildEngine(on_log=job.log.emit)
            steps = {"SPARSEIMAGE_CREATED": 10, "CIM_STARTED": 20, "CIM_FINISHED": 70,
                     "ISO_CONVERT_STARTED": 80, "ISO_CONVERT_FINISHED": 100}
            eng.on_engine_event = lambda ev: job.progress.emit(steps.get(ev.get("event"), 0), ev.get("event", ""))
            return eng.convert_installer_to_iso(v.path, outdir)

        start(work, v, fmt, outdir, parent=self,
              on_progress=lambda p, m: (self.bar.setValue(p), self.status.setText(m or f"{p}%")),
              on_done=self._done, on_failed=self._failed)

    def _done(self, path):
        self.make.setEnabled(True)
        self.bar.hide()
        self.status.setText("")
        self.result_text.setText(t("vm.done", path=path))
        try:
            self.open_btn.clicked.disconnect()
        except (RuntimeError, TypeError):
            pass
        self.open_btn.clicked.connect(lambda: open_folder(os.path.dirname(path)))
        self.result.show()

    def _failed(self, err):
        self.make.setEnabled(True)
        self.bar.hide()
        self.status.setText("⚠ " + err)
        self.status.setStyleSheet(f"color: {T.BAD};")
