import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication
from qframelesswindow import FramelessWindow

from Helios.app.ui.core.functionality import FunctionalCore


class HeliosWindow(FramelessWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Helios")
        self.titleBar.layout().setSpacing(0)
        self.resize(1440, 900)
        self.setMinimumSize(1000, 600)

        self.core = FunctionalCore(
            parent=self,
            name="helios",
            outer_color="#f2a23a",
            inner_color="#ffd08a",
            accent_color="#c85a18",
            x=self.width() // 2,
            y=self.height() // 2,
            radius=115,
        )

        theme_path = Path(__file__).with_name("HeliosTheme.qss")
        with theme_path.open(encoding="utf-8") as file:
            self.setStyleSheet(file.read())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "core"):
            self.core.set_position(self.width() // 2, self.height() // 2)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = HeliosWindow()
    window.show()
    sys.exit(app.exec())
