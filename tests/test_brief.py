"""Local-only hotkey/score tests. No global key registration or game required."""
from contextlib import closing
from pathlib import Path
from http.server import ThreadingHTTPServer
import io
import json
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src/backend'))
import reader
import migration
import app
from situation import brief, service


def packet_pair(blue_right=False):
    frame = [35, 28, 54, -12, 9, 40, None, None, 14, 3]
    status = dict(id="actual", state="live", frame=frame, sec=790, updated=100, map="恐魔园")
    game = dict(blueRight=blue_right, f=[frame], facts=[[dict(lv=17, alive=5)], [dict(lv=16, alive=4)]],
                players=["hidden"], logs=["private"])
    return status, reader.dump(dict(games=[game])).encode()


class BriefTest(unittest.TestCase):
    def setUp(self):
        root = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(reader, 'BASE', Path(root)))
        self.monitor = service.Monitor()

    def test_local_ports_are_exclusive_in_both_start_orders(self):
        for first, second in ((ThreadingHTTPServer, app.LocalServer),
                              (app.LocalServer, ThreadingHTTPServer),
                              (app.LocalServer, app.LocalServer)):
            with self.subTest(first=first, second=second):
                with first(('127.0.0.1', 0), app.Handler) as server:
                    with self.assertRaises(OSError):
                        with second(server.server_address, app.Handler):
                            pass

    def test_existing_instance_detects_missing_brief_endpoint(self):
        with app.LocalServer(('127.0.0.1', 0), app.Handler) as server:
            host = '127.0.0.1:' + str(server.server_port)
            thread = threading.Thread(target=server.serve_forever, args=(.05,), daemon=True)
            thread.start()
            try:
                with patch.object(app, 'host', host), patch.object(app, 'briefing', None):
                    self.assertEqual(app.existing_instance(), 'outdated')
                    app.briefing = brief.Controller(self.monitor)
                    self.assertEqual(app.existing_instance(), 'ready')
                    server.RequestHandlerClass = app.LegacySource
                    self.assertIsNone(app.existing_instance())
            finally:
                server.shutdown()
                thread.join(2)

    def test_local_only_and_shared_monitor(self):
        m = self.monitor
        m.set_local(True)
        gen = m.generation
        pair = packet_pair()
        m._publish(pair, gen)
        self.assertEqual(m.state()["state"], "off")
        self.assertEqual(m.snapshot[1], b"{}")
        self.assertEqual(m.local_snapshot(), pair)
        m.configure(True)
        self.assertEqual(m.snapshot, pair)
        self.assertEqual(m.generation, gen)
        m.configure(False)
        self.assertEqual(m.snapshot[1], b"{}")
        self.assertEqual(m.local_snapshot(), pair)
        m.set_local(False)
        m._publish(pair, gen)
        self.assertEqual(m.local_snapshot()[0]["state"], "off")

    def test_broadcast_toggle_and_preview_isolation(self):
        m = self.monitor
        m.configure(True)
        gen = m.generation
        m._publish(packet_pair(), gen)
        m.set_local(True)
        m.set_local(False)
        self.assertEqual(m.snapshot, packet_pair())
        self.assertEqual(m.generation, gen)
        m.configure(False)
        m.set_local(True)
        m.preview_command(dict(action="full", settings=service.default_recap()))
        self.assertIn("preview", m.state())
        self.assertIn("notice", brief.packet(m.local_snapshot(), 3))
        m._publish(packet_pair(), m.generation)
        self.assertIn("preview", m.state())
        self.assertNotIn("preview", brief.packet(m.local_snapshot(), 3, 101))

    def test_latest_tick_and_allowlist(self):
        result = brief.packet(packet_pair(), 5, 105)
        self.assertEqual(result["age"], 5)
        self.assertEqual(result["clock"], "13:10")
        self.assertEqual(result["levels"], [17, 16])
        self.assertEqual(result["alive"], [5, 4])
        self.assertEqual(result["frame"][0], 35)
        self.assertEqual(set(result), {"seconds", "map", "clock", "age", "frame", "levels", "alive"})
        self.assertTrue(brief.example(5)["sample"])

    def test_no_stale_scores(self):
        status, raw = packet_pair()
        for state in ["off", "opening", "loading", "closed", "ended", "unsupported", "retry"]:
            self.assertNotIn("frame", brief.packet((dict(status, state=state), raw), 5, 101))
        for t in (99, 160):
            self.assertIn("notice", brief.packet(packet_pair(), 5, t))
        self.assertIn("notice", brief.packet((status, b"{}"), 5, 101))

    def test_right_side_brief(self):
        status, raw = packet_pair(blue_right=True)
        payload = brief.packet((status, raw), 5, 101)
        self.assertTrue(payload["blueRight"])
        self.assertEqual(payload["levels"], [17, 16])
        self.assertEqual(payload["frame"], status["frame"])

    def test_preferences_and_migration(self):
        ctrl = brief.Controller(self.monitor)
        self.assertEqual(ctrl.config, brief.DEFAULT)
        self.assertIn("error", ctrl.command("preview"))
        self.assertEqual(tuple(ctrl.status()["keys"]), (8,))
        for item in (dict(key=2), dict(key=7), dict(key=9), dict(key=10), dict(key=12),
                     dict(enabled=1), dict(seconds=0), dict(seconds=True), dict(key=8.0)):
            with self.assertRaises(ValueError):
                ctrl.command(dict(brief.DEFAULT, **item))
        config = dict(key=8, seconds=3, enabled=False)
        self.assertEqual(ctrl.command(config)["state"], "off")
        self.assertEqual(brief.Controller(self.monitor).config, config)
        other = dict(brief=reader.dump(config))
        self.assertEqual(migration.preferences(other, {}), other)
        self.assertEqual(migration.preferences(other, {"brief":"keep"}), {})
        self.assertEqual(migration.preferences({"brief":"bad"}, {}), {})

    def test_existing_shortcuts_are_rewritten_on_upgrade(self):
        for key in (2, 7, 8, 9, 10):
            for enabled in (False, True):
                old = dict(key=key, seconds=8 if enabled else 3, enabled=enabled)
                with closing(reader.db()) as db, db:
                    db.execute("INSERT OR REPLACE INTO settings VALUES ('brief',?)", (reader.dump(old),))
                expected = dict(old, key=8)
                ctrl = brief.Controller(self.monitor)
                self.assertEqual(ctrl.config, expected)
                with closing(reader.db()) as db:
                    saved = db.execute("SELECT value FROM settings WHERE id='brief'").fetchone()[0]
                    self.assertEqual(json.loads(saved), expected)
                self.assertEqual(brief.load(), expected)
                imported = migration.preferences({"brief": reader.dump(old)}, {})
                self.assertEqual(json.loads(imported["brief"]), expected)
                with patch.object(brief.subprocess, "Popen", side_effect=OSError) as spawn:
                    ctrl.start()
                    if enabled:
                        self.assertEqual(spawn.call_args.args[0][1:], ["--brief", "8"])
                    else:
                        spawn.assert_not_called()

    def test_native_pipe_and_conflict(self):
        class Input(io.BytesIO):
            def close(self):
                self.sent = self.getvalue()
                super().close()

        class Child:
            def __init__(self, signals):
                self.stdin, self.stdout = Input(), io.BytesIO(signals)

            def wait(self):
                pass

        ctrl = brief.Controller(self.monitor)
        ctrl.config = dict(brief.DEFAULT, enabled=True)
        ctrl.proc = child = Child(b"conflict\n")
        ctrl._listen(child)
        self.assertEqual(ctrl.state, "conflict")
        self.assertFalse(self.monitor.local)
        self.monitor.set_local(True)
        self.monitor._publish(packet_pair(), self.monitor.generation)
        ctrl.proc = child = Child(b"ready\nshow\nshow\n")
        with patch.object(brief.time, "time", return_value=101):
            ctrl._listen(child)
        line = reader.dump(brief.packet(packet_pair(), 5, 101)).encode() + b"\n"
        self.assertEqual(child.stdin.sent, line * 2)
        self.assertFalse(self.monitor.local)


if __name__ == "__main__":
    unittest.main()
