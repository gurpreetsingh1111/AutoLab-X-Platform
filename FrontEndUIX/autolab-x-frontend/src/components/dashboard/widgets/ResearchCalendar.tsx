"use client";

import { useState } from "react";
import { 
  CalendarDays, 
  FlaskConical, 
  FileText, 
  Rocket, 
  Clock3,
  ChevronLeft,
  ChevronRight 
} from "lucide-react";

const events = [
  {
    date: "12 Jul",
    title: "Transformer v3 Training",
    type: "experiment",
    time: "09:30 AM",
    color: "violet",
  },
  {
    date: "14 Jul",
    title: "Publish PPO Results",
    type: "publication",
    time: "02:00 PM",
    color: "cyan",
  },
  {
    date: "16 Jul",
    title: "Dataset Validation",
    type: "dataset",
    time: "11:15 AM",
    color: "amber",
  },
  {
    date: "20 Jul",
    title: "RL Agent Benchmark",
    type: "benchmark",
    time: "04:30 PM",
    color: "emerald",
  },
];

const iconMap = {
  experiment: <FlaskConical className="h-5 w-5" />,
  publication: <FileText className="h-5 w-5" />,
  dataset: <CalendarDays className="h-5 w-5" />,
  benchmark: <Rocket className="h-5 w-5" />,
};

export default function ResearchCalendar() {
  const [currentMonth] = useState("July 2026");

  return (
    <div className="rounded-3xl border border-[#1E2D47] bg-[#10182D] p-8">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div className="flex items-center gap-4">
          <div className="p-4 bg-gradient-to-br from-violet-500/10 to-fuchsia-500/10 rounded-2xl">
            <CalendarDays className="h-8 w-8 text-violet-400" />
          </div>
          <div>
            <h2 className="text-2xl font-bold text-white">Research Calendar</h2>
            <p className="text-slate-400">Upcoming experiments &amp; milestones</p>
          </div>
        </div>

        <div className="flex items-center gap-4">
          <button className="p-3 hover:bg-[#1A2338] rounded-2xl transition">
            <ChevronLeft className="h-5 w-5 text-slate-400" />
          </button>
          <div className="text-lg font-semibold text-white px-6 py-2 rounded-2xl bg-[#131B2E]">
            {currentMonth}
          </div>
          <button className="p-3 hover:bg-[#1A2338] rounded-2xl transition">
            <ChevronRight className="h-5 w-5 text-slate-400" />
          </button>
        </div>
      </div>

      {/* Mini Calendar */}
      <div className="grid grid-cols-7 gap-2 text-center mb-10">
        {["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].map((day) => (
          <div key={day} className="py-3 text-xs font-medium text-slate-500">
            {day}
          </div>
        ))}

        {Array.from({ length: 35 }, (_, i) => {
          const day = i + 1;
          const hasEvent = [12, 14, 16, 20].includes(day);

          return (
            <div
              key={i}
              className={`aspect-square rounded-2xl flex items-center justify-center text-sm font-medium cursor-pointer transition-all duration-300 border ${
                hasEvent 
                  ? "border-violet-500 bg-violet-500/10 text-white" 
                  : "border-[#1E2D47] bg-[#131B2E] text-slate-400 hover:border-slate-600"
              }`}
            >
              {day <= 31 ? day : ""}
            </div>
          );
        })}
      </div>

      {/* Upcoming Events */}
      <div>
        <h3 className="mb-5 text-lg font-semibold text-white flex items-center gap-2">
          <Clock3 className="h-5 w-5" />
          Upcoming Schedule
        </h3>

        <div className="space-y-4">
          {events.map((event) => (
            <div
              key={event.title}
              className="flex items-center gap-5 rounded-2xl border border-[#1E2D47] bg-[#131B2E] p-5 hover:border-violet-500/40 transition-all duration-300 group"
            >
              <div className={`p-4 rounded-2xl bg-gradient-to-br from-${event.color}-500/10 to-transparent`}>
                {iconMap[event.type as keyof typeof iconMap]}
              </div>

              <div className="flex-1">
                <div className="flex justify-between">
                  <h4 className="font-semibold text-white group-hover:text-violet-300 transition">
                    {event.title}
                  </h4>
                  <span className="text-xs text-slate-500 font-mono">{event.time}</span>
                </div>
                <p className="text-sm text-slate-400 mt-1">{event.date}</p>
              </div>

              <button className="rounded-xl border border-[#253550] px-5 py-2 text-sm text-slate-300 hover:border-violet-500 hover:text-white transition">
                Details
              </button>
            </div>
          ))}
        </div>
      </div>

      {/* Summary Stats */}
      <div className="mt-10 grid grid-cols-3 gap-5 border-t border-[#1E2D47] pt-8">
        <div>
          <p className="text-xs text-slate-500">THIS WEEK</p>
          <p className="mt-2 text-4xl font-bold text-violet-400">4</p>
        </div>
        <div>
          <p className="text-xs text-slate-500">PUBLICATIONS</p>
          <p className="mt-2 text-4xl font-bold text-cyan-400">2</p>
        </div>
        <div>
          <p className="text-xs text-slate-500">EXPERIMENTS</p>
          <p className="mt-2 text-4xl font-bold text-emerald-400">11</p>
        </div>
      </div>
    </div>
  );
}