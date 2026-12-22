from .state import *
from .fields import fields

XP = [b"MinionXP", b"CreepXP", b"StructureXP", b"HeroXP", b"TrickleXP"]
camps = set(
    [
        "JungleGraveGolemLaner",
        "MercGoblinSapperLaner",
        "MercLanerMeleeKnight",
        "MercLanerRangedMage",
        "MercLanerSentinel",
        "MercLanerSiegeGiant",
        "MercSiegeTrooperLaner",
        "MercSummonerLaner",
        "MercSummonerLanerMinion",
        "SlimeBossLaner",
    ]
)
lanes = {
    "CatapultMinion": "cat",
    "ExperienceGlobeMinion": "orbs",
    "FootmanMinion": "melee",
    "RangedMinion": "ranged",
    "RegenGlobe": "regen",
    "WizardMinion": "mage",
}
numeric = set(
    [
        "Duration",
        "Firing Team",
        "Hero Damage Done",
        "Immortal Fight Duration",
        "Immortal Power Percent",
        "Losing Score",
        "LosingTeamProgress",
        "New Owner",
        "OpponentScore",
        "Owning Team",
        "Owning Team of Punisher",
        "OwningTeam",
        "Siege Damage Done",
        "SkullCount",
        "SkyTempleShotsDamage",
        "TeamChaosProgress",
        "TeamID",
        "TeamOrderProgress",
        "TeamScore",
        "TempleID",
        "Towns Owned",
        "Winning Score",
        "Winning Team",
        "WinningTeam",
    ]
)
objects = set(
    [
        "AVMinimapIcon",
        "AllianceCavalry",
        "BossDuelLanerHeaven",
        "BossDuelLanerHell",
        "ControlPointMinimapIconA",
        "ControlPointMinimapIconB",
        "ControlPointMinimapIconC",
        "CursedShrineMinion",
        "DocksTreasureChest",
        "DragonShireShrineMoon",
        "DragonShireShrineSun",
        "GardenTerror",
        "GhostShipBeacon",
        "HordeCavalry",
        "ItemCannonball",
        "LuxoriaTemple",
        "MercPunisherLaner",
        "NukeTargetMinimapIconUnit",
        "OverwatchTurretPlayer",
        "Payload_Neutral",
        "RavenLordTribute",
        "RavenLordTributePreview",
        "ReconCampVisionUnit",
        "Seed",
        "SoulEater",
        "Storm_Building_WCAV_Alliance_CaptureCage",
        "Storm_Building_WCAV_Horde_CaptureCage",
        "TurretPickup",
        "UnderworldSummonedBoss",
        "VehicleDragon",
        "VolskayaVehicle",
        "VolskayaVehicleGunner",
        "ZergBaneling",
        "ZergGuardian",
        "ZergHiveControlBeacon",
        "ZergHydralisk",
        "ZergUltralisk",
        "ZergZergling",
    ]
)
statset = set(
    [
        "Altar Captured",
        "Boss Duel Started",
        "BraxisHoldoutMapEventComplete",
        "DragonKnightActivated",
        "GhostShipCaptured",
        "HauntedMinesGolemsSpawned",
        "Immortal Defeated",
        "Infernal Shrine Captured",
        "Punisher Killed",
        "RavenCurseActivated",
        "Six Town Event End",
        "Six Town Event Start",
        "SkyTempleActivated",
        "SkyTempleCaptured",
        "SkyTempleShotsFired",
        "SoulEatersSpawned",
        "Town Captured",
        "TributeCollected",
        "VolskayaCapturePointComplete",
        "WarheadJunctionNukeCollected",
        "WarheadJunctionNukeDropped",
        "WarheadJunctionNukeFired",
    ]
)


