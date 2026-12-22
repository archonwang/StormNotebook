"""Offline tests using two disposable installations and synthetic matches."""
from contextlib import closing
from io import BytesIO
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src/backend'))
import app
import live
import migration
import postgame
import reader
from situation import service


def account(n):
    return '-'.join(('1', 'Hero', '1', str(n)))


def game(c, path, n, payload=None):
    people = [[account(1), '示例', 'Demo', 0, 1, None], [account(2), '样例', 'Demo', 1, 2, 0]]
    data = reader.dump(['2026-01-01 10:00:00', 'Battlefield of Eternity', 50001, people, 1])
    c.execute("INSERT INTO files VALUES (?,?,?,?,?,'')", (path, '1', account(1), f'{n:024x}', payload or data))


def tag(c, n, text):
    c.execute('INSERT INTO tags VALUES (?,?)', (account(n), text))


class MergeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        self.old = base / '旧 版' / 'StormNotebook'
        self.new = base / '新版'
        self.replays = base / '录像'
        self.replays.mkdir()
        self.enterContext(patch.object(reader, 'ROOT', self.replays))
        self.enterContext(patch.object(reader, 'BASE', self.old / 'program'))
        reader.BASE.mkdir(parents=True)
        (reader.BASE / 'portable.flag').touch()
        self.src = reader.database_paths()[1]
        reader.set_replay_folder(str(self.replays))
        with closing(reader.db()) as c, c:
            game(c, 'one', 1)
            tag(c, 1, '提醒，开团')
            c.execute("INSERT INTO settings VALUES ('situation_live','1')")
            c.execute("INSERT INTO settings VALUES ('post_popup','0')")
            c.execute("INSERT INTO settings VALUES ('live',?)", (reader.dump(dict(live.DEFAULT, seconds=90)),))
        reader.BASE = self.new / '.updates' / 'v1.2.1-123456789abc' / 'program'
        reader.BASE.mkdir(parents=True)
        (reader.BASE / 'portable.flag').touch()
        app.library()

    def merge(self, directory=None):
        folder = str(directory or self.old)
        before = app.library()
        preview = migration.merge(folder)
        self.assertEqual(before, app.library())
        result = migration.merge(folder, preview['token'])
        self.assertEqual(preview['games'], result['games'])
        return result

    def test_first_run_legacy_runtime_and_repeat(self):
        self.src.rename(self.old / 'notebook.sqlite')
        src = self.old / 'notebook.sqlite'
        original = src.read_bytes()
        with patch.object(app, 'watcher', live.Watcher(app.library, {}, None)), \
             patch.object(app, 'post', postgame.Postgame(app.library, None)), \
             patch.object(app, 'monitor', service.Monitor()), \
             patch.object(app, 'ready_for_watch', threading.Event()):
            preview = app.merge_library(str(self.old.parent), None)
            self.assertFalse(app.library()['configured'])
            self.assertFalse((self.new / 'backups').exists())
            result = app.merge_library(str(self.old.parent), preview['token'])
            self.assertTrue(app.ready_for_watch.is_set())
            self.assertTrue(app.monitor.enabled)
            self.assertFalse(app.post.enabled)
            self.assertEqual(app.watcher.config['seconds'], 90)
        self.assertEqual(app.library()['root'], str(self.replays))
        self.assertEqual(result['games'], 1)
        self.assertFalse(migration.merge(str(self.old / 'program'))['changed'])
        self.assertEqual(len(list((self.new / 'backups').iterdir())), 1)
        self.assertEqual(src.read_bytes(), original)
        self.assertFalse(src.with_name('notebook.sqlite-shm').exists())

    def test_import_fixed_brief_shortcut(self):
        previous = dict(enabled=False, key=9, seconds=8)
        with closing(sqlite3.connect(self.src)) as c, c:
            c.execute("INSERT INTO settings VALUES ('brief',?)", (reader.dump(previous),))
        original = self.src.read_bytes()
        self.assertIn("brief", self.merge()["settings"])
        with closing(reader.db()) as c:
            actual = json.loads(c.execute("SELECT value FROM settings WHERE id='brief'").fetchone()[0])
        self.assertEqual(actual, dict(previous, key=8))
        self.assertEqual(self.src.read_bytes(), original)

    def test_merge_conflicts_and_backup(self):
        with closing(sqlite3.connect(self.src)) as c, c:
            game(c, 'other-source', 2)
            game(c, 'same-path', 3)
            game(c, 'invalid', 4, '[]')
            tag(c, 2, '上单')
            tag(c, 3, '后排')
            c.execute("INSERT INTO settings VALUES ('unknown','untrusted')")
        with closing(reader.db()) as c, c:
            game(c, 'second', 2)
            game(c, 'same-path', 5)
            tag(c, 1, '提醒\n前排')
            tag(c, 3, '长'*500)
            c.execute("INSERT INTO settings VALUES ('post_popup','1')")
        result = self.merge()
        self.assertEqual([result[k] for k in ('games','files','tags','combined','tooLong','conflicts','skipped')],
                         [1,2,2,1,1,1,1])
        self.assertEqual(len(app.library()['games']), 3)
        self.assertEqual(app.library()['tags'], {account(1):'提醒\n前排\n开团',account(2):'上单',account(3):'长'*500})
        self.assertFalse(migration.merge(str(self.old))['changed'])
        with closing(sqlite3.connect(result['backup'])) as saved:
            self.assertEqual(saved.execute('SELECT COUNT(*) FROM files').fetchone(), (2,))
            self.assertEqual(dict(saved.execute('SELECT * FROM tags'))[account(1)], '提醒\n前排')
        with closing(reader.db()) as c:
            prefs = dict(c.execute('SELECT * FROM settings'))
            self.assertEqual(prefs['post_popup'], '1')
            self.assertNotIn('unknown', prefs)

    def test_wal_and_missing_folder(self):
        with closing(sqlite3.connect(self.src)) as c:
            c.execute("UPDATE settings SET value=? WHERE id='replay_folder'", (str(self.old/'missing'),))
            tag(c, 2, '刚写入')
            c.commit()
            self.assertTrue(self.src.with_name(self.src.name+'-wal').exists())
            result = self.merge(self.old/'data')
            self.assertTrue(result['needsFolder'])
            self.assertEqual(app.library()['tags'][account(2)], '刚写入')

    def test_cancel_bad_source_and_busy(self):
        for path in (self.new, self.replays, self.new/'data'):
            with self.assertRaises(ValueError):
                migration.merge(str(path))
        with patch.object(app, 'scan_thread', object()), self.assertRaises(ValueError):
            app.merge_library(str(self.old), None)
        self.src.write_bytes(b'not a database')
        with self.assertRaises(sqlite3.DatabaseError):
            migration.merge(str(self.old))
        self.assertFalse(app.library()['configured'])

    def test_picker_and_confirmation_required(self):
        # Exercise the actual local routes without opening a native dialog.
        request = SimpleNamespace(headers={'Host':app.host, 'Origin':app.url},
                                  path='/migration/pick', send=lambda value:value,
                                  send_error=lambda code:code)
        with patch.object(app.subprocess, 'CREATE_NO_WINDOW', 0, create=True), \
             patch.object(app.subprocess, 'run') as run:
            run.return_value.stdout = str(self.old).encode('utf-8')
            self.assertEqual(app.Handler.do_POST(request), str(self.old))
            self.assertEqual(run.call_args.args[0][-1], '--migration')
            run.return_value.stdout = b''
            self.assertEqual(app.Handler.do_POST(request), '')
        request.path = '/migration/merge'
        payload = reader.dump(dict(folder=str(self.old))).encode()
        request.headers['Content-Length'] = str(len(payload))
        request.rfile = BytesIO(payload)
        self.assertIn('error', app.Handler.do_POST(request))
        request.headers['Origin'] = 'https://example.org'
        self.assertEqual(app.Handler.do_POST(request), 403)
        self.assertFalse(app.library()['configured'])

    def test_tags_preserve_format_and_remove_duplicates(self):
        self.assertEqual(migration.combine_tags('', '前排，开团'), '前排，开团')
        self.assertEqual(migration.combine_tags('', '前排，开团,前排'), '前排\n开团')
        self.assertEqual(migration.combine_tags('前排，开团', '前排\n提醒'), '前排，开团\n提醒')

    def test_preview_changes_and_rollback(self):
        folder = str(self.old)
        token = migration.merge(folder)['token']
        with closing(reader.db()) as c, c:
            tag(c, 1, '新标签')
            reader.updated(c)
        with self.assertRaises(ValueError):
            migration.merge(folder, token)
        token = migration.merge(folder)['token']
        before = app.library()
        with patch.object(migration, 'backup', side_effect=OSError('disk full')), self.assertRaises(OSError):
            migration.merge(folder, token)
        self.assertEqual(before, app.library())
        with patch.object(reader, 'updated', side_effect=sqlite3.Error('commit')), self.assertRaises(sqlite3.Error):
            migration.merge(folder, token)
        self.assertEqual(before, app.library())


if __name__ == '__main__':
    unittest.main()
