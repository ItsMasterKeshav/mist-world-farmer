"""Tools, Events: automated seasonal and special events (Thanksgiving, etc.)."""
from __future__ import annotations

import copy
import os
import re
from typing import TYPE_CHECKING, Any, cast

from .. import atlas, jsonio, knowledge, settings
from ..clock import clock_for
from ..i18n import N_, _
from . import chores, dungeon
from .botparts.base import CONFIRM, Stopped

if TYPE_CHECKING:
    from .bot import Bot

EVENTS: tuple[str, ...] = ("thanksgiving", "christmas")

EVENT_NAMES: dict[str, str] = {
    "thanksgiving": N_("Thanksgiving"),
    "christmas": N_("Christmas"),
}

HUNT_MODES: tuple[str, ...] = ("exchange", "full")

HUNT_MODE_LABELS: dict[str, str] = {
    "exchange": N_("Until required exchange turkeys are collected (then quit via Action menu)"),
    "full": N_("Full event duration (until game auto-exits)"),
}

EXCHANGES: dict[str, dict[str, Any]] = {
    "arnebia": {"name": N_("Arnebia"), "pattern": r"Arnebia", "default_cost": 4},
    "gem_shards": {"name": N_("Gem Shards"), "pattern": r"Gem Shards", "default_cost": 4},
    "res_crystals": {"name": N_("Resurrection Crystals"), "pattern": r"Resurrection Crystals", "default_cost": 4},
    "butterflies": {"name": N_("Memory Butterflies"), "pattern": r"Memory Butterflies", "default_cost": 4},
    "plat_stones": {"name": N_("Platinum Teleportation Stones"), "pattern": r"Platinum Teleportation", "default_cost": 4},
    "black_gold_stones": {"name": N_("Black Gold Teleportation Stones"), "pattern": r"Black Gold Teleportation", "default_cost": 4},
    "skill_pills": {"name": N_("Skill Proficiency Pills (large)"), "pattern": r"Skill Proficiency", "default_cost": 2},
    "large_red": {"name": N_("Large Red Potions"), "pattern": r"Large Red Potions", "default_cost": 2},
    "large_blue": {"name": N_("Large Blue Potions"), "pattern": r"Large Blue Potions", "default_cost": 2},
    "hearthstones": {"name": N_("Hearthstones"), "pattern": r"Hearthstones?", "default_cost": 2},
    "toolboxes": {"name": N_("Toolboxes (Small/Large/Alloy)"), "pattern": r"Toolbox", "default_cost": 2},
    "pliers": {"name": N_("Pliers (Small/Large/Alloy)"), "pattern": r"Pliers", "default_cost": 1},
    "pet_rice": {"name": N_("Pet Rice Balls"), "pattern": r"Pet Rice", "default_cost": 1},
}

DEFAULT_EXCHANGE: dict[str, dict[str, Any]] = {
    "arnebia": {"enabled": True, "cost": 4},
    "gem_shards": {"enabled": True, "cost": 4},
    "res_crystals": {"enabled": True, "cost": 4},
    "butterflies": {"enabled": True, "cost": 4},
    "plat_stones": {"enabled": False, "cost": 4},
    "black_gold_stones": {"enabled": False, "cost": 4},
    "skill_pills": {"enabled": False, "cost": 2},
    "large_red": {"enabled": False, "cost": 2},
    "large_blue": {"enabled": False, "cost": 2},
    "hearthstones": {"enabled": False, "cost": 2},
    "toolboxes": {"enabled": False, "cost": 2},
    "pliers": {"enabled": False, "cost": 1},
    "pet_rice": {"enabled": False, "cost": 1},
}

NO_PET = dungeon.NO_PET
DONE_KEY = "_event thanksgiving"

DEFAULTS: dict[str, Any] = {
    "event": "thanksgiving",
    "enabled": True,
    "entries": 1,
    "hunt_mode": "exchange",
    "skip_big_mobs": True,
    "max_mob_hp": 40000,
    "pet": "",
    "supplies": copy.deepcopy(dungeon.DEFAULTS["supplies"]),
    "source": "both",
    "when_short": "stop",
    "auto_exchange": True,
    "exchange": DEFAULT_EXCHANGE,
    "after_exchange": {},
}


def label(event_key: str) -> str:
    return _(EVENT_NAMES.get(event_key, event_key))


def item_name(ex_key: str) -> str:
    item = EXCHANGES.get(ex_key)
    return _(item["name"]) if item else ex_key


def required_turkeys(cfg: dict[str, Any]) -> int:
    """Calculate total turkeys needed to redeem all enabled exchange items (2 rounds each)."""
    ex_cfg: dict[str, dict[str, Any]] = cfg.get("exchange", {})
    total = 0
    for key, info in EXCHANGES.items():
        item_cfg = ex_cfg.get(key, {})
        if item_cfg.get("enabled", False):
            cost = int(item_cfg.get("cost", info["default_cost"]))
            total += cost * 2
    return total


def turkey_count(b: Bot) -> int:
    """Total turkey items in bag."""
    from . import town

    return sum(count for name, count in town.counts(b).items() if "turkey" in name)


def _exchange_path() -> str:
    from .. import paths
    return os.path.join(paths.APP, "events_exchange.json")


def load_global_exchange() -> dict[str, dict[str, Any]]:
    from .. import jsonio
    try:
        with open(_exchange_path(), "rb") as f:
            raw = jsonio.load(f)
    except Exception:
        return {}
    return raw if isinstance(raw, dict) else {}


def save_global_exchange(exchange: dict[str, Any]) -> None:
    from .. import jsonio, paths
    os.makedirs(paths.APP, exist_ok=True)
    jsonio.save(_exchange_path(), exchange)


