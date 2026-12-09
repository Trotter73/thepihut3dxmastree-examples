from gpiozero import PWMLED

from xmastree.layout import ALL

# Brightness values used by effects are "how bright it looks" (0 to 1). The LEDs' actual duty
# cycle is that value raised to this power, which makes fades look smooth instead of jumping
# quickly from dim to bright. Set to 1.0 for plain linear PWM.
GAMMA = 2.2

# Software PWM frequency in Hz. If the LEDs flicker, try the pigpio pin factory (see README).
PWM_FREQUENCY = 100

# Don't bother the GPIO layer with changes smaller than this.
_MIN_STEP = 1 / 256


class Tree:
    """
    The 25 LEDs. Every brightness is a number from 0 (off) to 1 (full). `master` scales
    everything at once and is how the web page brightness setting is applied.
    """

    def __init__(self, pin_factory=None):
        self._leds = {}
        self._closed = False
        try:
            for pin in ALL:
                self._leds[pin] = PWMLED(pin, frequency=PWM_FREQUENCY, pin_factory=pin_factory)
        except Exception:
            self.close()
            raise
        self._level = {pin: 0.0 for pin in ALL}
        self._written = {pin: 0.0 for pin in ALL}
        self._master = 1.0

    @property
    def master(self):
        return self._master

    @master.setter
    def master(self, value):
        value = min(1.0, max(0.0, float(value)))
        if value != self._master:
            self._master = value
            for pin in ALL:
                self._write(pin)

    def level(self, pin):
        return self._level[pin]

    def snapshot(self):
        """A copy of every LED's current brightness, as {gpio pin: level}."""
        return dict(self._level)

    def set(self, pin, level):
        self._level[pin] = min(1.0, max(0.0, float(level)))
        self._write(pin)

    def set_many(self, pins, level):
        for pin in pins:
            self.set(pin, level)

    def fill(self, level):
        self.set_many(ALL, level)

    def off(self):
        self.fill(0)

    def _write(self, pin):
        if self._closed:
            return
        duty = (self._level[pin] * self._master) ** GAMMA
        old = self._written[pin]
        if duty != old and (abs(duty - old) >= _MIN_STEP or duty in (0.0, 1.0)):
            self._leds[pin].value = duty
            self._written[pin] = duty

    def close(self):
        """Switch everything off and release the GPIO pins. Safe to call more than once."""
        if self._closed:
            return
        for led in self._leds.values():
            try:
                led.off()
            except Exception:
                pass
        self._closed = True
        for led in self._leds.values():
            try:
                led.close()
            except Exception:
                pass
        self._leds = {}

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
