# pyright: reportPrivateUsage=false
# White-box tests: they check this module's internal helpers (leading-underscore names) directly.
"""The script language: parsing every command, the safe expression evaluator (compile_expr /
evaluate), the AST whitelist, and running blocks against a tiny fake bot."""

from __future__ import annotations

import ast
import threading
import types

import pytest

from mistworldfarmer.engine import script as S
from mistworldfarmer.engine.bot import Respawned, Stopped
from typing import Any, NoReturn
from collections.abc import Callable
from conftest import as_bot, returning, stand_in
from mistworldfarmer.engine.script import Node


# ---------------------------------------------------------------- helpers
class FakeLink:
    def __init__(self, bag: object = None, map_: dict[str, Any] | None = None, equipment: object = None) -> None:
        self.bag = [{"name": "Milkfish", "count": 3}, {"name": "Small Fish", "count": 1}] if bag is None else bag
        self.map_ = {"id": 5121, "name": "Wolf Prairie"} if map_ is None else map_
        self.equipment = [] if equipment is None else equipment

    def json(self, line: str) -> Any:
        if line == "mem bag":
            return self.bag
        if line == "mem map":
            return self.map_
        if line == "mem equipment":
            return self.equipment
        return {}


class FakeBot:
    """Everything the script Runner touches, recording what it is asked to do."""

    def __init__(self, bag: object = None, map_: dict[str, Any] | None = None, kills: int = 0, minutes: float = 0.0,
                 targets: list[Any] | None = None, tally: object = None, mps: tuple[float, float] | None = None,
                 equipment: object = None) -> None:
        self.a = FakeLink(bag, map_, equipment)
        self.kills = kills
        self._minutes = minutes
        self._targets = targets if targets is not None else []
        self.tally = tally
        self.stop_event = threading.Event()
        self.p: dict[str, Any] = {}
        self.logs: list[tuple[str, bool]] = []
        self.calls: list[tuple[Any, ...]] = []      # (what was asked, its arguments...)
        self.watches: list[tuple[Callable[[], object], str]] = []
        self.end_place = None
        self.mps = mps
        self.mev = {"hp": 50, "maxhp": 100, "x": 1, "y": 2, "sheet": {"level": 10, "mp": 20, "maxmp": 40}}

    def me(self) -> dict[str, Any]:
        return self.mev

    def mp_now(self, me: dict[str, Any], now: float) -> tuple[float, float] | None:
        return self.mps

    def minutes(self) -> float:
        return self._minutes

    def snap(self) -> dict[str, Any]:
        return {"self": self.mev}

    def map_id(self) -> int:
        return 5121

    def targets(self, snap: dict[str, Any]) -> list[Any]:
        return self._targets

    def check(self) -> None:
        pass

    def sleep(self, seconds: float) -> None:
        self.calls.append(("sleep", seconds))

    def log(self, line: str, speak: bool=False) -> None:
        self.logs.append((line, speak))

    def travel(self, mid: int, cell: tuple[float, float]) -> None:
        self.calls.append(("travel", mid, cell))

    def go(self, mid: int, cell: tuple[float, float], npc: str | None, talk: bool) -> None:
        self.calls.append(("go", mid, cell, npc, talk))

    def go_dungeon(self, entrance: dict[str, Any], talk: bool) -> None:
        self.calls.append(("go_dungeon", entrance, talk))

    def talk(self, npc: str, cell: tuple[float, float] | None=None) -> bool:
        self.calls.append(("talk", npc, cell))
        return True

    def choose(self, pattern: str) -> dict[str, Any] | None:
        self.calls.append(("choose", pattern))
        return {"text": pattern}

    def walk_to(self, cell: tuple[float, float]) -> str:
        self.calls.append(("walk_to", cell))
        return "arrived"

    def key(self, k: str, ms: int) -> None:
        self.calls.append(("key", k, ms))

    def hold(self, k: str) -> None:
        self.calls.append(("hold", k))

    def let_go(self, k: str | None=None) -> None:
        self.calls.append(("let_go", k))

    def potion(self, kind: str) -> tuple[str | None, str | None]:
        self.calls.append(("potion", kind))
        return ("4", "Red Potion")

    def drink(self, kind: str, name: str | None, key: str | None) -> bool:
        self.calls.append(("drink", kind, name, key))
        return True

    def go_home(self, tries: int = 3) -> bool:
        self.calls.append(("go_home",))
        return True

    def farm(self, mid: int, **kw: Any) -> None:
        self.calls.append(("farm", mid, kw))


def kinds(nodes: list[Node]) -> list[str]:
    return [n.kind for n in nodes]


def loglines(bot: FakeBot) -> list[str]:
    return [line for line, _ in bot.logs]


# ---------------------------------------------------------------- _strip_comment / _at / _message_split
def test_strip_comment_drops_a_trailing_comment() -> None:
    assert S._strip_comment("say hi # not this") == "say hi"


def test_strip_comment_keeps_a_hash_inside_quotes() -> None:
    assert S._strip_comment('say "a#b"') == 'say "a#b"'
    assert S._strip_comment("say 'a#b'") == "say 'a#b'"


def test_strip_comment_on_a_whole_line_comment() -> None:
    assert S._strip_comment("# nothing here") == ""
    assert S._strip_comment("   ") == ""


@pytest.mark.parametrize("rest,expected", [("Wolf at 5, 6", ("Wolf", (5, 6))), ("Wolf at 5 6", ("Wolf", (5, 6))),
                                           ("Wolf at 5|6", ("Wolf", (5, 6))), ("Wolf", ("Wolf", None)),
                                           ("Wolf at 5x6", ("Wolf at 5x6", None))])
def test_at(rest: str, expected: tuple[str, tuple[int, int]] | tuple[str, None]) -> None:
    assert S._at(rest, 1) == expected


def test_message_split_splits_on_the_first_colon() -> None:
    assert S._message_split("kills >= 5 : done") == ("kills >= 5 ", ":", " done")
    assert S._message_split("a : b : c") == ("a ", ":", " b : c")


def test_message_split_ignores_a_colon_in_quotes() -> None:
    assert S._message_split('clock == "23:00"') == ('clock == "23:00"', "", "")
    assert S._message_split("kills >= 5") == ("kills >= 5", "", "")


# ---------------------------------------------------------------- compile_expr: allowed
@pytest.mark.parametrize("text", ["1 + 2 * 3", "hp > 50 and mp < 10", "not (kills > 1 or map == 5)",
                                  'bag("Milkfish") >= 2', "round(x)", "min(1, 2)", "max(1, 2)", "abs(-3)",
                                  "int(3.9)", "random(1, 6)", "-hp", "+hp", "1.5 % 2", "7 // 2", "1 < x < 10",
                                  "true and not false", "True", "False", "5"])
def test_compile_expr_accepts_safe_expressions(text: str) -> None:
    assert S.compile_expr(text, 1) is not None


# ---------------------------------------------------------------- compile_expr: rejected
@pytest.mark.parametrize("text", ["", "   "])
def test_compile_expr_needs_an_expression(text: str) -> None:
    with pytest.raises(S.ScriptError) as e:
        S.compile_expr(text, 4)
    assert e.value.line == 4


def test_compile_expr_reports_a_syntax_error() -> None:
    with pytest.raises(S.ScriptError):
        S.compile_expr("1 +", 2)


@pytest.mark.parametrize("text", ["__import__('os')", "os.system('x')", "open('f')", "print(1)"])
def test_compile_expr_rejects_unknown_calls(text: str) -> None:
    with pytest.raises(S.ScriptError, match="unknown function"):
        S.compile_expr(text, 1)


@pytest.mark.parametrize("text", ["hp.real", "x[0]", "lambda: 1", "[1, 2]", "(1, 2)", "{1: 2}",
                                  "1 if x else 2", "f'{x}'", "[x for x in y]"])
def test_compile_expr_rejects_other_syntax(text: str) -> None:
    with pytest.raises(S.ScriptError, match="not allowed"):
        S.compile_expr(text, 1)


@pytest.mark.parametrize("text", ["x := 1", "*x", "x = 1"])
def test_compile_expr_rejects_broken_syntax(text: str) -> None:
    with pytest.raises(S.ScriptError, match="can't read this expression"):
        S.compile_expr(text, 1)


# ---------------------------------------------------------------- evaluate
def lowest(a: float, b: float) -> float:
    """random(a, b) that always answers a."""
    return a


def ev(text: str, names: dict[str, Any] | None = None, funcs: dict[str, Callable[..., Any]] | None = None) -> Any:
    names = names if names is not None else {"hp": 50, "mp": 10, "x": 3}
    funcs = funcs if funcs is not None else {"bag": returning(2), "min": min, "max": max, "abs": abs,
                                             "round": round, "int": int, "random": lowest}
    return S.evaluate(S.compile_expr(text, 1), names, funcs)


def test_evaluate_arithmetic_and_precedence() -> None:
    assert ev("1 + 2 * 3") == 7
    assert ev("(1 + 2) * 3") == 9
    assert ev("7 // 2") == 3
    assert ev("7 % 3") == 1


def test_evaluate_booleans_and_names() -> None:
    assert ev("hp > 40 and mp < 20") is True
    assert ev("hp > 100 or mp < 20") is True
    assert ev("not (hp > 100)") is True
    assert ev("true and not false") is True
    assert ev("True") is True
    assert ev("False") is False


def test_evaluate_unary_and_compare_chain() -> None:
    assert ev("-x") == -3
    assert ev("+x") == 3
    assert ev("1 < x < 5") is True
    assert ev("1 < x < 2") is False
    assert ev("x == 3 != 4") is True


def test_evaluate_calls_a_function() -> None:
    assert ev('bag("Milkfish")') == 2
    assert ev("min(3, 1)") == 1


def test_evaluate_an_unknown_name_raises_keyerror() -> None:
    with pytest.raises(KeyError):
        ev("nope")


def test_evaluate_refuses_to_multiply_text() -> None:
    with pytest.raises(ValueError):
        ev("'a' * 3")
    with pytest.raises(ValueError):
        ev("3 * 'a'")


def test_evaluate_an_unsupported_node_raises() -> None:
    node = ast.parse("[1]", mode="eval").body
    with pytest.raises(ValueError):
        S.evaluate(node, {}, {})


# ---------------------------------------------------------------- _Lazy
def test_lazy_works_out_the_value_on_demand() -> None:
    lz = S._Lazy(lambda: 5)
    assert lz.get() == 5
    assert lz < 6 and lz <= 5 and lz > 4 and lz >= 5 and lz == 5 and lz != 6
    assert (lz + 1) == 6 and (1 + lz) == 6 and (lz - 1) == 4 and (1 - lz) == -4
    assert int(lz) == 5 and str(lz) == "5" and bool(lz) is True


def test_lazy_zero_is_falsy() -> None:
    assert bool(S._Lazy(lambda: 0)) is False


# ---------------------------------------------------------------- parse: good
def test_parse_simple_commands() -> None:
    main, subs, on_stop = S.parse("wait 2\nsay hi\n")
    assert kinds(main) == ["wait", "say"]
    assert subs == {} and on_stop == []
    assert main[0].opts["secs"] == 2.0


