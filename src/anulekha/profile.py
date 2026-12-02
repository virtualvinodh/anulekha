"""
A script's writing habits, as the ranking uses them (thesis §3.2.2: the cost weights and the
direction heuristics are per script).

    Profile(weights=(length, turning, direction), horizontal="ltr" | "rtl",
            vertical="ttb" | "btt", top_n, close, step_budget, lift, max_lifts)

- weights: eq. 3.3, w1 * extra travel + w2 * turning + w3 * direction (they sum to 1).
- horizontal / vertical: the direction cost is half where the path starts (the far corner from
  the preferred start is worst) and half the share of its movement against these directions.
  Hints (a point to start near) replace the start half.
- lift: what a pen lift costs (in the cost's own units, 0 to 1), or None: the pen never lifts by
  choice, the walk goes back over a line instead (as before). With a cost, a piece may be written in
  up to max_lifts + 1 strokes where that is cheaper than going back over a line: a crossbar of t, the
  stem of a Tamil a. The pen's way through the air counts AIR of its length as extra travel.
- top_n: guesses kept per glyph; close: a runner-up this close in cost is flagged "close call";
  step_budget: search steps per connected piece (very complex glyphs stop there).

INDIC is the thesis's preset for Indic scripts (left to right, top to bottom, 0.4 / 0.4 / 0.2).
LATIN: the same, and the pen lifts where that saves going back over a line.
Planned, not yet in the ranking: the order of pen strokes beyond where each starts, the direction
of closed loops.
"""
from dataclasses import dataclass, astuple


@dataclass(frozen=True)
class Profile:
    weights: tuple = (0.4, 0.4, 0.2)
    horizontal: str = "ltr"
    vertical: str = "ttb"
    top_n: int = 5
    close: float = 0.03
    step_budget: int = 120000
    lift: float = None
    max_lifts: int = 3

    def __post_init__(self):
        if self.horizontal not in ("ltr", "rtl"): raise ValueError("horizontal is 'ltr' or 'rtl'")
        if self.vertical not in ("ttb", "btt"): raise ValueError("vertical is 'ttb' or 'btt'")
        if len(self.weights) != 3: raise ValueError("weights are (length, turning, direction)")
        if self.lift is not None and not 0 <= self.lift <= 1: raise ValueError("lift is a cost from 0 to 1, or None")

    def key(self):
        """A JSON-able value that changes when the profile does (for caches)."""
        k = [list(self.weights), self.horizontal, self.vertical, self.top_n, self.close, self.step_budget]
        return k + [self.lift, self.max_lifts] if self.lift is not None else k     # (never lifting: the key as before)


INDIC = Profile()
LIFT_READILY = 0.08       # a lift costs this (calibrated on Latin and Tamil: see docs/NOTES.md, pen lifts)
LATIN = Profile(lift=LIFT_READILY)
PRESETS = {"indic": INDIC, "latin": LATIN}
