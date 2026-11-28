import { ChatMessage } from "@/types/chat";

export const mockChatMessages: ChatMessage[] = [
  {
    id: "msg-001",
    role: "assistant",
    content:
      "Welcome back, Dr. Aryan Singh. All autonomous research services are operational.",
    timestamp: "2026-07-22T09:00:00Z",
  },
  {
    id: "msg-002",
    role: "user",
    content: "Show the current running experiments.",
    timestamp: "2026-07-22T09:01:12Z",
  },
  {
    id: "msg-003",
    role: "assistant",
    content:
      "There are currently 4 active experiments. GPU utilization is 81% and all agents are synchronized.",
    timestamp: "2026-07-22T09:01:15Z",
  },
  {
    id: "msg-004",
    role: "user",
    content: "Generate today's research summary.",
    timestamp: "2026-07-22T09:05:41Z",
  },
  {
    id: "msg-005",
    role: "assistant",
    content:
      "Today's research completed 127 experiments with an average accuracy of 96.4%. The Knowledge Graph expanded by 187 relationships.",
    timestamp: "2026-07-22T09:05:45Z",
  },
  {
    id: "msg-006",
    role: "assistant",
    content:
      "Hypothesis Generator proposed three novel protein-folding candidates for validation.",
    timestamp: "2026-07-22T09:12:18Z",
  },
  {
    id: "msg-007",
    role: "user",
    content: "Open Experiment EXP-007.",
    timestamp: "2026-07-22T09:16:03Z",
  },
  {
    id: "msg-008",
    role: "assistant",
    content:
      "Experiment EXP-007 (Climate Prediction AI) is currently 83% complete with estimated completion in 14 minutes.",
    timestamp: "2026-07-22T09:16:06Z",
  },
  {
    id: "msg-009",
    role: "assistant",
    content:
      "GPU Cluster utilization exceeded 90%. Load balancing has been initiated automatically.",
    timestamp: "2026-07-22T09:22:31Z",
  },
  {
    id: "msg-010",
    role: "assistant",
    content:
      "Knowledge Graph synchronization completed successfully. Total nodes: 15,892 | Total relationships: 42,317.",
    timestamp: "2026-07-22T09:30:18Z",
  },
  {
    id: "msg-011",
    role: "user",
    content: "Generate research paper draft.",
    timestamp: "2026-07-22T09:42:05Z",
  },
  {
    id: "msg-012",
    role: "assistant",
    content:
      "Draft generation started. Estimated completion time: 2 minutes.",
    timestamp: "2026-07-22T09:42:08Z",
  },
];