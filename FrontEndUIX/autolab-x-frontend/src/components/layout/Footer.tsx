"use client";

import { useEffect, useState } from "react";
import { 
  Cpu, 
  Database, 
  Network, 
  Brain, 
  Server, 
  ShieldCheck, 
  Clock 
} from "lucide-react";

export default function Footer() {
  const [currentTime, setCurrentTime] = useState("");

  // Live UTC Time
  useEffect(() => {
    const updateTime = () => {
      const time = new Date().toLocaleTimeString("en-US", {
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
        hour12: false,
        timeZone: "UTC"
      });
      setCurrentTime(time);
    };

    updateTime();
    const interval = setInterval(updateTime, 1000);
    return () => clearInterval(interval);
  }, []);

  const services: {
    icon: React.ReactNode;
    label: string;
    status: string;
  }[] = [
    { icon: <Database size={16} />, label: "PostgreSQL", status: "Connected" },
    { icon: <Network size={16} />, label: "Neo4j", status: "Synced" },
    { icon: <Brain size={16} />, label: "PPO Engine", status: "Running" },
    { icon: <Server size={16} />, label: "FastAPI", status: "Healthy" },
    { icon: <ShieldCheck size={16} />, label: "Auth Service", status: "Secure" },
    { icon: <Cpu size={16} />, label: "GPU Cluster", status: "Online" },
  ];

  return (
    <footer role="contentinfo" className="w-full border-t border-[#1E2D47] bg-[#0F1629] px-6 py-6">
      <div className="max-w-screen-2xl mx-auto">
        {/* Top Divider */}
        <div className="border-t border-[#263754] mb-6" />

        <div className="flex flex-col lg:flex-row gap-8 lg:items-start justify-between">
          {/* Left - Brand */}
          <div className="space-y-3">
            <div>
              <h2 className="text-xl font-bold text-white tracking-tight">AutoLab-X</h2>
              <p className="text-slate-400 text-sm mt-1">
                Autonomous AI Research Platform
              </p>
            </div>
            
            <p className="text-slate-500 text-sm max-w-md leading-relaxed">
              Accelerating Autonomous Scientific Discovery through Continual AI Research.
            </p>

            <div className="pt-4 text-[11px] text-slate-500">
              © 2026 AutoLab-X Labs. All Rights Reserved.
            </div>
          </div>

          {/* Center - Research Metrics */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-x-10 gap-y-6">
            <div>
              <p className="text-[10px] uppercase tracking-widest text-slate-500">Version</p>
              <p className="text-lg font-semibold text-slate-200 mt-1">v1.0.0</p>
            </div>
            <div>
              <p className="text-[10px] uppercase tracking-widest text-slate-500">Build</p>
              <p className="text-lg font-semibold text-slate-200 mt-1">2026.07.09</p>
            </div>
            <div>
              <p className="text-[10px] uppercase tracking-widest text-slate-500">Active Agents</p>
              <p className="text-lg font-semibold text-emerald-400 mt-1">14</p>
            </div>
            <div>
              <p className="text-[10px] uppercase tracking-widest text-slate-500">Knowledge Nodes</p>
              <p className="text-lg font-semibold text-emerald-400 mt-1">15,892</p>
            </div>
          </div>

          {/* Right - System Status */}
          <div className="lg:max-w-md lg:w-full">
            <div className="flex items-center gap-2 mb-4">
              <Clock size={16} className="text-slate-400" />
              <span className="text-xs uppercase tracking-widest text-slate-500">Last Updated</span>
              <span className="font-mono text-sm text-slate-300 ml-auto">{currentTime} UTC</span>
            </div>

            <p className="text-[10px] uppercase tracking-widest text-slate-500 mb-3">
              Backend Services
            </p>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {services.map((service) => (
                <div
                  key={service.label}
                  className="group flex items-center justify-between bg-[#131B2E] border border-[#1E2D47] hover:border-emerald-500/50 rounded-xl px-4 py-3 transition-all duration-300 hover:-translate-y-0.5 hover:shadow-lg hover:shadow-emerald-900/20"
                >
                  <div className="flex items-center gap-3">
                    <div className="text-emerald-400">{service.icon}</div>
                    <div>
                      <p className="text-sm font-medium text-slate-200">{service.label}</p>
                      <p className="text-xs text-emerald-500">{service.status}</p>
                    </div>
                  </div>
                  <div className="relative">
                    <span className="absolute inset-0 rounded-full bg-emerald-500 animate-ping" />
                    <span className="relative block h-2 w-2 rounded-full bg-emerald-400" />
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Bottom Bar */}
        <div className="mt-10 pt-6 border-t border-[#263754] flex flex-col md:flex-row items-center justify-between text-xs text-slate-500">
          <p>Autonomous Research Environment</p>
          <p className="mt-2 md:mt-0">Research Preview • Internal Use Only</p>
        </div>
      </div>
    </footer>
  );
}