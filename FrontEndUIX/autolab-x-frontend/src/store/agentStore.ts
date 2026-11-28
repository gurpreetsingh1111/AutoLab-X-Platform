import { create } from "zustand";
import { devtools } from "zustand/middleware";
import { Agent } from "@/services/agentService";

interface AgentStore {
  agents: Agent[];
  selectedAgent: Agent | null;
  loading: boolean;
  error: string | null;

  setAgents: (agents: Agent[]) => void;
  setSelectedAgent: (agent: Agent | null) => void;
  addAgent: (agent: Agent) => void;
  updateAgent: (id: string, updates: Partial<Agent>) => void;
  removeAgent: (id: string) => void;
  clearAgents: () => void;
  setLoading: (loading: boolean) => void;
  setError: (error: string | null) => void;
}

const useAgentStore = create<AgentStore>()(
  devtools(
    (set) => ({
      agents: [],
      selectedAgent: null,
      loading: false,
      error: null,

      setAgents: (agents) => set({ agents, error: null }),
      setSelectedAgent: (agent) => set({ selectedAgent: agent }),
      
      addAgent: (agent) =>
        set((state) => ({
          agents: [...state.agents, agent],
        })),

      updateAgent: (id, updates) =>
        set((state) => ({
          agents: state.agents.map((a) =>
            a.id === id ? { ...a, ...updates } : a
          ),
          selectedAgent:
            state.selectedAgent?.id === id
              ? { ...state.selectedAgent, ...updates }
              : state.selectedAgent,
        })),

      removeAgent: (id) =>
        set((state) => ({
          agents: state.agents.filter((a) => a.id !== id),
          selectedAgent: state.selectedAgent?.id === id ? null : state.selectedAgent,
        })),

      clearAgents: () => set({ agents: [], selectedAgent: null, error: null }),
      setLoading: (loading) => set({ loading }),
      setError: (error) => set({ error }),
    }),
    { name: "Agent Store" }
  )
);

export default useAgentStore;