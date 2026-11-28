import { create } from "zustand";
import { devtools } from "zustand/middleware";
import { Experiment } from "@/services/experimentService";

interface ExperimentStore {
  experiments: Experiment[];
  selectedExperiment: Experiment | null;
  loading: boolean;
  error: string | null;

  setExperiments: (experiments: Experiment[]) => void;
  setSelectedExperiment: (experiment: Experiment | null) => void;
  addExperiment: (experiment: Experiment) => void;
  updateExperiment: (id: string, updates: Partial<Experiment>) => void;
  removeExperiment: (id: string) => void;
  clearExperiments: () => void;
  setLoading: (loading: boolean) => void;
  setError: (error: string | null) => void;
}

const useExperimentStore = create<ExperimentStore>()(
  devtools(
    (set) => ({
      experiments: [],
      selectedExperiment: null,
      loading: false,
      error: null,

      setExperiments: (experiments) => set({ experiments, error: null }),
      setSelectedExperiment: (experiment) => set({ selectedExperiment: experiment }),

      addExperiment: (experiment) =>
        set((state) => ({
          experiments: [...state.experiments, experiment],
        })),

      updateExperiment: (id, updates) =>
        set((state) => ({
          experiments: state.experiments.map((exp) =>
            exp.id === id ? { ...exp, ...updates } : exp
          ),
          selectedExperiment:
            state.selectedExperiment?.id === id
              ? { ...state.selectedExperiment, ...updates }
              : state.selectedExperiment,
        })),

      removeExperiment: (id) =>
        set((state) => ({
          experiments: state.experiments.filter((exp) => exp.id !== id),
          selectedExperiment: state.selectedExperiment?.id === id ? null : state.selectedExperiment,
        })),

      clearExperiments: () => set({ experiments: [], selectedExperiment: null, error: null }),
      setLoading: (loading) => set({ loading }),
      setError: (error) => set({ error }),
    }),
    { name: "Experiment Store" }
  )
);

export default useExperimentStore;