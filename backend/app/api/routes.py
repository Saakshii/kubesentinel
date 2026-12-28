from datetime import datetime, timezone

from fastapi import APIRouter, Query

from app.core.config import get_settings
from app.schemas.cluster import ClusterOverview
from app.schemas.common import HealthResponse, PageResponse
from app.services.demo_service import DemoService
from app.services.cluster_service import ClusterDataService
from app.detection.engine import DetectionEngine
from app.schemas.detection import DetectionAlert
from app.agents.workflow import InvestigationWorkflow
from app.db import get_db
from app.models.investigation import Investigation
from app.schemas.investigation import InvestigationRequest, InvestigationResponse
import json
from fastapi import Depends
from sqlalchemy.orm import Session
from app.db import init_db, SessionLocal
from app.models.recommendation import Recommendation as RecommendationRow
from app.models.recommendation import RecommendationAudit
from app.recommendations.engine import RecommendationEngine
from app.schemas.recommendation import (
    AuditEntry,
    Recommendation,
    RecommendationCreate,
    RecommendationReview,
)
from app.models.knowledge import HistoricalCase as HistoricalCaseRow
from app.schemas.knowledge import (
    HistoricalCase,
    HistoricalCaseCreate,
    HistoricalMatch,
    ResolutionUpdate,
)
from app.knowledge_base.search import HistoricalCaseSearch

router = APIRouter()
demo = DemoService()
settings = get_settings()
cluster = ClusterDataService(settings=settings, demo=demo).initialize()
detector = DetectionEngine()
investigator = InvestigationWorkflow(ai_enabled=settings.ai_enabled)
recommendation_engine = RecommendationEngine()
knowledge_search = HistoricalCaseSearch()
init_db()


def _seed_historical_cases() -> None:
    db = SessionLocal()
    try:
        if db.query(HistoricalCaseRow).count() == 0:
            seed_cases = [
                HistoricalCaseRow(
                    failure_type="pod_crash_loop",
                    resource_kind="Pod",
                    resource_name="historical-payment-api",
                    namespace="payments",
                    symptoms="CrashLoopBackOff, repeated container restarts",
                    supporting_events="BackOff: Back-off restarting failed container",
                    investigation_summary="Container startup failed after an application configuration change.",
                    recommendations="Inspect logs, verify configuration and image availability.",
                    resolution_notes="A corrected configuration removed the startup failure.",
                    simulated=True,
                ),
                HistoricalCaseRow(
                    failure_type="pod_pending",
                    resource_kind="Pod",
                    resource_name="historical-worker",
                    namespace="payments",
                    symptoms="Pod remained Pending; node scheduling unavailable",
                    supporting_events="FailedScheduling: insufficient cpu",
                    investigation_summary="Pod requests exceeded currently allocatable CPU.",
                    recommendations="Review requests and limits; inspect node capacity.",
                    resolution_notes="Requests were reviewed and scheduling capacity became available.",
                    simulated=True,
                ),
                HistoricalCaseRow(
                    failure_type="node_resource_pressure",
                    resource_kind="Node",
                    resource_name="historical-node-c",
                    namespace="",
                    symptoms="Disk pressure and node NotReady condition",
                    supporting_events="NodeHasDiskPressure; NodeNotReady",
                    investigation_summary="Node pressure preceded scheduling and pod health issues.",
                    recommendations="Inspect node conditions and disk capacity.",
                    resolution_notes="Node pressure was resolved by the operations team.",
                    simulated=True,
                ),
            ]
            db.add_all(seed_cases)
            db.commit()
    finally:
        db.close()


_seed_historical_cases()


def _get_alerts():
    return detector.detect(
        pods=cluster.pods(),
        deployments=cluster.deployments(),
        nodes=cluster.nodes(),
        events=cluster.events(),
        simulated=cluster.active_mode == "demo",
        active_scenarios=demo.active_scenarios,
    )


@router.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="healthy",
        app=settings.app_name,
        mode=cluster.active_mode,
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/api/cluster/overview", response_model=ClusterOverview)
def cluster_overview() -> ClusterOverview:
    return cluster.overview()


@router.get("/api/cluster/nodes")
def nodes(limit: int = Query(default=100, ge=1, le=100), offset: int = Query(default=0, ge=0)):
    items = cluster.nodes()
    return PageResponse(items=items[offset:offset + limit], total=len(items), limit=limit, offset=offset)