def _after_path() -> str:
    from .. import paths
    return os.path.join(paths.APP, "events_after.json")


def load_global_after() -> dict[str, str]:
    from .. import jsonio
    try:
        with open(_after_path(), "rb") as f:
            raw = jsonio.load(f)
    except Exception:
        raw = {}
    out: dict[str, str] = {}
    if isinstance(raw, dict):
        for k, v in raw.items():
            if k in EXCHANGES and str(v) in ("keep", "store", "bag_rules", "sell"):
                out[k] = str(v)
    return out


def save_global_after(after: dict[str, str]) -> None:
    from .. import jsonio, paths
    os.makedirs(paths.APP, exist_ok=True)
    jsonio.save(_after_path(), after)


def config(p: dict[str, Any]) -> dict[str, Any]:
    mine: dict[str, Any] = p.get("events") or {}
    c = {**copy.deepcopy(DEFAULTS), **mine}
    if c.get("event") not in EVENTS:
        c["event"] = "thanksgiving"
    c["entries"] = max(1, int(mine.get("entries", 1)))
    c["hunt_mode"] = str(mine.get("hunt_mode", "exchange"))
    if c["hunt_mode"] not in HUNT_MODES:
        c["hunt_mode"] = "exchange"
    c["skip_big_mobs"] = bool(mine.get("skip_big_mobs", True))
    c["max_mob_hp"] = max(1000, int(mine.get("max_mob_hp", 40000)))
    c["pet"] = str(mine.get("pet") or "")
    supplies: dict[str, dict[str, Any]] = {k: dict(v) for k, v in DEFAULTS["supplies"].items()}
    chosen_sup: dict[str, Any] = c.get("supplies") or {}
    for k, v in chosen_sup.items():
        if k in supplies and jsonio.is_object(v):
            supplies[k].update(v)
    c["supplies"] = supplies
    if c.get("source") not in dungeon.SOURCES:
        c["source"] = "both"
    if c.get("when_short") not in ("stop", "go"):
        c["when_short"] = "stop"

    # Merge exchange config safely supporting both old boolean and new {enabled, cost} dict formats
    ex: dict[str, dict[str, Any]] = copy.deepcopy(DEFAULT_EXCHANGE)
    global_ex = load_global_exchange()
    own_ex: dict[str, Any] = global_ex if global_ex else (c.get("exchange") or {})
    for k in EXCHANGES:
        if k in own_ex:
            v = own_ex[k]
            default_cost = int(EXCHANGES[k]["default_cost"])
            if isinstance(v, bool):
                ex[k] = {"enabled": v, "cost": default_cost}
            elif isinstance(v, dict):
                v_dict = cast(dict[str, Any], v)
                en = bool(v_dict.get("enabled", False))
                cost_raw = v_dict.get("cost", default_cost)
                co = int(cost_raw) if isinstance(cost_raw, (int, float)) else default_cost
                ex[k] = {"enabled": en, "cost": max(1, co)}
    c["exchange"] = ex
    global_after = load_global_after()
    raw_after = mine.get("after_exchange") if isinstance(mine, dict) else None
    after: dict[str, str] = dict(global_after)
    if not after and isinstance(raw_after, dict):
        for k, v in raw_after.items():
            if k in EXCHANGES and str(v) in ("keep", "store", "bag_rules", "sell"):
                after[k] = str(v)
    c["after_exchange"] = after
    return c


def save(character: str, cfg: dict[str, Any]) -> None:
    p = settings.load_profile(character)
    p["events"] = dict(cfg)
    settings.save_profile(character, p)


KNOWN_ENVOYS: dict[int, tuple[str, tuple[float, float]]] = {
    1021: ("activity envoy", (75.0, 281.0)),     # Mario Basin
    1041: ("activity envoys", (201.0, 200.0)),   # Central Plains
    1061: ("activity envoys", (67.0, 131.0)),    # Fertile Wilds
    1081: ("activity envoys", (338.0, 160.0)),   # Tuneful Wetland
    1141: ("activity envoys", (84.0, 83.0)),     # Hilly Terrain
    1181: ("activity envoy", (225.0, 225.0)),    # Black Wasteland
}


def find_envoy_in_sight(b: Bot) -> dict[str, Any] | None:
    """Return the Activity Envoy NPC currently in sight, matching singular or plural names."""
    snap = b.snap()
    for e in snap.get("entities", []):
        name = (e.get("name") or "").strip().lower()
        if name in ("activity envoy", "activity envoys"):
            return e
    return None


def _envoy_on_map(mid: int) -> tuple[str, tuple[float, float]] | None:
    if mid in KNOWN_ENVOYS:
        return KNOWN_ENVOYS[mid]
    for n in knowledge.data().get("npcs", []):
        name = (n.get("name") or "").strip()
        if n.get("map") == mid and name.lower() in ("activity envoy", "activity envoys"):
            return name, (float(n["x"]), float(n["y"]))
    return None


def talk_to_envoy(b: Bot) -> bool:
    """Talk to Activity Envoy on the current map if present, else travel to Mario Basin."""
    b.close_dialogs()
    seen = find_envoy_in_sight(b)
    if seen is not None:
        return b.talk(str(seen["name"]), at=(float(seen["x"]), float(seen["y"])))

    mid = b.map_id()
    spot = _envoy_on_map(mid)
    if spot is not None:
        return b.talk(spot[0], at=spot[1])

    # If currently in a city (e.g. Giant Rock), check if an envoy is in town before flying away
    if any(c.get("map") == mid for c in knowledge.cities()):
        for candidate in ("activity envoy", "activity envoys"):
            if b.talk(candidate):
                return True

    b.log(_("traveling to Activity Envoy in Mario Basin..."), speak=True)
    b.travel(1021, (75, 283))
    b.settled_map()
    if b.map_id() != 1021:
        b.log(_("couldn't travel to Activity Envoy in Mario Basin"))
        return False
    return b.talk("activity envoy", at=(75.0, 281.0))


