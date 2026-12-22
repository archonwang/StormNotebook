from .state import *
from . import position as adv


def col(a, s):
    return a[:, adv.NAMES.index(s)]
