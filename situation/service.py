"""One application owns the monitor. Historical reviews never publish into the live channel."""

from contextlib import closing
from functools import lru_cache
from pathlib import Path
import json
import os
import threading
import time
import uuid

import reader
import i18n
from . import stream

# The inference buffers are shared by all evaluations, never by HTTP readers.
_evaluation = threading.Lock()
_reviews = threading.Lock()
FACTS = (
    "lv",
    "alive",
    "lastReturn",
    "knownChip",
    "sixSec",
    "fortLoss",
    "keepLoss",
    "opening",
    "merc",
    "boss",
    "wave",
    "eta15",
    "advSpan15",
    "spare15",
    "recover3",
    "recover4",
)
SUPPORTED = set(stream.MAPS.values()) - {"经典恐魔园"}


def evaluate(rows, name, version):
    with _evaluation:
        from .core.engine import evaluate as score

        page = score(rows, name, version)
        if not page:
            return None
        game = page["games"][0]
        # Never send input matrices, intermediate predictors or weights to the browser.
        index = {key: page["keys"].index(key) for key in FACTS}
        facts = [[{k: row[i] for k, i in index.items()} for row in team] for team in game["r"]]
        output = {k: game[k] for k in ("key", "map", "win", "end", "ended", "f", "ev", "labels", "logs")}
        output.update(facts=facts, phases=[r[3] for r in game["shared"]])
        return dict(games=[output], dims=page["dims"], reason=page["reason"], account=page["account"])


@lru_cache(maxsize=6)
def _read(path, stamp, title, build, date):
    # Read a tracker only from the previously indexed source, never an HTTP path.
    with open(path, "rb") as f:
        if reader.stamp_of(os.fstat(f.fileno())) != stamp:
            raise OSError("录像已更改")
        archive = reader.mpyq.MPQArchive(f, listfile=False)
        blob = archive.read_file("replay.tracker.events")
    if not blob or len(blob) > 32000000:
        raise ValueError("缺少有效事件记录")
    rows = list(reader.protocol.decode_replay_tracker_events(blob))
    page = evaluate(rows, title, build)
    if not page or reader.stamp_of(os.stat(path)) != stamp:
        raise ValueError("无法核对该局事件")
    page["date"] = date
    return page


def review(uid):
    with closing(reader.db()) as c:
        sources = c.execute(
            "SELECT path,stamp,payload FROM files WHERE uid=? AND error='' ORDER BY path", (uid,)
        ).fetchall()
    if not sources:
        return {"error": "没有找到该局录像", "hint": "请刷新对局记录。"}
    valid = False
    best = None
    with _reviews:
        for path, stamp, payload in sources:
            date, title, mode, players, build = json.loads(payload)
            name = stream.MAPS.get(title, title)
            if name not in SUPPORTED:
                return {
                    "error": "该地图暂不支持局势分析",
                    "hint": "目前支持快速和联赛地图，乱斗和训练场暂不支持。",
                }
            try:
                if Path(path).suffix.lower() != ".stormreplay" or reader.stamp_of(os.stat(path)) != stamp:
                    continue
                valid = True
                page = _read(path, stamp, name, build, date)
                if page["games"][0]["ended"]:
                    return page
                if not best or page["games"][0]["end"] > best["games"][0]["end"]:
                    best = page
            except (ImportError, OSError) as exc:
                if isinstance(exc, ImportError) or getattr(exc, "winerror", 0) in (126, 127, 193):
                    return {
                        "error": "局势组件未能加载",
                        "hint": "请确认程序已经完整解压，使用 64 位版本启动。",
                    }
            except Exception as exc:
                print(i18n.translate("录像分析未完成", i18n.language()), type(exc).__name__, flush=True)
    if best:
        return best
    if valid:
        return {"error": "这局缺少可用的局势事件", "hint": "请检查录像是否完整，或尝试另一场对局。"}
    return {"error": "原录像已移动、修改或删除", "hint": "请在录像管理中检查目录并重新扫描。"}


def idle(enabled):
    return (
        dict(
            enabled=enabled,
            id=uuid.uuid4().hex,
            state="waiting" if enabled else "off",
            label="等待新对局" if enabled else "局势直播已关闭",
            map="",
            frame=None,
            rev="",
            updated=0,
        ),
        b"{}",
    )


