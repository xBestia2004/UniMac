"""Reusable widgets: cards, version tiles, drive cards, capacity bar, flow layout."""
from PySide6.QtCore import Qt, QRect, QSize, QPoint, Signal, QRectF, QPropertyAnimation, QEasingCurve, Property
from PySide6.QtGui import QPainter, QColor, QPixmap, QLinearGradient, QPainterPath, QFont
from PySide6.QtWidgets import (QFrame, QLabel, QVBoxLayout, QHBoxLayout, QWidget, QLayout,
                               QSizePolicy, QGraphicsDropShadowEffect)

from . import theme as T
from .icons import pixmap


def human(n):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1000 or unit == "TB":
            return f"{n:.0f} {unit}" if unit in ("B", "KB", "MB") else f"{n:.1f} {unit}"
        n /= 1000


def label(text="", obj=None, wrap=False):
    lb = QLabel(text)
    if obj:
        lb.setObjectName(obj)
    lb.setWordWrap(wrap)
    return lb


class Card(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("Card")


def shadow(w, blur=28, alpha=110, dy=8):
    eff = QGraphicsDropShadowEffect(w)
    eff.setBlurRadius(blur)
    eff.setOffset(0, dy)
    eff.setColor(QColor(0, 0, 0, alpha))
    w.setGraphicsEffect(eff)


class Chip(QLabel):
    COLORS = {"ok": T.OK, "warn": T.WARN, "bad": T.BAD, "info": T.ACCENT, "muted": T.SUB}

    def __init__(self, text="", kind="muted"):
        super().__init__(text)
        self.set(text, kind)

    def set(self, text, kind="muted"):
        c = QColor(self.COLORS[kind])
        self.setText(text)
        self.setStyleSheet(
            f"color: {c.name()}; background: rgba({c.red()},{c.green()},{c.blue()},28);"
            "border-radius: 8px; padding: 2px 8px; font-size: 11px; font-weight: 600;")


# ---------------------------------------------------------------------------
# Selectable card base: draws its own rounded background + accent ring
# ---------------------------------------------------------------------------
class SelectableCard(QWidget):
    toggled = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.selected = False
        self.hover = False
        self.enabled_for_select = True
        self._glow = 0.0
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_Hover, True)
        self._anim = QPropertyAnimation(self, b"glow", self)
        self._anim.setDuration(180)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)

    def _get_glow(self):
        return self._glow

    def _set_glow(self, v):
        self._glow = v
        self.update()

    glow = Property(float, _get_glow, _set_glow)

    def set_selected(self, on):
        if on == self.selected:
            return
        self.selected = on
        self._anim.stop()
        self._anim.setStartValue(self._glow)
        self._anim.setEndValue(1.0 if on else 0.0)
        self._anim.start()
        self.toggled.emit(on)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.enabled_for_select and self.rect().contains(e.position().toPoint()):
            self.clicked()

    def clicked(self):
        self.set_selected(not self.selected)

    def enterEvent(self, e):
        self.hover = True
        self.update()

    def leaveEvent(self, e):
        self.hover = False
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1.5, 1.5, -1.5, -1.5)
        path = QPainterPath()
        path.addRoundedRect(r, 14, 14)
        bg = QColor(T.CARD_HOVER if (self.hover and self.enabled_for_select) else T.CARD)
        if self._glow > 0:
            tint = QColor(T.ACCENT)
            bg = QColor(
                int(bg.red() + (tint.red() - bg.red()) * 0.10 * self._glow),
                int(bg.green() + (tint.green() - bg.green()) * 0.10 * self._glow),
                int(bg.blue() + (tint.blue() - bg.blue()) * 0.10 * self._glow))
        p.fillPath(path, bg)
        if self._glow > 0:
            g = QLinearGradient(r.topLeft(), r.bottomRight())
            a1, a2 = QColor(T.ACCENT), QColor(T.ACCENT2)
            a1.setAlphaF(self._glow)
            a2.setAlphaF(self._glow)
            g.setColorAt(0, a1)
            g.setColorAt(1, a2)
            pen = p.pen()
            pen.setBrush(g)
            pen.setWidthF(2.0)
            p.setPen(pen)
        else:
            p.setPen(QColor(T.BORDER))
        p.drawPath(path)
        if self._glow > 0.05:
            # check badge, top-right
            c = QRectF(r.right() - 30, r.top() + 10, 20, 20)
            p.setPen(Qt.NoPen)
            col = QColor(T.ACCENT)
            col.setAlphaF(self._glow)
            p.setBrush(col)
            p.drawEllipse(c)
            p.drawPixmap(c.adjusted(3, 3, -3, -3).toRect(), pixmap("check", 14, "#ffffff"))
        p.end()


