"""Mist World Farmer scripts: a small line-based language for anything the plan editor can't express.

One command per line; `#` starts a comment. Blocks end with `end`.

    travel <map> [at x,y]            go to a map (and a cell on it) from anywhere: on foot, by cable
                                     car, airship or teleport circle; a map id or name
    go <map> [at x,y] [to <npc>]     the walking assistant: like travel, but on the fastest Swift
                                     fusion beast the whole way and never stopping to fight; with
                                     "to", walk up to that NPC (standing near x,y) on arrival
    go dungeon <name> [talk]         walk to a dungeon's entrance NPC the same way (talk: open its
                                     menu there)
    talk <npc name> [at x,y]         walk up to an NPC (the one nearest x,y) and open its menu
    choose <text>                    pick the menu entry containing text (/regex/ for a pattern),
                                     using the walking keys and Enter; stops the run if it's missing
    visit <role or NPC name>         go to the nearest NPC of a kind and open its menu: storehouse,
                                     potions, grocer, bank, blacksmith, forger, gem_craftsman,
                                     artificer, shard_market, fish_buyer, herb_buyer, ore_buyer...
    restock                          top up the profile's restock list now (storehouse, then shops)
    keyboard_profile <name>          apply a saved Keyboard Manager profile and prepare its selected skills
    gem_maker [check]                run the Gem Maker as set in Tools, Gem Maker (check: only look)
    gem_breaker [check]              run the Gem Breaker as set in Tools, Gem Breaker (check: only look)
    potion_maker [check]             make and fuse potions as set in Tools, Potion Maker (check: only look)
    craft_equipment [check]          craft the list in Tools, Craft equipment (check: only read the fees)
    buy_collection [check]           buy collection items at the market as set in Tools, Buy collection items
    transfer give | transfer take    one half of a lap of Tools, Arnebia transfer (the window runs both,
                                     one character after the other)
    triggers off                     this script does its own Before/After farming steps: the
                                     Triggers lists don't run around it (Run, Autopilot writes it)
    enhance [check]                  run the Equipment Enhancer as set in Tools (check: only look)
    chores [check] [only=a,b]        the day's chores as set in Tools, Daily chores, each once a game
                                     day: bank, pet_rebirth, contribution_chests, donation, construction, feed, secret_room
    bounties [check]                 ask the officers ticked in Tools, Hunting bounties for what they pay
    construction_scan [publish=<kind>]  read how far the gang's constructions are; or send the last report
                                     (announcement, broadcast or system: it takes a gang elder);
                                     auto=<kind> scans and publishes if there is something new;
                                     add lines=yes or lines=no for an announcement: a line to each highland
                                     or one line (without it, Tools, Construction scanner decides);
                                     add taken=yes or taken=no: the highlands taken from other gangs too
    gather [check]                   fish, mine or collect herbs as set in Tools, Gathering: the
                                     gang's area once a day, then outside; sells the collection
    lose_xp [check]                  die to guards until the next level needs the experience set
                                     in Tools, XP loser (check: only read the numbers and look)
    dungeon [check] [<cave>]         the cave named (Spider cave, Scorpion Cave), else the one chosen in
                                     Tools, Dungeons - one a game day: supplies first, then all 15 minutes inside
    sell_collection [fish|ore|herb|all]   sell to the buyer for the character's gathering skill
                                     (or the goods in the bag), unless a kind or all is specified
    sell_shards                      sell the shards the bag manager says to sell, at the nearest
                                     Shard Market (this city's when it has one)
    clean_bag                        throw away, where you stand, what is on the bag manager's
                                     throw-away list (keeping what each rule keeps) - nothing else
    update_shard_prices              read the nearest Shard Market's prices into data/shards.json
                                     (only prices the menu shows and sends alike; the rest stay)
    store_items                      put into the storehouse what is on the bag manager's storage
                                     list (keeping what each rule keeps) - nothing else
    survey [cities|all|everything|here|<map>] [brief]   learn NPCs and their menus from the game itself (only looks;
                         brief: each NPC's first menu alone, nothing in it pressed)
    follow <player>                  stay with that player and help with their fights, until stopped
    come <player> [<map>]            walk up to that player (on their map, if it is given)
    buy <count> <item>               buy from the shop that sells it (walks there)
    sell <item> [count]              sell to the NPC that buys it (all, if no count)
    withdraw <count> <item>          take out of the storehouse
    deposit <item> [count]           put into the storehouse (all, if no count)
    login [character]                select this saved character before the script runs
    walk <x> <y>                     walk to a cell on the current map
    farm [map=<map>] [minutes=N] [kills=N] [patrol=random|full|quick|short|points] [area=x1,y1,x2,y2]
         [points=x,y;x,y;...] [nogo=x,y,radius;...]
         [only=<names>] [skip=<names>] [elites=fight|avoid] [until=<condition>]
                                     farm until a limit is reached (no limit = until stopped);
                                     until= takes the rest of the line, so it goes last;
                                     map=best: the best field map for the character's level now
                                     (monsters 9 below to 5 above it, the highest first)
    key <key> [milliseconds]         press a key: a-z 0-9 . , ; / space enter esc tab f1-f12 up down left right
    hold <key> <seconds>             hold a key down
    wait <seconds>
    sound_watch <ids>                set the game's WATCH filter: IDs/ranges, all, or off
    sound_mute <ids>                 set the game's MUTE filter (persists until changed)
    sound_wait <ids> [timeout=N]     wait for a new matching sound request; seconds, default 30
                                     sets sound_received, sound_id, sound_x, sound_y, sound_muted
                                     temporary listening ends after the wait; WATCH stays unchanged
    say <text>                       write to the log; {expression} is filled in: say HP is {hp_pct}%
    set <name> = <expression>
    heal                             press your HP key now
    hearthstone                      go home: press your hearthstone key, check the map changed, retry
    stop_when <condition> [: message]   from here on, end the run as soon as the condition is true
    stop [message]                   end the run
    repeat [N] ... end               N times, or forever
    while <condition> ... end
    if <condition> ... elif <condition> ... else ... end
    break                            leave the innermost repeat/while
    sub <name> ... end               define a block; `call <name>` runs it
    on_stop ... end                  runs when the script ends or a stop rule fires (not on Stop)

Conditions and expressions use: hp maxhp hp_pct mp maxmp mp_pct level map map_name x y kills
minutes clock ("HH:MM") monsters drop_left, your own `set` names, numbers, "text", and/or/not,
< <= > >= == !=, + - * / and the functions bag("item"), random(a, b), min, max, abs, round, int.
mp, maxmp, mp_pct and level come from the game (the own-HP key and the character sheet); they are -1
until they have been seen. What this run earned: arnebia_gained contribution_gained xp_gained
levels_gained shards_gained, e.g. `stop_when contribution_gained >= 5000`. drop_left: minutes of the
day's drop time left (the game gives 7 hours a day), -1 until the character sheet has said; a farm
whose until= is already true when it is reached is skipped, trip and all:
`farm map=5361 until=drop_left >= 0 and drop_left <= 240` farms Underwater World for the first three
hours of the day's drop time, and only those - a restart in the middle carries on with what is left.
"""

from __future__ import annotations

import ast
import json
import math
import operator
import os
import random
import re
import shlex
import time
from typing import Any

from .. import atlas, chat, dungeons, jsonio, knowledge, paths, settings, sounds, stats
from ..settings import LEVEL_KEEP_MOST
from ..link import AgentError
from ..clock import CLOCK, Clock, clock_for
from ..i18n import N_, _
from . import (activities, bosses, chores, combat, constructionscan, crafting, dungeon, dungeonhold, follow, keyboard, market, repair, resume,
               survey, talents, teamlead, town, transfer, xpcard)
from .bot import Bot, Respawned, Stopped
from .botparts.base import GameLost, WrongCharacter
from collections.abc import Callable, Mapping

def _at(rest: str, n: int):
    """Split a trailing 'at x,y' (or 'at x y') off a command: (rest, (x, y) or None)."""
    m = re.match(r"^(.*?)\s+at\s+(\d+)\s*[, |]\s*(\d+)\s*$", rest.strip(), re.I)
    if not m:
        return rest, None
    return m.group(1), (int(m.group(2)), int(m.group(3)))


BEST_MAP = "best"        # farm map=best: the best map for the character's level when the line runs
BLOCKS = ("repeat", "while", "if", "sub", "on_stop")
END_WORDS = ("start", "safe", "hearthstone", "here")
COMMANDS = ("login", "switch_character", "end_at", "keep_drop", "keep_level", "travel", "go", "talk", "choose", "visit", "restock", "gem_maker", "gem_breaker", "potion_maker", "craft_equipment", "triggers", "enhance", "make_crystals", "chores", "bounties", "construction_scan", "gather", "lose_xp", "dungeon", "events", "christmas_event", "sell_collection", "buy_collection", "market", "transfer", "sell_shards", "clean_bag", "update_shard_prices", "store_items", "survey", "follow", "come", "buy", "sell", "withdraw", "deposit", "breakdown", "equip_lv15", "equip_karon_gear", "loot_lv15_cleanup", "deposit_lv15_giant_rock", "repair_blacksmith", "little_girl_quest", "learn_karon_skills", "rat_quest", "celestial_elder_lv10", "karon_well_exchange", "trini_brute_quest", "martin_karst_quest", "sunset_skills", "breezy_village_quests", "walk", "farm", "key", "hold", "wait", "say", "set", "heal", "hearthstone", "manage_team",
            "stop_when", "stop", "break", "call", "elif", "else", "end",
            "sound_watch", "sound_mute", "sound_wait", keyboard.COMMAND, "chat", "use", "wait_until") + BLOCKS
FARM_OPTIONS = ("map", "minutes", "kills", "patrol", "area", "points", "nogo", "only", "skip", "elites", "until")
MOST_POINTS = 10          # a farm's own patrol points (patrol=points)
VARIABLES = ("hp", "maxhp", "hp_pct", "mp", "maxmp", "mp_pct", "level", "map", "map_name", "x", "y",
             "kills", "minutes", "clock", "monsters", "arnebia", "arnebia_gained", "contribution_gained", "xp_gained",
             "levels_gained", "shards_gained", "sound_received", "sound_id", "sound_x", "sound_y",
             "sound_muted", "sound_positioned", "drop_left", "enhance_done", "enhance_result",
             "boss", "boss_dist", "in_dungeon", "bag_pct", "deaths", "wait_met", "used")
# chat <room> <text>: the chat channels a script may write to, by the names players use
CHAT_ROOMS = {"global": 0, "map": 1, "nearby": 2, "gang": 3, "team": 4, "international": 5, "private": 6}
CHAT_GAP = 3.0               # seconds between two chat lines to one room, at least
CHAT_MOST = 300              # characters in one chat line, at most
WAIT_UNTIL_MOST = 86400.0    # wait_until's timeout: at most a day
WAIT_UNTIL_LOOK = 0.5        # ... and how often it looks


SKIPPED_MOST = 10     # farms in a row skipped as already done: a repeat with nothing left to farm


class ScriptError(Exception):
    def __init__(self, line: int, message: str):
        super().__init__(_("line {n}: {msg}", n=line, msg=message))
        self.line = line


class _Break(Exception):
    pass


class _End(Exception):
    """`stop` in a script: a normal ending, so on_stop runs."""


# ---------------------------------------------------------------- expressions
# Any: a script's values are numbers or text, worked out as it runs (see evaluate)
_BIN: dict[type[ast.operator], Callable[[Any, Any], Any]] = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: lambda a, b: a / b, ast.FloorDiv: lambda a, b: a // b, ast.Mod: operator.mod}
_CMP: dict[type[ast.cmpop], Callable[[Any, Any], Any]] = {ast.Lt: operator.lt, ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge,
        ast.Eq: operator.eq, ast.NotEq: operator.ne}
FUNCTIONS = ("bag", "bag_refined", "bag_unrefined", "bag_at_level", "storehouse", "storehouse_count", "random", "min", "max", "abs", "round", "int", "default_weapon", "near")

# Scripts are player-written files: bound what one can make the app allocate. These are far above
# any real script (a few dozen lines, a handful of nested blocks, short expressions) and keep a
# typo or a hostile file from exhausting memory or the Python stack.
MAX_SCRIPT = 1_000_000       # characters in one script
MAX_BLOCK_DEPTH = 64         # if/repeat/while nested inside each other
MAX_EXPR_TEXT = 4000         # characters in one condition or value
MAX_EXPR_NODES = 300         # parts in one expression
MAX_EXPR_DEPTH = 120         # ... and how deeply they nest
MAX_CALL_DEPTH = 50          # subs calling subs at run time
MAX_INT_BITS = 4096          # a `set` value can't grow into a huge integer
MAX_TEXT = 10_000            # ... or a huge string


def _check_value(value: object, line: int) -> None:
    if isinstance(value, int) and not isinstance(value, bool) and value.bit_length() > MAX_INT_BITS:
        raise Stopped(_("line {n}: the number grew too large (over {bits} bits)", n=line, bits=MAX_INT_BITS))
    if isinstance(value, (str, bytes)) and len(value) > MAX_TEXT:
        raise Stopped(_("line {n}: the text grew too large (over {max} characters)", n=line, max=MAX_TEXT))


def compile_expr(text: str, line: int) -> ast.expr:
    """Parse once, refusing anything that isn't plain arithmetic, comparison and our functions."""
    text = text.strip()
    if not text:
        raise ScriptError(line, _("a condition or value is missing"))
    if len(text) > MAX_EXPR_TEXT:
        raise ScriptError(line, _("this expression is too long (over {max} characters)", max=MAX_EXPR_TEXT))
    try:
        tree = ast.parse(text, mode="eval")
    except (SyntaxError, ValueError, MemoryError, RecursionError):
        raise ScriptError(line, _("can't read this expression: {expr}", expr=text))
    count = depth = 0
    stack: list[tuple[ast.AST, int]] = [(tree, 1)]
    while stack:
        node, d = stack.pop()
        count += 1
        depth = max(depth, d)
        if count > MAX_EXPR_NODES or depth > MAX_EXPR_DEPTH:
            raise ScriptError(line, _("this expression is too complex (over {n} parts or {d} deep)",
                                      n=MAX_EXPR_NODES, d=MAX_EXPR_DEPTH))
        if isinstance(node, ast.Constant):
            if isinstance(node.value, int) and not isinstance(node.value, bool) \
                    and node.value.bit_length() > MAX_INT_BITS:
                raise ScriptError(line, _("this number is too large: {expr}", expr=text))
            if isinstance(node.value, (str, bytes)) and len(node.value) > MAX_TEXT:
                raise ScriptError(line, _("this text is too long: {expr}", expr=text))
            if isinstance(node.value, float) and not math.isfinite(node.value):
                raise ScriptError(line, _("this number is too large: {expr}", expr=text))
        stack.extend((child, d + 1) for child in ast.iter_child_nodes(node))
    for node in ast.walk(tree):
        ok = isinstance(node, (ast.Expression, ast.BoolOp, ast.And, ast.Or, ast.UnaryOp, ast.Not, ast.USub,
                               ast.UAdd, ast.BinOp, ast.Compare, ast.Name, ast.Load, ast.Constant, ast.Call))
        ok = ok or type(node) in _BIN or type(node) in _CMP
        if not ok:
            raise ScriptError(line, _("not allowed in an expression: {expr}", expr=text))
        if isinstance(node, ast.Call) and not (isinstance(node.func, ast.Name) and node.func.id in FUNCTIONS):
            raise ScriptError(line, _("unknown function in: {expr}", expr=text))
    return tree.body


def _clock_rule(expr: ast.expr | None) -> bool:
    """`clock == "HH:MM"`: a plan's stop time."""
    return (isinstance(expr, ast.Compare) and len(expr.ops) == 1 and isinstance(expr.ops[0], ast.Eq)
            and isinstance(expr.left, ast.Name) and expr.left.id == "clock")


def end_time(expr: ast.expr | None, started: float, now: float) -> float | None:
    """The clock time a stop rule ends the run at, for the two kinds a plan writes: a time limit
    (`minutes >= 300`, counted from the run's start like the `minutes` value) and a stop time
    (`clock == "04:30"`, the next time the computer's clock shows it). None for any other rule:
    when it comes true can't be known in advance."""
    if not isinstance(expr, ast.Compare) or len(expr.ops) != 1 or not isinstance(expr.left, ast.Name):
        return None
    op, right = expr.ops[0], expr.comparators[0]
    if not isinstance(right, ast.Constant):
        return None
    value: object = right.value
    if expr.left.id == "minutes" and isinstance(op, (ast.GtE, ast.Gt)):
        if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value):
            return None
        return started + max(0.0, float(value)) * 60.0
    if expr.left.id == "clock" and isinstance(op, ast.Eq) and isinstance(value, str):
        m = re.fullmatch(r"\s*(\d{1,2}):(\d{2})\s*", value)
        if not m or int(m.group(1)) > 23 or int(m.group(2)) > 59:
            return None
        hour, minute = int(m.group(1)), int(m.group(2))
        here = time.localtime(now)
        at = time.mktime((here.tm_year, here.tm_mon, here.tm_mday, hour, minute, 0, 0, 0, -1))
        if at <= now - 60:                # its minute is over today: tomorrow's
            at = time.mktime((here.tm_year, here.tm_mon, here.tm_mday + 1, hour, minute, 0, 0, 0, -1))
        return at
    return None


def _sized(value: Any) -> Any:
    """value, unless it is text (or bytes) grown past MAX_TEXT: "a" + "a" + ... eats memory too."""
    if isinstance(value, (str, bytes)) and len(value) > MAX_TEXT:
        raise ValueError(_("the text grew too long (over {n} characters)", n=MAX_TEXT))
    return value


def evaluate(node: ast.expr, names: Mapping[str, Any], funcs: Mapping[str, Callable[..., Any]]) -> Any:
    """The value of a checked expression (compile_expr). Any: a script's values are whatever its
    variables and the game's numbers hold - numbers, text, true or false."""
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        if node.id in ("true", "True"):
            return True
        if node.id in ("false", "False"):
            return False
        if node.id not in names:
            raise KeyError(node.id)
        found = names[node.id]
        return found.get() if isinstance(found, _Later) else found    # (read from the game only now)
    if isinstance(node, ast.BoolOp):
        vals = (evaluate(v, names, funcs) for v in node.values)
        return all(vals) if isinstance(node.op, ast.And) else any(vals)
    if isinstance(node, ast.UnaryOp):
        v = evaluate(node.operand, names, funcs)
        return (not v) if isinstance(node.op, ast.Not) else (-v if isinstance(node.op, ast.USub) else +v)
    if isinstance(node, ast.BinOp):
        left, right = evaluate(node.left, names, funcs), evaluate(node.right, names, funcs)
        if isinstance(node.op, ast.Mult) and (isinstance(left, (str, bytes)) or isinstance(right, (str, bytes))):
            raise ValueError(_("text can't be multiplied"))   # "a" * 10**9 would eat the memory
        return _sized(_BIN[type(node.op)](left, right))   # compile_expr let only these operators through
    if isinstance(node, ast.Compare):
        left = evaluate(node.left, names, funcs)
        for op, right_node in zip(node.ops, node.comparators):
            right = evaluate(right_node, names, funcs)
            if not _CMP[type(op)](left, right):
                return False
            left = right
        return True
    if isinstance(node, ast.Call):
        fn = node.func
        if not isinstance(fn, ast.Name):
            raise ValueError("unsupported")
        return funcs[fn.id](*[evaluate(a, names, funcs) for a in node.args])
    raise ValueError("unsupported")


# ---------------------------------------------------------------- parsing
class Node:
    """One command of a script, with the block under it (repeat, while, if, sub, on_stop)."""

    def __init__(self, kind: str, line: int, args: str = "", body: list[Node] | None = None) -> None:
        self.kind, self.line, self.args = kind, line, args
        self.body: list[Node] = body or []
        self.branches: list[tuple[ast.expr | None, list[Node]]] = []   # for if: [(condition, body)], else as (None, body)
        self.expr: ast.expr | None = None
        self.opts: dict[str, Any] = {}       # what the command's prepare step read from its line


def _strip_comment(text: str) -> str:
    out: list[str] = []
    quote: str | None = None
    for ch in text:
        if quote:
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch == "#":
            break
        out.append(ch)
    return "".join(out).strip()


def parse(text: str) -> tuple[list[Node], dict[str, list[Node]], list[Node]]:
    """Text -> (main nodes, subs {name: nodes}, on_stop nodes). Raises ScriptError. A UTF-8 byte
    order mark at the start (Notepad writes one) is not part of the first command."""
    text = text[1:] if text.startswith("\ufeff") else text
    if len(text) > MAX_SCRIPT:
        raise ScriptError(1, _("the script is too long (over {max} characters)", max=MAX_SCRIPT))
    root = Node("root", 0)
    stack = [root]
    subs: dict[str, list[Node]] = {}
    on_stop: list[Node] = []
    for n, raw in enumerate(text.splitlines(), 1):
        line = _strip_comment(raw)
        if not line:
            continue
        parts = line.split(None, 1)
        word = parts[0].lower()
        rest = parts[1].strip() if len(parts) > 1 else ""
        if word not in COMMANDS:
            raise ScriptError(n, _("unknown command: {cmd}", cmd=word))
        if word == "end":
            _parse_end(stack, subs, on_stop, n)
        elif word in ("elif", "else"):
            _parse_branch(stack[-1], word, rest, n)
        else:
            _parse_command(stack, word, rest, n)
    if len(stack) > 1:
        raise ScriptError(stack[-1].line, _("'{word}' block has no 'end'", word=stack[-1].kind))
    _check_script(root.body, subs, on_stop)
    return root.body, subs, on_stop


def _parse_end(stack: list[Node], subs: dict[str, list[Node]], on_stop: list[Node], n: int):
    """'end': the block on top is done; a sub or on_stop block goes where it belongs."""
    if len(stack) == 1:
        raise ScriptError(n, _("'end' without a block to end"))
    done = stack.pop()
    if done.kind == "sub":
        subs[done.args] = done.body
    elif done.kind == "on_stop":
        on_stop.extend(done.body)


def _parse_branch(top: Node, word: str, rest: str, n: int):
    """'elif' or 'else' inside an if block: a new branch the next lines go into."""
    if top.kind != "if":
        raise ScriptError(n, _("'{word}' outside an if block", word=word))
    if top.branches and top.branches[-1][0] is None:
        raise ScriptError(n, _("nothing can follow 'else' in the same if"))
    top.branches.append((compile_expr(rest, n) if word == "elif" else None, []))
    top.body = top.branches[-1][1]


def _parse_command(stack: list[Node], word: str, rest: str, n: int):
    """Any other command: checked, put in the block on top, and opening a block of its own when it
    is one (sub and on_stop only at the top level)."""
    node = Node(word, n, rest)
    _prepare(node)
    if word in ("sub", "on_stop"):
        if len(stack) != 1:
            raise ScriptError(n, _("'{word}' must be at the top level, not inside a block", word=word))
        if word == "sub" and not rest:
            raise ScriptError(n, _("a sub needs a name"))
        stack.append(node)
        return
    stack[-1].body.append(node)
    if word in ("repeat", "while", "if"):
        if len(stack) - 1 >= MAX_BLOCK_DEPTH:
            raise ScriptError(n, _("blocks are nested too deeply (over {max})", max=MAX_BLOCK_DEPTH))
        if word == "if":
            node.branches.append((node.expr, []))
            node.body = node.branches[0][1]
        stack.append(node)


def _check_script(main: list[Node], subs: dict[str, list[Node]], on_stop: list[Node]):
    """What can only be checked once the whole script is read: calls, recursion, breaks."""
    _check_calls(main, subs)
    for body in subs.values():
        _check_calls(body, subs)
    _check_calls(on_stop, subs)
    _check_recursion(subs)
    _check_breaks(main, False)
    for body in list(subs.values()) + [on_stop]:
        _check_breaks(body, False)


def _check_breaks(nodes: list[Node], in_loop: bool):
    """'break' only inside repeat/while: anywhere else it would end the run with a crash."""
    for node in nodes:
        if node.kind == "break" and not in_loop:
            raise ScriptError(node.line, _("'break' outside a repeat or while block"))
        inner = in_loop or node.kind in ("repeat", "while")
        _check_breaks(node.body, inner)
        for _c, body in node.branches:
            _check_breaks(body, inner)


def _check_calls(nodes: list[Node], subs: dict[str, list[Node]]):
    for node in nodes:
        if node.kind == "call" and node.args not in subs:
            raise ScriptError(node.line, _("no sub named {name}", name=node.args))
        _check_calls(node.body, subs)
        for _c, body in node.branches:
            _check_calls(body, subs)


