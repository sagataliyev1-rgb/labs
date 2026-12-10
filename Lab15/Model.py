from __future__ import annotations

from dataclasses import dataclass


def _normalize_skills(raw_skills: tuple[str, ...], field_label: str) -> tuple[str, ...]:
    if not isinstance(raw_skills, tuple):
        raise ValueError(f"{field_label} должны храниться в кортеже")
    if not raw_skills:
        raise ValueError(f"Список «{field_label}» не может быть пустым")

    normalized: list[str] = []
    seen: set[str] = set()
    for skill in raw_skills:
        if not isinstance(skill, str) or not skill.strip():
            raise ValueError(f"Каждый элемент в «{field_label}» должен быть непустой строкой")
        clean = skill.strip().lower()
        if clean not in seen:
            seen.add(clean)
            normalized.append(clean)
    return tuple(normalized)


@dataclass(frozen=True)
class Candidate:
    candidate_id: int
    name: str
    skills: tuple[str, ...]

    def __post_init__(self) -> None:
        if type(self.candidate_id) is not int or self.candidate_id <= 0:
            raise ValueError("ID кандидата должен быть положительным целым числом")
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Имя кандидата не задано")

        clean_skills = _normalize_skills(self.skills, "Навыки кандидата")
        object.__setattr__(self, "name", self.name.strip())
        object.__setattr__(self, "skills", clean_skills)


@dataclass(frozen=True)
class Placement:
    placement_id: int
    company: str
    required_skills: tuple[str, ...]
    capacity: int

    def __post_init__(self) -> None:
        if type(self.placement_id) is not int or self.placement_id <= 0:
            raise ValueError("ID места практики должен быть положительным целым числом")
        if not isinstance(self.company, str) or not self.company.strip():
            raise ValueError("Название места практики не задано")
        if type(self.capacity) is not int or self.capacity < 0:
            raise ValueError("Вместимость должна быть целым числом >= 0")

        clean_skills = _normalize_skills(self.required_skills, "Требуемые навыки")
        object.__setattr__(self, "company", self.company.strip())
        object.__setattr__(self, "required_skills", clean_skills)


@dataclass(frozen=True)
class Assignment:
    candidate_id: int
    candidate_name: str
    placement_id: int
    company: str
    matched_skills: int


@dataclass(frozen=True)
class UnassignedCandidate:
    candidate_id: int
    candidate_name: str
    reason: str


@dataclass(frozen=True)
class AllocationReport:
    assigned: tuple[Assignment, ...]
    unassigned: tuple[UnassignedCandidate, ...]
