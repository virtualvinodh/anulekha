"""
A script's writing habits, as the ranking uses them (thesis §3.2.2: the cost weights and the
direction heuristics are per script).

    Profile(weights=(length, turning, direction), horizontal="ltr" | "rtl",
            vertical="ttb" | "btt", top_n, close, step_budget)

- weights: eq. 3.3, w1 * extra travel + w2 * turning + w3 * direction (they sum to 1).
- horizontal / vertical: the direction cost is half where the path starts (the far corner from
  the preferred start is worst) and half the share of its movement against these directions.
  Hints (a point to start near) replace the start half.
- top_n: guesses kept per glyph; close: a runner-up this close in cost is flagged "close call";
  step_budget: search steps per connected piece (very complex glyphs stop there).

INDIC is the thesis's preset for Indic scripts (left to right, top to bottom, 0.4 / 0.4 / 0.2).
Planned, not yet in the ranking: retrace policy, one pen stroke or several, the order of pen
strokes, the direction of closed loops.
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

    def __post_init__(self):
        if self.horizontal not in ("ltr", "rtl"): raise ValueError("horizontal is 'ltr' or 'rtl'")
        if self.vertical not in ("ttb", "btt"): raise ValueError("vertical is 'ttb' or 'btt'")
        if len(self.weights) != 3: raise ValueError("weights are (length, turning, direction)")

    def key(self):
        """A JSON-able value that changes when the profile does (for caches)."""
        return [list(self.weights), self.horizontal, self.vertical, self.top_n, self.close, self.step_budget]


INDIC = Profile()
PRESETS = {"indic": INDIC}