def _can_redeem(d: dict[str, Any], pat: str) -> bool:
    """True if the dialog menu has an available (not sold out / 2/2 times) exchange option."""
    if not d.get("open"):
        return False
    rows: list[list[dict[str, Any]]] = d.get("top", {}).get("rows", [])
    for row in rows:
        for col in row:
            for opt in col.get("options", []):
                if re.search(pat, opt, re.I):
                    low = str(opt).lower()
                    return "sold out" not in low and "2/2 times" not in low
    return False


def _dialog_options(d: dict[str, Any]) -> list[str]:
    if not d.get("open"):
        return []
    rows: list[list[dict[str, Any]]] = d.get("top", {}).get("rows", [])
    return [str(opt) for row in rows for col in row for opt in col.get("options", [])]


def _is_redeem_submenu(d: dict[str, Any]) -> bool:
    opts = _dialog_options(d)
    return any(
        "today's exchanges" in opt.lower()
        or "please select the gift" in opt.lower()
        or "sold out" in opt.lower()
        for opt in opts
    )


def _wait_redeem_submenu(b: Bot, timeout: float = 4.0) -> bool:
    end = clock_for(b).time() + timeout
    while clock_for(b).time() < end:
        if _is_redeem_submenu(b.dialog()):
            return True
        b.sleep(0.15)
    return _is_redeem_submenu(b.dialog())


def _open_redeem_menu(b: Bot) -> bool:
    """Ensure the Redeem Thanksgiving Gifts submenu is open and loaded."""
    d = b.dialog()
    if _is_redeem_submenu(d):
        return True
    if any("redeem thanksgiving gifts" in opt.lower() for opt in _dialog_options(d)):
        if b.choose(r"Redeem Thanksgiving Gifts") is not None and _wait_redeem_submenu(b):
            return True

    if not talk_to_envoy(b):
        b.log(_("couldn't talk to Activity Envoy"))
        return False
    b.wait_dialog(3.0)
    if b.choose(r"Redeem Thanksgiving Gifts") is None:
        b.close_dialogs()
        b.log(_("couldn't open Redeem Thanksgiving Gifts menu"))
        return False
    if not _wait_redeem_submenu(b):
        b.close_dialogs()
        b.log(_("couldn't open Redeem Thanksgiving Gifts menu"))
        return False
    return True


def _wait_turkey_deducted(b: Bot, before: int, timeout: float = 2.5) -> bool:
    """Wait until the server deducts turkeys from the bag after an exchange click."""
    end = clock_for(b).time() + timeout
    while clock_for(b).time() < end:
        if turkey_count(b) < before:
            return True
        b.sleep(0.2)
    return turkey_count(b) < before


def redeem_thanksgiving(b: Bot, cfg: dict[str, Any], check_only: bool = False) -> tuple[int, list[str]]:
    """Talk to Activity Envoy and redeem selected gifts using turkeys in bag."""
    turkeys = turkey_count(b)
    if turkeys <= 0:
        b.log(_("no turkey in bag to redeem"))
        return 0, []

    ex_cfg: dict[str, dict[str, Any]] = cfg.get("exchange", {})
    wanted_keys = [k for k in EXCHANGES if ex_cfg.get(k, {}).get("enabled", False)]
    if not wanted_keys:
        b.log(_("no items selected for Thanksgiving exchange"))
        return 0, []

    if check_only:
        b.log(_("have {n} turkeys; would exchange selected gifts with Activity Envoy", n=turkeys))
        return 0, []

    redeemed: list[str] = []
    total_spent = 0

    for key in wanted_keys:
        info = EXCHANGES[key]
        item_cfg = ex_cfg.get(key, {})
        cost = int(item_cfg.get("cost", info["default_cost"]))
        pat = str(info["pattern"])

        for _round in range(2):
            cur_turkeys = turkey_count(b)
            if cur_turkeys < cost:
                break
            if not _open_redeem_menu(b):
                b.close_dialogs()
                return total_spent, redeemed
            if not _can_redeem(b.dialog(), pat):
                break
            if b.choose(pat) is not None:
                _wait_turkey_deducted(b, cur_turkeys)
                b.close_dialogs()
                b.sleep(0.3)
                redeemed.append(key)
                total_spent += cost
                b.log(_("exchanged {name} for {cost} turkeys", name=item_name(key), cost=cost))
            else:
                break

    b.close_dialogs()
    return total_spent, redeemed


HUNTING_MAPS: tuple[int, ...] = (3401, 3402, 3404, 5302, 5303)


def done_today(name: str | None) -> bool:
    """True if Thanksgiving Hunt (2/2) is already marked done for this game day."""
    return DONE_KEY in chores.done_today(name)


def mark_done_today(b: Bot, reason: str = "2/2 completed") -> None:
    """Record that Thanksgiving Hunt's 2/2 daily entries are finished for today."""
    chores.mark(chores.who(b), DONE_KEY, reason)


def _hunt_option_text(d: dict[str, Any]) -> str | None:
    if not d.get("open"):
        return None
    rows: list[list[dict[str, Any]]] = d.get("top", {}).get("rows", [])
    for row in rows:
        for col in row:
            for opt in col.get("options", []):
                if re.search(r"Thanksgiving Hunt|click to join", opt, re.I):
                    return str(opt)
    return None


