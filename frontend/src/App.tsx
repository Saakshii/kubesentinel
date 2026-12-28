import { lazy, Suspense, useCallback, useEffect, useMemo, useState } from "react";
import { api } from "./services/api";
import type {
  Alert,
  ClusterEvent,
  ClusterOverview,
  Investigation,
  Node,
  Pod,
  Recommendation,
  Scenario,
} from "./types";

type Page = "overview" | "alerts" | "workloads" | "nodes" | "events" | "investigations" | "recommendations" | "demo";
const ResourceChart = lazy(() => import("./components/ResourceChart"));

const pages: { id: Page; label: string; section: string }[] = [
  { id: "overview", label: "Overview", section: "MONITOR" },
  { id: "alerts", label: "Alerts", section: "MONITOR" },
  { id: "workloads", label: "Workloads", section: "EXPLORE" },
  { id: "nodes", label: "Nodes", section: "EXPLORE" },
  { id: "events", label: "Events", section: "EXPLORE" },
  { id: "investigations", label: "Investigations", section: "OPERATE" },
  { id: "recommendations", label: "Recommendations", section: "OPERATE" },
  { id: "demo", label: "Demo scenarios", section: "SANDBOX" },
];

function Status({ status }: { status: string }) {
  const healthy = status === "Running" || status === "Ready" || status === "Available";
  return <span className={`status ${healthy ? "healthy" : "unhealthy"}`}><i />{status}</span>;
}

function MetricCard({
  label,
  value,
  hint,
  tone = "default",
  onClick,
}: {
  label: string;
  value: string | number;
  hint: string;
  tone?: string;
  onClick?: () => void;
}) {
  return (
    <article className={`metric-card ${tone} ${onClick ? "interactive" : ""}`} onClick={onClick}>
      <div className="metric-label">{label}</div>
      <div className="metric-value">{value}</div>
      <div className="metric-hint">{hint}</div>
    </article>
  );
}

