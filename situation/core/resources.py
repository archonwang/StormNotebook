from .state import *
from . import position as adv
from .lifetime import prob

FIELDS = [
    "openCamps",
    "openBoss",
    "camp10",
    "camp30",
    "camp60",
    "boss60",
    "objectiveEta",
    "objectiveNow",
    "options",
    "observedCamp",
    "etaKnown",
]
H = [0, 10, 20, 30, 45, 60]
rules = defaultdict(
    dict,
    {
        "天空殿": {
            ("首次开放", 0): 180.125,
            ("再刷", 1): 177.125,
            ("再刷", 2): 237.125,
            ("再刷", 3): 237.125,
            ("再刷", 4): 177.125,
            ("再刷", 5): 297.125,
            ("首刷", 1): 57.125,
            ("首刷", 2): 57.125,
            ("首刷", 3): 57.125,
            ("首刷", 4): 57.125,
            ("首刷", 5): 297.125,
        },
        "奥特兰克战道": {
            ("首次开放", 0): 180.0,
            ("首轮预告", 0): 150.0,
            ("再刷", 2): 297.125,
            ("再刷", 4): 297.125,
            ("首刷", 2): 297.125,
            ("首刷", 4): 297.125,
        },
        "弹头枢纽站": {
            ("预告到开放", 0): 155.0625,
            ("首次开放", 0): 180.0625,
            ("首轮预告", 0): 150.0625,
            ("再刷", 5): 297.125,
            ("首刷", 5): 297.125,
        },
        "恐魔园": {
            ("首次开放", 0): 150.0,
            ("首轮预告", 0): 120.0,
            ("再刷", 1): 177.125,
            ("再刷", 2): 177.125,
            ("再刷", 3): 237.125,
            ("再刷", 4): 177.125,
            ("再刷", 5): 177.125,
            ("再刷", 6): 237.125,
            ("首刷", 1): 57.125,
            ("首刷", 2): 57.125,
            ("首刷", 3): 57.125,
            ("首刷", 4): 57.125,
            ("首刷", 5): 57.125,
            ("首刷", 6): 57.125,
        },
        "永恒战场": {
            ("预告到开放", 0): 72.625,
            ("首次开放", 0): 179.125,
            ("首轮预告", 0): 149.125,
            ("再刷", 1): 177.125,
            ("再刷", 2): 237.125,
            ("再刷", 3): 177.125,
            ("再刷", 4): 237.125,
            ("首刷", 1): 57.125,
            ("首刷", 2): 57.125,
            ("首刷", 3): 57.125,
            ("首刷", 4): 57.125,
        },
        "沃斯卡娅铸造厂": {
            ("预告到开放", 0): 120.0,
            ("首次开放", 0): 150.0,
            ("首轮预告", 0): 120.0,
            ("再刷", 1): 147.125,
            ("再刷", 2): 147.125,
            ("再刷", 3): 177.125,
            ("再刷", 4): 177.125,
            ("再刷", 5): 177.125,
            ("首刷", 1): 57.125,
            ("首刷", 2): 57.125,
            ("首刷", 3): 57.125,
            ("首刷", 4): 57.125,
            ("首刷", 5): 57.125,
        },
        "花村寺": {
            ("预告到开放", 0): 30.0,
            ("首次开放", 0): 180.0,
            ("首轮预告", 0): 30.0,
            ("再刷", 1): 147.125,
            ("再刷", 2): 147.125,
            ("再刷", 3): 147.125,
            ("再刷", 4): 147.125,
            ("首刷", 1): 57.125,
            ("首刷", 2): 57.125,
            ("首刷", 3): 57.125,
            ("首刷", 4): 57.125,
        },
        "末日塔": {
            ("再刷", 1): 147.125,
            ("再刷", 2): 147.125,
            ("再刷", 3): 147.125,
            ("再刷", 4): 297.125,
            ("首刷", 1): 57.125,
            ("首刷", 2): 57.125,
            ("首刷", 3): 57.125,
            ("首刷", 4): 297.125,
        },
        "炼狱圣坛": {
            ("再刷", 1): 177.125,
            ("再刷", 2): 237.125,
            ("再刷", 3): 177.125,
            ("再刷", 4): 237.125,
            ("再刷", 5): 177.125,
            ("首刷", 1): 57.125,
            ("首刷", 2): 57.125,
            ("首刷", 3): 57.125,
            ("首刷", 4): 57.125,
            ("首刷", 5): 57.125,
        },
        "蛛后墓": {
            ("再刷", 1): 177.125,
            ("再刷", 2): 237.125,
            ("再刷", 3): 237.125,
            ("再刷", 4): 297.125,
            ("首刷", 1): 57.125,
            ("首刷", 2): 57.125,
            ("首刷", 3): 57.125,
        },
    },
)
surv = np.load(MODEL / "surv.npy", allow_pickle=False)
updated = np.load(MODEL / "surv_new.npy", allow_pickle=False)


