import { DashboardStats } from "@/types/dashboard";

export const mockDashboard: DashboardStats = {
  overview: {
    totalAgents: 12,
    activeAgents: 9,
    totalExperiments: 127,
    runningExperiments: 4,
    completedExperiments: 118,
    failedExperiments: 5,

    knowledgeNodes: 15892,
    knowledgeEdges: 42317,

    cpuUsage: 37,
    memoryUsage: 62,
    gpuUsage: 81,
    diskUsage: 44,

    uptime: "18 Days 07:42:18",

    researchPapers: 53,
    discoveries: 17,
  },

  experimentTrend: [
    { day: "Mon", completed: 14 },
    { day: "Tue", completed: 19 },
    { day: "Wed", completed: 16 },
    { day: "Thu", completed: 22 },
    { day: "Fri", completed: 28 },
    { day: "Sat", completed: 17 },
    { day: "Sun", completed: 11 },
  ],

  gpuHistory: [
    { time: "09:00", usage: 58 },
    { time: "10:00", usage: 64 },
    { time: "11:00", usage: 72 },
    { time: "12:00", usage: 81 },
    { time: "13:00", usage: 77 },
    { time: "14:00", usage: 73 },
    { time: "15:00", usage: 69 },
  ],

  resourceUsage: [
    {
      name: "CPU",
      value: 37,
    },
    {
      name: "Memory",
      value: 62,
    },
    {
      name: "GPU",
      value: 81,
    },
    {
      name: "Disk",
      value: 44,
    },
  ],

  recentActivities: [
    {
      id: "act-001",
      title: "Protein Folding Experiment Completed",
      type: "experiment",
      timestamp: "2 min ago",
    },
    {
      id: "act-002",
      title: "Knowledge Graph Expanded (+187 nodes)",
      type: "knowledge",
      timestamp: "6 min ago",
    },
    {
      id: "act-003",
      title: "GPU Cluster Auto Scaling Triggered",
      type: "system",
      timestamp: "11 min ago",
    },
    {
      id: "act-004",
      title: "Research Paper Draft Generated",
      type: "publication",
      timestamp: "18 min ago",
    },
    {
      id: "act-005",
      title: "New Hypothesis Validated",
      type: "discovery",
      timestamp: "31 min ago",
    },
  ],

  topAgents: [
    {
      id: "agent-001",
      name: "Hypothesis Generator",
      score: 98.6,
    },
    {
      id: "agent-002",
      name: "Experiment Planner",
      score: 97.1,
    },
    {
      id: "agent-003",
      name: "Knowledge Miner",
      score: 95.9,
    },
    {
      id: "agent-004",
      name: "Paper Writer",
      score: 94.8,
    },
  ],
};