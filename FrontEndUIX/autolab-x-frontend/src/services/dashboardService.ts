import api from "./api";

export interface DashboardOverview {
  activeAgents: number;
  runningExperiments: number;
  completedExperiments: number;
  knowledgeNodes: number;
  knowledgeEdges: number;
  activeUsers: number;
  systemHealth: "healthy" | "warning" | "critical";
  uptime: string;
  gpuNodesOnline: number;
  totalExperimentsThisWeek: number;
}

export interface DashboardMetric {
  title: string;
  value: number;
  unit?: string;
  trend: "up" | "down" | "stable";
  change: number;
  changePercent?: number;
}

export interface RecentActivity {
  id: string;
  type: "agent" | "experiment" | "knowledge" | "system" | "notification" | "research";
  title: string;
  description: string;
  timestamp: string;
  severity?: "low" | "medium" | "high";
  link?: string;
}

export interface DashboardSummary {
  overview: DashboardOverview;
  metrics: DashboardMetric[];
  recentActivities: RecentActivity[];
  lastUpdated: string;
  overallHealth: "healthy" | "warning" | "critical";
}

const dashboardService = {
  /**
   * Get complete dashboard data in one optimized call (Recommended)
   */
  async getDashboard(): Promise<DashboardSummary> {
    try {
      const response = await api.get<DashboardSummary>("/dashboard/");
      return {
        ...response.data,
        lastUpdated: new Date().toISOString(),
      };
    } catch (error) {
      console.error("Failed to fetch dashboard data:", error);
      throw new Error("Unable to load dashboard overview.");
    }
  },

  /**
   * Get core overview statistics
   */
  async getOverview(): Promise<DashboardOverview> {
    try {
      const response = await api.get<DashboardOverview>("/dashboard/overview/");
      return response.data;
    } catch (error) {
      console.error("Failed to fetch dashboard overview:", error);
      throw new Error("Unable to load system overview.");
    }
  },

  /**
   * Get key performance metrics
   */
  async getMetrics(): Promise<DashboardMetric[]> {
    try {
      const response = await api.get<DashboardMetric[]>("/dashboard/metrics/");
      return response.data;
    } catch (error) {
      console.error("Failed to fetch metrics:", error);
      return [];
    }
  },

  /**
   * Get recent activity feed
   */
  async getRecentActivities(limit = 10): Promise<RecentActivity[]> {
    try {
      const response = await api.get<RecentActivity[]>("/dashboard/activities/", {
        params: { limit },
      });
      return response.data;
    } catch (error) {
      console.error("Failed to fetch recent activities:", error);
      return [];
    }
  },

  /**
   * Refresh all dashboard data efficiently
   */
  async refreshDashboard(): Promise<DashboardSummary> {
    try {
      const [overview, metrics, recentActivities] = await Promise.all([
        this.getOverview(),
        this.getMetrics(),
        this.getRecentActivities(8),
      ]);

      const overallHealth = this.calculateOverallHealth(overview);

      return {
        overview,
        metrics,
        recentActivities,
        lastUpdated: new Date().toISOString(),
        overallHealth,
      };
    } catch (error) {
      console.error("Failed to refresh dashboard:", error);
      throw new Error("Dashboard refresh failed.");
    }
  },

  /**
   * Helper: Calculate overall system health
   */
  private calculateOverallHealth(overview: DashboardOverview): "healthy" | "warning" | "critical" {
    if (overview.systemHealth === "critical") return "critical";
    if (overview.systemHealth === "warning" || overview.runningExperiments > 20) return "warning";
    return "healthy";
  },
};

export default dashboardService;