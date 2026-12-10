import json
import os
import threading
from datetime import datetime, time
from pathlib import Path

from xmastree import morse

MODES = ("auto", "on", "off")
MAX_PERIODS = 4

DEFAULTS = {
    "mode": "auto",        # auto = follow the active periods, on = always lit, off = always dark
    "periods": [{"start": "09:00", "end": "22:30"}],   # when the star is lit in "auto" mode
    "brightness": 100,     # percent
    "dim_ramp": 60,        # minutes before a period ends over which the tree gradually dims (0 = off)
    "dim_to": 30,          # percent of the brightness setting reached when the period ends
    "min_time": 60,        # each effect runs for a random time between min_time and max_time seconds
    "max_time": 90,
    "pinned": "",          # name of one effect to run on its own ("" = shuffle)
    "disabled": [],        # names of effects left out of the shuffle
    "morse_message": morse.DEFAULT_MESSAGE,
}


def parse_hhmm(value) -> time:
    return datetime.strptime(str(value).strip(), "%H:%M").time()


def _secs(t: time) -> int:
    return t.hour * 3600 + t.minute * 60 + t.second


def _in_period(t: time, start: time, end: time) -> bool:
    if start < end:
        return start <= t < end
    return t >= start or t < end  # period spans midnight


def _migrate(data):
    """Settings saved before active periods existed have a single "start" and "end": make them one period."""
    data = dict(data)
    if "periods" not in data and ("start" in data or "end" in data):
        data["periods"] = [{"start": data.get("start", "09:00"), "end": data.get("end", "22:30")}]
    data.pop("start", None)
    data.pop("end", None)
    return data


def _clean_periods(periods):
    cleaned = []
    for p in periods:
        start, end = parse_hhmm(p["start"]), parse_hhmm(p["end"])
        if start == end:
            raise ValueError("a period's start and end times must be different")
        cleaned.append({"start": start.strftime("%H:%M"), "end": end.strftime("%H:%M")})
    if not cleaned:
        raise ValueError("at least one active period is needed")
    if len(cleaned) > MAX_PERIODS:
        raise ValueError("at most %d active periods" % MAX_PERIODS)
    return cleaned


def _clean(settings: dict) -> dict:
    """Validate a complete settings dict and return a normalised copy. Raises ValueError."""
    s = dict(settings)
    if s["mode"] not in MODES:
        raise ValueError("mode must be one of: " + ", ".join(MODES))
    try:
        s["periods"] = _clean_periods(s["periods"])
    except (KeyError, TypeError) as e:
        raise ValueError("bad active period: %s" % e)
    ranges = {"brightness": (5, 100), "dim_ramp": (0, 600), "dim_to": (5, 100),
              "min_time": (5, 3600), "max_time": (5, 3600)}
    for key, (lo, hi) in ranges.items():
        s[key] = int(s[key])
        if not lo <= s[key] <= hi:
            raise ValueError("%s must be between %d and %d" % (key.replace("_", " "), lo, hi))
    if s["max_time"] < s["min_time"]:
        raise ValueError("the longest effect time must not be less than the shortest")
    s["pinned"] = str(s["pinned"])
    s["disabled"] = sorted(set(str(x) for x in s["disabled"]))
    s["morse_message"] = morse.clean(s["morse_message"])
    if not s["morse_message"]:
        raise ValueError("the Morse message needs at least one letter or number")
    return s


class Schedule:
    """
    All the tree's user settings: when it is lit, how bright, which effects run and for how long.

    Settings live in a small JSON file so they survive restarts, and can be changed at any time
    (the web page does this). `version` goes up on every change so the effect loop notices, and
    `on_change`, if set, is called so it can wake up straight away.
    """

    def __init__(self, path, on_change=None):
        self.path = Path(path)
        self.on_change = on_change
        self._lock = threading.RLock()
        self.version = 0
        self.now_playing = ""
        self.settings = json.loads(json.dumps(DEFAULTS))
        self._load()

    def _load(self):
        try:
            data = _migrate(json.loads(self.path.read_text()))
            merged = dict(self.settings)
            merged.update({k: v for k, v in data.items() if k in DEFAULTS})
            self.settings = _clean(merged)
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass  # missing or bad file: keep defaults

    def get(self, name, default=None):
        with self._lock:
            return self.settings.get(name, default)

    def __getattr__(self, name):
        # allows schedule.mode, schedule.brightness ...
        if name != "settings" and name in DEFAULTS:
            return self.settings[name]
        raise AttributeError(name)

    def update(self, **changes):
        """Change one or more settings. Raises ValueError (and changes nothing) if anything is invalid."""
        unknown = set(changes) - set(DEFAULTS)
        if unknown:
            raise ValueError("unknown setting: " + ", ".join(sorted(unknown)))
        with self._lock:
            merged = dict(self.settings)
            merged.update(changes)
            self.settings = _clean(merged)
            self.version += 1
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.settings, indent=2))
            os.replace(tmp, self.path)
        self._changed()

    def bump(self):
        """Make the effect loop move on to a new effect straight away."""
        with self._lock:
            self.version += 1
        self._changed()

    def _changed(self):
        if self.on_change:
            self.on_change()

    def is_active(self, now=None) -> bool:
        with self._lock:
            mode, periods = self.settings["mode"], list(self.settings["periods"])
        if mode == "on":
            return True
        if mode == "off":
            return False
        t = (now or datetime.now()).time()
        return any(_in_period(t, parse_hhmm(p["start"]), parse_hhmm(p["end"])) for p in periods)

    def master_level(self, now=None) -> float:
        """Brightness multiplier (0 to 1) right now: the brightness setting, eased down towards the end of the active period."""
        with self._lock:
            s = json.loads(json.dumps(self.settings))
        level = s["brightness"] / 100
        if s["mode"] == "auto" and s["dim_ramp"] > 0:
            now = now or datetime.now()
            t = now.time()
            lefts = [(_secs(parse_hhmm(p["end"])) - _secs(t)) % 86400 for p in s["periods"]
                     if _in_period(t, parse_hhmm(p["start"]), parse_hhmm(p["end"]))]
            ramp = s["dim_ramp"] * 60
            if lefts and 0 < max(lefts) < ramp:
                floor = s["dim_to"] / 100
                level *= floor + (1 - floor) * (max(lefts) / ramp)
        return level

    def pool(self, all_names):
        """(effect names to run, pinned?) given the settings."""
        with self._lock:
            pinned, disabled = self.settings["pinned"], set(self.settings["disabled"])
        if pinned in all_names:
            return [pinned], True
        names = [n for n in all_names if n not in disabled]
        return (names or list(all_names)), False

    def state(self) -> dict:
        with self._lock:
            d = json.loads(json.dumps(self.settings))
        d["active"] = self.is_active()
        d["now_playing"] = self.now_playing
        d["level"] = round(self.master_level(), 3)
        return d
