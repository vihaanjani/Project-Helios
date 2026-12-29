import platform
from math import sqrt
from random import Random

from PySide6.QtCore import QPointF, QRect, QRectF, QRegularExpression, QSize, Qt, QTimer, Signal
from PySide6.QtGui import (QColor, QFont, QPolygonF, QRadialGradient, QIcon, QKeySequence, QPainter, QPen, QPixmap,
                           QSyntaxHighlighter, QTextCursor, QTextFormat)
from PySide6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QLabel, QPlainTextEdit,
                               QSizePolicy, QTextEdit, QToolButton, QVBoxLayout)


commands = {
    "/open": 1,
    "/close": 2,
    "/exit": 3,
    "/project":4,
    "/new": 5,
    "/call":6,
    "/commit":7,
    "/discard:":8
}


PREFIX = "(.Helios)> "


def mix(base, tint, amount):
    a, b = QColor(base), QColor(tint)
    return QColor.fromRgbF(*(x + (y - x) * amount for x, y in
                             zip(a.getRgbF()[:3], b.getRgbF()[:3]))).name()


def glyph(name, color):
    pixmap = QPixmap(48, 48)
    pixmap.setDevicePixelRatio(2)
    pixmap.fill(Qt.transparent)
    with QPainter(pixmap) as p:
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(color), 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        if name == "Helios":
            p.drawEllipse(QPointF(12, 12), 5, 5)
            p.translate(12, 12)
            for _ in range(8):
                p.drawLine(0, 8, 0, 10)
                p.rotate(45)
        elif name == "Atlas":
            p.drawEllipse(3, 3, 18, 18)
            p.drawEllipse(8, 3, 8, 18)
            p.drawLine(3, 12, 21, 12)
        elif name == "Orion":
            p.drawLine(5, 16, 10, 6)
            p.drawLine(10, 6, 16, 18)
            p.drawLine(16, 18, 20, 8)
            for x, y in [(5, 16), (10, 6), (16, 18), (20, 8)]:
                p.drawEllipse(QPointF(x, y), 1.6, 1.6)
        elif name == "Forge":
            p.drawPolyline([QPointF(x, y) for x, y in
                            [(12, 2), (21, 9), (12, 21), (3, 9), (12, 2), (12, 21)]])
            p.drawLine(3, 9, 21, 9)
        elif name == "Terminal":
            p.drawLine(3, 5, 10, 12)
            p.drawLine(10, 12, 3, 19)
            p.drawLine(13, 19, 21, 19)
        elif name == "Copy":
            p.drawRoundedRect(QRectF(8, 8, 13, 13), 2, 2)
            p.drawPolyline([QPointF(x, y) for x, y in [(5, 16), (3, 16), (3, 3), (16, 3), (16, 5)]])
        elif name == "Copied":
            p.drawLine(3, 12, 9, 18)
            p.drawLine(9, 18, 21, 5)
        elif name == "Clear":
            p.drawLine(3, 6, 21, 6)
            p.drawLine(9, 3, 15, 3)
            p.drawPolyline([QPointF(x, y) for x, y in [(5, 6), (7, 21), (17, 21), (19, 6)]])
        elif name in ("Expand", "Restore"):
            p.translate(12, 12)
            for _ in range(4):
                corner, end = (9, 4) if name == "Expand" else (4, 9)
                p.drawLine(corner, corner, corner, end)
                p.drawLine(corner, corner, end, corner)
                p.rotate(90)
    return QIcon(pixmap)


class _Highlight(QSyntaxHighlighter):
    command = QRegularExpression(r"(?<!\S)/\S*")

    def highlightBlock(self, text):
        self.setFormat(0, len(PREFIX), QColor("#70e995"))
        matches = self.command.globalMatch(text)
        while matches.hasNext():
            token = matches.next()
            self.setFormat(token.capturedStart(), token.capturedLength(), QColor("#32aa68"))


