from .state import *
from .gridops import base
from .gridops import diff
from .maps import pick

BAY = "黑心湾"
CURSE = "诅咒谷"
DRAGON = "巨龙镇"
IMM = "永恒战场"
TOWERS = "末日塔"
WAR = "弹头枢纽站"


def signals():
    f = data("f").copy()
    e = data("state")
    phase = e[:, 11].astype(int)
    four = np.isin(grid.which, [pick(m) for m in [DRAGON, CURSE, IMM, BAY]])
    phase[~four] = np.where(phase[~four] == 2, 3, np.where(phase[~four] == 1, 2, 0))
    # A control contest alone cannot grant one side an advantage purely through headcount.
    f[:, 14] = 0
    # No recent-objective feature. Actual stock, progress, remaining effect, pressure and support are current fields.
    f[:, 4] = 0
    war = grid.which == pick(WAR)
    f[war, 3] = diff(e[war, 3:5]) * 0.55
    # Nuclear stock has no intrinsic time discount. Use marked flights for proximity only.
    # Old cross-terms were built using exponentially discounted inventories.
    f[war, 9] = 0.5 * diff(e[war, 7:9])
    f[war, 10:14] = 0.0
    tower = grid.which == pick(TOWERS)
    phase[tower & (e[:, 12] != 0) & (phase == 0)] = 2
    # Mech at the gate is a stronger signal, but a previous objective never persists after all signals vanish.
    signal = np.clip(f, -2.0, 2.0)
    condense = np.abs(signal[:, :14]).sum(1) == 0
    signal[condense] = 0.0
    context = (base("phase") * 4 + phase).astype("i")
    assert context.min() >= 0 and context.max() < 16
    return signal, context
