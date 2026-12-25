"""GUI settings dialog for Arnebia Transfer script."""

from __future__ import annotations

import json
import os
import re
from typing import Any, Sequence
import wx

from .. import paths, settings
from ..engine import plan as plans
from ..i18n import _
from ..knowledge import DEFAULT_WEAPONS
from .common import ContextAction, Dialog, buttons, error, group, info, labeled, ok_cancel, opens, popup_actions
from .scripts import ScriptDialog

WHERE_CHOICES = (
    _("My own gang's base (cheaper)"),
    _("Another gang's base (by number/name)"),
    _("The nearest city's"),
)
WHERE_VALUES = ("gang", "other_gang", "city")

SHARD_ACTION_CHOICES = (
    _("Store in Ansible Space-Time Storehouse"),
    _("Sell at Shard Market"),
)
SHARD_ACTION_VALUES = ("store", "sell")

CLASS_CHOICES = (
    _("Auto-Detect"),
    _("Hunter"),
    _("Warrior"),
    _("Mage"),
    _("Orc"),
    _("Assassin"),
    _("Elf"),
    _("Priest"),
    _("Witcher"),
)
CLASS_VALUES = (
    "auto",
    "Hunter",
    "Warrior",
    "Mage",
    "Orc",
    "Assassin",
    "Elf",
    "Priest",
    "Witcher",
)

SERVER_CHOICES = (
    _("Server 2 (S2)"),
    _("Server 1 (S1)"),
)
SERVER_VALUES = ("S2", "S1")

RELAY_CHOICES = (
    _("Direct Connection"),
    _("Relay Connection"),
)
RELAY_VALUES = ("direct", "relay")

LEVEL_CHOICES = ("15", "30", "45")
LEVEL_VALUES = (15, 30, 45)

ENHANCE_KIND_CHOICES = (
    _("Weapon (Weapon Enhance Crystal)"),
    _("Equipment / Armor (Equipment Enhance Crystal)"),
)
ENHANCE_KIND_VALUES = ("weapon", "equipment")

LEVEL_TO_CRYSTAL: dict[int, int] = {
    15: 1,
    30: 2,
    45: 3,
}

_ENHANCERS_TAG = "# arnebia_enhancers:"
_BREAKERS_TAG = "# arnebia_breakers:"


def _chars_for_email(email: str, auto_profiles: Sequence[tuple[str, str]]) -> list[str]:
    """Return sorted unique character names saved under the given email."""
    target = (email or "").strip().casefold()
    if not target:
        return []
    seen: dict[str, str] = {}
    for prof, em in auto_profiles:
        if (em or "").strip().casefold() == target:
            cname = _clean_char_name(settings.profile_name(prof))
            if cname and cname.casefold() not in seen:
                seen[cname.casefold()] = cname
    return sorted(seen.values(), key=str.casefold)


def _saved_emails(auto_profiles: Sequence[tuple[str, str]], extra: Sequence[str] = ()) -> list[str]:
    """Return sorted unique non-empty emails from saved profiles and extras."""
    seen: dict[str, str] = {}
    for _prof, em in auto_profiles:
        clean = (em or "").strip()
        if clean and clean.casefold() not in seen:
            seen[clean.casefold()] = clean
    for em in extra:
        clean = (em or "").strip()
        if clean and clean.casefold() not in seen:
            seen[clean.casefold()] = clean
    return sorted(seen.values(), key=str.casefold)


def _default_equipment(lvl: int, cls_val: str) -> str:
    """Return a default armor/equipment name from merchant_gear.json for lvl and cls_val."""
    cls_l = (cls_val or "auto").strip().lower()
    if cls_l == "auto":
        cls_l = "hunter"
    try:
        mg_path = os.path.join(paths.DATA, "merchant_gear.json")
        with open(mg_path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        rows = raw if isinstance(raw, list) else raw.get("items", raw.get("gear", []))
        for r in rows:
            if not isinstance(r, dict):
                continue
            if r.get("level") == lvl and r.get("merchant") == "armor_merchant":
                classes = [str(c).lower() for c in (r.get("classes") or [])]
                if not classes or cls_l in classes:
                    name = str(r.get("name") or "").strip()
                    if name and any(k in name.lower() for k in ("armor", "robe", "jacket", "tabard")):
                        return name
        for r in rows:
            if isinstance(r, dict) and r.get("level") == lvl and r.get("merchant") == "armor_merchant":
                classes = [str(c).lower() for c in (r.get("classes") or [])]
                if not classes or cls_l in classes:
                    name = str(r.get("name") or "").strip()
                    if name:
                        return name
    except Exception:
        pass
    if lvl == 15:
        return "silk robe" if cls_l in ("elf", "mage", "priest", "witcher") else "bronze armor"
    if lvl == 30:
        return "chaser jacket"
    return ""


def _template_path() -> str | None:
    bundled = os.path.join(paths.DATA, "arnebia_transfer.mwf")
    if os.path.isfile(bundled):
        return bundled
    alt = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "scripts", "arnebia_transfer.mwf")
    if os.path.isfile(alt):
        return alt
    return None


def script_file_path() -> str:
    path = plans.script_path("arnebia_transfer")
    if os.path.isfile(path):
        return path
    tmpl = _template_path()
    if tmpl is not None:
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(tmpl, "r", encoding="utf-8") as src, open(path, "w", encoding="utf-8") as dst:
                dst.write(src.read())
            return path
        except Exception:
            return tmpl
    return path


def _clean_char_name(name: str) -> str:
    s = str(name).strip()
    s = re.sub(r'\s*-\s*S[12](?:_relay)?\b', '', s, flags=re.IGNORECASE)
    return s.strip()


def _normalize_where(val: Any) -> tuple[str, str]:
    raw = str(val or "gang").strip()
    low = raw.lower()
    if low.startswith("gang:"):
        return "other_gang", raw[5:].strip()
    if "other" in low:
        return "other_gang", ""
    if "city" in low:
        return "city", ""
    return "gang", ""


