"""A server that died with the connection still open.

When the server crashes or restarts, the game doesn't put anyone out: the world stays on the screen
and our own character still walks in it, but no hit lands, no door opens and no NPC answers. Usually
the connection closes within seconds, which the agent sees (`mem`: noworld). In the crash of
2026-12-01 it stayed open for an hour and a half: three farms went on hitting monsters that weren't
there, then stopped for want of kills and tried to walk home.

So the server is judged by its answers. A run asks for our HP and MP every few seconds, and the agent
keeps when the last answer to such a request came (`notices`: answered_ms - numbers, the same in every
language). With none for SILENT seconds it is asked again every ASK_GAP; still nothing for DEAD seconds
means nobody is there. In a dungeon that takes longer, as logging out of one may cost the visit.

Then the bot does what a player does: the setting menu's Switch account (logout), which works without
a server. When that menu can't be had, the agent ends the dead connection. Either way the game is then
as after any lost connection, and the wait for the server is the same (restarts.Outage): a login tried
further and further apart, with no key pressed, until the character is back.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from ..i18n import _
from . import logout, restarts
from .botparts.base import GameLost

if TYPE_CHECKING:
    from .bot import Bot

LOOK_EVERY = 10.0       # seconds between two looks while all is well
SILENT = 30.0           # no answer for this long: the server is asked
ASK_GAP = 5.0           # ... again after this many seconds ...
DEAD = 60.0             # ... and with no answer for this long after the first of them, it is dead
DEAD_INSIDE = 180.0     # the same in a dungeon
ASKS = 6                # requests that went unanswered, at least
GAP = 30.0              # this long without a look (a pause, the PC asleep): the count starts again
ALIVE = 60.0            # back in within this long of logging out: the server was there all along ...
WRONG = 2               # ... and after this many such logouts the run judges it no more
GONE_WAIT = 15.0        # seconds for the ended connection to show (the agent takes 5 to be sure)


@dataclass
class Watch:
    """The requests that went unanswered (b.server_watch)."""
    last: float = 0.0
    since: float | None = None
    asks: int = 0
    leaving: bool = False
    wrong: int = 0

    def again(self) -> None:
        self.since, self.asks = None, 0


def watch(b: Bot) -> Watch:
    st = b.__dict__.get("server_watch")
    if not isinstance(st, Watch):
        st = b.__dict__["server_watch"] = Watch()
    return st


def _not_now(b: Bot, st: Watch) -> bool:
    """Nothing to find out: the server is being waited for already, the character is someone else's just
    now, it couldn't be brought back, or the player is at the keyboard (the walking assistant)."""
    back = b.__dict__.get("take_back")
    return (st.leaving or st.wrong >= WRONG or b.__dict__.get("outage") is not None or (back is not None and back.out)
            or b.paused.is_set() or bool(getattr(b, "_once", "")) or getattr(b, "walk_only", False)
            or getattr(b, "reconnect", None) is None or logout.waiting(b) is not None)


def look(b: Bot) -> float:
    """Does the server still answer? Seconds until the next look. A dead one is waited for in here."""
    st, now = watch(b), b.clock.time()
    if now - st.last > GAP:
        st.again()
    st.last = now
    silent = None if _not_now(b, st) else restarts.quiet(b, "answered_ms")
    if silent is None or silent < SILENT:       # (None too when it never answered one: nothing to judge by)
        st.again()
        return LOOK_EVERY
    if st.since is not None and st.asks >= ASKS and now - st.since >= (
            DEAD_INSIDE if getattr(b, "in_instance", False) else DEAD):
        st.again()
        if "error" not in b.a.json("mem self"):      # (a connection closed by now is _read's)
            _leave(b, st, silent)
        return LOOK_EVERY
    if b.a.send("ask vitals") not in ("asked", "error: too soon"):
        st.again()                              # nothing went out, so no answer is missing
        return LOOK_EVERY
    if st.since is None:
        st.since = now
    st.asks += 1
    return ASK_GAP


def _leave(b: Bot, st: Watch, silent: float) -> None:
    """Out of the dead world, then the wait for the server."""
    b.log(_("the server has answered nothing for {n} seconds: logging out of the dead game", n=round(silent)))
    b.let_go()
    st.leaving = True
    try:
        why = _out(b)
    finally:
        st.leaving = False
    if why:             # the game itself hangs: opened again, it waits for the server there
        raise GameLost(_("the server answers nothing, and the game couldn't be logged out: {why}", why=why),
                       connection=True)
    out = b.clock.time()
    b.wait_for_server()
    if b.clock.time() - out < ALIVE:
        st.wrong += 1
        if st.wrong >= WRONG:
            b.log(_("the server was there after all: the bot won't log out for missing answers again in this run"))


def _out(b: Bot) -> str | None:
    """Switch account, as the player does it; else the agent ends the connection. None once out."""
    why = logout.log_out(b) if logout.account(b) is not None else _("no saved account")
    ended = b.a.send("endconnection")           # (after Switch account it is closed already, as a rule)
    if why is None:
        return None
    b.log(_("Couldn't log out: {why}", why=why))
    end = b.clock.time() + GONE_WAIT
    while b.clock.time() < end:
        if "error" in b.a.json("mem self"):
            return None
        b.sleep(0.5)
    return ended
