from __future__ import annotations

from model import AllocationReport
from rules import AllocationRule, allocate_imperative
from sources import DataSource


class PlacementAllocationService:
    def __init__(
        self,
        source: DataSource,
        rule: AllocationRule = allocate_imperative,
    ) -> None:
        self._source = source
        self._rule = rule

    def run(self) -> AllocationReport:
        candidates = self._source.load_candidates()
        placements = self._source.load_placements()
        return self._rule(candidates, placements)