def enrich(x, tmp):
    def val(k):
        return x[:, adv.NAMES.index(k)]

    p = tmp[:, : len(FIELDS)].copy()
    camps, boss, c10, c30, c60, b60, eta, now, _, valid, marker = p.T
    h = np.array(H, dtype="f")[None, :]
    # Treat available camps and expected refreshes as opportunities, not guaranteed future captures.
    cs = np.column_stack(
        [camps, camps + c10, camps + (c10 + c30) * 0.5, camps + c30, camps + (c30 + c60) * 0.5, camps + c60]
    )
    bs = boss[:, None] + b60[:, None] * (h / 60)
    upcoming = (eta[:, None] <= 60) * np.exp(-abs(eta[:, None] - h) / 19)
    mech = np.maximum(now[:, None] * np.exp(-h / 50), upcoming)
    field = 1.0 - np.exp(-(0.23 * cs + 0.68 * bs + 1.2 * mech))
    weight = np.array([0.24, 0.22, 0.19, 0.16, 0.12, 0.07], dtype="f")
    p[:, 8] = field @ weight
    out = []
    for s in range(2):
        key = "op_" if s == 0 else ""
        lane = val(key + "pressure")
        unit = val(key + "heavy")
        burden = np.clip(
            0.4 * lane
            + 0.7 * val(key + "innerLane")
            + 1.05 * val(key + "innerMerc")
            + 1.25 * val(key + "innerObj")
            + 0.38 * np.minimum(unit, 2),
            0,
            2.6,
        )
        expected = tmp[:, len(FIELDS) + 6 * s : len(FIELDS) + 6 * (s + 1)]
        capable = np.maximum(0.0, expected - burden[:, None] * np.exp(-h / 24))
        efficient = capable * (0.52 + 0.48 * capable / 5)
        potential = (efficient * (0.6 + 0.65 * field)) @ weight
        out.append(np.column_stack([expected, burden, capable[:, 0], potential]))
    score = np.tanh(0.83 * (out[0][:, -1] - out[1][:, -1]))
    return np.column_stack([score, p, *out]).astype("f")


def project(j, ts, upd=None, bundle=None, detail=False, lock=None):
    m = GAMES[j]["map"]
    last = {}
    down = [{}, {}]
    c, mech, stop = bundle if bundle is not None else logs[j]
    e = upd if upd is not None else updates[j]
    offsets = rules[m]
    born = {}
    avail = {}
    due = {
        i: sec + 2.875 - (30 if versions[j][0] and sec == 57.125 else 0)
        for (kind, i), sec in offsets.items()
        if kind == "首刷"
    }
    prior = updated if versions[j][2] else surv
    lock = locks[j] if lock is None else lock
    i4 = i5 = 0
    blocked = False
    vf = m == "沃斯卡娅铸造厂"
    exits = ends[j]
    i0 = i1 = i2 = i3 = 0
    active = False
    eta = offsets.get(("首次开放", 0))
    waves = 0
    point_at = -1.0
    result = np.empty((len(ts), len(FIELDS) + 2 * len(H)), dtype="f")
    desc = []
    if vf and eta is not None:
        eta += 30.0
    for i, instant in enumerate(ts):
        t = float(instant)
        while i0 < len(e) and e[i0][0] <= t:
            st, op, s, slot, l = e[i0]
            i0 += 1
            if op:
                down[s][slot] = st, l
            else:
                down[s].pop(slot, None)
        while i1 < len(c) and c[i1][0] <= t:
            st, spawn, site, b = c[i1]
            i1 += 1
            if m == "花村寺" and site in (5, 6):
                continue
            due.pop(site, None)
            born[site] = b
            if spawn:
                avail[site] = (b, st + 2.875)
            else:
                avail.pop(site, None)
                if ("再刷", site) in offsets:
                    due[site] = st + offsets["再刷", site] + 2.875
        while i2 < len(mech) and mech[i2][0] <= t:
            st, on, k = mech[i2]
            i2 += 1
            if not on:
                delta = offsets.get(("预告到开放" if waves else "首轮预告", 0))
                if delta != None:
                    eta = st + delta + (30.0 if vf else 0)
            else:
                waves += 1
                eta = None
                if vf:
                    eta = st + 30.0
                if vf or m in ("恐魔园", "花村寺", "奥特兰克战道", "永恒战场"):
                    active = True
                    point_at = st
        if vf and active and eta is not None and eta <= t:
            eta = None
        while i3 < len(stop) and stop[i3][0] <= t:
            if stop[i3][0] >= point_at:
                active = False
            i3 += 1
        while i4 < len(lock) and lock[i4][0] <= t:
            if vf and not lock[i4][1] and lock[i4][0] > point_at:
                eta = lock[i4][0] + 180
            blocked = bool(lock[i4][1])
            i4 += 1
        while i5 < len(exits) and exits[i5] <= t:
            if exits[i5] >= point_at:
                active = False
            i5 += 1
        etaLeft = eta - t if eta != None and eta > t else None
        # A lock may end early. Never preview an unlock from the future event list.
        opened = {k: b for k, (b, when) in avail.items() if when <= t and not blocked}
        pending = {
            k: (v, born.get(k, int(v == 300))) for k, v in due.items() if t < v <= t + 60 and not blocked
        }
        pending.update(
            {k: (when, b) for k, (b, when) in avail.items() if t < when <= t + 60 and not blocked}
        )
        forecast = [(v - t, b) for v, b in pending.values()]
        bosses = sum(opened.values())
        contest = active and etaLeft is None
        fields = [
            len(opened) - bosses,
            bosses,
            *[sum(d <= h and not b for d, b in forecast) for h in (10, 30, 60)],
            sum(b for d, b in forecast),
            min(90, etaLeft) if etaLeft != None else 90,
            int(contest),
            0,
            int(bool(born)),
            int(etaLeft is not None and etaLeft <= 90),
        ]
        proj = []
        for s in (0, 1):
            missing = [p for p in down[s].values() if t - p[0] <= 95]
            proj.append(
                [5 - len(missing)]
                + [5 - len(missing) + sum(prob(prior, a, l, t, h) for a, l in missing) for h in H[1:]]
            )
        result[i] = fields + proj[0] + proj[1]
        if detail:
            desc.append(
                [
                    sorted(opened),
                    [k for k in sorted(opened) if opened[k]],
                    sorted([[k, round(v - t, 2)] for k, (v, b) in pending.items()]),
                    round(etaLeft, 3) if etaLeft != None else None,
                    contest,
                    blocked,
                ]
            )
    return result, desc
