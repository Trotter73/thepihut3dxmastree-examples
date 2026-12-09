import math
import random
from time import monotonic

from xmastree.layout import STAR


def star_glow(tree, t, low=0.55, period=3.0):
    """Let the star pulse gently between `low` and full brightness."""
    tree.set(STAR, low + (1 - low) * (0.5 + 0.5 * math.sin(2 * math.pi * t / period)))


class StarFlicker:
    """Flickers the star at random about ten times a second. Call it as often as you like."""

    def __init__(self, tree):
        self._tree = tree
        self._last = 0.0

    def __call__(self):
        now = monotonic()
        if now - self._last >= 0.1:
            self._last = now
            self._tree.set(STAR, random.uniform(0.3, 1.0))
