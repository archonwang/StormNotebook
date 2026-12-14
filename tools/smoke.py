"""Run with a temporary database. Never walk a real user's Accounts folder."""
import contextlib
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import reader
import app
import chat
import live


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
