from .state import *

BAY = "黑心湾"
BRAX = "布莱克西斯禁区"
CURSE = "诅咒谷"
IMM = "永恒战场"
MINE = "鬼灵矿"
SHRINE = "炼狱圣坛"
SKY = "天空殿"
SPIDER = "蛛后墓"
VOL = "沃斯卡娅铸造厂"


def detail(m, d, v, w):
    if d == 16 or d == 12:
        return f"{v:g} 发"
    if d == 11:
        return f"第 {v:g} 颗"
    if d == 4:
        return {1: "己方野区", -1: "对方野区", 0: "中立或位置未知"}[v]
    if d != 6:
        return ""
    if m == VOL:
        return f"对手进度 {v:g}%"
    if m == SHRINE:
        return f"{v:g} 比 {w:g}"
    if m == BRAX:
        return f"充能 {v:g}%"
    if m == MINE:
        return f"{v:g} 颗骷髅"
    if m == IMM:
        return f"强度 {v * 100:.1f}%"
    if m == CURSE:
        return f"第 {v:g} 个"
    if m == SKY:
        return f"伤害 {v:g}"
    if m == BAY:
        return f"交付 {v:g} 枚"
    if m == SPIDER:
        return f"交付 {v:g} 颗"
    return ""
