"""Прогон queries.json через pick(): исходы, чужие id и пройденные ожидания.

    uv run check.py
"""

import contextlib
import io
import json
import sys
from collections import Counter
from pathlib import Path

from openai import OpenAI

from kino import JOURNAL, MODEL, pick


def journal_rows():
    path = Path(JOURNAL)
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()]


def passed(expect, outcome, ids):
    """Запрос пройден: исход совпал, есть фильм из must, нет фильмов из forbid."""
    shown = {str(i) for i in ids}
    if expect.get("no_match"):
        return outcome == "no_match"
    if outcome != "ok":
        return False
    must = {str(i) for i in expect.get("must", [])}
    forbid = {str(i) for i in expect.get("forbid", [])}
    if must and not shown & must:
        return False
    return not shown & forbid


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    films = json.loads(Path("films.json").read_text(encoding="utf-8"))
    queries = json.loads(Path("queries.json").read_text(encoding="utf-8"))
    client = OpenAI()
    before = len(journal_rows())
    outcomes = Counter()
    checked = good = 0

    print(f"Модель: {MODEL}, запросов: {len(queries)}\n")
    for item in queries:
        with contextlib.redirect_stdout(io.StringIO()):     # прячем печать фильмов
            outcome, ids = pick(client, MODEL, item["query"], films)
        outcomes[outcome] += 1
        mark = "  "
        expect = item.get("expect")
        if expect:
            checked += 1
            ok = passed(expect, outcome, ids)
            good += ok
            mark = "✅" if ok else "❌"
        shown = ", ".join(str(i) for i in ids) or "-"
        print(f"{mark} {outcome:13} {shown:22} {item['query']}")

    rows = journal_rows()[before:]
    rejected = sum(len(row.get("rejected") or []) for row in rows)
    print(f"\nИсходы: {dict(outcomes)}")
    print(f"Чужих id поймано: {rejected}")
    print(f"Пройдено: {good} из {checked} запросов с ожиданием")


if __name__ == "__main__":
    main()