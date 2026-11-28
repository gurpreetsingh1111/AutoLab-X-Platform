"use client";

import {
  FlaskConical,
  Activity,
  Brain,
  Cpu,
} from "lucide-react";

interface ScientistAgentProps {
  status?: "idle" | "running" | "busy" | "offline";
  accuracy?: number;
  tasks?: number;
  cpu?: number;
}

export default function ScientistAgent({
  status = "running",
  accuracy = 96.8,
  tasks = 42,
  cpu = 71,
}: ScientistAgentProps) {
  return (
    <div className="rounded-2xl border border-[#1E2D47] bg-[#131B2E] p-5 transition-all duration-300 hover:border-violet-500/50 hover:shadow-xl hover:shadow-violet-500/10">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-violet-500/15">
            <FlaskConical
              size={24}
              className="text-violet-400"
            />
          </div>

          <div>
            <h3 className="text-lg font-semibold text-white">
              Scientist Agent
            </h3>

            <p className="text-sm text-slate-400">
              Generates hypotheses & discovers knowledge
            </p>
          </div>
        </div>

        <span
          className={`rounded-full px-3 py-1 text-xs font-medium ${
            status === "running"
              ? "bg-emerald-500/20 text-emerald-400"
              : status === "busy"
              ? "bg-yellow-500/20 text-yellow-400"
              : status === "offline"
              ? "bg-red-500/20 text-red-400"
              : "bg-slate-500/20 text-slate-400"
          }`}
        >
          {status.toUpperCase()}
        </span>
      </div>

      <div className="mt-6 grid grid-cols-3 gap-4">
        <div className="rounded-xl bg-[#0F1629] p-4">
          <Brain className="mb-2 text-violet-400" size={18} />

          <p className="text-xs text-slate-400">
            Accuracy
          </p>

          <p className="mt-1 text-xl font-bold text-white">
            {accuracy}%
          </p>
        </div>

        <div className="rounded-xl bg-[#0F1629] p-4">
          <Activity className="mb-2 text-cyan-400" size={18} />

          <p className="text-xs text-slate-400">
            Tasks
          </p>

          <p className="mt-1 text-xl font-bold text-white">
            {tasks}
          </p>
        </div>

        <div className="rounded-xl bg-[#0F1629] p-4">
          <Cpu className="mb-2 text-orange-400" size={18} />

          <p className="text-xs text-slate-400">
            CPU
          </p>

          <p className="mt-1 text-xl font-bold text-white">
            {cpu}%
          </p>
        </div>
      </div>

      <div className="mt-6">
        <div className="mb-2 flex items-center justify-between text-sm">
          <span className="text-slate-400">
            Research Progress
          </span>

          <span className="text-violet-400">
            {accuracy}%
          </span>
        </div>

        <div className="h-2 overflow-hidden rounded-full bg-[#0F1629]">
          <div
            className="h-full rounded-full bg-gradient-to-r from-violet-500 to-cyan-400"
            style={{ width: `${accuracy}%` }}
          />
        </div>
      </div>
    </div>
  );
}