import sys
import signal
import threading
import keyboard
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer

from .overlay import SnippingOverlay
from .editor import EditorWindow


class SnippingApp(QApplication):
    def __init__(self, sys_argv):
        super().__init__(sys_argv)
        self.overlay = None
        self.editor = None

    def start_snip(self):
        overlay_obj = self.overlay
        visible = False
        if overlay_obj is not None:
            try:
                visible = bool(overlay_obj.isVisible())
            except RuntimeError:
                self.overlay = None
                overlay_obj = None
        if visible:
            return
        self.overlay = SnippingOverlay()
        self.overlay.captured.connect(self._on_captured)
        # Clear reference when overlay is destroyed to avoid stale pointers
        try:
            self.overlay.destroyed.connect(lambda: setattr(self, 'overlay', None))
        except Exception:
            pass
        self.overlay.showFullScreen()
        self.overlay.raise_()
        self.overlay.activateWindow()

    def _on_captured(self, pixmap):
        # Reuse existing editor window if open; insert as new layer instead of replacing
        if self.editor is not None and self.editor.isVisible():
            try:
                self.editor.insert_captured(pixmap)
                self.editor.raise_()
                self.editor.activateWindow()
                return
            except Exception:
                self.editor = None
        self.editor = EditorWindow(pixmap)
        self.editor.showFullScreen()
        self.editor.raise_()
        self.editor.activateWindow()


def run_hotkey_listener(app: SnippingApp) -> None:
    while True:
        keyboard.wait("alt+shift+s")
        QTimer.singleShot(0, app.start_snip)


def main() -> int:
    app = SnippingApp(sys.argv)

    def handle_exit(sig, frame):
        app.quit()
        sys.exit(0)

    signal.signal(signal.SIGINT, handle_exit)

    listener_thread = threading.Thread(target=run_hotkey_listener, args=(app,), daemon=True)
    listener_thread.start()

    print("✅ Running in background.\nPress Alt+Shift+S to snip.\nPress Ctrl+C in terminal to exit.")
    return app.exec_()


