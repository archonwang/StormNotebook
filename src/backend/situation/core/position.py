from .state import *
from . import events as build
from . import geometry as eg

NAMES = [
    "growth",
    "building",
    "lane",
    "combat",
    "mechanism",
    "base",
    "lvDiff",
    "tierDiff",
    "xpDiff",
    "recentFight",
    "avgLine",
    "lv",
    "tier",
    "alive",
    "enemyAlive",
    "newLoss",
    "olderLoss",
    "enemyNew",
    "enemyOlder",
    "back",
    "enemyBack",
    "fortLoss",
    "keepLoss",
    "towerLoss",
    "enemyFortLoss",
    "enemyKeepLoss",
    "enemyTowerLoss",
    "exposed",
    "selfExposed",
    "breach",
    "ownBreach",
    "laneNear",
    "mercNear",
    "objNear",
    "innerLane",
    "innerMerc",
    "innerObj",
    "army",
    "merc",
    "boss",
    "catapult",
    "obj",
    "heavy",
    "control",
    "zerg",
    "pressure",
    "recentObj",
    "recentCamp",
    "recentSiege",
    "deadAge",
    "enemyAge",
    "window",
    "direct",
    "visible",
    "op_lv",
    "op_tier",
    "op_alive",
    "op_enemyAlive",
    "op_newLoss",
    "op_olderLoss",
    "op_enemyNew",
    "op_enemyOlder",
    "op_back",
    "op_enemyBack",
    "op_fortLoss",
    "op_keepLoss",
    "op_towerLoss",
    "op_enemyFortLoss",
    "op_enemyKeepLoss",
    "op_enemyTowerLoss",
    "op_exposed",
    "op_selfExposed",
    "op_breach",
    "op_ownBreach",
    "op_laneNear",
    "op_mercNear",
    "op_objNear",
    "op_innerLane",
    "op_innerMerc",
    "op_innerObj",
    "op_army",
    "op_merc",
    "op_boss",
    "op_catapult",
    "op_obj",
    "op_heavy",
    "op_control",
    "op_zerg",
    "op_pressure",
    "op_recentObj",
    "op_recentCamp",
    "op_recentSiege",
    "op_deadAge",
    "op_enemyAge",
    "op_window",
    "op_direct",
    "op_visible",
    "time",
    "topLevel",
    "phase",
    "geometry",
    "map_0",
    "map_1",
    "map_2",
    "map_3",
    "map_4",
    "map_5",
    "map_6",
    "map_7",
    "map_8",
    "map_9",
    "map_10",
    "map_11",
    "map_12",
    "map_13",
    "map_14",
]
W = [
    [0.4, 0.15, 0.15, 0.15, 0.15],
    [0.3, 0.2, 0.15, 0.2, 0.15],
    [0.2, 0.25, 0.15, 0.2, 0.2],
    [0.1, 0.25, 0.15, 0.25, 0.25],
]


def walk(j, path, times, detail=False, source=None):
    m, z, gate, seq = source
    s = State(m, z, gate)
    p = 0
    matrix = []
    counts = []
    details = []
    for t in times:
        t = float(t)
        while p < len(seq) and seq[p][0] <= t:
            s.event(seq[p])
            p += 1
        row, stat, pos = s.picture(t)
        matrix.append(row)
        counts.append(stat)
        if detail:
            details.append(pos)
    return np.array(matrix, dtype="f"), np.array(counts, dtype="d"), details


