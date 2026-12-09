import random
import traceback
from time import monotonic

from xmastree.control import Control


def _fade_out(tree, control, seconds=0.4, steps=8):
    """Quick fade to dark between effects."""
    start = tree.snapshot()
    for i in range(1, steps + 1):
        for pin, level in start.items():
            tree.set(pin, level * (1 - i / steps))
        if not control.sleep(seconds / steps):
            break
    tree.off()


def run(effects, tree, shutdown, schedule=None, min_time=60, max_time=90):
    """
    Run the effects until `shutdown` is requested.

    effects: {name: function(tree, stop)}. With a Schedule they are shuffled, the tree is only lit
    while the schedule says so, and brightness and timing follow its settings (changes take effect
    straight away). Without one they are shuffled for min_time to max_time seconds each; with a
    single effect and no schedule that effect just runs until shutdown.
    """
    wake, quit_event = shutdown.wake, shutdown.quit
    if schedule is not None:
        schedule.on_change = wake.set
    names_all = list(effects)

    def active():
        return schedule is None or schedule.is_active()

    def update_master():
        if schedule is not None:
            tree.master = schedule.master_level()

    def wait_idle(seconds):
        if wake.wait(seconds):
            wake.clear()

    try:
        while not quit_event.is_set():
            if not active():
                tree.off()
                if schedule:
                    schedule.now_playing = ""
                while not quit_event.is_set() and not active():
                    wait_idle(1.0)
                continue

            # Note the settings version BEFORE clearing wake so a change in between is never missed.
            version = schedule.version if schedule else 0
            wake.clear()
            if schedule:
                names, pinned = schedule.pool(names_all)
            else:
                names, pinned = names_all, len(names_all) == 1
            names = list(names)
            if not pinned:
                random.shuffle(names)

            for name in names:
                if quit_event.is_set() or not active() or (schedule and schedule.version != version):
                    break
                if schedule:
                    lo, hi = schedule.min_time, schedule.max_time
                else:
                    lo, hi = min_time, max_time
                deadline = float("inf") if pinned else monotonic() + random.uniform(lo, hi)
                cache = {"at": 0.0, "stop": False}

                def should_stop(deadline=deadline, version=version, cache=cache):
                    now = monotonic()
                    if now - cache["at"] >= 0.2:  # the checks are cheap but not free: do them 5 times a second
                        cache["at"] = now
                        update_master()
                        cache["stop"] = (now >= deadline or not active()
                                         or (schedule is not None and schedule.version != version))
                    return cache["stop"] or quit_event.is_set()

                control = Control(shutdown, should_stop, schedule)
                print("Running " + name, flush=True)
                if schedule:
                    schedule.now_playing = name
                update_master()
                try:
                    effects[name](tree, control)
                except Exception:  # one broken effect shouldn't take the tree down
                    traceback.print_exc()
                    wait_idle(1.0)
                _fade_out(tree, Control(shutdown))
    finally:
        tree.off()
