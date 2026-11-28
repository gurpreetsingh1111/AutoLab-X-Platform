import api from "./api";

export interface Agent {
  id: string;
  name: string;
  description: string;
  status: "idle" | "running" | "busy" | "offline";
  health: "healthy" | "warning" | "critical";
  cpuUsage: number;
  memoryUsage: number;
  tasksCompleted: number;
  lastHeartbeat: string;
  model?: string;
  version?: string;
  uptime?: number; // in minutes
}

export interface AgentStats {
  totalAgents: number;
  runningAgents: number;
  totalTasksCompleted: number;
  averageCpuUsage: number;
  systemHealth: "healthy" | "degraded" | "critical";
}

const agentService = {
  /**
   * Fetch all AI agents
   */
  async getAgents(): Promise<Agent[]> {
    try {
      const response = await api.get<Agent[]>("/agents/");
      return response.data;
    } catch (error) {
      console.error("Failed to fetch agents:", error);
      throw new Error("Unable to retrieve AI agents. Please check your connection.");
    }
  },

  /**
   * Fetch single agent by ID
   */
  async getAgentById(id: string): Promise<Agent> {
    try {
      const response = await api.get<Agent>(`/agents/${id}/`);
      return response.data;
    } catch (error) {
      console.error(`Failed to fetch agent ${id}:`, error);
      throw new Error(`Agent ${id} not found or unavailable.`);
    }
  },

  /**
   * Get aggregated agent statistics (for dashboard)
   */
  async getAgentStats(): Promise<AgentStats> {
    try {
      const response = await api.get<AgentStats>("/agents/stats/");
      return response.data;
    } catch (error) {
      console.error("Failed to fetch agent statistics:", error);
      // Fallback for resilience
      return {
        totalAgents: 0,
        runningAgents: 0,
        totalTasksCompleted: 0,
        averageCpuUsage: 0,
        systemHealth: "critical",
      };
    }
  },

  /**
   * Start an agent
   */
  async startAgent(id: string): Promise<void> {
    try {
      await api.post(`/agents/${id}/start/`);
    } catch (error) {
      console.error(`Failed to start agent ${id}:`, error);
      throw new Error("Failed to start agent. It may be busy or unavailable.");
    }
  },

  /**
   * Stop an agent gracefully
   */
  async stopAgent(id: string): Promise<void> {
    try {
      await api.post(`/agents/${id}/stop/`);
    } catch (error) {
      console.error(`Failed to stop agent ${id}:`, error);
      throw new Error("Failed to stop agent.");
    }
  },

  /**
   * Restart an agent
   */
  async restartAgent(id: string): Promise<void> {
    try {
      await api.post(`/agents/${id}/restart/`);
    } catch (error) {
      console.error(`Failed to restart agent ${id}:`, error);
      throw new Error("Failed to restart agent.");
    }
  },

  /**
   * Delete an agent
   */
  async deleteAgent(id: string): Promise<void> {
    try {
      await api.delete(`/agents/${id}/`);
    } catch (error) {
      console.error(`Failed to delete agent ${id}:`, error);
      throw new Error("Failed to delete agent. Check permissions.");
    }
  },

  /**
   * Bulk operations (future-proof)
   */
  async bulkStartAgent(ids: string[]): Promise<void> {
    try {
      await api.post("/agents/bulk/start/", { ids });
    } catch (error) {
      throw new Error("Bulk start operation failed.");
    }
  },

  async bulkStopAgent(ids: string[]): Promise<void> {
    try {
      await api.post("/agents/bulk/stop/", { ids });
    } catch (error) {
      throw new Error("Bulk stop operation failed.");
    }
  },
};

export default agentService;