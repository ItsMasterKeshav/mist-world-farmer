"""Help, Prepare a report (report.py): one zip with the chosen days' logs and the agent's own, the
profiles, plans and settings, e-mail addresses hidden, the agent's port files never in it."""
from __future__ import annotations

import gzip
import os
import time
import zipfile

import pytest

from unclefarmer import paths, report

NOW = time.mktime(time.strptime("2026-11-29 18:00", "%Y-%m-%d %H:%M"))
DAY = 86400


def put(path: str, text: str, when: float = NOW) -> str:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    os.utime(path, (when, when))
    return path


@pytest.fixture
def app(tmp_path: object, monkeypatch: pytest.MonkeyPatch) -> str:
    root = str(tmp_path)
    monkeypatch.setattr(paths, "AGENT_RUN", os.path.join(root, "agent", "run"))
    monkeypatch.setattr(paths, "SETTINGS", os.path.join(root, "settings.json"))
    logs = paths.LOGS
    put(os.path.join(logs, "2026-11-29.log"), "18:00  Hero: farming, account hero.player@example.com\n")
    put(os.path.join(logs, "field-2026-11-29.jsonl"), '{"kind":"cast"}\n')
    put(os.path.join(logs, "2026-11-28.log"), "yesterday\n", NOW - DAY)
    put(os.path.join(logs, "2026-11-20.log"), "long ago\n", NOW - 9 * DAY)
    put(os.path.join(logs, "bootup.log"), "BEGIN startup\n")
    run = paths.AGENT_RUN
    put(os.path.join(run, "agent.111.log"), "today's game, login bob@mail.example.org\n")
    put(os.path.join(run, "agent.222.log"), "an old game\n", NOW - 9 * DAY)
    put(os.path.join(run, "agent.111.port"), "17311 111 secret")
    os.makedirs(os.path.join(run, "archive"), exist_ok=True)
    gz = os.path.join(run, "archive", "agent.111.20261129-100000.log.gz")
    with gzip.open(gz, "wb") as f:
        f.write(b"rolled over, hero.player@example.com\n")
    os.utime(gz, (NOW, NOW))
    put(os.path.join(paths.PROFILES, "Hero--S1--1.json"), '{"login_email": "hero.player@example.com"}')
    put(os.path.join(paths.PROFILES, "_transfer_settings.json"), '{"accounts": "x"}')
    put(os.path.join(paths.PROFILES, "_learned_ids.json"), "{}")
    put(os.path.join(paths.PLANS, "Mermaid.json"), "{}")
    put(paths.SETTINGS, "{}")
    return root


def zipped(app: str, days: int) -> tuple[zipfile.ZipFile, int, list[str]]:
    target = os.path.join(app, "out.zip")
    count, skipped = report.build(target, days, version="1.2.3-dev.9", now=NOW)
    return zipfile.ZipFile(target), count, skipped


def test_today_s_report_has_both_folders_and_nothing_secret(app: str) -> None:
    z, count, skipped = zipped(app, 1)
    names = set(z.namelist())
    assert {"logs/2026-11-29.log", "logs/field-2026-11-29.jsonl", "logs/bootup.log", "agent/agent.111.log",
            "agent/archive/agent.111.20261129-100000.log", "profiles/Hero--S1--1.json", "plans/Mermaid.json",
            "settings.json", "README.txt"} <= names
    assert "logs/2026-11-28.log" not in names                       # not asked for
    assert "agent/agent.222.log" not in names                       # a game of another day
    assert not any(n.endswith(".port") for n in names)              # the agent's secret
    assert not any("_transfer_settings" in n or "_learned" in n for n in names)
    assert count == len(names) - 1 and skipped == []


def test_e_mail_addresses_are_hidden_everywhere(app: str) -> None:
    z, _count, _skipped = zipped(app, 1)
    for name in z.namelist():
        text = z.read(name).decode("utf-8")
        assert "@" not in text.replace(report.MASK, ""), name
    assert report.MASK in z.read("profiles/Hero--S1--1.json").decode("utf-8")
    assert "rolled over, <email>" in z.read("agent/archive/agent.111.20261129-100000.log").decode("utf-8")


def test_the_last_three_days(app: str) -> None:
    z, _count, _skipped = zipped(app, 3)
    names = set(z.namelist())
    assert "logs/2026-11-28.log" in names and "logs/2026-11-20.log" not in names
    assert "days: 2026-11-29, 2026-11-28, 2026-11-27" in z.read("README.txt").decode("utf-8")


def test_a_file_that_can_t_be_read_is_listed_not_fatal(app: str) -> None:
    def read(path: str) -> tuple[str, bytes]:
        if path.endswith("bootup.log"):
            raise PermissionError("locked")
        return report._read(path)  # pyright: ignore[reportPrivateUsage]
    target = os.path.join(app, "out.zip")
    count, skipped = report.build(target, 1, now=NOW, read=read)
    assert skipped == ["logs/bootup.log"] and count > 0
    assert "could not be read: logs/bootup.log" in zipfile.ZipFile(target).read("README.txt").decode("utf-8")


def test_a_broken_archive_is_skipped(app: str) -> None:
    put(os.path.join(paths.AGENT_RUN, "archive", "agent.111.20261129-110000.log.gz"), "not gzip")
    _z, _count, skipped = zipped(app, 1)
    assert skipped == ["agent/archive/agent.111.20261129-110000.log.gz"]


def test_no_folders_at_all_still_gives_a_readme(tmp_path: object, monkeypatch: pytest.MonkeyPatch) -> None:
    root = str(tmp_path)
    for name in ("LOGS", "PROFILES", "PLANS", "SCRIPTS", "AGENT_RUN"):
        monkeypatch.setattr(paths, name, os.path.join(root, "missing", name))
    monkeypatch.setattr(paths, "SETTINGS", os.path.join(root, "missing", "settings.json"))
    target = os.path.join(root, "out.zip")
    assert report.build(target, 7, now=NOW) == (0, [])
    assert zipfile.ZipFile(target).namelist() == ["README.txt"]


def test_a_zip_that_can_t_be_written_raises_and_leaves_nothing(app: str) -> None:
    target = os.path.join(app, "no such folder", "out.zip")
    with pytest.raises(OSError):
        report.build(target, 1, now=NOW)
    assert not os.path.exists(target) and not os.path.exists(target + ".part")


def test_a_file_that_fails_halfway_leaves_the_old_report_alone(app: str) -> None:
    target = put(os.path.join(app, "out.zip"), "an older report")

    def read(path: str) -> tuple[str, bytes]:
        raise MemoryError("too big")
    with pytest.raises(MemoryError):
        report.build(target, 1, now=NOW, read=read)
    with open(target, encoding="utf-8") as f:
        assert f.read() == "an older report"
    assert not os.path.exists(target + ".part")
