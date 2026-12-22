from .state import *
from . import forecast
from .predict import model
from copy import deepcopy
from . import position as adv
from .gridops import base
from . import defences as board6
from . import camps as camps6
from .columns import col
from .gridops import cuts
from .details import detail
from . import performance as effort11
from . import geometry as eg
from .recent import events
from . import features as features10
from .scores import frame10
from . import guards as guards6
from . import journal as journal
from .maps import keymat
from . import lanes as lanes
from . import ledger as ledger11
from . import lifetime as lives
from . import matrix as model10
from .tracker import parse
from .recent import past
from . import timers as patch_rules
from .maps import pick
from . import recent as prep9
from . import pricing as price11
from . import stages as prior
from . import resources as res
from .rounding import rn
from .weights import runmodel
from . import objectives as signals8
from . import balance as situation11
from . import spawns as timers
from .values import vals
from . import opportunities as windows11
from .gridops import zeros

cases = GAMES
models = {k: model(k) for k in ("create", "convert")}
known = config["units"]


def case_name(j):
    return "局势 · " + GAMES[j]["map"]


source = stream
name10 = case_name
ALT = "奥特兰克战道"
BRAX = "布莱克西斯禁区"
CART = "花村寺"
ELIG = set(
    [
        "天空殿",
        "奥特兰克战道",
        "布莱克西斯禁区",
        "弹头枢纽站",
        "恐魔园",
        "永恒战场",
        "沃斯卡娅铸造厂",
        "炼狱圣坛",
        "花村寺",
        "蛛后墓",
        "鬼灵矿",
    ]
)
ENDREASONS = [
    "满60秒",
    "机制归属",
    "机制结束",
    "交战减员",
    "复活或人数恢复",
    "首领取得",
    "首领退场",
    "开始争夺",
    "控制结束",
    "核弹发射",
    "争夺续段",
    "团战期限",
    "终局截断",
]
FNS = [
    "当前控制",
    "进度差",
    "持续控制",
    "存量",
    "近期存量",
    "强度记录",
    "跳虫毒爆",
    "刺蛇守护",
    "雷兽",
    "接近防线",
    "核心附近",
    "破路机会",
    "守方减员",
    "进攻支援",
    "中立目标与人数差",
    "推进首领配合",
]
GARDEN = "恐魔园"
IMM = "永恒战场"
KINDS = set(["cat", "mage", "melee", "ranged"])
MATRIX = np.array(
    [
        [0.0, 0.0, 0.0, 1.0, 0.0],
        [0.0, 1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0, 0.0],
        [0.0, 0.0, 1.0, 0.0, 0.0],
        [0.0, 0.0, 1.0, 0.0, 0.0],
        [0.0, 0.0, 0.0, 0.0, 1.0],
    ],
    dtype="float64",
)
MEETING = [
    "常规观察",
    "机制争夺",
    "机制推进",
    "团战窗口",
    "首领推进",
    "神殿控制",
    "核弹持有",
    "钟楼争夺",
    "贡品争夺",
]
MNAME = [
    "神殿射击",
    "骑兵出场",
    "龙骑士激活",
    "虫群结算",
    "核弹发射",
    "恐魔出场",
    "祭坛打击",
    "赢得不朽者",
    "获得机甲",
    "赢得圣坛",
    "推车交付",
    "织网者出场",
    "取得贡品",
    "魔像结算",
    "幽灵船炮击",
]
NEW = ["巨龙镇", "诅咒谷", "黑心湾"]
TAU = np.array([20.0, 45.0, 45.0, 45.0, 45.0, 45.0, 48.0], dtype="float64")
TOWERS = "末日塔"
TYPE = [
    "击杀",
    "防御塔",
    "外堡",
    "内堡",
    "普通营地",
    "首领",
    "地图机制",
    "复活",
    "比赛结束",
    "拾取核弹",
    "核弹掉落",
    "种子",
    "祭坛打击",
    "发射核弹",
    "钟楼易主",
    "诅咒触发",
    "首领打击",
]
V0 = np.array([0.28, 0.15, 0.8, 1.25, 0.13, 0.35, 0.65], dtype="float64")
defenders = set(
    ["TerranArchangelDefender", "TerranGoliathDefender", "TerranHellbatDefender", "TerranRavenDefender"]
)


