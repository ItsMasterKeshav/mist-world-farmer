"""Experience cards and dungeons (engine/xpcard.py), as a player who farms them told it (2026-11-28):
the game runs a paused card again by itself the moment we enter any dungeon; a pause is invalid
inside; an experience dungeon gives its experience by its kills, any other only when its end chest
is opened. So: no resume at the door, a card at the first look inside an experience dungeon, none
in another dungeon until just before its chest, and the card paused the moment the game puts us out.
The pretend game is test_xpcard's."""

from __future__ import annotations

from typing import Any

from unclefarmer.engine import dungeon, xpcard
from conftest import as_bot
from test_xpcard import Game, fresh_bag

WHITE_BONE = dungeon.CAVES["White Bone Cave"]["map"]     # an experience dungeon ("instance" in the data)
TRIAL = 1048                                              # Trial Fantasy: a dungeon with an end chest
OUTSIDE = 101


def enter(g: Game, mid: int) -> None:
    """Into a dungeon: the game runs a paused card again by itself."""
    g.here = mid
    if g.bonus:
        g.paused = False


def card_game(**kw: Any) -> Game:
    g = Game(**kw)
    g.here = OUTSIDE
    return g


# ------------------------------------------------------------------------------- what is a dungeon
def test_every_kind_of_dungeon_map_counts_and_which_kind_it_is() -> None:
    g = card_game()
    assert xpcard.dungeon_kind(as_bot(g)) is None
    g.here = WHITE_BONE                       # "instance" in the data: in_dungeon missed it before
    assert xpcard.in_dungeon(as_bot(g)) and xpcard.dungeon_kind(as_bot(g)) == xpcard.XP
    g.here = TRIAL
    assert xpcard.dungeon_kind(as_bot(g)) == xpcard.CHEST
    g.here, g.in_instance = OUTSIDE, True     # farmed as a dungeon on a map the data doesn't call one
    assert xpcard.dungeon_kind(as_bot(g)) == xpcard.XP
    assert not xpcard.dungeon_map(None)


# --------------------------------------------------------------------------- an experience dungeon
def test_just_inside_an_experience_dungeon_the_card_starts_at_the_first_look() -> None:
    g = card_game(bag=fresh_bag())
    g.bag = [r for r in g.bag if "2x" not in r["name"]]     # none of the ticked kind: said, a 10 min rest
    xpcard.on_farm(as_bot(g))
    assert g.said("no 2x experience acceleration card in the bag")
    g.bag = fresh_bag()                       # one bought on the way
    g.clock.now += 30                         # well inside the rest and the look every 20 s
    reads = g.reads
    enter(g, WHITE_BONE)
    xpcard.on_farm(as_bot(g))
    assert g.used == ["2x experience acceleration card"]
    assert g.reads > reads                    # a new sheet, not the one from outside


def test_a_card_running_on_the_way_in_is_kept_and_no_second_one_is_used() -> None:
    g = card_game(bonus=100, paused=True, seconds=1500, bag=fresh_bag())
    xpcard.on_farm(as_bot(g))                 # outside, paused: run again (with the tick)
    g.paused = True                           # paused again on the way (a trip)
    g.clock.now += 5
    enter(g, WHITE_BONE)                      # the game runs it again by itself
    xpcard.on_farm(as_bot(g))
    assert g.used == []
    assert "xpbonus pause" not in g.sent


# --------------------------------------------------------------------- a dungeon with an end chest
def test_no_new_card_while_a_chest_dungeon_is_farmed_one_just_before_its_chest() -> None:
    g = card_game(bag=fresh_bag())
    enter(g, TRIAL)
    for _ in range(5):
        xpcard.on_farm(as_bot(g))
        g.clock.now += xpcard.LOOK_EVERY
    assert g.used == []
    assert len(g.said("no experience card used until its end chest")) == 1
    xpcard.before_chest(as_bot(g))
    assert g.used == ["2x experience acceleration card"]
    assert g.said("for the experience of the end chest")
    xpcard.before_chest(as_bot(g))            # the chest didn't take us out: tried again, no 2nd card
    assert len(g.used) == 1


def test_before_the_chest_a_running_card_is_left_and_a_paused_one_runs_again() -> None:
    g = card_game(bonus=100, seconds=900, bag=fresh_bag())
    enter(g, TRIAL)
    xpcard.before_chest(as_bot(g))
    assert g.used == [] and g.sent == []
    g = card_game(bonus=100, paused=True, seconds=900, bag=fresh_bag())
    g.here = TRIAL                            # the game didn't run it on the way in
    xpcard.on_farm(as_bot(g))                 # not run while farmed: only the chest gives experience
    assert g.sent == []
    xpcard.before_chest(as_bot(g))
    assert g.sent == ["xpbonus resume"] and not g.paused and g.used == []