def test_parse_ignores_comments_and_blank_lines() -> None:
    main, _, _ = S.parse("# leading\n\n   \nwait 1 # trailing\n")
    assert kinds(main) == ["wait"]


def test_parse_repeat_with_a_count() -> None:
    main, _, _ = S.parse("repeat 3\nwait 1\nend")
    assert main[0].kind == "repeat"
    assert main[0].opts["times"] == 3
    assert kinds(main[0].body) == ["wait"]


def test_parse_repeat_forever() -> None:
    main, _, _ = S.parse("repeat\nwait 1\nend")
    assert main[0].opts["times"] is None


def test_parse_while() -> None:
    main, _, _ = S.parse("while kills < 5\nsay x\nend")
    assert main[0].kind == "while"
    assert main[0].expr is not None
    assert kinds(main[0].body) == ["say"]


def test_parse_if_elif_else() -> None:
    main, _, _ = S.parse("if kills > 5\nsay a\nelif kills > 2\nsay b\nelse\nsay c\nend")
    node = main[0]
    assert node.kind == "if"
    assert len(node.branches) == 3
    assert node.branches[0][0] is not None and kinds(node.branches[0][1]) == ["say"]
    assert node.branches[1][0] is not None and kinds(node.branches[1][1]) == ["say"]
    assert node.branches[2][0] is None


def test_parse_if_without_else() -> None:
    main, _, _ = S.parse("if kills > 5\nsay a\nend")
    assert len(main[0].branches) == 1


def test_parse_nested_blocks() -> None:
    main, _, _ = S.parse("repeat 2\nwhile kills < 1\nbreak\nend\nend")
    assert main[0].kind == "repeat"
    assert main[0].body[0].kind == "while"
    assert main[0].body[0].body[0].kind == "break"


def test_parse_sub_and_call() -> None:
    main, subs, _ = S.parse("sub greet\nsay hi\nend\ncall greet")
    assert list(subs) == ["greet"]
    assert kinds(subs["greet"]) == ["say"]
    assert main[0].kind == "call"


def test_parse_call_to_an_unknown_sub_in_on_stop() -> None:
    with pytest.raises(S.ScriptError, match="no sub named"):
        S.parse("on_stop\ncall nope\nend")


def test_parse_on_stop() -> None:
    main, _, on_stop = S.parse("on_stop\nsay bye\nend\nwait 1")
    assert kinds(on_stop) == ["say"]
    assert kinds(main) == ["wait"]


def test_parse_two_on_stop_blocks_extend() -> None:
    _, _, on_stop = S.parse("on_stop\nsay a\nend\non_stop\nsay b\nend")
    assert [n.args for n in on_stop] == ["a", "b"]


def test_parse_break_inside_an_if_inside_a_loop_is_allowed() -> None:
    main, _, _ = S.parse("repeat 2\nif kills > 0\nbreak\nend\nend")
    assert kinds(main[0].body[0].body) == ["break"]


# ---------------------------------------------------------------- parse: bad
def test_parse_unknown_command() -> None:
    with pytest.raises(S.ScriptError, match="unknown command"):
        S.parse("frobnicate 1")


def test_parse_end_without_a_block() -> None:
    with pytest.raises(S.ScriptError, match="without a block"):
        S.parse("end")


def test_parse_elif_outside_an_if() -> None:
    with pytest.raises(S.ScriptError, match="outside an if"):
        S.parse("elif kills > 1\nend")


def test_parse_nothing_after_else() -> None:
    with pytest.raises(S.ScriptError, match="nothing can follow 'else'"):
        S.parse("if kills > 1\nelse\nsay a\nelif kills > 2\nend")


def test_parse_sub_inside_a_block() -> None:
    with pytest.raises(S.ScriptError, match="top level"):
        S.parse("repeat 2\nsub x\nend\nend")


def test_parse_sub_needs_a_name() -> None:
    with pytest.raises(S.ScriptError, match="a sub needs a name"):
        S.parse("sub\nsay a\nend")


def test_parse_unclosed_block() -> None:
    with pytest.raises(S.ScriptError, match="has no 'end'"):
        S.parse("repeat 3\nwait 1")


def test_parse_break_outside_a_loop() -> None:
    with pytest.raises(S.ScriptError, match="outside a repeat or while"):
        S.parse("break")


def test_parse_call_to_an_unknown_sub() -> None:
    with pytest.raises(S.ScriptError, match="no sub named"):
        S.parse("call nope")


def test_parse_repeat_needs_a_number() -> None:
    with pytest.raises(S.ScriptError, match="must be a number"):
        S.parse("repeat lots\nend")


@pytest.mark.parametrize("text", ["set 1x = 2", "set x 2", "set x =", "set hp = 2"])
def test_parse_bad_set(text: str) -> None:
    with pytest.raises(S.ScriptError):
        S.parse(text)


def test_parse_set_reserved_variable_message() -> None:
    with pytest.raises(S.ScriptError, match="can't be set"):
        S.parse("set hp = 2")


def test_parse_unbalanced_quotes() -> None:
    with pytest.raises(S.ScriptError, match="unbalanced quotes"):
        S.parse('talk "Bob')


# ---------------------------------------------------------------- parse: commands' options
def test_parse_travel_and_cell() -> None:
    main, _, _ = S.parse("travel 5121 at 5,6")
    assert main[0].opts["map"] == 5121 and main[0].opts["cell"] == (5, 6)


def test_parse_travel_unknown_map() -> None:
    with pytest.raises(S.ScriptError, match="unknown map"):
        S.parse("travel Nowhereland")


def test_parse_go_map_and_npc() -> None:
    main, _, _ = S.parse("go 5121 to Bob")
    assert main[0].opts["map"] == 5121 and main[0].opts["npc"] == "Bob"
    main, _, _ = S.parse("go 5121")
    assert main[0].opts["map"] == 5121 and main[0].opts["npc"] is None


def test_parse_go_dungeon_unknown() -> None:
    with pytest.raises(S.ScriptError, match="no known entrance"):
        S.parse("go dungeon No Such Dungeon")


def test_parse_follow_and_errors() -> None:
    main, _, _ = S.parse("follow Bob")
    assert main[0].opts["player"] == "Bob"
    with pytest.raises(S.ScriptError, match="whom"):
        S.parse("follow")


def test_parse_come_with_map() -> None:
    main, _, _ = S.parse("come Bob 5121")
    assert main[0].opts["player"] == "Bob" and main[0].opts["map"] == 5121


def test_parse_talk() -> None:
    main, _, _ = S.parse("talk Bob at 1,2")
    assert main[0].opts["npc"] == "Bob" and main[0].opts["cell"] == (1, 2)
    with pytest.raises(S.ScriptError, match="talk to whom"):
        S.parse("talk")


def test_parse_survey_scopes() -> None:
    assert S.parse("survey")[0][0].opts["scope"] == "cities"
    assert S.parse("survey all")[0][0].opts["scope"] == "all"
    assert S.parse("survey here")[0][0].opts["scope"] == "here"
    assert S.parse("survey 5121")[0][0].opts["scope"] == [5121]
    assert S.parse("survey 5121")[0][0].opts["brief"] is False
    for line, scope in (("survey 5121 brief", [5121]), ("survey brief", "cities"), ("survey here Brief", "here")):
        opts = S.parse(line)[0][0].opts
        assert opts["scope"] == scope and opts["brief"] is True, line
    with pytest.raises(S.ScriptError, match="survey"):
        S.parse("survey nowhere")


@pytest.mark.parametrize("text", ["gem_maker", "gem_maker check", "enhance", "enhance check"])
def test_parse_gem_maker_and_enhance(text: str) -> None:
    main, _, _ = S.parse(text)
    assert main[0].opts["check"] == text.endswith("check")


def test_parse_gem_maker_rejects_other_words() -> None:
    with pytest.raises(S.ScriptError, match="write it as"):
        S.parse("gem_maker now")


def test_parse_visit() -> None:
    assert S.parse("visit storehouse")[0][0].opts["what"] == "storehouse"
    with pytest.raises(S.ScriptError, match="visit what"):
        S.parse("visit")


def test_parse_buy_and_withdraw() -> None:
    main, _, _ = S.parse("buy 5 Milkfish")
    assert main[0].opts == {"count": 5, "item": "Milkfish"}
    main, _, _ = S.parse("buy weapon_count Milkfish")
    assert main[0].opts == {"count": "weapon_count", "item": "Milkfish"}
    main, _, _ = S.parse('withdraw 2 "Large Red Potion"')
    assert main[0].opts == {"count": 2, "item": "Large Red Potion"}
    with pytest.raises(S.ScriptError, match="write it as"):
        S.parse("buy Milkfish")


def test_parse_sell_and_deposit() -> None:
    main, _, _ = S.parse("sell Milkfish")
    assert main[0].opts == {"item": "Milkfish", "count": None}
    main, _, _ = S.parse("sell Milkfish 20")
    assert main[0].opts == {"item": "Milkfish", "count": 20}
    main, _, _ = S.parse("sell Milkfish shard_count")
    assert main[0].opts == {"item": "Milkfish", "count": "shard_count"}
    with pytest.raises(S.ScriptError, match="write it as"):
        S.parse("sell")


def test_parse_breakdown() -> None:
    main, _, _ = S.parse('breakdown 10 "Bow of chaser"')
    assert main[0].opts == {"count": 10, "item": "Bow of chaser"}
    main, _, _ = S.parse('breakdown weapon_count "Bow of chaser"')
    assert main[0].opts == {"count": "weapon_count", "item": "Bow of chaser"}
    main, _, _ = S.parse('breakdown "Bow of chaser"')
    assert main[0].opts == {"item": "Bow of chaser", "count": None}
    main, _, _ = S.parse("breakdown")
    assert main[0].opts == {"item": None, "count": None}


def test_parse_make_crystals_and_enhance() -> None:
    main, _, _ = S.parse("make_crystals weapon 2")
    assert main[0].opts == {"kind": "weapon", "level": 2, "count": None}
    main, _, _ = S.parse("make_crystals weapon 2 5 where=gang")
    assert main[0].opts == {"kind": "weapon", "level": 2, "count": 5, "where": "gang"}
    main, _, _ = S.parse("enhance check where=gang up_to=5")
    assert main[0].opts == {"check": True, "where": "gang", "up_to": 5}


def test_parse_choose_text_and_pattern() -> None:
    assert S.parse("choose Tulip City")[0][0].opts["pattern"] == "Tulip\\ City"
    assert S.parse("choose /Tulip/")[0][0].opts["pattern"] == "Tulip"
    with pytest.raises(S.ScriptError, match="choose what"):
        S.parse("choose")
    with pytest.raises(S.ScriptError, match="bad pattern"):
        S.parse("choose /[/")


def test_parse_walk() -> None:
    assert S.parse("walk 5 6")[0][0].opts["cell"] == (5, 6)
    assert S.parse("walk 5,6")[0][0].opts["cell"] == (5, 6)
    with pytest.raises(S.ScriptError, match="walk x y"):
        S.parse("walk 5")