def can_join_hunt(d: dict[str, Any]) -> bool:
    """True if Activity Envoy has an available Thanksgiving Hunt entry (not 2/2 times)."""
    opt = _hunt_option_text(d)
    return opt is not None and "2/2" not in opt


def is_in_hunting_map(b: Bot) -> bool:
    """True if character is currently on any Thanksgiving hunting map."""
    mid = b.map_id()
    if mid in HUNTING_MAPS:
        return True
    try:
        name = atlas.name(mid).lower()
        return "hunting" in name or "turkey" in name
    except Exception:
        return False


def enter_thanksgiving_hunt(b: Bot) -> bool:
    """Talk to Activity Envoy (on current map or in Mario Basin) and enter Thanksgiving Hunt."""
    if not talk_to_envoy(b):
        b.log(_("couldn't talk to Activity Envoy"))
        return False

    b.wait_dialog(3.0)
    d = b.dialog()
    opt = _hunt_option_text(d)
    if opt is None:
        b.close_dialogs()
        b.log(_("Thanksgiving Hunt is not available in Activity Envoy's menu"))
        return False
    if "2/2" in opt:
        b.close_dialogs()
        mark_done_today(b, "2/2 completed")
        b.log(_("Thanksgiving Hunt daily entries already used up (2/2)"), speak=True)
        return False
    is_second_entry = "1/2" in opt

    if b.choose(r"Thanksgiving Hunt|click to join") is None:
        b.close_dialogs()
        b.log(_("couldn't choose Thanksgiving Hunt from dialog"))
        return False

    end_time = b.clock.time() + 10.0
    tried_enter = False
    while b.clock.time() < end_time:
        if is_in_hunting_map(b):
            b.settled_map()
            if is_second_entry:
                mark_done_today(b, "2/2 completed")
            return True
        d2 = b.dialog()
        if d2.get("open"):
            top = d2.get("top")
            if can_join_hunt(d2) and not tried_enter:
                tried_enter = True
                b.key(b.p.get("enter_key", "enter"))
            elif top and b.find_entry(top, CONFIRM) is not None:
                b.choose(CONFIRM)
            elif top and b.find_entry(top, r"(?i)^\s*(enter|join|start)\b") is not None:
                b.choose(r"(?i)^\s*(enter|join|start)\b")
        b.sleep(0.25)

    b.close_dialogs()
    return False


def _apply_pet_choice(b: Bot, cfg: dict[str, Any]) -> list[str] | None:
    was = getattr(b, "pets_for_run", None)
    pet_cfg = str(cfg.get("pet") or "")
    b.pets_for_run = [] if pet_cfg == NO_PET else ([pet_cfg] if pet_cfg else None)
    return was


def hunt_one_entry(b: Bot, cfg: dict[str, Any], cur: int, total: int) -> bool:
    """Execute one Thanksgiving Hunt run until required turkeys collected or auto-exit."""
    was_pets = _apply_pet_choice(b, cfg)
    was_max_hp = getattr(b, "max_mob_hp", None)
    was_no_xp_card = getattr(b, "no_xp_card", False)
    b.no_xp_card = True
    try:
        if not is_in_hunting_map(b):
            dungeon.pet_ready(b)
            if not enter_thanksgiving_hunt(b):
                return False

        mid = b.map_id()
        hunt_mode = cfg.get("hunt_mode", "exchange")
        target_turkeys = required_turkeys(cfg) if hunt_mode == "exchange" else 0

        if hunt_mode == "exchange" and target_turkeys > 0:
            b.log(_("in Thanksgiving Hunt map {mid} ({cur} of {total}): hunting until {target} turkeys collected...",
                    mid=mid, cur=cur, total=total, target=target_turkeys), speak=True)
        else:
            b.log(_("in Thanksgiving Hunt map {mid} ({cur} of {total}): hunting until auto-exit...",
                    mid=mid, cur=cur, total=total), speak=True)

        def out() -> bool:
            if not is_in_hunting_map(b):
                return True
            if hunt_mode == "exchange" and target_turkeys > 0:
                if turkey_count(b) >= target_turkeys:
                    return True
            return False

        if cfg.get("skip_big_mobs", True):
            b.max_mob_hp = int(cfg.get("max_mob_hp", 40000))
        b.farm(mid, patrol="random", until=out, instance=True)

        # If still inside the hunting map because turkey target was reached, quit via Action menu
        if is_in_hunting_map(b):
            if hunt_mode == "exchange" and target_turkeys > 0 and turkey_count(b) >= target_turkeys:
                b.log(_("collected {n} turkeys (reached target {target}); quitting event via Action menu...",
                        n=turkey_count(b), target=target_turkeys), speak=True)
                b.leave_instance()

        b.settled_map()
        b.log(_("completed Thanksgiving Hunt entry {cur} of {total}",
                cur=cur, total=total), speak=True)
        b.sleep(2.0)
        return True
    finally:
        b.no_xp_card = was_no_xp_card
        b.max_mob_hp = was_max_hp
        b.pets_for_run = was_pets


def _check_supplies(b: Bot, cfg: dict[str, Any], check_only: bool) -> None:
    was_pets = _apply_pet_choice(b, cfg)
    try:
        dungeon.get_supplies(b, cfg, check_only)
    finally:
        b.pets_for_run = was_pets


