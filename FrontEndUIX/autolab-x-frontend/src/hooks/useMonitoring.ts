"use client";

import { useState, useEffect, useCallback, useMemo } from "react";
import axios from "axios";
import api from "@/lib/axios";

export interface SystemMetrics {
  cpuUsage: number;
  memoryUsage: number;
  gpuUsage: number;
  diskUsage: number;
  networkLatency: number;
  uptime: string;
}

export interface ServiceStatus {
  id: string;
  name: string;
  status: "healthy" | "warning" | "critical" | "offline";
  responseTime: number;
  lastChecked: string;
}

export interface Alert {
  id: string;
  title: string;
  severity: "info" | "warning" | "critical";
  message: string;
  timestamp: string;
}

const REFRESH_INTERVAL = 10000; // 10 seconds

export default function useMonitoring() {
  const [metrics, setMetrics] = useState<SystemMetrics | null>(null);
  const [services, setServices] = useState<ServiceStatus[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);

  /* ========================== FETCH ALL ========================== */
  const fetchMonitoring = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const [metricsRes, servicesRes, alertsRes] = await Promise.all([
        api.get("/monitoring/metrics/"),
        api.get("/monitoring/services/"),
        api.get("/monitoring/alerts/"),
      ]);

      setMetrics(metricsRes.data);
      setServices(servicesRes.data);
      setAlerts(alertsRes.data);
      setLastUpdated(new Date());
    } catch (err: unknown) {
      if (axios.isAxiosError(err)) {
        setError(err.response?.data?.message ?? "Failed to load monitoring data");
      } else {
        setError("Unexpected error occurred");
      }
      console.error("Monitoring Error:", err);
    } finally {
      setLoading(false);
    }
  }, []);

  /* ========================== REFRESH ========================== */
  const refreshMonitoring = useCallback(async () => {
    await fetchMonitoring();
  }, [fetchMonitoring]);

  /* ========================== AUTO REFRESH ========================== */
  useEffect(() => {
    fetchMonitoring();

    const interval = setInterval(fetchMonitoring, REFRESH_INTERVAL);

    return () => clearInterval(interval);
  }, [fetchMonitoring]);

  /* ========================== DERIVED DATA ========================== */
  const healthyServices = useMemo(
    () => services.filter((s) => s.status === "healthy"),
    [services]
  );

  const warningServices = useMemo(
    () => services.filter((s) => s.status === "warning"),
    [services]
  );

  const criticalServices = useMemo(
    () => services.filter((s) => s.status === "critical"),
    [services]
  );

  const offlineServices = useMemo(
    () => services.filter((s) => s.status === "offline"),
    [services]
  );

  const criticalAlerts = useMemo(
    () => alerts.filter((a) => a.severity === "critical"),
    [alerts]
  );

  const warningAlerts = useMemo(
    () => alerts.filter((a) => a.severity === "warning"),
    [alerts]
  );

  const infoAlerts = useMemo(
    () => alerts.filter((a) => a.severity === "info"),
    [alerts]
  );

  const averageResponseTime = useMemo(() => {
    if (!services.length) return 0;
    return services.reduce((sum, service) => sum + service.responseTime, 0) / services.length;
  }, [services]);

  const systemHealthy = useMemo(() => {
    return criticalServices.length === 0 && criticalAlerts.length === 0;
  }, [criticalServices, criticalAlerts]);

  const totalServices = useMemo(() => services.length, [services]);
  const totalAlerts = useMemo(() => alerts.length, [alerts]);

  return {
    metrics,
    services,
    alerts,

    loading,
    error,
    lastUpdated,

    refreshMonitoring,

    healthyServices,
    warningServices,
    criticalServices,
    offlineServices,

    criticalAlerts,
    warningAlerts,
    infoAlerts,

    totalServices,
    totalAlerts,

    averageResponseTime,
    systemHealthy,
  };
}