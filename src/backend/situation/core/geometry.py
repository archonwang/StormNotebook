from .state import *
from . import events as build

CATS = ["lane", "merc", "objective"]
audit = {
    "鬼灵矿": {
        "samples": [
            "CatapultMinion",
            "FootmanMinion",
            "MercGoblinSapperLaner",
            "MercLanerSiegeGiant",
            "RangedMinion",
            "UnderworldSummonedBoss",
            "WizardMinion",
        ]
    },
    "天空殿": {
        "samples": [
            "CatapultMinion",
            "FootmanMinion",
            "JungleGraveGolemLaner",
            "MercLanerMeleeKnight",
            "MercLanerRangedMage",
            "MercLanerSiegeGiant",
            "RangedMinion",
            "WizardMinion",
        ]
    },
    "蛛后墓": {
        "samples": [
            "CatapultMinion",
            "FootmanMinion",
            "JungleGraveGolemLaner",
            "MercLanerMeleeKnight",
            "MercLanerRangedMage",
            "MercLanerSiegeGiant",
            "RangedMinion",
            "SoulEater",
            "WizardMinion",
        ]
    },
    "永恒战场": {
        "samples": [
            "BossDuelLanerHeaven",
            "CatapultMinion",
            "FootmanMinion",
            "MercSiegeTrooperLaner",
            "MercSummonerLaner",
            "MercSummonerLanerMinion",
            "RangedMinion",
            "WizardMinion",
        ]
    },
    "末日塔": {"samples": ["FootmanMinion", "MercGoblinSapperLaner", "RangedMinion", "WizardMinion"]},
    "炼狱圣坛": {
        "samples": [
            "CatapultMinion",
            "FootmanMinion",
            "MercPunisherLaner",
            "MercSiegeTrooperLaner",
            "MercSummonerLaner",
            "MercSummonerLanerMinion",
            "RangedMinion",
            "WizardMinion",
        ]
    },
    "布莱克西斯禁区": {
        "samples": [
            "CatapultMinion",
            "FootmanMinion",
            "RangedMinion",
            "WizardMinion",
            "ZergBaneling",
            "ZergGuardian",
            "ZergHydralisk",
            "ZergUltralisk",
            "ZergZergling",
        ]
    },
    "弹头枢纽站": {
        "samples": ["CatapultMinion", "FootmanMinion", "RangedMinion", "SlimeBossLaner", "WizardMinion"]
    },
    "沃斯卡娅铸造厂": {
        "samples": [
            "CatapultMinion",
            "FootmanMinion",
            "MercSiegeTrooperLaner",
            "RangedMinion",
            "VolskayaVehicle",
            "WizardMinion",
        ]
    },
    "奥特兰克战道": {
        "samples": [
            "AllianceCavalry",
            "FootmanMinion",
            "HordeCavalry",
            "JungleGraveGolemLaner",
            "RangedMinion",
            "WizardMinion",
        ]
    },
    "花村寺": {
        "samples": ["CatapultMinion", "FootmanMinion", "MercLanerSentinel", "RangedMinion", "WizardMinion"]
    },
    "恐魔园": {
        "samples": [
            "CatapultMinion",
            "FootmanMinion",
            "GardenTerror",
            "MercLanerMeleeKnight",
            "MercLanerRangedMage",
            "MercLanerSiegeGiant",
            "RangedMinion",
            "WizardMinion",
        ]
    },
}


def layout(geometry, targets):
    # The two forts on a lane are ordered by opening distance from its own target.
    lanes = [defaultdict(list), defaultdict(list)]
    for t, k, d in geometry["events"]:
        if t == 0 and k == "TownStructureInit":
            s = int(d["Team"]) - 1
            lanes[s][int(d["Lane"])].append((int(d["TownID"]), (d["PositionX"], d["PositionY"])))
    routes = [[], []]
    for s in (0, 1):
        for lane, v in sorted(lanes[s].items()):
            if len(v) != 2:
                continue
            (h, hp), (f, fp) = sorted(v, key=lambda a: dist(a[1], targets[s]))
            routes[s].append((lane, h, f, hp, fp, targets[s], dist(fp, targets[s])))
    return routes


def dist(p, q):
    return math.hypot(p[0] - q[0], p[1] - q[1])


