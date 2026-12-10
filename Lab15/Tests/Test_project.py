from __future__ import annotations

import unittest

from model import AllocationReport, Assignment, Candidate, Placement, UnassignedCandidate
from rules import allocate_functional, allocate_imperative
from service import PlacementAllocationService
from sources import CsvSource, MemorySource


class InternshipAllocationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.candidates = (
            Candidate(1, "Алиса", ("python", "sql", "docker")),
            Candidate(2, "Дамир", ("python", "sql", "git")),
            Candidate(3, "Мадина", ("python", "docker", "linux")),
            Candidate(4, "Ерлан", ("html", "css", "js")),
            Candidate(5, "Айгерим", ("html", "css")),
            Candidate(6, "Тимур", ("java", "spring")),
            Candidate(7, "Динара", ("python", "sql")),
            Candidate(8, "Санжар", ("docker", "linux")),
        )
        self.placements = (
            Placement(10, "KaspiTech", ("python", "sql"), 2),
            Placement(20, "CloudLab", ("python", "docker", "linux"), 1),
            Placement(30, "WebStudio", ("html", "css"), 2),
            Placement(40, "FinCore", ("go", "kubernetes"), 1),
        )
        self.candidates_csv = (
            "candidate_id,name,skills\n"
            "1,Алиса,python;sql;docker\n"
            "2,Дамир,python;sql;git\n"
            "3,Мадина,python;docker;linux\n"
            "4,Ерлан,html;css;js\n"
            "5,Айгерим,html;css\n"
            "6,Тимур,java;spring\n"
            "7,Динара,python;sql\n"
            "8,Санжар,docker;linux\n"
        )
        self.placements_csv = (
            "placement_id,company,required_skills,capacity\n"
            "10,KaspiTech,python;sql,2\n"
            "20,CloudLab,python;docker;linux,1\n"
            "30,WebStudio,html;css,2\n"
            "40,FinCore,go;kubernetes,1\n"
        )

    def test_01_standard_allocation_exact_result(self) -> None:
        expected = AllocationReport(
            assigned=(
                Assignment(3, "Мадина", 20, "CloudLab", 3),
                Assignment(1, "Алиса", 10, "KaspiTech", 2),
                Assignment(2, "Дамир", 10, "KaspiTech", 2),
                Assignment(4, "Ерлан", 30, "WebStudio", 2),
                Assignment(5, "Айгерим", 30, "WebStudio", 2),
            ),
            unassigned=(
                UnassignedCandidate(6, "Тимур", "Не найдено подходящее место с доступной квотой"),
                UnassignedCandidate(7, "Динара", "Не найдено подходящее место с доступной квотой"),
                UnassignedCandidate(8, "Санжар", "Не найдено подходящее место с доступной квотой"),
            ),
        )
        self.assertEqual(allocate_imperative(self.candidates, self.placements), expected)
        self.assertEqual(allocate_functional(self.candidates, self.placements), expected)

    def test_02_empty_candidates_returns_empty_report(self) -> None:
        empty_report = AllocationReport(assigned=(), unassigned=())
        self.assertEqual(allocate_imperative((), self.placements), empty_report)
        self.assertEqual(allocate_functional((), self.placements), empty_report)

    def test_03_empty_placements_marks_all_unassigned(self) -> None:
        imp = allocate_imperative(self.candidates[:2], ())
        fun = allocate_functional(self.candidates[:2], ())
        expected = AllocationReport(
            assigned=(),
            unassigned=(
                UnassignedCandidate(1, "Алиса", "Нет доступных мест практики"),
                UnassignedCandidate(2, "Дамир", "Нет доступных мест практики"),
            ),
        )
        self.assertEqual(imp, expected)
        self.assertEqual(fun, expected)

    def test_04_zero_capacity_boundary(self) -> None:
        zero_place = (Placement(99, "ZeroCorp", ("python",), 0),)
        cand = (Candidate(1, "Алиса", ("python",)),)
        imp = allocate_imperative(cand, zero_place)
        fun = allocate_functional(cand, zero_place)
        self.assertEqual(imp.assigned, ())
        self.assertEqual(len(imp.unassigned), 1)
        self.assertEqual(imp, fun)

    def test_05_tie_breaker_by_placement_id(self) -> None:
        cands = (Candidate(1, "Алиса", ("python",)),)
        places = (
            Placement(50, "Beta", ("python",), 1),
            Placement(10, "Alpha", ("python",), 1),
        )
        imp = allocate_imperative(cands, places)
        fun = allocate_functional(cands, places)
        self.assertEqual(imp.assigned[0].placement_id, 10)
        self.assertEqual(imp, fun)

    def test_06_equivalence_across_all_source_and_rule_combinations(self) -> None:
        mem = MemorySource(self.candidates, self.placements)
        csv_src = CsvSource(self.candidates_csv, self.placements_csv)

        r1 = PlacementAllocationService(mem, allocate_imperative).run()
        r2 = PlacementAllocationService(mem, allocate_functional).run()
        r3 = PlacementAllocationService(csv_src, allocate_imperative).run()
        r4 = PlacementAllocationService(csv_src, allocate_functional).run()

        self.assertEqual(r1, r2)
        self.assertEqual(r2, r3)
        self.assertEqual(r3, r4)

    def test_07_input_immutability_and_idempotency(self) -> None:
        cand_snapshot = tuple(self.candidates)
        place_snapshot = tuple(self.placements)

        first = allocate_functional(self.candidates, self.placements)
        second = allocate_functional(self.candidates, self.placements)

        self.assertEqual(first, second)
        self.assertEqual(self.candidates, cand_snapshot)
        self.assertEqual(self.placements, place_snapshot)

    def test_08_duplicate_candidate_id_raises(self) -> None:
        dup_cands = (
            Candidate(1, "Алиса", ("python",)),
            Candidate(1, "Дубль", ("sql",)),
        )
        with self.assertRaises(ValueError):
            allocate_imperative(dup_cands, self.placements)
        with self.assertRaises(ValueError):
            allocate_functional(dup_cands, self.placements)

    def test_09_duplicate_placement_id_raises(self) -> None:
        dup_places = (
            Placement(10, "FirmA", ("python",), 1),
            Placement(10, "FirmB", ("sql",), 1),
        )
        with self.assertRaises(ValueError):
            allocate_imperative(self.candidates, dup_places)
        with self.assertRaises(ValueError):
            allocate_functional(self.candidates, dup_places)

    def test_10_model_invariants_validation(self) -> None:
        with self.assertRaises(ValueError):
            Candidate(0, "Алиса", ("python",))
        with self.assertRaises(ValueError):
            Candidate(1, "   ", ("python",))
        with self.assertRaises(ValueError):
            Candidate(1, "Алиса", ())
        with self.assertRaises(ValueError):
            Placement(1, "Firm", ("python",), -1)

    def test_11_frozen_dataclasses_reject_mutation(self) -> None:
        cand = Candidate(1, "Алиса", ("python",))
        with self.assertRaises(AttributeError):
            cand.name = "Новое имя"  # type: ignore[misc]

    def test_12_malformed_csv_raises_value_error(self) -> None:
        bad_header = CsvSource("id,name,skills\n1,Алиса,python", self.placements_csv)
        with self.assertRaises(ValueError):
            bad_header.load_candidates()

        bad_capacity = CsvSource(
            self.candidates_csv,
            "placement_id,company,required_skills,capacity\n10,Firm,python,not_a_number",
        )
        with self.assertRaises(ValueError):
            bad_capacity.load_placements()


if __name__ == "__main__":
    unittest.main()