def _normalize_enhancer(item: Any, defaults: dict[str, Any] | None = None) -> dict[str, Any] | None:
    d = defaults or {}
    if isinstance(item, str):
        name = _clean_char_name(item)
        if not name or name == "{enhancer_char}":
            return None
        raw: dict[str, Any] = {"name": name}
    elif isinstance(item, dict):
        name = _clean_char_name(str(item.get("name") or item.get("enhancer_char") or ""))
        if not name or name == "{enhancer_char}":
            return None
        raw = item
    else:
        return None

    gear_level = int(raw.get("gear_level", d.get("gear_level", 30)) or 30)
    if gear_level > 45:
        gear_level = 45
    if gear_level not in LEVEL_VALUES:
        gear_level = 30
    char_class = str(raw.get("character_class", d.get("character_class", "auto")) or "auto").strip()
    if char_class not in CLASS_VALUES:
        char_class = "auto"
    enhance_kind = str(raw.get("enhance_kind", d.get("enhance_kind", "weapon")) or "weapon").strip().lower()
    if enhance_kind not in ENHANCE_KIND_VALUES:
        enhance_kind = "weapon"
    crystal_level = int(raw.get("crystal_level", LEVEL_TO_CRYSTAL.get(gear_level, 2)) or 2)
    where_val, parsed_gang = _normalize_where(raw.get("enhance_where", d.get("enhance_where", "gang")))
    gang_name = str(raw.get("gang_name", parsed_gang or d.get("gang_name", "")) or "").strip()
    target_weapon = str(raw.get("target_weapon", d.get("target_weapon", "")) or "").strip()
    if not target_weapon:
        if enhance_kind == "equipment":
            target_weapon = _default_equipment(gear_level, char_class) or "chaser jacket"
        else:
            target_weapon = DEFAULT_WEAPONS.get((gear_level, char_class)) or "Bow of chaser"
    return {
        "name": name,
        "email": str(raw.get("email") or d.get("account_email") or "").strip(),
        "enabled": bool(raw.get("enabled", True)),
        "enhance_kind": enhance_kind,
        "gear_level": gear_level,
        "character_class": char_class,
        "target_weapon": target_weapon,
        "crystal_level": crystal_level,
        "weapon_count": max(1, int(raw.get("weapon_count", d.get("weapon_count", 10)) or 10)),
        "shard_count": max(1, int(raw.get("shard_count", d.get("shard_count", 40)) or 40)),
        "enhance_up_to": max(1, int(raw.get("enhance_up_to", d.get("enhance_up_to", 5)) or 5)),
        "keep_arnebia": max(0, int(raw.get("keep_arnebia", d.get("keep_arnebia", 20000)) or 0)),
        "enhance_where": where_val,
        "gang_name": gang_name,
    }


def load_settings(path: str) -> dict[str, Any]:
    cfg: dict[str, Any] = {
        "account_email": "",
        "server": "S2",
        "relay_type": "direct",
        "server_name": "S2",
        "enhancer_char": "",
        "enhancer_chars": [],
        "enhancers": [],
        "breaker_char": "",
        "breaker_shard_action": "store",
        "enhance_kind": "weapon",
        "gear_level": 30,
        "character_class": "auto",
        "target_weapon": "Bow of chaser",
        "crystal_level": 2,
        "weapon_count": 10,
        "shard_count": 40,
        "enhance_up_to": 5,
        "keep_arnebia": 20000,
        "enhance_where": "gang",
        "gang_name": "",
    }
    if not os.path.isfile(path):
        return cfg
    try:
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
    except Exception:
        return cfg

    for str_key in ("account_email", "server", "relay_type", "server_name", "enhancer_char", "breaker_char",
                    "breaker_shard_action", "enhance_kind", "character_class", "target_weapon"):
        m = re.search(r'^\s*set\s+' + str_key + r'\s*=\s*["\']?([^"\'\r\n]*)["\']?', text, re.MULTILINE | re.IGNORECASE)
        if m:
            cfg[str_key] = m.group(1).strip()

    raw_srv = str(cfg.get("server_name", "S2")).strip()
    if "_relay" in raw_srv.lower():
        cfg["relay_type"] = "relay"
        cfg["server"] = "S1" if "s1" in raw_srv.lower() else "S2"
    elif not cfg.get("server"):
        cfg["server"] = "S1" if "s1" in raw_srv.lower() else "S2"

    cfg["enhancer_char"] = _clean_char_name(cfg.get("enhancer_char", ""))
    cfg["breaker_char"] = _clean_char_name(cfg.get("breaker_char", ""))
    cfg["breaker_shard_action"] = "sell" if str(cfg.get("breaker_shard_action", "")).lower() == "sell" else "store"

    for int_key in ("gear_level", "crystal_level", "weapon_count", "shard_count", "enhance_up_to", "keep_arnebia"):
        m = re.search(r'^\s*set\s+' + int_key + r'\s*=\s*(\d+)', text, re.MULTILINE | re.IGNORECASE)
        if m:
            cfg[int_key] = int(m.group(1))

    if "gear_level" in cfg and "crystal_level" not in cfg:
        cfg["crystal_level"] = LEVEL_TO_CRYSTAL.get(cfg["gear_level"], 2)

    m_where = re.search(r'^\s*set\s+enhance_where\s*=\s*["\']?([^"\'\r\n]+)["\']?', text, re.MULTILINE | re.IGNORECASE)
    if m_where:
        where_val, parsed_gang = _normalize_where(m_where.group(1))
        cfg["enhance_where"] = where_val
        if parsed_gang:
            cfg["gang_name"] = parsed_gang

    m_gang = re.search(r'^\s*set\s+gang_name\s*=\s*["\']?([^"\'\r\n]*)["\']?', text, re.MULTILINE | re.IGNORECASE)
    if m_gang:
        cfg["gang_name"] = m_gang.group(1).strip()

    enhancers: list[dict[str, Any]] = []
    m_json = re.search(r'^\s*' + re.escape(_ENHANCERS_TAG) + r'\s*(.+)$', text, re.MULTILINE)
    if m_json:
        try:
            loaded = json.loads(m_json.group(1).strip())
            if isinstance(loaded, list):
                for entry in loaded:
                    norm = _normalize_enhancer(entry, cfg)
                    if norm is not None:
                        enhancers.append(norm)
        except Exception:
            enhancers = []

    m_enhancers = re.search(r'^\s*set\s+enhancer_chars\s*=\s*["\']?([^"\'\r\n]*)["\']?', text, re.MULTILINE | re.IGNORECASE)
    enhancer_names: list[str] = []
    if m_enhancers:
        enhancer_names = [_clean_char_name(part) for part in m_enhancers.group(1).split(",") if _clean_char_name(part)]
    if not enhancers:
        names_source = enhancer_names or ([cfg["enhancer_char"]] if cfg["enhancer_char"] and cfg["enhancer_char"] != "{enhancer_char}" else [])
        for name in names_source:
            norm = _normalize_enhancer(name, cfg)
            if norm is not None:
                enhancers.append(norm)

    cfg["enhancers"] = enhancers
    breakers_by_email: dict[str, str] = {}
    m_brk = re.search(r'^\s*' + re.escape(_BREAKERS_TAG) + r'\s*(.+)$', text, re.MULTILINE)
    if m_brk:
        try:
            loaded_brk = json.loads(m_brk.group(1).strip())
            if isinstance(loaded_brk, dict):
                for k, v in loaded_brk.items():
                    ek = str(k or "").strip().casefold()
                    bv = _clean_char_name(str(v or ""))
                    if ek and bv:
                        breakers_by_email[ek] = bv
        except Exception:
            breakers_by_email = {}
    if cfg.get("account_email") and cfg.get("breaker_char"):
        breakers_by_email.setdefault(str(cfg["account_email"]).strip().casefold(), cfg["breaker_char"])
    cfg["breakers_by_email"] = breakers_by_email
    enabled_names = [e["name"] for e in enhancers if e.get("enabled", True)]
    cfg["enhancer_chars"] = enabled_names or [e["name"] for e in enhancers]
    if cfg["enhancer_chars"] and not cfg["enhancer_char"]:
        cfg["enhancer_char"] = cfg["enhancer_chars"][0]
    return cfg


