"""Help, Prepare a report: which days, where to save, then the zip (report.py) built off the
window's thread, and a message that says where it went or why it couldn't."""

from __future__ import annotations

import os
import threading

import wx

from .. import report, updater
from ..i18n import _
from .common import error, info


def day_choices() -> list[str]:
    return [_("Today"), _("The last 3 days"), _("The last 7 days")]


def prepare_report(parent: wx.Window) -> None:
    d = wx.SingleChoiceDialog(parent, _("Which days should the report hold?"), _("Prepare a report"), day_choices())
    try:
        if d.ShowModal() != wx.ID_OK:
            return
        days = report.DAYS[max(0, d.GetSelection())]
    finally:
        d.Destroy()
    desktop = os.path.join(os.path.expanduser("~"), "Desktop")
    f = wx.FileDialog(parent, _("Save the report"), defaultDir=desktop if os.path.isdir(desktop) else "",
                      defaultFile=report.default_name(), wildcard=_("Zip files") + " (*.zip)|*.zip",
                      style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT)
    try:
        if f.ShowModal() != wx.ID_OK:
            return
        target: str = f.GetPath()
    finally:
        f.Destroy()
    if not target.lower().endswith(".zip"):
        target += ".zip"
    version = updater.installed_version()

    def work() -> None:
        try:
            count, skipped = report.build(target, days, version=version)
        except OSError as e:
            wx.CallAfter(_failed, parent, target, e)
            return
        wx.CallAfter(_done, parent, target, count, skipped)

    threading.Thread(target=work, name="report", daemon=True).start()


def _failed(parent: wx.Window, target: str, e: OSError) -> None:
    if not parent:              # the window closed meanwhile
        return
    error(parent, _("The report couldn't be saved to {path}: {error}", path=target, error=e))


def _done(parent: wx.Window, target: str, count: int, skipped: list[str]) -> None:
    if not parent:
        return
    text = _("Report saved: {path}\n{count} files. E-mail addresses in it are hidden. Send this one file to the "
             "developers.", path=target, count=count)
    if skipped:
        text += "\n" + _("Couldn't be read: {names}", names=", ".join(skipped))
    info(parent, text)