class Extra:
    def __init__(self, g, geometry, targets):
        self.down = [{}, {}]
        self.back = [{}, {}]
        self.town = {}
        self.snap = -1e3
        self.last = [[], []]
        self.tracks = {}
        self.geo = g["map"] != "末日塔"
        self.routes = layout(geometry, targets) if self.geo else [[], []]
        self.inner = [min((dist(r[3], r[5]) for r in rows), default=0) for rows in self.routes]
        self.radius = [max((r[6] for r in rows), default=0) for rows in self.routes]
        self.kinds = {}
        self.live = Counter()
        for u in audit[g["map"]]["samples"]:
            if u in build.lanes:
                self.kinds[build.lanes[u]] = 0
            elif u in build.camps:
                self.kinds[u] = 1
            elif u in build.mobile and not u.startswith("BossDuelLaner"):
                self.kinds[u] = 2
        # Only one Immortal side appeared in the verified live positions. Do not introduce a one-sided predictor.

    def step(self, e):
        t, k, s, v = e
        if k == "drop":
            self.down[s].setdefault(v, t)
            self.back[s].pop(v, None)
        elif k == "return":
            if self.down[s].pop(v, None) != None:
                self.back[s][v] = t
        elif k == "loss":
            self.town[v] = t
        elif k in ("born", "gone", "owner") and v[0] in self.kinds:
            u, i = v[:2]
            prev = self.tracks.pop(i, None)
            if prev is not None:
                self.live[prev] -= 1
            if k != "gone" and s in (0, 1):
                self.tracks[i] = (s, u)
                self.live[s, u] += 1
            if prev is not None and not self.live[prev]:
                a, b = prev
                self.last[a] = [item for item in self.last[a] if item[1] != b]
        elif k == "pos" and self.geo:
            self.snap = t
            self.last = [[], []]
            for u, s, x, y in v:
                cat = self.kinds.get(u)
                if cat is None or s not in (0, 1) or x <= 0 or y <= 0:
                    continue
                if cat and self.live[s, u] < 1:
                    continue
                p = (x, y)
                routes = self.routes[1 - s]
                if not routes:
                    continue
                d = dist(p, routes[0][5])
                if d > self.radius[1 - s] * 1.35:
                    continue
                r = min(routes, key=lambda r: min(segment(p, r[4], r[3]), segment(p, r[3], r[5])))
                self.last[s].append((cat, u, r, d, x, y))

    def side(self, t, s, diag=False):
        enemy = 1 - s
        away = [t - x for x in self.down[enemy].values() if 0 <= t - x <= 95]
        n = len(away)
        fresh = sum(a < 20 for a in away)
        out = [
            fresh,
            sum(20 <= a < 40 for a in away),
            sum(a >= 40 for a in away),
            max(n - 1, 0),
            int(n >= 3),
            int(n >= 4),
            -sum(t - x < 12 for x in self.back[enemy].values()),
        ]
        gaps = [
            max(self.town[r[1]], self.town[r[2]])
            for r in self.routes[enemy]
            if r[1] in self.town and r[2] in self.town
        ]
        op = int(bool(gaps))
        recent = math.exp(-(t - max(gaps)) / 50) if gaps else 0.0
        out.extend([len(gaps), op, recent, op * n, op * fresh, recent * max(0, n - 1)])
        a = [[0.0] * 8 for _ in CATS]
        same = defaultdict(set)
        lastpos = []
        if 0 <= t - self.snap <= 20:
            fade = math.exp(-(t - self.snap) / 20)
            for cat, u, r, d, x, y in self.last[s]:
                lane, h, f, hp, fp, core, scale = r
                lost = int(h in self.town) + int(f in self.town)
                # Paths converge near the core. Closer than the nearest keep, suppress all lane assignments.
                if d < self.inner[enemy]:
                    lane = None
                    lost = -1
                    scale = self.radius[enemy]
                opened = int(lost == 2)
                reach = fade * max(0.0, 1 - d / (scale * 1.35))
                deep = fade * max(0.0, 1 - d / (scale * 0.67))
                z = a[cat]
                z[0] = max(z[0], reach)
                z[1] = max(z[1], deep)
                z[2] = max(z[2], opened * reach)
                z[3] = max(z[3], opened * deep)
                z[4] = max(z[4], reach * (lost == 1))
                z[5] += deep
                z[6] = max(z[6], opened * reach * n)
                z[7] = max(z[7], opened * reach * fresh)
                if reach > 0 and lane is not None:
                    same[lane].add(cat)
                if diag and cat == 2:
                    lastpos.append(
                        [self.snap, u, x, y, round(d, 3), lane, 2 - lost if lane is not None else None]
                    )
        for v in a:
            out.extend(v)
        p = max(v[0] for v in a)
        b = max(v[1] for v in a)
        lane, merc, obj = (v[0] for v in a)
        out.extend(
            [
                p * n,
                p * max(0, n - 1),
                p * fresh,
                p * (5 - n) / 5,
                p * recent,
                obj * lane,
                obj * merc,
                merc * lane,
                a[2][3] * n,
                obj * fresh,
                b * n,
                max((len(x) for x in same.values()), default=0),
                max(
                    (
                        len(same.get(r[0], ()))
                        for r in self.routes[enemy]
                        if r[1] in self.town and r[2] in self.town
                    ),
                    default=0,
                ),
            ]
        )
        return out, ([5 - n, sorted(round(x, 3) for x in away), len(gaps), lastpos] if diag else None)

    def obs(self, t, diag=False):
        x, a = self.side(t, 0, diag)
        y, b = self.side(t, 1, diag)
        return [u - v for u, v in zip(x, y)], (a, b)


def segment(p, q, r):
    dx = r[0] - q[0]
    dy = r[1] - q[1]
    l = dx * dx + dy * dy
    f = min(1.0, max(0.0, ((p[0] - q[0]) * dx + (p[1] - q[1]) * dy) / max(l, 0.01)))
    return math.hypot(p[0] - q[0] - f * dx, p[1] - q[1] - f * dy)
