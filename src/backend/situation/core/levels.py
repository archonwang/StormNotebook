from .state import *


def parts(x, r):
    return np.column_stack((x[:, :3], r[:, 0], x[:, 4]))
