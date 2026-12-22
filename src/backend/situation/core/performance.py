from .state import *
from .gridops import base
from .matrix import features
from .matrix import ft_names
from .matrix import twin


def make_input(k):
    a, b, kind, why = arr("windows").T
    row, side = twin(a[k])
    t = np.repeat(kind[k], 2)
    xx = features(row, side)
    y = arr("obj")[row]
    sg = 1.0 - 2.0 * side
    names = ft_names()
    xx[:, names.index("mechanismPhase")] = arr("context")[row] % 4
    xx[:, names.index("us_dimension0")] = y[:, 0] * sg
    xx[:, names.index("us_dimension5")] = y[:, 5] * sg
    # Inputs stop at the boundary. Neither the upcoming duration nor the closing reason is known.
    f = arr("signals")
    e = data("state")
    rv = array("revive")
    for ix, p in enumerate(["us", "them"]):
        xx[:, names.index(p + "_power")] = np.maximum(0.0, f[row, 3] * sg * (1 - 2 * ix))
        xx[:, names.index(p + "_trendpower")] = (
            (f[row, 3] - f[np.maximum(row - 4, grid.I[grid.ids[row]]), 3]) * sg * (1 - 2 * ix)
        )
    clock = e[row, 5:7]
    age = np.where((e[row, 3:5] > 0) & ((arr("context")[row] % 4 == 3)[:, None]), clock, 0.0)
    margin = array("tower")[row, :, 0]
    tmp = np.c_[
        np.eye(9, dtype="f")[t],
        age[np.arange(len(row)), side],
        age[np.arange(len(row)), 1 - side],
        (rv[row, side] > 15).sum(1),
        (rv[row, 1 - side] > 15).sum(1),
        margin[np.arange(len(row)), side],
        margin[np.arange(len(row)), 1 - side],
    ]
    result = np.column_stack([xx, tmp]).astype("f")
    assert np.isfinite(result).all()
    return result


def calc(y, ps):
    a, b, k, r = arr("windows").T
    ii = grid.ids[a]
    cfg = jload("calibration")
    scale = np.asarray(cfg["scale"])[k * 4 + base("phase")[a].astype(int)]
    # Create/convert are revenue accounts. Defence is a relative comparison, not another cash entry.
    net = y - ps
    danger = ps[:, ::-1, 1] + 0.35 * ps[:, ::-1, 0]
    guard = (ps[:, ::-1, :] - y[:, ::-1, :]).sum(2) * (0.2 + 0.33 * danger / (danger + 0.4))
    evidence = np.concatenate([net, guard[:, :, None]], axis=2)
    delta = (evidence.sum(2) / scale[:, None]).clip(-2.6, 2.6)
    weight = np.clip(np.sqrt((b - a) / 12.0), 0.48, 1.5)
    grade = np.full((grid.N, 2), np.nan, "f")
    res = np.full((len(a), 2), np.nan)
    row = np.full((len(a), 2, 3), np.nan)
    history = np.zeros((2, 3))
    total = 0
    last = 0
    for t in range(len(a)):
        if r[t] == 12:
            history.fill(0)
            total = 0
            last = 0
            continue
        dt = int(grid.tt[b[t]]) - last
        fade = 0.5 ** (dt / 180)
        score = evidence[t] / scale[t]
        norm = np.maximum(1.0, abs(score.sum(1)) / 2.6)
        history = history * fade + weight[t] * score / norm[:, None]
        total = total * fade + weight[t]
        row[t] = 50 + 50 * np.tanh(1.1 * history / (total + 0.85))
        res[t] = 50 + 50 * np.tanh(1.1 * history.sum(1) / (total + 0.85))
        last = int(grid.tt[b[t]])
        assert t + 1 < len(a) and grid.ids[b[t]] == ii[t]
        grade[b[t] : b[t + 1]] = res[t]
    put11("grade", grade)
    put11("elog", res)
    put11("components", row)
    put11("contrast", evidence)
    assert np.array_equal(np.isfinite(res[:, 0]), r != 12)


def raw():
    w = arr("windows")
    ev = arr("ledger")
    owner = arr("owner")
    value = arr("value")
    kind = arr("axis")
    mask = kind >= 0
    groupid = owner * 4 + ev[:, 2].astype(int) * 2 + kind
    actual = np.bincount(groupid[mask], weights=value[mask], minlength=len(w) * 4).reshape(-1, 2, 2)
    assert np.isclose(actual.sum(), value.sum())
    return actual


def cols():
    return (
        ft_names()
        + ["opportunity" + str(k) for k in range(9)]
        + [
            "us_activeAge",
            "them_activeAge",
            "us_returnBudget",
            "them_returnBudget",
            "us_margin",
            "them_margin",
        ]
    )
