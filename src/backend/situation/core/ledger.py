from .state import *
from .recent import events

BRAX = "布莱克西斯禁区"
GARDEN = "恐魔园"
MINE = "鬼灵矿"
TOWERS = "末日塔"
WAR = "弹头枢纽站"


def game(j, d, log):
    m = statkey(j)
    seq = d["seq"]
    meta = {}
    extra = []
    sites = {}
    cap = {}
    camps, towns, loss, takes, *_ = log
    if towns:
        mid = (min(z[2] for z in towns.values()) + max(z[2] for z in towns.values())) / 2
        sites = {k: (0 if abs(x - mid) <= 9 else 1 if x < mid else -1) for k, (x, _) in camps.items()}
    for t, side, c, kind in takes:
        cap[t, side] = sites.get(c, 0) * (1 - 2 * side)
    debt = [0, 0]
    seeds = set()
    fr = [0, 0]
    counts = {}
    orb = set()
    anchors = {}
    for t, k, s, x in seq:
        if t < 0:
            continue
        if k == "return" and s in (0, 1) and j in SEL:
            extra.append((t, s, 7, 7, 0, 0))
        if m == GARDEN:
            if k == "gone" and x[0] == "Seed":
                seeds.add((t, x[2], x[3]))
            if k == "orb" and s in (0, 1) and (t, *x) in seeds:
                seeds.remove((t, *x))
                fr[s] = (fr[s] + 1) % 3
                extra.append((t, s, 6, 11, fr[s] or 3, 0))
        if k != "stat":
            continue
        if s == "Immortal Defeated":
            meta[t] = (x["Immortal Power Percent"] / 100, 0)
        if s == "Infernal Shrine Captured":
            meta[t] = (x["Winning Score"], x["Losing Score"])
        if s == "VolskayaCapturePointComplete":
            meta[t] = (x["LosingTeamProgress"], 0)
        if s == "SkyTempleShotsFired":
            meta[t, int(x["TeamID"]) - 1] = (x["SkyTempleShotsDamage"], 0)
        if s == "Altar Captured":
            meta[t, int(x["Firing Team"]) - 1] = (x["Towns Owned"] + 1, 0)
        if s == "Town Captured" and x["New Owner"] in (11, 12) and j in SEL:
            extra.append((t, int(x["New Owner"]) - 11, 7, 14, 0, 0))
        if s == "TributeCollected":
            b = int(x["TeamID"]) - 1
            debt[b] += 1
            meta[t] = (debt[b], debt[1 - b])
        if s == "RavenCurseActivated":
            b = int(x["TeamID"]) - 1
            debt[b] = 0
            if j in SEL:
                extra.append((t, b, 7, 15, 0, 0))
        if s in ("GhostShipCaptured", "SoulEatersSpawned"):
            meta[t] = (x["TeamScore"], x["OpponentScore"])
        if s == "BraxisHoldoutMapEventComplete":
            for b, key in enumerate(["TeamOrderProgress", "TeamChaosProgress"]):
                z = x[key]
                extra.append((t, b, 6, 6, z, 0))
        if s == "HauntedMinesGolemsSpawned":
            extra.append((t, int(x["TeamID"]) - 1, 6, 6, x["SkullCount"], 0))
        if s in (
            "WarheadJunctionNukeFired",
            "WarheadJunctionNukeDropped",
            "WarheadJunctionNukeCollected",
        ) and x["OwningTeam"] in (1, 2):
            sub = {
                "WarheadJunctionNukeFired": 13,
                "WarheadJunctionNukeDropped": 10,
                "WarheadJunctionNukeCollected": 9,
            }[s]
            extra.append((t, int(x["OwningTeam"]) - 1, 6 if sub == 13 else 7, sub, 0, 0))
    for t, k, sg in events(m, seq):
        if not sg or (k == 6 and m in (MINE, BRAX, WAR)):
            continue
        b = int(sg < 0)
        v, w = 0.0, 0.0
        key = k
        if k == 6:
            v, w = meta.get((t, b), meta.get(t, (0, 0)))
            if m == TOWERS:
                key = 12
        if k in (4, 5):
            v = cap.get((t, b), 0)
            if m == TOWERS and k == 5:
                key = 16
                v = 4
        extra.append((t, b, k, key, v, w))
    return sorted(extra)
