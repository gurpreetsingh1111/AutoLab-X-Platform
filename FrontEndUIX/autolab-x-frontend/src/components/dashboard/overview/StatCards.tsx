"use client";

import { FlaskConical, Activity, Brain, Database, Cpu, TrendingUp, TrendingDown } from "lucide-react";

type AccentType = "violet" | "emerald" | "blue" | "orange" | "pink";

type MetricCardProps = {
  title: string;
  value: string | number;
  subtitle: string;
  trend: string;
  trendDirection: "up" | "down" | "neutral";
  icon: React.ReactNode;
  accent: AccentType;
  extra?: React.ReactNode;
};

// Static accent classes (Tailwind JIT safe)
const accentStyles = {
  violet: {
    text: "text-violet-400",
    border: "hover:border-violet-500/50",
    shadow: "hover:shadow-violet-500/10",
    badge: "bg-violet-500/10 text-violet-400",
  },
  emerald: {
    text: "text-emerald-400",
    border: "hover:border-emerald-500/50",
    shadow: "hover:shadow-emerald-500/10",
    badge: "bg-emerald-500/10 text-emerald-400",
  },
  blue: {
    text: "text-blue-400",
    border: "hover:border-blue-500/50",
    shadow: "hover:shadow-blue-500/10",
    badge: "bg-blue-500/10 text-blue-400",
  },
  orange: {
    text: "text-orange-400",
    border: "hover:border-orange-500/50",
    shadow: "hover:shadow-orange-500/10",
    badge: "bg-orange-500/10 text-orange-400",
  },
  pink: {
    text: "text-pink-400",
    border: "hover:border-pink-500/50",
    shadow: "hover:shadow-pink-500/10",
    badge: "bg-pink-500/10 text-pink-400",
  },
} as const;

const MetricCard = ({
  title,
  value,
  subtitle,
  trend,
  trendDirection,
  icon,
  accent,
  extra,
}: MetricCardProps) => {
  const styles = accentStyles[accent];

  return (
    <div className={`group relative overflow-hidden rounded-3xl border border-[#1E2D47] bg-[#131B2E] p-6 transition-all duration-500 hover:-translate-y-1 ${styles.border} ${styles.shadow}`}>
      
      {/* Icon + Trend */}
      <div className="flex items-center justify-between mb-6">
        <div className={`p-3 rounded-2xl bg-gradient-to-br ${accent === "violet" ? "from-violet-600/20 to-fuchsia-600/20" : ""} ${accent === "emerald" ? "from-emerald-600/20 to-teal-600/20" : ""} ${accent === "blue" ? "from-blue-600/20 to-cyan-600/20" : ""} ${accent === "orange" ? "from-orange-600/20 to-amber-600/20" : ""} ${accent === "pink" ? "from-pink-600/20 to-rose-600/20" : ""}`}>
          {icon}
        </div>
        <div className={styles.text}>
          {trendDirection === "up" && <TrendingUp size={20} />}
          {trendDirection === "down" && <TrendingDown size={20} />}
        </div>
      </div>

      {/* Value */}
      <div className="mb-1">
        <span className="text-5xl font-bold text-white tracking-tighter">{value}</span>
      </div>

      <p className="text-sm font-medium text-slate-400 mb-1">{title}</p>

      <div className="flex items-center justify-between">
        <p className="text-sm text-slate-500">{subtitle}</p>
        <span className={`text-xs font-medium px-2.5 py-1 rounded-full ${styles.badge}`}>
          {trend}
        </span>
      </div>

      {extra && <div className="mt-6">{extra}</div>}
    </div>
  );
};

// Stats Data (outside component - no re-creation on render)
const stats = [
  {
    title: "Total Experiments",
    value: "128",
    subtitle: "This month",
    trend: "+12 this week",
    trendDirection: "up" as const,
    icon: <FlaskConical size={28} className="text-violet-400" />,
    accent: "violet" as const,
  },
  {
    title: "Active Experiments",
    value: "12",
    subtitle: "Running now",
    trend: "+3 today",
    trendDirection: "up" as const,
    icon: <Activity size={28} className="text-emerald-400" />,
    accent: "emerald" as const,
  },
  {
    title: "Models Trained",
    value: "45",
    subtitle: "This week",
    trend: "+8 this week",
    trendDirection: "up" as const,
    icon: <Brain size={28} className="text-blue-400" />,
    accent: "blue" as const,
  },
  {
    title: "Datasets",
    value: "32",
    subtitle: "Processed",
    trend: "+4 new",
    trendDirection: "up" as const,
    icon: <Database size={28} className="text-orange-400" />,
    accent: "orange" as const,
  },
  {
    title: "GPU Utilization",
    value: "78%",
    subtitle: "RTX 4090",
    trend: "Peak 91%",
    trendDirection: "neutral" as const,
    icon: <Cpu size={28} className="text-pink-400" />,
    accent: "pink" as const,
    extra: (
      <div className="space-y-3">
        <div className="h-2.5 bg-[#1E2D47] rounded-full overflow-hidden">
          <div className="h-full w-[78%] bg-gradient-to-r from-pink-500 to-violet-500 rounded-full transition-all" />
        </div>
        <div className="text-xs text-slate-500 flex justify-between">
          <span>68°C • Healthy</span>
          <span className="text-emerald-400">Live</span>
        </div>
      </div>
    ),
  },
];

export default function StatCards() {
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-6">
      {stats.map((stat) => (
        <MetricCard
          key={stat.title}
          title={stat.title}
          value={stat.value}
          subtitle={stat.subtitle}
          trend={stat.trend}
          trendDirection={stat.trendDirection}
          icon={stat.icon}
          accent={stat.accent}
          extra={stat.extra}
        />
      ))}
    </div>
  );
}