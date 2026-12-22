from .state import *

DOOM = "末日塔"


def game(j, ts, entry, log, lock, sup=None):
    m = GAMES[j]["map"]
    camps, towns, loss, cap, ev, flips = entry
    geo = initial(m, towns, camps)
    board, forces = status(geo, m, loss, flips, ts)
    starts = defaultdict(list)
    takes = defaultdict(list)
    for t, on, k, b in log[0]:
        if on:
            starts[k].append(t)
    if sup is not None:
        for t, u, x, y in sup[0]:
            k = min(camps, key=lambda k: math.dist((x, y), camps[k]))
            if math.dist((x, y), camps[k]) <= 6:
                starts[k].append(t)
        if m == "布莱克西斯禁区":
            lock = sup[1]
    for t, s, k, ty in cap:
        takes[k].append((t, s))
    locked = np.zeros(len(ts), bool)
    for t, on in lock:
        locked[np.searchsorted(ts, t) :] = bool(on)
    out = []
    for c, (side, lane, decay) in geo[-1].items():
        actions = [(t, 1) for t in starts[c]] + [(t, 0) for t, s in takes[c]]
        up = False
        timeline = []
        for t, on in sorted(actions):
            if on == up:
                continue
            up = bool(on)
            timeline.append((t + 2.875 if up else t, up))
        ready = np.zeros(len(ts), bool)
        for t, b in sorted(timeline):
            ready[np.searchsorted(ts, t) :] = b
        obs = np.where(ready & ~locked)[0]
        if not len(obs):
            continue
        # Predicted availability, direction and tower cover depend on prefix only. Labels are stored separately.
        natural = np.sum((geo[1] * -2 + 1) * decay)
        local = (forces[obs] * decay).sum(1) - natural
        tt = np.array([t for t, s in takes[c]] + [1e6])
        ss = np.array([1 - 2 * s for t, s in takes[c]] + [0])
        nxt = np.searchsorted(tt, ts[obs], "right")
        label = np.where(tt[nxt] <= ts[obs] + 60, ss[nxt], 0)
        label = np.where(ts[obs] + 60 < GAMES[j]["duration"], label, 9)
        out.append((c, side, lane, obs, local, label))
    return board, out


def status(geo, m, loss, flips, ts):
    keys, side, lane, inner, sites = geo
    N = len(ts)
    alive = np.ones((N, len(keys)), dtype="f")
    owner = np.tile(1 - 2 * side, (N, 1)).astype("f")
    board = np.zeros((N, 2, 4), dtype="f")
    if m == DOOM:
        for t, s, l in flips:
            if s not in (0, 1):
                continue
            side0 = np.where(lane == l)[0]
            if len(side0) == 2:
                k = np.searchsorted(ts, t)
                if k >= N:
                    continue
                old = owner[k, side0]
                take = side0[(side[side0] == s) & (old != (1 - 2 * s))]
                if not len(take):
                    take = side0[old != (1 - 2 * s)]
                if len(take):
                    owner[k:, take[0]] = 1 - 2 * s
        for s in range(2):
            board[:, s, :] = np.mean(owner == (1 - 2 * s), 1)[:, None]
    else:
        for t, k in loss:
            if k in keys:
                alive[np.searchsorted(ts, t) :, keys.index(k)] = 0
        for s in range(2):
            keep = alive[:, inner & (side == s)]
            outer = alive[:, ~inner & (side == s)]
            if not keep.shape[1]:
                continue
            # A missing outer fort removes a layer. An exposed path sets the minimum to zero.
            paths = np.array([alive[:, (side == s) & (lane == l)].sum(1) for l in np.unique(lane)]).T
            available = (paths > 0).mean(1)
            board[:, s] = np.column_stack((outer.mean(1), keep.mean(1), available, paths.min(1) / 2))
    return board, owner * alive


def initial(m, towns, camps):
    keys = list(towns)
    xy = np.array([towns[k][2:] for k in keys])
    s = np.array([towns[k][0] for k in keys])
    lanes = np.array([towns[k][1] for k in keys])
    mid = (xy[:, 0].min() + xy[:, 0].max()) / 2
    inner = np.zeros(len(keys), bool)
    for k in np.unique(lanes):
        for side in (0, 1):
            subset = np.where((lanes == k) & (s == side))[0]
            if m != DOOM and len(subset) == 2:
                inner[subset[np.argmax(abs(xy[subset, 0] - mid))]] = 1
    sites = {}
    for c, p in camps.items():
        if m == "花村寺" and c in (5, 6):
            continue
        dis = np.linalg.norm(xy - np.array(p), axis=1)
        side = 0 if abs(p[0] - mid) <= 9 else (1 if p[0] < mid else -1)
        lane = int(lanes[np.argmin(dis)]) - 1
        decay = np.exp(-dis / 32) * np.where(inner, 0.65, 1.0)
        sites[c] = (side, lane, decay)
    return keys, s, lanes, inner, sites
