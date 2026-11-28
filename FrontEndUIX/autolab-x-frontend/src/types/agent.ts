export type AgentRole =
  | "scientist" | "planner" | "executor" | "critic" | "memory" | "evolution";

export type AgentStatus = "idle" | "active" | "error" | "healing" | "offline";

export type PipelineStage =
  | "initialising" | "scientist" | "planner" | "executor"
  | "critic" | "memory" | "evolution" | "completed" | "failed";

export interface Agent {
  id: string;
  name: string;
  role: AgentRole;
  status: AgentStatus;
  version: string;
  capabilities: string[];
  total_executions: number;
  successful_executions: number;
  failed_executions: number;
  success_rate: number;
  avg_execution_time_ms: number | null;
  last_heartbeat: string | null;
  is_active: boolean;
}

export interface AgentStatusSummary {
  total_agents: number;
  active_agents: number;
  error_agents: number;
  healing_agents: number;
  agents: Agent[];
  circuit_breaker_states: Record<string, string>;
}

export interface AgentExecutionLog {
  id: string;
  agent_id: string;
  experiment_id: string | null;
  action: string;
  success: boolean;
  duration_ms: number | null;
  error_message: string | null;
  created_at: string;
}

export interface SystemHealthSummary {
  healing_enabled: boolean;
  agent_issues: Array<{ agent_name: string; issue: string; [key: string]: unknown }>;
  circuit_breakers: Record<string, string>;
  unresolved_events: Array<{
    id: string;
    type: string;
    severity: string;
    message: string;
    created_at: string;
  }>;
}

// Pipeline orchestrator stage label map
export const AGENT_STAGE_LABELS: Record<string, string> = {
  scientist: "Scientist",
  planner: "Planner",
  executor: "Executor",
  critic: "Critic",
  memory: "Memory",
  evolution: "Evolution",
};

export const AGENT_STATUS_DISPLAY: Record<AgentStatus, string> = {
  idle: "Idle",
  active: "Active",
  error: "Error",
  healing: "Healing",
  offline: "Offline",
};