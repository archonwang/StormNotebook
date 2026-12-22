"""Read a single indexed game's chat on demand, without adding chat to /library."""
from collections import Counter
from contextlib import closing
from functools import lru_cache
import importlib
import json
import os
import subprocess

from reader import BASE, DOTNET, db, mpyq, protocol, stamp_of, txt

DLL = BASE / 'vendor/HeroesDecode/tools/net10.0/any/Chat.dll'
CHANNELS = {0: 'All', 1: 'Allies', 4: 'Observers', 10: 'Enemies'}


def _fallback(path):
    """Incomplete replays can be rejected by the full match parser."""
    with open(path, 'rb') as f:
        archive = mpyq.MPQArchive(f, listfile=False)
        header = protocol.decode_replay_header(archive.header['user_data_header']['content'])
        try:
            pr = importlib.import_module('protocol' + str(header['m_version']['m_baseBuild']))
        except ImportError:
            pr = protocol
        data = pr.decode_replay_initdata(archive.read_file('replay.initData'))['m_syncLobbyState']
        slots = {s['m_userId']: s for s in data['m_lobbyState']['m_slots'] if s['m_userId'] is not None}
        users = data['m_userInitialData']
        out = {'teams': [], 'local': []}
        complete = True
        for key, stream, decode, event, field in (
            ('teams', 'replay.game.events', pr.decode_replay_game_events, 'NNet.Game.STriggerChatMessageEvent', 'm_chatMessage'),
            ('local', 'replay.message.events', pr.decode_replay_message_events, 'NNet.Game.SChatMessage', 'm_string'),
        ):
            try:
                raw = archive.read_file(stream)
                if raw is None:
                    # mpyq returns None for both missing and zero-length streams.
                    entry = archive.get_hash_table_entry(stream)
                    if not entry or archive.block_table[entry.block_table_index].size:
                        complete = False
                    continue
                for e in decode(raw):
                    if e['_event'] != event:
                        continue
                    user = e['_userid']['m_userId']
                    slot = slots.get(user, {})
                    channel = e.get('m_recipient', 1)
                    out[key].append(dict(loop=e['_gameloop'], id=txt(slot.get('m_toonHandle')),
                        name=txt(users[user]['m_name']) if user < len(users) else '',
                        team=-1 if slot.get('m_observe') else slot.get('m_teamId', -1),
                        channel=CHANNELS.get(channel, 'Unknown'),
                        text=e[field].decode('utf-8', 'replace')))
            except Exception:
                # Keep already decoded lines from truncated streams.
                complete = False
        return out, complete


def _combine(data):
    # Pair each local echo at most once. The two streams encode emotes
    # differently and the game event can trail the local event by a few ticks.
    result = list(data['teams'])
    available = set(range(len(result)))
    for m in data['local'] or ():
        candidates = [i for i in available if result[i]['id'] == m['id']
                      and (m['id'] or result[i]['name'] == m['name'])
                      and abs(result[i]['loop'] - m['loop']) <= 8
                      and (result[i]['text'] == m['text'] or '\x0e' in m['text'])]
        if candidates:
            i = min(candidates, key=lambda i: (abs(result[i]['loop'] - m['loop']), i))
            available.remove(i)
            result[i]['channel'] = m['channel']
        else:
            result.append(m)
    for m in result:
        m['text'] = m['text'].replace('\x0e', '').replace('\x0f', '')
    return [m for m in result if m['text'].strip()]


@lru_cache(maxsize=96)
def _read(path, stamp):
    try:
        raw = subprocess.run([DOTNET, str(DLL), path], capture_output=True, check=True,
                             timeout=15, creationflags=subprocess.CREATE_NO_WINDOW).stdout
        data, complete = json.loads(raw), True
    except (OSError, subprocess.SubprocessError, ValueError):
        data, complete = _fallback(path)
    if stamp_of(os.stat(path)) != stamp:
        raise ValueError('录像读取期间发生变化')
    return _combine(data), complete


def game_chat(uid):
    with closing(db()) as c:
        sources = c.execute("SELECT path,stamp FROM files WHERE uid=? AND error='' ORDER BY path", (uid,)).fetchall()
    if not sources:
        return {'error': '未找到这局录像，请刷新对局记录。'}
    lines, seen = [], Counter()
    complete = True
    readable = False
    for path, stamp in sources:
        try:
            if stamp_of(os.stat(path)) != stamp:
                raise ValueError('录像已更改')
            messages, ok = _read(path, stamp)
        except Exception:
            complete = False
            continue
        complete &= ok
        readable |= ok or bool(messages)
        # Copies and reconnect segments overlap. Preserve repeat counts within
        # a single source, even when two identical messages share a game loop.
        counts = Counter()
        for m in messages:
            key = (m['loop'], m['id'] or m['name'], m['team'], m['text'])
            counts[key] += 1
            if counts[key] > seen[key]:
                lines.append(m)
        seen |= counts
    if not readable:
        return {'error': '无法读取聊天，请确认原录像仍在本机，或重新扫描录像。'}
    return {'messages': sorted(lines, key=lambda m: m['loop']), 'partial': not complete}