class Match:
    def __init__(self, folder, emit):
        self.folder = folder
        self.emit = emit
        self.stream = stream.Tracker()
        self.stamps = {}
        self.lobby = self.name = ""
        self.version = 0
        self.missing = None
        self.payload = b"{}"
        self.status = dict(idle(True)[0], openedAt=0)
        self.publish("loading", "正在读取对局")

    def publish(self, state, label, page=None):
        self.status = dict(self.status, state=state, label=label, map=self.name)
        if page:
            g = page["games"][0]
            page["rev"] = uuid.uuid4().hex
            self.payload = reader.dump(page).encode("utf8")
            self.status.update(
                updated=time.time(), rev=page["rev"], frame=g["f"][-1], sec=(len(g["f"]) - 1) * 5
            )
        self.emit((self.status, self.payload))

    def close(self):
        if self.status["state"] != "ended":
            self.publish("closed", "临时记录已关闭" if self.status["frame"] else "等待新对局")

    def update(self, files):
        from live import decode

        dirty = False
        v = files[stream.LOBBY]
        if v and v[1] and self.stamps.get(stream.LOBBY) != v:
            raw = stream.read_snapshot(self.folder, stream.LOBBY, v)
            try:
                info = decode(raw)
                title = info.get("map", "")
                self.lobby = stream.MAPS.get(title, title)
                self.version = int(info.get("build") or 0)
                dirty = True
            except Exception:
                pass  # Some older lobbies are not supported. Fall back to map events.
            self.stamps[stream.LOBBY] = v
        t = files[stream.TRACKER]
        if t and t[1] and self.stamps.get(stream.TRACKER) != t:
            raw = stream.read_snapshot(self.folder, stream.TRACKER, t)
            if not raw.startswith(self.stream.prefix):
                self.__init__(self.folder, self.emit)
                return
            self.stamps[stream.TRACKER] = t
            dirty = self.stream.feed(raw) or dirty
        if not dirty:
            return
        m = self.lobby or self.stream.guess()
        if not m:
            return self.publish("loading", "等待识别地图")
        if m not in SUPPORTED:
            return self.publish("unsupported", "当前地图暂不支持局势直播")
        self.name = m
        if not self.stream.gate:
            return self.publish("loading", m + " · 等待开门")
        # A batch may end precisely on GatesOpen. Announce it independently
        # of scoring, which needs at least one later tick. A completed file
        # reappearing after cleanup cannot start a second broadcast.
        if not self.status["openedAt"] and not self.stream.done:
            self.status = dict(self.status, openedAt=time.time())
        page = evaluate(self.stream.events, m, self.version)
        if not page:
            phase = "opening" if self.status["openedAt"] else "loading"
            return self.publish(phase, m + " · 等待完整事件")
        if page["games"][0]["ended"]:
            self.publish("ended", "对局已结束", page)
        else:
            self.publish("live", "局中更新", page)


# Stored independently of the live switch. Never expose the rest of the local settings.
RECAP_LABELS = {
    "overall": "综合局势",
    "performance": "临场发挥",
    "threat": "终局威胁度",
    "level": "等级优势",
    "structures": "建筑优势",
    "lanes": "兵线优势",
    "resources": "资源优势",
    "objective": "机制优势",
}
MAX_RECAP_SECONDS = 3600


def default_recap():
    return {"seconds": 20, "metrics": ["overall", "performance", "threat"]}


def validate_recap(value):
    if not isinstance(value, dict) or set(value) != {"seconds", "metrics"}:
        raise ValueError("回顾设置格式错误")
    seconds, metrics = value["seconds"], value["metrics"]
    if type(seconds) is not int or not 0 <= seconds <= MAX_RECAP_SECONDS:
        raise ValueError("请输入有效秒数")
    if (
        not isinstance(metrics, list)
        or not 1 <= len(metrics) <= len(RECAP_LABELS)
        or not all(isinstance(metric, str) and metric in RECAP_LABELS for metric in metrics)
        or len(metrics) != len(set(metrics))
    ):
        raise ValueError("请选择回顾项目")
    return {"seconds": seconds, "metrics": [key for key in RECAP_LABELS if key in metrics]}


def load_recap(c):
    row = c.execute("SELECT value FROM settings WHERE id='situation_recap'").fetchone()
    if row:
        try:
            return validate_recap(json.loads(row[0]))
        except (ValueError, TypeError):
            pass
    return default_recap()


