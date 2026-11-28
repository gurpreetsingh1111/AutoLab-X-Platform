"use client";

import { Brain, FlaskConical, Upload, Sparkles, CalendarDays, TrendingUp } from "lucide-react";

const ActionButton = ({ 
  icon, 
  label, 
  primary = false 
}: { 
  icon: React.ReactNode; 
  label: string; 
  primary?: boolean;
}) => (
  <button
    className={`group flex items-center gap-3 rounded-2xl px-6 py-3.5 text-sm font-semibold transition-all active:scale-95 ${
      primary 
        ? "bg-violet-600 text-white hover:bg-violet-500 shadow-lg shadow-violet-500/30" 
        : "border border-[#253550] bg-[#131B2E] text-slate-300 hover:border-violet-500 hover:bg-[#1A2338]"
    }`}
  >
    {icon}
    <span>{label}</span>
  </button>
);

export default function ResearchOverview() {
  const now = new Date();

  const today = new Intl.DateTimeFormat("en-US", {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
  }).format(now);

  const currentHour = now.getHours();
  const greeting = currentHour < 12 ? "Good Morning" 
                 : currentHour < 17 ? "Good Afternoon" 
                 : "Good Evening";

  const summaryCards = [
    {
      title: "Current Objective",
      heading: "Self-Evolving Neural Network",
      description: "Developing adaptive architectures with autonomous optimization and lifelong learning.",
      status: "82% Complete",
      lastUpdate: "2 mins ago",
      accent: "violet"
    },
    {
      title: "Active Research",
      heading: "12 Experiments Running",
      description: "Distributed across PPO agents, Knowledge Graph reasoning & Multi-Modal pipelines.",
      status: "↑ 3 since yesterday",
      lastUpdate: "Live",
      accent: "emerald"
    },
    {
      title: "Today's Goal",
      heading: "Publish Training Results",
      description: "Complete validation and generate research report for autonomous publication.",
      status: "On Track",
      lastUpdate: "11:45 AM",
      accent: "cyan"
    },
  ];

  return (
    <section className="w-full rounded-3xl border border-[#1E2D47] bg-gradient-to-br from-[#10182D] to-[#0A1324] p-8 shadow-2xl">
      {/* Header */}
      <div className="flex flex-col gap-6 lg:flex-row lg:items-start lg:justify-between">
        <div className="flex items-start gap-5">
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-violet-600 to-fuchsia-600 shadow-lg shadow-violet-500/30">
            <Brain className="h-7 w-7 text-white" />
          </div>

          <div>
            <div className="flex items-center gap-3">
              <h1 className="text-4xl font-bold tracking-tight text-white">
                {greeting}, Gurpreet! 👋
              </h1>
              <TrendingUp className="h-6 w-6 text-emerald-400 animate-pulse" />
            </div>
            <p className="mt-2 text-lg text-slate-400">
              Welcome back to AutoLab-X — Your Autonomous AI Research Platform.
            </p>
            <div className="mt-4 flex items-center gap-2 text-sm text-slate-500">
              <CalendarDays className="h-4 w-4" />
              {today}
            </div>
          </div>
        </div>

        {/* Action Buttons */}
        <div className="flex flex-wrap gap-3">
          <ActionButton 
            icon={<FlaskConical size={20} />} 
            label="New Experiment" 
            primary 
          />
          <ActionButton 
            icon={<Upload size={20} />} 
            label="Upload Dataset" 
          />
          <ActionButton 
            icon={<Sparkles size={20} />} 
            label="AI Assistant" 
          />
        </div>
      </div>

      <div className="my-8 border-t border-[#1E2D47]" />

      {/* Research Summary Cards */}
      <div className="grid gap-6 md:grid-cols-3">
        {summaryCards.map((card, index) => (
          <div
            key={index}
            className="group rounded-2xl border border-[#1E2D47] bg-[#131B2E]/70 backdrop-blur-2xl p-6 transition-all hover:border-violet-500/50 hover:-translate-y-1"
          >
            <p className="text-xs uppercase tracking-widest text-slate-500">
              {card.title}
            </p>

            <h3 className="mt-4 text-xl font-semibold text-white group-hover:text-white transition">
              {card.heading}
            </h3>

            <p className="mt-3 text-sm leading-relaxed text-slate-400">
              {card.description}
            </p>

            <div className="mt-6 flex items-center justify-between text-sm">
              <span className={`font-medium text-${card.accent}-400`}>
                {card.status}
              </span>
              <span className="text-xs text-slate-500">{card.lastUpdate}</span>
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}