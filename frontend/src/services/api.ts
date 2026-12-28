const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

async function get<T>(path: string): Promise<T> {
  const response = await fetch(`${API_URL}${path}`);
  if (!response.ok) throw new Error(`API request failed: ${response.status}`);
  return response.json() as Promise<T>;
}

export const api = {
  overview: () => get<import("../types").ClusterOverview>("/api/cluster/overview"),
  pods: () => get<{ items: import("../types").Pod[] }>("/api/pods"),
  events: () => get<{ items: import("../types").ClusterEvent[] }>("/api/events"),
  scenarios: () => get<{ items: import("../types").Scenario[] }>("/api/demo/scenarios"),
  activateScenario: async (id: string) => {
    const response = await fetch(`${API_URL}/api/demo/scenarios/${id}`, { method: "POST" });
    if (!response.ok) throw new Error(`Scenario failed: ${response.status}`);
    return response.json();
  },
  nodes: () => get<{ items: import("../types").Node[] }>("/api/cluster/nodes"),
  alerts: () => get<{ items: import("../types").Alert[] }>("/api/alerts"),
  investigations: () => get<{ items: import("../types").Investigation[] }>("/api/investigations"),
  recommendations: () => get<{ items: import("../types").Recommendation[] }>("/api/recommendations"),
  createInvestigation: async (alert: import("../types").Alert) => {
    const response = await fetch(`${API_URL}/api/investigations`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        alert_id: alert.id,
        resource_kind: alert.resource_kind,
        resource_name: alert.resource_name,
        namespace: alert.namespace,
      }),
    });
    if (!response.ok) throw new Error(`Investigation failed: ${response.status}`);
    return response.json() as Promise<import("../types").Investigation>;
  },
  createRecommendation: async (alertId: string) => {
    const response = await fetch(`${API_URL}/api/recommendations`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ alert_id: alertId }),
    });
    if (!response.ok) throw new Error(`Recommendation failed: ${response.status}`);
    return response.json() as Promise<import("../types").Recommendation>;
  },
  reviewRecommendation: async (id: number, status: "Approved" | "Rejected") => {
    const response = await fetch(`${API_URL}/api/recommendations/${id}/review`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status, reviewer: "dashboard-user", note: "Reviewed from dashboard" }),
    });
    if (!response.ok) throw new Error(`Review failed: ${response.status}`);
    return response.json();
  },
};
