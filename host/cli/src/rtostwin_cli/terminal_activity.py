"""Inline work indicator; no terminal or thread is initialized on import."""
import os
import shutil
import threading
import time
from .terminal_graphics import ACCENT_RGB


class Activity:
    """Serialize an animated status line with normal output and input prompts.

    A partial output line pauses animation, so builtin input questions keep
    their cursor. Main-thread commands retain their ordinary interrupt behavior.
    """
    frames = ('·', '✢', '✳', '✶', '✻', '✽', '✻', '✶', '✳', '✢')

    def __init__(self, output, label, *, enabled=False, color=False, interval=.1):
        self.output, self.label = output, label
        self.enabled = bool(enabled and getattr(output, 'isatty', lambda: False)()
                            and 'NO_COLOR' not in os.environ
                            and os.environ.get('RTOSTWIN_NO_ANIMATION') != '1'
                            and os.environ.get('TERM') != 'dumb')
        self.color = color
        self.interval = max(.01, interval)
        self._lock = threading.RLock()
        self._stop = threading.Event()
        self._thread = None
        self._painted = self._paused = False

    @property
    def running(self):
        return bool(self._thread and self._thread.is_alive())

    def __enter__(self):
        if self.enabled:
            self._started = time.monotonic()
            self._thread = threading.Thread(target=self._animate, name='rtostwin-activity', daemon=True)
            self._thread.start()
        return self

    def _clear(self):
        if self._painted:
            self.output.write('\r\x1b[2K\x1b[?25h')
            self._painted = False

    def _animate(self):
        frame = 0
        while not self._stop.is_set():
            with self._lock:
                if not self._paused and not self._stop.is_set():
                    elapsed = time.monotonic() - self._started
                    width = max(4, shutil.get_terminal_size((88, 24)).columns - 1)
                    text = f'{self.frames[frame % len(self.frames)]} {self.label}… ({int(elapsed)}s)'
                    text = text[:width]
                    if self.color:
                        text = '\x1b[38;2;' + ACCENT_RGB + 'm' + text + '\x1b[0m'
                    try:
                        self.output.write('\r\x1b[2K\x1b[?25l' + text)
                        self.output.flush()
                        self._painted = True
                    except (OSError, ValueError):
                        self._stop.set()
            frame += 1
            self._stop.wait(self.interval)

    def write(self, text):
        with self._lock:
            self._clear()
            self.output.write(text)
            if text:
                self._paused = not text.endswith('\n')
            self.output.flush()
        return len(text)

    def resume(self):
        """A completed terminal read has echoed its newline; work can resume."""
        with self._lock:
            self._paused = False

    def __exit__(self, *_exc):
        self._stop.set()
        try:
            if self._thread:
                self._thread.join()
        finally:
            with self._lock:
                self._clear()
                if self.enabled:
                    self.output.write('\x1b[?25h')
                self.output.flush()
