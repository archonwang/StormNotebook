"""Read complete tracker records from the game's temporary output."""

from pathlib import Path
from collections import Counter
import os, re, stat
from reader import protocol
from heroprotocol.decoders import TruncatedError

LOBBY = "replay.server.battlelobby"
TRACKER = "replay.tracker.events"
TEMP = Path(os.environ.get("TEMP", os.environ.get("TMP", "."))) / "Heroes of the Storm"
SLOT = re.compile(r"TempWriteReplay(?:P?[0-9]+)?", re.I)
MAPS = {
    "Alterac Pass": "奥特兰克战道",
    "Battlefield of Eternity": "永恒战场",
    "Braxis Holdout": "布莱克西斯禁区",
    "Cursed Hollow": "诅咒谷",
    "Dragon Shire": "巨龙镇",
    "Garden of Terror": "恐魔园",
    "Hanamura Temple": "花村寺",
    "Infernal Shrines": "炼狱圣坛",
    "Sky Temple": "天空殿",
    "Tomb of the Spider Queen": "蛛后墓",
    "Volskaya Foundry": "沃斯卡娅铸造厂",
    "Warhead Junction": "弹头枢纽站",
    "Towers of Doom": "末日塔",
    "Haunted Mines": "鬼灵矿",
    "Blackheart's Bay": "黑心湾",
    "Garden of Terror Classic": "经典恐魔园",
}
SIGNALS = {
    "s:Altar Captured": "末日塔",
    "s:Six Town Event Start": "末日塔",
    "s:Six Town Event End": "末日塔",
    "s:Boss Duel Started": "永恒战场",
    "s:Immortal Defeated": "永恒战场",
    "u:BossDuelLanerHeaven": "永恒战场",
    "u:BossDuelLanerHell": "永恒战场",
    "u:SeedSpawnPreview": "恐魔园",
    "u:Seed": "恐魔园",
    "u:Shambler": "恐魔园",
    "u:GardenTerror": "恐魔园",
    "u:OvergrowthPlant": "恐魔园",
    "s:SoulEatersSpawned": "蛛后墓",
    "u:ItemSoulPickup": "蛛后墓",
    "u:ItemSoulPickupFive": "蛛后墓",
    "u:SoulEater": "蛛后墓",
    "s:DragonKnightActivated": "巨龙镇",
    "u:AllianceCavalry": "奥特兰克战道",
    "u:HordeCavalry": "奥特兰克战道",
    "s:BraxisHoldoutMapEventComplete": "布莱克西斯禁区",
    "u:ZergZergling": "布莱克西斯禁区",
    "u:ZergHydralisk": "布莱克西斯禁区",
    "u:ZergBaneling": "布莱克西斯禁区",
    "u:ZergGuardian": "布莱克西斯禁区",
    "u:ZergUltralisk": "布莱克西斯禁区",
    "s:VolskayaCapturePointSpawned": "沃斯卡娅铸造厂",
    "s:VolskayaCapturePointComplete": "沃斯卡娅铸造厂",
    "u:VolskayaVehicle": "沃斯卡娅铸造厂",
    "u:CursedShrineMinion": "炼狱圣坛",
    "s:Infernal Shrine Captured": "炼狱圣坛",
    "u:MercPunisherLaner": "炼狱圣坛",
    "s:Punisher Killed": "炼狱圣坛",
    "u:RavenLordTributePreview": "诅咒谷",
    "u:RavenLordTribute": "诅咒谷",
    "s:TributeCollected": "诅咒谷",
    "s:RavenCurseActivated": "诅咒谷",
    "s:SkyTempleActivated": "天空殿",
    "s:SkyTempleCaptured": "天空殿",
    "s:SkyTempleShotsFired": "天空殿",
    "u:TempleDefenderRanged": "天空殿",
    "u:DocksTreasureChest": "黑心湾",
    "u:ItemCannonball": "黑心湾",
    "s:GhostShipCaptured": "黑心湾",
    "u:Payload_Neutral_Warning": "花村寺",
    "u:Payload_Neutral": "花村寺",
    "s:WarheadJunctionNukesSpawned": "弹头枢纽站",
    "s:WarheadJunctionNukeCollected": "弹头枢纽站",
    "s:WarheadJunctionNukeDropped": "弹头枢纽站",
    "s:WarheadJunctionNukeFired": "弹头枢纽站",
    "u:WarheadDropped": "弹头枢纽站",
    "u:NukeTargetMinimapIconUnit": "弹头枢纽站",
    "s:GolemLanes": "鬼灵矿",
    "u:UnderworldBoss": "鬼灵矿",
    "u:ItemUnderworldPowerup": "鬼灵矿",
    "s:HauntedMinesGolemsSpawned": "鬼灵矿",
    "u:UnderworldSummonedBoss": "鬼灵矿",
}


