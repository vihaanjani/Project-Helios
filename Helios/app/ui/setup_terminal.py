"""First-run profile setup."""

import json
import random
import socket
import string
from datetime import datetime, timezone
from pathlib import Path

from PySide6.QtCore import QEvent, QElapsedTimer, QPoint, QRect, QIODevice, QSaveFile, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPixmap, QLinearGradient, QPainterPath, QPen, QTextCursor, QTextCharFormat
from PySide6.QtWidgets import QPushButton, QFrame, QLineEdit, QPlainTextEdit


APP_DIR = Path(__file__).resolve().parents[1]
PROFILE = APP_DIR.parent / "data" / "user" / "data.json"
FIELDS = ("USER_NAME", "USER_EMAIL", "USER_ID", "USER_KEY")


def is_shortcut(event):
    modifiers = event.modifiers()
    # Allow AltGr characters such as @ on international keyboards.
    altgr = modifiers & Qt.ControlModifier and modifiers & Qt.AltModifier
    if altgr and event.text() and event.text().isprintable():
        return False
    if modifiers & Qt.ShiftModifier and event.key() in (Qt.Key_Insert, Qt.Key_Delete):
        return True
    return bool(modifiers & (Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier))


def save_profile(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, indent=4, ensure_ascii=False).encode("utf-8")
    file = QSaveFile(str(path))
    if not file.open(QIODevice.WriteOnly):
        raise OSError(file.errorString())
    if file.write(payload) != len(payload) or not file.commit():
        raise OSError(file.errorString())


class CommandLine(QLineEdit):
    def __init__(self, parent):
        super().__init__(parent)
        self.blink = QTimer(self)
        self.blink.setInterval(530)
        self.blink.timeout.connect(self.toggle_cursor)
        self.cursorPositionChanged.connect(self.reset_cursor)
        self.block_visible = True

    def reset_cursor(self):
        self.block_visible = True
        if self.hasFocus():
            self.blink.start()
        self.update()

    def toggle_cursor(self):
        self.block_visible = not self.block_visible
        self.update()

    def focusInEvent(self, event):
        super().focusInEvent(event)
        self.reset_cursor()

    def focusOutEvent(self, event):
        self.blink.stop()
        super().focusOutEvent(event)

    def paintEvent(self, event):
        super().paintEvent(event)
        # Keep Qt's insertion caret when editing inside an answer.
        if not self.hasFocus() or self.hasSelectedText() or self.inputMethodQuery(Qt.ImTextAfterCursor):
            return
        x = self.cursorRect().center().x()
        width = self.fontMetrics().horizontalAdvance("M")
        with QPainter(self) as painter:
            painter.fillRect(x, 0, width, self.height(), self.palette().base())
            if self.block_visible:
                painter.fillRect(x, 2, width - 1, self.height() - 4, QColor("#39b967"))

    def keyPressEvent(self, event):
        if is_shortcut(event):
            event.accept()
            return
        if event.key() in (Qt.Key_Return, Qt.Key_Enter):
            event.accept()
            if not event.isAutoRepeat():
                self.returnPressed.emit()
            return
        super().keyPressEvent(event)