@router.get("/api/namespaces")
def namespaces(limit: int = Query(default=100, ge=1, le=100), offset: int = Query(default=0, ge=0)):
    items = cluster.namespaces()
    return PageResponse(items=items[offset:offset + limit], total=len(items), limit=limit, offset=offset)


@router.get("/api/pods")
def pods(
    namespace: str | None = None,
    status: str | None = None,
    limit: int = Query(default=100, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    items = cluster.pods(namespace=namespace, status=status)
    return PageResponse(items=items[offset:offset + limit], total=len(items), limit=limit, offset=offset)


@router.get("/api/deployments")
def deployments(limit: int = Query(default=100, ge=1, le=100), offset: int = Query(default=0, ge=0)):
    items = cluster.deployments()
    return PageResponse(items=items[offset:offset + limit], total=len(items), limit=limit, offset=offset)


@router.get("/api/replicasets")
def replica_sets(limit: int = Query(default=100, ge=1, le=100), offset: int = Query(default=0, ge=0)):
    items = cluster.replica_sets()
    return PageResponse(items=items[offset:offset + limit], total=len(items), limit=limit, offset=offset)


@router.get("/api/services")
def services(limit: int = Query(default=100, ge=1, le=100), offset: int = Query(default=0, ge=0)):
    items = cluster.services()
    return PageResponse(items=items[offset:offset + limit], total=len(items), limit=limit, offset=offset)


@router.get("/api/events")
def events(limit: int = Query(default=100, ge=1, le=100), offset: int = Query(default=0, ge=0)):
    items = cluster.events()
    return PageResponse(items=items[offset:offset + limit], total=len(items), limit=limit, offset=offset)


@router.get("/api/alerts")
def alerts():
    detections = _get_alerts()
    return {
        "items": detections,
        "total": len(detections),
        "simulated": cluster.active_mode == "demo",
        "mode": cluster.active_mode,
        "fallback_reason": cluster.fallback_reason,
    }


@router.get("/api/resources/nodes")
def node_resources():
    nodes = cluster.nodes()
    return {
        "items": [
            {
                "name": node.name,
                "cpu_capacity": node.cpu_capacity,
                "memory_capacity": node.memory_capacity,
                "cpu_usage": node.cpu_usage,
                "memory_usage": node.memory_usage,
                "available": node.cpu_usage is not None or node.memory_usage is not None,
                "simulated": node.simulated,
            }
            for node in nodes
        ],
        "total": len(nodes),
    }


@router.get("/api/investigations")
def investigations(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    rows = db.query(Investigation).order_by(Investigation.created_at.desc()).offset(offset).limit(limit).all()
    items = []
    for row in rows:
        result = json.loads(row.result_json)
        items.append({
            "id": row.id,
            "alert_id": row.alert_id,
            "status": row.status,
            "investigation_mode": row.investigation_mode,
            "summary": row.summary,
            "findings": result.get("findings", []),
            "missing_information": result.get("missing_information", []),
            "simulated": row.simulated,
            "created_at": row.created_at,
        })
    total = db.query(Investigation).count()
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.post("/api/investigations", response_model=InvestigationResponse)
def create_investigation(
    request: InvestigationRequest,
    db: Session = Depends(get_db),
):
    alerts = _get_alerts()
    alert = next((item for item in alerts if item.id == request.alert_id), None)
    if alert is None:
        alert = DetectionAlert.model_validate({
            "id": request.alert_id,
            "rule": "manual_investigation",
            "severity": "Informational",
            "title": "Manual investigation",
            "explanation": "No matching detection was available; evidence is limited.",
            "namespace": request.namespace,
            "resource_kind": request.resource_kind,
            "resource_name": request.resource_name,
            "evidence": [],
            "detected_at": datetime.now(timezone.utc),
            "simulated": cluster.active_mode == "demo",
        })

    findings, status, missing, mode = investigator.investigate(
        alert,
        pods=cluster.pods(),
        deployments=cluster.deployments(),
        nodes=cluster.nodes(),
        events=cluster.events(),
    )
    summary = (
        f"Investigation of {alert.resource_kind} {alert.resource_name}: "
        f"{findings[0].facts[0] if findings and findings[0].facts else 'insufficient evidence was available.'}"
    )
    result = {
        "findings": [finding.model_dump(mode="json") for finding in findings],
        "missing_information": missing,
    }
    row = Investigation(
        issue_key=alert.rule,
        resource_kind=alert.resource_kind,
        resource_name=alert.resource_name,
        status=status,
        summary=summary,
        alert_id=alert.id,
        investigation_mode=mode,
        result_json=json.dumps(result),
        simulated=alert.simulated,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return InvestigationResponse(
        id=row.id,
        alert_id=row.alert_id,
        status=status,
        investigation_mode=mode,
        summary=summary,
        findings=findings,
        missing_information=missing,
        simulated=row.simulated,
        created_at=row.created_at,
    )


def _recommendation_response(row: RecommendationRow) -> Recommendation:
    evidence = [
        item for item in json.loads(row.evidence_json)
    ]
    return Recommendation(
        id=row.id,
        alert_id=row.alert_id,
        investigation_id=row.investigation_id,
        action=row.action,
        reason=row.reason,
        evidence=evidence,
        expected_outcome=row.expected_outcome,
        risk_level=row.risk_level,
        verification_steps=json.loads(row.verification_json),
        human_review_status=row.human_review_status,
        reviewed_by=row.reviewed_by,
        review_note=row.review_note,
        simulated=row.simulated,
        created_at=row.created_at,
        reviewed_at=row.reviewed_at,
    )


@router.get("/api/recommendations")
def recommendations(
    status: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    query = db.query(RecommendationRow)
    if status:
        query = query.filter(RecommendationRow.human_review_status == status)
    rows = query.order_by(RecommendationRow.created_at.desc()).offset(offset).limit(limit).all()
    total = query.count()
    return {
        "items": [_recommendation_response(row) for row in rows],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.post("/api/recommendations", response_model=Recommendation)
def create_recommendation(
    request: RecommendationCreate,
    db: Session = Depends(get_db),
):
    alert = next(
        (item for item in _get_alerts() if item.id == request.alert_id),
        None,
    )
    if alert is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Unknown alert")

    data = recommendation_engine.generate(alert, request.investigation_id)
    row = RecommendationRow(
        alert_id=data["alert_id"],
        investigation_id=data["investigation_id"],
        action=data["action"],
        reason=data["reason"],
        evidence_json=json.dumps([item.model_dump(mode="json") for item in data["evidence"]]),
        expected_outcome=data["expected_outcome"],
        risk_level=data["risk_level"],
        verification_json=json.dumps(data["verification_steps"]),
        human_review_status=data["human_review_status"],
        simulated=data["simulated"],
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    audit = RecommendationAudit(
        action="created",
        recommendation_id=row.id,
        actor="KubeSentinel",
        detail="Recommendation generated; no infrastructure action was performed.",
    )
    db.add(audit)
    db.commit()
    return _recommendation_response(row)


@router.post("/api/recommendations/{recommendation_id}/review", response_model=Recommendation)
def review_recommendation(
    recommendation_id: int,
    review: RecommendationReview,
    db: Session = Depends(get_db),
):
    row = db.query(RecommendationRow).filter(RecommendationRow.id == recommendation_id).first()
    if row is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Unknown recommendation")

    row.human_review_status = review.status
    row.reviewed_by = review.reviewer
    row.review_note = review.note or None
    row.reviewed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(row)

    audit = RecommendationAudit(
        action="reviewed",
        recommendation_id=row.id,
        actor=review.reviewer,
        detail=f"Status changed to {review.status}. {review.note}".strip(),
    )
    db.add(audit)
    db.commit()
    return _recommendation_response(row)


@router.get("/api/recommendations/{recommendation_id}/audit")
def recommendation_audit(
    recommendation_id: int,
    db: Session = Depends(get_db),
):
    rows = (
        db.query(RecommendationAudit)
        .filter(RecommendationAudit.recommendation_id == recommendation_id)
        .order_by(RecommendationAudit.created_at.desc())
        .all()
    )
    return {
        "items": [
            AuditEntry(
                id=row.id,
                action=row.action,
                recommendation_id=row.recommendation_id,
                actor=row.actor,
                detail=row.detail,
                created_at=row.created_at,
            )
            for row in rows
        ],
        "total": len(rows),
    }


def _historical_case_response(row: HistoricalCaseRow) -> HistoricalCase:
    return HistoricalCase(
        id=row.id,
        failure_type=row.failure_type,
        resource_kind=row.resource_kind,
        resource_name=row.resource_name,
        namespace=row.namespace,
        symptoms=row.symptoms,
        supporting_events=row.supporting_events,
        investigation_summary=row.investigation_summary,
        recommendations=row.recommendations,
        resolution_notes=row.resolution_notes,
        simulated=row.simulated,
        created_at=row.created_at,
    )


@router.get("/api/knowledge/cases")
def historical_cases(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(HistoricalCaseRow)
        .order_by(HistoricalCaseRow.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    total = db.query(HistoricalCaseRow).count()
    return {
        "items": [_historical_case_response(row) for row in rows],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.post("/api/knowledge/cases", response_model=HistoricalCase)
def create_historical_case(
    request: HistoricalCaseCreate,
    db: Session = Depends(get_db),
):
    searchable = " ".join([
        request.failure_type,
        request.resource_kind,
        request.resource_name,
        request.namespace,
        request.symptoms,
        request.supporting_events,
        request.investigation_summary,
        request.resolution_notes,
    ])
    row = HistoricalCaseRow(
        failure_type=request.failure_type,
        resource_kind=request.resource_kind,
        resource_name=request.resource_name,
        namespace=request.namespace,
        symptoms=request.symptoms,
        supporting_events=request.supporting_events,
        investigation_summary=request.investigation_summary,
        recommendations=request.recommendations,
        resolution_notes=request.resolution_notes,
        simulated=request.simulated,
        search_text=searchable,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _historical_case_response(row)


@router.get("/api/knowledge/search")
def search_historical_cases(
    q: str = Query(min_length=1, max_length=500),
    limit: int = Query(default=5, ge=1, le=20),
    db: Session = Depends(get_db),
):
    rows = db.query(HistoricalCaseRow).all()
    matches = knowledge_search.search(rows, q, limit)
    return {
        "items": [
            HistoricalMatch(
                case=_historical_case_response(row),
                similarity_score=score,
                match_basis=basis,
                confirmed_for_current_failure=False,
            )
            for row, score, basis in matches
        ],
        "total": len(matches),
        "query": q,
        "disclaimer": "Historical matches are not confirmed explanations of the current failure.",
    }


@router.post("/api/knowledge/cases/{case_id}/resolution", response_model=HistoricalCase)
def record_case_resolution(
    case_id: int,
    request: ResolutionUpdate,
    db: Session = Depends(get_db),
):
    row = db.query(HistoricalCaseRow).filter(HistoricalCaseRow.id == case_id).first()
    if row is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Unknown historical case")
    row.resolution_notes = request.resolution_notes
    db.commit()
    db.refresh(row)
    return _historical_case_response(row)


SCENARIOS = [
    {"id": "crashloop", "name": "CrashLoopBackOff", "description": "Simulate repeated container restarts.", "simulated": True},
    {"id": "image-pull", "name": "Image Pull Failure", "description": "Simulate an unavailable container image.", "simulated": True},
    {"id": "pending-pod", "name": "Pending Pod", "description": "Simulate insufficient scheduling capacity.", "simulated": True},
    {"id": "failed-deployment", "name": "Failed Deployment", "description": "Simulate unavailable rollout replicas.", "simulated": True},
    {"id": "high-cpu", "name": "High CPU", "description": "Simulate sustained CPU pressure.", "simulated": True},
    {"id": "high-memory", "name": "High Memory", "description": "Simulate memory pressure.", "simulated": True},
    {"id": "node-pressure", "name": "Node Resource Pressure", "description": "Simulate disk pressure on a worker node.", "simulated": True},
]


@router.get("/api/demo/scenarios")
def demo_scenarios():
    return {"items": SCENARIOS, "total": len(SCENARIOS), "simulated": True}


@router.post("/api/demo/scenarios/{scenario_id}")
def activate_scenario(scenario_id: str):
    scenario = next((item for item in SCENARIOS if item["id"] == scenario_id), None)
    if scenario is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Unknown demo scenario")
    demo.activate_scenario(scenario_id)
    return {
        "activated": True,
        "scenario": scenario,
        "message": "Scenario activated in simulated demo data only.",
        "simulated": True,
    }
