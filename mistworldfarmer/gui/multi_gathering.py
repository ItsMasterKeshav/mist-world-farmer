"""Tools, Multi Gathering: run Fishing, Mining or Collect Herbs across multiple accounts."""

from __future__ import annotations

import os
import re
from typing import Any

import wx

from .. import jsonio, paths, settings
from ..engine import gathering
from ..i18n import _
from .common import ContextAction, Dialog, buttons, error, group, labeled, ok_cancel, opens, popup_actions


SKILL_KEYS = ("auto", "Fishing", "Mining", "Collect Herbs")
DONATION_VALUES = ("off", "10000", "20000", "diamonds")


def _donation_labels() -> list[str]:
    return [
        _("Off"),
        _("10000 Arnebia"),
        _("20000 Arnebia"),
        _("20 Diamonds"),
    ]


def _known_pets() -> list[str]:
    pets: list[str] = [""]
    seen: set[str] = set()
    for prof in settings.profiles():
        data = settings.load_profile(prof)
        scan = data.get("scan") or {}
        for name in list(scan.get("pets") or []):
            s = str(name).strip()
            if s and s.casefold() not in seen:
                seen.add(s.casefold())
                pets.append(s)
        for row in list(data.get("pets") or []):
            if isinstance(row, dict):
                s = str(row.get("name") or "").strip()
                if s and s.casefold() not in seen:
                    seen.add(s.casefold())
                    pets.append(s)
    return pets


def _config_path() -> str:
    return os.path.join(paths.APP, "multi_gathering.json")


def _script_path() -> str:
    return os.path.join(paths.APP, "scripts", "multi_gathering.mwf")


def _load_zones_data() -> dict[str, Any]:
    try:
        with open(os.path.join(paths.DATA, "gathering_zones.json"), "rb") as f:
            data = jsonio.load(f)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def load_config() -> dict[str, Any]:
    try:
        with open(_config_path(), "rb") as f:
            raw = jsonio.load(f)
    except Exception:
        raw = {}
    if not isinstance(raw, dict):
        raw = {}
    accounts = raw.get("accounts")
    if not isinstance(accounts, list):
        accounts = []
    norm_accounts: list[dict[str, Any]] = []
    for row in accounts:
        if not isinstance(row, dict):
            continue
        name = str(row.get("name") or "").strip()
        if not name:
            continue
        don = str(row.get("donation") or "off")
        if don not in DONATION_VALUES:
            don = "off"
        norm_accounts.append({
            "name": name,
            "skill": str(row.get("skill") or "auto"),
            "own_gang": bool(row.get("own_gang", raw.get("own_gang", True))),
            "allied_gang": bool(row.get("allied_gang", False)),
            "allied_name": str(row.get("allied_name") or ""),
            "other_gang": bool(row.get("other_gang", False)),
            "other_name": str(row.get("other_name") or ""),
            "place": str(row.get("place") or ""),
            "zone": str(row.get("zone") or ""),
            "x": int(row.get("x") or 0),
            "y": int(row.get("y") or 0),
            "daily_chores": bool(row.get("daily_chores", False)),
            "bank": bool(row.get("bank", False)),
            "pet_rebirth": bool(row.get("pet_rebirth", False)),
            "pet": str(row.get("pet") or ""),
            "donation": don,
            "construction": bool(row.get("construction", False)),
            "build_highlands": bool(row.get("build_highlands", True)),
            "feed": bool(row.get("feed", False)),
        })
    return {
        "email": str(raw.get("email") or ""),
        "server": str(raw.get("server") or "S2"),
        "relay": str(raw.get("relay") or "direct"),
        "accounts": norm_accounts,
        "outside": bool(raw.get("outside", True)),
        "stop_vitality": int(raw.get("stop_vitality", 0) or 0),
        "sell": bool(raw.get("sell", True)),
        "use_black_gold": bool(raw.get("use_black_gold", True)),
        "minutes": int(raw.get("minutes", 0) or 0),
    }


