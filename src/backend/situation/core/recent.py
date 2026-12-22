from .state import *
from .columns import col
from .maps import sign

ALT = "奥特兰克战道"
BRAX = "布莱克西斯禁区"
CART = "花村寺"
CURSE = "诅咒谷"
DRAGON = "巨龙镇"
GARDEN = "恐魔园"
MINE = "鬼灵矿"
SHRINE = "炼狱圣坛"
SKY = "天空殿"
TOWERS = "末日塔"
VOL = "沃斯卡娅铸造厂"
WAR = "弹头枢纽站"


def past(rows, sec):
    # Seconds since each side last completed each event. Same-frame exchanges preserve both sides.
    ans = np.full((len(sec), 2, 7), 100000, dtype="f")
    for k in range(7):
        for team, z in enumerate((1, -1)):
            t = np.array([-1.0e5] + [t for t, kind, s in rows if kind == k and s == z])
            ans[:, team, k] = sec - t[np.searchsorted(t, sec, "right") - 1]
    return ans


def events(m, seq):
    rows = []
    summon = -1e5
    mine = defaultdict(lambda: [0, 0])
    icons = {}
    for t, k, s, v in seq:
        if t < 0:
            continue
        team = sign(s)
        if k == "fight":
            rows.append((t, 0, -team))
            continue
        if k in ("tower", "fort2", "fort3"):
            rows.append((t, {"tower": 1, "fort2": 2, "fort3": 3}[k], -team))
            continue
        if k == "campType":
            rows.append((t, 5 if v == "Boss Camp" else 4, team))
            continue
        value = 0
        if k == "stat":
            if s in (
                "DragonKnightActivated",
                "GhostShipCaptured",
                "TributeCollected",
                "SkyTempleShotsFired",
                "SoulEatersSpawned",
            ):
                value = sign(v["TeamID"] - 1)
            if s == "Altar Captured":
                value = sign(v["Firing Team"] - 1)
            if s == "WarheadJunctionNukeCollected":
                value = sign(v["OwningTeam"] - 1)
            if s == "VolskayaCapturePointComplete":
                value = sign(v["WinningTeam"] - 1)
            if s in ("Immortal Defeated", "Infernal Shrine Captured"):
                value = sign(v["Winning Team"] - 1)
            if s == "BraxisHoldoutMapEventComplete":
                value = int(np.sign(v["TeamOrderProgress"] - v["TeamChaosProgress"]))
            if s == "HauntedMinesGolemsSpawned":
                mine[t][int(v["TeamID"]) - 1] = int(v["SkullCount"])
        if k == "born":
            if v[0] in ("AllianceCavalry", "HordeCavalry", "GardenTerror") and t - summon > 15:
                value = team
                summon = t
            if v[0].startswith("ControlPointMinimapIcon"):
                icons[v[2:4]] = s
        if k == "gone" and v[0] == "Payload_Neutral" and icons.get(v[2:4]) == s:
            value = team
            icons.clear()
        if value:
            rows.append((t, 6, value))
    for t, (a, b) in mine.items():
        if a != b:
            rows.append((t, 6, int(np.sign(a - b))))
    return sorted(rows)


def votes(m, x, f, e):
    level = np.sign(col(x, "lvDiff"))
    building = np.sign(
        col(x, "enemyKeepLoss") + col(x, "enemyFortLoss") - col(x, "keepLoss") - col(x, "fortLoss")
    )
    if m == TOWERS:
        building = np.sign(e[:, 12])
    raw = col(x, "avgLine")
    line = np.sign(raw) * (abs(raw) > 0.02)
    alive = np.sign(col(x, "alive") - col(x, "op_alive"))
    # Only compare present, raw control / units. Do not reuse learned scores.
    mech = np.sign(f[:, 3])
    if m in (DRAGON, BRAX, TOWERS, VOL, CART, ALT, SKY):
        mech = np.where(mech == 0, np.sign(f[:, 0]), mech)
    if m in (CURSE, SHRINE, GARDEN):
        mech = np.where(mech == 0, np.sign(f[:, 1]), mech)
    if m == WAR:
        mech[:] = 0
    if m == MINE:
        mech = np.where(mech == 0, np.sign(f[:, 5]), mech)
    return np.column_stack([level, building, line, alive, mech]).astype("i1")
