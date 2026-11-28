"use client";

import ExperimentCard from "./ExperimentCard";
import { Plus, RefreshCw, Search } from "lucide-react";
import { activeExperiments } from "./data/experiments.ts";
import { useState } from "react";

export default function ActiveExperiments() {
  const [searchTerm, setSearchTerm] = useState("");

  const filteredExperiments = activeExperiments.filter(exp =>
    exp.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
    exp.modelType.toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div className="space-y-6">
      {/* Premium Header */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 border-b border-[#1E2D47] pb-6">
        <div>
          <div className="flex items-center gap-3">
            <div className="text-3xl">🧪</div>
            <div>
              <h2 className="text-3xl font-bold text-white tracking-tight">Active Experiments</h2>
              <p className="text-slate-400 mt-1">Real-time autonomous research monitoring</p>
            </div>
          </div>
        </div>

        {/* Live Stats */}
        <div className="flex flex-wrap gap-4 text-sm">
          <div className="flex items-center gap-2 bg-emerald-500/10 text-emerald-400 px-4 py-2 rounded-2xl">
            <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
            <span><strong>4</strong> Running</span>
          </div>
          <div className="flex items-center gap-2 bg-amber-500/10 text-amber-400 px-4 py-2 rounded-2xl">
            <span><strong>2</strong> Queued</span>
          </div>
          <div className="flex items-center gap-2 bg-violet-500/10 text-violet-400 px-4 py-2 rounded-2xl">
            <span><strong>91</strong> Completed</span>
          </div>
        </div>
      </div>

      {/* Toolbar */}
      <div className="flex flex-col sm:flex-row gap-4 items-center justify-between">
        <div className="relative flex-1 max-w-md">
          <Search className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-500" size={18} />
          <input
            type="text"
            placeholder="Search experiments..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full bg-[#131B2E] border border-[#1E2D47] pl-11 py-3 rounded-2xl text-sm focus:outline-none focus:border-violet-500 transition"
          />
        </div>

        <div className="flex items-center gap-3">
          <button className="flex items-center gap-2 px-5 py-3 rounded-2xl border border-[#253550] hover:border-violet-500 transition text-slate-300 hover:text-white">
            <RefreshCw size={18} />
            Refresh
          </button>

          <button className="flex items-center gap-2 bg-violet-600 hover:bg-violet-500 px-6 py-3 rounded-2xl text-white font-semibold transition shadow-lg shadow-violet-500/30">
            <Plus size={20} />
            New Experiment
          </button>
        </div>
      </div>

      {/* Experiments Grid */}
      {filteredExperiments.length > 0 ? (
        <div className="grid grid-cols-1 xl:grid-cols-2 2xl:grid-cols-3 gap-6">
          {filteredExperiments.map((exp) => (
            <ExperimentCard key={exp.id} {...exp} />
          ))}
        </div>
      ) : (
        <div className="text-center py-20 text-slate-400">
          No experiments found matching your search.
        </div>
      )}
    </div>
  );
}