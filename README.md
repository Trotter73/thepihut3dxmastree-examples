#3dxmastree #pihut3dxmastree #thepihut3dxmastree

# 🎄 The Pi Hut 3D Xmas Tree: effects, schedule and web page

Code for [The Pi Hut 3D Xmas Tree for Raspberry Pi](https://thepihut.com/products/3d-xmas-tree-for-raspberry-pi), the
version with 25 red LEDs, each on its own GPIO pin. (The RGB version has addressable LEDs on SPI and needs different code.)

The repository started as a collection of example scripts that Pi Hut customers posted in the product's comment section.
They are all still here, tidied up and credited, along with some new effects, as one program that:

* plays the effects as a shuffled show
* switches the tree on and off by itself at set times (no cron needed)
* has a small web page for changing the settings from your phone
* shuts down cleanly when you press Ctrl+C or stop the service

## Quick start

You need Python 3 and [gpiozero](https://gpiozero.readthedocs.io/), which comes with Raspberry Pi OS (otherwise
`sudo apt install python3-gpiozero`). The tree's pins are on the Pi's GPIO header, so your user needs to be in the `gpio`
group (the default `pi` user is).

```bash
git clone https://github.com/p10tyr/thepihut3dxmastree-examples.git   # or the URL of your own fork
cd thepihut3dxmastree-examples
python3 main.py
```

Then open `http://<your-pi-address>:8080/` (for example `http://raspberrypi.local:8080/`). Press Ctrl+C to stop.

Some other ways to run it:

```bash
python3 main.py --list              # list the effects
python3 main.py --effect snowfall   # run just one effect until Ctrl+C (no schedule, no web page)
python3 main.py --no-web            # no web page
python3 main.py --port 8000         # web page on another port
```

If it says it could not set up the GPIO pins, another copy is probably still running (for example the service, or an old
script left running from cron). Stop it first.

## Starting at boot

Run the installer from the folder you cloned, as your normal user (it uses `sudo` itself):

```bash
./install-service.sh
```

It fills in your username and the folder path in `xmastree.service`, installs it as a systemd service and starts it, so it
also runs at every boot. Nothing else needs editing. The user must be in the `gpio` group (the default Raspberry Pi OS
user is).

Check on it with `systemctl status xmastree` or `journalctl -u xmastree -f`, restart it with `sudo systemctl restart xmastree`
and stop it with `sudo systemctl stop xmastree` (the LEDs go off and the pins are released).

If you already start it another way (a crontab `@reboot` line, `rc.local`, or a service you set up by hand), remove that
first so two copies don't fight over the pins. The installer stops with a message if it finds another service that runs
the same `main.py`.

To install it by hand instead, edit `User=`, `WorkingDirectory=` and `ExecStart=` in `xmastree.service`, copy it to
`/etc/systemd/system/`, then run `sudo systemctl daemon-reload` and `sudo systemctl enable --now xmastree`.

## The web page

The page lets you:

* choose when the tree is lit: follow up to four active periods a day (default 09:00 to 22:30, using the Pi's local
  time; a period can cross midnight), or force it always on or always off. Settings saved by an older version, with a single
  start and end time, are converted automatically
* set the brightness, and make the tree dim gradually over the last hour (or any number of minutes) of each period
* choose which effects are in the shuffle, or show just one
* set how long each effect plays for
* set the message that the `morse` effect flashes on the star
* skip to the next effect

Changes take effect straight away and are saved in `schedule.json` next to `main.py` (git ignores it). The current state is also
available as JSON at `/api/status`.

There is **no password**, so keep the Pi on your home network and don't forward the port from your router. The page can't
shut the Pi down or run anything except these settings. It replaces the old PHP/lighttpd interface, which needed `sudo`
rules for the web server user.

## Effects

| Effect | What it does |
| --- | --- |
| `twinkle` | Every LED gets a new random brightness ten times a second (the original Pi Hut example) |
| `breathe` | The whole tree slowly fades up and down together |
| `random_glow` | Each LED glides to a new random brightness every couple of seconds, joining in one by one |
| `cascade` | LEDs switch on one at a time down the tree in a spiral, then off again |
| `spinning` | Two neighbouring branches are lit and the pair turns round the tree |
| `spiral` | LEDs light one by one in a spiral from top to bottom, then go out in a spiral back up |
| `random_flicker` | LEDs blink on and off at random while the star flickers |
| `fill_down` / `fill_up` | The tree fills with light ring by ring from the top (or bottom), then goes out and repeats |
| `chase_sides` / `chase_sides_reverse` | One face of the tree at a time lights up, going round in either direction |
| `morse` | Flashes a message in Morse code on the star while the rest of the tree glows softly |
| `snowfall` | Snowflakes of light drift down the faces of the tree |
| `comet` | A bright comet with a long tail spirals down the tree and starts again at the top |
| `ripple` | A flash at the star runs down the tree ring by ring |
| `spiral_wave` | A wave of brightness circles the tree while sliding down it |
| `candlelight` | Every LED flickers softly like a candle flame |
| `heartbeat` | The whole tree pulses like a heartbeat |
| `countdown` | Advent countdown: the 24 LEDs below the star are the days to Christmas, and one goes out each day (bottom ring first). On Christmas Day and for twelve days after, the tree sparkles. At other times it flickers like candlelight |

The first twelve come from the original example scripts (see Credits). The last seven are new.

### Writing your own

An effect is a function `effect(tree, stop)` in the `effects/` folder, registered in `effects/__init__.py`.

* `tree.set(pin, brightness)` sets one LED (0 is off, 1 is full). `tree.set_many(pins, b)`, `tree.fill(b)` and `tree.off()` do
  groups. Brightness is "how bright it looks", and the tree applies a gamma curve so fades look smooth.
* `stop.sleep(seconds)` waits, and returns `False` when the effect should finish. Use it instead of `time.sleep` so the effect
  stops promptly when the time is up, a setting changes or the program shuts down.
* `for t in stop.frames(30):` runs a loop 30 times a second, with `t` the seconds since the effect started, until it should finish.
* `stop.setting("name", default)` reads a setting from the web page.
* `xmastree/layout.py` has the pin groups: `STAR`, `LEDS`, `RINGS`, `SIDES`, `BRANCHES`.

```python
import math
from xmastree.layout import LEDS, STAR

def pulse_star(tree, stop):
    """The star pulses while the rest of the tree is dark."""   # shown by `python3 main.py --list`
    for t in stop.frames(30):
        tree.set(STAR, 0.5 + 0.5 * math.sin(t * 3))
```

Try it with `python3 main.py --effect pulse_star` once it is added to `EFFECTS`.

## How the tree is wired

There are 25 LEDs: the star on GPIO 2 and 24 more on GPIO 4 to 27. (GPIO 3 is not used.) The code in `xmastree/layout.py` groups
them like this, based on the pin lists in the original scripts, which all agree:

* four **branches** of six LEDs, top to bottom
* six **rings** of four LEDs, one from each branch at the same row, so ring 1 is at the top and ring 6 at the bottom
* eight **faces** of three LEDs, two on each branch, listed top to bottom and in order round the tree

`SIDES` and `BRANCHES` both run clockwise when seen from above (tested on a real tree), so `chase_sides`, `snowfall`,
`spiral_wave`, `comet` and `spinning` go clockwise, and `chase_sides_reverse` goes anticlockwise. The original script's comment called
this direction anticlockwise, but it isn't. If an effect goes the wrong way round on your tree, reverse those two lists in
`xmastree/layout.py`.

### Checking your tree: identify.py

Stop the service first, then:

```bash
python3 identify.py            # step through the LEDs one at a time and see which is which
python3 identify.py 4 5 27     # light just these GPIO numbers
python3 identify.py --test     # self test: each LED, all off, all on, fade up and down
python3 identify.py --table    # print each LED's GPIO number, sticker number and header pin as it lights
python3 identify.py --order    # one face at a time, round and round
python3 identify.py --rings    # ring by ring, top to bottom
```

This replaces `diagnostics.py`, `led-finder.py` and `ledtester.py`.

## Smoother LEDs with pigpio (optional)

The brightness effects use software PWM, which gpiozero provides on any pin and which works fine out of the box. If you see
flicker (it often shows up on camera before it does by eye), the pigpio pin factory is more accurate. **Only try this if you
actually have a problem**: it needs extra software, and it isn't available everywhere (pigpio doesn't work on the Pi 5, and
your Raspberry Pi OS release may not package it).

