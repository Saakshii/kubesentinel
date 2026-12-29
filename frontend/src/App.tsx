import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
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

function NavIcon({ page }: { page: Page }) {
  const props = { viewBox: "0 0 24 24", "aria-hidden": true, focusable: false };

  switch (page) {
    case "overview":
      return <svg {...props}><rect x="4" y="4" width="6" height="6" rx="1" /><rect x="14" y="4" width="6" height="6" rx="1" /><rect x="4" y="14" width="6" height="6" rx="1" /><rect x="14" y="14" width="6" height="6" rx="1" /></svg>;
    case "alerts":
      return <svg {...props}><path d="M12 3.5 21 19H3L12 3.5Z" /><path d="M12 9v4.5M12 16.5h.01" /></svg>;
    case "workloads":
      return <svg {...props}><rect x="4" y="4" width="16" height="5" rx="1" /><rect x="4" y="11.5" width="16" height="4" rx="1" /><rect x="4" y="18" width="10" height="2" rx="1" /></svg>;
    case "nodes":
      return <svg {...props}><rect x="4" y="4" width="16" height="12" rx="2" /><path d="M8 20h8M12 16v4" /></svg>;
    case "events":
      return <svg {...props}><path d="M4 6h16M4 12h10M4 18h13" /><circle cx="18" cy="12" r="2" /><circle cx="20" cy="18" r="1" /></svg>;
    case "investigations":
      return <svg {...props}><circle cx="10.5" cy="10.5" r="6" /><path d="m15 15 5 5M8 10.5h5M10.5 8v5" /></svg>;
    case "recommendations":
      return <svg {...props}><path d="m5 12 4.5 4.5L19 7" /></svg>;
    case "demo":
      return <svg {...props}><path d="M9 3h6M10 3v6l-5 9a2 2 0 0 0 1.7 3h10.6a2 2 0 0 0 1.7-3l-5-9V3M8 15h8" /></svg>;
  }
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
    <button
      type="button"
      className={`metric-card ${tone} ${onClick ? "interactive" : ""}`}
      onClick={onClick}
      aria-label={`${label}: ${value}. ${hint}. Open related view.`}
    >
      <div className="metric-label">{label}</div>
      <div className="metric-value">{value}</div>
      <div className="metric-hint">{hint}</div>
      {onClick && <span className="metric-open" aria-hidden="true">↗</span>}
    </button>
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
  const [podSearch, setPodSearch] = useState("");
  const [alertSeverity, setAlertSeverity] = useState("all");
  const [eventType, setEventType] = useState("all");
  const [selectedPod, setSelectedPod] = useState<Pod | null>(null);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [updatedAt, setUpdatedAt] = useState<Date | null>(null);
  const [busyId, setBusyId] = useState<string | number | null>(null);
  const [commandOpen, setCommandOpen] = useState(false);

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

  useEffect(() => {
    function openCommandPalette(event: KeyboardEvent) {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setCommandOpen(true);
      } else if (event.key === "Escape") {
        setCommandOpen(false);
      }
    }

    window.addEventListener("keydown", openCommandPalette);
    return () => window.removeEventListener("keydown", openCommandPalette);
  }, []);

  const namespaces = useMemo(() => Array.from(new Set(pods.map((pod) => pod.namespace))).sort(), [pods]);
  const namespaceGroups = useMemo(() => namespaces.map((name) => {
    const items = pods.filter((pod) => pod.namespace === name);
    return {
      name,
      pods: items,
      alerts: alerts.filter((alert) => alert.namespace === name).length,
    };
  }), [alerts, namespaces, pods]);
  const podStatuses = useMemo(() => Array.from(new Set(pods.map((pod) => pod.status))).sort(), [pods]);
  const filteredPods = useMemo(() => pods.filter((pod) =>
    (namespace === "all" || pod.namespace === namespace) &&
    (podStatus === "all" || pod.status === podStatus) &&
    [pod.name, pod.namespace, pod.deployment, pod.node].some((value) =>
      value.toLowerCase().includes(podSearch.trim().toLowerCase()),
    ),
  ), [namespace, podSearch, podStatus, pods]);
  const filteredAlerts = useMemo(
    () => alerts.filter((alert) => alertSeverity === "all" || alert.severity === alertSeverity),
    [alertSeverity, alerts],
  );
  const filteredEvents = useMemo(
    () => events.filter((event) => eventType === "all" || event.type === eventType),
    [eventType, events],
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
    <div className="app-shell ops-theme">
      <aside className="sidebar">
        <button className="brand" onClick={() => setPage("overview")} aria-label="KubeSentinel overview">
          <span className="brand-mark">K</span><span>Kube<span>Sentinel</span></span>
        </button>
        <div className="cluster-switcher">
          <span className="cluster-icon"><i /></span>
          <span className="cluster-copy"><small>CONTEXT</small><strong>{overview?.mode === "real" ? "Live Kubernetes" : "Demo environment"}</strong></span>
          <span className="cluster-mode">{overview?.mode === "real" ? "LIVE" : "DEMO"}</span>
        </div>
        <nav className="side-nav" aria-label="Main navigation">
          {(["MONITOR", "EXPLORE", "OPERATE", "SANDBOX"] as const).map((section) => (
            <div className="nav-section" key={section}>
              <div className="nav-heading">{section}</div>
              {pages.filter((item) => item.section === section).map((item) => (
                <button key={item.id} className={`nav-item ${page === item.id ? "selected" : ""}`} onClick={() => setPage(item.id)}>
                  <span className="nav-icon"><NavIcon page={item.id} /></span>
                  <span>{item.label}</span>
                  {item.id === "alerts" && alerts.length > 0 && <span className="nav-count">{alerts.length}</span>}
                </button>
              ))}
            </div>
          ))}
        </nav>
        <div className="sidebar-footer">
          <div className="mode-indicator"><span className={overview?.simulated ? "mode-dot demo" : "mode-dot"} />{overview?.simulated ? "Demo data" : "Live cluster"}</div>
          <span className="footer-meta">READ-ONLY ACCESS<br />Refreshes every 30 seconds</span>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumbs"><span>Clusters</span><b>/</b><strong>{title}</strong></div>
          <div className="top-actions">
            <span className="last-updated">{updatedAt ? `Updated ${updatedAt.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}` : "Connecting…"}</span>
            <button className="command-trigger" onClick={() => setCommandOpen(true)} aria-label="Search pods or jump to a page">
              <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.8" cy="10.8" r="6.3" /><path d="m15.4 15.4 4.2 4.2" /></svg>
              <span>Search or jump to…</span><kbd>Ctrl K</kbd>
            </button>
            <button className={`icon-button ${loading ? "spinning" : ""}`} onClick={() => void refresh()} title="Refresh data" aria-label="Refresh data">↻</button>
            <span className="read-only-badge"><i />Read only</span>
          </div>
        </header>

        <div className="page-content">
          <div className="page-heading">
            <div><div className="overline">{overview?.mode === "real" ? "LIVE CLUSTER" : "SIMULATED ENVIRONMENT"}</div><h1>{page === "overview" ? "Cluster overview" : title}</h1></div>
            <div className="heading-actions">
              {overview && <span className={`connection-pill ${overview.cluster_health.toLowerCase()}`}><i />{overview.cluster_health}</span>}
              {page === "overview" && <button className="button secondary" onClick={() => setPage("demo")}>Scenario lab <span aria-hidden="true">↗</span></button>}
            </div>
          </div>

          {page === "overview" && overview && (
            <section className={`signal-banner ${alerts.length || overview.cluster_health !== "Healthy" ? "attention" : "healthy"}`} aria-label="Current cluster signal">
              <span className="signal-emblem" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M4 13.5h3l2-6 4 10 2-5h5" /><circle cx="19" cy="12.5" r="1" /></svg></span>
              <div className="signal-copy">
                <span className="signal-kicker"><i />LIVE CLUSTER SIGNAL</span>
                <strong>{alerts.length ? `${alerts.length} active detections` : overview.cluster_health === "Healthy" ? "Cluster is operating smoothly" : `Cluster health is ${overview.cluster_health.toLowerCase()}`}</strong>
                <p>{overview.healthy_nodes} of {overview.total_nodes} nodes ready · {overview.unhealthy_pods} workloads need attention</p>
              </div>
              <button className="signal-action" onClick={() => setPage(alerts.length ? "alerts" : "workloads")}>
                {alerts.length ? "Review alerts" : "View workloads"} <span aria-hidden="true">→</span>
              </button>
            </section>
          )}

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
                  <div className="surface-header"><div><h2>Resource utilization</h2><p>Reported CPU and memory usage for cluster nodes</p></div><span className="tiny-label">CPU / MEMORY %</span></div>
                  {nodeUsage.length > 0 ? (
                    <div className="chart-wrap">
                      <Suspense fallback={<div className="chart-loading">Loading chart…</div>}>
                        <ResourceChart data={nodeUsage} />
                      </Suspense>
                    </div>
                  ) : (
                    <div className="capacity-panel">
                      <div className="metrics-notice">
                        <span className="metrics-symbol" aria-hidden="true">⌁</span>
                        <div><strong>Usage metrics aren’t connected</strong><p>Live CPU and memory usage needs a metrics provider. Reported capacity is available below.</p></div>
                      </div>
                      <div className="capacity-grid">
                        {nodes.slice(0, 3).map((node) => (
                          <div className="capacity-card" key={node.name}>
                            <span>{node.name}</span>
                            <strong>{node.cpu_capacity}</strong><small>CPU capacity</small>
                            <strong>{node.memory_capacity}</strong><small>Memory capacity</small>
                          </div>
                        ))}
                        {nodes.length === 0 && <div className="capacity-empty">No node capacity reported.</div>}
                      </div>
                      <button className="text-link capacity-link" onClick={() => setPage("nodes")}>Inspect node details <span>→</span></button>
                    </div>
                  )}
                  {nodeUsage.length > 0 && <div className="chart-legend"><span><i className="legend-cpu" />CPU</span><span><i className="legend-memory" />Memory</span><small>Only reported metrics are shown</small></div>}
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

              <section className="surface topology-surface">
                <div className="surface-header">
                  <div><h2>Live cluster map</h2><p>Follow real resources by namespace · select a pod to inspect it</p></div>
                  <div className="topology-counts"><span>{nodes.length} nodes</span><i>→</i><span>{namespaceGroups.length}/{overview.total_namespaces} namespaces with pods</span><i>→</i><span>{pods.length} pods</span></div>
                </div>
                <div className="topology-layout">
                  <button className={`topology-cluster ${overview.cluster_health.toLowerCase()}`} onClick={() => setPage("nodes")} aria-label={`Open nodes. Cluster health ${overview.cluster_health}, ${overview.healthy_nodes} of ${overview.total_nodes} nodes ready.`}>
                    <span className="topology-orbit" aria-hidden="true"><svg viewBox="0 0 24 24"><rect x="4" y="4" width="16" height="12" rx="2" /><path d="M8 20h8M12 16v4" /></svg></span>
                    <span className="topology-cluster-copy"><small>CLUSTER HEALTH</small><strong>{overview.cluster_health}</strong><em>{overview.healthy_nodes}/{overview.total_nodes} nodes ready</em></span>
                    <span className="topology-arrow" aria-hidden="true">→</span>
                  </button>
                  <div className="topology-connector" aria-hidden="true"><span /><i /></div>
                  <div className="namespace-grid">
                    {namespaceGroups.map((group) => (
                      <article className={`namespace-node ${group.alerts ? "has-alerts" : ""}`} key={group.name}>
                        <button className="namespace-head" onClick={() => { setNamespace(group.name); setPodSearch(""); setPage("workloads"); }} aria-label={`Filter workloads to ${group.name}, ${group.pods.length} pods, ${group.alerts} alerts`}>
                          <span className="namespace-glyph" aria-hidden="true">◇</span>
                          <span className="namespace-copy"><strong>{group.name}</strong><small>{group.pods.length} pods · {group.alerts} alerts</small></span>
                          <span className="namespace-arrow" aria-hidden="true">→</span>
                        </button>
                        <div className="pod-chip-list">
                          {group.pods.slice(0, 4).map((pod) => (
                            <button className={`pod-chip ${pod.status === "Running" ? "healthy" : "unhealthy"}`} key={pod.name} onClick={() => setSelectedPod(pod)} title={`Inspect ${pod.name}`}>
                              <i /><span>{pod.name}</span>
                            </button>
                          ))}
                          {group.pods.length > 4 && <button className="pod-more" onClick={() => { setNamespace(group.name); setPodSearch(""); setPage("workloads"); }}>+{group.pods.length - 4} more</button>}
                        </div>
                      </article>
                    ))}
                    {namespaceGroups.length === 0 && <div className="topology-empty">No pod namespaces reported.</div>}
                  </div>
                </div>
              </section>
            </>
          )}

          {page === "alerts" && <section className="surface full-surface"><div className="surface-header"><div><h2>Detection feed</h2><p>Alerts are derived from observed cluster state and events.</p></div><select className="select-control" value={alertSeverity} onChange={(event) => setAlertSeverity(event.target.value)}><option value="all">All severities</option><option>Critical</option><option>High</option><option>Medium</option><option>Low</option></select></div><div className="alerts-table">{filteredAlerts.map((alert) => <article key={alert.id}><span className={`severity-tag ${alert.severity.toLowerCase()}`}>{alert.severity}</span><div className="alert-main"><strong>{alert.title}</strong><small>{alert.resource_kind} · {alert.namespace || "cluster"}/{alert.resource_name}</small><p>{alert.explanation}</p><small className="evidence-line">{alert.evidence.map((item) => item.detail).join(" · ")}</small></div><time>{new Date(alert.detected_at).toLocaleTimeString()}</time><div className="row-actions"><button className="button light" disabled={busyId === alert.id} onClick={() => startInvestigation(alert)}>Investigate</button><button className="button primary" disabled={busyId === alert.id} onClick={() => createRecommendation(alert)}>Recommend</button></div></article>)}{filteredAlerts.length === 0 && <div className="empty-state">No alerts match this filter.</div>}</div></section>}

          {page === "workloads" && <section className="surface full-surface"><div className="surface-header"><div><h2>Pods</h2><p>Search or filter live workloads, then select a row for details.</p></div><div className="filter-row"><input className="search-control" type="search" value={podSearch} onChange={(event) => setPodSearch(event.target.value)} placeholder="Search pods…" aria-label="Search pods by name, namespace, deployment, or node" /><select className="select-control" value={namespace} onChange={(event) => setNamespace(event.target.value)} aria-label="Filter by namespace"><option value="all">All namespaces</option>{namespaces.map((item) => <option key={item}>{item}</option>)}</select><select className="select-control" value={podStatus} onChange={(event) => setPodStatus(event.target.value)} aria-label="Filter by pod status"><option value="all">All statuses</option>{podStatuses.map((item) => <option key={item}>{item}</option>)}</select></div></div><div className="result-count">{filteredPods.length} of {pods.length} pods</div><PodTable pods={filteredPods} onSelect={setSelectedPod} /></section>}

          {page === "nodes" && <section className="surface full-surface"><div className="surface-header"><div><h2>Cluster nodes</h2><p>Capacity and metrics are shown separately; missing usage is never treated as zero.</p></div></div><div className="table-scroll"><table className="data-table"><thead><tr><th>NODE</th><th>ROLE</th><th>STATUS</th><th>CPU CAPACITY</th><th>CPU USAGE</th><th>MEMORY CAPACITY</th><th>MEMORY USAGE</th><th>CONDITIONS</th></tr></thead><tbody>{nodes.map((node) => <tr key={node.name}><td className="primary-cell">{node.name}</td><td>{node.role}</td><td><Status status={node.status} /></td><td>{node.cpu_capacity}</td><td>{node.cpu_usage ?? "Unavailable"}</td><td>{node.memory_capacity}</td><td>{node.memory_usage ?? "Unavailable"}</td><td>{node.conditions.join(", ") || "—"}</td></tr>)}</tbody></table></div></section>}

          {page === "events" && <section className="surface full-surface"><div className="surface-header"><div><h2>Event stream</h2><p>Filter live Kubernetes events and inspect their original messages.</p></div><div className="filter-row"><select className="select-control" value={eventType} onChange={(event) => setEventType(event.target.value)} aria-label="Filter events by type"><option value="all">All events</option><option value="Warning">Warnings</option><option value="Normal">Normal</option></select><span className="count-label">{filteredEvents.length} / {events.length} events</span></div></div><div className="event-stream">{filteredEvents.map((event) => <article key={event.name}><span className={`event-marker ${event.type.toLowerCase()}`} /><time>{new Date(event.timestamp).toLocaleString()}</time><div><div className="event-title"><strong>{event.reason}</strong><span>{event.type}</span></div><small>{event.resource_kind} · {event.namespace || "cluster"}/{event.resource_name}</small><p>{event.message}</p></div></article>)}{filteredEvents.length === 0 && <div className="empty-state">No events match this filter.</div>}</div></section>}

          {page === "investigations" && <section className="surface full-surface"><div className="surface-header"><div><h2>Investigation history</h2><p>Structured findings distinguish observed facts from hypotheses.</p></div><span className="count-label">{investigations.length} saved</span></div><div className="case-list">{investigations.map((item) => <details className="case-card" key={item.id}><summary><span className="case-status">{item.status === "completed" ? "Complete" : "Evidence limited"}</span><strong>{item.alert_id}</strong><small>{new Date(item.created_at).toLocaleString()} · {item.investigation_mode}</small></summary><p className="case-summary">{item.summary}</p><div className="agent-grid">{item.findings.map((finding) => <div className="agent-finding" key={finding.agent}><strong>{finding.agent}</strong>{finding.facts.map((fact) => <p key={fact}>{fact}</p>)}{finding.hypotheses.map((hypothesis) => <p className="hypothesis" key={hypothesis}>Hypothesis: {hypothesis}</p>)}{finding.missing_information.map((missing) => <p className="missing" key={missing}>Missing: {missing}</p>)}</div>)}</div></details>)}{investigations.length === 0 && <div className="empty-state">No investigations yet. Start from any alert.</div>}</div></section>}

          {page === "recommendations" && <section className="surface full-surface"><div className="surface-header"><div><h2>Recommendations</h2><p>Review-only actions. KubeSentinel will not modify cluster resources.</p></div><span className="count-label">{recommendations.filter((item) => item.human_review_status === "Pending Review").length} pending review</span></div><div className="recommendation-list">{recommendations.map((item) => <article className="recommendation-card" key={item.id}><div className="recommendation-title"><span className={`risk-tag ${item.risk_level.toLowerCase()}`}>{item.risk_level} risk</span><span className={`review-tag ${item.human_review_status.toLowerCase().replace(" ", "-")}`}>{item.human_review_status}</span></div><h3>{item.action}</h3><p>{item.reason}</p><div className="recommendation-columns"><div><strong>Evidence</strong>{item.evidence.map((evidence) => <small key={`${evidence.resource}-${evidence.detail}`}>{evidence.detail}</small>)}</div><div><strong>Verify by</strong>{item.verification_steps.map((step) => <small key={step}>{step}</small>)}</div></div><div className="expected-outcome">{item.expected_outcome}</div>{item.human_review_status === "Pending Review" && <div className="review-actions"><button className="button light" disabled={busyId === item.id} onClick={() => reviewRecommendation(item, "Rejected")}>Reject</button><button className="button primary" disabled={busyId === item.id} onClick={() => reviewRecommendation(item, "Approved")}>Approve</button></div>}</article>)}{recommendations.length === 0 && <div className="empty-state">No recommendations yet. Generate one from an alert.</div>}</div></section>}

          {page === "demo" && <section className="surface full-surface"><div className="surface-header"><div><h2>Scenario lab</h2><p>Test detection behavior against simulated signals. Scenarios never modify a real cluster.</p></div><span className="safe-label">SIMULATION ONLY</span></div><div className="scenario-grid">{scenarios.map((scenario) => <article className="scenario-card" key={scenario.id}><div className="scenario-symbol">◇</div><h3>{scenario.name}</h3><p>{scenario.description}</p><button className="button light" disabled={busyId === scenario.id} onClick={() => activateScenario(scenario.id)}>{busyId === scenario.id ? "Activating…" : "Activate scenario"}</button></article>)}</div></section>}
        </div>
      </main>

      {commandOpen && (
        <CommandPalette
          onClose={() => setCommandOpen(false)}
          onNavigate={(target) => { setPage(target); setCommandOpen(false); }}
          onSearch={(query) => { setPodSearch(query); setPage("workloads"); setCommandOpen(false); }}
        />
      )}
      {selectedPod && <div className="drawer-backdrop" onClick={() => setSelectedPod(null)}><aside className="detail-drawer" onClick={(event) => event.stopPropagation()}><div className="drawer-header"><div><small>POD DETAILS</small><h2>{selectedPod.name}</h2></div><button className="icon-button" onClick={() => setSelectedPod(null)} aria-label="Close details">×</button></div><div className="drawer-status"><Status status={selectedPod.status} /></div><dl className="detail-list"><dt>Namespace</dt><dd>{selectedPod.namespace}</dd><dt>Deployment</dt><dd>{selectedPod.deployment || "Unresolved"}</dd><dt>Node</dt><dd>{selectedPod.node}</dd><dt>Restarts</dt><dd>{selectedPod.restart_count}</dd><dt>CPU</dt><dd>{selectedPod.cpu ?? "Unavailable"}</dd><dt>Memory</dt><dd>{selectedPod.memory ?? "Unavailable"}</dd></dl>{podAlert(selectedPod) ? <div className="drawer-alert"><strong>Related alert</strong><p>{podAlert(selectedPod)?.title}</p></div> : <p className="drawer-muted">No active detection is linked to this pod.</p>}<div className="drawer-actions">{podAlert(selectedPod) && <><button className="button light" onClick={() => startInvestigation(podAlert(selectedPod)!)}>Investigate</button><button className="button primary" onClick={() => createRecommendation(podAlert(selectedPod)!)}>Recommend</button></>}</div></aside></div>}
    </div>
  );
}