def _enhancer_runs_block(enhancers: list[dict[str, Any]], account_email: str = "") -> str:
    lines = ["# --- ENHANCER RUNS ---"]
    target_email = (account_email or "").strip().casefold()
    active = [
        e for e in enhancers
        if e.get("enabled", True)
        and (not target_email or not e.get("email") or str(e.get("email")).strip().casefold() == target_email)
    ]
    for e in active:
        lines.extend([
            f'set enhancer_char = "{e["name"]}"',
            f'set enhance_kind = "{e.get("enhance_kind", "weapon")}"',
            f'set gear_level = {e["gear_level"]}',
            f'set character_class = "{e["character_class"]}"',
            f'set target_weapon = "{e["target_weapon"]}"',
            f'set crystal_level = {e["crystal_level"]}',
            f'set weapon_count = {e["weapon_count"]}',
            f'set shard_count = {e["shard_count"]}',
            f'set enhance_up_to = {e["enhance_up_to"]}',
            f'set keep_arnebia = {e["keep_arnebia"]}',
            f'set enhance_where = "{e["enhance_where"]}"',
            f'set gang_name = "{e["gang_name"]}"',
            "call transfer_one",
        ])
    if not active:
        lines.extend(['set enhancer_char = ""', "call transfer_one"])
    lines.append("# --- END ENHANCER RUNS ---")
    return "\n".join(lines)


