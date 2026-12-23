import ctypes
import json
import sqlite3
import threading
import time
from contextlib import closing
import reader
import i18n

SAMPLE = [24, 2, 13, -4, 33, 72, 47, 35, 0, 0]
LABELS = ('综合局势', '蓝方', '红方', '等级', '建筑', '兵线', '资源', '机制', '临场发挥', '终局威胁度')
DEFAULT = dict(enabled=False, width=352, opacity=90, x=24, y=120)


def live_frame(status, now):
    if status.get('state') == 'live' and status.get('frame'):
        age = now - status['updated']
        if 0 <= age < 60:
            return status['frame'], int(age)
    return None, 0


def screens(user):
    from ctypes import wintypes
    rectangles = []
    callback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HANDLE, wintypes.HDC,
                                 ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)

    @callback
    def collect(monitor, dc, rect, data):
        r = rect.contents
        rectangles.append((r.left, r.top, r.right, r.bottom))
        return True

    user.EnumDisplayMonitors(None, None, collect, 0)
    return rectangles


class Hud:
    def __init__(self, monitor):
        self.monitor = monitor
        self.lock = threading.RLock()
        self.cfg = DEFAULT.copy()
        self.until = self.retry_at = 0
        self.failed = self.save_failed = self.stopped = False
        self.match = self.override = None
        self.key_conflict = False
        self.reload()

    def reload(self):
        with self.lock, closing(reader.db()) as db:
            row = db.execute("SELECT value FROM settings WHERE id='score_hud'").fetchone()
            cfg = DEFAULT.copy()
            if row:
                try:
                    cfg.update(self.validate(json.loads(row[0])))
                except (TypeError, ValueError):
                    pass
            self.cfg = cfg
            self.override = None
            self.draft_until = 0
            self.monitor.set_local(cfg['enabled'], 'hud')
            self.wake()

    @staticmethod
    def validate(data):
        if not isinstance(data, dict) or data.keys() - DEFAULT.keys():
            raise ValueError
        for key, val in data.items():
            low, high = {'width': (220, 704), 'opacity': (10, 100)}.get(key, (-65536, 65536))
            if key == 'enabled':
                if type(val) != bool:
                    raise ValueError
            elif type(val) != int or not low <= val <= high:
                raise ValueError
        return data

    def command(self, data=None):
        with self.lock:
            if data:
                if not isinstance(data, dict):
                    raise ValueError
                preview = data.pop('preview', False)
                if type(preview) is not bool:
                    raise ValueError
                if preview:
                    if set(data) != {'width','opacity'}:
                        raise ValueError
                    self.draft = self.validate(data.copy())
                    self.draft_until = time.monotonic()+5
                    if time.monotonic() < self.until:
                        self.until = time.monotonic()+120
                    data = {}
                edit = data.pop('edit', None)
                if edit is not None and type(edit) is not bool:
                    raise ValueError
                if data:
                    cfg = self.cfg | self.validate(data)
                    with closing(reader.db()) as db, db:
                        db.execute("INSERT OR REPLACE INTO settings VALUES ('score_hud',?)", (json.dumps(cfg),))
                    self.save_failed = False
                    self.cfg = cfg
                    if 'width' in data or 'opacity' in data:
                        self.draft_until = 0
                    if 'enabled' in data:
                        self.override = None
                        self.monitor.set_local(cfg['enabled'], 'hud')
                if edit is not None:
                    self.until = time.monotonic() + 120 if edit else 0
                self.wake()
            result = dict(self.cfg, nativeFailed=self.failed, saveFailed=self.save_failed,
                          hotkeyConflict=self.key_conflict, matchOverride=self.override,
                          desktop=getattr(self, 'desktop', None), edit=time.monotonic() < self.until)
            if time.monotonic() < getattr(self, 'draft_until', 0):
                result.update(self.draft)
            if result['desktop']:
                result['x'], result['y'] = self.position(result)
            return result

    def position(self, cfg):
        left, top, width, height = self.desktop
        w = cfg['width']
        h = round(w*240/352)
        x, y = cfg['x'], cfg['y']
        monitors = getattr(self, 'monitors', None) or [(left, top, left+width, top+height)]
        # Choose the smallest displacement that fits the window on a real screen.
        candidates = [(max(l, min(x, r-w)), max(t, min(y, b-h)))
                      for l, t, r, b in monitors]
        return min(candidates, key=lambda p: (p[0]-x)**2 + (p[1]-y)**2)

    def wake(self):
        self.monitor.local_changed.set()

    def disconnected(self):
        self.failed = True
        self.key_conflict = False
        self.retry_at = time.monotonic() + 3
        self.wake()

    def close(self):
        self.stopped = True
        self.wake()

    def refresh_desktop(self):
        user = ctypes.windll.user32
        dpi = getattr(user, 'SetThreadDpiAwarenessContext', None)
        old = None
        if dpi:
            dpi.restype = ctypes.c_void_p
            old = dpi(ctypes.c_void_p(-4))
        try:
            desktop = tuple(user.GetSystemMetrics(i) for i in range(76, 80))
            monitors = screens(user)
            with self.lock:
                self.desktop, self.monitors = desktop, monitors
        finally:
            if old:
                dpi(ctypes.c_void_p(old))

    def native_event(self, event):
        try:
            if event == b'hud toggle':
                with self.lock:
                    self.sync_match(self.monitor.local_snapshot()[0])
                    if self.match is None:
                        return
                    show = not (self.enabled() or time.monotonic() < self.until)
                    self.override = show if show != self.cfg['enabled'] else None
                    self.until = self.draft_until = 0
                    self.monitor.set_local(show, 'hud')
                    self.wake()
            elif event in (b'hud conflict', b'hud ready'):
                with self.lock:
                    self.key_conflict = self.match is not None and event == b'hud conflict'
            elif event == b'hud display':
                self.refresh_desktop()
                self.wake()
            elif event == b'hud lock':
                self.command(dict(edit=False))
            elif event.startswith(b'hud move '):
                _, _, x, y = event.split()
                with self.lock:
                    self.command(dict(x=int(x), y=int(y), edit=time.monotonic() < self.until))
        except (ValueError, OSError, sqlite3.Error):
            # A failed position write must not kill the shared hotkey reader.
            self.save_failed = True

    def enabled(self):
        return self.cfg['enabled'] if self.override is None else self.override

    def sync_match(self, status):
        active = status['state'] in ('live', 'opening') or (
            status['state'] in ('loading', 'retry') and status.get('openedAt'))
        match = status.get('id') if active else None
        if self.match == match:
            return
        if self.match is not None:
            # A preview in progress must not turn into a sample over the results screen.
            self.until = self.draft_until = 0
            self.override = None
            self.monitor.set_local(self.cfg['enabled'], 'hud')
        self.match = match
        self.key_conflict = False

    def pending(self, now, wall):
        """Take one immutable view and schedule only the next visible change."""
        with self.lock:
            status = self.monitor.local_snapshot()[0]
            self.sync_match(status)
            cfg = self.command()
            enabled = self.enabled()
            deadlines = [t-now for t in (self.until, self.draft_until) if t > now]
        frame, age = live_frame(status, wall) if enabled else (None, 0)
        expired = bool(enabled and status.get('state') == 'live' and status.get('frame') and not frame)
        data = None
        if frame or cfg['edit']:
            lang = i18n.language()
            if frame:
                # Match the browser's late indicator at 40s, then hide at 60s.
                next_age = 60 if cfg['edit'] else max(40, age + 1)
                deadlines.append(max(.01, status['updated'] + next_age - wall))
            if expired:
                notice = i18n.translate('数据已过期，等待游戏继续写入', lang)
            elif cfg['edit']:
                notice = i18n.translate('调整中' if frame else '示例', lang)
            else:
                notice = f"{age} {i18n.translate('秒前', lang)}" if age >= 40 else ''
            data = dict(width=cfg['width'], opacity=cfg['opacity'], x=cfg['x'], y=cfg['y'],
                        edit=cfg['edit'], english=lang == 'en', notice=notice,
                        sample=not frame and not expired, blueRight=bool(status.get('blueRight')),
                        frame=None if expired else list(frame or SAMPLE),
                        labels=[i18n.translate(key, lang) for key in LABELS])
        return data, min(deadlines, default=None)

    def run(self, controller):
        self.refresh_desktop()
        self.monitor.set_local(True, 'hud-key')
        changed = self.monitor.local_changed
        while True:
            changed.clear()
            if self.stopped:
                self.monitor.set_local(False, 'hud-key')
                return
            now = time.monotonic()
            data, delay = self.pending(now, time.time())
            hotkey = self.match is not None
            if (data or hotkey) and self.retry_at > now:
                delay = min(self.retry_at - now, delay if delay is not None else 3)
            elif not controller.present_hud(data, hotkey):
                self.disconnected()
            else:
                self.failed = False
            changed.wait(delay)
