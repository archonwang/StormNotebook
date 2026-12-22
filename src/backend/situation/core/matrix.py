from .state import *


def twin(idx):
    return np.repeat(idx, 2), np.tile(np.arange(2, dtype=np.int8), len(idx))


def ft_names():
    f = read10("fields")
    return f["shared"] + ["us_" + k for k in f["team"]] + ["them_" + f["team"][k] for k in opposite()]


def opposite():
    # Remove duplicate signed contrasts. The remaining comparisons are represented from the team's own point of view.
    f = read10("fields")
    return [
        j
        for j, name in enumerate(f["team"])
        if not name.startswith("dimension")
        and name
        not in ["xp", "line", "lead", "mechNet", "mapControl", "mapStrength", "trendlead", "trendline"]
    ]


def features(idx, side):
    a, b, c = inputs()
    sel = np.array(opposite())
    n = len(idx)
    w = c.shape[1]
    d = a.shape[1]
    xx = np.empty((n, w + d + len(sel)), dtype=np.float32)
    xx[:, :w] = c[idx]
    for j, (own, opp) in enumerate(((a, b), (b, a))):
        jj = np.flatnonzero(side == j)
        xx[jj, w : w + d] = own[idx[jj]]
        xx[jj, w + d :] = opp[idx[jj]][:, sel]
    return xx


@lru_cache(None)
def inputs():
    return [array(k) for k in ("team0", "team1", "common")]
