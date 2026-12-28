export type ClusterOverview = {
  cluster_health: string;
  total_nodes: number;
  healthy_nodes: number;
  total_namespaces: number;
  total_deployments: number;
  total_pods: number;
  unhealthy_pods: number;
  active_alerts: number;
  mode: string;
  simulated: boolean;
  last_collection: string;
};

export type Pod = {
  name: string;
  namespace: string;
  deployment: string;
  status: string;
  restart_count: number;
  node: string;
  cpu: string | null;
  memory: string | null;
  simulated: boolean;
};

export type ClusterEvent = {
  name: string;
  type: "Normal" | "Warning";
  reason: string;
  resource_kind: string;
  resource_name: string;
  namespace: string;
  message: string;
  timestamp: string;
  simulated: boolean;
};

export type Scenario = {
  id: string;
  name: string;
  description: string;
  simulated: boolean;
};

export type Node = {
  name: string;
  status: string;
  role: string;
  cpu_capacity: string;
  memory_capacity: string;
  cpu_usage: string | null;
  memory_usage: string | null;
  conditions: string[];
  simulated: boolean;
};

export type Alert = {
  id: string;
  rule: string;
  severity: "Critical" | "High" | "Medium" | "Low" | "Informational";
  title: string;
  explanation: string;
  namespace: string;
  resource_kind: string;
  resource_name: string;
  evidence: { source: string; resource: string; detail: string }[];
  detected_at: string;
  simulated: boolean;
};

export type Investigation = {
  id: number;
  alert_id: string;
  status: "completed" | "insufficient_evidence";
  investigation_mode: "rules" | "langgraph";
  summary: string;
  findings: { agent: string; status: string; facts: string[]; hypotheses: string[]; missing_information: string[] }[];
  missing_information: string[];
  simulated: boolean;
  created_at: string;
};

export type Recommendation = {
  id: number;
  alert_id: string;
  investigation_id: number | null;
  action: string;
  reason: string;
  evidence: { source: string; resource: string; detail: string }[];
  expected_outcome: string;
  risk_level: "Low" | "Medium" | "High" | "Critical";
  verification_steps: string[];
  human_review_status: "Pending Review" | "Approved" | "Rejected";
  reviewed_by: string | null;
  review_note: string | null;
  simulated: boolean;
  created_at: string;
  reviewed_at: string | null;
};
