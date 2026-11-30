from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget, QVBoxLayout, QScrollArea, QFrame

from ..widgets import label


class Page(QWidget):
    """Title + subtitle on top, scrollable body below."""

    def __init__(self, title, subtitle="", scroll=True):
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        head = QWidget()
        hl = QVBoxLayout(head)
        hl.setContentsMargins(36, 30, 36, 14)
        hl.setSpacing(6)
        self.title = label(title, "PageTitle")
        hl.addWidget(self.title)
        self.subtitle = label(subtitle, "PageSub", wrap=True)
        hl.addWidget(self.subtitle)
        outer.addWidget(head)

        self.body = QWidget()
        self.body_layout = QVBoxLayout(self.body)
        self.body_layout.setContentsMargins(36, 8, 36, 24)
        self.body_layout.setSpacing(14)
        if scroll:
            sa = QScrollArea()
            sa.setWidgetResizable(True)
            sa.setFrameShape(QFrame.NoFrame)
            sa.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            sa.setWidget(self.body)
            outer.addWidget(sa, 1)
        else:
            outer.addWidget(self.body, 1)
        self.outer = outer

    def on_show(self):
        """Called when the page becomes visible."""
