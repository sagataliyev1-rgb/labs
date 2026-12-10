from __future__ import annotations

from model import AllocationReport, Candidate, Placement
from rules import allocate_functional, allocate_imperative
from service import PlacementAllocationService
from sources import CsvSource, MemorySource


def build_sample_data() -> tuple[tuple[Candidate, ...], tuple[Placement, ...], str, str]:
    candidates = (
        Candidate(1, "Алиса", ("python", "sql", "docker")),
        Candidate(2, "Дамир", ("python", "sql", "git")),
        Candidate(3, "Мадина", ("python", "docker", "linux")),
        Candidate(4, "Ерлан", ("html", "css", "js")),
        Candidate(5, "Айгерим", ("html", "css")),
        Candidate(6, "Тимур", ("java", "spring")),
        Candidate(7, "Динара", ("python", "sql")),
        Candidate(8, "Санжар", ("docker", "linux")),
    )
    placements = (
        Placement(10, "KaspiTech", ("python", "sql"), 2),
        Placement(20, "CloudLab", ("python", "docker", "linux"), 1),
        Placement(30, "WebStudio", ("html", "css"), 2),
        Placement(40, "FinCore", ("go", "kubernetes"), 1),
    )

    candidates_csv = (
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
    placements_csv = (
        "placement_id,company,required_skills,capacity\n"
        "10,KaspiTech,python;sql,2\n"
        "20,CloudLab,python;docker;linux,1\n"
        "30,WebStudio,html;css,2\n"
        "40,FinCore,go;kubernetes,1\n"
    )
    return candidates, placements, candidates_csv, placements_csv


def print_report(title: str, report: AllocationReport) -> None:
    print(f"=== {title} ===")
    print("Назначены:")
    if not report.assigned:
        print("  (нет)")
    for item in report.assigned:
        print(
            f"  [{item.candidate_id}] {item.candidate_name} -> "
            f"({item.placement_id}) {item.company} [совпадений: {item.matched_skills}]"
        )

    print("Нераспределены:")
    if not report.unassigned:
        print("  (нет)")
    for item in report.unassigned:
        print(f"  [{item.candidate_id}] {item.candidate_name}: {item.reason}")


def main() -> None:
    candidates, placements, candidates_csv, placements_csv = build_sample_data()

    try:
        mem_source = MemorySource(candidates, placements)
        csv_source = CsvSource(candidates_csv, placements_csv)

        report_mem_imp = PlacementAllocationService(mem_source, allocate_imperative).run()
        report_csv_fun = PlacementAllocationService(csv_source, allocate_functional).run()
    except ValueError as exc:
        print(f"Ошибка выполнения: {exc}")
        return

    assert report_mem_imp == report_csv_fun, "Расхождение между источниками или реализациями!"
    print_report("MemorySource + allocate_imperative", report_mem_imp)
    print()
    print_report("CsvSource + allocate_functional", report_csv_fun)


if __name__ == "__main__":
    main()
