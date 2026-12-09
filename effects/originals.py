"""
The effects from the original example scripts in this repository, tidied up and moved onto the
shared tree/stop interface so they can run in the shuffle, on the schedule, and stop cleanly.

Credits (as in the original repository):
  twinkle                    the original Pi Hut example
  breathe                    fade.py (author not recorded)
  random_glow                Kjetil, from a comment on The Pi Hut site
  cascade                    Dj, from a comment on The Pi Hut site (who also mapped the pins to LEDs)
  spinning                   spinning-simple.py (author not recorded)
  spiral, random_flicker,    Glyn Morgan, "multi_random_function" version Final-3, 02/12/17
  fill_down, fill_up,
  chase_sides, chase_sides_reverse
"""
import math
import random

from xmastree.anim import StarFlicker
from xmastree.layout import ALL, BRANCHES, CASCADE, LEDS, RINGS, SIDES, STAR

STAR_STEADY = 0.7


def _reset(tree, star=STAR_STEADY):
    tree.set_many(LEDS, 0)
    tree.set(STAR, star)


def twinkle(tree, stop):
    """Every LED gets a new random brightness ten times a second."""
    for _ in stop.frames(10):
        for pin in ALL:
            tree.set(pin, random.random())


def breathe(tree, stop):
    """The whole tree slowly fades up and down together."""
    for t in stop.frames(30):
        tree.fill(0.5 - 0.5 * math.cos(2 * math.pi * t / 4.0))


def random_glow(tree, stop):
    """Each LED glides to a new random brightness every couple of seconds, joining in one by one."""
    target = {pin: 0.0 for pin in ALL}
    current = {pin: 0.0 for pin in ALL}
    due = {pin: random.uniform(0, 6) for pin in ALL}
    for t in stop.frames(30):
        for pin in ALL:
            if t >= due[pin]:
                target[pin] = random.random()
                due[pin] = t + random.uniform(1.5, 2.5)
            current[pin] += (target[pin] - current[pin]) * 0.08
            tree.set(pin, current[pin])


def cascade(tree, stop):
    """LEDs switch on one at a time down the tree in a spiral, then off again in the same order."""
    _reset(tree)
    while True:
        for level in (1, 0):
            for pin in CASCADE:
                if not stop.sleep(0.1):
                    return
                tree.set(pin, level)


def spinning(tree, stop):
    """Two neighbouring branches are lit and the pair turns round the tree."""
    _reset(tree)
    step = 0
    while True:
        lit = {step % 4, (step + 1) % 4}
        for index, branch in enumerate(BRANCHES):
            tree.set_many(branch, 1 if index in lit else 0)
        step += 1
        if not stop.sleep(0.5):
            return


def spiral(tree, stop):
    """LEDs light one by one in a spiral from the top to the bottom, then go out in a spiral back up."""
    flicker = StarFlicker(tree)
    tree.set_many(LEDS, 0)
    while True:
        for rings, level in ((RINGS, 1), (reversed(RINGS), 0)):
            for ring in rings:
                for pin in ring:
                    flicker()
                    tree.set(pin, level)
                    if not stop.sleep(0.03):
                        return
            if not stop.sleep(0.05):
                return


def random_flicker(tree, stop):
    """LEDs blink on and off at random while the star flickers."""
    flicker = StarFlicker(tree)
    tree.set_many(LEDS, 0)
    for _ in stop.frames(50):
        flicker()
        tree.set(random.choice(LEDS), 1)
        tree.set(random.choice(LEDS), 0)


def _fill(tree, stop, rings):
    flicker = StarFlicker(tree)
    while True:
        tree.set_many(LEDS, 0)
        if not stop.sleep(0.05):
            return
        for ring in rings:
            flicker()
            tree.set_many(ring, 1)
            if not stop.sleep(0.125):
                return


def fill_down(tree, stop):
    """The tree fills with light ring by ring from the top, then everything goes out and it repeats."""
    _fill(tree, stop, RINGS)


def fill_up(tree, stop):
    """The tree fills with light ring by ring from the bottom, then everything goes out and it repeats."""
    _fill(tree, stop, list(reversed(RINGS)))


def _chase(tree, stop, sides):
    flicker = StarFlicker(tree)
    tree.set_many(LEDS, 0)
    while True:
        for side in sides:
            flicker()
            tree.set_many(side, 1)
            if not stop.sleep(0.075):
                return
            tree.set_many(side, 0)


def chase_sides(tree, stop):
    """One face of the tree at a time lights up, going round and round."""
    _chase(tree, stop, SIDES)


def chase_sides_reverse(tree, stop):
    """One face of the tree at a time lights up, going round the other way."""
    _chase(tree, stop, list(reversed(SIDES)))