class Monitor:
    def __init__(self):
        with closing(reader.db()) as c:
            row = c.execute("SELECT value FROM settings WHERE id='situation_live'").fetchone()
            self.recap = load_recap(c)
        self.preview = None
        self.lock = threading.Lock()
        self.changed = threading.Event()
        self.generation = 0
        self.enabled = bool(row and row[0] == "1")
        self.local = False
        self.snapshot = idle(self.enabled)
        self._latest = self.snapshot

    @staticmethod
    def _match_on_air(status, now):
        if status["state"] == "ended":
            duration = status.get("recap", {}).get("seconds", 0)
            return bool(status.get("openedAt")) and now < status["updated"] + duration
        return status["state"] in ("opening", "live") or (
            status["state"] == "retry" and status.get("frame") is not None
        )

    def state(self):
        with self.lock:
            status = self.snapshot[0]
            if self.preview and time.time() * 1000 >= self.preview["until"]:
                self.preview = None
            # The preview is separate from real scores and never becomes a game.
            return dict(status, preview=self.preview) if self.preview else status

    def preview_command(self, command):
        if not isinstance(command, dict):
            raise ValueError("无效预览指令")
        action = command.get("action")
        with self.lock:
            if action == "stop":
                self.preview = None
                return {"preview": None}
            if action not in ("end", "full"):
                raise ValueError("无效预览指令")
            settings = validate_recap(command.get("settings"))
            if action == "end" and not settings["seconds"]:
                raise ValueError("请先设置回顾时长")
            now = time.time()
            if self._match_on_air(self.snapshot[0], now):
                return {"error": "正在展示真实对局，暂时无法测试"}
            start = round(now * 1000)
            recap_at = start + (8300 if action == "full" else 0)
            self.preview = dict(
                id=uuid.uuid4().hex, start=start, recapAt=recap_at,
                until=recap_at + settings["seconds"] * 1000, settings=settings,
            )
            return {"preview": self.preview}

    def recap_settings(self):
        return dict(settings=self.recap, defaults=default_recap(), labels=RECAP_LABELS, maxSeconds=MAX_RECAP_SECONDS)

    def configure_recap(self, value):
        settings = validate_recap(value)
        with self.lock:
            with closing(reader.db()) as c, c:
                c.execute(
                    "INSERT OR REPLACE INTO settings VALUES ('situation_recap',?)", (reader.dump(settings),)
                )
            self.recap = settings
            return settings

    def _publish(self, pair, generation):
        with self.lock:
            if not (self.enabled or self.local) or self.generation != generation:
                return
            status, payload = pair
            # A saved change applies to the next finish. Do not re-open a completed
            # match or restart an on-air timer when settings change or OBS reloads.
            if status["state"] == "ended":
                status = dict(status, recap=self.recap)
            self._latest = status, payload
            if self.enabled:
                if self._match_on_air(status, time.time()):
                    self.preview = None
                self.snapshot = self._latest

    def local_snapshot(self):
        with self.lock:
            return self._latest

    def _update_watch(self, was_active):
        # Both outputs consume a single tracker. Toggling one must not reset
        # the other one's game, clock or partial event buffer.
        active = self.enabled or self.local
        if active != was_active:
            self.generation += 1
            self._latest = idle(active)
            self.changed.set()

    def set_local(self, value):
        with self.lock:
            was_active = self.enabled or self.local
            self.local = value
            self._update_watch(was_active)

    def configure(self, value):
        if type(value) is not bool:
            raise ValueError("开关只接受布尔值")
        with self.lock:
            with closing(reader.db()) as c, c:
                c.execute(
                    "INSERT OR REPLACE INTO settings VALUES ('situation_live',?)", ("1" if value else "0",)
                )
            self._set_enabled(value)
            return self.snapshot[0]

    def _set_enabled(self, value):
        if self.enabled != value:
            was_active = self.enabled or self.local
            self.preview = None
            self.enabled = value
            self._update_watch(was_active)
            self.snapshot = self._latest if value else idle(False)

    def reload_preferences(self):
        with self.lock, closing(reader.db()) as c:
            self.recap = load_recap(c)
            self._set_enabled(c.execute("SELECT value FROM settings WHERE id='situation_live'").fetchone() == ('1',))

    def run(self):
        while True:
            with self.lock:
                self.changed.clear()
                generation, enabled = self.generation, self.enabled or self.local
            if not enabled:
                self.changed.wait()
                continue

            def publish(pair):
                self._publish(pair, generation)

            try:
                self.watch(publish)
            except Exception as exc:
                print(i18n.translate("局势监控重试", i18n.language()), type(exc).__name__, flush=True)
                publish((dict(idle(True)[0], state="retry", label="等待游戏写入临时记录"), b"{}"))
                self.changed.wait(2)

    def watch(self, publish):
        active = None
        problem = ""
        previous = stream.inventory(stream.TEMP)
        while not self.changed.is_set():
            slots = stream.inventory(stream.TEMP)
            for path, files in slots.items():
                old = previous.get(path, {})
                if not any(files[k] and files[k] != old.get(k) for k in files):
                    continue
                t = files[stream.TRACKER]
                a = old.get(stream.TRACKER)
                if a and t and a[:2] == t[:2] and files[stream.LOBBY] == old.get(stream.LOBBY):
                    continue
                replaced = a and t and (a[0] != t[0] or t[1] < a[1])
                if active is None or active.folder != path or replaced or active.missing is not None:
                    active = Match(path, publish)
                elif (
                    active.status["state"] == "ended"
                    and files[stream.LOBBY]
                    and old.get(stream.LOBBY) != files[stream.LOBBY]
                ):
                    active = Match(path, publish)
            previous = slots
            if active:
                if active.folder in slots:
                    active.missing = None
                    if active.status["state"] != "ended":
                        try:
                            active.update(slots[active.folder])
                            problem = ""
                        except OSError:
                            pass
                        except Exception as exc:
                            active.publish("retry", "等待下一批完整事件")
                            note = i18n.translate("局势事件读取中断", i18n.language())+f" {type(exc).__name__}: {exc}"
                            if note != problem:
                                problem = note
                                print(note, flush=True)
                elif active.missing is None:
                    active.missing = time.monotonic()
                elif time.monotonic() - active.missing > 2:
                    active.close()
                    active = None
            self.changed.wait(0.12 if active else 0.35)
