"""One native host for the independent hotkey brief and persistent scoreboard."""
from contextlib import closing
import json
import subprocess
import threading
import time

import reader
import i18n
from project_paths import OVERLAY

HOTKEY = 8
DEFAULT = dict(enabled=False, key=HOTKEY, seconds=5)
DURATIONS = (3, 5, 8)


def validate(value):
    if (not isinstance(value, dict) or set(value) != set(DEFAULT)
            or type(value["enabled"]) is not bool
            or type(value["key"]) is not int or value["key"] != HOTKEY
            or type(value["seconds"]) is not int or value["seconds"] not in DURATIONS):
        raise ValueError("简报选项无效")
    return value


def from_saved(value):
    """Accept old shortcut choices only while loading or importing a library."""
    if isinstance(value, dict) and type(value.get("key")) is int and value["key"] in (2, 7, 9, 10):
        value = dict(value, key=HOTKEY)
    return validate(value)


def load():
    with closing(reader.db()) as db, db:
        saved = db.execute("SELECT value FROM settings WHERE id='brief'").fetchone()
        if not saved:
            return DEFAULT.copy()
        try:
            previous = json.loads(saved[0])
            config = from_saved(previous)
        except (ValueError, TypeError):
            return DEFAULT.copy()
        if config != previous:
            db.execute("UPDATE settings SET value=? WHERE id='brief' AND value=?",
                       (reader.dump(config), saved[0]))
        return config


def packet(pair, seconds, now=None):
    """Allowlist the latest real tick only. Browser previews and history stay separate."""
    status, raw = pair
    state = status["state"]
    out = dict(seconds=seconds, map=status.get("map", ""))
    if state != "live" or not status.get("frame"):
        out["notice"] = {
            "waiting": "等待新对局",
            "closed": "当前没有进行中的对局",
            "ended": "对局已结束",
            "retry": "等待下一批完整事件",
            "unsupported": "当前地图暂不支持局势分析",
            "opening": "已开门，等待首批局势数据",
        }.get(state, status.get("label") or "等待游戏写入数据")
        return out
    age = int((time.time() if now is None else now) - status["updated"])
    if age < 0 or age >= 60:
        return dict(out, notice="数据已过期，等待游戏继续写入")
    try:
        # One immutable status/payload pair, even when a new batch arrives mid-request.
        game = json.loads(raw)["games"][0]
        facts = [team[-1] for team in game["facts"]]
        frame = status["frame"]
        if len(facts) != 2 or len(frame) != 10 or game["f"][-1] != frame:
            raise ValueError()
        if game.get("blueRight"):
            out["blueRight"] = True
        minutes, secs = divmod(int(status["sec"]), 60)
        return dict(out, clock=f"{minutes:02}:{secs:02}", age=age, frame=frame,
                    levels=[int(x["lv"]) for x in facts], alive=[int(x["alive"]) for x in facts])
    except (KeyError, IndexError, TypeError, ValueError):
        return dict(out, notice="等待完整的局势数据")


def example(seconds):
    return dict(seconds=seconds, sample=True, map="恐魔园", clock="13:40", age=4,
                frame=[35, 28, 54, -12, 9, 40, 68, 42, 14, 3], levels=[17, 16], alive=[5, 4])


def _write(proc, data):
    proc.stdin.write((reader.dump(data) + "\n").encode("utf8"))
    proc.stdin.flush()


