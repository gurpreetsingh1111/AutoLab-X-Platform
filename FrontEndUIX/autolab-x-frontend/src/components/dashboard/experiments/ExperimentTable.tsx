"use client";

import { Play, Pause, Square, ArrowUpDown } from "lucide-react";
import { useState } from "react";

type ExperimentStatus = "running" | "training" | "completed" | "paused" | "failed";

interface Experiment {
  id: string;
  title: string;
  model: string;
  status: ExperimentStatus;
  progress: number;
  epoch: string;
  accuracy: number;
  gpu: string;
  updated: string;
}

const experiments: Experiment[] = [
  {
    id: "EXP-0047",
    title: "Self-Evolving Neural Network",
    model: "Adaptive Transformer",
    status: "training",
    progress: 67,
    epoch: "245 / 350",
    accuracy: 94.8,
    gpu: "RTX 4090",
    updated: "2 min ago",
  },
  {
    id: "EXP-0048",
    title: "Quantum-Inspired RL Agent",
    model: "PPO",
    status: "running",
    progress: 54,
    epoch: "1280 / 2500",
    accuracy: 87.3,
    gpu: "RTX 3090",
    updated: "1 min ago",
  },
  {
    id: "EXP-0049",
    title: "Multi-Modal Transformer",
    model: "ViT + LLM",
    status: "completed",
    progress: 100,
    epoch: "5000 / 5000",
    accuracy: 98.1,
    gpu: "A100 80GB",
    updated: "Yesterday",
  },
];

const statusStyles = {
  running: "bg-emerald-500/10 text-emerald-400 border-emerald-500/30",
  training: "bg-blue-500/10 text-blue-400 border-blue-500/30",
  completed: "bg-violet-500/10 text-violet-400 border-violet-500/30",
  paused: "bg-amber-500/10 text-amber-400 border-amber-500/30",
  failed: "bg-red-500/10 text-red-400 border-red-500/30",
};

export default function ExperimentTable() {
  const [sortField, setSortField] = useState<"id" | "progress" | "accuracy">("progress");
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("desc");

  const sortedExperiments = [...experiments].sort((a, b) => {
    let valA = a[sortField];
    let valB = b[sortField];

    if (typeof valA === "string") valA = parseFloat(valA) || valA;
    if (typeof valB === "string") valB = parseFloat(valB) || valB;

    return sortOrder === "asc" ? (valA > valB ? 1 : -1) : (valB > valA ? 1 : -1);
  });

  return (
    <div className="overflow-hidden rounded-3xl border border-[#1E2D47] bg-[#10182D]">
      <div className="overflow-x-auto">
        <table className="w-full min-w-[900px]">
          <thead className="bg-[#131B2E] border-b border-[#1E2D47]">
            <tr className="text-left text-sm text-slate-400">
              <th className="px-6 py-5 font-medium cursor-pointer hover:text-white transition" 
                  onClick={() => { setSortField("id"); setSortOrder(sortOrder === "asc" ? "desc" : "asc"); }}>
                ID <ArrowUpDown className="inline ml-1 h-3 w-3" />
              </th>
              <th className="px-6 py-5 font-medium">Experiment</th>
              <th className="px-6 py-5 font-medium">Status</th>
              <th className="px-6 py-5 font-medium cursor-pointer hover:text-white transition" 
                  onClick={() => { setSortField("progress"); setSortOrder(sortOrder === "asc" ? "desc" : "asc"); }}>
                Progress <ArrowUpDown className="inline ml-1 h-3 w-3" />
              </th>
              <th className="px-6 py-5 font-medium">Epoch</th>
              <th className="px-6 py-5 font-medium cursor-pointer hover:text-white transition" 
                  onClick={() => { setSortField("accuracy"); setSortOrder(sortOrder === "asc" ? "desc" : "asc"); }}>
                Accuracy <ArrowUpDown className="inline ml-1 h-3 w-3" />
              </th>
              <th className="px-6 py-5 font-medium">GPU</th>
              <th className="px-6 py-5 font-medium">Updated</th>
              <th className="px-6 py-5 text-center">Actions</th>
            </tr>
          </thead>

          <tbody className="divide-y divide-[#1E2D47]">
            {sortedExperiments.map((exp) => (
              <tr key={exp.id} className="hover:bg-[#131B2E]/70 transition">
                <td className="px-6 py-5 font-mono text-violet-400">{exp.id}</td>

                <td className="px-6 py-5">
                  <div className="font-medium text-white">{exp.title}</div>
                  <div className="text-sm text-slate-500">{exp.model}</div>
                </td>

                <td className="px-6 py-5">
                  <span className={`inline-block px-4 py-1 text-xs font-medium rounded-full border ${statusStyles[exp.status]}`}>
                    {exp.status.toUpperCase()}
                  </span>
                </td>

                <td className="px-6 py-5 w-48">
                  <div className="flex justify-between text-xs text-slate-400 mb-1.5">
                    <span>{exp.progress}%</span>
                  </div>
                  <div className="h-2.5 bg-[#1E2D47] rounded-full overflow-hidden">
                    <div 
                      className="h-full bg-gradient-to-r from-violet-500 to-fuchsia-500 transition-all"
                      style={{ width: `${exp.progress}%` }}
                    />
                  </div>
                </td>

                <td className="px-6 py-5 font-mono text-white">{exp.epoch}</td>
                <td className="px-6 py-5 text-emerald-400 font-semibold">{exp.accuracy}%</td>
                <td className="px-6 py-5 text-slate-300">{exp.gpu}</td>
                <td className="px-6 py-5 text-slate-500">{exp.updated}</td>

                <td className="px-6 py-5">
                  <div className="flex justify-center gap-2">
                    {(exp.status === "running" || exp.status === "training") ? (
                      <>
                        <button className="p-2 hover:bg-amber-500/10 rounded-xl text-amber-400 hover:text-amber-500 transition">
                          <Pause size={18} />
                        </button>
                        <button className="p-2 hover:bg-red-500/10 rounded-xl text-red-400 hover:text-red-500 transition">
                          <Square size={18} />
                        </button>
                      </>
                    ) : (
                      <button className="p-2 hover:bg-emerald-500/10 rounded-xl text-emerald-400 hover:text-emerald-500 transition">
                        <Play size={18} />
                      </button>
                    )}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}