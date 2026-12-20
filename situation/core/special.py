from .state import *
from . import events as build

BAY = "黑心湾"
CURSE = "诅咒谷"
DRAGON = "巨龙镇"
IMM = "永恒战场"
V = config["events"]
alive = [13, 56]
fort = [25, 68]
imm = set(["BossDuelLanerHeaven", "BossDuelLanerHell"])
shrines = ("DragonShireShrineSun", "DragonShireShrineMoon")


def four(j, ts, x, f, e, ds=None):
    m = GAMES[j]["map"]
    ds = ds if ds is not None else stream(j)
    rows = list(only(j, ds))
    z = 0
    targets = core(j, ds)
    debt = [0, 0]
    saved = [0.0, 0.0]
    control = {}
    duel = False
    vehicle = None
    active = None
    started = -1000.0
    strength = 0.0
    born = None
    pos = None
    ready = False
    fees = [None, None]
    flag = None
    chest = set()
    coins = set()
    preview = live = False
    boss = {}
    bpos = {}
    cnt = [0, 0]
    last = -1000.0
    for i, t in enumerate(ts):
        while z < len(rows) and rows[z][0] <= t:
            at, k, s, v = rows[z]
            z += 1
            if k == "pos":
                for u, b, px, py in v:
                    if u == "JungleGraveGolemLaner":
                        if b in boss.values():
                            bpos[b] = (at, px, py)
                    elif b == active and (
                        (m == DRAGON and u == "VehicleDragon") or (m == IMM and u in imm)
                    ):
                        pos = (at, px, py)
                continue
            if k == "stat":
                if s == "TributeCollected":
                    b = int(v["TeamID"]) - 1
                    debt[b] += 1
                    live = False
                if s == "RavenCurseActivated":
                    active = int(v["TeamID"]) - 1
                    assert v["TeamScore"] == 3 == debt[active] and v["OpponentScore"] == debt[1 - active]
                    debt[active] = 0
                    started = at
                if s == "DragonKnightActivated":
                    active = int(v["TeamID"]) - 1
                    assert all(control.get(p) == active for p in shrines) and flag == active
                    started = at
                    pos = None
                    vehicle = born
                    control.clear()
                    ready = False
                if s == "GhostShipCaptured":
                    active = int(v["TeamID"]) - 1
                    assert flag == active
                    started = at
                    fee = v["TeamScore"]
                    fees[active] = fee + 2
                    saved = [0.0, 0.0]
                    saved[1 - active] = min(
                        1, v["OpponentScore"] / (fees[1 - active] or fee - 2 * cnt[active])
                    )
                    cnt[active] += 1
                if s == "Boss Duel Started":
                    duel = True
                if s == "Immortal Defeated":
                    active = int(v["Winning Team"]) - 1
                    assert born and born[0] == at and born[1] == active
                    vehicle = born[2]
                    started = at
                    strength = v["Immortal Power Percent"] / 100.0
                    pos = None
                    duel = False
                continue
            u, idx = v[:2]
            if k == "owner":
                if u in shrines:
                    control[u] = s
                if u == "VehicleDragon":
                    flag = s
                    born = idx
                    if active is None:
                        ready = True
                if u == "GhostShipBeacon":
                    flag = s
                    if s is None:
                        active = None
                        saved = [0.0, 0.0]
                continue
            if u == "RavenLordTributePreview":
                preview = k == "born"
            if u == "RavenLordTribute":
                live = k == "born"
            if u in ("DocksTreasureChest", "ItemCannonball"):
                pool = chest if u == "DocksTreasureChest" else coins
                if k == "born":
                    pool.add(idx)
                else:
                    pool.discard(idx)
            if u == "JungleGraveGolemLaner":
                if k == "born" and s in (0, 1):
                    boss[idx] = s
                if k == "gone":
                    b = boss.pop(idx, None)
                    if b not in boss.values():
                        bpos.pop(b, None)
            if u in imm and k == "born":
                assert active is None and (born is None or born[0] != at)
                born = (at, s, idx)
            if u == "VehicleDragon" and k == "born":
                born = idx
                ready = True
            if k == "gone" and (u == "VehicleDragon" or u in imm) and idx == vehicle:
                active = vehicle = pos = flag = None
                ready = False
        if m == CURSE and active is not None and t >= started + 70:
            active = None
        stage = 0
        own = 0.0
        gap = [0.0, 0.0]
        sustain = 0.0
        stock = [0.0, 0.0]
        age = [0.0, 0.0]
        opp = 0.0
        if m == DRAGON and active is None:
            current = [control.get(u) for u in shrines]
            own = sum(side(b) for b in current) / 2
            if any(b != None for b in current) or ready:
                stage = 2
            if current[0] != None and current[0] == current[1] and flag == current[0]:
                gap[flag] = 1.0
        if m == CURSE:
            gap = [k / 3 for k in debt]
            stage = 2 if live else 1 if preview else 0
            opp = 1.0 if live else 0.3 if preview else 0.0
        if m == BAY:
            stage = 2 if chest or coins else 0
            opp = min(1.0, len(chest) * 0.65 + len(coins) * 0.08)
            if active != None:
                gap = saved.copy()
        if m == IMM and duel:
            stage = 2
        if active is not None:
            b = active
            other = 1 - b
            sg = side(b)
            stage = 3
            elapsed = t - started
            age[b] = elapsed
            stock[b] = 1.0
            power = max(0, 1 - elapsed / 70) if m == CURSE else 1.0
            f[i, 3] = sg * power
            f[i, 4] = sg * power * exp(-elapsed / 48)
            if m == IMM:
                f[i, 5] = sg * strength
            if m == BAY:
                f[i, 5] = sg * max(0, 1 - elapsed / 40)
            near = deep = 0.0
            if pos and 0 <= t - pos[0] <= 18:
                dist = hypot(pos[1] - targets[other][0], pos[2] - targets[other][1])
                near = max(0, 1 - dist / 85)
                deep = max(0, 1 - dist / 35)
            e[i, 7 + b] = near
            e[i, 9 + b] = deep
            f[i, 9:14] = [
                sg * power * near,
                sg * power * deep,
                sg * power * min(1, x[i, fort[b]]),
                sg * power * max(0.0, (5 - x[i, alive[other]]) / 3),
                sg * power * max(0.0, (x[i, alive[b]] - x[i, alive[other]]) / 3),
            ]
            if m in (CURSE, BAY) and b in boss.values():
                far = bpos.get(b)
                advance = (
                    max(0, 1 - hypot(far[1] - targets[other][0], far[2] - targets[other][1]) / 90)
                    if far and t - far[0] <= 18
                    else 0.0
                )
                f[i, 15] = sg * power * (0.4 + 0.6 * advance)
        f[i, 0:3] = [own, gap[0] - gap[1], sustain]
        f[i, 14] = opp * (x[i, alive[0]] - x[i, alive[1]]) / 5
        e[i, :7] = [own, *gap, *stock, *age]
        e[i, 11] = stage
    return f, e


def side(s):
    return 1 if s == 0 else -1 if s == 1 else 0


def only(j, ds):
    m = GAMES[j]["map"]
    v = V[m]
    for t, k, s, a in ds["seq"]:
        if t < 0:
            continue
        if k == "stat":
            if s in v["keys"] and s in build.statset:
                yield t, k, s, a
        elif k == "pos":
            z = [
                (u, b, x, y)
                for u, b, x, y in a
                if b in (0, 1)
                and x > 0
                and y > 0
                and (
                    u in ("VehicleDragon", "JungleGraveGolemLaner")
                    and "pos" in v["events"].get(u, {})
                    or m == IMM
                    and u in imm
                )
            ]
            if z:
                yield t, k, s, z
        elif k in ("born", "owner", "gone"):
            u = a[0]
            if (m == IMM and u in imm) or k in v["events"].get(u, {}):
                yield t, k, s, a
