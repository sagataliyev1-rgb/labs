from __future__ import annotations

from collections.abc import Callable, Iterable
from functools import reduce

from model import (
    AllocationReport,
    Assignment,
    Candidate,
    Placement,
    UnassignedCandidate,
)

AllocationRule = Callable[[Iterable[Candidate], Iterable[Placement]], AllocationReport]


def _validate_collections(
    candidates: Iterable[Candidate],
    placements: Iterable[Placement],
) -> tuple[tuple[Candidate, ...], tuple[Placement, ...]]:
    cand_tuple = tuple(candidates)
    place_tuple = tuple(placements)

    seen_cand_ids: set[int] = set()
    for cand in cand_tuple:
        if not isinstance(cand, Candidate):
            raise ValueError("Ожидался объект Candidate")
        if cand.candidate_id in seen_cand_ids:
            raise ValueError(f"Повторяющийся ID кандидата: {cand.candidate_id}")
        seen_cand_ids.add(cand.candidate_id)

    seen_place_ids: set[int] = set()
    for place in place_tuple:
        if not isinstance(place, Placement):
            raise ValueError("Ожидался объект Placement")
        if place.placement_id in seen_place_ids:
            raise ValueError(f"Повторяющийся ID места практики: {place.placement_id}")
        seen_place_ids.add(place.placement_id)

    return cand_tuple, place_tuple


def is_strictly_compatible(candidate: Candidate, placement: Placement) -> tuple[bool, int]:
    """Фиксированное правило совместимости: 100% требуемых навыков есть у кандидата."""
    cand_set = set(candidate.skills)
    req_set = set(placement.required_skills)
    if req_set.issubset(cand_set):
        return True, len(req_set)
    return False, 0


def allocate_imperative(
    candidates: Iterable[Candidate],
    placements: Iterable[Placement],
) -> AllocationReport:
    """Императивная реализация: явные циклы и локальное состояние квот."""
    cand_tuple, place_tuple = _validate_collections(candidates, placements)

    if not cand_tuple:
        return AllocationReport(assigned=(), unassigned=())

    if not place_tuple:
        unassigned = [
            UnassignedCandidate(c.candidate_id, c.name, "Нет доступных мест практики")
            for c in cand_tuple
        ]
        unassigned.sort(key=lambda item: item.candidate_id)
        return AllocationReport(assigned=(), unassigned=tuple(unassigned))

    capacities: dict[int, int] = {p.placement_id: p.capacity for p in place_tuple}
    assigned: list[Assignment] = []
    unassigned: list[UnassignedCandidate] = []

    for cand in cand_tuple:
        chosen_place: Placement | None = None
        chosen_score = -1

        for place in place_tuple:
            if capacities[place.placement_id] <= 0:
                continue
            compatible, score = is_strictly_compatible(cand, place)
            if not compatible:
                continue
            if (
                chosen_place is None
                or score > chosen_score
                or (score == chosen_score and place.placement_id < chosen_place.placement_id)
            ):
                chosen_place = place
                chosen_score = score

        if chosen_place is not None:
            capacities[chosen_place.placement_id] -= 1
            assigned.append(
                Assignment(
                    candidate_id=cand.candidate_id,
                    candidate_name=cand.name,
                    placement_id=chosen_place.placement_id,
                    company=chosen_place.company,
                    matched_skills=chosen_score,
                )
            )
        else:
            unassigned.append(
                UnassignedCandidate(
                    candidate_id=cand.candidate_id,
                    candidate_name=cand.name,
                    reason="Не найдено подходящее место с доступной квотой",
                )
            )

    assigned.sort(key=lambda a: (-a.matched_skills, a.candidate_id, a.placement_id))
    unassigned.sort(key=lambda u: u.candidate_id)
    return AllocationReport(assigned=tuple(assigned), unassigned=tuple(unassigned))


def allocate_functional(
    candidates: Iterable[Candidate],
    placements: Iterable[Placement],
) -> AllocationReport:
    """Функциональная реализация: генераторы, свертка (reduce) и неизменяемые переходы."""
    cand_tuple, place_tuple = _validate_collections(candidates, placements)

    if not cand_tuple:
        return AllocationReport(assigned=(), unassigned=())

    if not place_tuple:
        sorted_unassigned = tuple(
            UnassignedCandidate(c.candidate_id, c.name, "Нет доступных мест практики")
            for c in sorted(cand_tuple, key=lambda item: item.candidate_id)
        )
        return AllocationReport(assigned=(), unassigned=sorted_unassigned)

    initial_caps = tuple((p.placement_id, p.capacity) for p in place_tuple)
    initial_state: tuple[
        tuple[tuple[int, int], ...],
        tuple[Assignment, ...],
        tuple[UnassignedCandidate, ...],
    ] = (initial_caps, (), ())

    def step(
        state: tuple[
            tuple[tuple[int, int], ...],
            tuple[Assignment, ...],
            tuple[UnassignedCandidate, ...],
        ],
        cand: Candidate,
    ) -> tuple[
        tuple[tuple[int, int], ...],
        tuple[Assignment, ...],
        tuple[UnassignedCandidate, ...],
    ]:
        caps, acc_assigned, acc_unassigned = state
        cap_lookup = dict(caps)

        matching_options = tuple(
            (score, -place.placement_id, place)
            for place in place_tuple
            if cap_lookup.get(place.placement_id, 0) > 0
            for compatible, score in (is_strictly_compatible(cand, place),)
            if compatible
        )

        if not matching_options:
            new_unassigned = acc_unassigned + (
                UnassignedCandidate(
                    candidate_id=cand.candidate_id,
                    candidate_name=cand.name,
                    reason="Не найдено подходящее место с доступной квотой",
                ),
            )
            return caps, acc_assigned, new_unassigned

        best_score, _, best_place = max(matching_options, key=lambda opt: (opt[0], opt[1]))
        next_caps = tuple(
            (pid, rem - 1 if pid == best_place.placement_id else rem)
            for pid, rem in caps
        )
        new_assigned = acc_assigned + (
            Assignment(
                candidate_id=cand.candidate_id,
                candidate_name=cand.name,
                placement_id=best_place.placement_id,
                company=best_place.company,
                matched_skills=best_score,
            ),
        )
        return next_caps, new_assigned, acc_unassigned

    _, raw_assigned, raw_unassigned = reduce(step, cand_tuple, initial_state)

    sorted_assigned = tuple(
        sorted(raw_assigned, key=lambda a: (-a.matched_skills, a.candidate_id, a.placement_id))
    )
    sorted_unassigned = tuple(sorted(raw_unassigned, key=lambda u: u.candidate_id))
    return AllocationReport(assigned=sorted_assigned, unassigned=sorted_unassigned)