def test_parse_key_and_hold() -> None:
    main, _, _ = S.parse("key a")
    assert main[0].opts == {"key": "a", "ms": 60}
    main, _, _ = S.parse("key A 100")
    assert main[0].opts == {"key": "a", "ms": 100}
    with pytest.raises(S.ScriptError, match="which key"):
        S.parse("key")
    main, _, _ = S.parse("hold w 2")
    assert main[0].opts == {"key": "w", "secs": 2.0}
    with pytest.raises(S.ScriptError, match="hold key seconds"):
        S.parse("hold w")


def test_parse_wait() -> None:
    assert S.parse("wait 2.5")[0][0].opts["secs"] == 2.5
    with pytest.raises(S.ScriptError, match="must be a number"):
        S.parse("wait soon")


# ---------------------------------------------------------------- parse: farm
def test_parse_farm_no_options() -> None:
    assert S.parse("farm")[0][0].opts == {}


def test_parse_farm_numbers_and_map() -> None:
    opts = S.parse("farm map=5121 minutes=5 kills=10")[0][0].opts
    assert opts["map"] == 5121 and opts["minutes"] == 5.0 and opts["kills"] == 10.0


def test_parse_farm_area_is_normalised() -> None:
    assert S.parse("farm area=5,4,1,2")[0][0].opts["area"] == [1, 2, 5, 4]
    with pytest.raises(S.ScriptError, match="four numbers"):
        S.parse("farm area=1,2,3")


def test_parse_farm_bad_option() -> None:
    with pytest.raises(S.ScriptError, match="doesn't know"):
        S.parse("farm bogus=1")


def test_parse_farm_bad_patrol_and_elites() -> None:
    with pytest.raises(S.ScriptError, match="patrol is"):
        S.parse("farm patrol=sprint")
    with pytest.raises(S.ScriptError, match="elites is"):
        S.parse("farm elites=maybe")
    assert S.parse("farm patrol=short elites=avoid")[0][0].opts["patrol"] == "short"


def test_parse_farm_bad_name_pattern() -> None:
    with pytest.raises(S.ScriptError, match="valid name pattern"):
        S.parse("farm only=[a-z")


def test_parse_farm_unknown_map() -> None:
    with pytest.raises(S.ScriptError, match="unknown map"):
        S.parse("farm map=nowhere minutes=1")


def test_parse_farm_until_takes_the_rest_of_the_line() -> None:
    opts = S.parse("farm minutes=5 until=kills >= 100")[0][0].opts
    assert opts["minutes"] == 5.0 and opts["until"] is not None
    with pytest.raises(S.ScriptError, match="until= needs a condition"):
        S.parse("farm until=")


# ---------------------------------------------------------------- parse: say / end_at
def test_parse_say_splits_out_expressions() -> None:
    parts = S.parse("say hello {kills} world")[0][0].opts["parts"]
    assert len(parts) == 3 and parts[0] == "hello " and parts[2] == " world"
    assert not isinstance(parts[1], str)


@pytest.mark.parametrize("word", ["start", "safe", "hearthstone", "here"])
def test_parse_end_at_words(word: str) -> None:
    assert S.parse("end_at " + word)[0][0].opts["end"] == (word,)


def test_parse_end_at_map_and_cell() -> None:
    assert S.parse("end_at 5121 at 1,2")[0][0].opts["end"] == ("place", 5121, (1, 2))


def test_parse_end_at_bad() -> None:
    with pytest.raises(S.ScriptError, match="end_at takes"):
        S.parse("end_at nowhereland")


# ---------------------------------------------------------------- check()
@pytest.mark.parametrize("text", ["wait 1", "repeat 3\nwait 1\nend", "sub a\nsay b\nend\ncall a",
                                  "on_stop\nstop\nend", "if kills > 1\nsay a\nelse\nsay b\nend",
                                  "repeat 2\nif kills > 1\nbreak\nend\nend"])
def test_check_accepts_good_scripts(text: str) -> None:
    assert S.check(text) is None


def test_check_reports_bad_scripts() -> None:
    msg = S.check("frobnicate")
    assert msg and "unknown command" in msg and "line 1" in msg


def test_login_is_a_first_line_directive() -> None:
    assert S.login_target('login "Hero - S1"\nfarm minutes=1') == "Hero - S1"
    assert S.login_target('login "Hero - S2"\nfarm minutes=1') == "Hero - S2"
    assert S.login_target('set enhancer_char = "Hero - S1"\nlogin "{enhancer_char}"') == "Hero - S1"
    assert S.login_target('set enhancer_char = "Hero - S2"\nswitch_character "{enhancer_char}"') == "Hero - S2"
    assert S.check('farm minutes=1\nlogin "Hero - S1"') is None
    assert S.check('sub again\nlogin Hero\nend') is None
    assert S.check('repeat 2\nswitch_character "Hero - S2"\nfarm minutes=5\nend') is None


def test_login_target_does_not_replace_unknown_character_with_other_account_character(monkeypatch: pytest.MonkeyPatch) -> None:
    from mistworldfarmer import settings
    monkeypatch.setattr(settings, "profiles", lambda: ["asta--S2--4118"])
    monkeypatch.setattr(settings, "automatic_login_profiles", lambda: [("asta--S2--4118", "user@example.com")])
    script_text = 'set account_email = "user@example.com"\nset enhancer_char = "nnatsu"\nlogin "nnatsu"\n'
    assert S.login_target(script_text) == "nnatsu"
    assert S.login_target('set account_email = "user@example.com"\nlogin "user@example.com"\n') == settings.profile_display("asta--S2--4118")


def test_check_reports_the_offending_line() -> None:
    msg = S.check("wait 1\nwait two")
    assert msg and "line 2" in msg


# ---------------------------------------------------------------- Runner: names / value
def test_names_reports_the_world() -> None:
    bot = FakeBot(kills=7, minutes=2.5)
    run = S.Runner(as_bot(bot), "")
    names = run.names()
    assert names["kills"] == 7 and names["minutes"] == 2.5
    assert names["hp"] == 50 and names["maxhp"] == 100 and names["hp_pct"] == 50.0
    assert names["mp"] == 20 and names["maxmp"] == 40 and names["mp_pct"] == 50.0
    assert names["level"] == 10
    assert names["map"] == 5121 and names["map_name"] == "Wolf Prairie"
    assert (names["x"], names["y"]) == (1, 2)
    assert isinstance(names["monsters"], S._Lazy)


def test_names_uses_mp_now_when_the_game_answers() -> None:
    bot = FakeBot(mps=(10, 10))
    names = S.Runner(as_bot(bot), "").names()
    assert names["mp"] == 10 and names["mp_pct"] == 100.0


def test_value_works_out_a_lazy_monsters_count() -> None:
    bot = FakeBot(targets=[1, 2, 3])
    run = S.Runner(as_bot(bot), "")
    assert run.value(S.compile_expr("monsters", 1), 1) == 3


def test_names_reads_the_tally_results() -> None:
    class Tally:
        def result(self) -> dict[str, Any]:
            return {"arnebia": 12, "contribution": 34, "experience": 500, "levels": 2,
                    "picked": {"Green Shard": 3, "Ruby Shard": 2, "Bread": 7}}       # thrown ones still count

    names = S.Runner(as_bot(FakeBot(tally=Tally())), "").names()
    assert names["arnebia_gained"] == 12 and names["contribution_gained"] == 34
    assert names["xp_gained"] == 500 and names["levels_gained"] == 2
    assert names["shards_gained"] == 5


# ---------------------------------------------------------------- Runner: bag()
def test_bag_counts_an_exact_match() -> None:
    run = S.Runner(as_bot(FakeBot()), "")
    assert run.funcs()["bag"]("Milkfish") == 3


def test_bag_falls_back_to_a_substring_match() -> None:
    run = S.Runner(as_bot(FakeBot()), "")
    assert run.funcs()["bag"]("fish") == 4


def test_bag_returns_zero_when_the_read_fails() -> None:
    run = S.Runner(as_bot(FakeBot(bag={"error": "no bag"})), "")
    assert run.funcs()["bag"]("Milkfish") == 0


def test_bag_refined_and_unrefined() -> None:
    eq = [
        {"name": "Refined  Bow of chaser; common  (bound) ", "equipped": 0, "count": 1},
        {"name": "Bow of chaser +5", "equipped": 0, "count": 1},
        {"name": "11; Bow of chaser; sophisticated ", "equipped": 0, "count": 1},
        {"name": "Bow of chaser; common ", "equipped": 0, "count": 1},
        {"name": "Hero Helmet", "equipped": 1, "count": 1},
    ]
    bot = FakeBot(equipment=eq)
    runner = S.Runner(as_bot(bot), "")
    assert runner.funcs()["bag_refined"]("Bow of chaser") == 3
    assert runner.funcs()["bag_unrefined"]("Bow of chaser") == 1

    expr_ref = S.compile_expr('bag_refined("Bow of chaser")', 1)
    assert runner.value(expr_ref, 1) == 3
    expr_unref = S.compile_expr('bag_unrefined("Bow of chaser")', 1)
    assert runner.value(expr_unref, 1) == 1

    main, _, _ = S.parse('set r = bag_refined("Bow of chaser")\nset u = bag_unrefined("Bow of chaser")')
    assert len(main) == 2


def test_storehouse_count_expr(monkeypatch: pytest.MonkeyPatch) -> None:
    bot = FakeBot()
    monkeypatch.setattr(S.town, "storehouse_count", lambda b, item="", storehouse=None: 25 if storehouse == "Soul Storehouse" else 10)
    runner = S.Runner(as_bot(bot), "")
    expr1 = S.compile_expr('storehouse_count("Bow of chaser", "Soul Storehouse")', 1)
    assert runner.value(expr1, 1) == 25
    expr2 = S.compile_expr('storehouse("Bow of chaser")', 1)
    assert runner.value(expr2, 1) == 10


# ---------------------------------------------------------------- Runner: running blocks
def test_run_set_and_say() -> None:
    bot = FakeBot()
    S.Runner(as_bot(bot), "set n = 2\nsay n is {n + 1}").run()
    assert ("n is 3", True) in bot.logs


def test_run_if_elif_else_picks_the_matching_branch() -> None:
    bot = FakeBot(kills=3)
    S.Runner(as_bot(bot), "if kills > 5\nsay many\nelif kills > 2\nsay some\nelse\nsay few\nend").run()
    assert "some" in loglines(bot) and "many" not in loglines(bot)


def test_run_while_loops_until_false() -> None:
    bot = FakeBot()
    run = S.Runner(as_bot(bot), "set i = 0\nwhile i < 3\nset i = i + 1\nend")
    run.run()
    assert run.vars["i"] == 3
    assert any(c[0] == "sleep" for c in bot.calls)


def test_run_repeat_breaks_out() -> None:
    bot = FakeBot()
    run = S.Runner(as_bot(bot), "set i = 0\nrepeat 5\nset i = i + 1\nif i >= 2\nbreak\nend\nend")
    run.run()
    assert run.vars["i"] == 2


def test_run_calls_a_sub() -> None:
    bot = FakeBot()
    run = S.Runner(as_bot(bot), "sub add\nset n = n + 1\nend\nset n = 0\ncall add\ncall add")
    run.run()
    assert run.vars["n"] == 2


