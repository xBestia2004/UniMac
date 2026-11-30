from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QLabel

from engine.tools import detect_tools

from .. import theme as T
from ..i18n import t
from ..icons import pixmap
from ..widgets import Card, Chip, label, clear_layout
from .base import Page


class ToolsPage(Page):
    def __init__(self):
        super().__init__(t("tools.title"), t("tools.sub"))
        self.list = QVBoxLayout()
        self.list.setSpacing(8)
        self.body_layout.addLayout(self.list)
        self.body_layout.addStretch()

    def on_show(self):
        clear_layout(self.list)
        for tool in detect_tools():
            c = Card()
            lay = QHBoxLayout(c)
            lay.setContentsMargins(16, 12, 16, 12)
            lay.setSpacing(14)
            ic = QLabel()
            ic.setPixmap(pixmap("check" if tool.ok else ("x" if tool.required else "alert"), 20,
                                T.OK if tool.ok else (T.BAD if tool.required else T.WARN)))
            lay.addWidget(ic)
            col = QVBoxLayout()
            col.setSpacing(2)
            name = label(tool.name)
            name.setStyleSheet("font-weight: 700;")
            col.addWidget(name)
            col.addWidget(label(t(tool.purpose), "Muted"))
            lay.addLayout(col, 1)
            if tool.ok:
                p = label(tool.path, "Muted")
                p.setStyleSheet("font-size: 11px;")
                lay.addWidget(p)
            elif tool.hint:
                h = label(tool.hint)
                h.setStyleSheet(f"font-family: monospace; color: {T.ACCENT}; font-size: 12px;")
                h.setTextInteractionFlags(Qt.TextSelectableByMouse)
                lay.addWidget(h)
            lay.addWidget(Chip(t("tools.required") if tool.required else t("tools.optional"),
                               "info" if tool.required else "muted"))
            self.list.addWidget(c)