def save_config(cfg: dict[str, Any]) -> None:
    os.makedirs(paths.APP, exist_ok=True)
    jsonio.save(_config_path(), cfg)


def write_script(cfg: dict[str, Any]) -> str:
    path = _script_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    email = str(cfg.get("email") or "").strip()
    server = "S1" if str(cfg.get("server") or "").upper() == "S1" else "S2"
    relay = "relay" if str(cfg.get("relay") or "").lower() == "relay" else "direct"
    lines = [
        "# Multi Gathering Script (generated from Tools -> Multi Gathering)",
        f'set account_email = "{email}"',
        f'set server = "{server}"',
        f'set relay_type = "{relay}"',
        f'set server_name = "{server}"',
        "",
    ]
    accounts = cfg.get("accounts") or []
    for idx, acc in enumerate(accounts):
        name = str(acc.get("name") or "").strip()
        if not name:
            continue
        lines.extend([
            f'set multi_gather_slot = "{idx}"',
            f'switch_character "{name}"',
            f'say Starting gathering for {name}',
        ])
        has_gang_chores = bool(acc.get("own_gang")) and (
            (acc.get("donation") or "off") != "off"
            or bool(acc.get("construction"))
            or bool(acc.get("feed"))
        )
        if acc.get("daily_chores") or has_gang_chores:
            lines.append("chores")
        lines.extend([
            "gather",
            f'say Finished gathering for {name}',
            "",
        ])
    lines.append("say All multi gathering accounts finished!")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return path


