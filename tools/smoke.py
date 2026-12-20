"""Run with a temporary database. Never walk a real user's Accounts folder."""
import contextlib
import pathlib
import shutil
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import reader
import app
import chat
import live


def check_migration():
    # All installs and replay paths are disposable, including the update slot.
    with tempfile.TemporaryDirectory() as temp:
        root = pathlib.Path(temp)
        old = root / '旧版'
        reader.BASE = old / '.updates' / 'v1.1.1-123456789abc' / 'program'
        reader.BASE.mkdir(parents=True)
        (reader.BASE / 'portable.flag').touch()
        reader.ROOT = root
        reader.set_replay_folder(str(old))
        with contextlib.closing(reader.db()) as c, c:
            c.execute("INSERT INTO tags VALUES ('example','开团果断')")
            c.execute("INSERT INTO settings VALUES ('situation_live','1')")
            payload = reader.dump(['2026-01-01 10:00:00','Battlefield of Eternity',50001,[],1])
            c.execute("INSERT INTO files VALUES ('demo','1','','game',?,'')", (payload,))
        assert app.library()['migration'] == dict(directory=str(old), atRoot=False)
        new = root / '新 版'
        reader.BASE = new / 'program'
        reader.BASE.mkdir(parents=True)
        (reader.BASE / 'portable.flag').touch()
        shutil.copytree(old / 'data', new / 'data')
        for legacy in (False, True):
            if legacy:
                shutil.copy2(old / 'data/notebook.sqlite', new / 'notebook.sqlite')
                with contextlib.closing(reader.db()) as c, c:
                    c.execute("UPDATE tags SET value='旧目录优先'")
            library = app.library()
            assert library['migration'] == dict(directory=str(new), atRoot=legacy)
            assert library['tags']['example'] == ('旧目录优先' if legacy else '开团果断')
            assert library['games'][0]['id'] == 'game'
            assert library['root'] == str(old.resolve())
            with contextlib.closing(reader.db()) as c:
                assert c.execute("SELECT value FROM settings WHERE id='situation_live'").fetchone() == ('1',)
        assert not (new / '.updates').exists()
    print('OK: manual migration, legacy database and active update location')


def check():
    with tempfile.TemporaryDirectory() as temp:
        reader.BASE = pathlib.Path(temp)
        original = reader.BASE / '空录像夹'
        original.mkdir()
        reader.ROOT = original
        assert app.library()['configured'] is False
        assert app.library()['games'] == []
        reader.set_replay_folder(str(original))
        with contextlib.closing(reader.db()) as connection:
            assert reader.configured(connection)
            assert reader.replay_folder(connection) == original
            assert connection.execute('SELECT count(*) FROM tags').fetchone()[0] == 0
        reader.scan()
        assert reader.status['total'] == 0 and not reader.status['error']
        assert app.library()['configured']
        assert reader.BASE.joinpath('data/notebook.sqlite').is_file()
        assert 'error' in chat.game_chat('0'*24)
        event = dict(id='demo', name='Player', team=0, loop=12, text='hello', channel='Allies')
        assert len(chat._combine({'teams':[event], 'local':[{**event, 'loop':11}]})) == 1
        private = 'private-example'
        panel = dict(map='花村寺', player='Demo', preview=True, scope='all', seconds=0,
                     rows=[dict(side='队友', name='Player', tag=private, id=private,
                                ally='—', enemy='—', fav='—')])
        assert private not in reader.dump(live.obs_state(panel))
    print('OK: setup, database, chat and OBS privacy')


if __name__ == '__main__':
    check()
    check_migration()
