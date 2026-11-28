"use client";

import { Bot, Brain, Activity, Cpu } from "lucide-react";

const agents = [
  {
    name: "Research Agent",
    status: "Running",
    task: "Literature Review + Paper Summarization",
    cpu: 42,
  },
  {
    name: "Training Agent",
    status: "Training",
    task: "Self-Evolving Neural Network",
    cpu: 91,
  },
  {
    name: "Knowledge Agent",
    status: "Updating",
    task: "Knowledge Graph Expansion",
    cpu: 58,
  },
  {
    name: "Evaluation Agent",
    status: "Idle",
    task: "Waiting for new model checkpoint",
    cpu: 6,
  },
];

const statusColor = {
  Running: "text-emerald-400",
  Training: "text-violet-400",
  Updating: "text-cyan-400",
  Idle: "text-amber-400",
};

const getCpuColor = (cpu: number) => {
  if (cpu >= 85) return "from-red-500 to-rose-500";
  if (cpu >= 60) return "from-amber-500 to-yellow-500";
  return "from-emerald-500 to-teal-500";
};

export default function AgentStatusCard() {
  const avgCPU = Math.round(agents.reduce((sum, a) => sum + a.cpu, 0) / agents.length);

  return (
    <section className="rounded-3xl border border-[#1E2D47] bg-[#10182D] p-8">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div className="flex items-center gap-4">
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-violet-600 to-fuchsia-600">
            <Bot className="h-7 w-7 text-white" />
          </div>
          <div>
            <h2 className="text-2xl font-bold text-white">Autonomous AI Agents</h2>
            <p className="text-slate-400">Live status of intelligent research agents</p>
          </div>
        </div>

        <div className="flex items-center gap-2 bg-emerald-500/10 text-emerald-400 px-5 py-2.5 rounded-2xl">
          <Activity size={18} />
          <span className="font-medium">4 Active</span>
        </div>
      </div>

      {/* Agent Cards */}
      <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-4">
        {agents.map((agent) => (
          <div
            key={agent.name}
            className="group rounded-3xl border border-[#1E2D47] bg-[#131B2E] p-6 transition-all duration-300 hover:-translate-y-1 hover:border-violet-500/40 hover:shadow-xl hover:shadow-violet-500/10"
          >
            <div className="flex items-center justify-between mb-6">
              <Brain className="h-8 w-8 text-violet-400" />

              <div className={`flex items-center gap-2 text-xs font-medium ${statusColor[agent.status as keyof typeof statusColor]}`}>
                <div className="w-2 h-2 rounded-full bg-current animate-pulse" />
                {agent.status}
              </div>
            </div>

            <h3 className="text-lg font-semibold text-white">{agent.name}</h3>
            <p className="mt-1 text-sm text-slate-400 line-clamp-2">{agent.task}</p>

            {/* CPU Usage */}
            <div className="mt-6 space-y-3">
              <div className="flex justify-between text-sm">
                <span className="flex items-center gap-2 text-slate-400">
                  <Cpu size={16} /> CPU Usage
                </span>
                <span className="font-mono text-white">{agent.cpu}%</span>
              </div>
              <div className="h-2 bg-[#1E2D47] rounded-full overflow-hidden">
                <div
                  className={`h-full bg-gradient-to-r ${getCpuColor(agent.cpu)} transition-all duration-700`}
                  style={{ width: `${agent.cpu}%` }}
                />
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Summary Footer */}
      <div className="mt-10 grid grid-cols-2 md:grid-cols-4 gap-6 border-t border-[#1E2D47] pt-8">
        <div>
          <p className="text-xs text-slate-500">ACTIVE AGENTS</p>
          <p className="mt-2 text-3xl font-bold text-emerald-400">4</p>
        </div>
        <div>
          <p className="text-xs text-slate-500">TASKS RUNNING</p>
          <p className="mt-2 text-3xl font-bold text-violet-400">27</p>
        </div>
        <div>
          <p className="text-xs text-slate-500">AVG CPU</p>
          <p className="mt-2 text-3xl font-bold text-cyan-400">{avgCPU}%</p>
        </div>
        <div>
          <p className="text-xs text-slate-500">UPTIME</p>
          <p className="mt-2 text-3xl font-bold text-white">99.9%</p>
        </div>
      </div>
    </section>
  );
}