def _maps_for_skill(skill: str, zones_data: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Return (map_keys, display_labels) for the selected skill."""
    keys = [""]
    labels = [_("Auto (Best for this character)")]
    skills = gathering.SKILL_NAMES if skill == "auto" else (skill,)
    seen: set[tuple[str, int]] = set()
    for sk in skills:
        prefix = f"[{_(sk)}] " if skill == "auto" else ""
        sk_maps = zones_data.get(sk)
        if not isinstance(sk_maps, dict):
            continue
        for mid_str, info in sk_maps.items():
            try:
                mid = int(mid_str)
            except (TypeError, ValueError):
                continue
            if (sk, mid) in seen:
                continue
            seen.add((sk, mid))
            mname = str(info.get("name") or mid_str) if isinstance(info, dict) else mid_str
            keys.append(f"map:{mid}")
            labels.append(f"{prefix}{mname} ({mid})")
    return keys, labels


def _extract_map_id(place_key: str) -> int | None:
    if not place_key:
        return None
    if place_key.startswith("map:"):
        try:
            return int(place_key.split(":", 1)[1])
        except ValueError:
            return None
    m = re.search(r"\((\d+)\)", place_key)
    return int(m.group(1)) if m else None


def _zones_for_map(skill: str, place_key: str, zones_data: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Return (zone_keys, display_labels) for the selected (skill, map)."""
    keys = [""]
    labels = [_("Auto (Any zone)")]
    mid = _extract_map_id(place_key)
    if mid is None:
        return keys, labels
    skills = gathering.SKILL_NAMES if skill == "auto" else (skill,)
    seen: set[str] = set()
    for sk in skills:
        entry = (zones_data.get(sk) or {}).get(str(mid))
        if not isinstance(entry, dict):
            continue
        for z in entry.get("zones") or []:
            zname = str(z.get("name") or "").strip()
            if not zname or zname.casefold() in seen:
                continue
            seen.add(zname.casefold())
            keys.append(zname)
            labels.append(zname)
    return keys, labels


def _default_account() -> dict[str, Any]:
    return {
        "name": "",
        "skill": "auto",
        "own_gang": True,
        "allied_gang": False,
        "allied_name": "",
        "other_gang": False,
        "other_name": "",
        "place": "",
        "zone": "",
        "x": 0,
        "y": 0,
        "daily_chores": False,
        "bank": False,
        "pet_rebirth": False,
        "pet": "",
        "donation": "off",
        "construction": False,
        "build_highlands": True,
        "feed": False,
    }


def _skill_labels() -> list[str]:
    return [
        _("Auto (Character's own)"),
        _("Fishing"),
        _("Mining"),
        _("Collect Herbs"),
    ]


class AccountEditor(Dialog):
    """Modal dialog to add or edit a single Multi Gathering account."""

    def __init__(self, parent: wx.Window | None, zones_data: dict[str, Any],
                 row: dict[str, Any] | None = None) -> None:
        super().__init__(parent, title=_("Account Settings"))
        self.zones_data = zones_data
        acc = dict(_default_account(), **(row or {}))
        self.fields: dict[str, Any] = {}

        box = wx.BoxSizer(wx.VERTICAL)
        f_top = group(self, box, _("Account and Daily Chores"))
        self.name_ctrl = f_top.text(_("&Character name:"), acc["name"])
        self.daily_chores_ctrl = f_top.check(_("&Daily chores before gathering"), bool(acc.get("daily_chores", False)))

        self.chores_panel = wx.Panel(self)
        c_box = wx.BoxSizer(wx.VERTICAL)
        fc = group(self.chores_panel, c_box, _("Daily Chores Options"))
        self.bank_ctrl = fc.check(_("&Claim Bank diamonds"), bool(acc.get("bank", False)))
        self.pet_rebirth_ctrl = fc.check(_("&Pet rebirth (2 free times)"), bool(acc.get("pet_rebirth", False)))
        pets = _known_pets()
        pet_val = str(acc.get("pet") or "")
        if pet_val and pet_val not in pets:
            pets.append(pet_val)
        self.pet_ctrl = fc.combo(_("Pe&t name (blank = auto):"), pet_val, pets)
        self.chores_panel.SetSizer(c_box)
        box.Add(self.chores_panel, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 6)

        f = group(self, box, _("Gathering and Gangs"))
        sk = acc["skill"] if acc["skill"] in SKILL_KEYS else "auto"
        self.skill_ctrl = f.choice(_("&Skill:"), _skill_labels(), SKILL_KEYS.index(sk))

        self.own_ctrl = f.check(_("&Own gang"), bool(acc["own_gang"]))
        self.own_gang_panel = wx.Panel(self)
        og_box = wx.BoxSizer(wx.VERTICAL)
        fog = group(self.own_gang_panel, og_box, _("Own Gang Chores"))
        don = str(acc.get("donation") or "off")
        don_idx = DONATION_VALUES.index(don) if don in DONATION_VALUES else 0
        self.donation_ctrl = fog.choice(_("Gang &donation:"), _donation_labels(), don_idx)
        self.construction_ctrl = fog.check(_("Gang &construction"), bool(acc.get("construction", False)))
        self.highlands_ctrl = fog.check(_("Build gang &highlands"), bool(acc.get("build_highlands", True)))
        self.feed_ctrl = fog.check(_("Feed Animal &Shed (breed beast)"), bool(acc.get("feed", False)))
        self.own_gang_panel.SetSizer(og_box)
        box.Add(self.own_gang_panel, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 4)

        f_other_gangs = group(self, box, _("Other Gangs"))
        self.allied_ctrl = f_other_gangs.check(_("&Allied gang"), bool(acc["allied_gang"]))
        self.allied_panel = wx.Panel(self)
        ap_box = wx.BoxSizer(wx.VERTICAL)
        f_allied = group(self.allied_panel, ap_box, _("Allied Gang"))
        self.allied_name_ctrl = f_allied.text(_("Allied gang &name:"), str(acc["allied_name"]))
        self.allied_panel.SetSizer(ap_box)
        box.Add(self.allied_panel, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 4)

        f_other_hdr = group(self, box, _("Other Gang and Outside Place"))
        self.other_ctrl = f_other_hdr.check(_("O&ther gang"), bool(acc["other_gang"]))
        self.other_panel = wx.Panel(self)
        op_box = wx.BoxSizer(wx.VERTICAL)
        f_other = group(self.other_panel, op_box, _("Other Gang"))
        self.other_name_ctrl = f_other.text(_("Other &gang name:"), str(acc["other_name"]))
        self.other_panel.SetSizer(op_box)
        box.Add(self.other_panel, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 4)

        f_out = group(self, box, _("Outside Place"))
        self.map_keys, map_labels = _maps_for_skill(sk, self.zones_data)
        self.map_ctrl = f_out.choice(_("Outside &map:"), map_labels,
                                     self.map_keys.index(acc["place"]) if acc["place"] in self.map_keys else 0)
        chosen_map_key = self.map_keys[self.map_ctrl.GetSelection()] if self.map_ctrl.GetSelection() >= 0 else ""

        self.zone_keys, zone_labels = _zones_for_map(sk, chosen_map_key, self.zones_data)
        self.zone_ctrl = f_out.choice(_("&Zone:"), zone_labels,
                                      self.zone_keys.index(acc["zone"]) if acc["zone"] in self.zone_keys else 0)

        self.x_ctrl = f_out.number(_("&X coordinate (0 = auto):"), int(acc.get("x") or 0), 0, 9999)
        self.y_ctrl = f_out.number(_("&Y coordinate (0 = auto):"), int(acc.get("y") or 0), 0, 9999)

        self.own_ctrl.Bind(wx.EVT_CHECKBOX, lambda e: self._sync_gang())
        self.allied_ctrl.Bind(wx.EVT_CHECKBOX, lambda e: self._sync_gang())
        self.other_ctrl.Bind(wx.EVT_CHECKBOX, lambda e: self._sync_gang())
        self.skill_ctrl.Bind(wx.EVT_CHOICE, lambda e: self._on_skill_changed())
        self.map_ctrl.Bind(wx.EVT_CHOICE, lambda e: self._on_map_changed())
        self.daily_chores_ctrl.Bind(wx.EVT_CHECKBOX, lambda e: self._sync_chores())
        self.pet_rebirth_ctrl.Bind(wx.EVT_CHECKBOX, lambda e: self._sync_chores())
        self.construction_ctrl.Bind(wx.EVT_CHECKBOX, lambda e: self._sync_gang())
        self._sync_gang()
        self._sync_chores()

        ok_cancel(self, box)
        self.SetSizerAndFit(box)
        self.Bind(wx.EVT_BUTTON, self.on_ok, id=wx.ID_OK)
        self.name_ctrl.SetFocus()

    def _sync_gang(self) -> None:
        show_own = self.own_ctrl.GetValue()
        show_allied = self.allied_ctrl.GetValue()
        show_other = self.other_ctrl.GetValue()
        self.own_gang_panel.Show(show_own)
        self.highlands_ctrl.Enable(show_own and self.construction_ctrl.GetValue())
        self.allied_panel.Show(show_allied)
        self.allied_name_ctrl.Enable(show_allied)
        self.other_panel.Show(show_other)
        self.other_name_ctrl.Enable(show_other)
        if self.GetSizer() is not None:
            self.Layout()
            self.Fit()

    def _sync_chores(self) -> None:
        show = self.daily_chores_ctrl.GetValue()
        self.chores_panel.Show(show)
        self.pet_ctrl.Enable(show and self.pet_rebirth_ctrl.GetValue())
        if self.GetSizer() is not None:
            self.Layout()
            self.Fit()

    def _on_skill_changed(self) -> None:
        sk_idx = self.skill_ctrl.GetSelection()
        sk = SKILL_KEYS[sk_idx] if 0 <= sk_idx < len(SKILL_KEYS) else "auto"
        old_map_idx = self.map_ctrl.GetSelection()
        old_map = self.map_keys[old_map_idx] if 0 <= old_map_idx < len(self.map_keys) else ""
        new_keys, new_labels = _maps_for_skill(sk, self.zones_data)
        self.map_keys = new_keys
        self.map_ctrl.Set(new_labels)
        self.map_ctrl.SetSelection(new_keys.index(old_map) if old_map in new_keys else 0)
        self._on_map_changed()

    def _on_map_changed(self) -> None:
        sk_idx = self.skill_ctrl.GetSelection()
        sk = SKILL_KEYS[sk_idx] if 0 <= sk_idx < len(SKILL_KEYS) else "auto"
        map_idx = self.map_ctrl.GetSelection()
        map_key = self.map_keys[map_idx] if 0 <= map_idx < len(self.map_keys) else ""
        old_z_idx = self.zone_ctrl.GetSelection()
        old_z = self.zone_keys[old_z_idx] if 0 <= old_z_idx < len(self.zone_keys) else ""
        z_keys, z_labels = _zones_for_map(sk, map_key, self.zones_data)
        self.zone_keys = z_keys
        self.zone_ctrl.Set(z_labels)
        self.zone_ctrl.SetSelection(z_keys.index(old_z) if old_z in z_keys else 0)

    def on_ok(self, _evt: wx.Event) -> None:
        name = self.name_ctrl.GetValue().strip()
        if not name:
            error(self, _("Please enter a character name."))
            self.name_ctrl.SetFocus()
            return
        sk_idx = self.skill_ctrl.GetSelection()
        sk = SKILL_KEYS[sk_idx] if 0 <= sk_idx < len(SKILL_KEYS) else "auto"
        m_idx = self.map_ctrl.GetSelection()
        place = self.map_keys[m_idx] if 0 <= m_idx < len(self.map_keys) else ""
        z_idx = self.zone_ctrl.GetSelection()
        zone = self.zone_keys[z_idx] if 0 <= z_idx < len(self.zone_keys) else ""
        don_idx = self.donation_ctrl.GetSelection()
        don = DONATION_VALUES[don_idx] if 0 <= don_idx < len(DONATION_VALUES) else "off"
        self.fields = {
            "name": name,
            "skill": sk,
            "own_gang": self.own_ctrl.GetValue(),
            "allied_gang": self.allied_ctrl.GetValue(),
            "allied_name": self.allied_name_ctrl.GetValue().strip(),
            "other_gang": self.other_ctrl.GetValue(),
            "other_name": self.other_name_ctrl.GetValue().strip(),
            "place": place,
            "zone": zone,
            "x": int(self.x_ctrl.GetValue()),
            "y": int(self.y_ctrl.GetValue()),
            "daily_chores": self.daily_chores_ctrl.GetValue(),
            "bank": self.bank_ctrl.GetValue(),
            "pet_rebirth": self.pet_rebirth_ctrl.GetValue(),
            "pet": self.pet_ctrl.GetValue().strip(),
            "donation": don,
            "construction": self.construction_ctrl.GetValue(),
            "build_highlands": self.highlands_ctrl.GetValue(),
            "feed": self.feed_ctrl.GetValue(),
        }
        self.EndModal(wx.ID_OK)


class MultiGatheringDialog(wx.Dialog):
    """Configure and start Multi Gathering across multiple accounts (General + Accounts tabs)."""

    def __init__(self, parent: wx.Window) -> None:
        super().__init__(parent, title=_("Multi Gathering"))
        self.cfg = load_config()
        self.zones_data = _load_zones_data()
        self.accounts: list[dict[str, Any]] = [dict(a) for a in self.cfg["accounts"]]
        root = wx.BoxSizer(wx.VERTICAL)
        self.nb = wx.Notebook(self)

        # --- Tab 1: General (Email, Server, Line, Global Options) ---
        tab_gen = wx.Panel(self.nb)
        g_box = wx.BoxSizer(wx.VERTICAL)

        f_acc = group(tab_gen, g_box, _("Account and Connection"))
        saved_emails = sorted({em for _k, em in settings.automatic_login_profiles() if em})
        email_val = self.cfg["email"] or (saved_emails[0] if saved_emails else "")
        self.email = f_acc.combo(_("&Account / Email:"), email_val, saved_emails)
        srv_idx = 1 if self.cfg["server"].upper() == "S1" else 0
        self.server = f_acc.choice(_("&Server:"), [_("S2"), _("S1")], srv_idx)
        rel_idx = 1 if self.cfg["relay"].lower() == "relay" else 0
        self.relay = f_acc.choice(_("Connection &Line:"), [_("Direct"), _("Relay")], rel_idx)

        f_opt = group(tab_gen, g_box, _("Outside / Vitality and General"))
        self.outside = f_opt.check(_("Gather &outside using Vitality after gang finishes"), self.cfg["outside"])
        self.stop_vitality = f_opt.number(_("Stop when &Vitality is down to (0 = until it runs out):"),
                                          self.cfg["stop_vitality"], 0, 100000)
        self.sell = f_opt.check(_("&Sell gathered items to the Buyer"), self.cfg["sell"])
        self.use_black_gold = f_opt.check(_("Use &Black Gold Teleportation Stones (uncheck to walk)"),
                                          self.cfg["use_black_gold"])
        self.minutes = f_opt.number(_("Max &minutes per character (0 = no limit):"),
                                    self.cfg["minutes"], 0, 1440)

        tab_gen.SetSizer(g_box)
        self.nb.AddPage(tab_gen, _("General"))

        # --- Tab 2: Accounts (Add / Edit / Remove / Reorder) ---
        tab_acc = wx.Panel(self.nb)
        a_box = wx.BoxSizer(wx.VERTICAL)
        self.acc_list = labeled(tab_acc, a_box, _("A&ccounts in execution order:"),
                                lambda w: wx.ListBox(w, size=wx.Size(-1, 220)), 1)
        buttons(tab_acc, a_box,
                (opens(_("&Add")), lambda e: self.edit_account()),
                (opens(_("&Edit")), lambda e: self.edit_account(self.acc_list.GetSelection())),
                (_("&Remove"), lambda e: self.remove_account()))
        buttons(tab_acc, a_box,
                (_("Move &up"), lambda e: self.move_account(-1)),
                (_("Move &down"), lambda e: self.move_account(1)))
        self.acc_list.Bind(wx.EVT_LISTBOX_DCLICK, lambda e: self.edit_account(self.acc_list.GetSelection()))
        self.acc_list.Bind(wx.EVT_CONTEXT_MENU, self.context_menu)
        tab_acc.SetSizer(a_box)
        self.nb.AddPage(tab_acc, _("Accounts"))
        self._fill_accounts()

        root.Add(self.nb, 1, wx.EXPAND | wx.ALL, 8)

        btns = wx.BoxSizer(wx.HORIZONTAL)
        start_btn = wx.Button(self, label=_("&Start"))
        save_btn = wx.Button(self, wx.ID_OK, _("&Save"))
        cancel_btn = wx.Button(self, wx.ID_CANCEL, _("Cancel"))
        start_btn.Bind(wx.EVT_BUTTON, self.on_start)
        save_btn.Bind(wx.EVT_BUTTON, self.on_save)
        btns.Add(start_btn, 0, wx.RIGHT, 8)
        btns.Add(save_btn, 0, wx.RIGHT, 8)
        btns.Add(cancel_btn, 0)
        root.Add(btns, 0, wx.ALL | wx.ALIGN_RIGHT, 10)

        self.SetSizerAndFit(root)
        self.SetMinSize(wx.Size(640, 560))
        self.email.SetFocus()

    def _format_account(self, idx: int, acc: dict[str, Any]) -> str:
        sk = acc.get("skill") or "auto"
        sk_label = _skill_labels()[SKILL_KEYS.index(sk)] if sk in SKILL_KEYS else sk
        place = acc.get("place") or ""
        if place:
            map_keys, map_labels = _maps_for_skill(sk if sk in SKILL_KEYS else "auto", self.zones_data)
            place_label = map_labels[map_keys.index(place)] if place in map_keys else place
        else:
            place_label = _("Auto map")
        zone = acc.get("zone") or ""
        loc = f"{place_label} / {zone}" if zone else place_label
        chores_tag = _("; Chores") if acc.get("daily_chores") else ""
        return f"{idx + 1}. {acc.get('name', '')} — {sk_label}; {loc}{chores_tag}"

    def _fill_accounts(self, select: int = 0) -> None:
        self.acc_list.Set([self._format_account(i, acc) for i, acc in enumerate(self.accounts)])
        if self.accounts:
            self.acc_list.SetSelection(max(0, min(select, len(self.accounts) - 1)))

    def context_menu(self, event: wx.ContextMenuEvent) -> None:
        pos = event.GetPosition()
        if pos != wx.DefaultPosition:
            index = self.acc_list.HitTest(self.acc_list.ScreenToClient(pos))
            self.acc_list.SetSelection(index)
        selected = 0 <= self.acc_list.GetSelection() < len(self.accounts)
        entries: list[ContextAction] = [
            (opens(_("&Edit")), lambda e: self.edit_account(self.acc_list.GetSelection()), selected),
            (_("&Remove"), lambda e: self.remove_account(), selected),
        ]
        popup_actions(self.acc_list, entries)

    def edit_account(self, index: int | None = None) -> None:
        if index is not None and not 0 <= index < len(self.accounts):
            return
        with AccountEditor(self, self.zones_data, self.accounts[index] if index is not None else None) as d:
            if d.ShowModal() != wx.ID_OK:
                return
            if index is None:
                self.accounts.append(d.fields)
                index = len(self.accounts) - 1
            else:
                self.accounts[index] = d.fields
            self._fill_accounts(index)

    def remove_account(self) -> None:
        i = self.acc_list.GetSelection()
        if 0 <= i < len(self.accounts):
            self.accounts.pop(i)
            self._fill_accounts(i)

    def move_account(self, direction: int) -> None:
        i = self.acc_list.GetSelection()
        target = i + direction
        if 0 <= i < len(self.accounts) and 0 <= target < len(self.accounts):
            self.accounts[i], self.accounts[target] = self.accounts[target], self.accounts[i]
            self._fill_accounts(target)

    def _collect_and_save(self, require_accounts: bool) -> dict[str, Any] | None:
        email = self.email.GetValue().strip()
        if require_accounts and not email:
            error(self, _("Please enter the Account / Email."))
            self.nb.SetSelection(0)
            self.email.SetFocus()
            return None
        if require_accounts and not self.accounts:
            error(self, _("Please add at least one account."))
            self.nb.SetSelection(1)
            self.acc_list.SetFocus()
            return None
        cfg: dict[str, Any] = {
            "email": email,
            "server": "S1" if self.server.GetSelection() == 1 else "S2",
            "relay": "relay" if self.relay.GetSelection() == 1 else "direct",
            "accounts": [dict(a) for a in self.accounts],
            "outside": self.outside.GetValue(),
            "stop_vitality": self.stop_vitality.GetValue(),
            "sell": self.sell.GetValue(),
            "use_black_gold": self.use_black_gold.GetValue(),
            "minutes": self.minutes.GetValue(),
        }
        save_config(cfg)
        write_script(cfg)
        return cfg

    def on_save(self, _evt: wx.CommandEvent) -> None:
        if self._collect_and_save(require_accounts=False) is not None:
            self.EndModal(wx.ID_OK)

    def on_start(self, _evt: wx.CommandEvent) -> None:
        if self._collect_and_save(require_accounts=True) is None:
            return
        parent = self.GetParent()
        self.EndModal(wx.ID_OK)
        if parent is not None and hasattr(parent, "start"):
            parent.start(item=("script", "multi_gathering"))