class State:
    def __init__(self, m, z, gate):
        self.m = m
        self.z = z
        self.geo = bool(z and z.geo)
        self.doom = m == "末日塔"
        self.known = z is not None
        self.a = build.Extra(m, gate)
        self.b = self.a.base
        self.count = [Counter(), Counter()]
        self.falls = [{}, {}]
        self.rest = [{}, {}]
        self.pulse = [[0.0, -1e4], [0.0, -1e4]]
        self.camp = [-1e4, -1e4]
        self.broken = [-1e4, -1e4]
        self.born = {}
        self.bins = [0.0, 0.0]
        self.strike = [0, 0]
        self.hits = [0, 0]
        self.summon = [-1e4, -1e4]
        self.lastSeen = [None, None]

    def event(self, r):
        t, k, s, v = r
        if k != "loss":
            self.a.step(r)
        if self.z is not None and k in ("drop", "return", "born", "gone", "owner", "loss", "pos"):
            self.z.step(r)
        if k == "pos" and self.geo:
            for side in (0, 1):
                seen = 0
                strong = False
                target = 1 - side
                for cat, u, lane, d, x, y in self.z.last[side]:
                    if d <= self.z.inner[target]:
                        if cat or u == "cat":
                            strong = True
                        else:
                            seen += 1
                if (seen >= 3 or strong) and self.count[target]["fort3"] > 0:
                    self.hits[side] += 1
        if k == "stat" and self.known:
            side = None
            val = 1.0
            unit = 0.0
            if s == "VolskayaCapturePointComplete":
                side = v["WinningTeam"] - 1
            elif s == "Immortal Defeated":
                side = v["Winning Team"] - 1
                val = 0.6 + 0.4 * v["Immortal Power Percent"] / 100
            elif s == "Infernal Shrine Captured":
                side = v["Winning Team"] - 1
            elif s == "SoulEatersSpawned":
                side = v["TeamID"] - 1
            elif s == "WarheadJunctionNukeFired":
                side = v["OwningTeam"] - 1
                val = 0.6
                unit = 0.5
            elif s == "Altar Captured":
                side = v["Firing Team"] - 1
                if side in (0, 1):
                    self.strike[side] += v["Towns Owned"] + 1
                    val = min(1.3, (v["Towns Owned"] + 1) / 4)
                    self.hits[side] += 1
                    unit = val
            elif s == "SkyTempleShotsFired":
                side = v["TeamID"] - 1
                val = 0.65
                unit = 0.015
            elif s == "BraxisHoldoutMapEventComplete":
                diff = v["TeamOrderProgress"] - v["TeamChaosProgress"]
                if diff:
                    side = int(diff < 0)
                    val = abs(diff) / 100
            elif s == "HauntedMinesGolemsSpawned":
                side = v["TeamID"] - 1
                val = v["SkullCount"] / 100
            if side in (0, 1):
                side = int(side)
                self.pulse[side] = [val, t]
                self.bins[side] += unit if unit else 0.65 * val
        if k == "born" and s in (0, 1) and self.known:
            u = v[0]
            if u in ("AllianceCavalry", "HordeCavalry", "GardenTerror") and t - self.summon[s] > 20:
                self.bins[s] += 0.65
                self.summon[s] = t
                self.pulse[s] = [1.0, t]
            if u == "VolskayaVehicle":
                self.born[s] = (v[2], v[3], t)
        if k == "gone" and s in (0, 1):
            if v[0] == "VolskayaVehicle":
                self.born.pop(s, None)
            if v[0] == "Payload_Neutral" and build.goals.get((v[2], v[3])) == s:
                self.bins[s] += 0.7
                self.pulse[s] = [1.0, t]
        if s not in (0, 1):
            return
        other = 1 - s
        if k == "drop":
            self.falls[s].setdefault(v, t)
            self.rest[s].pop(v, None)
        if k == "return":
            if self.falls[s].pop(v, None) is not None:
                self.rest[s][v] = t
        if k in ("fort2", "fort3", "tower"):
            self.count[s][k] += 1
            self.broken[other] = t
            self.bins[other] += {"fort2": 0.8, "fort3": 1.25, "tower": 0.15}[k]
            if k == "fort3" and not self.doom:
                self.hits[other] += 1
        if k == "campType":
            self.camp[s] = t
            self.bins[s] += 0.35 if v == "Boss Camp" else 0.13
            if self.doom and v == "Boss Camp":
                self.hits[s] += 1
                self.strike[s] += 4
                self.pulse[s] = [1.0, t]
                self.bins[s] += 1
        if k == "fight":
            self.bins[other] += 0.28
        if k == "cat":
            self.count[s]["cat"] += v

    def picture(self, t):
        a = self.a
        b = self.b
        lv = b.lv
        phase = band(max(lv))
        topt = max(lv)
        stamp = t - a.wave
        fade = dec(max(0, stamp - 12), 6) if stamp <= 20 else 0.0
        people = [[t - x for x in ff.values() if 0 <= t - x <= 95] for ff in self.falls]
        alive = [5 - len(l) for l in people]
        fresh = [sum(y < 20 for y in x) for x in people]
        returned = [sum(t - v <= 10 for v in x.values()) for x in self.rest]
        force = [Counter(), Counter()]
        for u, sg in a.mob.values():
            q = force[int(sg < 0)]
            if u in build.camps:
                q["merc"] += 1
                if u in ("JungleGraveGolemLaner", "SlimeBossLaner"):
                    q["boss"] += 1
            else:
                q["obj"] += 1
                if u in (
                    "VolskayaVehicle",
                    "MercPunisherLaner",
                    "GardenTerror",
                    "AllianceCavalry",
                    "HordeCavalry",
                    "UnderworldSummonedBoss",
                    "BossDuelLanerHeaven",
                    "BossDuelLanerHell",
                    "ZergUltralisk",
                ):
                    q["heavy"] += 1
        f = b.features(t)
        control = sum(a.control.values()) + a.val["cartControl"]
        charge = 0
        if a.braxis:
            a.braxis.advance(round(t * 16) + a.gate)
            if a.braxis.finished is None:
                ca, cb = a.braxis.estimate()
                charge = (ca - cb) / 100
                control += sum(build.sign(v) for v in a.braxis.sides.values())
        gaps = [[], []]
        if self.geo:
            dest = self.z.town
            for s in (0, 1):
                gaps[s] = [
                    max(dest[r[1]], dest[r[2]])
                    for r in self.z.routes[1 - s]
                    if r[1] in dest and r[2] in dest
                ]
        vals = []
        arms = []
        mech = []
        details = []
        for s in (0, 1):
            o = 1 - s
            sign = 1 - 2 * s
            c = self.count[s]
            en = self.count[o]
            q = force[s]
            near = [0.0] * 3
            close = [0.0] * 3
            seen = 0
            at = None
            if self.geo and fade:
                for cat, u, r, d, x, y in self.z.last[s]:
                    inner = self.z.inner[o]
                    scale = self.z.radius[o]
                    if cat == 0:
                        seen += 1
                    near[cat] = max(near[cat], fade * clip(1 - d / (1.35 * scale)))
                    close[cat] = max(close[cat], fade * clip(1 - d / (1.45 * inner)))
                    if u == "VolskayaVehicle":
                        at = (x, y, d, self.z.snap)
            if at is None and s in self.born and self.geo:
                x, y, t0 = self.born[s]
                if t - t0 <= 20:
                    at = (x, y, eg.dist((x, y), self.z.routes[o][0][5]), t0)
            push = clip(
                0.55 * near[0]
                + 0.32 * near[1]
                + 0.12 * min(1, q["merc"] / 3)
                + 0.23 * q["boss"]
                + 0.09 * min(3, max(0, c["cat"]))
                + 0.22 * close[0]
            )
            arms.append(push)
            power, won = self.pulse[s]
            recent = power * dec(t - won, 24)
            active = clip(q["obj"] * 0.19 + q["heavy"] * 0.81)
            owning = max(0, sign * control)
            zc = max(0, sign * charge)
            me = clip(
                max(active, 0.48 * recent)
                + 0.25 * owning
                + 0.48 * zc
                + 0.22 * max(0, sign * (a.seeds[0] - a.seeds[1]))
                + 0.6 * max(0, sign * (a.sh[0] - a.sh[1]) / 40)
            )
            if self.doom:
                me = clip(0.32 * max(0, sign * b.bells) + 0.5 * recent + int(b.six == sign))
            mech.append(me)
            gap = len(gaps[s])
            rev = len(gaps[o])
            adv = alive[s] - alive[o]
            # Current opportunities are separate for each side. No matchup or outcome terms.
            unlocked = 1.0 if gap else 0.7 if en["fort3"] else 0.12
            advantage = clip((adv + 0.4 * (fresh[o] - fresh[s])) / 3)
            window = clip(
                (0.12 * int(gap > 0) + 0.25 * me + 0.32 * advantage + 0.14 * push + 0.09 * me * advantage)
                * (0.42 + 0.58 * unlocked)
                * (0.5 + 0.5 * clip((topt - 7) / 13))
            )
            direct = max(
                0.92 * close[2], 0.68 * close[1], 0.46 * close[0], 0.63 * near[2] ** 2, 0.34 * near[1] ** 2
            ) * (0.4 + 0.6 * unlocked)
            if self.doom:
                direct = clip(self.strike[s] / 40) * (0.40 + 0.31 * me + 0.27 * int(b.six == sign))
                window = clip(0.5 * me + 0.2 * advantage + 0.12 * push)
            visible = 1 - (1 - window) * (1 - direct)
            vals.append(
                [
                    lv[s],
                    tiers(lv[s]),
                    alive[s],
                    alive[o],
                    fresh[s],
                    len(people[s]) - fresh[s],
                    fresh[o],
                    len(people[o]) - fresh[o],
                    returned[s],
                    returned[o],
                    c["fort2"],
                    c["fort3"],
                    c["tower"],
                    en["fort2"],
                    en["fort3"],
                    en["tower"],
                    gap,
                    rev,
                    dec(t - max(gaps[s]), 50) if gap else 0.0,
                    dec(t - max(gaps[o]), 50) if rev else 0.0,
                    *near,
                    *close,
                    seen,
                    q["merc"],
                    q["boss"],
                    c["cat"],
                    q["obj"],
                    q["heavy"],
                    owning,
                    zc,
                    push,
                    recent,
                    dec(t - self.camp[s], 45),
                    dec(t - self.broken[s], 40),
                    sum(people[s]),
                    sum(people[o]),
                    window,
                    direct,
                    visible,
                ]
            )
            details.append(at)
        xp = math.tanh(f["xp"] / 2)
        growth = math.tanh(0.42 * f["level"] + 0.85 * f["tier"] + 0.14 * xp)
        structures = math.tanh(0.30 * f["fort"] + 0.56 * f["keep"] + 0.055 * f["tower"])
        if self.doom:
            structures = math.tanh(0.42 * b.bells + 0.065 * (self.strike[0] - self.strike[1]))
        line = math.tanh(1.65 * (arms[0] - arms[1]) + 0.92 * fade * a.val["line"] + 0.15 * f["campNow"])
        fight = math.tanh(0.56 * (alive[0] - alive[1]) + 0.135 * (fresh[1] - fresh[0]) + 0.075 * f["fight"])
        parts = [growth, structures, line, fight, mech[0] - mech[1]]
        overall = sum(x * y for x, y in zip(parts, W[phase]))
        diff = parts + [overall, f["level"], f["tier"], xp, f["fight"], fade * a.val["line"]]
        context = [t, topt, phase, int(self.geo)] + [int(k == self.m) for k in MAPS]
        row = diff + vals[0] + vals[1] + context
        assert len(row) == len(NAMES)
        return row, [self.bins[0] - self.bins[1], *self.hits], details


def dec(t, s):
    return math.exp(-max(0, t) / s)


def band(n):
    return (n >= 10) + (n >= 16) + (n >= 20)


def tiers(n):
    return sum(n >= v for v in (4, 7, 10, 13, 16, 20))


def clip(v):
    return min(1.0, max(0.0, v))
