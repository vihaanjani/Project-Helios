import sys

from PySide6.QtWidgets import QApplication
from qframelesswindow import FramelessWindow


class HeliosWindow(FramelessWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Helios")
        self.titleBar.layout().setSpacing(0)
        self.resize(1440, 900)
        self.setMinimumSize(1000, 600)

        with open("Helios/app/ui/HeliosTheme.qss", "r") as file:
            self.setStyleSheet(file.read())


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = HeliosWindow()
    window.show()
    sys.exit(app.exec())