def run_thanksgiving(b: Bot, cfg: dict[str, Any], check_only: bool = False) -> tuple[str, bool]:
    """Run Thanksgiving event for configured number of entries, then auto-redeem gifts."""
    if not is_in_hunting_map(b) and done_today(chores.who(b)):
        b.log(_("Thanksgiving Hunt is already done (2/2) for today - proceeding to exchange"), speak=True)
        if cfg.get("auto_exchange", True):
            redeem_thanksgiving(b, cfg, check_only=check_only)
        apply_after_exchange(b, cfg, check_only=check_only)
        return _("Thanksgiving Hunt already done today (2/2)"), True

    total_entries = max(1, int(cfg.get("entries", 1)))
    hunt_mode = cfg.get("hunt_mode", "exchange")
    target_turkeys = required_turkeys(cfg) if hunt_mode == "exchange" else 0
    cur_turkeys = turkey_count(b)

    if check_only:
        _check_supplies(b, cfg, check_only=True)
        if hunt_mode == "exchange" and target_turkeys > 0:
            b.log(_("have {n} turkeys (target {target} for exchange); would run Thanksgiving Hunt up to {entries} time(s)",
                    n=cur_turkeys, target=target_turkeys, entries=total_entries))
        else:
            b.log(_("have {n} turkeys; would run Thanksgiving Hunt {entries} time(s) (full duration)",
                    n=cur_turkeys, entries=total_entries))
        if cfg.get("auto_exchange", True):
            redeem_thanksgiving(b, cfg, check_only=True)
        return _("would run Thanksgiving Hunt {n} time(s)", n=total_entries), True

    # If already have enough turkeys for exchange before starting
    if hunt_mode == "exchange" and target_turkeys > 0 and cur_turkeys >= target_turkeys:
        b.log(_("already have {n} turkeys (target {target}); skipping hunt and proceeding to exchange",
                n=cur_turkeys, target=target_turkeys), speak=True)
        if cfg.get("auto_exchange", True):
            redeem_thanksgiving(b, cfg, check_only=False)
        return _("Thanksgiving event finished (already had required turkeys)"), True

    completed = 0
    for entry_idx in range(total_entries):
        if done_today(chores.who(b)) and not is_in_hunting_map(b):
            b.log(_("Thanksgiving Hunt daily entries (2/2) finished - proceeding to exchange"), speak=True)
            break
        if not is_in_hunting_map(b):
            _check_supplies(b, cfg, check_only=False)
        b.log(_("starting Thanksgiving Hunt entry {cur} of {total}",
                cur=entry_idx + 1, total=total_entries), speak=True)
        if not hunt_one_entry(b, cfg, entry_idx + 1, total_entries):
            b.log(_("could not enter Thanksgiving Hunt (limit reached or entrance failed)"))
            break
        completed += 1

        # If target reached after this entry, no need to do further runs
        if hunt_mode == "exchange" and target_turkeys > 0 and turkey_count(b) >= target_turkeys:
            b.log(_("all required turkeys ({n}/{target}) collected; skipping remaining entries",
                    n=turkey_count(b), target=target_turkeys), speak=True)
            break

    if cfg.get("auto_exchange", True):
        b.log(_("auto-redeeming Thanksgiving gifts at Activity Envoy..."))
        redeem_thanksgiving(b, cfg, check_only=False)

    apply_after_exchange(b, cfg, check_only=False)

    return _("Thanksgiving event finished ({n} entries)", n=completed), True


def apply_after_exchange(b: Bot, cfg: dict[str, Any], check_only: bool = False) -> None:
    """Sell/store redeemed shards via Bag rules and store other chosen items in storehouse."""
    if check_only:
        return
    ex_cfg: dict[str, dict[str, Any]] = cfg.get("exchange") or {}
    after_cfg: dict[str, str] = cfg.get("after_exchange") or {}
    shards_enabled = (
        ex_cfg.get("gem_shards", {}).get("enabled", False)
        and after_cfg.get("gem_shards") in ("bag_rules", "sell", "store")
    )
    to_store = [k for k in EXCHANGES if k not in ("arnebia", "gem_shards")
                and ex_cfg.get(k, {}).get("enabled", False) and after_cfg.get(k) == "store"]
    if not shards_enabled and not to_store:
        return

    from . import town

    if shards_enabled:
        try:
            b.log(_("selling shards per Character -> Bag and supplies rules..."), speak=True)
            town.sell_shards_now(b)
        except Stopped as e:
            b.log(_("could not sell shards: {why}", why=e))
        try:
            b.log(_("storing items/shards per Character -> Bag and supplies rules..."), speak=True)
            town.store_items(b)
        except Stopped as e:
            b.log(_("could not store shards: {why}", why=e))

    if to_store:
        counts = town.counts(b)
        for key in to_store:
            pat = str(EXCHANGES[key]["pattern"])
            matched = [n for n, cnt in counts.items() if cnt > 0 and re.search(pat, n, re.IGNORECASE)]
            for item_name in matched:
                try:
                    b.log(_("storing {item} in storehouse...", item=item_name))
                    town.deposit(b, item_name)
                except Stopped as e:
                    b.log(_("could not store {item}: {why}", item=item_name, why=e))