def test_run_on_stop_runs_after_a_normal_end() -> None:
    bot = FakeBot()
    S.Runner(as_bot(bot), "on_stop\nsay bye\nend\nsay hi").run()
    assert "bye" in loglines(bot) and "hi" in loglines(bot)
    assert bot.watches == []


def test_run_stop_ends_the_script_and_still_runs_on_stop() -> None:
    bot = FakeBot()
    S.Runner(as_bot(bot), "on_stop\nsay bye\nend\nstop all done").run()
    assert "all done" in loglines(bot) and "bye" in loglines(bot)


def test_run_stop_when_registers_a_watch() -> None:
    bot = FakeBot(kills=3)
    run = S.Runner(as_bot(bot), "stop_when kills >= 10 : too many\nsay ok")
    run.run()
    assert len(bot.watches) == 1
    cond, message = bot.watches[0]
    assert message == "too many" and cond() is False


def test_run_stop_when_defaults_its_message() -> None:
    bot = FakeBot()
    S.Runner(as_bot(bot), "stop_when kills >= 10").run()
    assert "stop rule" in bot.watches[0][1]


def _raises(exc: BaseException) -> Callable[..., NoReturn]:
    def fail(*_args: object, **_kwargs: object) -> NoReturn:
        raise exc
    return fail


Prepare = Callable[[pytest.MonkeyPatch, "FakeBot", S.Runner], object]   # what a failing command test sets up


def _failing(module: types.ModuleType, name: str, message: str) -> Prepare:
    def prepare(monkeypatch: pytest.MonkeyPatch, _bot: FakeBot, _runner: S.Runner) -> None:
        monkeypatch.setattr(module, name, _raises(Stopped(message)))
    return prepare


DISPATCH_ERRORS: list[tuple[str, str, Prepare, str]] = [
    ("go", "go dungeon active volcano",
     lambda monkeypatch, _bot, _runner: monkeypatch.setattr(S.dungeons, "find", stand_in(S.dungeons.find, lambda name: None)),
     "no known entrance for the dungeon active volcano"),
    ("talk", "talk Bob",
     lambda monkeypatch, bot, _runner: monkeypatch.setattr(bot, "talk", stand_in(bot.talk, lambda npc, cell=None: False)),
     "couldn't talk to Bob"),
    ("follow", "follow Bob", _failing(S.follow, "follow", "lost sight of Bob"), "lost sight of Bob"),
    ("come", "come Bob", _failing(S.follow, "come_to", "lost sight of Bob"), "lost sight of Bob"),
    ("visit", "visit storehouse",
     _failing(S.town, "visit", "I don't know where to find a storehouse"), "I don't know where to find a storehouse"),
    ("buy", "buy 2 Milkfish", _failing(S.town, "buy", "I don't know which shop sells Milkfish"),
     "I don't know which shop sells Milkfish"),
    ("sell", "sell Milkfish", _failing(S.town, "sell", "I don't know who buys Milkfish"),
     "I don't know who buys Milkfish"),
    ("choose", "choose Cake",
     lambda monkeypatch, bot, _runner: monkeypatch.setattr(bot, "choose", stand_in(bot.choose, lambda pattern: None)),
     'no menu entry like "Cake"'),
    ("gem_maker", "gem_maker", lambda _monkeypatch, bot, _runner: setattr(bot, "p", {}),
     "set it up first: Tools, Gem Maker"),
]


@pytest.mark.parametrize("name, text, prepare, message", DISPATCH_ERRORS,
                         ids=[row[0] for row in DISPATCH_ERRORS])
def test_each_script_command_reports_its_failure(monkeypatch: pytest.MonkeyPatch, name: str, text: str, prepare: Prepare, message: str) -> None:
    """Every dispatch branch that can fail tells the player why, instead of silently carrying on."""
    bot = FakeBot()
    runner = S.Runner(as_bot(bot), text)          # parse first: go dungeon needs the real entrance table
    prepare(monkeypatch, bot, runner)
    with pytest.raises(Stopped) as caught:
        runner.run()
    assert str(caught.value) == message


def test_run_commands_reach_the_bot() -> None:
    bot = FakeBot()
    switches: list[str] = []
    bot.switch_character = lambda target: switches.append(target)
    script = "\n".join(["login \"Hero - S1\"", "switch_character \"Hero - S2\"",
                        "travel 5121 at 5,6", "go 5121 to Bob", "talk Bob", "choose Tulip",
                        "walk 3 4", "key a 100", "hold w 1", "heal", "hearthstone", "end_at start"])
    S.Runner(as_bot(bot), script).run()
    calls = bot.calls
    assert switches == ["Hero - S1", "Hero - S2"]
    assert ("travel", 5121, (5, 6)) in calls
    assert ("go", 5121, None, "Bob", False) in calls
    assert ("talk", "Bob", None) in calls
    assert ("choose", "Tulip") in calls
    assert ("walk_to", (3, 4)) in calls
    assert ("key", "a", 100) in calls
    assert ("hold", "w") in calls and ("let_go", "w") in calls
    assert ("potion", "hp") in calls and ("drink", "hp", "Red Potion", "4") in calls
    assert ("go_home",) in calls
    assert bot.end_place == ("start",)


def test_run_farm_passes_its_options() -> None:
    bot = FakeBot()
    S.Runner(as_bot(bot), "farm map=5121 minutes=5 kills=10 area=1,2,3,4").run()
    kind, mid, kw = bot.calls[0]
    assert kind == "farm" and mid == 5121
    assert kw["minutes"] == 5.0 and kw["kills"] == 10.0 and kw["area"] == [1, 2, 3, 4]
    assert kw["until"] is None


def test_run_farm_until_passes_a_callable() -> None:
    bot = FakeBot(kills=1)
    S.Runner(as_bot(bot), "farm until=kills >= 3").run()
    until = bot.calls[0][2]["until"]
    assert until() is False
    bot.kills = 4
    assert until() is True


def test_a_farm_already_done_is_skipped_trip_and_all() -> None:
    bot = FakeBot(kills=4)
    S.Runner(as_bot(bot), "farm map=5121 until=kills >= 3\nfarm map=5361").run()
    farms = [c for c in bot.calls if c[0] == "farm"]
    assert [c[1] for c in farms] == [5361]
    assert ("not farming Wolf Prairie (5121): kills >= 3 is already true", False) in bot.logs


def test_a_repeat_with_every_farm_done_stops() -> None:
    bot = FakeBot(kills=4)
    with pytest.raises(Stopped, match="every farm of the script is already done"):
        S.Runner(as_bot(bot), "repeat\n  farm map=5121 until=kills >= 3\nend").run()
    assert not [c for c in bot.calls if c[0] == "farm"]


def test_drop_left_is_the_minutes_the_sheet_says_or_minus_one() -> None:
    bot = FakeBot()
    r = S.Runner(as_bot(bot), "say {drop_left}")
    r.run()
    assert bot.logs[-2][0] == "-1"               # no sheet reading of it yet
    bot.mev["sheet"] = {"level": 10, "mp": 20, "maxmp": 40, "drop_seconds": 14460, "age": 60}
    S.Runner(as_bot(bot), "say {drop_left}").run()
    assert bot.logs[-2][0] == "240"


def test_drop_left_asks_for_the_sheet_once_a_minute_at_most() -> None:
    bot = FakeBot()
    asked: list[bool] = []

    def ask_sheet(force: bool = False) -> dict[str, Any] | None:
        asked.append(force)
        return {"drop_seconds": 3600, "age": 0}
    bot.ask_sheet = ask_sheet  # type: ignore[attr-defined]
    r = S.Runner(as_bot(bot), "say {drop_left}\nsay {drop_left}")
    r.run()
    assert asked == [True]                       # the second look within the minute asks nothing
    assert [line for line, _s in bot.logs[:2]] == ["60", "-1"]


# ---------------------------------------------------------------- Runner: error paths
def test_value_unknown_name_stops_the_script() -> None:
    with pytest.raises(Stopped, match="has no value yet"):
        S.Runner(as_bot(FakeBot()), "say {nope}").run()


def test_value_division_by_zero_stops_the_script() -> None:
    with pytest.raises(Stopped):
        S.Runner(as_bot(FakeBot()), "say {1 / 0}").run()


def test_value_text_multiplication_stops_the_script() -> None:
    with pytest.raises(Stopped):
        S.Runner(as_bot(FakeBot()), "say {'a' * 3}").run()


def test_runner_leaves_after_three_respawns(monkeypatch: pytest.MonkeyPatch) -> None:
    bot = FakeBot()

    def step(node: Node) -> None:
        raise Respawned

    run = S.Runner(as_bot(bot), "wait 1")
    monkeypatch.setattr(run, "step", step)
    with pytest.raises(Stopped, match="died every time"):
        run.run()


# ---------------------------------------------------------------- resource limits
def test_compile_expr_rejects_too_many_parts() -> None:
    with pytest.raises(S.ScriptError, match="too complex"):
        S.compile_expr(" + ".join(["1"] * 400), 1)


def test_compile_expr_rejects_too_long_text() -> None:
    with pytest.raises(S.ScriptError, match="too long"):
        S.compile_expr("1" + " + 1" * 2000, 1)


def test_compile_expr_rejects_a_huge_integer() -> None:
    with pytest.raises(S.ScriptError, match="too large"):
        S.compile_expr("9" * 2000, 1)


def test_parse_rejects_deeply_nested_blocks() -> None:
    script = "\n".join(["if kills > 1"] * (S.MAX_BLOCK_DEPTH + 5) + ["say x"]
                       + ["end"] * (S.MAX_BLOCK_DEPTH + 5))
    with pytest.raises(S.ScriptError, match="nested too deeply"):
        S.parse(script)


def test_parse_rejects_a_self_calling_sub() -> None:
    with pytest.raises(S.ScriptError, match="recursion"):
        S.parse("sub a\ncall a\nend")


def test_parse_rejects_mutual_recursion() -> None:
    with pytest.raises(S.ScriptError, match="recursion"):
        S.parse("sub a\ncall b\nend\nsub b\ncall a\nend")


