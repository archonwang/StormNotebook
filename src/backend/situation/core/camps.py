from .state import *
from .columns import col


def design(x, r, c, ix, types):
    field = lambda key: col(x, key)[ix]
    side = c[:, 2]
    control = c[:, 3]
    front = c[:, 4]
    boss = (types == 2).astype("f")
    lv = field("lvDiff") * 0.5
    tier = field("tierDiff")
    man = field("alive") - field("enemyAlive")
    soon = r[ix, 15] - r[ix, 24]
    free = r[ix, 19] - r[ix, 28]
    burden = r[ix, 27] - r[ix, 18]
    level = np.minimum(field("topLevel") / 20, 1.1)
    mech = field("mechanism")
    # Side classifier has no intercept. All directional columns change sign together.
    generic = np.column_stack(
        [man, soon, free, lv, tier, mech, burden, boss * free, boss * lv, level * man]
    )
    D = np.column_stack(
        [
            generic,
            side,
            side * level,
            side * boss,
            side * abs(man),
            front,
            control,
            control * level,
            boss * control,
            front * level,
            control * abs(man),
        ]
    )
    # No-capture classifier has team-invariant context.
    E = np.column_stack(
        [
            np.ones(len(ix), "f"),
            level,
            level**2,
            abs(man),
            abs(soon),
            abs(lv),
            abs(front),
            abs(control),
            abs(side),
            boss,
            (types == 1).astype("f"),
            r[ix, 8],
            abs(mech),
            abs(field("lane")),
            r[ix, 1] / 5,
            boss * level,
            side * front,
            side * control,
        ]
    )
    return D.astype("f"), E.astype("f")
