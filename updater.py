"""Opt-in release updates. Only the launcher selects a new program at startup."""
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import socket
import ssl
import stat
import tempfile
import threading
import time
from urllib.parse import urlsplit
from urllib.error import HTTPError, URLError
from urllib.request import build_opener, HTTPRedirectHandler, HTTPSHandler, Request
import zipfile

BASE = Path(__file__).resolve().parent
VERSION = (BASE / 'version.txt').read_text(encoding='ascii').strip()
REPO = 'worcher/StormNotebook'
LATEST = f'https://api.github.com/repos/{REPO}/releases/latest'
LIMIT = 192 * 1024 * 1024
INTERVAL = 6 * 3600
TAG = r'v(0|[1-9]\d{0,7})\.(0|[1-9]\d{0,7})\.(0|[1-9]\d{0,7})'
SLOT = TAG + r'-[a-f0-9]{12}'
HOSTS = {'api.github.com', 'github.com', 'release-assets.githubusercontent.com',
         'objects.githubusercontent.com', 'github-releases.githubusercontent.com'}
REQUIRED = {'portable.flag', 'version.txt', 'app.py', 'reader.py', 'live.py', 'postgame.py',
            'updater.py', 'runtime/python.exe', 'index.html', 'app.js', 'style.css',
            'obs.html', 'obs.css', 'obs.js', 'Overlay.exe', 'dotnet/dotnet.exe',
            'situation/service.py', 'situation/stream.py', 'situation/core/engine.py',
            'situation/analysis.html', 'situation/analysis.js', 'situation/overlay.html',
            'situation/overlay.js', 'situation/widget.html', 'situation/widget.js', 'situation/poll.js',
            'situation/model/rules.json', 'situation/model/create.txt', 'situation/model/convert.txt',
            'situation/model/more45_push.txt', 'situation/model/more45_broad.txt',
            'situation/model/travel.txt', 'situation/model/surv.npy', 'situation/model/surv_new.npy',
            'runtime/Lib/site-packages/numpy/__init__.py'}


class InvalidUpdate(Exception):
    pass


class Cancelled(Exception):
    pass


def version(tag):
    match = re.fullmatch(TAG, str(tag), re.ASCII)
    if not match:
        raise InvalidUpdate('版本号不符合正式版格式')
    return tuple(map(int, match.groups()))


def is_slot(name):
    return isinstance(name, str) and bool(re.fullmatch(SLOT, name, re.ASCII))


def tag_of(slot):
    return slot.rsplit('-', 1)[0] if is_slot(slot) else ''


def home(base):
    if not (base / 'portable.flag').is_file():
        return base
    parent = base.parent
    if is_slot(parent.name) and parent.parent.name == '.updates':
        return parent.parent.parent
    return parent


def load(root):
    try:
        raw = json.loads((root / '.updates/state.json').read_text(encoding='utf8'))
        if not isinstance(raw, dict):
            return {}
        return raw
    except (OSError, ValueError):
        return {}


def storage(root):
    folder = root / '.updates'
    if folder.is_symlink() or folder.is_junction():
        raise OSError('Linked update directory')
    folder.mkdir(exist_ok=True)
    return folder