def save_settings(path: str, cfg: dict[str, Any]) -> None:
    if not os.path.isfile(path):
        tmpl = _template_path()
        if tmpl is not None and os.path.abspath(tmpl) != os.path.abspath(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(tmpl, "r", encoding="utf-8") as src, open(path, "w", encoding="utf-8") as dst:
                dst.write(src.read())
        else:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write("")
    try:
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
    except Exception:
        return

    tmpl = _template_path()
    if tmpl is not None and os.path.abspath(tmpl) != os.path.abspath(path):
        if ("make_crystals equipment" not in text or "set shard_name =" not in text
                or "get_crystals_or_shards" not in text or "target_crystals" not in text
                or "transfer give" in text or "transfer take" in text):
            try:
                with open(tmpl, "r", encoding="utf-8") as src:
                    text = src.read()
            except Exception:
                pass

    out_cfg = dict(cfg)
    raw_enhancers = out_cfg.pop("enhancers", None)
    raw_breakers = out_cfg.pop("breakers_by_email", None)
    account_email = str(out_cfg.get("account_email", "")).strip()
    enhancers: list[dict[str, Any]] = []
    if isinstance(raw_enhancers, (list, tuple)):
        for item in raw_enhancers:
            norm = _normalize_enhancer(item, out_cfg)
            if norm is not None:
                enhancers.append(norm)
    if not enhancers:
        raw_list = out_cfg.get("enhancer_chars")
        names: list[str] = []
        if isinstance(raw_list, (list, tuple)):
            names = [_clean_char_name(x) for x in raw_list if _clean_char_name(x)]
        elif isinstance(raw_list, str) and raw_list.strip():
            names = [_clean_char_name(x) for x in raw_list.split(",") if _clean_char_name(x)]
        single = _clean_char_name(str(out_cfg.get("enhancer_char", "")))
        if not names and single:
            names = [single]
        for name in names:
            norm = _normalize_enhancer(name, out_cfg)
            if norm is not None:
                enhancers.append(norm)

    active = [
        e for e in enhancers
        if e.get("enabled", True)
        and (not account_email or not e.get("email") or str(e.get("email")).strip().casefold() == account_email.casefold())
    ]
    if active:
        out_cfg["enhancer_char"] = active[0]["name"]
        out_cfg["enhancer_chars"] = ", ".join(e["name"] for e in active)
    elif enhancers:
        same_email = [
            e for e in enhancers
            if not account_email or not e.get("email") or str(e.get("email")).strip().casefold() == account_email.casefold()
        ]
        out_cfg["enhancer_char"] = same_email[0]["name"] if same_email else ""
        out_cfg["enhancer_chars"] = ""
    elif "enhancer_chars" in out_cfg:
        out_cfg["enhancer_chars"] = ""

    breakers_map: dict[str, str] = {}
    if isinstance(raw_breakers, dict):
        for k, v in raw_breakers.items():
            ek = str(k or "").strip().casefold()
            bv = _clean_char_name(str(v or ""))
            if ek and bv:
                breakers_map[ek] = bv
    if account_email and out_cfg.get("breaker_char"):
        breakers_map[account_email.casefold()] = _clean_char_name(str(out_cfg["breaker_char"]))

    for key, val in out_cfg.items():
        if isinstance(val, str):
            replacement = f'set {key} = "{val}"'
        else:
            replacement = f'set {key} = {val}'
        pattern = r'^\s*set\s+' + re.escape(key) + r'\s*=.*$'
        if re.search(pattern, text, re.MULTILINE | re.IGNORECASE):
            text = re.sub(pattern, lambda _m, r=replacement: r, text, flags=re.MULTILINE | re.IGNORECASE)
        else:
            text = replacement + "\n" + text

    tag_line = f"{_ENHANCERS_TAG} {json.dumps(enhancers, ensure_ascii=False)}"
    tag_pat = r'^\s*' + re.escape(_ENHANCERS_TAG) + r'.*$'
    if re.search(tag_pat, text, re.MULTILINE):
        text = re.sub(tag_pat, lambda _m, r=tag_line: r, text, count=1, flags=re.MULTILINE)
    else:
        text = tag_line + "\n" + text

    brk_line = f"{_BREAKERS_TAG} {json.dumps(breakers_map, ensure_ascii=False)}"
    brk_pat = r'^\s*' + re.escape(_BREAKERS_TAG) + r'.*$'
    if re.search(brk_pat, text, re.MULTILINE):
        text = re.sub(brk_pat, lambda _m, r=brk_line: r, text, count=1, flags=re.MULTILINE)
    else:
        text = brk_line + "\n" + text

    runs_block = _enhancer_runs_block(enhancers, account_email)
    runs_pat = r'# --- ENHANCER RUNS ---.*?# --- END ENHANCER RUNS ---'
    if re.search(runs_pat, text, re.DOTALL):
        text = re.sub(runs_pat, lambda _m, r=runs_block: r, text, count=1, flags=re.DOTALL)
    elif len(enhancers) > 1 and "sub transfer_one" not in text:
        m_loop = re.search(r'^\s*set\s+current_round\s*=\s*0\b', text, re.MULTILINE)
        if m_loop:
            head = text[:m_loop.start()].rstrip()
            body = text[m_loop.start():].rstrip()
            indented = "\n".join(("  " + line if line.strip() else "") for line in body.splitlines())
            text = f"{head}\n\n{runs_block}\n\nsub transfer_one\n{indented}\nend\n"

    enhancer = str(out_cfg.get("enhancer_char", "")).strip()
    if enhancer:
        login_replacement = f'login "{enhancer}"'
        login_pattern = r'^\s*login\s+["\']?([^"\']*)["\']?'
        if re.search(login_pattern, text, re.MULTILINE | re.IGNORECASE):
            text = re.sub(login_pattern, lambda _m, r=login_replacement: r, text, count=1, flags=re.MULTILINE | re.IGNORECASE)

    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


class EnhancerEditor(Dialog):
    """Add or edit one Enhancer character and all of its enhancing settings."""

    def __init__(self, parent: wx.Window, current: dict[str, Any] | None = None,
                 default_email: str = "", auto_profiles: Sequence[tuple[str, str]] = (),
                 extra_emails: Sequence[str] = ()) -> None:
        super().__init__(parent, title=_("Edit Enhancer character") if current else _("Add Enhancer character"),
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.auto_profiles = list(auto_profiles)
        cur = _normalize_enhancer(current, {"account_email": default_email}) if current else None
        if cur is None:
            cur = {
                "name": "",
                "email": default_email.strip(),
                "enabled": True,
                "enhance_kind": "weapon",
                "gear_level": 30,
                "character_class": "auto",
                "target_weapon": "Bow of chaser",
                "crystal_level": 2,
                "weapon_count": 10,
                "shard_count": 40,
                "enhance_up_to": 5,
                "keep_arnebia": 20000,
                "enhance_where": "gang",
                "gang_name": "",
            }

        cur_email = str(cur.get("email") or default_email or "").strip()
        email_choices = _saved_emails(self.auto_profiles, [cur_email, *extra_emails])
        char_choices = _chars_for_email(cur_email, self.auto_profiles)

        root = wx.BoxSizer(wx.VERTICAL)

        f1 = group(self, root, _("Enhancer Character"))
        self.email_ctrl = f1.combo(_("&Account / Email:"), cur_email, email_choices)
        self.name_ctrl = f1.combo(_("&Enhancer character:"), cur["name"], char_choices)
        self.enabled_ctrl = f1.check(_("E&nabled (include this character when running)"), cur["enabled"])

        f2 = group(self, root, _("Gear, Class and Enhancing"))
        kind_val = str(cur.get("enhance_kind", "weapon")).lower()
        kind_idx = ENHANCE_KIND_VALUES.index(kind_val) if kind_val in ENHANCE_KIND_VALUES else 0
        self.enhance_kind = f2.choice(_("Enhance &type:"), list(ENHANCE_KIND_CHOICES), kind_idx)

        lvl_idx = LEVEL_VALUES.index(cur["gear_level"]) if cur["gear_level"] in LEVEL_VALUES else 1
        self.gear_level = f2.choice(_("&Gear level (max 45):"), list(LEVEL_CHOICES), lvl_idx)

        cls_idx = CLASS_VALUES.index(cur["character_class"]) if cur["character_class"] in CLASS_VALUES else 0
        self.char_class = f2.choice(_("Character &class:"), list(CLASS_CHOICES), cls_idx)

        self.target_weapon = f2.text(_("&Equipment / weapon name:"), cur["target_weapon"])
        self.weapon_count = f2.number(_("&Items to buy per round:"), cur["weapon_count"], 1, 100)
        self.shard_count = f2.number(_("Enhance &Crystal Shards to buy per round:"), cur["shard_count"], 1, 10000)
        self.enhance_up_to = f2.number(_("&Enhance equipment up to level:"), cur["enhance_up_to"], 1, 12)
        self.keep_arnebia = f2.number(_("Arnebia to &keep on Enhancer (stop when remaining <= this):"),
                                      cur["keep_arnebia"], 0, 2000000000)

        f3 = group(self, root, _("Crafting and Enhancing Location"))
        where_idx = WHERE_VALUES.index(cur["enhance_where"]) if cur["enhance_where"] in WHERE_VALUES else 0
        self.where = f3.choice(_("Cra&ftsman location:"), list(WHERE_CHOICES), where_idx)
        self.gang_name = f3.text(_("&Gang number or name (for another gang):"), cur["gang_name"])
        self.gang_name.Enable(where_idx == 1)

        self.email_ctrl.Bind(wx.EVT_COMBOBOX, self.on_email_changed)
        self.email_ctrl.Bind(wx.EVT_TEXT, self.on_email_changed)
        self.enhance_kind.Bind(wx.EVT_CHOICE, self.on_gear_or_class_changed)
        self.gear_level.Bind(wx.EVT_CHOICE, self.on_gear_or_class_changed)
        self.char_class.Bind(wx.EVT_CHOICE, self.on_gear_or_class_changed)
        self.where.Bind(wx.EVT_CHOICE, self.on_where_changed)

        ok_cancel(self, root, _("&OK"))
        self.SetSizerAndFit(root)
        self.SetMinSize(wx.Size(520, -1))
        self.Bind(wx.EVT_BUTTON, self.on_ok, id=wx.ID_OK)
        self.name_ctrl.SetFocus()
        self.fields: dict[str, Any] = {}

    def on_email_changed(self, evt: wx.Event) -> None:
        new_email = self.email_ctrl.GetValue().strip()
        chars = _chars_for_email(new_email, self.auto_profiles)
        cur_name = _clean_char_name(self.name_ctrl.GetValue())
        all_known = {
            _clean_char_name(settings.profile_name(prof)).casefold()
            for prof, _em in self.auto_profiles
        }
        chars_cf = {c.casefold() for c in chars}
        self.name_ctrl.Set(chars)
        if cur_name and (cur_name.casefold() in chars_cf or cur_name.casefold() not in all_known):
            self.name_ctrl.SetValue(cur_name)
        else:
            self.name_ctrl.SetValue("")
        evt.Skip()

    def on_gear_or_class_changed(self, evt: wx.Event) -> None:
        try:
            lvl = int(self.gear_level.GetStringSelection())
        except (ValueError, TypeError):
            lvl = 30
        cls_idx = self.char_class.GetSelection()
        cls_val = CLASS_VALUES[cls_idx] if 0 <= cls_idx < len(CLASS_VALUES) else "auto"
        kind_idx = self.enhance_kind.GetSelection()
        kind_val = ENHANCE_KIND_VALUES[kind_idx] if 0 <= kind_idx < len(ENHANCE_KIND_VALUES) else "weapon"
        if kind_val == "equipment":
            item_name = _default_equipment(lvl, cls_val)
            if item_name:
                self.target_weapon.SetValue(item_name)
        else:
            weapon = DEFAULT_WEAPONS.get((lvl, cls_val)) or DEFAULT_WEAPONS.get((lvl, "auto")) or "Bow of chaser"
            self.target_weapon.SetValue(weapon)
        evt.Skip()

    def on_where_changed(self, evt: wx.Event) -> None:
        self.gang_name.Enable(self.where.GetSelection() == 1)
        evt.Skip()

    def on_ok(self, _evt: wx.CommandEvent) -> None:
        name = _clean_char_name(self.name_ctrl.GetValue())
        if not name:
            error(self, _("Please enter the enhancer character name."))
            self.name_ctrl.SetFocus()
            return
        try:
            lvl = int(self.gear_level.GetStringSelection())
        except (ValueError, TypeError):
            lvl = 30
        cls_idx = self.char_class.GetSelection()
        cls_val = CLASS_VALUES[cls_idx] if 0 <= cls_idx < len(CLASS_VALUES) else "auto"
        kind_idx = self.enhance_kind.GetSelection()
        kind_val = ENHANCE_KIND_VALUES[kind_idx] if 0 <= kind_idx < len(ENHANCE_KIND_VALUES) else "weapon"
        where_idx = self.where.GetSelection()
        where_val = WHERE_VALUES[where_idx] if 0 <= where_idx < len(WHERE_VALUES) else "gang"
        default_item = _default_equipment(lvl, cls_val) if kind_val == "equipment" else (
            DEFAULT_WEAPONS.get((lvl, cls_val)) or "Bow of chaser"
        )
        self.fields = {
            "name": name,
            "email": self.email_ctrl.GetValue().strip(),
            "enabled": bool(self.enabled_ctrl.GetValue()),
            "enhance_kind": kind_val,
            "gear_level": lvl,
            "character_class": cls_val,
            "target_weapon": self.target_weapon.GetValue().strip() or default_item or "Bow of chaser",
            "crystal_level": LEVEL_TO_CRYSTAL.get(lvl, 2),
            "weapon_count": self.weapon_count.GetValue(),
            "shard_count": self.shard_count.GetValue(),
            "enhance_up_to": self.enhance_up_to.GetValue(),
            "keep_arnebia": self.keep_arnebia.GetValue(),
            "enhance_where": where_val,
            "gang_name": self.gang_name.GetValue().strip(),
        }
        self.EndModal(wx.ID_OK)


class ArnebiaTransferDialog(Dialog):
    def __init__(self, parent: wx.Window, script_name: str = "arnebia_transfer") -> None:
        super().__init__(parent, title=_("Arnebia Transfer Settings"),
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.script_name = script_name
        self.path = script_file_path()
        self.cfg = load_settings(self.path)

        auto_profiles = settings.automatic_login_profiles()
        self.auto_profiles = auto_profiles

        cfg_email = str(self.cfg.get("account_email", "")).strip()
        cfg_breaker = _clean_char_name(str(self.cfg.get("breaker_char", "")).strip())
        if cfg_breaker == "{breaker_char}":
            cfg_breaker = ""

        server_val = str(self.cfg.get("server", "")).strip().upper()
        if not server_val:
            srv_raw = str(self.cfg.get("server_name", "S2")).strip().upper()
            server_val = "S1" if "S1" in srv_raw else "S2"
        server_idx = SERVER_VALUES.index(server_val) if server_val in SERVER_VALUES else 0

        relay_val = str(self.cfg.get("relay_type", "direct")).strip().lower()
        if not relay_val:
            srv_raw = str(self.cfg.get("server_name", "")).strip().lower()
            relay_val = "relay" if "relay" in srv_raw else "direct"
        relay_idx = RELAY_VALUES.index(relay_val) if relay_val in RELAY_VALUES else 0

        self.all_enhancers: list[dict[str, Any]] = [dict(e) for e in (self.cfg.get("enhancers") or [])]
        self.breakers_by_email: dict[str, str] = dict(self.cfg.get("breakers_by_email") or {})

        if not cfg_email and auto_profiles:
            first_enh = self.all_enhancers[0]["name"] if self.all_enhancers else ""
            for c, em in auto_profiles:
                if first_enh and first_enh.casefold() in (c.casefold(), settings.profile_name(c).casefold()):
                    cfg_email = em
                    break
            if not cfg_email:
                for c, em in auto_profiles:
                    if cfg_breaker and cfg_breaker.casefold() in (c.casefold(), settings.profile_name(c).casefold()):
                        cfg_email = em
                        break
        saved_emails = _saved_emails(auto_profiles, [cfg_email, *(e.get("email", "") for e in self.all_enhancers)])
        if not cfg_email and saved_emails:
            cfg_email = saved_emails[0]
        self._last_email = cfg_email

        root = wx.BoxSizer(wx.VERTICAL)
        self.nb = wx.Notebook(self)

        # --- Tab 1: General ---
        tab_gen = wx.Panel(self.nb)
        g_box = wx.BoxSizer(wx.VERTICAL)

        f1 = group(tab_gen, g_box, _("Account and Connection"))
        self.account_email = f1.combo(_("&Account / Email:"), cfg_email, saved_emails)
        self.server_name = f1.choice(_("&Server:"), list(SERVER_CHOICES), server_idx)
        self.relay_type = f1.choice(_("Connection &Line / Relay:"), list(RELAY_CHOICES), relay_idx)

        f2 = group(tab_gen, g_box, _("Breaker"))
        self.breaker_char = f2.combo(_("&Breaker character:"), cfg_breaker, _chars_for_email(cfg_email, auto_profiles))
        shard_act = str(self.cfg.get("breaker_shard_action", "store")).lower()
        act_idx = SHARD_ACTION_VALUES.index(shard_act) if shard_act in SHARD_ACTION_VALUES else 0
        self.breaker_shard_action = f2.choice(_("After &breaking weapons, shards should be:"),
                                              list(SHARD_ACTION_CHOICES), act_idx)

        tab_gen.SetSizer(g_box)
        self.nb.AddPage(tab_gen, _("General"))

        # --- Tab 2: Enhancer (Add / Edit / Enable-Disable / Remove / Reorder) ---
        tab_enh = wx.Panel(self.nb)
        e_box = wx.BoxSizer(wx.VERTICAL)
        self.enhancer_list = labeled(tab_enh, e_box, _("&Enhancer characters in execution order:"),
                                     lambda w: wx.ListBox(w, size=wx.Size(-1, 220)), 1)
        buttons(tab_enh, e_box,
                (opens(_("&Add")), lambda e: self.edit_enhancer()),
                (opens(_("&Edit")), lambda e: self.edit_enhancer(self.enhancer_list.GetSelection())),
                (_("&Remove"), lambda e: self.remove_enhancer()))
        buttons(tab_enh, e_box,
                (_("Move &up"), lambda e: self.move_enhancer(-1)),
                (_("Move &down"), lambda e: self.move_enhancer(1)))
        self.enhancer_list.Bind(wx.EVT_LISTBOX_DCLICK, lambda e: self.edit_enhancer(self.enhancer_list.GetSelection()))
        self.enhancer_list.Bind(wx.EVT_CONTEXT_MENU, self.enhancer_context_menu)
        tab_enh.SetSizer(e_box)
        self.nb.AddPage(tab_enh, _("Enhancer"))
        self._fill_enhancers()

        root.Add(self.nb, 1, wx.EXPAND | wx.ALL, 8)

        self.account_email.Bind(wx.EVT_COMBOBOX, self.on_account_email_changed)
        self.account_email.Bind(wx.EVT_TEXT, self.on_account_email_changed)

        ok_cancel(self, root, _("&Save"), extra=[(_("&Start"), self.on_start), (_("Edit &raw script"), self.on_raw_script)])
        self.SetSizerAndFit(root)
        self.SetMinSize(wx.Size(600, 480))
        self.Bind(wx.EVT_BUTTON, self.on_ok, id=wx.ID_OK)
        self.Bind(wx.EVT_CHAR_HOOK, self.on_char_hook)
        self.account_email.SetFocus()

    def _format_enhancer(self, idx: int, e: dict[str, Any]) -> str:
        state = "" if e.get("enabled", True) else _("[Disabled] ")
        where = e.get("enhance_where", "gang")
        if where == "other_gang":
            loc = _("Gang {g}", g=e.get("gang_name") or "?")
        elif where == "city":
            loc = _("City")
        else:
            loc = _("My gang")
        kind_tag = _("Equipment") if e.get("enhance_kind") == "equipment" else _("Weapon")
        return (f"{idx + 1}. {state}{e.get('name', '')} — [{kind_tag}] Lv{e.get('gear_level', 30)} "
                f"{e.get('target_weapon', '')} (+{e.get('enhance_up_to', 5)}), {loc}, "
                f"keep {e.get('keep_arnebia', 20000)}")

    def _visible_indices(self) -> list[int]:
        cur_email = self.account_email.GetValue().strip().casefold()
        return [
            i for i, e in enumerate(self.all_enhancers)
            if not cur_email or not e.get("email") or str(e.get("email")).strip().casefold() == cur_email
        ]

    def _fill_enhancers(self, select: int = 0) -> None:
        vis = [self.all_enhancers[i] for i in self._visible_indices()]
        self.enhancer_list.Set([self._format_enhancer(i, e) for i, e in enumerate(vis)])
        if vis:
            self.enhancer_list.SetSelection(max(0, min(select, len(vis) - 1)))

    def enhancer_context_menu(self, event: wx.ContextMenuEvent) -> None:
        pos = event.GetPosition()
        if pos != wx.DefaultPosition:
            index = self.enhancer_list.HitTest(self.enhancer_list.ScreenToClient(pos))
            self.enhancer_list.SetSelection(index)
        vis_idx = self._visible_indices()
        sel = self.enhancer_list.GetSelection()
        selected = 0 <= sel < len(vis_idx)
        is_enabled = selected and bool(self.all_enhancers[vis_idx[sel]].get("enabled", True))
        toggle_label = _("&Disable") if is_enabled else _("&Enable")
        entries: list[ContextAction] = [
            (opens(_("&Edit")), lambda e: self.edit_enhancer(self.enhancer_list.GetSelection()), selected),
            (toggle_label, lambda e: self.toggle_enhancer(self.enhancer_list.GetSelection()), selected),
            (_("&Remove"), lambda e: self.remove_enhancer(), selected),
        ]
        popup_actions(self.enhancer_list, entries)

    def edit_enhancer(self, index: int | None = None) -> None:
        vis_idx = self._visible_indices()
        if index is not None and not 0 <= index < len(vis_idx):
            return
        cur_email = self.account_email.GetValue().strip()
        extra_emails = _saved_emails(self.auto_profiles, [cur_email, *(e.get("email", "") for e in self.all_enhancers)])
        real_idx = vis_idx[index] if index is not None else None
        with EnhancerEditor(self, self.all_enhancers[real_idx] if real_idx is not None else None,
                            default_email=cur_email, auto_profiles=self.auto_profiles,
                            extra_emails=extra_emails) as d:
            if d.ShowModal() != wx.ID_OK:
                return
            if real_idx is None:
                self.all_enhancers.append(d.fields)
                real_idx = len(self.all_enhancers) - 1
            else:
                self.all_enhancers[real_idx] = d.fields
            new_email = str(d.fields.get("email") or "").strip()
            if new_email and new_email.casefold() != cur_email.casefold():
                all_emails = _saved_emails(self.auto_profiles, [new_email, *(e.get("email", "") for e in self.all_enhancers)])
                self.account_email.Set(all_emails)
                self.account_email.SetValue(new_email)
                self._sync_email_selection(new_email)
            new_vis = self._visible_indices()
            vis_sel = new_vis.index(real_idx) if real_idx in new_vis else 0
            self._fill_enhancers(vis_sel)

    def toggle_enhancer(self, index: int) -> None:
        vis_idx = self._visible_indices()
        if 0 <= index < len(vis_idx):
            real = vis_idx[index]
            self.all_enhancers[real]["enabled"] = not bool(self.all_enhancers[real].get("enabled", True))
            self._fill_enhancers(index)

    def remove_enhancer(self) -> None:
        i = self.enhancer_list.GetSelection()
        vis_idx = self._visible_indices()
        if 0 <= i < len(vis_idx):
            self.all_enhancers.pop(vis_idx[i])
            self._fill_enhancers(i)

    def move_enhancer(self, direction: int) -> None:
        i = self.enhancer_list.GetSelection()
        vis_idx = self._visible_indices()
        target = i + direction
        if 0 <= i < len(vis_idx) and 0 <= target < len(vis_idx):
            r1, r2 = vis_idx[i], vis_idx[target]
            self.all_enhancers[r1], self.all_enhancers[r2] = self.all_enhancers[r2], self.all_enhancers[r1]
            self._fill_enhancers(target)

    def _sync_email_selection(self, email: str) -> None:
        prev = (self._last_email or "").strip()
        cur_brk = _clean_char_name(self.breaker_char.GetValue())
        if prev and cur_brk and prev.casefold() != email.casefold():
            self.breakers_by_email[prev.casefold()] = cur_brk
        self._last_email = email
        em_cf = email.strip().casefold()
        chars = _chars_for_email(email, self.auto_profiles)
        self.breaker_char.Set(chars)
        saved_brk = self.breakers_by_email.get(em_cf, "")
        if saved_brk:
            self.breaker_char.SetValue(saved_brk)
        elif cur_brk and (not chars or any(c.casefold() == cur_brk.casefold() for c in chars)):
            self.breaker_char.SetValue(cur_brk)
        else:
            self.breaker_char.SetValue("")
        if em_cf:
            matched_char = next((c for c, em in self.auto_profiles if em.casefold() == em_cf), "")
            if matched_char:
                server = settings.profile_server(matched_char)
                if server in SERVER_VALUES:
                    self.server_name.SetSelection(SERVER_VALUES.index(server))

    def on_account_email_changed(self, evt: wx.Event) -> None:
        email = self.account_email.GetValue().strip()
        self._sync_email_selection(email)
        self._fill_enhancers()
        evt.Skip()

    def _validate_and_save(self) -> bool:
        email = self.account_email.GetValue().strip()
        if not email:
            info(self, _("Account email is required. Please enter an email."))
            self.nb.SetSelection(0)
            self.account_email.SetFocus()
            return False

        vis = [self.all_enhancers[i] for i in self._visible_indices()]
        if not vis:
            info(self, _("Please add at least one Enhancer character for this email."))
            self.nb.SetSelection(1)
            self.enhancer_list.SetFocus()
            return False

        if not any(e.get("enabled", True) for e in vis):
            info(self, _("Please enable at least one Enhancer character."))
            self.nb.SetSelection(1)
            self.enhancer_list.SetFocus()
            return False

        breaker = self.breaker_char.GetValue().strip()
        if not breaker:
            info(self, _("Breaker character is required."))
            self.nb.SetSelection(0)
            self.breaker_char.SetFocus()
            return False

        self.save()
        return True

    def on_ok(self, evt: wx.Event | None = None) -> None:
        if not self._validate_and_save():
            return
        parent = self.GetParent()
        self.EndModal(wx.ID_OK)
        info(parent, _("Arnebia transfer settings saved successfully."))

    def on_start(self, evt: wx.Event | None = None) -> None:
        if not self._validate_and_save():
            return
        parent = self.GetParent()
        self.EndModal(wx.ID_OK)
        if parent is not None and hasattr(parent, "start"):
            parent.start(item=("script", self.script_name))

    def on_char_hook(self, evt: wx.KeyEvent) -> None:
        if evt.GetKeyCode() == wx.WXK_RETURN:
            focused = self.FindFocus()
            if isinstance(focused, wx.Button) and focused.GetId() == wx.ID_CANCEL:
                self.EndModal(wx.ID_CANCEL)
                return
            if isinstance(focused, wx.Button) and focused.GetLabel() == _("&Start"):
                self.on_start(evt)
                return
            if isinstance(focused, wx.Button) and focused.GetLabel() == _("Edit &raw script"):
                self.on_raw_script(evt)
                return
            self.on_ok()
            return
        evt.Skip()

    def on_raw_script(self, evt: wx.Event) -> None:
        with ScriptDialog(self, self.script_name) as d:
            d.ShowModal()
        self.cfg = load_settings(self.path)
        self.account_email.SetValue(str(self.cfg.get("account_email", "")))

        server_val = str(self.cfg.get("server", "")).strip().upper()
        if not server_val:
            srv_raw = str(self.cfg.get("server_name", "S2")).strip().upper()
            server_val = "S1" if "S1" in srv_raw else "S2"
        server_idx = SERVER_VALUES.index(server_val) if server_val in SERVER_VALUES else 0
        self.server_name.SetSelection(server_idx)

        relay_val = str(self.cfg.get("relay_type", "")).strip().lower()
        if not relay_val:
            srv_raw = str(self.cfg.get("server_name", "")).strip().lower()
            relay_val = "relay" if "relay" in srv_raw else "direct"
        relay_idx = RELAY_VALUES.index(relay_val) if relay_val in RELAY_VALUES else 0
        self.relay_type.SetSelection(relay_idx)

        self.all_enhancers = [dict(e) for e in (self.cfg.get("enhancers") or [])]
        self.breakers_by_email = dict(self.cfg.get("breakers_by_email") or {})
        new_email = str(self.cfg.get("account_email", "")).strip()
        self._sync_email_selection(new_email)
        self._fill_enhancers()
        if self.cfg.get("breaker_char"):
            self.breaker_char.SetValue(str(self.cfg.get("breaker_char", "")))
        shard_act = str(self.cfg.get("breaker_shard_action", "store")).lower()
        act_idx = SHARD_ACTION_VALUES.index(shard_act) if shard_act in SHARD_ACTION_VALUES else 0
        self.breaker_shard_action.SetSelection(act_idx)

    def collect(self) -> dict[str, Any]:
        sel_srv = self.server_name.GetSelection()
        srv_val = SERVER_VALUES[sel_srv] if 0 <= sel_srv < len(SERVER_VALUES) else "S2"

        sel_relay = self.relay_type.GetSelection()
        relay_val = RELAY_VALUES[sel_relay] if 0 <= sel_relay < len(RELAY_VALUES) else "direct"

        full_server = srv_val if relay_val == "direct" else f"{srv_val}_relay"

        sel_act = self.breaker_shard_action.GetSelection()
        shard_act = SHARD_ACTION_VALUES[sel_act] if 0 <= sel_act < len(SHARD_ACTION_VALUES) else "store"

        email = self.account_email.GetValue().strip()
        enhancers = [dict(e) for e in self.all_enhancers if e.get("name")]
        vis = [enhancers[i] for i in range(len(enhancers))
               if not email or not enhancers[i].get("email") or str(enhancers[i].get("email")).strip().casefold() == email.casefold()]
        active = [e for e in vis if e.get("enabled", True)]
        first = active[0] if active else (vis[0] if vis else {})
        breaker = _clean_char_name(self.breaker_char.GetValue())
        breakers_map = dict(self.breakers_by_email)
        if email and breaker:
            breakers_map[email.casefold()] = breaker

        return {
            "account_email": email,
            "server": srv_val,
            "relay_type": relay_val,
            "server_name": full_server,
            "enhancer_char": first.get("name", ""),
            "enhancer_chars": [e["name"] for e in active],
            "enhancers": enhancers,
            "breakers_by_email": breakers_map,
            "breaker_char": breaker,
            "breaker_shard_action": shard_act,
            "gear_level": first.get("gear_level", 30),
            "character_class": first.get("character_class", "auto"),
            "target_weapon": first.get("target_weapon", "Bow of chaser"),
            "crystal_level": first.get("crystal_level", 2),
            "weapon_count": first.get("weapon_count", 10),
            "shard_count": first.get("shard_count", 40),
            "enhance_up_to": first.get("enhance_up_to", 5),
            "keep_arnebia": first.get("keep_arnebia", 20000),
            "spend_arnebia": 0,
            "enhance_where": first.get("enhance_where", "gang"),
            "gang_name": first.get("gang_name", ""),
        }

    def save(self) -> None:
        new_cfg = self.collect()
        save_settings(self.path, new_cfg)
        for base in ("Uncle Farmer", "uncle-farmer", ".."):
            alt = os.path.join(base, "scripts", "arnebia_transfer.mwf")
            if os.path.isfile(alt) and os.path.abspath(alt) != os.path.abspath(self.path):
                save_settings(alt, new_cfg)
