"use client";

import { useState, useEffect } from "react";
import { Cpu, ThermometerSun, HardDrive, Zap, Activity, TrendingUp } from "lucide-react";

interface GPU {
  id: string;
  name: string;
  utilization: number;
  temperature: number;
  memoryUsed: number;
  memoryTotal: number;
  power: number;
  status: "healthy" | "warning" | "critical";
  jobs: number;
}

const getStatusStyle = (status: GPU["status"]) => {
  switch (status) {
    case "healthy": return "bg-emerald-500/10 text-emerald-400 border-emerald-500/30";
    case "warning": return "bg-amber-500/10 text-amber-400 border-amber-500/30";
    default: return "bg-red-500/10 text-red-400 border-red-500/30";
  }
};

const getUtilColor = (util: number) => {
  if (util >= 85) return "from-violet-500 to-fuchsia-500";
  if (util >= 60) return "from-cyan-500 to-blue-500";
  return "from-emerald-500 to-teal-500";
};

const getTempColor = (temp: number) => {
  if (temp < 65) return "text-emerald-400";
  if (temp < 75) return "text-amber-400";
  return "text-red-400";
};

export default function GPUClusterChart() {
  const [gpus, setGpus] = useState<GPU[]>([
    { id: "01", name: "RTX 4090", utilization: 92, temperature: 71, memoryUsed: 22.1, memoryTotal: 24, power: 420, status: "healthy", jobs: 3 },
    { id: "02", name: "RTX 4090", utilization: 61, temperature: 65, memoryUsed: 14.8, memoryTotal: 24, power: 310, status: "healthy", jobs: 2 },
    { id: "03", name: "A100 80GB", utilization: 88, temperature: 54, memoryUsed: 63, memoryTotal: 80, power: 510, status: "healthy", jobs: 4 },
    { id: "04", name: "RTX 3090", utilization: 38, temperature: 59, memoryUsed: 9.2, memoryTotal: 24, power: 280, status: "warning", jobs: 1 },
    { id: "05", name: "RTX 4090", utilization: 76, temperature: 68, memoryUsed: 19.4, memoryTotal: 24, power: 395, status: "healthy", jobs: 2 },
  ]);

  // Live simulation
  useEffect(() => {
    const interval = setInterval(() => {
      setGpus(prev => prev.map(gpu => ({
        ...gpu,
        utilization: Math.max(28, Math.min(97, gpu.utilization + (Math.random() - 0.5) * 16)),
        temperature: Math.max(49, Math.min(83, gpu.temperature + (Math.random() - 0.5) * 5)),
        memoryUsed: Math.max(4, Math.min(gpu.memoryTotal * 0.96, gpu.memoryUsed + (Math.random() - 0.5) * 3.2)),
      })));
    }, 2300);

    return () => clearInterval(interval);
  }, []);

  const totalUtil = Math.round(gpus.reduce((sum, g) => sum + g.utilization, 0) / gpus.length);
  const totalPower = gpus.reduce((sum, g) => sum + g.power, 0);
  const totalJobs = gpus.reduce((sum, g) => sum + g.jobs, 0);
  const avgTemp = Math.round(gpus.reduce((sum, g) => sum + g.temperature, 0) / gpus.length);

  return (
    <div className="rounded-3xl border border-[#1E2D47] bg-[#10182D] p-8">
      <div className="flex justify-between items-center mb-8">
        <div className="flex items-center gap-4">
          <div className="p-4 bg-gradient-to-br from-cyan-500/10 to-blue-500/10 rounded-2xl">
            <Cpu className="h-9 w-9 text-cyan-400" />
          </div>
          <div>
            <h2 className="text-3xl font-bold text-white">GPU Cluster</h2>
            <p className="text-slate-400">5 GPUs • High-Performance Computing</p>
          </div>
        </div>

        <div className="flex items-center gap-2 bg-emerald-500/10 text-emerald-400 px-5 py-2 rounded-2xl">
          <div className="w-2.5 h-2.5 rounded-full bg-emerald-500 animate-pulse" />
          <span className="font-medium">LIVE MONITORING</span>
        </div>
      </div>

      {/* Individual GPUs */}
      <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-3 gap-5">
        {gpus.map((gpu) => {
          const memPercent = Math.round((gpu.memoryUsed / gpu.memoryTotal) * 100);
          return (
            <div key={gpu.id} className="group bg-[#131B2E] border border-[#1E2D47] hover:border-cyan-500/40 rounded-3xl p-6 transition-all duration-500 hover:-translate-y-1 hover:shadow-xl">
              <div className="flex justify-between mb-6">
                <div>
                  <div className="font-semibold text-xl text-white">{gpu.name}</div>
                  <div className="text-xs text-slate-500">GPU-{gpu.id}</div>
                </div>
                <span className={`px-4 py-1.5 text-xs font-medium rounded-2xl border ${getStatusStyle(gpu.status)}`}>
                  {gpu.status.toUpperCase()}
                </span>
              </div>

              {/* Utilization */}
              <div className="mb-5">
                <div className="flex justify-between text-sm mb-2">
                  <span className="text-slate-400">Utilization</span>
                  <span className="font-mono text-white">{gpu.utilization}%</span>
                </div>
                <div className="h-3 bg-[#1E2D47] rounded-full overflow-hidden">
                  <div 
                    className={`h-full bg-gradient-to-r ${getUtilColor(gpu.utilization)} transition-all duration-700`}
                    style={{ width: `${gpu.utilization}%` }}
                  />
                </div>
              </div>

              {/* Memory */}
              <div className="mb-5">
                <div className="flex justify-between text-sm mb-2">
                  <span className="text-slate-400">VRAM</span>
                  <span className="font-mono text-white">{gpu.memoryUsed} / {gpu.memoryTotal} GB</span>
                </div>
                <div className="h-2 bg-[#1E2D47] rounded-full overflow-hidden">
                  <div 
                    className="h-full bg-gradient-to-r from-violet-500 to-pink-500 transition-all duration-700"
                    style={{ width: `${memPercent}%` }}
                  />
                </div>
              </div>

              {/* Other Metrics */}
              <div className="grid grid-cols-3 gap-4 text-center text-sm">
                <div>
                  <div className="text-xs text-slate-500">TEMP</div>
                  <div className={`font-mono text-lg ${getTempColor(gpu.temperature)}`}>{gpu.temperature}°C</div>
                </div>
                <div>
                  <div className="text-xs text-slate-500">POWER</div>
                  <div className="font-mono text-lg text-amber-400">{gpu.power}W</div>
                </div>
                <div>
                  <div className="text-xs text-slate-500">JOBS</div>
                  <div className="font-mono text-lg text-emerald-400">{gpu.jobs}</div>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Cluster Summary */}
      <div className="mt-8 p-8 bg-[#0A1324] rounded-3xl border border-[#1E2D47]">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-8 text-center">
          <div>
            <p className="text-xs text-slate-500">CLUSTER UTILIZATION</p>
            <p className="text-5xl font-bold text-cyan-400 mt-2">{totalUtil}%</p>
          </div>
          <div>
            <p className="text-xs text-slate-500">TOTAL POWER</p>
            <p className="text-5xl font-bold text-amber-400 mt-2">{totalPower}W</p>
          </div>
          <div>
            <p className="text-xs text-slate-500">ACTIVE JOBS</p>
            <p className="text-5xl font-bold text-emerald-400 mt-2">{totalJobs}</p>
          </div>
          <div>
            <p className="text-xs text-slate-500">AVG TEMP</p>
            <p className="text-5xl font-bold text-rose-400 mt-2">{avgTemp}°C</p>
          </div>
        </div>
      </div>
    </div>
  );
}