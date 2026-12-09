"""Morse code on the star. Based on morsecode.py from the original repository (author not recorded)."""
from xmastree import morse as code
from xmastree.layout import LEDS, STAR

UNIT = 0.2  # seconds; a dot is one unit, a dash is three


def morse(tree, stop):
    """Flashes a message in Morse code on the star while the rest of the tree glows softly. Set the message on the web page."""
    tree.set_many(LEDS, 0.25)
    while True:
        message = code.clean(stop.setting("morse_message", code.DEFAULT_MESSAGE)) or code.DEFAULT_MESSAGE
        for word in message.split(" "):
            for letter in word:
                for symbol in code.CODE[letter]:
                    tree.set(STAR, 1)
                    if not stop.sleep(UNIT if symbol == "." else 3 * UNIT):
                        return
                    tree.set(STAR, 0)
                    if not stop.sleep(UNIT):
                        return
                if not stop.sleep(2 * UNIT):  # 3 units between letters (one was already waited)
                    return
            if not stop.sleep(4 * UNIT):  # 7 units between words
                return
        if not stop.sleep(2.0):
            return
