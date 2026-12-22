from .state import *
from .beacons import Control
from .team import TeamState

TR = [
    "天空殿",
    "奥特兰克战道",
    "巨龙镇",
    "布莱克西斯禁区",
    "弹头枢纽站",
    "恐魔园",
    "末日塔",
    "永恒战场",
    "沃斯卡娅铸造厂",
    "炼狱圣坛",
    "花村寺",
    "蛛后墓",
    "诅咒谷",
    "鬼灵矿",
    "黑心湾",
]
baseline = [
    "altar",
    "altarNow",
    "altarPower",
    "bells",
    "boss",
    "bruiser",
    "buildings",
    "camp",
    "campNow",
    "choices",
    "creepXP",
    "deadTime",
    "depth",
    "doom_buildings",
    "doom_camp",
    "doom_fight",
    "doom_fort",
    "doom_keep",
    "doom_kill",
    "doom_level",
    "doom_man",
    "doom_tower",
    "doom_xp",
    "downElapsed",
    "fight",
    "flip",
    "fort",
    "globe",
    "keep",
    "kill",
    "lane1",
    "lane2",
    "lane3",
    "level",
    "mage",
    "man",
    "melee",
    "minionXP",
    "orbs",
    "orbsTotal",
    "participants",
    "passiveXP",
    "phaseBells",
    "phaseCamp",
    "phaseFight",
    "phaseKill",
    "phaseLevel",
    "phaseMan",
    "phaseTier",
    "phaseXP",
    "ranged",
    "recentRevive",
    "regen",
    "regenTotal",
    "returns",
    "sapper",
    "sapperTotal",
    "siege",
    "six",
    "sixCount",
    "solo",
    "structureXP",
    "takedownXP",
    "tier",
    "tower",
    "upgrades",
    "well",
    "xp",
    "xpGain",
]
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
empty = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
goals = {(70, 128): 1, (82, 144): 1, (126, 190): 0, (130, 66): 1, (174, 112): 0, (186, 128): 0}
lanes = {
    "CatapultMinion": "cat",
    "ExperienceGlobeMinion": "orbs",
    "FootmanMinion": "melee",
    "RangedMinion": "ranged",
    "RegenGlobe": "regen",
    "WizardMinion": "mage",
}
mobile = set(
    [
        "AllianceCavalry",
        "BossDuelLanerHeaven",
        "BossDuelLanerHell",
        "GardenTerror",
        "HordeCavalry",
        "MercPunisherLaner",
        "SoulEater",
        "UnderworldSummonedBoss",
        "VolskayaVehicle",
        "ZergBaneling",
        "ZergGuardian",
        "ZergHydralisk",
        "ZergUltralisk",
        "ZergZergling",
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
objnames = [
    "zergCharge",
    "zergControl",
    "zergWave",
    "altarPoints",
    "sapperNear",
    "bossShot",
    "cartControl",
    "payloads",
    "warheadPicked",
    "warheadDropped",
    "warheadFired",
    "skyShots",
    "skyDamage",
    "immortalPower",
    "turnin",
    "objWon",
    "objStrength",
    "punishSiege",
    "turretUsed",
    "skull",
]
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


class Extra:
    def __init__(self, m, gate):
        self.m = m
        self.gate = gate
        self.base = TeamState(m)
        self.hist = []
        self.val = Counter()
        self.mob = {}
        self.owners = {}
        self.control = {}
        self.last = -1000
        self.seedmark = {}
        self.seeds = [0, 0]
        self.castle = {}
        self.wave = 0
        self.sh = [0, 0]
        self.lastShrine = -999
        self.braxis = Control() if m == "布莱克西斯禁区" else None
        self.known = m in TR

    def award(self, t, s, power=1.0):
        z = sign(s)
        self.val["objWon"] += z
        self.val["objStrength"] += z * power
        self.val["objLast"] = z * power
        self.last = t

    def stat(self, t, n, v):
        d = self.val
        m = self.m
        if m == "末日塔":
            if n == "Altar Captured":
                s = team(v, "Firing Team")
                cnt = v["Towns Owned"]
                self.base.step((t, "altar", s, cnt))
                d["altarPoints"] += sign(s) * (cnt + 1)
                self.award(t, s, (cnt + 1) / 4)
            if n == "Town Captured":
                self.base.step((t, "town", v["New Owner"] - 11, v.get("lane", 0)))
            if n == "Six Town Event Start":
                self.base.step((t, "six", team(v, "Owning Team"), 1))
        if not self.known:
            return
        s = team(v)
        z = sign(s)
        if n.startswith("WarheadJunction"):
            s = team(v, "OwningTeam")
            z = sign(s)
        if n == "Immortal Defeated":
            s = team(v, "Winning Team")
            power = v["Immortal Power Percent"] / 100
            self.award(t, s, power)
            d["immortalPower"] = sign(s) * power
        if n == "VolskayaCapturePointComplete":
            s = team(v, "WinningTeam")
            self.award(t, s, 1 - v["LosingTeamProgress"] / 100)
            self.control.clear()
        if n == "SoulEatersSpawned":
            self.award(t, s)
            d["turnin"] = z * (v["TeamScore"] - v["OpponentScore"]) / 50
        if n == "WarheadJunctionNukeCollected":
            d["warheadPicked"] += z
        if n == "WarheadJunctionNukeDropped":
            d["warheadDropped"] += z
        if n == "WarheadJunctionNukeFired":
            d["warheadFired"] += z
            self.award(t, s, 0.4)
        if n == "SkyTempleCaptured":
            self.control[v.get("TempleID")] = z
        if n == "SkyTempleShotsFired":
            d["skyShots"] += z
            d["skyDamage"] += z * v.get("SkyTempleShotsDamage", 0) / 5000
        if n == "Infernal Shrine Captured":
            s = team(v, "Winning Team")
            self.award(t, s, 1 - v["Losing Score"] / 40)
            self.sh = [0, 0]
            self.lastShrine = t
        if n == "Punisher Killed":
            s = team(v, "Owning Team of Punisher")
            d["punishSiege"] += sign(s) * v.get("Siege Damage Done", 0) / 5000
        if n == "HauntedMinesGolemsSpawned":
            d["skull"] += z * v.get("SkullCount", 0) / 50
            d["skull" + str(int(s))] = v.get("SkullCount", 0) / 50
        if n == "BraxisHoldoutMapEventComplete":
            z = (v["TeamOrderProgress"] - v["TeamChaosProgress"]) / 100
            self.award(t, 0 if z > 0 else 1, abs(z))
            d["zergWave"] = z

    def step(self, row):
        t, k, s, v = row
        d = self.val
        if k == "stat":
            self.stat(t, s, v)
            return
        if k == "pos":
            self.wave = t
            lanes = []
            merc = []
            objects = []
            for u, b, x, y in v:
                if x <= 0:
                    continue
                depth = clamp((x - 124) / 90)
                if u in ("melee", "ranged", "mage", "cat"):
                    lanes.append((depth, b))
                elif u in camps:
                    merc.append(depth)
                elif self.known and u in mobile:
                    objects.append(depth)
            d["line"] = sum(x for x, b in lanes) / max(1, len(lanes))
            d["deepLine"] = (
                sum((1 if x > 0.34 and b == 0 else -1 if x < -0.34 and b == 1 else 0) for x, b in lanes) / 8
            )
            d["mercPos"] = sum(merc) / max(1, len(merc))
            d["objPos"] = sum(objects) / max(1, len(objects))
            return
        z = sign(s)
        if k == "orb":
            a = t, v[0], v[1]
            if a in self.seedmark and z:
                self.seeds[s] = (self.seeds[s] + 1) % 3
                del self.seedmark[a]
            return
        if k not in ("born", "gone", "owner"):
            if k == "cat":
                d["catapult"] += z * v
            elif k == "drop":
                self.base.absent.setdefault((s, v), t)
            else:
                self.base.step(row)
            if self.m == "末日塔" and k == "campType" and v == "Boss Camp":
                d["bossShot"] += 4 * z
            return
        u, i = v[:2]
        if u == "MercGoblinSapperLaner" and z and k in ("born", "gone"):
            self.base.step((t, "sapper", s, 1 if k == "born" else -1))
        if k == "born":
            self.mob.pop(i, None)
            if u in camps and z:
                self.mob[i] = (u, z)
            if not self.known:
                return
            if u in mobile and z and (u != "UnderworldSummonedBoss" or v[2] != 0):
                self.mob[i] = (u, z)
            if u == "ZergUltralisk" and self.braxis:
                self.braxis.spawn(round(t * 16) + self.gate)
            if u == "CursedShrineMinion" and t - self.lastShrine > 15:
                self.lastShrine = -999
            if u in ("AllianceCavalry", "HordeCavalry", "GardenTerror") and t - self.last > 20:
                self.award(t, s)
                if u == "GardenTerror" and z:
                    self.seeds[s] = 0
                if u.endswith("Cavalry"):
                    self.control.clear()
            if u == "OverwatchTurretPlayer" and z:
                d["turretUsed"] += z
        elif k == "owner" and self.known:
            if u == "ZergHiveControlBeacon" and self.braxis:
                self.braxis.owner(round(t * 16) + self.gate, i, s)
            if u.startswith("Storm_Building_WCAV") and u.endswith("CaptureCage"):
                neutral = 0 if "Alliance" in u else 1
                self.control[i] = z if s != neutral else 0
            if u.startswith("ControlPointMinimapIcon") and self.m == "沃斯卡娅铸造厂":
                self.control[i] = z
            if u == "Payload_Neutral":
                d["cartControl"] = z
        elif k == "gone":
            self.mob.pop(i, None)
            if not self.known:
                return
            if (
                u == "MercGoblinSapperLaner"
                and self.m == "末日塔"
                and not v[5]
                and z
                and 169 <= (v[2] if s == 0 else 248 - v[2]) <= 179
            ):
                d["sapperNear"] += z
            if u == "Seed":
                self.seedmark[t, v[2], v[3]] = True
            if u == "CursedShrineMinion" and v[4] in (0, 1) and t - self.lastShrine > 15:
                self.sh[v[4]] += 1
            if u == "Payload_Neutral":
                d["cartControl"] = 0
                if z and (v[2], v[3]) in goals and goals[(v[2], v[3])] == s:
                    self.award(t, s)
                    d["payloads"] += z
            if u.startswith("ControlPointMinimapIcon"):
                self.control.pop(i, None)

    def feature(self, t, previous):
        f = self.base.features(t)
        d = self.val
        age = t - self.wave
        fresh = math.exp(-max(0, age - 12) / 25)
        q = Counter()
        for u, z in self.mob.values():
            if u in camps:
                q["merc"] += z
                if u in ("SlimeBossLaner", "JungleGraveGolemLaner"):
                    q["mapBoss"] += z
                if u in ("MercLanerSentinel", "MercSummonerLaner", "MercLanerSiegeGiant"):
                    q["heavy"] += z
            else:
                q["pushers"] += z
                if u in (
                    "ZergUltralisk",
                    "ZergGuardian",
                    "MercPunisherLaner",
                    "BossDuelLanerHell",
                    "BossDuelLanerHeaven",
                    "VolskayaVehicle",
                    "GardenTerror",
                    "UnderworldSummonedBoss",
                ):
                    q["large"] += z
        w = [
            d["catapult"],
            d["line"] * fresh,
            d["deepLine"] * fresh,
            d["mercPos"] * fresh,
            q["merc"],
            q["mapBoss"],
            q["heavy"],
        ]
        if self.braxis:
            self.braxis.advance(round(t * 16) + self.gate)
            d["zergControl"] = (
                sum(sign(a) for a in self.braxis.sides.values()) if self.braxis.finished is None else 0
            )
            a, b = self.braxis.estimate()
            d["zergCharge"] = (a - b) / 100 if self.braxis.finished is None else 0
        obj = [d[k] for k in objnames] + [
            sum(self.control.values()),
            q["pushers"],
            q["large"],
            fresh * d["objPos"],
            d["objLast"] * math.exp((self.last - t) / 70),
            self.seeds[0] - self.seeds[1],
            (self.sh[0] - self.sh[1]) / 40,
            d["skull0"] - d["skull1"],
        ]
        total = d["altarPoints"] + d["bossShot"] + d["sapperNear"]
        obj.append(total / 10)
        track = [f[k] for k in ("level", "xp", "kill", "man", "fort", "keep", "tower", "camp")] + [
            w[1],
            w[4],
            w[5],
            d["objWon"],
            q["pushers"],
            total / 10,
            d["skyDamage"],
            obj[0],
            sum(self.control.values()),
        ]
        # All time changes use only prior points that were already delivered to the observer.
        diffs = []
        for sec in (30, 60, 120):
            idx = bisect_right(previous, t - sec, key=lambda r: r[0]) - 1
            ref = previous[idx][1] if idx >= 0 else empty
            diffs.extend(x - y for x, y in zip(track, ref))
        previous.append((t, track))
        phase = clamp((t - 600) / 600)
        cross = [phase * x for x in [*w, *obj, f["fort"], f["keep"], f["tower"], f["boss"]]]
        for a, b in [
            (f["man"], f["keep"]),
            (f["man"], q["mapBoss"]),
            (f["man"], q["large"]),
            (f["man"], f["tier"]),
            (f["keep"], q["large"]),
            (f["man"], d["objWon"]),
            (f["fight"], f["keep"]),
            (f["fort"], w[1]),
            (f["level"], f["keep"]),
            (f["man"], w[4]),
            (f["tier"], d["zergCharge"]),
            (f["man"], obj[-1]),
            (f["level"], diffs[2]),
        ]:
            cross.extend((a * abs(b), abs(a) * b))
        return [f[k] for k in baseline] + w + obj + diffs + cross


def team(v, k="TeamID"):
    return v.get(k, 0) - 1


def sign(s):
    return (1 - 2 * s) if s in (0, 1) else 0


def clamp(x, r=1.0):
    return max(-r, min(r, x))
