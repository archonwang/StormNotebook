from .state import *


class TeamState:
    """Consumes team events without any roster, participant or talent identifiers."""

    def __init__(self, map_zh):
        self.doom = map_zh in ("末日塔", "Towers of Doom")
        self.lv = [1, 1]
        self.d = Counter()
        self.xp = [0] * 5
        self.prev = 0
        self.parts = {}
        self.fights = []
        self.camps = []
        self.struct = []
        self.returns = []
        self.altars = []
        self.absent = {}
        self.bells = 0
        self.six = 0

    def step(self, row):
        t, k, s, value = row
        sign = 1 - 2 * s
        d = self.d
        if k == "l":
            self.lv[s] = max(self.lv[s], value)
        elif k == "choices":
            d["choices"] += sign
        elif k == "fight":
            participation, depth = value
            d["kill"] -= sign
            d["participants"] -= sign * participation
            d["solo"] -= sign * (participation == 1)
            d["depth"] -= sign * depth
            self.fights.append((t, -sign))
        elif k == "drop":
            self.absent[(s, value)] = t
        elif k == "return":
            pair = self.absent.pop((s, value), None)
            if pair is not None and pair < t:
                self.returns.append((t, sign))
                d["returns"] += sign
                d["deadTime"] -= sign * (t - pair)
        elif k == "globe":
            d["globe"] += sign
        elif k == "xp":
            self.parts.setdefault(t, {})[s] = value
            if len(self.parts[t]) == 2:
                data = self.parts.pop(t)
                self.prev = sum(self.xp)
                self.xp = [a - b for a, b in zip(data[0], data[1])]
        elif k == "campType":
            d["camps"] += sign
            self.camps.append((t, sign))
            if value in ("Boss Camp", "Siege Camp", "Bruiser Camp"):
                d[value] += sign
        elif k in ("melee", "ranged", "mage", "orbs", "regen", "sapper"):
            d[k] += sign * value
            if value > 0:
                d[k + "Born"] += sign
        elif k in ("fort2", "fort3", "tower", "well"):
            self.struct.append((t, -sign))
            d[k] -= sign
        elif self.doom:
            if k == "altar":
                self.altars.append((t, sign))
                d["altar"] += sign
                d["power"] += sign * value
                if 0 <= value <= 6:
                    self.bells = sign * (value - 3)
            elif k == "town":
                d["flip"] += sign
                self.bells = max(-3, min(3, self.bells + sign))
                if value in (1, 2, 3):
                    d["lane" + str(value)] += sign
                if sign == -self.six:
                    self.six = 0
            elif k == "six":
                d["sixCount"] += sign
                self.six = sign
            elif k == "upgrade":
                d[k] += sign

    def features(self, now):
        d = self.d
        lv = self.lv[0] - self.lv[1]
        te = tier(self.lv[0]) - tier(self.lv[1])
        ph = max(-1, min(1, (now - 660) / 600))
        fight = recent(self.fights, now, 30)
        alive = elapsed = 0.0
        for (s, tag), start in self.absent.items():
            if now - start <= 95:
                alive -= 1 - 2 * s
                elapsed -= (1 - 2 * s) * (now - start)
        xp = sum(self.xp) / 2500
        f = dict(
            level=lv,
            tier=te,
            phaseLevel=ph * lv,
            phaseTier=ph * te,
            kill=d["kill"] / 5,
            phaseKill=ph * d["kill"] / 5,
            fight=fight,
            phaseFight=fight * ph,
            man=alive,
            phaseMan=ph * alive,
            downElapsed=elapsed / 40,
            returns=d["returns"] / 6,
            deadTime=d["deadTime"] / 180,
            recentRevive=recent(self.returns, now, 25),
            depth=d["depth"] / 3,
            participants=d["participants"] / 15,
            solo=d["solo"] / 4,
            globe=d["globe"] / 30,
            choices=d["choices"] / 5,
            xp=xp,
            phaseXP=xp * ph,
            xpGain=xp - self.prev / 2500,
            fort=d["fort2"],
            keep=d["fort3"],
            well=d["well"] / 2,
            tower=d["tower"] / 3,
            buildings=recent(self.struct, now, 55),
            camp=d["camps"] / 3,
            phaseCamp=ph * d["camps"] / 3,
            campNow=recent(self.camps, now, 60),
            boss=d["Boss Camp"],
            siege=d["Siege Camp"] / 3,
            bruiser=d["Bruiser Camp"] / 3,
        )
        for k, v in zip(("minionXP", "creepXP", "structureXP", "takedownXP", "passiveXP"), self.xp):
            f[k] = v / 2000
        for k, fac in zip(("melee", "ranged", "mage", "orbs", "regen", "sapper"), (6, 6, 3, 10, 4, 3)):
            f[k] = d[k] / fac
            if k in ("orbs", "regen", "sapper"):
                f[k + "Total"] = d[k + "Born"] / (fac * 8)
        f.update(
            bells=self.bells,
            phaseBells=ph * self.bells,
            six=self.six,
            sixCount=d["sixCount"],
            altar=d["altar"] / 3,
            altarPower=d["power"] / 9,
            altarNow=recent(self.altars, now, 55),
            flip=d["flip"] / 3,
            upgrades=d["upgrade"] / 3,
        )
        for j in (1, 2, 3):
            f["lane" + str(j)] = d["lane" + str(j)]
        for k in ("level", "kill", "xp", "fight", "man", "fort", "keep", "tower", "camp", "buildings"):
            f["doom_" + k] = f[k] if self.doom else 0.0
        return f


def recent(values, now, tau):
    return sum(n * math.exp((t - now) / tau) for t, n in values if 0 <= now - t <= tau * 5)


def tier(n):
    return sum(n >= a for a in (4, 7, 10, 13, 16, 20))
