"use client";

import { useState, useEffect } from "react";
import { 
  CheckCircle2, 
  AlertTriangle, 
  Database, 
  Server, 
  Cpu, 
  HardDrive, 
  Wifi, 
  ShieldCheck,
  Activity
} from "lucide-react";

interface Service {
  name: string;
  status: "healthy" | "warning" | "critical";
  value: string;
  icon: React.ElementType;
  color: string;
  progress: number;
}

const initialServices: Service[] = [
  { name: "Training Cluster", status: "healthy", value: "99.8%", icon: Cpu, color: "emerald", progress: 98 },
  { name: "PostgreSQL", status: "healthy", value: "12 ms", icon: Database, color: "blue", progress: 95 },
  { name: "Neo4j Graph DB", status: "healthy", value: "8.2 TB", icon: HardDrive, color: "violet", progress: 87 },
  { name: "FastAPI Gateway", status: "healthy", value: "43 ms", icon: Wifi, color: "cyan", progress: 92 },
  { name: "Inference Server", status: "warning", value: "82% Load", icon: Server, color: "amber", progress: 82 },
  { name: "Security Layer", status: "healthy", value: "256-bit", icon: ShieldCheck, color: "emerald", progress: 100 },
];

export default function SystemHealth() {
  const [services, setServices] = useState<Service[]>(initialServices);

  // Live simulation
  useEffect(() => {
    const interval = setInterval(() => {
      setServices(prev => prev.map(service => ({
        ...service,
        progress: Math.max(75, Math.min(100, service.progress + (Math.random() - 0.5) * 8)),
      })));
    }, 2800);

    return () => clearInterval(interval);
  }, []);

  const getStatusStyle = (status: Service["status"]) => {
    if (status === "healthy") return "bg-emerald-500/10 text-emerald-400 border-emerald-500/30";
    if (status === "warning") return "bg-amber-500/10 text-amber-400 border-amber-500/30";
    return "bg-red-500/10 text-red-400 border-red-500/30";
  };

  const healthyCount = services.filter(s => s.status === "healthy").length;

  return (
    <div className="rounded-3xl border border-[#1E2D47] bg-[#10182D] p-8">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div className="flex items-center gap-4">
          <div className="p-4 bg-gradient-to-br from-emerald-500/10 to-cyan-500/10 rounded-2xl">
            <Activity className="h-9 w-9 text-emerald-400" />
          </div>
          <div>
            <h2 className="text-3xl font-bold text-white">System Health</h2>
            <p className="text-slate-400">Infrastructure &amp; Services Monitoring</p>
          </div>
        </div>

        <div className="flex items-center gap-3 bg-emerald-500/10 text-emerald-400 px-6 py-3 rounded-2xl">
          <div className="w-3 h-3 rounded-full bg-emerald-500 animate-pulse" />
          <span className="font-medium">All Systems Operational</span>
          <span className="text-xs bg-emerald-500/20 px-2 py-0.5 rounded">99.97%</span>
        </div>
      </div>

      {/* Services Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
        {services.map((service) => {
          const Icon = service.icon;
          return (
            <div
              key={service.name}
              className="group bg-[#131B2E] border border-[#1E2D47] rounded-3xl p-6 hover:border-emerald-500/40 transition-all duration-500 hover:-translate-y-1"
            >
              <div className="flex items-start justify-between mb-6">
                <div className="flex items-center gap-4">
                  <div className="p-3 rounded-2xl bg-[#1B2742]">
                    <Icon className="h-7 w-7 text-emerald-400" />
                  </div>
                  <div>
                    <h3 className="font-semibold text-lg text-white">{service.name}</h3>
                    <p className="text-sm text-slate-400">{service.value}</p>
                  </div>
                </div>

                <span className={`px-4 py-1 text-xs font-medium rounded-2xl border ${getStatusStyle(service.status)}`}>
                  {service.status.toUpperCase()}
                </span>
              </div>

              {/* Progress Bar */}
              <div className="space-y-2">
                <div className="flex justify-between text-xs text-slate-500">
                  <span>Health</span>
                  <span className="font-mono">{service.progress}%</span>
                </div>
                <div className="h-2.5 bg-[#1E2D47] rounded-full overflow-hidden">
                  <div 
                    className="h-full bg-gradient-to-r from-emerald-500 to-cyan-500 transition-all duration-700"
                    style={{ width: `${service.progress}%` }}
                  />
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Cluster Summary */}
      <div className="mt-10 grid grid-cols-2 md:grid-cols-4 gap-6 pt-8 border-t border-[#1E2D47]">
        <div>
          <p className="text-xs text-slate-500">CPU LOAD</p>
          <p className="text-4xl font-bold text-cyan-400 mt-2">71%</p>
        </div>
        <div>
          <p className="text-xs text-slate-500">MEMORY</p>
          <p className="text-4xl font-bold text-violet-400 mt-2">62%</p>
        </div>
        <div>
          <p className="text-xs text-slate-500">STORAGE</p>
          <p className="text-4xl font-bold text-emerald-400 mt-2">47%</p>
        </div>
        <div>
          <p className="text-xs text-slate-500">NETWORK</p>
          <p className="text-4xl font-bold text-blue-400 mt-2">2.8 Gbps</p>
        </div>
      </div>
    </div>
  );
}