function PodTable({ pods, onSelect }: { pods: Pod[]; onSelect: (pod: Pod) => void }) {
  return (
    <div className="table-scroll">
      <table className="data-table">
        <thead><tr><th>POD</th><th>NAMESPACE</th><th>DEPLOYMENT</th><th>STATUS</th><th>RESTARTS</th><th>NODE</th><th>CPU</th><th>MEMORY</th></tr></thead>
        <tbody>{pods.map((pod) => <tr className="clickable-row" key={`${pod.namespace}/${pod.name}`} onClick={() => onSelect(pod)} onKeyDown={(event) => { if (event.key === "Enter" || event.key === " ") { event.preventDefault(); onSelect(pod); } }} tabIndex={0} role="button" aria-label={`View details for ${pod.name} in ${pod.namespace}`}><td className="primary-cell">{pod.name}</td><td>{pod.namespace}</td><td>{pod.deployment || "—"}</td><td><Status status={pod.status} /></td><td>{pod.restart_count}</td><td>{pod.node}</td><td>{pod.cpu ?? "Unavailable"}</td><td>{pod.memory ?? "Unavailable"}</td></tr>)}</tbody>
      </table>
      {pods.length === 0 && <div className="empty-state">No matching pods.</div>}
    </div>
  );
}

function CommandPalette({
  onClose,
  onNavigate,
  onSearch,
}: {
  onClose: () => void;
  onNavigate: (page: Page) => void;
  onSearch: (query: string) => void;
}) {
  const [query, setQuery] = useState("");
  const dialogRef = useRef<HTMLDialogElement>(null);
  const matchingPages = pages.filter((item) => item.label.toLowerCase().includes(query.trim().toLowerCase()));

  useEffect(() => {
    const dialog = dialogRef.current;
    if (dialog && !dialog.open) dialog.showModal();
    return () => { if (dialog?.open) dialog.close(); };
  }, []);

  function submitFirstResult() {
    if (matchingPages[0]) onNavigate(matchingPages[0].id);
    else if (query.trim()) onSearch(query.trim());
  }

  return (
    <dialog
      ref={dialogRef}
      className="command-dialog"
      aria-labelledby="command-title"
      onCancel={(event) => { event.preventDefault(); onClose(); }}
      onClick={(event) => { if (event.target === event.currentTarget) onClose(); }}
    >
      <div className="command-box">
        <h2 id="command-title" className="visually-hidden">Search or navigate</h2>
        <div className="command-search">
          <label htmlFor="command-query" className="visually-hidden">Search pods or navigate</label>
          <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.8" cy="10.8" r="6.3" /><path d="m15.4 15.4 4.2 4.2" /></svg>
          <input
            id="command-query"
            autoFocus
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            onKeyDown={(event) => { if (event.key === "Enter") { event.preventDefault(); submitFirstResult(); } }}
            placeholder="Search pods or jump to a page…"
            aria-label="Search pods or navigate"
          />
          <kbd>ESC</kbd>
          <button type="button" className="command-close" onClick={onClose} aria-label="Close search">×</button>
        </div>
        <div className="command-results">
          <span className="command-caption">{query ? "MATCHING PAGES" : "QUICK NAVIGATION"}</span>
          {matchingPages.map((item) => (
            <button className="command-result" key={item.id} onClick={() => onNavigate(item.id)}>
              <span className="command-result-icon"><NavIcon page={item.id} /></span>
              <span><strong>{item.label}</strong><small>{item.section.toLowerCase()} · Open page</small></span>
              <kbd>↵</kbd>
            </button>
          ))}
          {query.trim() && (
            <button className="command-result command-search-result" onClick={() => onSearch(query.trim())}>
              <span className="command-result-icon"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.8" cy="10.8" r="6.3" /><path d="m15.4 15.4 4.2 4.2" /></svg></span>
              <span><strong>Search workloads for “{query.trim()}”</strong><small>Pods · names, namespaces, deployments, nodes</small></span>
              <kbd>↵</kbd>
            </button>
          )}
          {!matchingPages.length && !query.trim() && <p className="command-empty">Type a page name or pod keyword.</p>}
        </div>
        <div className="command-footer"><span><kbd>Tab</kbd> Select</span><span><kbd>↵</kbd> Open</span><span><kbd>Esc</kbd> Close</span></div>
      </div>
    </dialog>
  );
}
