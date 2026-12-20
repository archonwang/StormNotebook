"""Offline integration checks. No installed game or real replay library required."""

import sys
import tempfile
import unittest
from pathlib import Path
from contextlib import closing
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import reader
import live
from situation import service, stream
from situation.core import engine
from situation.core.predict import model
from situation.core.state import MAPS
import numpy as np


class SituationTest(unittest.TestCase):
    def test_toggle_and_missing_review(self):
        with tempfile.TemporaryDirectory() as d, patch.object(reader, "BASE", Path(d)):
            first = service.Monitor()
            self.assertFalse(first.enabled)
            with self.assertRaises(ValueError):
                first.configure(1)
            session = first.configure(True)["id"]
            other = service.Monitor()
            self.assertTrue(other.enabled)
            self.assertNotEqual(session, first.configure(False)["id"])
            self.assertEqual(first.snapshot[1], b"{}")
            self.assertFalse(service.Monitor().enabled)
            self.assertIn("error", service.review("0" * 24))

    def test_pregame_hide_migration(self):
        self.assertEqual(live.DEFAULT["seconds"], 30)
        for old in [None, 0, 20, 45, 90]:
            with self.subTest(old=old), tempfile.TemporaryDirectory() as d, patch.object(reader, "BASE", Path(d)):
                if old is not None:
                    settings = dict(live.DEFAULT, seconds=old, enabled=False, scope="current")
                    with closing(reader.db()) as db, db:
                        db.execute("INSERT INTO settings VALUES ('live', ?)", (reader.dump(settings),))
                watcher = live.Watcher(None, {}, None)
                self.assertEqual(watcher.config["seconds"], 30 if old in (45, None) else old)
                if old is not None:
                    self.assertFalse(watcher.config["enabled"])
                    self.assertEqual(watcher.config["scope"], "current")
                watcher.configure(dict(watcher.config, seconds=30))
                watcher.configure(dict(watcher.config, seconds=45))
                self.assertEqual(live.load_config()["seconds"], 45)

    def test_recap_preferences(self):
        with tempfile.TemporaryDirectory() as d, patch.object(reader, "BASE", Path(d)):
            monitor = service.Monitor()
            defaults = {"seconds": 20, "metrics": ["overall", "performance", "threat"]}
            self.assertEqual(monitor.recap, defaults)
            for seconds in (True, 2.5, -1, 3601, "20"):
                with self.assertRaises(ValueError):
                    monitor.configure_recap(dict(defaults, seconds=seconds))
            for metrics in ([], "overall", [{}], ["overall", "overall"], ["players"]):
                with self.assertRaises(ValueError):
                    monitor.configure_recap(dict(defaults, metrics=metrics))
            self.assertEqual(service.Monitor().recap, defaults)
            chosen = {"seconds": 12, "metrics": ["threat", "level", "lanes", "resources"]}
            monitor.configure_recap(chosen)
            self.assertEqual(service.Monitor().recap, chosen)
            self.assertFalse(monitor.enabled)
            monitor.configure(True)
            terminal = dict(state="ended", rev="test", updated=10)
            monitor._publish((terminal, b"{}"), monitor.generation)
            monitor.configure_recap(dict(defaults, seconds=0))
            self.assertEqual(monitor.snapshot[0]["recap"], chosen)
            self.assertEqual(service.Monitor().recap["seconds"], 0)
            self.assertTrue(service.Monitor().enabled)

    def test_shared_preview_and_live_priority(self):
        with tempfile.TemporaryDirectory() as d, patch.object(reader, "BASE", Path(d)):
            monitor = service.Monitor()
            cmd = {"action": "full", "settings": {"seconds": 2, "metrics": ["threat"]}}
            with patch.object(service.time, "time", return_value=100):
                preview = monitor.preview_command(cmd)["preview"]
                self.assertEqual(monitor.state()["preview"], preview)
                self.assertEqual(preview["recapAt"], 108300)
                self.assertEqual(preview["until"], 110300)
                self.assertFalse(monitor.enabled)
                self.assertEqual(monitor.snapshot[1], b"{}")
                self.assertNotIn("preview", service.Monitor().state())
                self.assertEqual(monitor.recap, service.default_recap())
            with patch.object(service.time, "time", return_value=111):
                self.assertNotIn("preview", monitor.state())
            monitor.configure(True)
            monitor.preview_command(dict(cmd, action="end"))
            monitor.preview_command({"action": "stop"})
            self.assertNotIn("preview", monitor.state())
            monitor.preview_command(cmd)
            real = dict(state="opening", id="real")
            monitor._publish((real, b"{}"), monitor.generation)
            self.assertEqual(monitor.state(), real)
            self.assertIn("error", monitor.preview_command(cmd))
            monitor.preview_command({"action": "stop"})
            self.assertEqual(monitor.state(), real)
            finished = dict(state="ended", openedAt=80, updated=100)
            with patch.object(service.time, "time", return_value=104):
                monitor._publish((finished, b"{}"), monitor.generation)
                self.assertIn("error", monitor.preview_command(cmd))
            with patch.object(service.time, "time", return_value=121):
                self.assertIn("preview", monitor.preview_command(cmd))
                monitor.configure(False)
                self.assertNotIn("preview", monitor.state())

    def test_supported_maps_and_models(self):
        self.assertEqual(set(MAPS), service.SUPPORTED)
        for k in ("create", "convert", "travel", "more45_broad", "more45_push"):
            predictor = model(k)
            result = predictor.predict(np.zeros((3, len(predictor.feature_name()))))
            self.assertEqual(result.shape, (3,))
            self.assertTrue(np.isfinite(result).all())
            self.assertEqual(result[0], result[2])
        self.assertIsNone(engine.evaluate([], "未知地图", 0))

    def test_portable_models_match_full_exports(self):
        from tools.release import inference_tree
        from situation.core import predict

        with tempfile.TemporaryDirectory() as folder:
            for file in predict.MODEL.glob("*.txt"):
                original = model(file.stem)
                compact = inference_tree(file.read_bytes())
                (Path(folder) / file.name).write_bytes(compact)
                with patch.object(predict, "MODEL", Path(folder)):
                    portable = predict.Predictor(file.stem)
                self.assertEqual(original.names, portable.names)
                self.assertEqual(original.binary, portable.binary)
                for attr in ("roots", "columns", "cut", "left", "right", "leaves"):
                    self.assertTrue(np.array_equal(getattr(original, attr), getattr(portable, attr)), file.name)

    def test_partial_record(self):
        def records(part):
            if part == b"abc":
                yield dict(_bits=16, _gameloop=12, m_eventName=b"GatesOpen")
                raise stream.TruncatedError()
            self.assertEqual(part, b"cd")
            yield dict(_bits=16, _gameloop=8, m_eventName=b"Altar Captured")

        with patch.object(stream.protocol, "decode_replay_tracker_events", records):
            tracker = stream.Tracker()
            tracker.feed(b"abc")
            self.assertEqual(tracker.prefix, b"ab")
            tracker.feed(b"abcd")
            self.assertEqual(tracker.tick, 20)
            self.assertTrue(tracker.gate)
            self.assertEqual(tracker.guess(), "末日塔")
            self.assertEqual(len(tracker.events), 2)

    def test_only_open_after_gate(self):
        packets = []
        match = service.Match(Path("TempWriteReplay"), packets.append)
        match.lobby = "巨龙镇"

        def records(blob):
            for code in blob:
                event = {1: b"GatesOpen", 3: b"EndOfGame"}.get(code, b"")
                yield dict(_gameloop=4, _bits=8, m_eventName=event)

        def score(rows, m, build):
            if len(rows) < 3:
                return None
            return {"games": [dict(f=[[0] * 10], ended=len(rows) == 4)]}

        def feed(n):
            files = {stream.LOBBY: None, stream.TRACKER: (1, n, 0)}
            with patch.object(stream, "read_snapshot", return_value=bytes(range(n))):
                match.update(files)
            return packets[-1][0]

        with (
            patch.object(stream.protocol, "decode_replay_tracker_events", records),
            patch.object(service, "evaluate", side_effect=score) as evaluate,
        ):
            before = feed(1)
            self.assertEqual(before["state"], "loading")
            self.assertEqual(before["openedAt"], 0)
            evaluate.assert_not_called()
            opening = feed(2)
            self.assertEqual(opening["state"], "opening")
            self.assertGreater(opening["openedAt"], 0)
            self.assertIsNone(opening["frame"])
            playing = feed(3)
            self.assertEqual(playing["state"], "live")
            self.assertEqual(playing["openedAt"], opening["openedAt"])
            end = feed(4)
            self.assertEqual(end["state"], "ended")
            self.assertEqual(end["id"], playing["id"])
            match.close()
            self.assertIs(packets[-1][0], end)
            # A second observation of the entire finished file must not restart the HUD.
            match = service.Match(Path("TempWriteReplay"), packets.append)
            match.lobby = "巨龙镇"
            self.assertEqual(feed(4)["openedAt"], 0)


    def test_public_fields(self):
        names = list(service.FACTS) + ["private"]
        row = [0] * len(names)
        game = dict(
            key="example",
            map="诅咒谷",
            win=None,
            end=5,
            ended=False,
            f=[],
            ev=[],
            labels=[],
            logs=[],
            r=[[row], [row]],
            shared=[[1, 1, 1, 0, 1]],
            w=[1],
            p=[2],
        )
        data = dict(keys=names, games=[game], dims=[], reason=[], account=[])
        with patch.object(engine, "evaluate", return_value=data):
            page = service.evaluate([], game["map"], 0)
        public = page["games"][0]
        self.assertFalse({"r", "shared", "w", "p"} & public.keys())
        self.assertNotIn("private", public["facts"][0][0])
        for file in ("analysis.js", "analysis.html"):
            text = (ROOT / "situation" / file).read_text("utf8")
            self.assertNotIn("模型输入", text)
            self.assertNotIn("权重", text)


if __name__ == "__main__":
    unittest.main()