class Controller:
    def __init__(self, monitor, hud=None):
        self.monitor = monitor
        self.hud = hud
        self.last_hud = None
        self.hud_key = False
        self.closed = False
        self.lock = threading.Lock()
        self.config = load()
        self.proc = None
        self.state = "off"

    def status(self):
        with self.lock:
            return dict(config=self.config, state=self.state, keys=(HOTKEY,), durations=DURATIONS)

    def start(self):
        with self.lock:
            if self.config["enabled"] and not self.proc and not self.closed:
                self._launch()

    def _launch(self):
        hotkey = self.config["enabled"]
        self.state = "starting" if hotkey else "off"
        try:
            child = subprocess.Popen(
                [str(OVERLAY), "--brief", str(HOTKEY if hotkey else 0)],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW,
            )
        except OSError:
            self.state = "failed" if hotkey else "off"
            self.monitor.set_local(False)
            return
        self.proc = child
        threading.Thread(target=self._listen, args=(child,), daemon=True, name="brief-hotkey").start()

    def _listen(self, child):
        try:
            for line in child.stdout:
                event = line.strip()
                with self.lock:
                    if self.proc is not child:
                        break
                    if event == b"ready" and self.config["enabled"]:
                        self.state = "ready"
                        self.monitor.set_local(True)
                    elif event == b"show" and self.state == "ready":
                        self._send(packet(self.monitor.local_snapshot(), self.config["seconds"]))
                    elif event == b"conflict" and self.config["enabled"]:
                        self.state = "conflict"
                        self.monitor.set_local(False)
                        if self.last_hud is None and not self.hud_key:
                            self._stop("conflict")
                if self.hud and event.startswith(b"hud "):
                    self.hud.native_event(event)
        except (OSError, ValueError):
            pass
        finally:
            with self.lock:
                if self.proc is child:
                    self.proc = None
                    self.last_hud = None
                    self.hud_key = False
                    self.monitor.set_local(False)
                    if self.state != "conflict":
                        self.state = "failed" if self.config["enabled"] else "off"
                    if self.hud:
                        self.hud.disconnected()
            child.stdout.close()
            if not child.stdin.closed:
                child.stdin.close()
            child.wait()

    def _send(self, data):
        if i18n.language() == 'en':
            data = dict(data, english=True)
            for key in ('map', 'notice'):
                if key in data:
                    data[key] = i18n.translate(data[key], 'en')
        _write(self.proc, data)

    def present_hud(self, data, hotkey=False):
        with self.lock:
            if self.closed or (data == self.last_hud and hotkey == self.hud_key):
                return True
            if data is None and not hotkey and self.state in ("off", "conflict"):
                self._stop(self.state)
                return True
            if not self.proc:
                self._launch()
            if not self.proc:
                return False
            try:
                _write(self.proc, dict(kind="hud", panel=data, enabled=hotkey))
            except OSError:
                self._stop("failed" if self.config["enabled"] else "off")
                self.monitor.set_local(False)
                return False
            self.last_hud = data
            self.hud_key = hotkey
            return True

    def _stop(self, state="off"):
        child, self.proc = self.proc, None
        self.last_hud = None
        self.hud_key = False
        self.state = state
        if child:
            try:
                child.stdin.close()
            except OSError:
                pass

    def close(self):
        with self.lock:
            self.closed = True
            self._stop()
            self.monitor.set_local(False)

    def reload(self):
        with self.lock:
            self._apply(load())

    def _apply(self, config):
        self.config = config
        enabled = config["enabled"]
        if not enabled:
            self.monitor.set_local(False)
            if self.last_hud is None and not self.hud_key:
                self._stop()
                return
        if not self.proc and enabled:
            self._launch()
        elif self.proc and (not enabled or self.state not in ("starting", "ready")):
            self.state = "starting" if enabled else "off"
            try:
                _write(self.proc, dict(kind="hotkey", enabled=enabled))
            except OSError:
                self.state = "failed" if enabled else "off"

    def command(self, value):
        with self.lock:
            if value == "preview":
                if self.state != "ready":
                    return {"error": "请先启用可用的快捷键"}
                try:
                    self._send(example(self.config["seconds"]))
                except OSError:
                    return {"error": "简报浮窗连接中断，请重试"}
            else:
                config = validate(value)
                with closing(reader.db()) as db, db:
                    db.execute("INSERT OR REPLACE INTO settings VALUES ('brief',?)", (reader.dump(config),))
                self._apply(config)
        return self.status()
