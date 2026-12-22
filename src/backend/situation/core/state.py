"""State for a single match. The service serializes all calls into this engine."""

from pathlib import Path
from collections import defaultdict, Counter
from functools import lru_cache
from bisect import bisect_right
from math import tanh, exp, hypot
from types import SimpleNamespace
import json, math, time, warnings
import numpy as np

MODEL = Path(__file__).parents[1] / "model"
config = json.loads((MODEL / "rules.json").read_text(encoding="utf8"))
MAPS = config["maps"]
GAMES = []
grid = SimpleNamespace()
T, W, L, U, F = {}, {}, {}, {}, {}
SEL, END0, END1, END2 = [0], 0, 0, 1
array, arr, load9, data, fetch = (d.__getitem__ for d in (T, W, L, U, F))
save10, put11 = T.__setitem__, W.__setitem__
read10 = jload = config.__getitem__


def loadx():
    return T["x"]


def statkey(j):
    return GAMES[j]["map"]


def stream(j):
    return grid.record["stream"]


def subset(j):
    return grid.record["geometry"]


def core(*args):
    return grid.record["cores"]


def unit_data(j):
    units = config["units"].get(statkey(j), ())
    return [(t, u, x, y) for t, u, x, y, b in grid.record["extra"] if u in units]


def dump(name, value):
    if name != "fields" or value != config["fields"]:
        raise ValueError("模型字段与程序版本不匹配")


def expit(x):
    return 1 / (1 + np.exp(-np.clip(x, -700, 700)))


def softmax(x, axis):
    z = np.exp(x - np.max(x, axis=axis, keepdims=True))
    return z / z.sum(axis=axis, keepdims=True)
