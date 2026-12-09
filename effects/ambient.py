"""New effects where the whole tree glows or pulses."""
import math
import random

from xmastree.layout import ALL, STAR


def candlelight(tree, stop):
    """Every LED flickers softly like a candle flame."""
    level = {pin: 0.6 for pin in ALL}
    target = dict(level)
    due = {pin: 0.0 for pin in ALL}
    for t in stop.frames(30):
        for pin in ALL:
            if t >= due[pin]:
                target[pin] = random.uniform(0.7, 1.0) if pin == STAR else random.uniform(0.35, 1.0)
                due[pin] = t + random.uniform(0.05, 0.25)
            level[pin] += (target[pin] - level[pin]) * 0.3
            tree.set(pin, level[pin])


def heartbeat(tree, stop, period=1.6):
    """The whole tree pulses like a heartbeat: lub-dub, pause."""
    def bump(x, width):
        return math.exp(-((x / width) ** 2))

    for t in stop.frames(40):
        cycle_time = t % period
        envelope = max(bump(cycle_time - 0.15, 0.06), 0.7 * bump(cycle_time - 0.42, 0.07))
        tree.fill(0.08 + 0.92 * envelope)
