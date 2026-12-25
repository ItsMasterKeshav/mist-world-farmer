"""Tools, Events: select and configure seasonal and special events and gift exchanges."""
from __future__ import annotations

import json
import os
import re
from typing import Any, Sequence

import wx

from .. import paths, settings
from ..engine import dungeon, events
from ..i18n import _
from .common import ContextAction, Dialog, Form, error, group, labeled, ok_cancel, opens, page, popup_actions, tabs, with_code
from .common import buttons as make_buttons
from .crafting import CHECK, START
from .dungeon import SOURCE_LABELS, WHEN_SHORT

_EVENT_ACCOUNTS_TAG = "# event_accounts:"


def _chars_for_email(email: str, auto_profiles: Sequence[tuple[str, str]]) -> list[str]:
    target = (email or "").strip().casefold()
    if not target:
        return []
    seen: dict[str, str] = {}
    for prof, em in auto_profiles:
        if (em or "").strip().casefold() == target:
            cname = settings.profile_name(prof)
            if cname and cname.casefold() not in seen:
                seen[cname.casefold()] = cname
    return sorted(seen.values(), key=str.casefold)


def _saved_emails(auto_profiles: Sequence[tuple[str, str]], extra: Sequence[str] = ()) -> list[str]:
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


def _normalize_event_account(item: Any, default_email: str = "", default_server: str = "S2",
                             default_relay: str = "direct") -> dict[str, Any] | None:
    if isinstance(item, str):
        name = item.strip()
        if not name:
            return None
        raw: dict[str, Any] = {"name": name}
    elif isinstance(item, dict):
        name = str(item.get("name") or item.get("char") or "").strip()
        if not name:
            return None
        raw = item
    else:
        return None
    srv = str(raw.get("server") or default_server or "S2").strip().upper()
    if srv not in ("S1", "S2"):
        srv = "S2"
    rel = str(raw.get("relay") or default_relay or "direct").strip().lower()
    if rel not in ("direct", "relay"):
        rel = "direct"
    return {
        "name": name,
        "email": str(raw.get("email") or default_email or "").strip(),
        "server": srv,
        "relay": rel,
        "enabled": bool(raw.get("enabled", True)),
    }


def _multi_events_path() -> str:
    return os.path.join(paths.APP, "scripts", "multi_events.mwf")


def _load_multi_events() -> list[dict[str, Any]]:
    path = _multi_events_path()
    if not os.path.exists(path):
        return []
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return []
    email, server, relay = "", "S2", "direct"
    m = re.search(r'^set\s+account_email\s*=\s*"([^"]*)"', text, re.M)
    if m:
        email = m.group(1).strip()
    m = re.search(r'^set\s+server\s*=\s*"([^"]*)"', text, re.M)
    if m and m.group(1) in ("S2", "S1"):
        server = m.group(1)
    m = re.search(r'^set\s+relay_type\s*=\s*"([^"]*)"', text, re.M)
    if m and m.group(1) in ("direct", "relay"):
        relay = m.group(1)

    m_json = re.search(r'^\s*' + re.escape(_EVENT_ACCOUNTS_TAG) + r'\s*(.+)$', text, re.M)
    if m_json:
        try:
            loaded = json.loads(m_json.group(1).strip())
            if isinstance(loaded, list):
                out = []
                for entry in loaded:
                    norm = _normalize_event_account(entry, email, server, relay)
                    if norm is not None:
                        out.append(norm)
                return out
        except Exception:
            pass

    out_legacy: list[dict[str, Any]] = []
    for i in range(8):
        m = re.search(r'^set\s+char_%d\s*=\s*"([^"]*)"' % (i + 1), text, re.M)
        if m and m.group(1).strip():
            norm = _normalize_event_account(m.group(1).strip(), email, server, relay)
            if norm is not None:
                out_legacy.append(norm)
    return out_legacy


