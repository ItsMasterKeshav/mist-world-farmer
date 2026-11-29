"""Help, Prepare a report: one zip a player can send, instead of two folders to find.

What the bot knows of a few days is spread over logs/ (the day logs, the field logs, the start,
close and update logs, the menus) and agent/run/ (the agent's own log, one per game, which the
agent writes from inside the game next to its port file). The report takes the chosen days of
both, the character profiles, the plans, the scripts and settings.json, into one zip.

Never in it: the agent's port files (their secret lets anything on the PC drive the game), the
arnebia transfer's and the character chain's accounts. Every e-mail address in a text file is
replaced with <email>: a profile keeps the game account it was last seen on (login_email), and
the logs can name it. Files that can't be read are left out and listed in the zip's README."""

from __future__ import annotations

import glob
import gzip
import os
import re
import time
import zipfile
from collections.abc import Callable, Iterable

from . import paths

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
MASK = "<email>"
DAYS = (1, 3, 7)                      # the choices offered: today, the last 3 days, the last 7 days
ALWAYS = ("bootup.log", "teardown.log", "update.log", "errors.log", "dialogs.log")
NEVER = re.compile(r"(?i)^(_transfer_settings\.json|chain\.json|transfer\.json)$")
TEXT = (".log", ".jsonl", ".json", ".txt", ".ini", ".md")


def mask(text: str) -> str:
    """Every e-mail address in the text replaced with <email>."""
    return EMAIL.sub(MASK, text)


def days_back(days: int, now: float | None = None) -> list[str]:
    """The days' names ("2026-11-29"), today first, `days` of them."""
    now = time.time() if now is None else now
    return [time.strftime("%Y-%m-%d", time.localtime(now - 86400 * i)) for i in range(max(1, days))]


def start_of(day: str) -> float:
    """Midnight at the start of a day name, local time."""
    return time.mktime(time.strptime(day, "%Y-%m-%d"))


def files_for(days: int, now: float | None = None) -> list[tuple[str, str]]:
    """(path on disk, name in the zip) for a report of the last `days` days."""
    names = days_back(days, now)
    since = start_of(names[-1])
    out: list[tuple[str, str]] = []
    for day in names:
        for pattern in (day + ".log", "field-%s.jsonl" % day):
            path = os.path.join(paths.LOGS, pattern)
            if os.path.isfile(path):
                out.append((path, "logs/" + pattern))
    for name in ALWAYS:
        path = os.path.join(paths.LOGS, name)
        if os.path.isfile(path):
            out.append((path, "logs/" + name))
    # the agent's logs of the games of those days (one per game, plus its rolled-over archives)
    run = paths.AGENT_RUN
    for path in sorted(glob.glob(os.path.join(run, "agent.*.log")) + glob.glob(os.path.join(run, "*", "agent.*.log.gz"))):
        if _since(path, since):
            out.append((path, "agent/" + os.path.relpath(path, run).replace(os.sep, "/")))
    for folder, inside in ((paths.PROFILES, "profiles"), (paths.PLANS, "plans"), (paths.SCRIPTS, "scripts")):
        for path in sorted(glob.glob(os.path.join(folder, "*"))):
            name = os.path.basename(path)
            if os.path.isfile(path) and not NEVER.match(name) and (inside != "profiles" or not name.startswith("_")):
                out.append((path, inside + "/" + name))
    if os.path.isfile(paths.SETTINGS):
        out.append((paths.SETTINGS, "settings.json"))
    return out


def _since(path: str, since: float) -> bool:
    try:
        return os.path.getmtime(path) >= since
    except OSError:
        return False


def _read(path: str) -> tuple[str, bytes]:
    """The file's name inside the zip's folder and its bytes, masked when it is text; a .gz is
    unpacked first (its name loses .gz)."""
    if path.endswith(".gz"):
        with gzip.open(path, "rb") as f:
            return os.path.basename(path)[:-3], mask(f.read().decode("utf-8", "replace")).encode("utf-8")
    with open(path, "rb") as f:
        raw = f.read()
    if path.lower().endswith(TEXT):
        return os.path.basename(path), mask(raw.decode("utf-8", "replace")).encode("utf-8")
    return os.path.basename(path), raw


def build(target: str, days: int, version: str = "", now: float | None = None,
          files: Iterable[tuple[str, str]] | None = None,
          read: Callable[[str], tuple[str, bytes]] = _read) -> tuple[int, list[str]]:
    """Write the report zip to target: the files of the last `days` days. Returns how many files
    went in and the names of those that couldn't be read (listed in README.txt too). An error
    writing the zip itself (no room, no right to write there) is raised: the caller says so."""
    chosen = list(files if files is not None else files_for(days, now))
    skipped: list[str] = []
    count = 0
    tmp = target + ".part"
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
            for path, name in chosen:
                try:
                    base, data = read(path)
                except (OSError, EOFError, ValueError):
                    skipped.append(name)
                    continue
                z.writestr(os.path.dirname(name) + "/" + base if os.path.dirname(name) else base, data)
                count += 1
            z.writestr("README.txt", readme(days, version, count, skipped, now))
        os.replace(tmp, target)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
    return count, skipped


def readme(days: int, version: str, count: int, skipped: list[str], now: float | None = None) -> str:
    lines = ["Uncle Farmer report", "made %s, version %s" % (time.strftime("%Y-%m-%d %H:%M", time.localtime(now)),
                                                           version or "?"),
             "days: %s" % ", ".join(days_back(days, now)), "files: %d" % count,
             "e-mail addresses are replaced with %s; the agent's port files are never included" % MASK]
    if skipped:
        lines.append("could not be read: " + ", ".join(skipped))
    return "\n".join(lines) + "\n"


def default_name(now: float | None = None) -> str:
    return "uncle-farmer-report-%s.zip" % time.strftime("%Y-%m-%d-%H%M", time.localtime(now))
