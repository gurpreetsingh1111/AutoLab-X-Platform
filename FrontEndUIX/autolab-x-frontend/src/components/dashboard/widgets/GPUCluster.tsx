"use client";

import { useState, useEffect } from "react";
import { 
  Cpu, 
  Activity, 
  Zap, 
  ThermometerSun, 
  Server, 
  HardDrive 
} from "lucide-react";

interface GPU {
  id: string;
  name: string;
  util: number;
  temp: number;
  memory: string;
  power: string;
  jobs: number;
}

export default function GPUCluster() {
  const [gpus, setGpus] = useState<GPU[]>([
    { id: "GPU-01", name: "RTX 4090", util: 94, temp: 71, memory: "22.4 / 24 GB", power: "418W", jobs: 3 },
    { id: "GPU-02", name: "RTX 4090", util: 76, temp: 67, memory: "18.7 / 24 GB", power: "382W", jobs: 2 },
    { id: "GPU-03", name: "A100 80GB", util: 88, temp: 54, memory: "64 / 80 GB", power: "506W", jobs: 4 },
    { id: "GPU-04", name: "RTX 3090", util: 61, temp: 63, memory: "14 / 24 GB", power: "298W", jobs: 1 },
  ]);

  // Live simulation
  useEffect(() => {
    const interval = setInterval(() => {
      setGpus(prev => prev.map(gpu => ({
        ...gpu,
        util: Math.max(35, Math.min(97, gpu.util + (Math.random() - 0.5) * 12)),
        temp: Math.max(52, Math.min(79, gpu.temp + (Math.random() - 0.5) * 3)),
      })));
    }, 2500);

    return () => clearInterval(interval);
  }, []);

  const totalUtil = Math.round(gpus.reduce((sum, g) => sum + g.util, 0) / gpus.length);
  const totalPower = gpus.reduce((sum, g) => sum + parseInt(g.power), 0);
  const totalJobs = gpus.reduce((sum, g) => sum + g.jobs, 0);

  return (
    <section className="rounded-3xl border border-[#1E2D47] bg-[#10182D] p-8">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div className="flex items-center gap-4">
          <div className="p-4 bg-gradient-to-br from-cyan-500/10 to-blue-500/10 rounded-2xl">
            <Cpu className="h-9 w-9 text-cyan-400" />
          </div>
          <div>
            <h2 className="text-2xl font-bold text-white">GPU Cluster</h2>
            <p className="text-slate-400">High-Performance AI Compute</p>
          </div>
        </div>

        <div className="flex items-center gap-2 bg-emerald-500/10 text-emerald-400 px-5 py-3 rounded-2xl">
          <div className="w-2.5 h-2.5 rounded-full bg-emerald-500 animate-pulse" />
          <span className="font-medium">ALL NODES ONLINE</span>
        </div>
      </div>

      {/* GPU Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-6">
        {gpus.map((gpu) => (
          <div
            key={gpu.id}
            className="group bg-[#131B2E] border border-[#1E2D47] rounded-3xl p-7 hover:border-cyan-500/40 transition-all duration-500 hover:-translate-y-1 hover:shadow-xl"
          >
            <div className="flex justify-between mb-6">
              <div>
                <h3 className="font-semibold text-xl text-white">{gpu.name}</h3>
                <p className="text-xs text-slate-500">{gpu.id}</p>
              </div>
              <Cpu className="text-cyan-400" size={28} />
            </div>

            {/* Utilization */}
            <div className="mb-6">
              <div className="flex justify-between text-sm mb-2">
                <span className="text-slate-400">Utilization</span>
                <span className="font-mono text-white">{gpu.util}%</span>
              </div>
              <div className="h-3 bg-[#1E2D47] rounded-full overflow-hidden">
                <div 
                  className="h-full bg-gradient-to-r from-cyan-500 to-blue-500 transition-all duration-700"
                  style={{ width: `${gpu.util}%` }}
                />
              </div>
            </div>

            {/* Metrics */}
            <div className="grid grid-cols-2 gap-4 text-sm">
              <div>
                <div className="flex items-center gap-2 text-slate-400 text-xs">
                  <ThermometerSun size={15} /> TEMP
                </div>
                <p className="font-mono text-white text-lg">{gpu.temp}°C</p>
              </div>
              <div>
                <div className="flex items-center gap-2 text-slate-400 text-xs">
                  <Zap size={15} /> POWER
                </div>
                <p className="font-mono text-white text-lg">{gpu.power}</p>
              </div>
              <div>
                <div className="flex items-center gap-2 text-slate-400 text-xs">
                  <HardDrive size={15} /> VRAM
                </div>
                <p className="font-mono text-white">{gpu.memory}</p>
              </div>
              <div>
                <div className="flex items-center gap-2 text-slate-400 text-xs">
                  <Activity size={15} /> JOBS
                </div>
                <p className="font-mono text-emerald-400">{gpu.jobs}</p>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Cluster Summary */}
      <div className="mt-10 grid grid-cols-2 md:grid-cols-4 gap-8 pt-8 border-t border-[#1E2D47]">
        <div>
          <p className="text-xs text-slate-500">AVG UTILIZATION</p>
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
          <p className="text-xs text-slate-500">NODES ONLINE</p>
          <p className="text-5xl font-bold text-white mt-2">4 / 4</p>
        </div>
      </div>
    </section>
  );
}