def _save_multi_events(accounts: list[dict[str, Any]], event_key: str = "thanksgiving",
                       default_email: str = "") -> str:
    path = _multi_events_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    cmd = "christmas_event" if event_key == "christmas" else "events"
    norm_accounts = [a for a in (_normalize_event_account(x, default_email=default_email) for x in accounts) if a is not None]
    active = [a for a in norm_accounts if a.get("enabled", True)]
    first = active[0] if active else (norm_accounts[0] if norm_accounts else {"email": default_email, "server": "S2", "relay": "direct"})
    top_email = default_email or first.get("email", "")
    lines = [
        f"{_EVENT_ACCOUNTS_TAG} {json.dumps(norm_accounts, ensure_ascii=False)}",
        "# ============================================================",
        "# Multi-Account Events Script",
        "# ============================================================",
        f'set account_email = "{top_email}"',
        f'set server = "{first.get("server", "S2")}"',
        f'set relay_type = "{first.get("relay", "direct")}"',
        f'set server_name = "{first.get("server", "S2")}"',
        f'set event_key = "{event_key}"',
        "",
    ]
    for a in active:
        srv_full = a["server"] if a["relay"] == "direct" else f'{a["server"]}_relay'
        acc_email = a["email"] or top_email
        if acc_email:
            lines.append(f'set account_email = "{acc_email}"')
        lines.extend([
            f'set server = "{a["server"]}"',
            f'set relay_type = "{a["relay"]}"',
            f'set server_name = "{srv_full}"',
            f'login "{a["name"]}"',
            f'switch_character "{a["name"]}"',
            f'say Starting Events ({event_key}) for {a["name"]}...',
            f"{cmd}",
            f'say Finished Events for {a["name"]}.',
            "",
        ])
    lines.append("say All configured accounts completed Events!")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return path


