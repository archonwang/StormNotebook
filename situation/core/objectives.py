from .state import *
from .beacons import Control
from . import events as build
from .special import four

ALT = "奥特兰克战道"
BRAX = "布莱克西斯禁区"
CART = "花村寺"
EXTRA = [
    "控点差",
    "进度甲",
    "进度乙",
    "存量甲",
    "存量乙",
    "年龄甲",
    "年龄乙",
    "近防线甲",
    "近防线乙",
    "近核心甲",
    "近核心乙",
    "阶段",
    "建筑钟楼差",
    "轻甲",
    "轻乙",
    "远甲",
    "远乙",
    "雷甲",
    "雷乙",
]
FNS = [
    "当前控制",
    "进度差",
    "持续控制",
    "存量",
    "近期存量",
    "强度记录",
    "跳虫毒爆",
    "刺蛇守护",
    "雷兽",
    "接近防线",
    "核心附近",
    "破路机会",
    "守方减员",
    "进攻支援",
    "中立目标与人数差",
    "推进首领配合",
]
GARDEN = "恐魔园"
IMM = "永恒战场"
MINE = "鬼灵矿"
MOBS = {
    "天空殿": set(),
    "奥特兰克战道": {"HordeCavalry", "AllianceCavalry"},
    "巨龙镇": set(),
    "布莱克西斯禁区": {"ZergBaneling", "ZergGuardian", "ZergZergling", "ZergHydralisk", "ZergUltralisk"},
    "弹头枢纽站": set(),
    "恐魔园": {"GardenTerror"},
    "末日塔": set(),
    "永恒战场": set(),
    "沃斯卡娅铸造厂": {"VolskayaVehicle"},
    "炼狱圣坛": {"MercPunisherLaner"},
    "花村寺": set(),
    "蛛后墓": {"SoulEater"},
    "诅咒谷": set(),
    "鬼灵矿": {"UnderworldSummonedBoss"},
    "黑心湾": set(),
}
NEW = ["巨龙镇", "诅咒谷", "黑心湾"]
SHRINE = "炼狱圣坛"
SKY = "天空殿"
SPIDER = "蛛后墓"
TOWERS = "末日塔"
VER = config["events"]
VOL = "沃斯卡娅铸造厂"
WAR = "弹头枢纽站"
index = [[33, 36, 27, 13], [76, 79, 70, 56]]


