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
- lines: None (the centreline as thinning finds it, smoothed a little) or a tolerance in stroke widths: every line
  refitted as a B-spline with as few control points as stay that close (spline.py; a line that close to straight is
  made straight), before the ranking.
- top_n: guesses kept per glyph; close: a runner-up this close in cost is flagged "close call";
  step_budget: search steps per connected piece (very complex glyphs stop there).

INDIC is the thesis's preset for Indic scripts (left to right, top to bottom, 0.4 / 0.4 / 0.2).
LATIN: the same, the pen lifts where that saves going back over a line, and letters with a taught model
(taught.py) are written as taught (ball-and-stick; "continuous": continuous print).
Planned, not yet in the ranking: the order of pen strokes beyond where each starts, the direction
of closed loops.
"""
from dataclasses import dataclass, astuple, field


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
    lines: float = None        # the centreline's lines refitted as B-splines within this many stroke widths (spline.fit_lines),
                               # nearly straight ones made straight; None: as found
    model: str = None          # Latin letters as taught: "ball" (ball-and-stick) or "continuous" (taught.py); None: the cost alone
    font_model: str = None     # another font's letters as the model, any script: "font:PROJECT/FONT" (its checked letters) or
                               # "…:all"; where it has a letter it wins over model (taught.teach). (An older profile's
                               # model "font:…" is moved here.)
    head: dict = field(default=None, compare=False, hash=False)   # the font's headline band (headline.band: {y, tol, w}),
                               # not a habit: set while a font is computed, so its lines along the headline are cut; no key
    pairs: dict = field(default=None, compare=False, hash=False)  # the font model's glyphs for this font's glyphs without a
                               # character of their own, found by shaping the same text in both (pairing.pairs); no key

    def __post_init__(self):
        if isinstance(self.model, str) and self.model.startswith("font:") and self.font_model is None:
            object.__setattr__(self, "font_model", self.model); object.__setattr__(self, "model", None)
        if self.horizontal not in ("ltr", "rtl"): raise ValueError("horizontal is 'ltr' or 'rtl'")
        if self.vertical not in ("ttb", "btt"): raise ValueError("vertical is 'ttb' or 'btt'")
        if len(self.weights) != 3: raise ValueError("weights are (length, turning, direction)")
        if self.lift is not None and not 0 <= self.lift <= 1: raise ValueError("lift is a cost from 0 to 1, or None")
        if self.lines is not None and not 0.02 <= self.lines <= 1: raise ValueError("lines: a tolerance from 0.02 to 1 stroke widths, or None")
        if self.model not in (None, "ball", "continuous"): raise ValueError("model is 'ball', 'continuous' or None")
        if self.font_model is not None and not (isinstance(self.font_model, str) and self.font_model.startswith("font:")):
            raise ValueError("font_model is 'font:PROJECT/FONT[:all]' or None")

    def key(self, search=False):
        """A JSON-able value that changes when the profile does (for caches). search: only what the search uses
        (the taught model is applied after it, so the search's cache holds either way)."""
        k = [list(self.weights), self.horizontal, self.vertical, self.top_n, self.close, self.step_budget]
        k = k + [self.lift, self.max_lifts] if self.lift is not None else k     # (never lifting: the key as before)
        if self.lines is not None: k = k + [["lines", self.lines, 2]]           # (as found: the key as before; 2: lines keep their control points)
        return k if search else k + [m for m in (self.model, self.font_model) if m]     # (a font model alone: its key as before)


INDIC = Profile()
LIFT_READILY = 0.08       # a lift costs this (calibrated on Latin and Tamil: see docs/NOTES.md, pen lifts)
LATIN = Profile(lift=LIFT_READILY, model="ball")
PRESETS = {"indic": INDIC, "latin": LATIN}
