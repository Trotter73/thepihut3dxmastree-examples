import math
import random
from datetime import date

from xmastree.layout import LEDS, RINGS, STAR
from effects.ambient import candlelight


def days_until_christmas(today=None):
    today = today or date.today()
    year = today.year - 1 if (today.month == 1 and today.day <= 6) else today.year
    return (date(year, 12, 25) - today).days


def countdown(tree, stop, today=None):
    """
    Advent countdown: one of the 24 LEDs below the star goes out each day until Christmas.

    The 24 LEDs stand for the days up to Christmas, and the bottom ring goes out first, so the number
    still lit is the number of days left. On Christmas Day, and for twelve days after, the whole tree
    sparkles. At other times of year it shows a candle flicker.
    """
    days = days_until_christmas(today)

    if days > 24 or days < -12:
        return candlelight(tree, stop)

    if days <= 0:
        periods = {pin: random.uniform(0.8, 2.0) for pin in LEDS}
        phases = {pin: random.uniform(0, 2 * math.pi) for pin in LEDS}
        for t in stop.frames(30):
            for pin in LEDS:
                wave = 0.5 + 0.5 * math.sin(2 * math.pi * t / periods[pin] + phases[pin])
                tree.set(pin, 0.05 + 0.95 * wave ** 6)
            tree.set(STAR, 0.8 + 0.2 * math.sin(2 * math.pi * t / 1.5))
        return

    order = [pin for ring in reversed(RINGS) for pin in ring]  # bottom ring goes out first
    out = set(order[:24 - days])
    phases = {pin: random.random() for pin in LEDS}
    for t in stop.frames(30):
        for pin in LEDS:
            if pin in out:
                tree.set(pin, 0)
            else:
                tree.set(pin, 0.7 + 0.3 * math.sin(2 * math.pi * (0.4 * t + phases[pin])))
        tree.set(STAR, 0.7 + 0.3 * math.sin(2 * math.pi * t / 3.0))