class _Console(QPlainTextEdit):
    submitted = Signal(str)

    def __init__(self, parent):
        super().__init__(parent)
        self.setUndoRedoEnabled(False)
        self.setAcceptDrops(False)
        self.setTabChangesFocus(True)
        self.setCursorWidth(8)
        self.document().setDocumentMargin(4)
        self.setMaximumBlockCount(3000)
        self.highlight = _Highlight(self.document())
        self.history_offset = 0
        self.draft = ""
        self.setPlainText(PREFIX)
        self.moveCursor(QTextCursor.End)
        self.cursorPositionChanged.connect(self.protect_history)
        self.selectionChanged.connect(self.protect_history)

    def protect_history(self):
        start = self.document().lastBlock().position() + len(PREFIX)
        self.setReadOnly(self.textCursor().selectionStart() < start)

    def insertFromMimeData(self, source):
        if not self.isReadOnly():
            self.insertPlainText(" ".join(source.text().splitlines()))

    def recall(self, direction):
        last = self.document().lastBlock()
        if not self.history_offset:
            self.draft = last.text()[len(PREFIX):]
        offset = self.history_offset + direction
        if not 0 <= offset <= last.blockNumber():
            return
        self.history_offset = offset
        block = self.document().findBlockByNumber(last.blockNumber() - offset)
        value = block.text()[len(PREFIX):] if offset else self.draft
        cursor = QTextCursor(last)
        cursor.setPosition(last.position() + len(PREFIX))
        cursor.movePosition(QTextCursor.End, QTextCursor.KeepAnchor)
        cursor.insertText(value)
        self.setTextCursor(cursor)
        self.ensureCursorVisible()

    def keyPressEvent(self, event):
        key = event.key()
        cursor = self.textCursor()
        start = self.document().lastBlock().position() + len(PREFIX)
        if event.matches(QKeySequence.Copy) or event.matches(QKeySequence.SelectAll):
            return super().keyPressEvent(event)
        if key in (Qt.Key_Up, Qt.Key_Down) and not event.modifiers():
            self.recall(1 if key == Qt.Key_Up else -1)
            return
        if key in (Qt.Key_Return, Qt.Key_Enter):
            if not event.isAutoRepeat():
                value = self.document().lastBlock().text()[len(PREFIX):]
                self.moveCursor(QTextCursor.End)
                self.history_offset = 0
                self.appendPlainText(PREFIX)
                self.moveCursor(QTextCursor.End)
                self.ensureCursorVisible()
                self.submitted.emit(value)
            return
        if key == Qt.Key_Home:
            selecting = event.modifiers() & Qt.ShiftModifier
            mode = QTextCursor.KeepAnchor if selecting else QTextCursor.MoveAnchor
            cursor.setPosition(start, mode)
            self.setTextCursor(cursor)
            return
        if key in (Qt.Key_Backspace, Qt.Key_Left) and not cursor.hasSelection():
            if cursor.position() <= start:
                return
        if (key == Qt.Key_Backspace and event.modifiers() & Qt.ControlModifier
                and not cursor.hasSelection()):
            previous = QTextCursor(cursor)
            previous.movePosition(QTextCursor.PreviousWord)
            cursor.setPosition(max(start, previous.position()), QTextCursor.KeepAnchor)
            cursor.removeSelectedText()
            return
        if self.isReadOnly() and (event.matches(QKeySequence.Paste) or
                                  (event.text() and event.text().isprintable())):
            self.moveCursor(QTextCursor.End)
        super().keyPressEvent(event)


