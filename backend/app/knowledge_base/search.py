import re
from collections import Counter

from app.models.knowledge import HistoricalCase


class HistoricalCaseSearch:
    def search(self, rows: list[HistoricalCase], query: str, limit: int = 10) -> list[tuple[HistoricalCase, float, str]]:
        query_terms = set(self._terms(query))
        matches: list[tuple[HistoricalCase, float, str]] = []

        for row in rows:
            fields = " ".join([
                row.failure_type or "",
                row.resource_kind or "",
                row.resource_name or "",
                row.namespace or "",
                row.symptoms or "",
                row.supporting_events or "",
                row.investigation_summary or "",
                row.resolution_notes or "",
            ])
            field_terms = set(self._terms(fields))
            overlap = query_terms & field_terms

            failure_match = bool(query_terms & set(self._terms(row.failure_type)))
            score = len(overlap) / max(len(query_terms), 1) if query_terms else 0.0
            if failure_match:
                score = min(score + 0.35, 1.0)

            if score > 0:
                basis = "Failure type and symptom text similarity"
                matches.append((row, round(score, 3), basis))

        matches.sort(
            key=lambda item: (
                -item[1],
                -(item[0].created_at.timestamp() if item[0].created_at is not None else 0),
            )
        )
        return matches[:limit]

    @staticmethod
    def _terms(text: str) -> list[str]:
        return [
            term.lower()
            for term in re.findall(r"[a-zA-Z0-9_-]+", text or "")
            if len(term) >= 3
        ]