def save(root, state):
    folder = storage(root)
    tmp = folder / ('.state-' + os.urandom(8).hex())
    try:
        with tmp.open('x', encoding='utf8') as f:
            json.dump(state, f, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        tmp.replace(folder / 'state.json')
    finally:
        tmp.unlink(missing_ok=True)


class Redirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urlsplit(newurl)
        if target.scheme != 'https' or target.netloc not in HOSTS:
            raise InvalidUpdate('下载地址异常')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def update_context():
    # Match CPython 3.13 on older Windows runtimes. An intermediate already
    # trusted by Windows can terminate the chain. Keep strict checks and SNI.
    context = ssl.create_default_context()
    if os.name == 'nt':
        context.verify_flags |= ssl.VERIFY_X509_STRICT | ssl.VERIFY_X509_PARTIAL_CHAIN
    context.set_alpn_protocols(['http/1.1'])
    return context


def fetch(url):
    req = Request(url, headers={'User-Agent': 'StormNotebook/' + VERSION})
    opener = build_opener(Redirects(), HTTPSHandler(context=update_context()))
    return opener.open(req, timeout=15)


def transient(error):
    if isinstance(error, HTTPError):
        return error.code in (408, 500, 502, 503, 504)
    cause = getattr(error, 'reason', error)
    return isinstance(cause, (TimeoutError, ConnectionError, http.client.IncompleteRead))


def failure_message(error, phase):
    if isinstance(error, InvalidUpdate):
        return str(error)
    if isinstance(error, HTTPError):
        if error.code == 429 or (error.code == 403 and error.headers and
                                 error.headers.get('X-RateLimit-Remaining') == '0'):
            return 'GitHub 请求次数已达上限，请稍后重试'
        if error.code == 404:
            return 'GitHub 上未找到正式版' if phase == 'checking' else 'GitHub 上未找到该版本的安装包'
        return f'GitHub 返回 HTTP {error.code}，请稍后重试'
    cause = getattr(error, 'reason', error)
    if isinstance(cause, ssl.SSLCertVerificationError):
        return 'GitHub 证书验证失败，请检查系统时间和受信任证书'
    if isinstance(cause, ssl.SSLError):
        return '无法与 GitHub 建立安全连接，请检查网络或代理设置'
    if isinstance(cause, socket.gaierror):
        return '无法解析 GitHub 域名，请检查 DNS 或代理设置'
    if isinstance(cause, TimeoutError):
        return '连接 GitHub 超时，请稍后重试'
    if isinstance(error, (URLError, http.client.HTTPException, ConnectionError)):
        return '连接 GitHub 失败，请检查网络或代理设置'
    if isinstance(error, (OSError, zipfile.BadZipFile)) or phase == 'installing':
        return '无法写入或安装更新，请检查压缩包、磁盘空间和文件夹权限'
    return '无法读取 GitHub 返回的版本信息，请稍后重试'


def latest():
    with fetch(LATEST) as response:
        raw = response.read(1024 * 1024 + 1)
    if len(raw) > 1024 * 1024:
        raise InvalidUpdate('版本信息过大')
    release = json.loads(raw)
    if release.get('draft') is not False or release.get('prerelease') is not False:
        raise InvalidUpdate('仅支持正式版')
    version(release['tag_name'])
    return release


def asset(release):
    tag = release['tag_name']
    version(tag)
    name = f'StormNotebook-{tag}-windows-x64.zip'
    url = f'https://github.com/{REPO}/releases/download/{tag}/{name}'
    found = [a for a in release['assets'] if a.get('name') == name]
    if len(found) != 1 or found[0].get('state') != 'uploaded':
        raise InvalidUpdate('没有可用的 Windows x64 安装包')
    item = found[0]
    if item.get('browser_download_url') != url:
        raise InvalidUpdate('下载地址与项目不符')
    size = item.get('size')
    if type(size) is not int or not 0 < size <= LIMIT:
        raise InvalidUpdate('安装包大小异常')
    digest = item.get('digest') or ''
    if not re.fullmatch('sha256:[0-9a-f]{64}', digest):
        raise InvalidUpdate('缺少 GitHub 的 SHA-256 校验值')
    return url, size, digest[7:]


def unpack(archive, dest, tag, checkpoint):
    # Extract only files below program/, never database, launcher or user directories.
    files = set()
    hashes = {}
    total = 0
    with zipfile.ZipFile(archive) as z:
        if len(z.infolist()) > 12000:
            raise InvalidUpdate('安装包文件过多')
        for info in z.infolist():
            checkpoint()
            parts = info.filename.rstrip('/').split('/')
            if (info.filename != info.orig_filename or parts[0] != 'StormNotebook' or any(
                    not p or p.endswith((' ', '.')) or re.search(r'[\\:<>"|?*\x00-\x1f]', p)
                    or re.fullmatch(r'(?i:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?', p)
                    or (hasattr(os.path, 'isreserved') and os.path.isreserved(p)) for p in parts)
                    or stat.S_ISLNK(info.external_attr >> 16) or info.flag_bits & 1):
                raise InvalidUpdate('安装包路径异常')
            if info.is_dir() or parts[1:2] != ['program']:
                continue
            rel = '/'.join(parts[2:])
            total += info.file_size
            if (not rel or rel.casefold() in files or total > 768 * 1024 * 1024 or
                    info.file_size > LIMIT):
                raise InvalidUpdate('安装包内容异常')
            files.add(rel.casefold())
            target = dest / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            digest = hashlib.sha256()
            with z.open(info) as source, target.open('xb') as output:
                while chunk := source.read(256 * 1024):
                    checkpoint()
                    digest.update(chunk)
                    output.write(chunk)
            hashes[rel] = digest.hexdigest()
    if (not REQUIRED.issubset(hashes) or (dest / 'portable.flag').read_bytes() != b'StormNotebook'
            or (dest / 'version.txt').read_bytes().strip() != tag[1:].encode('ascii')):
        raise InvalidUpdate('程序文件不全或版本不匹配')
    (dest.parent / 'manifest.json').write_text(json.dumps(hashes), encoding='utf8')


def verify_slot(root, slot):
    if not is_slot(slot):
        raise InvalidUpdate('安装目录无效')
    folder = storage(root) / slot
    program = folder / 'program'
    if any(p.is_symlink() or p.is_junction() for p in (folder, program)):
        raise InvalidUpdate('安装目录异常')
    hashes = json.loads((folder / 'manifest.json').read_text(encoding='utf8'))
    if not isinstance(hashes, dict) or not REQUIRED.issubset(hashes):
        raise InvalidUpdate('安装清单不完整')
    for rel, digest in hashes.items():
        path = program / rel
        if not path.resolve().is_relative_to(program.resolve()):
            raise InvalidUpdate('安装目录异常')
        with path.open('rb') as f:
            if hashlib.file_digest(f, 'sha256').hexdigest() != digest:
                raise InvalidUpdate('安装文件校验失败')
    if (program / 'version.txt').read_text(encoding='ascii').strip() != tag_of(slot)[1:]:
        raise InvalidUpdate('版本错误')
    return program


def startup_failed(root, slot):
    state = load(root)
    if state.get('active') == slot:
        state['active'] = state.pop('previous', '')
    if state.get('pending') == slot:
        state.pop('pending')
    state.update(failed=tag_of(slot), error='新版启动失败，已恢复旧版')
    save(root, state)


def confirm_start(root, slot):
    state = load(root)
    if state.get('pending') == slot:
        state.update(previous=state.get('active', ''), active=slot, pending='',
                     failed='', skipped='', error='')
        save(root, state)


class Updater:
    def __init__(self, base=BASE):
        self.root = home(base)
        self.lock = threading.RLock()
        self.state = load(self.root)
        self.worker = None
        self.cancel = threading.Event()
        self.phase, self.message, self.target, self.progress = 'idle', '', '', 0
        if self.state.get('error'):
            self.phase = 'failed'
            self.target = self.state.get('failed', '')
            self.message = self.state['error']
        elif tag_of(self.state.get('pending')):
            self.phase, self.target = 'ready', tag_of(self.state['pending'])
        elif self.state.get('skipped'):
            self.phase, self.target = 'skipped', self.state['skipped']

    def persist(self, **change):
        new = {**self.state, **change}
        save(self.root, new)
        self.state = new

    def status(self):
        with self.lock:
            return dict(version=VERSION, enabled=self.state.get('enabled') is True,
                        busy=self.worker is not None, phase=self.phase, target=self.target,
                        message=self.message, progress=self.progress, checked=self.state.get('checked', 0))

    def start(self):
        def poll():
            if self.state.get('failed'):
                # Keep rollback actions available, but retry failed metadata checks at startup.
                time.sleep(INTERVAL)
            while True:
                with self.lock:
                    if self.state.get('enabled') is True and self.worker is None and not self.state.get('pending'):
                        self.begin(False)
                time.sleep(INTERVAL)
        threading.Thread(target=poll, daemon=True, name='release-scheduler').start()

    def command(self, action):
        with self.lock:
            try:
                if action in ('disable', 'cancel', 'skip'):
                    changes = dict(pending='', error='', failed='')
                    if action == 'disable':
                        changes['enabled'] = False
                    if action == 'skip' and self.target:
                        changes['skipped'] = self.target
                    self.persist(**changes)
                    self.cancel.set()
                    self.phase = 'skipped' if changes.get('skipped') else 'cancelled'
                    self.message = ''
                elif action == 'enable':
                    self.persist(enabled=True)
                    if not self.state.get('pending'):
                        self.begin(False)
                elif action == 'check':
                    self.begin(True)
                else:
                    raise ValueError('Unknown command')
            except OSError:
                self.phase, self.message = 'failed', '无法保存设置，请检查文件夹写入权限'
            return self.status()

    def begin(self, manual):
        if self.worker is not None or self.state.get('pending'):
            return
        self.phase, self.message, self.target, self.progress = 'checking', '', '', 0
        self.cancel.clear()
        self.worker = threading.Thread(target=self.run, args=(manual,), daemon=True, name='release-check')
        self.worker.start()

    def checkpoint(self):
        if self.cancel.is_set():
            raise Cancelled()

    def step(self, phase, progress=0):
        with self.lock:
            self.checkpoint()
            self.phase, self.progress = phase, progress

    def run(self, manual):
        try:
            try:
                release = latest()
            except (OSError, http.client.HTTPException) as e:
                if not transient(e):
                    raise
                if isinstance(e, HTTPError):
                    e.close()
                if self.cancel.wait(1):
                    raise Cancelled()
                release = latest()
            tag = release['tag_name']
            with self.lock:
                self.checkpoint()
                self.persist(checked=int(time.time()))
                if version(tag) <= version('v' + VERSION):
                    self.persist(error='', failed='', skipped='')
                    self.phase = 'current'
                    if tag != 'v' + VERSION:
                        self.message = f'GitHub 最新正式版是 {tag}，低于本机 v{VERSION}，已保留当前版本。'
                    return
                self.target = tag
                if not manual and self.state.get('skipped') == tag:
                    self.phase = 'skipped'
                    return
                if not manual and self.state.get('failed') == tag:
                    self.phase, self.message = 'failed', self.state['error']
                    return
            url, size, expected = asset(release)
            folder = storage(self.root)
            with tempfile.TemporaryDirectory(dir=folder, prefix='tmp-') as temp:
                temp = Path(temp)
                archive = temp / 'release.zip'
                self.step('downloading')
                count, sha = 0, hashlib.sha256()
                with fetch(url) as stream, archive.open('xb') as f:
                    while chunk := stream.read(128 * 1024):
                        count += len(chunk)
                        if count > size:
                            raise InvalidUpdate('下载大小与发布信息不符')
                        self.step('downloading', count * 100 // size)
                        sha.update(chunk)
                        f.write(chunk)
                self.step('installing', 100)
                if count != size or sha.hexdigest() != expected:
                    raise InvalidUpdate('下载不完整或 SHA-256 校验失败')
                slot = tag + '-' + os.urandom(6).hex()
                unpack(archive, temp / 'new/program', tag, self.checkpoint)
                with self.lock:
                    self.checkpoint()
                    (temp / 'new').rename(folder / slot)
                    self.persist(pending=slot, skipped='', failed='', error='')
                    self.phase = 'ready'
        except Cancelled:
            pass
        except Exception as e:
            with self.lock:
                if not self.cancel.is_set() and self.phase != 'ready':
                    message = failure_message(e, self.phase)
                    self.phase, self.message = 'failed', message
                    try:
                        self.persist(error=message, failed=self.target)
                    except OSError:
                        pass
        finally:
            with self.lock:
                self.worker = None
