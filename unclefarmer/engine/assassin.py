"""The Assassin's way of fighting, worked out from the game's own skill and talent texts.

Its strength is a ten-second window of certain critical hits: Kidney Strike ("Increase 100%
Critical Hit for 10 seconds") and Leap Gouge (the same after its channel, then a teleport to the
target) open it, and they share their 30 s cooldown. Relentless Slash costs 8 combos but
"recover[s] 8 combos on critical hits", and each one hits the next 30% harder (4 times at most):
inside the window it costs nothing and grows, so it is pressed again and again. Outside it,
Piercing Shriek (+50% critical hit for the whole party for 2 minutes, 20 combos) is kept up - with
half the hits critical, Relentless Slash pays for itself every other time - so combos are saved
for it while it is down.

Spending a combo on each skill, from the texts at the highest level:
  Relentless Slash  7150 for 8, +30% per cast in a row (up to 15,700), free on a critical hit
  Rapid Sting       7700 for 8 (Executioner: +22%), 6 s cooldown, no refund
  Blade Fury Dance  2400 a monster for 20: worth it only on four or more
  Puncture / Slit Throat: a long fight's defence break and bleed

The order (pick), after the player's own "whenever ready" skills:
  1. in the window: Relentless Slash;
  2. Kidney Strike with at least 8 combos to spend in its window (a window with nothing to spend is
     lost), on a target that won't die before it pays;
  3. a long fight: Puncture and Slit Throat when they are not on the target;
  4. four or more monsters in its ring: Blade Fury Dance;
  5. Relentless Slash while its +30% is building, else Rapid Sting when it is up, else Relentless.
Then the usual picker (Fan of Knives on a pack, Blade Strike).

Leap Gouge opens the fight from 8-20 yards when nothing is hitting us (a hit breaks a channel),
and Shadow Steps (+50% speed) starts a walk to a monster more than 12 yards off (fighting.py).

Not in the texts, so guessed and easy to change: how long the +30% of Relentless Slash lasts
(RELENTLESS_KEEP), and how combos come (the bot only reads them with the T key)."""

from __future__ import annotations

from collections.abc import Collection
from typing import TYPE_CHECKING, Any, Protocol

from ..i18n import _

if TYPE_CHECKING:
    from .combat import SkillBook

Skill = dict[str, Any]


class View(Protocol):
    """What a pick sees (combat._PickView)."""

    skills: list[Skill]
    target: dict[str, Any]
    big: bool

    def in_range(self, s: Skill) -> bool: ...
    def running(self, s: Skill) -> bool: ...
    def area_hits(self, s: Skill) -> int: ...

ASSASSIN = "Assassin"
KIDNEY = "Kidney Strike"
LEAP_GOUGE = "Leap Gouge"
RELENTLESS = "Relentless Slash"
RAPID = "Rapid Sting"
SHRIEK = "Piercing Shriek"
FURY = "Blade Fury Dance"
PUNCTURE = "Puncture"
SLIT = "Slit Throat"
SHADOW_STEPS = "Shadow Steps"
DETERMINATION = "Assassin's Determination"   # "Increase Maximum Combo by 2"
SEAL_FATE = "Seal Fate"                      # "each critical hit gives you 1 additional combo"

CRIT_WINDOW = 10.0       # seconds of 100% critical hit after Kidney Strike or Leap Gouge
RELENTLESS_KEEP = 10.0   # seconds Relentless Slash's +30% is taken to wait for the next one (not in the text)
RELENTLESS_MOST = 4      # "stacks 4 times at max"
COMBO_MOST = 20          # the combo bar (22 with Assassin's Determination)
SHRIEK_COMBOS = 20       # Piercing Shriek's cost
KIDNEY_COMBOS = 8        # combos at hand for Kidney Strike's window to be worth opening
KIDNEY_HP = 25           # % HP under which a monster dies before the window pays
FURY_HITS = 4            # monsters Blade Fury Dance must hit to beat Relentless Slash per combo
LEAP_FROM = 8.0          # yards: nearer, walking is as quick as the 2.5 s channel
SPEED_FROM = 12.0        # yards: a walk to a monster this far starts with Shadow Steps


