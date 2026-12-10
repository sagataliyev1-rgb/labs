from __future__ import annotations

import csv
import io
from collections.abc import Iterable
from typing import Protocol

from model import Candidate, Placement


class DataSource(Protocol):
    def load_candidates(self) -> tuple[Candidate, ...]:
        ...

    def load_placements(self) -> tuple[Placement, ...]:
        ...


class MemorySource:
    def __init__(
        self,
        candidates: Iterable[Candidate],
        placements: Iterable[Placement],
    ) -> None:
        self._candidates = tuple(candidates)
        self._placements = tuple(placements)

    def load_candidates(self) -> tuple[Candidate, ...]:
        return self._candidates

    def load_placements(self) -> tuple[Placement, ...]:
        return self._placements


def _parse_skills(raw: str | None) -> tuple[str, ...]:
    if raw is None:
        raise ValueError("Отсутствует поле навыков")
    cleaned = raw.strip()
    if not cleaned:
        return ()
    return tuple(part.strip() for part in cleaned.split(";"))


class CsvSource:
    def __init__(self, candidates_csv: str, placements_csv: str) -> None:
        if not isinstance(candidates_csv, str) or not isinstance(placements_csv, str):
            raise ValueError("CSV-данные должны передаваться как строки")
        self._candidates_csv = candidates_csv
        self._placements_csv = placements_csv

    def load_candidates(self) -> tuple[Candidate, ...]:
        reader = csv.DictReader(io.StringIO(self._candidates_csv))
        if reader.fieldnames != ["candidate_id", "name", "skills"]:
            raise ValueError("Неверный заголовок CSV кандидатов")

        items: list[Candidate] = []
        for line_no, row in enumerate(reader, start=2):
            try:
                if None in row or any(val is None for val in row.values()):
                    raise ValueError("Неверное количество колонок")
                cid = int(row["candidate_id"].strip())
                skills = _parse_skills(row["skills"])
                items.append(Candidate(cid, row["name"], skills))
            except ValueError as exc:
                raise ValueError(f"Ошибка CSV кандидатов (строка {line_no}): {exc}") from exc
        return tuple(items)

    def load_placements(self) -> tuple[Placement, ...]:
        reader = csv.DictReader(io.StringIO(self._placements_csv))
        if reader.fieldnames != ["placement_id", "company", "required_skills", "capacity"]:
            raise ValueError("Неверный заголовок CSV мест практики")

        items: list[Placement] = []
        for line_no, row in enumerate(reader, start=2):
            try:
                if None in row or any(val is None for val in row.values()):
                    raise ValueError("Неверное количество колонок")
                pid = int(row["placement_id"].strip())
                cap = int(row["capacity"].strip())
                req_skills = _parse_skills(row["required_skills"])
                items.append(Placement(pid, row["company"], req_skills, cap))
            except ValueError as exc:
                raise ValueError(f"Ошибка CSV мест практики (строка {line_no}): {exc}") from exc
        return tuple(items)