def one(j, ts, x, source=None):
    m = GAMES[j]["map"]
    N = len(ts)
    E = np.zeros((N, len(EXTRA)), dtype="f")
    F = np.zeros((N, len(FNS)), dtype="f")
    if m in NEW + [IMM]:
        return four(j, ts, x, F, E, source)
    ds = source if source is not None else stream(j)
    rows = list(active_rows(j, ds))
    k0 = 0
    mob = MOBS[m]
    marks = {}
    flight = {}
    spos = [0.0, 0.0]
    seen = -999.0
    if m == WAR:
        assert "NukeTargetMinimapIconUnit" in VER[m]["events"]
        held = [[], []]
    cn = [0, 0]
    live = {}
    origin = [-999.0, -999.0]
    last = [-999.0, -999.0]
    cells = {}
    prog = [0.0, 0.0]
    hit = [0.0, 0.0]
    zerg = Control()
    z = np.zeros((2, 3), int).tolist()
    ct = 0
    clock = 0.0
    lastctrl = 0.0
    ongoing = False
    released = False
    shclose = -999
    seeds = set()
    bells = 0
    temples = {}
    tracks = {}
    hand = [0, 0]
    shots = {}
    shactive = False
    waiting = [-1.0, -1.0]
    destinations = {}
    delivered = None
    for i, t0 in enumerate(ts):
        t = float(t0)
        while k0 < len(rows) and rows[k0][0] <= t:
            a, k, s, v = rows[k0]
            k0 += 1
            if m in (CART, VOL) and ct:
                prog[0 if ct > 0 else 1] += a - clock
            clock = a
            if k == "mark":
                if s == "born":
                    marks[v[0]] = (a, v[2], v[1])
                else:
                    marks.pop(v[0], None)
                    flight.pop(v[0], None)
                continue
            if k == "sapper":
                seen = a
                spos = [0.0, 0.0]
                for b, px in v:
                    spos[b] = max(spos[b], min(1, max(0, sig(b) * (px - 124) / 50)))
                continue
            if k == "stat":
                if s == "Town Captured":
                    bells = max(-3, min(3, bells + sig(int(v["New Owner"]) - 11)))
                if s == "Altar Captured" and int(v["Firing Team"]) in (1, 2):
                    bells = sig(int(v["Firing Team"]) - 1) * (int(v["Towns Owned"]) - 3)
                if s == "HauntedMinesGolemsSpawned":
                    hit[int(v["TeamID"]) - 1] = v["SkullCount"] / 55
                if s == "SoulEatersSpawned":
                    side = int(v["TeamID"]) - 1
                    hit[side] = 0.0
                    waiting[side] = a + 15.0625
                if s == "Infernal Shrine Captured":
                    prog = [0.0, 0.0]
                    shclose = a
                    shactive = False
                    waiting[int(v["Winning Team"]) - 1] = a + 3.8125
                if s == "BraxisHoldoutMapEventComplete":
                    hit = [v["TeamOrderProgress"] / 100, v["TeamChaosProgress"] / 100]
                    released = True
                    origin = [a, a]
                if s.endswith("NukeCollected") or s.endswith("NukeDropped") or s.endswith("NukeFired"):
                    side = int(v["OwningTeam"]) - 1
                    # Unobserved re-pickups are not credited. When attribution is ambiguous
                    # remove the most recent credit first, leaving the weaker evidence.
                    if side in (0, 1):
                        if s.endswith("NukeCollected"):
                            held[side].append(a)
                        elif held[side]:
                            held[side].pop()
                        hand[side] = len(held[side])
                    if s.endswith("NukeFired") and side in (0, 1):
                        active = [
                            idx
                            for idx, (q, px, owner) in marks.items()
                            if owner == side and 0 <= a - q <= 4 and idx not in flight
                        ]
                        if len(active) == 1:
                            flight[active[0]] = side, a
                if s == "VolskayaCapturePointComplete":
                    ct = 0
                    ongoing = False
                    prog = [0.0, 0.0]
                if s == "SkyTempleActivated":
                    key = v["TempleID"]
                    shots[key] = 0
                    temples.pop(key, None)
                if s == "SkyTempleCaptured":
                    key = v["TempleID"]
                    temples[key] = (a, sig(int(v["TeamID"]) - 1))
                if s == "SkyTempleShotsFired":
                    key = v.get("TempleID", -1)
                    shots[key] = shots.get(key, 0) + 1
                    temples[key] = (a, sig(int(v["TeamID"]) - 1))
                continue
            if k == "orb":
                if (a, *v) in seeds and s in (0, 1):
                    prog[s] = (prog[s] + 1) % 3
                    seeds.remove((a, *v))
                continue
            u, idx = v[:2]
            sg = sig(s)
            if m == CART:
                if u.startswith("ControlPointMinimapIcon") and k == "born":
                    destinations[v[2:4]] = s
                if u == "Payload_Neutral" and k == "gone":
                    if s in (0, 1) and destinations.get(v[2:4]) == s:
                        delivered = (s, a)
                    destinations.clear()
            if u in mob or m == TOWERS and u == "MercGoblinSapperLaner":
                if k == "born" and sg and (m != MINE or v[2] != 0):
                    if m == BRAX and u == "ZergUltralisk" and zerg.start != round(a * 16) + ds["gate"]:
                        zerg.spawn(round(a * 16) + ds["gate"])
                        released = False
                        hit = [0, 0]
                    if not cn[s]:
                        origin[s] = a
                    waiting[s] = -1.0
                    cn[s] += 1
                    live[idx] = (u, s)
                    if m == BRAX:
                        z[s][
                            2
                            if u == "ZergUltralisk"
                            else 1
                            if u in ("ZergGuardian", "ZergHydralisk")
                            else 0
                        ] += 1
                    if m == GARDEN:
                        prog[s] = 0
                    if m == ALT:
                        cells.clear()
                        ct = 0
                        prog = [0.0, 0.0]
                if k == "gone" and idx in live:
                    name, side = live.pop(idx)
                    cn[side] -= 1
                    if m == BRAX:
                        z[side][
                            2
                            if name == "ZergUltralisk"
                            else 1
                            if name in ("ZergGuardian", "ZergHydralisk")
                            else 0
                        ] -= 1
            if m == BRAX and u == "ZergHiveControlBeacon" and k == "owner":
                zerg.owner(round(a * 16) + ds["gate"], idx, s)
            if m == SHRINE and u == "CursedShrineMinion":
                if k == "born" and a - shclose > 15:
                    shactive = True
                if k == "gone" and shactive and v[4] in (0, 1) and a - shclose > 15:
                    prog[v[4]] = min(40, prog[v[4]] + 1)
            if m == GARDEN and u == "Seed" and k == "gone":
                seeds.add((a, v[2], v[3]))
            if (m == VOL and u.startswith("ControlPointMinimapIcon")) or (
                m == CART and u == "Payload_Neutral"
            ):
                if k in ("born", "gone"):
                    ct = 0
                    prog = [0.0, 0.0]
                    ongoing = k == "born"
                if k == "owner" and ongoing:
                    ct = sg
                    lastctrl = a
            if m == ALT and u.endswith("CaptureCage") and k == "owner":
                b = 1 if "Alliance" in u else 0
                if s == b:
                    cells[b] = a
                else:
                    cells.pop(b, None)
                ct = int(0 in cells) - int(1 in cells)
                lastctrl = a
        power = [float(c) for c in cn]
        age = [t - origin[b] if cn[b] else 0 for b in (0, 1)]
        fresh = [0.0, 0.0]
        val = [0.0, 0.0]
        own = 0.0
        gap = [0.0, 0.0]
        sustain = 0.0
        stage = 0
        if m == ALT:
            own = ct
            gap = [min(1.0, (t - cells[b]) / 30) if b in cells else 0.0 for b in (0, 1)]
            stage = int(bool(cells))
        if m in (VOL, CART):
            own = ct
            v = prog.copy()
            if ct:
                v[0 if ct > 0 else 1] += t - clock
            seconds = 52 if m == VOL else 45 if m == CART else 30
            gap = [y / seconds for y in v]
            sustain = ct * min(1.0, (t - lastctrl) / 15)
            if ongoing or ct:
                stage = 1
        if m == SHRINE:
            gap = [v / 40 for v in prog]
            stage = int(shactive)
        if m == GARDEN:
            gap = [v / 3 for v in prog]
            stage = int(any(prog))
        if m == CART and delivered is not None:
            team, at = delivered
            if t < at + 15:
                power[team] = 1 - (t - at) / 15
                age[team] = t - at
        if m == BRAX:
            zerg.advance(round(t * 16) + ds["gate"])
            if not released:
                power = [0.0, 0.0]
                if zerg.start is not None:
                    gap = [v / 100 for v in zerg.estimate()]
                    own = sum(sig(u) for u in zerg.sides.values()) / 2
                    stage = 1
            else:
                power = [v / 26 for v in cn]
                for k in range(3):
                    F[i, 6 + k] = (z[0][k] - z[1][k]) / [16, 10, 3][k]
                val = [hit[s] * min(1, cn[s] / 10) for s in (0, 1)]

        if m in (ALT, GARDEN, SPIDER, TOWERS):
            power = [v / 3 for v in cn]
        if m in (SHRINE, SPIDER):
            for s in (0, 1):
                if t < waiting[s] and not cn[s]:
                    power[s] = 1.0
        if m == MINE:
            val = [hit[s] * min(1, power[s]) for s in (0, 1)]
        if m == WAR:
            power = [min(4, sum(exp(-(t - when) / 90) for when in stack)) / 2 for stack in held]
            for idx, (b, fire) in flight.items():
                if t - fire < 6:
                    val[b] += 0.5
                    power[b] += 0.5
        if m == TOWERS:
            own = bells / 3
            gap = [max(0, bells / 3), max(0, -bells / 3)]
            sustain = sig(0 if bells == 3 else 1 if bells == -3 else None)
        if m == SKY:
            for key, (q, side) in temples.items():
                if side and t - q <= 6 and shots.get(key, 0) < 45:
                    own += side
                    gap[0 if side == 1 else 1] += max(0, 1 - shots.get(key, 0) / 45)
            stage = int(own != 0 or sum(gap) > 0)
        if max(power) > 0:
            stage = 2
        fresh = [v * exp(-age[k] / 48) for k, v in enumerate(power)]
        F[i, :6] = [
            own,
            max(-1.6, min(1.6, gap[0] - gap[1])),
            sustain,
            power[0] - power[1],
            fresh[0] - fresh[1],
            val[0] - val[1],
        ]
        E[i, :] = [
            own,
            *gap,
            *(hand if m == WAR else cn),
            *age,
            0,
            0,
            0,
            0,
            stage,
            bells,
            z[0][0],
            z[1][0],
            z[0][1],
            z[1][1],
            z[0][2],
            z[1][2],
        ]
        for s, sign in ((0, 1), (1, -1)):
            k = power[s]
            if not k:
                continue
            n = index[s]
            enemy = index[1 - s]
            near = x[i, n[0]] if m not in (TOWERS, IMM, WAR) else 0.0
            deep = x[i, n[1]] if m not in (TOWERS, IMM, WAR) else 0.0
            if m == TOWERS and t - seen <= 18:
                near = spos[s]
            if m == WAR:
                for idx, (b, fire) in flight.items():
                    if t - fire < 6 and b == s:
                        near = max(near, min(1, max(0, sign * (marks[idx][1] - 124) / 60)))
            E[i, 7 + s] = near
            E[i, 9 + s] = deep
            F[i, 9] += sign * k * near
            F[i, 10] += sign * k * deep
            F[i, 11] += sign * k * (min(1, x[i, n[2]]) if m != TOWERS else abs(bells) / 3)
            F[i, 12] += sign * k * max(0.0, (5 - x[i, enemy[3]]) / 3)
            F[i, 13] += sign * k * max(0.0, (x[i, n[3]] - x[i, enemy[3]]) / 3)
    return F, E


def sig(s):
    return 1 if s == 0 else -1 if s == 1 else 0


def active_rows(j, d):
    m = GAMES[j]["map"]
    known = VER[m]
    units = known["events"]
    for t, k, s, v in d["seq"]:
        if k == "stat":
            if s in known["keys"] and s in build.statset:
                yield t, k, s, v
        elif k in ("born", "owner", "gone"):
            if m == WAR and v[0] == "NukeTargetMinimapIconUnit" and k in ("born", "gone"):
                yield t, "mark", k, (v[1], s, v[2])
                continue
            if (
                v[0] in units
                and k in units[v[0]]
                and (v[0] in build.objects or (m == TOWERS and v[0] == "MercGoblinSapperLaner"))
            ):
                yield t, k, s, v
        elif k == "orb" and m == GARDEN:
            yield t, k, s, v
        elif m == TOWERS and k == "pos":
            yield (
                t,
                "sapper",
                0,
                [
                    (b, x)
                    for u, b, x, y in v
                    if u == "MercGoblinSapperLaner" and b in (0, 1) and x > 0 and y > 0
                ],
            )
