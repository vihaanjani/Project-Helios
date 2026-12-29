import sys
from math import sin
from pathlib import Path

from PySide6.QtCore import QPointF, QTimer
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap, QPolygonF, QRadialGradient
from PySide6.QtWidgets import QApplication
from qframelesswindow import FramelessWindow

from Helios.app.agents.helios import HeliosTerminal
from Helios.app.ui.core.core import tint
from Helios.app.ui.core.functionality import FunctionalCore
from Helios.app.ui.setup_terminal import PROFILE, SetupTerminal


class HeliosWindow(FramelessWindow):
    def __init__(self, profile_path=PROFILE):
        super().__init__()
        self.setWindowTitle("Helios")
        self.titleBar.layout().setSpacing(0)
        self.resize(1440, 900)
        self.setMinimumSize(1000, 600)

        self.workspace = False
        self.backdrop = None
        self.avatar_visible = False
        self.cores = {}
        for name, outer, inner, accent in (
            ("Helios", "#f2a23a", "#ffd08a", "#c85a18"),
            ("Orion", "#8534d6", "#c48aff", "#501398"),
            ("Atlas", "#3af260", "#8affac", "#18c833"),
            ("Forge", "#f23a40", "#ff958a", "#c8182c"),
        ):
            core = FunctionalCore(name, outer, inner, accent, 0, 0, 115, parent=self)
            core.hide()
            self.cores[name] = core
        self.active_core = self.cores["Helios"]

        theme_path = Path(__file__).with_name("HeliosTheme.qss")
        with theme_path.open(encoding="utf-8") as file:
            self.setStyleSheet(file.read())

        self.setup_terminal = SetupTerminal(self, profile_path)
        self.helios_terminal = HeliosTerminal(self)
        self.helios_terminal.expand_requested.connect(self.toggle_terminal)
        self.helios_terminal.hide()

        if self.setup_terminal.setup_complete:
            self.show_helios_terminal()
        else:
            self.setup_terminal.completed.connect(self.show_helios_terminal)
            self.setup_terminal.start()
            self.titleBar.raise_()

    def show_helios_terminal(self):
        self.workspace = True
        data = self.setup_terminal.data
        self.helios_terminal.set_identity(data.get("USER_ID") or "user",
                                          data.get("machine_name") or "localhost")
        self.layout_workspace()
        self.helios_terminal.show()
        self.titleBar.raise_()
        QTimer.singleShot(0, self.helios_terminal.input.setFocus)

    def show_avatar(self, name="Helios"):
        """Display an avatar below the terminal when requested by the app."""
        if not self.workspace:
            return
        self.active_core = core = self.cores[name]
        self.avatar_visible = True
        self.helios_terminal.set_expanded(False)
        self.helios_terminal.set_theme(core.name, core.outer_color.name(), core.inner_color.name())
        self.layout_workspace()

    def toggle_terminal(self):
        self.helios_terminal.set_expanded(not self.helios_terminal.expanded)
        self.layout_workspace()
        self.helios_terminal.input.setFocus()

    def layout_workspace(self):
        if not self.workspace:
            return
        w, h = self.width(), self.height()
        margin = max(18, min(36, h // 32))
        top = self.titleBar.height() + margin // 2
        height = h - top - margin
        width = max(400, round(w * .35))
        left = w - width - margin
        expanded = self.helios_terminal.expanded
        panel_height = height if expanded else round(height * .60)
        self.helios_terminal.setGeometry(left, top, width, panel_height)
        for core in self.cores.values():
            visible = self.avatar_visible and core is self.active_core and not expanded
            if visible:
                space = height - panel_height
                core.set_radius(min(145, round(min(space, width) * .37)))
                core.set_position(left + width // 2, top + panel_height + space // 2)
            core.setVisible(visible)
        self.backdrop = None
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if not self.workspace:
            return
        scale = self.devicePixelRatioF()
        if self.backdrop is None or self.backdrop.devicePixelRatio() != scale:
            self.backdrop = QPixmap(self.size() * scale)
            self.backdrop.setDevicePixelRatio(scale)
            self.backdrop.fill(QColor("#060a0e"))
            with QPainter(self.backdrop) as p:
                self.draw_workspace(p)
        with QPainter(self) as p:
            p.drawPixmap(0, 0, self.backdrop)

    def draw_workspace(self, p):
        w, h = self.width(), self.height()
        accent = self.active_core.outer_color
        for x, y, color in [(0, h, "#126f5a"), (w, 0, accent)]:
            light = QRadialGradient(x, y, min(w * .65, h))
            light.setColorAt(0, tint(color, 28))
            light.setColorAt(1, tint(color, 0))
            p.fillRect(self.rect(), light)
        p.setPen(QColor(119, 211, 186, 27))
        for x in range(12, w, 24):
            for y in range(12, h, 24):
                p.drawPoint(x, y)

        # Keep the contour lines at the foot of the workspace.
        p.setRenderHint(QPainter.Antialiasing)
        for layer in range(22):
            z = layer / 21
            p.setPen(QPen(tint("#50cc9a", round(36 - 26*z)), .8))
            path = QPolygonF()
            for x in range(-6, w + 7, 6):
                u = x/w
                wave = sin(7*u + z*2.6) + .55*sin(13*u - z)
                path.append(QPointF(x, h * (.95 + .07*z - .045*wave)))
            p.drawPolyline(path)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "setup_terminal"):
            self.setup_terminal.setGeometry(self.rect())
            self.layout_workspace()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = HeliosWindow()
    window.show()
    sys.exit(app.exec())
