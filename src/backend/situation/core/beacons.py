from .state import *


class Control:
    def __init__(self):
        self.start = None
        self.round = 0
        self.until = None
        self.sides = {}
        self.n = [0, 0]
        self.finished = None

    def advance(self, t):
        if self.start is None or self.finished is not None:
            return
        if t < self.until:
            raise ValueError("时钟倒退")
        if len(self.sides) == 2 and len(set(self.sides.values())) == 1:
            s = next(iter(self.sides.values()))
            if s in (0, 1):
                # Consider samples at start + 11, 23, ... strictly before the next change.
                a = (self.until - self.start) // 12
                b = (t - self.start) // 12
                if self.n[s] + b - a >= 53:
                    self.finished = self.start + (a + 53 - self.n[s]) * 12 + 5
                self.n[s] = min(53, self.n[s] + b - a)
        self.until = t

    def spawn(self, t):
        if t == self.start:
            return
        self.start = self.until = t
        self.round += 1
        self.sides = {}
        self.n = [0, 0]
        self.finished = None

    def owner(self, t, idx, team):
        self.advance(t)
        self.sides[idx] = team

    def estimate(self):
        return [min(100, x * 2) for x in self.n]
