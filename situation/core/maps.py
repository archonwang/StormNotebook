from .state import *

EX = "鬼灵矿独立"
MINE = "鬼灵矿"


def pick(m):
    return MAPS.index(MINE if m == EX else m)


def sign(b):
    return 1 if b == 0 else -1 if b == 1 else 0


def keymat():
    return np.c_[np.ones(16), np.repeat(np.eye(4), 4, 0), np.tile(np.eye(4), (4, 1))[:, 1:]]
