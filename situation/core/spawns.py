from .state import *
from . import geometry as eg

DEF = set(
    [
        "JungleGraveGolemDefender",
        "MercDefenderHenchman1",
        "MercDefenderHenchman2",
        "MercDefenderHenchman3",
        "MercDefenderMeleeIndividual",
        "MercDefenderMeleeKnight",
        "MercDefenderRangedMage",
        "MercDefenderSentinel",
        "MercDefenderSiegeGiant",
        "MercGoblinSapperDefender",
        "MercHorsemanDefender",
        "MercSiegeTrooperDefender",
        "MercSummonerDefender",
        "OverwatchTurret",
        "SlimeBossDefender",
    ]
)
PAIRS = {
    "奥特兰克战道": [("AVCaptureFlagPreviewDummyAlliance", "AVMinimapIcon")],
    "弹头枢纽站": [("NukeTargetMinimapPreviewIconUnit", "NukeTargetMinimapIconUnit")],
    "恐魔园": [("SeedSpawnPreview", "Seed")],
    "永恒战场": [("BossDuelBossPreviewUnitHeaven", "BossDuelBossHeaven")],
    "沃斯卡娅铸造厂": [
        ("ControlPointMinimapPreviewIconA", "ControlPointMinimapIconA"),
        ("ControlPointMinimapPreviewIconB", "ControlPointMinimapIconB"),
        ("ControlPointMinimapPreviewIconC", "ControlPointMinimapIconC"),
    ],
    "花村寺": [("Payload_Neutral_Warning", "Payload_Neutral")],
}
boss = set(["JungleGraveGolemDefender", "MercHorsemanDefender", "SlimeBossDefender"])


def log_game(j):
    m = GAMES[j]["map"]
    if m not in eg.audit:
        return [], [], []
    d = subset(j)
    gate = d["r"]["gate"]
    end = GAMES[j]["duration"]
    sites = {
        int(v["CampID"]): (v["PositionX"], v["PositionY"])
        for t, k, v in d["events"]
        if k == "JungleCampInit" and t <= gate
    }
    allowed0 = PAIRS.get(m, []) if m != "弹头枢纽站" else []
    camps = []
    triggers = []
    other = []
    for t, k, v in d["events"]:
        tm = (t - gate) / 16
        if not 0 <= tm < end:
            continue
        if k == "JungleCampCapture":
            camps.append((tm, 0, int(v["CampID"]), int(v.get("CampType") == "Boss Camp")))
        if k in ("VolskayaCapturePointComplete", "Immortal Defeated"):
            other.append((tm, 0))
        if k in ("SkyTempleActivated", "Boss Duel Started", "WarheadJunctionNukesSpawned"):
            if k != "WarheadJunctionNukesSpawned" or m == "弹头枢纽站":
                triggers.append((tm, 1, k))
    for t, u, x, y in unit_data(j):
        if t < 0:
            continue
        if u in DEF and sites:
            key = min(sites, key=lambda i: math.dist((x, y), sites[i]))
            if math.dist((x, y), sites[key]) <= 6:
                camps.append((t, 1, key, int(u in boss)))
        for p, q in allowed0:
            if u == p:
                triggers.append((t, 0, p))
            if u == q:
                triggers.append((t, 1, p))
        if m == "弹头枢纽站" and u == "NukeTargetMinimapPreviewIconUnit":
            triggers.append((t, 0, "WarheadJunctionNukesSpawned"))
    # Unit arrivals on the same camp often come in a group. Only first occurrence after each capture changes state.
    compact = []
    on = set()
    for t, start, i, b in sorted(camps):
        if start and i in on:
            continue
        if start:
            on.add(i)
        else:
            on.discard(i)
        compact.append((t, start, i, b))
    previews = []
    last = {}
    idx = 0
    for t, close, key in sorted(set(triggers)):
        if key == "Boss Duel Started":
            continue
        if close and t - last.get("yes", -1e4) < 5:
            continue
        if not close and t - last.get("no", -1e4) < 5:
            continue
        last["yes" if close else "no"] = t
        if close:
            idx += 1
        previews.append((t, close, key))
    # No assumption on another map's contest duration. Only matched point-open/complete phases are used.
    if m != "沃斯卡娅铸造厂":
        other = []
    return compact, previews, other
