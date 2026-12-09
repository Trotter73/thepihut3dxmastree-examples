#!/usr/bin/env python3
"""
Find your way round the tree, and check that every LED works.

Stop the service first so two programs aren't driving the LEDs at once:
    sudo systemctl stop xmastree.service

    python3 identify.py            step through the LEDs one at a time (Enter = next, b = back, q = quit)
    python3 identify.py 4 5 27     light just these GPIO numbers until you press Enter
    python3 identify.py --test     self test: each LED in turn, all off, all on, then fade up and down
    python3 identify.py --table    light each LED for a second and print its GPIO, LED sticker and header pin
    python3 identify.py --order    light one face of 3 LEDs at a time, round and round (Ctrl+C to stop)
    python3 identify.py --rings    light the rings from the top of the tree to the bottom, over and over

Replaces the old diagnostics.py, led-finder.py and ledtester.py (the pin table is from ledtester.py).
"""
import math
import sys
from time import sleep

from xmastree.layout import ALL, RINGS, SIDES
from xmastree.tree import Tree

GPIOS = sorted(ALL)  # 2, 4, 5 ... 27

# GPIO number: (number on the LED's sticker/silkscreen, pin on the Pi's 40-pin header)
PHYSICAL = {
    2: ("LED 25 (star)", 3), 4: ("LED 1", 7), 5: ("LED 7", 29), 6: ("LED 16", 31), 7: ("LED 22", 26),
    8: ("LED 6", 24), 9: ("LED 14", 21), 10: ("LED 8", 19), 11: ("LED 21", 23), 12: ("LED 15", 32),
    13: ("LED 3", 33), 14: ("LED 19", 8), 15: ("LED 2", 10), 16: ("LED 9", 36), 17: ("LED 10", 11),
    18: ("LED 20", 12), 19: ("LED 18", 35), 20: ("LED 17", 38), 21: ("LED 4", 40), 22: ("LED 24", 15),
    23: ("LED 23", 16), 24: ("LED 13", 18), 25: ("LED 5", 22), 26: ("LED 12", 37), 27: ("LED 11", 13),
}


def describe(pin):
    label, header = PHYSICAL[pin]
    return "GPIO %-2d  %-13s header pin %d" % (pin, label, header)


def show(tree, pins):
    tree.off()
    tree.set_many(pins, 1)


def step_through(tree):
    i = 0
    while True:
        pin = GPIOS[i]
        show(tree, [pin])
        answer = input("%s  [Enter = next, b = back, q = quit] " % describe(pin)).strip().lower()
        if answer == "q":
            return
        i = (i - 1) % len(GPIOS) if answer == "b" else (i + 1) % len(GPIOS)


def self_test(tree):
    print("Each LED in turn")
    for pin in GPIOS:
        print("  " + describe(pin))
        show(tree, [pin])
        sleep(0.5)
    print("All off")
    tree.off()
    sleep(1)
    print("All on")
    tree.fill(1)
    sleep(3)
    print("Fading up and down three times")
    for step in range(300):
        tree.fill(0.5 - 0.5 * math.cos(2 * math.pi * step / 100))
        sleep(0.02)
    print("Done. Merry Christmas!")


def table(tree):
    print("%-8s %-14s %s" % ("GPIO", "LED", "Header pin"))
    for pin in GPIOS:
        label, header = PHYSICAL[pin]
        show(tree, [pin])
        print("%-8d %-14s %d" % (pin, label, header), flush=True)
        sleep(1)


def loop_order(tree):
    while True:
        for number, side in enumerate(SIDES, 1):
            print("face %d of %d: GPIO %s" % (number, len(SIDES), side))
            show(tree, side)
            sleep(1.0)


def loop_rings(tree):
    while True:
        for number, ring in enumerate(RINGS, 1):
            print("ring %d of %d (top is 1): GPIO %s" % (number, len(RINGS), ring))
            show(tree, ring)
            sleep(1.0)


def main(argv, pin_factory=None):
    try:
        pins = [int(a) for a in argv] if argv and not argv[0].startswith("--") else None
        if pins is not None and any(p not in ALL for p in pins):
            print("GPIO numbers on the tree are 2 and 4 to 27.", file=sys.stderr)
            return 2
    except ValueError:
        print(__doc__)
        return 2
    modes = {"--test": self_test, "--table": table, "--order": loop_order, "--rings": loop_rings}
    if argv and argv[0].startswith("--") and argv[0] not in modes:
        print(__doc__)
        return 2

    with Tree(pin_factory) as tree:
        try:
            if pins is not None:
                show(tree, pins)
                input("GPIO %s lit. Press Enter to finish. " % ", ".join(map(str, pins)))
            elif argv:
                modes[argv[0]](tree)
            else:
                step_through(tree)
        except (KeyboardInterrupt, EOFError):
            print()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
