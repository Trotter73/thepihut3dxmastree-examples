"""
Where everything is on the tree.

The tree has 25 red LEDs, each on its own GPIO pin: the star on GPIO 2 and 24 more on GPIO 4 to 27
(GPIO 3 is not used; the old shutdown-button example wired a button to it).

The 24 LEDs form 4 branches. Each branch is 6 LEDs listed top to bottom, so "row n" of the four
branches makes a ring of 4 LEDs at about the same height. Each branch also splits into 2 faces of
3 LEDs (also top to bottom), giving 8 faces round the tree. All of this comes from the pin lists the
original example scripts used, and they all agree with each other.
"""

STAR = 2

# The four branches, top to bottom, in order round the tree. Confirmed to run clockwise (seen from above) on a real tree.
BRANCHES = [
    [11, 5, 8, 12, 6, 7],
    [19, 16, 26, 13, 20, 21],
    [25, 9, 22, 24, 23, 10],
    [27, 17, 4, 18, 15, 14],
]

# The 8 faces of 3 LEDs, top to bottom, in order round the tree (two faces per branch).
# Confirmed to run clockwise (seen from above) on a real tree. If sweeping effects go the wrong
# way round for you, reverse this list. (The original example's comment called this direction
# anticlockwise, but it is clockwise.)
SIDES = [
    [8, 6, 7],
    [11, 5, 12],
    [19, 26, 21],
    [16, 13, 20],
    [25, 24, 23],
    [9, 22, 10],
    [17, 4, 14],
    [27, 18, 15],
]

# Six rings of four LEDs, from the top ring to the bottom ring.
RINGS = [[branch[row] for branch in BRANCHES] for row in range(6)]

# The 24 LEDs without the star, top ring first.
LEDS = [pin for ring in RINGS for pin in ring]

# All 25 LEDs.
ALL = [STAR] + LEDS

# A path through the 24 LEDs from top to bottom, from the original "cascade" example.
CASCADE = [19, 25, 16, 27, 11, 17, 5, 26, 8, 4, 9, 13,
           18, 22, 24, 12, 15, 20, 6, 23, 10, 7, 21, 14]

assert sorted(ALL) == [2] + list(range(4, 28))
assert sorted(CASCADE) == sorted(LEDS) == sorted(p for side in SIDES for p in side)
