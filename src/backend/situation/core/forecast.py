"""Rescore just the two threat outputs of an in-memory match. No archive input."""

import numpy as np
from . import opportunity_time as f
from .rounding import rn

NAME = "more45"
H = 45
MIX = 0.4
VIEW = {
    "eta15": "推进信号预计到达秒",
    "advSpan15": "现有人数领先预计保持秒（上限60）",
    "spare15": "到达时人数优势时间余量",
    "recover3": "对方恢复至3人预计秒",
    "recover4": "对方恢复至4人预计秒",
    "recover5": "对方恢复满员预计秒",
    "own3": "本方恢复至3人预计秒",
    "own4": "本方恢复至4人预计秒",
    "own5": "本方恢复满员预计秒",
    "teamSeconds": "未来60秒人数优势累计人秒",
    "opponentSeconds": "未来60秒人数劣势累计人秒",
    "advAtContact": "到达时预计人数差",
    "ownLate": "本方待确认复活人数",
    "defLate": "对方待确认复活人数",
    "clear3": "距对方3人防守余量（秒）",
    "clear4": "距对方4人防守余量（秒）",
    "defendersAtContact": "到达时预计守方存活人数",
}


def forward(bank, matrix):
    common = bank["common"]
    v = bank["revive"]
    loc = np.arange(len(common))
    base = matrix.ft_names()
    sel = f.subset(base)
    out = []
    additional = []
    for s in [0, 1]:
        a, b = bank["team" + str(s)], bank["team" + str(1 - s)]
        eta = f.travel(a, b, common, loc)
        more = f.add_time(a, b, common, v[:, s], v[:, 1 - s], loc, eta)
        xx = matrix.features(loc, np.full(len(loc), s, dtype="i1"))
        design = np.column_stack((xx[:, sel], f.stack(more)))
        names = [base[i] for i in sel] + list(more)
        p, q = [f.predict(NAME + "_" + head, design, names) for head in ("broad", "push")]
        score = p * (1 - MIX) + q * MIX
        out.append(np.column_stack((p, q, score)))
        additional.append(more)
    return np.stack(out, axis=-1), additional


def predict_match(bank, matrix):
    values, bank["time_extras"] = forward(bank, matrix)
    return values


def presentation(page):
    from .state import T

    more = T["time_extras"]
    old = page["keys"].index("horizon")
    page["threatModel"] = NAME
    page["threatSeconds"] = H
    page["names"][old] = "终局预测时长（秒）"
    page["keys"] += list(VIEW)
    page["names"] += list(VIEW.values())
    for s, rows in enumerate(page["games"][0]["r"]):
        for i, row in enumerate(rows):
            row[old] = H
            row.extend(rn(more[s][k][i]) for k in VIEW)
    return page