def _calls(nodes: list[Node]) -> list[Node]:
    """Every call node in a block, nested blocks included."""
    out: list[Node] = []
    for node in nodes:
        if node.kind == "call":
            out.append(node)
        out.extend(_calls(node.body))
        for _c, body in node.branches:
            out.extend(_calls(body))
    return out


def _check_recursion(subs: dict[str, list[Node]]):
    """Refuse a sub that reaches itself: it would recurse until the Python stack dies.

    Iterative on purpose: a file with thousands of subs must be refused or run, not crash the
    checker itself. Block nesting is already capped, so _calls() stays shallow.
    """
    edges = {name: _calls(body) for name, body in subs.items()}
    color: dict[str, int] = {}
    for start in subs:
        if color.get(start):
            continue
        color[start] = 1
        stack = [(start, iter(edges[start]))]
        while stack:
            _name, calls = stack[-1]
            for call in calls:
                target = call.args
                if color.get(target) == 1:
                    raise ScriptError(call.line, _("recursion is not allowed: {name} ends up calling itself",
                                                   name=start))
                if not color.get(target):
                    color[target] = 1
                    stack.append((target, iter(edges[target])))
                    break
            else:
                color[stack[-1][0]] = 2
                stack.pop()


def _split(rest: str, line: int) -> list[str]:
    try:
        return shlex.split(rest, posix=True)
    except ValueError:
        raise ScriptError(line, _("unbalanced quotes"))


def _message_split(rest: str) -> tuple[str, str, str]:
    """`condition : message` split at the first colon outside quotes ("23:00" stays whole)."""
    quote: str | None = None
    for i, c in enumerate(rest):
        if quote:
            if c == quote:
                quote = None
        elif c in "\"'":
            quote = c
        elif c == ":":
            return rest[:i], ":", rest[i + 1:]
    return rest, "", ""


def _number(text: str, line: int, what: str) -> float:
    try:
        value = float(text)
    except (TypeError, ValueError):
        raise ScriptError(line, _("{what} must be a number, not {value}", what=what, value=text))
    if not math.isfinite(value):
        # "nan", "inf", 1e999: no count, wait or cell can be that (int() of one raised OverflowError)
        raise ScriptError(line, _("{what} must be a number, not {value}", what=what, value=text))
    return value


def _prepare(node: Node):
    """Check a command's arguments as it is read, so mistakes show before anything runs. One
    function per command (PREPARE); a command missing from it takes no arguments to check."""
    prep = PREPARE.get(node.kind)
    if prep is not None:
        prep(node, node.args, node.line)


def _prep_condition(node: Node, rest: str, n: int):
    node.expr = compile_expr(rest, n)


def _prep_repeat(node: Node, rest: str, n: int):
    node.opts["times"] = int(_number(rest, n, "repeat")) if rest else None


def _prep_set(node: Node, rest: str, n: int):
    name, eq, expr = rest.partition("=")
    name = name.strip()
    if not eq or not re.match(r"^[A-Za-z_]\w*$", name):
        raise ScriptError(n, _("write it as: set name = value"))
    if name in VARIABLES:
        raise ScriptError(n, _("{name} is read from the game and can't be set", name=name))
    node.opts["name"], node.expr = name, compile_expr(expr, n)


def _prep_stop_when(node: Node, rest: str, n: int):
    cond, colon, msg = _message_split(rest)
    node.expr = compile_expr(cond, n)
    node.opts["message"] = msg.strip() if colon else _("stop rule: {cond}", cond=cond.strip())


def _prep_end_at(node: Node, rest: str, n: int):
    word = rest.strip().lower()
    if word in END_WORDS:
        node.opts["end"] = (word,)
        return
    rest2, cell = _at(rest, n)
    mid = atlas.resolve(" ".join(_split(rest2, n))) if rest2.strip() else None
    if mid is None:
        raise ScriptError(n, _("end_at takes start, safe, hearthstone, here, or a map (and 'at x,y'): {what}",
                               what=rest))
    node.opts["end"] = ("place", mid, cell)


def _prep_keep_drop(node: Node, rest: str, n: int):
    """keep_drop <minutes>: the day's drop time this run leaves unused (the character's setting
    otherwise). 0 uses all of it."""
    word = rest.strip()
    if not word.isdigit() or int(word) > 1440:
        raise ScriptError(n, _("keep_drop takes the minutes of drop time to save, 0 to 1440: {what}", what=rest))
    node.opts["minutes"] = int(word)


def _prep_keep_level(node: Node, rest: str, n: int):
    """keep_level <experience>: this run stops once the next level needs less experience than
    that (the character's "Stop before the next level" otherwise). 0: no such stop this run."""
    word = rest.strip().replace(",", "")
    if not word.isdigit() or int(word) > LEVEL_KEEP_MOST:
        raise ScriptError(n, _("keep_level takes the experience the next level must still need, 0 to {most}: {what}",
                               most=LEVEL_KEEP_MOST, what=rest))
    node.opts["xp"] = int(word)


def _map_of(where: str, n: int):
    """The map a script names (by name or number), or the line's error."""
    mid = atlas.resolve(" ".join(_split(where, n)))
    if mid is None:
        raise ScriptError(n, _("unknown map (or several share that name; use the number): {map}", map=where))
    return mid


def _prep_travel(node: Node, rest: str, n: int):
    rest, cell = _at(rest, n)
    node.opts["map"], node.opts["cell"] = _map_of(rest, n), cell


def _prep_go(node: Node, rest: str, n: int):
    m = re.match(r"^\s*dungeon\s+(.+?)(\s+talk)?\s*$", rest, re.I)
    if m:
        e = dungeons.find(" ".join(_split(m.group(1), n)))
        if e is None:
            raise ScriptError(n, _("no known entrance for the dungeon {name}", name=m.group(1).strip()))
        node.opts.update(dungeon=e["name"], talk=bool(m.group(2)))
        return
    m = re.match(r"^(.*?)\s+to\s+(.+)$", rest.strip(), re.I)
    npc = " ".join(_split(m.group(2), n)) if m else None
    rest, cell = _at(m.group(1) if m else rest, n)
    node.opts.update(map=_map_of(rest, n), cell=cell, npc=npc, talk=False)


def _prep_player(node: Node, rest: str, n: int):
    k = node.kind
    words = _split(rest, n)
    if not words:
        raise ScriptError(n, _("{cmd} whom? write: {cmd} <player name>", cmd=k))
    node.opts["player"] = words[0]
    if k == "come" and len(words) > 1:
        where, cell = _at(" ".join(words[1:]), n)
        mid = atlas.resolve(where)
        if mid is None:
            raise ScriptError(n, _("unknown map (or several share that name; use the number): {map}",
                                   map=where))
        node.opts["map"] = mid
        node.opts["cell"] = cell


FOLLOW_OPTS = ("role", "distance", "pull", "help", "skip")
OFF_WORDS = ("off", "no", "false", "0")
ON_WORDS = ("on", "yes", "true", "1")


def _prep_follow(node: Node, rest: str, n: int):
    """follow <player> [role=heal|attack|both] [distance=N] [pull=N|off] [help=on|off] [skip="A, B"]:
    this follow's own choices (engine/followopts.py), before the character's Team settings."""
    from . import followopts
    _prep_player(node, rest, n)
    chosen: dict[str, Any] = {}
    for word in _split(rest, n)[1:]:
        key, sep, value = word.partition("=")
        key, value = key.strip().lower(), value.strip()
        if not sep or key not in FOLLOW_OPTS:
            raise ScriptError(n, _("follow: unknown option {option} - write role=, distance=, pull=, help= or skip=",
                                   option=word))
        if key == "role":
            if value.lower() not in followopts.ROLES:
                raise ScriptError(n, _("follow: role= is heal, attack or both, not {value}", value=value))
            chosen[key] = value.lower()
        elif key == "pull" and value.lower() in OFF_WORDS:
            chosen[key] = 0
        elif key in ("distance", "pull"):
            most = followopts.DISTANCE_MOST if key == "distance" else followopts.PULL_MOST
            num = _number(value, n, key)
            if not 1 <= num <= most:
                raise ScriptError(n, _("follow: {option}= is from 1 to {most} tiles, not {value}",
                                       option=key, most=most, value=value))
            chosen[key] = int(num)
        elif key == "help":
            if value.lower() not in OFF_WORDS + ON_WORDS:
                raise ScriptError(n, _("follow: help= is on or off, not {value}", value=value))
            chosen[key] = value.lower() in ON_WORDS
        else:
            chosen[key] = value
    node.opts["follow"] = chosen


def _prep_talk(node: Node, rest: str, n: int):
    rest, cell = _at(rest, n)
    if not rest.strip():
        raise ScriptError(n, _("talk to whom? write: talk Cable Car manager"))
    node.opts["npc"], node.opts["cell"] = " ".join(_split(rest, n)), cell


def _prep_survey(node: Node, rest: str, n: int):
    w = rest.strip()
    node.opts["brief"] = w.lower() == "brief" or w.lower().endswith(" brief")
    if node.opts["brief"]:
        w = w[:-len("brief")].strip()
    w = w or "cities"
    if w not in ("cities", "all", "everything", "here"):
        mid = atlas.resolve(w)
        if mid is None:
            raise ScriptError(n, _("survey cities, survey all, survey everything, survey here, or survey <map>, each with brief after it or not"))
        w = [mid]
    node.opts["scope"] = w


def _prep_triggers(node: Node, rest: str, n: int):
    if rest.strip().lower() != "off":
        raise ScriptError(n, _("write it as: triggers off"))


def _prep_check_only(node: Node, rest: str, n: int):
    if rest.strip().lower() not in ("", "check"):
        raise ScriptError(n, _("write it as: {cmd}  or  {cmd} check", cmd=node.kind))
    node.opts["check"] = rest.strip().lower() == "check"


def _prep_enhance(node: Node, rest: str, n: int):
    words = rest.strip().split()
    check = False
    where = None
    up_to = None
    protect = None
    protect_from = None
    for w in words:
        if w.lower() == "check":
            check = True
        elif w.lower().startswith("where="):
            where = w.split("=", 1)[1].strip('"').lower()
        elif w.lower().startswith("up_to="):
            try:
                up_to = int(w.split("=", 1)[1].strip('"'))
            except ValueError:
                pass
        elif w.lower().startswith("protect="):
            protect = w.split("=", 1)[1].strip('"').lower()
        elif w.lower().startswith("protect_from="):
            try:
                protect_from = int(w.split("=", 1)[1].strip('"'))
            except ValueError:
                pass
        elif w.lower().startswith("item="):
            node.opts["item"] = w.split("=", 1)[1].strip('"')
        else:
            raise ScriptError(n, _("write it as: enhance [check] [where=gang|city] [up_to=N]"))
    node.opts["check"] = check
    node.opts["where"] = where
    node.opts["up_to"] = up_to
    if protect is not None:
        node.opts["protect"] = protect
    if protect_from is not None:
        node.opts["protect_from"] = protect_from


def _prep_dungeon(node: Node, rest: str, n: int):
    """dungeon [check] [<cave>]: the cave named, or the one set in Tools, Dungeons."""
    words = rest.strip()
    check = False
    m = re.match(r"^check\b\s*(.*)$", words, re.I)
    if m:
        check, words = True, m.group(1).strip()
    cave = words.strip('"').strip()
    known = {k.lower(): k for k in dungeon.CAVES}
    known.update({k.lower(): k for k in dungeon.WRAITH_CHOICES})
    if "," in cave:
        raise ScriptError(n, _("one cave only: a character goes into one cave a day"))
    if cave and cave.lower() not in known:
        raise ScriptError(n, _("no such dungeon: {name} (there are: {all})", name=cave,
                               all=", ".join(list(dungeon.CAVES) + [dungeon.WRAITH_CAVE])))
    node.opts.update(check=check, cave=known[cave.lower()] if cave else None)


def _prep_chores(node: Node, rest: str, n: int):
    words = rest.split()
    node.opts["check"] = "check" in [w.lower() for w in words]
    only: list[str] = []
    for w in words:
        if w.lower() == "check":
            continue
        if not w.lower().startswith("only="):
            raise ScriptError(n, _("write it as: chores [check] [only=bank,donation]"))
        only += [x.strip().lower() for x in w[5:].split(",") if x.strip()]
    unknown = [x for x in only if x not in chores.CHORES]
    if unknown:
        raise ScriptError(n, _("no such chore: {names} (there are: {all})", names=", ".join(unknown),
                               all=", ".join(chores.CHORES)))
    node.opts["only"] = only


def _construction_scan_words(words: list[str]) -> dict[str, str] | None:
    """construction_scan's words as {word: value}, or None when they don't make sense: at most one of
    publish= / auto= / then= (a kind), lines= (publishing only) and taken= (scanning only), each once.
    then= is auto= that still scans when the character can't publish (the scanner window's box)."""
    got: dict[str, str] = {}
    for word in words:
        key, sep, value = word.lower().partition("=")
        if not sep or key in got:
            return None
        got[key] = value
    hows = [h for h in ("publish", "auto", "then") if h in got]
    kinds = tuple(constructionscan.ENTRIES)
    if set(got) - {"publish", "auto", "then", "lines", "taken"} or len(hows) > 1 or any(got[h] not in kinds for h in hows):
        return None
    if any(got[w] not in ("yes", "no") for w in ("lines", "taken") if w in got):
        return None
    if ("lines" in got and not hows) or ("taken" in got and "publish" in got):
        return None
    return got


def _prep_construction_scan(node: Node, rest: str, n: int):
    got = _construction_scan_words(rest.split())
    if got is None:
        raise ScriptError(n, _("write it as: construction_scan, construction_scan publish=broadcast or "
                               "construction_scan auto=broadcast (announcement, broadcast or system), "
                               "and for an announcement add lines=yes or lines=no to choose a line to each "
                               "highland or one line; add taken=yes or taken=no to a scan to choose whether "
                               "the highlands taken from other gangs are read too"))
    for how in ("publish", "auto", "then"):
        if how in got:
            node.opts[how] = got[how]
    for word in ("lines", "taken"):
        if word in got:
            node.opts[word] = got[word] == "yes"


def _prep_sell_collection(node: Node, rest: str, n: int):
    w = rest.strip().lower()
    kinds = tuple(town.COLLECTION_BUYERS)
    if w and w not in kinds + ("all",):
        raise ScriptError(n, _("write it as: sell_collection  or  sell_collection fish (fish, ore or herb)"))
    node.opts["kinds"] = (kinds if w == "all" else (w,)) if w else None


MARKET_HOW = N_("write it as: market scan [sellers] | market search [item=\"<name>\"] [cheapest] [max=<price>] "
                  "[category=<name>] [pages=<n>] | market search mylist [pages=<n>] | "
                  "market seller <id>[,<id>] | "
                  "market buy [check] [item=\"<name>\" count=<n> max=<price> [cap=<gold>]]")


def _prep_market(node: Node, rest: str, n: int):
    """market scan [sellers] / search [...] / seller <ids> / buy [...]: the Market searcher and
    buyer (engine/market.py). With no words after search or buy, the window's own files."""
    try:
        words = shlex.split(rest)
    except ValueError as error:
        raise ScriptError(n, _(MARKET_HOW)) from error
    if not words or words[0].lower() not in ("scan", "search", "seller", "buy"):
        raise ScriptError(n, _(MARKET_HOW))
    what = words[0].lower()
    o: dict[str, Any] = {"what": what}
    cats = {market.category_name(c).lower(): c for c, _n in market.CATEGORIES}
    cats.update({name.lower(): c for c, name in market.CATEGORIES})
    for w in words[1:]:
        key, _eq, value = w.partition("=")
        key = key.lower()
        if what == "seller" and not _eq:
            ids = market.ids_of(w)
            if not ids:
                raise ScriptError(n, _("market seller needs seller IDs: market seller 1234,5678"))
            o.setdefault("sellers", []).extend(ids)
        elif not _eq and key == "mylist" and what == "search":
            o["mylist"] = True
        elif not _eq and key in ("sellers", "check", "cheapest"):
            o[key] = True
            if key == "cheapest":
                o["kind"] = "cheapest"
        elif key == "item":
            o["names"] = market.names_of(value)
        elif key in ("max", "count", "pages", "cap") and value.isdigit():
            o["max_price" if key == "max" else key] = int(value)
        elif key == "category" and value.lower() in cats:
            o["cat"] = cats[value.lower()]
        else:
            raise ScriptError(n, _(MARKET_HOW))
    if o.get("mylist") and set(o) - {"what", "mylist", "pages"}:
        raise ScriptError(n, _("market search mylist takes only pages=<n>: each item keeps its own most a unit"))
    if what == "seller" and not o.get("sellers"):
        raise ScriptError(n, _("market seller needs seller IDs: market seller 1234,5678"))
    if what == "buy" and o.get("names") and not o.get("count"):
        raise ScriptError(n, _("how many? write count=<n>"))
    node.opts.update(o)


def _prep_transfer(node: Node, rest: str, n: int):
    """transfer give / transfer take: one half of a lap of Tools, Arnebia transfer."""
    what = rest.strip().lower()
    if what not in ("give", "take"):
        raise ScriptError(n, _(transfer.HOW))
    node.opts["what"] = what


def _prep_visit(node: Node, rest: str, n: int):
    if not rest.strip():
        raise ScriptError(n, _("visit what? write: visit storehouse  or  visit Grocer John"))
    node.opts["what"] = rest.strip()


def _prep_count_item(node: Node, rest: str, n: int):
    m_sh = re.search(r'\b(?:at|where|from)\s*=\s*(?:"([^"]+)"|\'([^\']+)\'|(\S+))', rest, re.I)
    if m_sh:
        storehouse = m_sh.group(1) or m_sh.group(2) or m_sh.group(3)
        node.opts["storehouse"] = storehouse
        rest = (rest[:m_sh.start()] + " " + rest[m_sh.end():]).strip()
    m = re.match(r"^\s*(\{?[a-zA-Z_]\w*\}?|\d+)\s+(.+?)\s*$", rest)
    if not m:
        raise ScriptError(n, _("write it as: {cmd} 50 Large Red Potion", cmd=node.kind))
    token = m.group(1).strip("{}")
    node.opts["count"] = int(token) if token.isdigit() else token
    node.opts["item"] = m.group(2).strip('"')


def _prep_item_count(node: Node, rest: str, n: int):
    rest = rest.strip()
    if not rest:
        raise ScriptError(n, _("write it as: {cmd} Milkfish 20", cmd=node.kind))
    m_sh = re.search(r'\b(?:at|where|from)\s*=\s*(?:"([^"]+)"|\'([^\']+)\'|(\S+))', rest, re.I)
    if m_sh:
        storehouse = m_sh.group(1) or m_sh.group(2) or m_sh.group(3)
        node.opts["storehouse"] = storehouse
        rest = (rest[:m_sh.start()] + " " + rest[m_sh.end():]).strip()
    m1 = re.match(r"^\s*(\{?[a-zA-Z_]\w*\}?|\d+)\s+([\"'].+?[\"']|[a-zA-Z].*)\s*$", rest)
    if m1 and (m1.group(1).isdigit() or m1.group(2).startswith(('"', "'", "{"))):
        token = m1.group(1).strip("{}")
        node.opts["count"] = int(token) if token.isdigit() else token
        node.opts["item"] = m1.group(2).strip('"\'')
        return
    m = re.match(r"^\s*(.+?)(?:\s+(\{?[a-zA-Z_]\w*\}?|\d+))?\s*$", rest)
    if not m or not m.group(1).strip():
        raise ScriptError(n, _("write it as: {cmd} Milkfish 20", cmd=node.kind))
    node.opts["item"] = m.group(1).strip('"\'')
    if m.group(2):
        token = m.group(2).strip("{}")
        node.opts["count"] = int(token) if token.isdigit() else token
    else:
        node.opts["count"] = None


def _prep_equip_lv15(node: Node, rest: str, n: int):
    node.opts["source"] = rest.strip().strip('"') or "store_then_shop"


def _prep_breakdown(node: Node, rest: str, n: int):
    rest = rest.strip()
    if not rest:
        node.opts["item"], node.opts["count"] = None, None
        return
    m1 = re.match(r"^\s*(\{?[a-zA-Z_]\w*\}?|\d+)\s+(.+?)\s*$", rest)
    if m1:
        token = m1.group(1).strip("{}")
        node.opts["count"] = int(token) if token.isdigit() else token
        node.opts["item"] = m1.group(2).strip('"')
        return
    m2 = re.match(r"^\s*(.+?)(?:\s+(\{?[a-zA-Z_]\w*\}?|\d+))?\s*$", rest)
    if m2:
        item = m2.group(1).strip('"')
        node.opts["item"] = item
        if m2.group(2):
            token = m2.group(2).strip("{}")
            node.opts["count"] = int(token) if token.isdigit() else token
        else:
            node.opts["count"] = None
        return
    raise ScriptError(n, _("write it as: breakdown [count] [item]"))


def _prep_make_crystals(node: Node, rest: str, n: int):
    """make_crystals <kind> <level> [count] [where=gang|city]"""
    words = rest.strip().split()
    if len(words) < 2:
        raise ScriptError(n, _("write it as: make_crystals weapon 2 [count] [where=gang|city]"))
    node.opts["kind"] = words[0]
    lvl_token = words[1].strip("{}")
    if lvl_token.isdigit():
        node.opts["level"] = int(lvl_token)
    elif re.match(r"^[a-zA-Z_]\w*$", lvl_token):
        node.opts["level"] = lvl_token
    else:
        raise ScriptError(n, _("make_crystals level must be a number or variable, e.g. 2 or {crystal_level}"))
    count = None
    where = None
    for w in words[2:]:
        if w.lower().startswith("where="):
            where = w.split("=", 1)[1].strip('"').lower()
        elif w.strip("{}").isdigit():
            count = int(w.strip("{}"))
        elif re.match(r"^\{?[a-zA-Z_]\w*\}?$", w):
            count = w.strip("{}")
    node.opts["count"] = count
    if where:
        node.opts["where"] = where


def _prep_choose(node: Node, rest: str, n: int):
    text = rest.strip()
    if not text:
        raise ScriptError(n, _("choose what? write: choose Tulip City"))
    if len(text) > 2 and text.startswith("/") and text.endswith("/"):
        try:
            re.compile(text[1:-1])
        except re.error as e:
            raise ScriptError(n, _("bad pattern: {why}", why=e))
        node.opts["pattern"] = text[1:-1]
    else:
        node.opts["pattern"] = re.escape(text.strip('"'))


def _prep_walk(node: Node, rest: str, n: int):
    parts = _split(rest.replace(",", " "), n)
    if len(parts) != 2:
        raise ScriptError(n, _("write it as: walk x y"))
    node.opts["cell"] = (int(_number(parts[0], n, "x")), int(_number(parts[1], n, "y")))


def _prep_key(node: Node, rest: str, n: int):
    parts = _split(rest, n)
    if not parts:
        raise ScriptError(n, _("which key?"))
    node.opts["key"] = parts[0].lower()
    node.opts["ms"] = int(_number(parts[1], n, "milliseconds")) if len(parts) > 1 else 60


def _prep_hold(node: Node, rest: str, n: int):
    parts = _split(rest, n)
    if len(parts) != 2:
        raise ScriptError(n, _("write it as: hold key seconds"))
    node.opts["key"], node.opts["secs"] = parts[0].lower(), _number(parts[1], n, "seconds")


def _prep_wait(node: Node, rest: str, n: int):
    node.opts["secs"] = _number(rest, n, "seconds")


def _farm_options(rest: str, n: int) -> tuple[dict[str, Any], str]:
    """farm's name=value words, as written (until= takes the rest of the line: a condition may hold
    spaces and quotes)."""
    opts: dict[str, Any] = {}
    m = re.search(r"(?:^|\s)until=", rest)
    if m:
        opts["until"] = rest[m.end():].strip()
        rest = rest[:m.start()]
        if not opts["until"]:
            raise ScriptError(n, _("until= needs a condition, for example: until=kills >= 100"))
    for part in _split(rest, n):
        key, eq, value = part.partition("=")
        key = key.lower()
        if not eq or key not in FARM_OPTIONS:
            raise ScriptError(n, _("farm doesn't know '{opt}'. It takes: {opts}", opt=part,
                                   opts=", ".join(FARM_OPTIONS)))
        opts[key] = value
    return opts, rest


def _farm_area(text: str, n: int) -> list[int]:
    box = [int(_number(v, n, "area")) for v in text.split(",")]
    if len(box) != 4:
        raise ScriptError(n, _("area is four numbers: x1,y1,x2,y2"))
    return [min(box[0], box[2]), min(box[1], box[3]), max(box[0], box[2]), max(box[1], box[3])]


