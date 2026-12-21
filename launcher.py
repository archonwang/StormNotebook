"""Stable launcher. Never overwrite a running Python installation on Windows."""
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import time
import updater


def existing():
    try:
        with socket.create_connection(('127.0.0.1', 18764), timeout=.25):
            return True
    except OSError:
        return False


def cleanup(root, state):
    # Keep only the current, pending and previous installations. Do not follow links.
    folder = root / '.updates'
    if not folder.is_dir() or folder.is_junction() or folder.is_symlink():
        return
    keep = [state.get(k) for k in ('active', 'previous', 'pending')]
    for path in folder.iterdir():
        if path.name in keep or path.is_symlink() or path.is_junction() or not path.is_dir():
            continue
        managed = updater.is_slot(path.name) and (path / 'manifest.json').is_file()
        stale = re.fullmatch('tmp-[a-z0-9_]{8}', path.name) and time.time()-path.stat().st_mtime > 86400
        if (managed or stale) and path.resolve().parent == folder.resolve():
            shutil.rmtree(path, ignore_errors=True)


def start_slot(root, slot, args):
    program = updater.verify_slot(root, slot)
    token = os.urandom(12).hex()
    ready = updater.storage(root) / ('ready-' + token)
    cmd = [program / 'runtime/python.exe', '-E', '-B', '-X', 'utf8',
           'app.py', '--boot', token, *args]
    proc = subprocess.Popen(cmd, cwd=program)
    deadline = time.monotonic() + 35
    while proc.poll() is None and not ready.exists() and time.monotonic() < deadline:
        time.sleep(.1)
    if ready.exists():
        try:
            ready.unlink(missing_ok=True)
        except OSError:
            pass
        return proc.wait()
    if proc.poll() is None:
        proc.terminate()
        proc.wait()
    if proc.returncode == 0 and existing():
        return 0
    raise updater.InvalidUpdate('新版未能启动')


def launch(base, args):
    root = updater.home(base)
    state = updater.load(root)
    if not existing():
        try:
            cleanup(root, state)
        except OSError:
            pass
        attempted = set()
        for key in ('pending', 'active', 'previous'):
            slot = state.get(key)
            if not updater.is_slot(slot) or slot in attempted:
                continue
            if updater.version(updater.tag_of(slot)) <= updater.version('v' + updater.VERSION):
                continue
            attempted.add(slot)
            try:
                return start_slot(root, slot, args)
            except (OSError, ValueError, updater.InvalidUpdate) as exc:
                import i18n
                print(i18n.translate('新版启动失败，继续使用旧版。',i18n.language()), type(exc).__name__, flush=True)
                try:
                    updater.startup_failed(root, slot)
                except OSError:
                    pass
    return subprocess.call([sys.executable, '-E', '-B', '-X', 'utf8', 'app.py', *args], cwd=base)


if __name__ == '__main__':
    sys.exit(launch(Path(__file__).resolve().parent, sys.argv[1:]))