class Console(QPlainTextEdit):
    """Append-only transcript with one editable line at the final prompt."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setReadOnly(True)
        self.document().setDocumentMargin(22)
        self.entry = CommandLine(self.viewport())
        self.entry.setMaxLength(254)
        self.entry.hide()
        self.updateRequest.connect(self.position_entry)
        self.entry.cursorPositionChanged.connect(self.ensureCursorVisible)

    def write(self, text, color="#39b967"):
        cursor = self.textCursor()
        cursor.movePosition(QTextCursor.End)
        style = QTextCharFormat()
        style.setForeground(QColor(color))
        cursor.insertText(text, style)
        self.setTextCursor(cursor)
        self.ensureCursorVisible()
        self.position_entry()

    def position_entry(self):
        cursor = QTextCursor(self.document())
        cursor.movePosition(QTextCursor.End)
        rect = self.cursorRect(cursor)
        self.entry.setGeometry(rect.x() - 2, rect.y(), self.viewport().width() - rect.x(), rect.height())

    def mouseReleaseEvent(self, event):
        super().mouseReleaseEvent(event)
        if not self.textCursor().hasSelection() and self.entry.isVisible():
            self.moveCursor(QTextCursor.End)
            self.entry.setFocus()

    def keyPressEvent(self, event):
        if is_shortcut(event):
            event.accept()
            return
        typing = event.text() and event.text().isprintable()
        if self.entry.isVisible() and (typing or event.key() in (Qt.Key_Return, Qt.Key_Enter)):
            self.moveCursor(QTextCursor.End)
            self.entry.setFocus()
            self.entry.keyPressEvent(event)
            return
        super().keyPressEvent(event)


class SetupTerminal(QFrame):
    completed = Signal()
    title = "Project Helios User Setup Terminal"
    command = r".\SETUP.EXE"

    def __init__(self, parent, path=PROFILE):
        super().__init__(parent)
        self.hide()
        self.path = Path(path)
        self.setup_complete = False
        self.data = {}
        self.matrix_characters = string.ascii_letters + string.digits + string.punctuation
        self.highlighted_word = "enter"
        self.matrix_columns = []
        self.background_timer = QTimer(self)
        self.background_timer.setTimerType(Qt.PreciseTimer)
        self.background_timer.timeout.connect(self.update)
        self.clock = QElapsedTimer()
        self.clock.start()
        self.in_prompt = False
        self.setFocusPolicy(Qt.StrongFocus)
        self.seed = random.getrandbits(32)
        self.title_path = QPainterPath()
        self.enter_key = QPushButton("Press Enter To Begin User Setup", self)
        self.enter_key.setFlat(True)
        self.enter_key.setFocusPolicy(Qt.NoFocus)
        self.enter_key.setCursor(Qt.PointingHandCursor)
        self.enter_key.setFixedHeight(36)
        self.enter_key.clicked.connect(self.open_prompt)

        self.panel = Console(self)
        self.panel.setAttribute(Qt.WA_OpaquePaintEvent)
        self.panel.hide()
        self.entry = self.panel.entry
        self.entry.returnPressed.connect(self.submit)
        self.setStyleSheet("""
            QPlainTextEdit, QLineEdit {
                background: #020f08; color: #39b967; border: none;
                font: 18px "OCR A Extended", "Cascadia Mono", "Consolas", monospace; padding: 0;
                selection-background-color: #39b967; selection-color: black;
            }
            QPlainTextEdit { border: 1px solid #195b32; }
            QPushButton { border: none; background: transparent;
                color: #39b967; font: 17px "OCR A Extended", "Cascadia Mono", "Consolas", monospace; }
            QScrollBar:vertical { width: 6px; background: #020f08; }
            QScrollBar::handle:vertical { background: #24573e; min-height: 25px; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        """)
        self.field = None
        self.command_index = 0
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.type_command)

        if self.path.exists():
            try:
                self.data = json.loads(self.path.read_text(encoding="utf-8"))
                if not isinstance(self.data, dict):
                    raise ValueError("Expected a JSON object")
                # Older profiles used the presence of all four fields.
                filled = all(self.data.get(field) for field in FIELDS)
                self.setup_complete = self.data.get("setup_complete", filled) is True
                if filled and not self.setup_complete:
                    self.data = {"setup_complete": False}
            except (OSError, ValueError) as exc:
                self.panel.write(f"Cannot Open {self.path.name} — {exc}")

    def start(self):
        if self.setup_complete:
            return
        self.setGeometry(self.parentWidget().rect())
        self.show()
        self.raise_()
        self.parentWidget().installEventFilter(self)
        self.setFocus()
        self.place_console()
        self.create_matrix_columns()
        self.background_timer.start(16)
        if self.path.exists():
            QTimer.singleShot(0, self.open_prompt)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.background_timer.isActive():
            self.create_matrix_columns()
        self.place_console()

    def place_console(self):
        if not self.in_prompt:
            self.layout_title()
        inset = max(36, round(min(self.width(), self.height()) * 0.06))
        frame = self.rect().adjusted(inset, inset, -inset, -inset)
        size = 16 if frame.width() < 840 else 18
        if self.panel.font().pixelSize() != size:
            self.panel.setStyleSheet(f"QPlainTextEdit, QLineEdit {{ font-size: {size}px; }}")
        self.panel.setGeometry(frame)
        self.enter_key.setFixedWidth(self.enter_key.sizeHint().width() + 32)
        self.enter_key.move((self.width() - self.enter_key.width()) // 2, self.height() - 86)

    def eventFilter(self, obj, event):
        if (obj is self.parentWidget() and event.type() == QEvent.KeyPress
                and event.key() in (Qt.Key_Return, Qt.Key_Enter)
                and self.isVisible() and not is_shortcut(event)):
            if not event.isAutoRepeat():
                if not self.in_prompt:
                    self.open_prompt()
                elif self.entry.isVisible():
                    self.entry.setFocus()
                    self.submit()
            return True
        return super().eventFilter(obj, event)

    def create_matrix_columns(self):
        # One repeating texture per lane. Keep the highlighted rows in sync.
        width, row = 15, 18
        rows = ((self.height() + row * 8 - 1) // (row * 8)) * 8 + 2
        count = (self.width() + width - 1) // width
        marks = {int((i + .5) * count / 5): (i, ch)
                 for i, ch in enumerate(self.highlighted_word)}
        previous = self.matrix_columns
        self.matrix_columns = []
        font = QFont("Consolas")
        for lane in range(count):
            mark_info = marks.get(lane)
            if lane < len(previous):
                old = previous[lane]
                if old[3].height() == rows * row and old[4] == mark_info:
                    self.matrix_columns.append(old)
                    continue
            rng = random.Random(self.seed + lane)
            tile = QPixmap(width, rows * row)
            tile.fill(Qt.black)
            depth = rng.random()
            font.setPixelSize(12 if depth < .45 else 17)
            speed = 19 + depth * 34
            intensity = .24 + .53 * depth
            shift = rng.randrange(row)
            mark = -1
            if mark_info:
                i, letter = mark_info
                mark = rows // 3 + (0, 1, -1, 0, 1)[i]
                speed = 39
                shift = 0
            with QPainter(tile) as p:
                p.setFont(font)
                runs = max(2, round(rows / rng.randint(17, 31)))
                offset = rng.random()
                for j in range(rows):
                    phase = (offset - j * runs / rows) % 1
                    strength = (.075 + .925 * (1 - phase) ** 2.1) * intensity
                    color = QColor("#46df78")
                    color.setAlpha(int(rng.uniform(145, 232) * strength))
                    char = rng.choice(self.matrix_characters)
                    if depth > .56:
                        p.fillRect(7, j * row, 1, row, QColor(51, 190, 88, int(strength * 50)))
                        p.fillRect(1, j * row, 11, row, QColor(32, 164, 66, int(strength * 22)))
                    if phase < .05:
                        color = QColor(106, 238, 151, int(201 * intensity))
                    if j == mark:
                        char = letter
                        color = QColor("#9ceeb3")
                    p.setPen(color)
                    p.drawText(QRect(0, j * row, width, row), Qt.AlignCenter, char)
            self.matrix_columns.append((lane * width, speed, shift, tile, mark_info))

    def paintEvent(self, event):
        del event
        seconds = self.clock.elapsed() / 1000
        with QPainter(self) as p:
            p.fillRect(self.rect(), Qt.black)

            p.setOpacity(.85 if self.in_prompt else .62)
            for x, speed, shift, tile, _ in self.matrix_columns:
                source_y = (-round(speed * seconds) - shift) % tile.height()
                p.drawTiledPixmap(QRect(x, 0, tile.width(), self.height()), tile,
                                  QPoint(0, source_y))

            p.setOpacity(1)
            if not self.in_prompt:
                self.draw_title(p)
                fade = QLinearGradient(0, self.height() - 150, 0, self.height())
                fade.setColorAt(0, Qt.transparent)
                fade.setColorAt(.56, QColor(0, 0, 0, 224))
                fade.setColorAt(1, Qt.black)
                p.fillRect(0, self.height() - 150, self.width(), 150, fade)

    def layout_title(self):
        font = QFont()
        font.setFamilies(["Agency FB", "Bahnschrift", "OCR A Extended", "Consolas"])
        size = min(88, self.width() // 16)
        font.setPixelSize(size)
        font.setLetterSpacing(QFont.AbsoluteSpacing, size * .18)
        title = QPainterPath()
        title.addText(0, 0, font, "PROJECT HELIOS")
        self.title_path = title.translated(-title.boundingRect().center())
        self.title_pen = QPen(Qt.black, size * .14)
        self.title_pen.setJoinStyle(Qt.RoundJoin)

    def draw_title(self, painter):
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        painter.translate(self.rect().center())
        # Mask only the immediate edge of each letter.
        painter.strokePath(self.title_path, self.title_pen)
        painter.fillPath(self.title_path, QColor("#39b967"))
        painter.restore()

    def open_prompt(self):
        if self.in_prompt:
            return
        self.in_prompt = True
        self.enter_key.hide()
        self.panel.show()
        if not self.panel.document().isEmpty():
            return
        if not self.path.exists():
            try:
                save_profile(self.path, {"setup_complete": False})
            except OSError as exc:
                self.panel.write(f"Cannot Create {self.path.name} — {exc}")
                return
        self.panel.write(f"PS {APP_DIR}> ", "#51ce79")
        self.entry.setReadOnly(True)
        self.entry.show()
        self.entry.setFocus()
        self.timer.start(62)

    def type_command(self):
        self.panel.write(self.command[self.command_index], "#8befa6")
        self.command_index += 1
        self.entry.reset_cursor()
        if self.command_index == len(self.command):
            self.timer.stop()
            self.entry.hide()
            self.panel.write(f"\n{self.title}\n\n")
            if self.data.get("machine_name"):
                self.panel.write(f"Machine Name> {self.data['machine_name']}\n")
                self.next_field()
            else:
                self.hostname = socket.gethostname()
                self.panel.write("Welcome, User. Confirm Your Machine Name.\n")
                self.ask("confirm_machine", f"{self.hostname} [Y/N]> ")

    def ask(self, field, prompt, generated=None):
        self.field = field
        self.prompt = prompt
        self.generated = generated
        self.panel.write(prompt, "#63de8b")
        self.entry.clear()
        self.entry.setAccessibleName(field)
        self.entry.setReadOnly(generated is not None)
        self.entry.show()
        self.entry.setFocus()

    def next_field(self):
        # Replay previously saved answers when setup resumes.
        start = FIELDS.index(self.field) + 1 if self.field in FIELDS else 0
        for field in FIELDS[start:]:
            if field == "USER_NAME":
                self.panel.write("\nEnter Your First And Last Name.\n")
            elif field == "USER_EMAIL":
                self.panel.write("\nEnter Your Email Address.\n")
            if field in ("USER_ID", "USER_KEY"):
                self.panel.write("\n")
            if self.data.get(field):
                self.panel.write(f"{field}> ", "#63de8b")
                self.panel.write(f"{self.data[field]}\n", "#83e99e")
                continue
            if field in ("USER_ID", "USER_KEY"):
                names = self.data["USER_NAME"].split()
                value = (names[-1] + names[0][0]).lower() if field == "USER_ID" else self.data["USER_ID"]
                self.panel.write(f"{field}> ", "#63de8b")
                self.panel.write(f"{value}\n", "#83e99e")
                self.ask(field, "Press Enter To Confirm> ", value)
            else:
                self.ask(field, f"{field}> ")
            return

        self.setup_complete = True
        self.panel.write(
            f"\nWelcome, {self.data['USER_NAME']} To Project Helios\n"
            "SETUP.EXE Complete>"
        )
        QTimer.singleShot(2200, self.finish_setup)

    def finish_setup(self):
        self.background_timer.stop()
        self.matrix_columns.clear()
        self.parentWidget().removeEventFilter(self)
        self.hide()
        self.completed.emit()

    def report_error(self, message):
        self.panel.write(self.entry.text() + "\n")
        self.panel.write(f"     ERROR> {message}\n")
        self.panel.write(self.prompt, "#63de8b")
        if not self.entry.isReadOnly():
            self.entry.selectAll()

    def submit(self):
        if self.setup_complete or self.field is None:
            return
        answer = self.entry.text().strip()
        value = self.generated or answer
        field = self.field
        if field == "confirm_machine":
            if answer.lower() in ("n", "no"):
                self.panel.write(answer + "\n", "#83e99e")
                self.ask("machine_name", "Enter Machine Name> ")
                return
            if answer.lower() not in ("y", "yes"):
                self.report_error("Enter Y Or N.")
                return
            field = "machine_name"
            value = self.hostname
        if not value:
            self.report_error("Enter A Value To Continue.")
            return
        if self.field == "USER_NAME" and len(value.split()) < 2:
            self.report_error("First And Last Name Required.")
            return
        if self.field == "USER_EMAIL":
            local, _, domain = value.partition("@")
            if not local or "." not in domain.strip(".") or "@" in domain or any(c.isspace() for c in value):
                self.report_error("Enter A Valid Email Address, Such As name@example.com")
                return
        updated = {**self.data, field: value}
        updated["setup_complete"] = all(updated.get(field) for field in FIELDS)
        try:
            if updated["setup_complete"]:
                updated["setup_completed_at"] = datetime.now(timezone.utc).isoformat()
            save_profile(self.path, updated)
        except OSError as exc:
            self.report_error(f"Could Not Save. Press Enter To Retry. {exc}")
            return
        self.data = updated
        self.entry.hide()
        self.panel.write(answer + "\n", "#83e99e")
        self.next_field()
