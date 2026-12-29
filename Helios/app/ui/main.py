import sys
from pathlib import Path

from PySide6.QtGui import QColor, QLinearGradient, QPainter
from PySide6.QtWidgets import QApplication
from qframelesswindow import FramelessWindow

from Helios.app.ui.core.functionality import FunctionalCore
from Helios.app.ui.setup_terminal import PROFILE, SetupTerminal
from Helios.app.agents.helios import HeliosTerminal


class HeliosWindow(FramelessWindow):
    def __init__(self, profile_path=PROFILE):
        super().__init__()
        self.setWindowTitle("Helios")
        self.titleBar.layout().setSpacing(0)
        self.resize(1440, 900)
        self.setMinimumSize(1000, 600)

        helios = FunctionalCore(
            parent=self,
            name="Helios",
            outer_color="#f2a23a",
            inner_color="#ffd08a",
            accent_color="#c85a18",
            x=self.width() // 2,
            y=self.height() // 2,
            radius=115,
        )

        orion = FunctionalCore(
            parent=self,
            name="Orion",
            outer_color="#8534d6",
            inner_color="#c48aff",
            accent_color="#501398",
            x=self.width() // 2,
            y=self.height() // 2,
            radius=115,
        )

        atlas = FunctionalCore(
            parent=self,
            name="Atlas",
            outer_color="#3af260",
            inner_color="#8affac",
            accent_color="#18c833",
            x=self.width() // 2,
            y=self.height() // 2,
            radius=115,
        )

        forge = FunctionalCore(
            parent=self,
            name="Forge",
            outer_color="#f23a40",
            inner_color="#ff958a",
            accent_color="#c8182c",
            x=self.width() // 2,
            y=self.height() // 2,
            radius=115,
        )

        helios.hide()
        atlas.hide()
        orion.hide()
        forge.hide()

        theme_path = Path(__file__).with_name("HeliosTheme.qss")
        with theme_path.open(encoding="utf-8") as file:
            self.setStyleSheet(file.read())

        self.setup_terminal = SetupTerminal(self, profile_path)

        if not self.setup_terminal.setup_complete:
            self.helios_terminal.hide()
            self.setup_terminal.completed.connect(self.show_helios_terminal)
            self.setup_terminal.start()
            self.titleBar.raise_()

    def paintEvent(self, event):
        super().paintEvent(event)
        if not self.setup_terminal.setup_complete:
            return

        w, h = self.width(), self.height()
        depth = min(w, h) * 0.018
        with QPainter(self) as painter:
            for edge in ((0, 0, depth, 0), (w, 0, w - depth, 0),
                         (0, 0, 0, depth), (0, h, 0, h - depth)):
                fade = QLinearGradient(*edge)
                fade.setColorAt(0, QColor(14, 156, 72, 22))
                fade.setColorAt(0.5, QColor(14, 156, 72, 5))
                fade.setColorAt(1, QColor(14, 156, 72, 0))
                painter.fillRect(event.rect(), fade)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "core"):
            self.core.set_position(self.width() // 2, self.height() // 2)
        if hasattr(self, "setup_terminal"):
            self.setup_terminal.setGeometry(self.rect())
        if hasattr(self, "helios_terminal") and self.helios_terminal.isVisible():
            self.position_helios_terminal()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = HeliosWindow()
    window.show()
    sys.exit(app.exec())
