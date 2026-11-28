"use client";

import { useState, useEffect } from "react";
import { 
  FlaskConical, 
  Brain, 
  Database, 
  CheckCircle2, 
  AlertTriangle, 
  Upload, 
  Sparkles, 
  Clock3 
} from "lucide-react";

interface Activity {
  id: number;
  title: string;
  description: string;
  time: string;
  icon: React.ReactNode;
  color: string;
  type: "success" | "info" | "warning";
}

const initialActivities: Activity[] = [
  {
    id: 1,
    title: "Training Completed",
    description: "Self-Evolving Neural Network reached 96.8% validation accuracy on RTX 4090 cluster.",
    time: "2 min ago",
    icon: <CheckCircle2 className="h-5 w-5" />,
    color: "emerald",
    type: "success",
  },
  {
    id: 2,
    title: "Dataset Uploaded",
    description: "ImageNet-Research-v5 (42k samples) imported successfully.",
    time: "14 min ago",
    icon: <Upload className="h-5 w-5" />,
    color: "cyan",
    type: "info",
  },
  {
    id: 3,
    title: "Experiment Started",
    description: "Quantum PPO Agent training launched on 4x RTX 4090 nodes.",
    time: "21 min ago",
    icon: <FlaskConical className="h-5 w-5" />,
    color: "violet",
    type: "info",
  },
  {
    id: 4,
    title: "Knowledge Graph Updated",
    description: "Neural knowledge graph synchronized with 12,892 new edges.",
    time: "48 min ago",
    icon: <Brain className="h-5 w-5" />,
    color: "pink",
    type: "info",
  },
  {
    id: 5,
    title: "AI Assistant",
    description: "Generated experiment optimization recommendations using Claude-3.",
    time: "1 hour ago",
    icon: <Sparkles className="h-5 w-5" />,
    color: "amber",
    type: "info",
  },
  {
    id: 6,
    title: "Database Backup",
    description: "Research database snapshot completed successfully.",
    time: "3 hours ago",
    icon: <Database className="h-5 w-5" />,
    color: "blue",
    type: "success",
  },
  {
    id: 7,
    title: "GPU Warning",
    description: "RTX 3090 memory utilization exceeded 92%.",
    time: "5 hours ago",
    icon: <AlertTriangle className="h-5 w-5" />,
    color: "red",
    type: "warning",
  },
];

export default function RecentActivity() {
  const [activities, setActivities] = useState<Activity[]>(initialActivities);

  // Simulate new activity
  useEffect(() => {
    const interval = setInterval(() => {
      setActivities(prev => {
        const newActivity: Activity = {
          id: Date.now(),
          title: "Checkpoint Saved",
          description: "Model checkpoint v2.4.1 saved successfully.",
          time: "Just now",
          icon: <CheckCircle2 className="h-5 w-5" />,
          color: "emerald",
          type: "success",
        };
        return [newActivity, ...prev.slice(0, 6)];
      });
    }, 45000); // New activity every 45 seconds

    return () => clearInterval(interval);
  }, []);

  return (
    <div className="rounded-3xl border border-[#1E2D47] bg-[#10182D] p-8">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div className="flex items-center gap-4">
          <div className="p-3 bg-gradient-to-br from-violet-500/10 to-fuchsia-500/10 rounded-2xl">
            <Clock3 className="h-8 w-8 text-violet-400" />
          </div>
          <div>
            <h2 className="text-2xl font-bold text-white">Recent Activity</h2>
            <p className="text-slate-400">Live research operations log</p>
          </div>
        </div>

        <div className="text-xs text-emerald-400 flex items-center gap-2 bg-emerald-500/10 px-4 py-2 rounded-2xl">
          <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
          LIVE
        </div>
      </div>

      {/* Timeline */}
      <div className="space-y-6 relative pl-8 border-l border-[#22314C] ml-6">
        {activities.map((activity, index) => (
          <div key={activity.id} className="relative group">
            {/* Timeline Dot */}
            <div className="absolute -left-8 top-2 w-4 h-4 rounded-full border-4 border-[#10182D] bg-violet-500" />

            <div className="flex gap-5 rounded-2xl border border-[#1E2D47] bg-[#131B2E] p-5 transition-all duration-300 group-hover:border-violet-500/40 group-hover:bg-[#18233C]">
              <div className={`flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-br from-${activity.color}-500/10 to-transparent`}>
                {activity.icon}
              </div>

              <div className="flex-1">
                <div className="flex justify-between">
                  <h3 className="font-semibold text-white">{activity.title}</h3>
                  <span className="text-xs text-slate-500 whitespace-nowrap">{activity.time}</span>
                </div>
                <p className="mt-2 text-sm text-slate-400 leading-relaxed">
                  {activity.description}
                </p>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Footer */}
      <div className="mt-10 text-center">
        <button className="rounded-2xl border border-[#253550] px-8 py-3 text-sm text-violet-400 hover:border-violet-500 hover:bg-violet-500/10 transition">
          View Full Activity Log →
        </button>
      </div>
    </div>
  );
}