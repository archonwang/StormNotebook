"""Display language shared by the local web app, OBS and native helpers."""
import json
import os
from pathlib import Path
import threading

import updater

BASE = Path(__file__).resolve().parent
LANGUAGES = ("zh-CN", "en")
_lock = threading.Lock()


# Keep this file outside versioned program slots and replay databases.
def preference():
    return updater.home(BASE) / "data" / "language.txt"


def language():
    try:
        value = preference().read_text(encoding="ascii").strip()
        if value in LANGUAGES:
            return value
    except (OSError, UnicodeError):
        pass
    if os.name == "nt":
        import ctypes
        if (ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3ff) != 4:
            return "en"
    return "zh-CN"


def save(value):
    if value not in LANGUAGES:
        raise ValueError("Unsupported language")
    with _lock:
        path = preference()
        path.parent.mkdir(exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(value, encoding="ascii")
        tmp.replace(path)
    return value


def translate(key, lang):
    return EN.get(key, key) if lang == "en" else key


def script():
    lang = language()
    bundle = {"language": lang, "strings": EN if lang == "en" else {}}
    return (BASE / "i18n.js").read_bytes() + b"\ninitializeLanguage(" + json.dumps(
        bundle, ensure_ascii=False, separators=(",", ":")).encode() + b");\n"


# Canonical game names stay unchanged in the replay library and model.

maps=dict(zip("Cursed Hollow|Dragon Shire|Battlefield of Eternity|Tomb of the Spider Queen|Garden of Terror|Infernal Shrines|Towers of Doom|Alterac Pass|Volskaya Foundry|Sky Temple|Braxis Holdout|Lost Cavern|Silver City|Industrial District|Braxis Outpost|Hanamura Temple|Warhead Junction|Blackheart's Bay|Haunted Mines|Sandbox (Volskaya Foundry)".split('|'),"诅咒谷 巨龙镇 永恒战场 蛛后墓 恐魔园 炼狱圣坛 末日塔 奥特兰克战道 沃斯卡娅铸造厂 天空殿 布莱克西斯禁区 失落洞窟 白银城 工业园区 布莱克西斯前哨 花村寺 弹头枢纽站 黑心湾 鬼灵矿 沙盒（沃斯卡娅铸造厂）".split()))
heroes=json.loads((BASE/'heroes.json').read_text(encoding='utf8'))
maps.update({'Sandbox (Cursed Hollow)':'沙盒（诅咒谷）','Checkpoint: Hanamura':'检查点：花村'})
EN = json.loads((BASE / 'en.json').read_text(encoding='utf8'))
EN.update({zh: en for en, zh in maps.items()})
EN.update({zh: en for en, zh in heroes.items()})