export default function App() {
  const [page, setPage] = useState<Page>("overview");
  const [overview, setOverview] = useState<ClusterOverview | null>(null);
  const [pods, setPods] = useState<Pod[]>([]);
  const [nodes, setNodes] = useState<Node[]>([]);
  const [events, setEvents] = useState<ClusterEvent[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [investigations, setInvestigations] = useState<Investigation[]>([]);
  const [recommendations, setRecommendations] = useState<Recommendation[]>([]);
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [namespace, setNamespace] = useState("all");
  const [podStatus, setPodStatus] = useState("all");
  const [alertSeverity, setAlertSeverity] = useState("all");
  const [selectedPod, setSelectedPod] = useState<Pod | null>(null);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [updatedAt, setUpdatedAt] = useState<Date | null>(null);
  const [busyId, setBusyId] = useState<string | number | null>(null);

  const refresh = useCallback(async (quiet = false) => {
    if (!quiet) setLoading(true);
    try {
      const [cluster, podPage, nodePage, eventPage, alertPage, investigationPage, recommendationPage, scenarioPage] =
        await Promise.all([
          api.overview(), api.pods(), api.nodes(), api.events(), api.alerts(),
          api.investigations(), api.recommendations(), api.scenarios(),
        ]);
      setOverview(cluster);
      setPods(podPage.items);
      setNodes(nodePage.items);
      setEvents(eventPage.items);
      setAlerts(alertPage.items);
      setInvestigations(investigationPage.items);
      setRecommendations(recommendationPage.items);
      setScenarios(scenarioPage.items);
      setUpdatedAt(new Date());
      setError("");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not load cluster data.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
    const timer = window.setInterval(() => void refresh(true), 30_000);
    return () => window.clearInterval(timer);
  }, [refresh]);

  const namespaces = useMemo(() => Array.from(new Set(pods.map((pod) => pod.namespace))).sort(), [pods]);
  const podStatuses = useMemo(() => Array.from(new Set(pods.map((pod) => pod.status))).sort(), [pods]);
  const filteredPods = useMemo(() => pods.filter((pod) =>
    (namespace === "all" || pod.namespace === namespace) &&
    (podStatus === "all" || pod.status === podStatus),
  ), [namespace, podStatus, pods]);
  const filteredAlerts = useMemo(
    () => alerts.filter((alert) => alertSeverity === "all" || alert.severity === alertSeverity),
    [alertSeverity, alerts],
  );
  const nodeUsage = nodes.flatMap((node) => {
    const cpu = Number.parseFloat(node.cpu_usage ?? "");
    const memory = Number.parseFloat(node.memory_usage ?? "");
    if (!Number.isFinite(cpu) && !Number.isFinite(memory)) return [];
    return [{ name: node.name, cpu: Number.isFinite(cpu) ? cpu : null, memory: Number.isFinite(memory) ? memory : null }];
  });

  async function runAction(id: string | number, action: () => Promise<unknown>, message: string) {
    setBusyId(id);
    setError("");
    try {
      await action();
      setNotice(message);
      await refresh(true);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "The action failed.");
    } finally {
      setBusyId(null);
    }
  }

  function startInvestigation(alert: Alert) {
    void runAction(alert.id, () => api.createInvestigation(alert), `Investigation created for ${alert.resource_name}.`);
    setPage("investigations");
  }

  function createRecommendation(alert: Alert) {
    void runAction(alert.id, () => api.createRecommendation(alert.id), `Recommendation added for ${alert.resource_name}.`);
    setPage("recommendations");
  }

  function reviewRecommendation(item: Recommendation, status: "Approved" | "Rejected") {
    void runAction(item.id, () => api.reviewRecommendation(item.id, status), `Recommendation ${status.toLowerCase()}.`);
  }

  function activateScenario(id: string) {
    void runAction(id, () => api.activateScenario(id), "Demo scenario activated. No cluster resources were changed.");
  }

  function podAlert(pod: Pod) {
    return alerts.find((alert) => alert.resource_name === pod.name && alert.namespace === pod.namespace);
  }

  const title = pages.find((item) => item.id === page)?.label ?? "Overview";

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <button className="brand" onClick={() => setPage("overview")} aria-label="KubeSentinel overview">
          <span className="brand-mark">K</span><span>Kube<span>Sentinel</span></span>
        </button>
        <div className="cluster-switcher">
          <span className="cluster-icon">⌘</span>
          <span className="cluster-copy"><small>CLUSTER</small><strong>{overview?.mode === "real" ? "Connected cluster" : "demo-cluster"}</strong></span>
          <span className="cluster-caret">⌄</span>
        </div>
        <nav className="side-nav" aria-label="Main navigation">
          {(["MONITOR", "EXPLORE", "OPERATE", "SANDBOX"] as const).map((section) => (
            <div className="nav-section" key={section}>
              <div className="nav-heading">{section}</div>
              {pages.filter((item) => item.section === section).map((item, index) => (
                <button key={item.id} className={`nav-item ${page === item.id ? "selected" : ""}`} onClick={() => setPage(item.id)}>
                  <span className="nav-icon">{["◈", "◉", "▦", "⌂", "≋", "⌕", "✓", "◇"][pages.indexOf(item)]}</span>
                  <span>{item.label}</span>
                  {item.id === "alerts" && alerts.length > 0 && <span className="nav-count">{alerts.length}</span>}
                </button>
              ))}
            </div>
          ))}
        </nav>
        <div className="sidebar-footer">
          <div className="mode-indicator"><span className={overview?.simulated ? "mode-dot demo" : "mode-dot"} />{overview?.simulated ? "Demo data" : "Live cluster"}</div>
          <span>v0.1.0 · Phase 7</span>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumbs"><span>Clusters</span><b>/</b><strong>{title}</strong></div>
          <div className="top-actions">
            <span className="last-updated">{updatedAt ? `Updated ${updatedAt.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}` : "Connecting…"}</span>
            <button className={`icon-button ${loading ? "spinning" : ""}`} onClick={() => void refresh()} title="Refresh data" aria-label="Refresh data">↻</button>
            <button className="user-avatar" title="Current user">S</button>
          </div>
        </header>

        <div className="page-content">
          <div className="page-heading">
            <div><div className="overline">{overview?.mode === "real" ? "LIVE CLUSTER" : "SIMULATED ENVIRONMENT"}</div><h1>{page === "overview" ? "Cluster overview" : title}</h1></div>
            <div className="heading-actions">
              {overview && <span className={`connection-pill ${overview.cluster_health.toLowerCase()}`}><i />{overview.cluster_health}</span>}
              {page === "overview" && <button className="button primary" onClick={() => setPage("demo")}>Run a demo scenario <span>＋</span></button>}
            </div>
          </div>

          {error && <div role="alert" className="toast error-toast"><strong>Could not load data</strong><span>{error}</span><button onClick={() => setError("")}>×</button></div>}
          {notice && <div role="status" className="toast success-toast"><span>{notice}</span><button onClick={() => setNotice("")}>×</button></div>}

          {loading && !overview ? <div className="loading-state"><span className="spinner" />Connecting to cluster…</div> : null}

          {page === "overview" && overview && (
            <>
              <section className="metric-grid">
                <MetricCard label="NODES" value={`${overview.healthy_nodes}/${overview.total_nodes}`} hint="Ready nodes" tone="blue" onClick={() => setPage("nodes")} />
                <MetricCard label="NAMESPACES" value={overview.total_namespaces} hint="Active namespaces" onClick={() => setPage("workloads")} />
                <MetricCard label="DEPLOYMENTS" value={overview.total_deployments} hint="Discovered workloads" onClick={() => setPage("workloads")} />
                <MetricCard label="PODS" value={overview.total_pods} hint={`${overview.unhealthy_pods} need attention`} tone={overview.unhealthy_pods > 0 ? "amber" : "default"} onClick={() => setPage("workloads")} />
                <MetricCard label="OPEN ALERTS" value={alerts.length} hint="Rule-based detections" tone={alerts.length ? "red" : "green"} onClick={() => setPage("alerts")} />
              </section>

              <section className="overview-grid">
                <article className="surface chart-surface">
                  <div className="surface-header"><div><h2>Resource utilization</h2><p>Current node metrics · values unavailable when not collected</p></div><span className="tiny-label">CPU / MEMORY %</span></div>
                  {nodeUsage.length > 0 ? (
                    <div className="chart-wrap">
                      <Suspense fallback={<div className="chart-loading">Loading chart…</div>}>
                        <ResourceChart data={nodeUsage} />
                      </Suspense>
                    </div>
                  ) : <div className="empty-chart"><span>—</span><strong>Metrics not available</strong><p>Connect a metrics source to see CPU and memory trends.</p></div>}
                  <div className="chart-legend"><span><i className="legend-cpu" />CPU</span><span><i className="legend-memory" />Memory</span><small>Only reported metrics are shown</small></div>
                </article>

                <article className="surface alert-surface">
                  <div className="surface-header"><div><h2>Needs attention</h2><p>Highest priority detections</p></div><button className="text-link" onClick={() => setPage("alerts")}>All alerts <span>→</span></button></div>
                  <div className="compact-alerts">
                    {alerts.slice(0, 5).map((alert) => (
                      <div className="compact-alert" key={alert.id}>
                        <span className={`severity-dot ${alert.severity.toLowerCase()}`} />
                        <div className="compact-alert-copy"><strong>{alert.title}</strong><small>{alert.resource_kind} · {alert.namespace || "cluster"}/{alert.resource_name}</small></div>
                        <button className="kebab-action" title="Investigate alert" onClick={() => startInvestigation(alert)}>↗</button>
                      </div>
                    ))}
                    {alerts.length === 0 && <div className="empty-inline">No active detections.</div>}
                  </div>
                </article>
              </section>

              <section className="surface workload-surface">
                <div className="surface-header"><div><h2>Unhealthy workloads</h2><p>Pods requiring attention</p></div><button className="text-link" onClick={() => setPage("workloads")}>Workload explorer <span>→</span></button></div>
                <PodTable pods={pods.filter((pod) => pod.status !== "Running")} onSelect={setSelectedPod} />
              </section>
            </>
          )}

          {page === "alerts" && <section className="surface full-surface"><div className="surface-header"><div><h2>Detection feed</h2><p>Alerts are derived from observed cluster state and events.</p></div><select className="select-control" value={alertSeverity} onChange={(event) => setAlertSeverity(event.target.value)}><option value="all">All severities</option><option>Critical</option><option>High</option><option>Medium</option><option>Low</option></select></div><div className="alerts-table">{filteredAlerts.map((alert) => <article key={alert.id}><span className={`severity-tag ${alert.severity.toLowerCase()}`}>{alert.severity}</span><div className="alert-main"><strong>{alert.title}</strong><small>{alert.resource_kind} · {alert.namespace || "cluster"}/{alert.resource_name}</small><p>{alert.explanation}</p><small className="evidence-line">{alert.evidence.map((item) => item.detail).join(" · ")}</small></div><time>{new Date(alert.detected_at).toLocaleTimeString()}</time><div className="row-actions"><button className="button light" disabled={busyId === alert.id} onClick={() => startInvestigation(alert)}>Investigate</button><button className="button primary" disabled={busyId === alert.id} onClick={() => createRecommendation(alert)}>Recommend</button></div></article>)}{filteredAlerts.length === 0 && <div className="empty-state">No alerts match this filter.</div>}</div></section>}

          {page === "workloads" && <section className="surface full-surface"><div className="surface-header"><div><h2>Pods</h2><p>Click a row to inspect status, resources and available actions.</p></div><div className="filter-row"><select className="select-control" value={namespace} onChange={(event) => setNamespace(event.target.value)}><option value="all">All namespaces</option>{namespaces.map((item) => <option key={item}>{item}</option>)}</select><select className="select-control" value={podStatus} onChange={(event) => setPodStatus(event.target.value)}><option value="all">All statuses</option>{podStatuses.map((item) => <option key={item}>{item}</option>)}</select></div></div><PodTable pods={filteredPods} onSelect={setSelectedPod} /></section>}

          {page === "nodes" && <section className="surface full-surface"><div className="surface-header"><div><h2>Cluster nodes</h2><p>Capacity and metrics are shown separately; missing usage is never treated as zero.</p></div></div><div className="table-scroll"><table className="data-table"><thead><tr><th>NODE</th><th>ROLE</th><th>STATUS</th><th>CPU CAPACITY</th><th>CPU USAGE</th><th>MEMORY CAPACITY</th><th>MEMORY USAGE</th><th>CONDITIONS</th></tr></thead><tbody>{nodes.map((node) => <tr key={node.name}><td className="primary-cell">{node.name}</td><td>{node.role}</td><td><Status status={node.status} /></td><td>{node.cpu_capacity}</td><td>{node.cpu_usage ?? "Unavailable"}</td><td>{node.memory_capacity}</td><td>{node.memory_usage ?? "Unavailable"}</td><td>{node.conditions.join(", ") || "—"}</td></tr>)}</tbody></table></div></section>}

          {page === "events" && <section className="surface full-surface"><div className="surface-header"><div><h2>Event stream</h2><p>Latest Kubernetes events, with original messages retained.</p></div><span className="count-label">{events.length} events</span></div><div className="event-stream">{events.map((event) => <article key={event.name}><span className={`event-marker ${event.type.toLowerCase()}`} /><time>{new Date(event.timestamp).toLocaleString()}</time><div><div className="event-title"><strong>{event.reason}</strong><span>{event.type}</span></div><small>{event.resource_kind} · {event.namespace || "cluster"}/{event.resource_name}</small><p>{event.message}</p></div></article>)}</div></section>}

          {page === "investigations" && <section className="surface full-surface"><div className="surface-header"><div><h2>Investigation history</h2><p>Structured findings distinguish observed facts from hypotheses.</p></div><span className="count-label">{investigations.length} saved</span></div><div className="case-list">{investigations.map((item) => <details className="case-card" key={item.id}><summary><span className="case-status">{item.status === "completed" ? "Complete" : "Evidence limited"}</span><strong>{item.alert_id}</strong><small>{new Date(item.created_at).toLocaleString()} · {item.investigation_mode}</small></summary><p className="case-summary">{item.summary}</p><div className="agent-grid">{item.findings.map((finding) => <div className="agent-finding" key={finding.agent}><strong>{finding.agent}</strong>{finding.facts.map((fact) => <p key={fact}>{fact}</p>)}{finding.hypotheses.map((hypothesis) => <p className="hypothesis" key={hypothesis}>Hypothesis: {hypothesis}</p>)}{finding.missing_information.map((missing) => <p className="missing" key={missing}>Missing: {missing}</p>)}</div>)}</div></details>)}{investigations.length === 0 && <div className="empty-state">No investigations yet. Start from any alert.</div>}</div></section>}

          {page === "recommendations" && <section className="surface full-surface"><div className="surface-header"><div><h2>Recommendations</h2><p>Review-only actions. KubeSentinel will not modify cluster resources.</p></div><span className="count-label">{recommendations.filter((item) => item.human_review_status === "Pending Review").length} pending review</span></div><div className="recommendation-list">{recommendations.map((item) => <article className="recommendation-card" key={item.id}><div className="recommendation-title"><span className={`risk-tag ${item.risk_level.toLowerCase()}`}>{item.risk_level} risk</span><span className={`review-tag ${item.human_review_status.toLowerCase().replace(" ", "-")}`}>{item.human_review_status}</span></div><h3>{item.action}</h3><p>{item.reason}</p><div className="recommendation-columns"><div><strong>Evidence</strong>{item.evidence.map((evidence) => <small key={`${evidence.resource}-${evidence.detail}`}>{evidence.detail}</small>)}</div><div><strong>Verify by</strong>{item.verification_steps.map((step) => <small key={step}>{step}</small>)}</div></div><div className="expected-outcome">{item.expected_outcome}</div>{item.human_review_status === "Pending Review" && <div className="review-actions"><button className="button light" disabled={busyId === item.id} onClick={() => reviewRecommendation(item, "Rejected")}>Reject</button><button className="button primary" disabled={busyId === item.id} onClick={() => reviewRecommendation(item, "Approved")}>Approve</button></div>}</article>)}{recommendations.length === 0 && <div className="empty-state">No recommendations yet. Generate one from an alert.</div>}</div></section>}

          {page === "demo" && <section className="surface full-surface"><div className="surface-header"><div><h2>Scenario lab</h2><p>Test detection behavior against simulated signals. Scenarios never modify a real cluster.</p></div><span className="safe-label">SIMULATION ONLY</span></div><div className="scenario-grid">{scenarios.map((scenario) => <article className="scenario-card" key={scenario.id}><div className="scenario-symbol">◇</div><h3>{scenario.name}</h3><p>{scenario.description}</p><button className="button light" disabled={busyId === scenario.id} onClick={() => activateScenario(scenario.id)}>{busyId === scenario.id ? "Activating…" : "Activate scenario"}</button></article>)}</div></section>}
        </div>
      </main>

      {selectedPod && <div className="drawer-backdrop" onClick={() => setSelectedPod(null)}><aside className="detail-drawer" onClick={(event) => event.stopPropagation()}><div className="drawer-header"><div><small>POD DETAILS</small><h2>{selectedPod.name}</h2></div><button className="icon-button" onClick={() => setSelectedPod(null)} aria-label="Close details">×</button></div><div className="drawer-status"><Status status={selectedPod.status} /></div><dl className="detail-list"><dt>Namespace</dt><dd>{selectedPod.namespace}</dd><dt>Deployment</dt><dd>{selectedPod.deployment || "Unresolved"}</dd><dt>Node</dt><dd>{selectedPod.node}</dd><dt>Restarts</dt><dd>{selectedPod.restart_count}</dd><dt>CPU</dt><dd>{selectedPod.cpu ?? "Unavailable"}</dd><dt>Memory</dt><dd>{selectedPod.memory ?? "Unavailable"}</dd></dl>{podAlert(selectedPod) ? <div className="drawer-alert"><strong>Related alert</strong><p>{podAlert(selectedPod)?.title}</p></div> : <p className="drawer-muted">No active detection is linked to this pod.</p>}<div className="drawer-actions">{podAlert(selectedPod) && <><button className="button light" onClick={() => startInvestigation(podAlert(selectedPod)!)}>Investigate</button><button className="button primary" onClick={() => createRecommendation(podAlert(selectedPod)!)}>Recommend</button></>}</div></aside></div>}
    </div>
  );
}

function PodTable({ pods, onSelect }: { pods: Pod[]; onSelect: (pod: Pod) => void }) {
  return (
    <div className="table-scroll">
      <table className="data-table">
        <thead><tr><th>POD</th><th>NAMESPACE</th><th>DEPLOYMENT</th><th>STATUS</th><th>RESTARTS</th><th>NODE</th><th>CPU</th><th>MEMORY</th></tr></thead>
        <tbody>{pods.map((pod) => <tr className="clickable-row" key={`${pod.namespace}/${pod.name}`} onClick={() => onSelect(pod)}><td className="primary-cell">{pod.name}</td><td>{pod.namespace}</td><td>{pod.deployment || "—"}</td><td><Status status={pod.status} /></td><td>{pod.restart_count}</td><td>{pod.node}</td><td>{pod.cpu ?? "Unavailable"}</td><td>{pod.memory ?? "Unavailable"}</td></tr>)}</tbody>
      </table>
      {pods.length === 0 && <div className="empty-state">No matching pods.</div>}
    </div>
  );
}
