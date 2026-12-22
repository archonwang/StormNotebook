from .state import *
from . import position as adv
from . import levels as wt

MIX = 0.3


def stage(x, r):
    # Only changes between broad objective phases; neither side nor manpower may change these coefficients.
    v = lambda k: x[:, adv.NAMES.index(k)]
    obj = v("heavy") + v("op_heavy") > 0
    contest = (r[:, 8] > 0) | (v("control") + v("op_control") > 0)
    near = r[:, 7] <= 30
    return np.select([obj, contest, near], [3, 2, 1], 0)


def rowparts(x, r, n, mean):
    d = wt.parts(x, r)
    return d, adapt(d, mean, n)


def adapt(d, mean, n):
    out = d.copy()
    forecast = np.tanh(2.8 * (mean @ np.array([0.45, 0.35, 0.20], dtype="f")))
    out[:, 2] = np.where(n > 0, (1 - MIX) * d[:, 2] + MIX * forecast, d[:, 2])
    return out
