#!/usr/bin/env python3
"""
Run the Pi Hut 3D Xmas tree: a shuffled show of effects, switched on and off by a schedule, with a
small web page for changing the settings. See README.md.

    python3 main.py                  the full thing (schedule + web page on port 8080)
    python3 main.py --effect NAME    just run one effect until you press Ctrl+C
    python3 main.py --list           show the effects
"""
import argparse
import sys
from pathlib import Path

from effects import EFFECTS
from xmastree.control import Shutdown
from xmastree.runner import run
from xmastree.schedule import Schedule
from xmastree.tree import Tree
from xmastree.web import start_web_server

DEFAULT_SETTINGS = Path(__file__).with_name("schedule.json")


def main(argv=None, pin_factory=None):
    parser = argparse.ArgumentParser(description="Pi Hut 3D Xmas tree")
    parser.add_argument("--list", action="store_true", help="list the effects and exit")
    parser.add_argument("--effect", metavar="NAME", help="run just this effect (no schedule, no web page)")
    parser.add_argument("--port", type=int, default=8080, help="web page port (default 8080)")
    parser.add_argument("--no-web", action="store_true", help="don't start the web page")
    parser.add_argument("--settings", type=Path, default=DEFAULT_SETTINGS, help="settings file (default schedule.json)")
    args = parser.parse_args(argv)

    if args.list:
        for name, effect in EFFECTS.items():
            summary = (effect.__doc__ or "").strip().splitlines()
            print("%-22s %s" % (name, summary[0] if summary else ""))
        return 0

    if args.effect and args.effect not in EFFECTS:
        print("No effect called %r. Try: python3 main.py --list" % args.effect, file=sys.stderr)
        return 2

    shutdown = Shutdown()
    shutdown.install_signal_handlers()

    try:
        tree = Tree(pin_factory)
    except Exception as e:
        print("Could not set up the GPIO pins (is another copy of the program already running?): %s" % e,
              file=sys.stderr)
        return 1

    server = None
    try:
        if args.effect:
            run({args.effect: EFFECTS[args.effect]}, tree, shutdown)
        else:
            schedule = Schedule(args.settings)
            if not args.no_web:
                try:
                    server = start_web_server(schedule, effect_names=EFFECTS.keys(), port=args.port)
                    print("Web page on port %d" % args.port, flush=True)
                except OSError as e:
                    print("Web page not started (port %d: %s)" % (args.port, e), file=sys.stderr)
            run(EFFECTS, tree, shutdown, schedule=schedule)
    except KeyboardInterrupt:
        pass  # a second Ctrl+C: stop waiting and just tidy up
    finally:
        if server:
            server.stop()
        tree.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
