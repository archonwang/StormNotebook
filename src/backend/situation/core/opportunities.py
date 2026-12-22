from .state import *
from .gridops import cuts

CURSE = "诅咒谷"
FIELDS = [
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
    "near",
    "deep",
    "wave",
    "line",
    "opening",
    "lead",
    "justkeep",
    "horizon",
    "power",
    "knownChip",
    "altarBoss",
    "sapper",
    "sixSec",
    "lastReturn",
    "secondReturn",
    "totalReturn",
    "lanesProtected",
    "defenceDepth",
    "progress",
    "stock",
    "mobNear",
    "mobDeep",
    "killAge",
    "towerAge",
    "fortAge",
    "keepAge",
    "campAge",
    "bossWinAge",
    "objectiveAge",
    "trendlead",
    "trendnear",
    "trendpower",
    "trendline",
    "xp",
    "mechNet",
    "mapControl",
    "mapStrength",
    "dimension0",
    "dimension1",
    "dimension2",
    "dimension3",
    "dimension4",
    "dimension5",
]
GARDEN = "恐魔园"
SKY = "天空殿"
TOWERS = "末日塔"
WAR = "弹头枢纽站"


def compute():
    ev = arr("ledger")
    j = ev[:, 0].astype(int)
    ix = np.searchsorted(j, np.arange(END2 + 1))
    entries = []
    for g in range(END2):
        entries.extend(boundaries(g, ev[ix[g] : ix[g + 1]]))
    windows = np.asarray(entries, "i")
    a, b, kind, why = windows.T
    assert np.all(a[1:] == b[:-1]) and np.all(a < b) and b[-1] == grid.N
    step = grid.I[j] + np.ceil(ev[:, 1] / 5).astype(int)
    owner = np.searchsorted(b, step, side="left")
    assert np.all(grid.ids[a[owner]] == j) and np.all(step <= b[owner]) and np.all(step > a[owner])
    put11("owner", owner)
    put11("windows", windows)


def boundaries(j, rows):
    m = statkey(j)
    sl = cuts(j)
    a = sl.start
    n = sl.stop - a
    p = arr("context")[sl] % 4
    tw = fixed("tower")[sl]
    col = lambda k: fixed("team0")[sl, FIELDS.index(k)]
    other = lambda k: fixed("team1")[sl, FIELDS.index(k)]
    boss = (col("boss") + other("boss")) > 0
    resp = fixed("revive")[sl].max((1, 2))
    alive = col("alive") + other("alive")
    ordinary = m not in (TOWERS, SKY, WAR)
    cash = np.zeros(n + 1, bool)
    chief = cash.copy()
    kill = cash.copy()
    shot = cash.copy()
    for _, t, s, k, name, u, v in rows:
        t = int(math.ceil(t / 5))
        if k == 0:
            kill[t] = True
        if k == 5 and m != TOWERS:
            chief[t] = True
        if name == 13:
            shot[t] = True
        if k == 6 and ordinary and name != 11 and not (m == CURSE and u < 3):
            cash[t] = True
        if k == 6 and m == TOWERS:
            cash[t] = True

    def role(u):
        if ordinary and (p[u] == 3 or cash[u]):
            return 2
        if boss[u] or chief[u]:
            return 4
        if m == SKY and p[u] >= 2:
            return 5
        if m == WAR and p[u] >= 2:
            return 6
        if m == TOWERS and p[u] >= 2:
            return 7
        if ordinary and p[u] == 2 and m != GARDEN:
            return 8 if m == CURSE else 1
        if kill[u] or (alive[u] < 10 and resp[u] > 5):
            return 3
        return 0

    # All boundaries are stopping times. The event that closes a segment is scored in it.
    start = 0
    kind = role(0)
    seen = p[0] == 3
    engaged = boss[0]
    answer = []
    for i in range(1, n):
        elapsed = (i - start) * 5
        end = None
        seen = seen or p[i] == 3
        engaged = engaged or boss[i]
        if cash[i]:
            end = 1
        elif chief[i]:
            end = 5
        elif shot[i]:
            end = 9
        elif kind == 2:
            if (seen and p[i] != 3) or (not seen and elapsed >= 20):
                end = 2

        elif kind == 4:
            if (engaged and not boss[i]) or (not engaged and elapsed >= 25):
                end = 6

        elif kind in (1, 5, 8):
            if p[i] != 2:
                end = 8
            elif elapsed >= 60:
                end = 10

        elif kind == 3:
            if alive[i] == 10:
                end = 4
            elif elapsed >= max(20, min(85, resp[start] + 10)):
                end = 11
            elif ordinary and p[i] == 2 and p[i - 1] != 2 and m != GARDEN:
                end = 7
        else:
            if elapsed >= 60:
                end = 0
            elif p[i] >= 2 and p[i - 1] < 2 and m not in (GARDEN, TOWERS):
                end = 7
            elif kill[i] and elapsed >= 15:
                end = 3
        if end != None:
            answer.append((a + start, a + i, kind, end))
            start = i
            kind = role(i)
            seen = p[i] == 3
            engaged = boss[i]
    answer.append((a + start, sl.stop, kind, 12))
    return answer


@lru_cache(None)
def fixed(n):
    return array(n)