def stamp(path, directory=False):
    try:
        s = path.lstat()
    except FileNotFoundError:
        return None
    if getattr(s, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT or stat.S_ISLNK(s.st_mode):
        return None
    if directory:
        return s.st_ino if stat.S_ISDIR(s.st_mode) else None
    if not stat.S_ISREG(s.st_mode) or s.st_nlink > 1:
        return None
    return (s.st_ino, s.st_size, s.st_mtime_ns)


def inventory(root):
    result = {}
    if stamp(root, True) is None:
        return result
    for d in root.iterdir():
        if SLOT.fullmatch(d.name) and stamp(d, True) is not None:
            result[d] = {n: stamp(d / n) for n in (LOBBY, TRACKER)}
    return result


def finalized(folder, files):
    """A departed player can leave a completed temp directory without EndOfGame.

    Only check file metadata. An older result from a reused slot must not count.
    """
    tracker, lobby = files[TRACKER], files[LOBBY]
    if not tracker or not lobby:
        return False
    try:
        details = stamp(folder / "replay.details")
    except OSError:
        # The game may still hold the result file exclusively.
        return False
    return bool(details and details[1] and details[2] >= tracker[2] and details[2] > lobby[2])


def read_snapshot(folder, name, before):
    if name not in (LOBBY, TRACKER) or not SLOT.fullmatch(folder.name):
        raise ValueError("非检测文件")
    limit = 8_000_000 if name == LOBBY else 32_000_000
    if not before or before[1] > limit:
        raise ValueError("大小超出检测范围")
    if not stamp(folder, True) or stamp(folder / name) != before:
        raise OSError("文件正在变化")
    with (folder / name).open("rb") as f:
        blob = f.read(limit + 1)
    if len(blob) != before[1] or stamp(folder / name) != before:
        raise OSError("文件正在变化")
    return blob


class Tracker:
    def __init__(self):
        self.events = []
        self.votes = Counter()
        self.prefix = b""
        self.tick = 0
        self.gate = False
        self.done = False
        self.cores = set()
        self.core_destroyed = False

    def feed(self, blob):
        if self.done:
            return False
        if not blob.startswith(self.prefix):
            raise ValueError("临时文件已更换")
        start, offset = self.tick, len(self.prefix)
        try:
            for row in protocol.decode_replay_tracker_events(blob[offset:]):
                if row["_bits"] % 8 or row["_bits"] <= 0:
                    raise ValueError("事件长度异常")
                row["_gameloop"] += start
                self.tick = row["_gameloop"]
                offset += row["_bits"] // 8
                self.events.append(row)
                event = row.get("m_eventName", b"")
                if event == b"GatesOpen":
                    self.gate = True
                if event.startswith(b"EndOfGame"):
                    self.done = True
                    break
                kind = row.get("_eventid")
                if (kind in (1, 6) and row.get("m_controlPlayerId") in (11, 12)
                        and row.get("m_unitTypeName") in (b"KingsCore", b"VanndarStormpike", b"DrekThar")):
                    self.cores.add((row["m_unitTagIndex"], row["m_unitTagRecycle"]))
                elif kind == 2 and self.gate and (row.get("m_unitTagIndex"), row.get("m_unitTagRecycle")) in self.cores:
                    self.core_destroyed = True
                for key, name in [("s:", event), ("u:", row.get("m_unitTypeName", b""))]:
                    if name:
                        m = SIGNALS.get(key + name.decode("ascii", "ignore"))
                        if m:
                            self.votes[m] += 1
        except TruncatedError:
            pass
        finally:
            changed = offset > len(self.prefix)
            self.prefix = blob[:offset]
        return changed

    def guess(self):
        top = self.votes.most_common(2)
        return top[0][0] if top and (len(top) == 1 or top[0][1] > top[1][1]) else ""
