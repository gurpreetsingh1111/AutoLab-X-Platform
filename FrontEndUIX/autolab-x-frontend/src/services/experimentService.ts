import api from "./api";

export interface Experiment {
  id: string;
  title: string;
  description: string;
  status: "queued" | "running" | "completed" | "failed" | "stopped";
  progress: number; // 0-100
  createdAt: string;
  updatedAt: string;
  accuracy?: number;
  loss?: number;
  reward?: number;
  researcher?: string;
  gpu?: string;
  estimatedTimeLeft?: string;
  modelType?: string;
}

export interface ExperimentStats {
  totalExperiments: number;
  runningExperiments: number;
  completedToday: number;
  averageAccuracy: number;
  systemLoad: number;
}

const experimentService = {
  /**
   * Fetch all experiments
   */
  async getExperiments(): Promise<Experiment[]> {
    try {
      const response = await api.get<Experiment[]>("/experiments/");
      return response.data;
    } catch (error) {
      console.error("Failed to fetch experiments:", error);
      throw new Error("Unable to retrieve experiments. Please try again.");
    }
  },

  /**
   * Fetch single experiment by ID
   */
  async getExperimentById(id: string): Promise<Experiment> {
    try {
      const response = await api.get<Experiment>(`/experiments/${id}/`);
      return response.data;
    } catch (error) {
      console.error(`Failed to fetch experiment ${id}:`, error);
      throw new Error(`Experiment ${id} not found or unavailable.`);
    }
  },

  /**
   * Get dashboard statistics
   */
  async getExperimentStats(): Promise<ExperimentStats> {
    try {
      const response = await api.get<ExperimentStats>("/experiments/stats/");
      return response.data;
    } catch (error) {
      console.error("Failed to fetch experiment statistics:", error);
      // Graceful fallback
      return {
        totalExperiments: 0,
        runningExperiments: 0,
        completedToday: 0,
        averageAccuracy: 0,
        systemLoad: 0,
      };
    }
  },

  /**
   * Create a new experiment
   */
  async createExperiment(
    data: Omit<Experiment, "id" | "createdAt" | "updatedAt" | "status" | "progress">
  ): Promise<Experiment> {
    try {
      const response = await api.post<Experiment>("/experiments/", data);
      return response.data;
    } catch (error) {
      console.error("Failed to create experiment:", error);
      throw new Error("Failed to create new experiment. Please check input data.");
    }
  },

  /**
   * Start experiment
   */
  async startExperiment(id: string): Promise<void> {
    try {
      await api.post(`/experiments/${id}/start/`);
    } catch (error) {
      console.error(`Failed to start experiment ${id}:`, error);
      throw new Error("Failed to start experiment. It may already be running.");
    }
  },

  /**
   * Stop experiment
   */
  async stopExperiment(id: string): Promise<void> {
    try {
      await api.post(`/experiments/${id}/stop/`);
    } catch (error) {
      console.error(`Failed to stop experiment ${id}:`, error);
      throw new Error("Failed to stop experiment.");
    }
  },

  /**
   * Delete experiment
   */
  async deleteExperiment(id: string): Promise<void> {
    try {
      await api.delete(`/experiments/${id}/`);
    } catch (error) {
      console.error(`Failed to delete experiment ${id}:`, error);
      throw new Error("Failed to delete experiment. Check permissions.");
    }
  },

  /**
   * Bulk operations (future ready)
   */
  async bulkStartExperiments(ids: string[]): Promise<void> {
    try {
      await api.post("/experiments/bulk/start/", { ids });
    } catch (error) {
      throw new Error("Bulk start operation failed.");
    }
  },

  async bulkStopExperiments(ids: string[]): Promise<void> {
    try {
      await api.post("/experiments/bulk/stop/", { ids });
    } catch (error) {
      throw new Error("Bulk stop operation failed.");
    }
  },
};

export default experimentService;