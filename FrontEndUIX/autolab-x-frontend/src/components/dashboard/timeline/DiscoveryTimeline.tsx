"use client";

import { useState, useEffect } from "react";
import { 
  Brain, 
  Rocket, 
  BookOpen, 
  Database, 
  Cpu, 
  Bot, 
  Award 
} from "lucide-react";

const events = [
  {
    time: "09:12 AM",
    title: "Self-Evolving Neural Network",
    description: "Reached 95.2% validation accuracy after 342 epochs",
    icon: Brain,
    color: "violet",
    type: "milestone",
  },
  {
    time: "09:45 AM",
    title: "PPO Agent Reward",
    description: "New best reward achieved: 4.92 (↑12.8%)",
    icon: Rocket,
    color: "emerald",
    type: "experiment",
  },
  {
    time: "10:18 AM",
    title: "Research Papers Indexed",
    description: "12 new papers added to knowledge base",
    icon: BookOpen,
    color: "amber",
    type: "publication",
  },
  {
    time: "10:52 AM",
    title: "Knowledge Graph Expanded",
    description: "Added 8,421 new nodes and 12,893 edges",
    icon: Database,
    color: "cyan",
    type: "knowledge",
  },
  {
    time: "11:30 AM",
    title: "Dataset Preprocessing",
    description: "Completed for ImageNet-Research-v5 (42k samples)",
    icon: Database,
    color: "blue",
    type: "dataset",
  },
  {
    time: "12:05 PM",
    title: "RTX 4090 Cluster Sync",
    description: "Training cluster synchronized successfully",
    icon: Cpu,
    color: "pink",
    type: "infrastructure",
  },
  {
    time: "12:44 PM",
    title: "Autonomous Agent Report",
    description: "AI Assistant published full experiment report",
    icon: Bot,
    color: "violet",
    type: "ai",
  },
];

const gradients = {
  violet: "from-violet-500 to-fuchsia-500",
  emerald: "from-emerald-500 to-teal-500",
  cyan: "from-cyan-500 to-blue-500",
  amber: "from-amber-500 to-orange-500",
  blue: "from-blue-500 to-indigo-500",
  pink: "from-pink-500 to-rose-500",
};

const dotColors = {
  violet: "bg-violet-500",
  emerald: "bg-emerald-500",
  cyan: "bg-cyan-500",
  amber: "bg-amber-500",
  blue: "bg-blue-500",
  pink: "bg-pink-500",
};

export default function DiscoveryTimeline() {
  const [visibleEvents, setVisibleEvents] = useState(4);

  // Auto expand simulation
  useEffect(() => {
    const timer = setTimeout(() => {
      if (visibleEvents < events.length) {
        setVisibleEvents(prev => prev + 1);
      }
    }, 1600);

    return () => clearTimeout(timer);
  }, [visibleEvents]);

  return (
    <section className="rounded-3xl border border-[#1E2D47] bg-[#10182D] p-8">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div className="flex items-center gap-4">
          <div className="p-4 bg-gradient-to-br from-violet-500/10 to-fuchsia-500/10 rounded-2xl">
            <Award className="h-8 w-8 text-violet-400" />
          </div>
          <div>
            <h2 className="text-2xl font-bold text-white">Discovery Timeline</h2>
            <p className="text-slate-400">Live research progress & breakthroughs</p>
          </div>
        </div>

        <div className="flex items-center gap-2 bg-emerald-500/10 text-emerald-400 px-5 py-2.5 rounded-2xl">
          <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
          LIVE UPDATES
        </div>
      </div>

      {/* Timeline */}
      <div className="relative pl-8 border-l border-[#22314C]">
        {events.slice(0, visibleEvents).map((event, index) => (
          <div key={index} className="mb-10 relative group">
            {/* Timeline Dot */}
            <div className={`absolute -left-10 top-2 h-5 w-5 rounded-full border-4 border-[#10182D] ${dotColors[event.color as keyof typeof dotColors]}`} />

            <div className="rounded-3xl border border-[#1E2D47] bg-[#131B2E] p-6 transition-all duration-300 group-hover:border-violet-500/40 group-hover:-translate-x-1 group-hover:shadow-xl group-hover:shadow-violet-500/10">
              <div className="flex items-start gap-5">
                <div className={`flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br ${gradients[event.color as keyof typeof gradients]}`}>
                  {event.icon}
                </div>

                <div className="flex-1">
                  <div className="flex justify-between">
                    <h3 className="text-lg font-semibold text-white group-hover:text-violet-300 transition-colors">
                      {event.title}
                    </h3>
                    <span className="text-xs font-mono text-slate-400">{event.time}</span>
                  </div>
                  <p className="mt-2 text-sm text-slate-400 leading-relaxed">
                    {event.description}
                  </p>
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Load More */}
      {visibleEvents < events.length && (
        <div className="text-center mt-8">
          <button 
            onClick={() => setVisibleEvents(events.length)}
            className="text-violet-400 hover:text-violet-300 text-sm font-medium flex items-center gap-2 mx-auto"
          >
            Show All Discoveries →
          </button>
        </div>
      )}
    </section>
  );
}