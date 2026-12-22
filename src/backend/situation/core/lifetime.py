from .state import *
from . import position as adv
from . import geometry as eg


def histories(j):
    g = GAMES[j]
    d = stream(j)
    length = d["end"]
    assert length == g["duration"]
    alive = {}
    lv = [1, 1]
    records = []
    info = []
    updates = []
    state = adv.State(g["map"], None, d["gate"])
    state.known = g["map"] in eg.audit
    for row in d["seq"]:
        t, k, s, v = row
        if k == "l":
            lv[s] = max(lv[s], v)
        if k == "drop" and (s, v) not in alive:
            alive[s, v] = (t, lv[s])
            updates.append((t, 1, s, v, lv[s]))
        if k == "return" and (s, v) in alive:
            start, l = alive.pop((s, v))
            records.append((start, l, min(95, t - start), int(t - start <= 95)))
            updates.append((t, 0, s, v, 0))
        if k in ("stat", "campType", "tower", "fort2", "fort3", "fight", "born", "gone"):
            state.event(row)
            info.append((t, state.bins[0] - state.bins[1]))
    for start, l in alive.values():
        records.append((start, l, min(95, length - start), 0))
    ts = np.arange(0, length, 5)
    net = np.zeros(len(ts))
    if info:
        a, b = np.array(info).T
        net = np.r_[0, b][np.searchsorted(a, ts, side="right")]
    y90 = np.full(len(ts), np.nan, dtype="f")
    y90[:-18] = np.tanh(net[18:] - net[:-18])
    y30 = np.full(len(ts), np.nan, dtype="f")
    y30[:-6] = np.tanh(net[6:] - net[:-6])
    return records, updates, y30, y90


def prob(surv, start, l, t, h):
    age = max(0, int(t - start))
    z = surv[bucket(start, l)]
    if age >= 95:
        return 1.0
    if age + h >= 95:
        return 1.0
    if z[age] < 1e-8:
        return 0.0
    return 1.0 - z[age + h] / z[age]


def bucket(t, l):
    return min(6, max(0, int(t // 300))) * 31 + min(int(l), 30)
