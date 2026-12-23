"""Regression coverage for the local overlay without opening native windows."""
from contextlib import closing
import io
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src/backend'))
import app
import migration
import reader
from situation import brief, hud, service, stream

FRAME = [35, 28, -12, 9, 40, -3, 68, 42, 14, 3]


class HudTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        base = patch.object(reader, 'BASE', Path(folder.name))
        base.start()
        self.addCleanup(base.stop)
        self.monitor = service.Monitor()
        self.panel = hud.Hud(self.monitor)

    def publish(self, **changes):
        status = dict(id='match', state='live', updated=100, frame=FRAME)
        status.update(changes)
        self.monitor._publish((status, b'not for the HUD'), self.monitor.generation)

    @unittest.skipUnless(sys.platform == 'win32', 'Windows native renderer')
    def test_spawn_sides_preserve_blue_values(self):
        self.panel.command(dict(enabled=True))
        image = reader.BASE / 'hud.bmp'
        frame = FRAME[:8] + [84, 38]
        for right in (False, True):
            self.publish(blueRight=right, frame=frame)
            data, delay = self.panel.pending(0, 102)
            self.assertEqual(data['frame'], frame)
            self.assertEqual(data['blueRight'], right)
            self.assertEqual(delay, 38)
            subprocess.run([brief.OVERLAY, '--hud-image', image], check=True, timeout=10,
                           input=json.dumps(data).encode() + b'\n', creationflags=subprocess.CREATE_NO_WINDOW)
            raw = image.read_bytes()
            offset, = struct.unpack_from('<I', raw, 10)
            w, h, _, bits = struct.unpack_from('<iiHH', raw, 18)
            self.assertEqual((w, h), (352, 240))
            self.assertIn(bits, (24, 32))

            def pixel(x, y):
                pos = offset + ((h-1-y)*w + (w-1-x if right else x))*(bits//8)
                return raw[pos:pos+3][::-1].hex()

            # Leading bar, five factors, performance and threat follow the spawn side.
            for x, y in [(140, 58), (140, 77), (148, 117), (127, 137), (84, 185)]:
                self.assertEqual(pixel(x, y), '55c7ff', (x, y))
            for x, y in [(208, 97), (202, 157), (280, 185)]:
                self.assertEqual(pixel(x, y), 'ff727b', (x, y))
            # The threat bars are gradients with a translucent glow.
            red, _, blue = bytes.fromhex(pixel(55, 227))
            self.assertGreater(blue, red + 100)
            red, _, blue = bytes.fromhex(pixel(290, 227))
            self.assertGreater(red, blue + 100)

    @patch.object(hud.i18n, 'language', return_value='en')
    def test_english_board(self, language):
        self.panel.command(dict(edit=True))
        data, _ = self.panel.pending(0, 101)
        self.assertTrue(data['english'])
        self.assertEqual(data['notice'], 'Sample')
        self.assertTrue({'Blue', 'Red', 'Level', 'Performance', 'Core threat'} <= set(data['labels']))

    def test_live_deadlines_and_expired_edit(self):
        self.assertEqual(self.panel.pending(0, 101), (None, None))
        self.panel.command(dict(enabled=True))
        self.monitor.local_changed.clear()
        self.publish(frame=FRAME[:6] + [None]*4)
        self.assertTrue(self.monitor.local_changed.is_set())
        data, delay = self.panel.pending(0, 139.5)
        self.assertEqual(data['frame'][6:], [None]*4)
        self.assertFalse(data['notice'])
        self.assertEqual(delay, .5)
        data, delay = self.panel.pending(0, 140)
        self.assertIn('40', data['notice'])
        self.assertEqual(delay, 1)
        self.assertEqual(self.panel.pending(0, 160), (None, None))
        self.panel.command(dict(edit=True))
        data, _ = self.panel.pending(0, 160)
        self.assertIsNone(data['frame'])
        self.assertFalse(data['sample'])
        self.assertTrue(data['notice'])
        self.publish(updated=161)
        self.assertEqual(self.panel.pending(0, 162)[0]['frame'], FRAME)
        self.panel.native_event(b'hud lock')
        self.publish(state='ended')
        self.assertEqual(self.panel.pending(0, 163), (None, None))

    @patch.object(hud.time, 'monotonic')
    def test_drag_preview_and_auto_lock(self, clock):
        clock.return_value = 10
        self.panel.command(dict(edit=True))
        self.panel.command(dict(preview=True, width=440, opacity=45))
        self.panel.native_event(b'hud move -420 60')
        data, delay = self.panel.pending(10, 100)
        self.assertEqual((data['width'], data['opacity'], delay), (440, 45, 5))
        clock.return_value = 15
        data, delay = self.panel.pending(15, 105)
        self.assertEqual((data['width'], data['opacity'], delay), (352, 90, 115))
        self.assertEqual((data['x'], data['y']), (-420, 60))
        clock.return_value = 130
        self.assertEqual(self.panel.pending(130, 220), (None, None))
        saved = hud.Hud(self.monitor).command()
        self.assertEqual((saved['x'], saved['y'], saved['width']), (-420, 60, 352))

    def test_overlay_and_brief_default_off_and_keep_saved_choices(self):
        controller = brief.Controller(self.monitor, self.panel)
        self.assertFalse(self.panel.command()['enabled'])
        self.assertEqual(controller.config, dict(enabled=False, key=8, seconds=5))
        with patch.object(brief.subprocess, 'Popen') as spawn:
            controller.start()
            spawn.assert_not_called()
        self.assertEqual(controller.status()['state'], 'off')
        self.assertFalse(self.monitor.local)
        self.panel.command(dict(enabled=True, width=420))
        with closing(reader.db()) as db, db:
            db.execute("INSERT INTO settings VALUES ('brief', ?)",
                       (json.dumps(dict(enabled=True, key=8, seconds=3)),))
        saved = hud.Hud(self.monitor)
        self.assertTrue(saved.command()['enabled'])
        self.assertEqual(saved.command()['width'], 420)
        self.assertEqual(brief.Controller(self.monitor, saved).config,
                         dict(enabled=True, key=8, seconds=3))

    def test_shared_native_host_and_deduplication(self):
        controller = brief.Controller(self.monitor, self.panel)
        controller.config = dict(brief.DEFAULT, enabled=True)
        proc = controller.proc = Mock(stdin=io.BytesIO())
        controller.state = 'ready'
        self.panel.command(dict(edit=True))
        data, _ = self.panel.pending(0, 101)
        self.assertTrue(controller.present_hud(data))
        self.assertTrue(controller.present_hud(data.copy()))
        controller.command(dict(brief.DEFAULT, enabled=False))
        self.assertIs(controller.proc, proc)
        self.assertTrue(controller.present_hud(dict(data, opacity=50)))
        controller.command(dict(brief.DEFAULT, enabled=True))
        controller.present_hud(None)
        self.assertIs(controller.proc, proc)
        self.assertEqual([json.loads(line) for line in proc.stdin.getvalue().splitlines()], [
            dict(kind='hud', panel=data, enabled=False), dict(kind='hotkey', enabled=False),
            dict(kind='hud', panel=dict(data, opacity=50), enabled=False), dict(kind='hotkey', enabled=True),
            dict(kind='hud', panel=None, enabled=False)])
        controller.command(dict(brief.DEFAULT, enabled=False))
        self.assertIsNone(controller.proc)
        self.assertTrue(proc.stdin.closed)

    def test_conflict_keeps_only_a_visible_hud(self):
        controller = brief.Controller(self.monitor, self.panel)
        proc = controller.proc = Mock(stdin=io.BytesIO())
        controller.state = 'conflict'
        self.panel.command(dict(enabled=True))
        self.publish()
        data, _ = self.panel.pending(0, 101)
        self.assertTrue(controller.present_hud(data))
        self.assertIs(controller.proc, proc)
        self.assertTrue(controller.present_hud(None))
        self.assertIsNone(controller.proc)
        self.assertEqual(controller.state, 'conflict')
        self.assertTrue(proc.stdin.closed)
        self.assertTrue(self.monitor.local)

    def test_f7_toggles_only_current_match_for_both_defaults(self):
        self.monitor.set_local(True, 'hud-key')
        for auto in (True, False):
            self.panel.command(dict(enabled=auto))
            self.publish(id='one')
            self.assertEqual(bool(self.panel.pending(0, 101)[0]), auto)
            for visible in (not auto, auto, not auto):
                self.panel.native_event(b'hud toggle')
                self.assertEqual(bool(self.panel.pending(0, 101)[0]), visible)
                self.assertEqual(self.panel.command()['enabled'], auto)
                self.assertEqual('hud' in self.monitor.local_users, visible)
            self.panel.command(dict(edit=True))
            self.publish(id='one', state='ended')
            self.assertEqual(self.panel.pending(0, 101), (None, None))
            self.assertFalse(self.panel.command()['edit'])
            self.panel.native_event(b'hud toggle')
            self.assertIsNone(self.panel.command()['matchOverride'])
            self.publish(id='two')
            self.assertEqual(bool(self.panel.pending(0, 101)[0]), auto)

    def test_host_keeps_hidden_f7_when_f8_disabled_or_busy(self):
        for state in ('off', 'conflict'):
            controller = brief.Controller(self.monitor, self.panel)
            proc = controller.proc = Mock(stdin=io.BytesIO())
            controller.config = dict(brief.DEFAULT, enabled=state != 'off')
            controller.state = state
            self.assertTrue(controller.present_hud(None, True))
            self.assertIs(controller.proc, proc)
            self.assertTrue(json.loads(proc.stdin.getvalue())['enabled'])
            self.assertTrue(controller.present_hud(None, False))
            self.assertTrue(proc.stdin.closed)

    def test_local_finish_survives_late_tick_and_preserves_obs(self):
        self.monitor.configure(True)
        self.panel.command(dict(enabled=True))
        self.publish(id='current')
        self.assertTrue(self.panel.pending(0, 101)[0])
        self.monitor.local_changed.clear()
        self.monitor.finish_local('current')
        self.assertTrue(self.monitor.local_changed.is_set())
        self.assertIsNone(self.panel.pending(0, 101)[0])
        self.publish(id='current', updated=102)
        self.assertIsNone(self.panel.pending(0, 103)[0])
        self.assertEqual(self.monitor.state()['state'], 'live')
        self.publish(id='current', state='ended')
        self.assertIn('recap', self.monitor.state())
        self.publish(id='next', updated=103)
        self.monitor.finish_local('current')
        self.assertTrue(self.panel.pending(0, 104)[0])

    def test_result_metadata_after_last_tick_and_reused_slot(self):
        folder = reader.BASE
        files = {stream.LOBBY: (1, 30, 100), stream.TRACKER: (2, 50, 200)}
        result = folder / 'replay.details'
        self.assertFalse(stream.finalized(folder, files))
        result.write_bytes(b'complete')
        self.assertTrue(stream.finalized(folder, files))
        files[stream.TRACKER] = (3, 100, result.stat().st_mtime_ns+1)
        self.assertFalse(stream.finalized(folder, files))

    def test_core_death_uses_unit_generation_and_all_maps(self):
        for unit in (b'KingsCore', b'VanndarStormpike', b'DrekThar'):
            tracker = stream.Tracker()
            core = dict(_eventid=1, m_unitTypeName=unit, m_controlPlayerId=11,
                        m_unitTagIndex=11, m_unitTagRecycle=3)
            dead = dict(_eventid=2, m_unitTagIndex=11, m_unitTagRecycle=3)
            rows = [core, dict(m_eventName=b'GatesOpen'), dict(dead, m_unitTagRecycle=4), dead]
            def events(data):
                for b in data:
                    yield dict(rows[b], _bits=8, _gameloop=5)
            with patch.object(stream.protocol, 'decode_replay_tracker_events', events):
                tracker.feed(bytes(range(3)))
                self.assertFalse(tracker.core_destroyed)
                tracker.feed(bytes(range(4)))
                self.assertTrue(tracker.core_destroyed)
                self.assertFalse(tracker.done)

    def test_hotkey_only_defers_scoring_and_notices_late_result_file(self):
        packets, finished = [], []
        match = service.Match(reader.BASE, packets.append, finished.append)
        match.lobby = '巨龙镇'
        files = {stream.LOBBY: None, stream.TRACKER: (1, 1, 1)}
        page = dict(games=[dict(f=[FRAME], ended=False)])
        with (patch.object(stream, 'read_snapshot', return_value=b'x'),
              patch.object(stream.protocol, 'decode_replay_tracker_events', return_value=[
                  dict(_bits=8, _gameloop=5, m_eventName=b'GatesOpen')]),
              patch.object(stream, 'finalized', return_value=False) as finalized,
              patch.object(service, 'evaluate', return_value=page) as evaluate):
            match.update(files, score=False)
            self.assertEqual(packets[-1][0]['state'], 'opening')
            evaluate.assert_not_called()
            match.update(files)
            self.assertEqual(packets[-1][0]['state'], 'live')
            finalized.return_value = True
            match.update(files)
            match.update(files)
            self.assertEqual(finished, [packets[-1][0]['id']])
            evaluate.assert_called_once()

    def test_expiry_and_recovery(self):
        status = dict(frame=FRAME, state='live', updated=100)
        for now in (99.9, 160, 220):
            self.assertIsNone(hud.live_frame(status, now)[0])
        self.assertEqual(hud.live_frame(status, 159.9), (FRAME, 59))
        status.update(updated=220)
        self.assertEqual(hud.live_frame(status, 221), (FRAME, 1))
        status.update(state='ended')
        self.assertIsNone(hud.live_frame(status, 221)[0])

    def test_independent_consumers(self):
        for close_hud_first in (True, False):
            self.monitor.set_local(True)
            self.panel.command(dict(enabled=True))
            generation = self.monitor.generation
            if close_hud_first:
                self.panel.command(dict(enabled=False))
            else:
                self.monitor.set_local(False)
            self.assertTrue(self.monitor.local)
            self.assertEqual(generation, self.monitor.generation)
            self.monitor.set_local(False)
            self.panel.command(dict(enabled=False))
            self.assertFalse(self.monitor.local)

    def test_migration_preserves_existing_and_rejects_invalid(self):
        old = dict(score_hud=json.dumps(dict(hud.DEFAULT, enabled=True)))
        self.assertTrue(json.loads(migration.preferences(old, {})['score_hud'])['enabled'])
        self.assertEqual(migration.preferences(old, {'score_hud': '{}'}), {})
        for bad in ('null', '{"width":0}', '{"enabled":1}', '{"edit":true}'):
            self.assertEqual(migration.preferences({'score_hud': bad}, {}), {})

    def test_merge_reloads_monitor(self):
        with closing(reader.db()) as db, db:
            db.execute("INSERT INTO settings VALUES ('score_hud',?)",
                       (json.dumps(dict(hud.DEFAULT, enabled=True, width=420)),))
        result = dict(backup='test', settings=['score_hud'])
        with patch.object(app, 'hud', self.panel), patch.object(migration, 'merge', return_value=result):
            app.merge_library('test', 'token')
        self.assertTrue(self.monitor.local)
        self.assertEqual(self.panel.command()['width'], 420)

    def test_screen_gap_and_unplug(self):
        self.panel.desktop = (-3840, 0, 5760, 2160)
        self.panel.monitors = [(-3840, 0, 0, 2160), (0, 0, 1920, 1080)]
        config = dict(x=1200, y=1500, width=352)
        self.assertEqual(self.panel.position(config), (1200, 840))
        config.update(x=-500)
        self.assertEqual(self.panel.position(config), (-500, 1500))
        self.panel.monitors.pop(0)
        self.assertEqual(self.panel.position(config), (0, 840))