def test_before_the_chest_nothing_without_the_tick_an_unreadable_sheet_or_a_card_seen() -> None:
    g = card_game(bag=fresh_bag())
    g.p["xp_cards"] = []
    enter(g, TRIAL)
    xpcard.before_chest(as_bot(g))
    assert g.used == []                       # no kind ticked: no card is ever used
    g = card_game(bag=fresh_bag())
    g.old_sheet = True
    enter(g, TRIAL)
    xpcard.before_chest(as_bot(g))
    assert g.used == []                       # a sheet that can't tell uses nothing
    g = card_game(bonus=100, seconds=1200, bag=fresh_bag())
    xpcard.on_farm(as_bot(g))                 # seen outside, 20 minutes left
    enter(g, TRIAL)
    g.hide_card = True                        # the sheet shows none inside (an older agent)
    g.clock.now += 60
    xpcard.before_chest(as_bot(g))
    assert g.used == []                       # the one seen still has time: not believed
    g = card_game(bag=fresh_bag())
    g.here = WHITE_BONE                       # an experience dungeon has no such chest
    xpcard.before_chest(as_bot(g))
    assert g.used == []


def test_a_card_that_ran_out_inside_is_replaced_before_the_chest() -> None:
    g = card_game(bonus=100, seconds=120, bag=fresh_bag())
    xpcard.on_farm(as_bot(g))
    enter(g, TRIAL)
    g.clock.now += 600
    g.bonus = 0                               # over, and the sheet says so
    xpcard.before_chest(as_bot(g))
    assert g.used == ["2x experience acceleration card"]


# --------------------------------------------------------------------------------------- leaving
def test_put_out_of_a_dungeon_the_card_is_paused_at_once() -> None:
    g = card_game(bonus=100, seconds=1500)
    enter(g, WHITE_BONE)
    xpcard.on_farm(as_bot(g))
    g.here = OUTSIDE
    xpcard.left_dungeon(as_bot(g), "out of White Bone Cave")
    assert g.sent == ["xpbonus pause"] and g.paused
    assert g.said("experience card paused (100% more experience, 24 min 0 s left): out of White Bone Cave")


def test_the_last_sheet_from_inside_doesnt_stop_the_pause() -> None:
    g = card_game(bonus=100, seconds=1500)
    enter(g, WHITE_BONE)
    g.hide_card = True
    xpcard.on_farm(as_bot(g))                 # the last sheet: no card (read inside)
    g.hide_card = False
    g.here = OUTSIDE
    xpcard.left_dungeon(as_bot(g), "out")
    assert g.sent == ["xpbonus pause"]


def test_no_pause_on_leaving_without_the_tick_still_inside_or_near_the_end() -> None:
    g = card_game(bonus=100, seconds=1500)
    g.p["xp_card_pause"] = False              # the tick is the player's word
    xpcard.left_dungeon(as_bot(g), "out")
    g.p["xp_card_pause"] = True
    g.here = TRIAL                            # on to the next part of a dungeon: still inside
    xpcard.left_dungeon(as_bot(g), "out")
    g.here = OUTSIDE
    g.seconds = xpcard.MIN_LEFT - 1           # a pause would cost most of what is left
    xpcard.left_dungeon(as_bot(g), "out")
    assert g.sent == [] and not g.paused
    g = card_game(bonus=100, paused=True, seconds=1500)
    xpcard.left_dungeon(as_bot(g), "out")
    assert g.sent == []                       # already paused: nothing to do


def test_an_earlier_failure_doesnt_keep_the_pause_from_happening_on_leaving() -> None:
    g = card_game(bonus=100, seconds=1500)
    st = xpcard.state(as_bot(g))
    st.rest_until = g.clock.now + 600
    xpcard.left_dungeon(as_bot(g), "out")
    assert g.sent == ["xpbonus pause"]
    xpcard.left_dungeon(as_bot(g), "out")     # and once paused, the run's end pauses nothing more
    xpcard.away(as_bot(g), "farming is over")
    assert g.sent == ["xpbonus pause"]


def test_back_on_the_farm_after_a_dungeon_the_card_runs_again_or_a_new_one_starts() -> None:
    g = card_game(bonus=100, seconds=1500, bag=fresh_bag())
    enter(g, WHITE_BONE)
    xpcard.on_farm(as_bot(g))
    g.here = OUTSIDE
    xpcard.left_dungeon(as_bot(g), "out")
    xpcard.on_farm(as_bot(g))
    assert g.sent == ["xpbonus pause", "xpbonus resume"]
    # one that ran out inside: outside, the empty sheet is believed and a new card starts
    g = card_game(bonus=100, seconds=200, bag=fresh_bag())
    enter(g, WHITE_BONE)
    xpcard.on_farm(as_bot(g))
    g.clock.now += 300
    g.bonus = 0
    g.here = OUTSIDE
    xpcard.left_dungeon(as_bot(g), "out")
    xpcard.on_farm(as_bot(g))
    assert g.used == ["2x experience acceleration card"]
