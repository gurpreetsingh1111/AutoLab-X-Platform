import api from "./api";

export interface SystemMetrics {
  cpuUsage: number;
  memoryUsage: number;
  gpuUsage: number;
  diskUsage: number;
  networkLatency: number; // in ms
  uptime: string;
  temperature?: number; // GPU/CPU temp
  powerConsumption?: number; // in watts
}

export interface ServiceStatus {
  id: string;
  name: string;
  status: "healthy" | "warning" | "critical" | "offline";
  responseTime: number; // in ms
  lastChecked: string;
  version?: string;
  endpoint?: string;
}

export interface Alert {
  id: string;
  title: string;
  severity: "info" | "warning" | "critical";
  message: string;
  timestamp: string;
  acknowledged: boolean;
  source?: string;
}

export interface MonitoringDashboardData {
  metrics: SystemMetrics;
  services: ServiceStatus[];
  alerts: Alert[];
  overallHealth: "healthy" | "degraded" | "critical";
  lastUpdated: string;
}

const monitoringService = {
  /**
   * Get real-time system metrics
   */
  async getSystemMetrics(): Promise<SystemMetrics> {
    try {
      const response = await api.get<SystemMetrics>("/monitoring/metrics/");
      return response.data;
    } catch (error) {
      console.error("Failed to fetch system metrics:", error);
      throw new Error("Unable to retrieve system metrics.");
    }
  },

  /**
   * Get status of all backend services
   */
  async getServices(): Promise<ServiceStatus[]> {
    try {
      const response = await api.get<ServiceStatus[]>("/monitoring/services/");
      return response.data;
    } catch (error) {
      console.error("Failed to fetch services status:", error);
      throw new Error("Unable to load service health.");
    }
  },

  /**
   * Get single service status
   */
  async getServiceById(id: string): Promise<ServiceStatus> {
    try {
      const response = await api.get<ServiceStatus>(`/monitoring/services/${id}/`);
      return response.data;
    } catch (error) {
      console.error(`Failed to fetch service ${id}:`, error);
      throw new Error(`Service ${id} status unavailable.`);
    }
  },

  /**
   * Get active alerts
   */
  async getAlerts(): Promise<Alert[]> {
    try {
      const response = await api.get<Alert[]>("/monitoring/alerts/");
      return response.data;
    } catch (error) {
      console.error("Failed to fetch alerts:", error);
      return []; // Return empty array as fallback
    }
  },

  /**
   * Get single alert
   */
  async getAlertById(id: string): Promise<Alert> {
    try {
      const response = await api.get<Alert>(`/monitoring/alerts/${id}/`);
      return response.data;
    } catch (error) {
      console.error(`Failed to fetch alert ${id}:`, error);
      throw new Error("Alert not found.");
    }
  },

  /**
   * Acknowledge alert
   */
  async acknowledgeAlert(id: string): Promise<void> {
    try {
      await api.post(`/monitoring/alerts/${id}/acknowledge/`);
    } catch (error) {
      console.error(`Failed to acknowledge alert ${id}:`, error);
      throw new Error("Failed to acknowledge alert.");
    }
  },

  /**
   * Clear single alert
   */
  async clearAlert(id: string): Promise<void> {
    try {
      await api.delete(`/monitoring/alerts/${id}/`);
    } catch (error) {
      console.error(`Failed to clear alert ${id}:`, error);
      throw new Error("Failed to clear alert.");
    }
  },

  /**
   * Clear all alerts
   */
  async clearAllAlerts(): Promise<void> {
    try {
      await api.delete("/monitoring/alerts/");
    } catch (error) {
      console.error("Failed to clear all alerts:", error);
      throw new Error("Failed to clear alerts.");
    }
  },

  /**
   * Get complete monitoring dashboard data in one call (recommended for performance)
   */
  async getDashboardData(): Promise<MonitoringDashboardData> {
    try {
      const [metrics, services, alerts] = await Promise.all([
        this.getSystemMetrics(),
        this.getServices(),
        this.getAlerts(),
      ]);

      const overallHealth = this.calculateOverallHealth(services);

      return {
        metrics,
        services,
        alerts,
        overallHealth,
        lastUpdated: new Date().toISOString(),
      };
    } catch (error) {
      console.error("Failed to load dashboard data:", error);
      throw new Error("Failed to load monitoring dashboard.");
    }
  },

  /**
   * Helper to calculate overall system health
   */
  private calculateOverallHealth(services: ServiceStatus[]): "healthy" | "degraded" | "critical" {
    if (services.length === 0) return "healthy";

    const critical = services.filter(s => s.status === "critical").length;
    const warning = services.filter(s => s.status === "warning").length;

    if (critical > 0) return "critical";
    if (warning > 0) return "degraded";
    return "healthy";
  },
};

export default monitoringService;