class _Session(QFrame):
    """A local, fastfetch-style session readout with an original pixel landscape."""

    def __init__(self):
        super().__init__()
        self.identity = "user@localhost"
        self.system = f"{platform.system()} {platform.release()}"
        self.arch = platform.machine() or "Unknown"
        self.runtime = f"Python {platform.python_version()}"
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setFixedHeight(180)

    def set_theme(self, name, outer, inner):
        self.agent = name
        self.outer, self.inner = outer, inner
        self.art = self.landscape()
        self.update()

    def landscape(self):
        # Draw at low resolution so the contours and scan lines stay pixel sharp.
        art = QPixmap(120, 76)
        art.fill(Qt.transparent)
        rng = Random(44)
        with QPainter(art) as p:
            glow = QRadialGradient(60, 37, 37)
            glow.setColorAt(0, QColor(self.outer))
            glow.setColorAt(1, Qt.transparent)
            p.setOpacity(.34)
            p.fillRect(art.rect(), glow)
            p.setOpacity(1)
            for _ in range(78):
                p.setPen(QColor(mix("#11151d", self.inner, rng.uniform(.15, .9))))
                p.drawPoint(rng.randrange(4, 116), rng.randrange(2, 39))
            for y in range(6, 49):
                if y > 24 and (y % 4 == 0 or y > 36 and y % 4 == 1):
                    continue
                half = round(sqrt(23**2 - (29 - y)**2))
                p.setPen(QColor(mix(self.inner, self.outer, (y-6)/42)))
                p.drawLine(60-half, y, 60+half, y)
            for layer, peaks in enumerate((
                [39, 32, 37, 29, 34, 40, 36, 42, 38, 29, 35, 31, 39],
                [40, 42, 36, 40, 43, 46, 48, 47, 43, 38, 40, 35, 40],
                [46, 41, 48, 51, 53, 54, 55, 52, 48, 47, 45, 40, 46],
            )):
                for x in range(120):
                    i, f = divmod(x, 10)
                    y = round(peaks[i] + (peaks[i+1]-peaks[i])*f/10 + rng.uniform(-1, 1))
                    p.setPen(QColor(mix("#101325", self.outer, (.52, .23, .05)[layer])))
                    p.drawLine(x, y, x, 56)
                    p.setPen(QColor(mix("#0b0e16", self.inner, rng.uniform(.3, .8))))
                    p.drawPoint(x, y)
            for y in range(57, 75):
                length = 57 - (y-57)*2
                for _ in range(length//3):
                    x = rng.randint(-length, length)
                    strength = (1-abs(x)/length) * (75-y)/18
                    p.setPen(QColor(mix("#10121a", self.outer, strength*rng.uniform(.1, 1))))
                    p.drawLine(60+x, y, 60+x+rng.randrange(1, 7), y)
        return art

    def paintEvent(self, event):
        del event
        w, h = self.width(), self.height()
        with QPainter(self) as p:
            size = min(w * .395, (h-24)*120/76)
            x = round(size) + 39
            p.drawPixmap(QRect(17, round(h/2-size*38/120), round(size), round(size*76/120)), self.art)
            font = QFont(["Cascadia Mono", "Consolas", "monospace"])
            font.setPixelSize(14 if w < 570 else 15)
            p.setFont(font)
            y = h//2 - (59 if h >= 186 else 48)
            p.setPen(QColor(self.inner))
            p.drawText(x, y, p.fontMetrics().elidedText(self.identity, Qt.ElideMiddle, w-x-16))
            p.setPen(QColor(mix("#11141b", self.outer, .4)))
            p.drawLine(x, y+10, min(w-22, x+196), y+10)
            rows = [("System", self.system), ("Runtime", self.runtime), ("Agent", self.agent)]
            if h >= 186:
                rows.insert(1, ("Arch", self.arch))
            for label, value in rows:
                y += 22 if label != "System" else 30
                p.setPen(QColor(mix(self.outer, self.inner, .52)))
                p.drawText(x, y, label)
                p.setPen(QColor("#d0d4de"))
                p.drawText(x+78, y, value)
            for i in range(8):
                shade = mix("#161922", self.outer, (i+1)/6) if i < 6 else mix(self.outer, self.inner, (i-5)/2)
                p.fillRect(x+i*20, y+16, 18, 10, QColor(shade))


class _Bar(QFrame):
    """Angled active tab, with the remaining area reserved for tools."""

    def paintEvent(self, event):
        del event
        h = self.height()
        with QPainter(self) as p:
            p.setRenderHint(QPainter.Antialiasing)
            p.fillRect(self.rect(), self.base)
            p.setPen(Qt.NoPen)
            p.setBrush(self.tab)
            p.drawPolygon(QPolygonF([QPointF(0, 0), QPointF(185, 0),
                                     QPointF(163, h), QPointF(0, h)]))
            p.setPen(QPen(self.accent, 1.5))
            p.drawLine(0, h-1, 163, h-1)
            for i in range(3):
                p.drawLine(163+i*6, h-1, 185+i*6, 0)


class _Status(QFrame):
    def paintEvent(self, event):
        del event
        h = self.height()
        with QPainter(self) as p:
            p.setRenderHint(QPainter.Antialiasing)
            p.fillRect(self.rect(), self.base)
            p.setPen(Qt.NoPen)
            p.setBrush(self.accent)
            p.drawPolygon(QPolygonF([QPointF(0, 0), QPointF(111, 0), QPointF(126, h/2),
                                     QPointF(111, h), QPointF(0, h)]))


class HeliosTerminal(QFrame):
    input_received = Signal(str)
    expand_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("heliosTerminal")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(1, 1, 1, 1)
        layout.setSpacing(0)
        self.header = _Bar()
        self.header.setObjectName("header")
        row = QHBoxLayout(self.header)
        row.setContentsMargins(18, 9, 12, 9)
        row.setSpacing(6)
        self.symbol = QLabel()
        row.addWidget(self.symbol)
        row.addSpacing(4)
        self.session_toggle = QToolButton()
        self.session_toggle.setText("TERMINAL  −")
        self.session_toggle.setObjectName("sessionToggle")
        self.session_toggle.setToolTip("Show or hide session details")
        self.session_toggle.setCursor(Qt.PointingHandCursor)
        self.session_toggle.setCheckable(True)
        self.session_toggle.setChecked(True)
        row.addWidget(self.session_toggle)
        row.addStretch()
        self.tools = {}
        for name, tip, action in (
            ("Copy", "Copy selection or transcript", self.copy_text),
            ("Clear", "Clear history and keep current input", self.clear_history),
            ("Expand", "Expand terminal", lambda: self.expand_requested.emit()),
        ):
            button = QToolButton()
            button.setFixedSize(30, 30)
            button.setIconSize(QSize(17, 17))
            button.setCursor(Qt.PointingHandCursor)
            button.setToolTip(tip)
            button.setAccessibleName(tip)
            button.clicked.connect(action)
            row.addWidget(button)
            self.tools[name] = button
        layout.addWidget(self.header)

        self.session = _Session()
        layout.addWidget(self.session)
        self.session_toggle.setFocusPolicy(Qt.NoFocus)
        self.session_toggle.toggled.connect(self.session.setVisible)
        self.session_toggle.toggled.connect(self.toggle_summary)
        self.input = _Console(self)
        self.input.setAccessibleName("Helios terminal")
        self.input.submitted.connect(self.input_received)
        self.setFocusProxy(self.input)
        layout.addWidget(self.input)

        self.footer = _Status()
        self.footer.setObjectName("footer")
        status = QHBoxLayout(self.footer)
        status.setContentsMargins(16, 8, 16, 8)
        self.agent = QLabel()
        self.agent.setObjectName("agent")
        self.agent.setFixedWidth(90)
        status.addWidget(self.agent)
        status.addSpacing(26)
        status.addWidget(QLabel("LOCAL"))
        status.addStretch()
        self.position = QLabel()
        status.addWidget(self.position)
        layout.addWidget(self.footer)
        self.expanded = False
        self.input.cursorPositionChanged.connect(self.update_position)
        self.input.blockCountChanged.connect(self.highlight_prompt)
        self.set_theme("Helios", "#f2a23a", "#ffd08a")
        self.update_position()

    def set_identity(self, user, machine):
        self.session.identity = f"{user}@{machine}"
        self.session.update()

    def toggle_summary(self, shown):
        self.session_toggle.setText("TERMINAL  −" if shown else "TERMINAL  +")
        self.input.setFocus()

    def readInput(self):
        return self.input.document().lastBlock().text()[len(PREFIX):]

    def update_position(self):
        cursor = self.input.textCursor()
        self.position.setText(f"Ln {cursor.blockNumber()+1}   Col {cursor.positionInBlock()+1}")

    def highlight_prompt(self):
        current = QTextEdit.ExtraSelection()
        current.cursor = QTextCursor(self.input.document().lastBlock())
        current.format.setBackground(QColor(self.line_color))
        current.format.setProperty(QTextFormat.FullWidthSelection, True)
        self.input.setExtraSelections([current])

    def copy_text(self):
        cursor = self.input.textCursor()
        if cursor.hasSelection():
            self.input.copy()
        else:
            QApplication.clipboard().setText(self.input.toPlainText())
        self.tools["Copy"].setIcon(glyph("Copied", self.light))
        QTimer.singleShot(1100, self.restore_copy_icon)

    def restore_copy_icon(self):
        self.tools["Copy"].setIcon(glyph("Copy", self.muted))

    def clear_history(self):
        self.input.history_offset = 0
        self.input.draft = ""
        self.input.setPlainText(PREFIX + self.readInput())
        self.input.moveCursor(QTextCursor.End)
        self.input.setFocus()
        self.highlight_prompt()
        self.update_position()

    def set_expanded(self, expanded):
        self.expanded = expanded
        name = "Restore" if expanded else "Expand"
        button = self.tools["Expand"]
        button.setIcon(glyph(name, self.muted))
        button.setToolTip(name + " terminal")
        button.setAccessibleName(button.toolTip())

    def set_theme(self, name, outer, inner):
        self.session.set_theme(name, outer, inner)
        self.agent.setText("●  " + name.upper())
        self.light = inner
        self.muted = mix("#999fa6", inner, .18)
        self.symbol.setPixmap(glyph("Terminal", outer).pixmap(21, 21))
        self.restore_copy_icon()
        self.tools["Clear"].setIcon(glyph("Clear", self.muted))
        self.set_expanded(self.expanded)
        edge = mix("#222932", outer, .38)
        surface = mix("#090d13", outer, .012)
        self.line_color = mix(surface, outer, .075)
        self.highlight_prompt()
        band = mix("#10151d", outer, .055)
        self.header.base = QColor(band)
        self.header.accent = QColor(outer)
        self.header.tab = QColor(mix(band, outer, .12))
        self.header.update()
        self.footer.base = QColor(band)
        self.footer.accent = QColor(mix(outer, inner, .26))
        self.footer.update()
        self.setStyleSheet(f"""
            #heliosTerminal {{ background: {surface}; border: 1px solid {edge}; }}
            #sessionToggle {{ color: {inner}; font: bold 14px "Consolas"; letter-spacing: 1px; padding: 4px; }}
            QToolButton {{ border: none; border-radius: 4px; }}
            QToolButton:hover, QToolButton:focus {{ background: {edge}; }}
            #footer QLabel {{ color: {self.muted}; font: 13px "Consolas"; }}
            #footer #agent {{ color: #090d13; font-weight: bold; letter-spacing: 2px; }}
            QPlainTextEdit {{
                background: {surface}; border: none; padding: 12px 16px; color: #68dc90;
                font: 17px "Cascadia Mono", "Consolas", monospace;
                selection-background-color: {inner}; selection-color: #101215;
            }}
            QScrollBar:vertical {{ width: 5px; background: {surface}; }}
            QScrollBar::handle:vertical {{ background: {edge}; min-height: 24px; }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
        """)
