from .state import *


def frame10(v):
    return [int(np.rint(q)) if np.isfinite(q) else None for q in v]
