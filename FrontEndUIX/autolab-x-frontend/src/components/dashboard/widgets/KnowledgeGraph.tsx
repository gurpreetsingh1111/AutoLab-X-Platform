"use client";

import { 
  Brain, 
  Database, 
  FileText, 
  FlaskConical, 
  Cpu, 
  Network 
} from "lucide-react";
import { useState } from "react";

const nodes = [
  {
    title: "Neural Model",
    subtitle: "Adaptive Transformer v3",
    icon: Brain,
    color: "from-violet-500 to-fuchsia-500",
    x: "50%",
    y: "18%",
  },
  {
    title: "Dataset",
    subtitle: "OpenNeuro + Custom",
    icon: Database,
    color: "from-cyan-500 to-blue-500",
    x: "18%",
    y: "48%",
  },
  {
    title: "Experiment",
    subtitle: "EXP-0047",
    icon: FlaskConical,
    color: "from-emerald-500 to-teal-500",
    x: "82%",
    y: "48%",
  },
  {
    title: "Research Paper",
    subtitle: "Draft v2.1",
    icon: FileText,
    color: "from-orange-500 to-amber-500",
    x: "30%",
    y: "82%",
  },
  {
    title: "GPU Cluster",
    subtitle: "5x RTX 4090",
    icon: Cpu,
    color: "from-pink-500 to-rose-500",
    x: "70%",
    y: "82%",
  },
];

export default function KnowledgeGraph() {
  const [selectedNode, setSelectedNode] = useState<string | null>(null);

  return (
    <section className="rounded-3xl border border-[#1E2D47] bg-[#10182D] p-8">
      {/* Header */}
      <div className="mb-8 flex items-center justify-between">
        <div className="flex items-center gap-4">
          <div className="p-4 bg-gradient-to-br from-violet-500/10 to-fuchsia-500/10 rounded-2xl">
            <Network className="h-8 w-8 text-violet-400" />
          </div>
          <div>
            <h2 className="text-2xl font-bold text-white">Knowledge Graph</h2>
            <p className="text-slate-400">Entity relationships across research</p>
          </div>
        </div>

        <div className="flex items-center gap-3 bg-emerald-500/10 text-emerald-400 px-5 py-2.5 rounded-2xl">
          <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
          <span className="font-medium">LIVE GRAPH</span>
        </div>
      </div>

      {/* Graph Container */}
      <div className="relative h-[520px] rounded-3xl border border-[#1E2D47] bg-[#0F1629] overflow-hidden">
        {/* Background Grid */}
        <div
          className="absolute inset-0 opacity-10"
          style={{
            backgroundImage: `
              linear-gradient(#334155 1px, transparent 1px),
              linear-gradient(90deg, #334155 1px, transparent 1px)
            `,
            backgroundSize: "40px 40px",
          }}
        />

        {/* SVG Connections */}
        <svg className="absolute inset-0 h-full w-full">
          <line x1="50%" y1="18%" x2="18%" y2="48%" stroke="#8B5CF6" strokeWidth="2.5" strokeOpacity="0.6" />
          <line x1="50%" y1="18%" x2="82%" y2="48%" stroke="#8B5CF6" strokeWidth="2.5" strokeOpacity="0.6" />
          <line x1="18%" y1="48%" x2="30%" y2="82%" stroke="#22C55E" strokeWidth="2" strokeOpacity="0.5" />
          <line x1="82%" y1="48%" x2="70%" y2="82%" stroke="#06B6D4" strokeWidth="2" strokeOpacity="0.5" />
          <line x1="30%" y1="82%" x2="70%" y2="82%" stroke="#F59E0B" strokeWidth="2" strokeOpacity="0.5" />
        </svg>

        {/* Nodes */}
        {nodes.map((node) => {
          const Icon = node.icon;
          const isSelected = selectedNode === node.title;

          return (
            <div
              key={node.title}
              className="absolute -translate-x-1/2 -translate-y-1/2 cursor-pointer transition-all duration-300 hover:scale-110"
              style={{ left: node.x, top: node.y }}
              onClick={() => setSelectedNode(isSelected ? null : node.title)}
            >
              <div className={`w-56 rounded-3xl border transition-all duration-300 ${isSelected ? "border-violet-500 shadow-2xl shadow-violet-500/30" : "border-[#1E2D47] hover:border-violet-500/40"} bg-[#131B2E] p-5`}>
                <div className={`mb-5 flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br ${node.color}`}>
                  <Icon className="h-7 w-7 text-white" />
                </div>

                <h3 className="font-semibold text-lg text-white">{node.title}</h3>
                <p className="mt-1 text-sm text-slate-400">{node.subtitle}</p>

                {isSelected && (
                  <div className="mt-4 text-xs text-violet-400 border-t border-violet-500/30 pt-3">
                    Click to explore connections →
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {/* Summary */}
      <div className="mt-8 grid grid-cols-2 md:grid-cols-4 gap-6">
        <div>
          <p className="text-xs text-slate-500">NODES</p>
          <p className="mt-2 text-4xl font-bold text-violet-400">124</p>
        </div>
        <div>
          <p className="text-xs text-slate-500">EDGES</p>
          <p className="mt-2 text-4xl font-bold text-cyan-400">368</p>
        </div>
        <div>
          <p className="text-xs text-slate-500">ACTIVE LINKS</p>
          <p className="mt-2 text-4xl font-bold text-emerald-400">94</p>
        </div>
        <div>
          <p className="text-xs text-slate-500">LAST SYNC</p>
          <p className="mt-2 text-xl font-semibold text-white">12:45 UTC</p>
        </div>
      </div>
    </section>
  );
}