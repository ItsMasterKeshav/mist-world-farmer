"""GUI settings dialog for Arnebia Transfer script."""

from __future__ import annotations

import json
import os
import re
from typing import Any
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

LEVEL_CHOICES = ("15", "30", "45", "60", "70", "80", "90", "100")
LEVEL_VALUES = (15, 30, 45, 60, 70, 80, 90, 100)

LEVEL_TO_CRYSTAL: dict[int, int] = {
    15: 1,
    30: 2,
    45: 3,
    60: 4,
    70: 5,
    80: 6,
    90: 7,
    100: 8,
}

_ENHANCERS_TAG = "# arnebia_enhancers:"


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
    if gear_level not in LEVEL_VALUES:
        gear_level = 30
    char_class = str(raw.get("character_class", d.get("character_class", "auto")) or "auto").strip()
    if char_class not in CLASS_VALUES:
        char_class = "auto"
    crystal_level = int(raw.get("crystal_level", LEVEL_TO_CRYSTAL.get(gear_level, 2)) or 2)
    where_val, parsed_gang = _normalize_where(raw.get("enhance_where", d.get("enhance_where", "gang")))
    gang_name = str(raw.get("gang_name", parsed_gang or d.get("gang_name", "")) or "").strip()
    target_weapon = str(raw.get("target_weapon", d.get("target_weapon", "")) or "").strip()
    if not target_weapon:
        target_weapon = DEFAULT_WEAPONS.get((gear_level, char_class)) or "Bow of chaser"
    return {
        "name": name,
        "enabled": bool(raw.get("enabled", True)),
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
                    "breaker_shard_action", "character_class", "target_weapon"):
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
    enabled_names = [e["name"] for e in enhancers if e.get("enabled", True)]
    cfg["enhancer_chars"] = enabled_names or [e["name"] for e in enhancers]
    if cfg["enhancer_chars"] and not cfg["enhancer_char"]:
        cfg["enhancer_char"] = cfg["enhancer_chars"][0]
    return cfg


