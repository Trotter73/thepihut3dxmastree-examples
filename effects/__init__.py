"""
Every effect is a function `effect(tree, stop)`. It should run until `stop()` is true (or `stop.sleep()`
returns False) and then return. Add new ones to EFFECTS below: the name is what shows on the web page
and in schedule.json, and the first line of the docstring is shown by `python3 main.py --list`.
"""
from effects.ambient import candlelight, heartbeat
from effects.advent import countdown
from effects.morse_code import morse
from effects.motion import comet, ripple, snowfall, spiral_wave
from effects.originals import (breathe, cascade, chase_sides, chase_sides_reverse, fill_down, fill_up,
                               random_flicker, random_glow, spinning, spiral, twinkle)

EFFECTS = {f.__name__: f for f in [
    # from the original examples
    twinkle, breathe, random_glow, cascade, spinning,
    spiral, random_flicker, fill_down, fill_up, chase_sides, chase_sides_reverse, morse,
    # new
    snowfall, comet, ripple, spiral_wave, candlelight, heartbeat, countdown,
]}
