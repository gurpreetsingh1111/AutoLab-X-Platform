"use client";

import { useState, useEffect, useCallback, useMemo } from "react";
import axios from "axios";
import api from "@/lib/axios";

export interface Experiment {
  id: string;
  title: string;
  description: string;

  status: "queued" | "running" | "completed" | "failed";

  progress: number;

  createdAt: string;
  updatedAt: string;

  accuracy?: number;
  loss?: number;
  reward?: number;

  researcher?: string;
  gpu?: string;
}

export default function useExperiments() {
  const [experiments, setExperiments] = useState<Experiment[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  /* ========================== FETCH ALL ========================== */
  const fetchExperiments = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await api.get("/experiments/");
      setExperiments(response.data);
    } catch (err: unknown) {
      if (axios.isAxiosError(err)) {
        setError(err.response?.data?.message ?? "Failed to load experiments");
      } else {
        setError("Unexpected error occurred");
      }
      console.error("Failed to fetch experiments:", err);
    } finally {
      setLoading(false);
    }
  }, []);

  /* ========================== ACTIONS ========================== */
  const startExperiment = useCallback(async (id: string) => {
    try {
      await api.post(`/experiments/${id}/start/`);
      await fetchExperiments();
    } catch (err: unknown) {
      console.error("Failed to start experiment:", err);
    }
  }, [fetchExperiments]);

  const stopExperiment = useCallback(async (id: string) => {
    try {
      await api.post(`/experiments/${id}/stop/`);
      await fetchExperiments();
    } catch (err: unknown) {
      console.error("Failed to stop experiment:", err);
    }
  }, [fetchExperiments]);

  const deleteExperiment = useCallback(async (id: string) => {
    try {
      await api.delete(`/experiments/${id}/`);
      await fetchExperiments();
    } catch (err: unknown) {
      console.error("Failed to delete experiment:", err);
    }
  }, [fetchExperiments]);

  /* ========================== FILTERED LISTS ========================== */
  const runningExperiments = useMemo(() => 
    experiments.filter(e => e.status === "running"), [experiments]
  );

  const queuedExperiments = useMemo(() => 
    experiments.filter(e => e.status === "queued"), [experiments]
  );

  const completedExperiments = useMemo(() => 
    experiments.filter(e => e.status === "completed"), [experiments]
  );

  const failedExperiments = useMemo(() => 
    experiments.filter(e => e.status === "failed"), [experiments]
  );

  /* ========================== INITIAL LOAD ========================== */
  useEffect(() => {
    fetchExperiments();
  }, [fetchExperiments]);

  return {
    experiments,
    loading,
    error,
    refreshExperiments: fetchExperiments,
    startExperiment,
    stopExperiment,
    deleteExperiment,
    runningExperiments,
    queuedExperiments,
    completedExperiments,
    failedExperiments,
    totalExperiments: experiments.length,
  };
}