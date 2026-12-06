"""Settings dialog for the Small Character Leveling (Lv 6 -> 30) script."""
from __future__ import annotations

import os
import re
from typing import Any

import wx

from .. import paths, settings
from ..engine import plan as plans
from ..i18n import _
from .common import Dialog, group


def _template_path() -> str | None:
    bundled = os.path.join(paths.DATA, "leveling_30.mwf")
    if os.path.isfile(bundled):
        return bundled
    return None


def script_file_path() -> str:
    path = plans.script_path("leveling_30")
    if not os.path.isfile(path):
        tmpl = _template_path()
        if tmpl is not None and os.path.abspath(tmpl) != os.path.abspath(path):
            try:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(tmpl, "r", encoding="utf-8") as src, open(path, "w", encoding="utf-8") as dst:
                    dst.write(src.read())
            except Exception:
                pass
    return path


def load_settings(path: str) -> dict[str, Any]:
    cfg: dict[str, Any] = {
        "account_email": "",
        "server": "S2",
        "relay_type": "direct",
        "server_name": "S2",
        "character_name": "",
        "target_level": 30,
        "gear_source": "store_then_shop",
        "red_potion_min": 20,
        "red_potion_buy": 30,
        "blue_potion_min": 20,
        "blue_potion_buy": 30,
    }
    if not os.path.isfile(path):
        return cfg
    try:
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
    except Exception:
        return cfg

    for str_key in ("account_email", "server", "relay_type", "server_name", "character_name", "gear_source"):
        m = re.search(r'^\s*set\s+' + str_key + r'\s*=\s*["\']?([^"\'\r\n]*)["\']?', text, re.MULTILINE | re.IGNORECASE)
        if m:
            cfg[str_key] = m.group(1).strip()

    raw_srv = str(cfg.get("server_name", "S2")).strip()
    if "_relay" in raw_srv.lower():
        cfg["relay_type"] = "relay"
        cfg["server"] = "S1" if "s1" in raw_srv.lower() else "S2"
    else:
        cfg["relay_type"] = "direct"
        cfg["server"] = "S1" if "s1" in raw_srv.lower() else "S2"

    for int_key in ("target_level", "red_potion_min", "red_potion_buy", "blue_potion_min", "blue_potion_buy"):
        m_int = re.search(r'^\s*set\s+' + int_key + r'\s*=\s*(\d+)', text, re.MULTILINE | re.IGNORECASE)
        if m_int:
            try:
                cfg[int_key] = int(m_int.group(1))
            except ValueError:
                pass
    # Legacy fallback if an older script used potion_min / potion_buy
    for old_k, new_keys in (("potion_min", ("red_potion_min", "blue_potion_min")), ("potion_buy", ("red_potion_buy", "blue_potion_buy"))):
        if not re.search(r'^\s*set\s+' + new_keys[0] + r'\s*=', text, re.MULTILINE | re.IGNORECASE):
            m_old = re.search(r'^\s*set\s+' + old_k + r'\s*=\s*(\d+)', text, re.MULTILINE | re.IGNORECASE)
            if m_old:
                try:
                    val = int(m_old.group(1))
                    for nk in new_keys:
                        cfg[nk] = val
                except ValueError:
                    pass
    return cfg