def evaluate(rows, m, version):
    global received, N, I, tt, mp0, ids, which
    if m not in MAPS:
        return None
    received = parse(rows, m, known.get(m, ()), defenders)
    if not received:
        return None
    if len(cores()) != 2:
        return None
    duration = ds(0)["end"]
    if duration > 10800:
        raise ValueError("clock")
    cases[:] = [dict(map=m, duration=duration, build=version or 0, i=0)]
    tt = np.arange(0, duration, 5).astype("i")
    N = len(tt)
    I = np.array([0, N])
    mp0 = np.array([pick(m)])
    ids = np.zeros(N, "i")
    which = mp0[ids]
    for bank0 in [W, T, U, F, L]:
        bank0.clear()
    grid.record = received
    grid.N, grid.I, grid.tt, grid.mp0, grid.ids, grid.which = N, I, tt, mp0, ids, which
    model10.inputs.cache_clear()
    windows11.fixed.cache_clear()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        process()
    return dataset()


def process():
    inputs()
    go()
    signals, context = situation11.signals()
    W.update(signals=signals, context=context, obj=np.empty((N, 11), "f"))
    T["obj"] = np.empty((N, 11), "f")
    for j, g in enumerate(cases):
        m = g["map"]
        sl = slice(*I[j : j + 2])
        p = np.asarray(read10("objective")[m]["p"])
        age = np.minimum(L["age"][sl].transpose(1, 2, 0).astype("d") / TAU[None, :, None], 80.0)

        def diffage(x):
            return x[0] - x[1]

        effect = diffage(np.exp(-age * np.exp(-p[7:14])[None, :, None])) * (1 + p[:7, None]) - diffage(
            np.exp(-age)
        )
        delta = (MATRIX.T @ (effect * V0[:, None])).T
        q = L["q"][sl].astype("d")
        z = q + (1 - abs(q)) * (delta / (1 + abs(delta)))
        w = softmax(np.log(L["w"][sl]) + (keymat() @ p[14:].reshape(8, 5))[U["context"][sl]], axis=1)
        T["obj"][sl] = np.column_stack(((z * w).sum(1), z, w))
        pars = np.array(jload("mechanism")[m]["p"])
        z[:, :4] = T["obj"][sl, 1:5]
        z[:, 4] = np.tanh(signals[sl].astype("d") @ pars[:16])
        w = softmax(keymat() @ pars[16:].reshape(8, 5), axis=1)[context[sl]]
        W["obj"][sl] = np.column_stack(((z * w).sum(1), z, w))
    assert np.isfinite(W["obj"]).all() and np.all(W["obj"][~np.any(signals, axis=1), 5] == 0)
    features10.make()
    threat = forecast.predict_match(T, model10)
    T["broad"], T["push"], T["danger"] = threat[:, 0], threat[:, 1], threat[:, 2]
    windows11.compute()
    inputs0, scale, _, _, _, _, account = price11.prepare()
    values = np.zeros(len(account))
    for val, w in zip(inputs0, jload("prices")["coefficients"]):
        values += val * w
    W.update(value=values * scale, axis=account)
    y = W["revenue"] = effort11.raw().astype("d", copy=False)
    a, b, k, r = W["windows"].T
    allX = effort11.make_input(np.arange(len(a)))
    ps = np.empty_like(y)
    for u, name in enumerate(("create", "convert")):
        model = models[name]
        assert model.feature_name() == effort11.cols()
        ps[:, :, u] = model.predict(allX, num_threads=2).reshape(-1, 2)
    cat = k * 4 + base("phase")[a].astype(int)
    delta = np.asarray(jload("calibration")["offset"])[cat, None, :]
    W["expected"] = np.maximum(0, np.maximum(ps, 0) + delta)
    effort11.calc(y, W["expected"])