class EventAccountEditor(Dialog):
    """Add or edit one character for Multi-Account Events."""

    def __init__(self, parent: wx.Window, current: dict[str, Any] | None = None,
                 auto_profiles: Sequence[tuple[str, str]] = (),
                 email: str = "") -> None:
        super().__init__(parent, title=_("Edit Event Account") if current else _("Add Event Account"),
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.auto_profiles = list(auto_profiles)
        cur = _normalize_event_account(current, default_email=email) if current else {
            "name": "",
            "email": email,
            "server": "S2",
            "relay": "direct",
            "enabled": True,
        }
        if cur is None:
            cur = {"name": "", "email": email, "server": "S2", "relay": "direct", "enabled": True}

        self.email = (email or cur.get("email") or "").strip()
        char_choices = _chars_for_email(self.email, self.auto_profiles)

        root = wx.BoxSizer(wx.VERTICAL)
        f1 = group(self, root, _("Character"))
        self.name_ctrl = f1.combo(_("&Character name:"), cur["name"], char_choices)
        self.server_ctrl = f1.choice(_("&Server:"), ["S2", "S1"], 0 if cur["server"] == "S2" else 1)
        self.relay_ctrl = f1.choice(_("C&onnection:"), ["direct", "relay"], 0 if cur["relay"] == "direct" else 1)
        self.enabled_ctrl = f1.check(_("E&nabled (include when running)"), cur["enabled"])

        ok_cancel(self, root, _("&OK"))
        self.SetSizerAndFit(root)
        self.SetMinSize(wx.Size(420, -1))
        self.Bind(wx.EVT_BUTTON, self._on_ok, id=wx.ID_OK)
        self.name_ctrl.SetFocus()
        self.fields: dict[str, Any] = {}
        self.fields_list: list[dict[str, Any]] = []

    def _on_ok(self, _evt: wx.CommandEvent) -> None:
        name = self.name_ctrl.GetValue().strip()
        if not name:
            error(self, _("Please enter or select a character name."))
            self.name_ctrl.SetFocus()
            return
        srv = "S2" if self.server_ctrl.GetSelection() == 0 else "S1"
        rel = "direct" if self.relay_ctrl.GetSelection() == 0 else "relay"
        enabled = bool(self.enabled_ctrl.GetValue())
        self.fields = {
            "name": name,
            "email": self.email,
            "server": srv,
            "relay": rel,
            "enabled": enabled,
        }
        self.fields_list = [self.fields]
        self.EndModal(wx.ID_OK)


class EventsDialog(Dialog):
    def __init__(self, parent: wx.Window, character: str) -> None:
        super().__init__(parent, title=_("{tool} - {name}", tool=_("Events"),
                                         name=settings.profile_display(character)),
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.character = character
        self.p = settings.load_profile(character)
        self.cfg = events.config(self.p)
        self.auto_profiles = settings.automatic_login_profiles()
        self.multi_accounts: list[dict[str, Any]] = _load_multi_events()

        root = wx.BoxSizer(wx.VERTICAL)
        nb = tabs(self)

        # Tab 1: Event
        panel_event, box_event = page(nb, _("Event"))
        f_event = Form(panel_event)

        event_keys = list(events.EVENTS)
        event_labels = [events.label(k) for k in event_keys]
        cur_idx = event_keys.index(self.cfg.get("event", "thanksgiving")) if self.cfg.get("event") in event_keys else 0

        self.event_choice = f_event.choice(_("&Event:"), event_labels, cur_idx)
        cur_email = str(self.cfg.get("email") or "").strip()
        if not cur_email:
            cur_email = next((a.get("email", "").strip() for a in self.multi_accounts if a.get("email")), "")
        if not cur_email:
            cur_email = next((em.strip() for prof, em in self.auto_profiles if prof == character and em.strip()), "")
        email_choices = _saved_emails(self.auto_profiles, [cur_email, *[a.get("email", "") for a in self.multi_accounts]])
        if not cur_email and email_choices:
            cur_email = email_choices[0]
        self.email_ctrl = f_event.combo(_("Account &Email:"), cur_email, email_choices)
        self.enabled_check = f_event.check(_("&Enable this event"), self.cfg.get("enabled", True))
        self.entries_spin = f_event.number(_("Event &entries (times to run):"), int(self.cfg.get("entries", 1)), 1, 99)

        mode_keys = list(events.HUNT_MODES)
        cur_mode = self.cfg.get("hunt_mode", "exchange")
        cur_mode_idx = mode_keys.index(cur_mode) if cur_mode in mode_keys else 0
        self.hunt_mode_choice = f_event.choice(_("Hunt &until:"),
                                               [_(events.HUNT_MODE_LABELS[k]) for k in mode_keys],
                                               cur_mode_idx)

        self.auto_exchange_check = f_event.check(_("&Automatically redeem gifts at Activity Envoy"),
                                                 self.cfg.get("auto_exchange", True))
        self.skip_big_mobs_check = f_event.check(_("&Skip monsters with HP over:"),
                                                 self.cfg.get("skip_big_mobs", True))
        self.max_mob_hp_spin = f_event.number(_("Maximum &monster HP:"),
                                              int(self.cfg.get("max_mob_hp", 40000)),
                                              1000, 99999999)
        self.max_mob_hp_spin.Enable(self.skip_big_mobs_check.GetValue())
        self.skip_big_mobs_check.Bind(wx.EVT_CHECKBOX,
                                      lambda e: self.max_mob_hp_spin.Enable(self.skip_big_mobs_check.GetValue()))

        known_pets: list[dict[str, Any]] = self.p.get("pets") or []
        self.pet_names = [str(x["name"]) for x in known_pets if x.get("name")]
        cur_pet = str(self.cfg.get("pet") or "")
        if cur_pet and cur_pet != events.NO_PET and cur_pet not in self.pet_names:
            self.pet_names.append(cur_pet)
        self.pet_choice = f_event.choice(
            _("&Pet:"),
            [_("The pets ticked in Character, Settings (else the one out)"), _("No pet")] + self.pet_names,
            1 if cur_pet == events.NO_PET else self.pet_names.index(cur_pet) + 2 if cur_pet else 0,
        )

        today_status = _("Today: already done (2/2)") if events.done_today(character) else _("Today: available (not 2/2 yet)")
        f_event.readonly(_("Status:"), today_status, lines=1)
        self.desc_ctrl = f_event.readonly(_("Description:"), "", lines=4)
        box_event.Add(f_event.grid, 1, wx.EXPAND)
        make_buttons(panel_event, box_event, (opens(_("Add &Email")), self.on_add_email))
        self.event_choice.Bind(wx.EVT_CHOICE, self._on_event_changed)

        # Tab 2: Exchange
        self.panel_ex, box_ex = page(nb, _("Exchange"))
        self.f_ex = group(self.panel_ex, box_ex, _("Gifts to redeem with turkeys (up to 2 times a day each)"))

        cur_ex: dict[str, dict[str, Any]] = self.cfg.get("exchange", {})
        self.exchange_controls: dict[str, tuple[wx.CheckBox, wx.SpinCtrl]] = {}
        self.exchange_labels: dict[str, wx.StaticText] = {}

        for key, info in events.EXCHANGES.items():
            name = events.item_name(key)
            item_cfg = cur_ex.get(key, {})
            is_enabled = bool(item_cfg.get("enabled", False))
            cost_val = int(item_cfg.get("cost", info["default_cost"]))

            chk = self.f_ex.check(_("Redeem {item}", item=name), is_enabled)
            spin = self.f_ex.number(_("Turkeys required for {item}:", item=name), cost_val, 1, 999)
            lbl_item = self.f_ex.grid.FindItem(spin)
            if lbl_item is not None:
                row_idx, _col = self.f_ex.grid.GetItemPosition(spin)
                txt_item = self.f_ex.grid.FindItemAtPosition(wx.GBPosition(row_idx, 0))
                if txt_item is not None and isinstance(txt_item.GetWindow(), wx.StaticText):
                    self.exchange_labels[key] = txt_item.GetWindow()
            spin.Enable(is_enabled)
            chk.Bind(wx.EVT_CHECKBOX, lambda e, s=spin, c=chk: (s.Enable(c.GetValue()), self._rebuild_after_tab()))
            self.exchange_controls[key] = (chk, spin)

        # Tab 3: Supplies
        panel_sup, box_sup = page(nb, _("Supplies"))
        f_sup = group(panel_sup, box_sup, _("Before setting out, have at least (0: don't look)"), 1)
        self.supply_rows: dict[str, tuple[wx.Choice, wx.SpinCtrl, list[str]]] = {}
        auto = _("What is on the hotkey (else the strongest in the bag)")
        for kind in dungeon.SUPPLIES:
            row = self.cfg["supplies"][kind]
            names = dungeon.known_items(kind)
            item: str = row.get("item") or ""
            if item and item not in names:
                names.append(item)
            label = _(dungeon.SUPPLY_NAMES[kind])
            first = _("Pet Rice Roll, or the pet food in Character, Settings") if kind == "pet_food" else auto
            choice = f_sup.choice(_("{what}:", what=label), [first] + names, names.index(item) + 1 if item else 0)
            count = f_sup.number(_("{what}, at least:", what=label), int(row.get("min") or 0), 0, 9999)
            self.supply_rows[kind] = (choice, count, names)

        f_short = group(panel_sup, box_sup, _("What is short"))
        sources = [k for k, _t in SOURCE_LABELS]
        self.source_choice = f_short.choice(
            _("&Get it:"), [_(t) for _k, t in SOURCE_LABELS],
            sources.index(self.cfg["source"]) if self.cfg.get("source") in sources else 0,
        )
        self.short_choice = f_short.choice(
            _("Still short &after that:"), [_("Don't go"), _("Go anyway")],
            WHEN_SHORT.index(self.cfg["when_short"]) if self.cfg.get("when_short") in WHEN_SHORT else 0,
        )
        box_sup.Add(wx.StaticText(panel_sup, label=_(
            "The pet's rows count only with a pet active, and the blue potions only for a character that uses MP. "
            "Between two entries the bot tops up again."
        )), 0, wx.TOP, 10)

        # Tab 4: Multi-Account (Add / Edit / Remove / Move up / Move down)
        panel_multi, box_multi = page(nb, _("Multi-Account"))
        self.multi_list = labeled(
            panel_multi, box_multi, _("&Event characters in execution order:"),
            lambda w: wx.ListBox(w, size=wx.Size(-1, 220)), 1,
        )
        make_buttons(panel_multi, box_multi,
                     (opens(_("&Add")), lambda e: self.edit_multi_account()),
                     (opens(_("&Edit")), lambda e: self.edit_multi_account(self.multi_list.GetSelection())),
                     (_("&Remove"), lambda e: self.remove_multi_account()))
        make_buttons(panel_multi, box_multi,
                     (_("Move &up"), lambda e: self.move_multi_account(-1)),
                     (_("Move &down"), lambda e: self.move_multi_account(1)),
                     (_("Test &Login All"), self.on_test_login))
        self.multi_list.Bind(wx.EVT_LISTBOX_DCLICK, lambda e: self.edit_multi_account(self.multi_list.GetSelection()))
        self.multi_list.Bind(wx.EVT_CONTEXT_MENU, self.multi_context_menu)
        self._fill_multi_accounts()

        # Tab 5: After Events (Sell & Store)
        self.panel_after, self.box_after = page(nb, _("After Events (Sell & Store)"))
        self.after_choices: dict[str, wx.Choice] = {}
        self.after_shards_check: wx.CheckBox | None = None
        self._after_state: dict[str, str] = dict(self.cfg.get("after_exchange") or {})
        self._rebuild_after_tab()

        root.Add(nb, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 12)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        for label_text, code in ((_("Save"), wx.ID_OK), (_("&Check only"), CHECK), (_("Sta&rt"), START)):
            btn = wx.Button(self, label=label_text)
            btn.Bind(wx.EVT_BUTTON, with_code(self.done, code))
            buttons.Add(btn, 0, wx.RIGHT, 8)
        buttons.Add(wx.Button(self, wx.ID_CANCEL, _("Cancel")), 0)
        root.Add(buttons, 0, wx.ALL | wx.ALIGN_RIGHT, 12)

        self.SetSizerAndFit(root)
        self.SetMinSize(wx.Size(560, 520))
        self._on_event_changed()

    def _selected_event_key(self) -> str:
        idx = self.event_choice.GetSelection()
        keys = list(events.EVENTS)
        return keys[idx] if 0 <= idx < len(keys) else "thanksgiving"

    def _on_event_changed(self, _evt: wx.Event | None = None) -> None:
        ev = self._selected_event_key()
        is_xmas = ev == "christmas"
        self.entries_spin.Enable(not is_xmas)
        self.hunt_mode_choice.Enable(not is_xmas)
        self.skip_big_mobs_check.Enable(not is_xmas)
        self.max_mob_hp_spin.Enable((not is_xmas) and self.skip_big_mobs_check.GetValue())
        if is_xmas:
            self.auto_exchange_check.SetLabel(_("&Automatically redeem gifts at Christmas Tree"))
            self.desc_ctrl.SetValue(_(
                "Christmas Event (Dec 24-26 UTC): Enters Land of Ice and Snow (4719), claims daily Bound Diamonds check-in, "
                "does hourly Christmas Tree blessings (6/day), gathers Colorful Balls & Threads, claims Santa Claus gift, "
                "and redeems ticked rewards."
            ))
            self.f_ex.box.GetStaticBox().SetLabel(_("Gifts to redeem at Christmas Tree (up to 2 times a day each)"))
            for key, lbl in self.exchange_labels.items():
                name = events.item_name(key)
                if key in ("pet_rice", "pliers"):
                    lbl.SetLabel(_("Threads required for {item}:", item=name))
                else:
                    lbl.SetLabel(_("Baubles required for {item}:", item=name))
        else:
            self.auto_exchange_check.SetLabel(_("&Automatically redeem gifts at Activity Envoy"))
            self.desc_ctrl.SetValue(_(
                "Configure seasonal and special game events. Currently active event: Thanksgiving Hunt. "
                "Defeating turkeys in the event hunt map grants turkeys that can be exchanged for valuable gifts."
            ))
            self.f_ex.box.GetStaticBox().SetLabel(_("Gifts to redeem with turkeys (up to 2 times a day each)"))
            for key, lbl in self.exchange_labels.items():
                name = events.item_name(key)
                lbl.SetLabel(_("Turkeys required for {item}:", item=name))
        self.panel_ex.Layout()

    def _format_multi_account(self, idx: int, a: dict[str, Any]) -> str:
        state = "" if a.get("enabled", True) else _("[Disabled] ")
        em = a.get("email") or _("no email")
        return f"{idx + 1}. {state}{a.get('name', '')} — {em} ({a.get('server', 'S2')}, {a.get('relay', 'direct')})"

    def _fill_multi_accounts(self, select: int = 0) -> None:
        self.multi_list.Set([self._format_multi_account(i, a) for i, a in enumerate(self.multi_accounts)])
        if self.multi_accounts:
            self.multi_list.SetSelection(max(0, min(select, len(self.multi_accounts) - 1)))

    def multi_context_menu(self, event: wx.ContextMenuEvent) -> None:
        pos = event.GetPosition()
        if pos != wx.DefaultPosition:
            index = self.multi_list.HitTest(self.multi_list.ScreenToClient(pos))
            self.multi_list.SetSelection(index)
        sel = self.multi_list.GetSelection()
        selected = 0 <= sel < len(self.multi_accounts)
        is_enabled = selected and bool(self.multi_accounts[sel].get("enabled", True))
        toggle_label = _("&Disable") if is_enabled else _("&Enable")
        entries: list[ContextAction] = [
            (opens(_("&Edit")), lambda e: self.edit_multi_account(self.multi_list.GetSelection()), selected),
            (toggle_label, lambda e: self.toggle_multi_account(self.multi_list.GetSelection()), selected),
            (_("Move &up"), lambda e: self.move_multi_account(-1), selected and sel > 0),
            (_("Move &down"), lambda e: self.move_multi_account(1), selected and sel + 1 < len(self.multi_accounts)),
            (_("&Remove"), lambda e: self.remove_multi_account(), selected),
        ]
        popup_actions(self.multi_list, entries)

    def on_add_email(self, _evt: wx.CommandEvent) -> None:
        with wx.TextEntryDialog(self, _("Enter account email:"), _("Add Email"), "") as dlg:
            if dlg.ShowModal() != wx.ID_OK:
                return
            new_email = dlg.GetValue().strip()
        if not new_email:
            return
        items = list(self.email_ctrl.GetStrings())
        if not any(x.casefold() == new_email.casefold() for x in items):
            items.append(new_email)
            items.sort(key=str.casefold)
            self.email_ctrl.Set(items)
        self.email_ctrl.SetValue(new_email)
        self.cfg["email"] = new_email
        events.save(self.character, self.cfg)
        self._save_multi()

    def edit_multi_account(self, index: int | None = None) -> None:
        if index is not None and not 0 <= index < len(self.multi_accounts):
            return
        active_email = self.email_ctrl.GetValue().strip()
        with EventAccountEditor(self, self.multi_accounts[index] if index is not None else None,
                                auto_profiles=self.auto_profiles, email=active_email) as d:
            if d.ShowModal() != wx.ID_OK:
                return
            if index is None:
                existing = {(a["name"].casefold(), a.get("email", "").casefold()) for a in self.multi_accounts}
                for entry in (d.fields_list or [d.fields]):
                    key_pair = (entry["name"].casefold(), entry.get("email", "").casefold())
                    if key_pair not in existing:
                        self.multi_accounts.append(entry)
                        existing.add(key_pair)
                index = max(0, len(self.multi_accounts) - 1)
            else:
                entries = d.fields_list or [d.fields]
                self.multi_accounts[index] = entries[0]
                existing = {(a["name"].casefold(), a.get("email", "").casefold()) for a in self.multi_accounts}
                insert_at = index + 1
                for entry in entries[1:]:
                    key_pair = (entry["name"].casefold(), entry.get("email", "").casefold())
                    if key_pair not in existing:
                        self.multi_accounts.insert(insert_at, entry)
                        existing.add(key_pair)
                        insert_at += 1
            self._fill_multi_accounts(index)
            self._save_multi()

    def toggle_multi_account(self, index: int) -> None:
        if 0 <= index < len(self.multi_accounts):
            self.multi_accounts[index]["enabled"] = not bool(self.multi_accounts[index].get("enabled", True))
            self._fill_multi_accounts(index)
            self._save_multi()

    def remove_multi_account(self) -> None:
        i = self.multi_list.GetSelection()
        if 0 <= i < len(self.multi_accounts):
            self.multi_accounts.pop(i)
            self._fill_multi_accounts(i)
            self._save_multi()

    def move_multi_account(self, direction: int) -> None:
        i = self.multi_list.GetSelection()
        target = i + direction
        if 0 <= i < len(self.multi_accounts) and 0 <= target < len(self.multi_accounts):
            self.multi_accounts[i], self.multi_accounts[target] = self.multi_accounts[target], self.multi_accounts[i]
            self._fill_multi_accounts(target)
            self._save_multi()

    def _rebuild_after_tab(self) -> None:
        actions = ("keep", "store")
        action_labels = [_("Keep in bag"), _("Store in storehouse")]
        if self.after_shards_check is not None:
            self._after_state["gem_shards"] = "bag_rules" if self.after_shards_check.GetValue() else "keep"
        for k, ch in self.after_choices.items():
            sel = ch.GetSelection()
            self._after_state[k] = actions[sel] if 0 <= sel < len(actions) else "keep"
        self.after_shards_check = None
        self.after_choices.clear()
        self.box_after.Clear(True)
        f_after = group(self.panel_after, self.box_after, _("After redeeming gifts (only ticked Exchange items)"))
        shown = 0
        for key, (chk, _spin) in self.exchange_controls.items():
            if key == "arnebia" or not chk.GetValue():
                continue
            if key == "gem_shards":
                cur_on = self._after_state.get("gem_shards") in ("bag_rules", "sell", "store")
                self.after_shards_check = f_after.check(
                    _("Sell / Store &Gem Shards (uses Character -> Bag and supplies rules)"), cur_on
                )
                shown += 1
                continue
            cur = self._after_state.get(key, "keep")
            idx = 1 if cur == "store" else 0
            self.after_choices[key] = f_after.choice(_("{item}:", item=events.item_name(key)), action_labels, idx)
            shown += 1
        if not shown:
            f_after.readonly(_("Items:"), _("Tick items in the Exchange tab first to set Sell or Store here."), lines=2)
        self.panel_after.Layout()

    def _save_multi(self) -> str:
        return _save_multi_events(
            self.multi_accounts,
            event_key=self._selected_event_key(),
            default_email=self.email_ctrl.GetValue().strip(),
        )

    def on_test_login(self, _evt: wx.CommandEvent) -> None:
        self._save_multi()
        active = [a for a in self.multi_accounts if a.get("enabled", True) and a.get("name")]
        if not active:
            return
        path = os.path.join(paths.APP, "scripts", "test_multi_login.mwf")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        lines: list[str] = []
        for a in active:
            srv_full = a["server"] if a["relay"] == "direct" else f'{a["server"]}_relay'
            if a.get("email"):
                lines.append(f'set account_email = "{a["email"]}"')
            lines.extend([
                f'set server = "{a["server"]}"',
                f'set relay_type = "{a["relay"]}"',
                f'set server_name = "{srv_full}"',
                f'login "{a["name"]}"',
                f'switch_character "{a["name"]}"',
                f'say Test Login OK: {a["name"]}',
                "wait 1",
                "",
            ])
        lines.append("say All test logins completed!")
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        parent = self.GetParent()
        self.EndModal(wx.ID_OK)
        if parent is not None:
            if hasattr(parent, "fill_runs"):
                parent.fill_runs(("script", "test_multi_login"))
            if hasattr(parent, "start"):
                parent.start()

    def done(self, code: int) -> None:
        idx = self.event_choice.GetSelection()
        event_keys = list(events.EVENTS)
        selected_event = event_keys[idx] if 0 <= idx < len(event_keys) else "thanksgiving"
        self.cfg["event"] = selected_event
        self.cfg["email"] = self.email_ctrl.GetValue().strip()
        self.cfg["enabled"] = self.enabled_check.GetValue()
        self.cfg["entries"] = self.entries_spin.GetValue()
        m_idx = self.hunt_mode_choice.GetSelection()
        mode_keys = list(events.HUNT_MODES)
        self.cfg["hunt_mode"] = mode_keys[m_idx] if 0 <= m_idx < len(mode_keys) else "exchange"
        self.cfg["auto_exchange"] = self.auto_exchange_check.GetValue()
        self.cfg["skip_big_mobs"] = self.skip_big_mobs_check.GetValue()
        self.cfg["max_mob_hp"] = self.max_mob_hp_spin.GetValue()
        p_idx = self.pet_choice.GetSelection()
        self.cfg["pet"] = events.NO_PET if p_idx == 1 else (self.pet_names[p_idx - 2] if p_idx >= 2 else "")

        ex_dict: dict[str, dict[str, Any]] = {}
        for key, (chk, spin) in self.exchange_controls.items():
            ex_dict[key] = {
                "enabled": chk.GetValue(),
                "cost": spin.GetValue(),
            }
        self.cfg["exchange"] = ex_dict
        events.save_global_exchange(ex_dict)
        actions = ("keep", "store")
        after_dict = dict(self._after_state)
        if self.after_shards_check is not None:
            after_dict["gem_shards"] = "bag_rules" if self.after_shards_check.GetValue() else "keep"
        for key, ch in self.after_choices.items():
            sel = ch.GetSelection()
            after_dict[key] = actions[sel] if 0 <= sel < len(actions) else "keep"
        self.cfg["after_exchange"] = after_dict
        events.save_global_after(after_dict)
        self.cfg["supplies"] = {
            kind: {
                "item": "" if ch.GetSelection() <= 0 else names[ch.GetSelection() - 1],
                "min": cnt.GetValue(),
            }
            for kind, (ch, cnt, names) in self.supply_rows.items()
        }
        self.cfg["source"] = SOURCE_LABELS[max(0, self.source_choice.GetSelection())][0]
        self.cfg["when_short"] = WHEN_SHORT[max(0, self.short_choice.GetSelection())]

        events.save(self.character, self.cfg)
        self._save_multi()
        if code == START and any(a.get("enabled", True) and a.get("name") for a in self.multi_accounts):
            parent = self.GetParent()
            self.EndModal(wx.ID_OK)
            if parent is not None:
                if hasattr(parent, "fill_runs"):
                    parent.fill_runs(("script", "multi_events"))
                if hasattr(parent, "start"):
                    parent.start()
            return
        self.EndModal(code)
