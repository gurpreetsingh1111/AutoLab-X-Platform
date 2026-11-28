"use client";

import { useState, useEffect, useCallback } from "react";
import api from "@/lib/axios";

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
}

export default function useAgents() {
  const [agents, setAgents] = useState<Agent[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  /* ========================== FETCH AGENTS ========================== */
  const fetchAgents = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await api.get("/agents/");
      setAgents(response.data);
    } catch (error: unknown) {
      if (api.isAxiosError?.(error)) {
        setError(error.response?.data?.message ?? "Failed to load agents");
      } else {
        setError("Unexpected error occurred");
      }
      console.error("Failed to fetch agents:", error);
    } finally {
      setLoading(false);
    }
  }, []);

  /* ========================== ACTIONS ========================== */
  const refreshAgents = useCallback(() => fetchAgents(), [fetchAgents]);

  const startAgent = useCallback(async (id: string) => {
    try {
      await api.post(`/agents/${id}/start/`);
      await refreshAgents();
    } catch (error: unknown) {
      console.error("Failed to start agent:", error);
    }
  }, [refreshAgents]);

  const stopAgent = useCallback(async (id: string) => {
    try {
      await api.post(`/agents/${id}/stop/`);
      await refreshAgents();
    } catch (error: unknown) {
      console.error("Failed to stop agent:", error);
    }
  }, [refreshAgents]);

  const restartAgent = useCallback(async (id: string) => {
    try {
      await api.post(`/agents/${id}/restart/`);
      await refreshAgents();
    } catch (error: unknown) {
      console.error("Failed to restart agent:", error);
    }
  }, [refreshAgents]);

  /* ========================== INITIAL LOAD ========================== */
  useEffect(() => {
    fetchAgents();
  }, [fetchAgents]);

  return {
    agents,
    loading,
    error,
    refreshAgents,
    startAgent,
    stopAgent,
    restartAgent,
  };
}