def parse(rows, m, known, defenders):
    if not rows:
        return
    winner = None
    extra = []
    cores = {}
    geo = []
    gate = None
    end = None
    offset = 0
    last = None
    blocks = []
    seq = []
    units = {}
    players = {}
    heroes = {}
    coords = {}
    towns = {}
    destroy = {}
    seen = set()

    def side(c):
        return c - 11 if c in (11, 12) else players.get(c)

    def add(k, s, v=1):
        if s in (0, 1):
            seq.append((t, k, s, v))

    for e in rows:
        t = e["_gameloop"]
        k = e["_eventid"]
        ev = e.get("m_eventName", b"")
        if ev.startswith(b"EndOfGame"):
            end = t
            break
        n = offset + e["_bits"] // 8
        if last is not None and n // 4096 > offset // 4096:
            blocks.append((t, min(t - 1, last)))
        offset = n
        last = t
        if k in (1, 6):
            name = e["m_unitTypeName"].decode("ascii", "ignore")
            cx = e.get("m_x")
            cy = e.get("m_y")
            if name in ("KingsCore", "VanndarStormpike", "DrekThar") and e.get("m_controlPlayerId") in (
                11,
                12,
            ):
                cores[e["m_controlPlayerId"] - 11] = (cx, cy)
            if name in known or name in defenders or name == "ReaverMinion":
                extra.append((t, name, cx, cy, e.get("m_upkeepPlayerId")))
        if k == 10:
            name = ev.decode("ascii", "ignore")
            x = fields(e, "m_intData")
            pid = x.get(b"PlayerID")
            s = players.get(pid)
            if name in (
                "TownStructureInit",
                "TownStructureDeath",
                "JungleCampInit",
                "JungleCampCapture",
                "VolskayaCapturePointComplete",
                "Immortal Defeated",
                "SkyTempleActivated",
                "Boss Duel Started",
                "WarheadJunctionNukesSpawned",
            ):
                item = {k.decode(): v for k, v in x.items()}
                item.update({k.decode(): v / 4096 for k, v in fields(e, "m_fixedData").items()})
                if name == "JungleCampCapture":
                    item["CampType"] = (
                        fields(e, "m_stringData").get(b"CampType", b"").decode("ascii", "ignore")
                    )
                geo.append((t, name, item))
            if ev == b"PlayerInit":
                players[pid] = x[b"Team"] - 1
            if ev == b"PlayerSpawned" and pid not in heroes:
                heroes[pid] = fields(e, "m_stringData").get(b"Hero")
            if ev == b"GatesOpen":
                gate = t
            if ev == b"TownStructureInit":
                f = fields(e, "m_fixedData")
                a = x.get(b"Team", 0) - 1
                towns[x.get(b"TownID")] = x.get(b"Lane", 0)
                if b"PositionX" in f and a in (0, 1):
                    coords.setdefault(a, []).append(f[b"PositionX"])
            if gate is None:
                continue
            if ev == b"LevelUp":
                add("l", s, x[b"Level"])
            if ev == b"TalentChosen":
                add("choices", s)
            if ev == b"RegenGlobePickedUp":
                add("globe", s)
            if ev == b"PlayerDeath" and s in (0, 1):
                participants = {
                    z["m_value"]
                    for z in e["m_intData"]
                    if z["m_key"] == b"KillingPlayer" and players.get(z["m_value"]) == 1 - s
                }
                px = fields(e, "m_fixedData").get(b"PositionX")
                depth = 0
                if px and len(coords) == 2:
                    a, b = [sum(coords[u]) / len(coords[u]) for u in (s, 1 - s)]
                    if a != b:
                        depth = max(-1, min(1, round(2 * (px - a) / (b - a) - 1, 2)))
                add("fight", s, (len(participants), depth))
            if ev == b"PeriodicXPBreakdown":
                f = fields(e, "m_fixedData")
                if all(v in f for v in XP):
                    add("xp", x.get(b"Team", 0) - 1, [f[v] / 4096 for v in XP])
            if ev == b"JungleCampCapture":
                f = fields(e, "m_fixedData")
                a = f.get(b"TeamID", 0) // 4096 - 1
                add(
                    "campType", a, fields(e, "m_stringData").get(b"CampType", b"").decode("ascii", "ignore")
                )
            if ev == b"TownStructureDeath":
                destroy[t] = towns.get(x.get(b"TownID"), 0)
            if name in statset:
                v = {k.decode(): z for k, z in x.items() if k.decode() in numeric}
                v.update(
                    {
                        k.decode(): z / 4096
                        for k, z in fields(e, "m_fixedData").items()
                        if k.decode() in numeric
                    }
                )
                if name == "Town Captured":
                    v["lane"] = destroy.get(t, 0)
                seq.append((t, "stat", name, v))
            continue
        if k == 8:
            idx = e["m_firstUnitIndex"]
            arr = e["m_items"]
            marks = []
            for j in range(0, len(arr), 3):
                idx += arr[j]
                rec = units.get(idx)
                if not rec:
                    continue
                _, u, a, _, _ = rec
                if (u in ("melee", "mage", "ranged", "cat") or u in camps or u in objects) and a in (0, 1):
                    marks.append((u, a, arr[j + 1], arr[j + 2]))
            if gate is not None:
                seq.append((t, "pos", 0, marks))
            continue
        if k not in (1, 2, 3, 4, 6, 12):
            continue
        idx = e["m_unitTagIndex"]
        rec = e["m_unitTagRecycle"]
        c = e.get("m_controlPlayerId")
        a = side(e.get("m_upkeepPlayerId"))
        if a is None:
            a = side(c)
        if k in (1, 6):
            units.pop(idx, None)
            n = e["m_unitTypeName"]
            u = n.decode("ascii", "ignore")
            x = e.get("m_x")
            y = e.get("m_y")
            if u in ("KingsCore", "VanndarStormpike", "DrekThar"):
                u = "_core"
            elif u.startswith("Hero") and c in players:
                u = "_hero"
            elif u in lanes:
                u = lanes[u]
                add(u, a)
                if u == "regen" and m == "恐魔园":
                    seq.append((t, "orb", a, (x, y)))
            elif u.startswith("TownTownHallL") and u[-1:] in ("2", "3"):
                u = "fort" + u[-1]
            elif u.startswith("TownCannonTowerL"):
                u = "tower"
            elif u.startswith("TownMoonwellL"):
                u = "well"
            elif u in camps or u in objects:
                if u.startswith("Storm_Building_WCAV"):
                    a = {13: 0, 14: 1}.get(c)
                if gate is not None:
                    seq.append((t, "born", a, (u, idx, x, y)))
            else:
                continue
            units[idx] = (rec, u, a, c, (n if u == "_hero" else None))
            continue
        item = units.get(idx)
        if not item or item[0] != rec:
            continue
        _, u, s, p, n = item
        if u == "_core" and k == 2:
            end = t
            winner = 1 - s if s in (0, 1) else None
            break
        if u == "_hero":
            if (
                gate
                and k in (2, 12)
                and (
                    heroes.get(p) == n
                    or (
                        heroes.get(p) == b"HeroLostVikingsController"
                        and n in (b"HeroBaleog", b"HeroBaelog", b"HeroErik", b"HeroOlaf")
                    )
                )
            ):
                add("drop" if k == 2 else "return", players[p], p)
            continue
        if k in (2, 3, 4):
            units.pop(idx, None)
            if u in ("fort2", "fort3", "tower", "well"):
                new = e.get("m_unitTypeName", b"")
                if k == 2 or k == 4 and b"Dead" in new:
                    if gate is not None:
                        add(u, s)
                elif k in (3, 4):
                    if k == 4 and u == "fort2" and new == b"TownTownHallL3":
                        u = "fort3"
                        add("upgrade", s)
                    units[idx] = (rec, u, a if k == 3 else s, p, None)
            elif u in camps or u in objects:
                if k == 3:
                    if u.startswith("Storm_Building_WCAV"):
                        a = {13: 0, 14: 1}.get(c)
                    units[idx] = (rec, u, a, c, None)
                    if gate is not None:
                        seq.append((t, "owner", a, (u, idx, s)))
                elif gate is not None:
                    killer = e.get("m_killerPlayerId")
                    seq.append(
                        (
                            t,
                            "gone",
                            s,
                            (u, idx, e.get("m_x"), e.get("m_y"), side(killer), killer is not None),
                        )
                    )
            elif u != "_core":
                add(u, s, -1)
    if gate is None:
        return
    last = end if end is not None else rows[-1]["_gameloop"]
    if last <= gate:
        return
    # The last observed tick can be split across two writes. Commit only earlier ticks.
    doc = dict(
        hash="live",
        gate=gate,
        end=(last - gate) / 16,
        seq=[((t - gate) / 16, k, s, v) for t, k, s, v in seq if t < last],
    )
    geography = dict(r=dict(gate=gate, digest="live"), events=[r for r in geo if r[0] < last], objects=[])
    return dict(
        stream=doc,
        geometry=geography,
        cores=cores,
        ended=end is not None,
        winner=winner,
        extra=[((t - gate) / 16, u, x, y, b) for t, u, x, y, b in extra if t < last],
    )
