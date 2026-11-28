"""Опыт с памятью модели: год и длительность 10 фильмов без каталога.

    uv run memory.py
"""

import json
import sys
from pathlib import Path

from openai import OpenAI
from pydantic import BaseModel

from kino import MODEL

# 5 известных фильмов и 5 казахстанских
IDS = ["f-001", "f-008", "f-014", "f-027", "f-033",
       "f-046", "f-048", "f-050", "kz-02", "kz-04"]
RESULTS = Path("memory.json")


class Facts(BaseModel):
    year: int
    minutes: int


def ask(client, film):
    """Спрашивает модель о фильме без каталога: только название."""
    completion = client.chat.completions.parse(
        model=MODEL,
        messages=[
            {"role": "system",
             "content": "Ответь по памяти: год выхода фильма и его длительность в минутах."},
            {"role": "user", "content": f"Фильм: {film['title']}"},
        ],
        response_format=Facts,
        reasoning_effort="none",
        max_completion_tokens=100,
    )
    return completion.choices[0].message.parsed


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    films = {f["id"]: f for f in json.loads(Path("films.json").read_text(encoding="utf-8"))}
    client = OpenAI()
    results = []
    wrong_year = wrong_minutes = 0

    print(f"{'фильм':34} {'год: каталог/модель':>20} {'мин: каталог/модель':>20}")
    for film_id in IDS:
        film = films[film_id]
        facts = ask(client, film)
        year_ok = facts.year == film["year"]
        minutes_ok = facts.minutes == film["minutes"]
        wrong_year += not year_ok
        wrong_minutes += not minutes_ok
        results.append({"id": film_id, "title": film["title"],
                        "catalog": {"year": film["year"], "minutes": film["minutes"]},
                        "model": {"year": facts.year, "minutes": facts.minutes}})
        print(f"{film['title'][:34]:34} "
              f"{film['year']:>8} / {facts.year:<5} {'✅' if year_ok else '❌'}  "
              f"{film['minutes']:>6} / {facts.minutes:<5} {'✅' if minutes_ok else '❌'}")

    RESULTS.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    total = wrong_year + wrong_minutes
    print(f"\nРасхождений: {total} из {2 * len(IDS)} фактов "
          f"(год: {wrong_year}, длительность: {wrong_minutes}). Подробности в {RESULTS}")


if __name__ == "__main__":
    main()