# pyright: reportPrivateUsage=false
# White-box tests: they check this module's internal helpers (leading-underscore names) directly.
"""A server that died with the connection open (2026-12-01): known by its missing answers, logged out
of as a player does, and waited for - and never for a server that is only slow, or a run that waits."""

from __future__ import annotations

import types
from typing import Any

import pytest
from conftest import as_bot, Clock
from test_reading import clock as _clock
from test_restarts import Away, CLOSED, HERE

from unclefarmer.engine import deadserver as D, logout, restarts, takeback
from unclefarmer.engine.botparts.base import GameLost, Stopped
from unclefarmer.engine.botparts.reading import ReadingMixin

clock = _clock           # the fixture that moves the bot's clock by hand


class Dead(Away):
    """A run whose server stops answering at `dies` and is back at `back_after`, the connection open."""

    def __init__(self, clock: Clock, back_after: float = 9e6, dies: float = 0.0) -> None:
        super().__init__(clock, back_after)
        self.agent_version = 84
        self.dies = clock.now + dies
        self.answer: float | None = clock.now
        self.asks: list[float] = []
        self.reply = "asked"
        self.sent: list[str] = []
        self.ending = "refused: the connection is closed already"
        self.link.answers["mem self"] = HERE
        self.switched: list[float] = []
        real = self.link.json

        def json(line: str) -> Any:
            if line == "notices":
                ms = -1 if self.answer is None else (self.ticks.now - self.answer) * 1000
                return {"ok": True, "announcement": 0, "answered_ms": ms}
            return real(line)

        def send(line: str) -> str:
            self.sent.append(line)
            if line == "ask vitals":
                self.asks.append(self.ticks.now)
                if self.reply == "asked" and self.alive():
                    self.answer = self.ticks.now
                return self.reply
            if line == "endconnection":
                if self.ending == "ended":
                    self.link.answers["mem self"] = CLOSED
                return self.ending
            return "ok"
        self.link.json = json                    # type: ignore[method-assign]
        self.link.send = send                    # type: ignore[method-assign]

    def alive(self) -> bool:
        return self.ticks.now < self.dies or self.ticks.now >= self.back_at

    def sleep(self, seconds: float) -> None:
        self.ticks.advance(seconds)
        self._check_server()

    def play(self, seconds: float) -> float:
        """The run's checks for that long; when the time came to it."""
        end = self.ticks.now + seconds
        while self.ticks.now < end and not self.switched:
            self.check()
            self.ticks.advance(1.0)
        return self.ticks.now


