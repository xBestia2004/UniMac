from PySide6.QtWidgets import QHBoxLayout, QPushButton, QPlainTextEdit, QApplication

from ..i18n import t
from ..workers import LOG
from .base import Page


class LogPage(Page):
    def __init__(self):
        super().__init__(t("log.title"), "", scroll=False)
        self.view = QPlainTextEdit()
        self.view.setReadOnly(True)
        self.view.setMaximumBlockCount(5000)
        self.body_layout.addWidget(self.view, 1)
        row = QHBoxLayout()
        row.addStretch()
        copy = QPushButton(t("log.copy"))
        copy.clicked.connect(lambda: QApplication.clipboard().setText(self.view.toPlainText()))
        row.addWidget(copy)
        clear = QPushButton(t("log.clear"))
        clear.clicked.connect(self.view.clear)
        row.addWidget(clear)
        self.body_layout.addLayout(row)
        LOG.line.connect(self.view.appendPlainText)
