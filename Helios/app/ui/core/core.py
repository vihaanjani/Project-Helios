"""Scalable, animated agent avatar."""

from math import ceil, isfinite

from PySide6.QtCore import QElapsedTimer, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QColor, QConicalGradient, QFont, QPainter, QPainterPath, QPen, QRadialGradient,
)
from PySide6.QtWidgets import QWidget


def tint(color, alpha):
    result = QColor(color)
    result.setAlpha(alpha)
    return result


def circle(radius):
    return QRectF(-radius, -radius, radius * 2, radius * 2)


def arc(painter, radius, start, span, color, width=1):
    pen = QPen(color, width)
    pen.setCapStyle(Qt.FlatCap)
    painter.setPen(pen)
    painter.drawArc(circle(radius), round(start * 16), round(span * 16))


class Core(QWidget):
    """Position the main ring by its center and radius in parent coordinates."""

    RIM_RADIUS = 153
    HALO_RADIUS = 180

    def __init__(self, name, outer_color, inner_color, accent_color, x, y, radius, parent=None):
        super().__init__(parent)
        self.set_colors(outer_color, inner_color, accent_color)
        self.set_name(name)
        self.center_x, self.center_y = int(x), int(y)
        self.set_radius(radius)
        self.clock = QElapsedTimer()
        self.clock.start()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)

    def showEvent(self, event):
        super().showEvent(event)
        self.timer.start(33)

    def hideEvent(self, event):
        self.timer.stop()
        super().hideEvent(event)

    def set_position(self, x, y):
        """Move the center relative to the parent's upper-left corner."""
        self.center_x, self.center_y = int(x), int(y)
        self.move(self.center_x - self.width() // 2, self.center_y - self.height() // 2)

    def set_radius(self, radius):
        """Resize around the current center, reserving extra space for the glow."""
        radius = float(radius)
        if not isfinite(radius) or radius <= 0:
            raise ValueError("Core radius must be positive and finite")
        self.radius = radius
        side = 2 * ceil(radius * self.HALO_RADIUS / self.RIM_RADIUS)
        self.setFixedSize(side, side)
        self.set_position(self.center_x, self.center_y)
        self.update()

    def set_name(self, name):
        self.name = str(name)
        font = QFont(["Agency FB", "Bahnschrift", "Arial"])
        font.setBold(True)
        font.setPixelSize(40)
        font.setLetterSpacing(QFont.AbsoluteSpacing, 6)
        self.label = QPainterPath()
        self.label.addText(QPointF(), font, self.name.upper())
        bounds = self.label.boundingRect()
        self.label.translate(-bounds.center())
        self.label_scale = min(1.15, 142 / max(1, bounds.width()))
        self.update()

    def set_colors(self, outer_color=None, inner_color=None, accent_color=None):
        if outer_color is not None:
            self.outer_color = QColor(outer_color)
        if inner_color is not None:
            self.inner_color = QColor(inner_color)
        if accent_color is not None:
            self.accent_color = QColor(accent_color)
        self.update()

    def paintEvent(self, event):
        del event
        with QPainter(self) as p:
            p.setRenderHint(QPainter.Antialiasing)
            p.translate(self.width() / 2, self.height() / 2)
            scale = self.radius / self.RIM_RADIUS
            p.scale(scale, scale)
            angle = (self.clock.elapsed() * 0.006) % 360
            self._draw_light(p)
            self._draw_rim(p, angle)
            self._draw_band(p, angle)
            if getattr(self, "show_name", True):
                p.scale(self.label_scale, self.label_scale * .57)
                p.fillPath(self.label, self.inner_color)

    def _draw_light(self, p):
        glow = QRadialGradient(0, 0, self.HALO_RADIUS)
        for stop, alpha in ((0, 4), (.42, 12), (.48, 72), (.55, 20),
                            (.65, 65), (.76, 12), (.85, 45), (1, 0)):
            glow.setColorAt(stop, tint(self.accent_color, alpha))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#04080f"))
        p.drawEllipse(circle(self.RIM_RADIUS))
        p.fillRect(circle(self.HALO_RADIUS), glow)
        p.setBrush(Qt.NoBrush)

    def _draw_rim(self, p, angle):
        gold = self.outer_color
        arc(p, self.RIM_RADIUS, 0, 360, tint(gold, 100))
        for start, span in ((5, 36), (44, 82), (130, 15), (151, 99), (258, 40), (302, 55)):
            arc(p, self.RIM_RADIUS, start, span, gold, 2)
            arc(p, 150, start, 13, gold, 4)
        for start in range(0, 360, 90):
            arc(p, 157, start - 4, 8, tint(gold, 130))
            arc(p, 157, start - .5, 1, self.inner_color, 5)
            arc(p, 128, start - angle, 38, tint(gold, 150))
            arc(p, 128, start - angle, 5, self.inner_color, 2)

        minor = QPen(tint(gold, 110), .9)
        major = QPen(gold, 1.4)
        p.save()
        p.rotate(angle)
        for i in range(120):
            p.setPen(minor if i % 5 else major)
            p.drawLine(0, -143, 0, -138 if i % 5 else -131)
            p.rotate(3)
        p.restore()

    def _draw_band(self, p, angle):
        gold, light, ember = self.outer_color, self.inner_color, self.accent_color
        start = angle - 35
        band = QConicalGradient(0, 0, start)
        for stop, color in ((0, ember), (.18, gold), (.36, light),
                            (.54, gold), (.82, tint(ember, 60)), (1, ember)):
            band.setColorAt(stop, color)
        for offset in range(0, 288, 3):
            arc(p, 113, start + offset, 2.8, band, 16)
        arc(p, 120, start, 288, tint(light, 150))
        arc(p, 106, start, 288, tint(ember, 150), 3)
        arc(p, 100, 0, 360, tint(gold, 90))
        arc(p, 96, 138 - angle, 64, ember, 3)
        for width, alpha in ((12, 20), (6, 50), (2, 255)):
            arc(p, 86, 62 - angle, 198, tint(light, alpha), width)
        arc(p, 86, 280 - angle, 54, gold, 2)
        arc(p, 81, 0, 360, tint(gold, 110))



