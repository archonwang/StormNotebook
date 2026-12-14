"""Read pre-verified Python MSI files without installing anything on the host."""
import ctypes as c
from contextlib import contextmanager
from pathlib import Path
import os
import shutil
import subprocess
import tempfile

work = Path(__file__).resolve().parents[1] / '.build'
output = work / 'python'
msi = c.WinDLL('msi')


def check(status):
    if status:
        raise c.WinError(status)


@contextmanager
def opened(fn, *args):
    handle = c.c_uint()
    check(fn(*args, c.byref(handle)))
    try:
        yield handle
    finally:
        msi.MsiCloseHandle(handle)


def records(db, sql):
    with opened(msi.MsiDatabaseOpenViewW, db, sql) as view:
        check(msi.MsiViewExecute(view, 0))
        while True:
            record = c.c_uint()
            code = msi.MsiViewFetch(view, c.byref(record))
            if code == 259:
                return
            check(code)
            try:
                yield record
            finally:
                msi.MsiCloseHandle(record)


def rows(db, table):
    for rec in records(db, 'SELECT * FROM `' + table + '`'):
        strings = []
        for i in range(1, msi.MsiRecordGetFieldCount(rec) + 1):
            buf = c.create_unicode_buffer(4096)
            length = c.c_uint(len(buf))
            check(msi.MsiRecordGetStringW(rec, i, buf, c.byref(length)))
            strings.append(buf.value)
        yield strings


def unpack(db, folder):
    for _, _, _, name, *_ in rows(db, 'Media'):
        if not name.startswith('#'):
            raise ValueError(name)
        cab = folder / 'archive.cab'
        query = "SELECT `Data` FROM `_Streams` WHERE `Name`='" + name[1:] + "'"
        for rec in records(db, query):
            with cab.open('wb') as stream:
                buf = c.create_string_buffer(65536)
                while True:
                    length = c.c_uint(len(buf))
                    check(msi.MsiRecordReadStream(rec, 1, buf, c.byref(length)))
                    if not length.value:
                        break
                    stream.write(buf.raw[:length.value])
        subprocess.run([Path(os.environ['SystemRoot']) / 'System32/expand.exe',
                        cab, '-F:*', folder], stdout=subprocess.DEVNULL, check=True)
    parents = {key: (parent, name.split(':')[0].split('|')[-1])
               for key, parent, name in rows(db, 'Directory')}
    dirs = {key: loc for key, _, loc, *_ in rows(db, 'Component')}
    for key, component, name, size, *_ in rows(db, 'File'):
        loc = dirs[component]
        rel = Path(name.split('|')[-1])
        while loc not in ('InstallDirectory', 'TARGETDIR'):
            loc, part = parents[loc]
            rel = part / rel
        target = (output / rel).resolve()
        source = (folder / key).resolve()
        if not target.is_relative_to(output) or not source.is_relative_to(folder):
            raise ValueError('Bad file path')
        if source.stat().st_size != int(size):
            raise ValueError(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)


if __name__ == '__main__':
    output.mkdir(exist_ok=True)
    for part in ('core', 'exe', 'lib', 'tcltk'):
        package = work / 'python-msi' / (part + '.msi')
        with opened(msi.MsiOpenDatabaseW, str(package), None) as db, tempfile.TemporaryDirectory(dir=work) as tmp:
            unpack(db, Path(tmp))
            print('Extracted', part)
