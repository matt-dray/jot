import argparse
import datetime as dt
import json
from pathlib import Path

import pytest
from dateutil.tz import tzlocal

from jot import files


def test_get_config_path(tmp_path: Path):
    path = files.get_config_path(
        config_file="config.json",
        config_dir=tmp_path,
    )
    assert path == tmp_path / "config.json"


def test_write_and_read_config(tmp_path: Path):
    config = tmp_path / "config.json"
    jot = tmp_path / "jot.txt"

    files.write_to_config(config, "JOT_PATH", jot.as_posix())

    data = json.loads(config.read_text())
    assert data["JOT_PATH"] == jot.as_posix()
    assert Path(files.read_config(config, "JOT_PATH")) == jot


def test_multiline_jotting(tmp_path: Path):
    def fixed_now():
        local_tz = tzlocal()
        return dt.datetime(2025, 12, 25, 1, 0, tzinfo=local_tz)

    jot = tmp_path / "jot.txt"

    args = argparse.Namespace(text="foo\nbar")
    files.write_jotting(jot, args, now_dt=fixed_now)

    content = jot.read_text()
    assert content == "[2025-12-25 01:00] foo bar\n"


def test_write_jotting_prepends(tmp_path: Path):
    def fixed_now():
        local_tz = tzlocal()
        return dt.datetime(2025, 12, 25, 1, 0, tzinfo=local_tz)

    jot = tmp_path / "jot.txt"
    jot.write_text("[2025-12-24 23:00] egg\n")

    args = argparse.Namespace(text="spam")

    files.write_jotting(jot, args, now_dt=fixed_now)

    content = jot.read_text()
    assert content.startswith("[2025-12-25 01:00] spam")
    assert "egg" in content


def test_create_jot_file_txt(tmp_path: Path):
    def prompt(_):
        return str(tmp_path / "spam.txt")

    jot = files.create_jot_file(prompt_user=prompt)

    assert jot.exists()
    assert jot.name == "spam.txt"


def test_create_jot_file_md(tmp_path: Path):
    def prompt(_):
        return str(tmp_path / "spam.md")

    jot = files.create_jot_file(prompt_user=prompt)

    assert jot.exists()
    assert jot.name == "spam.md"


@pytest.mark.parametrize(
    ("quote", "name"), [('"', "Sam's notes.txt"), ("'", "notes.md")]
)
def test_create_jot_file_quoted(tmp_path: Path, quote: str, name: str):
    path = tmp_path / "my notes" / name
    replies = iter([f"{quote}{path}{quote}"])

    jot = files.create_jot_file(prompt_user=lambda _: next(replies))

    assert jot == path.resolve()
    assert path.is_file()


def test_create_jot_file_retries_mismatched_quotes(tmp_path: Path):
    existing = tmp_path / "existing.txt"
    existing.write_text("keep this")
    mismatched = "'" + str(tmp_path / "wrong.txt") + '"'
    replies = iter(["", mismatched, f'"{existing}"', "y"])

    def prompt(_, **kwargs):
        return next(replies)

    assert files.create_jot_file(prompt_user=prompt) == existing.resolve()
    assert existing.read_text() == "keep this"
    assert list(replies) == []  # The confirmation prompt consumed "y".
