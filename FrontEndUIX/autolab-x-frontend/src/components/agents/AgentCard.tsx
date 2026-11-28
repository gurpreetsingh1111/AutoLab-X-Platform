"use client";

import { LucideIcon, Cpu, MemoryStick, Activity } from "lucide-react";

type AgentStatus = "idle" | "running" | "busy" | "offline";
type AgentHealth = "healthy" | "warning" | "critical";

interface AgentCardProps {
  name: string;
  description: string;
  icon: LucideIcon;

  status: AgentStatus;
  health: AgentHealth;

  cpuUsage: number;
  memoryUsage: number;
  tasksCompleted: number;
  progress: number;

  color?: "violet" | "cyan" | "emerald" | "orange" | "pink" | "blue";
}

const colorMap = {
  violet: {
    bg: "bg-violet-500/15",
    text: "text-violet-400",
    progress: "from-violet-500 to-violet-400",
  },
  cyan: {
    bg: "bg-cyan-500/15",
    text: "text-cyan-400",
    progress: "from-cyan-500 to-cyan-400",
  },
  emerald: {
    bg: "bg-emerald-500/15",
    text: "text-emerald-400",
    progress: "from-emerald-500 to-emerald-400",
  },
  orange: {
    bg: "bg-orange-500/15",
    text: "text-orange-400",
    progress: "from-orange-500 to-orange-400",
  },
  pink: {
    bg: "bg-pink-500/15",
    text: "text-pink-400",
    progress: "from-pink-500 to-pink-400",
  },
  blue: {
    bg: "bg-blue-500/15",
    text: "text-blue-400",
    progress: "from-blue-500 to-blue-400",
  },
};

export default function AgentCard({
  name,
  description,
  icon: Icon,
  status,
  health,
  cpuUsage,
  memoryUsage,
  tasksCompleted,
  progress,
  color = "violet",
}: AgentCardProps) {
  const theme = colorMap[color];

  const healthColor =
    health === "healthy"
      ? "bg-emerald-500 text-emerald-400"
      : health === "warning"
      ? "bg-yellow-500 text-yellow-400"
      : "bg-red-500 text-red-400";

  return (
    <div className="rounded-2xl border border-[#1E2D47] bg-[#131B2E] p-5 transition-all duration-300 hover:border-violet-500/40 hover:shadow-xl">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <div
            className={`h-12 w-12 rounded-xl flex items-center justify-center ${theme.bg}`}
          >
            <Icon size={24} className={theme.text} />
          </div>

          <div>
            <h3 className="text-lg font-semibold text-white">{name}</h3>

            <p className="text-xs text-slate-400">{description}</p>
          </div>
        </div>

        <span
          className={`rounded-full px-3 py-1 text-xs font-semibold ${healthColor}/20`}
        >
          {status.toUpperCase()}
        </span>
      </div>

      <div className="mt-6 grid grid-cols-3 gap-4">
        <div className="rounded-xl bg-[#0F1629] p-4">
          <Cpu size={18} className="text-orange-400 mb-2" />

          <p className="text-xs text-slate-400">CPU</p>

          <p className="text-lg font-bold text-white">
            {cpuUsage}%
          </p>
        </div>

        <div className="rounded-xl bg-[#0F1629] p-4">
          <MemoryStick size={18} className="text-cyan-400 mb-2" />

          <p className="text-xs text-slate-400">Memory</p>

          <p className="text-lg font-bold text-white">
            {memoryUsage}%
          </p>
        </div>

        <div className="rounded-xl bg-[#0F1629] p-4">
          <Activity size={18} className="text-emerald-400 mb-2" />

          <p className="text-xs text-slate-400">Tasks</p>

          <p className="text-lg font-bold text-white">
            {tasksCompleted}
          </p>
        </div>
      </div>

      <div className="mt-6">
        <div className="mb-2 flex justify-between text-sm">
          <span className="text-slate-400">Progress</span>

          <span className={theme.text}>
            {progress}%
          </span>
        </div>

        <div className="h-2 rounded-full bg-[#0F1629] overflow-hidden">
          <div
            className={`h-full rounded-full bg-gradient-to-r ${theme.progress}`}
            style={{ width: `${progress}%` }}
          />
        </div>
      </div>
    </div>
  );
}