"""New effects where light moves round or down the tree."""
import math
import random

from xmastree.anim import star_glow
from xmastree.layout import RINGS, SIDES, STAR

PATH = [pin for ring in RINGS for pin in ring]  # a spiral path through all 24 LEDs, top to bottom


def snowfall(tree, stop):
    """Snowflakes of light drift down the faces of the tree."""
    flakes = []  # [side index, start time, speed in LEDs per second]
    next_spawn = 0.0
    for t in stop.frames(30):
        if t >= next_spawn and len(flakes) < 6:
            flakes.append((random.randrange(len(SIDES)), t, random.uniform(2.0, 3.5)))
            next_spawn = t + random.uniform(0.2, 0.6)
        flakes = [f for f in flakes if (t - f[1]) * f[2] < 3.5]
        for k, side in enumerate(SIDES):
            for j, pin in enumerate(side):
                level = 0.1
                for side_index, start, speed in flakes:
                    if side_index == k:
                        position = (t - start) * speed - 0.5  # a flake enters just above the top LED
                        level = max(level, 1 - abs(position - j) / 0.9)
                tree.set(pin, level)
        star_glow(tree, t, low=0.4)


def comet(tree, stop, speed=12.0, trail=7.0):
    """A bright comet with a long fading tail spirals down the tree and starts again at the top."""
    n = len(PATH)
    for t in stop.frames(40):
        position = t * speed
        for i, pin in enumerate(PATH):
            behind = (position - i) % n  # how many LEDs behind the comet's head this one is
            tree.set(pin, max(0.0, 1 - behind / trail) ** 2)
        star_glow(tree, t)


def ripple(tree, stop, period=2.4):
    """A flash at the star runs down the tree ring by ring, over and over."""
    for t in stop.frames(30):
        cycle_time = t % period
        tree.set(STAR, max(0.25, 1 - cycle_time / 0.5))
        for row, ring in enumerate(RINGS):
            since = cycle_time - row * 0.18  # time since the flash reached this ring
            level = 0.0 if since < 0 else max(0.0, 1 - since / 0.8) ** 2
            tree.set_many(ring, level)


def spiral_wave(tree, stop):
    """A wave of brightness circles the tree while sliding down it."""
    n = len(SIDES)
    for t in stop.frames(30):
        for k, side in enumerate(SIDES):
            for j, pin in enumerate(side):
                phase = k / n + j * 0.12
                wave = 0.5 + 0.5 * math.sin(2 * math.pi * (0.35 * t - phase))
                tree.set(pin, 0.04 + 0.96 * wave ** 3)
        star_glow(tree, t)