def save_settings(path: str, cfg: dict[str, Any]) -> None:
    tmpl = _template_path()
    text = ""
    if tmpl is not None and os.path.isfile(tmpl):
        try:
            with open(tmpl, "r", encoding="utf-8") as tf:
                text = tf.read()
        except Exception:
            text = ""
    if not text and os.path.isfile(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                text = f.read()
        except Exception:
            return

    for key, val in cfg.items():
        replacement = f'set {key} = "{val}"' if isinstance(val, str) else f'set {key} = {val}'
        pattern = r'^\s*set\s+' + re.escape(key) + r'\s*=.*$'
        if re.search(pattern, text, re.MULTILINE | re.IGNORECASE):
            text = re.sub(pattern, lambda _m, r=replacement: r, text, flags=re.MULTILINE | re.IGNORECASE)
        else:
            text = replacement + "\n" + text

    char_name = str(cfg.get("character_name", "")).strip()
    if char_name:
        login_replacement = f'login "{char_name}"'
        login_pattern = r'^\s*login\s+["\']?([^"\']*)["\']?'
        if re.search(login_pattern, text, re.MULTILINE | re.IGNORECASE):
            text = re.sub(login_pattern, lambda _m, r=login_replacement: r, text, count=1, flags=re.MULTILINE | re.IGNORECASE)

    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


class LevelingDialog(Dialog):
    """Accessible setup dialog for Small Character Leveling (Lv 6 -> 30)."""

    def __init__(self, parent: wx.Window, script_name: str = "leveling_30") -> None:
        super().__init__(parent, title=_("Leveling up to 30 Settings"),
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.script_name = script_name
        self.path = script_file_path()
        self.cfg = load_settings(self.path)

        auto_profiles = settings.automatic_login_profiles()
        saved_emails = sorted({em for _c, em in auto_profiles if em})
        cfg_email = str(self.cfg.get("account_email", "")).strip()
        cfg_char = str(self.cfg.get("character_name", "")).strip()

        raw_srv = str(self.cfg.get("server_name", "S2")).strip().upper()
        server_val = "S1" if "S1" in raw_srv else "S2"
        relay_val = str(self.cfg.get("relay_type", "direct")).strip().lower()
        if relay_val not in ("direct", "relay"):
            relay_val = "relay" if "_RELAY" in raw_srv else "direct"

        self.start_requested = False

        box = wx.BoxSizer(wx.VERTICAL)

        f1 = group(self, box, _("Account and Character (Auto-Login)"))
        self.account_email = f1.combo(_("Account &Email (saved or type new):"), cfg_email, saved_emails)
        self.server = f1.choice(_("&Server:"), ["S1", "S2"], 0 if server_val == "S1" else 1)
        self.relay_type = f1.choice(_("&Connection:"), [_("Direct"), _("Relay")], 0 if relay_val == "direct" else 1)

        init_chars = self._chars_for_email(cfg_email, server_val)
        self.character_name = f1.combo(_("&Character Name (type or choose):"), cfg_char, init_chars)

        self.account_email.Bind(wx.EVT_COMBOBOX, self._on_email_or_server_changed)
        self.account_email.Bind(wx.EVT_TEXT, self._on_email_or_server_changed)
        self.server.Bind(wx.EVT_CHOICE, self._on_email_or_server_changed)

        f2 = group(self, box, _("Leveling Target and Level 15 Gear"))
        self.target_level = f2.number(_("Target &Level:"), int(self.cfg.get("target_level", 30)), 7, 120)
        gear_opts = ["store_then_shop", "store_only", "shop_only"]
        gear_labels = [_("First Ansible Storehouse, then Shop"), _("Ansible Storehouse only"), _("Shop only")]
        cur_src = str(self.cfg.get("gear_source", "store_then_shop")).strip().lower()
        src_idx = gear_opts.index(cur_src) if cur_src in gear_opts else 0
        self.gear_source = f2.choice(_("Level 15 &Equipment source:"), gear_labels, src_idx)

        f3 = group(self, box, _("Small Red Potion"))
        self.red_potion_min = f3.number(_("Buy Small Red Potion when &below:"), int(self.cfg.get("red_potion_min", 20)), 1, 999)
        self.red_potion_buy = f3.number(_("How many Small &Red Potion to buy:"), int(self.cfg.get("red_potion_buy", 30)), 1, 999)

        f4 = group(self, box, _("Small Blue Potion"))
        self.blue_potion_min = f4.number(_("Buy Small Blue Potion when bel&ow:"), int(self.cfg.get("blue_potion_min", 20)), 1, 999)
        self.blue_potion_buy = f4.number(_("How many Small &Blue Potion to buy:"), int(self.cfg.get("blue_potion_buy", 30)), 1, 999)

        btns = wx.StdDialogButtonSizer()
        save_btn = wx.Button(self, wx.ID_OK, _("&Save"))
        start_btn = wx.Button(self, wx.ID_ANY, _("Save and S&tart"))
        cancel_btn = wx.Button(self, wx.ID_CANCEL, _("&Cancel"))
        save_btn.SetDefault()
        btns.AddButton(save_btn)
        btns.AddButton(cancel_btn)
        btns.Realize()

        btn_row = wx.BoxSizer(wx.HORIZONTAL)
        btn_row.Add(start_btn, 0, wx.RIGHT, 8)
        btn_row.Add(btns, 1, wx.EXPAND)
        box.Add(btn_row, 0, wx.ALL | wx.EXPAND, 8)

        start_btn.Bind(wx.EVT_BUTTON, self._on_start)

        self.SetSizerAndFit(box)
        self.SetMinSize((480, self.GetSize().height))
        self.account_email.SetFocus()

    def _chars_for_email(self, email: str, srv: str) -> list[str]:
        chars: list[str] = []
        for prof, em in settings.automatic_login_profiles():
            if email and em.casefold() != email.casefold():
                continue
            if srv and settings.profile_server(prof) != srv:
                continue
            name = settings.profile_name(prof)
            if name and name not in chars:
                chars.append(name)
        return chars

    def _on_email_or_server_changed(self, evt: wx.Event) -> None:
        email = self.account_email.GetValue().strip()
        srv = "S1" if self.server.GetSelection() == 0 else "S2"
        chars = self._chars_for_email(email, srv)
        cur = self.character_name.GetValue().strip()
        self.character_name.Clear()
        for ch in chars:
            self.character_name.Append(ch)
        if cur:
            self.character_name.ChangeValue(cur)
        evt.Skip()

    def _on_start(self, _evt: wx.Event) -> None:
        self.start_requested = True
        self.EndModal(wx.ID_OK)

    def collect(self) -> dict[str, Any]:
        srv_val = "S1" if self.server.GetSelection() == 0 else "S2"
        relay_val = "relay" if self.relay_type.GetSelection() == 1 else "direct"
        full_server = f"{srv_val}_relay" if relay_val == "relay" else srv_val
        gear_opts = ["store_then_shop", "store_only", "shop_only"]
        src_idx = self.gear_source.GetSelection()
        gear_val = gear_opts[src_idx] if 0 <= src_idx < len(gear_opts) else "store_then_shop"
        return {
            "account_email": self.account_email.GetValue().strip(),
            "server": srv_val,
            "relay_type": relay_val,
            "server_name": full_server,
            "character_name": self.character_name.GetValue().strip(),
            "target_level": self.target_level.GetValue(),
            "gear_source": gear_val,
            "red_potion_min": self.red_potion_min.GetValue(),
            "red_potion_buy": self.red_potion_buy.GetValue(),
            "blue_potion_min": self.blue_potion_min.GetValue(),
            "blue_potion_buy": self.blue_potion_buy.GetValue(),
        }

    def save(self) -> None:
        new_cfg = self.collect()
        save_settings(self.path, new_cfg)