def _farm_cells(text: str, n: int, size: int, what: str) -> list[list[int]]:
    """"x,y;x,y" (size 2) or "x,y,r;..." (size 3) as lists of numbers."""
    out: list[list[int]] = []
    for part in text.split(";"):
        if not part.strip():
            continue
        nums = [int(_number(v.strip(), n, what)) for v in part.split(",")]
        if len(nums) != size or any(v < 0 for v in nums):
            raise ScriptError(n, _("points is x,y;x,y;... (up to 10)") if size == 2
                              else _("nogo is x,y,radius;x,y,radius;..."))
        out.append(nums)
    return out


def _farm_choices(opts: dict[str, Any], n: int):
    if "points" in opts and "patrol" not in opts:
        opts["patrol"] = "points"         # points alone: go round them
    if opts.get("patrol", "random") not in ("random", "full", "quick", "short", "points"):
        raise ScriptError(n, _("patrol is random, full, quick, short or points"))
    if opts.get("patrol") == "points" and not opts.get("points"):
        raise ScriptError(n, _("patrol=points needs points=x,y;x,y;..."))
    if len(opts.get("points") or []) > MOST_POINTS:
        raise ScriptError(n, _("points is x,y;x,y;... (up to 10)"))
    if opts.get("elites", "fight") not in ("fight", "avoid"):
        raise ScriptError(n, _("elites is fight or avoid"))
    for rx in ("only", "skip"):
        if rx in opts:
            try:
                re.compile(opts[rx])
            except re.error:
                raise ScriptError(n, _("{opt} isn't a valid name pattern", opt=rx))


def _prep_farm(node: Node, rest: str, n: int):
    opts, rest = _farm_options(rest, n)
    if "map" in opts and str(opts["map"]).strip().lower() == BEST_MAP:
        opts["map"] = BEST_MAP            # chosen when the line runs, for the level then (best_map)
    elif "map" in opts:
        opts["map"] = atlas.resolve(opts["map"])
        if opts["map"] is None:
            raise ScriptError(n, _("unknown map: {map}", map=rest))
    for num in ("minutes", "kills"):
        if num in opts:
            opts[num] = _number(opts[num], n, num)
    if "area" in opts:
        opts["area"] = _farm_area(opts["area"], n)
    if "points" in opts:
        opts["points"] = _farm_cells(opts["points"], n, 2, "points")
    if "nogo" in opts:
        opts["nogo"] = _farm_cells(opts["nogo"], n, 3, "nogo")
    _farm_choices(opts, n)
    if "until" in opts:
        opts["until_text"] = opts["until"]
        opts["until"] = compile_expr(opts["until"], n)
    node.opts = opts


def _prep_say(node: Node, rest: str, n: int):
    node.opts["parts"] = [(compile_expr(m, n) if i % 2 else m)
                          for i, m in enumerate(re.split(r"\{([^}]*)\}", rest))]


def _prep_chat(node: Node, rest: str, n: int):
    """chat <room> <text>: a line on a game chat channel (CHAT_ROOMS), {values} worked out as say's."""
    room, _sp, text = rest.strip().partition(" ")
    if room.lower() not in CHAT_ROOMS:
        raise ScriptError(n, _("chat to which room? write: chat <room> <text>, the room one of: {rooms}",
                               rooms=", ".join(CHAT_ROOMS)))
    if not text.strip():
        raise ScriptError(n, _("chat: write the text after the room"))
    node.opts["room"] = CHAT_ROOMS[room.lower()]
    _prep_say(node, text.strip(), n)


def _prep_use(node: Node, rest: str, n: int):
    """use <item>: an item from the bag (quotes for a name with spaces are welcome, not needed)."""
    words = _split(rest, n)
    if not words:
        raise ScriptError(n, _("use what? write: use <item name>"))
    node.opts["item"] = " ".join(words)


def _prep_wait_until(node: Node, rest: str, n: int):
    """wait_until <condition> [timeout=<seconds>]: 60 seconds unless said, a day at most."""
    m = re.search(r"\s+timeout=(\S+)\s*$", rest)
    cond = rest[:m.start()] if m else rest
    secs = _number(m.group(1), n, "timeout") if m else 60.0
    if not 1 <= secs <= WAIT_UNTIL_MOST:
        raise ScriptError(n, _("wait_until: timeout= is from 1 to {most} seconds, not {value}",
                               most=int(WAIT_UNTIL_MOST), value=m.group(1) if m else secs))
    node.expr = compile_expr(cond, n)
    node.opts["secs"] = secs


def _prep_login(node: Node, rest: str, n: int):
    words = _split(rest, n)
    if len(words) > 1:
        raise ScriptError(n, _("write it as: login  or  login <character>"))
    node.opts["character"] = words[0] if words else None


def _prep_sound(node: Node, rest: str, n: int):
    timeout = 30.0
    parts = rest.rsplit(" timeout=", 1) if node.kind == "sound_wait" else [rest]
    if len(parts) == 2:
        timeout = _number(parts[1], n, "timeout")
        if timeout < 0:
            raise ScriptError(n, _("Sound wait timeout cannot be negative."))
    try:
        ids = sounds.IdSet.parse(parts[0])
    except ValueError as error:
        raise ScriptError(n, str(error)) from error
    if node.kind == "sound_wait" and ids.is_empty():
        raise ScriptError(n, _("sound_wait needs at least one sound ID, or all."))
    node.opts.update(ids=ids.text, timeout=timeout)


def _prep_keyboard_profile(node: Node, rest: str, n: int):
    args = _split(rest, n)
    if len(args) != 1:
        raise ScriptError(n, _("Use keyboard_profile followed by one quoted profile name."))
    try:
        node.opts["name"] = keyboard.profile_name(args[0])
    except ValueError as error:
        raise ScriptError(n, str(error)) from error


PREPARE = {
    "login": _prep_login,
    "switch_character": _prep_login,
    keyboard.COMMAND: _prep_keyboard_profile,
    "while": _prep_condition, "if": _prep_condition, "repeat": _prep_repeat, "set": _prep_set,
    "stop_when": _prep_stop_when, "end_at": _prep_end_at, "keep_drop": _prep_keep_drop, "keep_level": _prep_keep_level, "travel": _prep_travel, "go": _prep_go,
    "follow": _prep_follow, "come": _prep_player, "talk": _prep_talk, "survey": _prep_survey,
    "triggers": _prep_triggers, "gem_maker": _prep_check_only, "gem_breaker": _prep_check_only, "potion_maker": _prep_check_only, "craft_equipment": _prep_check_only, "enhance": _prep_enhance, "make_crystals": _prep_make_crystals, "chores": _prep_chores, "bounties": _prep_check_only, "construction_scan": _prep_construction_scan, "visit": _prep_visit,
    "gather": _prep_check_only, "lose_xp": _prep_check_only, "dungeon": _prep_dungeon, "events": _prep_check_only, "sell_collection": _prep_sell_collection, "buy_collection": _prep_check_only,
    "market": _prep_market, "transfer": _prep_transfer,
    "buy": _prep_count_item, "withdraw": _prep_count_item, "sell": _prep_item_count, "deposit": _prep_item_count,
    "breakdown": _prep_breakdown,
    "equip_lv15": _prep_equip_lv15,
    "choose": _prep_choose, "walk": _prep_walk, "key": _prep_key, "hold": _prep_hold, "wait": _prep_wait,
    "farm": _prep_farm, "say": _prep_say, "chat": _prep_chat, "use": _prep_use, "wait_until": _prep_wait_until,
    "sound_watch": _prep_sound, "sound_mute": _prep_sound, "sound_wait": _prep_sound,
}     # call, sub and stop take nothing to check


