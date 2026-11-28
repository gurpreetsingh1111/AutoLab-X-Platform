"use client";

import { Brain, Clock, Play, Pause, Square, BarChart3, Activity } from "lucide-react";

type ExperimentStatus = "running" | "training" | "completed" | "paused" | "failed";

interface ExperimentCardProps {
  id: string;
  title: string;
  modelType: string;
  status: ExperimentStatus;
  progress: number;
  epoch: string;
  learningRate: number;
  batchSize: number;
  accuracy?: number;
  loss?: number;
  gpu: string;
  gpuMemory: string;
  timeLeft: string;
  lastSync: string;
}

const statusConfig = {
  running: { 
    label: "Running", 
    color: "text-emerald-400", 
    bg: "bg-emerald-500/10",
    progressColor: "from-emerald-500 to-teal-500" 
  },
  training: { 
    label: "Training", 
    color: "text-blue-400", 
    bg: "bg-blue-500/10",
    progressColor: "from-blue-500 to-cyan-500" 
  },
  completed: { 
    label: "Completed", 
    color: "text-violet-400", 
    bg: "bg-violet-500/10",
    progressColor: "from-violet-500 to-fuchsia-500" 
  },
  paused: { 
    label: "Paused", 
    color: "text-amber-400", 
    bg: "bg-amber-500/10",
    progressColor: "from-amber-500 to-yellow-500" 
  },
  failed: { 
    label: "Failed", 
    color: "text-red-400", 
    bg: "bg-red-500/10",
    progressColor: "from-red-500 to-rose-500" 
  },
};

export default function ExperimentCard(props: ExperimentCardProps) {
  const { 
    id, title, modelType, status, progress, epoch, 
    learningRate, batchSize, accuracy, loss, 
    gpu, gpuMemory, timeLeft, lastSync 
  } = props;

  const config = statusConfig[status];

  return (
    <div className="group relative rounded-3xl border border-[#1E2D47] bg-[#131B2E] p-6 transition-all duration-500 hover:-translate-y-1 hover:border-violet-500/40 hover:shadow-2xl hover:shadow-violet-500/10">
      
      {/* Header */}
      <div className="flex items-start justify-between mb-6">
        <div className="flex items-center gap-3">
          <div className="p-3 rounded-2xl bg-gradient-to-br from-violet-500/10 to-fuchsia-500/10">
            <Brain className="h-6 w-6 text-violet-400" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h3 className="font-semibold text-lg text-white group-hover:text-violet-300 transition-colors">
                {title}
              </h3>
              <span className="text-xs font-mono text-slate-500">#{id}</span>
            </div>
            <p className="text-sm text-slate-400">{modelType}</p>
          </div>
        </div>

        <div className={`px-3 py-1 rounded-full text-xs font-medium ${config.bg} ${config.color}`}>
          {config.label}
        </div>
      </div>

      {/* Progress Bar */}
      <div className="mb-6">
        <div className="flex justify-between text-xs mb-1.5">
          <span className="text-slate-400">Progress</span>
          <span className="font-mono text-white">{progress}%</span>
        </div>
        <div className="h-2.5 bg-[#1E2D47] rounded-full overflow-hidden">
          <div
            className={`h-full rounded-full transition-all duration-700 bg-gradient-to-r ${config.progressColor}`}
            style={{ width: `${progress}%` }}
          />
        </div>
      </div>

      {/* Research Metrics */}
      <div className="grid grid-cols-2 gap-x-6 gap-y-4 text-sm mb-6">
        <div>
          <p className="text-xs text-slate-500">Epoch</p>
          <p className="font-mono text-white">{epoch}</p>
        </div>
        <div>
          <p className="text-xs text-slate-500">Learning Rate</p>
          <p className="font-mono text-white">{learningRate}</p>
        </div>
        <div>
          <p className="text-xs text-slate-500">Batch Size</p>
          <p className="font-mono text-white">{batchSize}</p>
        </div>
        {accuracy !== undefined && (
          <div>
            <p className="text-xs text-slate-500">Accuracy</p>
            <p className="font-medium text-emerald-400">{accuracy.toFixed(2)}%</p>
          </div>
        )}
        {loss !== undefined && (
          <div>
            <p className="text-xs text-slate-500">Loss</p>
            <p className="font-medium text-amber-400">{loss.toFixed(4)}</p>
          </div>
        )}
        <div>
          <p className="text-xs text-slate-500">GPU</p>
          <p className="font-medium text-white">{gpu}</p>
        </div>
        <div>
          <p className="text-xs text-slate-500">Memory</p>
          <p className="font-medium text-white">{gpuMemory}</p>
        </div>
      </div>

      {/* Footer */}
      <div className="pt-4 border-t border-[#1E2D47] flex items-center justify-between text-xs">
        <div className="flex items-center gap-1.5 text-slate-500">
          <Clock size={14} />
          Last Sync: {lastSync}
        </div>

        <div className="flex gap-1">
          {(status === "running" || status === "training") ? (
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
          <button className="p-2 hover:bg-slate-500/10 rounded-xl text-slate-400 hover:text-slate-300 transition">
            <BarChart3 size={18} />
          </button>
        </div>
      </div>
    </div>
  );
}