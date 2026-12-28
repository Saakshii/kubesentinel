from app.knowledge_base.search import HistoricalCaseSearch
from app.models.knowledge import HistoricalCase


def test_crashloop_case_scores_above_unrelated_case():
    rows = [
        HistoricalCase(
            failure_type="pod_crash_loop",
            resource_kind="Pod",
            namespace="payments",
            symptoms="CrashLoopBackOff repeated container restart",
            supporting_events="BackOff restarting container",
            search_text="",
        ),
        HistoricalCase(
            failure_type="node_resource_pressure",
            resource_kind="Node",
            namespace="",
            symptoms="disk pressure node not ready",
            supporting_events="NodeHasDiskPressure",
            search_text="",
        ),
    ]
    matches = HistoricalCaseSearch().search(
        rows,
        "CrashLoopBackOff container restart",
        limit=5,
    )
    assert matches
    assert matches[0][0].failure_type == "pod_crash_loop"
    assert matches[0][1] > 0
