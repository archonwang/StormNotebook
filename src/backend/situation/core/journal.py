from .state import *
from . import position as adv
from . import geometry as eg

DOOM = "末日塔"


def extract(j):
    g = GAMES[j]
    m = g["map"]
    d = stream(j)
    a = subset(j)
    gate = d["gate"]
    known = m in eg.audit
    assert d["hash"] == a["r"]["digest"] and a["r"]["gate"] == gate and d["end"] == g["duration"]
    camps = {}
    cap = []
    towns = {}
    loss = []
    for tick, key, v in a["events"]:
        t = (tick - gate) / 16.0
        if t <= 0 and key == "JungleCampInit":
            camps[int(v["CampID"])] = (v["PositionX"], v["PositionY"])
        if t <= 0 and key == "TownStructureInit":
            towns[int(v["TownID"])] = (int(v["Team"]) - 1, int(v["Lane"]), v["PositionX"], v["PositionY"])
        if not 0 <= t < d["end"]:
            continue
        if key == "JungleCampCapture" and int(v["TeamID"]) in (1, 2):
            cap.append((t, int(v["TeamID"]) - 1, int(v["CampID"]), v.get("CampType", "")))
        if key == "TownStructureDeath":
            loss.append((t, int(v["TownID"])))
    state = adv.State(m, None, gate)
    state.known = known
    ev = []
    net = []
    mobs = {}
    flips = []
    for row in d["seq"]:
        t, k, s, v = row
        if k not in ("stat", "campType", "tower", "fort2", "fort3", "fight", "born", "gone"):
            continue
        bef = state.bins[0] - state.bins[1]
        state.event(row)
        q = state.bins[0] - state.bins[1]
        val = q - bef
        if abs(val) > 1.0e-9:
            net.append((t, q))
            kind = {
                "fight": "击杀",
                "tower": "拆塔",
                "fort2": "拆外堡",
                "fort3": "拆内堡",
                "campType": "营地",
            }.get(k)
            if not kind:
                kind = s if k == "stat" else v[0]
            ev.append((t, 0 if val > 0 else 1, kind, abs(val)))
        if k == "stat" and s == "Town Captured" and m == DOOM:
            flips.append((t, v.get("New Owner", 0) - 11, int(v.get("lane", 0))))
    z = np.zeros(len(np.arange(0, d["end"], 5)), dtype="d")
    if net:
        aa, bb = np.array(net).T
        z = np.r_[0, bb][np.searchsorted(aa, np.arange(len(z)) * 5, "right")]
    return (camps, towns, loss, cap, ev, flips), z
