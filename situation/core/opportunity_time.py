"""As-of features, shared by training and streaming, no access to future outcomes."""

import numpy as np, json
from .state import config
from .predict import model

FIELDS = config["fields"]["team"]
TOWER_ID = 6


def col(A, n):
    return A[:, FIELDS.index(n)]


def stack(d):
    return np.column_stack(list(d.values())).astype("f", copy=False)


def signals(team, common):
    a = team
    single = lambda k: col(a, k)
    isTower = common[:, 5 + TOWER_ID] > 0.5
    direct = (single("sapper") > 0) | (single("sixSec") > 0) | (single("altarBoss") > 0)
    return np.where(isTower, direct, single("deep") > 0.035)


def route(team, enemy, common, loc):
    # loc starts over at zero for each game.
    names = "near deep line trendline trendnear pressure laneNear mercNear innerLane innerMerc wave opening boss mobNear mobDeep stock power catapult recentSiege keepAge justkeep lv knownChip sapper altarBoss sixSec".split()
    d = {n: col(team, n) for n in names}
    for k in ["keepLoss", "fortLoss", "defenceDepth", "lanesProtected", "near", "deep"]:
        d["enemy_" + k] = col(enemy, k)
    for i in range(15):
        d["map" + str(i)] = common[:, 5 + i]
    d["phase"] = common[:, 3]
    ix = np.arange(len(loc))
    near = d["near"]
    deep = d["deep"]
    for n in [1, 3, 6]:
        back = ix - np.minimum(loc, n)
        d["near%d" % n] = near[back]
        d["deep%d" % n] = deep[back]
    return d


def add_time(team, opp, common, ownrv, opprv, loc, eta):
    # Only current deaths and modelled returns are used. Unconfirmed/overdue returns
    # are placed at the next sample and explicitly indicated.
    us = lambda k: col(team, k)
    them = lambda k: col(opp, k)
    alive = np.clip(us("alive"), 0, 5).astype("i2")
    enemy = np.clip(them("alive"), 0, 5).astype("i2")

    def plan(v, a):
        due = np.sort(v, axis=1)[:, ::-1]
        eligible = np.arange(5)[None, :] < (5 - a)[:, None]
        missing = (eligible & (due <= 0)).sum(1)
        return np.sort(np.where(eligible, np.where(due > 0, due, 5.0), 120.0), axis=1), missing

    ours, uo = plan(ownrv, alive)
    theirs, do = plan(opprv, enemy)

    def until(q, count, k):
        return np.where(count >= k, 0, q[np.arange(len(q)), np.clip(k - count - 1, 0, 4)])

    # Each side may gain people at its own estimated return times.
    # Integrate the advantage across the next 60s, including changes after parity.
    end = np.full(len(enemy), 60.0, "f")
    ourplus = np.zeros_like(end)
    oppplus = ourplus.copy()
    advspan = end.copy()
    for t in range(0, 60, 5):
        lead = (alive - enemy) + (ours <= t).sum(1) - (theirs <= t).sum(1)
        advspan = np.where((lead <= 0) & (advspan > t), t, advspan)
        ourplus += np.maximum(0, lead) * 5
        oppplus += np.maximum(0, -lead) * 5
    for k in range(5):
        due = theirs[:, k]
        after = alive + (ours <= due[:, None]).sum(1) - enemy - k - 1
        advspan = np.where((after <= 0) & (due < advspan), due, advspan)
    advspan = np.where(alive > enemy, advspan, 0.0)
    lead_eta = alive - enemy + (ours <= eta[:, None]).sum(1) - (theirs <= eta[:, None]).sum(1)
    extra = dict(
        eta15=eta,
        advSpan15=advspan,
        spare15=advspan - eta,
        recover3=until(theirs, enemy, 3),
        recover4=until(theirs, enemy, 4),
        recover5=until(theirs, enemy, 5),
        own3=until(ours, alive, 3),
        own4=until(ours, alive, 4),
        own5=until(ours, alive, 5),
        teamSeconds=ourplus,
        opponentSeconds=oppplus,
        advAtContact=lead_eta,
        ownLate=uo,
        defLate=do,
        clear3=until(theirs, enemy, 3) - eta,
        clear4=until(theirs, enemy, 4) - eta,
    )
    rows = np.arange(len(loc))
    for name in ["deep", "near", "lead", "wave", "opening", "power"]:
        x = us(name)
        past = np.stack([x[rows - np.minimum(loc, k)] for k in range(7)], axis=0)
        extra[name + "Max30"] = past.max(0)
        extra[name + "Avg15"] = past[:4].mean(0)
        if name in ("near", "deep", "lead"):
            extra[name + "Delta5"] = x - past[1]
    extra["defendersAtContact"] = enemy + (theirs <= eta[:, None]).sum(1)
    extra["timeWithContact"] = np.maximum(0, advspan - eta)
    return extra


def predict(k, x, names, threads=2):
    mod = model(k)
    assert list(names) == mod.feature_name(), k
    return mod.predict(x, num_threads=threads)


def travel(team, enemy, common, loc, threads=2):
    d = route(team, enemy, common, loc)
    est = predict("travel", stack(d), d, threads)
    return np.where(signals(team, common), 0, np.clip(est, 5, 60)).astype("f")


def subset(names):
    # Time is now a shared outcome definition, not an input to a score.
    return [i for i, n in enumerate(names) if n not in ("us_horizon", "them_horizon")]
