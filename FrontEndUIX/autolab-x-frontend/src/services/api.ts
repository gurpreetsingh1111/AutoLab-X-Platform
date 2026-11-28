import api from "@/lib/axios";
import type {
  Experiment, ExperimentListResponse, DiscoveryRunResult, StartExperimentPayload,
} from "@/types/experiment";
import type { AgentStatusSummary, SystemHealthSummary } from "@/types/agent";
import type { DomainSummary, KGLineage } from "@/types/graph";
import type { ChatRequest, ChatResponse } from "@/types/chat";

// ── Experiments ───────────────────────────────────────────────────────────────

export const experimentApi = {
  run: (payload: StartExperimentPayload): Promise<DiscoveryRunResult> =>
    api.post("/experiments/run", payload).then((r) => r.data),

  list: (params?: { status?: string; page?: number; page_size?: number }): Promise<ExperimentListResponse> =>
    api.get("/experiments", { params }).then((r) => r.data),

  get: (id: string): Promise<Experiment> =>
    api.get(`/experiments/${id}`).then((r) => r.data),

  getLineage: (id: string): Promise<KGLineage> =>
    api.get(`/experiments/${id}/lineage`).then((r) => r.data),

  getDomainSummary: (domain: string): Promise<DomainSummary> =>
    api.get(`/experiments/domain/${domain}/summary`).then((r) => r.data),

  streamRun: (payload: StartExperimentPayload): EventSource => {
    const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
    // POST via fetch, not EventSource (EventSource only supports GET)
    return new EventSource(`${API_URL}/api/v1/experiments/run/stream`);
  },
};

// ── Agents ────────────────────────────────────────────────────────────────────

export const agentApi = {
  getStatus: (): Promise<AgentStatusSummary> =>
    api.get("/agents/status").then((r) => r.data),

  getLogs: (agentId: string, limit = 50) =>
    api.get(`/agents/${agentId}/logs`, { params: { limit } }).then((r) => r.data),

  getHealth: (): Promise<SystemHealthSummary> =>
    api.get("/agents/health").then((r) => r.data),

  triggerHealthScan: () =>
    api.post("/agents/health/scan").then((r) => r.data),
};

// ── Knowledge Graph ────────────────────────────────────────────────────────────

export const graphApi = {
  getDomainSummary: (domain: string): Promise<DomainSummary> =>
    api.get(`/experiments/domain/${domain}/summary`).then((r) => r.data),

  getLineage: (experimentId: string): Promise<KGLineage> =>
    api.get(`/experiments/${experimentId}/lineage`).then((r) => r.data),
};

// ── Health ─────────────────────────────────────────────────────────────────────

export const systemApi = {
  health: () => api.get("/../../health").then((r) => r.data),
  readiness: () => api.get("/../../health/ready").then((r) => r.data),
};

// ── Chat ──────────────────────────────────────────────────────────────────────

export const chatApi = {
  send: (payload: ChatRequest): Promise<ChatResponse> =>
    api.post("/chat", payload).then((r) => r.data),
};