class Play:
    """One Assassin's fight state: the critical window, Relentless Slash's streak, combos kept."""

    def __init__(self, book: SkillBook, talents: Collection[str]) -> None:
        self.book = book
        self.most = COMBO_MOST + (2 if DETERMINATION in talents else 0)
        self.seal_fate = SEAL_FATE in talents
        self.crit_until = 0.0
        self.streak = 0
        self.streak_at = -1e9
        self.told: set[str] = set()     # lines said once a run

    # ---------------------------------------------------------------- what the game told us
    def cast(self, name: str, t: float, crit: bool) -> None:
        """One of our casts, confirmed by the game (t: when)."""
        if name in (KIDNEY, LEAP_GOUGE):
            self.crit_until = t + CRIT_WINDOW
            if "window" not in self.told:
                self.tell("window", _("{skill}: {seconds} s of critical hits for Relentless Slash", skill=name,
                                      seconds=int(CRIT_WINDOW)))
        if name == RELENTLESS:
            self.streak = min(RELENTLESS_MOST, self.streaking(t) + 1)
            self.streak_at = t

    def combos_after(self, name: str, crit: bool, spent: int) -> int:
        """What a confirmed cast did to our combos: -spent, unless Relentless Slash crit (its 8
        come back), plus Seal Fate's one for a critical hit."""
        delta = 0 if (name == RELENTLESS and crit) else -spent
        return delta + (1 if crit and self.seal_fate else 0)

    def in_window(self, now: float) -> bool:
        return now < self.crit_until

    def streaking(self, now: float) -> int:
        """Relentless Slash's stacks still waiting for the next one."""
        return self.streak if now - self.streak_at <= RELENTLESS_KEEP else 0

    # ---------------------------------------------------------------- combos kept for Shriek
    def shriek(self) -> Skill | None:
        """Piercing Shriek on our keys, when the bot may keep it up."""
        b = self.book.b
        if not b.p.get("use_buffs", True):
            return None
        if getattr(b, "following", None) and not getattr(b, "follow_buffs", False):
            return None              # following someone: buffs wait for their word (buff_now)
        x = self.book.skill(SHRIEK)
        return x if x is not None and self.book.allowed(x) else None

    def keeping(self, now: float) -> bool:
        """Combos are being saved for Piercing Shriek: it is on our keys, it isn't up, and the game
        hasn't just turned it down. Only with a fresh T-key reading (without one nothing is kept)."""
        x = self.shriek()
        if x is None or self.book.points(now) is None:
            return False
        sb = self.book
        last = sb.used.get(SHRIEK, -1e9)
        if now - last < (sb.duration(x) or 120.0) - 3:
            return False             # up
        tried = sb.buff_tried.get(SHRIEK, -1e9)
        from .combat import BUFF_RETRY
        if tried > last + 0.5 and now - tried < BUFF_RETRY:
            return False             # pressed and not cast (too few combos after all): spend meanwhile
        return True

    def holds(self, x: Skill, now: float) -> bool:
        """This combo spender waits: the combos go to Piercing Shriek first. Not in a critical
        window: Relentless Slash gives its combos back there, so it costs Shriek nothing."""
        return (x["name"] != SHRIEK and bool(x.get("combo_cost")) and not self.in_window(now)
                and self.keeping(now))

    # ---------------------------------------------------------------- choosing
    def pick(self, v: View, now: float) -> Skill | None:
        """The skill the Assassin's order wants now, from v.skills (ready, affordable, allowed), or None."""
        have = {s["name"]: s for s in v.skills if v.in_range(s)}
        points = self.book.points(now)
        if self.in_window(now) and RELENTLESS in have:
            return have[RELENTLESS]
        kidney = have.get(KIDNEY)
        if (kidney is not None and not self.in_window(now)
                and (points is None or points >= KIDNEY_COMBOS) and self._lasts(v)):
            return kidney
        if v.big:
            for name in (PUNCTURE, SLIT):
                if name in have and not v.running(have[name]):
                    return have[name]
        fury = have.get(FURY)
        if fury is not None and v.area_hits(fury) >= FURY_HITS:
            return fury
        if RELENTLESS in have and self.streaking(now):
            return have[RELENTLESS]
        return have.get(RAPID) or have.get(RELENTLESS)

    @staticmethod
    def _lasts(v: View) -> bool:
        """The target won't be dead before a window opened on it pays."""
        t = v.target
        most = t.get("maxhp") or t.get("hp") or 0
        return v.big or not most or 100.0 * (t.get("hp") or 0) / most >= KIDNEY_HP

    def tell(self, what: str, line: str) -> None:
        """A line for the log, once a run."""
        if what in self.told:
            return
        self.told.add(what)
        self.book.b.log(line)
