"""Short local-only match brief. The native window owns the Windows hotkey."""
from contextlib import closing
import json
import subprocess
import threading
import time

import reader
import i18n

DEFAULT = dict(enabled=True, key=8, seconds=5)
KEYS = (2, 7, 8, 9, 10)
DURATIONS = (3, 5, 8)


def validate(value):
    if (not isinstance(value, dict) or set(value) != set(DEFAULT)
            or type(value["enabled"]) is not bool
            or type(value["key"]) is not int or value["key"] not in KEYS
            or type(value["seconds"]) is not int or value["seconds"] not in DURATIONS):
        raise ValueError("简报选项无效")
    return value


def load():
    with closing(reader.db()) as db:
        saved = db.execute("SELECT value FROM settings WHERE id='brief'").fetchone()
    if saved:
        try:
            return validate(json.loads(saved[0]))
        except (ValueError, TypeError):
            pass
    return DEFAULT.copy()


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
        minutes, secs = divmod(int(status["sec"]), 60)
        return dict(out, clock=f"{minutes:02}:{secs:02}", age=age, frame=frame,
                    levels=[int(x["lv"]) for x in facts], alive=[int(x["alive"]) for x in facts])
    except (KeyError, IndexError, TypeError, ValueError):
        return dict(out, notice="等待完整的局势数据")


def example(seconds):
    return dict(seconds=seconds, sample=True, map="恐魔园", clock="13:40", age=4,
                frame=[35, 28, 54, -12, 9, 40, 68, 42, 14, 3], levels=[17, 16], alive=[5, 4])


class Controller:
    def __init__(self, monitor):
        self.monitor = monitor
        self.lock = threading.Lock()
        self.config = load()
        self.proc = None
        self.state = "off"

    def status(self):
        with self.lock:
            return dict(config=self.config, state=self.state, keys=KEYS, durations=DURATIONS)

    def start(self):
        with self.lock:
            if self.config["enabled"] and not self.proc:
                self._launch()

    def _launch(self):
        self.state = "starting"
        try:
            child = subprocess.Popen(
                [str(reader.BASE / "Overlay.exe"), "--brief", str(self.config["key"])],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW,
            )
        except OSError:
            self.state = "failed"
            self.monitor.set_local(False)
            return
        self.proc = child
        threading.Thread(target=self._listen, args=(child,), daemon=True, name="brief-hotkey").start()

    def _listen(self, child):
        try:
            for line in child.stdout:
                with self.lock:
                    if self.proc is not child:
                        break
                    event = line.strip()
                    if event == b"ready":
                        self.state = "ready"
                        self.monitor.set_local(True)
                    elif event == b"show" and self.state == "ready":
                        self._send(packet(self.monitor.local_snapshot(), self.config["seconds"]))
                    elif event == b"conflict":
                        self.state = "conflict"
                        break
        except (OSError, ValueError):
            pass
        finally:
            with self.lock:
                if self.proc is child:
                    self.proc = None
                    self.monitor.set_local(False)
                    if self.state != "conflict":
                        self.state = "failed"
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
        self.proc.stdin.write((reader.dump(data) + "\n").encode("utf8"))
        self.proc.stdin.flush()

    def _stop(self):
        child, self.proc = self.proc, None
        self.state = "off"
        if child:
            try:
                child.stdin.close()
            except OSError:
                pass

    def close(self):
        with self.lock:
            self._stop()
            self.monitor.set_local(False)

    def reload(self):
        with self.lock:
            self._apply(load())

    def _apply(self, config):
        restart = config["key"] != self.config["key"]
        self.config = config
        if restart or not config["enabled"]:
            self._stop()
        if not config["enabled"]:
            self.monitor.set_local(False)
        elif not self.proc:
            self._launch()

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
