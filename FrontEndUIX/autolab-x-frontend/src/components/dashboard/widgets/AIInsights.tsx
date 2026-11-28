"use client";

import { 
  Brain, 
  Lightbulb, 
  AlertTriangle, 
  CheckCircle2, 
  TrendingUp, 
  Sparkles 
} from "lucide-react";

const insights = [
  {
    title: "Training Converging Successfully",
    description: "Validation loss has stabilized over the last 20 epochs. Model convergence is healthy.",
    type: "success" as const,
    icon: CheckCircle2,
  },
  {
    title: "GPU Bottleneck Detected",
    description: "GPU-02 memory utilization exceeded 90%. Consider reducing batch size or migrating workload.",
    type: "warning" as const,
    icon: AlertTriangle,
  },
  {
    title: "Learning Rate Optimization",
    description: "AI recommends reducing learning rate by 15% for smoother convergence.",
    type: "info" as const,
    icon: Lightbulb,
  },
  {
    title: "Reward Trend Increasing",
    description: "PPO reward improved by 12.8% during the last 500 episodes.",
    type: "positive" as const,
    icon: TrendingUp,
  },
];

const badgeStyles = {
  success: "bg-emerald-500/10 text-emerald-400 border-emerald-500/30",
  warning: "bg-amber-500/10 text-amber-400 border-amber-500/30",
  info: "bg-blue-500/10 text-blue-400 border-blue-500/30",
  positive: "bg-violet-500/10 text-violet-400 border-violet-500/30",
};

export default function AIInsights() {
  return (
    <section className="rounded-3xl border border-[#1E2D47] bg-[#10182D] p-8">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div className="flex items-center gap-4">
          <div className="p-4 bg-gradient-to-br from-violet-500/10 to-fuchsia-500/10 rounded-2xl">
            <Brain className="h-8 w-8 text-violet-400" />
          </div>
          <div>
            <h2 className="text-2xl font-bold text-white">AI Insights</h2>
            <p className="text-slate-400">Autonomous recommendations from live metrics</p>
          </div>
        </div>

        <div className="flex items-center gap-2 bg-emerald-500/10 text-emerald-400 px-5 py-2.5 rounded-2xl">
          <Sparkles size={18} />
          <span className="font-medium">AI ACTIVE</span>
        </div>
      </div>

      {/* Insights List */}
      <div className="space-y-5">
        {insights.map((insight, index) => {
          const Icon = insight.icon;
          return (
            <div
              key={index}
              className="group rounded-3xl border border-[#1E2D47] bg-[#131B2E] p-6 transition-all duration-300 hover:border-violet-500/40 hover:shadow-xl hover:shadow-violet-500/10"
            >
              <div className="flex gap-5">
                <div className={`flex h-12 w-12 items-center justify-center rounded-2xl ${badgeStyles[insight.type]}`}>
                  <Icon size={26} />
                </div>

                <div className="flex-1">
                  <h3 className="text-lg font-semibold text-white group-hover:text-violet-300 transition-colors">
                    {insight.title}
                  </h3>
                  <p className="mt-2 text-sm leading-relaxed text-slate-400">
                    {insight.description}
                  </p>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* AI Summary */}
      <div className="mt-10 grid grid-cols-2 md:grid-cols-4 gap-6 border-t border-[#1E2D47] pt-8">
        <div>
          <p className="text-xs text-slate-500">INSIGHTS TODAY</p>
          <p className="mt-2 text-4xl font-bold text-violet-400">18</p>
        </div>
        <div>
          <p className="text-xs text-slate-500">OPTIMIZATIONS</p>
          <p className="mt-2 text-4xl font-bold text-emerald-400">7</p>
        </div>
        <div>
          <p className="text-xs text-slate-500">WARNINGS</p>
          <p className="mt-2 text-4xl font-bold text-amber-400">2</p>
        </div>
        <div>
          <p className="text-xs text-slate-500">AI CONFIDENCE</p>
          <p className="mt-2 text-4xl font-bold text-cyan-400">98.6%</p>
        </div>
      </div>
    </section>
  );
}