@pytest.fixture(autouse=True)
def menu(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """The setting menu's Switch account: works (why None), or says why not."""
    state: dict[str, Any] = {"why": None, "who": ("hero@example.com", 4242, "S1")}

    def log_out(bot: Any) -> str | None:
        bot.switched.append(bot.ticks.now)
        if state["why"] is None:
            bot.link.answers["mem self"] = CLOSED
        return state["why"]
    monkeypatch.setattr(logout, "log_out", log_out)
    monkeypatch.setattr(logout, "account", lambda _bot: state["who"])  # pyright: ignore[reportUnknownLambdaType, reportUnknownArgumentType]
    return state


def test_a_dead_server_is_logged_out_of_and_waited_for(clock: Clock) -> None:
    b, start = Dead(clock, back_after=5400, dies=100), clock.now
    b.play(400)
    took = b.switched[0] - start
    assert 100 + D.DEAD <= took <= 100 + D.SILENT + D.LOOK_EVERY + D.DEAD + D.ASK_GAP + 2
    assert clock.now - start >= 5400                         # the wait was inside the check
    assert b.link.answers["mem self"] == HERE and b.let_go_calls
    assert b.paused_results == ["pause", "resume"] and "outage" not in b.__dict__
    assert b.spoken[0] == "the server doesn't answer: waiting for it to come back"
    assert b.spoken[-1].startswith("the server is back after")
    assert D.watch(as_bot(b)).wrong == 0
    assert [x for x in b.sent if x.startswith(("key", "slot"))] == []      # no key to pile up in a hung game


def test_a_server_that_answers_is_never_left(clock: Clock) -> None:
    b = Dead(clock, dies=9e6)
    b.play(3600)
    assert not b.switched and len(b.asks) < 130              # asked now and then, as nothing else did
    b.answer = None                                          # never answered: nothing to judge by
    b.asks.clear()
    b.play(600)
    assert not b.switched and not b.asks


def test_a_short_silence_passes(clock: Clock) -> None:
    b = Dead(clock, back_after=80, dies=20)                  # no answer for over a minute
    b.play(900)
    assert not b.switched and b.asks


def test_a_dungeon_is_given_longer(clock: Clock) -> None:
    b, start = Dead(clock), clock.now
    b.in_instance = True
    b.play(D.DEAD_INSIDE)
    assert not b.switched
    b.back_at = clock.now + 600
    b.play(120)
    assert b.switched and b.switched[0] - start >= D.DEAD_INSIDE


def test_the_count_starts_again_after_a_pause_or_a_sleeping_pc(clock: Clock) -> None:
    b = Dead(clock)
    b.play(80)
    assert not b.switched and len(b.asks) >= D.ASKS
    clock.advance(7200)
    b.back_at = clock.now + 3                                # the PC woke up, and the connection with it
    b.play(600)
    assert not b.switched


@pytest.mark.parametrize("waits", [
    {"outage": restarts.Outage(0.0)},
    {"_once": "end"},
    {"walk_only": True},
    {"reconnect": None},
    {"waiting_until": 9e9},
    {"agent_version": 83},
])
def test_nothing_is_asked_when_there_is_nothing_to_find_out(clock: Clock, waits: dict[str, Any]) -> None:
    b = Dead(clock)
    b.__dict__.update(waits)
    b.play(600)
    assert not b.asks and not b.switched


def test_not_while_the_character_is_someone_elses(clock: Clock) -> None:
    b = Dead(clock)
    back = takeback.TakeBack()
    back.gone(clock.now)
    b.__dict__["take_back"] = back
    b.play(600)
    assert not b.asks and not b.switched


def test_a_request_that_never_went_out_is_no_missing_answer(clock: Clock) -> None:
    b = Dead(clock)
    b.reply = "error: our id isn't known yet"
    b.play(600)
    assert not b.switched


def test_a_connection_closed_by_then_is_the_usual_reconnects(clock: Clock) -> None:
    b = Dead(clock)
    b.link.answers["mem self"] = CLOSED
    b.play(600)
    assert not b.switched


@pytest.mark.parametrize("who", [None, ("hero@example.com", 4242, "S1")])
def test_without_the_menu_the_agent_ends_the_connection(clock: Clock, menu: dict[str, Any], who: Any) -> None:
    menu.update(why="the setting menu didn't open", who=who)
    b = Dead(clock, back_after=1200)
    b.ending = "ended"
    start = clock.now
    while b.link.answers["mem self"] != HERE or clock.now - start < 1200:
        b.check()
        clock.advance(1.0)
    assert bool(b.switched) == (who is not None)
    assert b.paused_results == ["pause", "resume"]


def test_a_game_that_hangs_altogether_is_opened_again(clock: Clock, menu: dict[str, Any]) -> None:
    menu["why"] = "the setting menu didn't open"
    b = Dead(clock)
    b.ending = "refused: the connection couldn't be ended"
    with pytest.raises(GameLost) as e:
        b.play(600)
    assert e.value.connection and not e.value.refused and "couldn't be ended" in str(e.value)
    assert not D.watch(as_bot(b)).leaving


def test_stop_during_the_wait_ends_it(clock: Clock) -> None:
    b = Dead(clock)
    real = b.sleep

    def sleep(seconds: float) -> None:
        real(seconds)
        if clock.now > 2000 and b.switched:
            b.stop_event.set()
        ReadingMixin.check(b)
    b.sleep = sleep                              # type: ignore[method-assign]
    with pytest.raises(Stopped) as e:
        b.play(600)
    assert e.value.final and "stopped by you" in str(e.value)


def test_a_server_that_was_there_after_all_is_left_twice_at_most(clock: Clock) -> None:
    b = Dead(clock)                              # it never answers that request, and lets us in at once
    b.back_at = clock.now
    b.reply = "error: too soon"
    for _n in range(5):
        b.switched.clear()
        b.play(600)
    assert D.watch(as_bot(b)).wrong == D.WRONG and not b.switched
    assert len([x for x in b.lines if "after all" in x]) == 1


def test_the_account_goes_with_the_reconnect(monkeypatch: pytest.MonkeyPatch) -> None:
    from test_runner import reconnecting, ReconnectLink
    from unclefarmer import settings
    from unclefarmer.engine import runner as R
    asked: list[str] = []

    class Link(ReconnectLink):
        def json(self, line: str) -> dict[str, Any]:
            asked.append(line)
            return super().json(line)
    run, _lines = reconnecting(monkeypatch, Link(refusal="a login by hand is under way"))
    profile: dict[str, Any] = {"login_email": "hero@example.com"}
    monkeypatch.setattr(settings, "load_profile", lambda _key: profile)  # pyright: ignore[reportUnknownLambdaType, reportUnknownArgumentType]
    bot = types.SimpleNamespace()
    assert run._reconnect_saved_character(as_bot(bot), R.AGENT_RECONNECT) is False
    assert asked == ["reconnect 4242 hero@example.com"] and bot.server_down is False
    profile.clear()
    run._reconnect_saved_character(as_bot(bot), R.AGENT_RECONNECT)
    assert asked[-1] == "reconnect 4242"
