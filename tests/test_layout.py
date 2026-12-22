"""The source checkout and an installed update have different directory layouts."""
from contextlib import closing
from http.client import HTTPConnection
from pathlib import Path
from datetime import date
import json
import re
import sys
import threading
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src/backend'), str(ROOT)]
import app
import project_paths
import reader
import updater
from tools import release


class LayoutTests(unittest.TestCase):
    def test_release_notes_cover_the_changelog(self):
        notes = json.loads((project_paths.RESOURCES / 'releases.json').read_text('utf8'))
        changelog = (ROOT / 'CHANGELOG.md').read_text('utf8')
        formal = re.findall(r'^## \[v([0-9.]+)\]\([^)]+\) · (\d{4}-\d{2}-\d{2})', changelog, re.M)
        self.assertTrue(formal)
        self.assertEqual(formal, [(r['version'], r['date']) for r in notes if not r.get('kind')])
        versions = [r['version'] for r in notes if r.get('kind') != 'preview']
        self.assertEqual(versions, sorted(set(versions), key=lambda v: updater.version('v'+v), reverse=True))
        self.assertIn(updater.VERSION, versions)
        for item in notes:
            self.assertIn(item.get('kind'), (None, 'preview', 'intermediate'))
            if item.get('kind') != 'preview':
                date.fromisoformat(item['date'])
            self.assertGreaterEqual(len(item['zh-CN']), 2)
            self.assertEqual(len(item['zh-CN']), len(item['en']))
            for lang in ('zh-CN', 'en'):
                self.assertTrue(all(s.strip() for s in item[lang]))

    def test_source_manifest(self):
        self.assertEqual(project_paths.BASE, ROOT)
        self.assertEqual(reader.database_paths()[0], ROOT)
        self.assertEqual(project_paths.OVERLAY, ROOT / 'vendor/Overlay.exe')
        self.assertEqual(len(release.SOURCE), len(set(release.SOURCE)))
        for name in release.SOURCE:
            self.assertTrue((ROOT / name).is_file(), name)
            self.assertFalse(name.startswith(('tools/diagnostics/', 'data/', '.build/', '.updates/')))
        for folder in ('src', 'tests'):
            for path in (ROOT / folder).rglob('*'):
                if path.suffix in ('.cs', '.csproj', '.py', '.html', '.css', '.js', '.npy', '.json', '.txt'):
                    if 'obj' not in path.parts and 'bin' not in path.parts:
                        self.assertIn(path.relative_to(ROOT).as_posix(), release.SOURCE)

    def test_installed_paths_for_old_updaters(self):
        deps = {'vendor/Overlay.exe': project_paths.OVERLAY}
        package = release.windows(deps)
        self.assertEqual(package['program/Overlay.exe'], project_paths.OVERLAY)
        self.assertEqual(package['program/portable.flag'], b'StormNotebook')
        for name in updater.REQUIRED:
            if not name.startswith(('runtime/', 'dotnet/')):
                self.assertIn('program/' + name, package)
        for name, source in release.PROGRAM.items():
            self.assertEqual(package['program/' + name], ROOT / source)
        self.assertFalse(any(name.startswith('program/src/') for name in package))

    def test_browser_and_obs_urls(self):
        server = self.enterContext(app.LocalServer(('127.0.0.1', 0), app.Handler))
        self.enterContext(patch.object(app, 'host', f'127.0.0.1:{server.server_port}'))
        worker = threading.Thread(target=server.serve_forever, args=(.05,), daemon=True)
        worker.start()
        self.addCleanup(worker.join)
        self.addCleanup(server.shutdown)
        routes = {
            '/': 'index.html', '/app.js': 'app.js', '/style.css': 'style.css',
            '/release-notes': 'releases.json',
            '/obs': 'obs.html', '/obs/': 'obs.html', '/obs/tracks.js': 'obs-tracks.js',
            '/obs/scenes.js': 'obs-scenes.js', '/obs/overlay.css': 'obs.css',
            '/obs/overlay.js': 'obs.js', '/game/' + 'a'*24 + '/analysis': 'situation/analysis.html',
        }
        routes.update({url: 'situation/' + name for url, (name, _) in app.SITUATION_ASSETS.items()})
        for url, name in routes.items():
            with self.subTest(url=url), closing(HTTPConnection(app.host, timeout=4)) as client:
                client.request('GET', url)
                response = client.getresponse()
                self.assertEqual(response.status, 200)
                self.assertEqual(response.read(), (ROOT / release.PROGRAM[name]).read_bytes())


if __name__ == '__main__':
    unittest.main()