class VersionTile(SelectableCard):
    W, H = 168, 178

    def __init__(self, version, status_text, status_kind, parent=None):
        super().__init__(parent)
        self.version = version
        self.setFixedSize(self.W, self.H)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 16, 14, 14)
        lay.setSpacing(4)
        art = QLabel()
        art.setAlignment(Qt.AlignCenter)
        pm = QPixmap(version.icon)
        if not pm.isNull():
            pm = pm.scaled(128, 128, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            pm.setDevicePixelRatio(2.0)
        art.setPixmap(pm)
        art.setFixedHeight(68)
        lay.addWidget(art)
        lay.addSpacing(6)
        name = label(f"macOS {version.name}")
        name.setStyleSheet("font-weight: 700; font-size: 14px;")
        name.setAlignment(Qt.AlignCenter)
        lay.addWidget(name)
        sub = label(f"{version.number}  ·  {version.year}", "Muted")
        sub.setAlignment(Qt.AlignCenter)
        lay.addWidget(sub)
        lay.addStretch()
        row = QHBoxLayout()
        row.addStretch()
        self.chip = Chip(status_text, status_kind)
        row.addWidget(self.chip)
        row.addStretch()
        lay.addLayout(row)
        self.setToolTip(version.path or "")


class DriveCard(SelectableCard):
    def __init__(self, drive, parent=None):
        super().__init__(parent)
        self.drive = drive
        self.setFixedSize(250, 86)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(16, 12, 36, 12)
        lay.setSpacing(12)
        ic = QLabel()
        ic.setPixmap(pixmap("drive", 30, T.ACCENT))
        lay.addWidget(ic)
        col = QVBoxLayout()
        col.setSpacing(2)
        name = label(drive.get("name") or drive["device"])
        name.setStyleSheet("font-weight: 700;")
        col.addWidget(name)
        col.addWidget(label(f"{human(drive.get('size_bytes', 0))}  ·  {drive.get('type', '')}", "Muted"))
        dev = label(drive["device"] + (f"  ·  {drive['mount_point']}" if drive.get("mount_point") else ""), "Muted")
        dev.setStyleSheet("font-size: 11px;")
        col.addWidget(dev)
        lay.addLayout(col, 1)

    def clicked(self):
        self.set_selected(True)  # radio behaviour; page clears the others


class CapacityBar(QWidget):
    """Segmented bar: each selected version is a coloured segment of the drive."""
    PALETTE = ["#4f8cff", "#7a7cff", "#9b6bff", "#c26bff", "#ff6bd5",
               "#ff7a7a", "#ffa94d", "#ffd43b", "#69db7c", "#38d9a9"]

    def __init__(self):
        super().__init__()
        self.total = 0
        self.segments = []
        self.setFixedHeight(12)
        self.setMinimumWidth(200)

    def set_data(self, total, segments):
        self.total, self.segments = total, segments
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect())
        bg = QPainterPath()
        bg.addRoundedRect(r, 6, 6)
        p.fillPath(bg, QColor("#232733"))
        p.setClipPath(bg)
        if not self.total:
            p.end()
            return
        used = sum(s for _, s in self.segments)
        over = used > self.total
        x = 0.0
        scale = r.width() / max(self.total, used, 1)
        for i, (_, size) in enumerate(self.segments):
            w = size * scale
            col = QColor(T.BAD if over else self.PALETTE[i % len(self.PALETTE)])
            p.fillRect(QRectF(x, 0, max(w - 2, 1), r.height()), col)
            x += w
        p.end()


def app_logo(size=40):
    """UniMac mark: blue→violet squircle with a white USB glyph."""
    dpr = 2.0
    pm = QPixmap(int(size * dpr), int(size * dpr))
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(dpr, dpr)
    r = QRectF(0, 0, size, size)
    g = QLinearGradient(r.topLeft(), r.bottomRight())
    g.setColorAt(0, QColor(T.ACCENT))
    g.setColorAt(1, QColor(T.ACCENT2))
    path = QPainterPath()
    path.addRoundedRect(r, size * 0.28, size * 0.28)
    p.fillPath(path, g)
    glyph = pixmap("usb", int(size * 0.62), "#ffffff", dpr)
    off = (size - size * 0.62) / 2
    p.drawPixmap(QRectF(off, off, size * 0.62, size * 0.62).toRect(), glyph)
    p.end()
    pm.setDevicePixelRatio(dpr)
    return pm


class FlowLayout(QLayout):
    """Wrapping layout for tiles (adapted from the Qt example)."""

    def __init__(self, parent=None, spacing=14):
        super().__init__(parent)
        self.items = []
        self.setSpacing(spacing)
        self.setContentsMargins(0, 0, 0, 0)

    def addItem(self, item):
        self.items.append(item)

    def count(self):
        return len(self.items)

    def itemAt(self, i):
        return self.items[i] if 0 <= i < len(self.items) else None

    def takeAt(self, i):
        return self.items.pop(i) if 0 <= i < len(self.items) else None

    def expandingDirections(self):
        return Qt.Orientations(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, w):
        return self._do(QRect(0, 0, w, 0), True)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._do(rect, False)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        s = QSize()
        for it in self.items:
            s = s.expandedTo(it.minimumSize())
        return s

    def _do(self, rect, test):
        x, y, line_h = rect.x(), rect.y(), 0
        sp = self.spacing()
        for it in self.items:
            w = it.sizeHint()
            if x + w.width() > rect.right() + 1 and line_h > 0:
                x = rect.x()
                y += line_h + sp
                line_h = 0
            if not test:
                it.setGeometry(QRect(QPoint(x, y), w))
            x += w.width() + sp
            line_h = max(line_h, w.height())
        return y + line_h - rect.y()


def clear_layout(lay):
    while lay.count():
        it = lay.takeAt(0)
        w = it.widget()
        if w:
            w.deleteLater()


def expanding():
    w = QWidget()
    w.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
    return w
