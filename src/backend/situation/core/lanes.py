from .state import *

ALT = "奥特兰克战道"


def design(m, pack, ts, targets=False):
    geo, L, W, C, pos = pack
    N = len(ts)
    n = len(geo[0])
    stamps, signal = frames(geo, pos)
    lost, freq, due, recent, fc = clock(m, pack, ts)
    base = np.zeros((N, n, 7), dtype="f")
    labels = np.full((N, n, 3), np.nan, dtype="f")
    if len(stamps) > 0:
        for l in range(n):
            ok = signal[:, l, 4] > 0
            if not ok.any():
                continue
            tt = stamps[ok]
            v = signal[ok, l]
            k = np.searchsorted(tt, ts, "right") - 1
            age = ts - tt[k]
            fresh = np.where((k >= 0) & (age <= 30), np.exp(-np.maximum(age - 8, 0) / 14), 0.0)
            base[:, l, :4] = v[k, :4] * fresh[:, None]
            base[:, l, 4] = base[:, l, 0] * np.minimum(1, v[k, 4] / 6)
            base[:, l, 5] = np.where((k > 0) & (ts - tt[(k - 1).clip(0)] <= 40), v[(k - 1).clip(0), 0], 0.0)
            base[:, l, 6] = np.where((k > 1) & (ts - tt[(k - 2).clip(0)] <= 60), v[(k - 2).clip(0), 0], 0.0)
            if targets:
                for col, h in enumerate([30, 60, 90]):
                    future = ts + h
                    p = np.searchsorted(tt, future)
                    left = (p - 1).clip(0)
                    right = p.clip(max=len(tt) - 1)
                    at = np.where(abs(tt[left] - future) < abs(tt[right] - future), left, right)
                    labels[:, l, col] = np.where(abs(tt[at] - future) <= 7.5, v[at, 0], np.nan)

    def diff(a):
        return a[:, :, 0] - a[:, :, 1]

    # All features are antisymmetric under swapping the two sides.
    speed = np.minimum(ts[:, None] / 1200, 1.0)
    f = diff(freq)
    b = diff(lost)
    c = diff(fc)
    features = np.concatenate(
        [
            base,
            recent,
            b,
            f[:, :, None],
            c,
            c[:, :, 1:2] * speed[:, :, None],
            (speed * f)[:, :, None],
            (f * abs(base[:, :, 0]))[:, :, None],
            (base[:, :, 0] * np.sum(freq, 2))[:, :, None],
            (np.exp(-due[:, :, 0] / 25) - np.exp(-due[:, :, 1] / 25))[:, :, None],
        ],
        axis=2,
    ).astype("f")
    return features, labels, (lost, due, fc, signal)


def clock(m, pack, ts):
    geo, L, W, C, pos = pack
    n = len(geo[0])
    N = len(ts)
    E = marks(m, pack)
    # Neither cadence nor anchor is looked up in later waves.
    w = np.r_[0.0, W]
    ix = np.searchsorted(w, ts, "right") - 2
    last = w[ix + 1]
    period = np.where(ix > 0, last - w[ix.clip(0)], 30.0)
    anchor = np.full(N, -1)
    for t, s, l, k in E[:1]:
        anchor[ts >= t] = k
    lost = np.zeros((N, n, 2, 2), dtype="f")
    origin = np.full((N, n, 2), -1e6)
    for t, s, l, k in L:
        a = np.searchsorted(ts, t)
        lost[a:, l, s, k] = 1
        origin[a:, l, s] = t
    count = lost.sum(3)
    pos0 = np.arange(n) * 3 + (-1 if m == ALT else 3)
    tick = last[:, None, None] + pos0[None, :, None] / 16
    skip = ((tick <= ts[:, None, None]) | (origin >= last[:, None, None] - 0.125)).astype("i")
    wave = ix[:, None, None] + skip
    extra = (anchor[:, None, None] - wave) % 3
    skip += np.where((count == 1) & (anchor[:, None, None] >= 0), extra, 0)
    nexttime = tick + period[:, None, None] * skip - ts[:, None, None]
    nexttime[count < 0.5] = 999
    freq = np.where(count == 2, 1.0, np.where(count == 1, 1 / 3, 0.0)).astype("f")
    due = nexttime[:, :, :, None] + np.arange(3)[None, None, None, :] * period[
        :, None, None, None
    ] * np.where(count[:, :, :, None] == 2, 1.0, 3.0)
    recent = np.zeros((N, n, 3), dtype="f")
    for s in (0, 1):
        for i in range(n):
            births = [t for t, a, l, k in E if a == s and l == i]
            c = np.searchsorted(births, ts[:, None] - np.array([0, 20, 40, 65]), "right")
            recent[:, i] += (1 - 2 * s) * (c[:, :-1] - c[:, 1:])
    fc = np.stack([np.sum(due <= h, 3) for h in (15, 30, 45, 60, 90)], 3)
    return lost, freq, nexttime, recent, fc


def marks(m, pack):
    geo, L, W, C, pos = pack
    offset = -1 if m == ALT else 3
    # Decode ordered lane slots from time relative to previously observed wave. For Alterac, the first Reaver precedes melee.
    events = []
    for t, s in C:
        k = bisect_right(W, t) - 1
        if k < 0:
            continue
        ticks = round((t - W[k]) * 16)
        if ticks > 470:
            period = W[k] - W[k - 1] if k else 30.0
            ticks -= round(period * 16)
            k += 1
        i = round((ticks - offset) / 3)
        if not 0 <= i < len(geo[0]) or abs(ticks - offset - i * 3) > 1:
            continue
        events.append((t, s, i, k))
    return events


def frames(geo, pos):
    n = len(geo[0])
    route = geom(tuple((tuple(r[3:5]), tuple(q[3:5])) for r, q in zip(*geo)))
    data = np.zeros((len(pos), n, 5), dtype="f")
    for i, (stamp, points) in enumerate(pos):
        bins = [[] for _ in range(n)]
        for u, s, x, y in points:
            l, v = route(x, y)
            if l is None:
                continue
            bins[l].append(v)
            sign = 1 - 2 * s
            data[i, l, 1] += sign
            data[i, l, 2] += sign * int(u == "cat")
            data[i, l, 3] += sign * max(0.0, sign * v)
        for l, arr in enumerate(bins):
            if not arr:
                continue
            data[i, l, 0] = sum(arr) / len(arr)
            data[i, l, 4] = len(arr)
    data[:, :, 1] = np.tanh(data[:, :, 1] / 5)
    data[:, :, 3] = np.tanh(data[:, :, 3] / 3)
    return np.array([a for a, b in pos]), data


@lru_cache(maxsize=256)
def geom(key):
    # Linear segments between inner/outer towers. Lane order on the map need not match TownID order.
    knots = []
    for a, b in key:
        knots.append([a[0], a[1], b[1], b[0]])

    @lru_cache(maxsize=30000)
    def route(x, y):
        best = second = 1e6
        idx = None
        depth = None
        for i, h in enumerate(knots):
            if x < h[0][0] - 6 or x > h[3][0] + 6:
                continue
            m = 0 if x < h[1][0] else (2 if x > h[2][0] else 1)
            x0, y0 = h[m]
            x1, y1 = h[m + 1]
            e = abs(y - (y0 + (y1 - y0) * (x - x0) / max(1, x1 - x0)))
            if e < best:
                idx = i
                second = best
                best = e
                depth = max(-1, min(1, (2 * x - h[3][0] - h[0][0]) / (h[3][0] - h[0][0])))
            elif e < second:
                second = e
        return (idx, depth) if best <= 24 and second - best > 3 else (None, None)

    return route
