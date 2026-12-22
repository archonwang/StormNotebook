from .state import *
from .gridops import base
from .gridops import group
from .maps import pick

BAY = "黑心湾"
BRAX = "布莱克西斯禁区"
CART = "花村寺"
CURSE = "诅咒谷"
GARDEN = "恐魔园"
IMM = "永恒战场"
MINE = "鬼灵矿"
SKY = "天空殿"
TOWERS = "末日塔"
WAR = "弹头枢纽站"


def prepare():
    ev = arr("ledger")
    js = ev[:, 0].astype(int)
    team = ev[:, 2].astype(int)
    cat = ev[:, 3].astype(int)
    sub = ev[:, 4].astype(int)
    m = grid.mp0[js]
    v = ev[:, 5]
    vs = ev[:, 6]
    curr = grid.I[js] + np.ceil(ev[:, 1] / 5).astype(int) - 1
    assert np.all(grid.ids[curr] == js) and np.all(grid.tt[curr] < ev[:, 1])
    arm = group("keepLoss")[curr, 1 - team] > 0
    withboss = group("boss")[curr, team] > 0
    phase = base("phase")[curr].astype(int)
    rev = np.array(read10("revive")["median"])[group("lv")[curr, 1 - team].astype(int)] / 65
    # Team progress is not a winner-takes-all award. Count both independent waves.
    mult = np.ones(len(js))
    h = cat == 6

    def positive(mm, x):
        z = h & (m == pick(mm))
        mult[z] = x[z]

    positive(BRAX, np.clip(v / 100, 0, 1))
    positive(MINE, np.clip(v / 55, 0, 1))
    positive(IMM, 0.5 + 0.5 * v.clip(0, 1))
    positive(SKY, np.clip(v / 600, 0, 2.5) / 45)
    positive(TOWERS, v / 4)
    positive(CURSE, np.choose(v.astype(int).clip(1, 3) - 1, [0.18, 0.27, 0.55]))
    positive(GARDEN, np.where(sub == 11, 0.12, 0.64))
    positive(WAR, np.ones_like(v) * 0.5)
    # A boss on Towers fires directly: count the shot-equivalent only, never also the normal boss.
    boss = sub == 16
    h |= boss
    mult[boss] = 1.0
    # Treat kills, captures and siege results as distinct observations.
    create = (
        ((cat == 0) | (cat == 4) | (cat == 5) | h)
        & (~boss)
        & ~np.isin(m, [pick(SKY), pick(TOWERS), pick(CART), pick(BAY), pick(WAR)])
    )
    create |= (cat == 0) | (cat == 4) | ((cat == 5) & ~boss)
    axis = np.where(cat == 7, -1, np.where(create, 0, 1))
    # No score on return, drop, pickup or bookkeeping markers.
    gamma = (phase / 3.0) * 0.5 + np.clip((base("topLevel")[curr] - 5) / 16.0, 0, 1) * 0.5
    invasion = (cat == 4) & (v < 0)
    neutral = (cat == 4) & (v == 0)
    pressure = (cat == 6) & ~np.isin(m, [pick(TOWERS), pick(SKY), pick(WAR)])
    entries = [(cat == a) & ~boss for a in range(6)] + [h]
    # x_j gives the value contribution of a single signed event in the joint model.
    entries += [h & (m == i) for i in range(15)]
    entries += [
        rev * (cat == 0),
        invasion,
        neutral,
        arm * (cat == 3),
        arm * pressure,
        gamma * pressure,
        gamma * (cat == 5) * ~boss,
        (cat == 1) * gamma,
        (cat == 2) * gamma,
        (cat == 3) * gamma,
    ]
    prior = np.r_[
        0.14,
        0.13,
        0.73,
        1.1,
        0.10,
        0.35,
        0.42,
        np.zeros(15),
        0.23,
        0.085,
        0.035,
        0.1,
        0.14,
        0.24,
        0.18,
        0.04,
        0.16,
        0.21,
    ]
    lower = np.r_[
        0.05,
        0.05,
        0.30,
        0.50,
        0.045,
        0.20,
        0.18,
        np.full(15, -0.50),
        0.08,
        0.02,
        0.005,
        0.02,
        0.04,
        0.07,
        0.05,
        0.0,
        0.0,
        0.0,
    ]
    upper = np.r_[
        0.42,
        0.32,
        1.2,
        2.0,
        0.31,
        1.0,
        1.2,
        np.full(15, 1.25),
        0.45,
        0.25,
        0.12,
        0.4,
        0.4,
        0.60,
        0.5,
        0.1,
        0.3,
        0.5,
    ]
    strength = np.r_[np.full(7, 380.0), np.full(15, 125.0), np.full(10, 440.0)]
    return entries, mult, prior, lower, upper, strength, axis