def _enhancer_runs_block(enhancers: list[dict[str, Any]]) -> str:
    lines = ["# --- ENHANCER RUNS ---"]
    active = [e for e in enhancers if e.get("enabled", True)]
    for e in active:
        lines.extend([
            f'set enhancer_char = "{e["name"]}"',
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

    out_cfg = dict(cfg)
    raw_enhancers = out_cfg.pop("enhancers", None)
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

    active = [e for e in enhancers if e.get("enabled", True)]
    if active:
        out_cfg["enhancer_char"] = active[0]["name"]
        out_cfg["enhancer_chars"] = ", ".join(e["name"] for e in active)
    elif enhancers:
        out_cfg["enhancer_char"] = enhancers[0]["name"]
        out_cfg["enhancer_chars"] = ""
    elif "enhancer_chars" in out_cfg:
        out_cfg["enhancer_chars"] = ""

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

    runs_block = _enhancer_runs_block(enhancers)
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

    def __init__(self, parent: wx.Window, current: dict[str, Any] | None = None) -> None:
        super().__init__(parent, title=_("Edit Enhancer character") if current else _("Add Enhancer character"),
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        cur = _normalize_enhancer(current) if current else None
        if cur is None:
            cur = {
                "name": "",
                "enabled": True,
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

        root = wx.BoxSizer(wx.VERTICAL)

        f1 = group(self, root, _("Enhancer Character"))
        self.name_ctrl = f1.text(_("&Enhancer character:"), cur["name"])
        self.enabled_ctrl = f1.check(_("E&nabled (include this character when running)"), cur["enabled"])

        f2 = group(self, root, _("Gear, Class and Enhancing"))
        lvl_idx = LEVEL_VALUES.index(cur["gear_level"]) if cur["gear_level"] in LEVEL_VALUES else 1
        self.gear_level = f2.choice(_("&Gear level:"), list(LEVEL_CHOICES), lvl_idx)

        cls_idx = CLASS_VALUES.index(cur["character_class"]) if cur["character_class"] in CLASS_VALUES else 0
        self.char_class = f2.choice(_("Character &class:"), list(CLASS_CHOICES), cls_idx)

        self.target_weapon = f2.text(_("&Weapon name:"), cur["target_weapon"])
        self.weapon_count = f2.number(_("&Weapons to buy per round:"), cur["weapon_count"], 1, 100)
        self.shard_count = f2.number(_("&Weapon Enhance Crystal Shards to buy per round:"), cur["shard_count"], 1, 10000)
        self.enhance_up_to = f2.number(_("&Enhance equipment up to level:"), cur["enhance_up_to"], 1, 12)
        self.keep_arnebia = f2.number(_("Arnebia to &keep on Enhancer (stop when remaining <= this):"),
                                      cur["keep_arnebia"], 0, 2000000000)

        f3 = group(self, root, _("Crafting and Enhancing Location"))
        where_idx = WHERE_VALUES.index(cur["enhance_where"]) if cur["enhance_where"] in WHERE_VALUES else 0
        self.where = f3.choice(_("Cra&ftsman location:"), list(WHERE_CHOICES), where_idx)
        self.gang_name = f3.text(_("&Gang number or name (for another gang):"), cur["gang_name"])
        self.gang_name.Enable(where_idx == 1)

        self.gear_level.Bind(wx.EVT_CHOICE, self.on_gear_or_class_changed)
        self.char_class.Bind(wx.EVT_CHOICE, self.on_gear_or_class_changed)
        self.where.Bind(wx.EVT_CHOICE, self.on_where_changed)

        ok_cancel(self, root, _("&OK"))
        self.SetSizerAndFit(root)
        self.SetMinSize(wx.Size(520, -1))
        self.Bind(wx.EVT_BUTTON, self.on_ok, id=wx.ID_OK)
        self.name_ctrl.SetFocus()
        self.fields: dict[str, Any] = {}

    def on_gear_or_class_changed(self, evt: wx.Event) -> None:
        try:
            lvl = int(self.gear_level.GetStringSelection())
        except (ValueError, TypeError):
            lvl = 30
        cls_idx = self.char_class.GetSelection()
        cls_val = CLASS_VALUES[cls_idx] if 0 <= cls_idx < len(CLASS_VALUES) else "auto"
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
        where_idx = self.where.GetSelection()
        where_val = WHERE_VALUES[where_idx] if 0 <= where_idx < len(WHERE_VALUES) else "gang"
        self.fields = {
            "name": name,
            "enabled": bool(self.enabled_ctrl.GetValue()),
            "gear_level": lvl,
            "character_class": cls_val,
            "target_weapon": self.target_weapon.GetValue().strip() or "Bow of chaser",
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
        saved_emails = sorted({em for _c, em in auto_profiles if em})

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

        self.enhancers: list[dict[str, Any]] = [dict(e) for e in (self.cfg.get("enhancers") or [])]

        if not cfg_email and auto_profiles:
            first_enh = self.enhancers[0]["name"] if self.enhancers else ""
            for c, em in auto_profiles:
                if first_enh and first_enh.casefold() in (c.casefold(), settings.profile_name(c).casefold()):
                    cfg_email = em
                    break
            if not cfg_email:
                for c, em in auto_profiles:
                    if cfg_breaker and cfg_breaker.casefold() in (c.casefold(), settings.profile_name(c).casefold()):
                        cfg_email = em
                        break
        if not cfg_email and saved_emails:
            cfg_email = saved_emails[0]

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
        self.breaker_char = f2.text(_("&Breaker character:"), cfg_breaker)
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
        return (f"{idx + 1}. {state}{e.get('name', '')} — Lv{e.get('gear_level', 30)} "
                f"{e.get('target_weapon', '')} (+{e.get('enhance_up_to', 5)}), {loc}, "
                f"keep {e.get('keep_arnebia', 20000)}")

    def _fill_enhancers(self, select: int = 0) -> None:
        self.enhancer_list.Set([self._format_enhancer(i, e) for i, e in enumerate(self.enhancers)])
        if self.enhancers:
            self.enhancer_list.SetSelection(max(0, min(select, len(self.enhancers) - 1)))

    def enhancer_context_menu(self, event: wx.ContextMenuEvent) -> None:
        pos = event.GetPosition()
        if pos != wx.DefaultPosition:
            index = self.enhancer_list.HitTest(self.enhancer_list.ScreenToClient(pos))
            self.enhancer_list.SetSelection(index)
        sel = self.enhancer_list.GetSelection()
        selected = 0 <= sel < len(self.enhancers)
        is_enabled = selected and bool(self.enhancers[sel].get("enabled", True))
        toggle_label = _("&Disable") if is_enabled else _("&Enable")
        entries: list[ContextAction] = [
            (opens(_("&Edit")), lambda e: self.edit_enhancer(self.enhancer_list.GetSelection()), selected),
            (toggle_label, lambda e: self.toggle_enhancer(self.enhancer_list.GetSelection()), selected),
            (_("&Remove"), lambda e: self.remove_enhancer(), selected),
        ]
        popup_actions(self.enhancer_list, entries)

    def edit_enhancer(self, index: int | None = None) -> None:
        if index is not None and not 0 <= index < len(self.enhancers):
            return
        with EnhancerEditor(self, self.enhancers[index] if index is not None else None) as d:
            if d.ShowModal() != wx.ID_OK:
                return
            if index is None:
                self.enhancers.append(d.fields)
                index = len(self.enhancers) - 1
            else:
                self.enhancers[index] = d.fields
            self._fill_enhancers(index)

    def toggle_enhancer(self, index: int) -> None:
        if 0 <= index < len(self.enhancers):
            self.enhancers[index]["enabled"] = not bool(self.enhancers[index].get("enabled", True))
            self._fill_enhancers(index)

    def remove_enhancer(self) -> None:
        i = self.enhancer_list.GetSelection()
        if 0 <= i < len(self.enhancers):
            self.enhancers.pop(i)
            self._fill_enhancers(i)

    def move_enhancer(self, direction: int) -> None:
        i = self.enhancer_list.GetSelection()
        target = i + direction
        if 0 <= i < len(self.enhancers) and 0 <= target < len(self.enhancers):
            self.enhancers[i], self.enhancers[target] = self.enhancers[target], self.enhancers[i]
            self._fill_enhancers(target)

    def on_account_email_changed(self, evt: wx.Event) -> None:
        email = self.account_email.GetValue().strip().casefold()
        if email:
            auto_profiles = settings.automatic_login_profiles()
            matched_char = next((c for c, em in auto_profiles if em.casefold() == email), "")
            if matched_char:
                server = settings.profile_server(matched_char)
                if server in SERVER_VALUES:
                    self.server_name.SetSelection(SERVER_VALUES.index(server))
        evt.Skip()

    def _validate_and_save(self) -> bool:
        email = self.account_email.GetValue().strip()
        if not email:
            info(self, _("Account email is required. Please enter an email."))
            self.nb.SetSelection(0)
            self.account_email.SetFocus()
            return False

        if not self.enhancers:
            info(self, _("Please add at least one Enhancer character."))
            self.nb.SetSelection(1)
            self.enhancer_list.SetFocus()
            return False

        if not any(e.get("enabled", True) for e in self.enhancers):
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

        self.enhancers = [dict(e) for e in (self.cfg.get("enhancers") or [])]
        self._fill_enhancers()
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

        enhancers = [dict(e) for e in self.enhancers if e.get("name")]
        active = [e for e in enhancers if e.get("enabled", True)]
        first = active[0] if active else (enhancers[0] if enhancers else {})
        breaker = _clean_char_name(self.breaker_char.GetValue())

        return {
            "account_email": self.account_email.GetValue().strip(),
            "server": srv_val,
            "relay_type": relay_val,
            "server_name": full_server,
            "enhancer_char": first.get("name", ""),
            "enhancer_chars": [e["name"] for e in active],
            "enhancers": enhancers,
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
