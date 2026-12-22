"""Offline updater regression tests with synthetic releases and disposable directories."""
import hashlib
import io
import json
import ssl
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src/backend'))
import updater as u
import launcher

TAG = 'v' + str(u.version('v' + u.VERSION)[0]+1) + '.0.0'


def package(extra=None):
    buf = io.BytesIO()
    files = {key: b'test' for key in u.REQUIRED}
    files.update({'portable.flag': b'StormNotebook', 'version.txt': TAG[1:].encode()})
    with zipfile.ZipFile(buf, 'w') as z:
        for name, content in files.items():
            z.writestr('StormNotebook/program/'+name, content)
        z.writestr('StormNotebook/data/notebook.sqlite', b'do not extract')
        if extra:
            z.writestr('StormNotebook/program/'+extra, b'unsafe')
    # ZipFile on Windows normalizes separators on write. Preserve the malformed
    # entry in both the local and the central header for the rejection test.
    return buf.getvalue().replace(b'unsafe/path', b'unsafe\\path')


def metadata(blob):
    name = f'StormNotebook-{TAG}-windows-x64.zip'
    return dict(tag_name=TAG, draft=False, prerelease=False, assets=[dict(
        name=name, state='uploaded', size=len(blob),
        browser_download_url=f'https://github.com/{u.REPO}/releases/download/{TAG}/{name}',
        digest='sha256:'+hashlib.sha256(blob).hexdigest())])


class UpdateTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)
        self.base = self.root/'program'
        self.base.mkdir()
        (self.base/'portable.flag').write_bytes(b'StormNotebook')
        (self.base/'app.py').write_bytes(b'old')
        (self.root/'data').mkdir()
        (self.root/'data/notebook.sqlite').write_bytes(b'private')
        self.app = u.Updater(self.base)

    def tearDown(self):
        self.assertEqual((self.base/'app.py').read_bytes(), b'old')
        self.assertEqual((self.root/'data/notebook.sqlite').read_bytes(), b'private')

    def wait(self):
        deadline = time.monotonic() + 8
        while self.app.status()['busy'] and time.monotonic() < deadline:
            time.sleep(.015)
        self.assertFalse(self.app.status()['busy'])
        return self.app.status()['phase']

    def apply(self, blob, action='check', release=None):
        info = release or metadata(blob)
        def fetch(url):
            return io.BytesIO(json.dumps(info).encode() if url == u.LATEST else blob)
        with patch.object(u, 'fetch', side_effect=fetch):
            self.app.command(action)
            return self.wait()

    def test_version_and_trust(self):
        self.assertGreater(u.version('v1.10.0'),u.version('v1.9.9'))
        for tag in ('test','v1.1.1-beta','v01.1.0','v1.2','v1.0.0/../'):
            with self.assertRaises(u.InvalidUpdate):
                u.version(tag)
        for field,value in [('browser_download_url','https://example.org/pkg'),
                            ('digest',None),('size',u.LIMIT+1)]:
            info=metadata(b'x')
            info['assets'][0][field]=value
            with self.assertRaises(u.InvalidUpdate):
                u.asset(info)
        for url in ('http://github.com/a','https://example.org/file','file:///example'):
            with self.assertRaises(u.InvalidUpdate):
                u.Redirects().redirect_request(None,None,302,'',{},url)

    def test_default_disabled_and_no_downgrade(self):
        self.assertFalse(self.app.status()['enabled'])
        for tag in ['v0.0.1','v'+u.VERSION]:
            self.assertEqual(self.apply(b'',release=dict(tag_name=tag,draft=False,prerelease=False)), 'current')
            message=self.app.status()['message']
            if tag=='v0.0.1':
                self.assertIn(tag,message)
                self.assertIn(u.VERSION,message)
            else:
                self.assertEqual(message,'')
        self.assertFalse(u.load(self.root).get('enabled'))

    def test_tls_and_error_reporting(self):
        ctx = u.update_context()
        self.assertTrue(ctx.check_hostname)
        self.assertEqual(ctx.verify_mode,ssl.CERT_REQUIRED)
        if sys.platform=='win32':
            for flag in (ssl.VERIFY_X509_PARTIAL_CHAIN, ssl.VERIFY_X509_STRICT):
                self.assertTrue(ctx.verify_flags & flag)
        cases=[
            (URLError(ssl.SSLCertVerificationError('bad chain')), '证书'),
            (URLError(u.socket.gaierror('unresolved')), 'DNS'),
            (HTTPError(u.LATEST,404,'missing',{},None), '未找到正式版'),
            (HTTPError(u.LATEST,403,'quota',{'X-RateLimit-Remaining':'0'},None), '上限'),
            (PermissionError(), '写入')]
        for error,word in cases:
            with self.subTest(word=word), patch.object(u,'fetch',side_effect=error) as fetch:
                self.app.command('check')
                self.assertEqual(self.wait(),'failed')
                self.assertIn(word,self.app.status()['message'])
                self.assertEqual(fetch.call_count,1)

    def test_retry_interrupted_check(self):
        info=dict(tag_name='v'+u.VERSION,draft=False,prerelease=False)
        with patch.object(u,'fetch',side_effect=[URLError(TimeoutError()),io.BytesIO(json.dumps(info).encode())]) as fetch:
            self.app.command('check')
            self.assertEqual(self.wait(),'current')
            self.assertEqual(fetch.call_count,2)

    def test_previous_check_error_is_retried_on_launch(self):
        u.save(self.root,dict(enabled=True,error='last check failed',failed=''))
        self.app=u.Updater(self.base)
        # Run one scheduling cycle synchronously, with the HTTP worker still threaded.
        with patch.object(u.threading,'Thread') as spawn:
            self.app.start()
            poll=spawn.call_args.kwargs['target']
        with patch.object(u,'latest',return_value={'tag_name':'v'+u.VERSION}) as latest:
            with patch.object(u.time,'sleep',side_effect=StopIteration), self.assertRaises(StopIteration):
                poll()
            self.assertEqual(self.wait(),'current')
        self.assertFalse(u.load(self.root)['error'])
        self.assertEqual(latest.call_count,1)

    def test_ready_cancel_and_activation(self):
        self.assertEqual(self.apply(package(),'enable'),'ready')
        slot=u.load(self.root)['pending']
        self.assertTrue(u.Updater(self.base).status()['enabled'])
        self.assertEqual(u.home(u.verify_slot(self.root,slot)),self.root)
        self.app.command('cancel')
        self.assertFalse(u.load(self.root)['pending'])
        self.assertEqual(self.apply(package()),'ready')
        self.app.command('disable')
        self.assertFalse(u.load(self.root)['pending'])
        self.assertFalse(u.Updater(self.base).status()['enabled'])
        self.assertEqual(self.apply(package()),'ready')
        new=u.load(self.root)['pending']
        u.confirm_start(self.root,new)
        self.assertEqual(u.load(self.root)['active'],new)
        self.assertFalse(u.load(self.root)['pending'])

    def test_failure_skip_manual_retry(self):
        blob=package()
        for other in [blob[:-1],b'?'+blob[1:]]:
            self.assertEqual(self.apply(other,release=metadata(blob)),'failed')
            self.assertFalse(u.load(self.root).get('pending'))
        self.app.command('skip')
        self.assertEqual(self.apply(blob,'enable'),'skipped')
        self.assertEqual(self.apply(blob),'ready')

    def test_paths_and_corruption(self):
        for path in ('../bad','C:/bad','unsafe\\path','app.py:extra','CON','a./b','APP.PY'):
            self.assertEqual(self.apply(package(path)),'failed',path)
        self.assertEqual(self.apply(package()),'ready')
        slot=u.load(self.root)['pending']
        (u.verify_slot(self.root,slot)/'app.py').write_bytes(b'bad')
        with patch.object(launcher,'existing',return_value=False),patch.object(launcher.subprocess,'call',return_value=0) as run:
            self.assertEqual(launcher.launch(self.base,[]),0)
            self.assertEqual(run.call_args.kwargs['cwd'],self.base)
        status=u.Updater(self.base).status()
        self.assertEqual(status['phase'],'failed')
        self.assertEqual(status['target'],TAG)

    def test_cancel_in_progress(self):
        gate, entered=threading.Event(),threading.Event()
        blob=package()
        def slow(url):
            if url==u.LATEST:
                return io.BytesIO(json.dumps(metadata(blob)).encode())
            entered.set()
            gate.wait(2)
            return io.BytesIO(blob)
        with patch.object(u,'fetch',side_effect=slow):
            self.app.command('enable')
            self.assertTrue(entered.wait(2))
            self.app.command('cancel')
            gate.set()
            self.assertEqual(self.wait(),'cancelled')
        self.assertFalse(u.load(self.root).get('pending'))

    def test_offline(self):
        with patch.object(u,'fetch',side_effect=TimeoutError):
            self.app.command('enable')
            self.assertEqual(self.wait(),'failed')
        self.app.command('cancel')
        self.assertFalse(u.load(self.root)['error'])
        self.assertTrue(u.load(self.root)['enabled'])


if __name__=='__main__':
    unittest.main()
