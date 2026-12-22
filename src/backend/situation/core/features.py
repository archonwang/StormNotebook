from .state import *
from .gridops import base
from .gridops import group
from .maps import pick
from .gridops import readX
from .gridops import shifted

TOWERS = "末日塔"


def make():
    d = state()
    save10("horizon", d["horizon"])
    save10("wave", d["wave"])
    save10("collapse", d["collapse"])
    X = []
    names = []
    Y = []
    yn = []

    def both(s, v):
        names.append(s)
        X.append(np.asarray(v, "f"))

    def per(s, v):
        yn.append(s)
        Y.append(np.asarray(v, "f"))

    both("second", grid.tt)
    both("levelMax", base("topLevel"))
    both("geometry", base("geometry"))
    both("mechanismPhase", data("context") % 4)
    both("available", fetch("resources")[:, 2])
    for j, m in enumerate(MAPS):
        both("map" + str(j), grid.which == j)
    for k in [
        "lv",
        "tier",
        "alive",
        "newLoss",
        "back",
        "fortLoss",
        "keepLoss",
        "towerLoss",
        "exposed",
        "laneNear",
        "mercNear",
        "innerLane",
        "innerMerc",
        "merc",
        "boss",
        "catapult",
        "pressure",
        "recentCamp",
        "recentSiege",
        "deadAge",
    ]:
        per(k, group(k))
    for key in ["near", "deep", "wave", "line", "opening", "lead", "justkeep", "horizon", "power"]:
        per(key, d[key])
    for j, key in enumerate(["knownChip", "altarBoss", "sapper", "sixSec"]):
        per(key, d["tw"][:, :, j])
    for j, key in enumerate(["lastReturn", "secondReturn"]):
        per(key, d["v"][:, :, j])
    per("totalReturn", d["v"].sum(2))
    per("lanesProtected", d["b"][:, :, 2])
    per("defenceDepth", d["b"][:, :, 3])
    per("progress", d["e"][:, 1:3])
    per("stock", d["e"][:, 3:5])
    per("mobNear", d["e"][:, 7:9])
    per("mobDeep", d["e"][:, 9:11])
    for j, k in enumerate(["kill", "tower", "fort", "keep", "camp", "bossWin", "objective"]):
        per(k + "Age", np.minimum(load9("age")[:, :, j], 125))
    for k, n in [("lead", 2), ("near", 3), ("power", 4), ("line", 3)]:
        per("trend" + k, d[k] - shifted(d[k], n))
    for k, v in [
        ("xp", base("xpDiff")),
        ("mechNet", data("f")[:, 1]),
        ("mapControl", data("f")[:, 0]),
        ("mapStrength", data("f")[:, 5]),
    ] + [("dimension" + str(j), array("obj")[:, j]) for j in range(6)]:
        per(k, np.column_stack((v, -v)))
    # Each row has a team and the opposing side, paired deterministically at prediction time.
    assert all(z.shape == (grid.N, 2) for z in Y)
    sym = np.column_stack(X).astype("f")
    save10("common", sym)
    for s in [0, 1]:
        a = np.column_stack([v[:, s] for v in Y])
        assert np.isfinite(a).all()
        save10("team" + str(s), a)
    dump("fields", dict(shared=names, team=yn))


def state():
    x = readX()
    v = array("revive")
    hit = array("hits")
    tw = array("tower")
    e = data("state")
    b = fetch("board")
    m = grid.which == pick(TOWERS)
    geo = base("geometry") > 0
    alive = group("alive")
    enemy = alive[:, ::-1]
    level = group("lv")
    lost = group("keepLoss")
    fort = group("fortLoss")
    opening = np.where(geo[:, None], b[:, ::-1, 3] == 0, lost[:, ::-1] > 0) & ~m[:, None]
    arms = group("pressure")
    line = np.column_stack((base("avgLine"), -base("avgLine")))
    near = np.maximum.reduce([group("laneNear"), group("mercNear"), e[:, 7:9]])
    deep = np.maximum.reduce([group("innerLane"), group("innerMerc"), e[:, 9:11]])
    boss = group("boss")
    siege = local_hits(hit[:, :, 2] + hit[:, :, 3])
    justkeep = local_hits(hit[:, :, 3], 4)
    active = e[:, 3:5] > 0
    power = np.column_stack((data("f")[:, 3], -data("f")[:, 3]))
    lead = alive - enemy
    linePush = (line > 0.27) & (lost[:, ::-1] > 0)
    laneFront = (near > 0.38) | (deep > 0.025) | linePush
    # Proxy for an active wave. No hero positions or orders are assumed.
    wave = (
        (deep > 0.035)
        | ((near > 0.45) & ((lost[:, ::-1] > 0) | (active & (power > 0.15)) | (boss > 0)))
        | linePush
    )
    wave |= (justkeep > 0) | ((siege > 0) & ((lead >= 1) | (lost[:, ::-1] > 0)))
    wave |= active & (power > 0.15) & ((e[:, 7:9] > 0.16) | (line > 0.17))
    towns = np.column_stack((e[:, 12], -e[:, 12]))
    wave[m] = (
        (tw[m, :, 1] > 0)
        | (tw[m, :, 2] > 0)
        | (tw[m, :, 3] > 0)
        | ((towns[m] >= 1) & (tw[m, :, 0] >= 22) & (lead[m] > 0))
    )
    enabled = (lead >= 1) | opening | wave | (power > 0.13) | (boss > 0)
    back = v[:, ::-1, 0]
    # Window includes maneuver time and estimated defender absence; no actual future respawn is used.
    horizon = np.maximum(
        25 + 5 * opening + 10 * wave + 10 * ((power > 0.13) | (boss > 0)) + 5 * (lead >= 2),
        back + 10 + 5 * wave,
    )
    horizon = np.minimum(90, 5 * np.ceil(horizon / 5)).astype("i2")
    # Break an opportunity after a sustained collapse for two consecutive samples.
    collapse = ((alive <= 2) & (lead <= -1) & ~wave) | ((lead <= -2) & ~wave & ~(power > 0.12))
    collapse |= (~enabled) & (line < -0.12) & (lead <= 0)
    collapse &= ~((tw[:, :, 1:] > 0).any(2) & m[:, None])
    return locals()


def local_hits(h, steps=3):
    c = h.cumsum(0, dtype=np.float64)
    begin = np.maximum(np.arange(len(h)) - steps, grid.I[grid.ids] - 1)
    return (c - c[begin] * (begin >= 0)[:, None]).astype("f")