def go():
    allhits = zeros(N, 2, 8)
    # Last observed active death times and the level at the death. No real return time in the features.
    dead = zeros(N, 2, 5, 2)
    tower = zeros(N, 2, 4)
    for j, g in enumerate(GAMES):
        sl = cuts(j)
        sec = tt[sl]
        m = g["map"]
        d = source(j)
        seq = d["seq"]
        r = events(m, seq)
        assert np.array_equal(past(r, sec), load9("age")[sl])
        for t, k, s in r:
            if s == 0:
                continue
            idx = int(np.ceil(t / 5))
            if idx < len(sec):
                allhits[I[j] + idx, int(s < 0), k] += 1
        hp = [{}, {}]
        lev = [base("lv")[sl], base("op_lv")[sl]]
        stream = [
            u
            for u in seq
            if u[1] in ("drop", "return") or m == TOWERS and u[1] in ("stat", "campType", "gone", "pos")
        ]
        at = 0
        chip = [0, 0]
        sappers = [-1e5, -1e5]
        six = [None, None]
        calls = [-1e5, -1e5]
        bell = 0
        for i, T in enumerate(sec):
            while at < len(stream) and stream[at][0] <= T:
                t, k, s, v = stream[at]
                at += 1
                if t < 0:
                    continue
                if k == "drop" and s in (0, 1):
                    hp[s].setdefault(v, (t, int(lev[s][int(t // 5)])))
                if k == "return" and s in (0, 1):
                    if v in hp[s]:
                        hp[s].pop(v)
                if m != TOWERS:
                    continue
                if k == "campType" and v == "Boss Camp" and s in (0, 1):
                    chip[s] += 4
                    calls[s] = t
                if k == "pos":
                    for u, b, x, y in v:
                        if (
                            u == "MercGoblinSapperLaner"
                            and b in (0, 1)
                            and x > 0
                            and y > 0
                            and (1 - 2 * b) * (x - 124) > 42
                        ):
                            sappers[b] = t
                if k == "stat":
                    if s == "Altar Captured" and v["Firing Team"] in (1, 2):
                        b = int(v["Firing Team"] - 1)
                        chip[b] += int(v["Towns Owned"]) + 1
                        calls[b] = t
                        bell = (1 - 2 * b) * (int(v["Towns Owned"]) - 3)
                    if s == "Town Captured" and v["New Owner"] in (11, 12):
                        bell = max(-3, min(3, bell + (1 if v["New Owner"] == 11 else -1)))
                    for b in range(2):
                        if bell * (1 - 2 * b) == 3:
                            if six[b] is None:
                                six[b] = t
                        else:
                            six[b] = None
            for b in (0, 1):
                for h, (a, l) in enumerate(sorted(hp[b].values(), reverse=True)[:5]):
                    if T - a <= 95:
                        dead[I[j] + i, b, h] = [T - a, max(1, l)]
                if m == TOWERS:
                    tower[I[j] + i, b] = [
                        chip[b],
                        float(T - calls[b] <= 12),
                        float(T - sappers[b] <= 13),
                        T - six[b] if six[b] != None else 0.0,
                    ]
    table = np.array(read10("revive")["median"])

    def pred(batch):
        age = batch[:, :, :, 0]
        level = batch[:, :, :, 1].astype("i")
        return np.where(level > 0, np.maximum(0, table[np.minimum(35, level)] - age), 0)

    revive = pred(dead)
    save10("revive", np.sort(revive, axis=2)[:, :, ::-1].astype("f"))
    save10("tower", tower)
    save10("hits", allhits[:, :, :7])


def inputs():
    prepare()
    front = np.array(config["front"]).astype("f")
    riskcoef = np.array(config["risk"]["coefficients"])
    camp = config["campfit"]
    alternative = config["support"]
    trained = config["models"]
    boardlog = []
    allrows = []
    led = []
    for j, g in enumerate(cases):
        n = I[j + 1] - I[j]
        sec = tt[I[j] : I[j + 1]]
        m = g["map"]
        d = ds(j)
        x = walk(j, sec)
        ent, _ = journal.extract(j)
        boardlog.append(ent)
        f, e = signals8.one(j, sec, x, d)
        v = prep9.votes(m, x, f, e)
        age = prep9.past(prep9.events(m, d["seq"]), sec)
        r = res.enrich(x, res.project(j, sec)[0])
        lev = col(x, "phase").astype(int)
        shape = np.zeros((n, 2, 4), "f")
        availability = np.zeros(n, "f")
        nlanes = 0
        mean = np.zeros((n, 3), "f")
        line = None
        if m in ELIG:
            pack = clean(j)
            laneset = lanes.design(m, pack, sec)[0]
            nlanes = laneset.shape[1]
            mean = (laneset @ front).clip(-1, 1).mean(1)
            line = laneset[:, :, 0]
        q = prior.rowparts(x, r, np.full(n, nlanes), mean)[1]
        xx = x
        rr = r
        if m == IMM:
            xx = x.copy()
            for name in (
                "heavy",
                "op_heavy",
                "obj",
                "op_obj",
                "innerObj",
                "op_innerObj",
                "objNear",
                "op_objNear",
            ):
                xx[:, adv.NAMES.index(name)] = 0
            rr = res.enrich(xx, res.project(j, sec, lock=[])[0])
            xx[:, adv.NAMES.index("mechanism")] = 0
        elif m == TOWERS:
            xx = x.copy()
            xx[:, adv.NAMES.index("mechanism")] = 0
        stage = prior.stage(xx, rr)
        if m in NEW + [IMM]:
            stage = e[:, 11].astype(int)
        if m == BRAX:
            stage = np.where(e[:, 11] == 2, 3, np.where(e[:, 11] == 1, 2, 0))
        if m == CART:
            stage[e[:, 11] == 2] = 3
        c = 4 * lev + stage
        if m in eg.audit:
            sup = supplement() if m in guards6.NEED else None
            shape, sites = board6.game(j, sec, ent, res.logs[j], res.locks[j], sup)
            for _, _, _, sub, *_ in sites:
                availability[sub] += 1
            if m in ELIG:
                risk = expit(shape @ riskcoef[:4] + riskcoef[4:8][lev, None]).astype("f")
                depth = shape @ np.array([0.20, 0.38, 0.25, 0.17], "f")
                q[:, 1] = (
                    0.40 * col(x, "building")
                    + 0.38 * np.tanh(2 * (depth[:, 0] - depth[:, 1]))
                    + 0.22 * np.tanh(3 * (risk[:, 1] - risk[:, 0]))
                )
            if m == IMM:
                sites = board6.game(j, sec, ent, res.logs[j], [])[1]
            mass = np.zeros(n)
            margin = np.zeros(n)
            for k, side, l, sub, ctrl, _ in sites:
                key = pick(m) * 12 + k
                inputs = np.column_stack(
                    (
                        sub,
                        np.full(len(sub), k),
                        np.full(len(sub), side),
                        ctrl,
                        line[sub, l] if line is not None else np.zeros(len(sub)),
                        np.zeros(len(sub)),
                    )
                ).astype("f")
                dd, ff = camps6.design(xx, rr, inputs, sub, np.full(len(sub), camp["types"][key]))
                t1, t2 = (
                    (alternative["take"], alternative["side"]) if m in (IMM, TOWERS) else camp["coeff"][:2]
                )
                prob = expit(ff @ t1) * camp["values"][key]
                mass[sub] += prob
                margin[sub] += prob * (2 * expit(dd @ t2) - 1)
            intensity = 0.35 * (1 - np.exp(-mass / 0.55))
            q[:, 3] = (1 - intensity) * rr[:, 0] + intensity * np.tanh(
                1.25 * margin / np.sqrt(1 + 0.5 * mass)
            )
        p = np.array(trained[m]["按图新机制"]["beta"])
        _, q[:, 4], weights = runmodel(p, True, q, f, c)
        allrows.append((x, shape, availability, q, f, e, v, age, c, weights))
        led.extend([(j, *row) for row in ledger11.game(j, d, ent)])
    T["x"], F["board"], avail, L["q"], U["f"], U["state"], L["votes"], L["age"], U["context"], L["w"] = map(
        np.concatenate, zip(*allrows)
    )
    F["resources"] = np.column_stack([avail] * 3)
    W["ledger"] = np.array([r for r in led if r[1] > 0], "d").reshape(-1, 7)


def clean(j):
    g = GAMES[j]
    m = g["map"]
    a = ds(j)
    d = received["geometry"]
    gate = a["gate"]
    end = a["end"]
    assert a["hash"] == d["r"]["digest"] and gate == d["r"]["gate"] and g["duration"] == end
    geo = eg.layout(d, cores())
    n = len(geo[0])
    assert n in (2, 3) and len(geo[1]) == n
    assert [r[0] for r in geo[0]] == [r[0] for r in geo[1]]
    byid = {}
    for s, v in enumerate(geo):
        for i, r in enumerate(v):
            for kind, idx in enumerate(r[1:3]):
                byid[idx] = (1 - s, i, kind)
    loss = sorted(
        ((t - gate) / 16, *byid[int(v["TownID"])])
        for t, k, v in d["events"]
        if k == "TownStructureDeath" and 0 <= (t - gate) / 16 < end
    )
    waves = []
    cats = []
    pos = []
    for t, k, s, v in a["seq"]:
        if t < 0 or t >= end:
            continue
        if k == "melee" and v == 1 and s == 0 and (not waves or t - waves[-1] > 10):
            waves.append(t)
        elif k == "cat" and v == 1:
            cats.append((t, s))
        elif k == "pos":
            marks = [(u, b, x, y) for u, b, x, y in v if u in KINDS and x and y and b in (0, 1)]
            pos.append((t, marks))
    if m == ALT:
        cats = [
            (t, b - 11)
            for t, u, x, y, b in received["extra"]
            if u == "ReaverMinion" and t >= 0 and b in (11, 12)
        ]
    return geo, loss, waves, cats, pos


def cores(*_):
    return received["cores"]


def ds(j):
    return received["stream"]


def supplement():
    units = [(t, u, x, y) for t, u, x, y, b in received["extra"] if t >= 0 and u in defenders]
    lock = []
    active = set()
    if statkey(0) == BRAX:
        for t, k, s, v in ds(0)["seq"]:
            if k in ("born", "gone") and v[0].startswith("Zerg"):
                old = bool(active)
                if k == "born":
                    active.add(v[1])
                else:
                    active.discard(v[1])
                if old != bool(active):
                    lock.append((t, int(bool(active))))
    return units, lock


def walk(j, sec):
    d = ds(j)
    g = cases[j]
    m = g["map"]
    seq = d["seq"]
    z = None
    if m in eg.audit:
        z = eg.Extra(g, geo(j), cores())
        lost = [
            ((t - d["gate"]) / 16, "loss", None, int(v["TownID"]))
            for t, k, v in geo(j)["events"]
            if k == "TownStructureDeath"
        ]
        seq = sorted(seq + lost, key=lambda v: v[0])
    return adv.walk(j, None, sec, source=(m, z, d["gate"], seq))[0]


def geo(j):
    return received["geometry"]


def prepare():
    res.versions = []
    res.ends = []
    res.locks = []
    res.logs = []
    res.updates = []
    for j, g in enumerate(cases):
        d = ds(j)
        m = g["map"]
        v = g["build"]
        res.versions.append([int(v >= 95213), int(v >= 96846), int(v >= 96846)])
        target = {GARDEN: "Seed", CART: "Payload_Neutral", ALT: "AVMinimapIcon"}.get(m)
        close = []
        if target:
            close = sorted(set(t for t, k, s, u in d["seq"] if k == "gone" and u[0] == target))
        if m == IMM:
            close = [t for t, k, s, u in d["seq"] if k == "stat" and s == "Immortal Defeated"]
        res.ends.append(close)
        res.locks.append(patch_rules.blocks(j))
        res.logs.append(timers.log_game(j))
        res.updates.append(lives.histories(j)[1])


def dataset():
    pages = deepcopy(config["display"])
    pages["games"] = []
    for j, g in enumerate(cases):
        lo, hi = I[j : j + 2]
        sl = slice(lo, hi)
        prev = np.c_[T["obj"][sl, :6] * 100, np.full((hi - lo, 2), np.nan), T["danger"][sl] * 100]
        pages["games"].append(
            dict(
                key=case_name(j),
                map=g["map"],
                win=received["winner"],
                mode="局中数据",
                end=g["duration"],
                f=[frame10(row) for row in prev],
                r=[vals(T["team" + str(s)][sl]) for s in range(2)],
                shared=vals(T["common"][sl, :5]),
                p=vals(100 * np.column_stack([T[k][sl] for k in ["broad", "push", "danger"]])),
                ended=received["ended"],
            )
        )

    pages.update(reason=MEETING, account=["争夺", "兑现"])
    pages.pop("scales", None)
    fields = pages["keys"]
    pages["names"][fields.index("power")] = "本方机制存量净优势"
    newkeys = ["activeAge", "returnBudget", "opportunityType"] + [
        "objective_" + str(i) for i in range(len(FNS)) if i not in (4, 14)
    ]
    pages["keys"] = fields + newkeys
    pages["names"] += ["机制在场秒数", "预计复活超过15秒人数", "机会类别编号"] + [
        "机制对比 · " + s for i, s in enumerate(FNS) if i not in (4, 14)
    ]
    obj = arr("obj")
    sig = arr("signals")
    grade = arr("grade")
    ev = arr("ledger")
    array_danger = array("danger")
    owner = arr("owner")
    value = arr("value")
    axis = arr("axis")
    rev = arr("revenue")
    est = arr("expected")
    paid = arr("elog")
    components = arr("components")
    contrast = arr("contrast")
    a, b, kind, reason = arr("windows").T
    phase = arr("context") % 4
    records = {}
    rows = [
        ["录像", "游戏秒", "时间", "队伍", "事件", "说明", "归类", "单次收益", "分段起点", "整段结算状态"]
    ]
    state = data("state")
    rv = array("revive")
    for g, j in zip(pages["games"], SEL, strict=True):
        key = name10(j)
        assert g["key"] == key
        m = statkey(j)
        assert m == g["map"]
        lo, hi = I[j : j + 2]
        sl = slice(lo, hi)
        labels = TYPE.copy()
        labels[6] = MNAME[pick(m)]
        windows = np.flatnonzero(ids[a] == j)
        logs = []
        events = []
        frames = []
        for k in windows:
            i = int(a[k] - lo)
            z = int(b[k] - lo)
            done = bool(reason[k] != 12)
            t = 5 * i
            end = 5 * z if done else g["end"]
            entry = dict(
                idx=i,
                stop=z,
                reason=int(kind[k]),
                why=ENDREASONS[reason[k]] if done or received["ended"] else "观察中",
                done=done,
                est=est[k].sum(1).tolist(),
                gain=rev[k].sum(1).tolist() if done else None,
                grade=frame10(paid[k]),
                expected=est[k].tolist(),
                actual=rev[k].tolist() if done else None,
                defence=contrast[k, :, 2].tolist() if done else None,
                parts=[frame10(x) for x in components[k]],
            )
            logs.append(entry)
        for k in np.flatnonzero(ev[:, 0] == j):
            _, t, s, c, d, v, w = ev[k]
            d = int(d)
            s = int(s)
            u = int(axis[k])
            q = owner[k]
            extra = detail(m, d, v, w)
            events.append([float(t), s, d, float(value[k]), u, extra])
        if received["winner"] != None:
            events.append([g["end"], g["win"], 8, 0.0, -1, ""])
        for w in logs:
            if w["done"]:
                for s in [0, 1]:
                    for u in (0, 1):
                        assert (
                            abs(
                                sum(
                                    z[3]
                                    for z in events
                                    if w["idx"] * 5 < z[0] <= w["stop"] * 5 and z[1] == s and z[4] == u
                                )
                                - w["actual"][s][u]
                            )
                            < 1e-7
                        )
        for i, x in enumerate(g["f"]):
            k = i + lo
            frame = frame10(obj[k, :6] * 100) + frame10(grade[k]) + x[8:]
            frames.append(frame)
            g["shared"][i][3] = int(phase[k])
            u = np.searchsorted(a, k, "right") - 1
            for s in (0, 1):
                sg = 1 - 2 * s
                rr = g["r"][s][i]
                for col in (0, 5):
                    rr[fields.index("dimension" + str(col))] = rn(sg * obj[k, col])
                rr[fields.index("power")] = rn(max(0, sg * sig[k, 3]))
                rr[fields.index("trendpower")] = rn(sg * (sig[k, 3] - sig[max(lo, k - 4), 3]))
                age = state[k, 5 + s] if state[k, 3 + s] > 0 and phase[k] == 3 else 0
                rr.extend(
                    [rn(age), int((rv[k, s] > 15).sum()), int(kind[u])]
                    + [rn(sg * v) for n, v in enumerate(sig[k]) if n not in (4, 14)]
                )
                assert len(rr) == len(pages["names"]) == len(pages["keys"])
            assert frame[8:] == frame10(array_danger[k - I[END0]] * 100)
        records[key] = frames
        g.update(f=frames, w=vals(obj[sl, 6:] * 100), ev=events, labels=labels, logs=logs)

    return forecast.presentation(pages)