def _parse_tree_exchanges(top: dict[str, Any] | None) -> tuple[int, int, list[dict[str, Any]], tuple[int, int] | None, bool]:
    """Parse Christmas tree dialog rows into (need_baubles, need_threads, rewards, blessing_progress, has_checkin)."""
    need_baubles = 0
    need_threads = 0
    rewards: list[dict[str, Any]] = []
    bless_prog: tuple[int, int] | None = None
    has_checkin = False
    if not isinstance(top, dict):
        return 0, 0, [], None, False

    ex_rx = re.compile(
        r"(?i)requires\s+(\d+)\s+(Christmas\s+bauble|Thread)\b.*?today's\s+exchanges:\s*(\d+)\s*/\s*(\d+)\s*times"
    )
    bless_rx = re.compile(r"(?i)\bblessing\b.*?\bblessed\s+(\d+)\s*/\s*(\d+)\s*times")
    checkin_rx = re.compile(r"(?i)christmas\s+check-?in|bound\s+diamonds")

    for r_idx, row in enumerate(top.get("rows") or []):
        if not isinstance(row, list):
            continue
        for c_idx, entry in enumerate(row):
            if not isinstance(entry, dict):
                continue
            opts = entry.get("options") or []
            txt = " ".join(str(x) for x in opts if x).strip()
            if not txt:
                continue
            if checkin_rx.search(txt):
                has_checkin = True
            m_b = bless_rx.search(txt)
            if m_b:
                bless_prog = (int(m_b.group(1)), int(m_b.group(2)))
            m_e = ex_rx.search(txt)
            if m_e:
                cost = int(m_e.group(1))
                mat = "christmas bauble" if "bauble" in m_e.group(2).lower() else "thread"
                done = int(m_e.group(3))
                limit = int(m_e.group(4))
                rem = max(0, limit - done)
                if rem > 0:
                    if mat == "christmas bauble":
                        need_baubles += cost * rem
                    else:
                        need_threads += cost * rem
                rewards.append({
                    "row": r_idx,
                    "col": c_idx,
                    "text": txt,
                    "cost": cost,
                    "mat": mat,
                    "done": done,
                    "limit": limit,
                    "rem": rem,
                })
    return need_baubles, need_threads, rewards, bless_prog, has_checkin


def _cooldown_seconds_from_said(lines: list[str]) -> int | None:
    """Extract remaining cooldown seconds from game messages if blessing/wish is on cooldown."""
    for line in lines:
        low = line.lower()
        if not any(k in low for k in ("cooldown", "wait", "again", "later", "minute", "second", "hour")):
            continue
        total = 0
        m_h = re.search(r"(\d+)\s*h(?:ours?|r)?\b", low)
        m_m = re.search(r"(\d+)\s*m(?:in(?:utes?)?)?\b", low)
        m_s = re.search(r"(\d+)\s*s(?:ec(?:onds?)?)?\b", low)
        if m_h:
            total += int(m_h.group(1)) * 3600
        if m_m:
            total += int(m_m.group(1)) * 60
        if m_s:
            total += int(m_s.group(1))
        if total > 0:
            return total
        if "cooldown" in low or "wait" in low:
            return 300
    return None


def _enter_christmas_map(b: Bot) -> bool:
    """Enter the Christmas event map (4719) via Activity Envoy on 1041 or 1021."""
    if b.map_id() == 4719:
        return True
    b.close_dialogs()
    if b.map_id() != 1041:
        b.travel(1041)
        b.settled_map()
    if b.map_id() == 1041:
        b.talk("activity envoy", at=(201.0, 200.0))
    else:
        talk_to_envoy(b)
    d = b.dialog()
    if d.get("open") and d.get("top") and b.find_entry(d["top"], r"(?i)go\s+to\s+event\s+map") is not None:
        b.choose(r"(?i)go\s+to\s+event\s+map")
        for _ in range(15):
            if b.stop_event.is_set() or b.map_id() == 4719:
                break
            b.sleep(0.3)
    b.close_dialogs()
    return b.map_id() == 4719


def _talk_christmas_tree(b: Bot) -> dict[str, Any] | None:
    """Walk to nearest Christmas tree in 4719 and return its open dialog top."""
    b.close_dialogs()
    try:
        snap = b.a.json("mem state")
        ents = snap.get("entities") or []
        trees = [e for e in ents if e.get("kind") != "player" and "christmas tree" in str(e.get("name") or "").lower()]
        if trees:
            t0 = trees[0]
            if b.talk(str(t0["name"]), at=(float(t0["x"]), float(t0["y"]))):
                d = b.dialog()
                if d.get("open") and d.get("top"):
                    return d["top"]
    except Exception:
        pass
    for tx, ty in ((194.0, 214.0), (144.0, 164.0)):
        if b.stop_event.is_set():
            return None
        if b.talk("Christmas tree", at=(tx, ty)):
            d = b.dialog()
            if d.get("open") and d.get("top"):
                return d["top"]
    return None


def _selected_exchange_patterns(cfg: dict[str, Any] | None) -> list[str]:
    """Return regex patterns for enabled Exchange items in cfg, or [] if all rewards should be claimed."""
    ex_cfg: dict[str, dict[str, Any]] = (cfg or {}).get("exchange") or {}
    pats = [
        str(EXCHANGES[k]["pattern"])
        for k, row in ex_cfg.items()
        if k in EXCHANGES and isinstance(row, dict) and row.get("enabled")
    ]
    return pats


