from .state import *

LOCK = {
    "奥特兰克战道": ["AllianceCavalry", "HordeCavalry"],
    "恐魔园": ["GardenTerror"],
    "永恒战场": ["BossDuelLanerHeaven", "BossDuelLanerHell"],
    "沃斯卡娅铸造厂": ["VolskayaVehicle"],
    "蛛后墓": ["SoulEater"],
}


def blocks(j):
    m = GAMES[j]["map"]
    if m not in LOCK:
        return []
    live = set()
    result = []
    for t, k, s, v in stream(j)["seq"]:
        if k not in ("born", "gone") or v[0] not in LOCK[m]:
            continue
        was = bool(live)
        if k == "born":
            live.add(v[:2] if isinstance(v, tuple) else tuple(v[:2]))
        else:
            live.discard(tuple(v[:2]))
        if was != bool(live):
            result.append((t, int(bool(live))))
    return result
