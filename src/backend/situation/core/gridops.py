from .state import *
from .columns import col


def zeros(*args):
    return np.zeros(args, "f")


def cuts(j):
    return slice(grid.I[j], grid.I[j + 1])


def base(s):
    return col(loadx(), s)


def diff(z):
    return z[:, 0] - z[:, 1]


def group(s):
    return np.stack([base(s), base("op_" + s)], axis=1)


def readX():
    return loadx()


def shifted(v, lag):
    # lag in five-second grid steps. Never bridge two matches.
    ix = np.maximum(np.arange(len(v)) - lag, grid.I[grid.ids])
    return v[ix]
