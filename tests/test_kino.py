"""Тесты pick() с заглушкой вместо клиента OpenAI: без сети и без ключа."""

import json
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from kino import Choice, Pick, pick

FILMS = [
    {"id": "a1", "title": "Фильм А", "year": 2001, "minutes": 90, "genres": ["драма"],
     "countries": ["Казахстан"], "languages": ["казахский"], "description": "Описание А."},
    {"id": "a2", "title": "Фильм Б", "year": 2002, "minutes": 100, "genres": ["комедия"],
     "countries": ["Франция"], "languages": ["французский"], "description": "Описание Б."},
    {"id": "a3", "title": "Фильм В", "year": 2003, "minutes": 110, "genres": ["ужасы"],
     "countries": ["США"], "languages": ["английский"], "description": "Описание В."},
    {"id": "a4", "title": "Фильм Г", "year": 2004, "minutes": 120, "genres": ["семейный"],
     "countries": ["Япония"], "languages": ["японский"], "description": "Описание Г."},
]


class FakeClient:
    """Притворяется клиентом OpenAI: parse() возвращает заранее заданный ответ."""

    def __init__(self, answer):
        self.answer = answer
        self.chat = NS(completions=NS(parse=self.parse))

    def parse(self, **kwargs):
        message = NS(refusal=None, parsed=self.answer)
        return NS(choices=[NS(message=message)], usage=None)


def answer(*ids, status="ok"):
    return Choice(status=status, reason="тест",
                  picks=[Pick(film_id=i, why="тест") for i in ids])


@pytest.fixture(autouse=True)
def in_temp_folder(tmp_path, monkeypatch):
    """Каждый тест пишет calls.jsonl во временную папку, не в журнал проекта."""
    monkeypatch.chdir(tmp_path)


def last_log_row():
    return json.loads(Path("calls.jsonl").read_text(encoding="utf-8").splitlines()[-1])


def test_alien_id_is_rejected():
    outcome, ids = pick(FakeClient(answer("a1", "f-999")), "fake-model", "запрос", FILMS)
    assert outcome == "invalid"
    assert ids == []
    assert last_log_row()["rejected"] == ["f-999"]


def test_duplicate_shown_once(capsys):
    outcome, ids = pick(FakeClient(answer("a1", "a1")), "fake-model", "запрос", FILMS)
    assert outcome == "ok"
    assert ids == ["a1"]
    assert capsys.readouterr().out.count("Фильм А") == 1


def test_no_match():
    outcome, ids = pick(FakeClient(answer(status="no_match")), "fake-model", "запрос", FILMS)
    assert outcome == "no_match"
    assert ids == []


def test_at_most_three_films():
    outcome, ids = pick(FakeClient(answer("a1", "a2", "a3", "a4")), "fake-model", "запрос", FILMS)
    assert outcome == "ok"
    assert ids == ["a1", "a2", "a3"]


def test_facts_printed_from_catalog(capsys):
    pick(FakeClient(answer("a2")), "fake-model", "запрос", FILMS)
    out = capsys.readouterr().out
    assert "Фильм Б" in out and "2002" in out and "Описание Б." in out