def test_parse_rejects_a_too_long_script(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(S, "MAX_SCRIPT", 20)
    with pytest.raises(S.ScriptError, match="too long"):
        S.parse("wait 1\nsay a much longer line than twenty characters")


def test_value_rejects_a_huge_number() -> None:
    run = S.Runner(as_bot(FakeBot()), "")
    run.vars["big"] = 2 ** (S.MAX_INT_BITS + 1)
    with pytest.raises(S.Stopped, match="number grew too large"):
        run.value(S.compile_expr("big", 1), 1)


def test_value_rejects_a_huge_string() -> None:
    run = S.Runner(as_bot(FakeBot()), "")
    run.vars["big"] = "a" * (S.MAX_TEXT + 1)
    with pytest.raises(S.Stopped, match="text grew too large"):
        run.value(S.compile_expr("big", 1), 1)


def test_stop_when_in_a_loop_adds_one_watcher() -> None:
    bot = FakeBot()
    S.Runner(as_bot(bot), "repeat 5\nstop_when kills >= 1\nend").run()
    assert len(bot.watches) == 1


def test_calls_are_bounded_at_run_time() -> None:
    lines: list[str] = []
    for i in range(S.MAX_CALL_DEPTH + 10):
        lines.append("sub s%d" % i)
        lines.append("call s%d" % (i + 1) if i < S.MAX_CALL_DEPTH + 9 else "say end")
        lines.append("end")
    lines.append("call s0")
    with pytest.raises(S.Stopped, match="nested more than"):
        S.Runner(as_bot(FakeBot()), "\n".join(lines)).run()


def test_parse_keep_drop_takes_minutes_only() -> None:
    assert S.parse("keep_drop 60")[0][0].opts["minutes"] == 60
    for bad in ("keep_drop", "keep_drop an hour", "keep_drop 5000"):
        with pytest.raises(S.ScriptError):
            S.parse(bad)


def test_parse_keep_level_takes_experience_only() -> None:
    assert S.parse("keep_level 100000")[0][0].opts["xp"] == 100000
    assert S.parse("keep_level 1,500,000")[0][0].opts["xp"] == 1500000
    assert S.parse("keep_level 0")[0][0].opts["xp"] == 0           # no such stop this run
    for bad in ("keep_level", "keep_level lots", "keep_level -5", "keep_level 3000000000"):
        with pytest.raises(S.ScriptError):
            S.parse(bad)


def test_keep_level_sets_this_runs_goal() -> None:
    b = FakeBot()
    S.Runner(as_bot(b), "keep_level 250000").run()
    assert vars(b)["level_keep"] == 250000


def test_arnebia_variable_and_keep_reserve() -> None:
    b = FakeBot(bag=[{"name": "Arnebia", "count": 125000}])
    r = S.Runner(as_bot(b), "set keep_arnebia = 50000\nif arnebia > 100000\n  set ok = 1\nend")
    r.run()
    assert r.vars.get("ok") == 1
    assert r.names()["arnebia"] == 125000


def test_variable_count_in_commands(monkeypatch: pytest.MonkeyPatch) -> None:
    b = FakeBot()
    bought: list[tuple[Any, ...]] = []
    withdrawn: list[tuple[Any, ...]] = []
    deposited: list[tuple[Any, ...]] = []
    broken: list[tuple[Any, ...]] = []
    monkeypatch.setattr("mistworldfarmer.engine.town.buy", lambda bot, item, n: bought.append((item, n)))
    monkeypatch.setattr("mistworldfarmer.engine.town.withdraw", lambda bot, item, n: withdrawn.append((item, n)))
    monkeypatch.setattr("mistworldfarmer.engine.town.deposit", lambda bot, item, n: deposited.append((item, n)))
    monkeypatch.setattr("mistworldfarmer.engine.town.breakdown", lambda bot, item, n: broken.append((item, n)))

    script_text = """
    set weapon_count = 10
    set shard_count = weapon_count * 4
    buy weapon_count "Bow of chaser"
    buy shard_count "Weapon Enhance Crystal Shard"
    withdraw weapon_count "Bow of chaser"
    deposit weapon_count "Bow of chaser"
    breakdown weapon_count "Bow of chaser"
    """
    r = S.Runner(as_bot(b), script_text)
    r.run()
    assert bought == [("Bow of chaser", 10), ("Weapon Enhance Crystal Shard", 40)]
    assert withdrawn == [("Bow of chaser", 10)]
    assert deposited == [("Bow of chaser", 10)]
    assert broken == [("Bow of chaser", 10)]


def test_counts_includes_backpack_equipment() -> None:
    from mistworldfarmer.engine import town

    class Link:
        def json(self, line: str):
            if line == "mem bag":
                return [{"name": "Arnebia", "count": 1000}]
            if line == "mem equipment":
                return [
                    {"name": "Bow of chaser", "equipped": 0},
                    {"name": "Bow of chaser +5", "equipped": 0},
                    {"name": "Hero Helmet", "equipped": 1},  # equipped on character: ignored
                ]
            return []

    class DummyBot:
        def __init__(self):
            self.a = Link()

    cnts = town.counts(DummyBot())
    assert cnts.get("arnebia") == 1000
    assert cnts.get("bow of chaser") == 2
    assert cnts.get("bow of chaser +5") == 1
    assert "hero helmet" not in cnts


def test_item_row_prioritizes_unenhanced_item() -> None:
    from mistworldfarmer.engine import crafting

    class DummyBot:
        def dialog(self):
            return {
                "ok": True,
                "open": 1,
                "top": {
                    "rows": [
                        [{"text": "11; Bow of chaser; sophisticated | enhancement level: 5"}],
                        [{"text": "12; Bow of chaser"}],
                    ]
                }
            }
        def entry_texts(self, e):
            t = e.get("text")
            return [t] if t else []

    bot = DummyBot()
    # When target=5, it must bypass the +5 bow and pick row 1 (the +0 bow)
    e, level = crafting._item_row(bot, "Bow of chaser", target=5)
    assert e is not None
    assert level == 0
    assert "12; Bow of chaser" in bot.entry_texts(e)[0]

    # When all bows are +5, it returns the +5 bow
    class AllDoneBot:
        def dialog(self):
            return {
                "ok": True,
                "open": 1,
                "top": {
                    "rows": [
                        [{"text": "11; Bow of chaser; sophisticated | enhancement level: 5"}],
                    ]
                }
            }
        def entry_texts(self, e):
            t = e.get("text")
            return [t] if t else []

    e2, level2 = crafting._item_row(AllDoneBot(), "Bow of chaser", target=5)
    assert e2 is not None
    assert level2 == 5


def test_arnebia_settings_load_save(tmp_path) -> None:
    from mistworldfarmer.gui import arnebia

    script_path = str(tmp_path / "arnebia_transfer.mwf")
    with open(script_path, "w", encoding="utf-8") as f:
        f.write("set weapon_count = 5\nset shard_count = 20\nset enhance_up_to = 6\nset spend_arnebia = 500000\nset enhance_where = \"other_gang\"\nset gang_name = \"99\"\n")

    cfg = arnebia.load_settings(script_path)
    assert cfg["weapon_count"] == 5
    assert cfg["shard_count"] == 20
    assert cfg["enhance_up_to"] == 6
    assert cfg["enhance_where"] == "other_gang"
    assert cfg["gang_name"] == "99"

    new_cfg = {
        "weapon_count": 15,
        "shard_count": 60,
        "enhance_up_to": 7,
        "enhance_where": "gang",
        "gang_name": "",
    }
    arnebia.save_settings(script_path, new_cfg)
    loaded = arnebia.load_settings(script_path)
    assert loaded["weapon_count"] == 15
    assert loaded["shard_count"] == 60
    assert loaded["enhance_up_to"] == 7
    assert loaded["enhance_where"] == "gang"
    assert loaded["gang_name"] == ""


def test_storehouse_deposit_withdraw_script(monkeypatch: pytest.MonkeyPatch) -> None:
    b = FakeBot()
    withdrawn: list[tuple[Any, ...]] = []
    deposited: list[tuple[Any, ...]] = []
    monkeypatch.setattr("mistworldfarmer.engine.town.withdraw", lambda bot, item, n, storehouse=None: withdrawn.append((item, n, storehouse)) or n)
    monkeypatch.setattr("mistworldfarmer.engine.town.deposit", lambda bot, item, n, storehouse=None: deposited.append((item, n, storehouse)) or (n if n is not None else 10))

    script_text = """
    deposit "Bow of chaser" at="Soul Storehouse"
    deposit 5 "Bow of chaser" at="Soul Storehouse"
    withdraw 10 "Bow of chaser" from="Soul Storehouse"
    deposit "Weapon Enhance Crystal Shard" at="Ansible Space-Time Storehouse"
    """
    r = S.Runner(as_bot(b), script_text)
    r.run()
    assert deposited == [
        ("Bow of chaser", None, "Soul Storehouse"),
        ("Bow of chaser", 5, "Soul Storehouse"),
        ("Weapon Enhance Crystal Shard", None, "Ansible Space-Time Storehouse"),
    ]
    assert withdrawn == [
        ("Bow of chaser", 10, "Soul Storehouse"),
    ]


def test_enhance_done_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    b = FakeBot()
    monkeypatch.setattr("mistworldfarmer.engine.crafting.enhance", lambda bot, cfg, check: "done")
    script_text = """
    enhance
    set finished = enhance_done
    """
    r = S.Runner(as_bot(b), script_text)
    r.run()
    assert r.vars["finished"] is True
    assert r.vars["enhance_result"] == "done"


def test_enhance_protect_default_never(monkeypatch: pytest.MonkeyPatch) -> None:
    b = FakeBot()
    captured_cfg: dict[str, Any] = {}
    monkeypatch.setattr("mistworldfarmer.engine.crafting.enhance", lambda bot, cfg, check: captured_cfg.update(cfg) or "done")
    r = S.Runner(as_bot(b), "enhance")
    r.run()
    assert captured_cfg.get("protect") == "never"

    captured_cfg.clear()
    r2 = S.Runner(as_bot(b), 'set enhance_protect = "always"\nenhance')
    r2.run()
    assert captured_cfg.get("protect") == "always"

    captured_cfg.clear()
    r3 = S.Runner(as_bot(b), 'enhance protect=never up_to=7')
    r3.run()
    assert captured_cfg.get("protect") == "never"
    assert captured_cfg.get("up_to") == 7


def test_dynamic_target_weapon_and_crystals(monkeypatch: pytest.MonkeyPatch) -> None:
    b = FakeBot()
    made_crystals: list[tuple[str, int, int, str]] = []
    bought: list[tuple[str, int]] = []
    deposited: list[tuple[str, int | None, str | None]] = []

    monkeypatch.setattr("mistworldfarmer.engine.crafting.make_crystals",
                        lambda bot, kind, level, count, where: made_crystals.append((kind, level, count, where)))
    monkeypatch.setattr("mistworldfarmer.engine.town.buy",
                        lambda bot, item, count: bought.append((item, count)))
    monkeypatch.setattr("mistworldfarmer.engine.town.deposit",
                        lambda bot, item, count, storehouse=None: deposited.append((item, count, storehouse)) or 1)

    script_text = """
    set gear_level = 30
    set character_class = "Hunter"
    set target_weapon = default_weapon(gear_level, character_class)
    set crystal_level = 2
    make_crystals weapon crystal_level 10
    buy 5 target_weapon
    deposit target_weapon at="Soul Storehouse"
    """
    r = S.Runner(as_bot(b), script_text)
    r.run()

    assert r.vars["target_weapon"] == "Bow of chaser"
    assert made_crystals == [("Weapon", 2, 10, "gang")]
    assert bought == [("Bow of chaser", 5)]
    assert deposited == [("Bow of chaser", None, "Soul Storehouse")]


def test_arnebia_settings_smart_class(tmp_path: Any) -> None:
    from mistworldfarmer.gui.arnebia import load_settings, save_settings
    script_file = tmp_path / "test_arnebia.mwf"
    initial_text = """
    set weapon_count = 10
    set shard_count = 40
    set enhance_up_to = 5
    """
    script_file.write_text(initial_text, encoding="utf-8")

    cfg = load_settings(str(script_file))
    assert cfg["gear_level"] == 30
    assert cfg["character_class"] == "auto"
    assert cfg["enhancer_char"] == ""
    assert cfg["breaker_char"] == ""
    assert cfg["server"] == "S2"
    assert cfg["relay_type"] == "direct"

    cfg["gear_level"] = 15
    cfg["character_class"] = "Warrior"
    cfg["target_weapon"] = "iron sword"
    cfg["crystal_level"] = 1
    cfg["account_email"] = "test@example.com"
    save_settings(str(script_file), cfg)

    reloaded = load_settings(str(script_file))
    assert reloaded["gear_level"] == 15
    assert reloaded["character_class"] == "Warrior"
    assert reloaded["target_weapon"] == "iron sword"
    assert reloaded["crystal_level"] == 1
    assert reloaded["account_email"] == "test@example.com"







def test_a_stop_time_passed_while_the_run_was_busy_still_stops_it(monkeypatch: pytest.MonkeyPatch) -> None:
    # `clock == "04:30"` holds for one minute: a run busy all through it (an MP wait, logging back
    # in, a game opened again) farmed on until the daily stop
    import time
    from conftest import Clock
    began = time.mktime((2026, 11, 25, 23, 0, 0, 0, 0, -1))
    clock = Clock(began)
    bot = FakeBot()
    bot.started = began                          # type: ignore[attr-defined]
    bot.clock = clock                            # type: ignore[attr-defined]
    monkeypatch.setattr(S, "clock_for", returning(clock))
    S.Runner(as_bot(bot), 'stop_when clock == "04:30" : it is 04:30').run()
    cond, message = bot.watches[0]
    clock.advance(5 * 3600)                      # 04:00
    assert cond() is False
    clock.advance(55 * 60)                       # 04:55: the minute itself was missed
    assert cond() is True and message == "it is 04:30"


def test_a_stop_time_reached_later_in_a_hand_written_script_waits_for_its_own_minute(monkeypatch: pytest.MonkeyPatch) -> None:
    import time
    from conftest import Clock
    began = time.mktime((2026, 11, 25, 22, 40, 0, 0, 0, -1))
    clock = Clock(began + 25 * 60)                   # the line is reached at 23:05
    bot = FakeBot()
    bot.started = began                              # type: ignore[attr-defined]
    monkeypatch.setattr(S, "clock_for", returning(clock))
    S.Runner(as_bot(bot), 'stop_when clock == "23:00" : it is 23:00').run()
    cond, _message = bot.watches[0]
    assert cond() is False                           # not at once: tomorrow's 23:00


def test_arnebia_multi_enhancers_save_load_and_parse(tmp_path: Any) -> None:
    from mistworldfarmer.gui import arnebia

    script_file = tmp_path / "arnebia_transfer.mwf"
    arnebia.save_settings(str(script_file), {
        "account_email": "test@example.com",
        "breaker_char": "BrkOne",
        "breaker_shard_action": "sell",
        "enhancers": [
            {"name": "EnhOne", "enabled": True, "gear_level": 30, "enhance_up_to": 5, "keep_arnebia": 20000},
            {"name": "EnhSkip", "enabled": False, "gear_level": 45, "enhance_up_to": 6, "keep_arnebia": 50000},
            {"name": "EnhTwo", "enabled": True, "enhance_kind": "equipment", "gear_level": 60,
             "target_weapon": "bronze armor", "enhance_up_to": 7, "keep_arnebia": 10000,
             "enhance_where": "other_gang", "gang_name": "42"},
        ],
    })
    text = script_file.read_text(encoding="utf-8")
    _main, subs, _on_stop = S.parse(text)
    assert "transfer_one" in subs
    assert text.count("call transfer_one") == 2
    assert 'login "EnhOne"' in text
    assert 'set breaker_shard_action = "sell"' in text
    assert 'set enhance_kind = "equipment"' in text

    cfg = arnebia.load_settings(str(script_file))
    assert cfg["breaker_shard_action"] == "sell"
    assert [e["name"] for e in cfg["enhancers"]] == ["EnhOne", "EnhSkip", "EnhTwo"]
    assert cfg["enhancers"][1]["enabled"] is False
    assert cfg["enhancers"][2]["gear_level"] == 45
    assert cfg["enhancers"][2]["enhance_kind"] == "equipment"
    assert cfg["enhancers"][2]["target_weapon"] == "bronze armor"
    assert cfg["enhancers"][2]["gang_name"] == "42"
    assert cfg["enhancer_chars"] == ["EnhOne", "EnhTwo"]


def test_arnebia_dialog_enhancer_tab(tmp_path: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    wx = pytest.importorskip("wx")
    from mistworldfarmer.gui import arnebia

    script_file = tmp_path / "arnebia_transfer.mwf"
    monkeypatch.setattr(arnebia, "script_file_path", lambda: str(script_file))
    app = wx.App.Get() or wx.App(False)
    frame = wx.Frame(None)
    try:
        dlg = arnebia.ArnebiaTransferDialog(frame)
        try:
            assert dlg.nb.GetPageCount() == 2
            assert dlg.nb.GetPageText(0) == "General"
            assert dlg.nb.GetPageText(1) == "Enhancer"
            assert isinstance(dlg.breaker_char, wx.ComboBox)

            dlg.all_enhancers = [
                {"name": "Alpha", "email": dlg.account_email.GetValue(), "enabled": True, "gear_level": 30, "target_weapon": "Bow of chaser",
                 "enhance_up_to": 5, "keep_arnebia": 20000, "enhance_where": "gang", "gang_name": ""},
                {"name": "Beta", "email": dlg.account_email.GetValue(), "enabled": True, "gear_level": 45, "target_weapon": "Crossbow",
                 "enhance_up_to": 6, "keep_arnebia": 30000, "enhance_where": "city", "gang_name": ""},
            ]
            dlg._fill_enhancers(0)
            assert dlg.enhancer_list.GetCount() == 2
            dlg.toggle_enhancer(0)
            assert dlg.all_enhancers[0]["enabled"] is False
            assert "[Disabled]" in dlg.enhancer_list.GetString(0)
            dlg.move_enhancer(1)
            assert [e["name"] for e in dlg.all_enhancers] == ["Beta", "Alpha"]
            dlg.enhancer_list.SetSelection(0)
            dlg.remove_enhancer()
            assert [e["name"] for e in dlg.all_enhancers] == ["Alpha"]

            with arnebia.EnhancerEditor(dlg, default_email="one@example.com",
                                        auto_profiles=[("HeroA\x1fS2\x1f1", "one@example.com"),
                                                       ("HeroB\x1fS2\x1f2", "two@example.com")]) as ed:
                assert isinstance(ed.email_ctrl, wx.ComboBox)
                assert isinstance(ed.name_ctrl, wx.ComboBox)
                assert list(ed.name_ctrl.GetStrings()) == ["HeroA"]
                ed.email_ctrl.SetValue("two@example.com")
                ed.on_email_changed(wx.CommandEvent())
                assert list(ed.name_ctrl.GetStrings()) == ["HeroB"]
                assert hasattr(ed, "gear_level")
                assert hasattr(ed, "enhance_up_to")
                assert hasattr(ed, "keep_arnebia")
                assert hasattr(ed, "where")
        finally:
            dlg.Destroy()
    finally:
        frame.Destroy()
        wx.YieldIfNeeded()
        del app


def test_arnebia_per_email_enhancers_and_breakers_preserved(tmp_path: Any) -> None:
    from mistworldfarmer.gui import arnebia

    script_file = tmp_path / "arnebia_transfer.mwf"
    arnebia.save_settings(str(script_file), {
        "account_email": "one@example.com",
        "breaker_char": "BrkOne",
        "breakers_by_email": {"one@example.com": "BrkOne", "two@example.com": "BrkTwo"},
        "enhancers": [
            {"name": "EnhOne", "email": "one@example.com", "enabled": True, "gear_level": 30},
            {"name": "EnhTwo", "email": "two@example.com", "enabled": True, "gear_level": 45},
        ],
    })
    text = script_file.read_text(encoding="utf-8")
    assert 'set enhancer_char = "EnhOne"' in text
    assert 'set enhancer_char = "EnhTwo"' not in text

    cfg = arnebia.load_settings(str(script_file))
    assert cfg["breakers_by_email"] == {"one@example.com": "BrkOne", "two@example.com": "BrkTwo"}
    assert [(e["name"], e["email"]) for e in cfg["enhancers"]] == [
        ("EnhOne", "one@example.com"),
        ("EnhTwo", "two@example.com"),
    ]


def test_arnebia_save_settings_upgrades_outdated_script_for_equipment_shards(tmp_path: Any) -> None:
    from mistworldfarmer.gui import arnebia

    script_file = tmp_path / "arnebia_transfer.mwf"
    script_file.write_text(
        'set account_email = "one@example.com"\n'
        'set enhancer_char = "lella"\n'
        'set breaker_char = "nnoelle"\n'
        'set enhance_kind = "equipment"\n'
        'set target_weapon = "chaser Riding Boots"\n'
        'login "lella"\n'
        'sub transfer_one\n'
        '  make_crystals weapon crystal_level\n'
        'end\n',
        encoding="utf-8",
    )
    cfg = arnebia.load_settings(str(script_file))
    arnebia.save_settings(str(script_file), cfg)
    upgraded = script_file.read_text(encoding="utf-8")
    assert 'set shard_name = "Equipment Enhance Crystal Shard"' in upgraded
    assert "make_crystals equipment crystal_level" in upgraded
    assert 'set target_weapon = "chaser Riding Boots"' in upgraded


def test_christmas_tree_requirement_calculation() -> None:
    from mistworldfarmer.engine import events

    top = {
        "rows": [
            [{"options": ["Christmas Check-in for bound Diamonds"]}],
            [{"options": ["Blessing; Blessed 1/6 times today."]}],
            [{"options": ["Exchange 80,000 Arnebia requires 2 Christmas bauble today's exchanges: 0/2 times"]}],
            [{"options": ["Exchange eight sets of Gem Shards; requires 2 Christmas bauble today's exchanges: 1/2 times"]}],
            [{"options": ["Exchange 100 Large Red Potions; requires 1 Christmas bauble today's exchanges: 2/2 times"]}],
            [{"options": ["Exchange 20 Pet Rice Balls; requires 1 Thread today's exchanges: 0/2 times"]}],
            [{"options": ["Exchange 20 Small Pliers; requires 1 Thread today's exchanges: 1/2 times"]}],
        ]
    }
    need_b, need_t, rewards, bless_prog, has_checkin = events._parse_tree_exchanges(top)
    assert has_checkin is True
    assert bless_prog == (1, 6)
    assert need_b == 6   # 2*2 + 2*1 + 1*0
    assert need_t == 3   # 1*2 + 1*1
    assert len(rewards) == 5
    assert events._cooldown_seconds_from_said(["Please wait 42 minutes before blessing again."]) == 42 * 60


def test_events_dialog_christmas_selection_and_multi_save(tmp_path: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    wx = pytest.importorskip("wx")
    from mistworldfarmer.gui import events as gui_events

    multi_path = tmp_path / "multi_events.mwf"
    monkeypatch.setattr(gui_events, "_multi_events_path", lambda: str(multi_path))
    monkeypatch.setattr(gui_events.settings, "automatic_login_profiles",
                        lambda: [("HeroOne\x1fS2\x1f1", "a@b.com"), ("HeroTwo\x1fS2\x1f2", "a@b.com")])

    app = wx.App.Get() or wx.App(False)
    frame = wx.Frame(None)
    try:
        dlg = gui_events.EventsDialog(frame, "HeroOne\x1fS2\x1f1")
        try:
            assert list(dlg.event_choice.GetStrings()) == ["Thanksgiving", "Christmas"]
            dlg.event_choice.SetSelection(1)
            dlg._on_event_changed()
            assert not dlg.entries_spin.IsEnabled()
            assert "Christmas Tree" in dlg.auto_exchange_check.GetLabel()
            assert "4719" in dlg.desc_ctrl.GetValue()
            assert "Christmas Tree" in dlg.f_ex.box.GetStaticBox().GetLabel()
            assert "Baubles required" in dlg.exchange_labels["arnebia"].GetLabel()
            assert "Threads required" in dlg.exchange_labels["pliers"].GetLabel()

            dlg.multi_accounts = [
                {"name": "HeroOne", "email": "a@b.com", "server": "S2", "relay": "direct", "enabled": True},
                {"name": "HeroTwo", "email": "c@d.com", "server": "S2", "relay": "direct", "enabled": True},
            ]
            dlg._fill_multi_accounts(0)
            assert dlg.multi_list.GetCount() == 2
            dlg.move_multi_account(1)
            assert [a["name"] for a in dlg.multi_accounts] == ["HeroTwo", "HeroOne"]
            dlg.email_ctrl.SetValue("c@d.com")
            with gui_events.EventAccountEditor(dlg, auto_profiles=[("HeroOne\x1fS2\x1f1", "a@b.com"),
                                                                    ("HeroTwo\x1fS2\x1f2", "c@d.com")],
                                               email=dlg.email_ctrl.GetValue()) as ed:
                assert isinstance(ed.name_ctrl, wx.ComboBox)
                assert list(ed.name_ctrl.GetStrings()) == ["HeroTwo"]
                ed.name_ctrl.SetValue("HeroTwo")
                ed._on_ok(wx.CommandEvent())
                assert ed.fields["name"] == "HeroTwo"
                assert ed.fields["email"] == "c@d.com"
            dlg._save_multi()
            txt = multi_path.read_text(encoding="utf-8")
            assert 'set event_key = "christmas"' in txt
            assert "  christmas_event" not in txt and "\nchristmas_event\n" in txt
            loaded = gui_events._load_multi_events()
            assert [a["name"] for a in loaded] == ["HeroTwo", "HeroOne"]
        finally:
            dlg.Destroy()
    finally:
        frame.Destroy()
        wx.YieldIfNeeded()
        del app


def test_leveling_30_script_validates_and_parses_quest_counts() -> None:
    import os
    path = os.path.join(S.paths.DATA, "leveling_30.mwf")
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    assert S.check(text) is None
    assert "if level < 13" in text
    assert S.Runner._quest_done_limit(
        "Eliminate 30 Monsters in Brute Valley; this mission can be completed 8 times; you have completed 8 times"
    ) == (8, 8)
    assert S.Runner._quest_done_limit(
        "Accept the Monster Elimination Mission; This mission can be completed 2 times, you have completed 1 times."
    ) == (1, 2)
    assert S.Runner._quest_done_limit("Accept Mission; you will receive 5000 experience") is None


def test_leveling_dialog_potions_round_trip(tmp_path, monkeypatch) -> None:
    import wx
    from mistworldfarmer.gui import leveling

    script_file = tmp_path / "leveling_30.mwf"
    monkeypatch.setattr(leveling, "script_file_path", lambda: str(script_file))
    app = wx.App.Get() or wx.App(False)
    frame = wx.Frame(None)
    try:
        dlg = leveling.LevelingDialog(frame)
        try:
            dlg.red_potion_min.SetValue(15)
            dlg.red_potion_buy.SetValue(40)
            dlg.blue_potion_min.SetValue(10)
            dlg.blue_potion_buy.SetValue(25)
            dlg.save()
            loaded = leveling.load_settings(str(script_file))
            assert loaded["red_potion_min"] == 15
            assert loaded["red_potion_buy"] == 40
            assert loaded["blue_potion_min"] == 10
            assert loaded["blue_potion_buy"] == 25
            assert S.check(script_file.read_text(encoding="utf-8")) is None
        finally:
            dlg.Destroy()
    finally:
        frame.Destroy()
        wx.YieldIfNeeded()
        del app


def test_leveling_state_persists_per_character(tmp_path, monkeypatch) -> None:
    from types import SimpleNamespace
    monkeypatch.setattr(S.paths, "PROFILES", str(tmp_path))
    bot = SimpleNamespace(character="bandaria", p={}, vars={})
    r = S.Runner(bot, "say ok")
    assert r._leveling_state(bot) == {}
    r._mark_leveling_done(bot, "rat_quest_done")
    r._mark_leveling_done(bot, "trini_brute_done")
    st = r._leveling_state(bot)
    assert st["rat_quest_done"] is True
    assert st["trini_brute_done"] is True
    bot.character = "otherchar"
    assert r._leveling_state(bot) == {}


def test_entry_text_at_handles_tuple_position() -> None:
    top = {
        "rows": [
            [{"options": ["Header"]}],
            [{"options": ["Eliminate 30 Monsters in Brute Valley; this mission can be completed 8 times; you have completed 2 times"]}],
        ]
    }
    txt = S.Runner._entry_text_at(top, (1, 0))
    assert "Eliminate 30 Monsters in Brute Valley" in txt
    assert S.Runner._quest_done_limit(txt) == (2, 8)
    assert S.Runner._entry_text_at(top, None) == ""
    assert S.Runner._entry_text_at(top, (5, 0)) == ""


def test_gear_break_or_lv15_pending_and_interrupt(monkeypatch) -> None:
    from types import SimpleNamespace
    logged: list[str] = []
    bot = SimpleNamespace(
        character="bandaria",
        p={},
        vars={},
        gear=SimpleNamespace(warned={}, said_no_tool=False),
        a=SimpleNamespace(json=lambda _cmd: []),
        log=lambda msg: logged.append(msg),
    )
    r = S.Runner(bot, "say ok")
    r.vars["lv15_geared"] = 0
    monkeypatch.setattr(r, "names", lambda: {"level": 14, "lv15_geared": 0})
    monkeypatch.setattr(S.repair, "broken", lambda _b: [])
    monkeypatch.setattr(S.repair, "toolboxes", lambda _b: [])

    assert r._gear_break_or_lv15_pending(bot) is False

    # 1. Gear warning without toolbox triggers pending
    bot.gear.warned = {101: "low"}
    assert r._gear_break_or_lv15_pending(bot) is True

    # With a toolbox in bag, warned does not require town repair
    monkeypatch.setattr(S.repair, "toolboxes", lambda _b: [("Small Toolbox", None, 1)])
    assert r._gear_break_or_lv15_pending(bot) is False

    # 2. Level 15 reached triggers pending and runs repair + equip_lv15 + sunset_skills
    monkeypatch.setattr(S.repair, "toolboxes", lambda _b: [])
    monkeypatch.setattr(r, "names", lambda: {"level": 15, "lv15_geared": r.vars.get("lv15_geared", 0)})
    calls: list[str] = []
    monkeypatch.setattr(r, "_do_repair_blacksmith", lambda *_a: (calls.append("repair"), bot.gear.warned.clear()))
    monkeypatch.setattr(r, "_do_equip_lv15", lambda *_a: calls.append("equip_lv15"))
    monkeypatch.setattr(r, "_do_sunset_skills", lambda *_a: calls.append("sunset_skills"))

    assert r._gear_break_or_lv15_pending(bot) is True
    did = r._handle_gear_and_lv15_interrupt(S.Node("trini_brute_quest", 1, {}), bot, {})
    assert did is True
    assert calls == ["repair", "equip_lv15", "sunset_skills"]
    assert r.vars["lv15_geared"] == 1
    assert r._gear_break_or_lv15_pending(bot) is False


def test_equip_lv15_drops_old_karon_gear_and_withdraws_best_from_storehouse(monkeypatch) -> None:
    from types import SimpleNamespace
    from mistworldfarmer.engine import craftgear

    eq_state = [
        {"uid": 1, "name": "bamboo bow", "equipped": 1},
        {"uid": 2, "name": "straw hat", "equipped": 1},
        {"uid": 3, "name": "mahogany necklace", "equipped": 1},
        {"uid": 4, "name": "straw sandals", "equipped": 0},
    ]
    store_rows = [
        [{"options": ["bronze helmet"]}],
        [{"options": ["Refined bronze helmet +8"]}],
        [{"options": ["Great wooden bow +5"]}],
    ]
    thrown: list[tuple[int, str]] = []
    sent: list[str] = []

    def _json(cmd: str):
        if cmd == "mem equipment":
            return list(eq_state)
        return []

    def _send(cmd: str):
        sent.append(cmd)
        if cmd.startswith("gearwear "):
            parts = cmd.split()
            uid = int(parts[1])
            on = parts[2] == "on"
            for row in eq_state:
                if row["uid"] == uid:
                    row["equipped"] = 1 if on else 0

    def _throw(_b, uid: int, name: str) -> bool:
        thrown.append((uid, name))
        eq_state[:] = [r for r in eq_state if r["uid"] != uid]
        return True

    def _choose_at(_b, top, r_idx: int, c_idx: int) -> bool:
        txt = top["rows"][r_idx][c_idx]["options"][0]
        top["rows"][r_idx][c_idx] = {}
        eq_state.append({"uid": 100 + len(eq_state), "name": txt, "equipped": 0})
        return True

    dialog_state = {"open": True, "top": {"rows": store_rows}}
    bot = SimpleNamespace(
        character="bandaria",
        p={},
        vars={},
        stop_event=SimpleNamespace(is_set=lambda: False),
        gear=SimpleNamespace(warned={}, said_no_tool=False),
        a=SimpleNamespace(json=_json, send=_send),
        sleep=lambda _s: None,
        log=lambda *_a, **_kw: None,
        dialog=lambda: dialog_state,
        find_entry=lambda *_a: None,
        close_dialogs=lambda: None,
    )
    r = S.Runner(bot, "say ok")
    monkeypatch.setattr(r, "names", lambda: {"level": 15, "char_class": "Hunter", "gear_source": "store_only"})
    monkeypatch.setattr(craftgear, "throw_away", _throw)
    monkeypatch.setattr(S.town, "visit", lambda *_a, **_kw: None)
    monkeypatch.setattr(S.town, "_select_storehouse_branch", lambda *_a, **_kw: True)
    monkeypatch.setattr(S.town, "open_section", lambda *_a, **_kw: True)
    monkeypatch.setattr(S.town, "withdraw", lambda *_a, **_kw: 0)
    monkeypatch.setattr(S.town.menus, "choose_at", _choose_at)

    r._do_equip_lv15(S.Node("equip_lv15", 1, {}), bot, {"source": "store_only"})

    thrown_names = {nm for _uid, nm in thrown}
    assert {"bamboo bow", "straw hat", "straw sandals"}.issubset(thrown_names)
    assert "mahogany necklace" not in thrown_names
    equipped_names = {row["name"] for row in eq_state if row["equipped"] > 0}
    assert "Refined bronze helmet +8" in equipped_names
    assert "Great wooden bow +5" in equipped_names


def test_loot_lv15_cleanup_never_drops_great_refined_enhanced_or_start_gear(monkeypatch) -> None:
    from types import SimpleNamespace
    from mistworldfarmer.engine import craftgear

    eq_state = [
        {"uid": 10, "name": "Great bronze armor +5", "o": 1, "equipped": 0},
        {"uid": 11, "name": "Refined wooden bow +8", "o": 2, "equipped": 0},
        {"uid": 12, "name": "bronze helmet", "o": 1, "equipped": 0},   # in gear_start
        {"uid": 13, "name": "crude bronze boots", "o": 0, "equipped": 0},
        {"uid": 14, "name": "straw hat", "o": 0, "equipped": 0},
    ]
    thrown: list[str] = []
    bot = SimpleNamespace(
        character="bandaria",
        p={},
        vars={},
        gear_start={12},
        stop_event=SimpleNamespace(is_set=lambda: False),
        a=SimpleNamespace(json=lambda cmd: list(eq_state) if cmd == "mem equipment" else []),
        log=lambda *_a, **_kw: None,
        travel=lambda *_a, **_kw: None,
    )
    r = S.Runner(bot, "say ok")
    monkeypatch.setattr(r, "names", lambda: {"level": 15})
    monkeypatch.setattr(craftgear, "throw_away", lambda _b, _uid, nm: (thrown.append(nm), True)[1])

    r._do_loot_lv15_cleanup(S.Node("loot_lv15_cleanup", 1, {}), bot, {})

    assert "Great bronze armor +5" not in thrown
    assert "Refined wooden bow +8" not in thrown
    assert "bronze helmet" not in thrown
    assert "crude bronze boots" in thrown
    assert "straw hat" in thrown


def test_equip_lv15_skips_storehouse_and_shop_when_all_lv15_worn(monkeypatch) -> None:
    from types import SimpleNamespace

    worn_lv15 = [
        {"uid": 1, "name": "Great wooden bow +5", "equipped": 1},
        {"uid": 2, "name": "Great bronze helmet", "equipped": 1},
        {"uid": 3, "name": "Great Bronze Pauldrons", "equipped": 1},
        {"uid": 4, "name": "Great bronze armor", "equipped": 1},
        {"uid": 5, "name": "Bronze Belt", "equipped": 1},
        {"uid": 6, "name": "Bronze Boots", "equipped": 1},
        {"uid": 7, "name": "Bronze Leggings", "equipped": 1},
        {"uid": 8, "name": "Great Golden necklace", "equipped": 1},
        {"uid": 9, "name": "Great gold bracelet", "equipped": 1},
        {"uid": 10, "name": "Great gold ring (left)", "equipped": 1},
        {"uid": 11, "name": "Great gold ring (right)", "equipped": 1},
    ]
    visited: list[str] = []
    bot = SimpleNamespace(
        character="bandaria",
        p={},
        vars={},
        stop_event=SimpleNamespace(is_set=lambda: False),
        a=SimpleNamespace(json=lambda cmd: list(worn_lv15) if cmd == "mem equipment" else [], send=lambda *_a: None),
        sleep=lambda _s: None,
        log=lambda *_a, **_kw: None,
    )
    r = S.Runner(bot, "say ok")
    monkeypatch.setattr(r, "names", lambda: {"level": 15, "char_class": "Hunter", "gear_source": "store_then_shop"})
    monkeypatch.setattr(S.town, "visit", lambda *_a, **_kw: visited.append("visit"))
    monkeypatch.setattr(S.town, "withdraw", lambda *_a, **_kw: visited.append("withdraw") or 0)
    monkeypatch.setattr(S.town, "buy", lambda *_a, **_kw: visited.append("buy") or 0)

    r._do_equip_lv15(S.Node("equip_lv15", 1, {}), bot, {"source": "store_then_shop"})
    assert visited == []


def test_celestial_elder_lv10_learns_skill_for_priest(monkeypatch, tmp_path) -> None:
    from types import SimpleNamespace
    monkeypatch.setattr(S.paths, "PROFILES", str(tmp_path))

    chosen: list[str] = []
    menu_root = {"rows": [[{"options": ["Learn Supporting Skill"]}]]}
    menu_sub = {"rows": [[{"options": ["Divine Blessing (Lv 10)"]}], [{"options": ["Back"]}]]}
    state = {"top": menu_root, "open": 1}

    def _choose(pat: str):
        chosen.append(pat)
        state["top"] = menu_sub
        return True

    def _choose_at(_b, top, r_idx: int, c_idx: int) -> bool:
        chosen.append(top["rows"][r_idx][c_idx]["options"][0])
        return True

    bot = SimpleNamespace(
        character="priestchar",
        p={},
        vars={},
        map_id=lambda: 1001,
        talk=lambda _npc: True,
        dialog=lambda: state,
        wait_dialog=lambda _s: state,
        find_entry=lambda top, pat: (0, 0) if top is menu_root and "learn" in pat.lower() else None,
        choose=_choose,
        sleep=lambda _s: None,
        close_dialogs=lambda: None,
        log=lambda *_a, **_kw: None,
        a=SimpleNamespace(json=lambda cmd: [{"name": "long pants", "equipped": 1}] if cmd == "mem equipment" else {"combat": []}),
    )
    r = S.Runner(bot, "say ok")
    monkeypatch.setattr(r, "names", lambda: {"level": 10, "char_class": "Priest"})
    monkeypatch.setattr(S.town.menus, "choose_at", _choose_at)

    r._do_celestial_elder_lv10(S.Node("celestial_elder_lv10", 1, {}), bot, {})
    assert "Divine Blessing (Lv 10)" in chosen
    assert r._leveling_state(bot).get("elder_skill_done") is True


def test_long_pants_checks_level_with_g_and_equips_when_reached(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from mistworldfarmer.engine import gearthrow

    monkeypatch.setattr(S.paths, "PROFILES", str(tmp_path))
    eq_state = [{"uid": 999, "name": "Long Pants", "equipped": 0, "usable_at": 0}]
    sent: list[str] = []
    cur_lv = {"lv": 10}

    class FakeClock:
        def time(self) -> float:
            return 0.0
        def sleep(self, _s: float) -> None:
            pass

    def fake_send(cmd: str) -> str:
        sent.append(cmd)
        if cmd == "gearwear 999 on" and cur_lv["lv"] >= 12:
            eq_state[0]["equipped"] = 1
        return "ok"

    bot = SimpleNamespace(
        character="deepika",
        p={},
        vars={},
        clock=FakeClock(),
        sleep=lambda _s: None,
        close_dialogs=lambda: None,
        log=lambda *_a, **_kw: None,
        a=SimpleNamespace(
            json=lambda cmd: eq_state if cmd == "mem equipment" else {"said": []},
            send=fake_send,
        ),
    )
    monkeypatch.setattr(
        gearthrow,
        "details",
        lambda _b, _r: "Long Pants; durability 5.0 of 5.0; enhance Level 0; quality common ; level 12; weight 30;",
    )
    r = S.Runner(bot, "say ok")
    monkeypatch.setattr(r, "names", lambda: {"level": cur_lv["lv"], "char_class": "Priest"})

    # At Lv 10: tries gearwear, fails, checks G -> records req_lv = 12
    r._equip_or_check_long_pants(bot)
    assert r._leveling_state(bot).get("long_pants_req_lv") == 12
    assert eq_state[0]["equipped"] == 0

    # At Lv 11: doesn't spam gearwear
    sent.clear()
    cur_lv["lv"] = 11
    r._equip_or_check_long_pants(bot)
    assert sent == []

    # At Lv 12: equips Long Pants and clears req_lv
    cur_lv["lv"] = 12
    r._equip_or_check_long_pants(bot)
    assert "gearwear 999 on" in sent
    assert eq_state[0]["equipped"] == 1
    assert r._leveling_state(bot).get("long_pants_req_lv") is None


def test_assign_learned_skills_to_empty_keys_places_unkeyed_skill(monkeypatch):
    from types import SimpleNamespace
    from mistworldfarmer.engine import combat, keyslots

    placed: list[tuple[int, str, int]] = []
    sk = {
        "combat": [{"id": 711351, "name": "Heal"}],
        "attack_keys": {"1": 1301, "2": 0, "3": 0},
    }

    class FakeSkillBook:
        cls = "Priest"
        def __init__(self, _b):
            pass
        def flip_to(self, _p: int) -> bool:
            return True
        def use_of(self, _n: str) -> str:
            return "auto"

    bot = SimpleNamespace(
        p={},
        skillbook=FakeSkillBook(None),
        log=lambda *_a, **_kw: None,
        a=SimpleNamespace(json=lambda cmd: sk if cmd == "mem skills" else {}),
    )
    monkeypatch.setattr(combat, "SkillBook", FakeSkillBook)
    monkeypatch.setattr(keyslots, "skills", lambda _b: False)
    monkeypatch.setattr(keyslots, "last_slot", lambda _b: 10)
    monkeypatch.setattr(keyslots, "_place", lambda _b, _sb, _rows, sid, name, slot: placed.append((sid, name, slot)) or True)

    S.Runner._assign_learned_skills_to_empty_keys(bot, ["Heal"])
    assert placed == [(711351, "Heal", 2)]


def test_do_enhance_preserves_profile_settings_for_tool_run(monkeypatch):
    from types import SimpleNamespace
    from mistworldfarmer.engine import crafting

    seen_cfg: dict = {}

    def fake_enhance(_b, cfg, _check=False):
        seen_cfg.update(cfg)
        return "done"

    monkeypatch.setattr(crafting, "enhance", fake_enhance)
    bot = SimpleNamespace(
        p={
            "enhancer": {
                "items": ["bronze armor"],
                "up_to": 8,
                "protect": "always",
                "make_crystals": True,
                "crystal_supply": "both",
                "crystal_stock": 50,
                "crystal_refill": 50,
                "max_fails": 20,
            }
        },
        vars={},
        check=lambda: None,
        me=lambda: {"name": "Punisher", "class": 3, "sheet": {"level": 62}},
        bag_rows=lambda: [],
        log=lambda *_a, **_kw: None,
        a=SimpleNamespace(json=lambda _c: {}),
    )
    monkeypatch.setattr(S.Runner, "names", lambda self: dict(self.vars))
    S.Runner(bot, "enhance\n").run()
    assert seen_cfg["make_crystals"] is True
    assert seen_cfg["crystal_supply"] == "both"
    assert seen_cfg["crystal_refill"] == 50
    assert seen_cfg["max_fails"] == 20
    assert seen_cfg["protect"] == "always"

    seen_cfg.clear()
    S.Runner(bot, 'set shard_count = 200\nenhance\n').run()
    assert seen_cfg["make_crystals"] is False
    assert seen_cfg["crystal_supply"] == "none"
    assert seen_cfg["crystal_refill"] == 50
    assert seen_cfg["max_fails"] == 99999
