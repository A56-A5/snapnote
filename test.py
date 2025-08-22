import sys
import signal
import threading
import keyboard
from PyQt5.QtWidgets import QApplication, QWidget, QLabel
from PyQt5.QtGui import QPainter, QColor
from PyQt5.QtCore import Qt, QRect, QTimer


class SnippingOverlay(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowState(Qt.WindowFullScreen)
        self.start = None
        self.end = None
        self.setMouseTracking(True)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 100))  # dark overlay
        if self.start and self.end:
            rect = QRect(self.start, self.end)
            # Make selection area transparent
            painter.setCompositionMode(QPainter.CompositionMode_Clear)
            painter.fillRect(rect, Qt.transparent)
            # White border
            painter.setCompositionMode(QPainter.CompositionMode_SourceOver)
            painter.setPen(QColor(255, 255, 255))
            painter.drawRect(rect)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.start = event.pos()
            self.end = event.pos()
            self.update()

    def mouseMoveEvent(self, event):
        if self.start:
            self.end = event.pos()
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.start:
            self.end = event.pos()
            self.capture_screen()
            self.close()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            print("[!] Snip canceled.")
            self.close()

    def capture_screen(self):
        x1, y1 = min(self.start.x(), self.end.x()), min(self.start.y(), self.end.y())
        x2, y2 = max(self.start.x(), self.end.x()), max(self.start.y(), self.end.y())
        if x2 - x1 < 5 or y2 - y1 < 5:
            print("[!] Selection too small.")
            return
        screen = QApplication.primaryScreen()
        screenshot = screen.grabWindow(0, x1, y1, x2 - x1, y2 - y1)
        self.show_preview(screenshot)

    def show_preview(self, pixmap):
        preview = QWidget()
        preview.setWindowTitle("Screenshot Preview")
        preview.setWindowFlags(Qt.WindowStaysOnTopHint)
        preview.setGeometry(200, 150, pixmap.width(), pixmap.height())
        label = QLabel(preview)
        label.setPixmap(pixmap)
        label.resize(pixmap.width(), pixmap.height())
        preview.show()
        print("[+] Screenshot captured and preview opened.")


class SnippingApp(QApplication):
    def __init__(self, sys_argv):
        super().__init__(sys_argv)
        self.overlay = None

    def start_snip(self):
        if self.overlay and self.overlay.isVisible():
            return
        self.overlay = SnippingOverlay()
        self.overlay.showFullScreen()
        self.overlay.raise_()
        self.overlay.activateWindow()


def run_hotkey_listener(app):
    while True:
        keyboard.wait("alt+shift+s")
        print("[*] Hotkey detected -> Starting overlay...")
        # Schedule start_snip in main thread
        QTimer.singleShot(0, app.start_snip)


if __name__ == "__main__":
    app = SnippingApp(sys.argv)

    # Fix Ctrl+C exit on Windows
    def handle_exit(sig, frame):
        print("\n[!] Exiting app...")
        app.quit()
        sys.exit(0)

    signal.signal(signal.SIGINT, handle_exit)

    listener_thread = threading.Thread(target=run_hotkey_listener, args=(app,), daemon=True)
    listener_thread.start()

    print("✅ Running in background.\nPress Alt+Shift+S to snip.\nPress Ctrl+C in terminal to exit.")
    sys.exit(app.exec_())
