export type ExperimentStatus =
  | "pending" | "planning" | "executing" | "analyzing"
  | "completed" | "failed" | "cancelled" | "healing";

export type DomainType =
  | "organic_synthesis" | "material_science" | "drug_discovery"
  | "climate_chemistry" | "semiconductor" | "biotechnology" | "general";

export interface Experiment {
  id: string;
  research_goal_id: string;
  hypothesis_id: string;
  title: string;
  description: string;
  status: ExperimentStatus;
  protocol: Record<string, unknown>;
  parameters: Record<string, unknown>;
  iteration: number;
  started_at: string | null;
  completed_at: string | null;
  duration_seconds: number | null;
  reward_score: number | null;
  success_score: number | null;
  novelty_score: number | null;
  efficiency_score: number | null;
  failure_reason: string | null;
  retry_count: number;
  created_at: string;
  updated_at: string;
  steps?: ExperimentStep[];
}

export interface ExperimentStep {
  step_number: number;
  name: string;
  description: string;
  expected_output: string;
  actual_output: Record<string, unknown> | null;
  status: string;
  duration_ms: number | null;
  error_message: string | null;
}

export interface ExperimentListResponse {
  items: Experiment[];
  total: number;
  page: number;
  page_size: number;
}

export interface DiscoveryRunResult {
  trace_id: string;
  goal: string;
  domain: string;
  status: "success" | "failed" | "running" | "awaiting_human_approval";
  iterations_run: number;
  experiment_id: string | null;
  hypothesis_id: string | null;
  hypothesis_supported: boolean | null;
  composite_reward: number | null;
  critic_feedback: string | null;
  next_strategy: Record<string, number> | null;
  scientist: Record<string, unknown> | null;
  planner: Record<string, unknown> | null;
  executor: { aggregated_metrics: Record<string, number>; step_failures: number; total_steps: number } | null;
  critic: Record<string, unknown> | null;
  memory: { is_significant_discovery: boolean; discovery_summary?: string } | null;
  evolution: Record<string, unknown> | null;
  failed_stage: string | null;
  error_message: string | null;
  total_duration_ms: number;
  event_count: number;
}

export interface StartExperimentPayload {
  goal_title: string;
  goal_description: string;
  domain: DomainType;
  priority: number;
  max_iterations: number;
  auto_approve_hypothesis: boolean;
}

export interface PipelineEvent {
  stage: string;
  iteration: number;
  trace_id: string;
  timestamp: string;
  payload: Record<string, unknown>;
  error: string | null;
  duration_ms: number | null;
}