import signal
import threading
from time import monotonic


class Shutdown:
    """Asks the program to finish, and wakes anything that is waiting."""

    def __init__(self):
        self.quit = threading.Event()
        self.wake = threading.Event()

    def request(self):
        self.quit.set()
        self.wake.set()

    def install_signal_handlers(self):
        """Ctrl+C, `kill` and `systemctl stop` all end the program cleanly. A second signal forces it."""
        def handler(signum, frame):
            if self.quit.is_set():
                raise KeyboardInterrupt
            self.request()

        for name in ("SIGINT", "SIGTERM", "SIGHUP"):
            if hasattr(signal, name):
                signal.signal(getattr(signal, name), handler)


class Control:
    """
    Handed to every effect as `stop`. Effects should wait with it instead of using time.sleep,
    so they stop promptly when the time is up, a setting changes or the program is shutting down.

        stop()                  True when the effect should finish
        stop.sleep(seconds)     wait; returns False if the effect should finish (return when it does)
        stop.frames(fps)        loop: `for t in stop.frames(30):` gives the seconds since the effect
                                started, at a steady rate, until it should finish
        stop.setting(name, d)   read a setting from the web page
    """

    def __init__(self, shutdown, should_stop=None, schedule=None):
        self._shutdown = shutdown
        self._should_stop = should_stop or (lambda: False)
        self._schedule = schedule

    def __call__(self):
        return self._shutdown.quit.is_set() or self._should_stop()

    def sleep(self, seconds):
        end = monotonic() + seconds
        while not self():
            remaining = end - monotonic()
            if remaining <= 0:
                return True
            if self._shutdown.wake.wait(min(remaining, 0.25)):
                self._shutdown.wake.clear()
        return False

    def frames(self, fps=30):
        interval = 1.0 / fps
        start = monotonic()
        n = 0
        while not self():
            yield monotonic() - start
            n += 1
            delay = start + n * interval - monotonic()
            if delay > 0:
                self.sleep(delay)
            else:
                n = int((monotonic() - start) / interval)  # running slow: skip the frames we missed

    def setting(self, name, default=None):
        if self._schedule is None:
            return default
        return self._schedule.get(name, default)