1. Install it and start its daemon:

   ```bash
   sudo apt install python3-pigpio pigpio
   sudo systemctl enable --now pigpiod
   ```

2. Try it by hand first, with the xmastree service stopped:

   ```bash
   GPIOZERO_PIN_FACTORY=pigpio python3 main.py
   ```

3. If that works, edit `xmastree.service`: uncomment the `Environment=GPIOZERO_PIN_FACTORY=pigpio` line **and** the two
   `pigpiod.service` lines in the `[Unit]` section (so the tree starts after the daemon at boot), then run
   `sudo systemctl daemon-reload` and `sudo systemctl restart xmastree.service`.

If the service won't start after enabling it, look at `journalctl -u xmastree.service -n 20 --no-pager`:

* *"Can't connect to pigpio"* or *connection refused*: `pigpiod` isn't running. Check `systemctl status pigpiod`, and make sure the
  `After=` and `Wants=` lines are uncommented.
* *"No module named pigpio"* or `pigpiod` not found: it isn't installed, or your OS doesn't provide it. Comment the `Environment=`
  line out again, and the tree will use the default software PWM.

The software PWM frequency and the gamma value are at the top of `xmastree/tree.py`.

## Clean shutdown

Ctrl+C, `kill`, a closed terminal and `systemctl stop` all make the program stop what it is doing within a fraction of a second,
switch the LEDs off, free the GPIO pins and exit with a success status (so systemd doesn't restart it). Press Ctrl+C a second
time if you ever need to force it.

## Files

| | |
| --- | --- |
| `main.py` | Starts everything |
| `effects/` | The effects, and the list of them in `__init__.py` |
| `xmastree/` | The LED driver, pin layout, schedule and settings, web page, and the loop that runs the effects |
| `identify.py` | Tools for checking the LEDs |
| `xmastree.service` | systemd unit to start it at boot |
| `schedule.json` | Your saved settings (created the first time you save; not in git) |

## Credits

The original examples came from The Pi Hut's product comments and were collected here by the repository's author, who asked for
full credits to be kept:

* **twinkle**: the original example from The Pi Hut
* **breathe**: `fade.py` (the original author isn't recorded)
* **random_glow**: Kjetil, from a Pi Hut comment
* **cascade**: Dj, from a Pi Hut comment (Dj also worked out which pin is which LED, which `identify.py --table` still uses)
* **spinning**: `spinning-simple.py` (the original author isn't recorded)
* **spiral, random_flicker, fill_down, fill_up, chase_sides, chase_sides_reverse**: Glyn Morgan, "multi_random_function" version
  Final-3, 02/12/17. His version also had an optional shutdown button between GPIO 3 and ground. That's no longer part of the
  code, but the pin is still free if you want to add one
* **morse**: `morsecode.py` (the original author isn't recorded)
* The pin table in `identify.py` is from `ledtester.py`
* Andy Piper ([@andypiper](https://github.com/andypiper)) updated the scripts for Raspberry Pi OS Bullseye and Python 3 in 2021

Thanks to everyone who posted their code.

## Other 3D Xmas tree projects

* https://github.com/davesteele/pihut-xmas-asyncio
* https://github.com/rendzina/XmasTree (3D RGB examples)
* https://github.com/mcrigby/rgbxmastree (runs on .NET using a NuGet package)
* https://gist.github.com/rbnpi/5f5e9356e627d1cbc52086efbb56456c

For the RGB tree, one commenter on The Pi Hut's site ran it from an ESP8266 with [WLED](https://github.com/Aircoookie/WLED)
(the APA102 build), which gives you lots of effects and a phone app with no Raspberry Pi involved.

## Contributing

New effects are welcome. Add a function to the `effects/` folder (see "Writing your own"), register it in `effects/__init__.py`,
and credit anyone whose code you built on. You can also open an issue labelled `more-examples`, and there is
[a wiki](https://github.com/p10tyr/thepihut3dxmastree-examples/wiki) with more examples.

## History

* **Rewrite:** the standalone scripts became one program with a schedule, a Python web page and clean shutdown. The PHP web
  interface, the `3dxmas.sh` menu and the duplicate diagnostic scripts were removed, and the file names no longer contain spaces.
* **2024:** README updated for the repository's new name and Python 3.
* **2021:** updated for Raspberry Pi OS Bullseye and Python 3 (see Credits).
