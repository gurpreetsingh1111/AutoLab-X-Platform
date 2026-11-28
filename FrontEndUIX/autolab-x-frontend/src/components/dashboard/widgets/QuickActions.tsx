"use client";

import { 
  FlaskConical, 
  Upload, 
  Brain, 
  Database, 
  FileText, 
  GitBranch, 
  Plus, 
  ChevronRight 
} from "lucide-react";

const actions = [
  {
    title: "New Experiment",
    description: "Start a new autonomous training run",
    icon: FlaskConical,
    color: "from-violet-500 to-fuchsia-500",
  },
  {
    title: "Upload Dataset",
    description: "Import research datasets",
    icon: Upload,
    color: "from-blue-500 to-cyan-500",
  },
  {
    title: "Train Model",
    description: "Launch distributed training",
    icon: Brain,
    color: "from-emerald-500 to-teal-500",
  },
  {
    title: "Dataset Manager",
    description: "Organize and version datasets",
    icon: Database,
    color: "from-orange-500 to-amber-500",
  },
  {
    title: "Generate Report",
    description: "Export research findings",
    icon: FileText,
    color: "from-pink-500 to-rose-500",
  },
  {
    title: "Git Repository",
    description: "Version control & collaboration",
    icon: GitBranch,
    color: "from-indigo-500 to-violet-500",
  },
];

export default function QuickActions() {
  return (
    <section className="rounded-3xl border border-[#1E2D47] bg-[#10182D] p-8">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h2 className="text-2xl font-bold text-white">Quick Actions</h2>
          <p className="mt-1 text-slate-400">Common research operations</p>
        </div>

        <button className="flex items-center gap-2 rounded-2xl border border-[#253550] px-5 py-3 text-sm text-slate-300 hover:border-violet-500 hover:text-white transition">
          <Plus size={18} />
          Customize
        </button>
      </div>

      {/* Actions Grid */}
      <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
        {actions.map((action) => {
          const Icon = action.icon;

          return (
            <button
              key={action.title}
              className="group relative flex flex-col rounded-3xl border border-[#1E2D47] bg-[#131B2E] p-7 text-left transition-all duration-500 hover:-translate-y-1 hover:border-violet-500/50 hover:shadow-2xl hover:shadow-violet-500/10"
            >
              {/* Icon */}
              <div className={`mb-6 flex h-16 w-16 items-center justify-center rounded-2xl bg-gradient-to-br ${action.color} transition-transform group-hover:scale-110`}>
                <Icon className="h-8 w-8 text-white" />
              </div>

              {/* Content */}
              <h3 className="text-xl font-semibold text-white group-hover:text-violet-300 transition-colors">
                {action.title}
              </h3>

              <p className="mt-3 text-sm text-slate-400 leading-relaxed">
                {action.description}
              </p>

              {/* Launch Indicator */}
              <div className="mt-auto pt-8 flex items-center text-sm font-medium text-violet-400">
                Launch Operation
                <ChevronRight 
                  size={18} 
                  className="ml-2 transition-transform group-hover:translate-x-1" 
                />
              </div>
            </button>
          );
        })}
      </div>
    </section>
  );
}