# ---------------------------------------------------------------- running
class Runner:
    own_lists = False             # `triggers off`: the script does its own Before/After farming steps

    def __init__(self, bot: Bot, text: str):
        self.bot = bot
        self.main, self.subs, self.on_stop = parse(text)
        # `triggers off` anywhere at the top: the script carries its own Before/After steps
        self.own_lists = any(node.kind == "triggers" for node in self.main)
        self.vars: dict[str, Any] = dict(sound_received=False, sound_id=0, sound_x=0.0, sound_y=0.0,
                                         sound_muted=False, sound_positioned=False, wait_met=False, used=False)
        self.call_depth = 0
        self.watched: set[Node] = set()
        self.skipped_farms = 0          # farms in a row skipped as already done (SKIPPED_MOST)
        self.sheet_asked = -1e9         # when drop_left last asked the game for the sheet
        # Where the run is (engine/resume.py): one frame per block being run, its line ("i") and
        # what the line there has done (a loop's "turn", an if's "branch", a farm's progress).
        self.trail: list[dict[str, Any]] = []
        self.ahead: list[dict[str, Any]] = []     # carrying on: the saved frames still to reach
        self.arriving: tuple[Node, dict[str, Any]] | None = None   # the saved line being gone into
        self.unwinding = False          # an exception is leaving the blocks: the trail is no place
        self.minutes_before = 0.0       # carrying on: what the interrupted run had already done
        self.kills_before = 0

    def names(self) -> dict[str, Any]:
        """What an expression can read: the script's own values, then the game's (hp, map...)."""
        b = self.bot
        me = b.me()
        sheet: dict[str, Any] = me.get("sheet") or {}
        snap_map = b.a.json("mem map")
        hp, top = me.get("hp", 0), me.get("maxhp", 0) or 1
        reading = b.mp_now(me, clock_for(b).time())
        mp, maxmp = reading if reading else (sheet.get("mp", -1), sheet.get("maxmp", -1))
        names: dict[str, Any] = dict(self.vars)
        names.update(hp=hp, maxhp=top, hp_pct=round(100.0 * hp / top, 1), mp=mp, maxmp=maxmp,
                     mp_pct=round(100.0 * mp / maxmp, 1) if maxmp > 0 else -1, level=sheet.get("level", -1),
                     map=snap_map.get("id"), map_name=snap_map.get("name"), x=me["x"], y=me["y"],
                     kills=b.kills + self.kills_before, minutes=round(b.minutes() + self.minutes_before, 2),
                     clock=time.strftime("%H:%M"))
        names["monsters"] = _Lazy(lambda: len(b.targets(b.snap())))
        names["arnebia"] = _Lazy(lambda: town.counts(b).get("arnebia", 0))
        names["drop_left"] = _Lazy(lambda: self.drop_left(sheet))
        # boss and boss_dist from ONE read: "boss != "" and boss_dist < 20" must not see two moments
        seen: list[tuple[str, float]] = []

        def boss_now() -> tuple[str, float]:
            if not seen:
                seen.append(self.boss_seen())
            return seen[0]
        names["boss"] = _Later(lambda: boss_now()[0])
        names["boss_dist"] = _Later(lambda: boss_now()[1])
        names["in_dungeon"] = _Later(lambda: xpcard.in_dungeon(b))
        load, most = sheet.get("load"), sheet.get("maxload")
        names["bag_pct"] = (round(100.0 * load / most, 1) if isinstance(load, (int, float)) and
                            isinstance(most, (int, float)) and most > 0 else -1)
        names["deaths"] = int(getattr(b, "deaths", 0) or 0)
        r: dict[str, Any] = b.tally.result() if b.tally else {}
        picked: dict[str, int] = r.get("picked") or {}
        names.update(arnebia_gained=r.get("arnebia", 0), contribution_gained=r.get("contribution", 0),
                     xp_gained=r.get("experience", 0), levels_gained=r.get("levels", 0),
                     shards_gained=sum(v for n, v in picked.items() if stats.is_shard(n)),
                     storehouse_full=getattr(b, "storehouse_is_full", False),
                     last_deposited=self.vars.get("last_deposited", 0),
                     last_withdrawn=self.vars.get("last_withdrawn", 0),
                     enhance_done=_Lazy(lambda: bool(self.vars.get("enhance_done", False))),
                     enhance_result=_Lazy(lambda: str(self.vars.get("enhance_result", ""))))
        def _get_char_class() -> str:
            p_cls = b.p.get("scan", {}).get("class")
            if p_cls:
                return str(p_cls)
            cname = me.get("name")
            if cname:
                try:
                    prof = settings.load_profile(cname)
                    prof_cls = prof.get("scan", {}).get("class")
                    if prof_cls:
                        return str(prof_cls)
                except Exception:
                    pass
            try:
                sk = b.a.json("mem skills")
                if isinstance(sk, dict):
                    learned_rows = sk.get("combat", [])
                    snames = {r["name"] for r in learned_rows if r.get("name")}
                    if snames:
                        know = combat.knowledge()
                        cls = max(know, key=lambda c: len(snames & {s["name"] for s in know[c]}), default=None)
                        if cls:
                            return cls
            except Exception:
                pass
            return "Hunter"

        names["char_class"] = _Lazy(_get_char_class)
        names["my_class"] = _Lazy(_get_char_class)
        return names

    def drop_left(self, sheet: dict[str, Any]) -> int:
        """Minutes of the day's drop time left, from the character sheet; -1 when it hasn't said.
        No reading yet (a run that hasn't killed anything): the sheet is asked for, at most once a
        minute."""
        left = stats.drop_left(sheet)
        now = clock_for(self.bot).time()
        ask = getattr(self.bot, "ask_sheet", None)
        if left is None and ask is not None and now - self.sheet_asked >= 60:
            self.sheet_asked = now
            got = ask(force=True)
            left = stats.drop_left(got) if jsonio.is_object(got) else None
        return -1 if left is None else int(left // 60)

    def funcs(self) -> dict[str, Callable[..., Any]]:
        def bag(item: str) -> int:
            want = str(item).strip().lower()
            c = town.counts(self.bot)
            if want in c:
                return c[want]
            rows = self.bot.a.json("mem bag")
            if not jsonio.is_array(rows):
                return 0
            exact = [r["count"] for r in rows if (r.get("name") or "").strip().lower() == want]
            return sum(exact) if exact else sum(r["count"] for r in rows if want in (r.get("name") or "").lower())

        def _is_enhanced(r: dict[str, Any], name: str) -> bool:
            # Memory 'p' is binding/slot flags in Mist World, NOT enhancement level.
            # Enhanced/refined equipment is strictly identified by name quality or explicit +level.
            if re.search(r"\+\d+", name) or re.search(r"enhancement\s+level:\s*[1-9]\d*", name, re.I):
                return True
            if re.search(r"\b(Refined|Sophisticated|Flawless|Epic|Legendary|Heavenly|Godbless)\b", name, re.I):
                return True
            return False

        def bag_refined(item: str) -> int:
            want = str(item).strip().lower()
            want_pat = r"\s+".join(re.escape(w) for w in want.split())
            rx_want = re.compile(want_pat, re.I)
            tot = 0
            eq_rows = self.bot.a.json("mem equipment")
            if jsonio.is_array(eq_rows):
                for r in eq_rows:
                    if jsonio.is_object(r) and int(r.get("equipped") or 0) <= 0:
                        name = str(r.get("name") or "")
                        if rx_want.search(name) and _is_enhanced(r, name):
                            tot += max(1, int(r.get("count") or 1))
            bag_rows = self.bot.a.json("mem bag")
            if jsonio.is_array(bag_rows):
                for r in bag_rows:
                    if jsonio.is_object(r):
                        name = str(r.get("name") or "")
                        if rx_want.search(name) and _is_enhanced(r, name):
                            tot += int(r.get("count") or 0)
            return tot

        def bag_unrefined(item: str) -> int:
            want = str(item).strip().lower()
            want_pat = r"\s+".join(re.escape(w) for w in want.split())
            rx_want = re.compile(want_pat, re.I)
            tot = 0
            eq_rows = self.bot.a.json("mem equipment")
            if jsonio.is_array(eq_rows):
                for r in eq_rows:
                    if jsonio.is_object(r) and int(r.get("equipped") or 0) <= 0:
                        name = str(r.get("name") or "")
                        if rx_want.search(name) and not _is_enhanced(r, name):
                            tot += max(1, int(r.get("count") or 1))
            bag_rows = self.bot.a.json("mem bag")
            if jsonio.is_array(bag_rows):
                for r in bag_rows:
                    if jsonio.is_object(r):
                        name = str(r.get("name") or "")
                        if rx_want.search(name) and not _is_enhanced(r, name):
                            tot += int(r.get("count") or 0)
            return tot

        def bag_at_level(item: str, level: Any = 5) -> int:
            want = str(item).strip().lower()
            want_pat = r"\s+".join(re.escape(w) for w in want.split())
            rx_want = re.compile(want_pat, re.I)
            try:
                target_lv = int(level)
            except (ValueError, TypeError):
                target_lv = 5

            def _item_level(r: dict[str, Any], name: str) -> int:
                p_val = r.get("p")
                if isinstance(p_val, int) and not isinstance(p_val, bool) and p_val > 0:
                    return p_val
                m = re.search(r"\+(\d+)", name) or re.search(r"enhancement\s+level:\s*(\d+)", name, re.I)
                return int(m.group(1)) if m else 0

            tot = 0
            eq_rows = self.bot.a.json("mem equipment")
            if jsonio.is_array(eq_rows):
                for r in eq_rows:
                    if jsonio.is_object(r) and int(r.get("equipped") or 0) <= 0:
                        name = str(r.get("name") or "")
                        if rx_want.search(name) and _item_level(r, name) >= target_lv:
                            tot += max(1, int(r.get("count") or 1))
            bag_rows = self.bot.a.json("mem bag")
            if jsonio.is_array(bag_rows):
                for r in bag_rows:
                    if jsonio.is_object(r):
                        name = str(r.get("name") or "")
                        if rx_want.search(name) and _item_level(r, name) >= target_lv:
                            tot += int(r.get("count") or 0)
            return tot

        def rand(a: float, b: float) -> int:
            return random.randint(int(a), int(b))

        def storehouse_count(item: str = "", storehouse: str = "") -> int:
            return town.storehouse_count(self.bot, str(item).strip() if item else "",
                                         storehouse=str(storehouse).strip() if storehouse else None)

        def default_weapon(level: Any = 30, cls: Any = "") -> str:
            try:
                lvl = int(level)
            except (ValueError, TypeError):
                lvl = 30
            c = str(cls or self.names().get("char_class") or "Hunter").strip()
            from ..knowledge import DEFAULT_WEAPONS
            return DEFAULT_WEAPONS.get((lvl, c)) or DEFAULT_WEAPONS.get((lvl, "Hunter")) or "Bow of chaser"

        def near(name: str) -> float:
            """Tiles to the player of that name in view (the whole name, any case); -1 when not."""
            snap = self.bot.snap()
            them = follow.find_player(snap, str(name))
            if them is None:
                return -1
            me = snap["self"]
            return round(math.hypot(them["x"] - me["x"], them["y"] - me["y"]), 1)

        return {
            "bag": bag,
            "bag_refined": bag_refined,
            "bag_unrefined": bag_unrefined,
            "bag_at_level": bag_at_level,
            "storehouse": storehouse_count,
            "storehouse_count": storehouse_count,
            "random": rand,
            "min": min,
            "max": max,
            "abs": abs,
            "round": round,
            "int": int,
            "default_weapon": default_weapon,
            "near": near,
        }

    def boss_seen(self) -> tuple[str, float]:
        """(name, tiles) of the nearest field boss in view; ("", -1) with none."""
        snap = self.bot.snap()
        me = snap["self"]
        seen = [(math.hypot(e["x"] - me["x"], e["y"] - me["y"]), str(e.get("name") or "")) for e in bosses.in_sight(snap)]
        if not seen:
            return "", -1
        d, name = min(seen)
        return name, round(d, 1)

    def value(self, expr: ast.expr | None, line: int) -> Any:
        """An expression's value now (Any: see evaluate)."""
        if expr is None:
            raise Stopped(_("line {n}: a condition or value is missing", n=line))
        try:
            v = evaluate(expr, self.names(), self.funcs())
            v = v.get() if isinstance(v, _Lazy) else v
            _check_value(v, line)
            return v
        except KeyError as e:
            raise Stopped(_("line {n}: {name} has no value yet (set it first)", n=line, name=e.args[0]))
        except (TypeError, OverflowError, ZeroDivisionError, ValueError) as e:
            raise Stopped(_("line {n}: {err}", n=line, err=e))

    # ------------------------------------------------------------ the run's place
    def resume_from(self, row: dict[str, Any]) -> None:
        """Carry on an interrupted run (engine/resume.py): its place, its values, its minutes and kills."""
        path: list[Any] = row.get("path") or []
        self.ahead = [dict(f) for f in path if jsonio.is_object(f)]
        saved: dict[str, Any] = row.get("vars") or {}
        self.vars.update({k: v for k, v in saved.items() if isinstance(v, (int, float, str, bool))})
        self.minutes_before = float(row.get("minutes") or 0.0)
        self.kills_before = int(row.get("kills") or 0)

    def position(self) -> dict[str, Any] | None:
        """Where the run is now, to save (engine/resume.py); None when it can't be told (the blocks
        are being left, or another thread changed a frame while it was read: the next save will do)."""
        if self.unwinding or not self.trail:
            return None
        b = self.bot
        now = clock_for(b).time()
        try:
            frames: list[dict[str, Any]] = []
            for f in list(self.trail):
                g = {k: v for k, v in list(f.items()) if not k.startswith("_")}
                if "_farm_at" in f:
                    g["farm_minutes"] = round(float(f.get("_farm_m0", 0.0)) + (now - float(f["_farm_at"])) / 60.0, 2)
                    g["farm_kills"] = int(f.get("_farm_k0", 0)) + b.kills - int(f["_farm_kills"])
                frames.append(g)
        except (RuntimeError, KeyError, TypeError, ValueError):
            return None
        values = {k: v for k, v in list(self.vars.items()) if isinstance(v, (int, float, str, bool))}
        return {"path": frames, "vars": values, "minutes": round(b.minutes() + self.minutes_before, 2),
                "kills": b.kills + self.kills_before}

    def _arrive(self, node: Node) -> dict[str, Any] | None:
        """The saved frame of this line when the run is carrying on into it (once), else None."""
        if self.arriving is not None and self.arriving[0] is node:
            frame = self.arriving[1]
            self.arriving = None
            return frame
        return None

    def run(self) -> None:
        try:
            self.block(self.main)
            self.bot.log(_("script finished"))
        except _End as e:
            self.bot.log(str(e) or _("script stopped itself"))
        except (GameLost, WrongCharacter):
            raise                 # no on_stop: the game is gone, or another character is in it
        except Stopped as e:
            if self.bot.stop_event.is_set():
                raise
            self.bot.log(_("STOPPED: {why}", why=e))
            self.finish()
            raise
        self.finish()

    def finish(self) -> None:
        if not self.on_stop:
            return
        self.bot.log(_("running on_stop"))
        self.bot.watches = []
        try:
            self.block(self.on_stop)
        except (_End, _Break):
            pass

    def block(self, nodes: list[Node]) -> None:
        saved = self.ahead.pop(0) if self.ahead else None
        start = min(max(0, int(saved.get("i", 0))), len(nodes)) if saved else 0
        frame: dict[str, Any] = {"i": start}
        self.trail.append(frame)
        try:
            for i, node in enumerate(nodes):
                if i < start:
                    if node.kind in resume.KEPT:
                        self._line(node)    # carrying on: what sets how the run ends still counts
                    continue
                frame.clear()
                frame["i"] = i
                if saved is not None and i == start:
                    self.arriving = (node, saved)
                    if node.kind not in resume.OPENS:
                        self.ahead.clear()    # nothing deeper to reach
                self.unwinding = False
                self._line(node)
        except BaseException:
            self.unwinding = True     # the place to keep is the last one saved, not this
            raise
        finally:
            self.trail.pop()

    def _line(self, node: Node) -> None:
        self.bot.check()
        deaths = 0
        while True:
            try:
                self.unwinding = False
                self.step(node)
                break
            except Respawned:
                # died during this line (travel, walk, talk...) and came back: do it again
                deaths += 1
                if deaths >= 3:
                    raise Stopped(_("line {n}: died every time I tried it", n=node.line))
                self.bot.log(_("line {n} again after respawning", n=node.line))

    LOOP_TURNS = 20.0     # a loop goes round at most this often a second

    @classmethod
    def loop_pause(cls, began: float, clock: Clock = CLOCK) -> float:
        """The pause after one turn of a repeat or while: a moment after a turn that did something,
        longer after one that took no time (waiting for HP to drop, say), so a script polling the
        game never reads it a hundred times a second."""
        return max(0.01, 1.0 / cls.LOOP_TURNS - (clock.time() - began))

    def step(self, node: Node) -> None:
        """One command: the method for its kind, _do_<kind> (a kind with none does nothing here:
        sub and on_stop blocks are kept aside when the script is read)."""
        do = getattr(self, "_do_" + node.kind, None)
        if do is not None:
            do(node, self.bot, node.opts)

    def _loop_turn(self, body: list[Node], began: float) -> bool:
        """One turn of a repeat or while; False when a break ended the loop."""
        b = self.bot
        try:
            self.block(body)
        except _Break:
            return False
        b.sleep(self.loop_pause(began, clock_for(b)))
        return True

    def _do_repeat(self, node: Node, b: Bot, o: dict[str, Any]):
        frame = self.trail[-1]
        saved = self._arrive(node)
        count = max(0, int(saved.get("turn", 1)) - 1) if saved else 0
        while o["times"] is None or count < o["times"]:
            count += 1
            frame["turn"] = count
            if not self._loop_turn(node.body, clock_for(b).time()):
                break

    def _do_while(self, node: Node, b: Bot, o: dict[str, Any]):
        inside = self._arrive(node) is not None    # carrying on inside it: that turn goes on first
        while inside or self.value(node.expr, node.line):
            inside = False
            if not self._loop_turn(node.body, clock_for(b).time()):
                break

    def _do_if(self, node: Node, b: Bot, o: dict[str, Any]):
        frame = self.trail[-1]
        saved = self._arrive(node)
        taken = saved.get("branch") if saved else None
        if isinstance(taken, int) and 0 <= taken < len(node.branches):
            frame["branch"] = taken        # carrying on inside the branch it had taken
            self.block(node.branches[taken][1])
            return
        for k, (cond, body) in enumerate(node.branches):
            if cond is None or self.value(cond, node.line):
                frame["branch"] = k
                self.block(body)
                break

    def _do_break(self, node: Node, b: Bot, o: dict[str, Any]):
        raise _Break()

    def _do_call(self, node: Node, b: Bot, o: dict[str, Any]):
        self.call_depth += 1
        try:
            if self.call_depth > MAX_CALL_DEPTH:
                raise Stopped(_("line {n}: subs are nested more than {max} calls deep",
                                n=node.line, max=MAX_CALL_DEPTH))
            self.block(self.subs[node.args])
        finally:
            self.call_depth -= 1

    def _do_set(self, node: Node, b: Bot, o: dict[str, Any]):
        self.vars[o["name"]] = self.value(node.expr, node.line)

    def _do_stop_when(self, node: Node, b: Bot, o: dict[str, Any]):
        expr, line = node.expr, node.line
        if node not in self.watched:      # a stop_when in a loop must not pile up watchers
            self.watched.add(node)
            began: float | None = getattr(b, "started", None)
            start = began - self.minutes_before * 60.0 if began is not None else None   # carried on: the first part's
            # the stop time's next minute from when the line is reached - from the first part's
            # start for a run carried on (it was reached then; a hand-written script's line reached
            # later in a run waits for its own next minute)
            at: float | None = None
            if start is not None:
                at = end_time(expr, start, start if self.minutes_before else clock_for(b).time())
            if at is not None and _clock_rule(expr):
                # `clock == "04:30"` is true for one minute only: a run busy all through it (a wait,
                # logging back in, a game opened again, a pause) farmed on until the daily stop.
                # Past the first such time since the run began, it is over all the same
                clock = clock_for(b)
                b.watches.append((lambda: bool(self.value(expr, line)) or clock.time() >= at, o["message"]))
            else:
                b.watches.append((lambda: bool(self.value(expr, line)), o["message"]))
            if b.tally is not None and at is not None:   # the results' Time remaining counts down to it
                b.tally.deadline(at)

    def _do_stop(self, node: Node, b: Bot, o: dict[str, Any]):
        raise _End(node.args)

    def _do_sound_watch(self, node: Node, b: Bot, o: dict[str, Any]):
        try:
            sounds.watch(b.a, o["ids"])
        except AgentError as error:
            raise Stopped(str(error)) from error

    def _do_sound_mute(self, node: Node, b: Bot, o: dict[str, Any]):
        try:
            sounds.mute(b.a, o["ids"])
        except AgentError as error:
            raise Stopped(str(error)) from error

    def _do_sound_wait(self, node: Node, b: Bot, o: dict[str, Any]):
        self.vars.update(sound_received=False, sound_id=0, sound_x=0.0, sound_y=0.0,
                         sound_muted=False, sound_positioned=False)
        ids = sounds.IdSet.parse(o["ids"])
        listening = False
        try:
            # Establish the cursor before subscribing: historical requests never trigger a wait.
            cursor = sounds.events(b.a, 0)["now"]
            from . import listening as run_sounds
            # its own ids with the run's (the farm's, the team's): only its own end the wait
            status = sounds.listen(b.a, run_sounds.with_ours(b, ids.text))
            listening = True
            if not status["hooked"]:
                raise Stopped(_("Sound observer is unavailable: {reason}", reason=status["reason"]))
            deadline = clock_for(b).time() + o["timeout"]
            while True:
                b.check()
                batch = sounds.events(b.a, cursor)
                cursor = batch["now"]
                if batch["lost"]:
                    raise Stopped(_("Sound events were lost because the observer buffer filled. Start the wait again."))
                for event in batch["events"]:
                    if ids.has(event["id"]):
                        self.vars.update(sound_received=True, sound_id=event["id"],
                                         sound_x=event["x"] if event["x"] is not None else 0.0,
                                         sound_y=event["y"] if event["y"] is not None else 0.0,
                                         sound_muted=event["muted"],
                                         sound_positioned=event["x"] is not None and event["y"] is not None)
                        return
                remaining = deadline - clock_for(b).time()
                if remaining <= 0:
                    return
                b.sleep(min(0.1, remaining))
        except AgentError as error:
            raise Stopped(str(error)) from error
        finally:
            if listening:
                from . import listening as run_sounds
                try:
                    sounds.listen(b.a, run_sounds.wanted(b))    # the run's own sounds again, or "off"
                except (AgentError, OSError):
                    # Closing a failed link also releases its subscription on the agent.
                    b.log(_("Could not release sound listening; it is released when the connection closes."))

    def _do_travel(self, node: Node, b: Bot, o: dict[str, Any]):
        b.travel(o["map"], o.get("cell"))

    def _do_go(self, node: Node, b: Bot, o: dict[str, Any]):
        if o.get("dungeon"):
            e = dungeons.find(o["dungeon"])      # now: a circle learned since is included
            if e is None:
                raise Stopped(_("no known entrance for the dungeon {name}", name=o["dungeon"]))
            b.go_dungeon(e, o.get("talk", False))
        else:
            b.go(o["map"], o.get("cell"), o.get("npc"), o.get("talk", False))

    def _do_talk(self, node: Node, b: Bot, o: dict[str, Any]):
        if not b.talk(o["npc"], o.get("cell")):
            raise Stopped(_("couldn't talk to {npc}", npc=o["npc"]))

    def _do_follow(self, node: Node, b: Bot, o: dict[str, Any]):
        follow.follow(b, o["player"], o.get("follow"))

    def _do_come(self, node: Node, b: Bot, o: dict[str, Any]):
        answer = follow.come_to(b, o["player"], o.get("map"), o.get("cell"))
        b.log(answer)
        tell: Callable[[str], None] | None = getattr(b, "tell", None)   # a bot in the tests may have none
        if tell:
            tell(answer)

    def _do_survey(self, node: Node, b: Bot, o: dict[str, Any]):
        survey.survey(b, o["scope"], brief=o["brief"])

    # The Tools menu's jobs (engine/activities.py): the same code triggers and schedules run
    def _do_activity(self, node: Node, b: Bot, o: dict[str, Any]):
        extra = o
        if "multi_gather_slot" in getattr(self, "vars", {}):
            extra = {**o, "multi_gather_slot": self.vars["multi_gather_slot"]}
        activities.run(b, node.kind, o.get("check", False), extra)

    def _do_christmas_event(self, node: Node, b: Bot, o: dict[str, Any]):
        from . import events
        msg, _ok = events.run_christmas(b)
        if msg:
            b.log(msg, speak=True)

    _do_gem_maker = _do_gem_breaker = _do_potion_maker = _do_craft_equipment = _do_chores = _do_gather = _do_lose_xp = _do_activity
    _do_dungeon = _do_sell_collection = _do_buy_collection = _do_bounties = _do_construction_scan = _do_events = _do_activity

    def _count(self, node: Node, o: dict[str, Any], default: int | None = None) -> int | None:
        count = o.get("count")
        if count is None:
            count = o.get("count_expr")
        if isinstance(count, str):
            if count.isdigit():
                return int(count)
            val = self.names().get(count)
            if val is not None:
                try:
                    return int(val)
                except (ValueError, TypeError):
                    pass
            return default
        if count is not None:
            try:
                return int(count)
            except (ValueError, TypeError):
                pass
        return default

    def _item_name(self, raw: Any) -> str | None:
        if raw is None:
            return None
        text = str(raw).strip()
        if text.startswith("{") and text.endswith("}"):
            vname = text[1:-1].strip()
            if vname in self.names():
                return str(self.names()[vname])
        if text in self.names():
            return str(self.names()[text])
        if "{" in text and "}" in text:
            for k, v in self.names().items():
                if f"{{{k}}}" in text:
                    text = text.replace(f"{{{k}}}", str(v))
            return text
        return text

    def _do_gem_maker(self, node: Node, b: Bot, o: dict[str, Any]):
        cfg: dict[str, Any] = b.p.get("gem_maker") or {}
        if not cfg:
            raise Stopped(_("set it up first: Tools, {tool}", tool=_("Gem Maker")))
        with stats.doing(b, "gem_maker"):
            crafting.gem_maker(b, cfg, o.get("check", False))

    def _do_enhance(self, node: Node, b: Bot, o: dict[str, Any]):
        if "keep_arnebia" in self.names():
            try:
                b.p["gem_keep_arnebia"] = int(self.names()["keep_arnebia"])
            except (ValueError, TypeError):
                pass
        cfg: dict[str, Any] = dict(b.p.get("enhancer") or {})
        if not cfg:
            cfg = {"items": ["Bow of chaser"], "up_to": 5}
        if o.get("item"):
            cfg["items"] = [str(self._item_name(o.get("item")))]
        elif "target_weapon" in self.names():
            cfg["items"] = [str(self.names()["target_weapon"])]
        elif "items" not in cfg or not cfg["items"]:
            cfg["items"] = ["Bow of chaser"]
        script_managed = any(k in self.names() for k in ("shard_count", "target_weapon", "enhancer_char"))
        if script_managed:
            cfg["make_crystals"] = False
            cfg["crystal_supply"] = "none"
            cfg["max_fails"] = 99999
            refill_qty = 10
            if "shard_count" in self.names():
                try:
                    sc = int(self.names()["shard_count"])
                    refill_qty = max(5, sc // 4)
                except (ValueError, TypeError):
                    pass
            cfg["crystal_refill"] = refill_qty
        if o.get("protect"):
            cfg["protect"] = str(o.get("protect")).strip().lower()
        elif "enhance_protect" in self.names():
            p = str(self.names()["enhance_protect"]).strip().lower()
            if p in ("always", "from", "never"):
                cfg["protect"] = p
            elif p in ("true", "1", "yes"):
                cfg["protect"] = "always"
            elif p in ("false", "0", "no"):
                cfg["protect"] = "never"
        elif "protect" not in cfg:
            cfg["protect"] = "never"
        if o.get("protect_from") is not None:
            try:
                cfg["protect_from"] = int(o["protect_from"])
            except (ValueError, TypeError):
                pass
        elif "enhance_protect_from" in self.names():
            try:
                cfg["protect_from"] = int(self.names()["enhance_protect_from"])
            except (ValueError, TypeError):
                pass
        if o.get("where"):
            cfg["where"] = o.get("where")
        elif "enhance_where" in self.names():
            val = str(self.names()["enhance_where"]).strip()
            if val.startswith("gang:"):
                cfg["where"] = "other_gang"
                cfg["gang_name"] = val[5:].strip()
            elif val == "other_gang":
                cfg["where"] = "other_gang"
                cfg["gang_name"] = str(self.names().get("gang_name", "")).strip()
            else:
                cfg["where"] = val
        if "gang_name" in self.names() and cfg.get("where") == "other_gang":
            cfg["gang_name"] = str(self.names()["gang_name"]).strip()
        if o.get("up_to") is not None:
            cfg["up_to"] = o.get("up_to")
        elif "enhance_up_to" in self.names():
            try:
                cfg["up_to"] = int(self.names()["enhance_up_to"])
            except (ValueError, TypeError):
                pass
        if "keep_arnebia" in self.names():
            try:
                b.p["gem_keep_arnebia"] = int(self.names()["keep_arnebia"])
            except (ValueError, TypeError):
                pass
        with stats.doing(b, "enhance"):
            res = crafting.enhance(b, cfg, o.get("check", False))
            self.vars["enhance_result"] = res or "done"
            self.vars["enhance_done"] = (res == "done")

    def _do_make_crystals(self, node: Node, b: Bot, o: dict[str, Any]):
        kind = str(self._item_name(o.get("kind", "weapon")) or "weapon").title()
        level_raw = o.get("level", 2)
        if isinstance(level_raw, str):
            lvl_val = self.names().get(level_raw.strip("{}"), level_raw)
            try:
                level = int(lvl_val)
            except (ValueError, TypeError):
                level = 2
        else:
            level = int(level_raw)
        count = self._count(node, o, None)
        n = 999999 if count is None else count
        where = o.get("where") or self.names().get("enhance_where") or "gang"
        if isinstance(where, str):
            val = where.strip()
            if val == "other_gang":
                gname = str(self.names().get("gang_name", "")).strip()
                where = f"gang:{gname}" if gname else "gang"
        if "keep_arnebia" in self.names():
            try:
                b.p["gem_keep_arnebia"] = int(self.names()["keep_arnebia"])
            except (ValueError, TypeError):
                pass
        with stats.doing(b, "make_crystals"):
            crafting.make_crystals(b, kind, level, n, where)

    def _do_triggers(self, node: Node, b: Bot, o: dict[str, Any]):
        pass                      # read when the script is (own_lists): nothing to do as it runs

    def _do_market(self, node: Node, b: Bot, o: dict[str, Any]):
        with stats.doing(b, "market"):
            market.run(b, o["what"], o)

    def _do_transfer(self, node: Node, b: Bot, o: dict[str, Any]):
        with stats.doing(b, "transfer"):
            transfer.run(b, o["what"])

    def _do_visit(self, node: Node, b: Bot, o: dict[str, Any]):
        w = o["what"]
        role = w.lower().replace(" ", "_")
        if knowledge.service_npcs(role):
            town.visit(b, role)
        else:
            town.visit(b, None, name=w)

    _do_sell_shards = _do_clean_bag = _do_update_shard_prices = _do_store_items = _do_restock = _do_activity

    def _do_keyboard_profile(self, node: Node, b: Bot, o: dict[str, Any]):
        keyboard.apply(b, o["name"])

    def _do_buy(self, node: Node, b: Bot, o: dict[str, Any]):
        if "keep_arnebia" in self.names():
            try:
                b.p["gem_keep_arnebia"] = int(self.names()["keep_arnebia"])
            except (ValueError, TypeError):
                pass
        town.buy(b, self._item_name(o["item"]), self._count(node, o, 1))

    def _do_withdraw(self, node: Node, b: Bot, o: dict[str, Any]):
        sh = o.get("storehouse")
        item = self._item_name(o["item"])
        if sh:
            got = town.withdraw(b, item, self._count(node, o, 1), storehouse=sh)
        else:
            got = town.withdraw(b, item, self._count(node, o, 1))
        self.vars["last_withdrawn"] = got

    def _do_sell(self, node: Node, b: Bot, o: dict[str, Any]):
        town.sell(b, self._item_name(o["item"]), self._count(node, o, None))

    def _do_deposit(self, node: Node, b: Bot, o: dict[str, Any]):
        sh = o.get("storehouse")
        item = self._item_name(o["item"])
        if sh:
            got = town.deposit(b, item, self._count(node, o, None), storehouse=sh)
        else:
            got = town.deposit(b, item, self._count(node, o, None))
        self.vars["last_deposited"] = got

    def _do_breakdown(self, node: Node, b: Bot, o: dict[str, Any]):
        town.breakdown(b, self._item_name(o.get("item")), self._count(node, o, None))

    def _do_equip_lv15(self, node: Node, b: Bot, o: dict[str, Any]):
        source = str(self._item_name(o.get("source")) or self.names().get("gear_source") or "store_then_shop").strip().lower()
        cls_name = str(self.names().get("char_class") or "Hunter").strip().lower()
        gear_path = os.path.join(paths.DATA, "merchant_gear.json")
        try:
            with open(gear_path, "r", encoding="utf-8") as f:
                raw_gear = json.load(f)
        except Exception:
            return
        rows = raw_gear if isinstance(raw_gear, list) else raw_gear.get("items", raw_gear.get("gear", []))
        wanted_items: list[str] = []
        for r in rows:
            if isinstance(r, dict) and r.get("level") == 15:
                classes = [str(c).lower() for c in (r.get("classes") or [])]
                if not classes or cls_name in classes:
                    name = str(r.get("name") or "").strip()
                    if name and name not in wanted_items:
                        wanted_items.append(name)
        if not wanted_items:
            return
        store_extras = ("gold bracelet", "golden necklace", "gold ring (left)", "gold ring (right)")
        all_lv15_items = list(wanted_items) + [x for x in store_extras if x not in wanted_items]

        def _eq_rows() -> list[dict[str, Any]]:
            res = b.a.json("mem equipment")
            return [r for r in res if jsonio.is_object(r)] if jsonio.is_array(res) else []

        def _clean_name(row_name: str) -> str:
            return re.sub(r"lzs\d*", "", row_name).strip()

        def _matches_item(row_name: str, base_name: str) -> bool:
            clean = _clean_name(row_name)
            candidates = [base_name.strip()]
            low = candidates[0].lower()
            if low.endswith("shoulders"):
                candidates.append(candidates[0][:-len("shoulders")] + "pauldrons")
            elif low.endswith("pauldrons"):
                candidates.append(candidates[0][:-len("pauldrons")] + "shoulders")
            for cand in candidates:
                pat = r"\s+".join(re.escape(w) for w in cand.split())
                if re.search(pat, clean, re.I) is not None:
                    return True
            return False

        def _slot_of(item_name: str) -> str:
            low = _clean_name(item_name).lower()
            if re.search(r"\b(?:helmet|helm|hat|hood|cap)\b", low):
                return "head"
            if re.search(r"\b(?:shoulders?|cape|cloak|shawl|mantle|pauldrons?|wings?|scarf)\b", low):
                return "shoulder"
            if re.search(r"\b(?:armor|armour|robe|clothes|shirt)\b", low):
                return "body"
            if re.search(r"\bbelt\b", low):
                return "belt"
            if re.search(r"\b(?:boots|shoes|sandals)\b", low):
                return "feet"
            if re.search(r"\b(?:leggings|pants|trousers)\b", low):
                return "legs"
            if re.search(r"\b(?:bow|sword|hammer|dagger|staff|scepter|stick|cudgel|axe|wand)\b", low):
                return "weapon"
            return ""

        def _lv15_priority(r: dict[str, Any]) -> tuple[int, int, int]:
            nm_l = _clean_name(str(r.get("name") or "")).lower()
            m_enh = re.search(r"\+\s*(\d+)", nm_l)
            enh = int(m_enh.group(1)) if m_enh else int(r.get("enhance") or r.get("q") or 0)
            if "refined" in nm_l:
                tier = 3
            elif "great" in nm_l:
                tier = 2
            elif any(q in nm_l for q in ("legendary", "rare", "perfect", "epic", "flawless")):
                tier = 1
            else:
                tier = 0
            return (min(enh, 8), tier, int(r.get("p") or 0))

        old_karon_rx = re.compile(
            r"(?i)\b(?:bamboo\s+bow|wooden\s+stick|cudgel|straw\s+sandals|straw\s+hat|"
            r"bark\s+belt|tulle\s+cape|cotton\s+clothes|linen\s+trousers|long\s+pants|"
            r"mahogany\s+bracelet|mahogany\s+ring)\b"
        )

        def _is_worn_or_in_bag(base_name: str) -> tuple[bool, bool]:
            eq = _eq_rows()
            slot = _slot_of(base_name)
            worn = any(
                int(r.get("equipped") or 0) > 0
                and (
                    _matches_item(str(r.get("name") or ""), base_name)
                    or (
                        slot
                        and _slot_of(str(r.get("name") or "")) == slot
                        and not old_karon_rx.search(_clean_name(str(r.get("name") or "")))
                    )
                )
                for r in eq
            )
            in_bag = any(int(r.get("equipped") or 0) <= 0 and _matches_item(str(r.get("name") or ""), base_name) for r in eq)
            return worn, in_bag

        # 1. Unequip and drop ONLY plain/unenhanced old Karon gear first so bag & weight are free for Lv 15 gear.
        from . import craftgear
        for r in _eq_rows():
            nm = str(r.get("name") or "").strip()
            uid = r.get("uid")
            if not nm or not isinstance(uid, int):
                continue
            if any(k in nm.lower() for k in ("mahogany necklace", "gold ring", "jade ring")):
                continue
            if self._is_protected_gear(r):
                continue
            if old_karon_rx.search(nm):
                if int(r.get("equipped") or 0) != 0:
                    try:
                        b.a.send(f"gearwear {uid} off")
                        b.sleep(0.15)
                    except Exception:
                        pass
                try:
                    if craftgear.throw_away(b, uid, nm):
                        b.log(_("Dropped old equipment: {name}", name=nm))
                except Exception:
                    pass

        acc_specs: list[tuple[str, re.Pattern[str]]] = [
            ("necklace", re.compile(r"(?i)\b(?:necklace|pendant|amulet)\b")),
            ("bracelet", re.compile(r"(?i)\bbracelet\b")),
            ("left ring", re.compile(r"(?i)\bleft\b.*\bring\b|\bring\b.*\bleft\b")),
            ("right ring", re.compile(r"(?i)\bright\b.*\bring\b|\bring\b.*\bright\b")),
        ]

        def _acc_worn_or_in_bag(pat: re.Pattern[str]) -> tuple[bool, bool]:
            eq = _eq_rows()
            worn = any(
                int(r.get("equipped") or 0) > 0
                and pat.search(_clean_name(str(r.get("name") or "")))
                and not old_karon_rx.search(_clean_name(str(r.get("name") or "")))
                and "mahogany necklace" not in _clean_name(str(r.get("name") or "")).lower()
                for r in eq
            )
            in_bag = any(
                int(r.get("equipped") or 0) <= 0
                and pat.search(_clean_name(str(r.get("name") or "")))
                and not old_karon_rx.search(_clean_name(str(r.get("name") or "")))
                and "mahogany necklace" not in _clean_name(str(r.get("name") or "")).lower()
                for r in eq
            )
            return worn, in_bag

        def _equip_best_lv15() -> None:
            eq_all = _eq_rows()
            for item_name in wanted_items:
                candidates = [r for r in eq_all if _matches_item(str(r.get("name") or ""), item_name) and isinstance(r.get("uid"), int)]
                if not candidates:
                    continue
                candidates.sort(key=_lv15_priority, reverse=True)
                best = candidates[0]
                if int(best.get("equipped") or 0) > 0:
                    continue
                uid = int(best["uid"])
                try:
                    b.a.send(f"gearwear {uid} on")
                    b.sleep(0.15)
                except Exception:
                    pass
            for _acc_label, acc_pat in acc_specs:
                candidates = [
                    r for r in eq_all
                    if acc_pat.search(_clean_name(str(r.get("name") or "")))
                    and isinstance(r.get("uid"), int)
                ]
                if not candidates:
                    continue
                candidates.sort(key=_lv15_priority, reverse=True)
                best = candidates[0]
                if int(best.get("equipped") or 0) > 0:
                    continue
                uid = int(best["uid"])
                try:
                    b.a.send(f"gearwear {uid} on")
                    b.sleep(0.15)
                except Exception:
                    pass

        # 2. First equip any Lv 15 / accessory gear already in the bag, then check which of the 11 slots are missing.
        _equip_best_lv15()
        missing_items = [item_name for item_name in wanted_items if not _is_worn_or_in_bag(item_name)[0]]
        missing_accs = [(lbl, pat) for lbl, pat in acc_specs if not _acc_worn_or_in_bag(pat)[0]]
        if not missing_items and not missing_accs:
            b.log(_("All 11 equipment slots already equipped ({cls}) - skipping storehouse and shop", cls=cls_name))
        else:
            worn_list = [_clean_name(str(r.get("name") or "")) for r in _eq_rows() if int(r.get("equipped") or 0) > 0]
            missing_desc = [*missing_items, *(lbl for lbl, _p in missing_accs)]
            b.log(_("Missing gear ({cls}): {items} (currently worn: {worn})", cls=cls_name, items=", ".join(missing_desc), worn=", ".join(worn_list) or "none"))

        # 3. Only visit storehouse if at least one of the 11 slots is missing (never go to store if all 11 are worn).
        if (missing_items or missing_accs) and source in ("store_then_shop", "store_only"):
            opened_storage_once = False
            try:
                houses = [c for c in town.knowledge.service_npcs("storehouse") if "ansible space-time storehouse" in c[1].lower()]
                if not houses:
                    houses = [
                        (c["map"], c["name"], c["x"], c["y"])
                        for c in town.knowledge.data().get("npcs", [])
                        if "ansible space-time storehouse" in c.get("name", "").lower()
                    ]
                if houses:
                    def _ensure_equip_storage() -> dict[str, Any] | None:
                        nonlocal opened_storage_once
                        d_cur = b.dialog()
                        if not d_cur.get("open"):
                            town.visit(b, "storehouse", candidates=houses)
                            b.sleep(0.15)
                            d_cur = b.dialog()
                        if not d_cur.get("open"):
                            return None
                        town._select_storehouse_branch(b, "Ansible Space-Time Storehouse")
                        d_cur = b.dialog()
                        top_cur = d_cur.get("top") if d_cur.get("open") else None
                        if not top_cur:
                            return None
                        if b.find_entry(top_cur, r"^\s*equipment\s+storage") is not None:
                            eq_sec = r"^\s*equipment\s+storage"
                            opened = town.open_section(b, eq_sec, timeout=1.5) or town.open_section(b, eq_sec, keys=True, timeout=1.5)
                            opened_storage_once = True
                            if not opened:
                                b.log(_("Storehouse equipment storage is empty or unavailable - skipping storehouse"))
                                return None
                            d_cur = b.dialog()
                            top_cur = d_cur.get("top") if d_cur.get("open") else None
                        if top_cur and b.find_entry(top_cur, r"^\s*equipment\s+storage") is None:
                            return top_cur
                        return None

                    for item_name in missing_items:
                        if b.stop_event.is_set():
                            break
                        worn, in_bag = _is_worn_or_in_bag(item_name)
                        if worn or in_bag:
                            continue
                        top = _ensure_equip_storage()
                        if not top or not isinstance(top.get("rows"), list):
                            break
                        opened_storage_once = True
                        matches: list[tuple[tuple[int, int, int], int, int]] = []
                        for r_idx, row in enumerate(top.get("rows") or []):
                            if not isinstance(row, list):
                                continue
                            for c_idx, entry in enumerate(row):
                                if not isinstance(entry, dict):
                                    continue
                                txt = self._entry_text_at(top, (r_idx, c_idx))
                                if txt and _matches_item(txt, item_name):
                                    matches.append((_lv15_priority({"name": txt}), r_idx, c_idx))
                        if not matches:
                            continue
                        matches.sort(key=lambda t: t[0], reverse=True)
                        _prio, r_idx, c_idx = matches[0]
                        chosen = town.menus.choose_at(b, top, r_idx, c_idx)
                        if not chosen:
                            txt_best = self._entry_text_at(top, (r_idx, c_idx))
                            if txt_best:
                                chosen = b.choose(re.escape(txt_best)) is not None
                        if chosen:
                            b.sleep(0.35)
                            cd = b.dialog()
                            if cd.get("open") and cd.get("top") and b.find_entry(cd["top"], town.CONFIRM) is not None:
                                b.choose(town.CONFIRM)
                                b.sleep(0.25)
                    for acc_label, acc_pat in missing_accs:
                        if b.stop_event.is_set():
                            break
                        worn, in_bag = _acc_worn_or_in_bag(acc_pat)
                        if worn or in_bag:
                            continue
                        top = _ensure_equip_storage()
                        if not top or not isinstance(top.get("rows"), list):
                            break
                        opened_storage_once = True
                        acc_matches: list[tuple[tuple[int, int, int], int, int]] = []
                        for r_idx, row in enumerate(top.get("rows") or []):
                            if not isinstance(row, list):
                                continue
                            for c_idx, entry in enumerate(row):
                                if not isinstance(entry, dict):
                                    continue
                                txt = _clean_name(self._entry_text_at(top, (r_idx, c_idx)))
                                if txt and acc_pat.search(txt):
                                    acc_matches.append((_lv15_priority({"name": txt}), r_idx, c_idx))
                        if not acc_matches:
                            continue
                        acc_matches.sort(key=lambda t: t[0], reverse=True)
                        _prio, r_idx, c_idx = acc_matches[0]
                        chosen_acc = town.menus.choose_at(b, top, r_idx, c_idx)
                        if not chosen_acc:
                            txt_acc = self._entry_text_at(top, (r_idx, c_idx))
                            if txt_acc:
                                chosen_acc = b.choose(re.escape(txt_acc)) is not None
                        if chosen_acc:
                            b.sleep(0.35)
                            cd = b.dialog()
                            if cd.get("open") and cd.get("top") and b.find_entry(cd["top"], town.CONFIRM) is not None:
                                b.choose(town.CONFIRM)
                                b.sleep(0.25)
                    b.close_dialogs()
            except Exception:
                b.close_dialogs()
            if not opened_storage_once:
                for item_name in missing_items:
                    worn, in_bag = _is_worn_or_in_bag(item_name)
                    if worn or in_bag:
                        continue
                    try:
                        town.withdraw(b, item_name, 1, storehouse="Ansible Space-Time Storehouse")
                    except Exception:
                        pass

        if missing_items and source in ("store_then_shop", "shop_only"):
            for item_name in missing_items:
                worn, in_bag = _is_worn_or_in_bag(item_name)
                if worn or in_bag:
                    continue
                try:
                    town.buy(b, item_name, 1)
                except Exception:
                    pass

        if missing_items or missing_accs:
            _equip_best_lv15()
        # 3. Drop only unequipped plain old Karon gear that was replaced.
        for r in _eq_rows():
            if int(r.get("equipped") or 0) != 0:
                continue
            nm = str(r.get("name") or "").strip()
            uid = r.get("uid")
            if not nm or not isinstance(uid, int) or self._is_protected_gear(r):
                continue
            if old_karon_rx.search(nm):
                try:
                    if craftgear.throw_away(b, uid, nm):
                        b.log(_("Dropped old equipment: {name}", name=nm))
                except Exception:
                    pass
        b.log(_("Checked and equipped Level 15 gear for {cls}", cls=cls_name), speak=True)

    @staticmethod
    def _is_protected_gear(r: dict[str, Any]) -> bool:
        """True if gear is Great/Refined/Perfect/Rare/Legendary/Epic/Flawless or enhanced (+N) and must NEVER be dropped."""
        nm = str(r.get("name") or "").strip().lower()
        if any(q in nm for q in ("great", "refined", "perfect", "rare", "legendary", "epic", "flawless")):
            return True
        if re.search(r"\+\s*\d+", nm):
            return True
        if int(r.get("enhance") or r.get("q") or 0) > 0:
            return True
        return False

    def _leveling_state_path(self) -> str:
        return os.path.join(paths.PROFILES, "leveling_state.json")

    def _leveling_char_key(self, b: Bot) -> str:
        name = getattr(b, "character", None) or self.names().get("character_name") or "default"
        return str(name).strip().lower() or "default"

    def _leveling_state(self, b: Bot) -> dict[str, Any]:
        try:
            with open(self._leveling_state_path(), "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                st = data.get(self._leveling_char_key(b))
                return dict(st) if isinstance(st, dict) else {}
        except Exception:
            pass
        return {}

    def _mark_leveling_done(self, b: Bot, key: str, val: Any = True) -> None:
        p = self._leveling_state_path()
        try:
            data: dict[str, Any] = {}
            if os.path.isfile(p):
                with open(p, "r", encoding="utf-8") as f:
                    raw = json.load(f)
                if isinstance(raw, dict):
                    data = raw
            ck = self._leveling_char_key(b)
            entry = data.get(ck)
            if not isinstance(entry, dict):
                entry = {}
            entry[key] = val
            data[ck] = entry
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    def _do_equip_karon_gear(self, node: Node, b: Bot, o: dict[str, Any]):
        """Check Karon Village Traveling Merchant (1001) and bag for wearable gear up to current level (< 15)."""
        cur_lv = int(self.names().get("level") or 0)
        if cur_lv <= 0 or cur_lv >= 15:
            return
        cls_name = str(self.names().get("char_class") or "Hunter").strip().lower()

        def _eq_rows() -> list[dict[str, Any]]:
            res = b.a.json("mem equipment")
            return [r for r in res if jsonio.is_object(r)] if jsonio.is_array(res) else []

        def _norm_tokens(s: str) -> frozenset[str]:
            return frozenset(re.findall(r"[a-z0-9]+", s.lower()))

        owned_names = {str(r.get("name") or "").strip().lower() for r in _eq_rows() if str(r.get("name") or "").strip()}
        owned_tokens = {_norm_tokens(ow) for ow in owned_names if ow}
        gear_rx = re.compile(
            r"(?i)\b(?:bracelet|necklace|ring|earring|amulet|pendant|belt|boots|shoes|sandals|helm(?:et)?|hat|hood|cap|"
            r"armor|robe|shirt|clothes|pants|trousers|leggings|shoulders|cape|cloak|gloves|bracer|sword|bow|staff|scepter|dagger|hammer|stick|cudgel)\b"
        )
        lv_rx = re.compile(r"(?i)(?:\blevel\b|\blv\.?)\s*[:=]?\s*(\d+)")
        cls_rx = re.compile(r"(?i)\bonly\s+available\s+to\s+([^;\n]+)")

        # Skip walking to Traveling Merchant if we already checked at this level or already own all unlocked items.
        expected_karon: list[tuple[int, tuple[frozenset[str], ...]]] = [
            (1, (frozenset({"bamboo", "bow"}),) if "hunter" in cls_name else (frozenset({"wooden", "stick"}), frozenset({"cudgel"}))),
            (2, (frozenset({"straw", "sandals"}),)),
            (3, (frozenset({"straw", "hat"}),)),
            (4, (frozenset({"bark", "belt"}),)),
            (6, (frozenset({"mahogany", "bracelet"}),)),
            (8, (frozenset({"mahogany", "ring", "left"}),)),
            (9, (frozenset({"mahogany", "ring", "right"}),)),
            (10, (frozenset({"tulle", "cape"}),)),
            (12, (frozenset({"pants"}), frozenset({"linen", "trousers"}), frozenset({"long", "pants"}))),
        ]
        all_owned_for_lv = all(
            (req_lv > cur_lv) or any(tok in owned_tokens for tok in toks)
            for req_lv, toks in expected_karon
        )
        already_lv = getattr(self, "_karon_shop_checked_lv", None) == cur_lv

        if not all_owned_for_lv and not already_lv:
            self._karon_shop_checked_lv = cur_lv
            try:
                town.visit(b, "traveling_merchant", candidates=[(1001, "Traveling Merchant", 43, 78)])
                d = b.dialog()
                top = d.get("top") if d.get("open") else None
                if top:
                    for sec in (r"(?i)^\s*(?:buy|purchase|shop|exchange|equipment|goods)\b",):
                        if b.find_entry(top, sec) is not None and town.open_section(b, sec, timeout=1.2):
                            d = b.dialog()
                            top = d.get("top") if d.get("open") else None
                            break
                if top:
                    rows = top.get("rows") or []
                    for r_idx, row in enumerate(rows):
                        if not isinstance(row, list):
                            continue
                        for c_idx, entry in enumerate(row):
                            if not isinstance(entry, dict):
                                continue
                            opts = entry.get("options")
                            opt_str = " ".join(str(x) for x in opts) if isinstance(opts, list) else ""
                            label = " ".join(
                                part for part in (
                                    opt_str,
                                    *(str(entry.get(k) or "") for k in ("text", "raw", "f", "g", "h", "i")),
                                ) if part
                            ).strip()
                            if not label or not gear_rx.search(label):
                                continue
                            if "not for sale" in label.lower() or "anaconda" in label.lower():
                                continue
                            m_cls = cls_rx.search(label)
                            if m_cls and cls_name not in m_cls.group(1).lower():
                                continue
                            m_lv = lv_rx.search(label)
                            if m_lv:
                                req_lv = int(m_lv.group(1))
                                if req_lv > cur_lv or req_lv >= 15:
                                    continue
                            first_opt = str(opts[0]) if isinstance(opts, list) and opts else label
                            short_name = first_opt.split(";")[0].split("|")[0].strip().lower()
                            short_tok = _norm_tokens(short_name)
                            if short_tok in owned_tokens or any(short_name and (short_name in ow or ow in short_name) for ow in owned_names if ow):
                                continue
                            if town.menus.choose_at(b, top, r_idx, c_idx):
                                b.sleep(0.15)
                                flags = int(entry.get("flags") or 0)
                                if flags & 1:
                                    town.type_number(b, 1)
                                cd = b.dialog()
                                if cd.get("open") and cd.get("top") and b.find_entry(cd["top"], town.CONFIRM) is not None:
                                    b.choose(town.CONFIRM)
                                    b.sleep(0.15)
                                owned_names.add(short_name)
                                owned_tokens.add(short_tok)
                                d = b.dialog()
                                top = d.get("top") if d.get("open") else None
                                if not top:
                                    if b.talk("Traveling Merchant"):
                                        d = b.dialog()
                                        top = d.get("top") if d.get("open") else None
                                    if not top:
                                        break
                b.close_dialogs()
            except Exception as e:
                b.close_dialogs()
                b.log(_("Karon Traveling Merchant check skipped: {err}", err=e))

        self._equip_or_check_long_pants(b)

        eq_all = _eq_rows()
        req_pants_lv = self._leveling_state(b).get("long_pants_req_lv") or getattr(self, "_long_pants_req_lv", None)
        worn_names = {str(r.get("name") or "").strip().lower() for r in eq_all if int(r.get("equipped") or 0) > 0}
        for r in eq_all:
            if int(r.get("equipped") or 0) > 0:
                continue
            name = str(r.get("name") or "").strip()
            uid = r.get("uid")
            if not name or not isinstance(uid, int):
                continue
            if "long pants" in name.lower() and isinstance(req_pants_lv, int) and cur_lv < req_pants_lv:
                continue
            if name.lower() in worn_names:
                continue
            if not gear_rx.search(name):
                continue
            try:
                b.a.send(f"gearwear {uid} on")
                b.sleep(0.1)
                worn_names.add(name.lower())
            except Exception:
                pass
        b.log(_("Checked and equipped Karon gear for {cls} (Lv {lv})", cls=cls_name, lv=cur_lv))

    def _do_repair_blacksmith(self, node: Node, b: Bot, o: dict[str, Any]):
        try:
            repair.read_wear(b, b.gear)
        except Exception:
            pass
        now_t = clock_for(b).time()
        broken_items = repair.broken(b)
        warned_items = getattr(b.gear, "warned", None) or {}
        said_no_tool = bool(getattr(b.gear, "said_no_tool", False))
        first_check = not getattr(self, "_blacksmith_checked_on_start", False)
        periodic = (now_t - float(getattr(self, "_last_smith_check", 0.0))) >= 300.0
        if not broken_items and not warned_items and not said_no_tool and not first_check and not periodic:
            return
        self._blacksmith_checked_on_start = True
        self._last_smith_check = now_t
        try:
            cur_mid = b.map_id()
            if cur_mid not in (1001, 1021):
                cur_lv = int(self.names().get("level") or 0)
                cur_mid = 1001 if (cur_mid in (1002, 1003, 1004, 1005) or cur_lv < 12) else 1021
                b.travel(cur_mid)
            if cur_mid == 1001:
                town.visit(b, "Blacksmith Oak", candidates=[(1001, "Blacksmith Oak", 34, 64)])
            elif cur_mid == 1021:
                town.visit(b, "Blacksmith Zarachi", candidates=[(1021, "Blacksmith Zarachi", 91, 298)])
            else:
                town.visit(b, "blacksmith")
            repaired = 0
            checked_all = False
            dur_rx = re.compile(r"(?i)durability\s+([\d.]+)\s+of\s+([\d.]+)")
            for _i in range(16):
                d = b.dialog()
                top = d.get("top") if d.get("open") else None
                if not top:
                    if cur_mid == 1001:
                        b.talk("Blacksmith Oak")
                    elif cur_mid == 1021:
                        b.talk("Blacksmith Zarachi")
                    else:
                        town.visit(b, "blacksmith")
                    d = b.dialog()
                    top = d.get("top") if d.get("open") else None
                    if not top:
                        break
                # Check if this dialog lists individual items ("Durability X of Y")
                has_dur_rows = any(
                    isinstance(entry, dict) and dur_rx.search(" ".join(str(x) for x in (entry.get("options") or [])))
                    for row in (top.get("rows") or []) if isinstance(row, list)
                    for entry in row
                )
                if not has_dur_rows:
                    rep_entry = None
                    for row in (top.get("rows") or []):
                        if not isinstance(row, list):
                            continue
                        for entry in row:
                            if isinstance(entry, dict) and any(
                                re.search(r"(?i)^\s*repair(?:\s+all)?\b", str(x))
                                for x in (entry.get("options") or [])
                            ):
                                rep_entry = entry
                                break
                        if rep_entry is not None:
                            break
                    if rep_entry is not None:
                        b.choose(r"(?i)^\s*repair(?:\s+all)?\b")
                        b.sleep(0.25)
                        cd = b.dialog()
                        if cd.get("open") and cd.get("top") and b.find_entry(cd["top"], town.CONFIRM) is not None:
                            b.choose(town.CONFIRM)
                            b.sleep(0.25)
                        repaired += 1
                    break
                # Blacksmith lists each item directly: "Durability X of Y"
                target_rc: tuple[int, int] | None = None
                for r_idx, row in enumerate(top.get("rows") or []):
                    if not isinstance(row, list):
                        continue
                    for c_idx, entry in enumerate(row):
                        if not isinstance(entry, dict):
                            continue
                        opts = entry.get("options") or []
                        txt = " ".join(str(x) for x in opts)
                        m_dur = dur_rx.search(txt)
                        if m_dur:
                            cur_d = float(m_dur.group(1))
                            if cur_d < 2.0:
                                target_rc = (r_idx, c_idx)
                                break
                    if target_rc is not None:
                        break
                if target_rc is None:
                    checked_all = True
                    break
                if not town.menus.choose_at(b, top, target_rc[0], target_rc[1]):
                    break
                b.sleep(0.25)
                cd = b.dialog()
                if cd.get("open") and cd.get("top") and b.find_entry(cd["top"], town.CONFIRM) is not None:
                    b.choose(town.CONFIRM)
                    b.sleep(0.25)
                repaired += 1
            b.close_dialogs()
            if repaired or checked_all:
                if hasattr(b.gear, "warned"):
                    b.gear.warned.clear()
                b.gear.said_no_tool = False
            if repaired:
                b.gear.repaired_at = clock_for(b).time()
                b.log(_("Repaired {n} equipment piece(s) at Blacksmith", n=repaired))
        except Exception as e:
            b.close_dialogs()
            b.log(_("Blacksmith repair skipped: {err}", err=e))

    def _do_little_girl_quest(self, node: Node, b: Bot, o: dict[str, Any]):
        """Check Little Girl on Karon Village (1001); skip cleanly if already completed."""
        if self._leveling_state(b).get("little_girl_done"):
            return
        try:
            town.visit(b, "Little Girl", candidates=[(1001, "Little Girl", 40, 104)])
        except Exception as e:
            b.log(_("Little Girl skipped: {err}", err=e))
            return
        d = b.dialog()
        top = d.get("top") if d.get("open") else None
        if not top:
            return
        rows = top.get("rows") or []
        texts = " ".join(
            " ".join(str(e.get(k) or "") for k in ("text", "raw", "f", "g", "h", "i"))
            for row in rows if isinstance(row, list)
            for e in row if isinstance(e, dict)
        ).lower()
        if any(w in texts for w in ("already", "completed", "finished", "no more", "done")):
            b.close_dialogs()
            self._mark_leveling_done(b, "little_girl_done")
            b.log(_("Little Girl mission already done - skipping to Rat quest"), speak=True)
            return
        entered = False
        for pat in (r"(?i)\b(?:enter|accept|start|go|save|help|confirm|yes)\b",):
            if b.find_entry(top, pat) is not None and b.choose(pat) is not None:
                entered = True
                b.sleep(0.5)
                break
        if not entered:
            b.close_dialogs()
            self._mark_leveling_done(b, "little_girl_done")
            b.log(_("Little Girl mission unavailable or already done - skipping"), speak=True)
            return
        for _step in range(3):
            cd = b.dialog()
            if cd.get("open") and cd.get("top"):
                ctop = cd["top"]
                if b.find_entry(ctop, town.CONFIRM) is not None:
                    b.choose(town.CONFIRM)
                    b.sleep(0.4)
                    continue
                if b.find_entry(ctop, r"(?i)\b(?:enter|accept|open|chest|take)\b") is not None:
                    b.choose(r"(?i)\b(?:enter|accept|open|chest|take)\b")
                    b.sleep(0.4)
                    continue
            break
        b.close_dialogs()
        cur_map = b.map_id() if hasattr(b, "map_id") else 1001
        if cur_map and cur_map != 1001:
            b.farm(cur_map, minutes=2, skip="rooster,hen")
            cd = b.dialog()
            if cd.get("open") and cd.get("top") and b.find_entry(cd["top"], r"(?i)\b(?:chest|open|leave|exit|confirm)\b") is not None:
                b.choose(r"(?i)\b(?:chest|open|leave|exit|confirm)\b")
            b.close_dialogs()
            town.travel_to(b, 1001) if hasattr(town, "travel_to") else b.travel(1001)

    def _do_learn_karon_skills(self, node: Node, b: Bot, o: dict[str, Any]):
        """Master Arthur (90,65): cultivate up to 5 talent points, learn skill (Corrosion), then Master's assistant (88,63): Reset Talents."""
        def _talk_karon(npc_name: str, nx: int, ny: int) -> bool:
            if b.map_id() == 1001:
                try:
                    if b.talk(npc_name):
                        return True
                except Exception:
                    pass
            town.visit(b, npc_name, candidates=[(1001, npc_name, nx, ny)])
            return bool(b.dialog().get("open"))

        def _entry_text(entry: dict[str, Any]) -> str:
            opts = entry.get("options")
            opt_str = " ".join(str(x) for x in opts) if isinstance(opts, list) else ""
            return " ".join(
                p for p in (opt_str, *(str(entry.get(k) or "") for k in ("text", "raw", "f", "g", "h", "i"))) if p
            ).strip()

        now_talents = talents.read(b)
        learned_talents = now_talents[0] if now_talents else []
        active_talents = now_talents[1] if now_talents else []
        has_anti_corr = any("corrosion" in t.lower() for t in learned_talents)
        anti_corr_active = any("corrosion" in t.lower() for t in active_talents)
        if has_anti_corr and anti_corr_active:
            return

        # 1. Master Arthur: Check real talent points in Cultivate menu first (never over-cultivate!), then Learn Talents -> Anti-Corrosion
        try:
            if not anti_corr_active and _talk_karon("Master Arthur", 90, 65):
                d = b.dialog()
                top = d.get("top") if d.get("open") else None
                if top and b.find_entry(top, r"^\s*cultivate\s+talent\s+points\b") is not None:
                    b.choose(r"^\s*cultivate\s+talent\s+points\b")
                    cd = b.wait_dialog(1.5)
                    ctop = cd.get("top") if cd and cd.get("open") else None
                    have_pts = 0
                    if ctop:
                        all_txt = " ".join(_entry_text(e) for r in (ctop.get("rows") or []) if isinstance(r, list) for e in r if isinstance(e, dict))
                        m_pts = re.search(r"(?i)(?:have\s+had|have)\s+(\d+)\s+talent\s+points", all_txt)
                        if m_pts:
                            have_pts = int(m_pts.group(1))
                    need_pts = max(0, 5 - have_pts)
                    b.log(_("Talent points checked: {have} (need {need} more)", have=have_pts, need=need_pts))
                    for _i in range(need_pts):
                        cd = b.dialog()
                        ctop = cd.get("top") if cd.get("open") else None
                        if not ctop or (b.find_entry(ctop, r"^\s*start\s+cultivating\b") is None and b.find_entry(ctop, r"^\s*cultivate\s+talent\s+points\b") is None):
                            if not _talk_karon("Master Arthur", 90, 65):
                                break
                            cd = b.dialog()
                            ctop = cd.get("top") if cd.get("open") else None
                        if ctop and b.find_entry(ctop, r"^\s*cultivate\s+talent\s+points\b") is not None:
                            b.choose(r"^\s*cultivate\s+talent\s+points\b")
                            cd = b.wait_dialog(1.5)
                            ctop = cd.get("top") if cd and cd.get("open") else None
                        if not ctop or b.find_entry(ctop, r"^\s*start\s+cultivating\b") is None:
                            break
                        b.choose(r"^\s*start\s+cultivating\b")
                        b.sleep(0.25)
                        pop = b.dialog()
                        if pop.get("open") and pop.get("top") and b.find_entry(pop["top"], town.CONFIRM) is not None:
                            b.choose(town.CONFIRM)
                            b.sleep(0.25)
                b.close_dialogs()

            if not has_anti_corr and _talk_karon("Master Arthur", 90, 65):
                d = b.dialog()
                top = d.get("top") if d.get("open") else None
                if top and b.find_entry(top, r"^\s*learn\s*(?:talents|skill)\b|^\s*learn\b") is not None:
                    if b.choose(r"^\s*learn\s*(?:talents|skill)\b|^\s*learn\b") is not None:
                        d2 = b.wait_dialog(1.5)
                        top2 = d2.get("top") if d2 and d2.get("open") else None
                        if top2:
                            for pat in (r"anti-?corrosion", r"corrosion", r"karon"):
                                if b.find_entry(top2, pat) is not None:
                                    if b.choose(pat) is not None:
                                        b.sleep(0.25)
                                        cd = b.dialog()
                                        if cd.get("open") and cd.get("top") and b.find_entry(cd["top"], town.CONFIRM) is not None:
                                            b.choose(town.CONFIRM)
                                            b.sleep(0.25)
                                        break
                elif top:
                    rows = top.get("rows") or []
                    summary = [_entry_text(e) for r in rows if isinstance(r, list) for e in r if isinstance(e, dict)]
                    b.log(f"Master Arthur menu: {summary}")
                b.close_dialogs()
        except Exception as e:
            b.close_dialogs()
            b.log(_("{npc} skipped: {err}", npc="Master Arthur", err=e))

        # 2. Master's assistant: Reset Talents (activate Anti-Corrosion / learned talents)
        try:
            now_after = talents.read(b)
            want_talents = list(now_after[0]) if now_after and now_after[0] else ["Anti-Corrosion"]
            if _talk_karon("Master's assistant", 88, 63):
                d = b.dialog()
                top = d.get("top") if d.get("open") else None
                if top and b.find_entry(top, talents.RESET) is not None:
                    if not talents.reset(b, want_talents):
                        b.log(_("talents.reset returned False for {want}", want=want_talents))
                elif top:
                    rows = top.get("rows") or []
                    summary = [_entry_text(e) for r in rows if isinstance(r, list) for e in r if isinstance(e, dict)]
                    b.log(f"Master's assistant menu: {summary}")
                    if b.find_entry(top, r"reset\s*talent|activate|talent") is not None and b.choose(r"reset\s*talent|activate|talent") is not None:
                        d2 = b.wait_dialog(2.0)
                        top2 = d2.get("top") if d2 and d2.get("open") else None
                        if top2:
                            rows2 = top2.get("rows") or []
                            b.log(f"Master's assistant submenu: {[_entry_text(e) for r in rows2 if isinstance(r, list) for e in r if isinstance(e, dict)]}")
                            if b.find_entry(top2, r"anti-?corrosion") is not None:
                                b.choose(r"anti-?corrosion")
                                b.sleep(0.3)
                            if b.find_entry(b.dialog().get("top") or {}, talents.SUBMIT) is not None:
                                b.choose(talents.SUBMIT)
                                b.sleep(0.3)
                            if b.find_entry(b.dialog().get("top") or {}, town.CONFIRM) is not None:
                                b.choose(town.CONFIRM)
                                b.sleep(0.3)
                b.close_dialogs()
        except Exception as e:
            b.close_dialogs()
            b.log(_("{npc} skipped: {err}", npc="Master's assistant", err=e))

    def _do_rat_quest(self, node: Node, b: Bot, o: dict[str, Any]):
        """Accept Rat Elimination Mission from village chief Radome (1001, 51, 85), kill 8 rats in granary (1003), and turn in (up to 3 times)."""
        def _talk_radome() -> bool:
            if b.map_id() == 1001:
                try:
                    if b.talk("village chief Radome"):
                        return True
                except Exception:
                    pass
            town.visit(b, "village chief Radome", candidates=[(1001, "village chief Radome", 51, 85)])
            return bool(b.dialog().get("open"))

        def _active_rat_mission() -> str | None:
            """Check Action Menu -> my mission for an active Rat Elimination Mission."""
            try:
                b.close_dialogs()
                b.key("lctrl+enter")
                b.sleep(0.5)
                if b.choose(r"my\s+mission") is None:
                    b.close_dialogs()
                    return None
                d_m = b.wait_dialog(2.0)
                top_m = (d_m or b.dialog()).get("top") or {}
                rows = top_m.get("rows") or []
                found: str | None = None
                for row in rows:
                    if not isinstance(row, list):
                        continue
                    for cell in row:
                        if not isinstance(cell, dict):
                            continue
                        opts = cell.get("options") or []
                        txt = " ".join(str(x).strip() for x in opts if str(x).strip())
                        if txt and re.search(r"(?i)\brats?\b|eliminate\s+rats|rat\s+elimination", txt):
                            found = txt
                            break
                    if found:
                        break
                b.close_dialogs()
                return found
            except Exception:
                b.close_dialogs()
                return None

        def _turn_in_radome():
            if not _talk_radome():
                return
            d2 = b.dialog()
            top2 = d2.get("top") if d2.get("open") else None
            if top2:
                # Never match town.CONFIRM on Radome's top menu because CONFIRM matches "Accept..."!
                if b.find_entry(top2, r"(?i)\b(?:complete|finish|reward|turn\s+in|submit)\b") is not None:
                    b.choose(r"(?i)\b(?:complete|finish|reward|turn\s+in|submit)\b")
                    b.sleep(0.3)
                    cd = b.dialog()
                    if cd.get("open") and cd.get("top") and b.find_entry(cd["top"], town.CONFIRM) is not None:
                        b.choose(town.CONFIRM)
                        b.sleep(0.3)
                elif b.find_entry(top2, r"Accept the Rat Elimination Mission|You've accepted all the Rat Elimination Mission") is not None:
                    # Only click this to turn in if the rat mission is actually still active in Action Menu.
                    b.close_dialogs()
                    if _active_rat_mission():
                        if _talk_radome():
                            b.choose(r"Accept the Rat Elimination Mission|You've accepted all the Rat Elimination Mission")
                            b.sleep(0.3)
                            cd = b.dialog()
                            if cd.get("open") and cd.get("top") and b.find_entry(cd["top"], town.CONFIRM) is not None:
                                b.choose(town.CONFIRM)
                                b.sleep(0.3)
            b.close_dialogs()

        if self._leveling_state(b).get("rat_quest_done") and not _active_rat_mission():
            return

        for _round in range(4):
            if b.stop_event.is_set():
                break
            active = _active_rat_mission()
            if active:
                m_prog = re.search(r"(\d+)\s*/\s*8\b", active)
                done_cnt = int(m_prog.group(1)) if m_prog else 0
                is_done = bool(re.search(r"(?i)\b8\s*/\s*8\b|\bcomplete\b", active))
                if not is_done and done_cnt < 8:
                    need = max(1, 8 - done_cnt)
                    b.log(_("Rat Elimination Mission already active ({done}/8) - finishing {need} rats in granary", done=done_cnt, need=need))
                    b.farm(1003, kills=need, only="rat")
                _turn_in_radome()
                continue

            if not _talk_radome():
                break
            d = b.dialog()
            top = d.get("top") if d.get("open") else None
            if not top:
                break
            if b.find_entry(top, r"Accept the Rat Elimination Mission") is None:
                b.close_dialogs()
                self._mark_leveling_done(b, "rat_quest_done")
                b.log(_("Rat Elimination Mission is no longer available - moving on"), speak=True)
                break
            if b.choose(r"Accept the Rat Elimination Mission") is None:
                b.close_dialogs()
                break
            b.sleep(0.3)
            cd = b.dialog()
            if cd.get("open") and cd.get("top") and b.find_entry(cd["top"], town.CONFIRM) is not None:
                b.choose(town.CONFIRM)
                b.sleep(0.3)
            b.close_dialogs()

            b.farm(1003, kills=8, only="rat")
            _turn_in_radome()

    def _equip_or_check_long_pants(self, b: Bot) -> None:
        """Equip Long Pants if wearable now, otherwise inspect with G to record required level and equip when reached."""
        cur_lv = int(self.names().get("level") or 0)
        if cur_lv <= 0 or cur_lv >= 15:
            return
        try:
            res = b.a.json("mem equipment")
        except Exception:
            return
        if not jsonio.is_array(res):
            return
        pants_rows = [
            r for r in res
            if jsonio.is_object(r) and "long pants" in str(r.get("name") or "").strip().lower() and isinstance(r.get("uid"), int)
        ]
        if not pants_rows:
            return
        st = self._leveling_state(b)
        if any(int(r.get("equipped") or 0) > 0 for r in pants_rows):
            if st.get("long_pants_req_lv") is not None:
                self._mark_leveling_done(b, "long_pants_req_lv", None)
            self._long_pants_req_lv = None
            return
        req_lv = st.get("long_pants_req_lv") or getattr(self, "_long_pants_req_lv", None)
        if isinstance(req_lv, int) and req_lv > 0 and cur_lv < req_lv:
            return
        row = pants_rows[0]
        uid = int(row["uid"])
        name = str(row.get("name") or "Long Pants").strip()
        try:
            b.a.send(f"gearwear {uid} on")
            b.sleep(0.2)
        except Exception:
            pass
        try:
            after = b.a.json("mem equipment")
        except Exception:
            after = None
        if jsonio.is_array(after) and any(
            jsonio.is_object(r) and r.get("uid") == uid and int(r.get("equipped") or 0) > 0 for r in after
        ):
            self._long_pants_req_lv = None
            if st.get("long_pants_req_lv") is not None:
                self._mark_leveling_done(b, "long_pants_req_lv", None)
            b.log(_("Equipped {name} (Level {lv})", name=name, lv=cur_lv), speak=True)
            return

        from . import gearthrow
        details_text = gearthrow.details(b, row)
        if not details_text:
            try:
                heard = b.a.json("said 0")
                since = int(heard.get("now", 0)) if jsonio.is_object(heard) else 0
                if b.bag_cursor(name) is not None:
                    b.key("g")
                    b.sleep(0.4)
                    got = b.a.json(f"said {since}")
                    lines = (got.get("said") or []) if jsonio.is_object(got) else []
                    for line in lines:
                        txt = str(line.get("text") or "")
                        if name.lower() in txt.lower():
                            details_text = txt
                            break
                b.close_dialogs()
            except Exception:
                pass
        parsed_lv: int | None = None
        if details_text:
            m_lv = re.search(r"(?i)(?:^|;\s*)(?:need\s+)?(?:level|lv\.?)\s*[:=]?\s*(\d+)\b", details_text)
            if m_lv:
                parsed_lv = int(m_lv.group(1))
        if parsed_lv is None and int(row.get("usable_at") or 0) > 0:
            parsed_lv = int(row["usable_at"])
        if parsed_lv and parsed_lv > cur_lv:
            self._long_pants_req_lv = parsed_lv
            self._mark_leveling_done(b, "long_pants_req_lv", parsed_lv)
            b.log(_("{name} requires level {req} (currently {cur}) - will equip at level {req}",
                    name=name, req=parsed_lv, cur=cur_lv))

    @staticmethod
    def _assign_learned_skills_to_empty_keys(b: Bot, learned_names: list[str]) -> None:
        """Put newly learned supporting skills onto empty skill keys so the character can use them."""
        try:
            from . import combat, keyslots
            keyslots.skills(b)
            if not learned_names:
                return
            sk = b.a.json("mem skills")
            if not jsonio.is_object(sk) or "combat" not in sk:
                return
            rows: list[dict[str, Any]] = [r for r in (sk.get("combat") or []) if isinstance(r, dict)]
            ids = {str(r.get("name") or "").strip().lower(): (int(r["id"]), str(r.get("name") or "").strip())
                   for r in rows if isinstance(r.get("id"), int)}
            attack_keys: dict[str, Any] = sk.get("attack_keys") or {}
            keyed = {int(i): int(sid) for i, sid in attack_keys.items() if sid}
            top = keyslots.last_slot(b)
            on = {sid for i, sid in keyed.items() if i <= top}
            empty = [i for i in range(1, top + 1) if i not in keyed]
            sb = getattr(b, "skillbook", None) or combat.SkillBook(b)
            b.skillbook = sb
            placed_any = False
            for nm in learned_names:
                hit = ids.get(nm.strip().lower())
                if not hit or hit[0] in on or not empty:
                    continue
                sid, exact_name = hit
                slot = empty[0]
                if keyslots._place(b, sb, rows, sid, exact_name, slot):
                    empty.pop(0)
                    on.add(sid)
                    placed_any = True
            if placed_any:
                sb.flip_to(0)
                b.skillbook = combat.SkillBook(b)
        except Exception as e:
            b.log(_("Couldn't assign learned skill to an empty key: {err}", err=e))

    def _do_celestial_elder_lv10(self, node: Node, b: Bot, o: dict[str, Any]):
        """At Level 10 (< 13), visit Celestial Elder (1001, 3, 85) for Long Pants / Lv 10 gear and supporting skill."""
        cur_lv = int(self.names().get("level") or 0)
        if cur_lv < 10 or cur_lv >= 13:
            return
        cls_name = str(self.names().get("char_class") or "Hunter").strip().lower()

        def _has_aura() -> bool:
            try:
                sk = b.a.json("mem skills")
                if isinstance(sk, dict):
                    names = {str(r.get("name") or "").strip().lower() for r in sk.get("combat", []) if isinstance(r, dict)}
                    return any("strong-arm aura" in n or "strong arm aura" in n for n in names)
            except Exception:
                pass
            return False

        def _has_long_pants() -> bool:
            try:
                res = b.a.json("mem equipment")
                if jsonio.is_array(res):
                    for r in res:
                        if jsonio.is_object(r) and "long pants" in str(r.get("name") or "").strip().lower():
                            return True
            except Exception:
                pass
            return False

        st = self._leveling_state(b)
        need_pants = (not getattr(self, "_elder_pants_checked", False)) and (not st.get("elder_pants_done")) and (not _has_long_pants())
        need_skill = (not getattr(self, "_elder_skill_checked", False)) and (not st.get("elder_skill_done")) and not (("hunter" in cls_name) and _has_aura())
        if not need_pants and not need_skill:
            self._equip_or_check_long_pants(b)
            return

        def _talk_elder() -> bool:
            if b.map_id() == 1001:
                try:
                    if b.talk("Celestial Elder"):
                        return True
                except Exception:
                    pass
            town.visit(b, "Celestial Elder", candidates=[(1001, "Celestial Elder", 3, 85)])
            return bool(b.dialog().get("open"))

        try:
            if need_pants and _talk_elder():
                d = b.dialog()
                top = d.get("top") if d.get("open") else None
                if top:
                    for pat in (r"(?i)\bcollect\s+long\s+pants\b", r"(?i)\blong\s+pants\b", r"(?i)\b(?:pants|leggings|equipment|reward|receive|gift)\b"):
                        if b.find_entry(top, pat) is not None:
                            b.choose(pat)
                            cd = b.wait_dialog(1.5) or b.dialog()
                            if cd.get("open") and cd.get("top") and b.find_entry(cd["top"], town.CONFIRM) is not None:
                                b.choose(town.CONFIRM)
                                b.sleep(0.3)
                            break
                self._elder_pants_checked = True
                self._mark_leveling_done(b, "elder_pants_done")
                b.close_dialogs()

            if need_skill and _talk_elder():
                d = b.dialog()
                top = d.get("top") if d.get("open") else None
                if top:
                    learn_pat = r"(?i)^\s*learn\s+supporting\s+skill\b|^\s*learn\s*(?:skills?|combat\s*skills?)\b|^\s*learn\b"
                    if b.find_entry(top, learn_pat) is not None:
                        b.choose(learn_pat)
                        d2 = b.wait_dialog(1.5)
                        top = (d2 or b.dialog()).get("top")
                    if top:
                        ignore_rx = re.compile(r"(?i)^\s*(?:please\s+select|back|cancel|exit|close|return|leave|previous|next)\b")
                        lv_req_rx = re.compile(r"(?i)\bneed\s+level\s+(\d+)\b")
                        skill_opts: list[tuple[int, int, str]] = []
                        for r_idx, row in enumerate(top.get("rows") or []):
                            if not isinstance(row, list):
                                continue
                            for c_idx, _entry in enumerate(row):
                                if isinstance(_entry, dict) and "flags" in _entry and int(_entry.get("flags") or 0) == 0:
                                    continue
                                opts = _entry.get("options") if isinstance(_entry, dict) else None
                                opt0 = str(opts[0]).strip() if isinstance(opts, list) and opts else self._entry_text_at(top, (r_idx, c_idx))
                                if not opt0 or ignore_rx.search(opt0):
                                    continue
                                m_lv = lv_req_rx.search(opt0)
                                if m_lv and int(m_lv.group(1)) > cur_lv:
                                    continue
                                skill_opts.append((r_idx, c_idx, opt0))
                        learned_names: list[str] = []
                        for idx_s, (r_idx, c_idx, opt0) in enumerate(skill_opts):
                            top_cur: dict[str, Any] | None = top if idx_s == 0 else None
                            loc: tuple[int, int] | None = (r_idx, c_idx) if idx_s == 0 else None
                            if idx_s > 0:
                                d_cur = b.dialog()
                                top_cur = d_cur.get("top") if d_cur.get("open") else None
                                loc = b.find_entry(top_cur, re.escape(opt0)) if top_cur else None
                                if loc is None:
                                    if not _talk_elder():
                                        break
                                    d_cur = b.dialog()
                                    top_cur = d_cur.get("top") if d_cur.get("open") else None
                                    if top_cur and b.find_entry(top_cur, learn_pat) is not None:
                                        b.choose(learn_pat)
                                        d2 = b.wait_dialog(1.5)
                                        top_cur = (d2 or b.dialog()).get("top")
                                    loc = b.find_entry(top_cur, re.escape(opt0)) if top_cur else None
                            if not top_cur or loc is None:
                                continue
                            chosen = town.menus.choose_at(b, top_cur, loc[0], loc[1]) or (b.choose(re.escape(opt0)) is not None)
                            if chosen:
                                cd = b.wait_dialog(1.5) or b.dialog()
                                if cd.get("open") and cd.get("top") and b.find_entry(cd["top"], town.CONFIRM) is not None:
                                    b.choose(town.CONFIRM)
                                    b.sleep(0.3)
                                sk_short = opt0.split(";")[0].strip()
                                learned_names.append(sk_short)
                                b.log(_("Learned supporting skill: {name}", name=sk_short))
                        b.close_dialogs()
                        if learned_names:
                            self._assign_learned_skills_to_empty_keys(b, learned_names)
                self._elder_skill_checked = True
                self._mark_leveling_done(b, "elder_skill_done")
                self._elder_pants_checked = True
                self._mark_leveling_done(b, "elder_pants_done")
                b.close_dialogs()

            self._equip_or_check_long_pants(b)
        except Exception as e:
            b.close_dialogs()
            b.log(_("{npc} skipped: {err}", npc="Celestial Elder", err=e))

        # Equip any newly received Long Pants / Lv 10 gear
        try:
            res = b.a.json("mem equipment")
            eq_all = [r for r in res if jsonio.is_object(r)] if jsonio.is_array(res) else []
            for r in eq_all:
                if int(r.get("equipped") or 0) > 0:
                    continue
                name = str(r.get("name") or "").strip()
                uid = r.get("uid")
                if name and isinstance(uid, int) and ("pants" in name.lower() or "leggings" in name.lower()):
                    b.a.send(f"gearwear {uid} on")
                    b.log(_("Equipped {item} from Celestial Elder", item=name))
                    b.sleep(0.15)
        except Exception:
            pass

    def _do_karon_well_exchange(self, node: Node, b: Bot, o: dict[str, Any]):
        """Exchange 10 Snakeskin -> 2000 Arnebia at Mage Aratta, 5 Anaconda's Gall -> Mahogany Necklace at Traveling Merchant, and discard extra Gall once Necklace is owned."""
        def _has_mahogany_necklace() -> bool:
            try:
                res = b.a.json("mem equipment")
                if jsonio.is_array(res):
                    for r in res:
                        if jsonio.is_object(r) and "mahogany necklace" in str(r.get("name") or "").strip().lower():
                            return True
            except Exception:
                pass
            return False

        def _bag_qty(target_name: str) -> tuple[str, int]:
            try:
                bag_rows = b.a.json("mem bag")
                if jsonio.is_array(bag_rows):
                    t_low = target_name.lower()
                    for r in bag_rows:
                        if jsonio.is_object(r):
                            nm = str(r.get("name") or "").strip()
                            if nm.lower() == t_low:
                                return nm, int(r.get("count") or 0)
            except Exception:
                pass
            return target_name, 0

        def _drop_gall():
            nm, cnt = _bag_qty("Anaconda's Gall")
            if cnt > 0:
                discard = getattr(b, "throw_items", None)
                if discard:
                    discard([(nm, cnt)])
                else:
                    b.throw_item(nm, cnt)
                b.log(_("Discarded {n} {item} (Mahogany Necklace already owned)", n=cnt, item=nm))

        # 1. If Mahogany Necklace already owned, drop any leftover Anaconda's Gall immediately (no town trip needed).
        has_neck = _has_mahogany_necklace()
        if has_neck:
            _drop_gall()

        # 2. Exchange 5 Anaconda's Gall for Mahogany Necklace at Traveling Merchant (1001, 43, 78) if not owned yet.
        _gall_name, gall_cnt = _bag_qty("Anaconda's Gall")
        if not has_neck and gall_cnt >= 5:
            try:
                town.visit(b, "Traveling Merchant", candidates=[(1001, "Traveling Merchant", 43, 78)])
                d = b.dialog()
                top = d.get("top") if d.get("open") else None
                if top and b.find_entry(top, r"(?i)mahogany\s+necklace") is not None:
                    b.choose(r"(?i)mahogany\s+necklace")
                    b.sleep(0.3)
                    cd = b.dialog()
                    if cd.get("open") and cd.get("top") and b.find_entry(cd["top"], town.CONFIRM) is not None:
                        b.choose(town.CONFIRM)
                        b.sleep(0.3)
                    b.log(_("Exchanged 5 Anaconda's Gall for Mahogany Necklace"))
                b.close_dialogs()
            except Exception as e:
                b.close_dialogs()
                b.log(_("{npc} skipped: {err}", npc="Traveling Merchant", err=e))
            if _has_mahogany_necklace():
                _drop_gall()

        # 3. Deliver 10 Snakeskin -> 2000 Arnebia at Mage Aratta (1001, 51, 85) while Lv <= 20.
        cur_lv = int(self.names().get("level") or 0)
        _skin_name, skin_cnt = _bag_qty("Snakeskin")
        if skin_cnt >= 10 and (cur_lv <= 0 or cur_lv <= 20):
            pairs = skin_cnt // 10
            b.log(_("Snakeskin in bag: {cnt} ({pairs} pair(s) of 10 to deliver)", cnt=skin_cnt, pairs=pairs))
            try:
                town.visit(b, "Mage Aratta", candidates=[(1001, "Mage Aratta", 51, 85)])
                for _i in range(pairs):
                    d = b.dialog()
                    top = d.get("top") if d.get("open") else None
                    if not top or b.find_entry(top, r"(?i)deliver\s+10\s+snake\s*skins") is None:
                        break
                    b.choose(r"(?i)deliver\s+10\s+snake\s*skins")
                    b.sleep(0.3)
                    cd = b.dialog()
                    if cd.get("open") and cd.get("top") and b.find_entry(cd["top"], town.CONFIRM) is not None:
                        b.choose(town.CONFIRM)
                        b.sleep(0.3)
                    b.log(_("Delivered 10 Snakeskin to Mage Aratta for 2000 Arnebia"))
                b.close_dialogs()
            except Exception as e:
                b.close_dialogs()
                b.log(_("{npc} skipped: {err}", npc="Mage Aratta", err=e))

    def _find_active_mission(self, b: Bot, pattern: str) -> str | None:
        """Open Action Menu -> my mission and return the first mission text matching pattern, or None."""
        try:
            b.close_dialogs()
            b.key("lctrl+enter")
            b.sleep(0.5)
            if b.choose(r"my\s+mission") is None:
                b.close_dialogs()
                return None
            d_m = b.wait_dialog(2.0)
            top_m = (d_m or b.dialog()).get("top") or {}
            rows = top_m.get("rows") or []
            found: str | None = None
            for row in rows:
                if not isinstance(row, list):
                    continue
                for cell in row:
                    if not isinstance(cell, dict):
                        continue
                    opts = cell.get("options") or []
                    txt = " ".join(str(x).strip() for x in opts if str(x).strip())
                    if txt and re.search(pattern, txt, re.I):
                        found = txt
                        break
                if found:
                    break
            b.close_dialogs()
            return found
        except Exception:
            b.close_dialogs()
            return None

    @staticmethod
    def _talk_npc_at(b: Bot, map_id: int, npc_name: str, nx: int, ny: int) -> bool:
        if b.map_id() == map_id:
            try:
                if b.talk(npc_name, at=(nx, ny)):
                    return True
            except Exception:
                pass
        town.visit(b, npc_name, candidates=[(map_id, npc_name, nx, ny)])
        return bool(b.dialog().get("open"))

    @staticmethod
    def _entry_text_at(top: dict[str, Any], pos: tuple[int, int] | None) -> str:
        if not pos or not isinstance(top, dict):
            return ""
        rows = top.get("rows") or []
        r, c = pos
        if 0 <= r < len(rows) and isinstance(rows[r], list) and 0 <= c < len(rows[r]):
            cell = rows[r][c]
            if isinstance(cell, dict):
                return " ".join(str(x) for x in (cell.get("options") or []))
        return ""

    @staticmethod
    def _accept_or_confirm(b: Bot) -> None:
        b.sleep(0.3)
        for _step in range(2):
            cd = b.dialog()
            top_c = cd.get("top") if cd.get("open") else None
            if not top_c:
                break
            if b.find_entry(top_c, r"(?i)^\s*accept(?:\s+mission)?\b") is not None:
                b.choose(r"(?i)^\s*accept(?:\s+mission)?\b")
                b.sleep(0.3)
            elif b.find_entry(top_c, town.CONFIRM) is not None:
                b.choose(town.CONFIRM)
                b.sleep(0.3)
            else:
                break

    @staticmethod
    def _quest_done_limit(text: str) -> tuple[int, int] | None:
        """Parse 'can be completed X times' and 'you have completed Y times' -> (done, limit)."""
        m_lim = re.search(r"(?i)can\s+be\s+completed\s+(\d+)\s+times", text)
        m_done = re.search(r"(?i)you\s+have\s+completed\s+(\d+)\s+times", text)
        if m_lim and m_done:
            return int(m_done.group(1)), int(m_lim.group(1))
        return None

    @staticmethod
    def _equip_bag_gear(b: Bot, name_pattern: str | None = None) -> None:
        """Equip any unequipped wearable gear in mem equipment (optionally filtered by name_pattern)."""
        gear_rx = re.compile(
            r"(?i)\b(?:bracelet|necklace|ring|earring|amulet|pendant|belt|boots|shoes|sandals|helm(?:et)?|hat|hood|cap|"
            r"armor|robe|shirt|clothes|pants|trousers|leggings|shoulders|cape|cloak|gloves|bracer|sword|bow|staff|scepter|dagger|hammer|stick|cudgel)\b"
        )
        try:
            res = b.a.json("mem equipment")
            eq_all = [r for r in res if jsonio.is_object(r)] if jsonio.is_array(res) else []
            worn_names = {str(r.get("name") or "").strip().lower() for r in eq_all if int(r.get("equipped") or 0) > 0}
            for r in eq_all:
                if int(r.get("equipped") or 0) > 0:
                    continue
                name = str(r.get("name") or "").strip()
                uid = r.get("uid")
                if not name or not isinstance(uid, int):
                    continue
                if name.lower() in worn_names:
                    continue
                if name_pattern and not re.search(name_pattern, name, re.I):
                    continue
                if not gear_rx.search(name):
                    continue
                b.a.send(f"gearwear {uid} on")
                b.log(_("Equipped {item}", item=name))
                b.sleep(0.15)
                worn_names.add(name.lower())
        except Exception:
            pass

    @staticmethod
    def _bag_count_ci(b: Bot, item_name: str) -> tuple[str, int]:
        try:
            rows = b.a.json("mem bag")
            if jsonio.is_array(rows):
                low = item_name.strip().lower()
                for r in rows:
                    if jsonio.is_object(r):
                        nm = str(r.get("name") or "").strip()
                        if nm.lower() == low:
                            return nm, int(r.get("count") or 0)
        except Exception:
            pass
        return item_name, 0

    def _do_sunset_skills(self, node: Node, b: Bot, o: dict[str, Any]):
        """Handle Lv 13+ gearwear, Lv 14 Master Catherine/General Paul talent, Lv 15 Master Taufan skill, Lv 25 Master Drunk skill."""
        cur_lv = int(self.names().get("level") or 0)
        if cur_lv < 13:
            return
        self._equip_or_check_long_pants(b)
        self._equip_bag_gear(b)

        def _entry_text(entry: dict[str, Any]) -> str:
            opts = entry.get("options")
            opt_str = " ".join(str(x) for x in opts) if isinstance(opts, list) else ""
            return " ".join(
                p for p in (opt_str, *(str(entry.get(k) or "") for k in ("text", "raw", "f", "g", "h", "i"))) if p
            ).strip()

        # 1. Level 14+: Master Catherine -> Cultivate up to 28 + Learn Talent Aspect of the Wild -> General Paul Reset Talents
        cur_gold = int(self.names().get("arnebia") or 0)
        if cur_lv >= 14 and not getattr(self, "_catherine_wild_done", False):
            try:
                now_talents = talents.read(b)
                learned_t = now_talents[0] if now_talents else []
                active_t = now_talents[1] if now_talents else []
                has_wild = any("aspect of the wild" in t.lower() or "aspect of the monkey" in t.lower() for t in learned_t)
                wild_active = any("aspect of the wild" in t.lower() or "aspect of the monkey" in t.lower() for t in active_t)
                if has_wild and wild_active:
                    self._catherine_wild_done = True
                elif not has_wild and cur_gold < 12000:
                    pass  # Wait until enough Arnebia is earned for cultivation + Aspect of the Wild
                else:
                    if not wild_active and self._talk_npc_at(b, 1021, "Master Catherine", 110, 258):
                        d = b.dialog()
                        top = d.get("top") if d.get("open") else None
                        if top and b.find_entry(top, r"^\s*cultivate\s+talent\s+point") is not None:
                            b.choose(r"^\s*cultivate\s+talent\s+point")
                            cd = b.wait_dialog(1.5)
                            ctop = (cd or b.dialog()).get("top")
                            have_pts = 0
                            if ctop:
                                all_txt = " ".join(_entry_text(e) for r in (ctop.get("rows") or []) if isinstance(r, list) for e in r if isinstance(e, dict))
                                m_pts = re.search(r"(?i)(?:have\s+had|have)\s+(\d+)\s+talent\s+points", all_txt)
                                if m_pts:
                                    have_pts = int(m_pts.group(1))
                            need_pts = max(0, 28 - have_pts)
                            for _i in range(need_pts):
                                ctop_now = b.dialog().get("top")
                                if not ctop_now or (b.find_entry(ctop_now, r"^\s*start\s+cultivating\b") is None and b.find_entry(ctop_now, r"^\s*cultivate\s+talent\s+point") is None):
                                    if not self._talk_npc_at(b, 1021, "Master Catherine", 110, 258):
                                        break
                                    ctop_now = b.dialog().get("top")
                                if ctop_now and b.find_entry(ctop_now, r"^\s*cultivate\s+talent\s+point") is not None:
                                    b.choose(r"^\s*cultivate\s+talent\s+point")
                                    cd = b.wait_dialog(1.5)
                                    ctop_now = (cd or b.dialog()).get("top")
                                if not ctop_now or b.find_entry(ctop_now, r"^\s*start\s+cultivating\b") is None:
                                    break
                                b.choose(r"^\s*start\s+cultivating\b")
                                b.sleep(0.25)
                                pop = b.dialog()
                                if pop.get("open") and pop.get("top") and b.find_entry(pop["top"], town.CONFIRM) is not None:
                                    b.choose(town.CONFIRM)
                                    b.sleep(0.25)
                        b.close_dialogs()

                    if not has_wild and self._talk_npc_at(b, 1021, "Master Catherine", 110, 258):
                        d = b.dialog()
                        top = d.get("top") if d.get("open") else None
                        if top and b.find_entry(top, r"^\s*learn\s+talent\b") is not None:
                            b.choose(r"^\s*learn\s+talent\b")
                            d2 = b.wait_dialog(1.5)
                            top2 = (d2 or b.dialog()).get("top")
                            if top2 and b.find_entry(top2, r"(?i)aspect\s+of\s+the\s+wild") is not None:
                                b.choose(r"(?i)aspect\s+of\s+the\s+wild")
                                b.sleep(0.3)
                                cd = b.dialog()
                                if cd.get("open") and cd.get("top") and b.find_entry(cd["top"], town.CONFIRM) is not None:
                                    b.choose(town.CONFIRM)
                                    b.sleep(0.3)
                        b.close_dialogs()

                    now_after = talents.read(b)
                    want_t = list(now_after[0]) if now_after and now_after[0] else []
                    if want_t and any("aspect of the wild" in t.lower() for t in want_t):
                        if self._talk_npc_at(b, 1021, "General Paul", 96, 250):
                            talents.reset(b, want_t)
                            b.close_dialogs()
                    self._catherine_wild_done = True
            except Exception as e:
                b.close_dialogs()
                b.log(_("{npc} skipped: {err}", npc="Master Catherine", err=e))

        # 2. Level 15+: Master Taufan (1021, 116, 240)
        st_lvl = self._leveling_state(b)
        if cur_lv >= 15 and cur_gold >= 10000 and not getattr(self, "_taufan_checked_lv15", False) and not st_lvl.get("taufan_lv15_done"):
            try:
                if self._talk_npc_at(b, 1021, "Master Taufan", 116, 240):
                    d = b.dialog()
                    top = d.get("top") if d.get("open") else None
                    if top:
                        learned_some = False
                        for row in (top.get("rows") or []):
                            if not isinstance(row, list):
                                continue
                            for entry in row:
                                if not isinstance(entry, dict):
                                    continue
                                txt = _entry_text(entry)
                                if re.search(r"(?i)need\s+level\s+1[0-5]\b|combat\s+skill", txt):
                                    opts = entry.get("options") or []
                                    if opts:
                                        b.choose(re.escape(str(opts[0]).split(";")[0].strip()))
                                        b.sleep(0.3)
                                        cd = b.dialog()
                                        if cd.get("open") and cd.get("top") and b.find_entry(cd["top"], town.CONFIRM) is not None:
                                            b.choose(town.CONFIRM)
                                            b.sleep(0.3)
                                        learned_some = True
                                        break
                            if learned_some:
                                break
                        if learned_some:
                            b.log(_("Checked/learned Level 15 skill from Master Taufan"))
                    b.close_dialogs()
                self._taufan_checked_lv15 = True
                self._mark_leveling_done(b, "taufan_lv15_done")
            except Exception as e:
                b.close_dialogs()
                b.log(_("{npc} skipped: {err}", npc="Master Taufan", err=e))

        # 3. Level 25+: Master Drunk (1021, 222, 137)
        if cur_lv >= 25 and not getattr(self, "_drunk_checked_lv25", False) and not st_lvl.get("drunk_lv25_done"):
            try:
                if self._talk_npc_at(b, 1021, "Master Drunk", 222, 137):
                    d = b.dialog()
                    top = d.get("top") if d.get("open") else None
                    if top and b.find_entry(top, r"(?i)learn\s+skill") is not None:
                        b.choose(r"(?i)learn\s+skill")
                        d2 = b.wait_dialog(1.5)
                        top2 = (d2 or b.dialog()).get("top")
                        if top2:
                            _k_nm, k_cnt = self._bag_count_ci(b, "Kumiss")
                            _ak_nm, ak_cnt = self._bag_count_ci(b, "Alexia's Kumiss")
                            if (k_cnt + ak_cnt) > 0 and b.find_entry(top2, r"(?i)deliver\s+kumiss") is not None:
                                b.choose(r"(?i)deliver\s+kumiss")
                                b.sleep(0.3)
                                cd = b.dialog()
                                if cd.get("open") and cd.get("top") and b.find_entry(cd["top"], town.CONFIRM) is not None:
                                    b.choose(town.CONFIRM)
                                    b.sleep(0.3)
                                b.log(_("Learned Level 25 skill from Master Drunk"))
                                self._drunk_checked_lv25 = True
                                self._mark_leveling_done(b, "drunk_lv25_done")
                            elif b.find_entry(top2, r"(?i)deliver\s+kumiss") is None:
                                for pat in (r"(?i)learn", r"(?i)combat\s+skill"):
                                    if b.find_entry(top2, pat) is not None:
                                        b.choose(pat)
                                        b.sleep(0.3)
                                        cd = b.dialog()
                                        if cd.get("open") and cd.get("top") and b.find_entry(cd["top"], town.CONFIRM) is not None:
                                            b.choose(town.CONFIRM)
                                            b.sleep(0.3)
                                        break
                                self._drunk_checked_lv25 = True
                                self._mark_leveling_done(b, "drunk_lv25_done")
                    else:
                        self._drunk_checked_lv25 = True
                        self._mark_leveling_done(b, "drunk_lv25_done")
                    b.close_dialogs()
            except Exception as e:
                b.close_dialogs()
                b.log(_("{npc} skipped: {err}", npc="Master Drunk", err=e))

    def _do_trini_brute_quest(self, node: Node, b: Bot, o: dict[str, Any]):
        """Run Grand Duke Trini (1021, 93, 249) 8x30 Brute Valley (5041) mission and check Witch Saffy right ring exchange."""
        def _trini_turn_in():
            if not self._talk_npc_at(b, 1021, "Grand Duke Trini", 93, 249):
                return
            d2 = b.dialog()
            top2 = d2.get("top") if d2.get("open") else None
            if top2:
                if b.find_entry(top2, r"(?i)\b(?:complete|finish|reward|turn\s+in|submit)\b") is not None:
                    b.choose(r"(?i)\b(?:complete|finish|reward|turn\s+in|submit)\b")
                    b.sleep(0.3)
                elif b.find_entry(top2, r"Eliminate 30 Monsters in Brute Valley") is not None:
                    b.close_dialogs()
                    if self._find_active_mission(b, r"\bbrute\s+valley\b"):
                        if self._talk_npc_at(b, 1021, "Grand Duke Trini", 93, 249):
                            b.choose(r"Eliminate 30 Monsters in Brute Valley")
                            b.sleep(0.3)
                cd = b.dialog()
                if cd.get("open") and cd.get("top") and b.find_entry(cd["top"], town.CONFIRM) is not None:
                    b.choose(town.CONFIRM)
                    b.sleep(0.3)
            b.close_dialogs()

        def _check_saffy_ring():
            try:
                eq = b.a.json("mem equipment")
                if jsonio.is_array(eq) and any(
                    jsonio.is_object(r)
                    and "ring" in str(r.get("name") or "").lower()
                    and "right" in str(r.get("name") or "").lower()
                    and (
                        "gold" in str(r.get("name") or "").lower()
                        or "jade" in str(r.get("name") or "").lower()
                        or int(r.get("equipped") or 0) > 0
                    )
                    for r in eq
                ):
                    return
                for mat, opt_pat in (
                    ("worthless blood", r"(?i)deliver\s+20\s+worthless\s+blood"),
                    ("worthless jerky", r"(?i)deliver\s+20\s+worthless\s+jerky"),
                    ("worthless pelt", r"(?i)deliver\s+20\s+worthless\s+pelts?"),
                ):
                    _nm, cnt = self._bag_count_ci(b, mat)
                    if cnt >= 20 and self._talk_npc_at(b, 1021, "Witch Saffy", 308, 367):
                        top_s = b.dialog().get("top")
                        if top_s and b.find_entry(top_s, opt_pat) is not None:
                            b.choose(opt_pat)
                            b.sleep(0.3)
                            cd = b.dialog()
                            if cd.get("open") and cd.get("top") and b.find_entry(cd["top"], town.CONFIRM) is not None:
                                b.choose(town.CONFIRM)
                                b.sleep(0.3)
                        b.close_dialogs()
                        self._equip_bag_gear(b, r"right\s+hand\s+(?:gold|jade)\s+ring|right.*ring")
                        break
            except Exception:
                b.close_dialogs()

        if self._leveling_state(b).get("trini_brute_done") and not self._find_active_mission(b, r"\bbrute\s+valley\b"):
            return

        for _round in range(18):
            if b.stop_event.is_set():
                break
            self._handle_gear_and_lv15_interrupt(node, b, o)
            cur_lv = int(self.names().get("level") or 0)
            active = self._find_active_mission(b, r"\bbrute\s+valley\b")
            if active:
                m_prog = re.search(r"(\d+)\s*/\s*30\b", active)
                done_cnt = int(m_prog.group(1)) if m_prog else 0
                is_done = bool(re.search(r"(?i)\b30\s*/\s*30\b|\bcomplete\b", active))
                if not is_done and done_cnt < 30:
                    need = max(1, 30 - done_cnt)
                    b.log(_("Brute Valley mission active ({done}/30) - killing {need} in Brute Valley (5041)", done=done_cnt, need=need))
                    b.farm(5041, kills=need, until=lambda: self._gear_break_or_lv15_pending(b))
                    if self._handle_gear_and_lv15_interrupt(node, b, o):
                        continue
                _trini_turn_in()
                _check_saffy_ring()
                self._handle_gear_and_lv15_interrupt(node, b, o)
                continue

            if cur_lv >= 24 or cur_lv >= int(self.names().get("target_level") or 30):
                break
            if not self._talk_npc_at(b, 1021, "Grand Duke Trini", 93, 249):
                break
            d = b.dialog()
            top = d.get("top") if d.get("open") else None
            if not top:
                break
            pos = b.find_entry(top, r"Eliminate 30 Monsters in Brute Valley")
            if pos is None:
                b.close_dialogs()
                self._mark_leveling_done(b, "trini_brute_done")
                b.log(_("Brute Valley mission unavailable - moving on"))
                break
            txt = self._entry_text_at(top, pos)
            counts = self._quest_done_limit(txt)
            if counts and counts[0] >= counts[1]:
                b.close_dialogs()
                self._mark_leveling_done(b, "trini_brute_done")
                b.log(_("Brute Valley mission completed ({done}/{limit}) - moving on", done=counts[0], limit=counts[1]))
                break
            b.choose(r"Eliminate 30 Monsters in Brute Valley")
            self._accept_or_confirm(b)
            b.close_dialogs()

            b.farm(5041, kills=30, until=lambda: self._gear_break_or_lv15_pending(b))
            if self._handle_gear_and_lv15_interrupt(node, b, o):
                continue
            _trini_turn_in()
            _check_saffy_ring()
            self._do_loot_lv15_cleanup(node, b, o)
            self._handle_gear_and_lv15_interrupt(node, b, o)

    def _gear_break_or_lv15_pending(self, b: Bot, check_lv15: bool = True) -> bool:
        """True if gear is broken, about to break without a toolbox, or Lv 15 gear switch is pending."""
        try:
            if repair.broken(b):
                return True
        except Exception:
            pass
        warned = getattr(getattr(b, "gear", None), "warned", None) or {}
        if warned:
            try:
                if not repair.toolboxes(b):
                    return True
            except Exception:
                return True
        if check_lv15:
            cur_lv = int(self.names().get("level") or 0)
            lv15_geared = int(self.vars.get("lv15_geared") or 0)
            if cur_lv >= 15 and lv15_geared == 0 and not getattr(self, "_lv15_geared_done", False):
                return True
        return False

    def _handle_gear_and_lv15_interrupt(self, node: Node, b: Bot, o: dict[str, Any], check_lv15: bool = True) -> bool:
        """Repair at Blacksmith and/or switch to Lv 15 gear + Sunset skills when needed. Returns True if handled."""
        did = False
        cur_lv = int(self.names().get("level") or 0)
        try:
            is_broken = bool(repair.broken(b))
        except Exception:
            is_broken = False
        warned = getattr(getattr(b, "gear", None), "warned", None) or {}
        has_toolbox = False
        if warned:
            try:
                has_toolbox = bool(repair.toolboxes(b))
            except Exception:
                has_toolbox = False
        need_repair = is_broken or (bool(warned) and not has_toolbox)
        lv15_geared = int(self.vars.get("lv15_geared") or 0)
        need_lv15 = check_lv15 and cur_lv >= 15 and lv15_geared == 0 and not getattr(self, "_lv15_geared_done", False)
        if need_repair:
            b.log(_("Gear is broken or about to break - heading to Blacksmith to repair"))
            self._do_repair_blacksmith(node, b, o)
            did = True
        if need_lv15:
            b.log(_("Reached Level {lv} - switching to Lv 15 gear and Sunset skills", lv=cur_lv))
            self._do_equip_lv15(node, b, o)
            self._lv15_geared_done = True
            self.vars["lv15_geared"] = 1
            self._do_sunset_skills(node, b, o)
            did = True
        return did

    def _do_martin_karst_quest(self, node: Node, b: Bot, o: dict[str, Any]):
        """Run Guard Captain Martin (1021, 87, 76) 2x50 Karst Cave (5061) mission and equip rewarded Lv 15 gear."""
        def _martin_turn_in():
            if not self._talk_npc_at(b, 1021, "Guard Captain Martin", 87, 76):
                return
            d2 = b.dialog()
            top2 = d2.get("top") if d2.get("open") else None
            if top2:
                if b.find_entry(top2, r"(?i)\b(?:complete|finish|reward|turn\s+in|submit)\b") is not None:
                    b.choose(r"(?i)\b(?:complete|finish|reward|turn\s+in|submit)\b")
                    b.sleep(0.3)
                elif b.find_entry(top2, r"Accept the Monster Elimination Mission") is not None:
                    b.close_dialogs()
                    if self._find_active_mission(b, r"\bkarst\b"):
                        if self._talk_npc_at(b, 1021, "Guard Captain Martin", 87, 76):
                            b.choose(r"Accept the Monster Elimination Mission")
                            b.sleep(0.3)
                cd = b.dialog()
                if cd.get("open") and cd.get("top") and b.find_entry(cd["top"], town.CONFIRM) is not None:
                    b.choose(town.CONFIRM)
                    b.sleep(0.3)
            b.close_dialogs()
            self._equip_bag_gear(b)

        if self._leveling_state(b).get("martin_karst_done") and not self._find_active_mission(b, r"\bkarst\b"):
            return

        for _round in range(8):
            if b.stop_event.is_set():
                break
            self._handle_gear_and_lv15_interrupt(node, b, o)
            cur_lv = int(self.names().get("level") or 0)
            active = self._find_active_mission(b, r"\bkarst\b")
            if active:
                m_prog = re.search(r"(\d+)\s*/\s*50\b", active)
                done_cnt = int(m_prog.group(1)) if m_prog else 0
                is_done = bool(re.search(r"(?i)\b50\s*/\s*50\b|\bcomplete\b", active))
                if not is_done and done_cnt < 50:
                    need = max(1, 50 - done_cnt)
                    b.log(_("Karst Cave mission active ({done}/50) - killing {need} in Karst cave (5061)", done=done_cnt, need=need))
                    b.farm(5061, kills=need, until=lambda: self._gear_break_or_lv15_pending(b))
                    if self._handle_gear_and_lv15_interrupt(node, b, o):
                        continue
                _martin_turn_in()
                self._handle_gear_and_lv15_interrupt(node, b, o)
                continue

            if cur_lv >= int(self.names().get("target_level") or 30):
                break
            if not self._talk_npc_at(b, 1021, "Guard Captain Martin", 87, 76):
                break
            d = b.dialog()
            top = d.get("top") if d.get("open") else None
            if not top:
                break
            pos = b.find_entry(top, r"Accept the Monster Elimination Mission")
            if pos is None:
                b.close_dialogs()
                self._mark_leveling_done(b, "martin_karst_done")
                b.log(_("Karst Cave mission unavailable - moving on"))
                break
            txt = self._entry_text_at(top, pos)
            counts = self._quest_done_limit(txt)
            if counts and counts[0] >= counts[1]:
                b.close_dialogs()
                self._mark_leveling_done(b, "martin_karst_done")
                b.log(_("Guard Captain Martin mission completed ({done}/{limit}) - moving on", done=counts[0], limit=counts[1]))
                break
            b.choose(r"Accept the Monster Elimination Mission")
            self._accept_or_confirm(b)
            b.close_dialogs()

            b.farm(5061, kills=50, until=lambda: self._gear_break_or_lv15_pending(b))
            if self._handle_gear_and_lv15_interrupt(node, b, o):
                continue
            _martin_turn_in()
            self._do_loot_lv15_cleanup(node, b, o)
            self._handle_gear_and_lv15_interrupt(node, b, o)

    def _do_breezy_village_quests(self, node: Node, b: Bot, o: dict[str, Any]):
        """Run Uncle Wang -> 20 Bullfinches (5081) -> Alexia, Trini Lv20 Enchanted Bead -> Konanna, and non-blocking hourly barrier check."""
        cur_lv = int(self.names().get("level") or 0)
        if cur_lv < 20:
            return

        st_bv = self._leveling_state(b)
        target_lv = int(self.names().get("target_level") or 30)

        # 1. Uncle Wang (1021, 252, 116) -> 20 Bullfinches in Fred Forest (5081) -> Alexia (1021, 212, 116) (REPEATABLE up to target_level)
        if True:
            try:
                while not b.stop_event.is_set() and int(self.names().get("level") or 0) < target_lv:
                    active_bf = self._find_active_mission(b, r"\bbullfinch")
                    if not active_bf:
                        if not self._talk_npc_at(b, 1021, "Uncle Wang", 252, 116):
                            break
                        top_w = b.dialog().get("top")
                        if top_w and b.find_entry(top_w, r"(?i)^\s*accept\s+mission\b") is not None:
                            b.choose(r"(?i)^\s*accept\s+mission\b")
                            b.sleep(0.3)
                            cd = b.dialog()
                            if cd.get("open") and cd.get("top") and b.find_entry(cd["top"], town.CONFIRM) is not None:
                                b.choose(town.CONFIRM)
                                b.sleep(0.3)
                            b.close_dialogs()
                            active_bf = "Bullfinch 0/20"
                        else:
                            b.close_dialogs()
                            break
                    m_prog = re.search(r"(\d+)\s*/\s*20\b", active_bf)
                    done_cnt = int(m_prog.group(1)) if m_prog else 0
                    is_done = bool(re.search(r"(?i)\b20\s*/\s*20\b|\bcomplete\b", active_bf))
                    if not is_done and done_cnt < 20:
                        b.farm(5081, kills=max(1, 20 - done_cnt), only="Bullfinch",
                               until=lambda: self._gear_break_or_lv15_pending(b, check_lv15=False))
                        if self._handle_gear_and_lv15_interrupt(node, b, o, check_lv15=False):
                            continue
                    if self._talk_npc_at(b, 1021, "Alexia", 212, 116):
                        top_a = b.dialog().get("top")
                        if top_a:
                            for pat in (r"(?i)\b(?:complete|finish|reward|turn\s+in|submit|bullfinch|news)\b", town.CONFIRM):
                                if b.find_entry(top_a, pat) is not None:
                                    b.choose(pat)
                                    b.sleep(0.3)
                                    break
                        b.close_dialogs()
                    self._equip_bag_gear(b)
            except Exception as e:
                b.close_dialogs()
                b.log(_("Breezy Bullfinch quest skipped: {err}", err=e))

        # 2. Lv 20+: Grand Duke Trini (93, 249) -> Deliver Enchanted Bead to Breezy Village (Konanna 232, 126)
        if cur_lv >= 20 and not getattr(self, "_bead_done", False):
            try:
                active_bead = self._find_active_mission(b, r"enchanted\s+bead|breezy\s+village")
                if not active_bead and st_bv.get("trini_bead_done"):
                    self._bead_done = True
                if not active_bead and not getattr(self, "_bead_done", False):
                    if self._talk_npc_at(b, 1021, "Grand Duke Trini", 93, 249):
                        top_t = b.dialog().get("top")
                        if top_t and b.find_entry(top_t, r"Deliver the Enchanted Bead") is not None:
                            b.choose(r"Deliver the Enchanted Bead")
                            b.sleep(0.3)
                            cd = b.dialog()
                            if cd.get("open") and cd.get("top") and b.find_entry(cd["top"], town.CONFIRM) is not None:
                                b.choose(town.CONFIRM)
                                b.sleep(0.3)
                            active_bead = "Enchanted Bead"
                        b.close_dialogs()
                if active_bead:
                    for npc_n, nx, ny in (("Village Chief Konanna", 232, 126), ("Alexia", 212, 116), ("Scholar Eric", 242, 137)):
                        if not self._talk_npc_at(b, 1021, npc_n, nx, ny):
                            continue
                        top_d = b.dialog().get("top")
                        if top_d and b.find_entry(top_d, r"(?i)enchanted\s+bead|deliver|complete|reward|finish") is not None:
                            b.choose(r"(?i)enchanted\s+bead|deliver|complete|reward|finish")
                            b.sleep(0.3)
                            cd = b.dialog()
                            if cd.get("open") and cd.get("top") and b.find_entry(cd["top"], town.CONFIRM) is not None:
                                b.choose(town.CONFIRM)
                                b.sleep(0.3)
                            b.log(_("Delivered Enchanted Bead to {npc} in Breezy Village", npc=npc_n))
                            b.close_dialogs()
                            break
                        b.close_dialogs()
                self._bead_done = True
                self._mark_leveling_done(b, "trini_bead_done")
            except Exception as e:
                b.close_dialogs()
                b.log(_("Enchanted Bead quest skipped: {err}", err=e))

        # 3. Non-blocking hourly Mist Stone Barrier (1023) check at Village Chief Konanna (232, 126) once per hour when >= Lv 20
        if cur_lv >= 20:
            cur_hr = time.localtime().tm_hour
            if getattr(self, "_barrier_checked_hr", None) != cur_hr:
                self._barrier_checked_hr = cur_hr
                try:
                    if self._talk_npc_at(b, 1021, "Village Chief Konanna", 232, 126):
                        top_k = b.dialog().get("top")
                        if top_k:
                            for pat in (r"(?i)\b(?:enter|challenge)\b.*(?:barrier|mist\s+stone)", r"(?i)^\s*enter\b"):
                                if b.find_entry(top_k, pat) is not None:
                                    b.choose(pat)
                                    b.sleep(0.5)
                                    cd = b.dialog()
                                    if cd.get("open") and cd.get("top") and b.find_entry(cd["top"], town.CONFIRM) is not None:
                                        b.choose(town.CONFIRM)
                                        b.sleep(0.8)
                                    b.close_dialogs()
                                    if b.map_id() == 1023 or dungeonhold.kept(b.map_id()) == "dungeon":
                                        b.log(_("Entered Breezy Village hourly barrier instance ({map})", map=b.map_id()))
                                        b.farm(b.map_id(), minutes=10, instance=True)
                                    break
                        b.close_dialogs()
                except Exception:
                    b.close_dialogs()

    def _do_loot_lv15_cleanup(self, node: Node, b: Bot, o: dict[str, Any]):
        """After Lv 15+ farming: store Perfect/Rare/Legendary equipment in player's Ansible Storehouse and drop low-quality drops."""
        cur_lv = int(self.names().get("level") or 0)
        if cur_lv < 15:
            return
        from . import craftgear, gearthrow
        try:
            res = b.a.json("mem equipment")
            eq = [r for r in res if jsonio.is_object(r)] if jsonio.is_array(res) else []
        except Exception:
            return
        start_ids: set[int] = set(getattr(b, "gear_start", None) or ())
        keep_uids: list[int] = []
        drop_list: list[tuple[int, str]] = []
        keep_rarities = {"perfect", "rare", "legendary"}
        old_karon_rx = re.compile(
            r"(?i)\b(?:bamboo\s+bow|wooden\s+stick|cudgel|straw\s+sandals|straw\s+hat|"
            r"bark\s+belt|tulle\s+cape|cotton\s+clothes|linen\s+trousers|long\s+pants|"
            r"mahogany\s+bracelet|mahogany\s+ring)\b"
        )
        for r in eq:
            if int(r.get("equipped") or 0) != 0:
                continue
            uid = r.get("uid")
            name = str(r.get("name") or "").strip()
            if not isinstance(uid, int) or not name:
                continue
            low = name.lower()
            if any(k in low for k in ("mahogany necklace", "gold ring", "jade ring")):
                continue
            if self._is_protected_gear(r):
                rar = (gearthrow.rarity_of(r) or "").lower()
                if (rar in keep_rarities or any(k in low for k in keep_rarities)) and uid not in start_ids:
                    keep_uids.append(uid)
                continue
            if uid in start_ids and not old_karon_rx.search(low):
                continue
            rar = (gearthrow.rarity_of(r) or "").lower()
            if rar in keep_rarities or any(k in low for k in keep_rarities):
                keep_uids.append(uid)
            elif rar in ("crude", "common", "sophisticated") or old_karon_rx.search(low):
                if int(getattr(b, "agent_version", 0) or 0) >= gearthrow.GEAR_DISCARD_AGENT:
                    info = gearthrow.details(b, r)
                    if info is None:
                        continue
                    info_l = info.lower()
                    if any(q in info_l for q in ("great", "refined", "perfect", "rare", "legendary", "epic", "flawless", "plus:")) or re.search(r"\+\s*\d+", info_l):
                        continue
                drop_list.append((uid, name))
        for uid, name in drop_list:
            if b.stop_event.is_set():
                break
            if craftgear.throw_away(b, uid, name):
                b.log(_("Dropped low-quality equipment: {name}", name=name))
        if keep_uids:
            b.travel(1021)
            went, _full = craftgear.store_pieces(b, keep_uids, storehouse="Ansible Space-Time Storehouse")
            if went:
                b.log(_("Stored {n} Perfect/Rare/Legendary piece(s) in Ansible Space-Time Storehouse", n=len(went)))

    def _do_deposit_lv15_giant_rock(self, node: Node, b: Bot, o: dict[str, Any]):
        """Travel to Giant Rock City (1041), unequip all Level 15 equipment, and deposit into Soul Storehouse."""
        from . import craftgear
        gear_path = os.path.join(paths.DATA, "merchant_gear.json")
        lv15_names: list[str] = []
        try:
            with open(gear_path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            rows = raw if isinstance(raw, list) else raw.get("items", raw.get("gear", []))
            for r in rows:
                if isinstance(r, dict) and r.get("level") == 15:
                    nm = str(r.get("name") or "").strip().lower()
                    if nm and nm not in lv15_names:
                        lv15_names.append(nm)
        except Exception:
            pass
        if not lv15_names:
            return

        def _is_lv15(item_name: str) -> bool:
            low = item_name.strip().lower()
            return any(re.search(r"\s+".join(re.escape(w) for w in base.split()), low) for base in lv15_names)

        try:
            res = b.a.json("mem equipment")
            eq = [r for r in res if jsonio.is_object(r)] if jsonio.is_array(res) else []
            uids: list[int] = []
            for r in eq:
                nm = str(r.get("name") or "").strip()
                uid = r.get("uid")
                if not nm or not isinstance(uid, int) or not _is_lv15(nm):
                    continue
                if int(r.get("equipped") or 0) != 0:
                    b.a.send(f"gearwear {uid} off")
                    b.sleep(0.15)
                uids.append(uid)
            if not uids:
                return
            b.travel(1041)
            went, _full = craftgear.store_pieces(b, uids, storehouse="Soul Storehouse")
            b.log(_("Stored {n} Level 15 equipment piece(s) in Giant Rock City Soul Storehouse", n=len(went)), speak=True)
        except Exception as e:
            b.close_dialogs()
            b.log(_("Giant Rock Level 15 storehouse deposit skipped: {err}", err=e))

    def _do_choose(self, node: Node, b: Bot, o: dict[str, Any]):
        if b.choose(o["pattern"]) is None:
            raise Stopped(_("no menu entry like \"{want}\"", want=o["pattern"]))

    def _do_walk(self, node: Node, b: Bot, o: dict[str, Any]):
        b.walk_to(o["cell"])

    def _do_key(self, node: Node, b: Bot, o: dict[str, Any]):
        b.key(o["key"], o["ms"])

    def _do_hold(self, node: Node, b: Bot, o: dict[str, Any]):
        b.hold(o["key"])
        try:
            b.sleep(o["secs"])
        finally:
            b.let_go(o["key"])

    def _do_wait(self, node: Node, b: Bot, o: dict[str, Any]):
        b.sleep(o["secs"])

    def _do_say(self, node: Node, b: Bot, o: dict[str, Any]):
        b.log(self._text(node, o), speak=True)

    def _text(self, node: Node, o: dict[str, Any]) -> str:
        """say's and chat's text, its {values} worked out now."""
        return "".join(str(self.value(p, node.line)) if not isinstance(p, str) else p for p in o["parts"])

    def _do_chat(self, node: Node, b: Bot, o: dict[str, Any]):
        """A line on a chat channel. One the game won't take is said in the log and the script goes
        on: the game takes any line for the team or the gang - with none, it goes nowhere - so a
        character in no gang (its side) sends none there, and says so."""
        room = int(o["room"])
        name = _(chat.CHANNELS[room])
        text = " ".join(self._text(node, o).split())
        if not text:
            return
        if len(text) > CHAT_MOST:
            text = text[:CHAT_MOST]
            b.log(_("line {n}: the chat line is cut to {most} characters", n=node.line, most=CHAT_MOST))
        # A loop with no wait would send many lines a second (the game may mute a character for
        # that): one line a room every CHAT_GAP seconds at most - the next waits its turn.
        last: dict[int, float] = self.__dict__.setdefault("chat_sent_at", {})
        wait = last.get(room, -CHAT_GAP) + CHAT_GAP - clock_for(b).time()
        if wait > 0:
            b.sleep(wait)
        last[room] = clock_for(b).time()
        if room == CHAT_ROOMS["gang"] and bosses.gangless(b, b.snap()):
            b.log(_("line {n}: not sent to {room}: the character is in no gang", n=node.line, room=name))
            return
        try:
            answer = b.a.send("say %d %s" % (room, text))
        except (AgentError, OSError) as e:
            answer = str(e)
        if answer == "sent":
            b.log(_("{room}: {line}", room=name, line=text))
        else:
            b.log(_("line {n}: not sent to {room}: {why}", n=node.line, room=name, why=bosses.refused_why(answer)))

    def _do_use(self, node: Node, b: Bot, o: dict[str, Any]):
        """An item from the bag; `used` says whether it went."""
        ok = bool(b.use_item(o["item"]))
        self.vars["used"] = ok
        if not ok:
            b.log(_("line {n}: couldn't use {item} (not in the bag, or the game didn't take it)",
                    n=node.line, item=o["item"]))

    def _do_wait_until(self, node: Node, b: Bot, o: dict[str, Any]):
        """Wait until the condition holds, looking WAIT_UNTIL_LOOK seconds apart, at most secs;
        `wait_met` says whether it came true. Stop and Pause work all along."""
        end = clock_for(b).time() + o["secs"]
        while True:
            b.check()
            if self.value(node.expr, node.line):
                self.vars["wait_met"] = True
                return
            left = end - clock_for(b).time()
            if left <= 0:
                self.vars["wait_met"] = False
                return
            b.sleep(min(WAIT_UNTIL_LOOK, left))

    def _do_heal(self, node: Node, b: Bot, o: dict[str, Any]):
        key, name = b.potion("hp")
        b.drink("hp", name, key)

    def _do_hearthstone(self, node: Node, b: Bot, o: dict[str, Any]):
        b.go_home()

    def _do_manage_team(self, node: Node, b: Bot, o: dict[str, Any]):
        teamlead.manage(b)          # the team set up, then managed until the run is stopped

    def _do_end_at(self, node: Node, b: Bot, o: dict[str, Any]):
        b.end_place = o["end"]

    def _do_keep_drop(self, node: Node, b: Bot, o: dict[str, Any]):
        b.drop_keep = o["minutes"]        # this run's, ahead of the character's (drop_time_check)

    def _do_keep_level(self, node: Node, b: Bot, o: dict[str, Any]):
        b.level_keep = o["xp"]            # this run's, ahead of the character's (level_check)

    def _do_login(self, node: Node, b: Bot, o: dict[str, Any]):
        target = self._item_name(o.get("character"))
        if target:
            switch_fn = getattr(b, "switch_character", None)
            if switch_fn:
                switch_fn(target)
            else:
                b.log(_("login {name}", name=target))
            b.storehouse_is_full = False
            refused = getattr(b, "storehouse_refused", None)
            if isinstance(refused, set):
                refused.clear()

    def _do_switch_character(self, node: Node, b: Bot, o: dict[str, Any]):
        self._do_login(node, b, o)

    def _do_farm(self, node: Node, b: Bot, o: dict[str, Any]):
        until = o.get("until")
        mid = best_map(b) if o.get("map") == BEST_MAP else (o.get("map") or b.map_id())
        saved = self._arrive(node)
        done_minutes = float(saved.get("farm_minutes", 0.0)) if saved else 0.0
        done_kills = int(saved.get("farm_kills", 0)) if saved else 0
        minutes, kills = float(o.get("minutes", 0) or 0), int(o.get("kills", 0) or 0)
        if (minutes and done_minutes >= minutes) or (kills and done_kills >= kills):
            b.log(_("not farming {map}: the interrupted run had already done it", map=atlas.label(mid)))
            return
        if until is not None and self.value(until, node.line):
            # Already done: no trip to it. A plan's spot whose share of the drop time is used up
            # (a run restarted later in the day) goes straight on to the next spot.
            self.skipped_farms += 1
            b.log(_("not farming {map}: {cond} is already true", map=atlas.label(mid), cond=o.get("until_text", "")))
            if self.skipped_farms >= SKIPPED_MOST:
                raise Stopped(_("every farm of the script is already done - stopping"))
            return
        self.skipped_farms = 0
        if saved:
            b.log(_("carrying on with {map} where it was: {minutes} minutes and {kills} kills done",
                    map=atlas.label(mid), minutes=int(done_minutes), kills=done_kills))
        frame = self.trail[-1]
        frame.update(_farm_at=clock_for(b).time(), _farm_kills=b.kills, _farm_m0=done_minutes, _farm_k0=done_kills)
        until_fn = None
        if until is not None:
            until_fn = lambda: bool(self.value(until, node.line)) or self._gear_break_or_lv15_pending(b, check_lv15=("lv15_geared" in self.vars))
        elif "lv15_geared" in self.vars:
            until_fn = lambda: self._gear_break_or_lv15_pending(b, check_lv15=True)
        b.farm(mid, area=o.get("area"), minutes=minutes - done_minutes if minutes else 0,
               kills=kills - done_kills if kills else 0,
               only=o.get("only", ""), skip=o.get("skip", ""), patrol=o.get("patrol", "random"),
               avoid_elites=o.get("elites") == "avoid",
               until=until_fn,
               nogo=o.get("nogo") or (), points=o.get("points") or ())


def best_map(b: Bot) -> int:
    """`farm map=best`: the first of atlas.maps_for_level for the character's level as the sheet
    says now - an ordinary field before a dungeon or any other kind, the highest fitting monsters
    first. Stopped (said) when the level isn't known or no map fits it."""
    sheet = b.refresh_sheet() or {}
    level = sheet.get("level")
    if not isinstance(level, int) or level <= 0:
        raise Stopped(_("can't choose the best map: the character's level isn't known yet"), final=True)
    fits = atlas.maps_for_level(level)
    if not fits:
        raise Stopped(_("no farming map fits level {level}", level=level), final=True)
    mid, name = fits[0][0], fits[0][1]
    b.log(_("the best map for level {level}: {map}", level=level, map=name))
    return mid


class _Later:
    """A text or yes/no value only worked out if an expression reads it (boss, in_dungeon: each a
    read of the game); evaluate takes its value when the name is read."""

    def __init__(self, fn: Callable[[], Any]) -> None:
        self.fn = fn

    def get(self) -> Any:
        return self.fn()


class _Lazy:
    """A value only worked out if a condition actually uses it (monsters needs a full read)."""

    def __init__(self, fn: Callable[[], int]) -> None:
        self.fn = fn

    def get(self) -> int:
        return self.fn()

    def _v(self) -> int:
        return self.fn()

    def __lt__(self, o: float) -> bool: return self._v() < o
    def __le__(self, o: float) -> bool: return self._v() <= o
    def __gt__(self, o: float) -> bool: return self._v() > o
    def __ge__(self, o: float) -> bool: return self._v() >= o
    def __eq__(self, o: object) -> bool: return self._v() == o
    def __ne__(self, o: object) -> bool: return self._v() != o
    def __bool__(self) -> bool: return bool(self._v())
    def __int__(self) -> int: return int(self._v())
    def __str__(self) -> str: return str(self._v())
    def __add__(self, o: float) -> float: return self._v() + o
    def __radd__(self, o: float) -> float: return o + self._v()
    def __sub__(self, o: float) -> float: return self._v() - o
    def __rsub__(self, o: float) -> float: return o - self._v()
    # the rest of what SCRIPTING.md promises for numbers: * / // %, a minus sign, abs() and round()
    def __mul__(self, o: float) -> float: return self._v() * o
    def __rmul__(self, o: float) -> float: return o * self._v()
    def __truediv__(self, o: float) -> float: return self._v() / o
    def __rtruediv__(self, o: float) -> float: return o / self._v()
    def __floordiv__(self, o: float) -> float: return self._v() // o
    def __rfloordiv__(self, o: float) -> float: return o // self._v()
    def __mod__(self, o: float) -> float: return self._v() % o
    def __rmod__(self, o: float) -> float: return o % self._v()
    def __neg__(self) -> int: return -self._v()
    def __pos__(self) -> int: return +self._v()
    def __abs__(self) -> int: return abs(self._v())
    def __round__(self, ndigits: int | None = None) -> float: return round(self._v(), ndigits)
    def __float__(self) -> float: return float(self._v())
    def __index__(self) -> int: return self._v()


def check(text: str) -> str | None:
    """None if the script reads correctly, else the error message."""
    try:
        parse(text)
        return None
    except ScriptError as e:
        return str(e)


def _resolve_script_target(target: str | None, text: str) -> str | None:
    """Resolve a target character name from script variables or account email."""
    vars_map: dict[str, str] = {}
    for m in re.finditer(r'^\s*set\s+([A-Za-z0-9_]+)\s*=\s*(["\']?)(.*?)\2\s*(?:#.*)?$', text, re.MULTILINE):
        vars_map[m.group(1)] = m.group(3).strip()

    if target:
        target = target.strip()
        if target.startswith("{") and target.endswith("}"):
            vname = target[1:-1].strip()
            if vname in vars_map and vars_map[vname]:
                target = vars_map[vname]
        elif "{" in target and "}" in target:
            for k, v in vars_map.items():
                target = target.replace(f"{{{k}}}", v)

    if not target or (target.startswith("{") and target.endswith("}")):
        if vars_map.get("enhancer_char"):
            target = vars_map["enhancer_char"]

    is_known = False
    try:
        from .. import settings
        all_profs = settings.profiles()
        if target:
            is_known = any(target.casefold() in (
                c.casefold(),
                settings.profile_display(c).casefold(),
                settings.profile_name(c).casefold(),
            ) for c in all_profs)
            srv_val = vars_map.get("server") or vars_map.get("server_name")
            if not is_known and srv_val:
                srv_base = "S1" if srv_val.startswith("S1") else "S2"
                cand = f"{target} - {srv_base}"
                if any(cand.casefold() == settings.profile_display(c).casefold() for c in all_profs):
                    target = cand
                    is_known = True
    except Exception:
        is_known = False

    email_cand = ""
    if target and "@" in target and "." in target:
        email_cand = target
    elif vars_map.get("account_email"):
        email_cand = vars_map["account_email"]

    if email_cand and (not is_known or target == email_cand):
        try:
            from .. import settings
            known = [c for c, em in settings.automatic_login_profiles() if em.casefold() == email_cand.casefold()]
            if known:
                matched_for_email = [c for c in known if target and target.casefold() in (
                    c.casefold(),
                    settings.profile_display(c).casefold(),
                    settings.profile_name(c).casefold(),
                )]
                if matched_for_email:
                    target = settings.profile_display(matched_for_email[0])
                elif not target or target == email_cand:
                    target = settings.profile_display(known[0])
        except Exception:
            pass

    return target if target and not (target.startswith("{") and target.endswith("}")) else None


def login_target(text: str) -> str | None:
    """The optional character named by a script's login or switch_character line."""
    try:
        main, subs, _on_stop = parse(text)
    except Exception:
        import re
        m = re.search(r'^\s*(?:login|switch_character)\s+["\']?([^"\']+)["\']?', text, re.MULTILINE | re.IGNORECASE)
        raw_target = m.group(1).strip() if m else None
        return _resolve_script_target(raw_target, text)

    def find_target(nodes: list[Node]) -> str | None:
        for node in nodes:
            if node.kind in ("login", "switch_character") and "character" in node.opts:
                return node.opts["character"]
            if node.body:
                found = find_target(node.body)
                if found:
                    return found
            for _cond, branch_body in getattr(node, "branches", []):
                found = find_target(branch_body)
                if found:
                    return found
        return None

    target = find_target(main)
    if not target:
        for sub_nodes in subs.values():
            target = find_target(sub_nodes)
            if target:
                break
    return _resolve_script_target(target, text)
