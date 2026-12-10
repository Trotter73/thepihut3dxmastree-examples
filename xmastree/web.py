import html
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

from xmastree.schedule import MAX_PERIODS, Schedule

PAGE = """<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Red Xmas Tree</title>
<style>
body{{font-family:sans-serif;max-width:28em;margin:1.5em auto;padding:0 1em}}
.status{{padding:.6em;border-radius:.4em;background:{bg};color:#fff;text-align:center}}
fieldset{{margin:1em 0;border:1px solid #ccc;border-radius:.4em}}
label{{display:block;margin:.5em 0}} input[type=number]{{width:4.5em}}
button{{padding:.5em 1.2em;margin:.5em .5em .5em 0}}
.err{{color:#b00}} .fx{{columns:2}} .fx label{{break-inside:avoid;margin:.2em 0}}
.hint{{color:#666;font-size:.9em}} input[type=text]{{width:100%;box-sizing:border-box}}
</style></head><body>
<h2>&#127876; Red Xmas Tree</h2>
<p class="status">Tree is currently {status}{playing}</p>
{error}
<form method="post" action="/save">
<fieldset><legend>When</legend>
<label><input type="radio" name="mode" value="auto" {c_auto}> Follow the active periods</label>
<label><input type="radio" name="mode" value="on" {c_on}> Always on</label>
<label><input type="radio" name="mode" value="off" {c_off}> Always off</label>
<p>Active periods:</p>
{period_rows}
<p class="hint">Leave a row empty to not use it. A period can run past midnight.</p>
</fieldset>
<fieldset><legend>Brightness</legend>
<label>Level <input type="range" name="brightness" min="5" max="100" value="{brightness}"
 oninput="bv.textContent=this.value+'%'"> <span id="bv">{brightness}%</span></label>
<label>Dim over the last <input type="number" name="dim_ramp" min="0" max="600" value="{dim_ramp}"> minutes
 of a period down to <input type="number" name="dim_to" min="5" max="100" value="{dim_to}">% (0 minutes = no dimming)</label>
</fieldset>
<fieldset><legend>Effects</legend>
<label>Show <select name="pinned">{pinned_options}</select></label>
<label>Change effect every <input type="number" name="min_time" min="5" max="3600" value="{min_time}">
 to <input type="number" name="max_time" min="5" max="3600" value="{max_time}"> seconds</label>
<label>Morse code message (flashed on the star)
 <input type="text" name="morse_message" maxlength="60" value="{morse_message}"></label>
<p>Include in the random shuffle:</p>
<div class="fx">{effect_boxes}</div>
</fieldset>
<button type="submit">Save</button>
</form>
<form method="post" action="/skip"><button type="submit">Skip to next effect</button></form>
</body></html>"""


def _int(form, key, default):
    try:
        return int(form.get(key, [default])[0])
    except ValueError:
        raise ValueError("%s must be a whole number" % key.replace("_", " "))


def _periods_from_form(form):
    periods = []
    for i in range(1, MAX_PERIODS + 1):
        start = form.get("start%d" % i, [""])[0].strip()
        end = form.get("end%d" % i, [""])[0].strip()
        if not start and not end:
            continue
        if not start or not end:
            raise ValueError("period %d needs both a start and an end time" % i)
        periods.append({"start": start, "end": end})
    return periods


def make_handler(schedule: Schedule, effect_names):
    effect_names = list(effect_names)

    class Handler(BaseHTTPRequestHandler):
        def _send(self, code, body, ctype="text/html; charset=utf-8"):
            data = body.encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _page(self, error="", code=200):
            s = schedule.state()
            e = html.escape
            pretty = lambda n: e(n.replace("_", " "))
            opts = ['<option value="">Shuffle</option>'] + [
                '<option value="%s"%s>Only: %s</option>' % (e(n), " selected" if s["pinned"] == n else "", pretty(n))
                for n in effect_names]
            boxes = ['<label><input type="checkbox" name="enabled" value="%s"%s> %s</label>' % (
                e(n), "" if n in s["disabled"] else " checked", pretty(n)) for n in effect_names]
            rows = []
            for i in range(MAX_PERIODS):
                p = s["periods"][i] if i < len(s["periods"]) else {"start": "", "end": ""}
                rows.append('<label>%d. From <input type="time" name="start%d" value="%s"> '
                            'to <input type="time" name="end%d" value="%s"></label>'
                            % (i + 1, i + 1, e(p["start"]), i + 1, e(p["end"])))
            self._send(code, PAGE.format(
                status="ON" if s["active"] else "OFF",
                bg="#2a7" if s["active"] else "#777",
                playing=(": " + pretty(s["now_playing"])) if s["now_playing"] and s["active"] else "",
                error='<p class="err">%s</p>' % e(error) if error else "",
                c_auto="checked" if s["mode"] == "auto" else "",
                c_on="checked" if s["mode"] == "on" else "",
                c_off="checked" if s["mode"] == "off" else "",
                period_rows="".join(rows),
                brightness=s["brightness"], dim_ramp=s["dim_ramp"], dim_to=s["dim_to"],
                min_time=s["min_time"], max_time=s["max_time"],
                morse_message=e(s["morse_message"], quote=True),
                pinned_options="".join(opts), effect_boxes="".join(boxes)))

        def do_GET(self):
            if self.path == "/api/status":
                self._send(200, json.dumps(schedule.state()), "application/json")
            elif self.path == "/":
                self._page()
            else:
                self._send(404, "Not found", "text/plain")

        def do_POST(self):
            if self.path not in ("/save", "/skip"):
                self._send(404, "Not found", "text/plain")
                return
            length = min(int(self.headers.get("Content-Length", 0)), 16384)
            form = parse_qs(self.rfile.read(length).decode())
            if self.path == "/skip":
                schedule.bump()
            else:
                get = lambda k, d="": form.get(k, [d])[0]
                try:
                    enabled = set(form.get("enabled", []))
                    schedule.update(
                        mode=get("mode", "auto"), periods=_periods_from_form(form),
                        brightness=_int(form, "brightness", 100), dim_ramp=_int(form, "dim_ramp", 0),
                        dim_to=_int(form, "dim_to", 30), min_time=_int(form, "min_time", 60),
                        max_time=_int(form, "max_time", 90), pinned=get("pinned"),
                        morse_message=get("morse_message"),
                        disabled=[n for n in effect_names if n not in enabled])
                except (ValueError, KeyError) as e:
                    self._page(str(e), 400)
                    return
            self.send_response(303)
            self.send_header("Location", "/")
            self.end_headers()

        def log_message(self, *args):
            pass

    return Handler


class WebServer(ThreadingHTTPServer):
    daemon_threads = True  # a stuck browser connection must never stop the program exiting


def start_web_server(schedule: Schedule, effect_names=(), port=8080, host="0.0.0.0"):
    """Start the web page in a background thread. Call .stop() on the result to shut it down."""
    server = WebServer((host, port), make_handler(schedule, effect_names))
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.1}, daemon=True)
    thread.start()

    def stop():
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)

    server.stop = stop
    return server