def run_christmas(b: Bot, cfg: dict[str, Any] | None = None) -> tuple[str, bool]:
    """Run the Christmas Event in Land of Ice and Snow (4719): Check-in, Blessing (6/day hourly), Santa, Gather & Exchange."""
    from . import menus, town
    from .chores import said_mark, said_since

    cfg = cfg or config(b.p)
    wanted_pats = _selected_exchange_patterns(cfg)

    def _wanted_reward(txt: str) -> bool:
        if not wanted_pats:
            return True
        return any(re.search(pat, txt, re.IGNORECASE) for pat in wanted_pats)

    def _calc_needed(rewards: list[dict[str, Any]]) -> tuple[int, int]:
        nb, nt = 0, 0
        for rw in rewards:
            if rw["rem"] <= 0 or not _wanted_reward(rw["text"]):
                continue
            if rw["mat"] == "christmas bauble":
                nb += rw["cost"] * rw["rem"]
            else:
                nt += rw["cost"] * rw["rem"]
        return nb, nt

    sweep_pts = (
        (157.0, 180.0), (131.0, 115.0), (167.0, 118.0),
        (122.0, 113.0), (119.0, 207.0), (136.0, 233.0),
        (247.0, 245.0), (298.0, 216.0),
    )
    checkin_done = False
    next_bless_at = 0.0

    while not b.stop_event.is_set():
        if not _enter_christmas_map(b):
            return _("couldn't enter Christmas event map (4719)"), False

        top = _talk_christmas_tree(b)
        if not top:
            return _("couldn't talk to Christmas tree in event map"), False

        _nb_all, _nt_all, rewards, bless_prog, has_checkin = _parse_tree_exchanges(top)
        need_baubles, need_threads = _calc_needed(rewards)
        b.log(_("Christmas Tree: need {baubles} bauble(s), {threads} Thread(s) for remaining rewards; blessing {prog}",
                baubles=need_baubles, threads=need_threads,
                prog=f"{bless_prog[0]}/{bless_prog[1]}" if bless_prog else "?"))

        # 1. Daily Bound Diamonds Check-in
        if has_checkin and not checkin_done:
            if b.find_entry(top, r"(?i)christmas\s+check-?in|bound\s+diamonds") is not None:
                b.choose(r"(?i)christmas\s+check-?in|bound\s+diamonds")
                b.sleep(0.3)
                cd = b.dialog()
                if cd.get("open") and cd.get("top") and b.find_entry(cd["top"], town.CONFIRM) is not None:
                    b.choose(town.CONFIRM)
                    b.sleep(0.3)
                checkin_done = True
                b.log(_("Checked Christmas Check-in for Bound Diamonds"), speak=True)
                top = _talk_christmas_tree(b) or top

        # 2. Hourly Blessing (up to 6/day)
        now = b.clock.time()
        if bless_prog and bless_prog[0] < bless_prog[1] and now >= next_bless_at:
            if b.find_entry(top, r"(?i)\bblessing\b") is not None:
                mark = said_mark(b)
                b.choose(r"(?i)\bblessing\b")
                b.sleep(0.35)
                cd = b.dialog()
                if cd.get("open") and cd.get("top") and b.find_entry(cd["top"], town.CONFIRM) is not None:
                    b.choose(town.CONFIRM)
                    b.sleep(0.35)
                lines = said_since(b, mark)
                cd_sec = _cooldown_seconds_from_said(lines)
                if cd_sec is not None:
                    next_bless_at = b.clock.time() + cd_sec + 5
                    b.log(_("Christmas Tree blessing on cooldown ({mins} min left)", mins=max(1, cd_sec // 60)))
                else:
                    next_bless_at = b.clock.time() + 3605
                    b.log(_("Made a Blessing at Christmas Tree ({n}/{lim})", n=bless_prog[0] + 1, lim=bless_prog[1]), speak=True)
                top = _talk_christmas_tree(b) or top

        # 3. Exchange any affordable rewards first
        def _claim_rewards() -> None:
            for _step in range(30):
                if b.stop_event.is_set():
                    break
                cur_top = _talk_christmas_tree(b)
                if not cur_top:
                    break
                _nb, _nt, cur_rewards, _bp, _hc = _parse_tree_exchanges(cur_top)
                counts = town.counts(b)
                have_b = counts.get("christmas bauble", 0)
                have_t = counts.get("thread", 0)
                picked = False
                for rw in cur_rewards:
                    if rw["rem"] <= 0 or not _wanted_reward(rw["text"]):
                        continue
                    avail = have_b if rw["mat"] == "christmas bauble" else have_t
                    if avail >= rw["cost"]:
                        if menus.choose_at(b, cur_top, rw["row"], rw["col"]):
                            b.sleep(0.3)
                            cd = b.dialog()
                            if cd.get("open") and cd.get("top") and b.find_entry(cd["top"], town.CONFIRM) is not None:
                                b.choose(town.CONFIRM)
                                b.sleep(0.3)
                            b.log(_("Claimed Christmas reward: {txt}", txt=rw["text"]))
                            picked = True
                            break
                if not picked:
                    b.close_dialogs()
                    break

        b.close_dialogs()
        _claim_rewards()

        # Re-check remaining requirements
        top_after = _talk_christmas_tree(b)
        b.close_dialogs()
        if top_after:
            _nb_all, _nt_all, rewards, bless_prog, _hc = _parse_tree_exchanges(top_after)
            need_baubles, need_threads = _calc_needed(rewards)

        # 4. Gather needed Thread & Colorful Ball in 4719
        counts = town.counts(b)
        have_b = counts.get("christmas bauble", 0)
        have_t = counts.get("thread", 0)
        if have_b < need_baubles or have_t < need_threads:
            def _snapshot_targets() -> tuple[tuple[float, float], list[dict[str, Any]]]:
                try:
                    snap = b.a.json("mem state")
                    pos = snap.get("pos") or {}
                    px = float(pos.get("x", 0.0))
                    py = float(pos.get("y", 0.0))
                    ents = snap.get("entities") or []
                except Exception:
                    return (0.0, 0.0), []
                return (px, py), ents

            def _still_present(target: dict[str, Any]) -> bool:
                tid = target.get("id")
                tx, ty = float(target.get("x", 0.0)), float(target.get("y", 0.0))
                tname = str(target.get("name") or "").lower()
                _, cur_ents = _snapshot_targets()
                for ce in cur_ents:
                    if ce.get("kind") == "player":
                        continue
                    if tid is not None and ce.get("id") == tid:
                        return True
                    if str(ce.get("name") or "").lower() == tname and abs(float(ce.get("x", 0.0)) - tx) <= 2.0 and abs(float(ce.get("y", 0.0)) - ty) <= 2.0:
                        return True
                return False

            def _wanted_kind(e: dict[str, Any]) -> str:
                if e.get("kind") == "player":
                    return ""
                el = str(e.get("name") or "").lower()
                if "colorful ball" in el and have_b < need_baubles and have_t > 0:
                    return "ball"
                rem_baubles = max(0, need_baubles - have_b)
                need_total_threads = need_threads + rem_baubles
                if "thread" in el and have_t < need_total_threads:
                    return "thread"
                return ""

            def _has_wanted_in_state(state: dict[str, Any]) -> bool:
                for e in (state.get("entities") or []):
                    if _wanted_kind(e):
                        return True
                return False

            def _pickup_thread(enm: str, ex: float, ey: float, target: dict[str, Any]) -> bool:
                npc = b.approach(enm, (ex, ey))
                if npc is None:
                    return False
                b.close_dialogs()
                b.modes_done = False
                b.set_target_mode(3)
                for by_keys in (False, True):
                    if b.stop_event.is_set():
                        return False
                    cur_npc = b.find_npc(enm, (ex, ey), b.NPC_SPOT) or npc
                    if not b.select_target(cur_npc, by_keys=by_keys):
                        continue
                    b.key(b.p.get("enter_key", "enter"))
                    dlg_t = b.wait_dialog(0.8)
                    if dlg_t and dlg_t.get("open") and dlg_t.get("top"):
                        if b.find_entry(dlg_t["top"], r"(?i)pick\s+up") is not None:
                            b.choose(r"(?i)pick\s+up")
                            b.sleep(0.3)
                        b.close_dialogs()
                        return True
                    if not _still_present(target):
                        return True
                return False

            def _collect_visible() -> None:
                nonlocal have_b, have_t
                failed: set[tuple[str, int, int]] = set()
                for _step in range(40):
                    if b.stop_event.is_set():
                        break
                    if have_b >= need_baubles and have_t >= need_threads:
                        break
                    (px, py), ents = _snapshot_targets()
                    candidates: list[tuple[float, str, dict[str, Any]]] = []
                    for e in ents:
                        kind = _wanted_kind(e)
                        if not kind:
                            continue
                        sig = (kind, round(float(e.get("x", 0.0))), round(float(e.get("y", 0.0))))
                        if sig in failed:
                            continue
                        dist = ((float(e.get("x", 0.0)) - px) ** 2 + (float(e.get("y", 0.0)) - py) ** 2) ** 0.5
                        candidates.append((dist, kind, e))
                    if not candidates:
                        break
                    candidates.sort(key=lambda item: item[0])
                    _dist, kind, e = candidates[0]
                    ex, ey = float(e["x"]), float(e["y"])
                    enm = str(e.get("name") or "")
                    sig = (kind, round(ex), round(ey))
                    if kind == "thread":
                        ok = _pickup_thread(enm, ex, ey, e)
                        counts_now = town.counts(b)
                        have_b = counts_now.get("christmas bauble", 0)
                        have_t = counts_now.get("thread", 0)
                        if not ok:
                            failed.add(sig)
                        continue
                    b.walk_to((ex, ey))
                    if not _still_present(e):
                        failed.add(sig)
                        continue
                    if not b.talk(enm, at=(ex, ey)):
                        failed.add(sig)
                        counts_now = town.counts(b)
                        have_b = counts_now.get("christmas bauble", 0)
                        have_t = counts_now.get("thread", 0)
                        continue
                    dlg_state = b.dialog()
                    if dlg_state.get("open") and dlg_state.get("top"):
                        if b.find_entry(dlg_state["top"], r"(?i)pick\s+up") is not None:
                            b.choose(r"(?i)pick\s+up")
                            b.sleep(0.3)
                    b.close_dialogs()
                    counts_now = town.counts(b)
                    have_b = counts_now.get("christmas bauble", 0)
                    have_t = counts_now.get("thread", 0)

            _collect_visible()
            for wx, wy in sweep_pts:
                if b.stop_event.is_set():
                    break
                if have_b >= need_baubles and have_t >= need_threads:
                    break
                b.walk_to((wx, wy), near=_has_wanted_in_state)
                _collect_visible()
            _claim_rewards()

        # Check if all daily rewards are complete — finish immediately so Multi-Account switches right away!
        top_end = _talk_christmas_tree(b)
        b.close_dialogs()
        if top_end:
            _nb_all, _nt_all, end_rewards, bless_prog, _hc = _parse_tree_exchanges(top_end)
            need_baubles, need_threads = _calc_needed(end_rewards)
        if need_baubles <= 0 and need_threads <= 0:
            apply_after_exchange(b, cfg, check_only=False)
            return _("Christmas event complete!"), True

        # Wait briefly (10s) for Colorful Ball / Thread respawns before next gather round
        end_wait = b.clock.time() + 10.0
        while not b.stop_event.is_set() and b.clock.time() < end_wait:
            b.sleep(2.0)

    return _("Christmas event stopped"), True


def run(b: Bot, cfg: dict[str, Any] | None = None, check_only: bool = False) -> tuple[str, bool]:
    cfg = cfg or config(b.p)
    ev = cfg.get("event", "thanksgiving")
    if ev == "christmas":
        return run_christmas(b, cfg)
    if ev == "thanksgiving":
        return run_thanksgiving(b, cfg, check_only=check_only)
    name = label(ev)
    b.log(_("unknown event: {name}", name=name))
    return _("unknown event: {name}", name=name), False
